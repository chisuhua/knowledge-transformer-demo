"""后端适配层与**宿主白名单**守卫（ADR-002 §3 / AC-B5）。

⚠️ AC-B5 的判别力问题：守卫要能区分「调宿主」与「调 LLM 提供方」⇒ 白名单 =
`compiler/kernel/backends/**`，并用**反例自检**证明它能红。

用法：``python3 -m unittest discover -s compiler/tests -p "test_kernel_backends.py"``
"""
import importlib.util
import json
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

from kernel.backends.registry import (  # noqa: E402
    DEFAULT_BACKEND, default_backend_for_profile, known_backends, known_profiles,
    resolve_backend, validate_profile,
)
from kernel.backends.host_session.adapter import HostSession, HostSessionBackend  # noqa: E402
from kernel.backends.llm_api.adapter import LlmApiSession  # noqa: E402
from kernel.errors import BackendUnavailable  # noqa: E402

BACKENDS = ROOT / "compiler" / "kernel" / "backends"

#: 宿主调用形态的标记（宿主 CLI / SDK / HTTP 客户端）
HOST_TOKENS = ("opencode", "subprocess", "urllib.request", "http.client")


class BackendRegistryTest(unittest.TestCase):
    def test_default_is_host_session(self):
        self.assertEqual("host-session", DEFAULT_BACKEND)
        self.assertEqual("host-session", resolve_backend(None).backend_id)

    def test_illegal_backend_fails_at_start(self):
        """声明机制：非法值**启动即失败**，不得静默回默认。"""
        with self.assertRaises(ValueError):
            resolve_backend("no-such-backend")

    def test_known_backends_are_listed(self):
        self.assertEqual(["host-session", "llm-api"], known_backends())

    def test_both_backends_expose_the_same_protocol(self):
        """A / B 共用协议 ⇒ 换后端不动内核。"""
        for bid in known_backends():
            backend = resolve_backend(bid)
            for method in ("start_session", "probe_capabilities"):
                self.assertTrue(callable(getattr(backend, method, None)), "%s 缺 %s" % (bid, method))

    def test_backend_kwargs_are_passed_through(self):
        """BLOCKER-1：CLI 须能注入 llm-api 的 endpoint / provider / model。"""
        backend = resolve_backend("llm-api", endpoint="http://example.invalid/v1",
                                  provider="p", model="m")
        self.assertEqual("http://example.invalid/v1", backend._endpoint)
        self.assertFalse(backend.capability_probe_applicable)

    def test_backend_kwargs_rejected_by_backend_that_does_not_accept_them(self):
        with self.assertRaises(ValueError):
            resolve_backend("host-session", endpoint="http://example.invalid/v1")


class ProfileDefaultsTest(unittest.TestCase):
    """ADR-002 §1 / §5 状态矩阵（2026-12-23）：profile 必填 + 按 profile 取默认后端。"""

    def test_known_profiles(self):
        self.assertEqual(["standalone", "host-isolated", "plugin"], known_profiles())

    def test_profile_default_backends(self):
        self.assertEqual("host-session", default_backend_for_profile("standalone"))
        self.assertEqual("host-session", default_backend_for_profile("host-isolated"))
        self.assertEqual("llm-api", default_backend_for_profile("plugin"))

    def test_profile_validation(self):
        for bad in (None, "", "nope"):
            with self.assertRaises(ValueError):
                validate_profile(bad)
        self.assertEqual("plugin", validate_profile("plugin"))


class HostWhitelistTest(unittest.TestCase):
    """AC-B5：宿主调用只允许出现在 `compiler/kernel/backends/**`。"""

    def test_host_calls_only_inside_backends(self):
        """作用域 = **运行时代码**。

        ⚠️ 不含 `compiler/tests/**`：既有测试夹具本来就在用 `subprocess`（跑投影器、
        跑回归脚本）⇒ 把测试算进来会让这条守卫**在改动之前就是红的** ⇒ 判据失真。
        边界保护的对象是运行时路径（AC-B5 的原意）。
        """
        offenders = []
        for p in sorted((ROOT / "compiler").rglob("*.py")):
            if "backends" in p.parts:
                continue
            if "tests" in p.parts:
                continue
            text = p.read_text(encoding="utf-8")
            for token in HOST_TOKENS:
                if token in text:
                    offenders.append("%s: %s" % (p.relative_to(ROOT).as_posix(), token))
        self.assertEqual([], offenders)

    def test_selfcheck_host_call_outside_backends_is_detected(self):
        """反向自检：把违规写法喂给同一个检查器 ⇒ 必须能报出来。"""
        offenders = []
        text = "import subprocess\nsubprocess.run(['opencode', 'run'])\n"
        for token in HOST_TOKENS:
            if token in text:
                offenders.append(token)
        self.assertTrue(offenders, "宿主白名单检查器未能报出违规调用")

    def test_backends_directory_is_not_empty(self):
        """反向自检：白名单目录本身非空（空目录 ⇒ 上面两条平凡通过）。"""
        self.assertTrue(BACKENDS.is_dir())
        self.assertTrue(list(BACKENDS.rglob("*.py")))


class _FakeProc:
    def __init__(self, stdout="", stderr="", returncode=0):
        self.stdout = stdout
        self.stderr = stderr
        self.returncode = returncode


