"""域侧闸门谓词与判定器（P1–P10 / G1 / G2 / I12 / I13 / I14 / skipped）。"""
import copy
import json
import pathlib
import sys
import tempfile
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN))

import gate_predicates as gp  # noqa: E402
import snapshot  # noqa: E402


def _node(nid, ntype, **kw):
    return {"id": nid, "type": ntype, **kw}


def _g2_graph():
    return {
        "nodes": [
            _node("O-001", "OPTION", decomposition=["a"], mechanisms=["m"], data_ownership=["d1"]),
            _node("O-002", "OPTION", decomposition=["b"], mechanisms=["m"], data_ownership=["d1"]),
            _node("D-001", "DRIVER", kind="quality"),
            _node("SH-001", "SH", role="user", can_express=True),
            _node("C-001", "CHOICE", deadline_stage="GATE2", status="user_chosen",
                  chosen="O-001", default_if_silent="O-001",
                  decider="SH-001", beneficiary="SH-001", proxy_note="",
                  question="Q",
                  recommendation={"option": "O-001", "reason": "r", "flip_condition": "f"},
                  info_snapshot_hash="sha256:s1",
                  options=[{"option_id": "O-001"}, {"option_id": "O-002"}]),
        ],
        "edges": [
            {"from": "D-001", "to": "O-001", "type": "assesses", "impact": "satisfied", "note": "ok"},
            {"from": "D-001", "to": "O-002", "type": "assesses", "impact": "satisfied", "note": "ok"},
        ],
    }


def _g1_graph(req_count=1, need_count=1, low_confidence=False):
    nodes = [_node("V-001", "VOICE", text="分钟", span=[0, 2], attributed_to="SH-001"),
             _node("SH-001", "SH", role="user")]
    for i in range(1, need_count + 1):
        nodes.append(_node(f"N-{i:03d}", "NEED", statement="s", inference_basis="b",
                           falsifier="f", confidence="low" if low_confidence else "high",
                           origin="stated", subject="SH-001"))
    for i in range(1, req_count + 1):
        nodes.append(_node(f"R-{i:03d}", "REQ", statement="s", kind="functional",
                           acceptance=["a"], strength="soft"))
    nodes.append(_node("O-001", "OPTION", decomposition=["a"], mechanisms=["m"], data_ownership=["d"]))
    nodes.append(_node("C-001", "CHOICE", deadline_stage="GATE1", status="user_chosen",
                       chosen="a", options=[{"option_id": "a"}, {"option_id": "b"}]))
    nodes.append(_node("D-001", "DRIVER", kind="quality"))
    edges = [{"from": "V-001", "to": "N-001", "type": "expresses"},
             {"from": "R-001", "to": "D-001", "type": "derives"}]
    for i in range(1, req_count + 1):
        edges.append({"from": "N-001", "to": f"R-{i:03d}", "type": "refines"})
    return {"raw_requirement": "分钟", "nodes": nodes, "edges": edges}


class PredicatePrimitivesTest(unittest.TestCase):
    def test_p1_disclose(self):
        g = {"nodes": [_node("C-001", "CHOICE", status="user_chosen", chosen="a", options=[
            {"option_id": "a", "impact": [{"req_id": "R-001", "effect": "undermine"}]}])], "edges": []}
        self.assertEqual(gp.E_disclose(g), {("C-001", "a", "R-001", "undermine")})

    def test_p2_vs_p2c_after_rejected_in(self):
        g = {"nodes": [_node("O-001", "OPTION"), _node("D-001", "DRIVER", kind="constraint")],
             "edges": [{"from": "D-001", "to": "O-001", "type": "assesses", "impact": "violated"}]}
        self.assertEqual(gp.E_unselect(g), {("O-001", "D-001")})
        self.assertEqual(gp.V_cur(g), {"O-001"})
        g2 = copy.deepcopy(g)
        g2["nodes"].append(_node("A-001", "ADR"))
        g2["edges"].append({"from": "O-001", "to": "A-001", "type": "rejected_in"})
        self.assertEqual(gp.E_unselect(g2), set())
        self.assertEqual(gp.V_cur(g2), {"O-001"})

    def test_p4_basis_whitelist(self):
        self.assertTrue(gp.basis_allowed("hard", "user_chosen", False))
        self.assertFalse(gp.basis_allowed("hard", "self_approved", False))
        self.assertTrue(gp.basis_allowed("soft", "self_approved", False))
        self.assertFalse(gp.basis_allowed("soft", "silent_default", False))
        self.assertFalse(gp.basis_allowed("soft", "user_chosen", True))

    def test_p3_verdict_first_match(self):
        g = {"nodes": [_node("D-001", "DRIVER"), _node("R-001", "REQ", strength="soft"),
                       _node("EXT-001", "EXT"), _node("D-002", "DRIVER"),
                       _node("R-002", "REQ", strength="hard")],
             "edges": [{"from": "EXT-001", "to": "D-001", "type": "obligates"},
                       {"from": "R-002", "to": "D-002", "type": "derives"}]}
        self.assertEqual("soft_disclose", gp.verdict(g, "C-001", "a", "R-001"))
        self.assertEqual("hard_disclose", gp.verdict(g, "C-001", "a", "R-002"))
        g2 = copy.deepcopy(g)
        g2["nodes"].append(_node("R-003", "REQ", strength="soft"))
        g2["edges"].append({"from": "R-003", "to": "D-001", "type": "derives"})
        self.assertEqual("blocked_disclose", gp.verdict(g2, "C-001", "a", "R-003"))

    def test_p9_normalization_boundaries(self):
        base = {"mechanisms": ["m"], "data_ownership": ["d"]}
        self.assertFalse(gp.structural_difference(
            dict(base, decomposition=["a", "b"]), dict(base, decomposition=["b", "a"])))
        self.assertFalse(gp.structural_difference(
            dict(base, decomposition=["a", "a"]), dict(base, decomposition=["a"])))
        self.assertTrue(gp.structural_difference(
            dict(base, decomposition=["A"]), dict(base, decomposition=["a"])))
        self.assertTrue(gp.structural_difference(
            dict(base, decomposition=["a "]), dict(base, decomposition=["a"])))

    def test_p10_invalidated_conditions(self):
        ev_old = {"disclosed": [{"choice": "C-001", "chosen_option_id": "a", "req": "R-001",
                                 "effect": "undermine", "verdict": "hard_disclose",
                                 "ext_supported": False, "req_strength": "hard",
                                 "label": "L", "difference": "D", "consequence": "C"}],
                  "kernel_writes": [{"node": "C-001", "field": "chosen", "value": "a"}]}
        c = {"id": "C-001", "type": "CHOICE", "status": "user_chosen", "chosen": "a",
             "options": [{"option_id": "a", "label": "L", "difference": "D", "consequence": "C",
                          "impact": [{"req_id": "R-001", "effect": "undermine"}]}]}
        g = {"nodes": [c, _node("R-001", "REQ", strength="hard")], "edges": []}
        self.assertFalse(gp.invalidated(c, ev_old, g))
        self.assertTrue(gp.invalidated(dict(c, chosen="b"), ev_old, g))
        self.assertTrue(gp.invalidated(dict(c, status="pending"), ev_old, g))
        g_soft = copy.deepcopy(g)
        g_soft["nodes"][1]["strength"] = "soft"
        self.assertTrue(gp.invalidated(c, ev_old, g_soft))


