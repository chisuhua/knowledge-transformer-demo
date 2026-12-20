"""R5 门禁三项判定的反例：接口 / 真实调用点 / 端到端证据（存在且新鲜）。"""
import importlib.util
import json
import pathlib
import shutil
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
_TESTS = pathlib.Path(__file__).resolve().parent


def _load_gate():
    spec = importlib.util.spec_from_file_location("prompt_golive_gate_local",
                                                  _TESTS / "prompt_golive_gate.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gate = _load_gate()


def _copy_tree(dst):
    root = pathlib.Path(dst)
    shutil.copytree(ROOT / "compiler", root / "compiler")
    shutil.copytree(ROOT / "workflow-transformer", root / "workflow-transformer")
    return root


class RetryGateTests(unittest.TestCase):
    def test_failure_interface_requires_producer_call_site(self):
        res = gate.evaluate_preconditions(ROOT, "design")
        self.assertEqual(res["failure_item_interface"]["state"], "pass")
        self.assertIn("调用点", res["failure_item_interface"]["detail"])

    def test_retry_status_is_derived_from_evidence(self):
        self.assertEqual(gate.retry_status(ROOT, "design"), "enabled")

    def test_missing_producer_call_site_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root = _copy_tree(d)
            retry_src = root / "workflow-transformer" / "design" / "prompt_retry.py"
            retry_src.write_text(retry_src.read_text(encoding="utf-8")
                                 .replace("produce_failure_items", "_removed"), encoding="utf-8")
            res = gate.evaluate_preconditions(root, "design")
            self.assertEqual(res["failure_item_interface"]["state"], "fail")
            self.assertIn("调用点", res["failure_item_interface"]["detail"])

    def test_comment_only_mention_is_not_a_call_site(self):
        """BLOCKER-3 反例：把名字写进注释/字符串不算调用点（必须是 AST 级真实调用）。"""
        with tempfile.TemporaryDirectory() as d:
            root = _copy_tree(d)
            retry_src = root / "workflow-transformer" / "design" / "prompt_retry.py"
            text = retry_src.read_text(encoding="utf-8")
            # 把真实调用改成同名注释 + 字符串（子串扫描会被骗过，AST 不会）
            text = text.replace("items = failure_items.produce_failure_items(report)",
                                'items = []  # failure_items.produce_failure_items(report)\n'
                                '        _ = "produce_failure_items"')
            retry_src.write_text(text, encoding="utf-8")
            res = gate.evaluate_preconditions(root, "design")
            self.assertEqual(res["failure_item_interface"]["state"], "fail")
            self.assertIn("调用点", res["failure_item_interface"]["detail"])

    def test_stale_evidence_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root = _copy_tree(d)
            ev = root / "compiler" / "tests" / "fixtures" / "prompt_retry" / "evidence.json"
            data = json.loads(ev.read_text(encoding="utf-8"))
            data["source_sha256"]["workflow-transformer/design/failure_items.py"] = "0" * 64
            ev.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            res = gate.evaluate_preconditions(root, "design")
            self.assertEqual(res["failure_item_interface"]["state"], "fail")
            self.assertIn("陈旧", res["failure_item_interface"]["detail"])

    def test_missing_evidence_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root = _copy_tree(d)
            (root / "compiler" / "tests" / "fixtures" / "prompt_retry" / "evidence.json").unlink()
            res = gate.evaluate_preconditions(root, "design")
            self.assertEqual(res["failure_item_interface"]["state"], "fail")
            self.assertEqual(gate.retry_status(root, "design"), "N/A")

    def test_legacy_test_only_harness_is_declared(self):
        """2026-12-20（design-e2e-vertical-slice V9）：live_e2e_test._structure_failures
        已改走域侧 failure_items 生产器，不再产 `field=""` 的 kernel 级形状 ⇒
        旧「legacy test-only」登记已闭合（本测试断言闭合状态）。"""
        src = (ROOT / "compiler" / "tests" / "live_e2e_test.py").read_text(encoding="utf-8")
        self.assertNotIn('"field": ""', src)
        self.assertIn("produce_failure_items", src)


if __name__ == "__main__":
    unittest.main()
