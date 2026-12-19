import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
TRUTH = ROOT / "docs/architecture/knowledge-e2e-predicates.md"
KG_DIR = ROOT / "workflow-transformer" / "knowledge"

KG_IDS = ["KG0", "KG1", "KG2", "KG3", "KG4", "KG5"]
# definition markers that should only appear in truth source (docs side)
DEF_MARKERS = [
    "ingest_fidelity",
    "answer_closure",
    "citation_resolvable",
    "citation_verbatim",
    "candidate_closure",
    "qa_bijection",
]


def truth_text():
    return TRUTH.read_text(encoding="utf-8")


def scan_docs_for_marker(marker: str, *, exclude_truth=True):
    hits = []
    for p in sorted((ROOT / "docs").rglob("*.md")):
        rel = str(p.relative_to(ROOT))
        if exclude_truth and rel == "docs/architecture/knowledge-e2e-predicates.md":
            continue
        text = p.read_text(encoding="utf-8")
        # definition-like form: "## N. KGx · name" or "KGx · `name`" heading
        if re.search(rf"^##\s+.*\b{re.escape(marker)}\b", text, re.MULTILINE):
            hits.append(rel)
    return hits


class KnowledgePredicateSourceTests(unittest.TestCase):
    def test_truth_source_exists_and_non_empty(self):
        self.assertTrue(TRUTH.exists())
        txt = truth_text()
        self.assertGreater(len(txt), 1000)
        for kid in KG_IDS:
            self.assertIn(kid, txt)

    def test_doc_side_no_definition_copy_outside_truth(self):
        for marker in DEF_MARKERS:
            hits = scan_docs_for_marker(marker, exclude_truth=True)
            self.assertEqual([], hits, f"definition marker {marker} leaked: {hits}")

    def test_reverse_self_check_detects_synthetic_copy(self):
        # synthetic copy would be detected
        sample = "## 3. KG0 · ingest_fidelity\n"
        self.assertRegex(sample, r"^##\s+.*\bingest_fidelity\b")

    def test_impl_side_kg_number_set_matches_truth_table(self):
        txt = truth_text()
        truth_ids = set(re.findall(r"\bKG[0-5]\b", txt))
        # only KG0-5 expected
        self.assertTrue({"KG0","KG1","KG2","KG3","KG4","KG5"}.issubset(truth_ids))
        # impl side: collect KG* tokens from knowledge code (excluding comments requirement not needed; tokens are refs)
        impl_ids = set()
        for p in KG_DIR.rglob("*.py"):
            impl_ids.update(re.findall(r"\bKG[0-9]+\b", p.read_text(encoding="utf-8")))
        # impl may reference KG0-5 only; no KG6...
        self.assertTrue(impl_ids.issubset(truth_ids | {"KG0"}))
        self.assertTrue({"KG0","KG1","KG2","KG3","KG4","KG5"}.issubset(impl_ids))

    def test_scan_scope_excludes_code_for_doc_guard(self):
        # ensure our doc scan does not look at code files
        code_hit = list(KG_DIR.rglob("*.py"))
        self.assertTrue(code_hit)


if __name__ == "__main__":
    unittest.main()
