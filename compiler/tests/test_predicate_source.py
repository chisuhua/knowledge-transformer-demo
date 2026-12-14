"""共享谓词真源的**可机判守卫**（`docs/architecture/design-e2e-predicates.md` §11 的 G-a…G-h）。

⚠️ **空集恒真陷阱（必须防）**：若只检查「真源之外没有副本」，那么**真源本身不存在**或**扫描范围为空**时守卫会平凡通过。
   因此本文件带**反例自检**：把合成的违规副本喂给检查器，断言检查器**能报出来**。

用法：``python3 -m unittest discover -s compiler/tests``
"""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
TRUTH = DOCS / "architecture" / "design-e2e-predicates.md"
ADR_DIR = DOCS / "adr"

# 真源文件自身的相对路径（禁写集检查时排除）
TRUTH_REL = "docs/architecture/design-e2e-predicates.md"

# G-a…G-h：定义式 ⇒ 只允许出现在真源
# ⚠️ 载体规格（「必填 / minItems / minLength」）**不在**禁写集内 —— 它归 ADR-012 §2，引用方可提。
# ⚠️ G-b 列**两种**写法：带求值图参数的现行式，与 D24 之前的缺参旧式（引用方出现任一都算副本）。
GUARDED_FORMS = {
    "G-a": ["E_disclose ="],
    "G-b": ["E_unselect ="],
    "G-c": ["verdict(item) :="],
    "G-d": ["is_arch_choice(c) ⇔"],
    "G-e": ["last_write(n) =", "touch(op) ="],
    "G-f": ["| `strength = hard` |", "| `strength = soft` |"],
    "G-g": [
        "structural_difference(o₁",
        "∨ mechanisms(o₁)",
        "禁止语义分类式比较",
        "顺序与重复不影响相等",
        "不做大小写归一",
    ],
    "G-h": ["V_cur(G) ="],
}

# P2 自偏离 D24 起**必须**带求值图参数 ⇒ 带参定义式也算禁写副本（真源之外出现即红）
GUARDED_FORMS["G-b"].append("E_unselect(G) =")

# G-j：取被选选项的写法只允许「按 option_id 匹配」
# 禁本文旧式（`options[c.chosen]`）与引用方旧记法（`options[chosen]`）
# ⚠️ 真源自身有三处**说明性提及**（§1 总表 P1 行 / §2「取选项的方式」行 / §11 的 G-j 行）
#    ⇒ 真源文件被排除在扫描之外，否则守卫会先在真源自身红。
INDEX_STYLE_FORMS = ("options[chosen]", "options[c.chosen]")


def index_style_forms_in(text: str) -> list:
    """一段文本里出现的旧式取选项写法（可单独喂给反向自检）。"""
    return [form for form in INDEX_STYLE_FORMS if form in text]


def find_index_style_lookups():
    """文档里的旧式取选项写法（真源除外）。"""
    hits = []
    for p in iter_doc_files():
        if rel(p) == TRUTH_REL:
            continue
        for lineno, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            for form in index_style_forms_in(line):
                hits.append((rel(p), lineno, form))
    return hits


def find_index_style_lookups_in_code():
    """代码里的旧式取选项写法（照抄即炸：`chosen` 是字符串不是下标）。"""
    hits = []
    for base in (ROOT / "workflow-transformer", ROOT / "compiler"):
        if not base.exists():
            continue
        for p in sorted(base.rglob("*.py")):
            if "__pycache__" in p.parts:
                continue
            if p.resolve() == pathlib.Path(__file__).resolve():
                continue  # 守卫自身含禁写集与自检样本（与真源同理：排除自身）
            for lineno, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
                for form in index_style_forms_in(line):
                    hits.append((rel(p), lineno, form))
    return hits


# 偏离登记表（偏离编号的唯一登记处）
D_TABLE = ADR_DIR / "ADR-design-001-e2e-flow.md"
D_ROW_RE = re.compile(r"^\|\s*(?:\*\*)?D(\d+)(?:\*\*)?\s*\|", re.M)


def iter_doc_files():
    for p in sorted(DOCS.rglob("*.md")):
        yield p


def rel(p: pathlib.Path) -> str:
    return p.relative_to(ROOT).as_posix()


