#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""输入侧级联：plan 夹具必须绑在**当前设计图**上。

判据出处：`ADR-design-010` 第 5 版 **AC1(b)** 第 ⑤ 项、`ADR-design-012` §5「下游级联分两类」。

⚠️ **为什么需要本文件**（2026-12-14 实测，此前是一个静默面）：
   `plan/validate_plan.py` 判的是 `plan.design_hash == handoff.design_hash` —— 比对对象是
   **已提交的 handoff**，不是图。在 `ADR-design-011` **AC8** 的 stale 窗口（roadmap **BL-6**）内
   `handoff.json` 仍是旧值 ⇒ 那条断言在**纯净树**上必红（实测 `plan/tests` 4 项红），
   而 `design/run_regression.sh` 会先就地重写五份 handoff ⇒ 红被掩盖 = 自证。
   ⇒ 「plan 夹具到底有没有跟着图变」在此之前**没有不依赖 handoff 的判据**。

本层判两件事，都与 handoff 无关：
  ① `plan.design_hash == h(当前图)`，`h` 用 `design/project.py` 的**唯一实现**（不得另写一份，
     也不得挪进 `compiler/` —— ADR-011 AC2/AC6）；
  ② `critical_path.computed_from` 是**字符串**且等于 `plan.design_hash`（形状按 `validate_plan.py`
     的契约；写成列表会让相等判定平凡满足或恒假）。

反例自检在 `PlanBindingSelfTest`：合成数据必须能让判据红（「计数不变 ≠ 判别力不变」的老教训）。
"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
DESIGN = os.path.dirname(HERE)
ROOT = os.path.dirname(DESIGN)
sys.path.insert(0, DESIGN)
from project import h  # noqa: E402  唯一实现，禁止在本文件重写

PLANS = {"case2": os.path.join(ROOT, "plan", "case2", "plan.json"),
         "case4": os.path.join(ROOT, "plan", "case4", "plan.json")}


def graph_hash_of(case):
    with open(os.path.join(DESIGN, case, "graph.json"), encoding="utf-8") as f:
        return h(json.load(f))


def plan_binding_violations(plan, current_graph_hash):
    """纯判定：返回违反「plan 绑定当前图」的说明列表（空 = 合规）。"""
    out = []
    declared = plan.get("design_hash")
    if declared != current_graph_hash:
        out.append(f"design_hash={declared!r} ≠ 当前图的 h(g)={current_graph_hash!r} ⇒ 级联未重算")
    cp = plan.get("critical_path") or {}
    computed = cp.get("computed_from")
    if not isinstance(computed, str):
        out.append(f"critical_path.computed_from 不是字符串（{type(computed).__name__}）⇒ 相等判定会平凡满足或恒假")
    if not computed or computed != declared:
        out.append(f"computed_from={computed!r} ≠ design_hash={declared!r}")
    return out


class PlanBindingTest(unittest.TestCase):
    """真夹具判据（不读 handoff，因此不受 BL-6 窗口影响）。"""

    def test_plan_bound_to_current_graph(self):
        for case, path in PLANS.items():
            with self.subTest(case=case):
                with open(path, encoding="utf-8") as f:
                    plan = json.load(f)
                self.assertEqual([], plan_binding_violations(plan, graph_hash_of(case)))


class PlanBindingSelfTest(unittest.TestCase):
    """反例自检：判据必须能红。"""

    def test_stale_hash_fires(self):
        plan = {"design_hash": "sha256:old", "critical_path": {"computed_from": "sha256:old"}}
        self.assertTrue(plan_binding_violations(plan, "sha256:new"),
                        "design_hash 停在旧值未被判红 ⇒ 级联漏重算检不出来")

    def test_partial_recompute_fires(self):
        plan = {"design_hash": "sha256:new", "critical_path": {"computed_from": "sha256:old"}}
        self.assertTrue(plan_binding_violations(plan, "sha256:new"),
                        "只改 design_hash、computed_from 没跟上 ⇒ 必须红")

    def test_list_shaped_computed_from_fires(self):
        plan = {"design_hash": "sha256:new", "critical_path": {"computed_from": ["sha256:new"]}}
        self.assertTrue(plan_binding_violations(plan, "sha256:new"),
                        "computed_from 写成列表未被判红 ⇒ 相等判定形同虚设")

    def test_blank_computed_from_fires(self):
        plan = {"design_hash": "sha256:new", "critical_path": {"computed_from": ""}}
        self.assertTrue(plan_binding_violations(plan, "sha256:new"), "空串未被判红")

    def test_clean_plan_is_clean(self):
        """阴性对照：合规样本不得误红（否则守卫会被当成噪声绕过）。"""
        plan = {"design_hash": "sha256:x", "critical_path": {"computed_from": "sha256:x"}}
        self.assertEqual([], plan_binding_violations(plan, "sha256:x"))


if __name__ == "__main__":
    unittest.main()
