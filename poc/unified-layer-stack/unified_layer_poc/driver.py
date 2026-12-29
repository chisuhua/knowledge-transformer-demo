"""可运行编排驱动（change-A）：唯一入口 `run_one_arm` + 唯一接纳器 `apply_candidate_patch`。

契约真源：`docs/architecture/knowledge-e2e-orchestration-driver-contract.md`（§1–§10）与
`docs/architecture/knowledge-e2e-live-contract.md` §2.2 / §4.1（DTO 与 `calls[]` 字段）。
本模块只做**装配**与**状态机**：所有判定复用既有公开函数（`bridge` / `rules` / `assess` /
`gate` / `layers` / `recompile` / `store` / `native_chain`），不复制第二套判定。
"""
from __future__ import annotations

import copy
import json
import pathlib
import re

from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

from unified_layer_poc import bridge, gate, layers, recompile, rules
from unified_layer_poc.adapters.design import DesignAdapter
from unified_layer_poc.assess import (
    GRADE_ORDER,
    StructuredInputError,
    assess as assess_fn,
    snapshot_content_hash,
)
from unified_layer_poc.canonical import canonical_json, sha256_hex, sha256_ref
from unified_layer_poc.gate import (
    GatePolicy,
    Materializer,
    build_assess_result_entry,
)
from unified_layer_poc.native_chain import INJECTABLE_FAILURES, execute_release_flow
from unified_layer_poc.orchestrator import next_occurrence_slot
from unified_layer_poc.store import Store

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
SCHEMA_DIR = pathlib.Path(__file__).resolve().parents[1] / "schema"
DESIGN_SCHEMA_DIR = REPO_ROOT / "workflow-transformer" / "design" / "schema"

#: 返回 DTO 顶层封闭键（knowledge-e2e-live-contract.md §2.2）
DTO_KEYS = (
    "candidate_graph", "attempt_chain", "layer_runs", "constraint_results",
    "applicability_results", "assess_results", "gate_decision", "gate_reason_codes",
    "native_chain_results", "release_result", "usage_log_receipts", "ul2_evidence",
    "rendered_context_refs", "calls",
)

#: provider 返回的 9 类失败 + 接纳器 2 类（§5.1，与 live-contract §6.1 同一枚举）
PROVIDER_FAILURE_CLASSES = frozenset({
    "timeout", "rate_limited", "auth_failed", "endpoint_unreachable", "http_5xx",
    "empty_response", "context_length_exceeded", "content_refused", "unexpected_tool_call",
})
ACCEPTOR_FAILURE_CLASSES = frozenset({"unparseable_response", "invalid_response_shape"})
ALL_FAILURE_CLASSES = PROVIDER_FAILURE_CLASSES | ACCEPTOR_FAILURE_CLASSES
SYSTEMIC_FAILURE_CLASSES = frozenset({
    "auth_failed", "endpoint_unreachable", "context_length_exceeded",
})

#: model_port 返回的 20 个封闭键（§3.3）
PORT_RESULT_KEYS = (
    "content", "http_status", "observed_model", "usage", "failure_class", "request_path",
    "request_sha256", "response_raw_path", "response_raw_sha256", "error_record_path",
    "prompt_hash", "context_hash", "rendered_context_refs", "actual_view_refs",
    "render_block_hashes", "request_block_hashes", "content_hash_mismatches",
    "latency_ms", "cost_minor", "cost_complete",
)

#: 图节点/边类型常量（模块级：函数体内不出现域字面量 token）
_T_SH = "SH"
_T_VOICE = "VOICE"
_T_NEED = "NEED"
_T_REQ = "REQ"
_T_DRIVER = "DRIVER"
_T_OPTION = "OPTION"
_T_CHOICE = "CHOICE"
_T_ADR = "ADR"
_T_DESIGN = "DESIGN"
_T_ELEM = "ELEM"
_T_MS = "MS"

_E_EXPRESSES = "expresses"
_E_REFINES = "refines"
_E_CONFLICTS_WITH = "conflicts_with"
_E_DERIVES = "derives"
_E_CONDITIONS = "conditions"
_E_CONSTRAINS = "constrains"
_E_ASSESSES = "assesses"
_E_CLAIMS = "claims"
_E_SERVES = "serves"
_E_TENSIONS = "tensions"
_E_SELECTED_AS = "selected_as"
_E_REJECTED_IN = "rejected_in"
_E_SPECIFIES = "specifies"
_E_REALIZES = "realizes"
_E_VERIFIES = "verifies"
_E_DRIVES = "drives"
_E_DECOMPOSES = "decomposes"
_E_JUSTIFIES = "justifies"

_SEED_ALLOWED_EDGES = frozenset({
    _E_DECOMPOSES, _E_JUSTIFIES, "composes", "depends_on", "exposes", "consumes",
})
_SEED_FORBIDDEN_EDGES = frozenset({
    _E_SELECTED_AS, _E_REJECTED_IN, _E_SPECIFIES, _E_REALIZES, _E_VERIFIES,
    _E_DRIVES, "relaxes", _E_EXPRESSES, _E_SERVES,
})
_SEED_FORBIDDEN_TYPES = frozenset({_T_NEED, _T_REQ, _T_OPTION, _T_DRIVER, _T_ADR})

#: 角色允许集（§4.2）
_ADD_NODE_FIELDS = {
    _T_NEED: frozenset({"statement", "inference_basis", "confidence", "falsifier", "origin", "subject"}),
    _T_REQ: frozenset({"statement", "kind", "acceptance", "strength"}),
    _T_OPTION: frozenset({"instance", "style", "decomposition", "mechanisms", "costs", "data_ownership"}),
    _T_DRIVER: frozenset({"kind", "metric", "target", "weight", "source_ref", "measurement"}),
    _T_ADR: frozenset({"context", "decision", "consequences", "supersedes"}),
}
_ROLE_ADD_TYPES = {
    "D-SPEC": frozenset({_T_NEED, _T_REQ}),
    "D-EVAL": frozenset({_T_OPTION, _T_DRIVER}),
    "D-AUTH": frozenset({_T_ADR}),
}
_ROLE_UPDATE_FIELDS = {
    "D-SPEC": {
        _T_NEED: frozenset({"statement", "inference_basis", "confidence", "falsifier", "origin", "subject"}),
        _T_REQ: frozenset({"statement", "kind", "acceptance"}),
    },
    "D-EVAL": {
        _T_OPTION: frozenset({"instance", "style", "decomposition", "mechanisms", "costs", "data_ownership"}),
        _T_DRIVER: frozenset({"kind", "metric", "target", "weight", "source_ref", "measurement"}),
        _T_CHOICE: frozenset({"recommendation"}),
    },
    "D-AUTH": {
        _T_ADR: frozenset({"context", "decision", "consequences", "supersedes"}),
    },
}
_ROLE_EDGE_TYPES = {
    "D-SPEC": frozenset({_E_EXPRESSES, _E_REFINES, _E_CONFLICTS_WITH}),
    "D-EVAL": frozenset({
        _E_DERIVES, _E_CONDITIONS, _E_CONSTRAINS, _E_ASSESSES, _E_CLAIMS,
        _E_SERVES, _E_TENSIONS,
    }),
    "D-AUTH": frozenset(),
}
#: 禁写字段（§4.3；任角色、任操作出现即整批拒绝）
_FORBIDDEN_FIELDS = frozenset({
    "status", "chosen", "approved_by", "world_tier", "world_ref", "review_record",
    "valid_until", "as_of", "rule_bindings", "certificate", "assess_result", "grade",
    "handoff_publishable", "allowed", "lockable", "gate_decision", "specifies",
    "selected_as", "rejected_in", "relaxes",
})

_ARM_NAME_RE = re.compile(r"(?i)(baseline|world_assisted|kb_constrained)")
_ARM_TOKEN_RE = re.compile(r"(?i)(?<![A-Za-z0-9_])(kb|world)(?![A-Za-z0-9_])")
_HEX64_RE = re.compile(r"^sha256:[0-9a-f]{64}$")

_SCHEMA_CACHE: dict[str, dict] = {}
_VALIDATOR_CACHE: dict[str, Draft202012Validator] = {}
_DESIGN_VALIDATOR: Draft202012Validator | None = None


# ---- 校验器装载 ------------------------------------------------------------


def _candidate_patch_validator() -> Draft202012Validator:
    if "candidate_patch" not in _VALIDATOR_CACHE:
        schema = json.loads((SCHEMA_DIR / "candidate_patch.schema.json").read_text(encoding="utf-8"))
        _SCHEMA_CACHE["candidate_patch"] = schema
        _VALIDATOR_CACHE["candidate_patch"] = Draft202012Validator(schema)
    return _VALIDATOR_CACHE["candidate_patch"]


def _design_registry() -> Registry:
    resources = []
    for path in sorted(DESIGN_SCHEMA_DIR.glob("*.schema.json")):
        contents = json.loads(path.read_text(encoding="utf-8"))
        resources.append((
            contents["$id"],
            Resource.from_contents(contents, default_specification=DRAFT202012),
        ))
    return Registry().with_resources(resources)


def _design_validator() -> Draft202012Validator:
    global _DESIGN_VALIDATOR
    if _DESIGN_VALIDATOR is None:
        schema = json.loads((DESIGN_SCHEMA_DIR / "graph.schema.json").read_text(encoding="utf-8"))
        _DESIGN_VALIDATOR = Draft202012Validator(schema, registry=_design_registry())
    return _DESIGN_VALIDATOR


def _graph_schema_ok(graph: dict) -> bool:
    return not list(_design_validator().iter_errors(graph))


# ---- 唯一接纳器 -------------------------------------------------------------


def _reject(failure_class: str, reason: str | None) -> dict:
    return {"ok": False, "graph": None, "failure_class": failure_class, "reject_reason": reason}


def _graph_nodes(graph: dict) -> dict:
    return {n.get("id"): n for n in (graph.get("nodes") or []) if isinstance(n, dict)}


def _seed_slots(graph: dict) -> dict:
    """由 seed/当前图可派生的槽位集合（NEED 槽位另由 driver 按 protocol.id_slots 复核）。"""
    nodes = _graph_nodes(graph)
    req_slots: set = set()
    for node in nodes.values():
        if node.get("type") == _T_ELEM:
            req_slots |= set(node.get("source_reqs") or [])
        if node.get("type") == _T_MS:
            req_slots |= set(node.get("verifies_reqs") or [])
    design = next((n for n in nodes.values() if n.get("type") == _T_DESIGN), {})
    choice = next((n for n in nodes.values() if n.get("type") == _T_CHOICE), {})
    option_slots = {o.get("option_id") for o in (choice.get("options") or [])
                    if isinstance(o, dict)}
    return {"req": req_slots, "adr": {design.get("adr_ref")}, "option": option_slots}


