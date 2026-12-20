"""stale 生命周期（P6）。"""
import pathlib
import sys
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN))

import stale  # noqa: E402


def _node(i, t):
    return {"id": i, "type": t}


class StaleTest(unittest.TestCase):
    def test_upstream1_excludes_bidirectional(self):
        g = {"nodes": [_node("D-001", "DRIVER"), _node("T-001", "TENSION")],
             "edges": [{"from": "D-001", "to": "T-001", "type": "tensions"}]}
        self.assertNotIn("T-001", stale.upstream1(g).get("D-001", set()))

    def test_upstream1_single_direction_table(self):
        g = {"nodes": [_node("N-001", "NEED"), _node("R-001", "REQ")],
             "edges": [{"from": "N-001", "to": "R-001", "type": "refines"}]}
        self.assertEqual(stale.upstream1(g), {"R-001": {"N-001"}})

    def test_choice_never_stale(self):
        g = {"nodes": [_node("C-001", "CHOICE")], "edges": []}
        self.assertEqual(stale.stale_nodes(g, []), set())

    def test_stale_detected_after_upstream_touch(self):
        g = {"nodes": [_node("N-001", "NEED"), _node("R-001", "REQ")],
             "edges": [{"from": "N-001", "to": "R-001", "type": "refines"}]}
        evs = [{"event": "patch_applied", "payload": {"ops": [
            {"op": "set_field", "node": "N-001", "field": "statement", "value": "x"}]}}]
        self.assertEqual(stale.stale_nodes(g, evs), {"R-001"})

    def test_noop_recompute_emits_stale_cleared(self):
        g = {"nodes": [_node("N-001", "NEED"), _node("R-001", "REQ")],
             "edges": [{"from": "N-001", "to": "R-001", "type": "refines"}]}
        evs = [{"event": "patch_applied", "payload": {"ops": [
            {"op": "set_field", "node": "N-001", "field": "statement", "value": "x"}]}}]
        emitted = stale.recompute_events(g, evs, writes=[])
        self.assertIn({"event": "stale_cleared", "node": "R-001"}, emitted)

    def test_status_set_counts_as_touch(self):
        g = {"nodes": [_node("N-001", "NEED"), _node("R-001", "REQ")],
             "edges": [{"from": "N-001", "to": "R-001", "type": "refines"}]}
        evs = [{"event": "status_set", "node": "N-001", "value": "x"}]
        self.assertEqual(stale.last_write(evs).get("N-001"), 1)
        self.assertEqual(stale.stale_nodes(g, evs), {"R-001"})


if __name__ == "__main__":
    unittest.main()
