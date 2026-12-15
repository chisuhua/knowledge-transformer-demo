"""一次 run 的编排（ADR-002 §5：降级可见 + 两级失败分流）。

- 后端在 run 级**不可变**；`run_started` 只出现一次，记**生效后端**。
- 降级只发生在 run 开始前（探测阶段）⇒ 「发生过降级」由 **`capability_probe` 的 fail
  记录** + **`backend_source=default` 且生效后端 ≠ 默认后端** 两个事实联合表达
  （不写第二个后端取值）⇒ 降级路径不会触发「同一 run 两个后端取值」。
- 显式声明而后端探测不过 ⇒ **fail**（尊重调用方的意图，不代其改）；未声明（取默认）
  而探测不过 ⇒ **显式**降级到备用实现，且降级在返回值里可见（不得静默回退）。
"""
from __future__ import annotations

import hashlib
import pathlib
from dataclasses import dataclass, field

from kernel.backends.registry import DEFAULT_BACKEND, resolve_backend
from kernel.errors import KernelError
from kernel.ledger import (
    EVENT_CAPABILITY_PROBE,
    EVENT_MODEL_CALLED,
    EVENT_RUN_STARTED,
    Ledger,
)
from kernel.probe import fatal_failures, probe_capabilities

#: 探测不过时的降级目标（备用实现）
FALLBACK_BACKEND = "llm-api"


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
    backend_source: str = "default"
    run_id: str = "run-1"
    fragments: list = field(default_factory=list)
    #: 透传给后端构造器的参数（如 llm-api 的 endpoint / provider / model）
    backend_kwargs: dict = field(default_factory=dict)


def run(options: RunOptions) -> dict:
    """跑一次 run；返回 `{events, backend, backend_source, degraded, failed, reason?}`。"""
    ledger = Ledger(options.ledger_path, run_id=options.run_id)
    declared = options.backend
    source = "explicit" if declared else "default"
    backend = (resolve_backend(declared, **options.backend_kwargs)
               if options.backend_kwargs else resolve_backend(declared))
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
            return {"events": ledger.events(), "backend": backend.backend_id,
                    "backend_source": source, "degraded": False, "failed": True,
                    "reason": "声明的后端未通过能力探测：%s" % ",".join(fatal)}
        backend = (resolve_backend(FALLBACK_BACKEND, **options.backend_kwargs)
                   if options.backend_kwargs else resolve_backend(FALLBACK_BACKEND))
    else:
        ledger.append(
            EVENT_CAPABILITY_PROBE,
            payload={"result": probe_result(probes), "probed_backend": backend.backend_id,
                     "detail": _probe_detail(backend, probes)},
        )
    ledger.append(EVENT_RUN_STARTED, backend=backend.backend_id,
                  backend_source=source, payload={})
    session = backend.start_session()
    session.feed(options.fragments)
    provider, model = session.observe_provider_model()
    # ⚠️ 只在**真实取回 patch 之后**才落 `model_called`（不得记入未发生的调用）
    patch_text = session.collect_patch()
    ledger.append(
        EVENT_MODEL_CALLED,
        backend=backend.backend_id,
        payload={
            "session_id": session.session_id, "provider": provider, "model": model,
            "raw_output_hash": "sha256:" + hashlib.sha256(
                patch_text.encode("utf-8")).hexdigest(),
        },
    )
    return {
        "events": ledger.events(),
        "backend": backend.backend_id,
        "backend_source": source,
        "degraded": bool(fatal) and source == "default",
        "failed": False,
        "patch": patch_text,
    }


def main(argv=None) -> int:
    """runner CLI（`python3 -m kernel.runner --ledger <path> ...`）。"""
    import argparse
    import json
    import sys

    parser = argparse.ArgumentParser(prog="kernel.runner", description="执行一次 run（ADR-002 §5）")
    parser.add_argument("--ledger", required=True, help="events.jsonl 的落点")
    parser.add_argument("--run-id", default="run-1")
    parser.add_argument("--backend", default=None, help="host-session | llm-api（省略 ⇒ 默认）")
    parser.add_argument("--fragments", default="[]", help="投喂片段（JSON 数组）")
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
        result = run(RunOptions(ledger_path=pathlib.Path(args.ledger), backend=args.backend,
                                run_id=args.run_id, fragments=fragments,
                                backend_kwargs=backend_kwargs))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except KernelError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    summary = {k: result.get(k) for k in ("backend", "backend_source", "degraded", "failed")}
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
    if result.get("failed"):
        print(result.get("reason", ""), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
