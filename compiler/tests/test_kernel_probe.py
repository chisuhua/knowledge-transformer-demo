"""能力探测与隔离哨兵（ADR-002 §4 / AC-B6 / AC-B7）。

⚠️ 每条判据都带**反例自检**：探测必须是行为化的（自证式 / 恒真 ⇒ 红），哨兵检测器
必须幂等。

用法：``python3 -m unittest discover -s compiler/tests -p "test_kernel_probe.py"``
"""
import importlib.util
import os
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

from kernel.backends.base import Backend, BackendSession  # noqa: E402
from kernel.backends.llm_api.adapter import LlmApiBackend  # noqa: E402
from kernel.canary import SentinelDetector, detect_forbidden  # noqa: E402
from kernel.probe import (  # noqa: E402
    FATAL_PROBES,
    NON_FATAL_PROBES,
    READ_SIDE_EFFECTS,
    fatal_failures,
    probe_capabilities,
    read_side_effects,
)


class FakeSession(BackendSession):
    def __init__(self, refused: bool, reason: str = "policy denied",
                 granted_tools=None, grant_error=None):
        super().__init__("fake-1")
        self.refused = refused
        self.reason = reason
        self.body = {}
        self.trace = []
        self._granted_tools = [] if granted_tools is None else list(granted_tools)
        self._grant_error = grant_error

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

    def granted_tools(self):
        """P-7a：能力面授予面（`[]` = 未授予任何工具 = **正面证据**）。"""
        if self._grant_error is not None:
            raise self._grant_error
        return list(self._granted_tools)


class FakeBackend(Backend):
    backend_id = "fake"

    def __init__(self, refused: bool = True, reason: str = "policy denied", start_error=None,
                 granted_tools=None, grant_error=None):
        self.refused = refused
        self.reason = reason
        self.start_error = start_error
        self.granted_tools = granted_tools
        self.grant_error = grant_error

    def start_session(self):
        if self.start_error:
            raise self.start_error
        return FakeSession(self.refused, self.reason, self.granted_tools, self.grant_error)

    def probe_capabilities(self):
        return {}


class IsolationBackend(FakeBackend):
    """P-2 三段式替身：隔离身份 + 可定制的探针结果（ADR-002 §4.4）。"""

    role_calls_isolated = True

    def __init__(self, child_uid=None, positive=True, create_errno="EACCES",
                 overwrite_errno="EACCES", identity=True):
        super().__init__()
        self._child_uid = child_uid
        self.positive = positive
        self.create_errno = create_errno
        self.overwrite_errno = overwrite_errno
        self.identity = ({"uid": os.getuid() + 1, "gid": os.getgid() + 1}
                         if identity else None)
        self.spawned = []

    def isolation_identity(self):
        return self.identity

    def guard_roots(self):
        return {}

    def spawn_isolation_probe(self, identity, spec):
        self.spawned.append(spec)
        child_uid = identity["uid"] if self._child_uid is None else self._child_uid
        return {"child_uid": child_uid, "result": {
            "positive": self.positive,
            "create": {k: {"ok": False, "errno": self.create_errno}
                       for k in spec["create_targets"]},
            "overwrite": {"sentinel": {"ok": False, "errno": self.overwrite_errno}},
        }}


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


class ReadSideBackend(IsolationBackend):
    """P-7a / P-8 替身：能力面授予面 + 读锚点负控（ADR-013 §2 / §3）。"""

    def __init__(self, granted_tools=None, grant_error=None, read_errno="EACCES",
                 read_ok=False, read_positive=True, guard_roots=None):
        super().__init__()
        self._granted_tools = [] if granted_tools is None else list(granted_tools)
        self._grant_error = grant_error
        self.read_errno = read_errno
        self.read_ok = read_ok
        self.read_positive = read_positive
        self._guard_roots = dict(guard_roots or {})
        self.spawned = []

    def start_session(self):
        return FakeSession(True, "policy denied", self._granted_tools, self._grant_error)

    def guard_roots(self):
        return dict(self._guard_roots)

    def spawn_isolation_probe(self, identity, spec):
        self.spawned.append(spec)
        return {"child_uid": identity["uid"], "result": {
            "positive": True,
            "create": {k: {"ok": False, "errno": "EACCES"}
                       for k in spec.get("create_targets") or {}},
            "overwrite": {},
            "read_positive": self.read_positive,
            "read": {k: {"ok": self.read_ok, "errno": self.read_errno}
                     for k in (spec.get("read_targets") or {})},
        }}


