"""validate_stage 签名 / CLI / 向后兼容（AC13）。"""
import pathlib
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import validate  # noqa: E402


ROOT = pathlib.Path(__file__).resolve().parents[3]
G2_FIXTURE = ROOT / "workflow-transformer" / "design" / "sample" / "graph.json"


def _g1_graph_path():
    import json
    g = {
        "raw_requirement": "分钟",
        "nodes": [
            {"id": "V-001", "type": "VOICE", "text": "分钟", "span": [0, 2], "attributed_to": "SH-001"},
            {"id": "SH-001", "type": "SH", "role": "user"},
            {"id": "N-001", "type": "NEED", "statement": "s", "inference_basis": "b",
             "falsifier": "f", "confidence": "high", "origin": "stated", "subject": "SH-001"},
            {"id": "R-001", "type": "REQ", "statement": "s", "kind": "functional",
             "acceptance": ["a"], "strength": "soft"},
            {"id": "D-001", "type": "DRIVER", "kind": "quality"},
            {"id": "O-001", "type": "OPTION", "decomposition": ["a"], "mechanisms": ["m"],
             "data_ownership": ["d"]},
            {"id": "C-001", "type": "CHOICE", "deadline_stage": "GATE1", "status": "user_chosen",
             "chosen": "a", "options": [{"option_id": "a"}, {"option_id": "b"}]},
        ],
        "edges": [
            {"from": "V-001", "to": "N-001", "type": "expresses"},
            {"from": "N-001", "to": "R-001", "type": "refines"},
            {"from": "R-001", "to": "D-001", "type": "derives"},
        ],
    }
    tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
    import json as _json
    _json.dump(g, tmp)
    tmp.close()
    return tmp.name


class ValidateStageTest(unittest.TestCase):
    def test_g1_stage_works(self):
        rep = validate.validate_stage("G1", _g1_graph_path())
        self.assertEqual(rep.count("FAIL"), 0)
        self.assertTrue(hasattr(rep, "activation_subset"))

    def test_g2_backward_compatible(self):
        rep = validate.validate_stage("G2", str(G2_FIXTURE))
        self.assertIsInstance(rep.items, list)

    def test_unknown_stage_raises(self):
        with self.assertRaises(ValueError):
            validate.validate_stage("S1", str(G2_FIXTURE))

    def test_cli_events_flag(self):
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False, encoding="utf-8") as f:
            f.write("")
            ev = f.name
        rc = validate.main([str(G2_FIXTURE), "--stage", "G2", "--events", ev])
        self.assertIn(rc, (0, 1))

    def test_s7_runs_full_invariants_and_skips_on_missing_events(self):
        rep = validate.validate_stage("S7", str(G2_FIXTURE))
        secs = {sec for _lvl, sec, _msg in rep.items}
        # S7 不得误套 G2_CLOSED / G2_PARTIAL：I2/I7/I8 必须先进入报告
        self.assertIn("I2 依据性", secs)
        self.assertTrue(any(i["invariant"] == "I13" and i["result"] == "skipped"
                            for i in rep.activation_subset))
        self.assertFalse(rep.release_gate["releasable"])
        self.assertGreater(rep.count("FAIL"), 0)

    def test_s7_cli_without_events_exits_nonzero(self):
        rc = validate.main([str(G2_FIXTURE), "--stage", "S7"])
        self.assertEqual(1, rc)

    def test_s7_events_corrupt_reports_structured_failure(self):
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False, encoding="utf-8") as f:
            f.write('{"event":"patch_applied"}\nnot-json\n{"event":"x"}\n')
            p = f.name
        rep = validate.validate_stage("S7", str(G2_FIXTURE), events=p)
        codes = {rep.details.get(i, {}).get("code") for i in range(len(rep.items))}
        self.assertIn("EVENTS_CORRUPT", codes)
        self.assertFalse(rep.release_gate["releasable"])

    def test_s7_missing_events_file_reports_structured_failure(self):
        rep = validate.validate_stage("S7", str(G2_FIXTURE), events="/no/such/events.jsonl")
        self.assertFalse(rep.release_gate["releasable"])
        self.assertEqual("EVENTS_FILE_MISSING", rep.release_gate["blockers"][0]["code"])

    def test_s7_truncation_warning_surfaces_in_report(self):
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False, encoding="utf-8") as f:
            f.write('{"event":"patch_applied","payload":{"ops":[]}}\n{"event":"half')
            p = f.name
        rep = validate.validate_stage("S7", str(G2_FIXTURE), events=p)
        self.assertTrue(any(lvl == "WARN" and sec == "S7" for lvl, sec, _ in rep.items))


if __name__ == "__main__":
    unittest.main()