class G1Test(unittest.TestCase):
    def test_g1_pass(self):
        self.assertTrue(gp.evaluate_g1(_g1_graph()).ok)

    def test_g1_req_boundary_30_pass_31_fail(self):
        self.assertTrue(gp.evaluate_g1(_g1_graph(req_count=30, need_count=10)).ok)
        r = gp.evaluate_g1(_g1_graph(req_count=31, need_count=10))
        self.assertFalse(r.ok)
        self.assertTrue(any(i.code == "G1_REQ_LIMIT" for i in r.items))

    def test_g1_derivation_ratio(self):
        r = gp.evaluate_g1(_g1_graph(req_count=4, need_count=1))
        self.assertFalse(r.ok)
        self.assertTrue(any(i.code == "G1_DERIVATION_RATIO" for i in r.items))

    def test_g1_must_ask_gap(self):
        r = gp.evaluate_g1(_g1_graph(low_confidence=True), spec_must_ask=[])
        self.assertFalse(r.ok)
        self.assertTrue(any(i.code == "G1_LOW_CONFIDENCE_MUST_ASK" for i in r.items))

    def test_g1_empty_truth_blocks(self):
        r = gp.evaluate_g1({"nodes": [], "edges": []})
        self.assertFalse(r.ok)
        self.assertTrue(any(i.code == "G1_EMPTY_TRUTH" for i in r.items))

    def test_g1_voice_span_fabricated(self):
        g = _g1_graph()
        g["raw_requirement"] = "xx分钟"
        r = gp.evaluate_g1(g)
        self.assertTrue(any(i.code == "G1_VOICE_SPAN" for i in r.items))

    def test_g1_stale_blocks(self):
        g = _g1_graph()
        evs = [{"event": "patch_applied", "payload": {"ops": [
            {"op": "set_field", "node": "N-001", "field": "statement", "value": "s2"}]}}]
        r = gp.evaluate_g1(g, events=evs)
        self.assertTrue(any(i.code == "G1_STALE" for i in r.items))


class G2Test(unittest.TestCase):
    def test_g2_minimal_positive_passes(self):
        self.assertTrue(gp.evaluate_g2(_g2_graph()).ok)

    def test_g2_no_driver(self):
        g = _g2_graph()
        g["nodes"] = [n for n in g["nodes"] if n["type"] != "DRIVER"]
        g["edges"] = []
        r = gp.evaluate_g2(g)
        self.assertTrue(any(i.code == "G2_COND2_NO_DRIVER" for i in r.items))

    def test_g2_structural_difference_fail(self):
        g = _g2_graph()
        g["nodes"][1] = dict(g["nodes"][0], id="O-002")
        r = gp.evaluate_g2(g)
        self.assertTrue(any(i.code == "G2_COND1_STRUCTURAL_DIFF" for i in r.items))

    def test_g2_tension_disposition_empty(self):
        g = _g2_graph()
        g["nodes"].append(_node("T-001", "TENSION", disposition=" "))
        r = gp.evaluate_g2(g)
        self.assertTrue(any(i.code == "G2_COND3_TENSION_DISPOSITION" for i in r.items))

    def test_g2_chosen_not_hit_option(self):
        g = _g2_graph()
        g["nodes"][4]["chosen"] = "a"
        r = gp.evaluate_g2(g)
        self.assertTrue(any(i.code == "G2_COND5_CHOSEN" for i in r.items))

    def test_g2_condition4_priority_even_with_confirmation(self):
        g = _g2_graph()
        g["nodes"][2]["kind"] = "constraint"
        g["nodes"][4]["chosen"] = "O-002"
        g["edges"][1]["impact"] = "violated"
        r = gp.evaluate_g2(g)
        self.assertTrue(any(i.code == "G2_COND4_VIOLATED" for i in r.items))

    def test_activation_subset_s7_rows_real(self):
        act = gp.activation_subset("G1", _g2_graph())
        s7 = [i for i in act if i.invariant in ("I13", "I14") and i.stage == "S7"]
        self.assertTrue(s7)
        self.assertTrue(all(i.result == "skipped" for i in s7))
        self.assertTrue(all(i.reason == "no_events_ledger" for i in s7))


class I12Test(unittest.TestCase):
    def test_i12_pass(self):
        self.assertTrue(gp.evaluate_i12(_g2_graph()).ok)

    def test_i12_chosen_violated_after_rejected_in(self):
        g = _g2_graph()
        g["nodes"][2]["kind"] = "constraint"
        g["nodes"][4]["chosen"] = "O-002"
        g["edges"][1]["impact"] = "violated"
        r = gp.evaluate_i12(g)
        self.assertTrue(any(i.code == "I12_CHOSEN_VIOLATED" for i in r.items))
        g2 = copy.deepcopy(g)
        g2["nodes"].append(_node("A-001", "ADR"))
        g2["edges"].append({"from": "O-002", "to": "A-001", "type": "rejected_in"})
        r2 = gp.evaluate_i12(g2)
        self.assertTrue(any(i.code == "I12_CHOSEN_VIOLATED" for i in r2.items))


def _i13_setup(basis="self_approved", status="defaulted", ext=False, snap="sha256:s1"):
    c = _node("C-001", "CHOICE", status=status, chosen="a", info_snapshot_hash=snap,
              options=[{"option_id": "a", "impact": [{"req_id": "R-001", "effect": "undermine"}]}])
    g = {"nodes": [c, _node("R-001", "REQ", strength="soft"), _node("A-001", "ADR")],
         "edges": [{"from": "A-001", "to": "R-001", "type": "relaxes"}]}
    ev = {"event": "gate_decision", "gate": "G2", "rev": 1, "snapshot_hash": snap,
          "disclosed": [{"choice": "C-001", "chosen_option_id": "a", "req": "R-001", "effect": "undermine"}],
          "confirmed_conflicts": [{"choice": "C-001", "chosen_option_id": "a", "req": "R-001",
                                   "effect": "undermine", "basis": basis, "ext_supported": ext}]}
    return g, [ev]


