"""历史快照图重建（AC9 / A15 / D24 反例）。"""
import copy
import json
import pathlib
import sys
import tempfile
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN))

import snapshot  # noqa: E402
import gate_predicates as gp  # noqa: E402


def _node(i, t, **kw):
    return {"id": i, "type": t, **kw}


class SnapshotTest(unittest.TestCase):
    def test_reconstruct_full_graph_has_edges(self):
        rows = [{"event": "patch_applied", "payload": {
            "ops": [{"op": "add_node", "node": _node("O-001", "OPTION")},
                    {"op": "add_node", "node": _node("D-001", "DRIVER", kind="constraint")},
                    {"op": "add_edge", "from": "D-001", "to": "O-001", "type": "assesses",
                     "impact": "violated"}]}}]
        state = snapshot.reconstruct_at(rows, seq=1)
        self.assertEqual({e["type"] for e in state["edges"]}, {"assesses"})

    def test_remove_edge_and_set_field(self):
        rows = [{"event": "patch_applied", "payload": {"ops": [
            {"op": "add_node", "node": _node("O-001", "OPTION")},
            {"op": "add_node", "node": _node("D-001", "DRIVER", kind="constraint")},
            {"op": "add_edge", "from": "D-001", "to": "O-001", "type": "assesses", "impact": "violated"}]}},
            {"event": "patch_applied", "payload": {"ops": [
                {"op": "remove_edge", "from": "D-001", "to": "O-001", "type": "assesses"},
                {"op": "set_field", "node": "O-001", "field": "style", "value": "x"}]}}]
        state = snapshot.reconstruct_at(rows, seq=2)
        self.assertEqual(state["edges"], [])
        self.assertEqual(state["nodes"]["O-001"]["style"], "x")

    def test_truncated_last_line_warns(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "events.jsonl"
            p.write_text('{"event":"a","payload":{}}\n{"broken": \n', encoding="utf-8")
            rows, warnings = snapshot.parse_events_truncated(p)
            self.assertEqual(len(rows), 1)
            self.assertTrue(warnings)

    def test_missing_snapshot_hash_fails(self):
        with self.assertRaises(snapshot.SnapshotError) as ei:
            snapshot.graph_for_snapshot([{"event": "patch_applied", "payload": {"ops": []}}], "sha256:nope")
        self.assertEqual(ei.exception.code, "SNAPSHOT_NOT_FOUND")

    def test_duplicate_snapshot_hash_fails(self):
        ev = {"event": "gate_decision", "snapshot_hash": "sha256:s1"}
        with self.assertRaises(snapshot.SnapshotError) as ei:
            snapshot.graph_for_snapshot([ev, ev], "sha256:s1")
        self.assertEqual(ei.exception.code, "SNAPSHOT_AMBIGUOUS")

    def test_graph_hash_mismatch_fails(self):
        rows = [{"event": "patch_applied", "payload": {"ops": [
            {"op": "add_node", "node": _node("O-001", "OPTION")}]}},
            {"event": "gate_decision", "snapshot_hash": "sha256:s1", "graph_hash": "sha256:wrong"}]
        with self.assertRaises(snapshot.SnapshotError) as ei:
            snapshot.graph_for_snapshot(rows, "sha256:s1")
        self.assertEqual(ei.exception.code, "GRAPH_HASH_MISMATCH")

    def test_d24_snapshot_eval_unchanged_after_rejected_in(self):
        rows = [{"event": "patch_applied", "payload": {"ops": [
            {"op": "add_node", "node": _node("O-001", "OPTION")},
            {"op": "add_node", "node": _node("D-001", "DRIVER", kind="constraint")},
            {"op": "add_edge", "from": "D-001", "to": "O-001", "type": "assesses",
             "impact": "violated"}]}},
            {"event": "gate_decision", "snapshot_hash": "sha256:s1"}]
        g_snap = snapshot.graph_for_snapshot(rows, "sha256:s1")
        self.assertEqual(gp.E_unselect(g_snap), {("O-001", "D-001")})
        self.assertEqual(g_snap["edges"], [{"from": "D-001", "to": "O-001", "type": "assesses",
                                            "impact": "violated"}])
        current = copy.deepcopy(g_snap)
        current["edges"].append({"from": "O-001", "to": "A-001", "type": "rejected_in"})
        self.assertEqual(gp.E_unselect(current), set())
        # 快照口径不变（仍非空）
        self.assertEqual(gp.E_unselect(g_snap), {("O-001", "D-001")})


if __name__ == "__main__":
    unittest.main()
