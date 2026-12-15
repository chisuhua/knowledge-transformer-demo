"""`backend_id` → 适配器工厂。

⚠️ 声明机制（ADR-002 §5）：`backend` 由调用方在启动参数上显式声明；**非法值启动即
失败**，不得静默回默认；未声明 ⇒ 取默认（`host-session`）。
"""
from __future__ import annotations

from kernel.backends.host_session.adapter import HostSessionBackend
from kernel.backends.llm_api.adapter import LlmApiBackend

#: 默认执行后端（ADR-002 §1：宿主 OpenCode 会话）
DEFAULT_BACKEND = "host-session"

_FACTORIES = {
    "host-session": HostSessionBackend,
    "llm-api": LlmApiBackend,
}


def known_backends() -> list:
    """合法取值列表（供 CLI 的错误提示用）。"""
    return sorted(_FACTORIES)


def resolve_backend(backend_id: str | None, **kwargs):
    """解析后端；`None` ⇒ 默认；非法值 ⇒ `ValueError`（启动即失败）。

    `**kwargs` 透传给后端构造器（如 `llm-api` 的 `endpoint` / `provider` /
    `model`）；该后端不接受这些参数 ⇒ `ValueError`（不静默忽略）。
    """
    bid = backend_id or DEFAULT_BACKEND
    factory = _FACTORIES.get(bid)
    if factory is None:
        raise ValueError(f"非法 backend 取值 {bid!r}（合法：{known_backends()}）")
    if not kwargs:
        return factory()
    try:
        return factory(**kwargs)
    except TypeError as exc:
        raise ValueError(f"后端 {bid!r} 不接受这些参数：{exc}") from exc
