"""S7 激活子集：S7 行真实评估（不复制不变量实现，不再 not_wired）。"""
import pathlib
import sys
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN))

import gate_predicates as gp  # noqa: E402


class _FakeReport:
    def __init__(self, items):
        self.items = items


def _s7_graph():
    return {"nodes": [], "edges": []}


class S7ActivationTest(unittest.TestCase):
    def test_s7_requires_report(self):
        with self.assertRaises(ValueError):
            gp.activation_subset("S7", _s7_graph(), None)

    def test_s7_report_fail_becomes_activation_fail(self):
        rep = _FakeReport([("FAIL", "I2 依据性", "x")])
        rows = gp.activation_subset("S7", _s7_graph(), None, report=rep)
        i2 = [r for r in rows if r.invariant == "I2"][0]
        self.assertEqual("fail", i2.result)
        self.assertEqual("S7", i2.stage)

    def test_s7_report_pass_becomes_activation_pass(self):
        rep = _FakeReport([("OK", "I2 依据性", "ok")])
        rows = gp.activation_subset("S7", _s7_graph(), None, report=rep)
        i2 = [r for r in rows if r.invariant == "I2"][0]
        self.assertEqual("pass", i2.result)

    def test_s7_structural_fail_blocks(self):
        rep = _FakeReport([("FAIL", "Schema", "bad")])
        rows = gp.activation_subset("S7", _s7_graph(), None, report=rep)
        self.assertEqual(1, len(rows))
        self.assertEqual("fail", rows[0].result)
        self.assertEqual("S7_STRUCTURAL_FAIL", rows[0].code)

    def test_s7_rows_not_wired_removed(self):
        rep = _FakeReport([])
        rows = gp.activation_subset("S7", _s7_graph(), None, report=rep)
        self.assertFalse(any(r.result == "not_wired" for r in rows))
        self.assertTrue(all(r.stage == "S7" for r in rows))

    def test_s7_skipped_without_events(self):
        rep = _FakeReport([])
        rows = gp.activation_subset("S7", _s7_graph(), None, report=rep)
        by = {r.invariant: r for r in rows}
        self.assertEqual("skipped", by["I13"].result)
        self.assertEqual("no_events_ledger", by["I13"].reason)
        self.assertEqual("skipped", by["I14"].result)
        self.assertEqual("no_events_ledger", by["I14"].reason)
        # I12 无架构题 ⇒ skipped(NO_ARCH_CHOICE)，保留在 S7 激活
        self.assertEqual("skipped", by["I12"].result)
        self.assertEqual("NO_ARCH_CHOICE", by["I12"].reason)

    def test_g1_activation_s7_rows_are_real_not_not_wired(self):
        g = {"nodes": [{"id": "V-001", "type": "VOICE"}], "edges": []}
        rows = gp.activation_subset("G1", g, None)
        s7 = [r for r in rows if r.invariant in ("I13", "I14") and r.stage == "S7"]
        self.assertTrue(s7)
        self.assertTrue(all(r.result == "skipped" for r in s7))
        self.assertTrue(all(r.reason == "no_events_ledger" for r in s7))

    def test_g2_activation_s7_rows_are_real(self):
        g = {"nodes": [{"id": "V-001", "type": "VOICE"}], "edges": []}
        rows = gp.activation_subset("G2", g, None)
        s7 = [r for r in rows if r.invariant in ("I13", "I14") and r.stage == "S7"]
        self.assertEqual({"I13", "I14"}, {r.invariant for r in s7})
        self.assertTrue(all(r.result == "skipped" for r in s7))


if __name__ == "__main__":
    unittest.main()
