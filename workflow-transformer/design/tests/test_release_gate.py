"""S7 发布门端到端 + 单消费方 + skipped 阻断 + 变异自检。"""
import ast
import copy
import json
import pathlib
import sys
import tempfile
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import _s7_fixtures as fx  # noqa: E402
import gate_predicates as gp  # noqa: E402
import release_gate as rg  # noqa: E402
import validate  # noqa: E402


class ReleaseGateTest(unittest.TestCase):
    def test_release_readiness_single_consumer(self):
        callers = []
        for p in sorted(DESIGN.glob("*.py")):
            if p.name == "gate_predicates.py":
                continue
            tree = ast.parse(p.read_text(encoding="utf-8"))
            for n in ast.walk(tree):
                if isinstance(n, ast.Call):
                    if isinstance(n.func, ast.Attribute) and n.func.attr == "release_readiness":
                        callers.append(p.name)
                    if isinstance(n.func, ast.Name) and n.func.id == "release_readiness":
                        callers.append(p.name)
        self.assertEqual(["release_gate.py"], sorted(set(callers)))

    def test_s7_positive_full_graph_and_ledger_is_releasable(self):
        g = fx.load_graph(fx.SAMPLE)
        rows = fx.full_s7_ledger(g)
        rep = validate.validate_stage("S7", str(fx.SAMPLE), events=rows)
        self.assertTrue(rep.release_gate["releasable"], rep.release_gate["blockers"])
        self.assertEqual("design-s7-release-gate", rep.release_gate["consumer"])
        self.assertFalse(any(r["result"] in ("fail", "skipped", "not_wired")
                             for r in rep.activation_subset))

    def test_empty_graph_not_all_pass_and_releasable_false(self):
        g = {"version": "1", "project": "p", "nodes": [], "edges": []}
        with tempfile.TemporaryDirectory() as d:
            p = fx.write_graph(g, d)
            rep = validate.validate_stage("S7", p, events=None)
        self.assertFalse(rep.release_gate["releasable"])
        by = {r["invariant"]: r for r in rep.activation_subset}
        self.assertEqual("skipped", by["I12"]["result"])
        self.assertEqual("NO_ARCH_CHOICE", by["I12"]["reason"])

    def test_missing_events_skips_and_blocks(self):
        rep = validate.validate_stage("S7", str(fx.SAMPLE), events=None)
        self.assertFalse(rep.release_gate["releasable"])
        by = {r["invariant"]: r for r in rep.activation_subset}
        self.assertEqual("skipped", by["I13"]["result"])
        self.assertEqual("no_events_ledger", by["I13"]["reason"])
        self.assertEqual("skipped", by["I14"]["result"])

    def test_i2_failure_propagates_to_activation_and_gate(self):
        g = fx.load_graph(fx.SAMPLE)
        g["edges"] = [e for e in g["edges"] if e.get("type") != "selected_as"]
        rows = fx.full_s7_ledger(g)
        with tempfile.TemporaryDirectory() as d:
            p = fx.write_graph(g, d)
            rep = validate.validate_stage("S7", p, events=rows)
        by = {r["invariant"]: r for r in rep.activation_subset}
        self.assertEqual("fail", by["I2"]["result"])
        self.assertFalse(rep.release_gate["releasable"])
        self.assertTrue(any(b["invariant"] == "I2" for b in rep.release_gate["blockers"]))

    def test_i7_failure_propagates_and_mutation_self_check(self):
        g = fx.load_graph(fx.CASE)
        g["edges"] = [e for e in g["edges"] if e.get("type") != "relaxes"]
        rows = fx.full_s7_ledger(g)
        with tempfile.TemporaryDirectory() as d:
            p = fx.write_graph(g, d)
            rep = validate.validate_stage("S7", p, events=rows)
        by = {r["invariant"]: r for r in rep.activation_subset}
        self.assertEqual("fail", by["I7"]["result"])
        self.assertFalse(rep.release_gate["releasable"])
        # 变异自检：若把 I7 行强制改 pass，release_readiness 会变真 ⇒ 证明闸门非空转
        patched = []
        for r in rep.activation_subset:
            r2 = dict(r)
            if r2["invariant"] == "I7":
                r2["result"] = "pass"
            patched.append(r2)
        self.assertTrue(gp.release_readiness(patched)["releasable"])
        self.assertFalse(gp.release_readiness(rep.activation_subset)["releasable"])

    def test_i8_relaxes_on_ext_supported_req_fails(self):
        g = fx.load_graph(fx.DESIGN / "case2" / "graph.json")
        # 找一个 EXT 支撑的 REQ：EXT --obligates--> DRIVER <--derives-- REQ
        ext_drv = next(e["to"] for e in g["edges"] if e.get("type") == "obligates")
        req = next(n["id"] for n in g["nodes"] if n.get("type") == "REQ")
        adr = next(n["id"] for n in g["nodes"] if n.get("type") == "ADR")
        g["edges"].append({"from": req, "to": ext_drv, "type": "derives"})
        g["edges"].append({"from": adr, "to": req, "type": "relaxes", "note": "n"})
        rows = fx.full_s7_ledger(g)
        with tempfile.TemporaryDirectory() as d:
            p = fx.write_graph(g, d)
            rep = validate.validate_stage("S7", p, events=rows)
        by = {r["invariant"]: r for r in rep.activation_subset}
        self.assertEqual("fail", by["I8"]["result"])
        self.assertFalse(rep.release_gate["releasable"])

    def test_i13_missing_confirmation_fails(self):
        g = fx.load_graph(fx.CASE)
        rows = fx.full_s7_ledger(g)  # confirmed_conflicts 为空
        with tempfile.TemporaryDirectory() as d:
            p = fx.write_graph(g, d)
            rep = validate.validate_stage("S7", p, events=rows)
        by = {r["invariant"]: r for r in rep.activation_subset}
        self.assertEqual("fail", by["I13"]["result"])
        self.assertFalse(rep.release_gate["releasable"])

    def _validate_mut(self, g, rows):
        with tempfile.TemporaryDirectory() as d:
            p = fx.write_graph(g, d)
            return validate.validate_stage("S7", p, events=rows)

    def test_i2_missing_rejected_in_fails(self):
        g = fx.load_graph(fx.SAMPLE)
        g["edges"] = [e for e in g["edges"] if e.get("type") != "rejected_in"]
        rep = self._validate_mut(g, fx.full_s7_ledger(g))
        by = {r["invariant"]: r for r in rep.activation_subset}
        self.assertEqual("fail", by["I2"]["result"])
        self.assertFalse(rep.release_gate["releasable"])

    def test_i2_unowned_option_fails(self):
        g = fx.load_graph(fx.SAMPLE)
        opt = next(n for n in g["nodes"] if n.get("type") == "OPTION")
        orphan = copy.deepcopy(opt)
        orphan["id"] = "O-777"
        g["nodes"].append(orphan)
        rep = self._validate_mut(g, fx.full_s7_ledger(g))
        by = {r["invariant"]: r for r in rep.activation_subset}
        self.assertEqual("fail", by["I2"]["result"])

    def test_i13_basis_rejected_blocks(self):
        g = fx.load_graph(fx.CASE)
        rows = fx.full_s7_ledger(g)
        for r in rows:
            if r.get("event") == "gate_decision":
                r["confirmed_conflicts"] = [{
                    "choice": "C-002", "chosen_option_id": "b", "req": "R-002",
                    "effect": "undermine", "basis": "silent_default",
                    "ext_supported": False}]
        rep = self._validate_mut(g, rows)
        by = {r["invariant"]: r for r in rep.activation_subset}
        self.assertEqual("fail", by["I13"]["result"])
        self.assertEqual("I13_BASIS_REJECTED", by["I13"]["code"])

    def test_i13_ext_mismatch_blocks(self):
        g = fx.load_graph(fx.CASE)
        rows = fx.full_s7_ledger(g)
        for r in rows:
            if r.get("event") == "gate_decision":
                r["confirmed_conflicts"] = [{
                    "choice": "C-002", "chosen_option_id": "b", "req": "R-002",
                    "effect": "undermine", "basis": "user_chosen",
                    "ext_supported": True}]
        rep = self._validate_mut(g, rows)
        by = {r["invariant"]: r for r in rep.activation_subset}
        self.assertEqual("fail", by["I13"]["result"])
        self.assertEqual("I13_EXT_MISMATCH", by["I13"]["code"])

    def test_i14_covers_mismatch_and_expected_hash_mismatch(self):
        g = fx.load_graph(fx.SAMPLE)
        rows = fx.full_s7_ledger(g)
        for r in rows:
            if r.get("event") == "gate_decision":
                r["covers"] = ["C-999"]
        rep = self._validate_mut(g, rows)
        self.assertEqual("fail", {r["invariant"]: r for r in rep.activation_subset}["I14"]["result"])
        rows2 = fx.full_s7_ledger(g)
        for r in rows2:
            if r.get("event") == "gate_decision":
                r["expected_hash"] = "sha256:deadbeef"
        rep2 = self._validate_mut(g, rows2)
        self.assertEqual("fail", {r["invariant"]: r for r in rep2.activation_subset}["I14"]["result"])

    def test_no_gate_decision_event_fails_i14(self):
        g = fx.load_graph(fx.SAMPLE)
        rows = [fx.full_s7_ledger(g)[0]]  # 只有 patch_applied，无 gate_decision
        rep = self._validate_mut(g, rows)
        by = {r["invariant"]: r for r in rep.activation_subset}
        self.assertEqual("fail", by["I14"]["result"])
        self.assertFalse(rep.release_gate["releasable"])

    def test_i14_disclosure_mismatch_fails(self):
        g = fx.load_graph(fx.CASE)
        rows = fx.full_s7_ledger(g)
        for row in rows:
            if row.get("event") == "gate_decision":
                row["disclosed"] = []
        with tempfile.TemporaryDirectory() as d:
            p = fx.write_graph(g, d)
            rep = validate.validate_stage("S7", p, events=rows)
        by = {r["invariant"]: r for r in rep.activation_subset}
        self.assertIn(by["I14"]["result"], ("fail",))
        self.assertFalse(rep.release_gate["releasable"])


if __name__ == "__main__":
    unittest.main()
