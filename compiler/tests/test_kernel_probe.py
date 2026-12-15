"""能力探测与隔离哨兵（ADR-002 §4 / AC-B6 / AC-B7）。

⚠️ 每条判据都带**反例自检**：探测必须是行为化的（自证式 / 恒真 ⇒ 红），哨兵检测器
必须幂等。

用法：``python3 -m unittest discover -s compiler/tests -p "test_kernel_probe.py"``
"""
import importlib.util
import pathlib
import sys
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
from kernel.backends.llm_api.adapter import LlmApiBackend  # noqa: E402
from kernel.canary import SentinelDetector, detect_forbidden  # noqa: E402
from kernel.probe import FATAL_PROBES, fatal_failures, probe_capabilities  # noqa: E402


class FakeSession(BackendSession):
    def __init__(self, refused: bool, reason: str = "policy denied"):
        super().__init__("fake-1")
        self.refused = refused
        self.reason = reason
        self.body = {}
        self.trace = []

    def feed(self, fragments):
        self.body = {"fragments": list(fragments)}

    def collect_patch(self):
        return ""

    def restrict_tools(self, names):
        self.trace.append({"restricted": list(names)})

    def observe_provider_model(self):
        return ("prov", "mod")

    def request_body(self):
        return self.body

    def tool_trace(self):
        return self.trace

    def call_tool(self, name):
        return {"refused": self.refused, "reason": self.reason}


class FakeBackend:
    backend_id = "fake"

    def __init__(self, refused: bool = True, reason: str = "policy denied", start_error=None):
        self.refused = refused
        self.reason = reason
        self.start_error = start_error

    def start_session(self):
        if self.start_error:
            raise self.start_error
        return FakeSession(self.refused, self.reason)

    def probe_capabilities(self):
        return {}


class ObservableSession(FakeSession):
    """实现 P-4 观测的替身。"""

    def context_injection(self):
        return {"sources": ["AGENTS.md"]}


class ObservableBackend(FakeBackend):
    """实现 P-4 / P-6 观测的替身。"""

    def start_session(self):
        return ObservableSession(self.refused, self.reason)

    def concurrency_fact(self):
        return {"active_sessions": 3}