class I13Test(unittest.TestCase):
    def test_i13_soft_req_self_approved_passes(self):
        g, ev = _i13_setup()
        self.assertTrue(gp.evaluate_i13(g, ev).ok)

    def test_i13_no_events_skipped(self):
        g, _ = _i13_setup()
        r = gp.evaluate_i13(g, None)
        self.assertEqual(r.status, "skipped")
        self.assertEqual(r.reason_code, "no_events_ledger")

    def test_i13_relax_confirmation_missing(self):
        g, ev = _i13_setup()
        ev[0]["confirmed_conflicts"] = []
        r = gp.evaluate_i13(g, ev)
        self.assertFalse(r.ok)
        self.assertTrue(any(i.code == "RELAX_CONFIRMATION_MISSING" for i in r.items))

    def test_i13_fingerprint_mismatch(self):
        g, ev = _i13_setup()
        ev[0]["confirmed_conflicts"][0]["req"] = "R-999"
        r = gp.evaluate_i13(g, ev)
        self.assertTrue(any(i.code == "RELAX_CONFIRMATION_MISSING" for i in r.items))

    def test_i13_basis_status_conflict(self):
        g, ev = _i13_setup(status="user_chosen")
        r = gp.evaluate_i13(g, ev)
        self.assertTrue(any(i.code == "I13_BASIS_STATUS_CONFLICT" for i in r.items))

    def test_i13_ext_mismatch(self):
        g, ev = _i13_setup()
        ev[0]["confirmed_conflicts"][0]["ext_supported"] = True
        r = gp.evaluate_i13(g, ev)
        self.assertTrue(any(i.code == "I13_EXT_MISMATCH" for i in r.items))

    def test_i13_invalid_event(self):
        g, ev = _i13_setup()
        g["nodes"][0]["info_snapshot_hash"] = "sha256:other"
        r = gp.evaluate_i13(g, ev)
        self.assertTrue(any(i.code == "I13_NO_VALID_EVENT" for i in r.items))


def _snapshot_fixture(extra_event_kwargs=None, drop_disclosed=False, wrong_covers=False):
    g = {"nodes": [
        _node("C-001", "CHOICE", status="user_chosen", chosen="a",
              info_snapshot_hash="sha256:s1",
              options=[{"option_id": "a", "impact": [{"req_id": "R-001", "effect": "undermine"}],
                        "label": "L", "difference": "D", "consequence": "C"}]),
        _node("R-001", "REQ", strength="hard"),
    ], "edges": []}
    ops = [{"op": "add_node", "node": n} for n in g["nodes"]]
    rows = [{"event": "patch_applied", "payload": {"ops": ops}}]
    state = snapshot.reconstruct_at(rows, seq=1)
    g_snap = {"nodes": list(state["nodes"].values()), "edges": state["edges"]}
    disclosed = [] if drop_disclosed else [{"choice": "C-001", "chosen_option_id": "a",
                                            "req": "R-001", "effect": "undermine",
                                            "req_strength": "hard", "ext_supported": False,
                                            "verdict": "hard_disclose",
                                            "label": "L", "difference": "D",
                                            "consequence": "C"}]
    covers = ["C-999"] if wrong_covers else ["C-001"]
    ev = {"event": "gate_decision", "gate": "G2", "rev": 1,
          "snapshot_hash": "sha256:s1", "graph_hash": snapshot.graph_hash(g_snap),
          "covers": covers, "disclosed": disclosed,
          "confirmed_conflicts": [], "unselectable": [],
          "expected_hash": gp.expected_hash(g_snap)}
    if extra_event_kwargs:
        ev.update(extra_event_kwargs)
    return g, rows + [ev]


class I14Test(unittest.TestCase):
    def test_i14_pass(self):
        g, ev = _snapshot_fixture()
        self.assertTrue(gp.evaluate_i14(g, ev).ok)

    def test_i14_bidirectional_mismatch_fails(self):
        g, ev = _snapshot_fixture(drop_disclosed=True)
        r = gp.evaluate_i14(g, ev)
        self.assertTrue(any(i.code == "I14_DISCLOSURE_MISMATCH" for i in r.items))

    def test_i14_covers_binding_mismatch_fails(self):
        g, ev = _snapshot_fixture(wrong_covers=True)
        r = gp.evaluate_i14(g, ev)
        self.assertTrue(any(i.code == "I14_COVERS_MISMATCH" for i in r.items))

    def test_i14_empty_events_skipped(self):
        g, _ = _snapshot_fixture()
        r = gp.evaluate_i14(g, None)
        self.assertEqual(r.status, "skipped")
        self.assertEqual(r.reason_code, "no_events_ledger")


    def test_i14_chosen_dangling_fails(self):
        g, ev = _snapshot_fixture()
        for n in g["nodes"]:
            if n.get("type") == "CHOICE":
                n["chosen"] = "zzz"
        r = gp.evaluate_i14(g, ev)
        self.assertTrue(any(i.code == "I14_CHOSEN_NOT_UNIQUE" for i in r.items))

    def test_i14_chosen_duplicate_fails(self):
        g, ev = _snapshot_fixture()
        for n in g["nodes"]:
            if n.get("type") == "CHOICE":
                n["options"].append({"option_id": "a"})
        r = gp.evaluate_i14(g, ev)
        self.assertTrue(any(i.code == "I14_CHOSEN_NOT_UNIQUE" for i in r.items))

    def test_i14_missing_info_snapshot_hash_fails(self):
        g, ev = _snapshot_fixture()
        for n in g["nodes"]:
            if n.get("type") == "CHOICE":
                n.pop("info_snapshot_hash", None)
        r = gp.evaluate_i14(g, ev)
        self.assertTrue(any(i.code == "I14_NO_EVENT" for i in r.items))

    def test_i14_unselectable_mismatch_fails(self):
        g, ev = _snapshot_fixture()
        ev[-1]["unselectable"] = ["O-999"]
        r = gp.evaluate_i14(g, ev)
        self.assertTrue(any(i.code == "I14_UNSELECTABLE_MISMATCH" for i in r.items))

    def test_i14_text_mismatch_fails(self):
        g, ev = _snapshot_fixture()
        ev[-1]["disclosed"][0]["label"] = "L!"
        r = gp.evaluate_i14(g, ev)
        self.assertTrue(any(i.code == "I14_TEXT_MISMATCH" for i in r.items))
    def test_i14_gate_decision_missing_required_field_fails(self):
        g, ev = _snapshot_fixture()
        ev[-1].pop("rev", None)
        r = gp.evaluate_i14(g, ev)
        self.assertTrue(any(i.code == "I14_EVENT_FIELDS" for i in r.items))

    def test_i14_render_ref_requires_render_hash(self):
        g, ev = _snapshot_fixture()
        ev[-1]["render_ref"] = "diagnostics/renders/G2.rev1.md"
        self.assertTrue(any(i.code == "I14_EVENT_FIELDS"
                            for i in gp.evaluate_i14(g, ev).items))
        ev[-1]["render_hash"] = "sha256:r9"
        self.assertFalse(any(i.code == "I14_EVENT_FIELDS"
                             for i in gp.evaluate_i14(g, ev).items))


class SkippedAndReadinessTest(unittest.TestCase):
    def test_release_readiness_blocks_on_skipped(self):
        d = gp.release_readiness([gp.EvalItem("I13", "skipped", "S7", "no_events_ledger")])
        self.assertFalse(d["releasable"])
        self.assertEqual(d["consumer"], "design-s7-release-gate")

    def test_not_wired_is_not_releasable(self):
        d = gp.release_readiness([gp.EvalItem("I14", "not_wired", "S7", "s7_not_wired")])
        self.assertFalse(d["releasable"])

    def test_pass_is_releasable(self):
        d = gp.release_readiness([gp.EvalItem("G2", "pass", "G2", "ok")])
        self.assertTrue(d["releasable"])

    def test_skipped_payload_shape(self):
        p = gp.skipped_payload("no_events_ledger", "G2")
        self.assertEqual(p, {"result": "skipped", "reason_code": "no_events_ledger", "scope": "G2"})


