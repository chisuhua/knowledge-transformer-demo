"""Task 7 · GatePolicy、状态物化与 staging 原子链（ADR-005 §一–§三；D2、D11）。"""
import copy
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]  # poc/unified-layer-stack
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from unified_layer_poc.assess import StructuredInputError  # noqa: E402
from unified_layer_poc.gate import (  # noqa: E402
    GatePolicy, Materializer, atomic_publish, four_tuple_consistent, quarantine_staging,
)


def _bindings():
    return [
        {"rule_id": "R-1", "scope": {"conditions": [
            {"path": "opt.modality", "equals": "asserted"}]}},
        {"rule_id": "R-2", "scope": {"conditions": []}},
    ]


def _results():
    return [
        {"binding_id": "R-1", "result": "pass", "params_hash": "sha256:" + "a" * 64},
        {"binding_id": "R-2", "result": "pass", "params_hash": "sha256:" + "b" * 64},
    ]


def _make_gate():
    return GatePolicy(
        expected_mandatory_binding_ids=["R-1", "R-2"],
        expected_params_hashes={
            "R-1": "sha256:" + "a" * 64,
            "R-2": "sha256:" + "b" * 64,
        },
        required_propositions=[],
        expected_choice_ids=["C-001"],
    )


def _arch_graph(extra_choice=False):
    nodes = [
        {"id": "C-001", "type": "CHOICE", "question": "arch",
         "options": [{"option_id": "O-001", "label": "a"}, {"option_id": "O-002", "label": "b"}],
         "status": "pending", "recommendation": {"option": "O-001", "reason": "r"}},
        {"id": "O-001", "type": "OPTION", "style": "a"},
        {"id": "O-002", "type": "OPTION", "style": "b"},
        {"id": "A-001", "type": "ADR", "status": "proposed", "approved_by": "self"},
    ]
    if extra_choice:
        nodes.append({"id": "C-002", "type": "CHOICE", "question": "other",
                      "options": [{"option_id": "x", "label": "x"}], "status": "pending"})
    edges = [
        {"from": "O-001", "to": "A-001", "type": "selected_as"},
        {"from": "O-002", "to": "A-001", "type": "rejected_in"},
    ]
    return {"nodes": nodes, "edges": edges}


