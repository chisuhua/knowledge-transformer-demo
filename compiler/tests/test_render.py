"""AC10（ADR-design-008 §8）：词汇中立的 JSON→Markdown 渲染器 + 渲染缓存。

守卫带反例自检（防止「源码里恰好没出现词 ⇒ 平凡通过」）。
"""
import ast
import importlib.util
import json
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

from kernel import render  # noqa: E402

RENDER_SRC = _KERNEL_DIR / "render.py"
LAYOUT_PATH = ROOT / "compiler" / "domains" / "design" / "render_layout.json"

# AC10：渲染器源码不得出现域词汇字面量
FORBIDDEN_TOKENS = ("CHOICE", "REQ", "OPTION")


def forbidden_literals(tree: ast.AST) -> list:
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id in FORBIDDEN_TOKENS:
            hits.append((node.lineno, node.id))
        elif isinstance(node, ast.Attribute) and node.attr in FORBIDDEN_TOKENS:
            hits.append((node.lineno, node.attr))
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and any(t in node.value for t in FORBIDDEN_TOKENS):
            hits.append((node.lineno, node.value[:40]))
    return hits


def _layout():
    return json.loads(LAYOUT_PATH.read_text(encoding="utf-8"))


def _event():
    return {
        "event": "gate_decision", "gate": "G2", "rev": 1,
        "snapshot_hash": "sha256:s1", "graph_hash": "sha256:g7",
        "expected_hash": "sha256:e3", "covers": ["C-001"],
        "disclosed": [
            {"choice": "C-001", "chosen_option_id": "a", "req": "R-001",
             "effect": "undermine", "req_strength": "hard", "ext_supported": False,
             "verdict": "hard_disclose", "label": "账单自动归类",
             "difference": "全自动 vs 手动确认", "consequence": "误归类需逐条回退"},
        ],
        "unselectable": [],
        "confirmed_conflicts": [
            {"choice": "C-001", "chosen_option_id": "a", "req": "R-001",
             "effect": "undermine", "ext_supported": False, "basis": "user_chosen",
             "snapshot_hash": "sha256:s1"},
        ],
        "kernel_writes": [{"node": "C-001", "field": "chosen", "value": "a"}],
    }


class RendererNeutralityTest(unittest.TestCase):
    def test_renderer_source_has_no_domain_vocabulary(self):
        tree = ast.parse(RENDER_SRC.read_text(encoding="utf-8"), filename=str(RENDER_SRC))
        self.assertEqual([], forbidden_literals(tree))

    def test_vocabulary_checker_selfcheck(self):
        bad = ast.parse("def f(g):\n    return g['CHOICE']\n")
        self.assertTrue(forbidden_literals(bad))
        bad2 = ast.parse("X = 'REQ-001'\n")
        self.assertTrue(forbidden_literals(bad2))
        good = ast.parse("def f(d):\n    return d.get('k')\n")
        self.assertEqual([], forbidden_literals(good))

    def test_layout_data_exists_and_is_declarative(self):
        layout = _layout()
        self.assertIsInstance(layout, dict)
        self.assertTrue(layout.get("order"))
        self.assertIn("disclosed", layout.get("table_fields") or {})
        self.assertEqual([], [p.name for p in LAYOUT_PATH.parent.glob("*.py")])


class RenderMarkdownTest(unittest.TestCase):
    def test_renders_table_rows_and_labels(self):
        text = render.render_markdown(_event(), _layout())
        self.assertTrue(text.startswith("# "))
        self.assertIn("披露清单", text)
        self.assertIn("账单自动归类", text)
        self.assertIn("hard_disclose", text)
        self.assertIn("user_chosen", text)
        # kernel_writes 在 skip_fields 中，不进渲染
        self.assertNotIn("kernel_writes", text)

    def test_render_is_deterministic(self):
        a = render.render_markdown(_event(), _layout())
        b = render.render_markdown(_event(), _layout())
        self.assertEqual(a, b)
        self.assertEqual(render.content_hash(a), render.content_hash(b))

    def test_render_event_returns_ref_and_hash(self):
        text, ref, digest = render.render_event(_event(), _layout(), "G2", 1)
        self.assertEqual("diagnostics/renders/G2.rev1.md", ref)
        self.assertEqual(render.content_hash(text), digest)
        self.assertTrue(digest.startswith("sha256:"))

    def test_unknown_keys_are_rendered_in_insertion_order(self):
        data = {"zeta": 1, "alpha": "x"}
        text = render.render_markdown(data, {"title": "t", "order": ["alpha"]})
        self.assertLess(text.index("alpha"), text.index("zeta"))


class RenderCacheTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run_dir = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_write_cache_and_validity(self):
        text, ref, digest = render.render_event(_event(), _layout(), "G2", 1)
        meta = render.write_cache(self.run_dir, ref, text)
        self.assertEqual(ref, meta["render_ref"])
        self.assertEqual(digest, meta["render_hash"])
        self.assertTrue((self.run_dir / ref).is_file())
        ev = dict(_event(), render_ref=ref, render_hash=digest)
        self.assertTrue(render.cache_valid(self.run_dir, ev))

    def test_hand_edited_cache_only_invalidates_cache(self):
        text, ref, digest = render.render_event(_event(), _layout(), "G2", 1)
        render.write_cache(self.run_dir, ref, text)
        ev = dict(_event(), render_ref=ref, render_hash=digest)
        (self.run_dir / ref).write_text("# tampered\n", encoding="utf-8")
        self.assertFalse(render.cache_valid(self.run_dir, ev))

    def test_missing_cache_is_invalid(self):
        ev = dict(_event(), render_ref="diagnostics/renders/G2.rev1.md",
                  render_hash="sha256:deadbeef")
        self.assertFalse(render.cache_valid(self.run_dir, ev))
        self.assertFalse(render.cache_valid(self.run_dir, _event()))

    def test_cache_path_must_stay_inside_run_dir(self):
        with self.assertRaises(ValueError):
            render.write_cache(self.run_dir, "../escape.md", "x")
        with self.assertRaises(ValueError):
            render.write_cache(self.run_dir, "/etc/passwd", "x")


if __name__ == "__main__":
    unittest.main()
