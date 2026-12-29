"""AC-A7 / AC-A8 / T6 / T9 / T10 / T11 / T12：Route C 状态机、失败语义、补边与前置校验。"""
from __future__ import annotations

import copy
import json
import pathlib
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

import _driver_fixtures as F  # noqa: E402

from unified_layer_poc import driver, recompile  # noqa: E402
from unified_layer_poc.canonical import canonical_json, sha256_ref  # noqa: E402
from unified_layer_poc.driver import (  # noqa: E402
    _add_deterministic_edges,
    _post_l5_precheck,
    run_one_arm,
)


def eval_patch_variant(graph, *, option="O-001", drop_costs=False, with_recommendation=True):
    """构造 D-EVAL patch 变体（可换 recommendation option / 去掉推荐 / 清空 costs）。"""
    body = json.loads(F.d_eval_patch(graph))
    if drop_costs:
        opt = next(n for n in body["add_nodes"] if n["id"] == "O-001")
        opt["costs"] = []
    if not with_recommendation:
        body["update_nodes"] = []
    elif option != "O-001":
        rec = copy.deepcopy(body["update_nodes"][0]["fields"]["recommendation"])
        rec["option"] = option
        body["update_nodes"][0]["fields"]["recommendation"] = rec
    return json.dumps(body, ensure_ascii=False)


def build_full_candidate():
    graph = F.seed_graph_from_template()
    g1 = driver.apply_candidate_patch(
        graph=graph, patch_text=F.d_spec_patch(graph), role="D-SPEC")["graph"]
    g2 = driver.apply_candidate_patch(
        graph=g1, patch_text=F.d_eval_patch(g1), role="D-EVAL")["graph"]
    g3 = driver.apply_candidate_patch(
        graph=g2, patch_text=F.d_auth_patch(g2), role="D-AUTH")["graph"]
    return _add_deterministic_edges(g3, option_id="O-001", adr_id="A-001", choice_id="C-001")


class LoopBase(unittest.TestCase):
    def setUp(self):
        self.work_dir = pathlib.Path(tempfile.mkdtemp(prefix="drv-loop-"))
        self.addCleanup(shutil.rmtree, self.work_dir, ignore_errors=True)
        self.bundle, self.view, _ = F.make_bundle_and_view()
        self.seed = F.make_seed_input(
            bundle=self.bundle, view=self.view, store_root=str(self.work_dir / "store"))

    def run_with(self, patches, seed=None, work_dir=None):
        wd = work_dir or self.work_dir
        port = F.ScriptedPort(wd, patches)
        out = run_one_arm(
            seed_input=seed or self.seed, bundle_view=self.view,
            model_port=port, work_dir=str(wd))
        return out, port


class T11PositiveLoopTest(LoopBase):
    def test_t11_1_rule_failure_then_fix_publishes(self):
        seed = copy.deepcopy(self.seed)
        seed["protocol"]["gate_policy"]["allowed_options_by_choice"] = {"C-001": ["O-001"]}
        out, port = self.run_with({
            "D-SPEC": F.d_spec_patch,
            "D-EVAL": [
                lambda g: eval_patch_variant(g, option="O-002"),
                F.d_eval_patch,
            ],
            "D-AUTH": F.d_auth_patch,
        }, seed=seed)
        self.assertTrue(out["release_result"]["release_present"])
        self.assertTrue(out["gate_decision"]["handoff_publishable"])
        self.assertEqual([c["role"] for c in out["calls"]],
                         ["D-SPEC", "D-EVAL", "D-EVAL", "D-AUTH"])
        self.assertEqual(len(out["attempt_chain"]["records"]), 2)
        self.assertTrue(out["attempt_chain"]["records"][0]["unresolved_failure_fingerprints"])

    def test_t11_2_fix_a_break_b_still_blocked(self):
        seed = copy.deepcopy(self.seed)
        seed["protocol"]["gate_policy"]["allowed_options_by_choice"] = {"C-001": ["O-001"]}
        out, port = self.run_with({
            "D-SPEC": F.d_spec_patch,
            "D-EVAL": [
                lambda g: eval_patch_variant(g, option="O-002"),
                lambda g: eval_patch_variant(g, option="O-001", drop_costs=True),
                F.d_eval_patch,
            ],
            "D-AUTH": F.d_auth_patch,
        }, seed=seed)
        self.assertTrue(out["release_result"]["release_present"])
        self.assertEqual(len(out["attempt_chain"]["records"]), 3)
        # attempt 1 的 rb1 失败已进入该 attempt 台账
        record1 = out["attempt_chain"]["records"][1]
        self.assertTrue(record1["unresolved_failure_fingerprints"])

    def test_t11_3_only_l5_failure_reenters_l5_once_per_attempt(self):
        base_auth = json.loads(F.d_auth_patch(F.TEMPLATE))

        def auth_two_negatives(graph):
            body = json.loads(F.d_auth_patch(graph))
            adr = body["add_nodes"][0]
            adr["consequences"]["negative"] = ["n1", "n2"]
            return json.dumps(body, ensure_ascii=False)

        out, port = self.run_with({
            "D-SPEC": F.d_spec_patch,
            "D-EVAL": F.d_eval_patch,
            "D-AUTH": [auth_two_negatives, F.d_auth_patch],
        })
        self.assertTrue(out["release_result"]["release_present"])
        self.assertEqual([c["role"] for c in out["calls"]],
                         ["D-SPEC", "D-EVAL", "D-AUTH", "D-AUTH"])
        self.assertEqual(len(out["attempt_chain"]["records"]), 2)
        # 重入 L5 的 attempt 在 D-AUTH 之前已重跑 L4 precheck（call_meta.l4_precheck 非空）
        last_auth_meta = port.calls[-1]["call_meta"]
        self.assertIsNotNone(last_auth_meta["l4_precheck"])
        self.assertTrue(base_auth)


