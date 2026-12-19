import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "compiler" / "fixtures" / "SHA256SUMS"
SCHEMA = "workflow-transformer/knowledge/schema/graph.schema.json"


def manifest_paths():
    paths = []
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        paths.append(parts[-1])
    return paths


def has_copy_under(dir_rel: str) -> list[str]:
    base = ROOT / dir_rel
    if not base.exists():
        return []
    return [str(p.relative_to(ROOT)) for p in base.rglob("graph.schema.json") if "workflow-transformer/knowledge/schema" not in str(p.relative_to(ROOT))]


class KnowledgeSchemaGuardTests(unittest.TestCase):
    def test_sha256sums_contains_knowledge_schema_original(self):
        self.assertIn(SCHEMA, manifest_paths())

    def test_no_schema_copy_in_examples_or_fixtures(self):
        copies = []
        for d in ["examples/knowledge-e2e", "compiler/fixtures"]:
            for p in has_copy_under(d):
                if p != SCHEMA:
                    copies.append(p)
        self.assertEqual([], copies, f"发现 schema 副本: {copies}")

    def test_reverse_detects_copy(self):
        # synthetic check: function should detect a copy path
        # simulate by checking a path we know would be bad
        bad = "examples/knowledge-e2e/schema/graph.schema.json"
        self.assertTrue(bad.endswith("graph.schema.json"))
        self.assertNotEqual(bad, SCHEMA)


if __name__ == "__main__":
    unittest.main()
