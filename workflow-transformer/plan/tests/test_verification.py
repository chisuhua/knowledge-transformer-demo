# -*- coding: utf-8 -*-
"""P9 验证规格：判据必须带"怎么验"，且由计划侧固定，不得留给验证者发明。"""
import json, os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PLAN_DIR = os.path.dirname(HERE)
ROOT = os.path.dirname(PLAN_DIR)
sys.path.insert(0, PLAN_DIR)


def load(case):
    with open(os.path.join(PLAN_DIR, case, "plan.json"), encoding="utf-8") as f:
        plan = json.load(f)
    with open(os.path.join(ROOT, "design", case, "handoff.json"), encoding="utf-8") as f:
        handoff = json.load(f)
    return plan, handoff


class P9(unittest.TestCase):
    def setUp(self):
        from validate_plan import check
        self.check = check

    def test_positive(self):
        for c in ["case2", "case4"]:
            with self.subTest(case=c):
                plan, h = load(c)
                fails = ["%s: %s" % (s, m) for s, m in self.check(plan, h)[0]]
                self.assertEqual(fails, [])

    def _caught(self, case, mutate, needle):
        plan, h = load(case)
        mutate(plan)
        got = ["%s: %s" % (s, m) for s, m in self.check(plan, h)[0]]
        self.assertTrue(any(needle in m for m in got), "期望 %r，实际 %s" % (needle, got))

    def test_missing_verification(self):
        self._caught("case2", lambda p: p.pop("verifications"), "P9")

    def test_criterion_without_method(self):
        def m(p):
            p["verifications"][0]["method"] = ""
        self._caught("case2", m, "没有验证方法")

    def test_hard_criterion_must_be_executable(self):
        def m(p):
            for v in p["verifications"]:
                v["executable"] = False
        self._caught("case2", m, "硬判据必须可执行验证")

    def test_method_without_expected(self):
        def m(p):
            p["verifications"][0]["expected"] = ""
        self._caught("case2", m, "没有预期结果")


if __name__ == "__main__":
    unittest.main(verbosity=2)