class T9T10StopReasonsTest(LoopBase):
    def test_t9_repeated_fingerprint(self):
        def no_rec(graph):
            return eval_patch_variant(graph, with_recommendation=False)

        out, port = self.run_with({
            "D-SPEC": F.d_spec_patch,
            "D-EVAL": no_rec,
            "D-AUTH": F.d_auth_patch,
        })
        self.assertEqual(out["release_result"]["loop_stop_reason"],
                         "repeated_failure_fingerprint")
        self.assertEqual(len(out["attempt_chain"]["records"]), 2)
        records = out["attempt_chain"]["records"]
        self.assertEqual(records[1]["parent_attempt_chain_hash"],
                         sha256_ref(canonical_json(records[0])))
        self.assertEqual(out["release_result"]["release_present"], False)
        snapshots = sorted((self.work_dir / "derived" / "candidates").iterdir())
        self.assertEqual([p.name for p in snapshots], ["attempt-0", "attempt-1"])
        for path in snapshots:
            self.assertTrue((path / "graph.json").is_file())

    def test_t10_distinct_failures_hit_max_attempts(self):
        out, port = self.run_with({
            "D-SPEC": [
                {"patch": None, "failure_class": "empty_response"},
                {"patch": None, "failure_class": "unexpected_tool_call"},
                {"patch": None, "failure_class": "content_refused"},
            ],
        })
        self.assertIsNone(out["release_result"]["loop_stop_reason"])
        self.assertEqual(out["attempt_chain"]["records"][-1]["loop_stop_reason"],
                         "max_attempts_exhausted")
        self.assertEqual(len(out["attempt_chain"]["records"]), 3)
        self.assertEqual([c["failure_class"] for c in out["calls"]],
                         ["empty_response", "unexpected_tool_call", "content_refused"])

    def test_single_attempt_exhausted_not_repeated(self):
        seed = copy.deepcopy(self.seed)
        seed["protocol"]["max_candidate_attempts"] = 1
        out, _ = self.run_with({
            "D-SPEC": {"patch": None, "failure_class": "empty_response"},
        }, seed=seed)
        self.assertEqual(out["attempt_chain"]["records"][-1]["loop_stop_reason"],
                         "max_attempts_exhausted")
        self.assertEqual(len(out["attempt_chain"]["records"]), 1)

    def test_systemic_failure_stops_evaluation_input_error(self):
        out, _ = self.run_with({
            "D-SPEC": {"patch": None, "failure_class": "auth_failed"},
        })
        self.assertIsNone(out["release_result"]["loop_stop_reason"])
        self.assertEqual(out["attempt_chain"]["records"][0]["loop_stop_reason"],
                         "evaluation_input_error")
        self.assertEqual(len(out["calls"]), 1)
        self.assertIsNone(out["candidate_graph"])
        self.assertFalse((self.work_dir / "draft").exists())
        self.assertFalse((self.work_dir / "official").exists())

    def test_with_candidate_then_systemic_goes_draft(self):
        seed = copy.deepcopy(self.seed)
        seed["protocol"]["gate_policy"]["allowed_options_by_choice"] = {"C-001": ["O-001"]}
        out, _ = self.run_with({
            "D-SPEC": F.d_spec_patch,
            "D-EVAL": [
                lambda g: eval_patch_variant(g, option="O-002"),
                {"patch": None, "failure_class": "auth_failed"},
            ],
            "D-AUTH": F.d_auth_patch,
        }, seed=seed)
        self.assertEqual(out["release_result"]["loop_stop_reason"], "evaluation_input_error")
        self.assertFalse(out["release_result"]["release_present"])
        diagnostics = json.loads(
            (self.work_dir / "draft" / "diagnostics.json").read_text(encoding="utf-8"))
        self.assertEqual(diagnostics["loop_stop_reason"], "evaluation_input_error")
        self.assertIn(diagnostics["loop_stop_reason"], recompile.STOP_REASONS)
        self.assertTrue(diagnostics["synthetic_selection"])
        self.assertIsNotNone(out["candidate_graph"])


