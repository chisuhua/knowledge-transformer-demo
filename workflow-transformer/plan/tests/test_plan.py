#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""实施计划编译器 · 最小内核回归测试

RED 阶段：本文件先于实现存在。
  - CPM（关键路径）单测：算法必须可被独立验证
  - P1–P8 不变量：每条配一个变异反例，变异后必须报指定 FAIL
  - 正例：两个真实设计的计划图必须全绿

运行: python3 -m unittest discover -s plan/tests -v
"""
import copy
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PLAN_DIR = os.path.dirname(HERE)
ROOT = os.path.dirname(PLAN_DIR)
sys.path.insert(0, PLAN_DIR)

CASES = ["case2", "case4"]


def load(case):
    p = os.path.join(PLAN_DIR, case, "plan.json")
    h = os.path.join(ROOT, "design", case, "handoff.json")
    with open(p, encoding="utf-8") as f:
        plan = json.load(f)
    with open(h, encoding="utf-8") as f:
        handoff = json.load(f)
    return plan, handoff


class CPM(unittest.TestCase):
    """关键路径算法：计划里唯一必须自证正确的东西"""

    def setUp(self):
        from cpm import cpm
        self.cpm = cpm

    def test_chain(self):
        wps = {"A": 1, "B": 2, "C": 3}
        deps = {"A": [], "B": ["A"], "C": ["B"]}
        r = self.cpm(wps, deps)
        self.assertEqual(r["duration"], 6)
        self.assertEqual(r["path"], ["A", "B", "C"])

    def test_parallel_branch(self):
        wps = {"A": 1, "B": 2, "C": 3}
        deps = {"A": [], "B": [], "C": ["A", "B"]}
        r = self.cpm(wps, deps)
        self.assertEqual(r["duration"], 5)          # B(2) + C(3)
        self.assertEqual(r["path"], ["B", "C"])

    def test_independent_tasks(self):
        wps = {"A": 5, "B": 3}
        deps = {"A": [], "B": []}
        r = self.cpm(wps, deps)
        self.assertEqual(r["duration"], 5)
        self.assertEqual(r["path"], ["A"])

    def test_cycle_detected(self):
        wps = {"A": 1, "B": 1}
        deps = {"A": ["B"], "B": ["A"]}
        with self.assertRaises(ValueError):
            self.cpm(wps, deps)


class PlanInvariants(unittest.TestCase):

    def setUp(self):
        from validate_plan import check
        self.check = check

    def fails(self, plan, handoff):
        f, o = self.check(plan, handoff)
        return ["%s: %s" % (sec, m) for sec, m in f]

    def assertCaught(self, case, mutate, needle):
        plan, handoff = load(case)
        mutate(plan, handoff)
        got = self.fails(plan, handoff)
        self.assertTrue(any(needle in m for m in got),
                        f"[{case}] 期望命中 {needle!r}，实际 {got}")

    # ---------- 正例 ----------
    def test_positive_all_plans(self):
        for c in CASES:
            with self.subTest(case=c):
                plan, handoff = load(c)
                self.assertEqual(self.fails(plan, handoff), [], f"{c} 计划应全绿")

    # ---------- P1 覆盖性 ----------
    def test_P1_element_without_wp(self):
        self.assertCaught("case2",
                          lambda p, h: p["work_packages"].pop(0), "P1")

    # ---------- P2 依赖闭合 ----------
    def test_P2_dependency_cycle(self):
        def m(p, h):
            first, last = p["work_packages"][0], p["work_packages"][-1]
            first["depends_on"].append(last["id"])
            last["depends_on"].append(first["id"])   # 双向依赖 = 真环
        self.assertCaught("case2", m, "P2")

    def test_P2_dangling_dependency(self):
        def m(p, h):
            p["work_packages"][0]["depends_on"].append("WP-999")
        self.assertCaught("case2", m, "P2")

    # ---------- P3 估算可追溯 ----------
    def test_P3_missing_method(self):
        def m(p, h):
            p["efforts"][0].pop("method")
        self.assertCaught("case2", m, "P3")

    def test_P3_single_point_estimate(self):
        def m(p, h):
            e = p["efforts"][0]
            e["pessimistic"] = e["optimistic"]      # 区间为零 = 假装确定
        self.assertCaught("case2", m, "P3")

    # ---------- P4 容量可行 ----------
    def test_P4_capacity_overrun(self):
        def m(p, h):
            p["capacities"][0]["available_days"] = 1
        self.assertCaught("case2", m, "P4")

    # ---------- P5 关键路径可计算 ----------
    def test_P5_handwritten_critical_path(self):
        def m(p, h):
            p["critical_path"]["path"] = ["WP-001"]
            p["critical_path"]["duration"] = 1.0
        self.assertCaught("case2", m, "P5")

    def test_P5_not_derived_flag(self):
        def m(p, h):
            p["critical_path"]["derived"] = False
        self.assertCaught("case2", m, "P5")

    # ---------- P6 验收锚定 ----------
    def test_P6_fabricated_criterion(self):
        def m(p, h):
            p["work_packages"][0]["completion"][0]["criterion"] = "跑起来不报错"
        self.assertCaught("case2", m, "P6")

    # ---------- P7 风险显式 ----------
    def test_P7_hard_req_without_risk(self):
        def m(p, h):
            p["risks"] = []
            for w in p["work_packages"]:
                w.pop("no_risk_reason", None)
        self.assertCaught("case2", m, "P7")

    # ---------- P8 回传完备 ----------
    def test_P8_feedback_incomplete(self):
        from validate_plan import check_feedback
        bad = {"handoff_id": "D-1", "kind": "infeasible"}
        fails, _ = check_feedback(bad)
        self.assertTrue(fails, "缺 design_hash/element_id/evidence 应被拒")
        good = {"handoff_id": "D-1", "design_hash": "sha256:aa", "element_id": "E-001",
                "kind": "infeasible", "evidence": "压测显示 P99 无法达标"}
        fails2, _ = check_feedback(good)
        self.assertEqual(fails2, [], "完备回传应通过")


if __name__ == "__main__":
    unittest.main(verbosity=2)