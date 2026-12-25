"""调研快照完整性守卫（`docs/research/`）。

**为什么需要它**：调研快照（`docs/research/`）历史上从未纳入版本控制，且其
"发布指纹"机制完全失效——主文档附录的 SHA-256 表 12/12 与磁盘实际字节全部
失配，且其承诺同步的 `specs/SHA256SUMS.txt` 从未存在。本守卫把"快照字节不得
无声漂移"变成可机判的断言。

**判据来源**：`docs/research/specs/SHA256SUMS.txt`（唯一权威基线）。

覆盖三条：
  1. `SHA256SUMS.txt` 覆盖 `specs/` 下**全部**规格文件（漏登记 ⇒ 判红）。
  2. 每个登记项的 SHA-256 与磁盘实际字节一致（内容漂移 ⇒ 判红）。
  3. 主文档附录的指纹表与 `SHA256SUMS.txt` **逐条一致**（两处副本不得各说各话）。

第 3 条是本守卫的核心价值：主文档表格与 sums 文件是同一基线的两份副本，
历史上正是"只改一处"导致二者永久分歧。任一处单独更新都会被本守卫判红。
"""

import hashlib
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
RESEARCH = ROOT / "docs" / "research"
SPECS = RESEARCH / "specs"
SUMS = SPECS / "SHA256SUMS.txt"
MAIN_DOC = RESEARCH / "knowledge_transformer_architecture_v3.md"

# 主文档附录指纹表行形态：`| `specs/<file>`（可选「（草案）」） | `<64 hex>` |`
_FINGERPRINT_ROW = re.compile(
    r"\| `specs/([a-z0-9_]+\.md)`(?:（草案）)?\s*\|\s*`([0-9a-f]{64})`\s*\|"
)


def _sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_sums() -> dict:
    """解析 `SHA256SUMS.txt` → {文件名: sha256}。格式同 `sha256sum` 输出。"""
    entries = {}
    for line in SUMS.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        digest, _, name = line.partition("  ")
        if not digest or not name:
            continue
        entries[pathlib.Path(name.strip()).name] = digest
    return entries


def _read_doc_table() -> dict:
    """解析主文档附录指纹表 → {文件名: sha256}。"""
    text = MAIN_DOC.read_text(encoding="utf-8")
    return {m.group(1): m.group(2) for m in _FINGERPRINT_ROW.finditer(text)}


class ResearchSnapshotIntegrityTest(unittest.TestCase):
    """`docs/research/specs/` 的字节级完整性 + 主文档指纹表与 sums 文件的一致性。"""

    def test_sums_file_exists(self):
        """基线文件必须存在（历史上从未存在 ⇒ 快照无任何完整性守护）。"""
        self.assertTrue(SUMS.is_file(), f"缺少基线文件：{SUMS.relative_to(ROOT)}")
        self.assertTrue(MAIN_DOC.is_file(), f"缺少主文档：{MAIN_DOC.relative_to(ROOT)}")

    def test_sums_covers_every_spec_file(self):
        """`SHA256SUMS.txt` 必须覆盖 `specs/` 下全部 `.md`（漏登记 ⇒ 漏守护）。"""
        declared = set(_read_sums())
        on_disk = {p.name for p in SPECS.glob("*.md")}
        missing = sorted(on_disk - declared)
        self.assertEqual(
            [], missing,
            f"规格文件未登记进 SHA256SUMS.txt（无守护）：{missing}",
        )
        extra = sorted(declared - on_disk)
        self.assertEqual(
            [], extra,
            f"SHA256SUMS.txt 登记了磁盘上不存在的规格：{extra}",
        )

    def test_sums_digests_match_disk(self):
        """每个登记项的 SHA-256 必须等于磁盘实际字节（内容漂移 ⇒ 判红）。"""
        drift = []
        for name, digest in sorted(_read_sums().items()):
            path = SPECS / name
            if not path.is_file():
                continue
            actual = _sha256(path)
            if actual != digest:
                drift.append(f"{name}: 登记 {digest[:12]}… ≠ 实际 {actual[:12]}…")
        self.assertEqual([], drift, "规格字节已漂移但基线未更新：\n  " + "\n  ".join(drift))

    def test_doc_fingerprint_table_matches_sums_file(self):
        """主文档附录指纹表必须与 `SHA256SUMS.txt` **逐条一致**。

        两处是同一基线的两份副本；历史上"只改一处"造成二者永久分歧
        （12/12 失配）且无人察觉。本条断言是防止复发的关键。
        """
        doc_table = _read_doc_table()
        sums = _read_sums()
        self.assertTrue(
            doc_table, "主文档附录未解析到任何指纹表行（表格结构可能已变）"
        )
        only_doc = sorted(set(doc_table) - set(sums))
        only_sums = sorted(set(sums) - set(doc_table))
        self.assertEqual([], only_doc, f"主文档有、sums 无：{only_doc}")
        self.assertEqual([], only_sums, f"sums 有、主文档无：{only_sums}")
        mismatched = sorted(
            f"{name}: 主文档 {doc_table[name][:12]}… ≠ sums {sums[name][:12]}…"
            for name in set(doc_table) & set(sums)
            if doc_table[name] != sums[name]
        )
        self.assertEqual([], mismatched, "主文档指纹表与 SHA256SUMS.txt 不一致：\n  " + "\n  ".join(mismatched))

    def test_doc_table_digests_match_disk(self):
        """主文档指纹表自身也必须等于磁盘字节（防止两处副本一起错而自洽）。"""
        drift = []
        for name, digest in sorted(_read_doc_table().items()):
            path = SPECS / name
            if not path.is_file():
                continue
            actual = _sha256(path)
            if actual != digest:
                drift.append(f"{name}: 主文档 {digest[:12]}… ≠ 实际 {actual[:12]}…")
        self.assertEqual([], drift, "主文档指纹表与磁盘字节不符：\n  " + "\n  ".join(drift))


if __name__ == "__main__":
    unittest.main()
