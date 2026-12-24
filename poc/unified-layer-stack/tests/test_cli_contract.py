"""Task 1 · CLI 契约测试：退出码映射（D5）+ canonical JSON 口径（D5）。

不依赖任何后续 Task 的 fixture：registry 由测试显式注入（真实矩阵在 Task 11 注册）。
"""
import pathlib
import shutil
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]  # poc/unified-layer-stack
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from run_poc import main as run_cli  # noqa: E402
from unified_layer_poc.canonical import canonical_json, sha256_hex  # noqa: E402
from unified_layer_poc.exit_codes import Outcome, exit_code_for  # noqa: E402


class CanonicalJsonTest(unittest.TestCase):
    def test_sorted_compact_utf8(self):
        self.assertEqual(canonical_json({"b": 1, "a": "中"}), '{"a":"中","b":1}'.encode("utf-8"))

    def test_nested_and_list_order_preserved(self):
        self.assertEqual(canonical_json({"z": [3, 1, 2], "a": {"k": "v"}}), b'{"a":{"k":"v"},"z":[3,1,2]}')

    def test_sha256_is_full_hex(self):
        digest = sha256_hex(b"")
        self.assertEqual(len(digest), 64)
        self.assertEqual(digest, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855")


class ExitCodeMappingTest(unittest.TestCase):
    def test_mapping_is_single_point(self):
        self.assertEqual(exit_code_for(Outcome.MATCHED), 0)
        self.assertEqual(exit_code_for(Outcome.MISMATCHED), 1)
        self.assertEqual(exit_code_for(Outcome.PUBLISHED), 0)
        self.assertEqual(exit_code_for(Outcome.GATE_BLOCKED), 3)
        self.assertEqual(exit_code_for(Outcome.BAD_INPUT), 2)
        self.assertEqual(exit_code_for(Outcome.INTERNAL_ERROR), 1)

    def test_gate_blocked_and_internal_are_distinct(self):
        # D5：门禁合法阻断(3) 与内部异常(1) 不得混为同一个码
        self.assertNotEqual(exit_code_for(Outcome.GATE_BLOCKED), exit_code_for(Outcome.INTERNAL_ERROR))


class CliContractTest(unittest.TestCase):
    def setUp(self):
        self.out = pathlib.Path(tempfile.mkdtemp(prefix="uls-cli-"))
        self.addCleanup(shutil.rmtree, self.out, ignore_errors=True)

    def _registry(self, **outcomes):
        # handler 签名 = handler(args) -> Outcome（args 是解析后的 Namespace）
        return {name: (lambda _args, o=outcome: o) for name, outcome in outcomes.items()}

    def test_verify_exit_codes(self):
        self.assertEqual(
            run_cli(["verify", "--matrix", "M", "--out", str(self.out)],
                    registry=self._registry(M=Outcome.MATCHED)), 0)
        self.assertEqual(
            run_cli(["verify", "--matrix", "M", "--out", str(self.out)],
                    registry=self._registry(M=Outcome.MISMATCHED)), 1)

    def test_run_exit_codes(self):
        for scenario, outcome, expected in (("publishable", Outcome.PUBLISHED, 0),
                                            ("gate-blocked", Outcome.GATE_BLOCKED, 3),
                                            ("bad-config", Outcome.BAD_INPUT, 2),
                                            ("boom", Outcome.INTERNAL_ERROR, 1)):
            with self.subTest(scenario=scenario):
                self.assertEqual(
                    run_cli(["run", "--scenario", scenario, "--out", str(self.out)],
                            registry=self._registry(**{scenario: outcome})), expected)

    def test_bad_input(self):
        self.assertEqual(run_cli([]), 2)
        self.assertEqual(run_cli(["verify", "--matrix", "M"]), 2)
        self.assertEqual(run_cli(["verify", "--matrix", "NOPE", "--out", str(self.out)]), 2)
        self.assertEqual(run_cli(["run", "--scenario", "NOPE", "--out", str(self.out)]), 2)

    def test_handler_exception_is_internal_error(self):
        def boom(_args):
            raise RuntimeError("boom")

        self.assertEqual(
            run_cli(["run", "--scenario", "S", "--out", str(self.out)],
                    registry={"S": boom}), 1)


if __name__ == "__main__":
    unittest.main()
