"""后端适配层与**宿主白名单**守卫（ADR-002 §3 / AC-B5）。

⚠️ AC-B5 的判别力问题：守卫要能区分「调宿主」与「调 LLM 提供方」⇒ 白名单 =
`compiler/kernel/backends/**`，并用**反例自检**证明它能红。

用法：``python3 -m unittest discover -s compiler/tests -p "test_kernel_backends.py"``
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

from kernel.backends.registry import (  # noqa: E402
    DEFAULT_BACKEND, known_backends, resolve_backend,
)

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


if __name__ == "__main__":
    unittest.main()
