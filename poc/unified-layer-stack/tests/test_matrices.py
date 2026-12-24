"""第一层固定响应矩阵：同候选差分（M0/M2）+ 阴性对照（M1 无关知识变异）+ 必填字段。

矩阵的**顶层**必须承载 AC 列出的必填字段；`cases[]` 保留全部用例。
这里逐条断言「顶层字段存在」与「顶层取自主用例」，并断言知识门禁的因果翻转。
"""
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]  # poc/unified-layer-stack
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from run_poc import main as run_cli  # noqa: E402
from unified_layer_poc.matrices import (  # noqa: E402
    MATRIX_REGISTRY, run_matrix_case,
)

EXPECTED_MATRICES = {
    "STRUCT", "LAYER", "CAND", "POLLUTION", "ROUTEC", "CERT", "ATTACK",
    "WCONFLICT", "POLICY", "STORE", "FAILURE", "REPLAY", "UL", "CAUSAL",
    "P7", "MUTATE",
}

#: AC 清单里各矩阵的**顶层必填字段**（顶层取自 `primary_case_id` 指名的主用例）。
REQUIRED_TOP_LEVEL_FIELDS = {
    "LAYER": ("case_id", "effective_gate", "layer_norm_report_hash", "capability_bitmap",
              "knowledge_objects_refs", "design_objects_refs", "residual_append_hash_chain"),
    "CAND": ("case_id", "candidate_graph_hash", "choice_status", "adr_status",
             "adr_approved_by", "schema_check_report_hash"),
    "POLLUTION": ("case_id", "T_sets", "branch_kind", "contains_unreviewed_proposal",
                  "handoff_publishable", "release_present"),
    "ROUTEC": ("case_id", "candidate_attempt_chain_hash", "parent_candidate_hash",
               "unresolved_failure_fingerprints", "stop_reason", "terminal_evidence_path",
               "terminal_evidence_hash"),
    "CERT": ("case_id", "availability", "grade", "selected_base_certificate_hash",
             "citations", "world_citations", "gaps", "trace_hash"),
    "ATTACK": ("case_id", "grade", "unresolved_rebuttal_count",
               "unresolved_world_conflict_count", "conflict_witnesses", "error_code",
               "conflict_id"),
    "POLICY": ("case_id", "assessment_input_hash", "result_hash", "H(A_p)",
               "proposition_policy_ref", "usage_id", "trace_keys"),
    "UL": ("case_id", "predicate_id", "local_impl_hash", "doc_ref_hash", "positive_pass",
           "mutant_failed_code"),
    "CAUSAL": ("case_id", "candidate_graph_hash", "gate_decision_hash", "assess_results_hash",
               "release_present", "handoff_publishable", "release_manifest_sha256",
               "native_handoff_sha256", "mutant_kind"),
    "P7": ("case_id", "error_code", "staging_entered", "release_present", "decision_hash"),
    "MUTATE": ("case_id", "error_code", "staging_entered", "release_present", "decision_hash"),
    "FAILURE": ("case_id", "diagnostic", "publishable", "synthetic_selection",
                "candidate_graph_hash", "candidate_attempt_chain_hash", "loop_stop_reason",
                "staging_failure_reason", "release_present", "envelope_without_telemetry_hash",
                "gate_decision_hash", "assess_results_hash", "usage_id_set_hash"),
    "REPLAY": ("case_id", "replay_mode", "envelope_without_telemetry_hash",
               "gate_decision_hash", "assess_results_hash", "usage_id_set_hash"),
}


class MatrixTest(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="uls-matrix-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def run_matrix_case(self, case_id, **overrides):
        return run_matrix_case(case_id, **overrides)

    def test_m0_and_m2_share_same_candidate_graph(self):
        m0 = self.run_matrix_case("M0", execute_native=False)
        m2 = self.run_matrix_case("M2", execute_native=False)
        self.assertEqual(m0["candidate_graph_hash"], m2["candidate_graph_hash"])  # 同一候选
        self.assertTrue(m0["handoff_publishable"])
        self.assertFalse(m2["handoff_publishable"])
        self.assertNotEqual(m0["assess_results_hash"], m2["assess_results_hash"])
        self.assertFalse(m0["gate_decision_hash"] == m2["gate_decision_hash"])

    def test_kb_supported_case_is_publishable(self):
        """AC-12①：知识被支持 ⇒ 命题可锁 ⇒ 可发布（修复前 grade=open ⇒ 不可锁）。"""
        m1 = self.run_matrix_case("M1", execute_native=False)
        self.assertTrue(m1["knowledge_allowed"])
        self.assertTrue(m1["handoff_publishable"])
        self.assertEqual(m1["decision"]["reason_codes"], [])

    def test_kb_conflict_case_blocked_only_by_knowledge_rule(self):
        m2 = self.run_matrix_case("M2", execute_native=False)
        self.assertFalse(m2["knowledge_allowed"])
        self.assertIn("constraint_fail", m2["decision"]["reason_codes"])

    def test_irrelevant_knowledge_mutation_keeps_decision(self):
        base = self.run_matrix_case("M1", execute_native=False)
        mutated = self.run_matrix_case("M1", inject_unrelated_knowledge=True,
                                       execute_native=False)
        self.assertEqual(base["gate_decision_hash"], mutated["gate_decision_hash"])
        self.assertNotEqual(base["bundle_hash"], mutated["bundle_hash"])

    def test_all_matrices_registered_and_cli_writes_results(self):
        self.assertEqual(set(MATRIX_REGISTRY), EXPECTED_MATRICES)
        for name in sorted(EXPECTED_MATRICES):
            with self.subTest(matrix=name):
                out_dir = self.tmp / name.lower()
                rc = run_cli(["verify", "--matrix", name, "--out", str(out_dir)])
                self.assertEqual(rc, 0, name)
                result = out_dir / f"{name.lower()}-results.json"
                self.assertTrue(result.is_file(), name)
                payload = json.loads(result.read_text(encoding="utf-8"))
                for field in REQUIRED_TOP_LEVEL_FIELDS.get(name, ()):
                    self.assertIn(field, payload, f"{name}.{field}")

    def test_top_level_fields_match_primary_case(self):
        for name in ("POLLUTION", "ROUTEC", "CERT", "ATTACK", "POLICY", "UL"):
            with self.subTest(matrix=name):
                out_dir = self.tmp / f"{name.lower()}-primary"
                self.assertEqual(run_cli(["verify", "--matrix", name,
                                          "--out", str(out_dir)]), 0, name)
                payload = json.loads(
                    (out_dir / f"{out_dir.name}-results.json").read_text(encoding="utf-8"))
                cases = {c["case_id"]: c for c in payload["cases"]}
                primary = cases[payload["primary_case_id"]]
                for field in REQUIRED_TOP_LEVEL_FIELDS[name]:
                    if field in primary:
                        self.assertEqual(payload[field], primary[field], f"{name}.{field}")


if __name__ == "__main__":
    unittest.main()
