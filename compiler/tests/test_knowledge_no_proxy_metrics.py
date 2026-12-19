import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
KG = ROOT / "workflow-transformer" / "knowledge"
HARNESS = ROOT / "examples" / "knowledge-e2e" / "harness.py"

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


class NoProxyMetricsTests(unittest.TestCase):
    def test_no_proxy_metric_words_in_knowledge_impl(self):
        for p in KG.rglob("*.py"):
            hits = scan_text(p.read_text(encoding="utf-8"))
            self.assertEqual([], hits, f"{p}: {hits}")

    def test_no_proxy_metric_words_in_harness(self):
        hits = scan_text(HARNESS.read_text(encoding="utf-8"))
        self.assertEqual([], hits, f"harness: {hits}")

    def test_reverse_self_check(self):
        bad = "def semantic_support_score(a,b): return 1.0"
        self.assertTrue(scan_text(bad))


if __name__ == "__main__":
    unittest.main()
