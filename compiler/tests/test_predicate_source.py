"""共享谓词真源的**可机判守卫**（`docs/architecture/design-e2e-predicates.md` §11 的 G-a…G-j，
外加本仓自有的 **G-k**：P7 的代码侧单实现判据）。

⚠️ **空集恒真陷阱（必须防）**：若只检查「真源之外没有副本」，那么**真源本身不存在**或**扫描范围为空**时守卫会平凡通过。
   因此本文件带**反例自检**：把合成的违规副本喂给检查器，断言检查器**能报出来**。

用法：``python3 -m unittest discover -s compiler/tests``
"""
import pathlib
import re
import unittest
import ast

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
    # G-l（P10）：定义式与五条件析取体只允许出现在真源
    "G-l": ["Invalidated(c) ⇔", "① c.chosen 变更", "⑤ 涉及 REQ 的 ext_supported"],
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


# ── G-k：P7（架构选型题识别）的**代码侧**单实现守卫 ──────────────────────
# ⚠️ 为什么需要它（G-d 不够）：
#   G-d 的禁写集是 `"is_arch_choice(c) ⇔"`，扫描范围 `iter_doc_files()` ⇒ **只扫
#   `docs/**/*.md`**，**不扫代码** ⇒ 对「代码里存在第二份 P7 判定式」**零判别力**。
#   实测：`materialize.py` 曾持有一份**任一命中即认**口径的本地判定式（偏离真源 §8
#   定义 D），G-d 全程不报 ⇒ 缺口。
# ⚠️ 真源要求（`docs/architecture/design-e2e-predicates.md` §8）：
#   「I12①、投影器取载体、`apply_patch` 的内核专属写权判定，**三者必须共用同一实现**」。
#
# ⚠️⚠️ **G-k 的已知边界（不得夸大其词）**：G-k 是**形态检测器**，**不是完备的重复检测器**。
#   它能证明「生产代码里**没有第二份「量词调用 + 成员于某集合」形态**的 P7 判定式」，
#   **不能**证明「生产代码里没有第二份 P7 判定式」—— 后者还须覆盖逐行成员判、
#   helper 抽取、`builtins.all` 等形态（**未覆盖**，已登记为遗留 R8）。
#   ⇒ 引用 G-k 全绿时**不得**据此断言「P7 判定式全仓唯一」。

#: P7 判定式的集合判定调用名（`all` = ∀（真源口径）/ `any` = 任一（偏离口径））
P7_SET_CALLS = ("all", "any")

#: P7 的**唯一实现**所在文件（真源同形的那份）
P7_SINGLE_IMPL = "workflow-transformer/design/project.py"

#: P7 的**唯一实现**所在函数
P7_SINGLE_IMPL_FUNC = "find_arch_choice"

#: R2（取用策略未收敛）的**机判标记** —— 必须出现在 `materialize.py` 里
#: ⇒ 未决项不得只停留在散文登记（否则会静默消失）。
R2_MARKER = "# 未决项 R2"
R2_MARKER_FILE = "workflow-transformer/design/materialize.py"


def iter_production_code_files():
    """**域实现模块**的 `.py`（守卫自身除外）。

    ⚠️ **刻意排除交付/夹具载荷树**：`workflow-transformer/exec/case*/`、
    `workflow-transformer/exec/exercise/`、`workflow-transformer/design/<案例>/`、
    `workflow-transformer/plan/<案例>/` —— 那些是**工作包交付源码 / 夹具载荷**，
    不是域实现 ⇒ 把它们算进扫描集会产生**与 P7 无关的误红**（红因极难归因）。
    ⇒ 因此这里**只扫各域目录的顶层 `*.py`** + `compiler/**`（递归，排除 `tests/`）。
    """
    guard = pathlib.Path(__file__).resolve()
    for rel_dir in ("workflow-transformer/design", "workflow-transformer/plan",
                    "workflow-transformer/exec"):
        for p in sorted((ROOT / rel_dir).glob("*.py")):
            if p.resolve() == guard:
                continue
            yield p
    for p in sorted((ROOT / "compiler").rglob("*.py")):
        if "__pycache__" in p.parts or "tests" in p.parts or "runs" in p.parts:
            continue
        if p.resolve() == guard:
            continue
        yield p


