"""runner prompt 模式接线：legacy 兼容、快照、字节域、fail-closed。"""
import hashlib
import importlib.util
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
_KERNEL_DIR = ROOT / "compiler" / "kernel"
if "kernel" not in sys.modules:
    _spec = importlib.util.spec_from_file_location(
        "kernel", _KERNEL_DIR / "__init__.py", submodule_search_locations=[str(_KERNEL_DIR)])
    _module = importlib.util.module_from_spec(_spec)
    sys.modules["kernel"] = _module
    _spec.loader.exec_module(_module)

from kernel.backends.base import BackendSession  # noqa: E402
from kernel.prompt import PromptCall, PromptError  # noqa: E402
from kernel.runner import RunOptions, run  # noqa: E402


class StubSession(BackendSession):
    def __init__(self):
        super().__init__("stub-1")
        self.body = {}

    def feed(self, fragments):
        self.body = {"fragments": list(fragments)}

    def collect_patch(self):
        return "patch"

    def restrict_tools(self, names):
        pass

    def observe_provider_model(self):
        return ("prov", "mod")

    def request_body(self):
        return self.body

    def tool_trace(self):
        return []

    def call_tool(self, name):
        return {"refused": True, "reason": "denied"}


class StubBackend:
    backend_id = "stub"
    capability_probe_applicable = False

    def __init__(self):
        self.sessions = []

    def start_session(self):
        session = StubSession()
        self.sessions.append(session)
        return session

    def probe_capabilities(self):
        return {"call-shape": "stub"}


class PromptRunnerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)
        self.path = self.dir / "events.jsonl"
        self.backend = StubBackend()
        import kernel.runner as runner_module

        original = runner_module.resolve_backend
        runner_module.resolve_backend = lambda bid=None, **kw: self.backend
        self.addCleanup(setattr, runner_module, "resolve_backend", original)

    def tearDown(self):
        self.tmp.cleanup()

    def _options(self, **kw):
        opts = {"ledger_path": self.path, "profile": "standalone", "backend": "host-session",
                "backend_source": "explicit", "clock": "1970-01-01T00:00:00Z"}
        opts.update(kw)
        return RunOptions(**opts)

    def _call(self, **kw):
        base = dict(domain="design", scenario_id="design-specifier-draft",
                    stage="S1_SPEC_DRAFT", role="specifier", instance="specifier-1",
                    variant="default", attempt=1, version=1,
                    k2='{"requirement":"x"}')
        base.update(kw)
        return PromptCall(**base)

    def test_legacy_run_without_prompt_unchanged(self):
        result = run(self._options(fragments=["x"]))
        self.assertNotIn("context_rendered", [e["event"] for e in result["events"]])
        called = [e for e in result["events"] if e["event"] == "model_called"][-1]
        self.assertNotIn("prompt_ref", called["payload"])
        self.assertNotIn("prompt_hash", called["payload"])
        self.assertNotIn("prompt_source", called["payload"])
        self.assertEqual(["x"], self.backend.sessions[-1].request_body()["fragments"])

    def test_prompt_mode_ledger_snapshot_and_request_body(self):
        result = run(self._options(prompt=self._call()))
        events = result["events"]
        self.assertIn("context_rendered", [e["event"] for e in events])
        rendered = [e for e in events if e["event"] == "context_rendered"][-1]["payload"]
        self.assertEqual("specifier", rendered["role"])
        self.assertEqual(1, rendered["attempt"])
        self.assertTrue(rendered["context_hash"].startswith("sha256:"))

        called = [e for e in events if e["event"] == "model_called"][-1]["payload"]
        self.assertEqual("explicit_pin", called["prompt_source"])
        self.assertEqual("design-specifier-draft", called["prompt_ref"]["scenario_id"])
        self.assertEqual(1, called["prompt_ref"]["version"])
        self.assertTrue(called["prompt_ref"]["content_hash"].startswith("sha256:"))

        fragments = self.backend.sessions[-1].request_body()["fragments"]
        self.assertEqual(1, len(fragments))
        expected_hash = "sha256:" + hashlib.sha256(
            fragments[0].encode("utf-8")).hexdigest()
        self.assertEqual(expected_hash, called["prompt_hash"])

        snapshot = self.dir / "raw" / "specifier-1.prompt.txt"
        self.assertTrue(snapshot.is_file())
        self.assertEqual(fragments[0], snapshot.read_text(encoding="utf-8"))
        self.assertEqual(called["prompt_hash"],
                         "sha256:" + hashlib.sha256(snapshot.read_bytes()).hexdigest())

    def test_render_failure_fail_closed_before_session(self):
        with self.assertRaises(PromptError):
            run(self._options(prompt=self._call(scenario_id="missing-scenario")))
        self.assertEqual([], self.backend.sessions)
        self.assertFalse(self.path.exists())
        self.assertFalse((self.dir / "raw" / "specifier-1.prompt.txt").exists())

    def test_multiple_fragments_rejected_in_prompt_mode(self):
        with self.assertRaises(PromptError):
            run(self._options(fragments=["a"], prompt=self._call()))

    def test_snapshot_path_rejects_bad_role(self):
        with self.assertRaises(PromptError):
            run(self._options(prompt=self._call(role="a/b")))
        self.assertEqual([], self.backend.sessions)

    def test_attempt_must_be_positive_int(self):
        with self.assertRaises(PromptError):
            run(self._options(prompt=self._call(attempt=0)))

    def test_non_prompt_call_rejected_with_prompt_error(self):
        with self.assertRaises(PromptError):
            run(self._options(prompt=object()))
        self.assertEqual([], self.backend.sessions)

    def test_binding_key_mismatch_rejected(self):
        for kw in ({"stage": "S9_OTHER"}, {"role": "writer"},
                   {"variant": "v2"}, {"domain": "plan"}):
            with self.assertRaises(PromptError):
                run(self._options(prompt=self._call(**kw)))
        self.assertEqual([], self.backend.sessions)


if __name__ == "__main__":
    unittest.main()