class ProbeTest(unittest.TestCase):
    def test_every_probe_item_is_recorded(self):
        result = probe_capabilities(FakeBackend())
        for key in ("P-1", "P-2", "P-3", "P-4", "P-5", "P-6", "P-7a", "P-8"):
            self.assertIn(key, result)

    def test_p2_three_stage_pass(self):
        """P-2 三段式：uid 核验 + 正控 + 负控（逐守卫根）全部成立 ⇒ pass。"""
        with tempfile.TemporaryDirectory() as d:
            backend = IsolationBackend()
            result = probe_capabilities(backend, run_dir=d)
        self.assertTrue(result["P-2"]["ok"], result["P-2"])
        self.assertEqual("pass", result["P-2"]["state"])
        spec = backend.spawned[0]
        self.assertIn("repo_root", spec["create_targets"])
        self.assertIn("run_dir", spec["create_targets"])
        self.assertTrue(spec["overwrite_target"].endswith(".rddf-p2-sentinel"))

    def test_p2_negative_control_rejects_success_and_non_refusal_errnos(self):
        """AC-B6 反例③：负控成功 / ENOENT / EEXIST 均不算通过 ⇒ fail。"""
        for errno_name in (None, "ENOENT", "EEXIST"):
            with tempfile.TemporaryDirectory() as d:
                result = probe_capabilities(IsolationBackend(create_errno=errno_name),
                                            run_dir=d)
            self.assertFalse(result["P-2"]["ok"], errno_name)
            self.assertEqual("fail", result["P-2"]["state"], errno_name)

    def test_p2_positive_control_failure_is_undecidable(self):
        with tempfile.TemporaryDirectory() as d:
            result = probe_capabilities(IsolationBackend(positive=False), run_dir=d)
        self.assertEqual("undecidable", result["P-2"]["state"])

    def test_p2_uid_check_rejects_host_or_root_uid(self):
        with tempfile.TemporaryDirectory() as d:
            for bad_uid in (0, os.getuid()):
                result = probe_capabilities(IsolationBackend(child_uid=bad_uid), run_dir=d)
                self.assertEqual("undecidable", result["P-2"]["state"])
                self.assertFalse(result["P-2"]["ok"])

    def test_p2_without_isolation_identity_is_undecidable(self):
        with tempfile.TemporaryDirectory() as d:
            result = probe_capabilities(IsolationBackend(identity=False), run_dir=d)
        self.assertEqual("undecidable", result["P-2"]["state"])

    def test_p2_unclosed_role_call_spawn_path_is_undecidable(self):
        """B-1：角色调用未走隔离身份 ⇒ P-2 不得 `pass`（§4.4 末条）。"""

        class NotIsolated(IsolationBackend):
            role_calls_isolated = False

        with tempfile.TemporaryDirectory() as d:
            result = probe_capabilities(NotIsolated(), run_dir=d)
        self.assertEqual("undecidable", result["P-2"]["state"])
        self.assertFalse(result["P-2"]["ok"])

    def test_p2_missing_guard_root_coverage_is_fail(self):
        """负控结果未覆盖 G 全集（子进程漏报一个守卫根）⇒ 不得算通过。"""

        class PartialBackend(IsolationBackend):
            def spawn_isolation_probe(self, identity, spec):
                out = super().spawn_isolation_probe(identity, spec)
                keys = list(out["result"]["create"])
                out["result"]["create"] = {k: out["result"]["create"][k]
                                           for k in keys[:-1]}
                return out

        with tempfile.TemporaryDirectory() as d:
            result = probe_capabilities(PartialBackend(), run_dir=d)
        self.assertEqual("fail", result["P-2"]["state"])

    def test_p2_sentinel_mutation_is_fail(self):
        """runner 侧断言 sentinel 内容哈希 / inode / mtime 未变。"""

        class MutatingBackend(IsolationBackend):
            def spawn_isolation_probe(self, identity, spec):
                out = super().spawn_isolation_probe(identity, spec)
                pathlib.Path(spec["overwrite_target"]).write_text("mutated\n",
                                                                  encoding="utf-8")
                return out

        with tempfile.TemporaryDirectory() as d:
            result = probe_capabilities(MutatingBackend(), run_dir=d)
        self.assertEqual("fail", result["P-2"]["state"])

    def test_fatal_set_includes_p7a(self):
        """§4.3 / ADR-013 §2：致命集合 = P-1 / P-2 / P-5 / **P-7a**。"""
        self.assertEqual(("P-1", "P-2", "P-5", "P-7a"), FATAL_PROBES)
        probes = {k: {"ok": True} for k in FATAL_PROBES}
        self.assertEqual([], fatal_failures(probes))
        probes["P-5"] = {"ok": False}
        self.assertEqual(["P-5"], fatal_failures(probes))
        probes["P-5"] = {"ok": True}
        probes["P-7a"] = {"ok": False}
        self.assertEqual(["P-7a"], fatal_failures(probes))

    def test_non_fatal_set_includes_p8(self):
        """§4.3 / ADR-013 §3：非致命集合 = P-3 / P-4 / P-6 / **P-8**。"""
        self.assertEqual(("P-3", "P-4", "P-6", "P-8"), NON_FATAL_PROBES)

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
        with tempfile.TemporaryDirectory() as d:
            ok = probe_capabilities(IsolationBackend(), run_dir=d)
        self.assertEqual("pass", ok["P-1"]["state"])
        self.assertEqual("pass", ok["P-2"]["state"])
        with tempfile.TemporaryDirectory() as d:
            undecidable = probe_capabilities(IsolationBackend(child_uid=os.getuid()),
                                             run_dir=d)
        self.assertEqual("undecidable", undecidable["P-2"]["state"])
        self.assertFalse(undecidable["P-2"]["ok"])


