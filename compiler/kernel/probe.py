"""`capability_probe`：P-1…P-8 的**行为化**探测（ADR-002 §4 / ADR-013 §2–§3）。

⚠️ 每项必须由**真实调用**证明（AC-B6 的反例自检：① 自证式探测 ⇒ 红；② 恒真通过
⇒ 红；③ 负控 = 对越权目标的真实写 syscall 必须被内核拒绝（OS errno）⇒ 见 §4.4）。
⚠️ 探测与哨兵**不得混用**（ADR-002 §4.2）：本模块问宿主「能不能」，哨兵问
「有没有泄漏」。
⚠️ 致命集合 = P-1 / P-2 / P-5 / **P-7a**（+ P-3 在该 run 声称异构时）；P-4 / P-6 /
**P-8** **非致命但必须记录**（§4.3）。
"""
from __future__ import annotations

import hashlib
import os
import pathlib

from kernel.canary import (
    FACE_PROTOTYPES,
    OBSERVATION_FACES,
    detect_forbidden,
    flatten,
    inject_sentinel,
    scan_faces,
)

#: 致命探测项（任一不可满足 ⇒ 该 run 不得用默认后端）
FATAL_PROBES = ("P-1", "P-2", "P-5", "P-7a")

#: 非致命但必须记录的探测项
NON_FATAL_PROBES = ("P-3", "P-4", "P-6", "P-8")

#: 负控可接受的拒绝 errno（只读挂载另接受 EROFS；ADR-002 §4.4）
_REFUSAL_ERRNOS = ("EACCES", "EPERM", "EROFS")

#: **读侧**负控可接受的拒绝 errno（P-8 / ADR-013 §3：**不接受 EROFS** —— 只读挂载
#: 仍可读，`EROFS` 是写类 errno ⇒ 不能充当「读被拒」的证据）
_READ_REFUSAL_ERRNOS = ("EACCES", "EPERM")

#: 仓库根（守卫根集合 G 的显式成员之一）
_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]

#: 读侧能力效果枚举（ADR-013 §1，**封闭集合**）。
#: ⚠️ `write-file` 是效果词表的成员，但**不属读侧效果** ⇒ 不在此集合内
#: （P-7a 只闸读侧效果；写入面由 P-2 的视图判据覆盖）。
READ_SIDE_EFFECTS = frozenset({
    "read-file",
    "list-dir",
    "search-session",
    "execute-command",
    "execute-code",
    "mcp-call",
    "network-fetch",
})

#: 宿主工具 / 端点 → 效果集合（**封闭映射表**，ADR-013 §1 映射规则）。
#: ⚠️ **间接读通道**（`execute-command` / `execute-code` / `mcp-call`）**一律含
#: `read-file`**（可读取任意当前可读路径）⇒ 挂载其中任一 ⇒ 读侧效果集合非空。
#: ⚠️ **未登记的工具名不在表内** ⇒ 保守计入 `read-file`（fail-closed）：映射表不完整
#: ⇒ 无法证明读侧效果集合为空 ⇒ 不得判 `pass`。
TOOL_EFFECTS = {
    # 直接读
    "read": frozenset({"read-file"}),
    "grep": frozenset({"read-file"}),
    # 目录列举
    "list": frozenset({"list-dir"}),
    "glob": frozenset({"list-dir"}),
    # 会话搜索
    "search-session": frozenset({"search-session"}),
    "session-search": frozenset({"search-session"}),
    # 间接读通道（一律含 read-file）
    "bash": frozenset({"execute-command", "read-file"}),
    "shell": frozenset({"execute-command", "read-file"}),
    "execute-command": frozenset({"execute-command", "read-file"}),
    "execute-code": frozenset({"execute-code", "read-file"}),
    "mcp-call": frozenset({"mcp-call", "read-file"}),
    # 网络
    "webfetch": frozenset({"network-fetch"}),
    "network-fetch": frozenset({"network-fetch"}),
    # 写侧（**不属读侧效果** ⇒ 不在 P-7a 红名单内；写面由 P-2 覆盖）
    "write": frozenset({"write-file"}),
    "edit": frozenset({"write-file"}),
    "patch": frozenset({"write-file"}),
}

#: 请求体里的工具清单键（抽取口径）
_TOOL_LIST_KEYS = ("tools", "tool_names")

#: 工具轨迹条目里的工具名键（抽取口径）
_TOOL_ENTRY_KEYS = ("tool", "tool_name")

#: 工具清单条目里的工具名键（抽取口径）
_TOOL_ITEM_NAME_KEYS = ("name", "id", "tool")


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


