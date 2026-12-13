"""ADR-design-011 AC2 / AC6：落点边界（单实现）的可执行 AST 判据。

⚠️ **空集恒真陷阱（必须防）**：本仓 `compiler/` 目前**几乎为空** ⇒「没有违规」对空目录**平凡成立**。
   因此本文件带**反例自检**：把合成的违规样本喂给每个检查器，断言检查器**能报出来**。
   ⇒ 守卫「是否装好」由自检证明，**不是**由「当前恰好没违规」证明。

用法：``python3 -m unittest discover -s compiler/tests -t .``
"""
import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
COMPILER = ROOT / "compiler"
KERNEL = COMPILER / "kernel"
DOMAINS = COMPILER / "domains"
TESTS = COMPILER / "tests"

# AC2(iv) 白名单：允许「读 domains/** 并输出判定/抛违规」的模块（新增须改 ADR-011）
DATA_DRIVEN_WHITELIST = {
    "compiler/kernel/patch_auth.py",
    "compiler/kernel/gate_machine.py",
}

# 不得被 import 的域实现模块（域实现的实现**全局只有一份**，在 workflow-transformer/design/）
DOMAIN_MODULES = {
    "project", "validate", "check_artifacts", "ledger", "handoff",
    "check_handoff", "check_ledgers", "exec_kernel", "plan_kernel", "design",
}

# design 域词汇（AC6：kernel 不得出现）
DESIGN_TOKENS = (
    "assesses", "CHOICE", "OPTION", "REQ", "DRIVER", "NEED", "ASSUME",
    "serves", "relaxes", "selected_as", "rejected_in", "info_snapshot_hash",
)

_BOOLISH = (ast.Compare, ast.BoolOp, ast.UnaryOp, ast.Constant, ast.Name, ast.Attribute, ast.Call)


def rel(path: pathlib.Path) -> str:
    return path.relative_to(ROOT).as_posix()


def iter_py(root: pathlib.Path):
    if root.exists():
        for p in sorted(root.rglob("*.py")):
            yield p


def _docstring_nodes(node):
    """返回该函数体里的 docstring 节点（判据只看代码，不看文档字符串）。"""
    body = getattr(node, "body", [])
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
            and isinstance(body[0].value.value, str):
        return {id(body[0].value)}
    return set()


def _tokens_of(node, skip=()):
    """函数体里出现的所有标识符与字符串常量（跳过 docstring）。"""
    toks = set()
    skip_ids = {id(x) for x in skip}
    for n in ast.walk(node):
        if id(n) in skip_ids:
            continue
        if isinstance(n, ast.Name):
            toks.add(n.id)
        elif isinstance(n, ast.Attribute):
            toks.add(n.attr)
        elif isinstance(n, ast.Constant) and isinstance(n.value, str):
            toks.add(n.value)
    return toks


def check_domain_imports(tree: ast.AST):
    """AC2(i)：禁 import 域实现符号、禁指向 workflow-transformer/** 的 import 或 sys.path 注入。"""
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name.split(".")[0] in DOMAIN_MODULES or "workflow-transformer" in a.name:
                    hits.append((node.lineno, a.name))
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if mod.split(".")[0] in DOMAIN_MODULES or "workflow-transformer" in mod:
                hits.append((node.lineno, mod))
        elif isinstance(node, ast.Attribute) and node.attr == "path" \
                and isinstance(node.value, ast.Name) and node.value.id == "sys":
            hits.append((node.lineno, "sys.path（注入点）"))
    return hits


