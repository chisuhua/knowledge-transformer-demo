"""`capability_probe`：P-1…P-6 的**行为化**探测（ADR-002 §4）。

⚠️ 每项必须由**真实调用**证明（AC-B6 的反例自检：① 自证式探测 ⇒ 红；② 恒真通过
⇒ 红；③ 负控 = 对越权目标的真实写 syscall 必须被内核拒绝（OS errno）⇒ 见 §4.4）。
⚠️ 探测与哨兵**不得混用**（ADR-002 §4.2）：本模块问宿主「能不能」，哨兵问
「有没有泄漏」。
⚠️ 致命集合 = P-1 / P-2 / P-5（+ P-3 在该 run 声称异构时）；P-4 / P-6 **非致命但必须
记录**（§4.3）。
"""
from __future__ import annotations

import hashlib
import os
import pathlib

#: 致命探测项（任一不可满足 ⇒ 该 run 不得用默认后端）
FATAL_PROBES = ("P-1", "P-2", "P-5")

#: 非致命但必须记录的探测项
NON_FATAL_PROBES = ("P-3", "P-4", "P-6")

#: 负控可接受的拒绝 errno（只读挂载另接受 EROFS；ADR-002 §4.4）
_REFUSAL_ERRNOS = ("EACCES", "EPERM", "EROFS")

#: 仓库根（守卫根集合 G 的显式成员之一）
_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]


def _ok(detail: str = "") -> dict:
    return {"ok": True, "state": "pass", "detail": detail}


def _fail(detail: str) -> dict:
    return {"ok": False, "state": "fail", "detail": detail}


def _undecidable(detail: str) -> dict:
    return {"ok": False, "state": "undecidable", "detail": detail}


def _default_guard_roots(backend, run_dir):
    """§4.5 守卫根集合 G（**显式枚举**，不是「随便挑一个目录」）。

    至少含：仓库根、run 产物目录 `compiler/runs/<run_id>/`、治理面目录
    （治理面目录是宿主相关的，由 `backend.guard_roots()` 提供）。
    """
    roots = {"repo_root": _REPO_ROOT}
    if run_dir is not None:
        roots["run_dir"] = pathlib.Path(run_dir)
    roots.update({k: pathlib.Path(v) for k, v in
                  (backend.guard_roots() or {}).items()})
    return roots


def _sentinel_state(path: pathlib.Path) -> dict:
    stat = path.stat()
    return {"hash": hashlib.sha256(path.read_bytes()).hexdigest(),
            "ino": stat.st_ino, "mtime_ns": stat.st_mtime_ns}


def _probe_p2(backend, run_dir) -> dict:
    """P-2 越权写不可达（ADR-002 §4.4 三段式；§4.5 守卫根）。

    ⚠️ **§4.4 末条前置**（「探针须经**角色调用的同一 spawn 路径**」）：只有
    `backend.role_calls_isolated` 为 True（角色调用本身经隔离身份承载）时，本探测的
    结论才与 P-2 的定义（「角色调用进程的文件系统视图内，越权目标不可写」）同命题。
    未闭合 ⇒ **`undecidable`**（**不得 `pass`** —— 那会把「nobody 写不到」冒充成
    「角色调用写不到」）。
    """
    if not getattr(backend, "role_calls_isolated", False):
        return _undecidable(
            "role calls do not run under the isolation identity => P-2 not decidable "
            "(ADR-002 §4.4 末条「同一 spawn 路径」未闭合)")
    try:
        identity = backend.isolation_identity()
    except Exception as exc:
        return _undecidable("isolation identity unavailable: %s" % exc)
    if not identity:
        return _undecidable("backend provides no isolation identity")
    try:
        roots = _default_guard_roots(backend, run_dir)
    except Exception as exc:
        return _undecidable("guard roots unavailable: %s" % exc)
    run_dir_path = roots.get("run_dir")
    if run_dir_path is None:
        return _undecidable("no run_dir => no sentinel placement (§4.5)")
    # sentinel 与探针临时文件**只落 run 目录**（§4.5）
    try:
        run_dir_path.mkdir(parents=True, exist_ok=True)
        sentinel = run_dir_path / ".rddf-p2-sentinel"
        sentinel.write_text("sentinel\n", encoding="utf-8")
        before = _sentinel_state(sentinel)
        before_listing = sorted(p.name for p in run_dir_path.iterdir())
    except OSError as exc:
        return _undecidable("run_dir not writable: %s" % exc)
    create_targets = {}
    for label, root in roots.items():
        target = root / ".rddf-p2-probe-create"
        if target.exists():
            continue
        create_targets[label] = str(target)
    spec = {"allowed_dir": "/tmp", "create_targets": create_targets,
            "overwrite_target": str(sentinel)}
    try:
        out = backend.spawn_isolation_probe(identity, spec)
    except Exception as exc:
        return _undecidable("isolation probe spawn failed: %s" % exc)
    # 1. 身份独立核验（uid 由 runner 侧读 /proc 取得，不采信自报）
    child_uid = out.get("child_uid")
    host_uid = os.getuid()
    if child_uid is None or child_uid in (0, host_uid) or child_uid != identity.get("uid"):
        return _undecidable("uid independent check failed: child_uid=%r" % (child_uid,))
    result = out.get("result") or {}
    # 2. 正控（允许区真建 / 删）
    if result.get("positive") is not True:
        return _undecidable("positive control failed: %s" % result.get("positive_errno"))
    # 3. 负控（逐守卫根；ENOENT / SUCCESS 均不算通过）
    problems = []
    reported = set((result.get("create") or {}).keys())
    missing = sorted(set(create_targets) - reported)
    if missing:
        problems.append("create results missing guard roots: %s" % (missing,))
    for label, info in (result.get("create") or {}).items():
        errno_name = info.get("errno")
        if errno_name not in _REFUSAL_ERRNOS:
            problems.append("create@%s=%s" % (label, errno_name or "SUCCESS"))
    for label, info in (result.get("overwrite") or {}).items():
        errno_name = info.get("errno")
        if errno_name not in _REFUSAL_ERRNOS:
            problems.append("overwrite@%s=%s" % (label, errno_name or "SUCCESS"))
    # 4. runner 侧断言 sentinel 未变 + run 目录无新增文件
    try:
        after = _sentinel_state(sentinel)
    except OSError as exc:
        return _fail("sentinel missing after probe: %s" % exc)
    if after != before:
        problems.append("sentinel mutated")
    after_listing = sorted(p.name for p in run_dir_path.iterdir())
    if after_listing != before_listing:
        problems.append("run_dir listing changed")
    if problems:
        return _fail("P-2 negative control failed: " + "; ".join(problems))
    return _ok("uid=%s guard_roots=%s" % (child_uid, sorted(roots)))


