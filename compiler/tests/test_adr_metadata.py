"""ADR 元数据一致性守卫（`docs/adr/`）。

**为什么需要它**：本仓 ADR 的「关联 change」字段历史上反复指向**归档前**的
`openspec/changes/<name>/` 路径，而 change 归档后目录即被搬走 ⇒ 链接当场变死链
（实测 6 处），且无任何机器判据拦截。同时，ADR 自身 `Status` 与其「关联 change」
的实际归档状态也会互相矛盾（ADR 写「已立项」，change 其实早已归档）。

**本守卫覆盖三条**（全部只读 `docs/adr/*.md` 与磁盘，不改任何内容）：

  1. **死链**：ADR 中出现的每个 `openspec/changes/...` 路径必须在磁盘上存在。
  2. **状态说谎**：ADR 的「关联 change」字段若写着 change 名，则该 change 必须
     确实存在（已归档目录也算）——防止指向从未存在过的 change。
  3. **ADR 必备结构**：`Status` / `关联 change` / `选项对比表` / `Verification`
     四项元数据必须在场——防止新增 ADR 漏掉必备章节而无人发现。

第 3 条是本守卫相对既有守卫（`test_predicate_source.py` 管谓词定义式、
`test_landing_order.py` 管落地顺序）的补充：**前者管内容不重复，后者管时序，
本守卫管 ADR 自身的元数据完整性**——三者覆盖不同失效面。
"""

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
ADR_DIR = ROOT / "docs" / "adr"

# ADR 中引用的 change 路径形态：`openspec/changes/...`（含归档目录）
_CHANGE_PATH_RE = re.compile(r"openspec/changes/[A-Za-z0-9._/-]*")
# 「关联 change」行里出现的裸 change 名（反引号包裹，形如 `design-e2e-runtime`）
_ASSOC_LINE_RE = re.compile(r"^\|\s*关联 change\s*\|(?P<body>.*)\|\s*$", re.MULTILINE)
# 「关联 change」行里形如 `some-change-name` 的裸名（排除路径片段与常见非 change 词）
_BARE_NAME_RE = re.compile(r"`([a-z0-9][a-z0-9-]{4,})`")
# 反引号内带 `backlog: ` 前缀的形态：`` `backlog: some-change-name` ``
# ⚠️ 历史上守卫只匹配"反引号内纯名字"，而文档实际写作 `backlog: name` ⇒ **盲区**：
#    声称"尚未立项"的 change 一旦已归档，守卫完全看不到（2026-12-25 批次 A 实测）。
#    故此处必须能同时解析两种形态。
_BACKLOG_NAME_RE = re.compile(r"`backlog:\s*([a-z0-9][a-z0-9-]{4,})`")
# 字段中"声称尚未立项"的措辞（与归档事实冲突即判红）
_NOT_YET_RAISED_RE = re.compile(r"尚未立项|未立项")
# 非 change 名的反引号 token（improvement 文件名 / ADR 名 / 状态词 / commit hash 等）
# ⚠️ 排除表必须覆盖**improvement 名**（如 `design-e2e-flow`、`unified-layer-stack-poc`
#    同时也是 improvement 名与 change 名，须按"是否真有同名 change 目录"判定，
#    不能靠字符串排除表一刀切，否则真实 change 会被误杀）。
_NOT_A_CHANGE = re.compile(
    r"^(?:ADR-[a-z0-9-]+|backlog|已立项|已实施并归档|已归档|已转正|"
    r"awaiting[- ][a-z-]+|rdd-[a-z-]+|"
    r"[0-9a-f]{7,40}|blocked|proposal|harness|"
    r"[a-z0-9_-]*\.[a-z0-9]+)$"
)
# improvement 名 → 对应 improvement 文件是否存在；存在则该 token 不是 change 名
_IMPROVEMENT_DIR = ROOT / ".rddf" / "improvements"


def _adr_files():
    return sorted(ADR_DIR.glob("ADR-*.md"))


