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

from materialize import (  # noqa: E402
    PENDING_SENTINEL, backfill, build_skeleton, find_arch_choice,
    materialize_arch_choice, next_choice_id,
)

CASES = ["sample", "case", "case2", "case3", "case4"]


def load(case):
    path = ROOT / "workflow-transformer" / "design" / case / "graph.json"
    return json.loads(path.read_text(encoding="utf-8"))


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


if __name__ == "__main__":
    unittest.main()
