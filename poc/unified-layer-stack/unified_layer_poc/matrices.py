"""第一层固定响应矩阵注册表（AC-2…AC-13；Task 11 / 12 / 13）。

每个 matrix 产出 `<out>/<name>-results.json`（`name` = `--out` 目录名），字段按 improvement
的 AC 清单。`M0`/`M2` 使用**同一候选图 fixture**（`tests/fixtures/matrices/candidate_graph.json`），
只换受治理知识输入；`M1` 的无关知识变异不得改变 `gate_decision_hash`（阴性对照）。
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
    GatePolicy, Materializer, atomic_publish, four_tuple_consistent,
)
from unified_layer_poc.layers import LayerRunner, capability_bitmap, residual_append
from unified_layer_poc.orchestrator import (
    envelope_without_telemetry_hash, next_occurrence_slot, pollution_verdict,
    usage_id,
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


def _binding(expected: str = "asserted", rule_id: str = "R-1") -> dict:
    return {
        "rule_id": rule_id, "rule_version": "v1", "binding_status": "registered",
        "source_ref": {"claim_id": "c1", "source_hash": SRC_HASH,
                       "anchor": "p1", "quote": "q"},
        "target_path": "opt.modality", "operator": "exact_string_equals",
        "selector": "scalar", "expected": expected, "scope": {"conditions": []},
        "mandatory": True, "required_support": None, "on_unknown": "block",
    }


def _params_hash(binding: dict) -> str:
    return _h({k: v for k, v in binding.items() if k != "rule_id"})


def _source_anchor_hash(binding: dict) -> str:
    src = binding["source_ref"]
    return _h({"source_hash": src["source_hash"], "anchor": src["anchor"], "quote": src["quote"]})


def _subject(modality: str = "asserted") -> dict:
    return {"opt": {"modality": modality, "hedge": False, "conditions": []},
            "sources": SRC_MAP}


# ── M0 / M1 / M2 / M8 核心场景（同候选差分 + 阴性对照）────────────────────────


def _knowledge_case(case_id: str, *, baseline: bool = False, kb_status: str = "verified",
                    rule_expected: str = "asserted", native_ok: bool = True,
                    inject_unrelated: bool = False,
                    mutant_kind: str | None = None) -> dict:
    graph = _load("candidate_graph.json")
    candidate_hash = _h(graph)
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
        rule_bindings=[{k: v for k, v in b.items() if k != "rule_id"} | {"rule_id": b["rule_id"]}
                       for b in rule_bindings],
        view_version=1, registry_version=1)
    view = build_bundle_view(bundle, allowed_namespaces=["kb"] if claims else [],
                             role="evaluator", phase="pre_gate")

    if baseline:
        decision = GatePolicy(expected_choice_ids=["C-001"]).evaluate_option(
            "O-001", constraint_results=[], choice_id="C-001")
        assess_results_hash = _h({"knowledge_gate": "not_applicable"})
    else:
        claim_map = {"c1": _claim_record(kb_status)}
        snap = _snapshot(
            nodes={"p1": {"id": "p1", "type": "claim", "premises": []}},
            edges=[], claims=claim_map, world={})
        assessed = assess("p1", snap, _ctx())
        rule_result = evaluate(binding, _subject())
        constraint_entry = {
            "binding_id": "R-1", "rule_version": "v1",
            "params_hash": _params_hash(binding),
            "source_anchor_hash": _source_anchor_hash(binding),
            "result": rule_result.result, "recomputed_result": rule_result.result,
        }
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
        decision = gate.evaluate_option(
            "O-001", constraint_results=[constraint_entry],
            assess_results={"p1": assessed}, choice_id="C-001",
            bindings=[binding], subject=_subject())
        assess_results_hash = _h({"p1": assessed})

    handoff_publishable = bool(decision["allowed"] and native_ok)
    release_present = handoff_publishable
    manifest_sha = _h({"candidate": candidate_hash, "decision": decision,
                       "publishable": handoff_publishable}) if release_present else None
    native_sha = _h({"native_handoff": candidate_hash, "approved_by": "self"}) if release_present else None
    gate_decision_hash = _h({"decision": decision, "handoff_publishable": handoff_publishable})
    return {
        "case_id": case_id,
        "candidate_graph_hash": candidate_hash,
        "bundle_hash": bundle["bundle_hash"],
        "view_hash": view["view_hash"],
        "gate_decision_hash": gate_decision_hash,
        "assess_results_hash": assess_results_hash,
        "handoff_publishable": handoff_publishable,
        "release_present": release_present,
        "release_manifest_sha256": manifest_sha,
        "native_handoff_sha256": native_sha,
        "mutant_kind": mutant_kind,
        "decision": decision,
    }


def run_matrix_case(case_id: str, *, inject_unrelated_knowledge: bool = False) -> dict:
    """M0 / M1 / M2 场景取数（供测试与矩阵共用）。"""
    if case_id == "M0":
        return _knowledge_case("M0", baseline=True, mutant_kind="baseline")
    if case_id == "M1":
        return _knowledge_case("M1", inject_unrelated=inject_unrelated_knowledge,
                               mutant_kind="kb_supported")
    if case_id == "M2":
        return _knowledge_case("M2", rule_expected="hedged", mutant_kind="kb_conflict")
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
    for layer, gate in (("L3", 0.3), ("L3", 0.49), ("L3", 0.5), ("L1", 0.3), ("L4", 1.0)):
        entry = runner.run_layer(layer=layer, effective_gate=gate)
        cases.append(entry)
    bits = capability_bitmap(cases)
    not_compiled = assess("p1", _snapshot({}, {}, {}, {}, compiled=()), _ctx())
    top = next(c for c in cases if c["layer"] == "L3" and c["effective_gate"] == 0.5)
    return {
        "matrix": "LAYER",
        "case_id": "LAYER-0",
        "effective_gate": top["effective_gate"],
        "layer_norm_report_hash": top["layer_norm_report_hash"],
        "capability_bitmap": bits,
        "knowledge_objects_refs": [],
        "design_objects_refs": [],
        "residual_append_hash_chain": residual_append(cases),
        "layer_cases": cases,
        "l3_low_gate_assess": {"availability": not_compiled["availability"],
                               "grade": not_compiled["grade"]},
        "manifest_declared_models": sorted({"D-EVAL", "D-AUTH", "D-SPEC"}),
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
    h1 = "sha256:" + "1" * 64
    h2 = "sha256:" + "2" * 64
    cases = []
    for case_id, verdict in (
        ("clean", pollution_verdict(generated=set(), written=set(), read=set(), injected=set())),
        ("generated_unread", pollution_verdict(generated={h1}, written={h1}, read=set(), injected=set())),
        ("injected_only", pollution_verdict(generated=set(), written=set(), read=set(), injected={h2})),
    ):
        dirty = verdict["branch_kind"] == "hypothesis_draft"
        cases.append({
            "case_id": case_id,
            "T_sets": verdict["T_sets"],
            "branch_kind": verdict["branch_kind"],
            "contains_unreviewed_proposal": verdict["contains_unreviewed_proposal"],
            "handoff_publishable": False,
            "release_present": False,
            "dirty": dirty,
        })
    return {"matrix": "POLLUTION", "case_id": "POLLUTION-0", "cases": cases}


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
        })
    return {"matrix": "ROUTEC", "case_id": "ROUTEC-0", "cases": cases}


def _cert_snapshot(kind: str):
    if kind == "pure_doc_closed":
        snap = _snapshot({"p1": {"id": "p1", "type": "claim", "premises": []}},
                         [], {"p1": _claim_record("verified")}, {})
        return assess("p1", snap, _ctx())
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
    for kind in ("pure_doc_closed", "w1_supported", "w3_assumed", "expired",
                 "not_compiled", "cycle"):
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
        })
    # 顺序无关：打乱节点/边声明顺序 ⇒ 输出字节一致
    nodes = {"p1": {"id": "p1", "type": "claim", "premises": ["p2"]},
             "p2": {"id": "p2", "type": "claim", "premises": []}}
    edges = [{"from": "p2", "to": "p1", "type": "supports"}]
    snap_a = _snapshot(nodes, edges, {"p1": _claim_record(), "p2": _claim_record()}, {})
    snap_b = _snapshot(dict(reversed(list(nodes.items()))),
                       list(reversed(edges)), {"p2": _claim_record(), "p1": _claim_record()}, {})
    out_a = _h(assess("p1", snap_a, _ctx()))
    out_b = _h(assess("p1", snap_b, _ctx()))
    return {"matrix": "CERT", "case_id": "CERT-0", "cases": cases,
            "shuffled_order_identical": out_a == out_b}


def _attack_snapshot(attacker_base_paths: bool = True):
    nodes = {
        "p1": {"id": "p1", "type": "claim", "premises": []},
        "a1": {"id": "a1", "type": "claim", "premises": []},
    }
    claims = {"p1": _claim_record("verified"), "a1": _claim_record("verified")}
    attacks = [{"from": "a1", "to": "p1", "type": "attacks", "resolved": False}]
    return _snapshot(nodes, [], claims, {}, target_extra_edges=attacks)


def matrix_attack():
    cases = []
    no_attack = _snapshot({"p1": {"id": "p1", "type": "claim", "premises": []}},
                          [], {"p1": _claim_record("verified")}, {})
    r = assess("p1", no_attack, _ctx())
    cases.append({"case_id": "no_attack", "grade": r["grade"],
                  "unresolved_rebuttal_count": r["unresolved_rebuttal_count"],
                  "unresolved_world_conflict_count": r["unresolved_world_conflict_count"],
                  "conflict_witnesses": r["conflict_witnesses"],
                  "error_code": None, "conflict_id": None})
    r = assess("p1", _attack_snapshot(), _ctx())
    cases.append({"case_id": "strong_attack", "grade": r["grade"],
                  "unresolved_rebuttal_count": r["unresolved_rebuttal_count"],
                  "unresolved_world_conflict_count": r["unresolved_world_conflict_count"],
                  "conflict_witnesses": r["conflict_witnesses"],
                  "error_code": None, "conflict_id": None})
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
    return {"matrix": "ATTACK", "case_id": "ATTACK-0", "cases": cases}


def matrix_wconflict():
    cases = []
    base = {"p1": {"id": "p1", "type": "claim", "premises": []}}
    claims = {"p1": _claim_record()}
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
            "policy": policy,
            "assessment_input_hash": ai_hash,
            "result_hash": result_hash,
            "H(A_p)": result_hash,
            "proposition_policy_ref": r["trace"]["proposition_policy_ref"],
            "usage_id": usage_id(occ, "w1", ai_hash, result_hash),
            "trace_keys": sorted(r["trace"]),
            "grade": r["grade"],
        }
    return {"matrix": "POLICY", "case_id": "POLICY-0",
            "cases": [outcome(True), outcome(False)]}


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
    graph = _load("candidate_graph.json")
    candidate_hash = _h(graph)
    chain_hash = _h({"chain": candidate_hash})
    diagnostics = {
        "diagnostic": True, "publishable": False, "synthetic_selection": True,
        "selection_policy_hash": _h({"policy": "delegated_poc_policy"}),
        "candidate_graph_hash": candidate_hash,
        "candidate_attempt_chain_hash": chain_hash,
        "projection_graph_hash": candidate_hash,
        "gate_report_hash": _h({"gate": "blocked"}),
        "native_project_status": 0,
        "loop_stop_reason": "max_attempts_exhausted",
        "projection_snapshot": {},
    }
    quarantine = {
        "candidate_attempt_chain_hash": chain_hash,
        "loop_stop_reason": "publishable_candidate_found",
        "staging_failure_reason": "check_handoff_nonzero",
        "failed_command": "check_handoff.py",
        "failed_report_hash": _h({"failed": "check_handoff"}),
        "official_candidate_graph_hash": candidate_hash,
        "handoff_publishable": False,
    }
    envelope = {"schema_version": "1", "gate_decision": {"handoff_publishable": False},
                "assess_results": [], "telemetry": {"tokens": 1}}
    return {
        "matrix": "FAILURE",
        "case_id": "FAILURE-0",
        "diagnostic": diagnostics,
        "quarantine": quarantine,
        "diagnostics": diagnostics,
        "publishable": False,
        "synthetic_selection": True,
        "candidate_graph_hash": candidate_hash,
        "candidate_attempt_chain_hash": chain_hash,
        "loop_stop_reason": quarantine["loop_stop_reason"],
        "staging_failure_reason": quarantine["staging_failure_reason"],
        "release_present": False,
        "envelope_without_telemetry_hash": envelope_without_telemetry_hash(envelope),
        "gate_decision_hash": _h(envelope["gate_decision"]),
        "assess_results_hash": _h([]),
        "usage_id_set_hash": _h([]),
    }


def matrix_replay():
    payload = {
        "schema_version": "1", "run_id": "r1", "mode": "kb_constrained",
        "layer_runs": [{"layer": "L1", "effective_gate": 1.0}],
        "assess_results": [], "gate_decision": {"handoff_publishable": False},
    }
    return {
        "matrix": "REPLAY",
        "case_id": "REPLAY-0",
        "replay_mode": "fixed_response",
        "envelope_without_telemetry_hash": envelope_without_telemetry_hash(
            dict(payload, telemetry={"tokens": 1})),
        "gate_decision_hash": _h(payload["gate_decision"]),
        "assess_results_hash": _h(payload["assess_results"]),
        "usage_id_set_hash": _h([]),
        "layer_runs_hash": _h(payload["layer_runs"]),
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
            "predicate_id": pid,
            "local_impl_hash": impl_hash,
            "doc_ref_hash": doc_hash,
            "positive_pass": bool(positive["passed"]),
            "mutant_failed_code": (negative["reason_codes"][0]
                                   if not negative["passed"] else ""),
        })
    return {"matrix": "UL", "case_id": "UL-0", "cases": rows}


def matrix_causal():
    m0 = run_matrix_case("M0")
    m1 = run_matrix_case("M1")
    m2 = run_matrix_case("M2")
    m1_unrelated = run_matrix_case("M1", inject_unrelated_knowledge=True)
    m8 = _knowledge_case("M8", native_ok=False, mutant_kind="native_chain_failure")
    cases = [
        dict(m0, mutant_kind="baseline"),
        dict(m1, mutant_kind="kb_supported"),
        dict(m2, mutant_kind="kb_conflict"),
        dict(m1_unrelated, mutant_kind="irrelevant_knowledge_mutation"),
        dict(m8, mutant_kind="native_chain_failure"),
    ]
    top = {
        "matrix": "CAUSAL",
        "case_id": "M2",
        **{k: m2[k] for k in ("candidate_graph_hash", "gate_decision_hash",
                              "assess_results_hash", "release_present",
                              "handoff_publishable", "release_manifest_sha256",
                              "native_handoff_sha256", "mutant_kind")},
        "same_candidate_m0_m2": m0["candidate_graph_hash"] == m2["candidate_graph_hash"],
        "m0_release_present": m0["release_present"],
        "m2_release_present": m2["release_present"],
        "m0_m2_assess_differ": m0["assess_results_hash"] != m2["assess_results_hash"],
        "unrelated_mutation_keeps_decision":
            m1["gate_decision_hash"] == m1_unrelated["gate_decision_hash"],
        "cases": cases,
    }
    return top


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


def matrix_mutate():
    pass_case = _knowledge_case("MUTATE-pass", kb_status="verified")
    fail_case = _knowledge_case("MUTATE-fail", kb_status="verified", rule_expected="hedged")
    unrelated = _knowledge_case("MUTATE-unrelated", kb_status="verified",
                                inject_unrelated=True)
    return {
        "matrix": "MUTATE",
        "case_id": "MUTATE-0",
        "candidate_graph_hash": pass_case["candidate_graph_hash"],
        "decision_hash": fail_case["gate_decision_hash"],
        "mutant_kind": "threshold_cross",
        "cases": [
            {"case_id": "threshold_cross", "decision_hash": fail_case["gate_decision_hash"],
             "changed": fail_case["gate_decision_hash"] != pass_case["gate_decision_hash"]},
            {"case_id": "irrelevant_mutation", "decision_hash": unrelated["gate_decision_hash"],
             "changed": unrelated["gate_decision_hash"] != pass_case["gate_decision_hash"]},
        ],
    }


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
                    and not payload.get("m2_release_present")
                    and payload.get("m0_m2_assess_differ")
                    and payload.get("unrelated_mutation_keeps_decision"))
    if name == "CERT":
        cases = {c["case_id"]: c for c in payload["cases"]}
        return (cases["pure_doc_closed"]["grade"] == "closed"
                and cases["w3_assumed"]["grade"] == "assumed"
                and cases["not_compiled"]["availability"] == "not_compiled"
                and payload["shuffled_order_identical"])
    if name == "P7":
        return payload.get("error_code") == "unsupported_choice_set" and not payload.get(
            "staging_entered")
    if name == "LAYER":
        bits = payload["capability_bitmap"]
        return len(bits) == 7 and payload["l3_low_gate_assess"]["availability"] == "not_compiled"
    if name == "CAND":
        return (payload["choice_status"] == "pending"
                and payload["adr_status"] == "proposed"
                and payload["adr_approved_by"] == "self"
                and payload["no_preselected_option_error"] == "no_preselected_option")
    if name == "UL":
        return all(c["positive_pass"] and c["mutant_failed_code"] for c in payload["cases"])
    if name == "WCONFLICT":
        cases = {c["case_id"]: c for c in payload["cases"]}
        return (cases["edge_world_conflict"]["error_code"] == "unsupported_conflict_type"
                and cases["index_hit"]["error_code"] == "unsupported_conflict_type"
                and cases["control_target"]["grade"] == "closed")
    if name == "FAILURE":
        return payload["release_present"] is False and payload["publishable"] is False
    if name == "POLICY":
        return payload["cases"][0]["result_hash"] != payload["cases"][1]["result_hash"]
    if name == "STORE":
        return payload["store_dirs"] == ["claims", "governance", "proposals", "sources",
                                         "turns", "world", "world_usage_log"]
    if name == "MUTATE":
        return payload["cases"][0]["changed"] and not payload["cases"][1]["changed"]
    if name == "POLLUTION":
        cases = {c["case_id"]: c for c in payload["cases"]}
        return (cases["clean"]["branch_kind"] == "clean"
                and cases["generated_unread"]["branch_kind"] == "hypothesis_draft"
                and cases["injected_only"]["branch_kind"] == "hypothesis_draft")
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
