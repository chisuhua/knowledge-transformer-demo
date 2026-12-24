"""跨域桥接 `Bundle` / `BundleView` / `Report`（ADR-004 §三.1、§五；design.md D7）。

单向哈希链：冻结 Store 视图 → `KnowledgeConstraintBundle` → 角色/阶段可见 `BundleView`
→ prompt K2 块 → 模型输出候选图 → 确定性求值 → `DesignGroundingReport` → Gate。

- 三者各自有**封闭** JSON Schema（`additionalProperties: false`），字段清单唯一真源在
  `poc/unified-layer-stack/schema/`；本模块只做组装 + 绑定 + 校验，不发明第二份字段表。
- 必绑哈希（D7）：
  - `Bundle`：`source_snapshot_hash` / `world_snapshot_hash` / `rules_hash` /
    `view_version` / `registry_version` / `bundle_hash`
  - `BundleView`：`bundle_hash` / `allowed_namespaces_hash` / `role` / `phase` / `view_hash`
  - `Report`：`bundle_hash` / `graph_hash` / `assessment_input_hash` /
    `constraint_results_hash` / `report_hash`
- **不绑定**：`visible_context_hash`（属 `context`，不进 Report）；`telemetry`（任何哈希域外）。
  Report schema 顶层封闭 ⇒ 两者连字段都放不进去。
- **可见性过滤**（ADR-004 §五）：在读取/组装阶段完成，不先全量取闭包再过滤。
  条目的可见命名空间取 `entry["namespace"]`；**缺 namespace ⇒ 不可见**（fail-closed）。
  `rule_bindings` 按 `source_ref` 指向的可见 claim / world_ref 过滤。
- **输入顺序无关**：语义为集合的数组（claims / world_entries / rule_bindings /
  assessment_input_hash）先按规范 JSON 字节排序再绑定 ⇒ 同一逻辑输入同一哈希。
"""
from __future__ import annotations

import json
import pathlib
from typing import Any, Iterable

from jsonschema import Draft202012Validator

from unified_layer_poc.canonical import canonical_json, sha256_ref

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "schema"

SCHEMA_FILES = {
    "bundle": "bundle.schema.json",
    "bundle_view": "bundle_view.schema.json",
    "report": "design_grounding_report.schema.json",
}

_SCHEMA_CACHE: dict[str, dict] = {}
_VALIDATOR_CACHE: dict[str, Draft202012Validator] = {}


class BridgeSchemaError(Exception):
    """Bundle / BundleView / Report 违反封闭 schema（结构错误，不产出半成品）。"""


def _schema(name: str) -> dict:
    if name not in _SCHEMA_CACHE:
        path = SCHEMA_DIR / SCHEMA_FILES[name]
        _SCHEMA_CACHE[name] = json.loads(path.read_text(encoding="utf-8"))
    return _SCHEMA_CACHE[name]


def _validator(name: str) -> Draft202012Validator:
    if name not in _VALIDATOR_CACHE:
        _VALIDATOR_CACHE[name] = Draft202012Validator(_schema(name))
    return _VALIDATOR_CACHE[name]


def _validate(name: str, obj: dict) -> dict:
    errors = sorted(_validator(name).iter_errors(obj), key=lambda e: list(e.path))
    if errors:
        raise BridgeSchemaError("; ".join(
            f"{'/'.join(str(p) for p in e.path) or '<root>'}: {e.message}" for e in errors))
    return obj


def _sorted_records(records: Iterable[dict]) -> list[dict]:
    """语义为集合的记录数组 ⇒ 按规范 JSON 字节排序（不修改入参）。"""
    return sorted((dict(r) for r in records), key=canonical_json)


def _hash_body(body: dict) -> str:
    return sha256_ref(canonical_json(body))


def validate_bundle(bundle: dict) -> dict:
    return _validate("bundle", bundle)


def validate_bundle_view(view: dict) -> dict:
    return _validate("bundle_view", view)


def validate_report(report: dict) -> dict:
    return _validate("report", report)