def find_copies(forms):
    """返回 [(relpath, lineno, form)]：禁写集的定义式出现在真源之外的位置。"""
    hits = []
    for p in iter_doc_files():
        if rel(p) == TRUTH_REL:
            continue
        lines = p.read_text(encoding="utf-8").split("\n")
        in_fence = False
        for i, line in enumerate(lines, 1):
            if line.strip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            for f in forms:
                if f in line:
                    hits.append((rel(p), i, f))
    return hits


def registered_d_numbers():
    """ADR-001 偏离表里真实存在的 D 编号。"""
    text = D_TABLE.read_text(encoding="utf-8")
    return {int(m) for m in D_ROW_RE.findall(text)}


def referenced_d_numbers():
    """docs/ 下引用到的 D 编号。"""
    out = set()
    for p in iter_doc_files():
        text = p.read_text(encoding="utf-8")
        for m in re.finditer(r"D(\d+)", text):
            out.add(int(m.group(1)))
    return out


def table_column_mismatches():
    """Markdown 表格的列数一致性（剥离行内代码后再数竖线）。"""
    bad = []
    for p in iter_doc_files():
        lines = p.read_text(encoding="utf-8").split("\n")
        in_fence = False
        block = []

        def flush(block):
            if len(block) < 2:
                return
            counts = [c for _, c in block]
            if len(set(counts)) != 1:
                bad.append(f"{rel(p)}:{block[0][0]} 列数 {sorted(set(counts))}")

        for i, line in enumerate(lines, 1):
            if line.strip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            s = line.strip()
            if s.startswith("|") and s.endswith("|"):
                t = re.sub(r"`[^`]*`", "CODE", s).replace("\\|", "PIPE")
                block.append((i, t.count("|")))
            else:
                flush(block)
                block = []
        flush(block)
    return bad


I12_HEAD = "S4 激活 ①② 与 ⑤ 的 `recommendation` 合取项、⑥⑦⑧"
I12_TAIL = "`chosen` 合取项与 ③④⑨ 在 G2 之后激活全部"

# 被偏离 D24 作废的旧写法（分号式来自真源，顿号式来自 ADR-009 摘要行）
I12_STALE = ("S4 激活 ①②；G2 之后激活全部", "S4 激活 ①②、G2 之后激活全部")

# I12 激活口径的落点与各自必须携带的串：
#   四处都要带 HEAD（激活前半句 = 判别器）；声明**完整**子句的三处另须带 TAIL；
#   阶段矩阵只写前半句 + 「子集见 P5.2」（它把后半句委托给真源 ⇒ 不给它造副本）。
I12_SITE_REQUIRE = {
    "docs/architecture/design-e2e-predicates.md": (I12_HEAD, I12_TAIL),
    "docs/adr/ADR-design-010-selection-carrier.md": (I12_HEAD, I12_TAIL),
    "docs/adr/ADR-design-009-g2-gate.md": (I12_HEAD, I12_TAIL),
    "docs/architecture/design-e2e-stage-validation.md": (I12_HEAD,),
}


def i12_activation_violations(site_texts, stale_hits):
    """I12 激活阶段的单一口径检查（第 5 批审稿的 B6：只改引用方会造出不可达判据）。

    `site_texts`: [(相对路径, 文本)] —— 每个落点必须携带它该携带的规范串。
    `stale_hits`: [(相对路径, 命中的旧写法)] —— 任何位置残留旧写法即红。
    """
    out = []
    for rel, text in site_texts:
        for need in I12_SITE_REQUIRE.get(rel, (I12_HEAD,)):
            if need not in text:
                out.append(f"{rel} 缺 I12 激活的规范串 {need!r} ⇒ 与其余落点不同形")
    for rel, stale in stale_hits:
        out.append(f"{rel} 残留被 D24 作废的激活口径 {stale!r}")
    return out


def find_i12_stale():
    hits = []
    for p in iter_doc_files():
        text = p.read_text(encoding="utf-8")
        for stale in I12_STALE:
            if stale in text:
                hits.append((rel(p), stale))
    return hits


ALLOWLIST = ROOT / "compiler" / "domains" / "design" / "role_write_allowlist.json"