class T6FailureSemanticsTest(LoopBase):
    def test_unparseable_and_invalid_shape_content(self):
        out, _ = self.run_with({
            "D-SPEC": [
                {"patch": "{not json"},
                {"patch": json.dumps({
                    "patch_version": "candidate-patch/1", "role": "D-SPEC",
                    "base_graph_hash": "sha256:" + "0" * 64,
                    "add_nodes": [], "update_nodes": [], "add_edges": [],
                })},
            ],
        })
        self.assertEqual([c["failure_class"] for c in out["calls"]][:2],
                         ["unparseable_response", "invalid_response_shape"])
        self.assertIsNone(out["candidate_graph"])

    def test_provider_failure_classes_recorded_and_no_assess(self):
        from unified_layer_poc import assess as assess_mod

        out, _ = self.run_with({
            "D-SPEC": {"patch": None, "failure_class": "unexpected_tool_call"},
        })
        self.assertEqual(out["calls"][0]["failure_class"], "unexpected_tool_call")
        self.assertIsNone(out["candidate_graph"])
        self.assertEqual(out["gate_reason_codes"], [])
        self.assertEqual(out["layer_runs"], [])
        # 无候选 ⇒ 不写 official/ 与 draft/
        self.assertFalse((self.work_dir / "official").exists())
        self.assertFalse((self.work_dir / "draft").exists())
        self.assertFalse((self.work_dir / "release").exists())
        self.assertEqual(out["usage_log_receipts"], [])
        self.assertFalse(out["release_result"]["release_present"])
        self.assertIsNone(out["release_result"]["handoff_path"])
        self.assertIsNone(out["release_result"]["loop_stop_reason"])

    def test_uncompiled_proposition_not_pass(self):
        seed = copy.deepcopy(self.seed)
        seed["protocol"]["layer_gates"] = {"L1": 0.8, "L2": 0.8, "L3": 0.05, "L5": 0.8}
        out, _ = self.run_with({
            "D-SPEC": F.d_spec_patch,
            "D-EVAL": F.d_eval_patch,
            "D-AUTH": F.d_auth_patch,
        }, seed=seed)
        self.assertFalse(out["release_result"]["release_present"])
        if out["assess_results"]:
            self.assertEqual(out["assess_results"][0]["availability"], "not_compiled")
            self.assertIsNone(out["assess_results"][0]["grade"])


class DeterministicEdgesTest(unittest.TestCase):
    def test_edges_added_and_idempotent(self):
        graph = build_full_candidate()
        edge_keys = {(e["from"], e["to"], e["type"]) for e in graph["edges"]}
        expected = {
            ("O-001", "A-001", "selected_as"),
            ("O-002", "A-001", "rejected_in"),
            ("A-001", "DSN-001", "specifies"),
            ("E-001", "R-001", "realizes"),
            ("M-001", "R-001", "verifies"),
            ("A-001", "M-001", "drives"),
            ("O-001", "N-001", "serves"),
        }
        self.assertTrue(expected <= edge_keys)
        rejected = next(e for e in graph["edges"] if e["type"] == "rejected_in")
        self.assertEqual(rejected["note"], "not_selected_by_delegated_policy")
        serves = [e for e in graph["edges"] if e["type"] == "serves"]
        self.assertTrue(all(e["how"] for e in serves))
        # 幂等：再补一次边集合不变
        again = _add_deterministic_edges(graph, option_id="O-001", adr_id="A-001",
                                         choice_id="C-001")
        self.assertEqual(
            len([e for e in again["edges"] if e["type"] == "serves"]),
            len(serves))
        self.assertEqual(len(again["edges"]), len(graph["edges"]))

    def test_post_l5_precheck_positive(self):
        graph = build_full_candidate()
        self.assertEqual(_post_l5_precheck(graph), [])

    def test_post_l5_precheck_negative_matrix(self):
        base = build_full_candidate()

        def without_edge(graph, from_id, to_id, etype):
            clone = copy.deepcopy(graph)
            clone["edges"] = [e for e in clone["edges"]
                              if not (e["from"] == from_id and e["to"] == to_id
                                      and e["type"] == etype)]
            return clone

        cases = {
            "need_without_refines": without_edge(base, "N-001", "R-001", "refines"),
            "req_without_realizes": without_edge(base, "E-001", "R-001", "realizes"),
            "driver_without_premise": without_edge(base, "R-001", "D-001", "derives"),
        }
        for code, graph in cases.items():
            with self.subTest(code=code):
                codes = _post_l5_precheck(graph)
                self.assertTrue(any(c.startswith(code) for c in codes), codes)

        no_serves = copy.deepcopy(base)
        no_serves["edges"] = [e for e in no_serves["edges"] if e["type"] != "serves"]
        self.assertTrue(any(c.startswith("need_without_serves")
                            for c in _post_l5_precheck(no_serves)))

        mismatch = copy.deepcopy(base)
        elem = next(n for n in mismatch["nodes"] if n["id"] == "E-001")
        elem["source_reqs"] = ["R-002"]
        self.assertTrue(any(c.startswith("elem_source_reqs_mismatch")
                            for c in _post_l5_precheck(mismatch)))

        more_negative = copy.deepcopy(base)
        adr = next(n for n in more_negative["nodes"] if n["id"] == "A-001")
        adr["consequences"]["negative"] = ["n1", "n2"]
        self.assertTrue(any(c.startswith("design_mitigations_insufficient")
                            for c in _post_l5_precheck(more_negative)))