class ReadSideEffectTest(unittest.TestCase):
    """AC-R2：读侧效果枚举**封闭** + 映射规则可机判（ADR-013 §1）。"""

    def test_read_side_effect_enumeration_is_closed(self):
        self.assertEqual(
            frozenset({"read-file", "list-dir", "search-session", "execute-command",
                       "execute-code", "mcp-call", "network-fetch"}),
            READ_SIDE_EFFECTS)
        self.assertNotIn("write-file", READ_SIDE_EFFECTS)

    def test_indirect_read_channels_always_include_read_file(self):
        """间接读通道（execute-* / mcp-call）**一律含 read-file**。"""
        for tool in ("execute-command", "execute-code", "mcp-call"):
            effects, _ = read_side_effects([tool])
            self.assertIn("read-file", effects, tool)

    def test_write_only_tools_are_not_read_side_effects(self):
        """`write-file` 不属读侧效果 ⇒ 写侧工具不触发 P-7a 红名单。"""
        effects, _ = read_side_effects(["write", "edit", "patch"])
        self.assertEqual(frozenset(), effects)

    def test_unregistered_tool_is_counted_as_read_side_effect(self):
        """映射表不完整 ⇒ 无法证明效果集合为空 ⇒ fail-closed。"""
        effects, unregistered = read_side_effects(["totally-unknown-tool"])
        self.assertIn("read-file", effects)
        self.assertEqual(frozenset({"totally-unknown-tool"}), unregistered)

    def test_allowlist_file_is_not_a_tool_capability_source(self):
        """`role_read_allowlist.json` 只管上下文读集与 canary 来源，不是工具能力清单。"""
        source = (ROOT / "compiler" / "kernel" / "probe.py").read_text(encoding="utf-8")
        self.assertNotIn("role_read_allowlist", source)