def _has_in_comparison(node) -> bool:
    """子树里是否有 `x in <集合>` 形态的 Compare（`ast.In`）。"""
    for sub in ast.walk(node):
        if isinstance(sub, ast.Compare) and any(isinstance(op, ast.In) for op in sub.ops):
            return True
    return False


def p7_decision_sites_in_source(source: str):
    """源码里 P7 判定式站点：`[(行号, 调用名)]`。

    ⚠️ **AST 级** ⇒ 注释与 docstring **不会**被误命中（文本扫描会）。
    ⚠️ 判据 = `all`/`any` 调用 **且** 子树含 `option_id` **且** 子树含**成员于某集合**
    的 `In` 比较（**刻意收紧**）⇒ 只匹配「选项 id **属于** OPTION.id 集合」的形态。
    ⇒ 形如 `any(o["option_id"] == chosen …)` 的**合法成员判**（与 `chosen` 比较）**不**命中
    ⇒ 不会把合法用法误报成「第二份 P7 判定式」。
    """
    sites = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
            continue
        if node.func.id not in P7_SET_CALLS:
            continue
        if "option_id" not in ast.dump(node):
            continue
        if not _has_in_comparison(node):
            continue
        sites.append((node.lineno, node.func.id))
    return sorted(sites)


def find_p7_decision_sites_in_code():
    """域实现代码里 P7 判定式站点：`[(相对路径, 行号, 调用名)]`。"""
    hits = []
    for p in iter_production_code_files():
        try:
            sites = p7_decision_sites_in_source(p.read_text(encoding="utf-8"))
        except SyntaxError as exc:
            # fail-closed：生产代码语法错 ⇒ 守卫无法判定 ⇒ **不得**静默跳过
            raise AssertionError("生产代码语法错误 ⇒ G-k 无法判定：%s（%s）" % (rel(p), exc))
        for lineno, func in sites:
            hits.append((rel(p), lineno, func))
    return hits


def p7_function_node(source: str, func_name: str):
    """AST 定位函数节点；找不到 ⇒ `None`。"""
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == func_name:
            return node
    return None


def p7_function_source(source: str, func_name: str) -> str:
    """取指定函数的源码文本（AST 定位）；找不到 ⇒ `""`。"""
    node = p7_function_node(source, func_name)
    if node is None:
        return ""
    return ast.get_source_segment(source, node) or ""


def p7_has_min_two_options(func_node) -> bool:
    """函数体内是否有 `len(...) >= 2` 形态（定义 D 的另一半）。

    ⚠️ **AST 级** ⇒ docstring 里写 `len(options) >= 2` **不算**（否则该断言会退化成空判据）。
    ⚠️ **写法被钉死**：`len(x) > 1` / `2 <= len(x)` 语义等价但**会判红** ⇒ 这是刻意的
    （写法漂移会让真源与实现的对应关系不可机判）；等价写法需显式登记后再放行。
    """
    if func_node is None:
        return False
    for node in ast.walk(func_node):
        if not isinstance(node, ast.Compare):
            continue
        if not any(isinstance(op, ast.GtE) for op in node.ops):
            continue
        cmp0 = node.comparators[0] if node.comparators else None
        if not (isinstance(cmp0, ast.Constant) and cmp0.value == 2):
            continue
        left = node.left
        if (isinstance(left, ast.Call) and isinstance(left.func, ast.Name)
                and left.func.id == "len"):
            return True
    return False


# 偏离登记表（偏离编号的唯一登记处）
# 锚点路径不变：受管 D 行缩为指针行后仍以 `| D<n> |` 开头，D_ROW_RE 仍匹配 D1–D32
# （落点裁决 `.rddf/reviews/ADR-design-001-d-table-split-ruling.md` §2.4）。
D_TABLE = ADR_DIR / "ADR-design-001-e2e-flow.md"
D_ROW_RE = re.compile(r"^\|\s*(?:\*\*)?D(\d+)(?:\*\*)?\s*\|", re.M)
D_TABLE_WIDTH_LIMIT = 500


