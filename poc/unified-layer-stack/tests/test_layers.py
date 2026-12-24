"""Task 8 · 层执行骨架：D1 effective_gate / D2 早退 / D3 LayerNorm / D4 残差链。"""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]  # poc/unified-layer-stack
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from unified_layer_poc.canonical import canonical_json, sha256_hex  # noqa: E402
from unified_layer_poc.layers import (  # noqa: E402
    GENERIC_CHECKS, LAYER_SPECIFIC_CHECKS, LayerRunner, compute_effective_gate,
)


def recompute_chain(entry):
    """独立按 D4 公式复算残差链（不调用实现，防自证）。"""
    cur = entry["parent_residual_chain_hash"]
    for ref in entry["objects_added"]:
        cur = sha256_hex(canonical_json(cur) + canonical_json(ref))
    return cur


class LayerContractTest(unittest.TestCase):
    def setUp(self):
        self.runner = LayerRunner(input_manifest_hash="sha256:" + "e" * 64)
        self.bad_delta = {
            "objects_added": [{"kind": "claim"}],  # 缺 id/content_hash/provenance
            "available_ids": ["known"],
            "references": ["missing"],
            "parent_residual_chain_hash": "a" * 64,
            "residual_chain_hash": "b" * 64,
            "mutated_existing": ["old-obj"],
        }

    def test_low_gate_keeps_layer_run_entry(self):
        entry = self.runner.run_layer(layer="L3", effective_gate=0.3)
        self.assertEqual(entry["status"], "skipped_low_gate")
        self.assertEqual(entry["objects_added"], [])
        self.assertFalse(entry["capability_bitmap_bit"])
        self.assertEqual(entry["failure_code"], "gate_below_threshold")
        self.assertEqual(entry["effective_gate"], 0.3)

        # D1：纯确定性层 1.0 且 gate_applicable=false；模型层取冻结输入
        pure = compute_effective_gate("L4")
        self.assertEqual(pure, {"effective_gate": 1.0, "gate_applicable": False})
        model = compute_effective_gate("L3", {"layer_gates": {"L3": 0.49}})
        self.assertEqual(model, {"effective_gate": 0.49, "gate_applicable": True})

        ok = self.runner.run_layer(layer="L3", effective_gate=1.0)
        self.assertEqual(ok["status"], "completed")
        self.assertTrue(ok["capability_bitmap_bit"])

    def test_layer_norm_four_generic_checks(self):
        report = self.runner.layer_norm_report(layer="L3", delta=self.bad_delta)
        for check in GENERIC_CHECKS:
            self.assertIn(check, report["checks"])
        for check in LAYER_SPECIFIC_CHECKS["L3"]:
            self.assertIn(check, report["checks"])
        for check in GENERIC_CHECKS:
            self.assertFalse(report["checks"][check]["passed"], check)
        self.assertFalse(report["passed"])

    def test_residual_chain_hash_is_full_sha256_and_recomputable(self):
        entry = self.runner.run_layer(layer="L1", effective_gate=1.0)
        self.assertEqual(len(entry["residual_chain_hash"]), 64)
        self.assertEqual(recompute_chain(entry), entry["residual_chain_hash"])

        obj = {"kind": "claim", "id": "c1", "content_hash": "sha256:" + "1" * 64,
               "provenance": "observed"}
        with_obj = self.runner.run_layer(layer="L1", effective_gate=1.0, objects_added=[obj])
        self.assertEqual(len(with_obj["residual_chain_hash"]), 64)
        self.assertEqual(recompute_chain(with_obj), with_obj["residual_chain_hash"])
        self.assertNotEqual(with_obj["residual_chain_hash"], entry["residual_chain_hash"])


if __name__ == "__main__":
    unittest.main()
