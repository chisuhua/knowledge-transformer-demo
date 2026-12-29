"""AC-A4 / AC-A9 / T8 / T14：`offline-arms` CLI 契约、跨进程确定性、preflight 与离线端口。"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from run_poc import (  # noqa: E402
    OFFLINE_ARMS_DEFAULT_OUT,
    SCENARIO_REGISTRY,
    main as run_cli,
)
from unified_layer_poc import offline_scenarios  # noqa: E402
from unified_layer_poc.driver import DTO_KEYS, derive_run_id, run_one_arm  # noqa: E402

FORBIDDEN_LIVE_KEYS = {
    "protocol_completed", "live_call_attempted", "model_drift_detected",
    "not_claiming_semantic_superiority", "correct_gold", "correct_published",
    "failed_samples", "gold_accuracy", "cpc", "publish_rate",
    "hard_rule_violation_rate", "citation_closure_rate", "grade_distribution",
    "block_reason_distribution", "semantic_rubric", "cost", "limits",
}


class OfflineReplayPortTest(unittest.TestCase):
    def setUp(self):
        self.work_dir = pathlib.Path(tempfile.mkdtemp(prefix="offline-port-"))
        self.addCleanup(shutil.rmtree, self.work_dir, ignore_errors=True)

    def test_returns_patch_text_and_writes_receipts(self):
        port = offline_scenarios.OfflineReplayPort(
            work_dir=self.work_dir,
            responses=[{"role": "D-SPEC", "patch": "{\"patch_version\": \"candidate-patch/1\"}"}])
        result = port.call(
            role="D-SPEC", layer="L1", bundle_view={},
            call_meta={"call_id": "run-x:a0:L1:0", "base_graph": {}})
        self.assertIsInstance(result["content"], str)
        for key in ("request_path", "response_raw_path"):
            self.assertFalse(pathlib.Path(result[key]).is_absolute())
            self.assertTrue((self.work_dir / result[key]).is_file())
        body = (self.work_dir / result["request_path"]).read_bytes()
        self.assertEqual("sha256:" + hashlib.sha256(body).hexdigest(),
                         result["request_sha256"])
        self.assertIsNone(result["failure_class"])
        self.assertEqual(result["failure_class"], port.calls[0]["role"] and None)

    def test_queue_exhausted_is_port_breach(self):
        port = offline_scenarios.OfflineReplayPort(work_dir=self.work_dir, responses=[])
        with self.assertRaises(RuntimeError):
            port.call(role="D-SPEC", layer="L1", bundle_view={},
                      call_meta={"call_id": "c", "base_graph": {}})

    def test_failure_contract(self):
        port = offline_scenarios.OfflineReplayPort(
            work_dir=self.work_dir,
            responses=[{"role": "D-EVAL", "failure_class": "empty_response"}])
        result = port.call(role="D-EVAL", layer="L3", bundle_view={},
                           call_meta={"call_id": "run-x:a0:L3:0", "base_graph": {}})
        self.assertEqual(result["failure_class"], "empty_response")
        self.assertIsNone(result["content"])
        self.assertIsNone(result["response_raw_path"])
        self.assertIsNone(result["response_raw_sha256"])
        self.assertIsNotNone(result["error_record_path"])

    def test_predefined_scenarios(self):
        self.assertIn("positive", offline_scenarios.SCENARIOS)
        self.assertIn("gate-blocked", offline_scenarios.SCENARIOS)
        for case_id in offline_scenarios.SCENARIOS:
            with self.subTest(case=case_id):
                seed, view = offline_scenarios.build_seed_input(
                    store_root=str(self.work_dir / "store"), case_id=case_id)
                self.assertEqual(seed["case_id"], offline_scenarios.SCENARIOS[case_id]["case_id"])
                self.assertTrue(seed["seed_graph_sha256"].startswith("sha256:"))
                self.assertEqual(view["bundle_hash"], seed["protocol"]["bundle"]["bundle_hash"])


class OfflineArmsCliTest(unittest.TestCase):
    def setUp(self):
        self.out = pathlib.Path(tempfile.mkdtemp(prefix="offline-cli-"))
        self.addCleanup(shutil.rmtree, self.out, ignore_errors=True)

    def _new_out(self) -> pathlib.Path:
        return pathlib.Path(tempfile.mkdtemp(prefix="offline-out-"))

    def test_default_out_is_repo_runs_dir(self):
        self.assertEqual(
            pathlib.Path(OFFLINE_ARMS_DEFAULT_OUT).resolve(),
            (ROOT.parents[1] / "compiler" / "runs" / "unified-layer-poc").resolve())

    def test_default_out_applied_when_absent(self):
        import run_poc

        target = self._new_out()
        self.addCleanup(shutil.rmtree, target, ignore_errors=True)
        original = run_poc.OFFLINE_ARMS_DEFAULT_OUT
        run_poc.OFFLINE_ARMS_DEFAULT_OUT = target
        try:
            rc = run_cli(["run", "--scenario", "offline-arms"])
        finally:
            run_poc.OFFLINE_ARMS_DEFAULT_OUT = original
        self.assertEqual(rc, 0)
        self.assertEqual(len(list(target.iterdir())), 1)
        self.assertTrue(list(target.iterdir())[0].name.startswith("run-"))

    def test_unknown_scenario_and_case(self):
        self.assertEqual(run_cli(["run", "--scenario", "NOPE", "--out", str(self.out)]), 2)
        self.assertEqual(run_cli(["run", "--scenario", "offline-arms", "--out",
                                  str(self.out), "--case", "nope"]), 2)

    def test_existing_dir_and_run_id(self):
        target = self._new_out()
        self.addCleanup(shutil.rmtree, target, ignore_errors=True)
        self.assertEqual(run_cli(["run", "--scenario", "offline-arms", "--out",
                                  str(target), "--run-id", "run-fixed"]), 0)
        # 已存在（目录）⇒ 2
        self.assertEqual(run_cli(["run", "--scenario", "offline-arms", "--out",
                                  str(target), "--run-id", "run-fixed"]), 2)
        self.assertEqual((target / "run-fixed").name, "run-fixed")
        # 已存在（文件）⇒ 2
        (target / "run-file").write_text("x", encoding="utf-8")
        self.assertEqual(run_cli(["run", "--scenario", "offline-arms", "--out",
                                  str(target), "--run-id", "run-file"]), 2)

    def test_run_id_traversal_rejected(self):
        for bad in ("../escape", "a/b", "..", "."):
            with self.subTest(run_id=bad):
                self.assertEqual(
                    run_cli(["run", "--scenario", "offline-arms", "--out",
                             str(self.out), "--run-id", bad]), 2)

    def test_live_rejected_before_any_write(self):
        target = self.out / "should-not-exist"
        rc = run_cli(["run", "--scenario", "offline-arms", "--live", "--out", str(target)])
        self.assertEqual(rc, 2)
        self.assertFalse(target.exists())

    def test_gate_blocked_case_rc3_and_draft(self):
        rc = run_cli(["run", "--scenario", "offline-arms", "--out", str(self.out),
                      "--case", "gate-blocked"])
        self.assertEqual(rc, 3)
        run_dirs = list(self.out.iterdir())
        self.assertEqual(len(run_dirs), 1)
        work = run_dirs[0]
        self.assertTrue((work / "draft" / "diagnostics.json").is_file())
        self.assertFalse((work / "release").exists())
        diagnostics = json.loads(
            (work / "draft" / "diagnostics.json").read_text(encoding="utf-8"))
        self.assertNotEqual(diagnostics["loop_stop_reason"],
                            "publishable_candidate_found")

    def test_no_live_report_and_registry_isolation(self):
        rc = run_cli(["run", "--scenario", "offline-arms", "--out", str(self.out)])
        self.assertEqual(rc, 0)
        self.assertEqual(len(list(self.out.rglob("live-e2e-report.json"))), 0)
        from unified_layer_poc.matrices import MATRIX_REGISTRY

        self.assertIn("offline-arms", SCENARIO_REGISTRY)
        self.assertNotIn("offline-arms", MATRIX_REGISTRY)

        # 显式 registry= 注入语义不变
        injected = {"only": lambda _args: __import__(  # noqa: E731
            "unified_layer_poc.exit_codes", fromlist=["Outcome"]).Outcome.MATCHED}
        self.assertEqual(run_cli(["run", "--scenario", "only", "--out", str(self.out)],
                                 registry=injected), 0)

    def test_outputs_avoid_live_keys_and_absolute_paths(self):
        rc = run_cli(["run", "--scenario", "offline-arms", "--out", str(self.out)])
        self.assertEqual(rc, 0)
        work = next(self.out.iterdir())
        json_files = sorted(work.rglob("*.json"))
        self.assertTrue(json_files)
        for path in json_files:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                self.assertEqual(set(data) & FORBIDDEN_LIVE_KEYS, set(), path)
                if "replay_mode" in data:
                    self.assertNotEqual(data["replay_mode"], "non_deterministic_model")
        for path in work.rglob("*"):
            if path.is_file():
                try:
                    text = path.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    continue
                self.assertNotIn(str(work), text, path)


class T14PreflightTest(unittest.TestCase):
    def setUp(self):
        self.work_dir = pathlib.Path(tempfile.mkdtemp(prefix="offline-preflight-"))
        self.addCleanup(shutil.rmtree, self.work_dir, ignore_errors=True)

    def test_second_run_refused_without_touching_release(self):
        seed, view = offline_scenarios.build_seed_input(
            store_root=str(self.work_dir / "store"), case_id="positive")
        port = offline_scenarios.make_scenario_port(case_id="positive",
                                                   work_dir=self.work_dir)
        first = run_one_arm(seed_input=seed, bundle_view=view, model_port=port,
                            work_dir=str(self.work_dir))
        self.assertTrue(first["release_result"]["release_present"])
        release_before = {
            p.relative_to(self.work_dir).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((self.work_dir / "release").rglob("*")) if p.is_file()
        }
        snapshot_before = (self.work_dir / "derived" / "candidates" / "attempt-0" /
                           "graph.json").read_bytes()
        port2 = offline_scenarios.make_scenario_port(case_id="positive",
                                                    work_dir=self.work_dir)
        second = run_one_arm(seed_input=seed, bundle_view=view, model_port=port2,
                             work_dir=str(self.work_dir))
        self.assertEqual(second["calls"], [])
        self.assertEqual(port2.calls, [])
        self.assertIsNone(second["candidate_graph"])
        self.assertFalse(second["release_result"]["release_present"])
        self.assertEqual(set(second), set(DTO_KEYS))
        release_after = {
            p.relative_to(self.work_dir).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((self.work_dir / "release").rglob("*")) if p.is_file()
        }
        self.assertEqual(release_before, release_after)
        self.assertEqual(
            (self.work_dir / "derived" / "candidates" / "attempt-0" / "graph.json").read_bytes(),
            snapshot_before)


class T8DeterminismTest(unittest.TestCase):
    def _run_subprocess(self, out_dir: pathlib.Path, env_variant: dict) -> subprocess.CompletedProcess:
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": tempfile.gettempdir(),
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONIOENCODING": "utf-8",
        }
        env.update(env_variant)
        return subprocess.run(
            [sys.executable, str(ROOT / "run_poc.py"), "run", "--scenario", "offline-arms",
             "--out", str(out_dir)],
            cwd=str(ROOT.parents[1]), env=env, capture_output=True, timeout=600)

    def _hashes(self, out_dir: pathlib.Path) -> dict:
        run_dir = next(out_dir.iterdir())
        return {
            p.relative_to(run_dir).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(run_dir.rglob("*")) if p.is_file()
        }

    def test_two_processes_same_hashes(self):
        out_a = pathlib.Path(tempfile.mkdtemp(prefix="det-a-"))
        out_b = pathlib.Path(tempfile.mkdtemp(prefix="det-b-"))
        self.addCleanup(shutil.rmtree, out_a, ignore_errors=True)
        self.addCleanup(shutil.rmtree, out_b, ignore_errors=True)
        proc_a = self._run_subprocess(out_a, {
            "PYTHONHASHSEED": "1", "TZ": "UTC", "LANG": "C", "LC_ALL": "C"})
        proc_b = self._run_subprocess(out_b, {
            "PYTHONHASHSEED": "7", "TZ": "Asia/Tokyo", "LANG": "C.UTF-8",
            "LC_ALL": "C.UTF-8"})
        self.assertEqual(proc_a.returncode, 0, proc_a.stderr)
        self.assertEqual(proc_b.returncode, 0, proc_b.stderr)
        hashes_a = self._hashes(out_a)
        hashes_b = self._hashes(out_b)
        self.assertTrue(hashes_a)
        self.assertEqual(hashes_a, hashes_b)


if __name__ == "__main__":
    unittest.main()
