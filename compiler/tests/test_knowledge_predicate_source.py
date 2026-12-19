import pathlib
import re
import tempfile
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


def scan_text_for_marker(text: str, marker: str) -> bool:
    """判定式副本检测：`## ... <marker>` 形态的定义性标题。"""
    return re.search(rf"^##\s+.*\b{re.escape(marker)}\b", text, re.MULTILINE) is not None


def scan_docs_for_marker(marker: str, *, root: pathlib.Path = ROOT, exclude_truth: bool = True):
    """扫描 `docs/**/*.md`（**只扫文档，不扫代码**）。"""
    hits = []
    docs_dir = root / "docs"
    if not docs_dir.is_dir():
        return hits
    for p in sorted(docs_dir.rglob("*.md")):
        rel = str(p.relative_to(root))
        if exclude_truth and rel == "docs/architecture/knowledge-e2e-predicates.md":
            continue
        if scan_text_for_marker(p.read_text(encoding="utf-8"), marker):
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
        sample = "## 3. KG0 · ingest_fidelity\n"
        self.assertTrue(scan_text_for_marker(sample, "ingest_fidelity"))
        self.assertFalse(scan_text_for_marker("## 3. 一般小节\n", "ingest_fidelity"))

    def test_guard_goes_red_on_real_docs_tree_copy(self):
        """合成副本落进 docs 树 ⇒ scan_docs_for_marker 必须命中（守卫能真红）。"""
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            (root / "docs" / "architecture").mkdir(parents=True)
            (root / "docs" / "architecture" / "knowledge-e2e-predicates.md").write_text(
                "# truth\n", encoding="utf-8")
            copy_path = root / "docs" / "architecture" / "copy.md"
            copy_path.write_text("## 2. KG1 · answer_closure\n", encoding="utf-8")
            self.assertEqual(["docs/architecture/copy.md"],
                             scan_docs_for_marker("answer_closure", root=root))

    def test_scan_scope_excludes_code_for_doc_guard(self):
        """扫描范围不含代码：docs 树外的 .py 里的同形文本不得被扫出。"""
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            (root / "docs").mkdir()
            (root / "workflow-transformer" / "knowledge").mkdir(parents=True)
            (root / "workflow-transformer" / "knowledge" / "x.py").write_text(
                "## 2. KG1 · answer_closure\n", encoding="utf-8")
            self.assertEqual([], scan_docs_for_marker("answer_closure", root=root))

    def test_impl_side_kg_number_set_matches_truth_table(self):
        txt = truth_text()
        truth_ids = set(re.findall(r"\bKG[0-5]\b", txt))
        self.assertEqual(set(KG_IDS), truth_ids)
        impl_ids = set()
        for p in KG_DIR.rglob("*.py"):
            impl_ids.update(re.findall(r"\bKG[0-9]+\b", p.read_text(encoding="utf-8")))
        self.assertEqual(truth_ids, impl_ids, "实现侧 KG* 编号集合与真源总表不一致")


if __name__ == "__main__":
    unittest.main()
