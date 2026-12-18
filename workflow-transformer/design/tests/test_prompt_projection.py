import importlib.util
import pathlib
import sys
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(DESIGN))

from prompt_projection import (  # noqa: E402
    filter_failure_items,
    filter_visible_failures,
    normalize_failure_items,
    project_prompt_context,
    project_role_scope,
)


def _load_kernel_filter():
    """加载内核已签批的参考实现 `kernel.prompt.filter_structured_failures`（parity 用）。"""
    kernel_dir = REPO / "compiler" / "kernel"
    if "kernel" not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            "kernel", kernel_dir / "__init__.py", submodule_search_locations=[str(kernel_dir)])
        module = importlib.util.module_from_spec(spec)
        sys.modules["kernel"] = module
        spec.loader.exec_module(module)
    from kernel.prompt import filter_structured_failures
    return filter_structured_failures


class K2ProjectionTests(unittest.TestCase):
    def _graph(self):
        return {
            "nodes": [
                {"id": "REQ-001", "type": "REQ", "text": "must do X"},
                {"id": "OPTION-9", "type": "OPTION", "text": "CANARY_OPTION", "recommendation": "CANARY_REC"},
                {"id": "CHOICE-1", "type": "CHOICE", "chosen": "OPTION-1", "status": "decided",
                 "recommendation": "CANARY_REC", "options": ["OPTION-1", "OPTION-9"]},
                {"id": "CHOICE-2", "type": "CHOICE", "chosen": "", "status": "open",
                 "recommendation": "CANARY_REC", "options": ["OPTION-2"]},
                {"id": "DRIVER-1", "type": "DRIVER", "text": "fast",
                 "meta": {"recommendation": "CANARY_NESTED"}},
            ]
        }

    def test_project_k2_deterministic_bytes(self):
        g = self._graph()
        a = project_prompt_context("architect", g, ["REQ", "DRIVER", "CHOICE"])
        b = project_prompt_context("architect", g, ["REQ", "DRIVER", "CHOICE"])
        self.assertEqual(a, b)
        self.assertTrue(a.startswith("["))

    def test_architect_projection_excludes_option_recommendation_canary(self):
        out = project_prompt_context("architect", self._graph(), ["REQ", "DRIVER", "NEED", "ASSUME", "SH", "CHOICE"])
        self.assertNotIn("CANARY_OPTION", out)
        self.assertNotIn("CANARY_REC", out)
        self.assertNotIn("OPTION-9", out)
        self.assertNotIn("CANARY_NESTED", out)
        self.assertIn("CHOICE-1", out)
        self.assertIn('"chosen"', out)
        self.assertNotIn('"recommendation"', out)
        self.assertNotIn('"options"', out)

    def test_auditor_projection_empty(self):
        out = project_prompt_context("auditor", self._graph(), [])
        self.assertEqual(out, "[]")

    def test_k2_collision_rejected(self):
        g = {"nodes": [{"id": "REQ-1", "type": "REQ", "text": "<<<CONTEXT_DATA>>>"}]}
        with self.assertRaises(ValueError):
            project_prompt_context("specifier", g, ["REQ"])

    def test_evaluator_sees_full_choice_fields(self):
        """源方案 §6.3：Evaluator = 全部 OPTION + CHOICE 全字段。"""
        out = project_prompt_context("evaluator", self._graph(), ["CHOICE", "OPTION"])
        self.assertIn('"options"', out)
        self.assertIn('"recommendation"', out)

    def test_selected_choices_narrows_to_decided_only(self):
        g = self._graph()
        scope = project_role_scope("architect", g, ["CHOICE"], selected_choices={"CHOICE-1": "OPTION-1"})
        self.assertIn("CHOICE-1", scope["k2"])
        self.assertNotIn("CHOICE-2", scope["k2"])
        self.assertEqual(scope["visible_targets"], ("CHOICE-1",))

    def test_scope_exposes_visible_targets_and_hidden_markers(self):
        scope = project_role_scope("architect", self._graph(), ["REQ", "DRIVER", "CHOICE"])
        self.assertEqual(scope["visible_targets"], ("CHOICE-1", "CHOICE-2", "DRIVER-1", "REQ-001"))
        markers = scope["hidden_markers"]
        self.assertIn("OPTION-9", markers)   # 范围外节点的 id
        self.assertIn("CANARY_OPTION", markers)  # 范围外节点的载荷
        self.assertIn("CANARY_REC", markers)  # 被剥离字段的值
        self.assertIn("CANARY_NESTED", markers)  # 嵌套被剥离字段的值
        self.assertNotIn("OPTION-1", markers)  # chosen 可见 ⇒ 不是隐藏内容
        self.assertNotIn("REQ-001", markers)  # 可见节点 id

    def test_low_discriminative_values_are_not_hidden_markers(self):
        """结构字段（status/type 等）与短词不得成为隐藏标记（否则吞掉正常失败项）。"""
        graph = {
            "nodes": [
                {"id": "CHOICE-9", "type": "CHOICE", "chosen": "", "status": "open",
                 "recommendation": "SECRET_REC_TEXT", "options": ["OPTION-9"]},
                {"id": "REQ-001", "type": "REQ", "text": "must do X"},
            ]
        }
        scope = project_role_scope("architect", graph, ["REQ"])
        self.assertNotIn("open", scope["hidden_markers"])
        self.assertNotIn("CHOICE", scope["hidden_markers"])
        self.assertIn("SECRET_REC_TEXT", scope["hidden_markers"])
        # 正常失败项（reason 含 "open"）不得被误丢
        items = [{"code": "E1", "target": "REQ-001", "field": "text", "reason": "still open"}]
        kept = filter_failure_items(items, visible_targets=scope["visible_targets"],
                                    hidden_markers=scope["hidden_markers"])
        self.assertEqual(len(kept), 1)