def d_row_width_violations(text: str, limit: int = D_TABLE_WIDTH_LIMIT):
    """偏离表超宽 D 数据行：[(1-based 行号, Unicode 字符数)]。

    只取 `D_ROW_RE` 匹配的 D 行（元数据表行 / 普通长行不在受检范围）；
    单位 = `len(line)` 字符数（非 UTF-8 字节）。超限行应先迁入机制文档、原行留指针行。
    """
    out = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if D_ROW_RE.match(line) and len(line) > limit:
            out.append((lineno, len(line)))
    return out


def iter_doc_files():
    for p in sorted(DOCS.rglob("*.md")):
        yield p


def rel(p: pathlib.Path) -> str:
    return p.relative_to(ROOT).as_posix()


def copy_hits_in_text(text, forms):
    """一段文本命中的禁写集成员 → [(lineno, form)]。

    ⚠️ **代码围栏不豁免**（roadmap BL-10）：定义式被抄进 fenced block 同样是漂移源
    （读者照抄即传播）。实测全仓围栏内对禁写集零命中 ⇒ 无假红。
    """
    hits = []
    for i, line in enumerate(text.split("\n"), 1):
        for f in forms:
            if f in line:
                hits.append((i, f))
    return hits


def find_copies(forms):
    """返回 [(relpath, lineno, form)]：禁写集的定义式出现在真源之外的位置。"""
    hits = []
    for p in iter_doc_files():
        if rel(p) == TRUTH_REL:
            continue
        for i, f in copy_hits_in_text(p.read_text(encoding="utf-8"), forms):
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


# ── §11 守卫编号集合 ↔ 代码实现编号集合（双向相等） ──────────────────────
# ⚠️ 为什么需要它：§11 表是守卫台账；若某个编号只写在表里（空头承诺）或只
#   实现在代码里（悬空编号，R7 的 G-k 即此形态）⇒ 台账与实现各说各话，读者
#   无法判断「表里的守卫是否真的存在」。双向集合相等断言把这件事变成可机判。
SECTION_11_GUARD_ROW_RE = re.compile(r"^\|\s*\**?(G-[a-z])\**?\s*\|", re.MULTILINE)


def parse_section_11_guard_ids(text: str) -> set:
    """从真源 §11 守卫表解析编号集合（只认表行，不认正文提及）。"""
    m = re.search(r"^##\s*11\. [^\n]*$", text, re.MULTILINE)
    if not m:
        return set()
    rest = text[m.end():]
    nxt = re.search(r"^##\s", rest, re.MULTILINE)
    section = rest[:nxt.start()] if nxt else rest
    return set(SECTION_11_GUARD_ROW_RE.findall(section))