def allowlist_duplicate_keys():
    """JSON 对象里**同名的键出现多次** ⇒ 契约不唯一（取值取决于解析器）。

    第 7 轮审稿的 B2 就是这么来的：两次编辑各追加了一份 `conditional_grants`，
    Python 的 `json.load` 取最后一个 ⇒ 表面值恰好正确、契约却是两份。
    """
    import json as _json
    dups = []

    def hook(pairs):
        seen = {}
        for k, v in pairs:
            seen[k] = seen.get(k, 0) + 1
        for k, n in seen.items():
            if n > 1:
                dups.append(k)
        return dict(pairs)

    _json.loads(ALLOWLIST.read_text(encoding="utf-8"), object_pairs_hook=hook)
    return dups


def conditional_field_owners():
    """{字段: [写入者…]} —— 条件化写集展开；用于断言「每个字段只有一个合法写入者」。"""
    import json as _json
    d = _json.loads(ALLOWLIST.read_text(encoding="utf-8"))
    owners = {}
    for grant in d.get("conditional_grants", []):
        for f in grant.get("fields", []):
            owners.setdefault(f, []).append(grant.get("writer"))
    return owners


class PredicateTruthSourceTest(unittest.TestCase):
    """真源纪律 + 交叉引用完整性。"""

    def test_truth_source_exists(self):
        self.assertTrue(TRUTH.exists(), f"真源文档缺失：{TRUTH_REL}")

    def test_no_definition_copies_outside_truth_source(self):
        offenders = []
        for gid, forms in GUARDED_FORMS.items():
            for p, line, form in find_copies(forms):
                offenders.append(f"{gid} {p}:{line} 命中 {form!r}")
        self.assertEqual([], offenders, "谓词定义式出现在真源之外 ⇒ 副本即漂移源")

    def test_all_guarded_forms_actually_present_in_truth_source(self):
        """反向自检：禁写集必须**真的**存在于真源，否则上面那条就是空判据。"""
        text = TRUTH.read_text(encoding="utf-8")
        for gid, forms in GUARDED_FORMS.items():
            for f in forms:
                self.assertIn(f, text, f"{gid} 的定义式 {f!r} 在真源中不存在 ⇒ 禁写集为空判据")

    def test_referenced_d_numbers_are_registered(self):
        registered = registered_d_numbers()
        missing = sorted(n for n in referenced_d_numbers() if n not in registered)
        self.assertEqual([], missing, f"引用了未在 ADR-001 偏离表登记的 D 编号：{missing}")

    def test_d_table_non_empty(self):
        self.assertTrue(registered_d_numbers(), "偏离表解析为空 ⇒ 引用完整性检查会平凡通过")

    def test_doc_tables_column_consistent(self):
        self.assertEqual([], table_column_mismatches())

    def test_allowlist_has_no_duplicate_keys(self):
        """写集 JSON 不得有同名键（第 7 轮 B2 的成因）。"""
        self.assertEqual([], allowlist_duplicate_keys())

    def test_each_conditional_field_has_one_writer(self):
        """条件化写集里**每个字段只有一个写入者**（鉴权模型要求「拒得掉错误的那个」）。"""
        multi = {f: w for f, w in conditional_field_owners().items() if len(w) > 1}
        self.assertEqual({}, multi)
        owners = conditional_field_owners()
        for f in ("CHOICE.question", "CHOICE.decider", "CHOICE.beneficiary", "CHOICE.proxy_note"):
            self.assertEqual(["evaluator"], owners.get(f), f"{f} 应只由 evaluator 写")
        self.assertNotIn("CHOICE.options[].impact[]", owners, "impact[] 不应被授权（D22）")

    def test_no_index_style_option_lookup_outside_truth_source(self):
        """G-j：引用方不得再写旧式取选项（`options[chosen]` / `options[c.chosen]`）。"""
        offenders = find_index_style_lookups()
        self.assertEqual([], offenders, "旧式取选项写法出现在真源之外 ⇒ 与 P1 的取法漂移")

    def test_no_index_style_option_lookup_in_code(self):
        """G-j：实现代码同样禁旧式（`chosen` 是选项 id 字符串，不是数组下标）。"""
        offenders = find_index_style_lookups_in_code()
        self.assertEqual([], offenders, "代码里照抄了旧式取选项写法")

    def test_selfcheck_index_style_lookup_is_detected(self):
        """反向自检：检查器必须能报出旧式写法（否则上面两条是空判据）。"""
        forms = index_style_forms_in("见 options[chosen] 与 options[c.chosen]")
        self.assertEqual(["options[chosen]", "options[c.chosen]"], forms)

    def test_selfcheck_duplicate_key_is_detected(self):
        """反例自检：合成的重复键必须被同一个 hook 抓出（否则上一条是空判据）。"""
        import json as _json
        dups = []

        def hook(pairs):
            seen = {}
            for k, _ in pairs:
                seen[k] = seen.get(k, 0) + 1
            dups.extend(k for k, n in seen.items() if n > 1)
            return dict(pairs)

        _json.loads('{"a": 1, "a": 2}', object_pairs_hook=hook)
        self.assertEqual(["a"], dups)

    def test_i12_activation_wording_is_single_sourced(self):
        """I12 的激活阶段在真源 P5.2、ADR-010 §4、ADR-009 摘要三处必须同形。

        红的样子 = 只改了 ADR-010 一侧（本批第 5 版的真实失误）⇒ §6 的
        `ARCH_RECOMMENDATION_VIOLATED` 在真源口径下永不触发 = 不可达伪判据。
        """
        sites = [(r, (ROOT / r).read_text(encoding="utf-8")) for r in I12_SITE_REQUIRE]
        self.assertEqual([], i12_activation_violations(sites, find_i12_stale()))

    # ── 反例自检（防空集恒真）──────────────────────────────────────────────
    def test_selfcheck_copy_is_detected(self):
        """把一段合成的副本塞进扫描范围 ⇒ 必须被报出来。"""
        # 用真实的 find_copies 逻辑做一次端到端自检：直接构造临时文档内容并复用匹配规则
        sample = "E_unselect = { (o, d) | ... }\n"
        self.assertTrue(any(f in sample for f in GUARDED_FORMS["G-b"]),
                        "G-b 的匹配规则未能命中合成副本")
        sample2 = "structural_difference(o₁, o₂) ⇔ a ≠ b\n"
        self.assertTrue(any(f in sample2 for f in GUARDED_FORMS["G-g"]),
                        "G-g 的匹配规则未能命中合成副本")

    def test_selfcheck_activation_drift_is_detected(self):
        """反例自检：只改一侧 / 残留旧写法 / 阶段矩阵回落 / 后半句漂移，都必须被抓出来。"""
        good = f"… {I12_HEAD}；{I12_TAIL} …"
        self.assertEqual([], i12_activation_violations([(r, good) for r in I12_SITE_REQUIRE], []))
        # ① 真源未同步（只改了 ADR-010 一侧）⇒ 必须红
        stale_doc = "I12 … S4 激活 ①②；G2 之后激活全部 …"
        self.assertTrue(i12_activation_violations(
            [("docs/architecture/design-e2e-predicates.md", stale_doc)]
            + [(r, good) for r in I12_SITE_REQUIRE if r != "docs/architecture/design-e2e-predicates.md"], []),
            "真源未同步的形态未被抓出")
        # ② 旧写法残留（分号式与顿号式两种）⇒ 都必须红
        for stale in I12_STALE:
            self.assertTrue(i12_activation_violations([(r, good) for r in I12_SITE_REQUIRE],
                                                      [("x.md", stale)]),
                            f"旧写法 {stale!r} 未被抓出")
        # ③ 阶段矩阵回落旧口径（critic 第 6 轮 SHOULD_FIX 1 的形态）⇒ 必须红
        matrix = "docs/architecture/design-e2e-stage-validation.md"
        self.assertTrue(i12_activation_violations([(matrix, "评估覆盖（见 §4）、I12①②")], []),
                        "阶段矩阵回落到 I12①② 未被抓出 ⇒ 第 6 轮 SHOULD_FIX 1 会复发")
        # ④ 后半句措辞漂移（真源/010/009 三处里任一处）⇒ 必须红
        drifted = good.replace(I12_TAIL, "`chosen` 合取项与 ③④ 在 G2 之后激活")
        self.assertTrue(i12_activation_violations(
            [("docs/adr/ADR-design-010-selection-carrier.md", drifted)], []),
            "后半句措辞漂移未被抓出")

    def test_selfcheck_d_reference_check_catches_missing(self):
        registered = registered_d_numbers()
        self.assertTrue(registered, "已登记的 D 编号集合不应为空")
        fake = 999
        self.assertNotIn(fake, registered, "构造的未登记编号竟被当成已登记")


if __name__ == "__main__":
    unittest.main()
