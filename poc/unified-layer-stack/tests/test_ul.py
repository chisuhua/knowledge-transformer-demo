"""Task 9 · `UL1–UL6` 唯一实现的正例 + 定向变异反例（AC-11）。"""
import copy
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]  # poc/unified-layer-stack
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from unified_layer_poc.ul import UL_IDS, evaluate_predicate  # noqa: E402


def ul1_positive():
    return {
        "allowed_sources": ["world"],
        "actual_read_requests": ["world"],
        "snapshot_proposal_ids": [],
        "positive_basis_namespaces": ["world"],
        "formal_basis_namespaces": ["world"],
        "proposal_events": {"generated": [], "written": [], "read": [], "injected": []},
        "world_propose_call_count": 0,
        "branch_kind": "clean",
        "contains_unreviewed_proposal": False,
        "handoff_publishable": False,
    }


def ul2_positive():
    return {
        "expected_view_refs": ["c1", "c2"],
        "rendered_context_refs": ["c1"],
        "actual_view_refs": ["c1"],
        "render_block_hashes": ["sha256:block"],
        "request_block_hashes": ["sha256:block"],
        "referenced_context_ids": ["c1"],
        "content_hash_mismatches": [],
        "quote_verified": True,
    }


def ul3_positive():
    h1, h2 = "sha256:" + "1" * 64, "sha256:" + "2" * 64
    s1, s2 = "sha256:" + "a" * 64, "sha256:" + "b" * 64
    receipts = [
        {"binding_id": "R-1", "applicability": "applicable",
         "scope_hash": "sha256:s1", "reason_code": "scope_conditions_met"},
        {"binding_id": "R-2", "applicability": "applicable",
         "scope_hash": "sha256:s2", "reason_code": "no_scope_conditions"},
    ]
    return {
        "expected_applicable_ids": ["R-1", "R-2"],
        "applicability_receipts": receipts,
        "recomputed_applicability": copy.deepcopy(receipts),
        "frozen_pool": {
            "R-1": {"rule_version": "v1", "params_hash": h1, "source_anchor_hash": s1},
            "R-2": {"rule_version": "v1", "params_hash": h2, "source_anchor_hash": s2},
        },
        "binding_status_by_id": {"R-1": "registered", "R-2": "human_approved"},
        "constraint_results": [
            {"binding_id": "R-1", "rule_version": "v1", "params_hash": h1,
             "source_anchor_hash": s1, "result": "pass", "recomputed_result": "pass"},
            {"binding_id": "R-2", "rule_version": "v1", "params_hash": h2,
             "source_anchor_hash": s2, "result": "pass", "recomputed_result": "pass"},
        ],
    }


def ul4_positive():
    chain = "sha256:" + "f" * 64
    hashes = {"native_handoff_sha256": "sha256:n", "native_design_hash": "sha256:d",
              "bundle_hash": "sha256:b", "report_hash": "sha256:r"}
    row = [{"choice_id": "C-001", "proposed_option_id": "O-001", "allowed": True}]
    return {
        "expected_choice_ids": ["C-001"],
        "gate_decision": {"per_choice": copy.deepcopy(row), "handoff_publishable": True},
        "recomputed_gate": {"per_choice": copy.deepcopy(row), "handoff_publishable": True},
        "pre_gate_conditions_ok": True,
        "post_materialization_conditions_ok": True,
        "staging_graph_hash": "sha256:" + "e" * 64,
        "report_graph_hash": "sha256:" + "e" * 64,
        "post_assess_design_snapshot_hash": "sha256:" + "e" * 64,
        "native_chain": {"all_exit_codes_zero": True, "reports_consistent": True},
        "usage_log_receipts_complete": True,
        "release_present": True,
        "release_manifest": {
            "loop_stop_reason": "publishable_candidate_found",
            "publication_scope": "example_equivalent_handoff",
            "s7_release": {"status": "not_evaluated", "reason": "poc_scope"},
            "candidate_attempt_chain_hash": chain,
            **hashes,
        },
        "manifest_recomputed_hashes": dict(hashes),
        "handoff_approved_by": "self",
        "handoff_outside_release": False,
        "candidate_attempt_chain_hash": chain,
        "terminal_evidence": {
            "candidate_attempt_chain_hash": chain,
            "loop_stop_reason": "publishable_candidate_found",
        },
    }


