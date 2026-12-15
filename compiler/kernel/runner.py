"""一次 run 的编排（ADR-002 §5：降级可见 + 两级失败分流）。

- 后端在 run 级**不可变**；`run_started` 只出现一次，记**生效后端**。
- 降级只发生在 run 开始前（探测阶段）⇒ 「发生过降级」由 **`capability_probe` 的 fail
  记录** + **`backend_source=default` 且生效后端 ≠ 默认后端** 两个事实联合表达
  （不写第二个后端取值）⇒ 降级路径不会触发「同一 run 两个后端取值」。
- 显式声明而后端探测不过 ⇒ **fail**（尊重调用方的意图，不代其改）；未声明（取默认）
  而探测不过 ⇒ **显式**降级到备用实现，且降级在返回值里可见（不得静默回退）。
"""
from __future__ import annotations

import pathlib
from dataclasses import dataclass, field

from kernel.backends.registry import DEFAULT_BACKEND, resolve_backend
from kernel.ledger import (
    EVENT_CAPABILITY_PROBE,
    EVENT_MODEL_CALLED,
    EVENT_RUN_STARTED,
    Ledger,
)
from kernel.probe import fatal_failures, probe_capabilities

#: 探测不过时的降级目标（备用实现）
FALLBACK_BACKEND = "llm-api"


@dataclass
class RunOptions:
    """一次 run 的启动参数。"""

    ledger_path: pathlib.Path
    backend: str | None = None
    backend_source: str = "default"
    run_id: str = "run-1"
    fragments: list = field(default_factory=list)


def run(options: RunOptions) -> dict:
    """跑一次 run；返回 `{events, backend, backend_source, degraded, failed, reason?}`。"""
    ledger = Ledger(options.ledger_path, run_id=options.run_id)
    declared = options.backend
    source = "explicit" if declared else "default"
    backend = resolve_backend(declared)
    probes = probe_capabilities(backend)
    fatal = fatal_failures(probes)
    # ⚠️ 探测事件**不写行级后端标识**：被探测的后端记在 payload 里 ⇒ 一个 run 里
    # 只存在**一个**后端取值（生效后端）⇒ 降级路径不会触发「同一 run 两个取值」。
    if fatal:
        ledger.append(
            EVENT_CAPABILITY_PROBE,
            payload={"result": "fail", "probed_backend": backend.backend_id,
                     "fatal": fatal, "detail": {k: probes[k] for k in sorted(probes)}},
        )
        if declared:
            return {"events": ledger.events(), "backend": backend.backend_id,
                    "backend_source": source, "degraded": False, "failed": True,
                    "reason": "声明的后端未通过能力探测：%s" % ",".join(fatal)}
        backend = resolve_backend(FALLBACK_BACKEND)
    else:
        ledger.append(
            EVENT_CAPABILITY_PROBE,
            payload={"result": "pass", "probed_backend": backend.backend_id,
                     "detail": {k: probes[k] for k in sorted(probes)}},
        )
    ledger.append(EVENT_RUN_STARTED, backend=backend.backend_id,
                  backend_source=source, payload={})
    session = backend.start_session()
    session.feed(options.fragments)
    provider, model = session.observe_provider_model()
    ledger.append(
        EVENT_MODEL_CALLED,
        backend=backend.backend_id,
        payload={"session_id": session.session_id, "provider": provider, "model": model},
    )
    return {
        "events": ledger.events(),
        "backend": backend.backend_id,
        "backend_source": source,
        "degraded": bool(fatal) and source == "default",
        "failed": False,
    }
