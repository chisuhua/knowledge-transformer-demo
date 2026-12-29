"""AC-A5 / AC-A6 / AC-A11 / T13：发布链、post-materialization、usage 审计与 DTO 对账。"""
from __future__ import annotations

import copy
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

import _driver_fixtures as F  # noqa: E402

from unified_layer_poc.canonical import canonical_json, sha256_ref  # noqa: E402
from unified_layer_poc.driver import _quote_verified, run_one_arm  # noqa: E402
from unified_layer_poc.ul import evaluate_predicate  # noqa: E402


class ReleaseBase(unittest.TestCase):
    def setUp(self):
        self.work_dir = pathlib.Path(tempfile.mkdtemp(prefix="drv-rel-"))
        self.addCleanup(shutil.rmtree, self.work_dir, ignore_errors=True)
        self.bundle, self.view, self.bindings = F.make_bundle_and_view()
        self.seed = F.make_seed_input(
            bundle=self.bundle, view=self.view, store_root=str(self.work_dir / "store"))

    def run_positive(self, seed=None):
        wd = self.work_dir
        port = F.ScriptedPort(wd, F.positive_script())
        return run_one_arm(
            seed_input=seed or self.seed, bundle_view=self.view,
            model_port=port, work_dir=str(wd))


class T13PublishablePathTest(ReleaseBase):
    def test_full_publishable_path(self):
        out = self.run_positive()
        rr = out["release_result"]
        self.assertTrue(rr["release_present"])
        self.assertTrue(out["gate_decision"]["handoff_publishable"])
        self.assertEqual(rr["loop_stop_reason"], "publishable_candidate_found")
        self.assertEqual(rr["handoff_path"], "release/handoff.json")
        self.assertEqual(rr["release_manifest_path"], "release/release-manifest.json")
        self.assertTrue(rr["post_release_check_handoff_ok"])
        self.assertTrue(rr["handoff_schema_check_ok"])
        self.assertTrue(rr["post_materialization_conditions_ok"])
        self.assertTrue(rr["handoff_sha256"].startswith("sha256:"))
        self.assertEqual(len(out["native_chain_results"]), 7)
        self.assertTrue(all(row["exit_code"] == 0 for row in out["native_chain_results"]))
        for row in out["native_chain_results"]:
            self.assertEqual(set(row), {"command", "exit_code", "report_sha256"})
            self.assertTrue(row["report_sha256"].startswith("sha256:"))

        # 发布产物存在
        self.assertTrue((self.work_dir / "release" / "handoff.json").is_file())
        manifest = json.loads(
            (self.work_dir / "release" / "release-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["loop_stop_reason"], "publishable_candidate_found")
        self.assertEqual(manifest["bundle_hash"], self.bundle["bundle_hash"])
        self.assertEqual(manifest["candidate_attempt_chain_hash"],
                         out["attempt_chain"]["candidate_attempt_chain_hash"])
        self.assertTrue(manifest["report_hash"].startswith("sha256:"))

        # official/graph.json 恒为 pre-gate 候选图
        official = json.loads(
            (self.work_dir / "official" / "graph.json").read_text(encoding="utf-8"))
        self.assertEqual(official, out["candidate_graph"])
        choice = next(n for n in official["nodes"] if n["id"] == "C-001")
        self.assertEqual(choice["status"], "pending")
        self.assertNotIn("chosen", choice)
        adr = next(n for n in official["nodes"] if n["id"] == "A-001")
        self.assertEqual(adr["status"], "proposed")
        self.assertEqual(adr["approved_by"], "self")

        # 候选快照（pre-gate 形态）
        snapshot = json.loads(
            (self.work_dir / "derived" / "candidates" / "attempt-0" / "graph.json")
            .read_text(encoding="utf-8"))
        self.assertEqual(snapshot, out["candidate_graph"])

    def test_usage_log_receipts_and_ul2(self):
        out = self.run_positive()
        receipts = out["usage_log_receipts"]
        self.assertEqual(len(receipts), 2)   # pre_gate + post_materialization
        self.assertEqual([r["world_ref"] for r in receipts], ["w1", "w1"])
        self.assertEqual(len({r["usage_id"] for r in receipts}), 2)
        self.assertEqual([r["usage_id"] for r in receipts],
                         sorted(r["usage_id"] for r in receipts))
        for receipt in receipts:
            self.assertEqual(set(receipt["uses"][0]), {"purpose", "result"})
            self.assertTrue(receipt["result_hash"].startswith("sha256:"))
            self.assertTrue(receipt["assessment_input_hash"].startswith("sha256:"))

        ul2 = out["ul2_evidence"]
        self.assertEqual(set(ul2), {
            "expected_view_refs", "rendered_context_refs", "actual_view_refs",
            "render_block_hashes", "request_block_hashes", "referenced_context_ids",
            "content_hash_mismatches", "quote_verified",
        })
        self.assertEqual(ul2["rendered_context_refs"], out["rendered_context_refs"])
        self.assertEqual(ul2["referenced_context_ids"], ["claim:c1", "world:w1"])
        self.assertTrue(ul2["quote_verified"])
        self.assertEqual(ul2["expected_view_refs"],
                         ["claim:c1", "rule:rb1", "rule:rb2", "world:w1"])
        self.assertEqual(ul2["render_block_hashes"], ["block-1"] * 3)
        self.assertEqual(ul2["request_block_hashes"], ["block-1"] * 3)
        self.assertEqual(ul2["content_hash_mismatches"], [])
        verdict = evaluate_predicate("UL2", ul2)
        self.assertTrue(verdict["passed"], verdict)

    def test_attempt_records_structure(self):
        out = self.run_positive()
        chain = out["attempt_chain"]
        self.assertEqual(set(chain), {"records", "candidate_attempt_chain_hash"})
        record = chain["records"][0]
        self.assertEqual(set(record), {
            "attempt_id", "parent_candidate_hash", "feedback_packet_hash",
            "design_candidate_hash", "unresolved_failure_fingerprints",
            "assess_result_hashes", "gate_decision_hash",
            "loop_stop_reason", "parent_attempt_chain_hash",
        })
        self.assertEqual(record["loop_stop_reason"], "publishable_candidate_found")
        self.assertEqual(len(record["assess_result_hashes"]), 1)
        self.assertEqual(record["assess_result_hashes"][0],
                         out["assess_results"][0]["result_hash"])
        self.assertEqual(record["parent_attempt_chain_hash"],
                         sha256_ref(canonical_json({"genesis": "candidate_attempt_chain"})))

    def test_constraint_and_assess_shapes(self):
        out = self.run_positive()
        self.assertEqual([c["binding_id"] for c in out["constraint_results"]],
                         ["rb1", "rb2"])
        self.assertTrue(all(c["result"] == "pass" for c in out["constraint_results"]))
        self.assertEqual(out["assess_results"][0]["proposition_id"], "p1")
        self.assertEqual(out["assess_results"][0]["target_id"], "p1")
        self.assertEqual(out["assess_results"][0]["availability"], "compiled")
        self.assertEqual(out["assess_results"][0]["grade"], "supported")
        for row in out["applicability_results"]:
            self.assertEqual(set(row),
                             {"binding_id", "applicability", "scope_hash", "reason_code"})
            self.assertEqual(row["applicability"], "applicable")
        self.assertEqual(out["gate_decision"]["reason_codes"], [])
        self.assertEqual(out["gate_reason_codes"], [])
        per_choice = out["gate_decision"]["per_choice"]
        self.assertEqual(len(per_choice), 1)
        self.assertTrue(per_choice[0]["allowed"])
        for row in out["layer_runs"]:
            self.assertEqual(set(row), {
                "effective_gate", "status", "objects_added", "residual_chain_hash",
                "layer_norm_report_hash", "failure_code",
            })
            self.assertEqual(row["status"], "completed")
        # 被激活且产出节点的层 objects_added 非空
        for index in (1, 3, 5):
            self.assertTrue(out["layer_runs"][index]["objects_added"], index)

    def test_release_determinism_second_run(self):
        out1 = self.run_positive()
        wd2 = pathlib.Path(tempfile.mkdtemp(prefix="drv-rel2-"))
        self.addCleanup(shutil.rmtree, wd2, ignore_errors=True)
        seed2 = copy.deepcopy(self.seed)
        seed2["protocol"]["store_root"] = str(wd2 / "store")
        port2 = F.ScriptedPort(wd2, F.positive_script())
        out2 = run_one_arm(seed_input=seed2, bundle_view=self.view,
                           model_port=port2, work_dir=str(wd2))
        self.assertEqual(out1["release_result"], out2["release_result"])
        self.assertEqual(out1["assess_results"], out2["assess_results"])
        self.assertEqual(out1["constraint_results"], out2["constraint_results"])
        self.assertEqual(out1["ul2_evidence"], out2["ul2_evidence"])


class UsageIsolationTest(ReleaseBase):
    def test_pre_seeded_foreign_records_do_not_leak(self):
        store_root = self.work_dir / "store"
        from unified_layer_poc.store import Store

        store = Store(store_root, clock=lambda: "2026-01-01T00:00:00Z")
        store.put_if_absent("world_usage_log", "foreign-occurrence", "w-other",
                            uses=[{"purpose": "x", "result": "y"}],
                            assessment_input_hash="sha256:" + "0" * 64,
                            result_hash="sha256:" + "0" * 64)
        out = self.run_positive()
        self.assertEqual(len(out["usage_log_receipts"]), 2)
        self.assertTrue(all(r["world_ref"] == "w1" for r in out["usage_log_receipts"]))

    def test_multi_attempt_receipts_have_attempt_index(self):
        seed = copy.deepcopy(self.seed)
        seed["protocol"]["gate_policy"]["allowed_options_by_choice"] = {"C-001": ["O-001"]}

        def eval_patch_variant(graph, *, option="O-002"):
            body = json.loads(F.d_eval_patch(graph))
            rec = body["update_nodes"][0]["fields"]["recommendation"]
            rec["option"] = option
            return json.dumps(body, ensure_ascii=False)

        port = F.ScriptedPort(self.work_dir, {
            "D-SPEC": F.d_spec_patch,
            "D-EVAL": [lambda g: eval_patch_variant(g, option="O-002"), F.d_eval_patch],
            "D-AUTH": F.d_auth_patch,
        })
        out = run_one_arm(seed_input=seed, bundle_view=self.view,
                          model_port=port, work_dir=str(self.work_dir))
        self.assertTrue(out["release_result"]["release_present"])
        # attempt-0 pre_gate（评估在 L5 之前被门禁拒绝前已执行? 见下）+ attempt-1 pre_gate + post
        self.assertGreaterEqual(len(out["usage_log_receipts"]), 2)
        occurrences = {r["assessment_occurrence_id"] for r in out["usage_log_receipts"]}
        self.assertGreaterEqual(len(occurrences), 2)

    def test_store_root_only_inside_work_dir(self):
        out = self.run_positive()
        self.assertTrue(out["release_result"]["release_present"])
        store_dir = self.work_dir / "store"
        self.assertTrue(store_dir.is_dir())
        self.assertTrue((store_dir / "world_usage_log").is_dir())
        for path in store_dir.rglob("*.json"):
            self.assertTrue(path.resolve().is_relative_to(self.work_dir.resolve()))


class Ul2QuoteTest(ReleaseBase):
    def test_empty_referenced_set_quote_verified_true(self):
        seed = copy.deepcopy(self.seed)
        seed["protocol"]["gate_policy"]["expected_mandatory_binding_ids"] = []
        seed["protocol"]["gate_policy"]["required_propositions"] = []
        out = self.run_positive(seed=seed)
        self.assertTrue(out["release_result"]["release_present"])
        self.assertEqual(out["ul2_evidence"]["referenced_context_ids"], [])
        self.assertTrue(out["ul2_evidence"]["quote_verified"])

    def test_quote_mismatch_quote_verified_false(self):
        bundle, view, bindings = F.make_bundle_and_view()
        view = copy.deepcopy(view)
        for entry in view["world_entries"]:
            entry.pop("quote", None)
        seed = F.make_seed_input(bundle=bundle, view=view,
                                 store_root=str(self.work_dir / "store"))
        port = F.ScriptedPort(self.work_dir, F.positive_script())
        out = run_one_arm(seed_input=seed, bundle_view=view,
                          model_port=port, work_dir=str(self.work_dir))
        self.assertFalse(out["release_result"]["release_present"])
        self.assertFalse(out["ul2_evidence"]["quote_verified"])
        self.assertIn("world:w1", out["ul2_evidence"]["referenced_context_ids"])

    def test_quote_verified_direct(self):
        self.assertTrue(_quote_verified([], self.view, self.bindings))
        self.assertTrue(_quote_verified(["claim:c1", "world:w1"], self.view, self.bindings))
        broken = copy.deepcopy(self.bindings)
        broken[0]["source_ref"]["quote"] = "tampered"
        self.assertFalse(_quote_verified(["claim:c1"], self.view, broken))


if __name__ == "__main__":
    unittest.main()