if __name__ == "__main__":
    unittest.main()


class AcceptanceCoverageTest(unittest.TestCase):
    def test_a11_need_fields_and_req_acceptance_and_assume(self):
        g = _g1_graph()
        for n in g["nodes"]:
            if n["type"] == "NEED":
                n["falsifier"] = " "
        r = gp.evaluate_g1(g)
        self.assertTrue(any(i.code == "G1_NEED_FIELDS" for i in r.items))

        g = _g1_graph()
        for n in g["nodes"]:
            if n["type"] == "REQ":
                n["acceptance"] = [" "]
        r = gp.evaluate_g1(g)
        self.assertTrue(any(i.code == "G1_REQ_ACCEPTANCE" for i in r.items))

        g = _g1_graph()
        g["nodes"].append(_node("A-001", "ASSUME", basis="", risk=""))
        r = gp.evaluate_g1(g)
        self.assertTrue(any(i.code == "G1_ASSUME_BASIS" for i in r.items))

    def test_a11_gate1_choice_pending(self):
        g = _g1_graph()
        for n in g["nodes"]:
            if n["type"] == "CHOICE":
                n["status"] = "pending"
        r = gp.evaluate_g1(g)
        self.assertTrue(any(i.code == "G1_CHOICE_PENDING" for i in r.items))

    def test_a12_missing_deadline_stage_blocks(self):
        g = _g1_graph()
        for n in g["nodes"]:
            if n["type"] == "CHOICE":
                n.pop("deadline_stage", None)
        r = gp.evaluate_g1(g)
        self.assertTrue(any(i.code == "G1_CHOICE_NO_DEADLINE" for i in r.items))

    def _cond6_graph(self, *, ext=False, info_hash="sha256:s1"):
        c = _node("C-001", "CHOICE", deadline_stage="GATE2", status="user_chosen", chosen="O-001",
                  recommendation={"option": "O-001"}, info_snapshot_hash=info_hash,
                  options=[{"option_id": "O-001", "impact": [{"req_id": "R-001", "effect": "undermine"}]},
                           {"option_id": "O-002"}])
        nodes = [c,
                 _node("O-001", "OPTION", decomposition=["a"], mechanisms=["m"], data_ownership=["d"]),
                 _node("O-002", "OPTION", decomposition=["b"], mechanisms=["m"], data_ownership=["d"]),
                 _node("D-001", "DRIVER", kind="quality"),
                 _node("R-001", "REQ", strength="hard")]
        edges = [{"from": "D-001", "to": "O-001", "type": "assesses", "impact": "satisfied", "note": "ok"},
                 {"from": "D-001", "to": "O-002", "type": "assesses", "impact": "satisfied", "note": "ok"}]
        if ext:
            nodes += [_node("E-001", "EXT", citation="law")]
            edges += [{"from": "E-001", "to": "D-001", "type": "obligates"},
                      {"from": "R-001", "to": "D-001", "type": "derives"}]
        return {"nodes": nodes, "edges": edges}

    def _ev(self, conflicts):
        return [{"event": "gate_decision", "gate": "G2", "rev": 1, "snapshot_hash": "sha256:s1",
                 "covers": ["C-001"], "disclosed": [], "unselectable": [], "expected_hash": "x",
                 "confirmed_conflicts": conflicts}]

    def test_a4_condition6_missing_record(self):
        g = self._cond6_graph()
        r = gp.evaluate_g2(g, events=self._ev([]))
        self.assertTrue(any(i.code == "G2_COND6_C" for i in r.items))

    def test_a4_condition6_silent_default_and_self_approved_hard(self):
        g = self._cond6_graph()
        for basis in ("silent_default", "self_approved"):
            ev = self._ev([{"choice": "C-001", "chosen_option_id": "O-001", "req": "R-001",
                            "effect": "undermine", "basis": basis}])
            r = gp.evaluate_g2(g, events=ev)
            self.assertTrue(any(i.code == "G2_COND6_C" for i in r.items))

    def test_a4_condition6_ext_supported(self):
        g = self._cond6_graph(ext=True)
        ev = self._ev([{"choice": "C-001", "chosen_option_id": "O-001", "req": "R-001",
                        "effect": "undermine", "basis": "user_chosen"}])
        r = gp.evaluate_g2(g, events=ev)
        self.assertTrue(any(i.code == "G2_COND6_D" for i in r.items))

    def test_a4_condition6_no_disclosure_list_degrade(self):
        g = self._cond6_graph(info_hash="")
        r = gp.evaluate_g2(g, events=self._ev([]))
        self.assertTrue(any(i.code == "G2_COND6_B" for i in r.items))

    def test_ac7_basis_table(self):
        self.assertTrue(gp.basis_allowed("hard", "user_chosen", False))
        self.assertFalse(gp.basis_allowed("hard", "self_approved", False))
        self.assertTrue(gp.basis_allowed("soft", "user_chosen", False))
        self.assertTrue(gp.basis_allowed("soft", "self_approved", False))
        self.assertFalse(gp.basis_allowed("soft", "user_chosen", True))
        self.assertFalse(gp.basis_allowed("hard", "silent_default", False))

    def test_a19_p10_text_and_ext_change(self):
        ev_old = {"disclosed": [{"choice": "C-001", "chosen_option_id": "a", "req": "R-001",
                                 "effect": "undermine", "verdict": "hard_disclose",
                                 "ext_supported": False, "req_strength": "hard",
                                 "label": "L", "difference": "D", "consequence": "C"}],
                  "kernel_writes": [{"node": "C-001", "field": "chosen", "value": "a"}]}
        c = {"id": "C-001", "type": "CHOICE", "status": "user_chosen", "chosen": "a",
             "options": [{"option_id": "a", "label": "L", "difference": "D2", "consequence": "C",
                          "impact": [{"req_id": "R-001", "effect": "undermine"}]}]}
        g = {"nodes": [c, {"id": "R-001", "type": "REQ", "strength": "hard"}], "edges": []}
        self.assertTrue(gp.invalidated(c, ev_old, g))  # text change
        g2 = copy.deepcopy(g)
        g2["nodes"][0]["options"][0]["difference"] = "D"
        g2["nodes"] += [{"id": "E-001", "type": "EXT", "citation": "x"},
                        {"id": "D-001", "type": "DRIVER"}]
        g2["edges"] += [{"from": "E-001", "to": "D-001", "type": "obligates"},
                        {"from": "R-001", "to": "D-001", "type": "derives"}]
        self.assertTrue(gp.invalidated(g2["nodes"][0], ev_old, g2))  # ext change


