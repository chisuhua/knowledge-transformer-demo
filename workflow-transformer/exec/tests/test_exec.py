# -*- coding: utf-8 -*-
"""执行域内核测试：WorkOrder / Submission / Verdict / 状态机 / 归档

防常绿：每条不变量都要有一个"故意破坏后必须被拦下"的反例。
"""
import copy
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
EXEC_DIR = os.path.dirname(HERE)
ROOT = os.path.dirname(EXEC_DIR)
sys.path.insert(0, EXEC_DIR)

from exec_kernel import (build_workorder, check_workorder, check_submission, check_verdict,  # noqa: E402
                         transition, archive, Fx)


def fixture(case="case2", wp="WP-004"):
    def j(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    plan = j(os.path.join(ROOT, "plan", case, "plan.json"))
    handoff = j(os.path.join(ROOT, "design", case, "handoff.json"))
    wo = build_workorder(plan, handoff, wp)
    sub = j(os.path.join(EXEC_DIR, case, wp, "submission.json"))
    vd = j(os.path.join(EXEC_DIR, case, wp, "verdict.json"))
    return wo, sub, vd


def msgs(fails):
    return ["%s: %s" % (s, m) for s, m in fails]


class HappyPath(unittest.TestCase):
    def test_workorder_carries_verification(self):
        wo, _, _ = fixture()
        self.assertTrue(wo["criteria"])
        for c in wo["criteria"]:
            self.assertTrue(c["verification"]["method"].strip())
            self.assertTrue(c["verification"]["expected"].strip())
            if c["level"] == "hard":
                self.assertTrue(c["verification"]["executable"])

    def test_full_chain_closed_loop(self):
        wo, sub, vd = fixture()
        self.assertEqual(msgs(check_workorder(wo)[0]), [])
        self.assertEqual(msgs(check_submission(wo, sub)[0]), [])
        self.assertEqual(msgs(check_verdict(wo, sub, vd)[0]), [])
        st = "PLANNED"
        for ev, who in [("start", "executor"), ("submit", "executor"),
                        ("verify", "verifier"), ("archive", "kernel")]:
            st, ok, _ = transition(st, ev, who)
            self.assertTrue(ok, "转移到 %s 失败" % st)
        self.assertEqual(st, "DONE")


class Violations(unittest.TestCase):
    def setUp(self):
        self.wo, self.sub, self.vd = fixture()

    def caught(self, fn, a, b, needle):
        got = msgs(fn(a, b)[0])
        self.assertTrue(any(needle in m for m in got), "期望 %r，实际 %s" % (needle, got))

    def test_E1_criteria_hash_drift(self):
        sub = copy.deepcopy(self.sub)
        sub["criteria_hash"] = "sha256:ffffffff"
        self.caught(check_submission, self.wo, sub, "E1")

    def test_E3_submission_incomplete(self):
        sub = copy.deepcopy(self.sub)
        sub["evidence"] = sub["evidence"][:1]
        self.caught(check_submission, self.wo, sub, "E3")

    def test_E2_verdict_without_evidence(self):
        vd = copy.deepcopy(self.vd)
        vd["results"][0]["evidence_ref"] = ""
        self.caught(check_verdict, self.wo, self.sub, "E2") if False else \
            self.assertTrue(any("E2" in m for m in msgs(check_verdict(self.wo, self.sub, vd)[0])))

    def test_E2_evidence_not_reproducible(self):
        sub = copy.deepcopy(self.sub)
        sub["evidence"][0]["command"] = ""
        self.caught(check_submission, self.wo, sub, "E2")

    def test_derived_conclusion_mismatch(self):
        vd = copy.deepcopy(self.vd)
        vd["results"][0]["conclusion"] = "fail"          # 但 conclusion 仍写 pass
        self.assertTrue(any("结论" in m for m in msgs(check_verdict(self.wo, self.sub, vd)[0])))

    def test_verdict_must_cover_all(self):
        vd = copy.deepcopy(self.vd)
        vd["results"] = vd["results"][:1]
        self.assertTrue(any("E3" in m for m in msgs(check_verdict(self.wo, self.sub, vd)[0])))

    def test_self_verification_rejected(self):
        vd = copy.deepcopy(self.vd)
        vd["verifier"] = self.sub["author"]
        self.assertTrue(any("同源" in m for m in msgs(check_verdict(self.wo, self.sub, vd)[0])))

    def test_E5_executor_cannot_verify(self):
        _, ok, m = transition("SUBMITTED", "verify", "executor")
        self.assertFalse(ok, "实施者不应有权验证")
        self.assertIn("E5", m)

    def test_E4_no_skip_states(self):
        for ev, who in [("verify", "verifier"), ("archive", "kernel")]:
            self.assertFalse(transition("IN_PROGRESS", ev, who)[0] == "VERIFIED")
        self.assertFalse(transition("PLANNED", "submit", "executor")[1])

    def test_E4_no_illegal_rollback(self):
        self.assertFalse(transition("DONE", "start", "executor")[1])
        self.assertFalse(transition("VERIFIED", "submit", "executor")[1])

    def test_reject_loops_to_in_progress(self):
        st, ok, _ = transition("SUBMITTED", "reject", "verifier")
        self.assertTrue(ok)
        self.assertEqual(st, "REJECTED")
        st2, ok2, _ = transition("REJECTED", "start", "executor")
        self.assertTrue(ok2)

    def test_E8_blocked_needs_reason(self):
        vd = copy.deepcopy(self.vd)
        vd["results"][0]["conclusion"] = "blocked"
        vd["results"][0]["note"] = ""
        self.assertTrue(any("E8" in m for m in msgs(check_verdict(self.wo, self.sub, vd)[0])))

    def test_E6_archive_immutable(self):
        d = tempfile.mkdtemp()
        a1 = archive(self.wo, self.sub, self.vd, d)
        self.assertTrue(a1["archive_hash"].startswith("sha256:"))
        bad = copy.deepcopy(self.vd)
        bad["results"][0]["note"] = "事后偷偷改"
        with self.assertRaises(RuntimeError):
            archive(self.wo, self.sub, bad, d)

    def test_E7_effort_recorded(self):
        wo, sub, vd = fixture()
        d = tempfile.mkdtemp()
        p = archive(wo, sub, vd, d)
        self.assertIn("actual_days", p)
        self.assertGreater(p["actual_days"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
