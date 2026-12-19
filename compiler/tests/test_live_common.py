"""examples/live_common.py（真实 LLM E2E 共享基础设施）的离线测试。"""
import importlib.util
import json
import os
import pathlib
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
COMMON_PATH = ROOT / "examples" / "live_common.py"


def _load_common():
    spec = importlib.util.spec_from_file_location("examples_live_common", COMMON_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


live_common = _load_common()


class LiveConfigTests(unittest.TestCase):
    def test_missing_credentials_fail_not_skip(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(live_common.LiveConfigError) as ctx:
                live_common.load_llm_config()
        for key in live_common.REQUIRED_ENV:
            self.assertIn(key, str(ctx.exception))

    def test_valid_config_and_fake_rejected(self):
        env = {
            "E2E_LLM_ENDPOINT": "https://example.invalid/v1/chat/completions",
            "E2E_LLM_API_KEY": "k",
            "E2E_LLM_PROVIDER": "provider-a",
            "E2E_LLM_MODEL": "model-a",
        }
        with mock.patch.dict(os.environ, env, clear=True):
            cfg = live_common.load_llm_config()
        self.assertEqual("provider-a", cfg["provider"])
        self.assertEqual(120.0, cfg["timeout"])

        bad = dict(env, E2E_LLM_PROVIDER="fake")
        with mock.patch.dict(os.environ, bad, clear=True):
            with self.assertRaises(live_common.LiveConfigError):
                live_common.load_llm_config()


class CommonHelpersTests(unittest.TestCase):
    def test_extract_json_object_formats(self):
        obj = {"ops": [{"op": "add_node"}]}
        for text in (
            json.dumps(obj, ensure_ascii=False),
            "```json\n" + json.dumps(obj, ensure_ascii=False) + "\n```",
            "结果如下：\n" + json.dumps(obj, ensure_ascii=False) + "\n完毕",
        ):
            self.assertEqual(obj, live_common.extract_json_object(text))
        with self.assertRaises(ValueError):
            live_common.extract_json_object("没有 JSON")

    def test_hash_helpers_share_format(self):
        self.assertEqual(live_common.sha256_text("abc"), live_common.sha256_bytes(b"abc"))
        self.assertTrue(live_common.sha256_text("abc").startswith("sha256:"))

    def test_discover_cases_sorted(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            for name in ("b", "a"):
                (root / name).mkdir()
                (root / name / "case.json").write_text("{}", encoding="utf-8")
            self.assertEqual(["a", "b"], live_common.discover_cases(root))

    def test_promote_evidence_copies_artifacts_and_writes_raw_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            run_dir = root / "run"
            (run_dir / "artifacts").mkdir(parents=True)
            (run_dir / "raw").mkdir()
            (run_dir / "run.json").write_text("{}", encoding="utf-8")
            (run_dir / "artifacts" / "a.json").write_text("{}", encoding="utf-8")
            (run_dir / "raw" / "doc.txt").write_text("abc", encoding="utf-8")
            dest = live_common.promote_evidence(
                run_dir, "run-1", root / "evidence",
                copy_names=("run.json",), raw_manifest_name="raw_manifest.json",
                raw_manifest_schema="test-manifest-v1")
            self.assertTrue((dest / "run.json").is_file())
            self.assertTrue((dest / "artifacts" / "a.json").is_file())
            manifest = json.loads((dest / "raw_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual("test-manifest-v1", manifest["schema"])
            self.assertEqual([{"name": "doc.txt",
                               "sha256": live_common.sha256_bytes(b"abc"),
                               "size": 3}], manifest["files"])
            with self.assertRaises(FileExistsError):
                live_common.promote_evidence(run_dir, "run-1", root / "evidence",
                                             copy_names=("run.json",))


class RuntimeHelperTests(unittest.TestCase):
    def test_session_budget_consumes_before_call_and_raises_at_limit(self):
        budget = live_common.SessionBudget(2)
        budget.consume()
        budget.consume()
        self.assertEqual(2, budget.sessions)
        with self.assertRaises(live_common.BudgetExceeded):
            budget.consume()
        self.assertEqual(2, budget.sessions)

    def test_session_budget_zero_is_valid_and_rejects_negative(self):
        budget = live_common.SessionBudget(0)
        with self.assertRaises(live_common.BudgetExceeded):
            budget.consume()
        with self.assertRaises(live_common.LiveConfigError):
            live_common.SessionBudget(-1)

    def test_resolve_max_sessions_precedence_and_validation(self):
        self.assertEqual(9, live_common.resolve_max_sessions(None, None))
        self.assertEqual(3, live_common.resolve_max_sessions(None, "3"))
        self.assertEqual(2, live_common.resolve_max_sessions(2, "3"))
        self.assertEqual(0, live_common.resolve_max_sessions(0, "3"))
        with self.assertRaises(live_common.LiveConfigError):
            live_common.resolve_max_sessions(None, "abc")
        with self.assertRaises(live_common.LiveConfigError):
            live_common.resolve_max_sessions(None, "-1")

    def test_new_run_id_unique_and_validate_rejects_unsafe_values(self):
        first = live_common.new_run_id("doc-single")
        second = live_common.new_run_id("doc-single")
        self.assertNotEqual(first, second)
        self.assertTrue(first.startswith("doc-single-"))
        for bad in ("", "a/b", "../x", "/abs", "a\\b", "a\x00b"):
            with self.assertRaises(live_common.LiveConfigError):
                live_common.validate_run_id(bad)
        self.assertEqual("ok-1", live_common.validate_run_id("ok-1"))


if __name__ == "__main__":
    unittest.main()
