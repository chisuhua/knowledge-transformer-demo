"""Task 11 · 第一层固定响应矩阵：同候选差分（M0/M2）+ 阴性对照（M1 无关知识变异）。"""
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
    MATRIX_REGISTRY, _knowledge_case, run_matrix_case,
)

EXPECTED_MATRICES = {
    "STRUCT", "LAYER", "CAND", "POLLUTION", "ROUTEC", "CERT", "ATTACK",
    "WCONFLICT", "POLICY", "STORE", "FAILURE", "REPLAY", "UL", "CAUSAL",
    "P7", "MUTATE",
}


class MatrixTest(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="uls-matrix-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def run_matrix_case(self, case_id, **overrides):
        return run_matrix_case(case_id, **overrides)

    def test_m0_and_m2_share_same_candidate_graph(self):
        m0 = self.run_matrix_case("M0")
        m2 = self.run_matrix_case("M2")
        self.assertEqual(m0["candidate_graph_hash"], m2["candidate_graph_hash"])  # 同一候选
        self.assertTrue(m0["release_present"])
        self.assertFalse(m2["release_present"])
        self.assertNotEqual(m0["assess_results_hash"], m2["assess_results_hash"])
        self.assertFalse(m0["gate_decision_hash"] == m2["gate_decision_hash"])

    def test_irrelevant_knowledge_mutation_keeps_decision(self):
        base = self.run_matrix_case("M1")
        mutated = self.run_matrix_case("M1", inject_unrelated_knowledge=True)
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
                json.loads(result.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
