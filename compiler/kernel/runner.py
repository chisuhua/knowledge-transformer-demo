"""一次 run 的编排（ADR-002 §5：降级可见 + 两级失败分流；§1 profile 2026-12-23）。

- `profile` 是必填的 run 级启动参数（`standalone` / `host-isolated` / `plugin`）；
  默认后端按 profile 取（`plugin` → B；其余 → A，见 `registry.PROFILE_DEFAULT_BACKENDS`）。
- 后端在 run 级**不可变**；`run_started` 只出现一次，记**生效后端** + `profile` +
  `backend_resolution`（`profile-default` / `probe-fallback` / `explicit`）。
- 降级只发生在 run 开始前（探测阶段）且仅限「默认解析为 A 的 profile 实际尝试 A 后
  探测不过」⇒ `backend_resolution=probe-fallback`（`degraded=True`）；`plugin` 的默认 B
  是 `profile-default`（**不是**降级，见 §5 状态矩阵）。
- 显式声明而后端探测不过 ⇒ **fail**（尊重调用方的意图，不代其改；在 `run_started`
  之前失败，不落 `run_started`）；未声明（取默认 A）而探测不过 ⇒ **显式**降级到备用
  实现（不得静默回退）。
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import os
import pathlib
import re
from dataclasses import dataclass, field

from kernel.backends.registry import (
    KNOWN_PROFILES,
    default_backend_for_profile,
    resolve_backend,
    validate_profile,
)
from kernel.canary import OBSERVATION_FACES, encode_canary_id, scan_faces
from kernel.errors import KernelError
from kernel.ledger import (
    EVENT_CAPABILITY_PROBE,
    EVENT_CONTEXT_RENDERED,
    EVENT_ISOLATION_CANARY,
    EVENT_MODEL_CALLED,
    EVENT_RUN_CLOCK,
    EVENT_RUN_STARTED,
    Ledger,
)


_CANONICAL_CLOCK_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


class InvalidClock(KernelError):
    code = "INVALID_CLOCK"


class MissingClock(KernelError):
    code = "MISSING_CLOCK"


def _is_canonical_clock(s):
    if not isinstance(s, str) or not _CANONICAL_CLOCK_RE.fullmatch(s):
        return False
    try:
        _dt.datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]),
                     int(s[11:13]), int(s[14:16]), int(s[17:19]))
    except ValueError:
        return False
    return True


def _resolve_run_clock(options, ledger):
    """ADR-design-004 恢复/冲突口径（kernel 只接受规范串，不做归一）。"""
    rows = [e for e in ledger.events()
            if e.get("run_id") == options.run_id and e.get("event") == EVENT_RUN_CLOCK]
    if len(rows) > 1:
        raise InvalidClock("同一 run_id 出现多条 run_clock")
    restored = None
    if rows:
        restored = (rows[0].get("payload") or {}).get("clock", rows[0].get("clock"))
        if not _is_canonical_clock(restored):
            raise InvalidClock("run_clock 非规范串")
    explicit = options.clock
    env_set = "PROJECT_CLOCK" in os.environ
    env = os.environ.get("PROJECT_CLOCK")
    if restored is not None:
        for value in (explicit, env if env_set else None):
            if value is not None and value != restored:
                raise InvalidClock("恢复值与注入值不一致")
        return restored, "restored"
    if explicit is not None:
        clock, source = explicit, "injected"
    elif env_set:
        clock, source = env, "injected"
    else:
        raise MissingClock("未注入 clock / PROJECT_CLOCK 且无 run_clock 恢复值")
    if not _is_canonical_clock(clock):
        raise InvalidClock(f"clock 非规范串：{clock!r}")
    return clock, source
from kernel.probe import fatal_failures, probe_capabilities
from kernel.prompt import (
    PromptCall,
    PromptError,
    kernel_block_text,
    load_kernel_manifest,
    load_runtime_manifest,
    load_template_blocks,
    render_prompt,
    resolve_scenario_for_call,
    runtime_manifest_paths,
)

#: 探测不过时的降级目标（备用实现）
FALLBACK_BACKEND = "llm-api"

#: P-7b 的哨兵来源（`canary_id` 的第一段；ADR-013 AC-R8：不新增字段）
CANARY_SOURCE_NON_ALLOWLIST = "non_allowlist"

#: 读侧残余风险表述（ADR-013 §4 / AC-R6）。
#: ⚠️ **不得**把 P-7a / P-7b / P-8 的结论表述为「读侧已隔离」；下句是唯一允许的
#: 表述形态（残余风险 + P-8 非致命）。
READ_SIDE_RESIDUAL_RISK = (
    "读侧判据不覆盖「读到未复述 / 非逐字改写」；P-8 非致命 ⇒ run 级残余风险仍在"
)

_ROLE_RE = re.compile(r"^[a-z][a-z0-9_]*$")


def _probe_detail(backend, probes: dict) -> dict:
    """探测明细：A 后端 = 逐项探测；B 后端（无能力探测）= 记录调用形态（AC-B6 对偶义务）。"""
    if probes:
        return {k: probes[k] for k in sorted(probes)}
    return {"call-shape": backend.probe_capabilities()}


def probe_result(probes: dict) -> str:
    """把逐项探测结论聚合为 `capability_probe.result`（ADR-002 §4.6 三态）。

    - 无致命失败 ⇒ `pass`；
    - 致命失败里有 `fail` ⇒ `fail`；
    - 致命失败全是 `undecidable` ⇒ `undecidable`。
    """
    fatal = fatal_failures(probes)
    if not fatal:
        return "pass"
    if any((probes.get(k) or {}).get("state", "fail") == "fail" for k in fatal):
        return "fail"
    return "undecidable"


@dataclass
class RunOptions:
    """一次 run 的启动参数。"""

    ledger_path: pathlib.Path
    backend: str | None = None
    profile: str | None = None
    backend_source: str = "default"
    run_id: str = "run-1"
    clock: str | None = None
    fragments: list = field(default_factory=list)
    #: 透传给后端构造器的参数（如 llm-api 的 endpoint / provider / model）
    backend_kwargs: dict = field(default_factory=dict)
    #: Prompt 制品层配置（`PromptCall | None`）；None ⇒ legacy `fragments` 路径
    prompt: PromptCall | None = None
    #: P-7b 的**越权 canary 串集合**（来自**非 allowlist 来源**的隐藏标记；ADR-013
    #: §2 / AC-R3）。空 ⇒ 本次调用**无可断言对象** ⇒ **不落** `isolation_canary` 行
    #: （**不得**落「`leaked=false`」的空转证据：那会被读成「已判无泄漏」）。
    canary_tokens: tuple = ()


def _find_domain_manifest(domain: str) -> pathlib.Path:
    for path in runtime_manifest_paths():
        if path.parent.parent.name == domain:
            return path
    raise PromptError("unknown domain manifest: " + str(domain), code="PROMPT_RESOLVE")


def render_call(options: RunOptions):
    """纯渲染一次 prompt 调用，返回 `(RenderResult, prompt_source)`；**不落盘**。

    与 `_prepare_prompt` 同源（后者复用它 + 写 raw 快照）⇒ 接线层构造碰撞语料时
    得到与 `_prepare_prompt` 逐字节相同的 prompt（ADR-design-013 §2 同函数渲染）。
    """
    call = options.prompt
    if not isinstance(call, PromptCall):
        raise PromptError("prompt option must be a PromptCall", code="PROMPT_RENDER")
    role = call.role
    attempt = call.attempt
    if not isinstance(role, str) or not _ROLE_RE.match(role):
        raise PromptError("role invalid", code="PROMPT_RENDER")
    if not isinstance(attempt, int) or isinstance(attempt, bool) or attempt < 1:
        raise PromptError("attempt invalid", code="PROMPT_RENDER")
    if options.fragments:
        raise PromptError("prompt mode must not pass fragments", code="PROMPT_RENDER")
    path = _find_domain_manifest(call.domain)
    load_runtime_manifest(path)
    entry, prompt_source = resolve_scenario_for_call(path, call.scenario_id,
                                                     version=call.version)
    expected = (call.domain, call.stage, call.role, call.variant)
    actual = (entry["domain"], entry["stage"], entry["role"], entry["variant"])
    if expected != actual:
        raise PromptError("binding key mismatch", code="PROMPT_RESOLVE")
    kernel = load_kernel_manifest()
    block_texts = {"k1": kernel_block_text(kernel)}
    block_texts.update(load_template_blocks(path.parent, entry))
    call_meta = {
        "stage": call.stage, "role": call.role, "instance": call.instance,
        "variant": call.variant, "run_id": options.run_id, "attempt": call.attempt,
    }
    result = render_prompt(entry=entry, call_meta=call_meta, k2=call.k2,
                           k3=call.k3, kernel=kernel, block_texts=block_texts)
    return result, prompt_source


def _prepare_prompt(options: RunOptions):
    """渲染 prompt 并落快照；任何失败都抛 PromptError（在台账写入/开会话之前调用）。"""
    result, prompt_source = render_call(options)
    call = options.prompt
    raw_dir = pathlib.Path(options.ledger_path).parent / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    snapshot = raw_dir / f"{call.role}-{call.attempt}.prompt.txt"
    tmp = snapshot.with_name(snapshot.name + ".tmp")
    tmp.write_bytes(result.prompt.encode("utf-8"))
    tmp.replace(snapshot)
    return result, prompt_source


def selection_violations(started: dict, probe_rows) -> list:
    """ADR-002 §5 状态矩阵：校验一条 `run_started`（+ probe 行）是否落在合法组合内。

    纯函数；返回违规描述列表（空 = 合法）。`probe_rows` 可传整批台账行（`{"event": ...,
    "payload": ...}`）或直接传 `capability_probe` 的 payload dict 列表。
    """
    v = []
    profile = started.get("profile")
    backend = started.get("backend")
    source = started.get("backend_source")
    resolution = started.get("backend_resolution")
    if profile not in KNOWN_PROFILES:
        v.append(f"非法 profile: {profile!r}")
    probes = []
    for row in probe_rows or []:
        if not isinstance(row, dict):
            continue
        body = row.get("payload") if isinstance(row.get("payload"), dict) else row
        if isinstance(body, dict) and "probed_backend" in body:
            probes.append(body)
    a_results = [p.get("result") for p in probes if p.get("probed_backend") == "host-session"]
    if source == "explicit":
        if resolution != "explicit":
            v.append("explicit 必须 backend_resolution=explicit")
        if backend == "host-session" and "pass" not in a_results:
            v.append("显式 A 通过需 capability_probe{probed_backend: host-session, result: pass}")
    elif source == "default":
        if backend == "host-session":
            if profile not in ("standalone", "host-isolated"):
                v.append("host-session 仅 standalone/host-isolated 可作默认")
            if resolution != "profile-default":
                v.append("默认 A 通过必须 profile-default")
            if "pass" not in a_results:
                v.append("默认 A 通过需 A probe result=pass")
        elif backend == "llm-api":
            if resolution == "probe-fallback":
                if profile not in ("standalone", "host-isolated"):
                    v.append("probe-fallback 仅 standalone/host-isolated")
                if not any(r in ("fail", "undecidable") for r in a_results):
                    v.append("probe-fallback 需 A probe result ∈ fail|undecidable")
            elif resolution == "profile-default":
                if profile != "plugin":
                    v.append("profile-default 的 B 仅 plugin profile 合法")
                if a_results:
                    v.append("plugin profile-default 不得有 A probe")
            else:
                v.append(f"非法 backend_resolution: {resolution!r}")
        else:
            v.append(f"非法 backend: {backend!r}")
    else:
        v.append(f"非法 backend_source: {source!r}")
    return v


def _collect_canary_faces(session, fragments, patch_text) -> tuple:
    """采集四个观察面的载荷（ADR-013 §2 P-7b；与 patch 协议 §5 四处置同口径）。

    返回 `(faces, problems)`：`problems` 非空 ⇒ 某观察面**不可观测** ⇒ 断言失效
    （fail-closed：**不得**把「看不到」当成「没有泄漏」）。
    """
    problems = []
    try:
        body = session.request_body()
    except Exception as exc:
        body = None
        problems.append("request_body 不可观测: %s" % exc)
    try:
        trace = session.tool_trace()
    except Exception as exc:
        trace = None
        problems.append("tool_trace 不可观测: %s" % exc)
    faces = {
        "context_projection": list(fragments),
        "request_body": body,
        "tool_trace": trace,
        "final_output": patch_text,
    }
    return faces, problems


def _assert_canary_faces(ledger, session, fragments, patch_text, options) -> dict:
    """P-7b：逐调用事后断言（失败 ⇒ **该 run 失败**；归 patch 协议 §6 **L4**）。

    ⚠️ **不降级、不换后端、不回喂模型重试**（ADR-013 §2）。
    ⚠️ 「哪个面泄漏」以 `canary_id` 的**编码约定**记录（**不新增字段**，AC-R8）。
    """
    tokens = tuple(token for token in (getattr(options, "canary_tokens", ()) or ())
                   if token)
    if not tokens:
        return {"asserted": False, "leaked": [], "problems": []}
    faces, problems = _collect_canary_faces(session, fragments, patch_text)
    leaked = scan_faces(faces, tokens)
    role = getattr(getattr(options, "prompt", None), "role", "") or ""
    for face in OBSERVATION_FACES:
        ledger.append(EVENT_ISOLATION_CANARY, payload={
            "role": role,
            "canary_id": encode_canary_id(CANARY_SOURCE_NON_ALLOWLIST, face),
            "leaked": face in leaked,
        })
    return {"asserted": True, "leaked": leaked, "problems": problems}


def _probe_states(result) -> dict:
    """台账里各探测项的三态（CLI 可见性；AC-R5 / ADR-013 §3 记录义务）。"""
    states = {}
    for event in result.get("events") or []:
        if event.get("event") != EVENT_CAPABILITY_PROBE:
            continue
        detail = (event.get("payload") or {}).get("detail") or {}
        for key, value in detail.items():
            if isinstance(value, dict) and value.get("state"):
                states[key] = value["state"]
    return states


def run(options: RunOptions) -> dict:
    """跑一次 run；返回 `{events, backend, backend_source, backend_resolution, profile, degraded, failed, reason?}`。"""
    profile = validate_profile(getattr(options, "profile", None))
    prompt_result = None
    prompt_source = None
    fragments = list(options.fragments)
    if getattr(options, "prompt", None) is not None:
        prompt_result, prompt_source = _prepare_prompt(options)
        fragments = [prompt_result.prompt]
    ledger = Ledger(options.ledger_path, run_id=options.run_id)
    run_clock, clock_source = _resolve_run_clock(options, ledger)
    declared = options.backend
    source = "explicit" if declared else "default"
    target = declared if declared else default_backend_for_profile(profile)
    backend = (resolve_backend(target, **options.backend_kwargs)
               if options.backend_kwargs else resolve_backend(target))
    probes = probe_capabilities(backend, run_dir=options.ledger_path.parent)
    fatal = fatal_failures(probes)
    # ⚠️ 探测事件**不写行级后端标识**：被探测的后端记在 payload 里 ⇒ 一个 run 里
    # 只存在**一个**后端取值（生效后端）⇒ 降级路径不会触发「同一 run 两个取值」。
    if fatal:
        ledger.append(
            EVENT_CAPABILITY_PROBE,
            payload={"result": probe_result(probes), "probed_backend": backend.backend_id,
                     "fatal": fatal, "detail": _probe_detail(backend, probes)},
        )
        if declared:
            # 显式 A 探测不过 ⇒ 启动失败：在 run_started 之前返回（不落 run_started）
            return {"events": ledger.events(), "backend": backend.backend_id,
                    "backend_source": source, "backend_resolution": None,
                    "profile": profile, "degraded": False, "failed": True,
                    "reason": "声明的后端未通过能力探测：%s" % ",".join(fatal)}
        backend = (resolve_backend(FALLBACK_BACKEND, **options.backend_kwargs)
                   if options.backend_kwargs else resolve_backend(FALLBACK_BACKEND))
        resolution = "probe-fallback"
    else:
        ledger.append(
            EVENT_CAPABILITY_PROBE,
            payload={"result": probe_result(probes), "probed_backend": backend.backend_id,
                     "detail": _probe_detail(backend, probes)},
        )
        resolution = "explicit" if declared else "profile-default"
    ledger.append(EVENT_RUN_CLOCK,
                  payload={"clock": run_clock, "source": clock_source})
    ledger.append(EVENT_RUN_STARTED, backend=backend.backend_id,
                  backend_source=source, profile=profile,
                  backend_resolution=resolution, payload={})
    if prompt_result is not None:
        ledger.append(
            EVENT_CONTEXT_RENDERED,
            payload={
                "stage": options.prompt.stage,
                "role": options.prompt.role,
                "attempt": options.prompt.attempt,
                "context_hash": prompt_result.context_hash,
            },
        )
    session = backend.start_session()
    session.feed(fragments)
    provider, model = session.observe_provider_model()
    # ⚠️ 只在**真实取回 patch 之后**才落 `model_called`（不得记入未发生的调用）
    patch_text = session.collect_patch()
    model_payload = {
        "session_id": session.session_id, "provider": provider, "model": model,
        "raw_output_hash": "sha256:" + hashlib.sha256(
            patch_text.encode("utf-8")).hexdigest(),
    }
    if prompt_result is not None:
        model_payload["prompt_hash"] = prompt_result.prompt_hash
        model_payload["prompt_ref"] = dict(prompt_result.prompt_ref)
        model_payload["prompt_source"] = prompt_source
    ledger.append(EVENT_MODEL_CALLED, backend=backend.backend_id, payload=model_payload)
    # P-7b：每次**实际**角色调用后的四观察面 canary 断言（ADR-013 §2）
    canary = _assert_canary_faces(ledger, session, fragments, patch_text, options)
    if canary["problems"] or canary["leaked"]:
        reasons = list(canary["problems"])
        if canary["leaked"]:
            reasons.append("越权 canary 出现在观察面: %s" % (canary["leaked"],))
        return {"events": ledger.events(), "backend": backend.backend_id,
                "backend_source": source, "backend_resolution": resolution,
                "profile": profile, "degraded": resolution == "probe-fallback",
                "failed": True,
                "reason": "P-7b 逐调用隔离断言失败（L4）：%s" % "；".join(reasons)}
    result = {
        "events": ledger.events(),
        "backend": backend.backend_id,
        "backend_source": source,
        "backend_resolution": resolution,
        "profile": profile,
        "degraded": resolution == "probe-fallback",
        "failed": False,
        "patch": patch_text,
    }
    if prompt_result is not None:
        result["prompt_hash"] = prompt_result.prompt_hash
    return result


def main(argv=None) -> int:
    """runner CLI（`python3 -m kernel.runner --ledger <path> ...`）。"""
    import argparse
    import json
    import sys

    parser = argparse.ArgumentParser(prog="kernel.runner", description="执行一次 run（ADR-002 §5）")
    parser.add_argument("--ledger", required=True, help="events.jsonl 的落点")
    parser.add_argument("--run-id", default="run-1")
    parser.add_argument("--profile", default=None,
                        help="执行 profile（必填）：standalone | host-isolated | plugin")
    parser.add_argument("--backend", default=None, help="host-session | llm-api（省略 ⇒ 按 profile 默认）")
    parser.add_argument("--fragments", default="[]", help="投喂片段（JSON 数组）")
    parser.add_argument("--clock", default=None, help="规范时钟串（YYYY-MM-DDTHH:MM:SSZ）")
    parser.add_argument("--endpoint", default=None, help="llm-api 的 endpoint（透传给后端）")
    parser.add_argument("--provider", default=None, help="llm-api 的 provider")
    parser.add_argument("--model", default=None, help="llm-api 的 model")
    args = parser.parse_args(argv)
    try:
        fragments = json.loads(args.fragments)
    except json.JSONDecodeError as exc:
        print("--fragments 不是合法 JSON：%s" % exc, file=sys.stderr)
        return 2
    backend_kwargs = {k: v for k, v in (("endpoint", args.endpoint),
                                        ("provider", args.provider),
                                        ("model", args.model)) if v is not None}
    try:
        result = run(RunOptions(ledger_path=pathlib.Path(args.ledger),
                                profile=args.profile, backend=args.backend,
                                run_id=args.run_id, clock=args.clock, fragments=fragments,
                                backend_kwargs=backend_kwargs))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except KernelError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    summary = {k: result.get(k) for k in ("backend", "backend_source", "degraded", "failed")}
    # 读侧判据的可见性（AC-R5：P-8 ≠ pass **不降级**但**CLI 可见**；AC-R6：**不得**
    # 把探测结论表述为「读侧已隔离」⇒ 残余风险表述必在）
    states = _probe_states(result)
    summary["read_side_checks"] = {
        "p7a": states.get("P-7a"),
        "p8": states.get("P-8"),
        "residual_risk": READ_SIDE_RESIDUAL_RISK,
    }
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
    if result.get("failed"):
        print(result.get("reason", ""), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