class T12QuarantineTest(LoopBase):
    def test_native_chain_inject_failure(self):
        seed = copy.deepcopy(self.seed)
        seed["protocol"]["native_inject_failure"] = "check_handoff"
        out, _ = self.run_with({
            "D-SPEC": F.d_spec_patch,
            "D-EVAL": F.d_eval_patch,
            "D-AUTH": F.d_auth_patch,
        }, seed=seed)
        self.assertFalse(out["release_result"]["release_present"])
        self.assertFalse((self.work_dir / "release").exists())
        self.assertEqual(out["release_result"]["loop_stop_reason"],
                         "publishable_candidate_found")
        quarantine = sorted((self.work_dir / "quarantine").iterdir())
        self.assertTrue(quarantine)
        record = json.loads(
            (quarantine[0] / "QUARANTINE.json").read_text(encoding="utf-8"))
        self.assertTrue(record.get("staging_failure_reason"))
        self.assertTrue(out["native_chain_results"])
        # 物化已发生且 §5.5 条件成立 ⇒ post_materialization_conditions_ok 为真
        self.assertTrue(out["release_result"]["post_materialization_conditions_ok"])

    def test_post_materialization_failure_goes_quarantine(self):
        with mock.patch.object(
                driver, "_post_materialization_check",
                return_value=(False, "post_gate_assess_mismatch", {})):
            out, _ = self.run_with({
                "D-SPEC": F.d_spec_patch,
                "D-EVAL": F.d_eval_patch,
                "D-AUTH": F.d_auth_patch,
            })
        self.assertFalse(out["release_result"]["release_present"])
        self.assertFalse((self.work_dir / "release").exists())
        quarantine = sorted((self.work_dir / "quarantine").iterdir())
        self.assertTrue(quarantine)
        record = json.loads(
            (quarantine[0] / "QUARANTINE.json").read_text(encoding="utf-8"))
        self.assertEqual(record["staging_failure_reason"], "post_gate_assess_mismatch")
        self.assertEqual(record["failed_command"], "post-gate")
        self.assertEqual(out["native_chain_results"], [])
        self.assertEqual(out["release_result"]["loop_stop_reason"],
                         "publishable_candidate_found")

    def test_knowledge_blocked_draft_and_probe_graph(self):
        out, _ = self.run_with({
            "D-SPEC": F.d_spec_patch,
            "D-EVAL": lambda g: eval_patch_variant(g, with_recommendation=False),
            "D-AUTH": F.d_auth_patch,
        })
        self.assertFalse(out["release_result"]["release_present"])
        diagnostics = json.loads(
            (self.work_dir / "draft" / "diagnostics.json").read_text(encoding="utf-8"))
        self.assertTrue(diagnostics["synthetic_selection"])
        self.assertNotEqual(diagnostics["loop_stop_reason"],
                            "publishable_candidate_found")
        official = json.loads(
            (self.work_dir / "official" / "graph.json").read_text(encoding="utf-8"))
        choice = next(n for n in official["nodes"] if n["id"] == "C-001")
        self.assertEqual(choice["status"], "pending")
        self.assertNotIn("chosen", choice)
        adr = next((n for n in official["nodes"] if n["id"] == "A-001"), None)
        if adr is not None:
            self.assertEqual(adr["status"], "proposed")
            self.assertEqual(adr["approved_by"], "self")


if __name__ == "__main__":
    unittest.main()
