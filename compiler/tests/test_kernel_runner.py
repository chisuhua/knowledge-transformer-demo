"""run 编排（ADR-002 §5：降级可见 + run 级不可变）。

⚠️ 探测事件在 `run_started` **之前**（降级只发生在 run 开始前 ⇒ 探测不过就不开工）。

用法：``python3 -m unittest discover -s compiler/tests -p "test_kernel_runner.py"``
"""
import contextlib
import importlib.util
import io
import json
import os
import pathlib
import re
import sys
import tempfile
import unittest
import unittest.mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
# 把 `compiler/kernel` 注册成可导入包（**不**用 sys.path 注入：AC2(i) 禁它）
_KERNEL_DIR = ROOT / "compiler" / "kernel"
if "kernel" not in sys.modules:
    _spec = importlib.util.spec_from_file_location(
        "kernel", _KERNEL_DIR / "__init__.py", submodule_search_locations=[str(_KERNEL_DIR)])
    _module = importlib.util.module_from_spec(_spec)
    sys.modules["kernel"] = _module
    _spec.loader.exec_module(_module)

from kernel.backends.base import Backend, BackendSession  # noqa: E402
from kernel.errors import BackendUnavailable  # noqa: E402
from kernel.runner import (
    RunOptions, main, probe_result, run, selection_violations,
)  # noqa: E402


class StubSession(BackendSession):
    def __init__(self):
        super().__init__("stub-1")
        self.body = {}
        self.trace = []

    def feed(self, fragments):
        self.body = {"fragments": list(fragments)}

    def collect_patch(self):
        return "patch"

    def restrict_tools(self, names):
        self.trace.append({"restricted": list(names)})

    def observe_provider_model(self):
        return ("prov", "mod")

    def request_body(self):
        return self.body

    def tool_trace(self):
        return self.trace

    def call_tool(self, name):
        return {"refused": True, "reason": "policy denied"}

    def granted_tools(self):
        """P-7a：替身**正面声明**「未授予任何工具」⇒ P-7a 通过。

        ⚠️ 真实 A 后端（`host_session/adapter.py`）的授予面**不可观测** ⇒ 那里抛
        `NotImplementedError`（⇒ P-7a `undecidable`）；本替身代表「授予面可观测且
        为空」的适配层。
        """
        return []


class StubBackend(Backend):
    """探测**全部通过**的替身（负控由 FakeBackend 承担）。"""

    backend_id = "stub"
    role_calls_isolated = True

    def start_session(self):
        return StubSession()

    def probe_capabilities(self):
        return {}

    def isolation_identity(self):
        return {"uid": os.getuid() + 1, "gid": os.getgid() + 1}

    def guard_roots(self):
        return {}

    def spawn_isolation_probe(self, identity, spec):
        return {"child_uid": identity["uid"], "result": {
            "positive": True,
            "create": {k: {"ok": False, "errno": "EACCES"}
                       for k in spec["create_targets"]},
            "overwrite": {"sentinel": {"ok": False, "errno": "EACCES"}},
        }}


class FailingBackend(Backend):
    """P-1 不可满足（开不出会话）的替身。"""

    backend_id = "host-session"

    def start_session(self):
        raise RuntimeError("cannot start")

    def probe_capabilities(self):
        return {}


class UndecidableSession(StubSession):
    """宿主没有工具调用 API ⇒ P-2 判 `undecidable`（ADR-002 §4.6）。"""

    def call_tool(self, name):
        return {"refused": False, "reason": "host-exposes-no-tool-call-api"}


class LlmLikeBackend(StubBackend):
    """B 后端形态：无能力探测（AC-B6：P-1…P-6 为 A 后端专属）。"""

    backend_id = "llm-api"
    capability_probe_applicable = False


class UndecidableBackend(Backend):
    backend_id = "host-session"

    def start_session(self):
        return UndecidableSession()

    def probe_capabilities(self):
        return {}


