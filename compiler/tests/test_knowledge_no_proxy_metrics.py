import ast
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
KG = ROOT / "workflow-transformer" / "knowledge"
HARNESS = ROOT / "examples" / "knowledge-e2e" / "harness.py"
TRUTH = ROOT / "docs" / "architecture" / "knowledge-e2e-predicates.md"

BANNED_PATTERNS = [
    r"semantic_support",
    r"support_score",
    r"refusal_appropriate",
    r"appropriateness",
    r"keyword_overlap",
    r"overlap_ratio",
    r"cosine_similarity",
    r"embedding",
]


def scan_text(text: str):
    hits = []
    for pat in BANNED_PATTERNS:
        if re.search(pat, text, re.IGNORECASE):
            hits.append(pat)
    return hits


class _NameCollector(ast.NodeVisitor):
    def __init__(self):
        self.names = []

    def visit_FunctionDef(self, node):
        self.names.append(node.name)
        self.generic_visit(node)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node):
        self.names.append(node.name)
        self.generic_visit(node)

    def visit_Name(self, node):
        self.names.append(node.id)
        self.generic_visit(node)

    def visit_Attribute(self, node):
        self.names.append(node.attr)
        self.generic_visit(node)

    def visit_arg(self, node):
        self.names.append(node.arg)
        self.generic_visit(node)


def scan_ast(source: str):
    """AST 层守卫：禁止语义支持/拒答恰当性的代理指标标识符。"""
    tree = ast.parse(source)
    col = _NameCollector()
    col.visit(tree)
    hits = []
    for name in col.names:
        low = name.lower()
        for pat in BANNED_PATTERNS:
            if pat in low:
                hits.append(name)
                break
    return sorted(set(hits))


class NoProxyMetricsTests(unittest.TestCase):
    def test_no_proxy_metric_words_in_knowledge_impl(self):
        for p in KG.rglob("*.py"):
            src = p.read_text(encoding="utf-8")
            self.assertEqual([], scan_text(src), f"{p}: {scan_text(src)}")
            self.assertEqual([], scan_ast(src), f"{p}: {scan_ast(src)}")

    def test_no_proxy_metric_words_in_harness(self):
        src = HARNESS.read_text(encoding="utf-8")
        self.assertEqual([], scan_text(src))
        self.assertEqual([], scan_ast(src))

    def test_reverse_self_check_text(self):
        bad = "def semantic_support_score(a,b): return 1.0"
        self.assertTrue(scan_text(bad))

    def test_ast_red_on_proxy_metric_identifier(self):
        bad = "def semantic_support_score(a, b):\n    return 1.0\n"
        self.assertIn("semantic_support_score", scan_ast(bad))
        bad2 = "def f(xs):\n    return cosine_similarity(xs, xs)\n"
        self.assertIn("cosine_similarity", scan_ast(bad2))

    def test_ast_green_on_clean_code(self):
        clean = "def grounding(quote, passage_text):\n    return quote in passage_text\n"
        self.assertEqual([], scan_ast(clean))

    def test_truth_source_blind_spot_registration_in_place(self):
        """真源盲区登记在位，且「误拒不可见」被显式写出。"""
        self.assertTrue(TRUTH.is_file())
        txt = TRUTH.read_text(encoding="utf-8")
        self.assertIn("盲区登记", txt)
        start = txt.index("## 10.")
        end = txt.index("## 11.")
        sec10 = txt[start:end]
        self.assertIn("显式盲区", sec10)
        self.assertIn("语义支持", sec10)
        self.assertIn("误拒", sec10)
        self.assertIn("不可见", sec10)


if __name__ == "__main__":
    unittest.main()
