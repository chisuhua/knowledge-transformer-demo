"""L0–L6 共享层执行骨架：`effective_gate` / `LayerNorm` / 残差链（ADR-002 §一.2、§五.5；design.md D1–D4）。

- **D1**：`effective_gate` 是该层的**输入**（纯确定性层 L0/L4/L6 记 1.0 且 `gate_applicable=false`；
  含模型候选的层取该层候选调用的实测 Gate），由冻结输入确定性计算，**不是**上一层派生。
- **D2**：Gate 不足时仍保留 `layer_runs[layer]` 条目：`status="skipped_low_gate"` +
  `objects_added=[]` + `failure_code="gate_below_threshold"` + `capability_bitmap_bit=false`，
  不产生任何增量对象。
- **D3**：`layer_norm_report()` 统一 4 项通用契约（`type_contract` / `references_resolvable` /
  `hash_chain_recomputable` / `append_only`）+ 层特有项。
- **D4**：残差链完整 SHA-256（不截断）：
  `residual_chain_hash_{n+1} = sha256(canonical_json(prev) || canonical_json(object_ref))`，
  起点 `sha256(canonical_json({"input_manifest_hash": manifest_hash}))`。
"""
from __future__ import annotations

from typing import Any, Iterable

from unified_layer_poc.assess import StructuredInputError
from unified_layer_poc.canonical import canonical_json, sha256_hex, sha256_ref

LAYERS = ("L0", "L1", "L2", "L3", "L4", "L5", "L6")

#: PoC 阈值策略（ADR-002 §一.5）：完整编译能力位 `bit=true` 的最低 Gate。
GATE_THRESHOLDS = {
    "L0": 1.0, "L1": 0.3, "L2": 0.5, "L3": 0.5,
    "L4": 0.5, "L5": 0.5, "L6": 0.5,
}

#: 纯确定性层（无模型候选 ⇒ 无 Gate 门）。
PURE_DETERMINISTIC_LAYERS = frozenset({"L0", "L4", "L6"})

GENERIC_CHECKS = (
    "type_contract", "references_resolvable", "hash_chain_recomputable", "append_only",
)

LAYER_SPECIFIC_CHECKS = {
    "L1": ("anchor_span_schema",),
    "L2": ("no_same_as_assertion",),
    "L3": ("rule_signature_and_premise_types", "no_kernel_only_writes"),
    "L4": ("operator_whitelist_and_required_fields",),
    "L5": ("no_model_written_authority_fields",),
    "L6": ("envelope_structure_and_hash_domain",),
}


def start_residual_chain(input_manifest_hash: str) -> str:
    """D4 起点：`sha256(canonical_json({"input_manifest_hash": <manifest 哈希>}))`（完整 64 hex）。"""
    return sha256_hex(canonical_json({"input_manifest_hash": input_manifest_hash}))


def append_to_residual(prev_hash: str, object_ref: dict) -> str:
    """D4 单步追加：两段规范 JSON 字节直接拼接后 SHA-256（完整 64 hex）。"""
    return sha256_hex(canonical_json(prev_hash) + canonical_json(object_ref))


def compute_effective_gate(layer: str, frozen_inputs: dict | None = None) -> dict:
    """D1：从冻结输入取该层 `effective_gate`（纯确定性层恒 1.0 / `gate_applicable=false`）。"""
    if layer not in LAYERS:
        raise StructuredInputError("unknown_layer", f"未知层: {layer}")
    if layer in PURE_DETERMINISTIC_LAYERS:
        return {"effective_gate": 1.0, "gate_applicable": False}
    if not isinstance(frozen_inputs, dict):
        raise StructuredInputError("missing_effective_gate", f"{layer} 缺冻结 Gate 输入")
    gates = frozen_inputs.get("layer_gates")
    if isinstance(gates, dict) and layer in gates:
        gate = gates[layer]
    elif layer in frozen_inputs:
        gate = frozen_inputs[layer]
    else:
        raise StructuredInputError("missing_effective_gate", f"{layer} 缺冻结 Gate 输入")
    if isinstance(gate, bool) or not isinstance(gate, (int, float)):
        raise StructuredInputError("invalid_effective_gate", f"{layer} Gate 非数值: {gate!r}")
    return {"effective_gate": float(gate), "gate_applicable": True}


def _objects_typed(objects: Any) -> bool:
    if not isinstance(objects, list):
        return False
    for ref in objects:
        if not isinstance(ref, dict):
            return False
        if not all(isinstance(ref.get(k), str) and ref.get(k) for k in
                   ("kind", "id", "content_hash", "provenance")):
            return False
    return True


def _recompute_chain(parent: Any, objects: list) -> str | None:
    if not isinstance(parent, str) or len(parent) != 64:
        return None
    cur = parent
    for ref in objects:
        cur = append_to_residual(cur, ref)
    return cur