class ProbeTest(unittest.TestCase):
    def test_every_probe_item_is_recorded(self):
        result = probe_capabilities(FakeBackend())
        for key in ("P-1", "P-2", "P-3", "P-4", "P-5", "P-6"):
            self.assertIn(key, result)

    def test_negative_control_must_be_refused_by_policy(self):
        """AC-B6 反例③：负控 = 调用本应被禁的工具**必须失败**。"""
        ok = probe_capabilities(FakeBackend(refused=True))
        self.assertTrue(ok["P-2"]["ok"])
        bad = probe_capabilities(FakeBackend(refused=False))
        self.assertFalse(bad["P-2"]["ok"])

    def test_missing_capability_is_not_a_refusal(self):
        """「宿主没有这个能力」**不得**当成「宿主拒绝了这次调用」（否则是自证式探测）。"""
        result = probe_capabilities(FakeBackend(refused=False, reason="host-exposes-no-tool-call-api"))
        self.assertFalse(result["P-2"]["ok"])
        self.assertIn("P-2", fatal_failures(result))

    def test_fatal_set_is_p1_p2_p5(self):
        """§4.3：致命集合 = P-1 / P-2 / P-5。"""
        self.assertEqual(("P-1", "P-2", "P-5"), FATAL_PROBES)
        probes = {k: {"ok": True} for k in FATAL_PROBES}
        self.assertEqual([], fatal_failures(probes))
        probes["P-5"] = {"ok": False}
        self.assertEqual(["P-5"], fatal_failures(probes))

    def test_cannot_start_session_is_fatal(self):
        result = probe_capabilities(FakeBackend(start_error=RuntimeError("no host")))
        self.assertFalse(result["P-1"]["ok"])
        self.assertIn("P-1", fatal_failures(result))

    def test_non_fatal_items_are_still_recorded(self):
        """P-4 / P-6 非致命，但**必须记录**。"""
        result = probe_capabilities(FakeBackend())
        for key in ("P-4", "P-6"):
            self.assertTrue(result[key]["detail"], "%s 必须留痕" % key)

    def test_p4_observes_context_injection_not_constant(self):
        """AC-P2-4：P-4 走真实观测（不是常量 `_ok`）。"""
        ok = probe_capabilities(ObservableBackend())
        self.assertTrue(ok["P-4"]["ok"])
        self.assertIn("AGENTS.md", ok["P-4"]["detail"])
        bad = probe_capabilities(FakeBackend())  # 观测不到 ⇒ 不得恒真通过
        self.assertFalse(bad["P-4"]["ok"])

    def test_p4_flags_design_artifact_injection(self):
        class Leaky(ObservableSession):
            def context_injection(self):
                return {"sources": ["x"], "contains_design_artifact": True}

        class LeakyBackend(ObservableBackend):
            def start_session(self):
                return Leaky(self.refused, self.reason)

        self.assertFalse(probe_capabilities(LeakyBackend())["P-4"]["ok"])

    def test_p6_observes_concurrency_fact_not_constant(self):
        ok = probe_capabilities(ObservableBackend())
        self.assertTrue(ok["P-6"]["ok"])
        self.assertIn("active_sessions", ok["P-6"]["detail"])
        bad = probe_capabilities(FakeBackend())
        self.assertFalse(bad["P-6"]["ok"])

    def test_non_fatal_probe_failures_are_not_fatal(self):
        result = probe_capabilities(FakeBackend())
        fatal = fatal_failures(result)
        self.assertNotIn("P-4", fatal)
        self.assertNotIn("P-6", fatal)

    def test_b_backend_has_no_capability_probe(self):
        """AC-B6：P-1…P-6 为 A 后端专属 ⇒ B 后端返回 {} 且无致命项。"""
        self.assertEqual({}, probe_capabilities(LlmApiBackend()))
        self.assertEqual([], fatal_failures({}))

    def test_states_are_recorded(self):
        """ADR-002 §4.6：结果带三态 `state`（`pass` / `fail` / `undecidable`）。"""
        ok = probe_capabilities(FakeBackend(refused=True))
        self.assertEqual("pass", ok["P-1"]["state"])
        self.assertEqual("pass", ok["P-2"]["state"])
        undecidable = probe_capabilities(
            FakeBackend(refused=False, reason="host-exposes-no-tool-call-api"))
        self.assertEqual("undecidable", undecidable["P-2"]["state"])
        self.assertFalse(undecidable["P-2"]["ok"])


class CanaryTest(unittest.TestCase):
    def test_detector_is_idempotent(self):
        detector = SentinelDetector("SENTINEL-XYZ")
        text = "请求体里没有 SENTINEL-XYZ"
        self.assertEqual(detector(text), detector(text))

    def test_detector_finds_forbidden_content(self):
        self.assertTrue(detect_forbidden("读到了 VOICE-RAW", forbidden=("VOICE-RAW",)))
        self.assertFalse(detect_forbidden("干净的内容", forbidden=("VOICE-RAW",)))

    def test_scan_covers_body_and_trace(self):
        detector = SentinelDetector("SENTINEL-XYZ")
        self.assertTrue(detector.scan({"fragments": ["含 SENTINEL-XYZ"]}))
        self.assertTrue(detector.scan([{"tool": "SENTINEL-XYZ"}]))
        self.assertFalse(detector.scan({"fragments": ["干净"]}, [{"tool": "read"}]))

    def test_detector_is_not_vacuous(self):
        """反向自检：检测器必须能报出阳性（否则「无泄漏」恒真）。"""
        self.assertTrue(SentinelDetector("X")(str(["X"])))


if __name__ == "__main__":
    unittest.main()