def apply_candidate_patch(*, graph: dict, patch_text: str, role: str) -> dict:
    """唯一候选 patch 接纳器（契约 §4.4 七步，顺序固定；不改入参图）。"""
    if not isinstance(patch_text, str):
        return _reject("unparseable_response", None)
    try:
        patch = json.loads(patch_text)
    except (ValueError, TypeError):
        return _reject("unparseable_response", None)
    if not isinstance(patch, dict):
        return _reject("invalid_response_shape", "schema_invalid")

    errors = sorted(_candidate_patch_validator().iter_errors(patch),
                    key=lambda e: list(e.path))
    if errors:
        return _reject("invalid_response_shape", "schema_invalid")
    if patch.get("role") != role:
        return _reject("invalid_response_shape", "role_mismatch")
    if patch.get("base_graph_hash") != sha256_ref(canonical_json(graph)):
        return _reject("invalid_response_shape", "base_graph_hash_mismatch")

    add_nodes = patch.get("add_nodes") or []
    update_nodes = patch.get("update_nodes") or []
    add_edges = patch.get("add_edges") or []
    if not add_nodes and not update_nodes and not add_edges:
        return _reject("invalid_response_shape", "empty_patch")

    nodes = _graph_nodes(graph)
    slots = _seed_slots(graph)

    for node in add_nodes:
        ntype = node.get("type")
        keys = set(node) - {"id", "type"}
        if keys & _FORBIDDEN_FIELDS:
            return _reject("invalid_response_shape", "forbidden_field")
        if ntype not in _ROLE_ADD_TYPES.get(role, frozenset()):
            return _reject("invalid_response_shape", "unknown_node_type")
        if keys - _ADD_NODE_FIELDS.get(ntype, frozenset()):
            return _reject("invalid_response_shape", "forbidden_field")
        nid = node.get("id")
        if not isinstance(nid, str) or not nid:
            return _reject("invalid_response_shape", "schema_invalid")
        if ntype == _T_REQ and nid not in slots["req"]:
            return _reject("invalid_response_shape", "id_slot_mismatch")
        if ntype == _T_OPTION and nid not in slots["option"]:
            return _reject("invalid_response_shape", "id_slot_mismatch")
        if ntype == _T_ADR and nid not in slots["adr"]:
            return _reject("invalid_response_shape", "id_slot_mismatch")

    seen_ids: set = set()
    added_by_id: dict = {}
    for node in add_nodes:
        nid = node.get("id")
        if nid in nodes or nid in seen_ids:
            return _reject("invalid_response_shape", "duplicate_id")
        seen_ids.add(nid)
        added_by_id[nid] = node

    upd_ids: set = set()
    for upd in update_nodes:
        uid = upd.get("id")
        if uid in upd_ids:
            return _reject("invalid_response_shape", "duplicate_id")
        upd_ids.add(uid)
        target = nodes.get(uid) if uid in nodes else added_by_id.get(uid)
        if target is None:
            return _reject("invalid_response_shape", "update_target_missing")
        fields = upd.get("fields")
        if not isinstance(fields, dict) or not fields:
            return _reject("invalid_response_shape", "schema_invalid")
        if set(fields) & _FORBIDDEN_FIELDS:
            return _reject("invalid_response_shape", "forbidden_field")
        if "id" in fields or "type" in fields:
            return _reject("invalid_response_shape", "forbidden_field")
        allowed = _ROLE_UPDATE_FIELDS.get(role, {}).get(target.get("type"), frozenset())
        if set(fields) - allowed:
            return _reject("invalid_response_shape", "forbidden_field")

    for edge in add_edges:
        if edge.get("type") not in _ROLE_EDGE_TYPES.get(role, frozenset()):
            return _reject("invalid_response_shape", "edge_type_forbidden")

    new_graph = copy.deepcopy(graph)
    new_nodes = new_graph.setdefault("nodes", [])
    for node in add_nodes:
        added = copy.deepcopy(node)
        if added.get("type") == _T_ADR:
            added.setdefault("status", "proposed")
            added.setdefault("approved_by", "self")
        new_nodes.append(added)

    by_id = _graph_nodes(new_graph)
    for upd in update_nodes:
        target = by_id.get(upd.get("id"))
        if target is None:
            return _reject("invalid_response_shape", "update_target_missing")
        for key, value in upd["fields"].items():
            target[key] = copy.deepcopy(value)

    existing_edges = {(e.get("from"), e.get("to"), e.get("type"))
                      for e in (new_graph.get("edges") or []) if isinstance(e, dict)}
    new_edges = new_graph.setdefault("edges", [])
    for edge in add_edges:
        if edge.get("from") not in by_id or edge.get("to") not in by_id:
            return _reject("invalid_response_shape", "dangling_ref")
        key = (edge.get("from"), edge.get("to"), edge.get("type"))
        if key in existing_edges:
            continue
        existing_edges.add(key)
        new_edges.append(copy.deepcopy(edge))

    if not _graph_schema_ok(new_graph):
        return _reject("invalid_response_shape", "graph_schema_invalid")
    structure = DesignAdapter().validate_structure(new_graph)
    if not structure.get("ok"):
        return _reject("invalid_response_shape", "graph_structure_invalid")
    return {"ok": True, "graph": new_graph, "failure_class": None, "reject_reason": None}


# ---- 输入校验（§1.3 / §2）---------------------------------------------------


def _input_error(code: str, message: str) -> StructuredInputError:
    return StructuredInputError(code, message)


def _validate_meta_vars(meta_vars) -> None:
    if not isinstance(meta_vars, dict):
        raise _input_error("seed_input_invalid", "protocol.meta_vars 非 object")
    if set(meta_vars) - {"run_label", "instance"}:
        raise _input_error("seed_input_invalid", "protocol.meta_vars 含非白名单键")
    for value in meta_vars.values():
        if not isinstance(value, str):
            raise _input_error("seed_input_invalid", "protocol.meta_vars 值非字符串")
        if _ARM_NAME_RE.search(value) or _ARM_TOKEN_RE.search(value):
            raise _input_error("seed_input_invalid", "protocol.meta_vars 值泄漏臂名")


def _validate_seed_graph_shape(seed_graph: dict, protocol: dict) -> None:
    if not isinstance(seed_graph, dict):
        raise _input_error("seed_input_invalid", "seed_graph 非 object")
    if not {"version", "project", "nodes", "edges"} <= set(seed_graph):
        raise _input_error("seed_input_invalid", "seed_graph 缺顶层键")
    if not _graph_schema_ok(seed_graph):
        raise _input_error("seed_input_invalid", "seed_graph 未过原图 schema")
    nodes = _graph_nodes(seed_graph)
    node_list = [n for n in seed_graph.get("nodes") or [] if isinstance(n, dict)]
    by_type: dict = {}
    for node in node_list:
        by_type.setdefault(node.get("type"), []).append(node)
    for forbidden in _SEED_FORBIDDEN_TYPES:
        if by_type.get(forbidden):
            raise _input_error("seed_input_invalid", f"seed_graph 含禁含节点类型 {forbidden}")
    for required in (_T_SH, _T_VOICE, _T_CHOICE, _T_DESIGN, _T_ELEM, _T_MS):
        if not by_type.get(required):
            raise _input_error("seed_input_invalid", f"seed_graph 缺 {required} 节点")
    if len(by_type[_T_CHOICE]) != 1 or len(by_type[_T_DESIGN]) != 1:
        raise _input_error("seed_input_invalid", "seed_graph 的 CHOICE/DESIGN 须恰 1 条")
    choice = by_type[_T_CHOICE][0]
    if choice.get("status") != "pending":
        raise _input_error("seed_input_invalid", "seed_graph CHOICE.status 须 pending")
    if "chosen" in choice:
        raise _input_error("seed_input_invalid", "seed_graph CHOICE 不得预置 chosen")
    options = choice.get("options") or []
    if len(options) < 2:
        raise _input_error("seed_input_invalid", "seed_graph CHOICE.options 须 ≥2")
    expected_choice_ids = protocol["gate_policy"]["expected_choice_ids"]
    if not isinstance(expected_choice_ids, list) or expected_choice_ids != [choice.get("id")]:
        raise _input_error("seed_input_invalid", "expected_choice_ids 须恰为 [CHOICE.id]")
    design = by_type[_T_DESIGN][0]
    element_ids = {n.get("id") for n in by_type[_T_ELEM]}
    covered = {d.get("element_id") for d in (design.get("decomposition") or [])
               if isinstance(d, dict)}
    if not element_ids <= covered:
        raise _input_error("seed_input_invalid", "DESIGN.decomposition 未覆盖全部 ELEM")
    for edge in seed_graph.get("edges") or []:
        etype = edge.get("type") if isinstance(edge, dict) else None
        if etype in _SEED_FORBIDDEN_EDGES:
            raise _input_error("seed_input_invalid", f"seed_graph 含禁边 {etype}")
        if etype not in _SEED_ALLOWED_EDGES:
            raise _input_error("seed_input_invalid", f"seed_graph 含非法边类型 {etype}")
    slots = protocol["id_slots"]
    req_slots = set()
    for elem in by_type[_T_ELEM]:
        req_slots |= set(elem.get("source_reqs") or [])
    for ms in by_type[_T_MS]:
        req_slots |= set(ms.get("verifies_reqs") or [])
    if list(slots["req"]) != sorted(req_slots):
        raise _input_error("seed_input_invalid", "id_slots.req 与 seed_graph 不一致")
    if list(slots["adr"]) != [design.get("adr_ref")]:
        raise _input_error("seed_input_invalid", "id_slots.adr 与 DESIGN.adr_ref 不一致")


def _validate_protocol(protocol: dict) -> None:
    required = {
        "arm", "meta_vars", "view_version", "registry_version", "evaluation_time",
        "timezone", "max_candidate_attempts", "gate_policy", "preselection_policy",
        "layer_gates", "bundle", "store_root", "native_inject_failure", "assess_inputs",
        "id_slots",
    }
    if not isinstance(protocol, dict) or set(protocol) != required:
        raise _input_error("seed_input_invalid", "protocol 键集不封闭")
    if protocol["arm"] not in ("baseline", "kb_constrained", "world_assisted"):
        raise _input_error("seed_input_invalid", "protocol.arm 非法")
    _validate_meta_vars(protocol["meta_vars"])
    for key in ("view_version", "registry_version"):
        value = protocol[key]
        if isinstance(value, bool) or not isinstance(value, int):
            raise _input_error("seed_input_invalid", f"protocol.{key} 非 int")
    if not isinstance(protocol["evaluation_time"], str) or not protocol["evaluation_time"]:
        raise _input_error("seed_input_invalid", "protocol.evaluation_time 非法")
    if not isinstance(protocol["timezone"], str) or not protocol["timezone"]:
        raise _input_error("seed_input_invalid", "protocol.timezone 非法")
    attempts = protocol["max_candidate_attempts"]
    if isinstance(attempts, bool) or not isinstance(attempts, int) or attempts < 1:
        raise _input_error("seed_input_invalid", "protocol.max_candidate_attempts 非法")

    gp = protocol["gate_policy"]
    if not isinstance(gp, dict) or set(gp) != {
        "expected_mandatory_binding_ids", "required_propositions", "expected_choice_ids",
        "expected_params_hashes", "allowed_options_by_choice",
    }:
        raise _input_error("seed_input_invalid", "protocol.gate_policy 键集不封闭")
    try:
        GatePolicy(
            expected_mandatory_binding_ids=gp["expected_mandatory_binding_ids"],
            required_propositions=gp["required_propositions"],
            expected_choice_ids=gp["expected_choice_ids"],
            expected_params_hashes=gp["expected_params_hashes"],
            allowed_options_by_choice=gp["allowed_options_by_choice"],
        )
    except (ValueError, KeyError, TypeError) as exc:
        raise _input_error("seed_input_invalid", f"gate_policy 构造失败: {exc}")

    if protocol["preselection_policy"] != {"author_input_binding": "recommendation.option"}:
        raise _input_error("seed_input_invalid", "preselection_policy 非法")
    layer_gates = protocol["layer_gates"]
    if not isinstance(layer_gates, dict) or set(layer_gates) - {"L1", "L2", "L3", "L5"}:
        raise _input_error("seed_input_invalid", "layer_gates 键非法")
    for name, value in layer_gates.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0.0 <= value <= 1.0:
            raise _input_error("seed_input_invalid", f"layer_gates[{name}] 非法")

    try:
        bridge.validate_bundle(protocol["bundle"])
    except bridge.BridgeSchemaError as exc:
        raise _input_error("seed_input_invalid", f"protocol.bundle 未过 schema: {exc}")
    bundle_body = {k: v for k, v in protocol["bundle"].items() if k != "bundle_hash"}
    if sha256_ref(canonical_json(bundle_body)) != protocol["bundle"].get("bundle_hash"):
        raise _input_error("seed_input_invalid", "protocol.bundle.bundle_hash 不自洽")

    store_root = protocol["store_root"]
    if not isinstance(store_root, str) or not store_root:
        raise _input_error("seed_input_invalid", "store_root 必填")
    inject = protocol["native_inject_failure"]
    if inject is not None and inject not in INJECTABLE_FAILURES:
        raise _input_error("seed_input_invalid", f"native_inject_failure 非法: {inject!r}")

    assess_inputs = protocol["assess_inputs"]
    if not isinstance(assess_inputs, dict) or set(assess_inputs) != {
        "argument_graph", "assess_scope", "visible_namespaces", "unresolved_world_conflicts",
    }:
        raise _input_error("seed_input_invalid", "assess_inputs 键集不封闭")
    if not isinstance(assess_inputs["argument_graph"], dict):
        raise _input_error("seed_input_invalid", "assess_inputs.argument_graph 非 object")
    if not isinstance(assess_inputs["assess_scope"], dict):
        raise _input_error("seed_input_invalid", "assess_inputs.assess_scope 非 object")
    if not isinstance(assess_inputs["visible_namespaces"], list):
        raise _input_error("seed_input_invalid", "assess_inputs.visible_namespaces 非 list")
    if not isinstance(assess_inputs["unresolved_world_conflicts"], list):
        raise _input_error("seed_input_invalid", "assess_inputs.unresolved_world_conflicts 非 list")

    id_slots = protocol["id_slots"]
    if not isinstance(id_slots, dict) or set(id_slots) != {"need", "req", "adr"}:
        raise _input_error("seed_input_invalid", "id_slots 键集不封闭")
    if not isinstance(id_slots["need"], list) or not id_slots["need"]:
        raise _input_error("seed_input_invalid", "id_slots.need 须为非空 list")
    if not isinstance(id_slots["req"], list) or not id_slots["req"]:
        raise _input_error("seed_input_invalid", "id_slots.req 须为非空 list")
    if not isinstance(id_slots["adr"], list) or len(id_slots["adr"]) != 1:
        raise _input_error("seed_input_invalid", "id_slots.adr 须恰 1 条")


