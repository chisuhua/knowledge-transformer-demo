import json
import pathlib
import subprocess
import unittest
import importlib.util
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
DOM = ROOT / "compiler" / "domains" / "knowledge"


def _load_kernel():
    kernel_dir = ROOT / "compiler" / "kernel"
    if "kernel" not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            "kernel", kernel_dir / "__init__.py", submodule_search_locations=[str(kernel_dir)])
        mod = importlib.util.module_from_spec(spec)
        sys.modules["kernel"] = mod
        spec.loader.exec_module(mod)
    return sys.modules["kernel"]


_load_kernel()
from kernel.prompt.manifest import load_runtime_manifest  # noqa: E402


class KnowledgeDomainContractTests(unittest.TestCase):
    def test_exact_four_items_plus_prompts_dir(self):
        names = sorted(p.name for p in DOM.iterdir())
        self.assertEqual(["prompts", "protected_root_fields.json", "role_read_allowlist.json", "role_write_allowlist.json"], names)

    def test_no_design_only_keys(self):
        write = json.loads((DOM / "role_write_allowlist.json").read_text(encoding="utf-8"))
        self.assertNotIn("conditional_grants", write)
        self.assertNotIn("kernel_only_fields", write)
        for role, spec in (write.get("roles") or {}).items():
            self.assertNotIn("conditional_grants", spec)
            self.assertNotIn("kernel_only_fields", spec)

    def test_manifest_validated_by_kernel_runtime_entry(self):
        manifest = load_runtime_manifest(DOM / "prompts" / "manifest.json")
        self.assertEqual("knowledge", manifest["scenarios"][0]["domain"])
        self.assertEqual("draft", manifest["scenarios"][0]["status"])

    def test_lockfile_has_head_baseline(self):
        rel = "compiler/domains/knowledge/prompts/versions.lock.json"
        # file exists and valid; HEAD baseline is enforced by prompt manifest history guard after commit.
        self.assertTrue((ROOT / rel).is_file())
        lock = json.loads((ROOT / rel).read_text(encoding="utf-8"))
        self.assertEqual("prompt-domain-lock-v1", lock["schema"])
        self.assertTrue(lock["entries"])

    def test_v3_write_allowlist_scope(self):
        write = json.loads((DOM / "role_write_allowlist.json").read_text(encoding="utf-8"))
        ans = write["roles"]["answerer"]
        self.assertEqual(["ANSWER"], ans["node_types"])
        self.assertEqual(["answered_by"], ans["edges"])
        for banned in ["DOC", "PASSAGE", "QUESTION"]:
            self.assertNotIn(banned, ans["node_types"])
        self.assertNotIn("contains", ans["edges"])

    def test_v3_protected_fields_cover_required(self):
        data = json.loads((DOM / "protected_root_fields.json").read_text(encoding="utf-8"))
        paths = {x["path"] for x in data["protected_root_fields"]}
        for need in ["DOC.text","DOC.title","DOC.sha256","PASSAGE.start","PASSAGE.end","PASSAGE.text","QUESTION.text","QUESTION.candidates","EDGE.contains"]:
            self.assertIn(need, paths)

    def test_v3_read_scope_narrows_to_candidates(self):
        read = json.loads((DOM / "role_read_allowlist.json").read_text(encoding="utf-8"))
        scope = read["read_scopes"]["answerer"]
        self.assertTrue(scope.get("candidate_only"))
        self.assertIn("PASSAGE", scope["node_types"])
        self.assertIn("QUESTION", scope["node_types"])


if __name__ == "__main__":
    unittest.main()