class CriticClosureBranchesTest(unittest.TestCase):
    def test_snapshot_not_found_when_events_without_g2(self):
        g = _g2_graph()
        rows = [{"event": "gate_decision", "gate": "G1", "snapshot_hash": "sha256:s1"}]
        r = gp.evaluate_g2(g, events=rows)
        self.assertTrue(any(i.code == "SNAPSHOT_NOT_FOUND" for i in r.items))

    def test_unselectable_mismatch(self):
        g, ev = _snapshot_fixture()
        ev[-1]["unselectable"] = ["O-999"]
        r = gp.evaluate_g2(g, events=ev)
        self.assertTrue(any(i.code == "G2_COND4_UNSELECTABLE" or
                            i.code == "G2_COND6_A" for i in r.items))

    def test_i12_duplicate_selected_and_default_and_shape(self):
        g = _g2_graph()
        g["nodes"].append(_node("A-001", "ADR"))
        g["nodes"].append(_node("A-002", "ADR"))
        g["edges"] += [{"from": "O-001", "to": "A-001", "type": "selected_as"},
                       {"from": "O-002", "to": "A-001", "type": "selected_as"}]
        r = gp.evaluate_i12(g)
        self.assertTrue(any(i.code == "I12_ARCH_DUPLICATE_SELECTED" for i in r.items))

        g2 = _g2_graph()
        for n in g2["nodes"]:
            if n["type"] == "CHOICE":
                n["default_if_silent"] = "O-002"
        self.assertTrue(any(i.code == "I12_DEFAULT_NOT_RECOMMENDATION"
                            for i in gp.evaluate_i12(g2).items))

        g3 = _g2_graph()
        for n in g3["nodes"]:
            if n["type"] == "CHOICE":
                n["question"] = ""
        self.assertTrue(any(i.code == "I12_SHAPE" for i in gp.evaluate_i12(g3).items))

    def test_g1_no_driver_blocks(self):
        g = _g1_graph()
        g["nodes"] = [n for n in g["nodes"] if n["type"] != "DRIVER"]
        g["edges"] = [e for e in g["edges"] if e["type"] != "derives"]
        r = gp.evaluate_g1(g)
        self.assertTrue(any(i.code == "G1_NO_DRIVER" for i in r.items))

    def test_arch_defaulted_basis_requires_self_approved_for_this_choice(self):
        g = _g2_graph()
        for n in g["nodes"]:
            if n["type"] == "CHOICE":
                n["status"] = "defaulted"
        ev = [{"event": "gate_decision", "gate": "G2", "rev": 1, "snapshot_hash": "sha256:s1",
               "covers": ["C-001"], "disclosed": [], "unselectable": [],
               "expected_hash": "x", "confirmed_conflicts": [
                   {"choice": "C-999", "basis": "self_approved"}]}]
        r = gp.evaluate_g2(g, events=ev)
        self.assertTrue(any(i.code == "G2_COND5_ARCH_DEFAULT_BASIS" for i in r.items))


def _value_level_graph(**choice_kw):
    c = {"id": "C-001", "type": "CHOICE", "status": "user_chosen", "chosen": "a",
         "question": "Q?", "recommendation": {"option": "a", "reason": "r",
                                              "flip_condition": "f"},
         "decider": "SH-001", "beneficiary": "SH-001", "proxy_note": "",
         "options": [{"option_id": "a"}, {"option_id": "b"}]}
    c.update(choice_kw)
    return {"nodes": [
        c,
        _node("SH-001", "SH", role="user", can_express=True),
        _node("SH-002", "SH", role="other", can_express=False),
        _node("V-001", "VOICE"),
        _node("N-001", "NEED"),
    ], "edges": []}


def _shape_fails(g):
    return [i for i in gp.evaluate_i12(g).items if i.result == "fail"]


class AC13ValueLevelShapeTest(unittest.TestCase):
    """ADR-008 §4.1 / AC13（BL-14）：值层题同口径；proxy_note id 引用子句仍限 P7。"""

    def test_value_level_valid_choice_passes_shape_and_subject(self):
        g = _value_level_graph()
        self.assertEqual([], _shape_fails(g))

    def test_value_level_question_empty_fails_shape(self):
        r = _shape_fails(_value_level_graph(question=""))
        self.assertTrue(any(i.code == "I12_SHAPE" for i in r))

    def test_value_level_placeholder_fails_shape(self):
        g = _value_level_graph(recommendation={"option": "a", "reason": "r {占位}",
                                              "flip_condition": "f"})
        r = _shape_fails(g)
        self.assertTrue(any(i.code == "I12_SHAPE" for i in r))

    def test_value_level_missing_referenced_id_fails_shape(self):
        g = _value_level_graph(question="缺 O-999 的引用")
        r = _shape_fails(g)
        self.assertTrue(any(i.code == "I12_SHAPE" for i in r))

    def test_value_level_decider_not_in_sh_fails_subject(self):
        g = _value_level_graph(decider="SH-404")
        r = _shape_fails(g)
        self.assertTrue(any(i.code == "I12_SUBJECT" for i in r))

    def test_value_level_decider_cannot_express_fails_subject(self):
        g = _value_level_graph(decider="SH-002", beneficiary="SH-002")
        r = _shape_fails(g)
        self.assertTrue(any(i.code == "I12_SUBJECT" for i in r))

    def test_value_level_proxy_note_nonempty_required_but_no_id_clause(self):
        # decider != beneficiary ⇒ proxy_note 非空；但不要求 id 引用（该子句限 P7）
        g = _value_level_graph(decider="SH-001", beneficiary="SH-002", proxy_note="")
        self.assertTrue(any(i.code == "I12_SUBJECT" for i in _shape_fails(g)))
        g2 = _value_level_graph(decider="SH-001", beneficiary="SH-002",
                                proxy_note="由本人代决")
        self.assertEqual([], _shape_fails(g2))