def _validate_bundle_view(bundle_view: dict, protocol: dict) -> None:
    try:
        bridge.validate_bundle_view(bundle_view)
    except bridge.BridgeSchemaError as exc:
        raise _input_error("bundle_view_invalid", f"bundle_view 未过 schema: {exc}")
    if bundle_view.get("bundle_hash") != protocol["bundle"].get("bundle_hash"):
        raise _input_error("bundle_view_invalid", "bundle_view.bundle_hash 不匹配")
    if bundle_view.get("view_version") != protocol["view_version"]:
        raise _input_error("bundle_view_invalid", "bundle_view.view_version 不匹配")
    if bundle_view.get("registry_version") != protocol["registry_version"]:
        raise _input_error("bundle_view_invalid", "bundle_view.registry_version 不匹配")


def derive_run_id(seed_input: dict) -> str:
    """§2.5 `run_id` 确定性派生（CLI 与 `run_one_arm` 共用同一公式）。"""
    return "run-" + sha256_hex(canonical_json({
        "seed_graph_sha256": seed_input["seed_graph_sha256"],
        "requirement_sha256": seed_input["requirement_sha256"],
        "arm": seed_input["protocol"]["arm"],
        "case_id": seed_input["case_id"],
    }))[:16]


def _validate_inputs(seed_input, bundle_view, work_dir) -> dict:
    if not isinstance(seed_input, dict):
        raise _input_error("seed_input_invalid", "seed_input 非 object")
    if set(seed_input) != {
        "case_id", "requirement_path", "requirement_snapshot", "requirement_sha256",
        "seed_graph", "seed_graph_sha256", "protocol",
    }:
        raise _input_error("seed_input_invalid", "seed_input 顶层键集不封闭")
    snapshot = seed_input["requirement_snapshot"]
    if not isinstance(snapshot, dict) or set(snapshot) != {
        "requirement_id", "text", "hard_constraints",
    }:
        raise _input_error("seed_input_invalid", "requirement_snapshot 键集不封闭")
    if not isinstance(snapshot["hard_constraints"], list) or not all(
            isinstance(x, str) for x in snapshot["hard_constraints"]):
        raise _input_error("seed_input_invalid", "hard_constraints 须为 [string]")
    for key, value in (("requirement_sha256", snapshot),
                       ("seed_graph_sha256", seed_input["seed_graph"])):
        ref = seed_input[key]
        if not isinstance(ref, str) or not _HEX64_RE.match(ref):
            raise _input_error("seed_input_invalid", f"{key} 格式非法")
        if sha256_ref(canonical_json(value)) != ref:
            raise _input_error("seed_hash_mismatch", f"{key} 与规范内容哈希不符")

    protocol = seed_input["protocol"]
    _validate_protocol(protocol)
    _validate_seed_graph_shape(seed_input["seed_graph"], protocol)
    _validate_bundle_view(bundle_view, protocol)

    wd = pathlib.Path(work_dir)
    try:
        wd.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise _input_error("work_dir_invalid", f"work_dir 无法创建: {exc}")
    if not wd.is_dir():
        raise _input_error("work_dir_invalid", "work_dir 非目录")
    try:
        store_root = pathlib.Path(protocol["store_root"])
        resolved_store = store_root.resolve()
        resolved_wd = wd.resolve()
        allowed = (resolved_store.is_relative_to(resolved_wd)
                   or resolved_store.is_relative_to(resolved_wd.parent / "store"))
    except OSError as exc:
        raise _input_error("work_dir_escape", f"store_root 解析失败: {exc}")
    if not allowed:
        raise _input_error("work_dir_escape", "store_root 越出 work_dir 允许范围")

    run_id = derive_run_id(seed_input)
    return {
        "work_dir": wd,
        "seed_input": seed_input,
        "bundle_view": bundle_view,
        "protocol": protocol,
        "bundle": protocol["bundle"],
        "gate_policy": protocol["gate_policy"],
        "run_id": run_id,
        "expected_view_refs": _expected_view_refs(bundle_view),
    }


def _expected_view_refs(bundle_view: dict) -> list:
    refs = set()
    for claim in bundle_view.get("claims") or []:
        if isinstance(claim, dict) and claim.get("claim_id"):
            refs.add(f"claim:{claim['claim_id']}")
    for world in bundle_view.get("world_entries") or []:
        if isinstance(world, dict) and world.get("world_ref"):
            refs.add(f"world:{world['world_ref']}")
    for binding in bundle_view.get("rule_bindings") or []:
        if isinstance(binding, dict) and binding.get("rule_id"):
            refs.add(f"rule:{binding['rule_id']}")
    return sorted(refs)


# ---- subject / 规则求值（§2.6）----------------------------------------------


def _build_subject(graph: dict, bundle_view: dict, choice_id: str) -> dict:
    nodes = _graph_nodes(graph)
    choice = nodes.get(choice_id) if isinstance(nodes.get(choice_id), dict) else {}
    options = choice.get("options") or []
    option_ids = [o.get("option_id") for o in options if isinstance(o, dict)]
    rec = choice.get("recommendation")
    recommended = rec.get("option") if isinstance(rec, dict) else None
    opt_node = nodes.get(recommended) if recommended else None
    lists_ok = isinstance(opt_node, dict) and opt_node.get("type") == _T_OPTION and all(
        isinstance(opt_node.get(field), list) and len(opt_node.get(field)) > 0
        for field in ("decomposition", "mechanisms", "costs", "data_ownership"))
    asserted = bool(recommended) and recommended in option_ids and lists_ok
    req_nodes = [n for n in nodes.values()
                 if isinstance(n, dict) and n.get("type") == _T_REQ]
    if any(n.get("strength") == "hard" for n in req_nodes):
        necessity = "hard"
    elif req_nodes:
        necessity = "soft"
    else:
        necessity = "none"
    constraints = sorted({n.get("kind") for n in req_nodes if isinstance(n.get("kind"), str)})
    ref = bool(recommended) and recommended in option_ids and isinstance(opt_node, dict)
    sources = {}
    for claim in bundle_view.get("claims") or []:
        if isinstance(claim, dict) and claim.get("claim_id") and all(
                field in claim for field in ("source_hash", "anchor", "quote")):
            sources[claim["claim_id"]] = {
                "source_hash": claim["source_hash"],
                "anchor": claim["anchor"],
                "quote": claim["quote"],
            }
    for world in bundle_view.get("world_entries") or []:
        if isinstance(world, dict) and world.get("world_ref") and all(
                field in world for field in ("source_hash", "anchor", "quote")):
            sources[world["world_ref"]] = {
                "source_hash": world["source_hash"],
                "anchor": world["anchor"],
                "quote": world["quote"],
            }
    return {
        "opt": {
            "modality": "asserted" if asserted else "assumed",
            "hedge": not asserted,
            "conditions": [],
            "claim_ids": [],
        },
        "req": {
            "necessity": necessity,
            "priority": "hard" if necessity == "hard" else "soft",
            "constraints": constraints,
        },
        "ref": ref,
        "sources": sources,
    }


def _authoritative_bindings(bundle: dict, gate_policy: dict) -> list:
    expected = set(gate_policy.get("expected_mandatory_binding_ids") or [])
    out = []
    for binding in bundle.get("rule_bindings") or []:
        if not isinstance(binding, dict) or binding.get("rule_id") not in expected:
            continue
        try:
            rules.validate_rule_binding(binding)
        except rules.SchemaError:
            continue
        if not rules.can_veto(binding):
            continue
        out.append(binding)
    out.sort(key=lambda b: str(b.get("rule_id")))
    return out


def _reference_checker(graph: dict, bundle_view: dict):
    ids = {n.get("id") for n in (graph.get("nodes") or []) if isinstance(n, dict)}
    ids |= {c.get("claim_id") for c in (bundle_view.get("claims") or []) if isinstance(c, dict)}
    ids |= {w.get("world_ref") for w in (bundle_view.get("world_entries") or [])
            if isinstance(w, dict)}

    def checker(ref):
        return ref in ids

    return checker


def _eval_bindings(authoritative: list, subject: dict, checker) -> list:
    out = []
    for binding in authoritative:
        result = rules.evaluate(binding, subject, reference_checker=checker)
        out.append({
            "binding_id": result.binding_id,
            "rule_version": result.rule_version,
            "params_hash": result.params_hash,
            "source_anchor_hash": result.source_anchor_hash,
            "result": result.result,
            "recomputed_result": result.result,
            "target_path": binding.get("target_path", ""),
        })
    return out


def _dto_constraint_results(full: list) -> list:
    return [
        {
            "binding_id": item["binding_id"],
            "rule_version": item["rule_version"],
            "params_hash": item["params_hash"],
            "result": item["result"],
            "source_anchor_hash": item["source_anchor_hash"],
        }
        for item in full
    ]


# ---- assess 快照 / context（§2.7）-------------------------------------------


