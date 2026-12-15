"""ADR-design-010 §2 的派生规则：**45 个黄金值**的逐字节判据。

⚠️ 这份断言是 change `design-adr010-carrier` 至今**没有**的载体：那些
`difference` / `label` / `consequence` 之前是**手写**值（ADR-010 AC5 明写
「本 change 阶段只有人工核对，不得据此声称已机器验证」）⇒ 本文件把人工核对
换成机器断言。

黄金样例的计数口径（ADR-010 §2 的「黄金样例」行）：五份主夹具的
**15 个 `difference` + 15 个 `label` + 15 个 `consequence`** = **45**。

用法：``python3 -m unittest discover -s workflow-transformer/design/tests -p "test_derive.py"``
"""
import json
import pathlib
import sys
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(DESIGN))

from derive import (  # noqa: E402
    MissingOptionCosts, derive_consequence, derive_difference, derive_label,
)
import project as project_mod  # noqa: E402  （P7 的**唯一实现**；见 design.md §2）

CASES = ["sample", "case", "case2", "case3", "case4"]


def load(case):
    path = ROOT / "workflow-transformer" / "design" / case / "graph.json"
    return json.loads(path.read_text(encoding="utf-8"))


def arch_pairs(graph):
    """(OPTION 节点, CHOICE 里的选项行) —— 只取**架构选型题**的候选。

    ⚠️ 架构选型题的判定 = **P7 的唯一实现**（`project.find_arch_choice`；定义 D 见真源
    `docs/architecture/design-e2e-predicates.md` §8）⇒ 本函数**不复述**判定口径。

    ⚠️ **旧实现在此持有一份行级副本**（「任一命中即认」且**缺 `len ≥ 2`**）⇒ 与真源口径
    不一致（同一张图上可能与投影侧选出不同的题）⇒ 已改为转调唯一实现。
    """
    opts = {n["id"]: n for n in graph["nodes"] if n.get("type") == "OPTION"}
    for c in project_mod.find_arch_choice(graph):
        for row in c.get("options", []):
            if row.get("option_id") in opts:
                yield c, opts[row["option_id"]], row


class DeriveGoldenTest(unittest.TestCase):
    """45 个黄金值逐字节相等（ADR-010 AC5）。"""

    def test_45_golden_values(self):
        checked = 0
        for case in CASES:
            graph = load(case)
            opts = {n["id"]: n for n in graph["nodes"] if n.get("type") == "OPTION"}
            for c in graph["nodes"]:
                if c.get("type") != "CHOICE":
                    continue
                rec = opts.get((c.get("recommendation") or {}).get("option"))
                if rec is None:
                    continue
                for row in c.get("options", []):
                    opt = opts.get(row.get("option_id"))
                    if opt is None:
                        continue
                    self.assertEqual(row["label"], derive_label(opt), f"{case}/{row['option_id']} label")
                    self.assertEqual(row["consequence"], derive_consequence(opt), f"{case}/{row['option_id']} consequence")
                    self.assertEqual(row["difference"], derive_difference(opt, rec), f"{case}/{row['option_id']} difference")
                    checked += 3
        self.assertEqual(45, checked, "黄金样例应为 15×3 = 45 个值")

    def test_golden_count_is_not_vacuous(self):
        """反向自检：黄金集非空（否则上面那条恒真）。"""
        rows = [r for case in CASES for _c, _o, r in arch_pairs(load(case))]
        self.assertEqual(15, len(rows))

    def test_declaration_order_does_not_change_output(self):
        """AC5：同一组图，元素**声明顺序不同** ⇒ 规范化后输出相同。"""
        graph = load("sample")
        opts = {n["id"]: n for n in graph["nodes"] if n.get("type") == "OPTION"}
        rec = opts["O-001"]
        opt = opts["O-002"]
        shuffled = dict(opt)
        shuffled["decomposition"] = list(reversed(opt["decomposition"]))
        shuffled["mechanisms"] = list(reversed(opt["mechanisms"]))
        self.assertEqual(derive_difference(opt, rec), derive_difference(shuffled, rec))

    def test_recommendation_row_is_whole_value(self):
        """§2 ⑤：相对推荐项自身输出整值，不附任何分段。"""
        graph = load("sample")
        opts = {n["id"]: n for n in graph["nodes"] if n.get("type") == "OPTION"}
        self.assertEqual("基准项(推荐)", derive_difference(opts["O-001"], opts["O-001"]))

    def test_empty_dimension_still_emits_segment(self):
        """§2 ① / ④：某维度无差异仍输出 `+[] -[]`（不得省略）。"""
        graph = load("case4")
        opts = {n["id"]: n for n in graph["nodes"] if n.get("type") == "OPTION"}
        out = derive_difference(opts["O-003"], opts["O-002"])
        self.assertIn("Δdecomposition: +[] -[quota]", out)

    def test_missing_costs_raises(self):
        """§2：`costs` 为空 ⇒ `MISSING_OPTION_COSTS`（不得降级为 WARN）。"""
        with self.assertRaises(MissingOptionCosts) as ctx:
            derive_consequence({"id": "O-999", "costs": []})
        self.assertEqual("MISSING_OPTION_COSTS", ctx.exception.code)


if __name__ == "__main__":
    unittest.main()
