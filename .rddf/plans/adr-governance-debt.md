# adr-governance-debt Implementation Plan

> **For agentic workers:** Implement this plan task-by-task, following the TDD 5-step structure below. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 补齐 `adr-governance-debt` 的可执行项：必备章断言纳入「后果 / 代价」（#12）、新增「`Status` ↔ 下游权威引用一致性」判据（#11）；#7（偏离表收缩）按 architect 落点裁决 `d2d83ef` 实施（10 行受管 D 迁入机制文档 + 行宽守卫）。

**Architecture:** 全部改动收敛在既有守卫文件 `compiler/tests/test_adr_metadata.py` —— 抽两个纯函数（必备章判定 / 权威引用判定）+ 两个对真实仓库的断言 + 两个合成自检。不改 ADR 正文、不改生产代码。

**Tech Stack:** Python 3 stdlib（`unittest` / `re` / `pathlib`），无第三方依赖。

---

## File Structure

### Production Code

| File | Responsibility |
|---|---|
| （无） | 本 change 不新增/修改生产代码 |

### Tests

| File | Responsibility |
|---|---|
| `compiler/tests/test_adr_metadata.py`（Modify） | 必备章断言扩至 `## 后果 / 代价`（#12）；新增 `Status` ↔ 下游权威引用一致性判据（#11）+ 纯函数辅助 + 合成正例/负例/空集自检 |

---

### Task 1: 必备章断言纳入「后果 / 代价」（#12）

**Files:**
- Modify: `compiler/tests/test_adr_metadata.py:133-147`（`test_required_sections_present`）

- [ ] **Step 1: Write the failing test**

在 `AdrMetadataConsistencyTest` 类内把 `test_required_sections_present` 扩成「调纯函数」，并新增下文的合成自检方法：

```python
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
```

并在模块级（类外、`_adr_files` 旁）加入纯函数：

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_adr_metadata.py -q`
Expected: FAIL（`NameError: name '_missing_required_sections' is not defined`）—— 证明新断言尚未落地。

- [ ] **Step 3: Write minimal implementation**

上面的纯函数即最小实现；`test_required_sections_present` 改为调用它（保留既有 4 项判定不变，只把逐条 `if` 抽进函数并补 `后果 / 代价` 一项）。

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_adr_metadata.py -q`
Expected: PASS（5 passed：原 4 个方法 + 新增 `test_required_sections_guard_has_teeth`）。

- [ ] **Step 5: Defer commit**

按仓库约定，execute 阶段不逐任务 commit；变更在 archive 阶段统一提交。

---

### Task 2: `Status` ↔ 下游权威引用一致性判据（#11）

**Files:**
- Modify: `compiler/tests/test_adr_metadata.py`（新增模块级纯函数 + 2 个测试方法）

- [ ] **Step 1: Write the failing test**

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_adr_metadata.py -q -k "draft_status or authority_guard"`
Expected: FAIL（`NameError: name '_draft_authority_violations' is not defined`）。

- [ ] **Step 3: Write minimal implementation**

```python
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_adr_metadata.py -q`
Expected: PASS（7 passed = 原 4 + Task 1 新增 1 + Task 2 新增 2）。若真实仓库出现 Draft 命中 ⇒ **停手**，按 HANDOFF 交回（属需改文档/裁决的问题，不在本 change 范围内代改）。

- [ ] **Step 5: Defer commit**

按仓库约定，execute 阶段不逐任务 commit。

---

## Task 3: #7 偏离表收缩（G4 批 1，落点裁决 `d2d83ef`）

**Files:**
- Modify: `docs/adr/ADR-design-001-e2e-flow.md`（10 行受管 D → 5 列指针行）
- Modify: `docs/architecture/design-e2e-predicates.md` / `docs/architecture/design-e2e-patch-protocol.md`
- Modify: `compiler/tests/test_predicate_source.py`（`d_row_width_violations` + 2 测试）

- [x] **Step 1: 受管清单与落点** — 按 `.rddf/reviews/ADR-design-001-d-table-split-ruling.md` §1.3（10 行：D18/D21/D23/D24/D25/D26/D29/D30/D31/D32；其余 22 行留表）。
- [x] **Step 2: 迁移文本** — 合并补缺进 predicates / patch-protocol（不整行追加、不新增 `##` 节、`.pyc` 与已知措辞不双写）。
- [x] **Step 3: 指针行** — ADR-001 10 行缩为 5 列指针行（≤500 字符、6 个 `|`）。
- [x] **Step 4: 行宽守卫** — `test_predicate_source.py` 新增纯函数 + 正反例自检（501 红 / 500 绿 / 非 D 长行不误伤），不改 §11 / `implemented_guard_ids()`。
- [x] **Step 5: 证据** — `.rddf/reviews/adr-governance-debt-d-table-migration.md` 逐 D 条款对照表；全绿回归。

---

## 说明

- 本计划的可执行范围 = Task 1 / Task 2 / Task 3（#7 落点已由 `d2d83ef` 钉死）。
- 依赖：无新依赖（Python stdlib）。
- 回归命令（Task 全部完成后）：
  - `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests -q`
  - `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest workflow-transformer/design/tests workflow-transformer/knowledge/tests -q`
  - `sha256sum -c compiler/fixtures/SHA256SUMS`
