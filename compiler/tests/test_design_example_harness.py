import importlib.util
import pathlib
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
EX = ROOT / "examples" / "design-e2e"


def _load_harness():
    spec = importlib.util.spec_from_file_location("design_example_harness", EX / "harness.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class DesignRuntimeGuardTests(unittest.TestCase):
    def setUp(self):
        self.h = _load_harness()

    def _ctx(self, max_sessions):
        cfg = {"endpoint": "e", "api_key": "k", "provider": "p", "model": "m", "timeout": 1.0}
        case = self.h.load_case("notes-offline")
        run_dir = pathlib.Path(tempfile.mkdtemp()) / "run"
        run_dir.mkdir(parents=True)
        self.addCleanup(lambda: __import__("shutil").rmtree(run_dir.parent, ignore_errors=True))
        return self.h.RunContext(case, cfg, "run-1", run_dir, 3, max_sessions)

    def test_failed_model_call_counts_session_before_call(self):
        ctx = self._ctx(2)
        phase = self.h._phases()[0]
        with mock.patch.object(self.h, "call_llm_api",
                               side_effect=self.h.LiveBackendError("backend down")):
            with self.assertRaises(self.h.LiveBackendError):
                self.h._call_model(ctx, phase, 1, "test prompt")
        self.assertEqual(1, ctx.budget.sessions)

    def test_budget_exhausted_before_second_real_call(self):
        ctx = self._ctx(0)
        phase = self.h._phases()[0]
        with mock.patch.object(self.h, "call_llm_api") as call:
            with self.assertRaises(self.h.BudgetExceeded):
                self.h._call_model(ctx, phase, 1, "p")
            call.assert_not_called()

    def test_invalid_env_max_sessions_is_config_error(self):
        import os
        cfg = {"endpoint": "e", "api_key": "k", "provider": "p", "model": "m", "timeout": 1.0}
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.dict(os.environ, {"E2E_MAX_SESSIONS": "abc"}):
                summary, _ = self.h.run_case(
                    self.h.load_case("notes-offline"), cfg,
                    run_root=pathlib.Path(d), run_id="bad-env")
        self.assertEqual("config_error", summary["failure_classification"])
        self.assertEqual(0, summary["model_calls"]["sessions"])

    def test_empty_run_id_rejected(self):
        cfg = {"endpoint": "e", "api_key": "k", "provider": "p", "model": "m", "timeout": 1.0}
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(self.h.LiveConfigError):
                self.h.run_case(self.h.load_case("notes-offline"), cfg,
                                run_root=pathlib.Path(d), run_id="")
            self.assertEqual([], list(pathlib.Path(d).iterdir()))


class DesignCliValidationTests(unittest.TestCase):
    def setUp(self):
        import sys
        hspec = importlib.util.spec_from_file_location("harness", EX / "harness.py")
        hmod = importlib.util.module_from_spec(hspec)
        hspec.loader.exec_module(hmod)
        self._saved_harness = sys.modules.get("harness")
        sys.modules["harness"] = hmod
        self.addCleanup(self._restore_harness, sys)
        spec = importlib.util.spec_from_file_location(
            "design_run_live", EX / "run_live.py")
        self.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.mod)

    def _restore_harness(self, sys_mod):
        if self._saved_harness is None:
            sys_mod.modules.pop("harness", None)
        else:
            sys_mod.modules["harness"] = self._saved_harness

    def test_invalid_timeout_rejected_before_config_or_run(self):
        called = []
        with mock.patch.object(self.mod.harness, "load_llm_config",
                               lambda timeout=None: called.append(("load", timeout)) or {}), \
             mock.patch.object(self.mod.harness, "run_case",
                               lambda *a, **k: called.append(("run",))):
            rc = self.mod.main(["--case", "notes-offline", "--timeout", "0"])
        self.assertEqual(2, rc)
        self.assertEqual([], called)

    def test_invalid_max_sessions_rejected_before_config_or_run(self):
        called = []
        with mock.patch.object(self.mod.harness, "load_llm_config",
                               lambda timeout=None: called.append(("load", timeout)) or {}), \
             mock.patch.object(self.mod.harness, "run_case",
                               lambda *a, **k: called.append(("run",))):
            rc = self.mod.main(["--case", "notes-offline", "--max-sessions", "-1"])
        self.assertEqual(2, rc)
        self.assertEqual([], called)

    def test_empty_run_id_rejected_before_config_or_run(self):
        called = []
        with mock.patch.object(self.mod.harness, "load_llm_config",
                               lambda timeout=None: called.append(("load", timeout)) or {}), \
             mock.patch.object(self.mod.harness, "run_case",
                               lambda *a, **k: called.append(("run",))):
            rc = self.mod.main(["--case", "notes-offline", "--run-id", ""])
        self.assertEqual(2, rc)
        self.assertEqual([], called)


if __name__ == "__main__":
    unittest.main()
