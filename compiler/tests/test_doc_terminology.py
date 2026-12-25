"""跨层术语限定前缀守卫（doc-layer-semantics #8；Gate G3/G4 裁决口径）。

判据（G3.2）：
- 只扫 `docs/adr/*.md` + `docs/architecture/*.md`（`docs/research/**` 冻结不扫）；
- 一行（或一条列表项）的非代码文本里受管术语裸写 **且** 同行出现非本层指针
  （指针可在行内代码中；受管术语本身须在非代码文本）⇒ 判红；
- `docs/adr/ADR-knowledge-*.md`（及 knowledge/PoC 层文档）的 `G1`/`G2` 为唯一例外：
  不依赖同行指针，裸写一律判红；
- 豁免：围栏代码块 / 行内代码、枚举 / 规范串 / 文件名等代码形态 token、删除线历史行、
  `docs/architecture/doc-terminology.md` 术语对照表本身（另有白名单限定形 `KT-Gate` /
  `E2E-G1` / `KT-K<n>` 等先剥除）。

空集恒真陷阱：若扫描范围为空 / 白名单形 0 命中 / 裸写判据退化为空，守卫会平凡通过。
因此本文件带非空断言与正例 / 负例 / 幂等自检（合成样本文本，不依赖磁盘）。
"""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
EXEMPT_REL = {"docs/architecture/doc-terminology.md"}

# G3.1 白名单限定形（按长度降序剥离；`KT-K<n>` 另行正则剥离）。
QUALIFIED_FORMS = (
    "KT 支持证书",
    "PoC 双叶证书",
    "artifact 投影",
    "prompt 上下文投影",
    "KT 视图投影",
    "created_at（哈希域）",
    "artifact 的 created_at",
    "KT-Gate",
    "PoC-Gate",
    "E2E-G1",
    "E2E-G2",
    "KT-test-G1",
    "KT-test-G2",
    "Prompt-K1",
    "Prompt-K2",
    "Prompt-K3",
)
_QUALIFIED_SORTED = tuple(sorted(QUALIFIED_FORMS, key=len, reverse=True))

_KT_K_RE = re.compile(r"KT-K\d+")
# `KG0–KG5` / `UL1–UL6` 自带层前缀，不另加。
_SELF_PREFIXED_RE = re.compile(r"(?<![A-Za-z0-9_-])(?:KG[0-5]|UL[1-6])(?![A-Za-z0-9_])")
_GATE_RE = re.compile(r"(?<![A-Za-z0-9_-])Gate(?![A-Za-z0-9_])")
_G1_RE = re.compile(r"(?<![A-Za-z0-9_-])G1(?![A-Za-z0-9_])")
_G2_RE = re.compile(r"(?<![A-Za-z0-9_-])G2(?![A-Za-z0-9_])")
_KN_RE = re.compile(r"(?<![A-Za-z0-9_-])K(\d{1,2})(?![A-Za-z0-9_])")
_CREATED_AT_RE = re.compile(r"(?<![A-Za-z0-9_-])created_at(?![A-Za-z0-9_])")

_DESIGN_POINTER_RE = re.compile(
    r"ADR-knowledge-|KG\d+|UL\d+|docs/research/|\bresearch\b|\bKT\b|KT-"
)
_KNOWLEDGE_POINTER_RE = re.compile(
    r"ADR-design-|ADR-compiler-|docs/architecture/design-e2e-|"
    r"\bP(?:10|[1-9])\b|docs/research/|\bresearch\b|\bKT\b|KT-"
)


def doc_files():
    """doc-layer-semantics #8 的扫描对象（仅 docs/adr + docs/architecture）。"""
    return sorted(list((DOCS / "adr").glob("*.md"))
                  + list((DOCS / "architecture").glob("*.md")))


def rel_of(path: pathlib.Path) -> str:
    return path.relative_to(ROOT).as_posix()


