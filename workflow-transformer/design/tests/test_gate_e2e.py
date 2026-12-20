"""端到端轨迹：A19（P10 受影响集合）/ A20（stale 生命周期）。"""
import pathlib
import sys
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN))

import gate_predicates as gp  # noqa: E402
import stale  # noqa: E402


def _c(cid, chosen, status="user_chosen", snap="sha256:s1"):
    return {"id": cid, "type": "CHOICE", "status": status, "chosen": chosen,
            "info_snapshot_hash": snap,
            "options": [{"option_id": chosen, "label": "L", "difference": "D",
                         "consequence": "C",
                         "impact": [{"req_id": "R-001", "effect": "undermine"}]}]}


class E2ETest(unittest.TestCase):
    def test_reopen_invalidates_only_affected_choices(self):
        g = {"nodes": [_c("C-001", "a"), _c("C-002", "a"), {"id": "R-001", "type": "REQ", "strength": "hard"}],
             "edges": []}
        ev = {"event": "gate_decision", "gate": "G2", "snapshot_hash": "sha256:s1",
              "covers": ["C-001", "C-002"],
              "disclosed": [
                  {"choice": "C-001", "chosen_option_id": "a", "req": "R-001",
                   "effect": "undermine", "req_strength": "hard", "verdict": "hard_disclose",
                   "ext_supported": False, "label": "L", "difference": "D", "consequence": "C"},
                  {"choice": "C-002", "chosen_option_id": "a", "req": "R-001",
                   "effect": "undermine", "req_strength": "hard", "verdict": "hard_disclose",
                   "ext_supported": False, "label": "L", "difference": "D", "consequence": "C"}],
              "kernel_writes": [{"node": "C-001", "field": "chosen", "value": "a"},
                                {"node": "C-002", "field": "chosen", "value": "a"}]}
        # C-002 改选 ⇒ 仅 C-002 失效
        g_current = {"nodes": [_c("C-001", "a"), _c("C-002", "b"), {"id": "R-001", "type": "REQ", "strength": "hard"}],
                     "edges": []}
        self.assertEqual(gp.invalidated_choices([ev], g, g_current), {"C-002"})

    def test_g1_soft_to_hard_requires_reconfirm(self):
        ev = {"event": "gate_decision", "gate": "G1", "snapshot_hash": "sha256:s1",
              "covers": ["C-001"],
              "disclosed": [{"choice": "C-001", "chosen_option_id": "a", "req": "R-001",
                             "effect": "undermine", "req_strength": "soft", "verdict": "soft_disclose",
                             "ext_supported": False, "label": "L", "difference": "D", "consequence": "C"}],
              "kernel_writes": [{"node": "C-001", "field": "chosen", "value": "a"}]}
        g = {"nodes": [_c("C-001", "a"), {"id": "R-001", "type": "REQ", "strength": "hard"}], "edges": []}
        self.assertEqual(gp.invalidated_choices([ev], g, g), {"C-001"})

    def test_stale_lifecycle_reopen_then_clear(self):
        g = {"nodes": [{"id": "N-001", "type": "NEED"}, {"id": "R-001", "type": "REQ"},
                       {"id": "O-001", "type": "OPTION"}],
             "edges": [{"from": "N-001", "to": "R-001", "type": "refines"}]}
        evs = [{"event": "patch_applied", "payload": {"ops": [
            {"op": "set_field", "node": "N-001", "field": "statement", "value": "x"}]}}]
        self.assertEqual(stale.stale_nodes(g, evs), {"R-001"})
        cleared = stale.recompute_events(g, evs, writes=[])
        self.assertIn({"event": "stale_cleared", "node": "R-001"}, cleared)


if __name__ == "__main__":
    unittest.main()