def _certificate_policy(policy_entry: dict) -> dict:
    return {
        "allowed_grades": list(policy_entry.get("allowed_grades") or []),
        "allow_external": bool(policy_entry.get("allow_external", False)),
        "allow_world_only": bool(policy_entry.get("allow_world_only", False)),
        "min_document_leaf_count": int(policy_entry.get("min_document_leaf_count", 1)),
        "require_all_document_leaves_verified": bool(
            policy_entry.get("require_all_document_leaves_verified", True)),
    }


def _build_snapshot(*, protocol: dict, bundle_view: dict, graph: dict,
                    capability_bitmap: dict, required_propositions: list) -> dict:
    l3_bit = bool(capability_bitmap.get("L3"))
    compiled = sorted(p["proposition_id"] for p in required_propositions) if l3_bit else []
    claims_projection = {}
    for claim in bundle_view.get("claims") or []:
        if not isinstance(claim, dict) or not claim.get("claim_id"):
            continue
        claims_projection[claim["claim_id"]] = {
            "content_type": claim.get("content_type"),
            "provenance": claim.get("provenance"),
            "effective_status": claim.get("effective_status"),
            "source_hash": claim.get("source_hash"),
            "anchor": claim.get("anchor"),
            "quote": claim.get("quote"),
        }
    world_projection = {}
    world_fields = ("status", "world_tier", "review_record", "valid_until", "as_of",
                    "registry_version", "source_ref", "source_hash", "anchor", "quote")
    for world in bundle_view.get("world_entries") or []:
        if not isinstance(world, dict) or not world.get("world_ref"):
            continue
        world_projection[world["world_ref"]] = {
            k: world[k] for k in world_fields if k in world
        }
    assess_inputs = protocol["assess_inputs"]
    snapshot = {
        "compiled_target_ids": compiled,
        "arguments_graph": assess_inputs["argument_graph"],
        "claims_projection": claims_projection,
        "world_registry_projection": world_projection,
        "rules_projection": {},
        "unresolved_world_conflicts": assess_inputs["unresolved_world_conflicts"],
        "evaluator_version": "poc-assess/0.1",
        "scope": assess_inputs["assess_scope"],
        "visible_namespaces": assess_inputs["visible_namespaces"],
        "design_snapshot_hash": sha256_ref(canonical_json(graph)),
    }
    snapshot["frozen_snapshot_hash"] = snapshot_content_hash(snapshot)
    return snapshot


def _build_context(*, protocol: dict, bundle_view: dict, design_snapshot_hash: str,
                   policy_entry: dict) -> dict:
    proposition_id = policy_entry["proposition_id"]
    return {
        "view_version": protocol["view_version"],
        "registry_version": protocol["registry_version"],
        "evaluation_time": protocol["evaluation_time"],
        "timezone": protocol["timezone"],
        "visible_context_hash": sha256_ref(canonical_json({
            "view_hash": bundle_view["view_hash"],
            "design_snapshot_hash": design_snapshot_hash,
        })),
        "certificate_policy": _certificate_policy(policy_entry),
        "proposition_policy_ref": f"prop:{proposition_id}",
    }


def _assess_all(*, protocol: dict, bundle_view: dict, graph: dict,
                capability_bitmap: dict, required_propositions: list):
    """返回 (assess_results_dto, assess_raw_by_prop) —— 领域错误向上以 StructuredInputError 抛出。"""
    snapshot = _build_snapshot(protocol=protocol, bundle_view=bundle_view, graph=graph,
                               capability_bitmap=capability_bitmap,
                               required_propositions=required_propositions)
    dto = []
    raw_by_prop = {}
    for policy_entry in sorted(required_propositions, key=lambda p: p["proposition_id"]):
        proposition_id = policy_entry["proposition_id"]
        context = _build_context(protocol=protocol, bundle_view=bundle_view,
                                 design_snapshot_hash=snapshot["design_snapshot_hash"],
                                 policy_entry=policy_entry)
        result = assess_fn(target_id=proposition_id, frozen_snapshot=snapshot, context=context)
        raw_by_prop[proposition_id] = result
        result_hash = sha256_ref(canonical_json(result))
        dto.append(build_assess_result_entry(
            proposition_id=proposition_id, target_id=proposition_id,
            assessment_result=result, result_hash=result_hash))
    return dto, raw_by_prop


def _gate_decision(*, policy: GatePolicy, graph: dict, constraint_results: list,
                   assess_results: dict, applicability_results: list, bindings: list,
                   subject: dict, gate_policy: dict) -> dict:
    expected_choice_ids = sorted(gate_policy.get("expected_choice_ids") or [])
    nodes = _graph_nodes(graph)
    per_choice = []
    for choice_id in expected_choice_ids:
        choice = nodes.get(choice_id) if isinstance(nodes.get(choice_id), dict) else {}
        recommendation = choice.get("recommendation")
        option = recommendation.get("option") if isinstance(recommendation, dict) else None
        if option is None:
            per_choice.append({
                "choice_id": choice_id,
                "proposed_option_id": None,
                "allowed": False,
                "reason_codes": ["no_preselected_option"],
            })
            continue
        per_choice.append(policy.evaluate_option(
            option,
            constraint_results=constraint_results,
            assess_results=assess_results,
            applicability_results=applicability_results,
            bindings=bindings,
            subject=subject,
            choice_id=choice_id,
        ))
    allowed = (bool(per_choice)
               and all(row["allowed"] is True for row in per_choice)
               and {row["choice_id"] for row in per_choice} == set(expected_choice_ids))
    reasons = sorted({code for row in per_choice for code in row["reason_codes"]})
    return {"handoff_publishable": allowed, "reason_codes": reasons, "per_choice": per_choice}


def _policy_entry_dict(policy_entry) -> dict:
    """`PropositionPolicy` → 可序列化 dict（§2.7 / §5.7 同源策略项）。"""
    return {
        "proposition_id": policy_entry.proposition_id,
        "choice_id": policy_entry.choice_id,
        "proposed_option_id": policy_entry.proposed_option_id,
        "allowed_grades": sorted(policy_entry.allowed_grades),
        "allow_external": bool(policy_entry.allow_external),
        "allow_world_only": bool(policy_entry.allow_world_only),
        "min_document_leaf_count": int(policy_entry.min_document_leaf_count),
        "require_all_document_leaves_verified": bool(
            policy_entry.require_all_document_leaves_verified),
        "allow_l5_uncompiled": bool(policy_entry.allow_l5_uncompiled),
    }


# ---- 失败归一化 -------------------------------------------------------------


def _failure_fingerprints(failures: list) -> list:
    out = set()
    for failure in failures:
        ident = (failure.get("rule_id") or failure.get("proposition_id")
                 or failure.get("binding_id") or "")
        out.add(sha256_ref(canonical_json([str(ident), str(failure.get("failure_code", "")),
                                           str(failure.get("target_path", ""))])))
    return sorted(out)


def _derive_failures(*, constraint_full: list, applicability: list, assess_raw: dict,
                     gate_decision: dict, required_propositions: list) -> list:
    failures = []
    for item in constraint_full:
        if item.get("result") != "pass":
            failures.append({
                "layer": "L4",
                "rule_id": item.get("binding_id"),
                "failure_code": f"constraint_{item.get('result')}",
                "target_path": item.get("target_path", ""),
            })
    for receipt in applicability:
        applicability_value = receipt.get("applicability")
        if applicability_value in ("unknown", "error"):
            failures.append({
                "layer": "L4",
                "rule_id": receipt.get("binding_id"),
                "failure_code": f"applicability_{applicability_value}",
                "target_path": "",
            })
    for policy_entry in sorted(required_propositions, key=lambda p: p["proposition_id"]):
        proposition_id = policy_entry["proposition_id"]
        raw = assess_raw.get(proposition_id)
        allowed = set(policy_entry.get("allowed_grades") or [])
        if raw is None:
            failures.append({"layer": "L6", "proposition_id": proposition_id,
                             "failure_code": "missing_assess_result", "target_path": ""})
        elif raw.get("grade") not in allowed:
            failures.append({"layer": "L6", "proposition_id": proposition_id,
                             "failure_code": "proposition_not_lockable", "target_path": ""})
    covered = {f.get("failure_code") for f in failures if f.get("layer") == "L6"}
    for code in gate_decision.get("reason_codes") or []:
        if code.startswith("constraint_") or code.startswith("applicability_"):
            continue
        if code in covered:
            continue
        failures.append({"layer": "L6", "proposition_id": "", "failure_code": code,
                         "target_path": ""})
    return failures


# ---- §4.5 确定性补边与 L5 后前置校验 ---------------------------------------


def _add_deterministic_edges(graph: dict, *, option_id: str, adr_id: str,
                             choice_id: str) -> dict:
    new_graph = copy.deepcopy(graph)
    nodes = _graph_nodes(new_graph)
    existing = {(e.get("from"), e.get("to"), e.get("type"))
                for e in (new_graph.get("edges") or []) if isinstance(e, dict)}
    edges = new_graph.setdefault("edges", [])

    def add(from_id: str, to_id: str, edge_type: str, **extra) -> None:
        key = (from_id, to_id, edge_type)
        if key in existing:
            return
        existing.add(key)
        item = {"from": from_id, "to": to_id, "type": edge_type}
        item.update(extra)
        edges.append(item)

    choice = nodes.get(choice_id) if isinstance(nodes.get(choice_id), dict) else {}
    all_options = {o.get("option_id") for o in (choice.get("options") or [])
                   if isinstance(o, dict)}
    add(option_id, adr_id, _E_SELECTED_AS)
    for other in sorted(all_options - {option_id}):
        add(other, adr_id, _E_REJECTED_IN, note="not_selected_by_delegated_policy")
    design = next((n for n in nodes.values()
                   if isinstance(n, dict) and n.get("type") == _T_DESIGN), None)
    if design is not None:
        add(adr_id, design["id"], _E_SPECIFIES)
    for node in nodes.values():
        if not isinstance(node, dict):
            continue
        if node.get("type") == _T_ELEM:
            for req_id in node.get("source_reqs") or []:
                add(node["id"], req_id, _E_REALIZES)
        if node.get("type") == _T_MS:
            for req_id in node.get("verifies_reqs") or []:
                add(node["id"], req_id, _E_VERIFIES)
    for node in nodes.values():
        if isinstance(node, dict) and node.get("type") == _T_MS:
            add(adr_id, node["id"], _E_DRIVES)
    need_ids = sorted(n["id"] for n in nodes.values()
                      if isinstance(n, dict) and n.get("type") == _T_NEED)
    for need_id in need_ids:
        add(option_id, need_id, _E_SERVES, how="delegated_policy_serves_need")
    return new_graph