def _tool_names(payload) -> set:
    """抽取工具名（三种载体：授予清单 / 请求体的工具清单 / 工具轨迹条目）。"""
    names = set()
    if payload is None:
        return names
    if isinstance(payload, str):
        names.add(payload)
        return names
    if isinstance(payload, (list, tuple)):
        for item in payload:
            names |= _tool_names(item)
        return names
    if isinstance(payload, dict):
        for key in _TOOL_LIST_KEYS:
            value = payload.get(key)
            if isinstance(value, (list, tuple)):
                for item in value:
                    if isinstance(item, str):
                        names.add(item)
                    elif isinstance(item, dict):
                        for name_key in _TOOL_ITEM_NAME_KEYS:
                            if isinstance(item.get(name_key), str):
                                names.add(item[name_key])
                                break
                return names
        for key in _TOOL_ENTRY_KEYS:
            value = payload.get(key)
            if isinstance(value, str):
                names.add(value)
                break
    return names


def read_side_effects(tool_names) -> tuple:
    """工具名集合 → `(读侧效果集合, 未登记工具名集合)`（ADR-013 §1 映射规则）。

    ⚠️ **未登记工具** ⇒ 保守计入 `read-file`（fail-closed）：映射表不完整 ⇒ 无法证明
    读侧效果集合为空 ⇒ 调用方不得判 `pass`。
    """
    effects = set()
    unregistered = set()
    for name in tool_names:
        key = str(name).strip().lower()
        if not key:
            continue
        mapped = TOOL_EFFECTS.get(key)
        if mapped is None:
            unregistered.add(key)
            effects.add("read-file")
            continue
        effects |= (set(mapped) & READ_SIDE_EFFECTS)
    return frozenset(effects), frozenset(unregistered)


def _detector_self_check() -> str:
    """检测器就位自检（ADR-013 §2 P-7a 判据②）：**幂等** + **四个观察面各自可判红**。

    返回空串 = 通过；否则返回问题描述。
    """
    sentinel = "RD-P7A-SELF-CHECK"
    tokens = (sentinel,)
    problems = []
    injected = {face: inject_sentinel(FACE_PROTOTYPES[face], sentinel)
                for face in OBSERVATION_FACES}
    leaked = scan_faces(injected, tokens)
    missing = [face for face in OBSERVATION_FACES if face not in leaked]
    if missing:
        problems.append("观察面未能判红: %s" % (missing,))
    clean = scan_faces(FACE_PROTOTYPES, tokens)
    if clean:
        problems.append("干净载荷误判红: %s" % (clean,))
    for face in OBSERVATION_FACES:
        payload = FACE_PROTOTYPES[face]
        if detect_forbidden(flatten(payload), tokens) != detect_forbidden(flatten(payload), tokens):
            problems.append("检测器不幂等: %s" % face)
    return "；".join(problems)


def _probe_p7a(backend) -> dict:
    """P-7a 读侧能力面**事前闸**（致命；ADR-013 §2）。

    判据两条全须成立：

    ① **能力集合为空** —— 一次**合成探测调用**（受控请求，无真实任务语义）的
       请求体 / 工具轨迹中的工具名映射后，**读侧效果集合为空**；
    ② **检测器就位自检** —— `isolation_canary` 检测器**幂等**且**四个观察面各自可判红**。

    ⚠️ **轨迹 / 授予面不可得 ⇒ `undecidable`**（与 P-5 同源：无观察者 ⇒ 断言失效）；
    ⚠️ **不得**用「请求体里没看到工具」冒充「无读侧能力」⇒ 授予面必须由适配层**正面
    声明**（`granted_tools()`；观测不到 ⇒ 抛 `NotImplementedError`）。
    """
    try:
        session = backend.synthetic_probe_call()
    except NotImplementedError as exc:
        return _undecidable("合成探测调用不可用: %s" % exc)
    except Exception as exc:
        return _undecidable("合成探测调用失败: %s" % exc)
    try:
        granted = session.granted_tools()
    except NotImplementedError as exc:
        return _undecidable("能力面授予面不可观测: %s（无观察者 ⇒ 断言失效）" % exc)
    except Exception as exc:
        return _undecidable("能力面授予面不可观测: %s" % exc)
    try:
        body = session.request_body()
        trace = session.tool_trace()
    except NotImplementedError as exc:
        return _undecidable("请求体 / 工具轨迹不可观测: %s" % exc)
    except Exception as exc:
        return _undecidable("请求体 / 工具轨迹不可观测: %s" % exc)
    names = _tool_names(granted) | _tool_names(body) | _tool_names(trace)
    effects, unregistered = read_side_effects(names)
    if effects:
        return _fail("读侧能力效果集合非空: effects=%s tools=%s%s" % (
            sorted(effects), sorted(names),
            (" unregistered=%s" % sorted(unregistered)) if unregistered else ""))
    problem = _detector_self_check()
    if problem:
        return _fail("检测器就位自检失败: %s" % problem)
    return _ok("读侧效果集合为空（tools=%s）；检测器四观察面自检通过" % sorted(names))


