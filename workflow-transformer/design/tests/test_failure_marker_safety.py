"""R7：启用前重跑层 2 隐藏标记误伤面评估（上一轮 verifier 登记的前置）。

判据：逐角色跑 `project_role_scope → 生产器 → filter_failure_items`，统计
「本应可见却被 hidden marker 吞掉」的失败项数 = **0**。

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
from prompt_projection import filter_failure_items, project_role_scope  # noqa: E402

ALLOWLIST = json.loads((REPO / "compiler" / "domains" / "design"
                         / "role_read_allowlist.json").read_text(encoding="utf-8"))
READ_SCOPES = ALLOWLIST["read_scopes"]

GRAPH = {
    "nodes": [
        {"id": "REQ-001", "type": "REQ", "text": "must do X"},
        {"id": "OPTION-9", "type": "OPTION", "text": "CANARY_OPTION_TEXT",
         "recommendation": "CANARY_REC_TEXT"},
    ]
}

VISIBLE_ITEM = {"code": "I2_GROUNDING", "target": "REQ-001",
                "field": "realizes", "reason": "缺少 realizes 入边"}


class MarkerSafetyTests(unittest.TestCase):
    def test_visible_failures_are_not_swallowed(self):
        """本应可见的失败项不得被 hidden marker 吞掉（逐角色）。"""
        swallowed = 0
        for role, types in READ_SCOPES.items():
            scope = project_role_scope(role, GRAPH, types)
            kept = filter_failure_items((VISIBLE_ITEM,), visible_targets=scope["visible_targets"],
                                        hidden_markers=scope["hidden_markers"])
            expected = 1 if "REQ-001" in scope["visible_targets"] else 0
            self.assertEqual(len(kept), expected, role)
            swallowed += max(0, expected - len(kept))
        self.assertEqual(swallowed, 0, "存在被 hidden marker 吞掉的可见失败项")

    def test_out_of_scope_target_is_filtered_not_swallowed(self):
        """范围外的 target ⇒ 被层 1 过滤（结构性不可见，不是「误伤」）。"""
        scope = project_role_scope("architect", GRAPH, READ_SCOPES["architect"])
        items = ({"code": "I2_GROUNDING", "target": "NOPE-999",
                  "field": "realizes", "reason": "缺依据"},)
        kept = filter_failure_items(items, visible_targets=scope["visible_targets"],
                                    hidden_markers=scope["hidden_markers"])
        self.assertEqual(kept, ())

    def test_i7_style_reason_is_not_swallowed(self):
        """I7 的 reason 源自被剥离的 OPTION 载荷（im.get('why')）⇒ 显式结论：不被误伤。"""
        scope = project_role_scope("architect", GRAPH, READ_SCOPES["architect"])
        items = ({"code": "I7_CONSTRAINT", "target": "REQ-001",
                  "field": "constrains", "reason": "IM_WHY_MARKER"},)
        kept = filter_failure_items(items, visible_targets=scope["visible_targets"],
                                    hidden_markers=scope["hidden_markers"])
        self.assertEqual(len(kept), 1)

    def test_hidden_option_payload_is_marker(self):
        """范围外 OPTION 的载荷（长内容）**是** marker ⇒ 隐藏内容被拦住。"""
        scope = project_role_scope("architect", GRAPH, READ_SCOPES["architect"])
        self.assertIn("CANARY_REC_TEXT", scope["hidden_markers"])
        self.assertIn("OPTION-9", scope["hidden_markers"])

    def test_short_id_is_not_a_marker(self):
        """短 id（< 4）不成为 marker（已知边界：层 2 拦不住短 id 的隐藏内容）。"""
        graph = {"nodes": [
            {"id": "REQ-001", "type": "REQ", "text": "must do X"},
            {"id": "O1", "type": "OPTION", "text": "hidden", "recommendation": "SECRET_VALUE_X"},
        ]}
        scope = project_role_scope("architect", graph, READ_SCOPES["architect"])
        self.assertNotIn("O1", scope["hidden_markers"])
        self.assertIn("SECRET_VALUE_X", scope["hidden_markers"])   # 长载荷仍是 marker

    def test_untargeted_failures_produce_no_items(self):
        """无靶向失败 ⇒ 生产器不产条目 ⇒ 不进 K3（D6 显式规则）。"""
        rep = {"items": [("FAIL", "I3 闭合性", "依赖成环 A -> B")], "details": {}}
        self.assertEqual(failure_items.produce_failure_items(rep), ())


if __name__ == "__main__":
    unittest.main()