class GatePolicyTest(unittest.TestCase):
    def setUp(self):
        self.gate = _make_gate()
        self.subject = {"opt": {"modality": "asserted"}}

    def test_missing_duplicate_unknown_error_block(self):
        base = _results()

        def drop_one(rs):
            return [r for r in rs if r["binding_id"] != "R-2"]

        def duplicate_one(rs):
            return rs + [dict(rs[0])]

        def set_unknown(rs):
            out = copy.deepcopy(rs)
            out[0]["result"] = "unknown"
            return out

        def set_error(rs):
            out = copy.deepcopy(rs)
            out[1]["result"] = "error"
            return out

        # 基线（义务全集精确闭合、全 pass、参数哈希吻合）才 allowed
        self.assertTrue(self.gate.allowed(
            option="O-1", constraint_results=base,
            bindings=_bindings(), subject=self.subject))
        for mutate in (drop_one, duplicate_one, set_unknown, set_error):
            self.assertFalse(self.gate.allowed(
                option="O-1", constraint_results=mutate(base),
                bindings=_bindings(), subject=self.subject), mutate.__name__)

        # 伪造参数哈希按硬输入错误阻断
        tampered = copy.deepcopy(base)
        tampered[0]["params_hash"] = "sha256:" + "f" * 64
        self.assertFalse(self.gate.allowed(
            option="O-1", constraint_results=tampered,
            bindings=_bindings(), subject=self.subject))

    def test_fake_not_applicable_blocks(self):
        base = _results()
        self.assertTrue(self.gate.allowed(
            option="O-1", constraint_results=base,
            bindings=_bindings(), subject=self.subject))
        # scope 实际适用，却伪标 not_applicable ⇒ 与重算不符 ⇒ 阻断
        fake = [{"binding_id": "R-1", "applicability": "not_applicable",
                 "scope_hash": "sha256:" + "0" * 64,
                 "reason_code": "scope_condition_not_met"}]
        self.assertFalse(self.gate.allowed(
            option="O-1", constraint_results=base, applicability_results=fake,
            bindings=_bindings(), subject=self.subject))
        # 无 bindings/subject 可重算时不得信任调用方回执 ⇒ fail-closed
        self.assertFalse(self.gate.allowed(
            option="O-1", constraint_results=base, applicability_results=fake))
        # 判别字段缺失 ⇒ unknown（阻断），且不写进 constraint_results
        missing_field = {"opt": {"other": 1}}
        receipts = self.gate.applicability_pass(_bindings(), missing_field)
        r1 = next(r for r in receipts if r["binding_id"] == "R-1")
        self.assertEqual(r1["applicability"], "unknown")
        self.assertEqual(r1["reason_code"], "scope_field_missing")
        self.assertFalse(self.gate.allowed(
            option="O-1", constraint_results=base,
            bindings=_bindings(), subject=missing_field))

    def test_weak_rebuttal_blocks_even_if_supported(self):
        def result(rebuttals):
            return {
                "availability": "compiled", "grade": "supported", "gaps": [],
                "citations": ["c1"], "world_citations": [],
                "selected_base_certificate": {
                    "path": ["p1"], "document_leaves": [{"node_id": "c1"}],
                    "external_leaves": [], "reasoning_steps": [],
                    "path_base": "supported", "applied_caps": [],
                },
                "conflict_witnesses": [],
                "unresolved_rebuttal_count": rebuttals,
                "unresolved_world_conflict_count": 0,
                "trace": {},
            }

        self.assertTrue(self.gate.proposition_lockable(result(0)))
        # 弱反驳降级后 grade 仍为 supported，但计数 > 0 ⇒ 不可锁
        self.assertFalse(self.gate.proposition_lockable(result(1)))
        # 纯外部证书在 require_all_document_leaves_verified 下不得空集恒真
        pure_external = result(0)
        pure_external["selected_base_certificate"]["document_leaves"] = []
        pure_external["selected_base_certificate"]["external_leaves"] = [{"node_id": "w1"}]
        self.assertFalse(self.gate.proposition_lockable(pure_external))

    def test_unique_p7_precheck_rejects_extra_choice(self):
        materializer = Materializer(expected_choice_ids=["C-001"])
        self.staging_entered = materializer.staging_entered
        extra = _arch_graph(extra_choice=True)
        snapshot = copy.deepcopy(extra)
        with self.assertRaises(StructuredInputError) as cm:
            materializer.materialize(graph=extra)
        self.assertEqual(cm.exception.code, "unsupported_choice_set")
        self.assertFalse(materializer.staging_entered)
        self.assertEqual(extra, snapshot)  # 未写任何状态

        good = _arch_graph()
        materialized = materializer.materialize(good)
        self.assertTrue(materializer.staging_entered)
        choice = next(n for n in materialized["nodes"] if n["id"] == "C-001")
        self.assertEqual(choice["chosen"], "O-001")
        self.assertEqual(choice["status"], "defaulted")
        adr = next(n for n in materialized["nodes"] if n["id"] == "A-001")
        self.assertEqual(adr["status"], "accepted")
        self.assertEqual(adr["approved_by"], "self")
        self.assertEqual(next(n for n in good["nodes"] if n["id"] == "C-001")["status"], "pending")
        ok, reasons = four_tuple_consistent(materialized, "C-001", "O-001")
        self.assertTrue(ok, reasons)

        # staging → release 单次原子 rename；quarantine 记录契约
        with tempfile.TemporaryDirectory() as tmp:
            tmpdir = pathlib.Path(tmp)
            staging = tmpdir / "staging"
            staging.mkdir()
            (staging / "release-manifest.json").write_text("{}", encoding="utf-8")
            release = tmpdir / "release"
            published = atomic_publish(staging, release)
            self.assertEqual(published, release)
            self.assertTrue(release.is_dir())
            self.assertFalse(staging.exists())
            with self.assertRaises(StructuredInputError) as cm2:
                atomic_publish(staging, release)
            self.assertEqual(cm2.exception.code, "release_already_exists")

            failed = tmpdir / "failed-staging"
            failed.mkdir()
            (failed / "handoff.json").write_text("{}", encoding="utf-8")
            record = {
                "candidate_attempt_chain_hash": "sha256:" + "c" * 64,
                "loop_stop_reason": "publishable_candidate_found",
                "staging_failure_reason": "check_handoff_nonzero",
                "handoff_publishable": False,
            }
            target = quarantine_staging(failed, tmpdir / "quarantine", record, label="001")
            self.assertEqual(target.name, "failed-staging-001")
            self.assertFalse(failed.exists())
            self.assertTrue((target / "QUARANTINE.json").is_file())
            bad = dict(record, loop_stop_reason="max_attempts_exhausted")
            other = tmpdir / "failed-staging-2"
            other.mkdir()
            with self.assertRaises(StructuredInputError) as cm3:
                quarantine_staging(other, tmpdir / "quarantine", bad, label="002")
            self.assertEqual(cm3.exception.code, "invalid_loop_stop_reason")


if __name__ == "__main__":
    unittest.main()