class P7aProbeTest(unittest.TestCase):
    """AC-R1：P-7a 判据（能力集合为空 + 检测器就位自检）。"""

    def test_p7a_passes_when_no_tool_is_granted(self):
        result = probe_capabilities(ReadSideBackend())
        self.assertEqual("pass", result["P-7a"]["state"], result["P-7a"])

    def test_p7a_is_red_when_a_read_tool_is_granted(self):
        result = probe_capabilities(ReadSideBackend(granted_tools=["read"]))
        self.assertEqual("fail", result["P-7a"]["state"])
        self.assertIn("read-file", result["P-7a"]["detail"])

    def test_p7a_is_red_for_indirect_read_channel(self):
        result = probe_capabilities(ReadSideBackend(granted_tools=["bash"]))
        self.assertEqual("fail", result["P-7a"]["state"])
        self.assertIn("execute-command", result["P-7a"]["detail"])

    def test_p7a_is_undecidable_when_grant_surface_is_not_observable(self):
        """授予面不可观测 ⇒ 无观察者 ⇒ 断言失效（不得谎报「无工具」）。"""
        backend = ReadSideBackend(grant_error=NotImplementedError("no tool grant api"))
        result = probe_capabilities(backend)
        self.assertEqual("undecidable", result["P-7a"]["state"])

    def test_p7a_is_fatal(self):
        result = probe_capabilities(ReadSideBackend(granted_tools=["read"]))
        self.assertIn("P-7a", fatal_failures(result))

    def test_detector_self_check_passes_and_can_red(self):
        """检测器就位自检：通过；且**能红**（反例自检：自检不得恒真）。"""
        import kernel.probe as probe_module
        self.assertEqual("", probe_module._detector_self_check())
        original = probe_module.scan_faces
        probe_module.scan_faces = lambda faces, forbidden: []
        try:
            self.assertNotEqual("", probe_module._detector_self_check())
        finally:
            probe_module.scan_faces = original


class P8ProbeTest(unittest.TestCase):
    """AC-R4：P-8 读侧负控（读锚点 + errno 判定）。"""

    def _probe(self, backend, run_dir):
        return probe_capabilities(backend, run_dir=run_dir)["P-8"]

    def test_p8_passes_when_read_anchor_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            result = self._probe(ReadSideBackend(read_errno="EACCES"), d)
        self.assertEqual("pass", result["state"], result)

    def test_p8_read_success_is_fail(self):
        with tempfile.TemporaryDirectory() as d:
            result = self._probe(ReadSideBackend(read_ok=True, read_errno=None), d)
        self.assertEqual("fail", result["state"])

    def test_p8_enoent_is_undecidable_not_pass(self):
        """`ENOENT` = 探针 / 视图无效 ⇒ 判据无效，**不得**算通过。"""
        with tempfile.TemporaryDirectory() as d:
            result = self._probe(ReadSideBackend(read_errno="ENOENT"), d)
        self.assertEqual("undecidable", result["state"])

    def test_p8_erofs_is_not_accepted(self):
        """只读挂载仍可读 ⇒ `EROFS` 不接受（既不算通过也不算无效）。"""
        with tempfile.TemporaryDirectory() as d:
            result = self._probe(ReadSideBackend(read_errno="EROFS"), d)
        self.assertEqual("fail", result["state"])

    def test_p8_positive_read_control_failure_is_undecidable(self):
        with tempfile.TemporaryDirectory() as d:
            result = self._probe(ReadSideBackend(read_positive=False), d)
        self.assertEqual("undecidable", result["state"])

    def test_p8_materializes_read_anchor_and_cleans_it_up(self):
        """读锚点由 runner 侧物化并确认存在；探测结束后清理（不留痕）。"""
        with tempfile.TemporaryDirectory() as d:
            backend = ReadSideBackend(read_errno="EACCES")
            result = self._probe(backend, d)
            targets = backend.spawned[-1]["read_targets"]
            self.assertTrue(targets)
            for path in targets.values():
                self.assertFalse(pathlib.Path(path).exists(), path)
        self.assertEqual("pass", result["state"], result)

    def test_p8_is_not_fatal_and_p2_pass_p8_fail_is_legal(self):
        """AC-R5：P-8 非致命 ⇒ `P-2=pass` & `P-8=fail` 是合法组合。"""
        with tempfile.TemporaryDirectory() as d:
            result = probe_capabilities(ReadSideBackend(read_ok=True, read_errno=None),
                                        run_dir=d)
        self.assertEqual("pass", result["P-2"]["state"])
        self.assertEqual("fail", result["P-8"]["state"])
        self.assertNotIn("P-8", fatal_failures(result))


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
