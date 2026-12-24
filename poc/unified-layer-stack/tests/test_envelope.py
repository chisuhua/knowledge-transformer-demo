"""`UnifiedRunEnvelope` 契约测试（ADR-005 §一；design.md §3、§5.6、D11）。

- 顶层键集合封闭（`ENVELOPE_REQUIRED_KEYS` 全在）；
- `telemetry` 与 `envelope_hash` **不进哈希域**；
- `gate_decision.knowledge_gate` 必填且取值合法（D11：baseline ⇒ `not_applicable`）；
- `assess_results[]` 带 `result_hash`（`H(A_p)`）且 `AssessResult` 内部无自引用。
"""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]  # poc/unified-layer-stack
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from unified_layer_poc.assess import StructuredInputError  # noqa: E402
from unified_layer_poc.gate import (  # noqa: E402
    ENVELOPE_REQUIRED_KEYS, build_assess_result_entry, build_unified_run_envelope,
    envelope_hash,
)
from unified_layer_poc.orchestrator import knowledge_gate_identifier  # noqa: E402


def _envelope(**overrides):
    payload = {
        "schema_version": "1",
        "run_id": "run-1",
        "mode": "kb_constrained",
        "input_manifest": {"bundle_hash": "sha256:" + "b" * 64},
        "layer_runs": [{"layer": "L0", "effective_gate": 1.0}],
        "constraint_results": [],
        "applicability_results": [],
        "assess_results": [],
        "design_grounding_report_hash": "sha256:" + "r" * 64,
        "hypothesis_channel": {"proposal_ids": [], "count": 0,
                               "admissible_for_lock": False,
                               "contains_unreviewed_proposal": False},
        "existing_domain_checks": [{"command": "validate", "returncode": 0}],
        "gate_decision": {"per_choice": [], "handoff_publishable": False,
                          "knowledge_gate": "applied"},
        "artifacts": {"draft": None, "release": None, "semantic_blind_spots": []},
        "telemetry": {"tokens": 1},
    }
    payload.update(overrides)
    return build_unified_run_envelope(**payload)


class EnvelopeContractTest(unittest.TestCase):
    def test_top_level_keys_closed_and_complete(self):
        payload = _envelope()
        for key in ENVELOPE_REQUIRED_KEYS:
            self.assertIn(key, payload, key)
        self.assertTrue(payload["envelope_hash"].startswith("sha256:"))
        self.assertEqual(len(payload["envelope_hash"]), len("sha256:") + 64)

    def test_telemetry_outside_hash_domain(self):
        a = _envelope(telemetry={"tokens": 1})
        b = _envelope(telemetry={"tokens": 999})
        self.assertEqual(a["envelope_hash"], b["envelope_hash"])

    def test_hashed_key_change_changes_hash(self):
        a = _envelope()
        b = _envelope(design_grounding_report_hash="sha256:" + "z" * 64)
        self.assertNotEqual(a["envelope_hash"], b["envelope_hash"])

    def test_envelope_hash_excludes_itself(self):
        payload = _envelope()
        body = {k: v for k, v in payload.items() if k != "envelope_hash"}
        self.assertEqual(envelope_hash(body), payload["envelope_hash"])

    def test_invalid_mode_and_knowledge_gate_rejected(self):
        with self.assertRaises(StructuredInputError) as ctx:
            _envelope(mode="nope")
        self.assertEqual(ctx.exception.code, "envelope_invalid_mode")
        with self.assertRaises(StructuredInputError) as ctx:
            _envelope(gate_decision={"handoff_publishable": False, "knowledge_gate": "maybe"})
        self.assertEqual(ctx.exception.code, "envelope_invalid_knowledge_gate")

    def test_knowledge_gate_identifier_baseline_is_not_applicable(self):
        self.assertEqual(knowledge_gate_identifier("baseline", {}), "not_applicable")
        self.assertEqual(knowledge_gate_identifier("kb_constrained",
                                                  {"handoff_publishable": True}), "applied")
        self.assertEqual(knowledge_gate_identifier("kb_constrained",
                                                  {"handoff_publishable": False}), "blocked")

    def test_assess_result_entry_carries_result_hash_without_self_reference(self):
        assessed = {"availability": "compiled", "grade": "closed", "gaps": [],
                    "citations": ["c1"], "world_citations": [],
                    "selected_base_certificate": None, "conflict_witnesses": [],
                    "unresolved_rebuttal_count": 0, "unresolved_world_conflict_count": 0,
                    "trace": {}}
        entry = build_assess_result_entry(proposition_id="p1", target_id="p1",
                                          assessment_result=assessed, result_hash="sha256:h")
        self.assertEqual(entry["result_hash"], "sha256:h")
        self.assertEqual(entry["proposition_id"], "p1")
        self.assertEqual(entry["target_id"], "p1")
        self.assertNotIn("result_hash", assessed)   # AssessResult 内部无自引用


if __name__ == "__main__":
    unittest.main()
