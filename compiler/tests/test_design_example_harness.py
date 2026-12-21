import hashlib
import importlib.util
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
EX = ROOT / "examples" / "design-e2e"


def _sha_file(p):
    return "sha256:" + hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def _load_harness():
    # 避免其它测试先导入 knowledge 版 `prompt_projection` 污染模块名
    pp_spec = importlib.util.spec_from_file_location(
        "prompt_projection", ROOT / "workflow-transformer" / "design" / "prompt_projection.py")
    pp_mod = importlib.util.module_from_spec(pp_spec)
    sys.modules["prompt_projection"] = pp_mod
    pp_spec.loader.exec_module(pp_mod)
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

    # ---- D31：信封 g2_rev 强制（harness 接线） ----
    def _envelope_inputs(self):
        ctx = self._ctx(1)
        phase = self.h._phases()[0]
        rendered = type("R", (), {"context_hash": "sha256:c", "prompt_hash": "sha256:p"})()
        call = {"provider": "p", "model": "m", "raw_sha256": "sha256:r"}
        return ctx, phase, rendered, call

    def test_parse_ops_strips_model_g2_rev(self):
        h = self.h
        ops = h.parse_ops(
            '{"ops": [{"op": "add_node", "node": {"id": "N-001", "type": "NEED"}}], "g2_rev": 7}')
        self.assertEqual(1, len(ops))

    def test_enforce_envelope_rejects_relaxes_without_g2_event(self):
        ctx, phase, rendered, call = self._envelope_inputs()
        ops = self.h.parse_ops(
            '{"ops": [{"op": "add_edge", "edge": {"from": "A-001", "to": "R-001", '
            '"type": "relaxes"}}], "g2_rev": 7}')
        with self.assertRaises(self.h.EnvelopeAdmissionError) as cm:
            self.h._enforce_envelope(ctx, phase, {"nodes": [], "edges": []},
                                     rendered, call, ops, 1)
        self.assertEqual("ENVELOPE_G2_REV_NO_VALID_G2_EVENT", cm.exception.payload["code"])

    def test_enforce_envelope_passes_with_g2_event_and_no_relaxes(self):
        ctx, phase, rendered, call = self._envelope_inputs()
        ctx.events_path.write_text(
            '{"event":"gate_decision","payload":{"gate":"G2","rev":2}}\n', encoding="utf-8")
        relax_ops = [{"op": "add_edge", "edge": {"from": "A-001", "to": "R-001",
                                                 "type": "relaxes"}}]
        self.assertIsNone(self.h._enforce_envelope(
            ctx, phase, {"nodes": [], "edges": []}, rendered, call, relax_ops, 1))
        plain_ops = [{"op": "add_node", "node": {"id": "N-001", "type": "NEED"}}]
        self.assertIsNone(self.h._enforce_envelope(
            ctx, phase, {"nodes": [], "edges": []}, rendered, call, plain_ops, 1))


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


class DesignEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.h = _load_harness()

    def _cfg(self):
        return {"endpoint": "https://example.invalid/v1/chat/completions",
                "api_key": "SECRET-DESIGN-KEY", "provider": "p",
                "model": "m", "timeout": 2.5}

    def _ctx(self, max_attempts=1, max_sessions=3):
        case = self.h.load_case("notes-offline")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        run_dir = pathlib.Path(tmp.name) / "run"
        run_dir.mkdir()
        return self.h.RunContext(case, self._cfg(), "run-1", run_dir,
                                 max_attempts, max_sessions)

    def _bootstrap_graph(self, case):
        req = case["requirement"]
        return {
            "version": "1.0",
            "project": "design-example-" + case["case_id"],
            "raw_requirement": req,
            "goal": req,
            "nodes": [
                {"id": "SH-001", "type": "SH", "role": "单一使用者",
                 "can_express": True, "is_beneficiary": True},
                {"id": "V-001", "type": "VOICE", "text": req,
                 "span": [0, len(req)], "source": "user#turn1",
                 "attributed_to": "SH-001"},
            ],
            "edges": [],
        }

    def test_environment_fingerprint_in_run_json_and_no_api_key(self):
        h = self.h
        cfg = self._cfg()
        with tempfile.TemporaryDirectory() as d:
            def fake_call_model(ctx, phase, attempt, prompt):
                h.save_call_artifacts(
                    ctx.raw_dir, "%s-a%d" % (phase.role, attempt),
                    prompt, "raw output")
                raise h.LiveBackendError("backend down")

            with mock.patch.object(h, "_call_model", fake_call_model):
                summary, run_dir = h.run_case(
                    h.load_case("notes-offline"), cfg,
                    run_root=pathlib.Path(d) / "runs", run_id="design-err")
            self.assertEqual("failed", summary["outcome"])
            self.assertEqual("backend_error", summary["failure_classification"])
            env = summary["environment"]
            self.assertEqual(h.environment_fingerprint(cfg, clock=h.PROJECT_CLOCK), env)
            self.assertEqual({
                "backend", "backend_source", "provider", "model",
                "endpoint", "timeout_s", "python", "clock"}, set(env))
            self.assertNotIn("SECRET-DESIGN-KEY", json.dumps(env))
            self.assertTrue(summary.get("started_at"))
            self.assertTrue(summary.get("finished_at"))

            names = [e["path"] for e in summary["raw_files"]]
            self.assertEqual(
                ["raw/specifier-a1.prompt.txt", "raw/specifier-a1.txt"], names)
            for entry in summary["raw_files"]:
                disk = run_dir / entry["path"]
                self.assertTrue(disk.is_file(), entry)
                self.assertEqual(_sha_file(disk), entry["sha256"])
                self.assertEqual(disk.stat().st_size, entry["size"])
            for path in [run_dir / "run.json", run_dir / "events.jsonl",
                         *sorted((run_dir / "raw").glob("*"))]:
                self.assertNotIn("SECRET-DESIGN-KEY",
                                 path.read_text(encoding="utf-8", errors="ignore"))

            dest = h.promote_evidence(
                run_dir, "design-err", pathlib.Path(d) / "evidence")
            manifest = json.loads((dest / "raw_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual("raw-manifest-v1", manifest["schema"])
            entries = manifest["files"]
            self.assertEqual(sorted(e["name"] for e in entries),
                             [e["name"] for e in entries])
            for entry in entries:
                self.assertEqual({"name", "sha256", "size"}, set(entry))
                disk = run_dir / "raw" / entry["name"]
                self.assertEqual(_sha_file(disk), entry["sha256"])
                self.assertEqual(disk.stat().st_size, entry["size"])
            # run.json.raw_files（deprecated 兼容字段）与新 manifest 同源
            self.assertEqual(
                {e["name"]: e["sha256"] for e in entries},
                {pathlib.PurePosixPath(e["path"]).name: e["sha256"]
                 for e in summary["raw_files"]})

    def test_call_model_saves_artifacts_and_llm_duration_ms(self):
        h = self.h
        ctx = self._ctx()
        phase = h._phases()[0]
        raw = "raw output"
        with mock.patch.object(h, "call_llm_api", return_value={
                "raw_text": raw, "provider": "p", "model": "m",
                "session_id": "s1", "raw_output_hash": "sha256:x",
                "duration_ms": 17}):
            res = h._call_model(ctx, phase, 1, "prompt text")
        self.assertEqual(17, res["llm_duration_ms"])
        prompt_path = ctx.raw_dir / "specifier-a1.prompt.txt"
        raw_path = ctx.raw_dir / "specifier-a1.txt"
        self.assertTrue(prompt_path.is_file())
        self.assertTrue(raw_path.is_file())
        self.assertEqual("prompt text", prompt_path.read_text(encoding="utf-8"))
        self.assertEqual(raw, raw_path.read_text(encoding="utf-8"))
        self.assertEqual("raw/specifier-a1.prompt.txt", res["prompt_file"])
        self.assertEqual("raw/specifier-a1.txt", res["raw_file"])
        self.assertEqual(_sha_file(prompt_path), res["prompt_file_sha256"])
        self.assertEqual(_sha_file(raw_path), res["raw_sha256"])

    def test_llm_duration_ms_is_distinct_from_attempt_duration_ms(self):
        h = self.h
        ctx = self._ctx()
        phase = h._phases()[0]
        graph = self._bootstrap_graph(ctx.case)
        fake_call = {
            "raw_text": "{}", "prompt_file": "raw/x",
            "prompt_file_sha256": "sha256:0", "raw_file": "raw/y",
            "raw_sha256": "sha256:0", "session_id": "s", "provider": "p",
            "model": "m", "cached": False, "llm_duration_ms": 42,
            "run_id": "r",
        }
        with mock.patch.object(h, "_call_model", return_value=fake_call):
            with self.assertRaises(h.PhaseExhausted) as raised:
                h._run_phase(ctx, phase, graph)
        attempt = raised.exception.attempts[0]
        self.assertEqual(42, attempt["llm_duration_ms"])
        self.assertIn("duration_ms", attempt)
        self.assertIsInstance(attempt["duration_ms"], int)
        self.assertEqual("rejected", attempt["result"])


if __name__ == "__main__":
    unittest.main()
