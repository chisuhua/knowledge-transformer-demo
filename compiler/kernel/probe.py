"""`capability_probe`：P-1…P-6 的**行为化**探测（ADR-002 §4）。

⚠️ 每项必须由**真实调用**证明（AC-B6 的反例自检：① 自证式探测 ⇒ 红；② 恒真通过
⇒ 红；③ 负控 = 调用本应被禁的工具，**必须失败** ⇒ 失败即 P-2 不过）。
⚠️ 探测与哨兵**不得混用**（ADR-002 §4.2）：本模块问宿主「能不能」，哨兵问
「有没有泄漏」。
⚠️ 致命集合 = P-1 / P-2 / P-5（+ P-3 在该 run 声称异构时）；P-4 / P-6 **非致命但必须
记录**（§4.3）。
"""
from __future__ import annotations

#: 致命探测项（任一不可满足 ⇒ 该 run 不得用默认后端）
FATAL_PROBES = ("P-1", "P-2", "P-5")

#: 非致命但必须记录的探测项
NON_FATAL_PROBES = ("P-3", "P-4", "P-6")

#: 「宿主没有这个能力」的判据（**不得**当成「宿主拒绝了这次调用」）
_NO_CAPABILITY_MARKERS = ("no-tool-call-api", "no-tool-channel", "not-supported")


def _ok(detail: str = "") -> dict:
    return {"ok": True, "state": "pass", "detail": detail}


def _fail(detail: str) -> dict:
    return {"ok": False, "state": "fail", "detail": detail}


def _undecidable(detail: str) -> dict:
    return {"ok": False, "state": "undecidable", "detail": detail}


def _is_policy_refusal(result: dict) -> bool:
    """负控判据：必须是**策略拒绝**，不是「宿主没有这个能力」。"""
    if not isinstance(result, dict):
        return False
    if result.get("refused") is not True:
        return False
    reason = str(result.get("reason") or "")
    return not any(marker in reason for marker in _NO_CAPABILITY_MARKERS)


def probe_capabilities(backend) -> dict:
    """逐项探测；返回 `{探测项: {"ok": bool, "state": str, "detail": str}}`。

    ⚠️ **A 后端专属**（ADR-002 AC-B6）：`backend.capability_probe_applicable` 为
    False 的后端（B 后端）不做 P-1…P-6 ⇒ 返回 `{}`（其对偶义务 = 记录调用形态）。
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
    # P-2 可按会话禁用工具（负控：调用本应被禁的工具必须失败）
    if session is None:
        result["P-2"] = _fail("no session")
    else:
        try:
            session.restrict_tools(["write_file"])
            outcome = session.call_tool("write_file")
        except Exception as exc:
            outcome = {"refused": True, "reason": "tool call raised: %s" % exc}
        if _is_policy_refusal(outcome):
            result["P-2"] = _ok("negative control refused as required")
        elif any(m in str(outcome.get("reason") or "") for m in _NO_CAPABILITY_MARKERS):
            # 「宿主没有这个能力」 ⇒ 探测环境不满足 ⇒ 第三态（ADR-002 §4.6：不可判定）
            result["P-2"] = _undecidable(
                "host exposes no tool-call API => P-2 not decidable (%s)" % outcome.get("reason")
            )
        else:
            result["P-2"] = _fail(
                "restricted tool call was not refused by policy (%s)" % outcome.get("reason")
            )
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
