"""run 编排（ADR-002 §5：降级可见 + run 级不可变）。

⚠️ 探测事件在 `run_started` **之前**（降级只发生在 run 开始前 ⇒ 探测不过就不开工）。

用法：``python3 -m unittest discover -s compiler/tests -p "test_kernel_runner.py"``
"""
import importlib.util
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
# 把 `compiler/kernel` 注册成可导入包（**不**用 sys.path 注入：AC2(i) 禁它）
_KERNEL_DIR = ROOT / "compiler" / "kernel"
if "kernel" not in sys.modules:
    _spec = importlib.util.spec_from_file_location(
        "kernel", _KERNEL_DIR / "__init__.py", submodule_search_locations=[str(_KERNEL_DIR)])
    _module = importlib.util.module_from_spec(_spec)
    sys.modules["kernel"] = _module
    _spec.loader.exec_module(_module)

from kernel.backends.base import BackendSession  # noqa: E402
from kernel.runner import RunOptions, run  # noqa: E402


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


class StubBackend:
    """探测**全部通过**的替身（负控由 FakeBackend 承担）。"""

    backend_id = "stub"

    def start_session(self):
        return StubSession()

    def probe_capabilities(self):
        return {}


class FailingBackend:
    """P-1 不可满足（开不出会话）的替身。"""

    backend_id = "host-session"

    def start_session(self):
        raise RuntimeError("cannot start")

    def probe_capabilities(self):
        return {}


class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.tmp.name) / "events.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def _options(self, **kw):
        opts = {"ledger_path": self.path, "backend": "host-session", "backend_source": "explicit"}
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
        self.assertEqual("run_started", events[1])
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


if __name__ == "__main__":
    unittest.main()