class K3VisibilityTests(unittest.TestCase):
    def _items(self):
        return [
            {"code": "E1", "target": "OPTION-9", "field": "text", "reason": "bad CANARY_REC"},
            {"code": "E2", "target": "REQ-001", "field": "text", "reason": "ok"},
        ]

    def test_filter_is_fail_closed_without_scope(self):
        self.assertEqual(filter_visible_failures(self._items()), tuple())

    def test_filter_keeps_visible_or_written_targets(self):
        out = filter_visible_failures(self._items(), visible_targets={"REQ-001"})
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["target"], "REQ-001")
        out2 = filter_visible_failures(self._items(), written_targets={"OPTION-9"})
        self.assertEqual([i["target"] for i in out2], ["OPTION-9"])

    def test_filter_is_target_level_not_type_guessing(self):
        items = [{"code": "E3", "target": "REQ-999", "field": "f", "reason": "r"}]
        # 类型前缀命中但 target 不在可见集合 ⇒ 不得放行
        self.assertEqual(filter_visible_failures(items, visible_targets={"REQ-001"}), tuple())

    def test_filter_parity_with_kernel_reference(self):
        kernel_filter = _load_kernel_filter()
        cases = [
            (self._items(), {"REQ-001"}, set()),
            (self._items(), set(), {"OPTION-9"}),
            (self._items(), {"REQ-001"}, {"OPTION-9"}),
            (self._items(), set(), set()),
        ]
        for items, visible, written in cases:
            ours = list(filter_visible_failures(items, visible_targets=visible,
                                               written_targets=written))
            theirs = kernel_filter(items, visible_targets=visible, written_targets=written)
            self.assertEqual(ours, theirs)

    def test_hidden_marker_guard_drops_canary_bearing_item(self):
        scope = project_role_scope("architect", self._graph_for_k3(), ["REQ", "CHOICE"])
        items = [{"code": "E9", "target": "REQ-001", "field": "text", "reason": "泄露 CANARY_REC"}]
        kept = filter_failure_items(items, visible_targets=scope["visible_targets"],
                                   hidden_markers=scope["hidden_markers"])
        self.assertEqual(kept, tuple())
        # 不带隐藏标记时按层 1 放行（结构可见即允许）
        self.assertEqual(len(filter_failure_items(items, visible_targets=scope["visible_targets"])), 1)

    def test_filter_empty_after_filter(self):
        items = [{"code": "E1", "target": "OPTION-9", "field": "text", "reason": "x"}]
        out = filter_visible_failures(items, visible_targets={"REQ-001"})
        self.assertEqual(out, tuple())

    def test_normalize_schema_validation(self):
        bad_cases = (
            [{"code": "E1"}],                                              # 四键缺一
            [{"code": "E1", "target": "T", "field": "f"}],
            [{"code": "E1", "target": "T", "field": "", "reason": "r"}],   # 空串
            [{"code": "E1", "target": "T", "field": "f", "reason": 1}],    # 非串
            [{"code": "E1", "target": "T", "field": "f", "reason": "r",
              "extra": "x"}],                                              # 多键
        )
        for bad in bad_cases:
            with self.assertRaises(ValueError):
                normalize_failure_items(bad)

    def _graph_for_k3(self):
        return {
            "nodes": [
                {"id": "REQ-001", "type": "REQ", "text": "must do X"},
                {"id": "OPTION-9", "type": "OPTION", "text": "CANARY_OPTION", "recommendation": "CANARY_REC"},
                {"id": "CHOICE-1", "type": "CHOICE", "chosen": "OPTION-1", "status": "decided",
                 "recommendation": "CANARY_REC", "options": ["OPTION-1", "OPTION-9"]},
            ]
        }


if __name__ == "__main__":
    unittest.main()