class Condition6BFormalTest(unittest.TestCase):
    """ADR-009 条件 6(b) 正式口径（ADR-008 §3 I14 / §4）：disclosed[] 与快照图 E_disclose 相等。"""

    def _graph(self):
        return {"nodes": [
            {"id": "C-001", "type": "CHOICE", "deadline_stage": "GATE2",
             "status": "user_chosen", "chosen": "a",
             "info_snapshot_hash": "sha256:s1", "question": "Q?",
             "recommendation": {"option": "a", "reason": "r", "flip_condition": "f"},
             "decider": "SH-001", "beneficiary": "SH-001", "proxy_note": "",
             "options": [
                 {"option_id": "a", "label": "L", "difference": "D", "consequence": "C",
                  "impact": [{"req_id": "R-001", "effect": "undermine"}]},
                 {"option_id": "b", "label": "L2", "difference": "D2", "consequence": "C2"}]},
            {"id": "SH-001", "type": "SH", "role": "user", "can_express": True},
            {"id": "R-001", "type": "REQ", "strength": "hard"},
            {"id": "D-001", "type": "DRIVER", "kind": "quality"},
            {"id": "A-001", "type": "ADR"},
        ], "edges": []}

    def _events(self, g, disclosed):
        ops = [{"op": "add_node", "node": n} for n in g["nodes"]]
        ops += [{"op": "add_edge", **e} for e in g["edges"]]
        rows = [{"event": "patch_applied", "payload": {"ops": ops}}]
        state = snapshot.reconstruct_at(rows, seq=1)
        g_snap = {"nodes": list(state["nodes"].values()), "edges": state["edges"]}
        ev = {"event": "gate_decision", "gate": "G2", "rev": 1,
              "snapshot_hash": "sha256:s1", "covers": ["C-001"],
              "disclosed": disclosed, "unselectable": [],
              "expected_hash": gp.expected_hash(g_snap),
              "confirmed_conflicts": [{"choice": "C-001",
                                       "chosen_option_id": "a", "req": "R-001",
                                       "effect": "undermine", "basis": "user_chosen"}]}
        return rows + [ev]

    def _disclosed(self):
        return [{"choice": "C-001", "chosen_option_id": "a", "req": "R-001",
                 "effect": "undermine", "req_strength": "hard", "ext_supported": False,
                 "verdict": "hard_disclose", "label": "L", "difference": "D",
                 "consequence": "C"}]

    def test_condition6_b_formal_matches_snapshot(self):
        g = self._graph()
        r = gp.evaluate_g2(g, events=self._events(g, self._disclosed()))
        self.assertFalse(any(i.code == "G2_COND6_B" for i in r.items))

    def test_condition6_b_formal_disclosed_mismatch_fails(self):
        g = self._graph()
        r = gp.evaluate_g2(g, events=self._events(g, []))
        self.assertTrue(any(i.code == "G2_COND6_B" for i in r.items))
        r2 = gp.evaluate_g2(g, events=self._events(g, self._disclosed() + [
            {"choice": "C-001", "chosen_option_id": "b", "req": "R-001",
             "effect": "undermine"}]))
        self.assertTrue(any(i.code == "G2_COND6_B" for i in r2.items))