def _post_l5_precheck(graph: dict) -> list:
    """L5 后拓扑前置校验（§4.5）；返回失败码列表（`native_topology:<code>`）。"""
    nodes = _graph_nodes(graph)
    edges = [e for e in (graph.get("edges") or []) if isinstance(e, dict)]
    out_by = {}
    in_by = {}
    for edge in edges:
        out_by.setdefault(edge.get("from"), []).append(edge)
        in_by.setdefault(edge.get("to"), []).append(edge)
    codes = []
    design = next((n for n in nodes.values()
                   if isinstance(n, dict) and n.get("type") == _T_DESIGN), None)
    adr = next((n for n in nodes.values()
                if isinstance(n, dict) and n.get("type") == _T_ADR), None)
    for node in nodes.values():
        if not isinstance(node, dict):
            continue
        ntype = node.get("type")
        nid = node.get("id")
        if ntype == _T_NEED:
            if not any(e.get("type") == _E_REFINES for e in out_by.get(nid, [])):
                codes.append(f"need_without_refines:{nid}")
            if not any(e.get("type") == _E_SERVES for e in in_by.get(nid, [])):
                codes.append(f"need_without_serves:{nid}")
        if ntype == _T_REQ:
            if not any(e.get("type") == _E_REALIZES for e in in_by.get(nid, [])):
                codes.append(f"req_without_realizes:{nid}")
        if ntype == _T_ELEM:
            realized = {e.get("to") for e in out_by.get(nid, []) if e.get("type") == _E_REALIZES}
            if set(node.get("source_reqs") or []) != realized:
                codes.append(f"elem_source_reqs_mismatch:{nid}")
        if ntype == _T_DRIVER:
            if not any(e.get("type") in (_E_DERIVES, _E_CONDITIONS, "obligates")
                       for e in in_by.get(nid, [])):
                codes.append(f"driver_without_premise:{nid}")
    if design is not None:
        did = design["id"]
        if not any(e.get("type") == _E_SPECIFIES for e in in_by.get(did, [])):
            codes.append("design_without_specifies")
        if adr is not None:
            negative = (adr.get("consequences") or {}).get("negative") or []
            if len(design.get("mitigations") or []) < len(negative):
                codes.append("design_mitigations_insufficient")
        element_ids = {n.get("id") for n in nodes.values()
                       if isinstance(n, dict) and n.get("type") == _T_ELEM}
        covered = {d.get("element_id") for d in (design.get("decomposition") or [])
                   if isinstance(d, dict)}
        if not element_ids <= covered:
            codes.append("design_decomposition_incomplete")
    if not DesignAdapter().validate_structure(graph).get("ok"):
        codes.append("graph_structure_invalid")
    return sorted(set(codes))


# ---- model_port 调用（§3 / §5.8）-------------------------------------------


def _port_result_ok(result, work_dir: pathlib.Path) -> bool:
    if not isinstance(result, dict) or set(result) != set(PORT_RESULT_KEYS):
        return False
    if result["http_status"] is not None and (isinstance(result["http_status"], bool)
                                              or not isinstance(result["http_status"], int)):
        return False
    if result["observed_model"] is not None and not isinstance(result["observed_model"], str):
        return False
    usage = result["usage"]
    if usage is not None:
        if not isinstance(usage, dict) or set(usage) != {
            "prompt_tokens", "completion_tokens", "total_tokens",
        }:
            return False
        if not all(isinstance(v, int) and not isinstance(v, bool) for v in usage.values()):
            return False
    failure = result["failure_class"]
    if failure is not None and failure not in PROVIDER_FAILURE_CLASSES:
        return False
    if result["content"] is not None and not isinstance(result["content"], str):
        return False
    if failure is not None and result["error_record_path"] is None:
        return False
    if failure is None and result["content"] is None:
        return False
    if result["response_raw_path"] is None and result["response_raw_sha256"] is not None:
        return False
    for key in ("request_path", "request_sha256", "prompt_hash", "context_hash"):
        if not isinstance(result[key], str) or not result[key]:
            return False
    for key in ("response_raw_path", "response_raw_sha256", "error_record_path"):
        if result[key] is not None and not isinstance(result[key], str):
            return False
    for key in ("rendered_context_refs", "actual_view_refs", "render_block_hashes",
                "request_block_hashes", "content_hash_mismatches"):
        if not isinstance(result[key], list) or not all(
                isinstance(x, str) for x in result[key]):
            return False
    for key in ("latency_ms", "cost_minor"):
        if isinstance(result[key], bool) or not isinstance(result[key], int) or result[key] < 0:
            return False
    if not isinstance(result["cost_complete"], bool):
        return False
    resolved_wd = work_dir.resolve()
    for key in ("request_path", "response_raw_path", "error_record_path"):
        value = result[key]
        if value is None:
            continue
        try:
            ok = (pathlib.Path(value) if pathlib.Path(value).is_absolute()
                  else (work_dir / value)).resolve().is_relative_to(resolved_wd)
        except OSError:
            return False
        if not ok:
            return False
    return True


def _check_ul2_single(result: dict, expected_view_refs: set) -> None:
    if set(result["actual_view_refs"]) != set(result["rendered_context_refs"]):
        raise RuntimeError("port breach: actual_view_refs != rendered_context_refs")
    if list(result["render_block_hashes"]) != list(result["request_block_hashes"]):
        raise RuntimeError("port breach: render_block_hashes != request_block_hashes")
    if list(result["content_hash_mismatches"]):
        raise RuntimeError("port breach: content_hash_mismatches 非空")
    if not set(result["rendered_context_refs"]) <= expected_view_refs:
        raise RuntimeError("port breach: rendered_context_refs ⊄ expected_view_refs")


def _call_model_port(port, *, role: str, layer: str, bundle_view: dict,
                     call_meta: dict, work_dir: pathlib.Path,
                     expected_view_refs: set):
    try:
        result = port.call(role=role, layer=layer, bundle_view=bundle_view,
                           call_meta=call_meta)
    except Exception as exc:  # noqa: BLE001 - 端口异常=端口违约，向上抛
        raise RuntimeError(f"port breach: call raised {type(exc).__name__}: {exc}") from exc
    if not _port_result_ok(result, work_dir):
        raise RuntimeError("port breach: 返回违反 §3.3 端口契约")
    _check_ul2_single(result, expected_view_refs)
    return result


# ---- 主入口 -----------------------------------------------------------------


def _empty_release_result() -> dict:
    return {
        "release_present": False,
        "handoff_path": None,
        "handoff_sha256": None,
        "release_manifest_path": None,
        "loop_stop_reason": None,
        "post_release_check_handoff_ok": False,
        "handoff_schema_check_ok": False,
        "post_materialization_conditions_ok": False,
    }


def _empty_gate_decision() -> dict:
    return {"handoff_publishable": False, "reason_codes": [], "per_choice": []}


def _empty_ul2_evidence(expected_view_refs: list) -> dict:
    return {
        "expected_view_refs": list(expected_view_refs),
        "rendered_context_refs": [],
        "actual_view_refs": [],
        "render_block_hashes": [],
        "request_block_hashes": [],
        "referenced_context_ids": [],
        "content_hash_mismatches": [],
        "quote_verified": True,
    }


def _failure_dto(*, expected_view_refs: list, records: list) -> dict:
    return {
        "candidate_graph": None,
        "attempt_chain": recompile.attempt_chain(records),
        "layer_runs": [],
        "constraint_results": [],
        "applicability_results": [],
        "assess_results": [],
        "gate_decision": _empty_gate_decision(),
        "gate_reason_codes": [],
        "native_chain_results": [],
        "release_result": _empty_release_result(),
        "usage_log_receipts": [],
        "ul2_evidence": _empty_ul2_evidence(expected_view_refs),
        "rendered_context_refs": [],
        "calls": [],
    }


def _preflight_conflict(work_dir: pathlib.Path) -> bool:
    return ((work_dir / "release").exists()
            or (work_dir / "derived" / "candidates" / "attempt-0").exists())


def _layer_ref(node: dict, provenance: str) -> dict:
    return {
        "kind": node.get("type"),
        "id": node.get("id"),
        "content_hash": sha256_ref(canonical_json(node)),
        "provenance": provenance,
    }


def _layer_dto_entry(run: dict) -> dict:
    return {
        "effective_gate": run["effective_gate"],
        "status": run["status"],
        "objects_added": run["objects_added"],
        "residual_chain_hash": run["residual_chain_hash"],
        "layer_norm_report_hash": run["layer_norm_report_hash"],
        "failure_code": run["failure_code"],
    }


def _skipped_entry(layer: str, gate: float, chain: str, code: str) -> dict:
    return {
        "layer": layer,
        "effective_gate": float(gate),
        "gate_applicable": layer not in layers.PURE_DETERMINISTIC_LAYERS,
        "status": "not_run",
        "objects_added": [],
        "capability_bitmap_bit": False,
        "parent_residual_chain_hash": chain,
        "residual_chain_hash": chain,
        "layer_norm_report_hash": None,
        "failure_code": code,
    }


def _audit_world_usage(*, store: Store, run_id: str, attempt_index: int, stage: str,
                       assess_raw: dict, protocol: dict, bundle_view: dict) -> set:
    """对一次 assess 结果集合写全 attempt 世界使用审计；返回本次用到的键集合。"""
    keys = set()
    for policy_entry in sorted(protocol["gate_policy"]["required_propositions"],
                               key=lambda p: p["proposition_id"]):
        proposition_id = policy_entry["proposition_id"]
        raw = assess_raw.get(proposition_id)
        if raw is None:
            continue
        certificate_policy_hash = sha256_ref(canonical_json(_certificate_policy(policy_entry)))
        occurrence = next_occurrence_slot(
            run_id=run_id,
            attempt_index=attempt_index,
            stage=stage,
            target_id=proposition_id,
            proposition_id=proposition_id,
            bundle_hash=bundle_view["bundle_hash"],
            certificate_policy_hash=certificate_policy_hash,
        )
        result_hash = sha256_ref(canonical_json(raw))
        for world_ref in sorted(set(raw.get("world_citations") or [])):
            store.put_if_absent(
                "world_usage_log",
                occurrence,
                world_ref,
                uses=[{
                    "purpose": "assess_world_citation",
                    "result": f"{stage}:{proposition_id}:{raw['availability']}",
                }],
                assessment_input_hash=raw["trace"]["assessment_input_hash"],
                result_hash=result_hash,
            )
            keys.add((occurrence, world_ref))
    return keys


def _quote_verified(referenced: list, bundle_view: dict, authoritative: list) -> bool:
    if not referenced:
        return True
    claims = {c.get("claim_id"): c for c in (bundle_view.get("claims") or [])
              if isinstance(c, dict)}
    worlds = {w.get("world_ref"): w for w in (bundle_view.get("world_entries") or [])
              if isinstance(w, dict)}
    wanted = set(referenced)
    for binding in authoritative:
        source = binding.get("source_ref")
        if not isinstance(source, dict):
            continue
        if "claim_id" in source:
            ref = f"claim:{source['claim_id']}"
            record = claims.get(source["claim_id"])
        else:
            ref = f"world:{source.get('world_ref')}"
            record = worlds.get(source.get("world_ref"))
        if ref not in wanted:
            continue
        if record is None:
            return False
        for field in ("source_hash", "anchor", "quote"):
            if record.get(field) != source.get(field):
                return False
    return True


def _referenced_context_ids(authoritative: list) -> list:
    refs = set()
    for binding in authoritative:
        source = binding.get("source_ref")
        if not isinstance(source, dict):
            continue
        if "claim_id" in source:
            refs.add(f"claim:{source['claim_id']}")
        elif source.get("world_ref"):
            refs.add(f"world:{source['world_ref']}")
    return sorted(refs)


def _release_result(evidence: dict, *, post_conditions_ok: bool) -> dict:
    release_present = bool(evidence.get("release_present"))
    loop_stop_reason = None
    if evidence.get("release_manifest"):
        loop_stop_reason = evidence["release_manifest"].get("loop_stop_reason")
    if evidence.get("quarantine"):
        loop_stop_reason = (evidence["quarantine"].get("record") or {}).get("loop_stop_reason")
    if evidence.get("draft_diagnostics"):
        loop_stop_reason = evidence["draft_diagnostics"].get("loop_stop_reason")
    return {
        "release_present": release_present,
        "handoff_path": "release/handoff.json" if release_present else None,
        "handoff_sha256": evidence.get("native_handoff_sha256") if release_present else None,
        "release_manifest_path":
            "release/release-manifest.json" if release_present else None,
        "loop_stop_reason": loop_stop_reason,
        "post_release_check_handoff_ok":
            bool((evidence.get("post_release_check_handoff") or {}).get("ok", False)),
        "handoff_schema_check_ok":
            bool((evidence.get("handoff_schema_check") or {}).get("ok", False)),
        "post_materialization_conditions_ok": bool(post_conditions_ok),
    }