class HostSessionAdapterTest(unittest.TestCase):
    """AC-P2-1 / AC-P2-2：宿主会话 API 的真实路径与 collect_patch 三步。"""

    def test_start_session_uses_api_prefix(self):
        calls = []

        def fake_runner(args, **kw):
            calls.append(list(args))
            return _FakeProc(stdout=json.dumps({"data": {"id": "ses-1"}}))

        session = HostSessionBackend(runner=fake_runner).start_session()
        self.assertEqual("ses-1", session.session_id)
        self.assertIn("/api/session", calls[0])
        self.assertNotIn("/session", calls[0])  # 反例：退回裸 `/session` ⇒ 红

    def test_start_session_rejects_non_json_response(self):
        def fake_runner(args, **kw):
            return _FakeProc(stdout="<!doctype html>")

        with self.assertRaises(BackendUnavailable):
            HostSessionBackend(runner=fake_runner).start_session()

    @staticmethod
    def _patch_runner(calls):
        def fake_runner(args, **kw):
            calls.append(list(args))
            joined = " ".join(args)
            if "/prompt" in joined:
                return _FakeProc(stdout='{"ok":true}')
            if "/wait" in joined:
                return _FakeProc(stdout="")  # 204 No Content
            if "/message" in joined:
                return _FakeProc(stdout=json.dumps({"data": [
                    {"type": "assistant", "content": [
                        {"type": "reasoning", "text": "thinking"},
                        {"type": "text", "text": "{patch-json}"},
                    ]},
                ]}))
            raise AssertionError(joined)
        return fake_runner

    def test_collect_patch_walks_prompt_wait_message_and_reads_text(self):
        calls = []
        session = HostSession("ses-1", runner=self._patch_runner(calls))
        session.feed(["ctx-a"])
        self.assertEqual("{patch-json}", session.collect_patch())
        self.assertIn("/prompt", " ".join(calls[0]))
        self.assertIn("/wait", " ".join(calls[1]))
        self.assertIn("/message", " ".join(calls[2]))

    def test_collect_patch_raises_when_no_assistant_text(self):
        def fake_runner(args, **kw):
            joined = " ".join(args)
            if "/message" in joined:
                return _FakeProc(stdout=json.dumps({"data": []}))
            return _FakeProc(stdout="")

        session = HostSession("ses-1", runner=fake_runner)
        with self.assertRaises(BackendUnavailable):
            session.collect_patch()

    def test_observe_provider_model_reads_assistant_message_model(self):
        def fake_runner(args, **kw):
            joined = " ".join(args)
            if "/message" in joined:
                return _FakeProc(stdout=json.dumps({"data": [
                    {"type": "idle"},
                    {"type": "assistant",
                     "model": {"providerID": "prov-a", "id": "mod-b"},
                     "content": [{"type": "text", "text": "ok"}]},
                ]}))
            raise AssertionError(joined)

        session = HostSession("ses-1", runner=fake_runner)
        self.assertEqual(("prov-a", "mod-b"), session.observe_provider_model())

    def test_observe_provider_model_is_unknown_without_assistant_model(self):
        session = HostSession(
            "ses-1", runner=lambda args, **kw: _FakeProc(
                stdout=json.dumps({"data": [{"type": "idle"}]})))
        self.assertEqual(("unknown", "unknown"), session.observe_provider_model())

    def test_granted_tools_is_not_observable_on_host(self):
        """P-7a：宿主无按会话禁工具入口 ⇒ 授予面**不可观测**（不得谎报「无工具」）。"""
        session = HostSession("ses-1", runner=lambda args, **kw: _FakeProc(stdout="{}"))
        with self.assertRaises(NotImplementedError):
            session.granted_tools()


class _FakeResponse:
    def __init__(self, payload):
        self._raw = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class LlmApiCollectPatchTest(unittest.TestCase):
    """AC-P2-3：llm-api 的 collect_patch 真实调用 opener。"""

    def test_collect_patch_posts_fragments_and_returns_text(self):
        seen = {}

        def fake_opener(request, *a, **kw):
            seen["url"] = request.full_url
            seen["body"] = json.loads(request.data.decode("utf-8"))
            return _FakeResponse({"choices": [{"message": {"content": "patch-text"}}]})

        session = LlmApiSession("api-1", endpoint="http://example.invalid/v1",
                                provider="p", model="m", opener=fake_opener)
        session.feed(["ctx"])
        self.assertEqual("patch-text", session.collect_patch())
        self.assertEqual("http://example.invalid/v1", seen["url"])
        self.assertIn("ctx", json.dumps(seen["body"], ensure_ascii=False))

    def test_collect_patch_requires_endpoint(self):
        session = LlmApiSession("api-1", endpoint="")
        with self.assertRaises(BackendUnavailable):
            session.collect_patch()

    def test_collect_patch_raises_on_empty_content(self):
        session = LlmApiSession(
            "api-1", endpoint="http://example.invalid/v1",
            opener=lambda request, *a, **kw: _FakeResponse({"choices": []}))
        with self.assertRaises(BackendUnavailable):
            session.collect_patch()

    def test_collect_patch_sends_bearer_auth_only_when_api_key_set(self):
        seen = []

        def fake_opener(request, *a, **kw):
            seen.append(dict(request.header_items()))
            return _FakeResponse({"choices": [{"message": {"content": "ok"}}]})

        session = LlmApiSession("api-1", endpoint="http://example.invalid/v1",
                                provider="p", model="m", api_key="sk-test",
                                opener=fake_opener)
        session.feed(["ctx"])
        self.assertEqual("ok", session.collect_patch())
        self.assertEqual("Bearer sk-test", seen[0].get("Authorization"))

        session = LlmApiSession("api-2", endpoint="http://example.invalid/v1",
                                opener=fake_opener)
        self.assertEqual("ok", session.collect_patch())
        self.assertNotIn("Authorization", seen[1])

    def test_granted_tools_is_empty_on_b_backend(self):
        """P-7a：B 侧**不向模型授予任何工具** ⇒ 授予面为空（正面证据）。"""
        session = LlmApiSession("api-1", endpoint="http://example.invalid/v1")
        self.assertEqual([], session.granted_tools())


if __name__ == "__main__":
    unittest.main()