def layer_of(rel: str):
    """按 G3.2 分层：design/compiler 层 vs knowledge/PoC 层。"""
    name = pathlib.Path(rel).name
    if name == "doc-terminology.md":
        return None  # 豁免文件（术语对照表本身）
    if (name.startswith(("ADR-design-", "ADR-compiler-"))
            or name.startswith("design-e2e-")
            or name == "prompt-artifact-layer.md"):
        return "design"
    if (name.startswith(("ADR-knowledge-", "knowledge-e2e-"))
            or name == "unified-layer-poc-predicates.md"):
        return "knowledge"
    return None


def _is_code_like(token: str) -> bool:
    """枚举 / 规范串 / 文件名等代码形态（G3.2 豁免形态 2）判定。"""
    if any(ch in token for ch in "=(→"):
        return True
    if ".." in token:
        return True
    if re.search(r"[A-Za-z0-9_]\.[A-Za-z0-9_]", token):
        return True
    # 路径形态（含小写段 / 首尾斜杠 / 通配）→ 文件名或路径；`G1/G2` 等
    # 大写术语枚举不算路径，仍受裸写判据约束。
    if "/" in token and (
        token.startswith("/") or token.endswith("/")
        or "*" in token or re.search(r"[a-z]", token)
    ):
        return True
    return False


_CODE_RUN_RE = re.compile(r"[A-Za-z0-9_./=\-+()→:*<>]+")


def clean_line(raw: str) -> str:
    """剔行内代码 / 删除线历史行 / 代码形态 ASCII 段（G3.2 第 1 步）。

    只剥离 ASCII 代码段本身，保留其外的中文散文与其他 token——否则
    `...、Prompt-K2、artifact 投影` 这类无空格混排会被整段误删，
    导致 `artifact 投影` 等白名单限定形失去前半而误报 `投影`。
    """
    line = re.sub(r"`[^`]*`", " ", raw)
    line = re.sub(r"~~.*?~~", " ", line)
    return _CODE_RUN_RE.sub(
        lambda m: " " if _is_code_like(m.group(0)) else m.group(0), line
    )


def scanned_lines(text: str):
    """(lineno, raw_line)：围栏代码块整行置空；其余行返回原文，由
    `line_violations` 分别做「裸写术语取非代码文本」与「指针取同行原文」。"""
    fenced = False
    out = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        stripped = raw.strip()
        if stripped.startswith("```"):
            fenced = not fenced
            out.append((lineno, ""))
            continue
        if fenced:
            out.append((lineno, ""))
            continue
        out.append((lineno, raw))
    return out


def strip_qualified_forms(text: str) -> str:
    """剥去 G3.1 白名单限定形（长形优先）与自带前缀的所有格形。"""
    t = text
    for form in _QUALIFIED_SORTED:
        t = t.replace(form, " ")
    t = _KT_K_RE.sub(" ", t)
    t = _SELF_PREFIXED_RE.sub(" ", t)
    return t


def bare_terms(text: str) -> list:
    """文本里未限定的受管术语（已先剥离白名单限定形）。"""
    t = strip_qualified_forms(text)
    hits = []
    if _GATE_RE.search(t):
        hits.append("Gate")
    if _G1_RE.search(t):
        hits.append("G1")
    if _G2_RE.search(t):
        hits.append("G2")
    for m in _KN_RE.finditer(t):
        n = int(m.group(1))
        if 1 <= n <= 94:
            hits.append(f"K{n}")
    if "投影" in t:
        hits.append("投影")
    if "证书" in t:
        hits.append("证书")
    if _CREATED_AT_RE.search(t):
        hits.append("created_at")
    return hits


def has_cross_layer_pointer(rel: str, text: str) -> bool:
    layer = layer_of(rel)
    if layer == "design":
        return bool(_DESIGN_POINTER_RE.search(text))
    if layer == "knowledge":
        return bool(_KNOWLEDGE_POINTER_RE.search(text))
    return False


def line_violations(rel: str, text: str) -> list:
    """单行违规术语：非代码文本里裸写且同行（含行内代码）出现他层指针；
    knowledge 层 `G1`/`G2` 为唯一无条件例外。"""
    layer = layer_of(rel)
    if layer is None:
        return []
    terms = bare_terms(clean_line(text))
    if not terms:
        return []
    found = []
    if has_cross_layer_pointer(rel, text):
        found.extend(terms)
    elif layer == "knowledge":
        found.extend(t for t in terms if t in ("G1", "G2"))
    return found