def build_bundle(
    *,
    claims: Iterable[dict],
    world_entries: Iterable[dict],
    rule_bindings: Iterable[dict],
    view_version: int,
    registry_version: int,
    source_snapshot_hash: str | None = None,
    world_snapshot_hash: str | None = None,
    rules_hash: str | None = None,
) -> dict:
    """组装冻结 `KnowledgeConstraintBundle` 并绑定 `bundle_hash`。

    `source_snapshot_hash` / `world_snapshot_hash` / `rules_hash` 未显式给出时由
    对应内容的规范哈希导出（仍唯一、可复算）；显式给出时原样绑定。
    """
    claims_s = _sorted_records(claims)
    world_s = _sorted_records(world_entries)
    rules_s = _sorted_records(rule_bindings)
    body: dict[str, Any] = {
        "source_snapshot_hash": source_snapshot_hash or _hash_body(claims_s),
        "world_snapshot_hash": world_snapshot_hash or _hash_body(world_s),
        "rules_hash": rules_hash or _hash_body(rules_s),
        "view_version": view_version,
        "registry_version": registry_version,
        "claims": claims_s,
        "world_entries": world_s,
        "rule_bindings": rules_s,
    }
    bundle = dict(body, bundle_hash=_hash_body(body))
    return validate_bundle(bundle)


def _source_key(binding: dict) -> tuple[str, str] | None:
    src = binding.get("source_ref")
    if not isinstance(src, dict):
        return None
    if "claim_id" in src:
        return ("claim_id", src["claim_id"])
    if "world_ref" in src:
        return ("world_ref", src["world_ref"])
    return None


def build_bundle_view(
    bundle: dict,
    *,
    allowed_namespaces: Iterable[str],
    role: str,
    phase: str,
) -> dict:
    """按 `allowed_namespaces` 过滤出角色/阶段可见的 `BundleView`（fail-closed）。

    - claim / world 条目：`entry["namespace"] ∈ allowed_namespaces` 才可见；缺 namespace ⇒ 不可见。
    - rule_binding：其 `source_ref` 指向的 claim / world_ref 可见才可见。
    """
    validate_bundle(bundle)
    namespaces = sorted(set(allowed_namespaces))
    allowed = set(namespaces)

    claims = [c for c in bundle["claims"] if c.get("namespace") in allowed]
    world_entries = [w for w in bundle["world_entries"] if w.get("namespace") in allowed]
    visible_claims = {c.get("claim_id") for c in claims}
    visible_world = {w.get("world_ref") for w in world_entries}

    rule_bindings = []
    for binding in bundle["rule_bindings"]:
        key = _source_key(binding)
        if key is None:
            continue
        kind, ident = key
        if (kind == "claim_id" and ident in visible_claims) or (
            kind == "world_ref" and ident in visible_world
        ):
            rule_bindings.append(binding)

    body: dict[str, Any] = {
        "bundle_hash": bundle["bundle_hash"],
        "allowed_namespaces_hash": _hash_body(namespaces),
        "role": role,
        "phase": phase,
        "view_version": bundle["view_version"],
        "registry_version": bundle["registry_version"],
        "claims": _sorted_records(claims),
        "world_entries": _sorted_records(world_entries),
        "rule_bindings": _sorted_records(rule_bindings),
    }
    view = dict(body, view_hash=_hash_body(body))
    return validate_bundle_view(view)


def build_report(
    bundle: dict,
    *,
    graph_hash: str,
    assessment_input_hashes: Iterable[str] | None = None,
    constraint_results: Iterable[dict] | None = None,
) -> dict:
    """组装 `DesignGroundingReport`（确定性求值回执，禁模型编写）。

    不绑定 `visible_context_hash` / `telemetry`（D7）；schema 顶层封闭保证二者不可塞入。
    """
    validate_bundle(bundle)
    body: dict[str, Any] = {
        "bundle_hash": bundle["bundle_hash"],
        "graph_hash": graph_hash,
        "assessment_input_hash": sorted(assessment_input_hashes or []),
        "constraint_results_hash": _hash_body(_sorted_records(constraint_results or [])),
    }
    report = dict(body, report_hash=_hash_body(body))
    return validate_report(report)