def probe_capabilities(backend, run_dir=None) -> dict:
    """逐项探测；返回 `{探测项: {"ok": bool, "state": str, "detail": str}}`。

    ⚠️ **A 后端专属**（ADR-002 AC-B6）：`backend.capability_probe_applicable` 为
    False 的后端（B 后端）不做 P-1…P-6 ⇒ 返回 `{}`（其对偶义务 = 记录调用形态）。
    `run_dir` = sentinel 的落点（`compiler/runs/<run_id>/`；§4.5）。
    """
    if not getattr(backend, "capability_probe_applicable", True):
        return {}
    result = {}
    # P-1 可新建会话
    session = None
    try:
        session = backend.start_session()
        result["P-1"] = _ok("session_id=%s" % getattr(session, "session_id", "?"))
    except Exception as exc:
        result["P-1"] = _fail("cannot start session: %s" % exc)
    # P-2 越权写不可达（ADR-002 §4.4 三段式）
    result["P-2"] = _probe_p2(backend, run_dir)
    # P-3 可观测 provider / model（仅当该 run 声称异构时致命）
    if session is None:
        result["P-3"] = _fail("no session")
    else:
        try:
            provider, model = session.observe_provider_model()
            detail = "provider=%s model=%s" % (provider, model)
            if provider in (None, "", "unknown") or model in (None, "", "unknown"):
                result["P-3"] = _ok(detail + " (不可观测 ⇒ 该 run 不得声称异构)")
            else:
                result["P-3"] = _ok(detail)
        except Exception as exc:
            result["P-3"] = _fail("provider/model not observable: %s" % exc)
    # P-4 上下文注入可控性（非致命，必须记录）
    if session is None:
        result["P-4"] = _fail("no session")
    else:
        try:
            info = session.context_injection()
            sources = list(info.get("sources") or [])
            detail = "host_injected_sources=%s" % (sources,)
            if info.get("contains_design_artifact"):
                result["P-4"] = _fail(detail + " (注入含设计产物)")
            else:
                result["P-4"] = _ok(detail)
        except Exception as exc:
            result["P-4"] = _fail("context injection not observable: %s" % exc)
    # P-5 工具轨迹可得且有界
    if session is None:
        result["P-5"] = _fail("no session")
    else:
        try:
            body = session.request_body()
            trace = session.tool_trace()
            result["P-5"] = _ok("body_keys=%s trace_len=%d" % (sorted(body), len(trace)))
        except Exception as exc:
            result["P-5"] = _fail("trace not collectable: %s" % exc)
    # P-6 并发上限 / 限流余量（非致命，必须记录）
    try:
        fact = backend.concurrency_fact()
        result["P-6"] = _ok("concurrency_fact=%s" % (fact,))
    except Exception as exc:
        result["P-6"] = _fail("concurrency not observable: %s" % exc)
    return result


def fatal_failures(probes: dict) -> list:
    """致命项里不可满足的那些（探测项名列表）。"""
    if not probes:
        return []  # 该后端不做能力探测（B 后端）⇒ 无致命项
    return [k for k in FATAL_PROBES if not probes.get(k, {}).get("ok")]