def _native_chain_results(evidence: dict) -> list:
    chain = evidence.get("native_chain") or {}
    commands = chain.get("commands") or []
    if not commands:
        return []
    return [
        {
            "command": item.get("command"),
            "exit_code": item.get("returncode"),
            "report_sha256": item.get("stdout_sha256"),
        }
        for item in commands
    ]


def run_one_arm(*, seed_input: dict, bundle_view: dict, model_port: object,
                work_dir: str | pathlib.Path) -> dict:
    """唯一函数入口（契约 §1.1）：一次调用完成「种子输入 → 候选 → 判定 → 发布」。

    返回 `dict`，顶层键集合恰等于 `knowledge-e2e-live-contract.md` §2.2 的 14 键。
    """
    ctx = _validate_inputs(seed_input, bundle_view, work_dir)
    wd = ctx["work_dir"]
    if _preflight_conflict(wd):
        return _failure_dto(expected_view_refs=ctx["expected_view_refs"], records=[])
    protocol = ctx["protocol"]
    store = Store(protocol["store_root"], clock=lambda: protocol["evaluation_time"])
    return _run_loop(ctx=ctx, model_port=model_port, store=store, work_dir=wd)


def _make_record(*, run_id: str, attempt: int, base_graph: dict, graph: dict,
                 previous_feedback, attempt_failures: list, assess_dto: list,
                 gate_decision: dict, gate_evaluated: bool,
                 loop_stop_reason) -> dict:
    record = recompile.AttemptRecord(
        attempt_id=f"{run_id}:a{attempt}",
        parent_candidate_hash=sha256_ref(canonical_json(base_graph)),
        feedback_packet_hash=sha256_ref(canonical_json(
            previous_feedback if previous_feedback is not None else {})),
        design_candidate_hash=sha256_ref(canonical_json(graph)),
        unresolved_failure_fingerprints=tuple(_failure_fingerprints(attempt_failures)),
        assess_result_hashes=tuple(sorted(entry["result_hash"] for entry in assess_dto)),
        gate_decision_hash=(sha256_ref(canonical_json(gate_decision))
                            if gate_evaluated else ""),
        role_retry_count=0,
    ).to_dict()
    record["loop_stop_reason"] = loop_stop_reason
    return record


