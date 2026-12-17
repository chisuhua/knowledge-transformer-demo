import pathlib
import sys
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN))

from prompt_projection import (
    filter_visible_failures,
    normalize_failure_items,
    project_prompt_context,
)


class K2ProjectionTests(unittest.TestCase):
    def _graph(self):
        return {
            "nodes": [
                {"id": "REQ-001", "type": "REQ", "text": "must do X"},
                {"id": "OPTION-9", "type": "OPTION", "text": "CANARY_OPTION", "recommendation": "CANARY_REC"},
                {"id": "CHOICE-1", "type": "CHOICE", "chosen": "OPTION-1", "status": "decided",
                 "recommendation": "CANARY_REC", "options": ["OPTION-1", "OPTION-9"]},
                {"id": "DRIVER-1", "type": "DRIVER", "text": "fast"},
            ]
        }

    def test_project_k2_deterministic_bytes(self):
        g = self._graph()
        a = project_prompt_context("architect", g, ["REQ", "DRIVER", "CHOICE"])
        b = project_prompt_context("architect", g, ["REQ", "DRIVER", "CHOICE"])
        self.assertEqual(a, b)
        self.assertTrue(a.startswith("["))

    def test_architect_projection_excludes_option_recommendation_canary(self):
        out = project_prompt_context("architect", self._graph(), ["REQ", "DRIVER", "NEED", "ASSUME", "SH", "CHOICE"])
        self.assertNotIn("CANARY_OPTION", out)
        self.assertNotIn("CANARY_REC", out)
        self.assertNotIn("OPTION-9", out)
        self.assertIn("CHOICE-1", out)
        self.assertIn('"chosen"', out)
        self.assertNotIn('"recommendation"', out)
        self.assertNotIn('"options"', out)

    def test_auditor_projection_empty(self):
        out = project_prompt_context("auditor", self._graph(), [])
        self.assertEqual(out, "[]")

    def test_k2_collision_rejected(self):
        g = {"nodes": [{"id": "REQ-1", "type": "REQ", "text": "<<<CONTEXT_DATA>>>"}]}
        with self.assertRaises(ValueError):
            project_prompt_context("specifier", g, ["REQ"])


class K3VisibilityTests(unittest.TestCase):
    def test_filter_hides_canary(self):
        items = [
            {"code": "E1", "target": "OPTION-9", "field": "text", "reason": "bad CANARY_REC"},
            {"code": "E2", "target": "REQ-001", "field": "text", "reason": "ok"},
        ]
        out = filter_visible_failures(items, visible_ids={"REQ-001"}, visible_types={"REQ", "SH", "DRIVER", "NEED", "ASSUME", "CHOICE"},
                                      forbidden_markers=["CANARY_REC", "OPTION-9"])
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["target"], "REQ-001")
        self.assertNotIn("CANARY_REC", str(out))

    def test_filter_empty_after_filter(self):
        items = [{"code": "E1", "target": "OPTION-9", "field": "text", "reason": "x"}]
        out = filter_visible_failures(items, visible_ids={"REQ-001"}, visible_types={"REQ"})
        self.assertEqual(out, tuple())

    def test_normalize_schema_validation(self):
        with self.assertRaises(ValueError):
            normalize_failure_items([{"code": "E1"}])
        with self.assertRaises(ValueError):
            normalize_failure_items([{"code": "E1", "target": "T", "field": "f", "reason": 1}])


if __name__ == "__main__":
    unittest.main()
