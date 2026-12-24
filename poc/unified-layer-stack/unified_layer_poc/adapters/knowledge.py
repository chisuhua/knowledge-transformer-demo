"""knowledge 域子进程适配器（ADR-002 §五.3；ADR-004 §五；design.md D12）。

knowledge 域原实现无 CLI 入口 ⇒ 适配器用 `python3 -c <shim>` 在**独立子进程**里加载
`workflow-transformer/knowledge/{validate,project}.py` 并以**纯 JSON stdin/stdout** 对话
（图走 stdin，结果走 stdout）。本模块自身**不 import** 任何 knowledge 域模块。
"""
from __future__ import annotations

import json
import pathlib
import sys

from unified_layer_poc.adapters import base

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
DEFAULT_DOMAIN_DIR = REPO_ROOT / "workflow-transformer" / "knowledge"

#: 支持的 knowledge 域命令（validate 两档 + 三个纯投影入口）。
KNOWLEDGE_OPS = (
    "validate_graph",
    "validate_stage",
    "project_grounding_report",
    "project_answers",
    "project_all",
)

#: 子进程内的一次性 shim：只做 JSON 编解码与调用原实现，不复制任何判定式。
_KNOWLEDGE_SHIM = r"""
import json, sys
domain, op = sys.argv[1], sys.argv[2]
sys.path.insert(0, domain)
if op in ("validate_graph", "validate_stage"):
    import validate as mod
    graph = json.load(sys.stdin)
    rep = mod.validate_graph(graph) if op == "validate_graph" else mod.validate_stage(graph, sys.argv[3])
    def rows(level):
        return [{"section": s, "message": m} for l, s, m in rep.items if l == level]
    out = {
        "op": op,
        "failed": len(rows("FAIL")),
        "warned": len(rows("WARN")),
        "failures": rows("FAIL"),
        "warns": rows("WARN"),
    }
    sys.stdout.write(json.dumps(out, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    sys.exit(1 if out["failed"] else 0)
elif op in ("project_grounding_report", "project_answers", "project_all"):
    import project as mod
    graph = json.load(sys.stdin)
    fn = {
        "project_grounding_report": mod.project_grounding_report,
        "project_answers": mod.project_answers,
        "project_all": mod.project_all,
    }[op]
    out = fn(graph)
    sys.stdout.write(json.dumps(out, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
else:
    sys.stderr.write("unknown knowledge op: %s\n" % op)
    sys.exit(2)
"""


class KnowledgeAdapter:
    """包装 knowledge 域原生命令（JSON stdin → JSON stdout，独立子进程）。"""

    def __init__(self, domain_dir: str | pathlib.Path | None = None) -> None:
        self.domain_dir = pathlib.Path(domain_dir) if domain_dir else DEFAULT_DOMAIN_DIR

    def command(self, op: str, *args: str) -> list[str]:
        if op not in KNOWLEDGE_OPS:
            raise ValueError(f"unknown knowledge op: {op!r}")
        return [sys.executable, "-c", _KNOWLEDGE_SHIM, str(self.domain_dir), op, *args]

    def run(self, op: str, graph: dict, *, stage: str | None = None,
            timeout: float = base.DEFAULT_TIMEOUT,
            limit: int = base.DEFAULT_OUTPUT_LIMIT) -> dict:
        extra_args: tuple[str, ...] = ()
        if op == "validate_stage":
            if not stage:
                raise ValueError("validate_stage requires stage")
            extra_args = (stage,)
        res = base.run(
            self.command(op, *extra_args),
            timeout=timeout,
            limit=limit,
            stdin=json.dumps(graph, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
            parse_json=True,
        )
        summary = {
            "operation": op,
            "returncode": res.returncode,
            "failure_code": res.failure_code,
            "ok": res.failure_code is None,
            "payload": res.payload,
        }
        summary.update(base.output_hashes(res.stdout, res.stderr))
        return summary
