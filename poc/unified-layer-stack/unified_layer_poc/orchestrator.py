"""编排器三件事（ADR-002 §6.2；ADR-003 §五；design.md D6/D8/D9；AC-4/AC-8）。

① `next_occurrence_slot()`：`assessment_occurrence_id` 槽位（D6 + D9 修正）——
   输入**必须含** `certificate_policy_hash`（策略不同 ⇒ occurrence 不同 ⇒ `usage_id` 不同）；
   `stage ∈ {pre_gate, post_materialization}`（物化改变图 ⇒ 新 occurrence）。
② `ConflictRegistry`：D8 —— **登记时**沿支持前提闭包把冲突涉及的目标展开成
   `target_proposition_ids[]` 并冻结；运行期**不做**闭包展开；命中判定 = `target_id ∈ target_proposition_ids`。
③ `pollution_verdict()`：`T = generated ∪ written ∪ read ∪ injected`（ADR-002 §7；design.md §5.8）；
   `T=∅ ⇒ clean`，`T≠∅ ⇒ hypothesis_draft`（即使提议从未被读取或回注）；`injected` 维度不可省。
   返回**可 JSON 序列化**的 dict（`T` 以排序后的哈希列表给出，供 `POLLUTION` matrix 落盘）。
"""
from __future__ import annotations

from typing import Any, Iterable

from unified_layer_poc.assess import StructuredInputError
from unified_layer_poc.canonical import canonical_json, sha256_hex, sha256_ref

OCCURRENCE_STAGES = ("pre_gate", "post_materialization")

MODE_ALLOWED_SOURCES = {
    "baseline": (),
    "kb_constrained": ("kb",),
    "world_assisted": ("world",),
    "hypothesis_draft": ("world", "proposals"),
}


def mode_allowed_sources(
    mode: str,
    *,
    kb_namespace: str | None = None,
    world_namespace: str | None = None,
    proposals_namespace: str = "proposals",
) -> list[str]:
    """模式/分支允许读取的命名空间集合（UL1 口径；访问适配器前置过滤用）。"""
    if mode not in MODE_ALLOWED_SOURCES:
        raise StructuredInputError("unknown_mode", f"未知模式: {mode}")
    kb = kb_namespace or "kb"
    world = world_namespace or "world"
    mapping = {
        "baseline": (),
        "kb_constrained": (kb,),
        "world_assisted": (world,),
        "hypothesis_draft": (world, proposals_namespace),
    }
    return list(mapping[mode])


def strip_telemetry(obj: Any) -> Any:
    """递归移除 `telemetry` 键（telemetry 不进任何哈希域）。不修改入参。"""
    if isinstance(obj, dict):
        return {k: strip_telemetry(v) for k, v in obj.items() if k != "telemetry"}
    if isinstance(obj, list):
        return [strip_telemetry(v) for v in obj]
    return obj


def envelope_without_telemetry_hash(envelope: dict) -> str:
    """排除 `telemetry` 后的 envelope 规范化完整 SHA-256。"""
    return sha256_ref(canonical_json(strip_telemetry(envelope)))


def usage_id(occurrence: str, world_ref: str, assessment_input_hash: str,
             result_hash: str) -> str:
    """usage 审计键（与 Store `put_if_absent` 同口径，单源可复算）。"""
    return sha256_ref(canonical_json({
        "assessment_occurrence_id": occurrence,
        "world_ref": world_ref,
        "assessment_input_hash": assessment_input_hash,
        "result_hash": result_hash,
    }))


def next_occurrence_slot(
    *,
    run_id: str,
    attempt_index: int,
    stage: str,
    target_id: str,
    proposition_id: str,
    bundle_hash: str,
    certificate_policy_hash: str,
) -> str:
    """生成 `assessment_occurrence_id`（32 hex 截断；输入含策略哈希）。"""
    if stage not in OCCURRENCE_STAGES:
        raise StructuredInputError("unsupported_occurrence_stage", f"非法 stage: {stage}")
    payload = {
        "run_id": run_id,
        "attempt_index": attempt_index,
        "stage": stage,
        "target_id": target_id,
        "proposition_id": proposition_id,
        "bundle_hash": bundle_hash,
        "certificate_policy_hash": certificate_policy_hash,
    }
    return sha256_hex(canonical_json(payload))[:32]


def _graph_nodes(graph: dict) -> dict[str, dict]:
    nodes = graph.get("nodes")
    if isinstance(nodes, dict):
        return {nid: node for nid, node in nodes.items() if isinstance(node, dict)}
    return {n.get("id"): n for n in (nodes or []) if isinstance(n, dict) and n.get("id")}


def _support_edges(graph: dict) -> list[dict]:
    g = graph.get("arguments_graph") if isinstance(graph.get("arguments_graph"), dict) else graph
    return [e for e in (g.get("support_edges") or g.get("edges") or [])
            if isinstance(e, dict) and e.get("type") in (None, "supports")]


def _premise_sources(node_id: str, nodes: dict[str, dict], edges: list[dict]) -> list[str]:
    node = nodes.get(node_id) or {}
    if node.get("premises"):
        return list(node["premises"])
    return [e.get("from") for e in edges if e.get("to") == node_id and e.get("from")]


def _support_closure(node_id: str, nodes: dict[str, dict], edges: list[dict]) -> set[str]:
    seen: set[str] = set()
    stack = [node_id]
    while stack:
        cur = stack.pop()
        if cur in seen:
            continue
        seen.add(cur)
        stack.extend(_premise_sources(cur, nodes, edges))
    return seen


class ConflictRegistry:
    """D8：冲突登记（登记时展开目标闭包并冻结；运行期只做成员判定）。"""

    def __init__(self) -> None:
        self._records: dict[str, dict] = {}

    def register(
        self,
        *,
        conflict_id: str,
        world_ref: str,
        target_claim_ids: Iterable[str],
        graph: dict | None = None,
    ) -> dict:
        targets = set(str(c) for c in target_claim_ids)
        if graph is not None:
            nodes = _graph_nodes(graph)
            edges = _support_edges(graph)
            expanded = {
                nid for nid in nodes
                if _support_closure(nid, nodes, edges) & targets
            }
            targets |= expanded
        record = {
            "conflict_id": conflict_id,
            "world_ref": world_ref,
            "target_proposition_ids": sorted(targets),
        }
        self._records[conflict_id] = record
        return dict(record)

    def targets(self, conflict_id: str) -> list[str]:
        if conflict_id not in self._records:
            raise KeyError(conflict_id)
        return list(self._records[conflict_id]["target_proposition_ids"])

    def hits(self, target_id: str) -> bool:
        return any(target_id in rec["target_proposition_ids"]
                   for rec in self._records.values())

    def records(self) -> list[dict]:
        return [dict(self._records[k]) for k in sorted(self._records)]


def pollution_verdict(
    *,
    generated: Iterable[str] = (),
    written: Iterable[str] = (),
    read: Iterable[str] = (),
    injected: Iterable[str] = (),
) -> dict:
    """`T = generated ∪ written ∪ read ∪ injected` 的污染判定（可 JSON 序列化）。"""
    sets = {
        "generated": sorted(set(generated)),
        "written": sorted(set(written)),
        "read": sorted(set(read)),
        "injected": sorted(set(injected)),
    }
    t_hashes = sorted(set().union(*[set(v) for v in sets.values()]))
    dirty = bool(t_hashes)
    return {
        "T": t_hashes,
        "T_sets": sets,
        "branch_kind": "hypothesis_draft" if dirty else "clean",
        "contains_unreviewed_proposal": dirty,
    }
