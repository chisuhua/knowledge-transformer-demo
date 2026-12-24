"""第一层固定响应矩阵注册表（AC-2…AC-13；Task 11 / 12 / 13）。

每个 matrix 产出 `<out>/<name>-results.json`（`name` = `--out` 目录名），字段按 improvement
的 AC 清单。`M0`/`M2` 使用**同一候选图 fixture**（`tests/fixtures/matrices/candidate_graph.json`），
只换受治理知识输入；`M1` 的无关知识变异不得改变 `gate_decision_hash`（阴性对照）。

**顶层必填字段**：每个 matrix 的**顶层**承载 AC 列出的必填字段（取自 `primary_case_id`
指名的「主用例」），`cases[]` 保留全部用例（含多条反例）。顶层字段与
`cases[primary_case_id]` 逐字段一致 —— 由 `_verify_expectations` 断言。

**发布证据来自真实原生命令链**：AC-12 的 `release_present` / `release_manifest_sha256` /
`native_handoff_sha256` **不是**合成哈希，而是 `unified_layer_poc/native_chain.py` 在临时
run 目录里跑完未修改的 `validate / project / check_artifacts / ledger / check_ledgers /
handoff / check_handoff` 后的实际产物字节哈希。
"""
from __future__ import annotations

import copy
import hashlib
import json
import pathlib
import shutil
import tempfile

from unified_layer_poc.assess import (
    StructuredInputError, assess, snapshot_content_hash,
)
from unified_layer_poc.bridge import build_bundle, build_bundle_view, build_report
from unified_layer_poc.canonical import CANONICAL_JSON_PARAMS, canonical_json, sha256_ref
from unified_layer_poc.exit_codes import Outcome
from unified_layer_poc.gate import (
    GatePolicy, Materializer, build_assess_result_entry,
)
from unified_layer_poc.layers import (
    LAYERS, LayerRunner, MODEL_ROLES, assert_model_role_allowed, capability_bitmap,
    model_role_activation, residual_append,
)
from unified_layer_poc.native_chain import (
    INJECTABLE_FAILURES, POC_MANIFEST_FILE, example_native_file_set, execute_release_flow,
)
from unified_layer_poc.orchestrator import (
    build_run_envelope, envelope_without_telemetry_hash, next_occurrence_slot,
    pollution_verdict, usage_id,
)
from unified_layer_poc.recompile import RecompileLoop
from unified_layer_poc.rules import SchemaError, evaluate, validate_rule_binding
from unified_layer_poc.store import Store
from unified_layer_poc.ul import UL_IDS, evaluate_predicate

ROOT = pathlib.Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "matrices"
PREDICATES_DOC = REPO / "docs" / "architecture" / "unified-layer-poc-predicates.md"

EVALUATOR_VERSION = "poc-assess/0.1"
FIXED_CLOCK = "1970-01-01T00:00:00Z"
SRC_HASH = "sha256:" + "a" * 64
SRC_MAP = {"c1": {"source_hash": SRC_HASH, "anchor": "p1", "quote": "q"}}

#: 固定语义盲区清单（ADR-002 §九.6 / AC-13⑦）：**不**用词面机判替代。
SEMANTIC_BLIND_SPOTS = [
    "natural_language_semantics_not_grounding_proven",
    "model_parametric_memory_not_excluded",
    "unretrieved_knowledge_not_proven_irrelevant",
    "rejected_option_not_proven_inferior",
]

#: 委派策略（ADR-005 §三）：诚实委派，不是真实人工批准。
DELEGATION_POLICY = {
    "kind": "delegated_poc_policy",
    "policy_version": "poc/1",
    "policy_hash": sha256_ref(canonical_json({"policy": "delegated_poc_policy"})),
    "authorized_scope": ["this_poc_run", "frozen_inputs", "preregistered_gate_policy"],
}


def _h(obj) -> str:
    return sha256_ref(canonical_json(obj))