def _run_loop(*, ctx: dict, model_port, store: Store, work_dir: pathlib.Path) -> dict:
    protocol = ctx["protocol"]
    bundle = ctx["bundle"]
    bundle_view = ctx["bundle_view"]
    gate_policy = ctx["gate_policy"]
    seed_input = ctx["seed_input"]
    run_id = ctx["run_id"]
    seed_graph = seed_input["seed_graph"]
    expected_view_refs = set(ctx["expected_view_refs"])
    authoritative = _authoritative_bindings(bundle, gate_policy)
    policy = GatePolicy(
        expected_mandatory_binding_ids=gate_policy["expected_mandatory_binding_ids"],
        required_propositions=gate_policy["required_propositions"],
        expected_choice_ids=gate_policy["expected_choice_ids"],
        expected_params_hashes=gate_policy["expected_params_hashes"],
        allowed_options_by_choice=gate_policy["allowed_options_by_choice"],
    )
    required_propositions = sorted(
        (_policy_entry_dict(entry) for entry in policy.required_propositions),
        key=lambda entry: entry["proposition_id"])
    choice_id = (gate_policy["expected_choice_ids"][0]
                 if gate_policy["expected_choice_ids"] else None)
    layer_gates = protocol["layer_gates"]
    max_attempts = protocol["max_candidate_attempts"]
    inject_failure = protocol["native_inject_failure"]
    manifest_hash = sha256_ref(canonical_json({
        "seed_graph_sha256": seed_input["seed_graph_sha256"],
        "requirement_sha256": seed_input["requirement_sha256"],
        "arm": protocol["arm"],
        "case_id": seed_input["case_id"],
    }))
    runner = layers.LayerRunner(input_manifest_hash=manifest_hash)

    records = []
    calls = []
    ul2_records = []
    usage_keys = set()

    last_candidate = None
    last_layer_runs_dto = []
    last_constraint_results_dto = []
    last_applicability_results = []
    last_assess_results_dto = []
    last_gate_decision = _empty_gate_decision()
    last_evidence = None
    last_post_conditions_ok = False
    last_chain_hash = recompile.attempt_chain([])["candidate_attempt_chain_hash"]

    prev_fingerprint = None
    prev_failures: list = []
    reentry = "seed"
    l3_entry_snapshot = None
    l5_entry_snapshot = None
    stop_reason = None

    for attempt in range(max_attempts):
        if attempt == 0 or reentry == "seed":
            base_graph = copy.deepcopy(seed_graph)
            entry = "seed"
        elif reentry == "L3":
            if l3_entry_snapshot is not None:
                base_graph = copy.deepcopy(l3_entry_snapshot)
                entry = "l3"
            else:
                base_graph = copy.deepcopy(seed_graph)
                entry = "seed"
        else:  # reentry == "L5"
            if l5_entry_snapshot is not None:
                base_graph = copy.deepcopy(l5_entry_snapshot)
                entry = "l5"
            elif l3_entry_snapshot is not None:
                base_graph = copy.deepcopy(l3_entry_snapshot)
                entry = "l3"
            else:
                base_graph = copy.deepcopy(seed_graph)
                entry = "seed"

        graph = copy.deepcopy(base_graph)
        previous_feedback = (recompile.feedback_packet(prev_failures, bundle_view)
                             if attempt > 0 else None)
        attempt_layer_runs: list = []
        chain: str | None = None
        seq_counter = {"L1": 0, "L3": 0, "L5": 0}
        constraint_full: list = []
        applicability_results: list = []
        assess_dto: list = []
        assess_raw: dict = {}
        gate_decision = _empty_gate_decision()
        gate_evaluated = False
        subject: dict = {}
        accepted_candidate = None
        l4_precheck_report = None
        author_context = None
        l5_option = None
        model_failed_class = None
        failure = None
        l5_topology_codes: list = []
        post_ok = False
        post_code = None

        def record_layer(layer: str, *, effective_gate: float, objects: list,
                         delta: dict | None = None):
            nonlocal chain
            delta_dict = dict(delta or {})
            delta_dict.setdefault("objects_added", objects)
            delta_dict.setdefault("references", [])
            delta_dict.setdefault("available_ids", sorted(_graph_nodes(graph)))
            delta_dict.setdefault("mutated_existing", False)
            run = runner.run_layer(
                layer=layer,
                effective_gate=effective_gate,
                objects_added=objects,
                delta=delta_dict,
                parent_residual_chain_hash=chain,
            )
            chain = run["residual_chain_hash"]
            attempt_layer_runs.append(run)
            return run

        def model_call(layer: str, role: str):
            nonlocal model_failed_class
            seq = seq_counter[layer]
            seq_counter[layer] += 1
            call_id = f"{run_id}:a{attempt}:{layer}:{seq}"
            call_meta = {
                "call_id": call_id,
                "case_id": seed_input["case_id"],
                "arm": protocol["arm"],
                "attempt": attempt,
                "phase": "candidate",
                "meta_vars": protocol["meta_vars"],
                "requirement_snapshot": seed_input["requirement_snapshot"],
                "base_graph": copy.deepcopy(graph),
                "author_context": author_context if layer == "L5" else None,
                "l4_precheck": (l4_precheck_report if layer == "L5" else None),
                "feedback_packet": previous_feedback,
            }
            result = _call_model_port(
                model_port, role=role, layer=layer, bundle_view=bundle_view,
                call_meta=call_meta, work_dir=work_dir,
                expected_view_refs=expected_view_refs,
            )
            ul2_records.append(result)
            call_entry = {
                "call_id": call_id,
                "arm": protocol["arm"],
                "case_id": seed_input["case_id"],
                "attempt": attempt,
                "role": role,
                "prompt_hash": result["prompt_hash"],
                "context_hash": result["context_hash"],
                "request_path": result["request_path"],
                "request_sha256": result["request_sha256"],
                "response_raw_path": result["response_raw_path"],
                "response_raw_sha256": result["response_raw_sha256"],
                "error_record_path": result["error_record_path"],
                "http_status": result["http_status"],
                "observed_model": result["observed_model"],
                "usage": result["usage"],
                "cost_minor": result["cost_minor"],
                "cost_complete": result["cost_complete"],
                "latency_ms": result["latency_ms"],
                "failure_class": result["failure_class"],
            }
            calls.append(call_entry)
            if result["failure_class"] is not None:
                model_failed_class = result["failure_class"]
                return result, None, call_entry
            patch_out = apply_candidate_patch(
                graph=graph, patch_text=result["content"], role=role)
            if patch_out["ok"] and role == "D-SPEC":
                allowed_needs = set(protocol["id_slots"]["need"])
                before_nodes = _graph_nodes(graph)
                added_needs = [n for n in patch_out["graph"]["nodes"]
                               if isinstance(n, dict) and n.get("type") == _T_NEED
                               and n.get("id") not in before_nodes]
                if any(n["id"] not in allowed_needs for n in added_needs):
                    patch_out = _reject("invalid_response_shape", "id_slot_mismatch")
            if not patch_out["ok"]:
                call_entry["failure_class"] = patch_out["failure_class"]
                model_failed_class = patch_out["failure_class"]
                return result, None, call_entry
            return result, patch_out["graph"], call_entry

        def register_model_failure() -> bool:
            nonlocal failure
            code_class = model_failed_class
            failure = {"layer": "L6", "failure_code": f"model_failure:{code_class}",
                       "target_path": ""}
            return code_class in SYSTEMIC_FAILURE_CLASSES

        # ---- L0 ----
        L0_gate = layers.compute_effective_gate("L0", {"layer_gates": layer_gates})
        record_layer("L0", effective_gate=L0_gate["effective_gate"], objects=[])

        # ---- L1 (D-SPEC) ----
        L1_gate = layers.compute_effective_gate("L1", {"layer_gates": layer_gates})
        L1_activation = layers.model_role_activation("L1", L1_gate["effective_gate"])
        l1_objects: list = []
        if entry == "seed" and L1_activation["allowed"]:
            before = _graph_nodes(graph)
            _res, new_graph, _call = model_call("L1", "D-SPEC")
            if model_failed_class is not None:
                record_layer("L1", effective_gate=L1_gate["effective_gate"], objects=[],
                             delta={"anchor_errors": ["model_failure"]})
                if register_model_failure():
                    stop_reason = "evaluation_input_error"
            elif new_graph is not None:
                graph = new_graph
                l1_objects = [_layer_ref(n, "D-SPEC") for n in graph["nodes"]
                              if isinstance(n, dict) and n["id"] not in before]
                accepted_candidate = copy.deepcopy(graph)
                record_layer("L1", effective_gate=L1_gate["effective_gate"],
                             objects=l1_objects)
        elif entry == "l3":
            old_nodes = _graph_nodes(l3_entry_snapshot or seed_graph)
            seed_nodes = _graph_nodes(seed_graph)
            l1_objects = [_layer_ref(n, "D-SPEC") for nid, n in sorted(old_nodes.items())
                          if nid not in seed_nodes and isinstance(n, dict)
                          and n.get("type") in (_T_NEED, _T_REQ)]
            record_layer("L1", effective_gate=L1_gate["effective_gate"], objects=l1_objects)
        elif entry == "l5":
            seed_nodes = _graph_nodes(seed_graph)
            nodes_now = _graph_nodes(base_graph)
            l1_objects = [_layer_ref(n, "D-SPEC") for nid, n in sorted(nodes_now.items())
                          if nid not in seed_nodes
                          and isinstance(n, dict)
                          and n.get("type") in (_T_NEED, _T_REQ)]
            record_layer("L1", effective_gate=L1_gate["effective_gate"], objects=l1_objects)
        else:
            record_layer("L1", effective_gate=L1_gate["effective_gate"], objects=[])

        if entry == "seed" and model_failed_class is None:
            l3_entry_snapshot = copy.deepcopy(graph)

        # ---- L2 (deterministic) ----
        L2_gate = layers.compute_effective_gate("L2", {"layer_gates": layer_gates})
        record_layer("L2", effective_gate=L2_gate["effective_gate"], objects=[])

        # ---- L3 (D-EVAL) ----
        L3_gate = layers.compute_effective_gate("L3", {"layer_gates": layer_gates})
        L3_activation = layers.model_role_activation("L3", L3_gate["effective_gate"])
        l3_objects: list = []
        if model_failed_class is None and stop_reason is None and entry in ("seed", "l3") \
                and L3_activation["allowed"]:
            before = _graph_nodes(graph)
            _res, new_graph, _call = model_call("L3", "D-EVAL")
            if model_failed_class is not None:
                record_layer("L3", effective_gate=L3_gate["effective_gate"], objects=[],
                             delta={"rule_signature_errors": ["model_failure"]})
                if register_model_failure():
                    stop_reason = "evaluation_input_error"
            elif new_graph is not None:
                graph = new_graph
                after = _graph_nodes(graph)
                l3_objects = [_layer_ref(n, "D-EVAL") for nid, n in sorted(after.items())
                              if (nid not in before) or before.get(nid) != n]
                accepted_candidate = copy.deepcopy(graph)
                record_layer("L3", effective_gate=L3_gate["effective_gate"],
                             objects=l3_objects)
        elif entry == "l5":
            seed_nodes = _graph_nodes(seed_graph)
            nodes_now = _graph_nodes(base_graph)
            l3_objects = [
                _layer_ref(n, "D-EVAL") for nid, n in sorted(nodes_now.items())
                if isinstance(n, dict)
                and ((nid not in seed_nodes and n.get("type") not in (_T_NEED, _T_REQ))
                     or (nid in seed_nodes and seed_nodes[nid] != n))
            ]
            record_layer("L3", effective_gate=L3_gate["effective_gate"], objects=l3_objects)
        elif stop_reason == "evaluation_input_error":
            record_layer("L3", effective_gate=0.0, objects=[])
        elif model_failed_class is None:
            record_layer("L3", effective_gate=L3_gate["effective_gate"], objects=[])

        if stop_reason is None and model_failed_class is not None:
            record_layer("L4", effective_gate=1.0, objects=[])
            record_layer("L5", effective_gate=0.0, objects=[])
            record_layer("L6", effective_gate=0.0, objects=[])
        elif stop_reason is None:
            # ---- L4 precheck ----
            subject = _build_subject(graph, bundle_view, choice_id) if choice_id else {}
            checker = _reference_checker(graph, bundle_view)
            constraint_full = _eval_bindings(authoritative, subject, checker)
            applicability_results = policy.applicability_pass(authoritative, subject)
            l4_failures = []
            for item in constraint_full:
                if item["result"] != "pass":
                    l4_failures.append({"layer": "L4", "rule_id": item["binding_id"],
                                        "failure_code": f"constraint_{item['result']}",
                                        "target_path": item["target_path"]})
            for receipt in applicability_results:
                if receipt.get("applicability") in ("unknown", "error"):
                    l4_failures.append({
                        "layer": "L4", "rule_id": receipt.get("binding_id"),
                        "failure_code": f"applicability_{receipt['applicability']}",
                        "target_path": "",
                    })
            constraint_dto = _dto_constraint_results(constraint_full)
            l4_precheck_report = {
                "constraints": constraint_dto,
                "applicability": applicability_results,
                "precheck_report_hash": sha256_ref(canonical_json({
                    "constraint_results": constraint_dto,
                    "applicability_results": applicability_results,
                })),
            }
            record_layer("L4", effective_gate=1.0, objects=[])

            # ---- L5 (D-AUTH) ----
            L5_gate = layers.compute_effective_gate("L5", {"layer_gates": layer_gates})
            L5_activation = layers.model_role_activation("L5", L5_gate["effective_gate"])
            l5_objects: list = []
            option_missing = False
            if not l4_failures:
                nodes_now = _graph_nodes(graph)
                choice_node = nodes_now.get(choice_id) if choice_id else None
                rec = (choice_node or {}).get("recommendation")
                l5_option = rec.get("option") if isinstance(rec, dict) else None
                option_ids = {o.get("option_id")
                              for o in (choice_node or {}).get("options") or []
                              if isinstance(o, dict)}
                delegated = (gate_policy.get("allowed_options_by_choice") or
                             {}).get(choice_id)
                if not l5_option or l5_option not in option_ids:
                    option_missing = True
                    failure = {"layer": "L6", "proposition_id": choice_id,
                               "failure_code": "no_preselected_option", "target_path": ""}
                elif delegated is not None and l5_option not in delegated:
                    option_missing = True
                    failure = {"layer": "L6", "proposition_id": choice_id,
                               "failure_code": "option_not_delegated", "target_path": ""}
                else:
                    adr_id = protocol["id_slots"]["adr"][0]
                    if entry != "l5":
                        l5_entry_snapshot = copy.deepcopy(graph)
                    author_context = {
                        "author_input_option_id": l5_option,
                        "recommendation_ref": sha256_ref(canonical_json(
                            {"choice_id": choice_id, "option": l5_option})),
                        "selection_policy_hash": sha256_ref(canonical_json(
                            protocol["preselection_policy"])),
                        "precheck_report_hash": l4_precheck_report["precheck_report_hash"],
                    }
                    if L5_activation["allowed"]:
                        before = _graph_nodes(graph)
                        _res, new_graph, _call = model_call("L5", "D-AUTH")
                        if model_failed_class is not None:
                            record_layer("L5", effective_gate=L5_gate["effective_gate"],
                                         objects=[], delta={"model_failure": True})
                            if register_model_failure():
                                stop_reason = "evaluation_input_error"
                        elif new_graph is not None:
                            graph = new_graph
                            after = _graph_nodes(graph)
                            l5_objects = [_layer_ref(n, "D-AUTH")
                                          for nid, n in sorted(after.items())
                                          if nid not in before]
                            graph = _add_deterministic_edges(
                                graph, option_id=l5_option, adr_id=adr_id,
                                choice_id=choice_id)
                            accepted_candidate = copy.deepcopy(graph)
                            record_layer("L5", effective_gate=L5_gate["effective_gate"],
                                         objects=l5_objects)
                    else:
                        record_layer("L5", effective_gate=L5_gate["effective_gate"],
                                     objects=[])
            else:
                record_layer("L5", effective_gate=L5_gate["effective_gate"], objects=[])

            if stop_reason is None and failure is None and model_failed_class is None:
                l5_topology_codes = _post_l5_precheck(graph)
                if accepted_candidate is not None:
                    accepted_candidate = copy.deepcopy(graph)

            # ---- L6 full re-evaluation ----
            if stop_reason is None and failure is None and model_failed_class is None:
                subject = _build_subject(graph, bundle_view, choice_id) if choice_id else {}
                checker = _reference_checker(graph, bundle_view)
                constraint_full = _eval_bindings(authoritative, subject, checker)
                applicability_results = policy.applicability_pass(authoritative, subject)
                constraint_dto = _dto_constraint_results(constraint_full)
                bitmap = layers.capability_bitmap(attempt_layer_runs)
                try:
                    assess_dto, assess_raw = _assess_all(
                        protocol=protocol, bundle_view=bundle_view, graph=graph,
                        capability_bitmap=bitmap,
                        required_propositions=required_propositions)
                except StructuredInputError as exc:
                    if exc.code in ("unsupported_conflict_type", "unsupported_attack_target"):
                        assess_dto, assess_raw = [], {}
                        failure = {"layer": "L6", "proposition_id": "",
                                   "failure_code": exc.code, "target_path": ""}
                    else:
                        raise
                gate_decision = _gate_decision(
                    policy=policy, graph=graph, constraint_results=constraint_dto,
                    assess_results=assess_raw,
                    applicability_results=applicability_results,
                    bindings=authoritative, subject=subject, gate_policy=gate_policy)
                gate_evaluated = True
                record_layer("L6", effective_gate=1.0, objects=[])
                if failure is None:
                    failures = _derive_failures(
                        constraint_full=constraint_full,
                        applicability=applicability_results,
                        assess_raw=assess_raw, gate_decision=gate_decision,
                        required_propositions=required_propositions)
                    for code in l5_topology_codes:
                        failures.append({"layer": "L5", "failure_code": f"native_topology:{code}",
                                         "target_path": ""})
                    if not failures and gate_decision["handoff_publishable"]:
                        stop_reason = "publishable_candidate_found"
                    elif not failures:
                        stop_reason = "no_actionable_feedback"
                    else:
                        failure = {"failures": failures}

                if failure is None and stop_reason == "publishable_candidate_found":
                    try:
                        materialized = Materializer(
                            expected_choice_ids=gate_policy["expected_choice_ids"]
                        ).materialize(graph, proposed_option_id=l5_option)
                    except StructuredInputError as exc:
                        failure = {"layer": "L6", "proposition_id": choice_id,
                                   "failure_code": exc.code, "target_path": ""}
                        stop_reason = None
                        gate_decision = {
                            "handoff_publishable": False,
                            "reason_codes": sorted(set(gate_decision["reason_codes"])
                                                   | {exc.code}),
                            "per_choice": gate_decision["per_choice"],
                        }
                    else:
                        post_ok, post_code, post_raw = _post_materialization_check(
                            protocol=protocol, bundle_view=bundle_view, bundle=bundle,
                            materialized=materialized,
                            required_propositions=required_propositions,
                            pre_raw=assess_raw,
                            subject=(_build_subject(materialized, bundle_view, choice_id)
                                     if choice_id else {}),
                            policy=policy, gate_policy=gate_policy,
                            authoritative=authoritative,
                        )
                        if post_raw:
                            usage_keys |= _audit_world_usage(
                                store=store, run_id=run_id, attempt_index=attempt,
                                stage="post_materialization", assess_raw=post_raw,
                                protocol=protocol, bundle_view=bundle_view)
                        projected_record = _make_record(
                            run_id=run_id, attempt=attempt, base_graph=base_graph,
                            graph=graph, previous_feedback=previous_feedback,
                            attempt_failures=[], assess_dto=assess_dto,
                            gate_decision=gate_decision, gate_evaluated=True,
                            loop_stop_reason="publishable_candidate_found")
                        chain_hash = recompile.attempt_chain(
                            records + [projected_record])["candidate_attempt_chain_hash"]
                        if not post_ok:
                            evidence = execute_release_flow(
                                graph=materialized,
                                official_graph=graph,
                                run_root=work_dir,
                                candidate_attempt_chain_hash=chain_hash,
                                bundle_hash=bundle["bundle_hash"],
                                report_hash=sha256_ref(canonical_json({
                                    "candidate_graph": graph,
                                    "gate_decision": gate_decision,
                                })),
                                envelope_hash=None,
                                inject_failure=inject_failure,
                                post_gate_failure=post_code,
                            )
                            last_evidence = evidence
                            last_post_conditions_ok = False
                            stop_reason = "publishable_candidate_found"
                        else:
                            evidence = execute_release_flow(
                                graph=materialized,
                                official_graph=graph,
                                run_root=work_dir,
                                candidate_attempt_chain_hash=chain_hash,
                                bundle_hash=bundle["bundle_hash"],
                                report_hash=post_code,
                                envelope_hash=None,
                                inject_failure=inject_failure,
                            )
                            last_evidence = evidence
                            last_post_conditions_ok = True
                            stop_reason = "publishable_candidate_found"
                        last_chain_hash = chain_hash

        # ---- attempt-level result snapshot ----
        if accepted_candidate is not None:
            last_candidate = accepted_candidate
            snapshot_dir = work_dir / "derived" / "candidates" / f"attempt-{attempt}"
            snapshot_dir.mkdir(parents=True, exist_ok=True)
            (snapshot_dir / "graph.json").write_text(
                json.dumps(accepted_candidate, ensure_ascii=False, indent=1) + "\n",
                encoding="utf-8")
        layer_runs_complete = _complete_layer_runs(attempt_layer_runs, chain)
        last_layer_runs_dto = [_layer_dto_entry(r) for r in layer_runs_complete]
        last_constraint_results_dto = _dto_constraint_results(constraint_full)
        last_applicability_results = applicability_results
        last_assess_results_dto = assess_dto
        last_gate_decision = gate_decision

        attempt_failures: list = []
        if failure is not None and "failures" in failure:
            attempt_failures = failure["failures"]
        elif failure is not None:
            attempt_failures = [failure]

        if assess_raw:
            usage_keys |= _audit_world_usage(
                store=store, run_id=run_id, attempt_index=attempt,
                stage="pre_gate", assess_raw=assess_raw, protocol=protocol,
                bundle_view=bundle_view)

        attempt_stop = stop_reason
        if stop_reason is None:
            fingerprint = recompile.failure_fingerprint(attempt_failures)
            if not attempt_failures:
                attempt_stop = "no_actionable_feedback"
            elif fingerprint is not None and fingerprint == prev_fingerprint:
                attempt_stop = "repeated_failure_fingerprint"
            elif attempt == max_attempts - 1:
                attempt_stop = "max_attempts_exhausted"
            else:
                packet = recompile.feedback_packet(attempt_failures, bundle_view)
                if not any(packet.values()):
                    attempt_stop = "no_actionable_feedback"
                else:
                    next_layer = recompile.next_reentry_layer(attempt_failures)
                    reentry = next_layer if next_layer in ("L3", "L5") else "L3"
                    prev_fingerprint = fingerprint

        record = _make_record(
            run_id=run_id, attempt=attempt, base_graph=base_graph, graph=graph,
            previous_feedback=previous_feedback, attempt_failures=attempt_failures,
            assess_dto=assess_dto, gate_decision=gate_decision,
            gate_evaluated=gate_evaluated, loop_stop_reason=attempt_stop)
        records.append(record)
        prev_failures = attempt_failures
        if stop_reason is None and attempt_stop is not None:
            stop_reason = attempt_stop

        if stop_reason is not None:
            break

    final_stop = stop_reason or "max_attempts_exhausted"
    evidence = last_evidence
    if final_stop != "publishable_candidate_found" and last_candidate is not None:
        probe = _build_probe_graph(last_candidate, gate_policy=gate_policy,
                                   protocol=protocol, bundle_view=bundle_view)
        draft_gate_hash = sha256_ref(canonical_json(last_gate_decision))
        evidence = execute_release_flow(
            graph=last_candidate,
            official_graph=last_candidate,
            run_root=work_dir,
            candidate_attempt_chain_hash=recompile.attempt_chain(
                records)["candidate_attempt_chain_hash"],
            bundle_hash=bundle["bundle_hash"],
            report_hash=sha256_ref(canonical_json({
                "candidate_graph": last_candidate,
                "gate_decision": last_gate_decision,
            })),
            envelope_hash=None,
            knowledge_blocked=True,
            inject_failure=inject_failure,
            probe_graph=probe,
            draft_stop_reason=final_stop,
            draft_gate_report_hash=draft_gate_hash,
        )
        last_evidence = evidence

    chain_result = recompile.attempt_chain(records)
    if last_chain_hash != chain_result["candidate_attempt_chain_hash"]:
        last_chain_hash = chain_result["candidate_attempt_chain_hash"]

    receipts = _filter_usage_receipts(store, usage_keys)
    ul2_evidence = _aggregate_ul2(
        expected_view_refs=sorted(expected_view_refs), ul2_records=ul2_records,
        authoritative=authoritative, bundle_view=bundle_view)
    release_result = (_release_result(evidence, post_conditions_ok=last_post_conditions_ok)
                      if evidence is not None else _empty_release_result())
    candidate_out = last_candidate
    layer_runs_out = last_layer_runs_dto if last_candidate is not None else []
    constraint_out = last_constraint_results_dto if last_candidate is not None else []
    applicability_out = last_applicability_results if last_candidate is not None else []
    assess_out = last_assess_results_dto if last_candidate is not None else []
    gate_out = last_gate_decision if last_candidate is not None else _empty_gate_decision()
    gate_reason_codes = list(gate_out.get("reason_codes") or [])
    native_results = _native_chain_results(evidence) if evidence is not None else []

    return {
        "candidate_graph": candidate_out,
        "attempt_chain": chain_result,
        "layer_runs": layer_runs_out,
        "constraint_results": constraint_out,
        "applicability_results": applicability_out,
        "assess_results": assess_out,
        "gate_decision": gate_out,
        "gate_reason_codes": gate_reason_codes,
        "native_chain_results": native_results,
        "release_result": release_result,
        "usage_log_receipts": receipts,
        "ul2_evidence": ul2_evidence,
        "rendered_context_refs": ul2_evidence["rendered_context_refs"],
        "calls": calls,
    }


