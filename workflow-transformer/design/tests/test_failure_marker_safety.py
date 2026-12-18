"""R7：启用前重跑层 2 隐藏标记误伤面评估（上一轮 verifier 登记的前置）。

判据：基于**设计域夹具 + canary 图**，逐角色跑
`project_role_scope → 生产器(produce_failure_items) → filter_failure_items`，
统计「本应可见却被 hidden marker 吞掉」的失败项数 = **0**。

边界结论（登记用）：
- 短 id（< 4）/ 短载荷（< 6）**不成为** hidden marker ⇒ 层 2 对短 id 的隐藏内容拦不住
  （挡 1 遗留边界；启用前已知并接受）。
- 无靶向失败（Schema 根错 / 依赖成环 / 缺边）⇒ 生产器**不产条目** ⇒ 不进 K3
  （D6 显式规则）。
"""
import json
import pathlib
import sys
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(DESIGN))

import failure_items  # noqa: E402
import validate as validate_mod  # noqa: E402
from prompt_projection import filter_failure_items, project_role_scope  # noqa: E402

ALLOWLIST = json.loads((REPO / "compiler" / "domains" / "design"
                         / "role_read_allowlist.json").read_text(encoding="utf-8"))
READ_SCOPES = ALLOWLIST["read_scopes"]
FIXTURE = DESIGN / "case" / "graph.json"


def _fixture_with_canary():
    """设计域夹具 + canary 节点（范围外可选节点载荷）。"""
    graph = json.loads(FIXTURE.read_text(encoding="utf-8"))
    graph["nodes"].append({
        "id": "OPTION-9", "type": "OPTION", "text": "CANARY_OPTION_TEXT",
        "recommendation": "CANARY_REC_TEXT",
    })
    return graph


def _report(items_with_meta):
    rep = validate_mod.Report()
    for section, msg, target, field in items_with_meta:
        rep.fail(section, msg, target=target, field=field)
    return rep


class MarkerSafetyTests(unittest.TestCase):
    def test_visible_failures_are_not_swallowed(self):
        """本应可见的失败项不得被 hidden marker 吞掉（逐角色；经生产器）。"""
        graph = _fixture_with_canary()
        reqs = [n["id"] for n in graph["nodes"] if n["type"] == "REQ"][:3]
        self.assertTrue(reqs)
        items = failure_items.produce_failure_items(
            _report([("I2 依据性", "缺少 realizes 入边", rid, "realizes")
                     for rid in reqs]))
        self.assertTrue(items)
        swallowed = 0
        for role, types in READ_SCOPES.items():
            scope = project_role_scope(role, graph, types)
            expected = sum(1 for it in items
                           if it["target"] in scope["visible_targets"])
            kept = filter_failure_items(
                items, visible_targets=scope["visible_targets"],
                hidden_markers=scope["hidden_markers"])
            self.assertEqual(len(kept), expected, role)
            swallowed += max(0, expected - len(kept))
        self.assertEqual(swallowed, 0, "存在被 hidden marker 吞掉的可见失败项")

    def test_out_of_scope_target_is_filtered_not_swallowed(self):
        """范围外的 target ⇒ 被层 1 过滤（结构性不可见，不是「误伤」）。"""
        graph = _fixture_with_canary()
        scope = project_role_scope("architect", graph, READ_SCOPES["architect"])
        items = failure_items.produce_failure_items(
            _report([("I2 依据性", "缺依据", "NOPE-999", "realizes")]))
        self.assertTrue(items)
        kept = filter_failure_items(items,
                                    visible_targets=scope["visible_targets"],
                                    hidden_markers=scope["hidden_markers"])
        self.assertEqual(kept, ())
        self.assertNotIn("NOPE-999", scope["visible_targets"])

    def test_i7_style_reason_from_hidden_option_payload_conclusion(self):
        """I7 `im.get('why')` 类样本：reason 源自被剥离 OPTION 载荷。

        结论：**应过滤**（非误伤）—— `OPTION.recommendation` 对任何角色都被
        `_project_node` 剥离（仅 CHOICE 对 evaluator 全字段），其值恒为 hidden marker。
        """
        graph = _fixture_with_canary()
        req = next(n["id"] for n in graph["nodes"] if n["type"] == "REQ")
        items = failure_items.produce_failure_items(
            _report([("I7 约束一致性", "IM_WHY: CANARY_REC_TEXT", req,
                      "constrains")]))
        self.assertTrue(items)
        for role, types in READ_SCOPES.items():
            scope = project_role_scope(role, graph, types)
            kept = filter_failure_items(
                items, visible_targets=scope["visible_targets"],
                hidden_markers=scope["hidden_markers"])
            self.assertEqual(kept, (), role)   # 应过滤（隐藏载荷被拦，非误伤）

    def test_hidden_option_payload_is_marker(self):
        """范围外 OPTION 的载荷（长内容）**是** marker ⇒ 隐藏内容被拦住。"""
        graph = _fixture_with_canary()
        scope = project_role_scope("architect", graph, READ_SCOPES["architect"])
        self.assertIn("CANARY_REC_TEXT", scope["hidden_markers"])
        self.assertIn("CANARY_OPTION_TEXT", scope["hidden_markers"])
        self.assertIn("OPTION-9", scope["hidden_markers"])

    def test_short_id_and_short_payload_are_not_markers(self):
        """短 id（< 4）/ 短载荷（< 6）不成为 marker（已知边界：层 2 拦不住）。"""
        graph = _fixture_with_canary()
        graph["nodes"].append({
            "id": "O1", "type": "OPTION", "text": "abcde",
            "recommendation": "SECRET_VALUE_X",
        })
        scope = project_role_scope("architect", graph, READ_SCOPES["architect"])
        self.assertNotIn("O1", scope["hidden_markers"])
        self.assertNotIn("abcde", scope["hidden_markers"])
        self.assertIn("SECRET_VALUE_X", scope["hidden_markers"])   # 长载荷仍是 marker

    def test_untargeted_failures_produce_no_items(self):
        """无靶向失败 ⇒ 生产器不产条目 ⇒ 不进 K3（D6 显式规则）。"""
        rep = validate_mod.Report()
        rep.fail("I3 闭合性", "依赖成环 A -> B")
        self.assertEqual(failure_items.produce_failure_items(rep), ())


if __name__ == "__main__":
    unittest.main()