class RawDirWiringTest(unittest.TestCase):
    """raw_dir 接线（2026-12-23）：graph_for_snapshot 的 raw_dir 由 I14/G2/validate_stage 传入。"""

    def _graph(self):
        return Condition6BFormalTest()._graph()

    def _events_and_raw(self, d):
        g = self._graph()
        ops = [{"op": "add_node", "node": n} for n in g["nodes"]]
        ops += [{"op": "add_edge", **e} for e in g["edges"]]
        (d / "raw").mkdir(exist_ok=True)
        (d / "raw" / "patch-1.txt").write_text(
            json.dumps({"ops": ops}), encoding="utf-8")
        rows = [{"event": "patch_applied", "payload": {"raw_ref": "raw/patch-1.txt"}}]
        state = snapshot.reconstruct_at(
            [{"event": "patch_applied", "payload": {"ops": ops}}], seq=1)
        g_snap = {"nodes": list(state["nodes"].values()), "edges": state["edges"]}
        ev = {"event": "gate_decision", "gate": "G2", "rev": 1,
              "snapshot_hash": "sha256:s1", "covers": ["C-001"],
              "disclosed": [{"choice": "C-001", "chosen_option_id": "a",
                             "req": "R-001", "effect": "undermine",
                             "req_strength": "hard", "ext_supported": False,
                             "verdict": "hard_disclose",
                             "label": "L", "difference": "D", "consequence": "C"}],
              "unselectable": [], "expected_hash": gp.expected_hash(g_snap),
              "confirmed_conflicts": [{"choice": "C-001", "chosen_option_id": "a",
                                       "req": "R-001", "effect": "undermine",
                                       "basis": "user_chosen"}]}
        rows.append(ev)
        return g, rows

    def test_i14_reads_raw_ref_when_raw_dir_given(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            g, rows = self._events_and_raw(d)
            ok = gp.evaluate_i14(g, rows, raw_dir=str(d))
            self.assertFalse(any(i.result == "fail" for i in ok.items))
            bad = gp.evaluate_i14(g, rows)
            self.assertTrue(any(i.result == "fail" for i in bad.items))

    def test_validate_stage_derives_raw_dir_from_events_path(self):
        import validate
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            g, rows = self._events_and_raw(d)
            graph_path = d / "graph.json"
            graph_path.write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")
            events_path = d / "events.jsonl"
            events_path.write_text(
                "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                encoding="utf-8")
            rep = validate.validate_stage("G2", str(graph_path), events=str(events_path))
            self.assertFalse(any("SNAPSHOT_RAW_MISSING" in msg for _l, _s, msg in rep.items))


def _verdict_fixture(*, soft=False, ext=False, verdict_value=None):
    """AC11 夹具：值层题 + 单条 undermine；可配 soft / EXT 支撑。"""
    nodes = [
        _node("C-001", "CHOICE", status="user_chosen", chosen="a",
              info_snapshot_hash="sha256:s1",
              options=[{"option_id": "a",
                        "impact": [{"req_id": "R-001", "effect": "undermine"}],
                        "label": "L", "difference": "D", "consequence": "C"}]),
        _node("R-001", "REQ", strength="soft" if soft else "hard"),
        _node("D-001", "DRIVER"),
    ]
    edges = []
    if ext:
        nodes.append(_node("E-001", "EXT", citation="law"))
        edges += [{"from": "E-001", "to": "D-001", "type": "obligates"},
                  {"from": "R-001", "to": "D-001", "type": "derives"}]
    ops = [{"op": "add_node", "node": n} for n in nodes]
    ops += [{"op": "add_edge", **e} for e in edges]
    rows = [{"event": "patch_applied", "payload": {"ops": ops}}]
    state = snapshot.reconstruct_at(rows, seq=1)
    g_snap = {"nodes": list(state["nodes"].values()), "edges": state["edges"]}
    want = gp.verdict(g_snap, "C-001", "a", "R-001")
    ev = {"event": "gate_decision", "gate": "G2", "rev": 1,
          "snapshot_hash": "sha256:s1", "graph_hash": snapshot.graph_hash(g_snap),
          "covers": ["C-001"],
          "disclosed": [{"choice": "C-001", "chosen_option_id": "a", "req": "R-001",
                         "effect": "undermine", "req_strength": "soft" if soft else "hard",
                         "ext_supported": ext,
                         "verdict": want if verdict_value is None else verdict_value,
                         "label": "L", "difference": "D", "consequence": "C"}],
          "unselectable": [], "expected_hash": gp.expected_hash(g_snap),
          "confirmed_conflicts": []}
    return {"nodes": nodes, "edges": edges}, rows + [ev], want


class AC11VerdictConsumptionTest(unittest.TestCase):
    """AC11：I14 消费 disclosed[].verdict（P3 重算比对）；软∧EXT ⇒ blocked_disclose。"""

    def test_soft_verdict_soft_disclose_passes(self):
        g, ev, want = _verdict_fixture(soft=True)
        self.assertEqual("soft_disclose", want)
        self.assertTrue(gp.evaluate_i14(g, ev).ok)

    def test_hard_verdict_hard_disclose_passes(self):
        g, ev, want = _verdict_fixture()
        self.assertEqual("hard_disclose", want)
        self.assertTrue(gp.evaluate_i14(g, ev).ok)

    def test_soft_and_ext_verdict_is_blocked_disclose(self):
        g, ev, want = _verdict_fixture(soft=True, ext=True)
        self.assertEqual("blocked_disclose", want)
        self.assertTrue(gp.evaluate_i14(g, ev).ok)

    def test_soft_and_ext_wrong_soft_verdict_fails(self):
        g, ev, _want = _verdict_fixture(soft=True, ext=True, verdict_value="soft_disclose")
        r = gp.evaluate_i14(g, ev)
        self.assertTrue(any(i.code == "I14_VERDICT_MISMATCH" for i in r.items))

    def test_missing_verdict_fails(self):
        g, ev, _want = _verdict_fixture()
        ev[-1]["disclosed"][0].pop("verdict")
        r = gp.evaluate_i14(g, ev)
        self.assertTrue(any(i.code == "I14_VERDICT_MISMATCH" for i in r.items))

    def test_wrong_verdict_value_fails(self):
        g, ev, _want = _verdict_fixture(verdict_value="soft_disclose")
        r = gp.evaluate_i14(g, ev)
        self.assertTrue(any(i.code == "I14_VERDICT_MISMATCH" for i in r.items))


def _matrix_fixture(kind="value"):
    """AC12 矩阵夹具：值层题 / 架构选型题各一套（快照可重建，正例可绿）。"""
    if kind == "arch":
        nodes = [
            _node("C-001", "CHOICE", status="user_chosen", chosen="O-001",
                  info_snapshot_hash="sha256:s1",
                  options=[{"option_id": "O-001"}, {"option_id": "O-002"}]),
            _node("O-001", "OPTION", decomposition=["a"], mechanisms=["m"],
                  data_ownership=["d"]),
            _node("O-002", "OPTION", decomposition=["b"], mechanisms=["m"],
                  data_ownership=["d"]),
        ]
        disclosed = []
    else:
        nodes = [
            _node("C-001", "CHOICE", status="user_chosen", chosen="a",
                  info_snapshot_hash="sha256:s1",
                  options=[{"option_id": "a",
                            "impact": [{"req_id": "R-001", "effect": "undermine"}],
                            "label": "L", "difference": "D", "consequence": "C"},
                           {"option_id": "b"}]),
            _node("R-001", "REQ", strength="hard"),
        ]
        disclosed = [{"choice": "C-001", "chosen_option_id": "a", "req": "R-001",
                      "effect": "undermine", "req_strength": "hard",
                      "ext_supported": False, "verdict": "hard_disclose",
                      "label": "L", "difference": "D", "consequence": "C"}]
    ops = [{"op": "add_node", "node": copy.deepcopy(n)} for n in nodes]
    rows = [{"event": "patch_applied", "payload": {"ops": ops}}]
    state = snapshot.reconstruct_at(rows, seq=1)
    g_snap = {"nodes": list(state["nodes"].values()), "edges": state["edges"]}
    ev = {"event": "gate_decision", "gate": "G2", "rev": 1,
          "snapshot_hash": "sha256:s1", "graph_hash": snapshot.graph_hash(g_snap),
          "covers": ["C-001"], "disclosed": disclosed, "unselectable": [],
          "expected_hash": gp.expected_hash(g_snap), "confirmed_conflicts": []}
    return {"nodes": nodes, "edges": []}, rows + [ev]


class AC12MissingSemanticsMatrixTest(unittest.TestCase):
    """AC12：缺失语义矩阵（值层题与架构题同口径，红/绿逐行对应）。"""

    def _choice(self, g):
        return next(n for n in g["nodes"] if n.get("type") == "CHOICE")

    def _assert_fail(self, r, code=None):
        self.assertEqual("fail", r.status)
        self.assertTrue(any(i.result == "fail" for i in r.items))
        if code is not None:
            self.assertTrue(any(i.code == code for i in r.items),
                            [i.to_dict() for i in r.items])

    def test_positive_control_both_kinds(self):
        for kind in ("value", "arch"):
            with self.subTest(kind=kind):
                g, rows = _matrix_fixture(kind)
                self.assertTrue(gp.evaluate_i14(g, rows).ok)

    def test_missing_info_snapshot_hash_fails(self):
        for kind in ("value", "arch"):
            with self.subTest(kind=kind):
                g, rows = _matrix_fixture(kind)
                self._choice(g).pop("info_snapshot_hash")
                self._assert_fail(gp.evaluate_i14(g, rows), "I14_NO_EVENT")

    def test_empty_info_snapshot_hash_fails(self):
        for kind in ("value", "arch"):
            with self.subTest(kind=kind):
                g, rows = _matrix_fixture(kind)
                self._choice(g)["info_snapshot_hash"] = ""
                self._assert_fail(gp.evaluate_i14(g, rows), "I14_NO_EVENT")

    def test_dangling_info_snapshot_hash_fails(self):
        for kind in ("value", "arch"):
            with self.subTest(kind=kind):
                g, rows = _matrix_fixture(kind)
                self._choice(g)["info_snapshot_hash"] = "sha256:missing"
                self._assert_fail(gp.evaluate_i14(g, rows), "I14_NO_EVENT")

    def test_event_exists_but_snapshot_unreconstructable_fails_per_event(self):
        for kind in ("value", "arch"):
            with self.subTest(kind=kind):
                g, rows = _matrix_fixture(kind)
                rows[-1]["graph_hash"] = "sha256:wrong"
                r = gp.evaluate_i14(g, rows)
                # 按事件粒度 FAIL，不退化整体 skipped
                self.assertNotEqual("skipped", r.status)
                self._assert_fail(r, "GRAPH_HASH_MISMATCH")

    def test_chosen_zero_hit_fails(self):
        for kind in ("value", "arch"):
            with self.subTest(kind=kind):
                g, rows = _matrix_fixture(kind)
                self._choice(g)["chosen"] = "zzz"
                self._assert_fail(gp.evaluate_i14(g, rows), "I14_CHOSEN_NOT_UNIQUE")

    def test_chosen_double_hit_fails(self):
        for kind in ("value", "arch"):
            with self.subTest(kind=kind):
                g, rows = _matrix_fixture(kind)
                c = self._choice(g)
                c["options"].append({"option_id": c["chosen"]})
                self._assert_fail(gp.evaluate_i14(g, rows), "I14_CHOSEN_NOT_UNIQUE")

    def test_pending_control_not_judged(self):
        for kind in ("value", "arch"):
            with self.subTest(kind=kind):
                g, rows = _matrix_fixture(kind)
                self._choice(g)["status"] = "pending"
                self.assertTrue(gp.evaluate_i14(g, rows).ok)
                # pending 不判：即便缺 info_snapshot_hash 也不得 FAIL
                self._choice(g).pop("info_snapshot_hash", None)
                self.assertTrue(gp.evaluate_i14(g, rows).ok)

    def test_global_input_unavailable_is_skipped(self):
        g, _rows = _matrix_fixture("value")
        self.assertEqual("skipped", gp.evaluate_i14(g, None).status)
        self.assertEqual("skipped", gp.evaluate_i14(g, []).status)
        self.assertEqual("no_events_ledger", gp.evaluate_i14(g, None).reason_code)


def _ac3_ac4_fixture(*, soft, ext):
    """AC3/AC4 正例夹具：已选选项削弱 soft / EXT 支撑 REQ（合成，不动五份主夹具）。"""
    nodes = [
        _node("C-001", "CHOICE", status="user_chosen", chosen="a",
              info_snapshot_hash="sha256:s1",
              options=[{"option_id": "a",
                        "impact": [{"req_id": "R-001", "effect": "undermine"}],
                        "label": "L", "difference": "D", "consequence": "C"},
                       {"option_id": "b"}]),
        _node("R-001", "REQ", strength="soft" if soft else "hard"),
        _node("A-001", "ADR"),
    ]
    edges = [{"from": "A-001", "to": "R-001", "type": "relaxes", "note": "n"}]
    if ext:
        nodes.append(_node("D-001", "DRIVER"))
        nodes.append(_node("E-001", "EXT", citation="law"))
        edges += [{"from": "E-001", "to": "D-001", "type": "obligates"},
                  {"from": "R-001", "to": "D-001", "type": "derives"}]
    ops = [{"op": "add_node", "node": copy.deepcopy(n)} for n in nodes]
    ops += [{"op": "add_edge", **e} for e in edges]
    rows = [{"event": "patch_applied", "payload": {"ops": ops}}]
    state = snapshot.reconstruct_at(rows, seq=1)
    g_snap = {"nodes": list(state["nodes"].values()), "edges": state["edges"]}
    want = gp.verdict(g_snap, "C-001", "a", "R-001")
    ev = {"event": "gate_decision", "gate": "G2", "rev": 1,
          "snapshot_hash": "sha256:s1", "graph_hash": snapshot.graph_hash(g_snap),
          "covers": ["C-001"],
          "disclosed": [{"choice": "C-001", "chosen_option_id": "a", "req": "R-001",
                         "effect": "undermine",
                         "req_strength": "soft" if soft else "hard",
                         "ext_supported": ext, "verdict": want,
                         "label": "L", "difference": "D", "consequence": "C"}],
          "unselectable": [], "expected_hash": gp.expected_hash(g_snap),
          "confirmed_conflicts": [{"choice": "C-001", "chosen_option_id": "a",
                                   "req": "R-001", "effect": "undermine",
                                   "basis": "user_chosen", "ext_supported": ext}]}
    return {"nodes": nodes, "edges": edges}, rows + [ev], want


class AC3AC4FixturesTest(unittest.TestCase):
    """AC3 / AC4：已选选项削弱 soft / EXT 支撑 REQ 的披露与 verdict 闭环。"""

    def test_ac3_soft_disclose_verdict_and_i13_pass(self):
        g, rows, want = _ac3_ac4_fixture(soft=True, ext=False)
        self.assertEqual("soft_disclose", want)
        self.assertTrue(gp.evaluate_i14(g, rows).ok)
        self.assertTrue(gp.evaluate_i13(g, rows).ok)

    def test_ac4_ext_supported_blocked_disclose_and_i13_fails(self):
        g, rows, want = _ac3_ac4_fixture(soft=False, ext=True)
        self.assertEqual("blocked_disclose", want)
        self.assertTrue(gp.evaluate_i14(g, rows).ok)
        r = gp.evaluate_i13(g, rows)
        self.assertFalse(r.ok)
        self.assertTrue(any(i.code == "I13_BASIS_REJECTED" for i in r.items))


class AC6CrossGateBindingTest(unittest.TestCase):
    """AC6：GATE1 已决 C-002 由 G1 事件满足 I14；G2 事件不含它 ⇒ 不判漏披露。"""

    def _ledger(self):
        c002 = _node("C-002", "CHOICE", status="user_chosen", chosen="b",
                     info_snapshot_hash="sha256:s1",
                     options=[{"option_id": "b",
                               "impact": [{"req_id": "R-002", "effect": "undermine"}],
                               "label": "L2", "difference": "D2", "consequence": "C2"},
                              {"option_id": "a"}])
        r002 = _node("R-002", "REQ", strength="hard")
        patch1 = [{"op": "add_node", "node": copy.deepcopy(n)} for n in (c002, r002)]
        rows = [{"event": "patch_applied", "payload": {"ops": patch1}}]
        state1 = snapshot.reconstruct_at(rows, seq=1)
        g1 = {"nodes": list(state1["nodes"].values()), "edges": state1["edges"]}
        ev1 = {"event": "gate_decision", "gate": "G1", "rev": 1,
               "snapshot_hash": "sha256:s1", "graph_hash": snapshot.graph_hash(g1),
               "covers": ["C-002"],
               "disclosed": [{"choice": "C-002", "chosen_option_id": "b",
                              "req": "R-002", "effect": "undermine",
                              "req_strength": "hard", "ext_supported": False,
                              "verdict": "hard_disclose",
                              "label": "L2", "difference": "D2", "consequence": "C2"}],
               "unselectable": [], "expected_hash": gp.expected_hash(g1),
               "confirmed_conflicts": []}
        rows.append(ev1)
        c001 = _node("C-001", "CHOICE", status="user_chosen", chosen="a",
                     info_snapshot_hash="sha256:s2",
                     options=[{"option_id": "a"}, {"option_id": "b"}])
        patch2 = [{"op": "add_node", "node": copy.deepcopy(c001)}]
        rows.append({"event": "patch_applied", "payload": {"ops": patch2}})
        state2 = snapshot.reconstruct_at(rows, seq=3)
        g2 = {"nodes": list(state2["nodes"].values()), "edges": state2["edges"]}
        ev2 = {"event": "gate_decision", "gate": "G2", "rev": 1,
               "snapshot_hash": "sha256:s2", "graph_hash": snapshot.graph_hash(g2),
               "covers": ["C-001"], "disclosed": [], "unselectable": [],
               "expected_hash": gp.expected_hash(g2), "confirmed_conflicts": []}
        rows.append(ev2)
        g = {"nodes": [copy.deepcopy(c002), copy.deepcopy(r002), copy.deepcopy(c001)],
             "edges": []}
        return g, rows

    def test_c002_satisfied_by_g1_event_g2_event_does_not_own_it(self):
        g, rows = self._ledger()
        r = gp.evaluate_i14(g, rows)
        self.assertTrue(r.ok, [i.to_dict() for i in r.items if i.result == "fail"])
        # 反例：若把 C-002 指到 G2 事件（不含 C-002 披露行）⇒ 必须判漏披露
        g_bad, rows_bad = self._ledger()
        next(n for n in g_bad["nodes"] if n["id"] == "C-002")["info_snapshot_hash"] = "sha256:s2"
        r_bad = gp.evaluate_i14(g_bad, rows_bad)
        self.assertTrue(any(i.code in ("I14_DISCLOSURE_MISMATCH", "I14_COVERS_MISMATCH")
                            for i in r_bad.items))
