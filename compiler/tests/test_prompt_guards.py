"""只读一致性断言：ADR §6 的 architect 侧同步项在仓内可见（不修改那些文件）。"""
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]


class DocsSyncTest(unittest.TestCase):
    def test_patch_protocol_has_prompt_fields(self):
        proto = (ROOT / "docs" / "architecture" / "design-e2e-patch-protocol.md").read_text(
            encoding="utf-8")
        for needle in ("prompt_ref", "prompt_source", "raw/<role>-<n>.prompt.txt"):
            self.assertIn(needle, proto)

    def test_readmes_register_prompt_boundaries(self):
        for readme in (ROOT / "compiler" / "README.md",
                       ROOT / "compiler" / "kernel" / "README.md"):
            text = readme.read_text(encoding="utf-8")
            self.assertIn("kernel/prompt", text)
            self.assertIn("domains/<domain>/prompts", text)


if __name__ == "__main__":
    unittest.main()