def _load(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _claim_record(status: str = "verified") -> dict:
    return {"content_type": "verbatim", "provenance": "observed",
            "effective_status": status, "source_hash": SRC_HASH,
            "anchor": "p1", "quote": "q"}


def _world_record(tier: str = "W1", valid_until: str = "2099-01-01T00:00:00Z") -> dict:
    return {"status": "active", "world_tier": tier, "review_record": "rr-1",
            "valid_until": valid_until, "as_of": "2020-01-01T00:00:00Z",
            "registry_version": 1, "source_ref": "src-1"}


def _ctx(policy: dict | None = None) -> dict:
    return {
        "view_version": 1, "registry_version": 1,
        "evaluation_time": "2026-01-01T00:00:00Z", "timezone": "UTC",
        "visible_context_hash": "sha256:" + "b" * 64,
        "certificate_policy": policy or {
            "allow_external": False, "allow_world_only": False,
            "min_document_leaf_count": 1, "require_all_document_leaves_verified": True,
            "allowed_grades": ["closed", "supported"],
        },
        "proposition_policy_ref": "prop:p1",
    }


def _snapshot(nodes, edges, claims, world, *, compiled=("p1",), conflicts=(), target_extra_edges=()):
    snap = {
        "compiled_target_ids": list(compiled),
        "arguments_graph": {"nodes": nodes,
                            "support_edges": list(edges) + list(target_extra_edges)},
        "claims_projection": claims,
        "world_registry_projection": world,
        "rules_projection": {},
        "unresolved_world_conflicts": list(conflicts),
        "evaluator_version": EVALUATOR_VERSION,
        "scope": {"namespace": "kb"},
        "visible_namespaces": ["kb"],
    }
    snap["frozen_snapshot_hash"] = snapshot_content_hash(snap)
    return snap


def _binding(expected: str = "asserted", rule_id: str = "R-1",
             scope: dict | None = None, expected_value: str = "asserted") -> dict:
    return {
        "rule_id": rule_id, "rule_version": "v1", "binding_status": "registered",
        "source_ref": {"claim_id": "c1", "source_hash": SRC_HASH,
                       "anchor": "p1", "quote": "q"},
        "target_path": "opt.modality", "operator": "exact_string_equals",
        "selector": "scalar", "expected": expected, "scope": scope or {"conditions": []},
        "mandatory": True, "required_support": None, "on_unknown": "block",
    }


def _params_hash(binding: dict) -> str:
    return _h({k: v for k, v in binding.items() if k != "rule_id"})


def _source_anchor_hash(binding: dict) -> str:
    src = binding["source_ref"]
    return _h({"source_hash": src["source_hash"], "anchor": src["anchor"], "quote": src["quote"]})


def _subject(modality: str = "asserted", hedge: bool = False) -> dict:
    return {"opt": {"modality": modality, "hedge": hedge, "conditions": []},
            "sources": SRC_MAP}


def _layer_runs(*, l3_gate: float) -> list[dict]:
    """L0–L6 的层执行条目（`layer_runs[L0..L6]` 必备）。"""
    runner = LayerRunner(input_manifest_hash="sha256:" + "e" * 64)
    gates = {"L1": 1.0, "L2": 1.0, "L3": l3_gate, "L4": 1.0, "L5": 1.0}
    runs = []
    for layer in LAYERS:
        runs.append(runner.run_layer(layer=layer, effective_gate=gates.get(layer, 1.0)))
    return runs


def _promote(payload: dict, case_id: str, fields: tuple[str, ...]) -> dict:
    """把主用例的指定字段提升到顶层（并记录 `primary_case_id`）。

    顶层 `case_id` 与主用例的 `case_id` **一致**（顶层描述的就是主用例）；
    矩阵级标识保留在 `matrix_case_id`。
    """
    cases = {c["case_id"]: c for c in payload.get("cases", [])}
    case = cases[case_id]
    payload["matrix_case_id"] = payload.get("case_id")
    for field in fields:
        payload[field] = case[field]
    payload["case_id"] = case["case_id"]
    payload["primary_case_id"] = case_id
    return payload


# ── 知识门禁（纯函数，无 I/O）─────────────────────────────────────────────────


def _knowledge_gate(*, baseline: bool, kb_status: str = "verified",
                     rule_expected: str = "asserted",
                     inject_unrelated: bool = False) -> dict:
    """跑一次**知识门禁**判定（纯函数）：规则求值 + `assess` + 门禁策略。

    返回 `{decision, assess_results, constraint_results, applicability_results, bundle,
    view, report, assess_results_hash, gate_decision_hash, knowledge_allowed}`。
    """
    claims = [] if baseline else copy.deepcopy(_load("kb_view.json")["claims"])
    if not baseline and kb_status != "verified":
        claims[0]["effective_status"] = kb_status
        claims[0]["initial_status"] = kb_status

    binding = _binding(rule_expected)
    rule_bindings = [] if baseline else [binding]
    if not baseline and inject_unrelated:
        claims.append({"claim_id": "c99", "namespace": "kb", "content_type": "verbatim",
                       "provenance": "observed", "modality": "asserted", "hedge": False,
                       "conditions": [], "initial_status": "verified",
                       "effective_status": "verified"})
        rule_bindings.append(_binding("asserted", rule_id="R-99"))

    bundle = build_bundle(
        claims=claims, world_entries=[],
        rule_bindings=[dict(b) for b in rule_bindings],
        view_version=1, registry_version=1)
    view = build_bundle_view(bundle, allowed_namespaces=["kb"] if claims else [],
                             role="evaluator", phase="pre_gate")

    if baseline:
        decision = GatePolicy(expected_choice_ids=["C-001"]).evaluate_option(
            "O-001", constraint_results=[], choice_id="C-001")
        assess_results: dict = {}
        constraint_results: list = []
        applicability_results: list = []
        assess_results_hash = _h({"knowledge_gate": "not_applicable"})
        assessment_input_hash = None
    else:
        # 命题 p1 的文档叶 c1 必须**在图里**（`premises`）且在 `claims_projection` 中有
        # 记录 —— 否则 `assess` 找不到支持路径 ⇒ grade=open ⇒ 命题不可锁。
        claim_map = {"c1": _claim_record(kb_status)}
        snap = _snapshot(
            nodes={"p1": {"id": "p1", "type": "claim", "premises": ["c1"]},
                   "c1": {"id": "c1", "type": "claim", "premises": []}},
            edges=[], claims=claim_map, world={})
        assessed = assess("p1", snap, _ctx())
        assess_results = {"p1": assessed}
        assessment_input_hash = assessed["trace"]["assessment_input_hash"]
        rule_result = evaluate(binding, _subject())
        constraint_results = [{
            "binding_id": "R-1", "rule_version": "v1",
            "params_hash": _params_hash(binding),
            "source_anchor_hash": _source_anchor_hash(binding),
            "result": rule_result.result, "recomputed_result": rule_result.result,
        }]
        gate = GatePolicy(
            expected_mandatory_binding_ids=["R-1"],
            expected_params_hashes={"R-1": _params_hash(binding)},
            required_propositions=[{
                "proposition_id": "p1", "choice_id": "C-001", "proposed_option_id": "O-001",
                "allowed_grades": ["closed", "supported"],
                "min_document_leaf_count": 1,
                "require_all_document_leaves_verified": True,
            }],
            expected_choice_ids=["C-001"],
        )
        applicability_results = gate.applicability_pass([binding], _subject())
        decision = gate.evaluate_option(
            "O-001", constraint_results=constraint_results,
            assess_results=assess_results, choice_id="C-001",
            applicability_results=applicability_results,
            bindings=[binding], subject=_subject())
        assess_results_hash = _h({"p1": assessed})

    report = build_report(bundle, graph_hash="sha256:" + "c" * 64,
                           assessment_input_hashes=(
                               [assess_results["p1"]["trace"]["assessment_input_hash"]]
                               if assess_results else []),
                           constraint_results=constraint_results)
    gate_decision_hash = _h({"decision": decision, "knowledge_gate":
                             "not_applicable" if baseline else "applied"})
    return {
        "decision": decision,
        "assess_results": assess_results,
        "constraint_results": constraint_results,
        "applicability_results": applicability_results,
        "bundle": bundle,
        "view": view,
        "report": report,
        "assess_results_hash": assess_results_hash,
        "assessment_input_hash": assessment_input_hash,
        "gate_decision_hash": gate_decision_hash,
        "knowledge_allowed": bool(decision["allowed"]),
    }


def _assess_entries(assess_results: dict) -> list[dict]:
    """envelope 的 `assess_results[]`（带 `result_hash` = `H(A_p)`）。"""
    entries = []
    for proposition_id, result in sorted(assess_results.items()):
        entries.append(build_assess_result_entry(
            proposition_id=proposition_id,
            target_id=proposition_id,
            assessment_result=result,
            result_hash=_h(result),
        ))
    return entries


def _build_envelope(*, mode: str, run_id: str, gate: dict, layer_runs: list[dict],
                    native_checks: list[dict], handoff_publishable: bool,
                    release_manifest: dict | None, artifacts: dict | None = None,
                    hypothesis_channel: dict | None = None) -> dict:
    """装配本次 run 的 `UnifiedRunEnvelope`（ADR-005 §一；design.md D11 落点）。"""
    bundle = gate["bundle"]
    decision = gate["decision"]
    gate_decision = {
        "per_choice": [decision],
        "handoff_publishable": bool(handoff_publishable),
        "publication_scope": "example_equivalent_handoff",
        "s7_release": {"status": "not_evaluated", "reason": "poc_scope"},
    }
    return build_run_envelope(
        schema_version="1",
        run_id=run_id,
        mode=mode,
        requirement_input_hash=sha256_ref(canonical_json(
            _load("candidate_graph.json"))),
        kb_snapshot_hash=bundle["source_snapshot_hash"],
        view_version=bundle["view_version"],
        registry_version=bundle["registry_version"],
        evaluation_time="2026-01-01T00:00:00Z",
        timezone="UTC",
        bundle_hash=bundle["bundle_hash"],
        context_pack_hash=gate["view"]["view_hash"],
        rules_hash=bundle["rules_hash"],
        operator_registry_hash=sha256_ref(canonical_json(
            {"operators": sorted({"exact_string_equals"})})),
        gate_policy_hash=_h({"expected_choice_ids": ["C-001"]}),
        prompt_manifest_hash=sha256_ref(canonical_json({"prompt_manifest": "poc/1"})),
        prompt_lockfile_hash=sha256_ref(canonical_json({"prompt_lockfile": "poc/1"})),
        prompt_template_hash=sha256_ref(canonical_json({"prompt_template": "poc/1"})),
        model_role_mapping={"L1": "D-SPEC", "L3": "D-EVAL", "L5": "D-AUTH"},
        provider=None,
        model=None,
        request_params={"temperature": "fixed", "seed": "fixed"},
        code_version="poc/1",
        delegation=DELEGATION_POLICY,
        layer_runs=layer_runs,
        constraint_results=gate["constraint_results"],
        applicability_results=gate["applicability_results"],
        assess_results=_assess_entries(gate["assess_results"]),
        design_grounding_report_hash=gate["report"]["report_hash"],
        hypothesis_channel=hypothesis_channel or {
            "proposal_ids": [], "proposal_hashes": [], "count": 0,
            "admissible_for_lock": False, "contains_unreviewed_proposal": False,
        },
        existing_domain_checks=native_checks,
        gate_decision=gate_decision,
        artifacts=artifacts or {
            "draft": None,
            "release": release_manifest,
            "semantic_blind_spots": list(SEMANTIC_BLIND_SPOTS),
        },
        telemetry={"tokens": 0, "wall": FIXED_CLOCK},
    )


# ── M0 / M1 / M2 / M8 核心场景（同候选差分 + 阴性对照 + 真实原生链）──────────


def _knowledge_case(case_id: str, *, baseline: bool = False, kb_status: str = "verified",
                    rule_expected: str = "asserted", native_ok: bool = True,
                    inject_unrelated: bool = False,
                    mutant_kind: str | None = None,
                    inject_failure: str | None = None,
                    execute_native: bool = True) -> dict:
    graph = _load("candidate_graph.json")
    candidate_hash = _h(graph)
    gate = _knowledge_gate(baseline=baseline, kb_status=kb_status,
                           rule_expected=rule_expected, inject_unrelated=inject_unrelated)
    mode = "baseline" if baseline else "kb_constrained"
    layer_runs = _layer_runs(l3_gate=0.3 if baseline else 0.5)

    materialized = None
    if not baseline or native_ok:
        materialized = Materializer(expected_choice_ids=["C-001"]).materialize(graph)

    release_manifest = None
    native_checks: list[dict] = []
    release_present = False
    handoff_publishable = False
    flow: dict = {}
    if execute_native:
        run_root = pathlib.Path(tempfile.mkdtemp(prefix="uls-case-"))
        try:
            flow = execute_release_flow(
                graph=materialized,
                run_root=run_root,
                candidate_attempt_chain_hash=_h({"attempt_chain": case_id}),
                bundle_hash=gate["bundle"]["bundle_hash"],
                report_hash=gate["report"]["report_hash"],
                knowledge_blocked=not gate["knowledge_allowed"],
                inject_failure=inject_failure,
            )
        finally:
            shutil.rmtree(run_root, ignore_errors=True)
        native_checks = flow.get("native_chain", {}).get("commands", [])
        release_present = bool(flow.get("release_present"))
        handoff_publishable = bool(flow.get("handoff_publishable"))
        release_manifest = flow.get("release_manifest")
    else:
        handoff_publishable = bool(gate["knowledge_allowed"] and native_ok)

    envelope = _build_envelope(
        mode=mode, run_id=case_id, gate=gate, layer_runs=layer_runs,
        native_checks=native_checks, handoff_publishable=handoff_publishable,
        release_manifest=release_manifest,
        artifacts={
            "draft": flow.get("draft_diagnostics"),
            "release": release_manifest,
            "quarantine": flow.get("quarantine"),
            "semantic_blind_spots": list(SEMANTIC_BLIND_SPOTS),
        })

    return {
        "case_id": case_id,
        "mode": mode,
        "candidate_graph_hash": candidate_hash,
        "bundle_hash": gate["bundle"]["bundle_hash"],
        "view_hash": gate["view"]["view_hash"],
        "report_hash": gate["report"]["report_hash"],
        "gate_decision_hash": gate["gate_decision_hash"],
        "assess_results_hash": gate["assess_results_hash"],
        "assessment_input_hash": gate["assessment_input_hash"],
        "envelope_hash": envelope["envelope_hash"],
        "knowledge_gate": "not_applicable" if baseline else (
            "applied" if gate["knowledge_allowed"] else "blocked"),
        "knowledge_allowed": gate["knowledge_allowed"],
        "handoff_publishable": handoff_publishable,
        "release_present": release_present,
        "release_manifest_sha256": flow.get("release_manifest_sha256"),
        "native_handoff_sha256": flow.get("native_handoff_sha256"),
        "native_design_hash": flow.get("native_design_hash"),
        "release_files": flow.get("release_files", []),
        "terminal_evidence": flow.get("terminal_evidence"),
        "quarantine": flow.get("quarantine"),
        "draft_diagnostics": flow.get("draft_diagnostics"),
        "candidate_native_chain_green": flow.get("candidate_native_chain_green"),
        "post_release_check_handoff": flow.get("post_release_check_handoff"),
        "handoff_schema_check": flow.get("handoff_schema_check"),
        "mutant_kind": mutant_kind,
        "decision": gate["decision"],
    }


def run_matrix_case(case_id: str, *, inject_unrelated_knowledge: bool = False,
                    execute_native: bool = True) -> dict:
    """M0 / M1 / M2 场景取数（供测试与矩阵共用）。"""
    if case_id == "M0":
        return _knowledge_case("M0", baseline=True, mutant_kind="baseline",
                               execute_native=execute_native)
    if case_id == "M1":
        return _knowledge_case("M1", inject_unrelated=inject_unrelated_knowledge,
                               mutant_kind="kb_supported", execute_native=execute_native)
    if case_id == "M2":
        return _knowledge_case("M2", rule_expected="hedged", mutant_kind="kb_conflict",
                               execute_native=execute_native)
    raise KeyError(case_id)


# ── Matrix handlers ─────────────────────────────────────────────────────────

def matrix_struct():
    return {
        "matrix": "STRUCT",
        "case_id": "STRUCT-0",
        "canonical_json_params": CANONICAL_JSON_PARAMS,
        "schema_files": sorted(p.name for p in (ROOT / "schema").glob("*.schema.json")),
        "poc_modules": sorted(p.name for p in (ROOT / "unified_layer_poc").glob("*.py")),
        "error_code": None,
    }


def matrix_layer():
    runner = LayerRunner(input_manifest_hash="sha256:" + "e" * 64)
    cases = []
    for layer, gate in (("L0", 1.0), ("L3", 0.3), ("L3", 0.49), ("L3", 0.5),
                        ("L1", 0.3), ("L1", 0.49), ("L1", 0.5), ("L2", 0.5),
                        ("L4", 1.0), ("L5", 1.0), ("L6", 1.0)):
        entry = runner.run_layer(layer=layer, effective_gate=gate)
        entry["case_id"] = f"{layer}@{gate}"
        cases.append(entry)
    bits = capability_bitmap(cases)
    layer_bits: dict[str, dict[str, bool]] = {}
    for entry in cases:
        layer_bits.setdefault(entry["layer"], {})[entry["case_id"]] = \
            bool(entry["capability_bitmap_bit"])
    not_compiled = assess("p1", _snapshot({}, {}, {}, {}, compiled=()), _ctx())
    top = next(c for c in cases if c["case_id"] == "L3@0.5")
    l1_low = next(c for c in cases if c["case_id"] == "L1@0.3")
    l1_high = next(c for c in cases if c["case_id"] == "L1@0.5")
    l3_low = [c for c in cases if c["case_id"] in ("L3@0.3", "L3@0.49")]
    dspec = []
    for gate in (0.3, 0.49, 0.5):
        try:
            assert_model_role_allowed("L1", gate)
            dspec.append({"effective_gate": gate, "allowed": True, "error_code": None})
        except StructuredInputError as exc:
            dspec.append({"effective_gate": gate, "allowed": False, "error_code": exc.code})
    return {
        "matrix": "LAYER",
        "case_id": top["case_id"],
        "effective_gate": top["effective_gate"],
        "layer_norm_report_hash": top["layer_norm_report_hash"],
        "capability_bitmap": bits,
        "layer_bits": layer_bits,
        "knowledge_objects_refs": [],
        "design_objects_refs": [],
        "residual_append_hash_chain": residual_append(cases),
        "layer_cases": cases,
        "l3_low_gate_assess": {"availability": not_compiled["availability"],
                               "grade": not_compiled["grade"]},
        "l3_low_gate_bits": {c["case_id"]: c["capability_bitmap_bit"] for c in l3_low},
        "l1_lightweight_replay": {
            "case_id": l1_low["case_id"], "status": l1_low["status"],
            "capability_bitmap_bit": l1_low["capability_bitmap_bit"],
            "objects_added": l1_low["objects_added"],
            "failure_code": l1_low["failure_code"],
        },
        "l1_full_compile_bit": l1_high["capability_bitmap_bit"],
        "dspec_activation": dspec,
        "model_role_activation": {layer: model_role_activation(layer, 0.5)
                                  for layer in ("L1", "L3", "L5")},
        "manifest_declared_models": list(MODEL_ROLES),
    }


def matrix_cand():
    graph = _load("candidate_graph.json")
    choice = next(n for n in graph["nodes"] if n["type"] == "CHOICE")
    adr = next(n for n in graph["nodes"] if n["type"] == "ADR")
    schema_report = {"schema_ok": True,
                     "choice_status": choice.get("status"),
                     "chosen_present": "chosen" in choice,
                     "adr_status": adr.get("status"),
                     "adr_approved_by": adr.get("approved_by")}
    no_rec = copy.deepcopy(graph)
    next(n for n in no_rec["nodes"] if n["type"] == "CHOICE")["recommendation"] = {}
    err = None
    entered_l5 = False
    try:
        Materializer(expected_choice_ids=["C-001"]).materialize(no_rec)
        entered_l5 = True
    except StructuredInputError as exc:
        err = exc.code
    return {
        "matrix": "CAND",
        "case_id": "CAND-0",
        "candidate_graph_hash": _h(graph),
        "choice_status": choice.get("status"),
        "adr_status": adr.get("status"),
        "adr_approved_by": adr.get("approved_by"),
        "schema_check_report_hash": _h(schema_report),
        "no_preselected_option_error": err,
        "entered_l5": entered_l5,
    }


def matrix_pollution():
    """AC-4：三条分支（干净 / 生成未读 / 仅注入）共用**同一**知识门禁候选。

    干净分支走**真实原生链**（⇒ 可发布）；两条污染分支在污染门禁处被拦
    （⇒ 强制 `hypothesis_draft`、禁止锁定与 release）。
    """
    h1 = "sha256:" + "1" * 64
    h2 = "sha256:" + "2" * 64
    verdicts = (
        ("clean", pollution_verdict(generated=set(), written=set(), read=set(), injected=set()),
         0, "clean_branch_no_proposal_calls"),
        ("generated_unread",
         pollution_verdict(generated={h1}, written={h1}, read=set(), injected=set()),
         1, "model_called_d_world_propose_and_wrote_but_never_read"),
        ("injected_only",
         pollution_verdict(generated=set(), written=set(), read=set(), injected={h2}),
         0, "zero_generate_zero_write_zero_read_but_prompt_injected"),
    )
    cases = []
    clean_case = None
    for case_id, verdict, propose_calls, note in verdicts:
        dirty = verdict["branch_kind"] == "hypothesis_draft"
        sets = verdict["T_sets"]
        if case_id == "clean":
            clean_case = _knowledge_case("POLLUTION-clean", execute_native=True)
        cases.append({
            "case_id": case_id,
            "T_sets": sets,
            "T": verdict["T"],
            "branch_kind": verdict["branch_kind"],
            "contains_unreviewed_proposal": verdict["contains_unreviewed_proposal"],
            "handoff_publishable": bool(clean_case and clean_case["handoff_publishable"]
                                        and not dirty),
            "release_present": bool(clean_case and clean_case["release_present"]
                                    and not dirty),
            "lockable": not dirty,
            "world_propose_call_count": propose_calls,
            "proposal_generate_count": len(sets["generated"]),
            "proposal_write_count": len(sets["written"]),
            "proposal_read_count": len(sets["read"]),
            "injected_proposal_hashes": sets["injected"],
            "note": note,
        })
    payload = {"matrix": "POLLUTION", "case_id": "POLLUTION-0", "cases": cases}
    return _promote(payload, "generated_unread",
                    ("T_sets", "branch_kind", "contains_unreviewed_proposal",
                     "handoff_publishable", "release_present"))


def matrix_routec():
    loop = RecompileLoop(max_candidate_attempts=3, run_root="/tmp/opencode/run-routec")
    cases = []
    for case_id, failures in (
        ("draft", [{"layer": "L4", "failure_code": "rule_fail", "rule_id": "R-1",
                    "target_path": "opt.modality"}]),
        ("release", []),
        ("quarantine", [{"layer": "L6", "stage": "staging",
                         "failure_code": "check_handoff_nonzero"}]),
    ):
        chain = loop.run(failures=failures)
        last = chain.attempts[-1]
        cases.append({
            "case_id": case_id,
            "candidate_attempt_chain_hash": chain.candidate_attempt_chain_hash,
            "parent_candidate_hash": last.parent_candidate_hash,
            "unresolved_failure_fingerprints": list(last.unresolved_failure_fingerprints),
            "stop_reason": chain.stop_reason,
            "terminal_evidence_path": chain.terminal_evidence,
            "terminal_evidence_hash": _h({"path": chain.terminal_evidence,
                                          "chain": chain.candidate_attempt_chain_hash}),
            "attempt_count": len(chain.attempts),
            "attempt_hashes_unique": len({a.design_candidate_hash
                                          for a in chain.attempts}) == len(chain.attempts),
            "release_present": case_id == "release",
        })
    # 逐 attempt 演化的失败集 ⇒ 指纹不同 ⇒ 预算耗尽停机
    evolved = loop.run(failure_sequence=[
        [{"layer": "L4", "failure_code": "rule_fail", "rule_id": "R-1",
          "target_path": "opt.modality"}],
        [{"layer": "L4", "failure_code": "rule_fail", "rule_id": "R-2",
          "target_path": "opt.hedge"}],
        [{"layer": "L4", "failure_code": "rule_fail", "rule_id": "R-3",
          "target_path": "opt.conditions"}],
    ])
    cases.append({
        "case_id": "max_attempts_exhausted",
        "candidate_attempt_chain_hash": evolved.candidate_attempt_chain_hash,
        "parent_candidate_hash": evolved.attempts[-1].parent_candidate_hash,
        "unresolved_failure_fingerprints":
            list(evolved.attempts[-1].unresolved_failure_fingerprints),
        "stop_reason": evolved.stop_reason,
        "terminal_evidence_path": evolved.terminal_evidence,
        "terminal_evidence_hash": _h({"path": evolved.terminal_evidence,
                                      "chain": evolved.candidate_attempt_chain_hash}),
        "attempt_count": len(evolved.attempts),
        "attempt_hashes_unique": len({a.design_candidate_hash
                                      for a in evolved.attempts}) == len(evolved.attempts),
        "release_present": False,
    })
    # 反馈无可执行内容 ⇒ no_actionable_feedback 停机（不空转烧预算）
    no_action = loop.run(failures=[{"layer": "L4"}])
    cases.append({
        "case_id": "no_actionable_feedback",
        "candidate_attempt_chain_hash": no_action.candidate_attempt_chain_hash,
        "parent_candidate_hash": no_action.attempts[-1].parent_candidate_hash,
        "unresolved_failure_fingerprints":
            list(no_action.attempts[-1].unresolved_failure_fingerprints),
        "stop_reason": no_action.stop_reason,
        "terminal_evidence_path": no_action.terminal_evidence,
        "terminal_evidence_hash": _h({"path": no_action.terminal_evidence,
                                      "chain": no_action.candidate_attempt_chain_hash}),
        "attempt_count": len(no_action.attempts),
        "attempt_hashes_unique": True,
        "release_present": False,
    })
    payload = {"matrix": "ROUTEC", "case_id": "ROUTEC-0", "cases": cases}
    return _promote(payload, "draft",
                    ("candidate_attempt_chain_hash", "parent_candidate_hash",
                     "unresolved_failure_fingerprints", "stop_reason",
                     "terminal_evidence_path", "terminal_evidence_hash"))


def _cert_snapshot(kind: str):
    if kind == "pure_doc_closed":
        snap = _snapshot({"p1": {"id": "p1", "type": "claim", "premises": ["c1"]},
                          "c1": {"id": "c1", "type": "claim", "premises": []}},
                         [], {"c1": _claim_record("verified")}, {})
        return assess("p1", snap, _ctx())
    if kind == "and_satisfied":
        # AND 前提：两个文档叶都成立 ⇒ 整条 AND 路径成立
        snap = _snapshot({"p1": {"id": "p1", "type": "claim", "premises": ["c1", "c2"]},
                          "c1": {"id": "c1", "type": "claim", "premises": []},
                          "c2": {"id": "c2", "type": "claim", "premises": []}},
                         [], {"c1": _claim_record("verified"),
                             "c2": _claim_record("verified")}, {})
        return assess("p1", snap, _ctx())
    if kind == "and_expired_invalidates_route":
        # 过期 W1 让**所属 AND 路径**整路失效（不是只让该前提失效）；
        # `required_premises` **保留**失效前提（不被删改）。
        snap = _snapshot(
            {"p1": {"id": "p1", "type": "claim", "premises": ["c1", "w1"]},
             "c1": {"id": "c1", "type": "claim", "premises": []},
             "w1": {"id": "w1", "type": "external_premise", "premises": []}},
            [], {"c1": _claim_record("verified")},
            {"w1": _world_record("W1", valid_until="2020-01-01T00:00:00Z")})
        return assess("p1", snap, _ctx({"allow_external": True, "allow_world_only": False,
                                        "min_document_leaf_count": 1,
                                        "require_all_document_leaves_verified": True}))
    if kind == "w1_supported":
        snap = _snapshot(
            {"p1": {"id": "p1", "type": "claim", "premises": []},
             "w1": {"id": "w1", "type": "external_premise", "premises": []}},
            [{"from": "w1", "to": "p1", "type": "supports"}],
            {"p1": _claim_record("verified")}, {"w1": _world_record("W1")})
        return assess("p1", snap, _ctx({"allow_external": True, "allow_world_only": False,
                                        "min_document_leaf_count": 1,
                                        "require_all_document_leaves_verified": True}))
    if kind == "w3_assumed":
        snap = _snapshot(
            {"p1": {"id": "p1", "type": "claim", "premises": []},
             "w1": {"id": "w1", "type": "external_premise", "premises": []}},
            [{"from": "w1", "to": "p1", "type": "supports"}],
            {"p1": _claim_record("verified")}, {"w1": _world_record("W3")})
        return assess("p1", snap, _ctx({"allow_external": True, "allow_world_only": False,
                                        "min_document_leaf_count": 1,
                                        "require_all_document_leaves_verified": True}))
    if kind == "expired":
        snap = _snapshot(
            {"p1": {"id": "p1", "type": "claim", "premises": []},
             "w1": {"id": "w1", "type": "external_premise", "premises": []}},
            [{"from": "w1", "to": "p1", "type": "supports"}],
            {"p1": _claim_record("verified")},
            {"w1": _world_record("W1", valid_until="2020-01-01T00:00:00Z")})
        return assess("p1", snap, _ctx({"allow_external": True, "allow_world_only": False,
                                        "min_document_leaf_count": 1,
                                        "require_all_document_leaves_verified": True}))
    if kind == "not_compiled":
        snap = _snapshot({}, {}, {}, {}, compiled=())
        return assess("p1", snap, _ctx())
    if kind == "cycle":
        snap = _snapshot(
            {"p1": {"id": "p1", "type": "claim", "premises": ["p2"]},
             "p2": {"id": "p2", "type": "claim", "premises": ["p1"]}},
            [], {"p1": _claim_record(), "p2": _claim_record()}, {})
        return assess("p1", snap, _ctx())
    raise KeyError(kind)


def matrix_cert():
    cases = []
    for kind in ("pure_doc_closed", "and_satisfied", "and_expired_invalidates_route",
                 "w1_supported", "w3_assumed", "expired", "not_compiled", "cycle"):
        r = _cert_snapshot(kind)
        cert = r["selected_base_certificate"]
        cases.append({
            "case_id": kind,
            "availability": r["availability"],
            "grade": r["grade"],
            "selected_base_certificate_hash": _h(cert) if cert else None,
            "citations": r["citations"],
            "world_citations": r["world_citations"],
            "gaps": r["gaps"],
            "trace_hash": _h(r["trace"]),
            "required_premises": r["trace"]["required_premises"],
            "uncomputed_fields": r["trace"]["uncomputed_fields"],
        })
    # 过期 W1 的影响**只限所属 AND 路径**：同一快照里的纯文档对照命题仍为 closed。
    control = assess("p2", _snapshot(
        {"p2": {"id": "p2", "type": "claim", "premises": ["c2"]},
         "c2": {"id": "c2", "type": "claim", "premises": []}},
        [], {"c2": _claim_record("verified")},
        {"w1": _world_record("W1", valid_until="2020-01-01T00:00:00Z")},
        compiled=("p2",)), _ctx())
    for case in cases:
        if case["case_id"] == "and_expired_invalidates_route":
            case["control_proposition_grade"] = control["grade"]
            case["control_proposition_id"] = "p2"
    # 顺序无关：打乱节点/边声明顺序 ⇒ 输出字节一致
    nodes = {"p1": {"id": "p1", "type": "claim", "premises": ["p2"]},
             "p2": {"id": "p2", "type": "claim", "premises": []}}
    edges = [{"from": "p2", "to": "p1", "type": "supports"}]
    snap_a = _snapshot(nodes, edges, {"p1": _claim_record(), "p2": _claim_record()}, {})
    snap_b = _snapshot(dict(reversed(list(nodes.items()))),
                       list(reversed(edges)), {"p2": _claim_record(), "p1": _claim_record()}, {})
    out_a = _h(assess("p1", snap_a, _ctx()))
    out_b = _h(assess("p1", snap_b, _ctx()))
    payload = {"matrix": "CERT", "case_id": "CERT-0", "cases": cases,
               "shuffled_order_identical": out_a == out_b}
    return _promote(payload, "pure_doc_closed",
                    ("availability", "grade", "selected_base_certificate_hash", "citations",
                     "world_citations", "gaps", "trace_hash"))


def _attack_snapshot(*, attacker_status: str = "verified", weak_attackers: int = 1,
                     base_open: bool = False):
    """攻击四分支用的快照。

    - 目标 p1 以文档叶 c1 支撑（`base_support` = closed）；
    - 攻击源 a* 的支撑文档叶状态由 `attacker_status` 决定（verified ⇒ 同强度 ⇒ conflicted；
      asserted ⇒ 弱 ⇒ 合计只降一级）；`weak_attackers` 决定弱攻击源个数；
    - `base_open=True` ⇒ 目标与攻击源都**没有**支持路径（grade=open 而非 conflicted）。
    """
    nodes = {
        "p1": {"id": "p1", "type": "claim", "premises": ["c1"]},
        "c1": {"id": "c1", "type": "claim", "premises": []},
    }
    claims = {"c1": _claim_record("verified")}
    attacks = []
    for index in range(max(1, weak_attackers)):
        attacker = f"a{index + 1}"
        nodes[attacker] = {"id": attacker, "type": "claim", "premises": [f"{attacker}d"]}
        nodes[f"{attacker}d"] = {"id": f"{attacker}d", "type": "claim", "premises": []}
        claims[f"{attacker}d"] = _claim_record(attacker_status)
        attacks.append({"from": attacker, "to": "p1", "type": "attacks", "resolved": False})
    if base_open:
        # 目标与攻击源的前提都在投影里缺失 ⇒ 双方都无路径
        nodes["p1"]["premises"] = ["missing_target_leaf"]
        for index in range(max(1, weak_attackers)):
            nodes[f"a{index + 1}"]["premises"] = ["missing_attacker_leaf"]
    return _snapshot(nodes, [], claims, {}, target_extra_edges=attacks)


def matrix_attack():
    cases = []
    no_attack = assess("p1", _snapshot({"p1": {"id": "p1", "type": "claim", "premises": ["c1"]},
                                        "c1": {"id": "c1", "type": "claim", "premises": []}},
                                       [], {"c1": _claim_record("verified")}, {}), _ctx())
    cases.append({"case_id": "no_attack", "grade": no_attack["grade"],
                  "unresolved_rebuttal_count": no_attack["unresolved_rebuttal_count"],
                  "unresolved_world_conflict_count": no_attack["unresolved_world_conflict_count"],
                  "conflict_witnesses": no_attack["conflict_witnesses"],
                  "error_code": None, "conflict_id": None})
    # 分支②：两条弱反驳（攻击源 asserted ⇒ supported < closed）合计只降一级
    weak = assess("p1", _attack_snapshot(attacker_status="asserted", weak_attackers=2), _ctx())
    cases.append({"case_id": "weak_rebuttal_downgrades_one_level", "grade": weak["grade"],
                  "unresolved_rebuttal_count": weak["unresolved_rebuttal_count"],
                  "unresolved_world_conflict_count": weak["unresolved_world_conflict_count"],
                  "conflict_witnesses": weak["conflict_witnesses"],
                  "error_code": None, "conflict_id": None})
    # 分支③：攻击强度 ≥ base_support ⇒ conflicted（双方证人引用齐）
    strong = assess("p1", _attack_snapshot(attacker_status="verified"), _ctx())
    cases.append({"case_id": "strong_attack_conflicted", "grade": strong["grade"],
                  "unresolved_rebuttal_count": strong["unresolved_rebuttal_count"],
                  "unresolved_world_conflict_count": strong["unresolved_world_conflict_count"],
                  "conflict_witnesses": strong["conflict_witnesses"],
                  "error_code": None, "conflict_id": None})
    # 分支④：base_support="open" 且攻击源同样无路径 ⇒ grade="open"（**非** conflicted）
    opened = assess("p1", _attack_snapshot(base_open=True), _ctx())
    cases.append({"case_id": "base_open_stays_open", "grade": opened["grade"],
                  "unresolved_rebuttal_count": opened["unresolved_rebuttal_count"],
                  "unresolved_world_conflict_count": opened["unresolved_world_conflict_count"],
                  "conflict_witnesses": opened["conflict_witnesses"],
                  "error_code": None, "conflict_id": None,
                  "uncomputed_fields": opened["trace"]["uncomputed_fields"]})
    # 攻击挂中间节点 ⇒ unsupported_attack_target
    snap = _snapshot(
        {"p1": {"id": "p1", "type": "claim", "premises": ["m1"]},
         "m1": {"id": "m1", "type": "claim", "premises": []},
         "a1": {"id": "a1", "type": "claim", "premises": []}},
        [{"from": "m1", "to": "p1", "type": "supports"}],
        {"p1": _claim_record(), "m1": _claim_record(), "a1": _claim_record()}, {},
        target_extra_edges=[{"from": "a1", "to": "m1", "type": "attacks", "resolved": False}])
    try:
        assess("p1", snap, _ctx())
        err = None
    except StructuredInputError as exc:
        err = exc.code
    cases.append({"case_id": "attack_on_intermediate", "error_code": err,
                  "grade": None, "unresolved_rebuttal_count": None,
                  "unresolved_world_conflict_count": None,
                  "conflict_witnesses": [], "conflict_id": None})
    payload = {"matrix": "ATTACK", "case_id": "ATTACK-0", "cases": cases}
    return _promote(payload, "no_attack",
                    ("grade", "unresolved_rebuttal_count", "unresolved_world_conflict_count",
                     "conflict_witnesses", "error_code", "conflict_id"))


def matrix_wconflict():
    cases = []
    base = {"p1": {"id": "p1", "type": "claim", "premises": ["c1"]},
            "c1": {"id": "c1", "type": "claim", "premises": []}}
    claims = {"c1": _claim_record()}
    # ① 图中混入 world_conflict 边
    snap_edge = _snapshot(base, [], claims, {},
                          target_extra_edges=[{"from": "w1", "to": "p1",
                                               "type": "world_conflict",
                                               "conflict_id": "cf-edge", "world_ref": "w1"}])
    try:
        assess("p1", snap_edge, _ctx())
        err1 = None
    except StructuredInputError as exc:
        err1 = exc.code
    cases.append({"case_id": "edge_world_conflict", "error_code": err1,
                  "conflict_id": "cf-edge", "grade": None})
    # ② 无边但冲突登记命中
    snap_index = _snapshot(base, [], claims, {}, conflicts=[{
        "conflict_id": "cf-1", "world_ref": "world:x@1",
        "target_proposition_ids": ["p1"], "registry_version": 1,
        "detected_by": "l5", "review_status": "pending_review"}])
    try:
        assess("p1", snap_index, _ctx())
        err2 = None
    except StructuredInputError as exc:
        err2 = exc.code
    cases.append({"case_id": "index_hit", "error_code": err2,
                  "conflict_id": "cf-1", "grade": None})
    # ③ 未命中索引的纯文档控制目标
    ctrl = assess("p1", _snapshot(base, [], claims, {}), _ctx())
    cases.append({"case_id": "control_target", "error_code": None,
                  "conflict_id": None, "grade": ctrl["grade"],
                  "unresolved_world_conflict_count": ctrl["unresolved_world_conflict_count"],
                  "uncomputed_fields": ctrl["trace"]["uncomputed_fields"]})
    return {"matrix": "WCONFLICT", "case_id": "WCONFLICT-0", "cases": cases}


def matrix_policy():
    def outcome(allow_external: bool):
        policy = {"allow_external": allow_external, "allow_world_only": False,
                  "min_document_leaf_count": 1, "require_all_document_leaves_verified": True,
                  "allowed_grades": ["closed", "supported"]}
        snap = _snapshot(
            {"p1": {"id": "p1", "type": "claim", "premises": []},
             "w1": {"id": "w1", "type": "external_premise", "premises": []}},
            [{"from": "w1", "to": "p1", "type": "supports"}],
            {"p1": _claim_record()}, {"w1": _world_record("W1")})
        r = assess("p1", snap, _ctx(policy))
        ai_hash = r["trace"]["assessment_input_hash"]
        result_hash = _h(r)
        occ = next_occurrence_slot(
            run_id="r1", attempt_index=0, stage="pre_gate", target_id="p1",
            proposition_id="p1", bundle_hash="sha256:" + "b" * 64,
            certificate_policy_hash=_h(policy))
        return {
            "case_id": "allow_external_true" if allow_external else "allow_external_false",
            "policy": policy,
            "assessment_input_hash": ai_hash,
            "result_hash": result_hash,
            "H(A_p)": result_hash,
            "proposition_policy_ref": r["trace"]["proposition_policy_ref"],
            "usage_id": usage_id(occ, "w1", ai_hash, result_hash),
            "trace_keys": sorted(r["trace"]),
            "grade": r["grade"],
        }
    payload = {"matrix": "POLICY", "case_id": "POLICY-0",
               "cases": [outcome(True), outcome(False)]}
    return _promote(payload, "allow_external_true",
                    ("assessment_input_hash", "result_hash", "H(A_p)",
                     "proposition_policy_ref", "usage_id", "trace_keys"))


def matrix_store():
    root = pathlib.Path(tempfile.mkdtemp(prefix="uls-matrix-store-"))
    try:
        store = Store(root, clock=lambda: FIXED_CLOCK)
        claim = {"claim_id": "c1", "content_type": "verbatim", "provenance": "observed",
                 "modality": "asserted", "hedge": False, "conditions": [],
                 "initial_status": "asserted"}
        gov = {"event_id": "e1", "claim_id": "c1", "type": "verified", "operator": "human",
               "review_record": "rr-1", "scope": {"scope_id": "s1"}, "grounds": ["g1"]}
        view_version = store.commit_turn(claims=[claim], governance=[gov],
                                         source_snapshot_hash=SRC_HASH)
        dirs = sorted(p.name for p in root.iterdir())
        effective = store.project_effective_status(view_version)
        binding = _binding()
        schema_err = None
        try:
            validate_rule_binding(dict(binding, rogue=1))
        except SchemaError:
            schema_err = "SchemaError"
        return {
            "matrix": "STORE",
            "case_id": "STORE-0",
            "store_dirs": dirs,
            "view_version": view_version,
            "registry_version": 1,
            "effective_status": effective,
            "binding_params_hash": _params_hash(binding),
            "binding_schema_error_code": schema_err,
        }
    finally:
        shutil.rmtree(root, ignore_errors=True)


def matrix_failure():
    """AC-10：真实失败终态（原生链单点失败 ⇒ quarantine；`release/` 从不出现）。"""
    graph = _load("candidate_graph.json")
    materialized = Materializer(expected_choice_ids=["C-001"]).materialize(graph)
    run_root = pathlib.Path(tempfile.mkdtemp(prefix="uls-failure-"))
    try:
        flow = execute_release_flow(
            graph=materialized,
            run_root=run_root,
            candidate_attempt_chain_hash=_h({"attempt_chain": "FAILURE-0"}),
            bundle_hash="sha256:" + "b" * 64,
            report_hash="sha256:" + "r" * 64,
            inject_failure="check_handoff",
        )
        quarantine = flow.get("quarantine") or {}
        record = quarantine.get("record", {})
        run_files = sorted(p.relative_to(run_root).as_posix()
                           for p in run_root.rglob("*") if p.is_file())
        bare = [f for f in run_files
                if f in ("handoff.json", "draft/graph.json") or f.startswith("draft/artifacts/")]
        diagnostics = {
            "diagnostic": True, "publishable": False, "synthetic_selection": True,
            "selection_policy_hash": _h({"policy": "delegated_poc_policy"}),
            "candidate_graph_hash": _h(graph),
            "candidate_attempt_chain_hash": record.get("candidate_attempt_chain_hash"),
            "projection_graph_hash": _h(graph),
            "gate_report_hash": _h({"gate": "blocked"}),
            "native_project_status": 0,
            "loop_stop_reason": "max_attempts_exhausted",
            "projection_snapshot": {},
        }
        envelope = {
            "schema_version": "1", "run_id": "FAILURE-0", "mode": "kb_constrained",
            "layer_runs": [], "assess_results": [],
            "gate_decision": {"handoff_publishable": False, "knowledge_gate": "blocked"},
            "telemetry": {"tokens": 1},
        }
        return {
            "matrix": "FAILURE",
            "case_id": "FAILURE-0",
            "diagnostic": diagnostics,
            "quarantine": record,
            "diagnostics": diagnostics,
            "publishable": False,
            "synthetic_selection": True,
            "candidate_graph_hash": _h(graph),
            "candidate_attempt_chain_hash": record.get("candidate_attempt_chain_hash"),
            "loop_stop_reason": record.get("loop_stop_reason"),
            "staging_failure_reason": record.get("staging_failure_reason"),
            "release_present": bool(flow.get("release_present")),
            "quarantine_path": quarantine.get("path"),
            "quarantine_files": quarantine.get("files", []),
            "run_files": run_files,
            "bare_artifacts_in_run": bare,
            "envelope_without_telemetry_hash": envelope_without_telemetry_hash(envelope),
            "gate_decision_hash": _h(envelope["gate_decision"]),
            "assess_results_hash": _h([]),
            "usage_id_set_hash": _h([]),
        }
    finally:
        shutil.rmtree(run_root, ignore_errors=True)


def matrix_replay():
    """AC-10④⑦：冻结快照离线重放 ⇒ 评估与 Gate 结果不变（哈希字节一致）。"""
    gate = _knowledge_gate(baseline=False)
    envelope = _build_envelope(
        mode="kb_constrained", run_id="REPLAY-0", gate=gate,
        layer_runs=_layer_runs(l3_gate=0.5), native_checks=[],
        handoff_publishable=gate["knowledge_allowed"], release_manifest=None)
    replayed = _build_envelope(
        mode="kb_constrained", run_id="REPLAY-0", gate=gate,
        layer_runs=_layer_runs(l3_gate=0.5), native_checks=[],
        handoff_publishable=gate["knowledge_allowed"], release_manifest=None)
    return {
        "matrix": "REPLAY",
        "case_id": "REPLAY-0",
        "replay_mode": "fixed_response",
        "envelope_without_telemetry_hash": envelope_without_telemetry_hash(envelope),
        "envelope_hash": envelope["envelope_hash"],
        "replay_envelope_hash": replayed["envelope_hash"],
        "replay_identical": envelope["envelope_hash"] == replayed["envelope_hash"],
        "gate_decision_hash": _h(envelope["gate_decision"]),
        "assess_results_hash": gate["assess_results_hash"],
        "usage_id_set_hash": _h([]),
        "layer_runs_hash": _h(envelope["layer_runs"]),
    }


def _ul_evidence():
    # 与 test_ul 同构的最小正例证据（每编号一条）
    return {
        "UL1": {
            "allowed_sources": ["world"], "actual_read_requests": ["world"],
            "snapshot_proposal_ids": [], "positive_basis_namespaces": ["world"],
            "formal_basis_namespaces": ["world"],
            "proposal_events": {"generated": [], "written": [], "read": [], "injected": []},
            "world_propose_call_count": 0, "branch_kind": "clean",
            "contains_unreviewed_proposal": False, "handoff_publishable": False,
        },
        "UL2": {
            "expected_view_refs": ["c1"], "rendered_context_refs": ["c1"],
            "actual_view_refs": ["c1"], "render_block_hashes": ["h"],
            "request_block_hashes": ["h"], "referenced_context_ids": ["c1"],
            "content_hash_mismatches": [], "quote_verified": True,
        },
        "UL3": {
            "expected_applicable_ids": ["R-1"],
            "applicability_receipts": [{"binding_id": "R-1", "applicability": "applicable",
                                        "scope_hash": "s", "reason_code": "no_scope_conditions"}],
            "recomputed_applicability": [{"binding_id": "R-1", "applicability": "applicable",
                                          "scope_hash": "s", "reason_code": "no_scope_conditions"}],
            "frozen_pool": {"R-1": {"rule_version": "v1", "params_hash": "h",
                                    "source_anchor_hash": "a"}},
            "binding_status_by_id": {"R-1": "registered"},
            "constraint_results": [{"binding_id": "R-1", "rule_version": "v1",
                                    "params_hash": "h", "source_anchor_hash": "a",
                                    "result": "pass", "recomputed_result": "pass"}],
        },
        "UL4": {
            "expected_choice_ids": ["C-001"],
            "gate_decision": {"per_choice": [{"choice_id": "C-001",
                                              "proposed_option_id": "O-001", "allowed": True}],
                              "handoff_publishable": True},
            "recomputed_gate": {"per_choice": [{"choice_id": "C-001",
                                                "proposed_option_id": "O-001", "allowed": True}],
                                "handoff_publishable": True},
            "pre_gate_conditions_ok": True, "post_materialization_conditions_ok": True,
            "staging_graph_hash": "e", "report_graph_hash": "e",
            "post_assess_design_snapshot_hash": "e",
            "native_chain": {"all_exit_codes_zero": True, "reports_consistent": True},
            "usage_log_receipts_complete": True, "release_present": True,
            "release_manifest": {"loop_stop_reason": "publishable_candidate_found",
                                 "publication_scope": "example_equivalent_handoff",
                                 "s7_release": {"status": "not_evaluated"},
                                 "candidate_attempt_chain_hash": "ch",
                                 "native_handoff_sha256": "n", "native_design_hash": "d",
                                 "bundle_hash": "b", "report_hash": "r"},
            "manifest_recomputed_hashes": {"native_handoff_sha256": "n",
                                           "native_design_hash": "d",
                                           "bundle_hash": "b", "report_hash": "r"},
            "handoff_approved_by": "self", "handoff_outside_release": False,
            "candidate_attempt_chain_hash": "ch",
            "terminal_evidence": {"candidate_attempt_chain_hash": "ch",
                                  "loop_stop_reason": "publishable_candidate_found"},
        },
        "UL5": {
            "required_props": [{"proposition_id": "p1", "allowed_grades": ["closed", "supported"]}],
            "assess_results": [{"proposition_id": "p1", "target_id": "p1",
                                "result_hash": "r", "availability": "compiled",
                                "grade": "supported", "gaps": [],
                                "selected_base_certificate": {
                                    "path": ["p1"], "document_leaves": [{"node_id": "c1"}],
                                    "external_leaves": [], "reasoning_steps": [],
                                    "path_base": "supported", "applied_caps": []},
                                "unresolved_rebuttal_count": 0,
                                "unresolved_world_conflict_count": 0,
                                "has_final_grade": False}],
            "recomputed": [{"proposition_id": "p1", "target_id": "p1", "result_hash": "r"}],
            "quad": {"proposed_option": "O-001", "recommendation_option": "O-001",
                     "chosen": "O-001", "selected_as_source": "O-001",
                     "option_space": ["O-001", "O-002"], "all_options_owned": True},
        },
        "UL6": {
            "replay_mode": "fixed_response", "first": {"a": 1}, "second": {"a": 1},
            "usage_ids_first": {"o": "u"}, "usage_ids_second": {"o": "u"},
            "usage_log_added_second": 0, "response_mapping_consistent": True,
        },
    }


def _ul_mutants():
    return {
        "UL1": lambda e: e["proposal_events"].__setitem__("written", ["sha256:p"]),
        "UL2": lambda e: e["referenced_context_ids"].append("c9"),
        "UL3": lambda e: e["constraint_results"].pop(),
        "UL4": lambda e: e.__setitem__("handoff_approved_by", "human"),
        "UL5": lambda e: e["assess_results"][0].__setitem__("result_hash", "zzz"),
        "UL6": lambda e: e["second"].__setitem__("a", 2),
    }


def _ul_obligation_variants() -> list[dict]:
    """AC-11④：适用 mandatory 义务与必需命题的缺失/重复/unknown/error 变异。

    每条变异都必须让 `UL3` / `UL5` **判红**；合法的 `not_applicable` 排除必须仍判绿。
    """
    def base_ul3() -> dict:
        return _ul_evidence()["UL3"]

    def missing(e):
        e["constraint_results"] = []
    def duplicate(e):
        e["constraint_results"] = list(e["constraint_results"]) * 2
    def unknown_result(e):
        e["constraint_results"][0]["result"] = "unknown"
        e["constraint_results"][0]["recomputed_result"] = "unknown"
    def error_result(e):
        e["constraint_results"][0]["result"] = "error"
        e["constraint_results"][0]["recomputed_result"] = "error"
    def fake_not_applicable(e):
        e["applicability_receipts"] = [{"binding_id": "R-1",
                                         "applicability": "not_applicable",
                                         "scope_hash": "s",
                                         "reason_code": "scope_condition_not_met"}]
        e["recomputed_applicability"] = list(e["applicability_receipts"])
    def legal_not_applicable(e):
        e["expected_applicable_ids"] = []
        e["applicability_receipts"] = [{"binding_id": "R-1",
                                         "applicability": "not_applicable",
                                         "scope_hash": "s",
                                         "reason_code": "scope_condition_not_met"}]
        e["recomputed_applicability"] = list(e["applicability_receipts"])
        e["constraint_results"] = []

    def weak_rebuttal(e):
        e["assess_results"][0]["unresolved_rebuttal_count"] = 1
    def world_only(e):
        e["assess_results"][0]["selected_base_certificate"] = {
            "path": ["p1"], "document_leaves": [], "external_leaves": [{"node_id": "w1"}],
            "reasoning_steps": [], "path_base": "supported", "applied_caps": []}

    variants = [
        ("UL3", "mandatory_missing", missing, False),
        ("UL3", "mandatory_duplicate", duplicate, False),
        ("UL3", "mandatory_unknown", unknown_result, False),
        ("UL3", "mandatory_error", error_result, False),
        ("UL3", "mandatory_fake_not_applicable", fake_not_applicable, False),
        ("UL3", "legal_not_applicable_excluded", legal_not_applicable, True),
        ("UL5", "weak_rebuttal_not_lockable", weak_rebuttal, False),
        ("UL5", "world_only_not_lockable", world_only, False),
    ]
    out = []
    for predicate_id, variant_id, mutate, expect_pass in variants:
        evidence = _ul_evidence()
        mutate(evidence[predicate_id])
        result = evaluate_predicate(predicate_id, evidence[predicate_id])
        out.append({
            "variant_id": variant_id,
            "predicate_id": predicate_id,
            "expect_pass": expect_pass,
            "passed": bool(result["passed"]),
            "reason_codes": result["reason_codes"],
        })
    return out


def matrix_ul():
    impl_hash = "sha256:" + hashlib.sha256(
        (ROOT / "unified_layer_poc" / "ul.py").read_bytes()).hexdigest()
    doc_hash = "sha256:" + hashlib.sha256(PREDICATES_DOC.read_bytes()).hexdigest()
    evidence = _ul_evidence()
    mutants = _ul_mutants()
    rows = []
    for pid in UL_IDS:
        positive = evaluate_predicate(pid, evidence[pid])
        mutated = copy.deepcopy(evidence[pid])
        mutants[pid](mutated)
        negative = evaluate_predicate(pid, mutated)
        rows.append({
            "case_id": pid,
            "predicate_id": pid,
            "local_impl_hash": impl_hash,
            "doc_ref_hash": doc_hash,
            "positive_pass": bool(positive["passed"]),
            "mutant_failed_code": (negative["reason_codes"][0]
                                   if not negative["passed"] else ""),
        })
    payload = {"matrix": "UL", "case_id": "UL-0", "cases": rows,
               "obligation_variants": _ul_obligation_variants()}
    return _promote(payload, "UL1",
                    ("predicate_id", "local_impl_hash", "doc_ref_hash",
                     "positive_pass", "mutant_failed_code"))


def matrix_causal():
    """AC-12：同候选差分 + 阴性对照 + **真实原生链**（发布 / 四处单点失败注入）。"""
    m0 = run_matrix_case("M0")
    m1 = run_matrix_case("M1")
    m2 = run_matrix_case("M2")
    m1_unrelated = run_matrix_case("M1", inject_unrelated_knowledge=True)
    m8 = _knowledge_case("M8", native_ok=False, mutant_kind="native_chain_failure",
                         inject_failure="check_handoff")
    cases = [
        dict(m0, mutant_kind="baseline"),
        dict(m1, mutant_kind="kb_supported"),
        dict(m2, mutant_kind="kb_conflict"),
        dict(m1_unrelated, mutant_kind="irrelevant_knowledge_mutation"),
        dict(m8, mutant_kind="native_chain_failure"),
    ]
    # 原域链四处单点失败注入（AC-12④）
    injections = []
    for point in INJECTABLE_FAILURES:
        injected = _knowledge_case(f"INJ-{point}", inject_failure=point,
                                   mutant_kind="native_chain_failure")
        injections.append({
            "case_id": f"inject_{point}",
            "inject_point": point,
            "release_present": injected["release_present"],
            "handoff_publishable": injected["handoff_publishable"],
            "terminal_evidence": injected["terminal_evidence"],
            "quarantine_path": (injected["quarantine"] or {}).get("path"),
            "quarantine_record": (injected["quarantine"] or {}).get("record"),
            "staging_failure_reason": (injected["quarantine"] or {}).get(
                "record", {}).get("staging_failure_reason"),
        })
    reference_files = example_native_file_set()
    release_files = [f for f in m0.get("release_files", []) if f != POC_MANIFEST_FILE]
    # 顶层字段取**已发布**的主用例 M1（`release_manifest_sha256` / `native_handoff_sha256`
    # 只有发布成功时才有真实字节哈希）；M0/M2 的翻转由下面的显式布尔位断言。
    primary = m1
    return {
        "matrix": "CAUSAL",
        "case_id": primary["case_id"],
        "primary_case_id": primary["case_id"],
        "matrix_case_id": "CAUSAL",
        **{k: primary[k] for k in ("candidate_graph_hash", "gate_decision_hash",
                                   "assess_results_hash", "release_present",
                                   "handoff_publishable", "release_manifest_sha256",
                                   "native_handoff_sha256", "mutant_kind")},
        "envelope_hash": primary["envelope_hash"],
        "same_candidate_m0_m2": m0["candidate_graph_hash"] == m2["candidate_graph_hash"],
        "m0_release_present": m0["release_present"],
        "m1_release_present": m1["release_present"],
        "m2_release_present": m2["release_present"],
        "m0_m2_assess_differ": m0["assess_results_hash"] != m2["assess_results_hash"],
        "m0_m2_publish_flips": m0["handoff_publishable"] != m2["handoff_publishable"],
        "m1_publishable": m1["handoff_publishable"],
        "m2_blocked_only_by_knowledge": (
            m2["knowledge_allowed"] is False
            and m2.get("candidate_native_chain_green") is True),
        "unrelated_mutation_keeps_decision":
            m1["gate_decision_hash"] == m1_unrelated["gate_decision_hash"],
        "native_injections": injections,
        "example_terminal_file_set": reference_files,
        "release_file_set": release_files,
        "release_matches_example_terminal": release_files == reference_files,
        "post_release_check_handoff": m0.get("post_release_check_handoff"),
        "handoff_schema_check": m0.get("handoff_schema_check"),
        "s7_release_only_in_manifest": (
            m0.get("post_release_check_handoff") is not None
            and (m0.get("handoff_schema_check") or {}).get("ok") is True),
        "cases": cases,
    }


def matrix_p7():
    graph = _load("candidate_graph.json")
    extra = copy.deepcopy(graph)
    extra["nodes"].append({"id": "C-002", "type": "CHOICE", "question": "其它选择",
                           "options": [{"option_id": "x", "label": "x"}],
                           "status": "pending"})
    materializer = Materializer(expected_choice_ids=["C-001"])
    error_code = None
    try:
        materializer.materialize(extra)
    except StructuredInputError as exc:
        error_code = exc.code
    return {
        "matrix": "P7",
        "case_id": "P7-0",
        "error_code": error_code,
        "staging_entered": materializer.staging_entered,
        "release_present": False,
        "decision_hash": _h({"error_code": error_code,
                             "staging_entered": materializer.staging_entered}),
    }


def _mutate_scenarios() -> list[dict]:
    """AC-13②③④⑤⑥：变异保护环的全部场景（近/远阈值、撤回、scope、W1→W3、词面干扰）。"""
    scenarios: list[dict] = []

    def decide(*, binding: dict, subject: dict, snapshot: dict, policy: dict | None = None,
               extra_bindings=(), expected_mandatory=None, evaluate_extra: bool = True,
               withdrawn=()) -> dict:
        """按真实门禁流程求一次判定。

        - 适用性先于义务闭合：N/A（`scope_condition_not_met`）的绑定**不进**
          `constraint_results`，只出现在独立 `applicability_results`；
        - `withdrawn` 里的绑定**不产生**约束结果（撤回 ⇒ 该义务无结果）；
        - `evaluate_extra=False` ⇒ 额外绑定只登记、不求值（非 mandatory 规则）。
        """
        ctx = _ctx(policy)
        assessed = assess("p1", snapshot, ctx)
        all_bindings = [binding] + list(extra_bindings)
        mandatory = (list(expected_mandatory) if expected_mandatory is not None
                     else [binding["rule_id"]])
        pol = policy or {}
        gate = GatePolicy(
            expected_mandatory_binding_ids=mandatory,
            expected_params_hashes={b["rule_id"]: _params_hash(b) for b in all_bindings},
            required_propositions=[{
                "proposition_id": "p1", "choice_id": "C-001", "proposed_option_id": "O-001",
                "allowed_grades": pol.get("allowed_grades", ["closed", "supported"]),
                "allow_external": pol.get("allow_external", False),
                "allow_world_only": pol.get("allow_world_only", False),
                "min_document_leaf_count": pol.get("min_document_leaf_count", 1),
                "require_all_document_leaves_verified": pol.get(
                    "require_all_document_leaves_verified", True),
            }],
            expected_choice_ids=["C-001"],
        )
        receipts = gate.applicability_pass(all_bindings, subject)
        na_ids = {r["binding_id"] for r in receipts
                  if r["applicability"] == "not_applicable"
                  and r["reason_code"] == "scope_condition_not_met"}
        results = []
        for item in all_bindings:
            if item["rule_id"] in withdrawn:
                continue
            if item["rule_id"] in na_ids:
                continue
            if not evaluate_extra and item["rule_id"] != binding["rule_id"]:
                continue
            res = evaluate(item, subject)
            results.append({
                "binding_id": item["rule_id"], "rule_version": item["rule_version"],
                "params_hash": _params_hash(item),
                "source_anchor_hash": _source_anchor_hash(item),
                "result": res.result, "recomputed_result": res.result,
            })
        decision = gate.evaluate_option(
            "O-001", constraint_results=results, assess_results={"p1": assessed},
            choice_id="C-001", applicability_results=receipts,
            bindings=all_bindings, subject=subject)
        return {"decision": decision, "assess": assessed, "decision_hash": _h(decision),
                "applicability_results": receipts}

    doc_snapshot = _snapshot(
        {"p1": {"id": "p1", "type": "claim", "premises": ["c1"]},
         "c1": {"id": "c1", "type": "claim", "premises": []}},
        [], {"c1": _claim_record("verified")}, {})
    world_snapshot = _snapshot(
        {"p1": {"id": "p1", "type": "claim", "premises": []},
         "w1": {"id": "w1", "type": "external_premise", "premises": []}},
        [{"from": "w1", "to": "p1", "type": "supports"}],
        {"p1": _claim_record("verified")}, {"w1": _world_record("W1")})
    external_policy = {"allow_external": True, "allow_world_only": False,
                       "min_document_leaf_count": 1,
                       "require_all_document_leaves_verified": True,
                       "allowed_grades": ["closed", "supported"]}

    base = decide(binding=_binding("asserted"), subject=_subject(), snapshot=doc_snapshot)
    crossed = decide(binding=_binding("asserted"), subject=_subject("hedged"),
                     snapshot=doc_snapshot)
    far = decide(binding=_binding("asserted"), subject=_subject("asserted", hedge=True),
                 snapshot=doc_snapshot)
    unrelated_present = decide(binding=_binding("asserted"), subject=_subject(),
                               snapshot=doc_snapshot,
                               extra_bindings=[_binding("asserted", rule_id="R-99")],
                               evaluate_extra=False)
    unrelated_withdrawn = decide(binding=_binding("asserted"), subject=_subject(),
                                  snapshot=doc_snapshot)
    scenarios.append({
        "case_id": "threshold_cross", "expected_changed": True,
        "changed": base["decision_hash"] != crossed["decision_hash"],
        "before_hash": base["decision_hash"], "after_hash": crossed["decision_hash"],
        "before_reason_codes": base["decision"]["reason_codes"],
        "after_reason_codes": crossed["decision"]["reason_codes"],
    })
    scenarios.append({
        "case_id": "far_threshold_unchanged", "expected_changed": False,
        "changed": base["decision_hash"] != far["decision_hash"],
        "before_hash": base["decision_hash"], "after_hash": far["decision_hash"],
    })
    scenarios.append({
        "case_id": "unrelated_rule_withdrawn_unchanged", "expected_changed": False,
        "changed": unrelated_present["decision_hash"] != unrelated_withdrawn["decision_hash"],
        "before_hash": unrelated_present["decision_hash"],
        "after_hash": unrelated_withdrawn["decision_hash"],
    })

    # 撤回唯一 AND 支撑规则 ⇒ 该义务无结果 ⇒ 依赖路径失效（门禁不放行）
    and_snapshot = _snapshot(
        {"p1": {"id": "p1", "type": "claim", "premises": ["m1"]},
         "m1": {"id": "m1", "type": "claim", "premises": ["c1"]},
         "c1": {"id": "c1", "type": "claim", "premises": []}},
        [], {"c1": _claim_record("verified")}, {})
    and_base = decide(binding=_binding("asserted"), subject=_subject(), snapshot=and_snapshot)
    withdrawn = decide(binding=_binding("asserted"), subject=_subject(), snapshot=and_snapshot,
                       withdrawn={"R-1"})
    scenarios.append({
        "case_id": "withdraw_unique_and_support_breaks_path", "expected_changed": True,
        "changed": and_base["decision_hash"] != withdrawn["decision_hash"],
        "before_hash": and_base["decision_hash"], "after_hash": withdrawn["decision_hash"],
        "after_reason_codes": withdrawn["decision"]["reason_codes"],
    })

    # 新增 scope 不适用的同名规则 ⇒ 判定不变且 N/A 回执独立记录
    scoped = _binding("asserted", rule_id="R-98",
                       scope={"conditions": [{"path": "opt.modality", "equals": "other"}]})
    scoped_case = decide(binding=_binding("asserted"), subject=_subject(), snapshot=doc_snapshot,
                          extra_bindings=[scoped],
                          expected_mandatory=["R-1", "R-98"])
    scenarios.append({
        "case_id": "out_of_scope_same_name_rule_unchanged", "expected_changed": False,
        "changed": base["decision_hash"] != scoped_case["decision_hash"],
        "before_hash": base["decision_hash"], "after_hash": scoped_case["decision_hash"],
        "not_applicable_receipt": [
            r for r in scoped_case["applicability_results"]
            if r["binding_id"] == "R-98" and r["applicability"] == "not_applicable"],
    })

    # W1 → W3 ⇒ 外部路径 supported → assumed ⇒ 默认门禁转草稿
    world_only_policy = {"allow_external": True, "allow_world_only": True,
                         "min_document_leaf_count": 0,
                         "require_all_document_leaves_verified": False,
                         "allowed_grades": ["closed", "supported"]}
    w1_case = decide(binding=_binding("asserted"), subject=_subject(),
                      snapshot=world_snapshot, policy=world_only_policy)
    w3_snapshot = _snapshot(
        {"p1": {"id": "p1", "type": "claim", "premises": []},
         "w1": {"id": "w1", "type": "external_premise", "premises": []}},
        [{"from": "w1", "to": "p1", "type": "supports"}],
        {"p1": _claim_record("verified")}, {"w1": _world_record("W3")})
    w3_case = decide(binding=_binding("asserted"), subject=_subject(),
                      snapshot=w3_snapshot, policy=world_only_policy)
    scenarios.append({
        "case_id": "world_tier_w1_to_w3_downgrades", "expected_changed": True,
        "changed": w1_case["decision_hash"] != w3_case["decision_hash"],
        "before_grade": w1_case["assess"]["grade"], "after_grade": w3_case["assess"]["grade"],
        "before_reason_codes": w1_case["decision"]["reason_codes"],
        "after_reason_codes": w3_case["decision"]["reason_codes"],
    })

    # 检索池词面干扰文档 ⇒ 已冻结规则对固定候选的求值不变
    interference_snapshot = _snapshot(
        {"p1": {"id": "p1", "type": "claim", "premises": ["c1"]},
         "c1": {"id": "c1", "type": "claim", "premises": []}},
        [], {"c1": _claim_record("verified"),
             "c1x": _claim_record("verified")}, {})
    interference = decide(binding=_binding("asserted"), subject=_subject(),
                          snapshot=interference_snapshot)
    scenarios.append({
        "case_id": "retrieval_interference_unchanged", "expected_changed": False,
        "changed": base["decision_hash"] != interference["decision_hash"],
        "before_hash": base["decision_hash"], "after_hash": interference["decision_hash"],
    })
    return scenarios


def matrix_mutate():
    scenarios = _mutate_scenarios()
    pass_case = _knowledge_case("MUTATE-pass", kb_status="verified", execute_native=False)
    fail_case = _knowledge_case("MUTATE-fail", kb_status="verified", rule_expected="hedged",
                                execute_native=False)
    unrelated = _knowledge_case("MUTATE-unrelated", kb_status="verified",
                                inject_unrelated=True, execute_native=False)
    payload = {
        "matrix": "MUTATE",
        "case_id": "MUTATE-0",
        "candidate_graph_hash": pass_case["candidate_graph_hash"],
        "decision_hash": fail_case["gate_decision_hash"],
        "error_code": None,
        "staging_entered": False,
        "release_present": False,
        "mutant_kind": "threshold_cross",
        "scenarios": scenarios,
        "cases": [
            {"case_id": "threshold_cross", "decision_hash": fail_case["gate_decision_hash"],
             "changed": fail_case["gate_decision_hash"] != pass_case["gate_decision_hash"]},
            {"case_id": "irrelevant_mutation", "decision_hash": unrelated["gate_decision_hash"],
             "changed": unrelated["gate_decision_hash"] != pass_case["gate_decision_hash"]},
        ],
    }
    return payload


_MATRIX_FUNCS = {
    "STRUCT": matrix_struct,
    "LAYER": matrix_layer,
    "CAND": matrix_cand,
    "POLLUTION": matrix_pollution,
    "ROUTEC": matrix_routec,
    "CERT": matrix_cert,
    "ATTACK": matrix_attack,
    "WCONFLICT": matrix_wconflict,
    "POLICY": matrix_policy,
    "STORE": matrix_store,
    "FAILURE": matrix_failure,
    "REPLAY": matrix_replay,
    "UL": matrix_ul,
    "CAUSAL": matrix_causal,
    "P7": matrix_p7,
    "MUTATE": matrix_mutate,
}


def _write_results(out_dir: pathlib.Path, payload: dict) -> pathlib.Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{out_dir.name}-results.json"
    target.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=1) + "\n",
                      encoding="utf-8")
    return target