def ul5_positive():
    return {
        "required_props": [{
            "proposition_id": "p1", "allowed_grades": ["closed", "supported"],
            "allow_external": False, "allow_world_only": False,
            "min_document_leaf_count": 1, "require_all_document_leaves_verified": True,
        }],
        "assess_results": [{
            "proposition_id": "p1", "target_id": "p1",
            "result_hash": "sha256:" + "r" * 64,
            "availability": "compiled", "grade": "supported", "gaps": [],
            "selected_base_certificate": {
                "path": ["p1"], "document_leaves": [{"node_id": "c1"}],
                "external_leaves": [], "reasoning_steps": [],
                "path_base": "supported", "applied_caps": [],
            },
            "unresolved_rebuttal_count": 0,
            "unresolved_world_conflict_count": 0,
            "has_final_grade": False,
        }],
        "recomputed": [{
            "proposition_id": "p1", "target_id": "p1",
            "result_hash": "sha256:" + "r" * 64,
        }],
        "quad": {
            "proposed_option": "O-001", "recommendation_option": "O-001",
            "chosen": "O-001", "selected_as_source": "O-001",
            "option_space": ["O-001", "O-002"], "all_options_owned": True,
        },
    }


def ul6_positive():
    payload = {"layer_runs": [{"layer": "L1", "hash": "sha256:x"}],
               "assess_results": [], "gate_decision": {"handoff_publishable": False}}
    return {
        "replay_mode": "fixed_response",
        "first": copy.deepcopy(payload),
        "second": copy.deepcopy(payload),
        "usage_ids_first": {"occ1": "sha256:u1"},
        "usage_ids_second": {"occ1": "sha256:u1"},
        "usage_log_added_second": 0,
        "response_mapping_consistent": True,
    }


CASES = [
    ("UL1", ul1_positive(), lambda e: e["proposal_events"].__setitem__("written", ["sha256:p"]),
     "branch_kind_inconsistent"),
    ("UL2", ul2_positive(), lambda e: e["referenced_context_ids"].append("c9"),
     "referenced_outside_view"),
    ("UL3", ul3_positive(), lambda e: e["constraint_results"].pop(),
     "missing_obligation"),
    ("UL4", ul4_positive(), lambda e: e.__setitem__("handoff_approved_by", "human"),
     "handoff_approved_by_invalid"),
    ("UL5", ul5_positive(), lambda e: e["assess_results"][0].__setitem__(
        "result_hash", "sha256:" + "z" * 64), "result_hash_mismatch"),
    ("UL6", ul6_positive(), lambda e: e["second"]["gate_decision"].__setitem__(
        "handoff_publishable", True), "deterministic_payload_mismatch"),
]


class UlPredicateTest(unittest.TestCase):
    def test_ul_id_set_is_exactly_six(self):
        self.assertEqual(tuple(UL_IDS), ("UL1", "UL2", "UL3", "UL4", "UL5", "UL6"))
        self.assertEqual({case[0] for case in CASES}, set(UL_IDS))
        # 六个编号都在测试中出现（守卫 scan 需要）
        for pid in ("UL1", "UL2", "UL3", "UL4", "UL5", "UL6"):
            self.assertIn(pid, {case[0] for case in CASES})

    def test_each_predicate_positive_pass(self):
        for pid, positive, _mutate, _code in CASES:
            with self.subTest(predicate=pid):
                result = evaluate_predicate(pid, positive)
                self.assertEqual(result["predicate_id"], pid)
                self.assertTrue(result["passed"], result["reason_codes"])

    def test_each_predicate_directed_mutant_fails_with_specific_code(self):
        for pid, positive, mutate, expected_code in CASES:
            with self.subTest(predicate=pid):
                mutant = copy.deepcopy(positive)
                mutate(mutant)
                result = evaluate_predicate(pid, mutant)
                self.assertFalse(result["passed"])
                self.assertIn(expected_code, result["reason_codes"])

    def test_ul3_candidate_binding_and_duplicate_obligation_block(self):
        evidence = ul3_positive()
        evidence["binding_status_by_id"]["R-1"] = "candidate"
        self.assertIn("binding_not_authoritative",
                      evaluate_predicate("UL3", evidence)["reason_codes"])
        evidence = ul3_positive()
        evidence["constraint_results"].append(copy.deepcopy(evidence["constraint_results"][0]))
        self.assertIn("duplicate_obligation",
                      evaluate_predicate("UL3", evidence)["reason_codes"])

    def test_ul4_release_without_authorization_blocks(self):
        evidence = ul4_positive()
        evidence["pre_gate_conditions_ok"] = False
        evidence["gate_decision"]["handoff_publishable"] = False
        evidence["recomputed_gate"]["handoff_publishable"] = False
        evidence["release_present"] = True  # 违规：未授权却出现 release
        evidence["draft_diagnostics"] = {
            "diagnostic": True, "publishable": False, "synthetic_selection": True,
            "loop_stop_reason": "max_attempts_exhausted",
        }
        evidence["release_manifest"] = None
        reasons = evaluate_predicate("UL4", evidence)["reason_codes"]
        self.assertIn("release_present_when_not_publishable", reasons)

    def test_ul6_non_deterministic_model_is_not_applicable(self):
        evidence = ul6_positive()
        evidence["replay_mode"] = "non_deterministic_model"
        result = evaluate_predicate("UL6", evidence)
        self.assertTrue(result["passed"])
        self.assertFalse(result.get("applicable", True))


if __name__ == "__main__":
    unittest.main()
