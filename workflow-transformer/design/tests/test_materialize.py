"""架构选型题物化（ADR-design-010 §1 的 ① 与 ③）的可执行判据。

⚠️ 物化**不得**改写夹具（change `design-adr010-carrier` 的 AC1(b) 把提交路径集
钉死为五份主夹具 + 2 份 plan 夹具 + `SHA256SUMS`）⇒ 本文件只读夹具、物化到
内存副本，再逐字节比对。

用法：``python3 -m unittest discover -s workflow-transformer/design/tests -p "test_materialize.py"``
"""
import json
import pathlib
import sys
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(DESIGN))

import project as project_mod  # noqa: E402  （P7 的**唯一实现**；见 design.md §2）
from materialize import (  # noqa: E402
    PENDING_SENTINEL, backfill, build_skeleton, find_arch_choice,
    materialize_arch_choice, next_choice_id,
)

CASES = ["sample", "case", "case2", "case3", "case4"]


def load(case):
    path = ROOT / "workflow-transformer" / "design" / case / "graph.json"
    return json.loads(path.read_text(encoding="utf-8"))


def synthetic_graph(option_ids, choice_option_ids, choice_id="C-900"):
    """合成图：若干 `OPTION` 节点 + 一道 `CHOICE`（其 options 指向给定 option_id）。

    ⚠️ **只用于判定口径的反例**（不落盘、不进夹具）：change `design-adr010-carrier`
    的 AC1(b) 把夹具提交路径集钉死 ⇒ 反例只能合成。
    """
    nodes = [{"id": oid, "type": "OPTION"} for oid in option_ids]
    nodes.append({
        "id": choice_id,
        "type": "CHOICE",
        "options": [{"option_id": oid} for oid in choice_option_ids],
    })
    return {"nodes": nodes}


class MaterializeTest(unittest.TestCase):
    def test_skeleton_writes_sentinel(self):
        """① 之后：`difference` 是哨兵占位串（表示尚未派生完成）。"""
        g = build_skeleton(load("sample"))
        node = find_arch_choice(g)
        self.assertTrue(all(row["difference"] == PENDING_SENTINEL for row in node["options"]))

    def test_backfill_replaces_sentinel(self):
        """③ 之后：哨兵消失，全部 `difference` 有终值。"""
        g = materialize_arch_choice(load("sample"), phase="final")
        node = find_arch_choice(g)
        self.assertFalse(any(row["difference"] == PENDING_SENTINEL for row in node["options"]))
        self.assertEqual(node["recommendation"]["option"], node["default_if_silent"])

    def test_materialized_matches_fixture_bytewise(self):
        """物化结果与五份夹具里的架构选型题逐字节一致。"""
        for case in CASES:
            graph = load(case)
            node = find_arch_choice(graph)
            out = find_arch_choice(materialize_arch_choice(graph, phase="final"))
            self.assertEqual(node["id"], out["id"], case)
            self.assertEqual(node["default_if_silent"], out["default_if_silent"], case)
            self.assertEqual(
                [(r["option_id"], r["label"], r["consequence"], r["difference"]) for r in node["options"]],
                [(r["option_id"], r["label"], r["consequence"], r["difference"]) for r in out["options"]],
                case,
            )

    def test_materialize_does_not_touch_input(self):
        """物化是**纯函数**：不改调用方的图。"""
        graph = load("case")
        before = json.dumps(graph, ensure_ascii=False, sort_keys=True)
        materialize_arch_choice(graph, phase="final")
        self.assertEqual(before, json.dumps(graph, ensure_ascii=False, sort_keys=True))

    def test_next_choice_id_never_c000(self):
        """`id` 从 `C-001` 起取最小未占用号（**不得 C-000**）。"""
        graph = {"nodes": [{"id": "C-001", "type": "REQ"}]}
        self.assertEqual("C-002", next_choice_id(graph))
        self.assertEqual("C-001", next_choice_id({"nodes": []}))

    def test_backfill_is_idempotent(self):
        """重评时 ③ 必须**全量重抄** ⇒ 重复执行结果不变。"""
        g = materialize_arch_choice(load("case2"), phase="final")
        once = json.dumps(find_arch_choice(g), ensure_ascii=False, sort_keys=True)
        twice = json.dumps(find_arch_choice(backfill(g)), ensure_ascii=False, sort_keys=True)
        self.assertEqual(once, twice)


class P7SingleImplTest(unittest.TestCase):
    """**P7（架构选型题识别）的判定口径反例**（change `design-p7-single-impl` AC-P0-3）。

    真源：`docs/architecture/design-e2e-predicates.md` §8 定义 D ——
    `is_arch_choice(c) ⇔ len(c.options) ≥ 2 且 ∀o ∈ c.options: o.option_id ∈ OPTION.id 集合`

    ⚠️ 这三条**在旧实现下会红**（旧口径 = 任一命中 `any`、且缺 `len ≥ 2`）⇒ 夹具有判别力。
    """

    #: (说明, 图内 OPTION.id 集合, CHOICE.options 指向的 option_id 列表, 是否满足定义 D)
    CASES = [
        ("len=1 且命中 ⇒ 不满足 D（缺 len ≥ 2 半边）", ["O-001"], ["O-001"], False),
        ("len=2 一中一不中 ⇒ 不满足 D（∀ 半边不成立）", ["O-001"], ["O-001", "O-999"], False),
        ("len=2 全命中 ⇒ 满足 D", ["O-001", "O-002"], ["O-001", "O-002"], True),
    ]

    def test_project_and_materialize_agree_on_p7(self):
        """**两侧判定必须一致**（真源要求「三者共用同一实现」）。"""
        for label, option_ids, choice_options, satisfied in self.CASES:
            graph = synthetic_graph(option_ids, choice_options)
            proj = project_mod.find_arch_choice(graph)
            mat = find_arch_choice(graph)
            self.assertEqual(bool(proj), satisfied, f"project 侧：{label}")
            self.assertEqual(mat is not None, satisfied, f"materialize 侧：{label}")
            # 两侧对「同一张图」的结论必须一致（materialize 转调 project ⇒ 必然一致；
            # 一旦有人把 materialize 改回本地实现，这条立刻红）
            self.assertEqual(mat["id"] if mat else None,
                             proj[0]["id"] if proj else None, label)

    def test_partial_hit_is_not_an_arch_choice(self):
        """回归钉子：`options` 长度 2 但只命中一个 ⇒ **不是**架构选型题（旧口径会误认）。"""
        graph = synthetic_graph(["O-001"], ["O-001", "O-999"])
        self.assertEqual([], project_mod.find_arch_choice(graph))
        self.assertIsNone(find_arch_choice(graph))

    def test_single_option_is_not_an_arch_choice(self):
        """回归钉子：`options` 长度 1 即使命中 ⇒ **不是**架构选型题（旧口径会误认）。"""
        graph = synthetic_graph(["O-001"], ["O-001"])
        self.assertEqual([], project_mod.find_arch_choice(graph))
        self.assertIsNone(find_arch_choice(graph))


if __name__ == "__main__":
    unittest.main()