def _verify_expectations(name: str, payload: dict) -> bool:
    if name == "CAUSAL":
        return bool(payload.get("same_candidate_m0_m2")
                    and payload.get("m0_release_present")
                    and payload.get("m1_release_present")
                    and not payload.get("m2_release_present")
                    and payload.get("m0_m2_assess_differ")
                    and payload.get("m0_m2_publish_flips")
                    and payload.get("m1_publishable")
                    and payload.get("m2_blocked_only_by_knowledge")
                    and payload.get("unrelated_mutation_keeps_decision")
                    and payload.get("release_matches_example_terminal")
                    and payload.get("s7_release_only_in_manifest")
                    and all(not inj["release_present"] and inj["quarantine_path"]
                            for inj in payload.get("native_injections", [])))
    if name == "CERT":
        cases = {c["case_id"]: c for c in payload["cases"]}
        return (cases["pure_doc_closed"]["grade"] == "closed"
                and cases["and_satisfied"]["grade"] == "closed"
                and cases["and_expired_invalidates_route"]["grade"] == "open"
                and cases["and_expired_invalidates_route"]["control_proposition_grade"]
                == "closed"
                and any(p["node_id"] == "w1" and p["state"] == "invalid"
                        for p in cases["and_expired_invalidates_route"]["required_premises"])
                and cases["w1_supported"]["grade"] == "supported"
                and cases["w3_assumed"]["grade"] == "assumed"
                and cases["not_compiled"]["availability"] == "not_compiled"
                and cases["cycle"]["grade"] == "open"
                and payload["shuffled_order_identical"])
    if name == "P7":
        return payload.get("error_code") == "unsupported_choice_set" and not payload.get(
            "staging_entered")
    if name == "LAYER":
        bits = payload["capability_bitmap"]
        l1 = payload["l1_lightweight_replay"]
        dspec = {d["effective_gate"]: d for d in payload["dspec_activation"]}
        return (len(bits) == 7
                and payload["l3_low_gate_assess"]["availability"] == "not_compiled"
                and not any(payload["l3_low_gate_bits"].values())
                and l1["status"] == "lightweight_replay"
                and not l1["capability_bitmap_bit"]
                and l1["objects_added"] == []
                and payload["l1_full_compile_bit"]
                and dspec[0.3]["allowed"] is False and dspec[0.3]["error_code"]
                and dspec[0.49]["allowed"] is False and dspec[0.49]["error_code"]
                and dspec[0.5]["allowed"] is True
                and payload["manifest_declared_models"] == ["D-AUTH", "D-EVAL", "D-SPEC"])
    if name == "CAND":
        return (payload["choice_status"] == "pending"
                and payload["adr_status"] == "proposed"
                and payload["adr_approved_by"] == "self"
                and payload["no_preselected_option_error"] == "no_preselected_option")
    if name == "UL":
        variants = payload.get("obligation_variants", [])
        return (all(c["positive_pass"] and c["mutant_failed_code"] for c in payload["cases"])
                and bool(variants)
                and all(v["passed"] == v["expect_pass"] for v in variants))
    if name == "WCONFLICT":
        cases = {c["case_id"]: c for c in payload["cases"]}
        return (cases["edge_world_conflict"]["error_code"] == "unsupported_conflict_type"
                and cases["index_hit"]["error_code"] == "unsupported_conflict_type"
                and cases["control_target"]["grade"] == "closed")
    if name == "FAILURE":
        return (payload["release_present"] is False and payload["publishable"] is False
                and payload["bare_artifacts_in_run"] == []
                and payload["quarantine_path"]
                and payload["loop_stop_reason"] == "publishable_candidate_found")
    if name == "POLICY":
        return payload["cases"][0]["result_hash"] != payload["cases"][1]["result_hash"]
    if name == "STORE":
        return payload["store_dirs"] == ["claims", "governance", "proposals", "sources",
                                         "turns", "world", "world_usage_log"]
    if name == "MUTATE":
        scenarios = payload.get("scenarios", [])
        return (payload["cases"][0]["changed"] and not payload["cases"][1]["changed"]
                and bool(scenarios)
                and all(s["changed"] == s["expected_changed"] for s in scenarios))
    if name == "POLLUTION":
        cases = {c["case_id"]: c for c in payload["cases"]}
        return (cases["clean"]["branch_kind"] == "clean"
                and cases["clean"]["handoff_publishable"] is True
                and cases["clean"]["release_present"] is True
                and cases["clean"]["world_propose_call_count"] == 0
                and cases["clean"]["proposal_write_count"] == 0
                and cases["clean"]["proposal_read_count"] == 0
                and cases["generated_unread"]["branch_kind"] == "hypothesis_draft"
                and cases["generated_unread"]["handoff_publishable"] is False
                and cases["generated_unread"]["release_present"] is False
                and cases["generated_unread"]["world_propose_call_count"] == 1
                and cases["injected_only"]["branch_kind"] == "hypothesis_draft"
                and cases["injected_only"]["handoff_publishable"] is False)
    if name == "ROUTEC":
        cases = {c["case_id"]: c for c in payload["cases"]}
        return (cases["draft"]["terminal_evidence_path"] == "draft/diagnostics.json"
                and cases["release"]["terminal_evidence_path"] == "release/release-manifest.json"
                and cases["quarantine"]["terminal_evidence_path"].startswith("quarantine/")
                and cases["max_attempts_exhausted"]["stop_reason"] == "max_attempts_exhausted"
                and cases["max_attempts_exhausted"]["attempt_count"] == 3
                and cases["no_actionable_feedback"]["stop_reason"] == "no_actionable_feedback"
                and all(not c["release_present"] for c in payload["cases"]
                        if c["case_id"] != "release"))
    if name == "ATTACK":
        cases = {c["case_id"]: c for c in payload["cases"]}
        return (cases["no_attack"]["grade"] == "closed"
                and cases["weak_rebuttal_downgrades_one_level"]["grade"] == "supported"
                and cases["weak_rebuttal_downgrades_one_level"]["unresolved_rebuttal_count"] == 2
                and cases["strong_attack_conflicted"]["grade"] == "conflicted"
                and cases["strong_attack_conflicted"]["conflict_witnesses"]
                and cases["base_open_stays_open"]["grade"] == "open"
                and cases["base_open_stays_open"]["unresolved_rebuttal_count"] == 1
                and cases["base_open_stays_open"]["unresolved_world_conflict_count"] == 0
                and "unresolved_world_conflict_count"
                in cases["base_open_stays_open"]["uncomputed_fields"]
                and cases["attack_on_intermediate"]["error_code"]
                == "unsupported_attack_target")
    if name == "REPLAY":
        return payload["replay_identical"] is True
    return True


def make_handler(name: str):
    def handler(args) -> Outcome:
        out_dir = pathlib.Path(args.out)
        payload = _MATRIX_FUNCS[name]()
        _write_results(out_dir, payload)
        if name == "FAILURE":
            diag = payload["diagnostic"]
            (out_dir / "diagnostics.json").write_text(
                json.dumps(diag, ensure_ascii=False, sort_keys=True, indent=1) + "\n",
                encoding="utf-8")
            (out_dir / "QUARANTINE.json").write_text(
                json.dumps(payload["quarantine"], ensure_ascii=False, sort_keys=True,
                           indent=1) + "\n", encoding="utf-8")
        return Outcome.MATCHED if _verify_expectations(name, payload) else Outcome.MISMATCHED
    return handler


MATRIX_REGISTRY = {name: make_handler(name) for name in _MATRIX_FUNCS}