def implemented_guard_ids() -> set:
    """代码侧实际实现的守卫编号（由实现所用的具名构件推导，不手抄编号清单）。"""
    ids = set(GUARDED_FORMS)
    if I12_HEAD and I12_TAIL and I12_SITE_REQUIRE:
        ids.add("G-i")
    if INDEX_STYLE_FORMS:
        ids.add("G-j")
    if P7_SET_CALLS and P7_SINGLE_IMPL and P7_SINGLE_IMPL_FUNC:
        ids.add("G-k")
    return ids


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

    def test_g_l_reverse_selfcheck(self):
        """G-l 反向自检：把 P10 定义式抄进合成引用方 ⇒ 必须报出。"""
        sample = "## 10b\nInvalidated(c) ⇔ c.status ≠ pending ∧ (① c.chosen 变更 ...)"
        self.assertTrue(any(f in sample for f in GUARDED_FORMS["G-l"]))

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

    def test_d_table_rows_within_width_limit(self):
        """偏离表每行 D 数据行 ≤ 500 字符（超限须迁入机制文档并只留指针行）。"""
        text = D_TABLE.read_text(encoding="utf-8")
        rows = [line for line in text.splitlines() if D_ROW_RE.match(line)]
        self.assertTrue(rows, "偏离表无 D 数据行 ⇒ 行宽判据是空判据")
        self.assertEqual(
            [], d_row_width_violations(text),
            "偏离表 D 数据行超过 500 字符限制（应迁入机制文档、原行缩为指针行）",
        )

    def test_d_row_width_guard_has_teeth(self):
        """反例自检：501 字符 D 行判红、500 字符判绿；非 D 行不计入。"""
        def row(d, width):
            base = f"| D{d} | 源 | 取舍 | 理由 | 归属 |"
            return base[:-1] + " " * (width - len(base)) + "|"

        self.assertEqual([], d_row_width_violations(row(1, 500)))
        self.assertEqual([(1, 501)], d_row_width_violations(row(2, 501)))
        long_meta = "| 关联 change | " + "x" * 600 + " |"
        self.assertEqual([], d_row_width_violations(long_meta))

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

    # ── G-k：P7（架构选型题识别）单实现 ─────────────────────────────────────
    def test_p7_decision_site_is_unique(self):
        """G-k ①：P7 判定式在**域实现代码**里必须**恰好一处**（真源 §8「三者共用同一实现」）。"""
        sites = find_p7_decision_sites_in_code()
        self.assertEqual(1, len(sites),
                         "P7 判定式应恰好 1 处，实际 %d 处：%s" % (len(sites), sites))
        self.assertEqual(P7_SINGLE_IMPL, sites[0][0],
                         "P7 唯一实现应在 %s，实际在 %s" % (P7_SINGLE_IMPL, sites[0][0]))

    def test_p7_uses_all_not_any(self):
        """G-k ②：唯一实现必须用 `all`（∀，真源口径），且**不得**残留 `any` 形态。"""
        sites = find_p7_decision_sites_in_code()
        self.assertTrue(sites, "未找到 P7 判定式 ⇒ 上一条是空判据")
        self.assertEqual("all", sites[0][2],
                         "P7 判定式用了 %r（真源 = ∀ = all）" % (sites[0][2],))
        any_sites = [s for s in sites if s[2] == "any"]
        self.assertEqual([], any_sites, "代码里出现 `any` 形态的 P7 判定式（偏离真源定义 D）：%s" % any_sites)

    def test_p7_requires_at_least_two_options(self):
        """G-k ③：定义 D 的 `len(options) ≥ 2` 半边必须在唯一实现里（`∀` 半边单独不够）。

        ⚠️ **AST 级** ⇒ docstring 里同形文本不算 ⇒ 该断言不会退化成空判据。
        """
        source = (ROOT / P7_SINGLE_IMPL).read_text(encoding="utf-8")
        node = p7_function_node(source, P7_SINGLE_IMPL_FUNC)
        self.assertIsNotNone(node, "%s 里找不到 %s" % (P7_SINGLE_IMPL, P7_SINGLE_IMPL_FUNC))
        self.assertTrue(p7_has_min_two_options(node),
                        "P7 唯一实现缺 `len(options) ≥ 2` 半边（真源定义 D 两半都要）")

    def test_p7_scan_set_excludes_fixture_payloads(self):
        """G-k ②b：扫描集**不得**包含交付/夹具载荷树（否则会产生与 P7 无关的误红）。"""
        offenders = [rel(p) for p in iter_production_code_files()
                     if "/case" in rel(p) or "/exercise" in rel(p)
                     or "/sample/" in rel(p)]
        self.assertEqual([], offenders, "扫描集含夹具/交付载荷路径（会产生与 P7 无关的误红）：%s" % offenders)

    def test_p7_r2_marker_present(self):
        """G-k ④：R2（取用策略未收敛）必须有**机判标记** ⇒ 未决项不得只停留在散文登记。

        ⚠️ 判红含义：R2 被收敛（标记已删）却未同步更新本守卫 ⇒ 提示该收口了。
        """
        src = (ROOT / R2_MARKER_FILE).read_text(encoding="utf-8")
        self.assertIn(R2_MARKER, src,
                      "R2 机判标记缺失 ⇒ 未决项退化为散文登记（会静默消失）")

    def test_selfcheck_p7_old_any_form_is_detected(self):
        """G-k 反例自检：把**旧实现形态**（任一命中即认）喂给检查器 ⇒ 必须被报出。

        ⚠️ 这条是「G-k 对旧实现有判别力」的证据 —— 旧 `materialize.py` 的本地判定式
        当时**零判别力**（G-d 只扫文档）。
        """
        old_form = (
            "def is_arch_choice(node, option_ids):\n"
            "    return any(row.get(\"option_id\") in option_ids for row in node.get(\"options\", []))\n"
        )
        sites = p7_decision_sites_in_source(old_form)
        self.assertEqual(1, len(sites), "旧实现形态未被报出")
        self.assertEqual("any", sites[0][1], "旧实现形态未被识别为 `any` 形态")

    def test_selfcheck_p7_truth_form_is_all_not_any(self):
        """G-k 反例自检：真源形态（`all(...)`）必须被识别为 `all`，**不得**被误报为 `any`。"""
        truth_form = (
            "def find_arch_choice(g):\n"
            "    opt_ids = {n[\"id\"] for n in g[\"nodes\"] if n.get(\"type\") == \"OPTION\"}\n"
            "    return [c for c in by_type(g, \"CHOICE\")\n"
            "            if len(c.get(\"options\") or []) >= 2\n"
            "            and all(o.get(\"option_id\") in opt_ids for o in c[\"options\"])]\n"
        )
        sites = p7_decision_sites_in_source(truth_form)
        self.assertEqual(1, len(sites))
        self.assertEqual("all", sites[0][1])
        self.assertTrue(p7_has_min_two_options(p7_function_node(truth_form, "find_arch_choice")),
                        "真源形态的 len≥2 半边未被识别")

    def test_selfcheck_p7_min_two_options_check_is_detected(self):
        """G-k 反例自检：只有 `all`、**没有** `len ≥ 2` 的形态必须被判为「缺半边」。"""
        without_min = (
            "def find_arch_choice(g):\n"
            "    return [c for c in g[\"nodes\"]\n"
            "            if all(o.get(\"option_id\") in opt_ids for o in c[\"options\"])]\n"
        )
        self.assertFalse(p7_has_min_two_options(p7_function_node(without_min, "find_arch_choice")),
                         "缺 `len ≥ 2` 半边的形态未被识别 ⇒ G-k ③ 是空判据")

    def test_selfcheck_p7_docstring_mention_does_not_count(self):
        """G-k 反例自检：docstring 里写 `len(options) >= 2` **不得**满足 G-k ③。

        ⚠️ 这是「G-k ③ 不是文本空判据」的证据：文本扫描会被 docstring 骗过。
        """
        docstring_only = (
            "def find_arch_choice(g):\n"
            "    \"\"\"定义 D：len(c.options) >= 2 且 ∀o ∈ c.options: o.option_id ∈ OPTION.id。\"\"\"\n"
            "    return [c for c in g[\"nodes\"]]\n"
        )
        self.assertFalse(p7_has_min_two_options(p7_function_node(docstring_only, "find_arch_choice")),
                         "docstring 里的同形文本满足了 G-k ③ ⇒ 该断言会退化成空判据")

    def test_selfcheck_p7_real_impl_mutation_is_detected(self):
        """G-k 反例自检：**从真实实现派生**的变异必须被检出（把一次性实验升级为常驻证据）。

        ⚠️ 前两条自检只喂**玩具样本** ⇒ 真实实现漂移时它们仍全绿 ⇒ 本条才是
        「守卫对真实实现有判别力」的常驻证据。
        """
        source = (ROOT / P7_SINGLE_IMPL).read_text(encoding="utf-8")
        body = p7_function_source(source, P7_SINGLE_IMPL_FUNC)
        self.assertTrue(body, "%s 里取不到 %s 的源码" % (P7_SINGLE_IMPL, P7_SINGLE_IMPL_FUNC))
        # ① 把 `all(` 变异成 `any(` ⇒ 必须被识别为 `any` 形态
        mutated_any = body.replace("all(", "any(")
        self.assertNotEqual(body, mutated_any, "真实实现里没找到 `all(` ⇒ 变异无效")
        sites = p7_decision_sites_in_source(mutated_any)
        self.assertEqual(1, len(sites), "真实实现变异成 `any` 后未被报出")
        self.assertEqual("any", sites[0][1], "真实实现的 `any` 变异未被识别为 `any` 形态")
        # ② 把 `>= 2` 变异成 `>= 1` ⇒ 必须被判为「缺 len≥2 半边」
        mutated_min = body.replace(">= 2", ">= 1")
        self.assertNotEqual(body, mutated_min, "真实实现里没找到 `>= 2` ⇒ 变异无效")
        self.assertFalse(p7_has_min_two_options(p7_function_node(mutated_min, P7_SINGLE_IMPL_FUNC)),
                         "真实实现的 `>= 1` 变异未被识别 ⇒ G-k ③ 对真实实现无判别力")

    def test_selfcheck_p7_legal_membership_check_is_not_a_site(self):
        """G-k 反例自检：合法成员判（与 `chosen` 比较）**不得**被误报成 P7 判定式。

        ⚠️ 收紧判据（`In` 比较）就是为了这条 ⇒ 合法用法不会让守卫误红。
        """
        legal = (
            "def label_of(c, chosen):\n"
            "    return next((o[\"label\"] for o in c[\"options\"] if o[\"option_id\"] == chosen), \"\")\n"
            "def has_any(c, chosen):\n"
            "    return any(o[\"option_id\"] == chosen for o in c[\"options\"])\n"
        )
        self.assertEqual([], p7_decision_sites_in_source(legal),
                         "合法成员判被判成 P7 判定式 ⇒ 守卫会误红")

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

    # ── §11 守卫编号集合 ↔ 代码实现编号集合（双向相等） ──────────────────
    def test_section_11_guard_ids_equal_implemented_ids(self):
        """§11 表编号集合 == 代码实现编号集合（双向；闭合「台账悬空 / 空头承诺」漂移）。"""
        doc_ids = parse_section_11_guard_ids(TRUTH.read_text(encoding="utf-8"))
        impl_ids = implemented_guard_ids()
        self.assertTrue(doc_ids, "§11 守卫表解析为空 ⇒ 集合相等断言是空判据")
        self.assertTrue(impl_ids, "代码实现编号集合为空 ⇒ 集合相等断言是空判据")
        self.assertEqual(
            doc_ids, impl_ids,
            "§11 表与代码实现编号集合不相等：只在表里=%s；只在代码里=%s"
            % (sorted(doc_ids - impl_ids), sorted(impl_ids - doc_ids)))

    def test_selfcheck_guard_id_diff_is_detected(self):
        """反例自检：表里多一个未实现编号 ⇒ 必与实现集合不等。"""
        synthetic = ("## 11. 机械守卫\n\n| # | 守卫 | 红的样子 |\n|---|---|---|\n"
                     "| **G-z** | 未实现的合成守卫 | 样例 |\n\n## 12. 变更纪律\n")
        self.assertEqual({"G-z"}, parse_section_11_guard_ids(synthetic),
                         "解析器未识别合成表行 ⇒ 相等断言无判别力")
        self.assertNotEqual(set(implemented_guard_ids()), parse_section_11_guard_ids(synthetic))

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

    def test_selfcheck_fenced_copy_is_detected(self):
        """反例自检（BL-10）：副本落进代码围栏也必须命中（围栏不再豁免）。"""
        fenced = "示例：\n\n```\nE_unselect(G) = { (o, d) | ... }\n```\n"
        self.assertEqual(
            [(4, "E_unselect(G) =")],
            copy_hits_in_text(fenced, GUARDED_FORMS["G-b"]),
            "围栏内的定义式副本未被 copy_hits_in_text 报出",
        )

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