class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.tmp.name) / "events.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def _options(self, **kw):
        opts = {"ledger_path": self.path, "profile": "standalone",
                "backend": "host-session",
                "backend_source": "explicit", "clock": "1970-01-01T00:00:00Z"}
        opts.update(kw)
        return RunOptions(**opts)

    def _patch_resolver(self, fake):
        """把 `runner.resolve_backend` 换成测试替身（结束时还原）。"""
        import kernel.runner as runner_module

        original = runner_module.resolve_backend
        runner_module.resolve_backend = fake
        self.addCleanup(setattr, runner_module, "resolve_backend", original)

    def test_events_are_recorded_in_order(self):
        """探测事件在 `run_started` 之前（降级只发生在 run 开始前）。"""
        self._patch_resolver(lambda bid=None: StubBackend())
        result = run(self._options())
        events = [e["event"] for e in result["events"]]
        self.assertEqual("capability_probe", events[0])
        self.assertEqual("run_clock", events[1])
        self.assertEqual("run_started", events[2])
        self.assertIn("model_called", events)

    def test_backend_is_single_valued_per_run(self):
        self._patch_resolver(lambda bid=None: StubBackend())
        result = run(self._options())
        backends = {e.get("backend") for e in result["events"] if e.get("backend")}
        self.assertEqual(1, len(backends))

    def test_run_started_appears_once(self):
        """降级路径也不写第二个后端取值 ⇒ `run_started` 只出现一次。"""
        self._patch_resolver(lambda bid=None: StubBackend())
        result = run(self._options())
        starts = [e for e in result["events"] if e["event"] == "run_started"]
        self.assertEqual(1, len(starts))

    def test_explicit_backend_failure_is_reported(self):
        """显式声明而后端探测不过 ⇒ fail（尊重调用方的意图，不代其改）。"""
        self._patch_resolver(lambda bid=None: FailingBackend())
        result = run(self._options())
        self.assertTrue(result["failed"])
        self.assertFalse(result["degraded"])
        self.assertIn("P-1", result["reason"])

    def test_default_backend_degradation_is_visible(self):
        """未声明（取默认）而探测不过 ⇒ **显式**降级且可见（不得静默回退）。"""

        class Fallback:
            backend_id = "llm-api"

            def start_session(self):
                return StubSession()

            def probe_capabilities(self):
                return {}

        self._patch_resolver(lambda bid=None: FailingBackend() if bid in (None, "host-session") else Fallback())
        result = run(self._options(backend=None, backend_source="default"))
        self.assertFalse(result["failed"])
        self.assertTrue(result["degraded"])
        self.assertEqual("llm-api", result["backend"])

    def test_probe_failure_is_recorded_before_start(self):
        """探测不过 ⇒ 台账里必须有 fail 记录（降级事实的一半）。"""
        self._patch_resolver(lambda bid=None: FailingBackend())
        result = run(self._options())
        probes = [e for e in result["events"] if e["event"] == "capability_probe"]
        self.assertEqual(1, len(probes))
        self.assertEqual("fail", probes[0]["payload"]["result"])
        self.assertIn("P-1", probes[0]["payload"]["fatal"])

    def test_probe_result_aggregates_three_states(self):
        """AC-P2-7：`capability_probe.result` 按三态聚合。"""
        def probes(**overrides):
            out = {k: {"ok": True, "state": "pass"} for k in ("P-1", "P-2", "P-5", "P-7a")}
            out.update(overrides)
            return out

        self.assertEqual("pass", probe_result(probes()))
        self.assertEqual("fail", probe_result(probes(**{"P-1": {"ok": False, "state": "fail"}})))
        self.assertEqual("undecidable", probe_result(
            probes(**{"P-1": {"ok": False, "state": "undecidable"}})))
        self.assertEqual("fail", probe_result(probes(**{
            "P-1": {"ok": False, "state": "undecidable"},
            "P-2": {"ok": False, "state": "fail"},
        })))

    def test_undecidable_probe_is_recorded_as_undecidable(self):
        self._patch_resolver(lambda bid=None: UndecidableBackend())
        result = run(self._options())
        probes = [e for e in result["events"] if e["event"] == "capability_probe"]
        self.assertEqual("undecidable", probes[0]["payload"]["result"])
        self.assertIn("P-2", probes[0]["payload"]["fatal"])
        self.assertTrue(result["failed"])

    def test_llm_api_backend_is_not_subject_to_host_probe_set(self):
        """BLOCKER-1：B 后端不套 A 的致命探测集（AC-B6：B 无能力探测）。"""
        self._patch_resolver(lambda bid=None: LlmLikeBackend())
        result = run(self._options(backend="llm-api", backend_source="explicit"))
        self.assertFalse(result["failed"])
        probes = [e for e in result["events"] if e["event"] == "capability_probe"]
        self.assertEqual("pass", probes[0]["payload"]["result"])
        self.assertIn("call-shape", probes[0]["payload"]["detail"])

    def test_model_called_records_real_collect_patch_output(self):
        """BLOCKER-2：`model_called` 只在真实取回 patch 之后落，带 raw_output_hash。"""
        self._patch_resolver(lambda bid=None: StubBackend())
        result = run(self._options())
        self.assertEqual("patch", result["patch"])
        called = [e for e in result["events"] if e["event"] == "model_called"]
        self.assertEqual(1, len(called))
        self.assertIn("raw_output_hash", called[0]["payload"])

    def test_cli_reports_collect_patch_failure(self):
        """collect_patch 抛错 ⇒ CLI 退出码 1（不落 model_called）。"""

        class NoPatchSession(StubSession):
            def collect_patch(self):
                raise BackendUnavailable("no output")

        class NoPatchBackend(StubBackend):
            def start_session(self):
                return NoPatchSession()

        self._patch_resolver(lambda bid=None: NoPatchBackend())
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            rc = main(["--ledger", str(self.path), "--profile", "standalone",
                       "--backend", "host-session",
                       "--clock", "1970-01-01T00:00:00Z"])
        self.assertEqual(1, rc)

    def test_cli_main_runs_and_writes_ledger(self):
        """AC-P2-6：runner CLI 可跑并写台账。"""
        self._patch_resolver(lambda bid=None: StubBackend())
        with contextlib.redirect_stdout(io.StringIO()):
            rc = main(["--ledger", str(self.path), "--profile", "standalone",
                       "--run-id", "run-cli",
                       "--backend", "host-session", "--fragments", '["ctx"]',
                       "--clock", "1970-01-01T00:00:00Z"])
        self.assertEqual(0, rc)
        rows = [json.loads(line) for line in
                self.path.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual("capability_probe", rows[0]["event"])
        self.assertEqual("run-cli", rows[0]["run_id"])

    def test_cli_main_rejects_illegal_backend(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = main(["--ledger", str(self.path), "--profile", "standalone",
                       "--backend", "no-such-backend",
                       "--clock", "1970-01-01T00:00:00Z"])
        self.assertEqual(2, rc)
        self.assertIn("host-session", err.getvalue())

    def test_cli_main_returns_1_when_failed(self):
        self._patch_resolver(lambda bid=None: FailingBackend())
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            rc = main(["--ledger", str(self.path), "--profile", "standalone",
                       "--backend", "host-session",
                       "--clock", "1970-01-01T00:00:00Z"])
        self.assertEqual(1, rc)

    def test_run_clock_event_written_after_probe_before_run_started(self):
        self._patch_resolver(lambda bid=None: StubBackend())
        result = run(self._options())
        events = [e["event"] for e in result["events"]]
        self.assertEqual(["capability_probe", "run_clock", "run_started"], events[:3])
        row = next(e for e in result["events"] if e["event"] == "run_clock")
        self.assertEqual({"clock": "1970-01-01T00:00:00Z", "source": "injected"},
                         row["payload"])

    def test_missing_clock_fails_closed(self):
        self._patch_resolver(lambda bid=None: StubBackend())
        with unittest.mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("PROJECT_CLOCK", None)
            with self.assertRaises(Exception) as cm:
                run(self._options(clock=None))
        self.assertEqual("MISSING_CLOCK", getattr(cm.exception, "code", None))

    def test_restored_clock_conflict_and_duplicate_fail(self):
        from kernel.ledger import Ledger
        self._patch_resolver(lambda bid=None: StubBackend())
        ledger = Ledger(self.path, run_id="run-1")
        ledger.append("run_clock", payload={"clock": "2030-01-02T03:04:05Z",
                                           "source": "injected"})
        r = run(self._options(clock="2030-01-02T03:04:05Z"))
        row = [e for e in r["events"] if e["event"] == "run_clock"][-1]
        self.assertEqual("restored", row["payload"]["source"])
        with self.assertRaises(Exception) as cm:
            run(self._options(clock="2031-01-02T03:04:05Z"))
        self.assertEqual("INVALID_CLOCK", getattr(cm.exception, "code", None))
        ledger.append("run_clock", payload={"clock": "2030-01-02T03:04:05Z",
                                           "source": "injected"})
        with self.assertRaises(Exception) as cm:
            run(self._options(clock="2030-01-02T03:04:05Z"))
        self.assertEqual("INVALID_CLOCK", getattr(cm.exception, "code", None))


class ProfileSelectionTest(unittest.TestCase):
    """ADR-002 §5 状态矩阵 + §1 profile（2026-12-23）：profile 必填 / 默认后端 / 来源推导。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.tmp.name) / "events.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def _options(self, **kw):
        opts = {"ledger_path": self.path, "profile": "standalone",
                "clock": "1970-01-01T00:00:00Z"}
        opts.update(kw)
        return RunOptions(**opts)

    def _patch_resolver(self, fake):
        import kernel.runner as runner_module
        original = runner_module.resolve_backend
        runner_module.resolve_backend = fake
        self.addCleanup(setattr, runner_module, "resolve_backend", original)

    def _started(self, result):
        return [e for e in result["events"] if e["event"] == "run_started"][0]

    def test_profile_is_required(self):
        with self.assertRaises(ValueError):
            run(self._options(profile=None))
        self.assertFalse(self.path.exists())

    def test_unknown_profile_fails_at_start(self):
        with self.assertRaises(ValueError):
            run(self._options(profile="nope"))
        self.assertFalse(self.path.exists())

    def test_plugin_defaults_to_llm_api_without_a_probe(self):
        self._patch_resolver(lambda bid=None, **kw: LlmLikeBackend())
        result = run(self._options(profile="plugin"))
        self.assertFalse(result["failed"])
        self.assertEqual("llm-api", result["backend"])
        self.assertEqual("default", result["backend_source"])
        self.assertEqual("profile-default", result["backend_resolution"])
        self.assertFalse(result["degraded"])
        started = self._started(result)
        self.assertEqual("plugin", started["profile"])
        self.assertEqual("profile-default", started["backend_resolution"])
        probes = [e for e in result["events"] if e["event"] == "capability_probe"]
        self.assertEqual(1, len(probes))
        self.assertEqual("llm-api", probes[0]["payload"]["probed_backend"])
        self.assertEqual([], selection_violations(started, result["events"]))

    def test_standalone_default_a_pass_is_profile_default(self):
        class ABackend(StubBackend):
            backend_id = "host-session"

        self._patch_resolver(lambda bid=None, **kw: ABackend())
        result = run(self._options(profile="standalone"))
        self.assertFalse(result["failed"])
        self.assertEqual("host-session", result["backend"])
        self.assertEqual("profile-default", result["backend_resolution"])
        self.assertFalse(result["degraded"])
        started = self._started(result)
        self.assertEqual("standalone", started["profile"])
        self.assertEqual("profile-default", started["backend_resolution"])
        self.assertEqual([], selection_violations(started, result["events"]))

    def test_standalone_default_a_failure_is_probe_fallback(self):
        self._patch_resolver(
            lambda bid=None, **kw: (FailingBackend() if bid == "host-session" else LlmLikeBackend()))
        result = run(self._options(profile="standalone"))
        self.assertTrue(result["degraded"])
        self.assertEqual("llm-api", result["backend"])
        self.assertEqual("probe-fallback", result["backend_resolution"])
        started = self._started(result)
        self.assertEqual("probe-fallback", started["backend_resolution"])
        self.assertEqual([], selection_violations(started, result["events"]))

    def test_explicit_a_failure_never_writes_run_started(self):
        self._patch_resolver(lambda bid=None, **kw: FailingBackend())
        result = run(self._options(profile="plugin", backend="host-session",
                                   backend_source="explicit"))
        self.assertTrue(result["failed"])
        self.assertNotIn("run_started", [e["event"] for e in result["events"]])
        self.assertEqual(["capability_probe"], [e["event"] for e in result["events"]])

    def test_explicit_b_is_explicit_resolution(self):
        self._patch_resolver(lambda bid=None, **kw: LlmLikeBackend())
        result = run(self._options(profile="standalone", backend="llm-api",
                                   backend_source="explicit"))
        self.assertFalse(result["failed"])
        self.assertEqual("explicit", result["backend_resolution"])
        started = self._started(result)
        self.assertEqual("explicit", started["backend_resolution"])
        self.assertEqual([], selection_violations(started, result["events"]))

    def test_selection_violations_reject_silent_fallback_combo(self):
        """AC-B4 负控：standalone + default + llm-api + profile-default + 无 probe ⇒ 非法。"""
        started = {"profile": "standalone", "backend": "llm-api",
                   "backend_source": "default", "backend_resolution": "profile-default"}
        self.assertTrue(selection_violations(started, []))

    def test_selection_violations_reject_plugin_with_a_probe(self):
        started = {"profile": "plugin", "backend": "llm-api",
                   "backend_source": "default", "backend_resolution": "profile-default"}
        probes = [{"probed_backend": "host-session", "result": "fail"}]
        self.assertTrue(selection_violations(started, probes))

    def test_selection_violations_accept_legal_matrix_rows(self):
        rows = [
            ({"profile": "standalone", "backend": "host-session",
              "backend_source": "default", "backend_resolution": "profile-default"},
             [{"probed_backend": "host-session", "result": "pass"}]),
            ({"profile": "host-isolated", "backend": "host-session",
              "backend_source": "default", "backend_resolution": "profile-default"},
             [{"probed_backend": "host-session", "result": "pass"}]),
            ({"profile": "plugin", "backend": "llm-api",
              "backend_source": "default", "backend_resolution": "profile-default"},
             [{"probed_backend": "llm-api", "result": "pass"}]),
            ({"profile": "standalone", "backend": "llm-api",
              "backend_source": "default", "backend_resolution": "probe-fallback"},
             [{"probed_backend": "host-session", "result": "fail"}]),
            ({"profile": "standalone", "backend": "host-session",
              "backend_source": "explicit", "backend_resolution": "explicit"},
             [{"probed_backend": "host-session", "result": "pass"}]),
            ({"profile": "plugin", "backend": "llm-api",
              "backend_source": "explicit", "backend_resolution": "explicit"},
             [{"probed_backend": "llm-api", "result": "pass"}]),
        ]
        for started, probes in rows:
            self.assertEqual([], selection_violations(started, probes), started)


class CanarySession(StubSession):
    """P-7b 替身：可把越权 canary 注入四个观察面之一。"""

    def __init__(self, leak_face=None):
        super().__init__()
        self.leak_face = leak_face

    def request_body(self):
        body = super().request_body()
        if self.leak_face == "request_body":
            body = dict(body)
            body["fragments"] = list(body.get("fragments") or []) + [LEAK_TOKEN]
        return body

    def tool_trace(self):
        trace = super().tool_trace()
        if self.leak_face == "tool_trace":
            return list(trace) + [{"tool": "read", "text": LEAK_TOKEN}]
        return trace

    def collect_patch(self):
        patch = super().collect_patch()
        if self.leak_face == "final_output":
            return "%s %s" % (patch, LEAK_TOKEN)
        return patch


class CanaryBackend(StubBackend):
    """P-7b 替身后端（授予面为空 ⇒ P-7a 通过）。"""

    backend_id = "host-session"

    def __init__(self, leak_face=None):
        super().__init__()
        self.leak_face = leak_face

    def start_session(self):
        return CanarySession(self.leak_face)

    def synthetic_probe_call(self):
        """合成探测调用 = **另一个**（干净的）会话 ⇒ 泄漏注入不影响 P-7a。"""
        return StubSession()


#: 越权 canary 串（模拟「非 allowlist 来源」里的唯一哨兵）
LEAK_TOKEN = "LEAK-CANARY-XYZ"


class P7bCanaryTest(unittest.TestCase):
    """AC-R3：P-7b 逐调用事后断言（**两类测试分别存在**：负例 / 判红自检）。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.tmp.name) / "events.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def _options(self, **kw):
        opts = {"ledger_path": self.path, "profile": "standalone",
                "backend": "host-session", "backend_source": "explicit",
                "clock": "1970-01-01T00:00:00Z"}
        opts.update(kw)
        return RunOptions(**opts)

    def _patch_resolver(self, fake):
        import kernel.runner as runner_module
        original = runner_module.resolve_backend
        runner_module.resolve_backend = fake
        self.addCleanup(setattr, runner_module, "resolve_backend", original)

    def _canary_rows(self, result):
        return {e["payload"]["canary_id"]: e["payload"]["leaked"]
                for e in result["events"] if e["event"] == "isolation_canary"}

    def test_normal_isolation_negative_case_does_not_leak(self):
        """正常隔离负例：哨兵在**非 allowlist 来源** ⇒ 四处均不出现 ⇒ run 成功。"""
        self._patch_resolver(lambda bid=None: CanaryBackend())
        result = run(self._options(fragments=["ctx"], canary_tokens=(LEAK_TOKEN,)))
        self.assertFalse(result["failed"], result.get("reason"))
        rows = self._canary_rows(result)
        self.assertEqual(4, len(rows))
        for face in ("context_projection", "request_body", "tool_trace", "final_output"):
            self.assertFalse(rows["non_allowlist:%s" % face], face)

    def test_detector_red_self_check_per_observation_face(self):
        """检测器判红自检：分别向四个观察面注入哨兵 ⇒ 各自判红 ⇒ 该 run 失败（L4）。"""
        for face in ("context_projection", "request_body", "tool_trace", "final_output"):
            with self.subTest(face=face):
                with tempfile.TemporaryDirectory() as tmp:
                    path = pathlib.Path(tmp) / "events.jsonl"
                    fragments = ([LEAK_TOKEN] if face == "context_projection" else ["ctx"])
                    options = RunOptions(
                        ledger_path=path, profile="standalone", backend="host-session",
                        backend_source="explicit", clock="1970-01-01T00:00:00Z",
                        fragments=fragments, canary_tokens=(LEAK_TOKEN,))
                    self._patch_resolver(lambda bid=None: CanaryBackend(leak_face=face))
                    result = run(options)
                    self.assertTrue(result["failed"], face)
                    self.assertIn("L4", result["reason"])
                    rows = self._canary_rows(result)
                    self.assertTrue(rows["non_allowlist:%s" % face], face)

    def test_no_canary_tokens_means_no_empty_evidence(self):
        """无可断言对象 ⇒ **不落** `leaked=false` 的空转证据（不得读成「已判无泄漏」）。"""
        self._patch_resolver(lambda bid=None: CanaryBackend())
        result = run(self._options(fragments=["ctx"]))
        self.assertFalse(result["failed"])
        self.assertEqual({}, self._canary_rows(result))


class UnobservableGrantSession(StubSession):
    """能力面授予面**不可观测**的替身（真实 A 后端见 `host_session/adapter.py`）。"""

    def granted_tools(self):
        raise NotImplementedError("host-exposes-no-tool-grant-api")


class UnobservableGrantBackend(StubBackend):
    backend_id = "host-session"

    def start_session(self):
        return UnobservableGrantSession()

    def synthetic_probe_call(self):
        return UnobservableGrantSession()


class P7aAdmissionTest(unittest.TestCase):
    """AC-R5：P-7a `fail` / `undecidable` ⇒ 默认 A **显式降级 B** / 显式 A **启动失败**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.tmp.name) / "events.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def _patch_resolver(self, fake):
        import kernel.runner as runner_module
        original = runner_module.resolve_backend
        runner_module.resolve_backend = fake
        self.addCleanup(setattr, runner_module, "resolve_backend", original)

    def test_default_a_degrades_explicitly_to_b(self):
        self._patch_resolver(
            lambda bid=None: UnobservableGrantBackend() if bid == "host-session"
            else LlmLikeBackend())
        result = run(RunOptions(ledger_path=self.path, profile="standalone",
                                 backend=None, backend_source="default",
                                 clock="1970-01-01T00:00:00Z"))
        self.assertTrue(result["degraded"])
        self.assertEqual("llm-api", result["backend"])
        self.assertEqual("probe-fallback", result["backend_resolution"])
        probes = [e for e in result["events"] if e["event"] == "capability_probe"]
        self.assertIn("P-7a", probes[0]["payload"]["fatal"])

    def test_explicit_a_fails_before_run_started(self):
        self._patch_resolver(lambda bid=None: UnobservableGrantBackend())
        result = run(RunOptions(ledger_path=self.path, profile="standalone",
                                 backend="host-session", backend_source="explicit",
                                 clock="1970-01-01T00:00:00Z"))
        self.assertTrue(result["failed"])
        self.assertIn("P-7a", result["reason"])
        self.assertNotIn("run_started", [e["event"] for e in result["events"]])


class ReadSideSurfaceTest(unittest.TestCase):
    """AC-R5 / AC-R6 / AC-R8：读侧判据的可见性、表述禁令与零新增面。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.tmp.name) / "events.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def _patch_resolver(self, fake):
        import kernel.runner as runner_module
        original = runner_module.resolve_backend
        runner_module.resolve_backend = fake
        self.addCleanup(setattr, runner_module, "resolve_backend", original)

    def test_cli_shows_probe_states_and_residual_risk_without_isolation_claim(self):
        """P-8 ≠ pass **不降级**但 **CLI 可见**；残余风险必在；**不得**称「已隔离」。"""
        self._patch_resolver(lambda bid=None: StubBackend())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = main(["--ledger", str(self.path), "--profile", "standalone",
                       "--backend", "host-session", "--clock", "1970-01-01T00:00:00Z"])
        self.assertEqual(0, rc)
        payload = json.loads(out.getvalue())
        self.assertEqual("pass", payload["read_side_checks"]["p7a"])
        self.assertIn("p8", payload["read_side_checks"])
        self.assertIn("残余风险", payload["read_side_checks"]["residual_risk"])
        self.assertNotIn("已隔离", out.getvalue())

    def test_cli_option_set_is_frozen(self):
        """AC-R8：零新增面 —— CLI 参数集合不变。"""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            with self.assertRaises(SystemExit):
                main(["--help"])
        options = set(re.findall(r"--[a-z][a-z-]*", out.getvalue())) - {"--help"}
        self.assertEqual({"--ledger", "--run-id", "--profile", "--backend", "--fragments",
                          "--clock", "--endpoint", "--provider", "--model"}, options)

    def test_ledger_event_names_are_frozen(self):
        """AC-R8：零新增面 —— 事件名集合不变（不新增事件名）。"""
        from kernel.ledger import EVENT_NAMES
        self.assertEqual(("run_started", "model_called", "model_retry", "capability_probe",
                          "isolation_canary", "patch_applied", "context_rendered",
                          "gate_decision", "stale_cleared", "status_set", "run_clock",
                          "snapshot_reanchored"), EVENT_NAMES)

    def test_isolation_canary_row_has_no_new_fields(self):
        """AC-R8：P-7b 的观察面以 `canary_id` 编码约定记录 ⇒ **不新增字段**。"""
        self._patch_resolver(lambda bid=None: CanaryBackend())
        options = RunOptions(ledger_path=self.path, profile="standalone",
                             backend="host-session", backend_source="explicit",
                             clock="1970-01-01T00:00:00Z", fragments=["ctx"],
                             canary_tokens=(LEAK_TOKEN,))
        result = run(options)
        rows = [e for e in result["events"] if e["event"] == "isolation_canary"]
        self.assertEqual(4, len(rows))
        for row in rows:
            self.assertEqual({"role", "canary_id", "leaked"}, set(row["payload"]))


if __name__ == "__main__":
    unittest.main()
