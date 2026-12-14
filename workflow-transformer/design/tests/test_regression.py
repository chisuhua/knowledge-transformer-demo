#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""设计编译器 · 多领域回归测试集

两类测试，缺一不可：
  POSITIVE  五个领域案例必须全绿        —— 防止模型过严把真实需求拒掉
  NEGATIVE  每个不变量配一个变异反例    —— 防止"常绿"：检查必须真的会拦截

NEGATIVE 的判定方式是：变异后必须出现指定 FAIL 文案。
若变异后仍然通过，说明该检查是空的 —— 测试失败。

运行: python3 -m unittest discover -s design/tests -v
"""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
DESIGN = os.path.dirname(HERE)
ROOT = os.path.dirname(DESIGN)
sys.path.insert(0, DESIGN)
from validate import validate  # noqa: E402
from project import find_arch_choice  # noqa: E402

CASES = ["sample", "case", "case2", "case3", "case4"]


def gpath(c):
    return os.path.join(DESIGN, c, "graph.json")


def load(c):
    with open(gpath(c), encoding="utf-8") as f:
        return json.load(f)


def node(g, i):
    return next(n for n in g["nodes"] if n["id"] == i)


def arch_choice(g):
    """满足**定义 D**（P7）的架构选型题；识别式取**产品实现**，不在测试里复述一份。

    返回 None 表示「没有载体」或「多于一道载体」（两种都要判红，故不取第一个）。
    """
    hits = find_arch_choice(g)
    return hits[0] if len(hits) == 1 else None


def drop_edge(g, **kw):
    g["edges"] = [e for e in g["edges"] if not all(e.get(k) == v for k, v in kw.items())]


def run_graph(g):
    fd, p = tempfile.mkstemp(suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(g, f, ensure_ascii=False)
    try:
        return validate(p)
    finally:
        os.unlink(p)


def fails(rep):
    return [m for lvl, sec, m in rep.items if lvl == "FAIL"]


class Positive(unittest.TestCase):
    """真实需求必须能通过 —— 模型不能严到把正常案例拒掉"""

    def test_all_cases_validate_clean(self):
        for c in CASES:
            with self.subTest(case=c):
                self.assertEqual(fails(run_graph(load(c))), [], f"{c} 应全绿")

    def test_all_cases_pipeline(self):
        """AC-A2 / ADR-003 **AC7′**：五案例的 DecisionMatrix 投影**成功**，
        且推荐取自**架构选型载体**（ADR-010 物化后的同空间载体）。

        ⚠️ 载体由 change `design-adr010-carrier` 物化（ADR-010 §1）⇒ 投影不再
        fail-closed，本条由「预期 fail-closed」翻转为「投影成功」。
        断言对象是**产物内容**：DM 的 `recommendation.option` == 载体的
        `recommendation.option`，`top3_regrets` == 被推荐 OPTION 的 `costs` 前 3 项
        （不足 3 条取全部、**无套话**）。
        「无载体 ⇒ 中止且零写出」那条判据由 `test_projection.py` 的**合成图**承载。
        台账类脚本不读 artifact，仍照常跑。
        """
        env = dict(os.environ, PROJECT_CLOCK="1970-01-01T00:00:00Z")
        for c in CASES:
            # 沙箱：投影与台账都**就地写盘**（ADR-011 §4）⇒ 在临时副本上跑。
            with self.subTest(case=c), tempfile.TemporaryDirectory() as tmp:
                work = os.path.join(tmp, c)
                os.makedirs(work)
                graph = os.path.join(work, "graph.json")
                shutil.copy(gpath(c), graph)

                r = subprocess.run([sys.executable, os.path.join(DESIGN, "project.py"), graph],
                                   capture_output=True, text=True, cwd=ROOT, env=env)
                self.assertEqual(0, r.returncode,
                                 f"{c}: 载体落地后投影必须成功\n{r.stderr[-800:]}")
                dm_path = os.path.join(work, "artifacts", "decision-matrix.json")
                self.assertTrue(os.path.exists(dm_path), f"{c}: 投影成功必须写出 decision-matrix")
                with open(dm_path, encoding="utf-8") as f:
                    dm = json.load(f)

                g = load(c)
                carrier = arch_choice(g)
                self.assertIsNotNone(carrier, f"{c}: 夹具必须恰有一道满足定义 D 的架构选型题")
                rec = dm["recommendation"]
                self.assertEqual(carrier["recommendation"]["option"], rec["option"],
                                 f"{c}: DM 的推荐必须取自载体，不得由投影器自行发明")
                opt = node(g, rec["option"])
                self.assertEqual(opt["costs"][:3], rec["top3_regrets"],
                                 f"{c}: top3_regrets 必须是**被推荐候选**的 costs 前 3 项")

                for script in ["ledger.py", "check_ledgers.py"]:
                    r2 = subprocess.run([sys.executable, os.path.join(DESIGN, script), graph],
                                        capture_output=True, text=True, cwd=ROOT, env=env)
                    self.assertEqual(r2.returncode, 0,
                                     f"{c}/{script} 失败:\n{r2.stdout[-800:]}{r2.stderr[-400:]}")


class Negative(unittest.TestCase):
    """每个检查都要有一个能把它打红的反例"""

    def assertCaught(self, case, mutate, needle):
        g = load(case)
        mutate(g)
        got = fails(run_graph(g))
        self.assertTrue(any(needle in m for m in got),
                        f"[{case}] 期望命中 {needle!r}，实际 FAIL={got}")

    # ---------- 既有不变量 ----------
    def test_I1_uncovered_req(self):
        self.assertCaught("case", lambda g: drop_edge(g, type="realizes", to="R-004"),
                          "没有任何 ELEM 承载")

    def test_I2_forgotten_consequence(self):
        def m(g):
            node(g, "DSN-001")["mitigations"] = node(g, "DSN-001")["mitigations"][:1]
        self.assertCaught("case", m, "条负面后果")

    def test_I2_orphan_option(self):
        self.assertCaught("case", lambda g: drop_edge(g, type="rejected_in", **{"from": "O-003"}),
                          "既未被选中也未被否掉")

    def test_I3_dependency_cycle(self):
        self.assertCaught("case", lambda g: g["edges"].append(
            {"from": "E-003", "to": "E-002", "type": "depends_on"}), "依赖成环")

    def test_I3_unconsumed_interface(self):
        self.assertCaught("case", lambda g: drop_edge(g, type="consumes", to="E-007"),
                          "没有任何 ELEM 消费")

    def test_I4_unsourced_driver(self):
        self.assertCaught("case", lambda g: drop_edge(g, type="derives", to="D-004"),
                          "无法上溯")

    def test_I5_pending_choice(self):
        def m(g):
            n = node(g, "C-001"); n["status"] = "pending"; n.pop("chosen", None)
        self.assertCaught("case", m, "仍为 pending")

    def test_I6_unserved_need(self):
        self.assertCaught("case", lambda g: drop_edge(g, type="serves", to="N-004"),
                          "没有任何候选方案承接")

    def test_I7_silent_undermine(self):
        self.assertCaught("case", lambda g: drop_edge(g, type="relaxes"), "会削弱硬需求")

    def test_voice_span_forgery(self):
        self.assertCaught("case", lambda g: node(g, "V-001").__setitem__("span", [0, 3]),
                          "span 截出的是")

    def test_stated_need_without_voice(self):
        self.assertCaught("case", lambda g: drop_edge(g, type="expresses", to="N-003"),
                          "没有任何原话支撑")

    def test_edge_property_enforced(self):
        def m(g):
            for e in g["edges"]:
                if e["type"] == "serves":
                    e.pop("how", None); break
        self.assertCaught("case", m, "'how' is a required property")

    # ---------- 新增不变量（本轮实现目标） ----------
    def test_I8_ext_needs_citation(self):
        self.assertCaught("case3", lambda g: node(g, "EXT-001").__setitem__("citation", ""),
                          "外部约束必须有出处")

    def test_I8_ext_cannot_be_relaxed(self):
        def m(g):
            g["edges"].append({"from": "ADR-001", "to": "R-004", "type": "relaxes",
                               "note": "试图放宽医嘱约束"})
        self.assertCaught("case3", m, "外部约束不可放宽")

    def test_I9_subject_must_exist(self):
        self.assertCaught("case3", lambda g: node(g, "N-001").__setitem__("subject", "SH-999"),
                          "指向不存在的主体")

    def test_I9_cannot_speak_for_non_expressing(self):
        self.assertCaught("case2", lambda g: node(g, "N-002").__setitem__("origin", "stated"),
                          "无法表达")

    def test_I9_proxy_choice_needs_note(self):
        self.assertCaught("case3", lambda g: node(g, "C-001").__setitem__("proxy_note", ""),
                          "替他人决定")

    def test_I10_unverifiable_needs_proxy(self):
        def m(g):
            node(g, "D-004")["measurement"]["proxy"] = ""
        self.assertCaught("case3", m, "必须给出代理指标")

    def test_I10_inferred_cannot_be_high_confidence(self):
        self.assertCaught("case2", lambda g: node(g, "N-007").__setitem__("confidence", "high"),
                          "推断不得标为高置信")

    def test_I11_provenance_blank_value(self):
        """schema 管字段缺失，I11 管字段置空 —— 两层都要有效"""
        self.assertCaught("case3", lambda g: node(g, "E-006")["provenance"].__setitem__("license", ""),
                          "provenance 缺少")

    def test_I11_provenance_missing_key(self):
        self.assertCaught("case3", lambda g: node(g, "E-006")["provenance"].pop("license"),
                          "is not valid under any of the given schemas")

    def test_proxy_stated_must_have_other_speaker(self):
        self.assertCaught("case2", lambda g: node(g, "N-002").__setitem__("origin", "stated"),
                          "应为 proxy_stated")


class Contract(unittest.TestCase):
    """设计编译器 → 实施计划编译器 的接口契约（J1–J7）"""

    def setUp(self):
        sys.path.insert(0, DESIGN)
        from check_handoff import check as handoff_check
        self.check = handoff_check

    def _mutate_and_check(self, case, mutate):
        import handoff
        g = load(case)
        rec = handoff.export(gpath(case))
        mutate(rec)
        fd, p = tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False)
        try:
            return self.check(gpath(case), p)
        finally:
            os.unlink(p)

    def test_positive_all_cases_handoff_valid(self):
        for c in CASES:
            with self.subTest(case=c):
                import handoff
                rec = handoff.export(gpath(c))
                # 沙箱：handoff 落临时文件并经 `check(…, handoff_path)` 显式传入，
                # **不**写进工作树（ADR-011 §4：回归不得就地写盘）。
                fd, hp = tempfile.mkstemp(suffix=".json")
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump(rec, f, ensure_ascii=False)
                try:
                    fails, _ = self.check(gpath(c), hp)
                finally:
                    os.unlink(hp)
                self.assertEqual(fails, [], f"{c} handoff 应通过 J1–J7")

    def assertRejected(self, case, mutate, needle):
        fails, _ = self._mutate_and_check(case, mutate)
        msgs = [m for _, m in fails]
        self.assertTrue(any(needle in m for m in msgs),
                        f"期望命中 {needle!r}，实际 {msgs}")

    def test_J1_element_drift(self):
        self.assertRejected("case", lambda r: r["elements"].pop(), "J1 元素集合与源图一致")

    def test_J2_element_without_acceptance(self):
        self.assertRejected("case", lambda r: r["acceptance"].pop(), "J2")

    def test_J3_dangling_interface(self):
        self.assertRejected("case", lambda r: r["interfaces"][0].__setitem__("consumer", "E-999"),
                            "J3 接口端点悬空")

    def test_J4_hash_mismatch(self):
        self.assertRejected("case", lambda r: r.__setitem__("design_hash", "sha256:deadbeef"),
                            "J4 design_hash")

    def test_J5_claims_to_provide_schedule(self):
        self.assertRejected("case", lambda r: r["excluded"].__setitem__("schedule", "provided"),
                            "J5")

    def test_J6_feedback_missing_element(self):
        def m(r):
            r["feedback"]["required_fields"] = ["handoff_id", "design_hash"]
        self.assertRejected("case", m, "J6")

    def test_J7_schedule_leak(self):
        """schema 挡住未知字段，J7 负责在契约扩展后仍能发现排期语义泄漏"""
        from check_handoff import leaks
        self.assertTrue(leaks({"elements": [{"duration_days": 3}]}),
                        "J7 应识别 duration_days")
        self.assertTrue(leaks({"x": [{"assignee": "张三"}]}), "J7 应识别 assignee")
        self.assertFalse(leaks({"elements": [{"id": "E-001", "kind": "component"}]}),
                         "正常字段不应误报")


class LedgerGuards(unittest.TestCase):
    """针对最初那个 bug 的回归守卫：法规不能被写成「我的假设」"""

    def test_external_constraint_not_an_assumption(self):
        for c in ["case2", "case3", "case4"]:
            with self.subTest(case=c):
                with open(os.path.join(DESIGN, c, "台账-需求.md"), encoding="utf-8") as f:
                    txt = f.read()
                seg = txt.split("## 4. 我替你做的假设")[-1].split("## 4b")[0]
                g = load(c)
                for x in [n for n in g["nodes"] if n["type"] == "EXT"]:
                    self.assertIn(x["id"], txt, "外部约束必须对用户可见")
                    self.assertNotIn(x["id"], seg, "外部约束不得出现在假设清单里")

    def test_proxy_decision_shows_principal(self):
        with open(os.path.join(DESIGN, "case3", "台账-决策.md"), encoding="utf-8") as f:
            txt = f.read()
        self.assertIn("代", txt, "代他人决策必须标明委托关系")
        self.assertIn("依据", txt, "代他人决策必须给出依据")


if __name__ == "__main__":
    unittest.main(verbosity=2)