def _complete_layer_runs(attempt_layer_runs: list, chain: str | None) -> list:
    """补齐未记录的层条目（每 attempt 恰 L0–L6 七条、顺序固定）。"""
    present = {run.get("layer"): run for run in attempt_layer_runs}
    out = []
    for layer in layers.LAYERS:
        if layer in present:
            out.append(present[layer])
        else:
            out.append(_skipped_entry(layer, 1.0 if layer in ("L0", "L4", "L6") else 0.0,
                                      chain or "", "not_run"))
    return out


def _post_materialization_check(*, protocol: dict, bundle_view: dict, bundle: dict,
                                materialized: dict, required_propositions: list,
                                pre_raw: dict, authoritative: list, subject: dict,
                                policy: GatePolicy, gate_policy: dict):
    """§5.5：post-materialization 重算与条件；返回 (ok, report_hash_or_code, post_raw)。"""
    bitmap = {layer: True for layer in layers.LAYERS}
    assess_dto, post_raw = _assess_all(
        protocol=protocol, bundle_view=bundle_view, graph=materialized,
        capability_bitmap=bitmap, required_propositions=required_propositions)
    checker = _reference_checker(materialized, bundle_view)
    constraint_full = _eval_bindings(authoritative, subject, checker)
    constraint_dto = _dto_constraint_results(constraint_full)
    applicability_results = policy.applicability_pass(authoritative, subject)
    post_decision = _gate_decision(
        policy=policy, graph=materialized, constraint_results=constraint_dto,
        assess_results=post_raw, applicability_results=applicability_results,
        bindings=authoritative, subject=subject, gate_policy=gate_policy)
    graph_hash = sha256_ref(canonical_json(materialized))
    report_post = bridge.build_report(
        bundle,
        graph_hash=graph_hash,
        assessment_input_hashes=[entry["result_hash"] for entry in assess_dto],
        constraint_results=constraint_dto,
    )
    if post_decision["handoff_publishable"] is not True:
        return False, "post_gate_assess_mismatch", post_raw
    for policy_entry in required_propositions:
        proposition_id = policy_entry["proposition_id"]
        allowed = set(policy_entry.get("allowed_grades") or [])
        post_result = post_raw.get(proposition_id) or {}
        if post_result.get("grade") not in allowed:
            return False, "post_gate_assess_mismatch", post_raw
        pre_result = pre_raw.get(proposition_id) or {}
        pre_grade = pre_result.get("grade")
        post_grade = post_result.get("grade")
        if pre_grade in GRADE_ORDER and post_grade in GRADE_ORDER:
            if GRADE_ORDER.index(post_grade) < GRADE_ORDER.index(pre_grade):
                return False, "post_gate_assess_mismatch", post_raw
    if report_post.get("graph_hash") != graph_hash:
        return False, "post_gate_report_mismatch", post_raw
    recomputed = bridge.build_report(
        bundle,
        graph_hash=graph_hash,
        assessment_input_hashes=[entry["result_hash"] for entry in assess_dto],
        constraint_results=constraint_dto,
    )
    if recomputed != report_post:
        return False, "post_gate_report_mismatch", post_raw
    return True, report_post["report_hash"], post_raw


def _build_probe_graph(candidate: dict, *, gate_policy: dict, protocol: dict,
                       bundle_view: dict) -> dict:
    """knowledge_blocked 的 probe_graph：确定性临时物化副本（不写回 work_dir）。"""
    probe = copy.deepcopy(candidate)
    expected = gate_policy.get("expected_choice_ids") or []
    if not expected:
        return probe
    choice_id = expected[0]
    for node in probe.get("nodes") or []:
        if not isinstance(node, dict) or node.get("id") != choice_id:
            continue
        options = [o.get("option_id") for o in node.get("options") or [] if isinstance(o, dict)]
        rec = node.get("recommendation")
        option = rec.get("option") if isinstance(rec, dict) else None
        if option not in options:
            option = options[0] if options else None
        if option is not None:
            node["chosen"] = option
        node["status"] = "defaulted"
    for node in probe.get("nodes") or []:
        if isinstance(node, dict) and node.get("type") == _T_ADR:
            node["status"] = "accepted"
            node["approved_by"] = "self"
    return probe


def _filter_usage_receipts(store: Store, usage_keys: set) -> list:
    if not usage_keys:
        return []
    out = []
    for record in store.usage_records():
        key = (record.get("assessment_occurrence_id"), record.get("world_ref"))
        if key in usage_keys:
            out.append(record)
    out.sort(key=lambda r: str(r.get("usage_id")))
    return out


def _aggregate_ul2(*, expected_view_refs: list, ul2_records: list,
                   authoritative: list, bundle_view: dict) -> dict:
    rendered = sorted({ref for record in ul2_records
                       for ref in record["rendered_context_refs"]})
    actual = sorted({ref for record in ul2_records for ref in record["actual_view_refs"]})
    render_blocks = [h for record in ul2_records for h in record["render_block_hashes"]]
    request_blocks = [h for record in ul2_records for h in record["request_block_hashes"]]
    mismatches = [m for record in ul2_records for m in record["content_hash_mismatches"]]
    referenced = _referenced_context_ids(authoritative)
    return {
        "expected_view_refs": sorted(set(expected_view_refs)),
        "rendered_context_refs": rendered,
        "actual_view_refs": actual,
        "render_block_hashes": render_blocks,
        "request_block_hashes": request_blocks,
        "referenced_context_ids": referenced,
        "content_hash_mismatches": mismatches,
        "quote_verified": _quote_verified(referenced, bundle_view, authoritative),
    }
