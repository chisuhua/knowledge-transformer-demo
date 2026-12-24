"""Task 8 · 层执行骨架：D1 effective_gate / D2 早退 / D3 LayerNorm / D4 残差链。"""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]  # poc/unified-layer-stack
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from unified_layer_poc.canonical import canonical_json, sha256_hex  # noqa: E402
from unified_layer_poc.assess import StructuredInputError  # noqa: E402
from unified_layer_poc.layers import (  # noqa: E402
    GENERIC_CHECKS, LAYER_SPECIFIC_CHECKS, LIGHTWEIGHT_REPLAY_MIN_GATE, LAYERS,
    MODEL_ROLE_BY_LAYER, MODEL_ROLES, LayerRunner, assert_model_role_allowed,
    compute_effective_gate, model_role_activation,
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


class L1GateSemanticsTest(unittest.TestCase):
    """ADR-002 §一.5 L1 行：0.3≤Gate<0.5 只做锚点忠实性轻量回放，不生成新抽取编译位。"""

    def setUp(self):
        self.runner = LayerRunner(input_manifest_hash="sha256:" + "e" * 64)

    def test_low_gate_lightweight_replay_without_new_extraction_bit(self):
        for gate in (LIGHTWEIGHT_REPLAY_MIN_GATE, 0.49):
            with self.subTest(gate=gate):
                entry = self.runner.run_layer(layer="L1", effective_gate=gate)
                self.assertEqual(entry["status"], "lightweight_replay")
                self.assertFalse(entry["capability_bitmap_bit"])
                self.assertEqual(entry["objects_added"], [])
                self.assertEqual(entry["failure_code"],
                                 "model_extraction_not_run_below_gate")
                self.assertEqual(entry["model_role"], "D-SPEC")
                self.assertFalse(entry["model_role_allowed"])

    def test_below_lightweight_floor_is_skipped_low_gate(self):
        entry = self.runner.run_layer(layer="L1", effective_gate=0.1)
        self.assertEqual(entry["status"], "skipped_low_gate")
        self.assertEqual(entry["failure_code"], "gate_below_threshold")
        self.assertFalse(entry["capability_bitmap_bit"])

    def test_full_gate_compiles_and_sets_bit(self):
        entry = self.runner.run_layer(layer="L1", effective_gate=0.5)
        self.assertEqual(entry["status"], "completed")
        self.assertTrue(entry["capability_bitmap_bit"])
        self.assertTrue(entry["model_role_allowed"])

    def test_d_spec_call_rejected_below_gate(self):
        for gate in (0.3, 0.49):
            with self.subTest(gate=gate):
                with self.assertRaises(StructuredInputError) as ctx:
                    assert_model_role_allowed("L1", gate)
                self.assertEqual(ctx.exception.code, "model_role_gate_below_threshold")
        status = assert_model_role_allowed("L1", 0.5)
        self.assertTrue(status["allowed"])
        self.assertEqual(status["role"], "D-SPEC")

    def test_c_star_enumeration_is_exactly_manifest_declared(self):
        self.assertEqual(MODEL_ROLES, ("D-AUTH", "D-EVAL", "D-SPEC"))
        self.assertEqual(MODEL_ROLE_BY_LAYER,
                         {"L1": "D-SPEC", "L3": "D-EVAL", "L5": "D-AUTH"})
        for layer, role in MODEL_ROLE_BY_LAYER.items():
            with self.subTest(layer=layer):
                status = model_role_activation(layer, 0.5)
                self.assertEqual(status["role"], role)
                self.assertTrue(status["allowed"])
                self.assertEqual(status["required_gate"], 0.5)

    def test_layers_enumeration_has_seven_levels(self):
        self.assertEqual(len(LAYERS), 7)


if __name__ == "__main__":
    unittest.main()