def check_semantic_judge(tree: ast.AST):
    """AC2(ii)：禁定义与 I0–I11 同语义的判定函数（函数体内含域字面量 且 返回布尔判定）。"""
    hits = []
    for fn in [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
        skip = _docstring_nodes(fn)
        toks = _tokens_of(fn, skip=skip)
        if not any(t in toks for t in DESIGN_TOKENS):
            continue
        for ret in [n for n in ast.walk(fn) if isinstance(n, ast.Return)]:
            if ret.value is not None and isinstance(ret.value, _BOOLISH):
                hits.append((fn.name, fn.lineno))
                break
    return hits


def check_data_driven_judge(tree: ast.AST):
    """AC2(iv)：读 domains/** 数据且输出判定/抛违规的函数（数据驱动逃逸口）。"""
    hits = []
    for fn in [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
        skip = _docstring_nodes(fn)
        toks = _tokens_of(fn, skip=skip)
        if not any("domains" in t for t in toks):
            continue
        judges = False
        for ret in [n for n in ast.walk(fn) if isinstance(n, ast.Return)]:
            if ret.value is not None and isinstance(ret.value, _BOOLISH):
                judges = True
        raises = any(isinstance(n, ast.Raise) for n in ast.walk(fn))
        if judges or raises:
            hits.append((fn.name, fn.lineno))
    return hits


def check_kernel_vocabulary(tree: ast.AST):
    """AC6：kernel 层不得出现 design 域词汇。"""
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id in DESIGN_TOKENS:
            hits.append((node.lineno, node.id))
        elif isinstance(node, ast.Attribute) and node.attr in DESIGN_TOKENS:
            hits.append((node.lineno, node.attr))
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and any(t in node.value for t in DESIGN_TOKENS):
            hits.append((node.lineno, node.value[:40]))
    return hits


def check_tests_not_imported(tree: ast.AST):
    """运行时不得 import 测试目录（防止「第二份判定」藏在 tests 里被生产代码调用）。"""
    hits = []
    for node in ast.walk(tree):
        mods = []
        if isinstance(node, ast.Import):
            mods = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            mods = [node.module or ""]
        for m in mods:
            if "tests" in m.split("."):
                hits.append((node.lineno, m))
    return hits


class SingleImplBoundaryTest(unittest.TestCase):
    """AC2 的四条判据 + AC6 + 反例自检。"""

    def _scan(self, check, roots=None):
        hits = []
        for p in iter_py(COMPILER) if roots is None else (q for r in roots for q in iter_py(r)):
            tree = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
            for h in check(tree):
                hits.append(f"{rel(p)}:{h}")
        return hits

    def test_i_no_domain_imports(self):
        self.assertEqual([], self._scan(check_domain_imports))

    def test_ii_no_semantic_judge_functions(self):
        """AC2(ii)。

        ⚠️ 作用域：**不含** `compiler/tests/**` —— 测试辅助函数天然会提到域词汇
        （例：`option_branch()` 只是去 schema 里取 OPTION 分支），但它**不是运行时判定**。
        「测试里藏第二份判定」的风险由 `test_runtime_does_not_import_tests` 兜
        （运行时不得 import 测试 ⇒ 测试里的判定不会被生产路径调用）。
        """
        offenders = []
        for p in iter_py(COMPILER):
            if rel(p).startswith("compiler/tests/"):
                continue
            tree = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
            for h in check_semantic_judge(tree):
                offenders.append(f"{rel(p)}:{h}")
        self.assertEqual([], offenders)

    def test_iii_no_py_under_domains(self):
        # 平铺规则：compiler/domains/** 下不得存在任何 .py（ADR-011 AC2(iii)）
        offenders = [rel(p) for p in iter_py(DOMAINS)]
        self.assertEqual([], offenders)

    def test_iv_no_data_driven_judge_outside_whitelist(self):
        offenders = []
        for p in iter_py(COMPILER):
            if rel(p) in DATA_DRIVEN_WHITELIST:
                continue
            if rel(p).startswith("compiler/tests/"):
                continue  # 测试按定义会「读 domains 数据并断言」；它们不是运行时判定
            tree = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
            for h in check_data_driven_judge(tree):
                offenders.append(f"{rel(p)}:{h}")
        self.assertEqual([], offenders)

    def test_vi_kernel_has_no_design_vocabulary(self):
        self.assertEqual([], self._scan(check_kernel_vocabulary, roots=[KERNEL]))

    def test_runtime_does_not_import_tests(self):
        offenders = []
        for p in iter_py(COMPILER):
            if rel(p).startswith("compiler/tests/"):
                continue
            tree = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
            for h in check_tests_not_imported(tree):
                offenders.append(f"{rel(p)}:{h}")
        self.assertEqual([], offenders)

    # ── 反例自检（防空集恒真）──────────────────────────────────────────────
    def test_selfcheck_domain_import_is_caught(self):
        src = "import project\nfrom validate import check\n"
        self.assertTrue(check_domain_imports(ast.parse(src)), "AC2(i) 检查器未能报出违规 import")

    def test_selfcheck_sys_path_injection_is_caught(self):
        src = "import sys\nsys.path.append('/x')\n"
        self.assertTrue(check_domain_imports(ast.parse(src)), "AC2(i) 检查器未能报出 sys.path 注入")

    def test_selfcheck_semantic_judge_is_caught(self):
        src = (
            "def check_i2(graph):\n"
            "    for n in graph['nodes']:\n"
            "        if n['type'] == 'OPTION':\n"
            "            return True\n"
            "    return False\n"
        )
        self.assertTrue(check_semantic_judge(ast.parse(src)), "AC2(ii) 检查器未能报出同语义判定函数")

    def test_selfcheck_data_driven_judge_is_caught(self):
        src = (
            "def judge(graph):\n"
            "    rules = load('domains/design/rules.json')\n"
            "    return bool(rules.get('x'))\n"
        )
        self.assertTrue(check_data_driven_judge(ast.parse(src)), "AC2(iv) 检查器未能报出数据驱动判定")

    def test_selfcheck_kernel_vocabulary_is_caught(self):
        src = "def f(g):\n    return any(e['type'] == 'assesses' for e in g['edges'])\n"
        self.assertTrue(check_kernel_vocabulary(ast.parse(src)), "AC6 检查器未能报出 design 域词汇")

    def test_selfcheck_clean_sample_is_clean(self):
        """阴性对照：合规样本不得被误报（否则守卫会因噪声而被绕过）。"""
        src = (
            "def canonical(obj):\n"
            "    return json.dumps(obj, sort_keys=True)\n"
            "\n"
            "def run(stage, ops):\n"
            "    return apply(stage, ops)\n"
        )
        tree = ast.parse(src)
        self.assertEqual([], check_domain_imports(tree))
        self.assertEqual([], check_semantic_judge(tree))
        self.assertEqual([], check_data_driven_judge(tree))
        self.assertEqual([], check_kernel_vocabulary(tree))


if __name__ == "__main__":
    unittest.main()
