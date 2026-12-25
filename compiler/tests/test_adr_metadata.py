"""ADR 元数据一致性守卫（`docs/adr/`）。

**为什么需要它**：本仓 ADR 的「关联 change」字段历史上反复指向**归档前**的
`openspec/changes/<name>/` 路径，而 change 归档后目录即被搬走 ⇒ 链接当场变死链
（实测 6 处），且无任何机器判据拦截。同时，ADR 自身 `Status` 与其「关联 change」
的实际归档状态也会互相矛盾（ADR 写「已立项」，change 其实早已归档）。

**本守卫覆盖四条**（全部只读 `docs/adr/*.md` 与 `docs/**`，不改任何内容）：

  1. **死链**：ADR 中出现的每个 `openspec/changes/...` 路径必须在磁盘上存在。
  2. **状态说谎**：ADR 的「关联 change」字段若写着 change 名，则该 change 必须
     确实存在（已归档目录也算）——防止指向从未存在过的 change。
  3. **ADR 必备结构**：`Status` / `关联 change` / `选项对比表` / `Verification` /
     `后果 / 代价` 五项元数据必须在场——防止新增 ADR 漏掉必备章节而无人发现。
  4. **`Status` ↔ 下游权威引用一致性**：`Status=Draft` 的 ADR 被他文以「权威定义 /
     权威真源 / 唯一权威 / 权威归属 / 以…为准」引用 ⇒ 判红（口径见下方常量注释）。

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


def _missing_required_sections(text: str) -> list[str]:
    """ADR 缺失的必备章节/元数据名（空列表 = 齐全）。

    纯函数：不读磁盘，供真实仓库断言与合成反例自检共用（同一判据，不写两份）。
    """
    missing: list[str] = []
    if not re.search(r"^\|\s*Status\s*\|", text, re.MULTILINE):
        missing.append("Status")
    if not _ASSOC_LINE_RE.search(text):
        missing.append("关联 change")
    if "## 选项对比表" not in text:
        missing.append("选项对比表")
    if not re.search(r"^##\s+Verification", text, re.MULTILINE):
        missing.append("Verification")
    if not re.search(r"^##\s+后果\s*/\s*代价", text, re.MULTILINE):
        missing.append("后果 / 代价")
    return missing


# ── 第 4 条判据：`Status` ↔ 下游权威引用一致性（#11） ─────────────────────
# 口径（实施前定，写入本注释）：
#   * 「权威引用」= 触发短语命中，且**同一行**该 ADR 的 id 落在触发短语左右
#     `_AUTHORITY_CITATION_WINDOW` 字符窗内（相邻共现才算引用；长行里别处的
#     触发短语不算）。
#   * 触发短语词表 = `权威定义` / `权威真源` / `唯一权威` / `权威归属` / `以…为准`
#     （regex `以[^\n。]{0,24}为准`）。
#   * **有意不收**「唯一通道」「唯一真源」：前者指 research→决策的转写通道
#     （`docs/research/README.md` 对 ADR-knowledge-002～005 的措辞），后者在本仓
#     指机制文档（`docs/architecture/...`），均非「把该 ADR 的内容当判定依据」。
#     ⇒ 不算权威引用、不判红（2026-12-25 口径）。
#   * `Status` 解析只取元数据表 `Status` 行**首个状态 token**（不在全文搜索）。
#   * 合法中间态：`Proposed` 被引不判红（objective §9.1 容错口径）。
_STATUS_ROW_RE = re.compile(r"^\|\s*Status\s*\|(?P<body>.*)\|\s*$", re.MULTILINE)
_STATUS_TOKEN_RE = re.compile(r"\b(Accepted|Proposed|Draft|Rejected|Superseded|Deprecated)\b")
_AUTHORITY_CITATION_RE = re.compile(r"权威定义|权威真源|唯一权威|权威归属|以[^\n。]{0,24}为准")
_ADR_ID_RE = re.compile(r"ADR-[a-z]+-\d{3}")
_AUTHORITY_CITATION_WINDOW = 24


def _adr_id_of(filename: str) -> str | None:
    m = _ADR_ID_RE.search(filename)
    return m.group(0) if m else None


def _status_token(text: str) -> str | None:
    m = _STATUS_ROW_RE.search(text)
    if not m:
        return None
    tok = _STATUS_TOKEN_RE.search(m.group("body"))
    return tok.group(1) if tok else None


def _authority_citation_lines(adr_id: str, docs: list[tuple[str, str]]) -> list[tuple[str, int]]:
    """他文里把该 ADR 当权威引用的行（`(相对路径, 行号)`）。"""
    ref = re.compile(re.escape(adr_id) + r"(?![0-9A-Za-z-])")
    hits = []
    for rel, text in docs:
        for i, line in enumerate(text.splitlines(), 1):
            for trig in _AUTHORITY_CITATION_RE.finditer(line):
                lo = max(0, trig.start() - _AUTHORITY_CITATION_WINDOW)
                hi = min(len(line), trig.end() + _AUTHORITY_CITATION_WINDOW)
                if ref.search(line[lo:hi]):
                    hits.append((rel, i))
                    break
    return hits


def _draft_authority_violations(
    adrs: list[tuple[str, str]], docs: list[tuple[str, str]]
) -> list[str]:
    """`Status=Draft` 却被以权威措辞引用的 ADR（空列表 = 一致）。"""
    bad = []
    for name, text in adrs:
        if _status_token(text) != "Draft":
            continue
        adr_id = _adr_id_of(name)
        if not adr_id:
            continue
        for rel, lineno in _authority_citation_lines(adr_id, docs):
            bad.append(f"{name}: 自身 `Status=Draft` 但 {rel}:{lineno} 以权威措辞引用 `{adr_id}`")
    return bad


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
        """每篇 ADR 必须具备 Status / 关联 change / 选项对比表 / Verification / 后果 / 代价。"""
        problems = []
        for adr in _adr_files():
            text = adr.read_text(encoding="utf-8")
            rel = str(adr.relative_to(ROOT))
            for missing in _missing_required_sections(text):
                problems.append(f"{rel}: 缺「{missing}」")
        self.assertEqual([], problems, "ADR 必备元数据缺失：\n  " + "\n  ".join(problems))

    def test_required_sections_guard_has_teeth(self):
        """反例自检：缺 `## 后果 / 代价` 的合成 ADR ⇒ 该判据必须判红。"""
        sample = (
            "| Status | **Draft** |\n"
            "| 关联 change | `demo-change` |\n"
            "## 选项对比表\n\n## Verification\n"
        )
        self.assertEqual(["后果 / 代价"], _missing_required_sections(sample))


    def test_draft_status_not_cited_as_authority(self):
        """`Status=Draft` 的 ADR 被其它文档以「权威」措辞引用 ⇒ 判红。"""
        adrs = [(p.name, p.read_text(encoding="utf-8")) for p in _adr_files()]
        docs = [
            (str(p.relative_to(ROOT)), p.read_text(encoding="utf-8"))
            for p in sorted((ROOT / "docs").rglob("*.md"))
        ]
        violations = _draft_authority_violations(adrs, docs)
        self.assertEqual(
            [], violations,
            "`Status=Draft` 的 ADR 被他文引为权威（要么转正，要么改述引用）：\n  " + "\n  ".join(violations),
        )
        # 空集断言（防恒绿）：全库必须至少有 1 条「权威引用」命中，否则判据退化
        cited = [
            name for name, text in adrs
            if _authority_citation_lines(_adr_id_of(name), docs)
        ]
        self.assertGreater(len(cited), 0, "扫描集为空 ⇒ 本判据退化为恒真")

    def test_status_authority_guard_has_teeth(self):
        """正例 / 负例自检（合成样本，不依赖磁盘）。"""
        draft = ("ADR-design-999-demo.md", "| Status | **`Draft`** |\n")
        accepted = ("ADR-design-998-demo.md", "| Status | **`Accepted`** |\n")
        cited = [("docs/architecture/x.md", "本节的**权威定义**是 `ADR-design-999` 决策二的条件 6。\n")]
        # 正例：Draft 被引为权威定义 ⇒ 判红
        self.assertEqual(
            [("docs/architecture/x.md", 1)],
            _authority_citation_lines("ADR-design-999", cited),
        )
        self.assertEqual(
            ["ADR-design-999-demo.md: 自身 `Status=Draft` 但 docs/architecture/x.md:1 以权威措辞引用 `ADR-design-999`"],
            _draft_authority_violations([draft], cited),
        )
        # 负例 1：Accepted 被引 ⇒ 不判
        self.assertEqual([], _draft_authority_violations([accepted], cited))
        # 负例 2：提及但无触发短语 ⇒ 不判
        plain = [("docs/architecture/x.md", "见 `ADR-design-999` 的说明。\n")]
        self.assertEqual([], _draft_authority_violations([draft], plain))
        # 负例 3：触发短语与 ADR id 距离超过窗口（同行但无语义关联）⇒ 不判
        far = [("docs/architecture/x.md", "权威定义见别处；" + "甲" * 40 + " `ADR-design-999`\n")]
        self.assertEqual([], _draft_authority_violations([draft], far))


if __name__ == "__main__":
    unittest.main()
