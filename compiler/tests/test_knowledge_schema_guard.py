import pathlib
import tempfile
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


def has_copy_under(dir_rel: str, *, root: pathlib.Path = ROOT) -> list[str]:
    base = root / dir_rel
    if not base.exists():
        return []
    return [str(p.relative_to(root)) for p in base.rglob("graph.schema.json")
            if SCHEMA not in str(p.relative_to(root))]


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
        """反向测试：示例目录 / 夹具目录放入 schema 副本 ⇒ has_copy_under 必须报出。"""
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            copy = root / "examples" / "knowledge-e2e" / "schema" / "graph.schema.json"
            copy.parent.mkdir(parents=True)
            copy.write_text("{}", encoding="utf-8")
            self.assertEqual(["examples/knowledge-e2e/schema/graph.schema.json"],
                             has_copy_under("examples/knowledge-e2e", root=root))
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            copy = root / "compiler" / "fixtures" / "graph.schema.json"
            copy.parent.mkdir(parents=True)
            copy.write_text("{}", encoding="utf-8")
            self.assertEqual(["compiler/fixtures/graph.schema.json"],
                             has_copy_under("compiler/fixtures", root=root))

    def test_reverse_original_path_not_flagged(self):
        """阴性对照：权威原件的落点不得被当作副本报出。"""
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            orig = root / SCHEMA
            orig.parent.mkdir(parents=True)
            orig.write_text("{}", encoding="utf-8")
            self.assertEqual([], has_copy_under("workflow-transformer/knowledge", root=root))


if __name__ == "__main__":
    unittest.main()
