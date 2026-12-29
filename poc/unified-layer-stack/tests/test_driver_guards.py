"""AC-A10 / T7：新模块的守卫兼容性（无网络 import、命名/返回形态、UL 编号、single_impl 扫描面）。"""
from __future__ import annotations

import ast
import importlib.util
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from unified_layer_poc.driver import DTO_KEYS  # noqa: E402

NEW_MODULES = ("driver.py", "offline_scenarios.py")
FORBIDDEN_NETWORK = frozenset({
    "socket", "urllib", "http", "requests", "httpx", "aiohttp", "ftplib",
    "smtplib", "telnetlib", "xmlrpc",
})
_GATE_LIKE_RE = re.compile(r"(gate|allowed|lockable|authoriz|publishable)", re.IGNORECASE)
_UL_FUNC_RE = re.compile(r"^ul\d+(?:_|$)")
_NATIVE_RE = re.compile(r"^(?:check_)?(?:kg\d+|i\d+|g[12])(?:_|$)")


def _load_test_guards():
    spec = importlib.util.spec_from_file_location(
        "_t_guards_under_test", ROOT / "tests" / "test_guards.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DriverGuardsTest(unittest.TestCase):
    def test_no_network_imports_in_new_modules(self):
        for name in NEW_MODULES:
            text = (ROOT / "unified_layer_poc" / name).read_text(encoding="utf-8")
            tree = ast.parse(text)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn(alias.name.split(".")[0], FORBIDDEN_NETWORK)
                elif isinstance(node, ast.ImportFrom):
                    self.assertNotIn((node.module or "").split(".")[0], FORBIDDEN_NETWORK)
                elif isinstance(node, ast.Attribute) and node.attr == "path" \
                        and isinstance(node.value, ast.Name) and node.value.id == "sys":
                    self.fail(f"{name} 引用 sys.path（domain_imports 守卫）")

    def test_no_ul_or_native_predicate_function_names(self):
        for name in NEW_MODULES:
            text = (ROOT / "unified_layer_poc" / name).read_text(encoding="utf-8")
            tree = ast.parse(text)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    self.assertIsNone(_UL_FUNC_RE.match(node.name),
                                      f"{name}:{node.name}")
                    self.assertIsNone(_NATIVE_RE.match(node.name),
                                      f"{name}:{node.name}")

    def test_gate_like_functions_avoid_file_existence(self):
        guards = _load_test_guards()
        for name in NEW_MODULES:
            text = (ROOT / "unified_layer_poc" / name).read_text(encoding="utf-8")
            self.assertEqual(guards.detect_gate_from_file_existence(text), [], name)
            self.assertEqual(guards.detect_uncomputed_not_default_zero(text), [], name)
            self.assertEqual(guards.detect_network_imports(text), [], name)
            for finding in guards.detect_native_predicate_copy(
                    text, f"unified_layer_poc/{name}"):
                self.fail(f"{name}: {finding}")
            self.assertEqual(guards.detect_gate_no_envelope_input(text), [], name)

    def test_new_modules_in_runtime_files_scan(self):
        guards = _load_test_guards()
        rels = {guards._rel(p) for p in guards._runtime_files()}
        self.assertIn("unified_layer_poc/driver.py", rels)
        self.assertIn("unified_layer_poc/offline_scenarios.py", rels)
        self.assertEqual(len(guards.GUARD_IDS), 9)

    def test_single_impl_scans_driver_clean(self):
        spec = importlib.util.spec_from_file_location(
            "_single_impl_guard", REPO / "compiler" / "tests" / "test_single_impl.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for name in NEW_MODULES:
            path = ROOT / "unified_layer_poc" / name
            tree = ast.parse(path.read_text(encoding="utf-8"))
            self.assertEqual(module.check_semantic_judge(tree), [], name)
            self.assertEqual(module.check_domain_imports(tree), [], name)
            self.assertEqual(module.check_data_driven_judge(tree), [], name)
            self.assertEqual(module.check_tests_not_imported(tree), [], name)

    def test_ul_literals_in_tests_unchanged(self):
        guards = _load_test_guards()
        self.assertEqual(guards.ul_ids_in_tests(), {"UL1", "UL2", "UL3", "UL4", "UL5", "UL6"})

    def test_dto_keys_stable(self):
        self.assertEqual(len(DTO_KEYS), 14)
        self.assertEqual(len(set(DTO_KEYS)), 14)


if __name__ == "__main__":
    unittest.main()
