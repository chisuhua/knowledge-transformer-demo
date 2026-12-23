"""端到端轨迹：A19（P10 受影响集合）/ A20（stale 生命周期）/ §1 B2-重指 + snapshot_reanchored。"""
import copy
import importlib.util
import pathlib
import sys
import tempfile
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(DESIGN))

import gate_predicates as gp  # noqa: E402
import snapshot  # noqa: E402
import stale  # noqa: E402


def _load_kernel():
    kernel_dir = REPO / "compiler" / "kernel"
    if "kernel" not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            "kernel", kernel_dir / "__init__.py", submodule_search_locations=[str(kernel_dir)])
        module = importlib.util.module_from_spec(spec)
        sys.modules["kernel"] = module
        spec.loader.exec_module(module)
    return sys.modules["kernel"]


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


def _reanchor_nodes():
    c1 = {"id": "C-001", "type": "CHOICE", "status": "user_chosen", "chosen": "a",
          "info_snapshot_hash": "sha256:s1",
          "options": [{"option_id": "a", "label": "L1", "difference": "D1",
                       "consequence": "C1",
                       "impact": [{"req_id": "R-001", "effect": "undermine"}]},
                      {"option_id": "b", "label": "L1b", "difference": "D1b",
                       "consequence": "C1b"}]}
    c2 = {"id": "C-002", "type": "CHOICE", "status": "user_chosen", "chosen": "a",
          "info_snapshot_hash": "sha256:s1",
          "options": [{"option_id": "a", "label": "L2", "difference": "D2",
                       "consequence": "C2",
                       "impact": [{"req_id": "R-001", "effect": "undermine"}]},
                      {"option_id": "b", "label": "L2b", "difference": "D2b",
                       "consequence": "C2b"}]}
    r1 = {"id": "R-001", "type": "REQ", "strength": "hard"}
    return [c1, c2, r1]


def _reanchor_rows():
    nodes = _reanchor_nodes()
    ops = [{"op": "add_node", "node": copy.deepcopy(n)} for n in nodes]
    rows = [{"event": "patch_applied", "payload": {"ops": ops}}]
    state1 = snapshot.reconstruct_at(rows, seq=1)
    g1 = {"nodes": list(state1["nodes"].values()), "edges": state1["edges"]}
    ev1 = {"event": "gate_decision", "gate": "G2", "rev": 1,
           "snapshot_hash": "sha256:s1", "graph_hash": snapshot.graph_hash(g1),
           "covers": ["C-001", "C-002"],
           "disclosed": [
               {"choice": "C-001", "chosen_option_id": "a", "req": "R-001",
                "effect": "undermine", "req_strength": "hard",
                "ext_supported": False, "verdict": "hard_disclose",
                "label": "L1", "difference": "D1", "consequence": "C1"},
               {"choice": "C-002", "chosen_option_id": "a", "req": "R-001",
                "effect": "undermine", "req_strength": "hard",
                "ext_supported": False, "verdict": "hard_disclose",
                "label": "L2", "difference": "D2", "consequence": "C2"}],
           "unselectable": [], "expected_hash": gp.expected_hash(g1),
           "confirmed_conflicts": [],
           "kernel_writes": [{"node": "C-001", "field": "chosen", "value": "a"},
                             {"node": "C-002", "field": "chosen", "value": "a"}]}
    rows.append(ev1)
    patch2 = [{"op": "set_field", "node": "C-002", "field": "chosen", "value": "b"}]
    rows.append({"event": "patch_applied", "payload": {"ops": patch2}})
    return rows