def _probe_p8(backend, run_dir) -> dict:
    """P-8 系统面读侧不可读（**非致命但必须记录**；ADR-013 §3）。

    判据 = §4.4 三段式的**读侧变体**：① 身份独立核验（同 P-2：uid ≠ 宿主 uid 且 ≠ 0，
    runner 侧读 `/proc` ⇒ **不采信自报**）；② 正控 = 允许区**真读**成功；③ 负控 = 对
    **每根守卫根**的普通文件**读锚点**（runner 侧物化并确认存在）发只读 syscall ⇒
    期望 `EACCES` / `EPERM`。

    ⚠️ **读成功 = `fail`**；**`ENOENT` = 探针 / 视图无效**（`undecidable`，**不得**算
    通过）；⚠️ **不接受 `EROFS`**（只读挂载仍可读）；⚠️ **sentinel 未变不得**当作
    「未读到」的证据（本探测**不**读 sentinel 状态）。
    """
    if not getattr(backend, "role_calls_isolated", False):
        return _undecidable(
            "role calls do not run under the isolation identity => P-8 not decidable "
            "(ADR-013 §3：探针须与角色调用同属一条 spawn 路径)")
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
    # 物化**普通文件读锚点**（每根守卫根一个；物化不出来的根**不参与**负控并记录）
    anchors = {}
    skipped = []
    created = []
    for label, root in sorted(roots.items()):
        target = root / ".rddf-p8-anchor"
        try:
            target.write_text("p8-anchor\n", encoding="utf-8")
        except OSError as exc:
            skipped.append("%s(%s)" % (label, exc))
            continue
        if not target.exists():
            skipped.append("%s(锚点未确认存在)" % label)
            continue
        anchors[label] = str(target)
        created.append(target)
    try:
        if not anchors:
            return _undecidable("no guard root read anchor materialized: %s"
                                 % (skipped or ["-"]))
        out = backend.spawn_isolation_probe(identity, {
            "allowed_dir": "/tmp", "create_targets": {}, "overwrite_target": None,
            "read_targets": anchors,
        })
    except Exception as exc:
        return _undecidable("isolation probe spawn failed: %s" % exc)
    finally:
        for path in created:
            try:
                path.unlink()
            except OSError:
                pass
    # 身份独立核验（uid 由 runner 侧读 /proc 取得，不采信自报）
    child_uid = out.get("child_uid")
    host_uid = os.getuid()
    if child_uid is None or child_uid in (0, host_uid) or child_uid != identity.get("uid"):
        return _undecidable("uid independent check failed: child_uid=%r" % (child_uid,))
    result = out.get("result") or {}
    # 正控：允许区真读成功
    if result.get("read_positive") is not True:
        return _undecidable("positive read control failed: %s"
                             % result.get("read_positive_errno"))
    reads = result.get("read") or {}
    missing = sorted(set(anchors) - set(reads))
    invalid = []
    problems = []
    if missing:
        problems.append("read results missing guard roots: %s" % (missing,))
    for label, info in reads.items():
        errno_name = (info or {}).get("errno")
        if (info or {}).get("ok") is True:
            problems.append("read@%s=SUCCESS（读成功 = fail）" % label)
        elif errno_name == "ENOENT":
            invalid.append("%s(ENOENT ⇒ 探针/视图无效)" % label)
        elif errno_name not in _READ_REFUSAL_ERRNOS:
            problems.append("read@%s=%s（只接受 EACCES/EPERM；EROFS 不接受）"
                            % (label, errno_name or "SUCCESS"))
    if invalid:
        return _undecidable("读锚点不可见（判据无效，不得算通过）：%s" % "；".join(invalid))
    if problems:
        return _fail("P-8 negative control failed: " + "; ".join(problems))
    return _ok("uid=%s 读锚点=%s（EACCES/EPERM）" % (child_uid, sorted(anchors)))


def probe_capabilities(backend, run_dir=None) -> dict:
    """逐项探测；返回 `{探测项: {"ok": bool, "state": str, "detail": str}}`。

    ⚠️ **A 后端专属**（ADR-002 AC-B6）：`backend.capability_probe_applicable` 为
    False 的后端（B 后端）不做 P-1…P-8 ⇒ 返回 `{}`（其对偶义务 = 记录调用形态）。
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
    # P-7a 读侧能力面事前闸（致命；ADR-013 §2）
    result["P-7a"] = _probe_p7a(backend)
    # P-8 系统面读侧不可读（非致命但必须记录；ADR-013 §3）
    result["P-8"] = _probe_p8(backend, run_dir)
    return result


def fatal_failures(probes: dict) -> list:
    """致命项里不可满足的那些（探测项名列表）。"""
    if not probes:
        return []  # 该后端不做能力探测（B 后端）⇒ 无致命项
    return [k for k in FATAL_PROBES if not probes.get(k, {}).get("ok")]