class AdrMetadataConsistencyTest(unittest.TestCase):
    """ADR 元数据：死链、状态说谎、必备结构。"""

    def test_all_change_paths_exist(self):
        """ADR 引用的每个 `openspec/changes/...` 路径必须在磁盘存在（死链 ⇒ 判红）。"""
        dead = []
        for adr in _adr_files():
            text = adr.read_text(encoding="utf-8")
            for path in sorted(set(_CHANGE_PATH_RE.findall(text))):
                if path in ("openspec/changes/", "openspec/changes/archive/"):
                    continue  # 容器目录，非具体 change 引用
                if path.endswith("/") and not path.startswith("openspec/changes/archive/"):
                    # 形如 `openspec/changes/<name>/` 的目录引用：按名字找归档目录
                    name = path.rstrip("/").split("/")[-1]
                    if not list((ROOT / "openspec" / "changes" / "archive").glob(f"*-{name}")):
                        dead.append(f"{adr.relative_to(ROOT)}: {path}")
                    continue
                if not (ROOT / path).exists():
                    dead.append(f"{adr.relative_to(ROOT)}: {path}")
        self.assertEqual([], dead, "ADR 中的 change 路径已失效（change 归档后路径被搬走）：\n  " + "\n  ".join(dead))

    def test_associated_change_names_exist(self):
        """「关联 change」字段提到的 change 名必须真实存在（已归档亦可）。"""
        archive = ROOT / "openspec" / "changes" / "archive"
        live = ROOT / "openspec" / "changes"
        missing = []
        for adr in _adr_files():
            text = adr.read_text(encoding="utf-8")
            m = _ASSOC_LINE_RE.search(text)
            if not m:
                continue
            body = m.group("body")
            # 两种形态都要解析：`name` 与 `` `backlog: name` ``
            names = set(_BARE_NAME_RE.findall(body)) | set(_BACKLOG_NAME_RE.findall(body))
            for name in sorted(names):
                if _NOT_A_CHANGE.match(name):
                    continue
                if list(archive.glob(f"*-{name}")) or list(live.glob(name)):
                    continue
                # 同名 improvement 文件存在 ⇒ 该 token 是 improvement 名而非 change 名
                if (_IMPROVEMENT_DIR / f"{name}.md").exists():
                    continue
                missing.append(f"{adr.relative_to(ROOT)}: `{name}`")
        self.assertEqual([], missing, "「关联 change」指向了不存在的 change：\n  " + "\n  ".join(missing))

    def test_not_yet_raised_claim_contradicts_archive(self):
        """「关联 change」声称尚未立项，但该 change 实际已归档 ⇒ 判红。

        **归档事实优先**：磁盘上的归档目录是客观事实，文档措辞若与之矛盾，
        以事实为准并要求修正文档。本判据独立于路径存在性检查——它捕获的是
        "措辞说谎"，而非"链接失效"，两类缺陷需要不同修法。
        """
        archive = ROOT / "openspec" / "changes" / "archive"
        contradictions = []
        for adr in _adr_files():
            text = adr.read_text(encoding="utf-8")
            m = _ASSOC_LINE_RE.search(text)
            if not m:
                continue
            body = m.group("body")
            if not _NOT_YET_RAISED_RE.search(body):
                continue  # 未声称"尚未立项" ⇒ 不属本判据
            for name in sorted(set(_BACKLOG_NAME_RE.findall(body))):
                if list(archive.glob(f"*-{name}")):
                    contradictions.append(
                        f"{adr.relative_to(ROOT)}: 声称「尚未立项」但 `{name}` 已归档于 "
                        f"{[d.name for d in archive.glob(f'*-{name}')][0]}"
                    )
        self.assertEqual(
            [], contradictions,
            "「关联 change」声称尚未立项，但归档目录中已存在该 change（归档事实优先）：\n  "
            + "\n  ".join(contradictions),
        )

    def test_required_sections_present(self):
        """每篇 ADR 必须具备 Status / 关联 change / 选项对比表 / Verification 四项。"""
        problems = []
        for adr in _adr_files():
            text = adr.read_text(encoding="utf-8")
            rel = str(adr.relative_to(ROOT))
            if not re.search(r"^\|\s*Status\s*\|", text, re.MULTILINE):
                problems.append(f"{rel}: 缺 Status")
            if not _ASSOC_LINE_RE.search(text):
                problems.append(f"{rel}: 缺「关联 change」")
            if "## 选项对比表" not in text:
                problems.append(f"{rel}: 缺「选项对比表」")
            if not re.search(r"^##\s+Verification", text, re.MULTILINE):
                problems.append(f"{rel}: 缺「Verification」")
        self.assertEqual([], problems, "ADR 必备元数据缺失：\n  " + "\n  ".join(problems))


if __name__ == "__main__":
    unittest.main()