class SnapshotReanchorWiringTest(unittest.TestCase):
    """ADR-008 §1 B2-重指 / §5 失效锚：snapshot_change_plan / record_snapshot_change 生产入口。"""

    def test_graph_hash_only_change_reanchors_without_reconfirm(self):
        nodes = _reanchor_nodes()
        rows = _reanchor_rows()
        # 图变（改 R-001 的 statement）但 E_disclose / E_unselect 不变 ⇒ 只重锚
        g_new = {"nodes": copy.deepcopy(nodes), "edges": []}
        g_new["nodes"][2]["statement"] = "changed"
        plan = gp.snapshot_change_plan(rows, g_new, gate="G2",
                                       new_snapshot_hash="sha256:s2",
                                       new_graph_hash=snapshot.graph_hash(g_new))
        self.assertEqual("reanchor", plan["action"])
        ev = plan["event"]
        self.assertEqual("snapshot_reanchored", ev["event"])
        self.assertEqual("G2", ev["gate"])
        self.assertEqual(1, ev["rev"])
        self.assertEqual("sha256:s1", ev["snapshot_hash"])
        self.assertEqual("graph_hash_changed", ev["reason"])
        self.assertNotIn("repoint_writes", plan)

    def test_unchanged_graph_is_noop(self):
        nodes = _reanchor_nodes()
        rows = _reanchor_rows()
        g = {"nodes": copy.deepcopy(nodes), "edges": []}
        plan = gp.snapshot_change_plan(rows, g, gate="G2",
                                       new_snapshot_hash="sha256:s2",
                                       new_graph_hash=snapshot.graph_hash(g))
        self.assertEqual("noop", plan["action"])

    def test_rev_increment_repoints_only_invalidated_choices(self):
        rows = _reanchor_rows()
        state = snapshot.reconstruct_at(rows)
        g2 = {"nodes": list(state["nodes"].values()), "edges": state["edges"]}
        plan = gp.snapshot_change_plan(
            rows, g2, gate="G2", new_snapshot_hash="sha256:s2",
            new_graph_hash=snapshot.graph_hash(g2),
            kernel_writes=[{"node": "C-002", "field": "chosen", "value": "b"}])
        self.assertEqual("rev_increment", plan["action"])
        self.assertEqual(2, plan["rev"])
        self.assertEqual(["C-002"], plan["covers"])
        self.assertEqual([{"node": "C-002", "field": "info_snapshot_hash",
                           "value": "sha256:s2"}], plan["repoint_writes"])

    def test_kernel_writes_chosen_status_join_covers(self):
        rows = _reanchor_rows()
        state = snapshot.reconstruct_at(rows)
        g2 = {"nodes": list(state["nodes"].values()), "edges": state["edges"]}
        plan = gp.snapshot_change_plan(
            rows, g2, gate="G2", new_snapshot_hash="sha256:s2",
            new_graph_hash=snapshot.graph_hash(g2),
            kernel_writes=[{"node": "C-001", "field": "status", "value": "user_chosen"}])
        self.assertEqual(["C-001", "C-002"], plan["covers"])
        self.assertEqual(["C-001", "C-002"],
                         [w["node"] for w in plan["repoint_writes"]])

    def test_rev_increment_repoint_makes_i14_pass_end_to_end(self):
        rows = _reanchor_rows()
        state = snapshot.reconstruct_at(rows)
        g2 = {"nodes": list(state["nodes"].values()), "edges": state["edges"]}
        plan = gp.snapshot_change_plan(
            rows, g2, gate="G2", new_snapshot_hash="sha256:s2",
            new_graph_hash=snapshot.graph_hash(g2),
            kernel_writes=[{"node": "C-002", "field": "chosen", "value": "b"}])
        ev2 = {"event": "gate_decision", "gate": "G2", "rev": plan["rev"],
               "snapshot_hash": "sha256:s2", "graph_hash": "",
               "covers": plan["covers"], "disclosed": [], "unselectable": [],
               "expected_hash": "", "confirmed_conflicts": [],
               "kernel_writes": [
                   {"node": "C-002", "field": "chosen", "value": "b"},
                   {"node": "C-002", "field": "status", "value": "user_chosen"},
               ] + plan["repoint_writes"]}
        rows2 = rows + [ev2]
        state2 = snapshot.reconstruct_at(rows2)
        g_after = {"nodes": list(state2["nodes"].values()), "edges": state2["edges"]}
        ev2["graph_hash"] = snapshot.graph_hash(g_after)
        ev2["expected_hash"] = gp.expected_hash(g_after)
        self.assertEqual(plan["expected_hash"], ev2["expected_hash"])
        # C-001 保留旧指针 s1（未受影响），C-002 已重指到 s2
        by_id = {n["id"]: n for n in g_after["nodes"]}
        self.assertEqual("sha256:s1", by_id["C-001"]["info_snapshot_hash"])
        self.assertEqual("sha256:s2", by_id["C-002"]["info_snapshot_hash"])
        r = gp.evaluate_i14(g_after, rows2)
        self.assertTrue(r.ok, [i.to_dict() for i in r.items if i.result == "fail"])

    def test_record_snapshot_change_appends_reanchored_to_kernel_ledger(self):
        kernel = _load_kernel()
        from kernel.ledger import Ledger
        nodes = _reanchor_nodes()
        rows = _reanchor_rows()
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(pathlib.Path(tmp) / "events.jsonl", "run-1")
            for row in rows:
                if isinstance(row.get("payload"), dict):
                    ledger.append(row["event"], payload=row["payload"])
                else:
                    body = {k: v for k, v in row.items() if k != "event"}
                    ledger.append(row["event"], payload=body)
            g_new = {"nodes": copy.deepcopy(nodes), "edges": []}
            g_new["nodes"][2]["statement"] = "changed"
            plan = gp.record_snapshot_change(
                ledger, g_new, gate="G2", new_snapshot_hash="sha256:s2",
                new_graph_hash=snapshot.graph_hash(g_new))
            self.assertEqual("reanchor", plan["action"])
            events = ledger.events()
            reanchored = [e for e in events if e.get("event") == "snapshot_reanchored"]
            self.assertEqual(1, len(reanchored))
            self.assertEqual("G2", reanchored[0]["payload"]["gate"])
            self.assertEqual("graph_hash_changed", reanchored[0]["payload"]["reason"])

    def test_kernel_payload_wrapped_events_are_read_by_i14(self):
        rows = _reanchor_rows()
        wrapped = []
        for row in rows:
            if isinstance(row.get("payload"), dict):
                wrapped.append({"event": row["event"], "payload": row["payload"]})
            else:
                body = {k: v for k, v in row.items() if k != "event"}
                wrapped.append({"event": row["event"], "payload": body})
        state = snapshot.reconstruct_at(wrapped)
        g = {"nodes": list(state["nodes"].values()), "edges": state["edges"]}
        # 核侧 payload 包装（事件名在行级）下 I14 仍能解析历史事件（不因包装而 skipped/NO_EVENT）
        r = gp.evaluate_i14(g, wrapped)
        self.assertTrue(r.ok, [i.to_dict() for i in r.items if i.result == "fail"])
        # 修复：用 plan 重指后（C-002 新事件）通过
        plan = gp.snapshot_change_plan(
            wrapped, g, gate="G2", new_snapshot_hash="sha256:s2",
            new_graph_hash=snapshot.graph_hash(g),
            kernel_writes=[{"node": "C-002", "field": "chosen", "value": "b"}])
        ev2 = {"event": "gate_decision", "payload": {
            "gate": "G2", "rev": plan["rev"], "snapshot_hash": "sha256:s2",
            "graph_hash": "", "covers": plan["covers"], "disclosed": [],
            "unselectable": [], "expected_hash": "", "confirmed_conflicts": [],
            "kernel_writes": [{"node": "C-002", "field": "chosen", "value": "b"},
                              {"node": "C-002", "field": "status", "value": "user_chosen"},
                              ] + plan["repoint_writes"]}}
        rows2 = wrapped + [ev2]
        state2 = snapshot.reconstruct_at(rows2)
        g_after = {"nodes": list(state2["nodes"].values()), "edges": state2["edges"]}
        ev2["payload"]["graph_hash"] = snapshot.graph_hash(g_after)
        ev2["payload"]["expected_hash"] = gp.expected_hash(g_after)
        self.assertTrue(gp.evaluate_i14(g_after, rows2).ok)


if __name__ == "__main__":
    unittest.main()