def doc_terminology_violations():
    """全量扫描 → [(rel, lineno, [terms])]。"""
    violations = []
    for p in doc_files():
        rel = rel_of(p)
        if rel in EXEMPT_REL:
            continue
        for lineno, line in scanned_lines(p.read_text(encoding="utf-8")):
            found = line_violations(rel, line)
            if found:
                violations.append((rel, lineno, found))
    return violations


def qualified_form_hits() -> int:
    """扫描范围内白名单限定形的出现总数（非空断言用，防白名单路径虚设）。"""
    total = 0
    for p in doc_files():
        rel = rel_of(p)
        if rel in EXEMPT_REL:
            continue
        for _, raw in scanned_lines(p.read_text(encoding="utf-8")):
            line = clean_line(raw)
            for form in QUALIFIED_FORMS:
                total += line.count(form)
            total += len(_KT_K_RE.findall(line))
    return total


class DocTerminologyGuardTest(unittest.TestCase):
    def test_all_scanned_docs_have_a_layer(self):
        """每份扫描对象必须有明确分层（未知层会让指针判据失效）。"""
        unknown = [rel_of(p) for p in doc_files()
                   if rel_of(p) not in EXEMPT_REL and layer_of(rel_of(p)) is None]
        self.assertEqual([], unknown, "存在未分层的文档 ⇒ 跨层指针判据失效")

    def test_no_bare_managed_term_in_cross_layer_reference(self):
        """全量：跨层引用点（及 knowledge 层 G1/G2 例外）不得裸写受管术语。"""
        files = doc_files()
        self.assertGreater(len(files), 0, "扫描范围为空 ⇒ 守卫退化为恒真")
        self.assertGreater(qualified_form_hits(), 0,
                           "扫描范围内白名单限定形 0 命中 ⇒ 白名单剥离路径未被真实语料覆盖")
        violations = doc_terminology_violations()
        self.assertEqual(
            [], violations,
            "跨层引用点出现受管术语裸写（须用 G3.1 限定形）：\n  "
            + "\n  ".join(f"{r}:{i} {t}" for r, i, t in violations),
        )

    # ── 反例自检（合成样本，不依赖磁盘）──────────────────────────────────
    def test_positive_bare_term_with_cross_layer_pointer_is_red(self):
        # design 层 + 他层指针 + 裸 Gate ⇒ 必须报出
        self.assertEqual(
            ["Gate"], line_violations("docs/adr/ADR-design-001-e2e-flow.md",
                                      "与 research 的 Gate 语义不同"),
        )
        # knowledge 层 + 他层指针 + 裸 K48 / 投影 / 证书 ⇒ 必须报出
        found = line_violations("docs/adr/ADR-knowledge-002-unified-layer-poc-architecture.md",
                                "按 ADR-design-001 规则重算 K48 的投影与证书")
        self.assertEqual(["K48", "投影", "证书"], found)

    def test_qualified_forms_are_green(self):
        line = ("research 的 KT-Gate 与 KT-K48、E2E-G1/E2E-G2、KT-test-G1、"
                "Prompt-K2、artifact 投影、KT 支持证书、PoC 双叶证书")
        self.assertEqual([], line_violations("docs/adr/ADR-knowledge-002-unified-layer-poc-architecture.md", line))
        self.assertEqual([], bare_terms(line))

    def test_idempotent_whitelist_stripping(self):
        """白名单形不得被裸写正则误命中；对已限定文本复跑命中 0（幂等）。"""
        text = "KT-Gate KT-K48 E2E-G1 E2E-G2 KT-test-G1 Prompt-K1 artifact 投影 KT 视图投影 KT 支持证书 PoC 双叶证书 KG0 UL2 enclosed: Gate"
        once = strip_qualified_forms(text)
        self.assertEqual(once, strip_qualified_forms(once))
        # `enclosed: Gate` 仍裸写 ⇒ 1 命中；其余白名单形被剥净
        self.assertEqual(["Gate"], bare_terms(text))
        # 全部为白名单形时复跑 0 命中
        pure = text.rsplit(" enclosed:", 1)[0]
        self.assertEqual([], bare_terms(pure))

    def test_same_layer_prose_without_pointer_is_green(self):
        self.assertEqual(
            [], line_violations("docs/adr/ADR-design-009-g2-gate.md", "G1 与 G2 的闸门顺序不变"),
        )
        self.assertEqual(
            [], line_violations("docs/adr/ADR-design-001-e2e-flow.md", "Gate 在本层指 E2E 闸门"),
        )

    def test_knowledge_g1_g2_are_unconditional_red(self):
        """knowledge 层 G1/G2 不依赖同行指针（唯一例外）；同句同层词不误伤。"""
        self.assertEqual(
            ["G1", "G2"],
            line_violations("docs/adr/ADR-knowledge-003-unified-layer-certificate-assess.md",
                            "以下 G1/G2 均按测试组规则执行"),
        )
        self.assertEqual(
            ["G1"],
            line_violations("docs/architecture/unified-layer-poc-predicates.md",
                            "G1 必须按限定名书写"),
        )

    def test_exemptions_are_green(self):
        # 行内代码豁免（裸写术语在反引号内不判；同行指针仍在代码内也按原文识别）
        self.assertEqual(
            [], line_violations("docs/adr/ADR-knowledge-002-unified-layer-poc-architecture.md",
                                "见 `research Gate(K48)` 即可"),
        )
        # 围栏代码块豁免
        sample = "```\nresearch Gate K48 投影 证书\n```\n"
        lines = [line for _, line in scanned_lines(sample)]
        self.assertEqual([], [v for line in lines for v in bare_terms(clean_line(line))])
        # 删除线历史行豁免
        self.assertEqual(
            [], line_violations("docs/adr/ADR-knowledge-002-unified-layer-poc-architecture.md",
                                "~~研究 Gate 的历史写法~~"),
        )
        # 枚举 / 规范串 / 文件名等代码形态豁免（同行仍有他层指针）
        knowledge = "docs/adr/ADR-knowledge-002-unified-layer-poc-architecture.md"
        design = "docs/adr/ADR-design-001-e2e-flow.md"
        self.assertEqual(
            [], line_violations(knowledge,
                                "按 ADR-design-001 的 gate_decision(gate=G2) 与 S3→S4→G2 执行"),
        )
        self.assertEqual(
            [], line_violations(knowledge,
                                "依 ADR-design-004，K48.md 与 docs/research/specs/x.md 未改"),
        )
        self.assertEqual(
            [], line_violations(design,
                                "引用 research 的 `S0..S7` 与 `gate_decision(gate=G2)` 示例"),
        )
        # 术语对照表豁免文件
        self.assertIsNone(layer_of("docs/architecture/doc-terminology.md"))
        self.assertEqual(
            [], line_violations("docs/architecture/doc-terminology.md", "research Gate K48"),
        )

    def test_pointer_in_inline_code_still_counts(self):
        """他层指针写在行内代码里仍是跨层引用点；受管术语在非代码文本裸写即红。"""
        self.assertEqual(
            ["投影"],
            line_violations("docs/adr/ADR-knowledge-001-deterministic-grounding.md",
                            "域实现含投影（见 `ADR-design-011` §1）"),
        )
        self.assertEqual(
            ["Gate"],
            line_violations("docs/adr/ADR-design-001-e2e-flow.md",
                            "Gate 语义见 `ADR-knowledge-002`"),
        )

    def test_self_prefixed_terms_are_not_bare(self):
        self.assertEqual([], bare_terms("KG0–KG5 与 UL1–UL6 自带层前缀"))
        # 有指针但只出现自带前缀术语 + 已限定形 ⇒ 不误报
        self.assertEqual(
            [], line_violations("docs/adr/ADR-knowledge-002-unified-layer-poc-architecture.md",
                                "ADR-design-001 的 KT 规则与 KG0/UL1 均不变"),
        )


if __name__ == "__main__":
    unittest.main()