def _layer_specific_checks(layer: str, delta: dict, objects: list) -> dict:
    def check(ok: bool) -> dict:
        return {"passed": bool(ok)}

    if layer == "L1":
        ok = (not delta.get("anchor_errors")
              and all(bool(o.get("provenance")) and bool(o.get("content_hash")) for o in objects))
        return {"anchor_span_schema": check(ok)}
    if layer == "L2":
        return {"no_same_as_assertion": check(not delta.get("same_as_assertions"))}
    if layer == "L3":
        return {
            "rule_signature_and_premise_types": check(not delta.get("rule_signature_errors")),
            "no_kernel_only_writes": check(not delta.get("kernel_only_writes")),
        }
    if layer == "L4":
        return {"operator_whitelist_and_required_fields": check(
            not delta.get("invalid_operators") and not delta.get("missing_required_fields"))}
    if layer == "L5":
        return {"no_model_written_authority_fields": check(
            not delta.get("model_written_authority_fields"))}
    if layer == "L6":
        return {"envelope_structure_and_hash_domain": check(
            not delta.get("envelope_missing_keys") and not delta.get("telemetry_in_hash_domain"))}
    return {}


def layer_norm_report(layer: str, delta: dict, context: dict | None = None) -> dict:
    """D3：4 项通用契约 + 层特有项（结构化、确定性）。"""
    if layer not in LAYERS:
        raise StructuredInputError("unknown_layer", f"未知层: {layer}")
    delta = delta if isinstance(delta, dict) else {}
    objects = delta.get("objects_added", [])
    available = set(delta.get("available_ids") or [])
    references = list(delta.get("references") or [])

    checks: dict[str, dict] = {
        "type_contract": {"passed": _objects_typed(objects)},
        "references_resolvable": {
            "passed": set(references) <= (available | {o.get("id") for o in objects
                                                        if isinstance(o, dict)})
        },
        "hash_chain_recomputable": {
            "passed": _recompute_chain(
                delta.get("parent_residual_chain_hash"), objects) == delta.get("residual_chain_hash")
        },
        "append_only": {"passed": not delta.get("mutated_existing")},
    }
    checks.update(_layer_specific_checks(layer, delta, objects))
    return {"layer": layer, "checks": checks,
            "passed": all(bool(c.get("passed")) for c in checks.values())}


class LayerRunner:
    """共享层执行器骨架（保留 skipped 条目；残差链可复算）。"""

    def __init__(self, *, input_manifest_hash: str = "sha256:" + "0" * 64) -> None:
        self.input_manifest_hash = input_manifest_hash

    def _start_chain(self) -> str:
        return start_residual_chain(self.input_manifest_hash)

    def layer_norm_report(self, *, layer: str, delta: dict, context: dict | None = None) -> dict:
        return layer_norm_report(layer, delta, context)

    def run_layer(
        self,
        *,
        layer: str,
        effective_gate: float,
        gate_applicable: bool | None = None,
        objects_added: Iterable[dict] | None = None,
        delta: dict | None = None,
        context: dict | None = None,
        parent_residual_chain_hash: str | None = None,
    ) -> dict:
        if layer not in LAYERS:
            raise StructuredInputError("unknown_layer", f"未知层: {layer}")
        if gate_applicable is None:
            gate_applicable = layer not in PURE_DETERMINISTIC_LAYERS
        parent = parent_residual_chain_hash or self._start_chain()
        objects = [dict(o) for o in (objects_added or [])]

        if effective_gate < GATE_THRESHOLDS[layer]:
            return {
                "layer": layer,
                "effective_gate": float(effective_gate),
                "gate_applicable": bool(gate_applicable),
                "status": "skipped_low_gate",
                "objects_added": [],
                "capability_bitmap_bit": False,
                "parent_residual_chain_hash": parent,
                "residual_chain_hash": parent,
                "layer_norm_report_hash": None,
                "failure_code": "gate_below_threshold",
            }

        chain = parent
        for ref in objects:
            chain = append_to_residual(chain, ref)
        norm_delta = dict(delta) if isinstance(delta, dict) else {}
        norm_delta.setdefault("objects_added", objects)
        norm_delta.setdefault("parent_residual_chain_hash", parent)
        norm_delta.setdefault("residual_chain_hash", chain)
        norm = layer_norm_report(layer, norm_delta, context)
        norm_hash = sha256_ref(canonical_json(norm))
        failed = sorted(name for name, c in norm["checks"].items() if not c.get("passed"))
        return {
            "layer": layer,
            "effective_gate": float(effective_gate),
            "gate_applicable": bool(gate_applicable),
            "status": "completed" if not failed else "failed",
            "objects_added": objects,
            "capability_bitmap_bit": not failed,
            "parent_residual_chain_hash": parent,
            "residual_chain_hash": chain,
            "layer_norm_report_hash": norm_hash,
            "failure_code": None if not failed else "layer_norm_failed:" + failed[0],
        }


def capability_bitmap(layer_runs: Iterable[dict]) -> dict[str, bool]:
    """七位能力位图（缺层记 false）。"""
    bits = {layer: False for layer in LAYERS}
    for entry in layer_runs:
        layer = entry.get("layer")
        if layer in bits:
            bits[layer] = bool(entry.get("capability_bitmap_bit"))
    return bits


def residual_append(layer_runs: Iterable[dict]) -> dict:
    """按层顺序取残差链（供报告/对账）。"""
    return {entry["layer"]: entry["residual_chain_hash"] for entry in layer_runs
            if entry.get("layer") in LAYERS}
