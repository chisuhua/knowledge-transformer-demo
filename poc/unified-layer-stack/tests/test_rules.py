"""Task 5 · `RuleBinding` 12 键封闭求值器（ADR-004 §三.2；design.md §5.4、D13）。"""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]  # poc/unified-layer-stack
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from unified_layer_poc.rules import (  # noqa: E402
    SchemaError, can_veto, evaluate, rule_binding_schema, validate_rule_binding,
)

SRC_HASH = "sha256:" + "a" * 64


def binding(**over):
    b = {
        "rule_id": "R-1", "rule_version": "v1", "binding_status": "registered",
        "source_ref": {"claim_id": "c1", "source_hash": SRC_HASH, "anchor": "p1", "quote": "q"},
        "target_path": "opt.modality", "operator": "exact_string_equals",
        "selector": "scalar", "expected": "asserted", "scope": {"conditions": []},
        "mandatory": True, "required_support": None, "on_unknown": "block",
    }
    b.update(over)
    return b


def subject(**over):
    s = {"opt": {"modality": "asserted", "hedge": False, "conditions": ["x"]},
         "req": {"necessity": "must", "priority": 3},
         "sources": {"c1": {"source_hash": SRC_HASH, "anchor": "p1", "quote": "q"}},
         "references": {"REF-1": {"ok": True}}}
    s.update(over)
    return s


class RuleBindingSchemaTest(unittest.TestCase):
    def test_exactly_twelve_top_level_keys(self):
        schema = rule_binding_schema()
        self.assertEqual(len(list(schema["properties"])), 12)
        self.assertFalse(schema["additionalProperties"])

    def test_unknown_top_level_key_is_structural_error(self):
        bad = binding()
        bad["rogue_field"] = 1
        with self.assertRaises(SchemaError):
            validate_rule_binding(bad)
        # 结构非法 **不是** 业务 unknown：evaluate() 也必须结构拒绝（不产出 RuleResult）
        with self.assertRaises(SchemaError):
            evaluate(bad, subject())

    def test_required_support_must_be_null(self):
        with self.assertRaises(SchemaError):
            validate_rule_binding(binding(required_support="verified"))

    def test_on_unknown_must_be_block(self):
        with self.assertRaises(SchemaError):
            validate_rule_binding(binding(on_unknown="ignore"))

    def test_source_ref_claim_and_world_are_mutually_exclusive(self):
        bad = binding(source_ref={"claim_id": "c1", "world_ref": "w@1", "source_hash": SRC_HASH,
                                  "anchor": "p1", "quote": "q"})
        with self.assertRaises(SchemaError):
            validate_rule_binding(bad)


class RuleEvaluationTest(unittest.TestCase):
    def test_pass_and_fail(self):
        self.assertEqual(evaluate(binding(), subject()).result, "pass")
        self.assertEqual(evaluate(binding(expected="denied"), subject()).result, "fail")

    def test_missing_target_yields_unknown_not_error(self):
        # 白名单内但 subject 里不存在 ⇒ target_not_found（白名单外是另一个 reason_code）
        r = evaluate(binding(target_path="opt.claim_ids"), subject())
        self.assertEqual(r.result, "unknown")
        self.assertEqual(r.reason_code, "target_not_found")

    def test_non_whitelisted_target_is_unknown(self):
        r = evaluate(binding(target_path="secret.field"), subject())
        self.assertEqual(r.result, "unknown")
        self.assertEqual(r.reason_code, "target_path_not_whitelisted")

    def test_type_mismatch_is_unknown(self):
        r = evaluate(binding(target_path="opt.hedge", operator="exact_string_equals"), subject())
        self.assertEqual(r.result, "unknown")
        self.assertEqual(r.reason_code, "target_type_mismatch")

    def test_unregistered_operator_is_unknown(self):
        r = evaluate(binding(operator="fuzzy_match"), subject())
        self.assertEqual(r.result, "unknown")
        self.assertEqual(r.reason_code, "operator_not_registered")

    def test_string_in_set_with_list_all_and_list_none(self):
        b = binding(target_path="opt.conditions", operator="string_in_set",
                    selector="list_all", expected=["x", "y"])
        self.assertEqual(evaluate(b, subject()).result, "pass")
        b2 = binding(target_path="opt.conditions", operator="string_in_set",
                     selector="list_none", expected=["x"])
        self.assertEqual(evaluate(b2, subject()).result, "fail")

    def test_number_compare(self):
        b = binding(target_path="req.priority", operator="number_compare",
                    expected={"op": "ge", "value": 3})
        self.assertEqual(evaluate(b, subject()).result, "pass")
        b2 = binding(target_path="req.priority", operator="number_compare",
                     expected={"op": "gt", "value": 3})
        self.assertEqual(evaluate(b2, subject()).result, "fail")

    def test_reference_valid_requires_compiled_checker(self):
        b = binding(target_path="ref", operator="reference_valid", expected=None)
        r = evaluate(b, subject(ref="REF-1"))
        self.assertEqual(r.result, "unknown")
        self.assertEqual(r.reason_code, "required_evaluation_not_compiled")
        r2 = evaluate(b, subject(ref="REF-1"), reference_checker=lambda ref: True)
        self.assertEqual(r2.result, "pass")
        r3 = evaluate(b, subject(ref="REF-1"), reference_checker=lambda ref: False)
        self.assertEqual(r3.result, "fail")

    def test_checker_exception_is_error_not_unknown(self):
        b = binding(target_path="ref", operator="reference_valid", expected=None)

        def boom(ref):
            raise RuntimeError("boom")

        r = evaluate(b, subject(ref="REF-1"), reference_checker=boom)
        self.assertEqual(r.result, "error")
        self.assertEqual(r.reason_code, "reference_checker_failed")

    def test_source_anchor_mismatch_is_unknown(self):
        r = evaluate(binding(), subject(sources={"c1": {"source_hash": "sha256:" + "b" * 64,
                                                        "anchor": "p1", "quote": "q"}}))
        self.assertEqual(r.result, "unknown")
        self.assertEqual(r.reason_code, "source_anchor_invalid")

    def test_candidate_binding_cannot_veto(self):
        self.assertTrue(can_veto(binding(binding_status="registered")))
        self.assertTrue(can_veto(binding(binding_status="human_approved")))
        self.assertFalse(can_veto(binding(binding_status="candidate")))

    def test_result_carries_ul3_fields(self):
        r = evaluate(binding(), subject())
        self.assertEqual(r.binding_id, "R-1")
        self.assertEqual(r.rule_version, "v1")
        self.assertTrue(r.params_hash.startswith("sha256:"))
        self.assertTrue(r.source_anchor_hash.startswith("sha256:"))


if __name__ == "__main__":
    unittest.main()
