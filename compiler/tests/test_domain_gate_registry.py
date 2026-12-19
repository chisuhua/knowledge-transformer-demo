"""按域参数表的机判判据（ADR-compiler-002 决策一/二/三）。

⚠️ 空集恒真陷阱：每条断言前先断言「集合非空」，否则表为空 / 发现逻辑返回空 ⇒ 平凡通过。
"""
import contextlib
import hashlib
import importlib.util
import json
import pathlib
import re
import shutil
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
_TESTS_DIR = pathlib.Path(__file__).resolve().parent


def _load(name: str):
    """按显式路径加载同目录模块（内核守卫禁止 sys.path 注入）。

    ⚠️ **单例键带绝对路径**：同一棵树内复用（⇒ 「测试改表」与「门禁读表」落在
    **同一个** dict 上，否则补丁静默失效、判据平凡通过）；**另一棵树**的同名模块
    不复用（跨树污染）。
    """
    mod_path = (_TESTS_DIR / f"{name}.py").resolve()
    key = f"{name}@{mod_path}"
    existing = sys.modules.get(key)
    if existing is not None:
        return existing
    spec = importlib.util.spec_from_file_location(key, mod_path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    try:
        spec.loader.exec_module(mod)
    except BaseException:
        sys.modules.pop(key, None)
        raise
    return mod


registry = _load("domain_gate_registry")


def _sha256_file(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@contextlib.contextmanager
def _patched_table(overrides: dict):
    """临时替换参数表（内存语义，不改磁盘）。"""
    saved = {k: dict(v) for k, v in registry.DOMAIN_TABLE.items()}
    try:
        for domain, entry in overrides.items():
            base = dict(saved.get(domain, {}))
            base.update(entry)
            registry.DOMAIN_TABLE[domain] = base
        yield
    finally:
        registry.DOMAIN_TABLE.clear()
        registry.DOMAIN_TABLE.update(saved)


@contextlib.contextmanager
def _table_without(domain: str):
    """临时**移除**某域的登记（模拟「表被回退、域包 manifest 仍在」的逆序回滚）。"""
    saved = {k: dict(v) for k, v in registry.DOMAIN_TABLE.items()}
    try:
        registry.DOMAIN_TABLE.pop(domain, None)
        yield
    finally:
        registry.DOMAIN_TABLE.clear()
        registry.DOMAIN_TABLE.update(saved)


def _make_ghost(root: pathlib.Path) -> pathlib.Path:
    """构造一个**完整合法**的未登记域包（manifest + lockfile + templates）。

    ⚠️ 不得用缺字段的假 manifest 充数 —— 它会先死在 `load_runtime_manifest`，
    无法证明「未登记」检测被触发。
    """
    ghost = root / "compiler" / "domains" / "ghost"
    (ghost / "prompts" / "templates").mkdir(parents=True)
    template = ghost / "prompts" / "templates" / "r.md"
    template.write_text("# ghost role\n", encoding="utf-8")
    manifest = {
        "schema": "prompt-domain-manifest-v1",
        "scenarios": [{
            "scenario_id": "ghost-draft",
            "domain": "ghost",
            "stage": "S1",
            "role": "ghost",
            "variant": "default",
            "status": "draft",
            "version": 1,
            "meta_vars": [],
            "layers": {"role": {"path": "templates/r.md",
                                "sha256": "sha256:" + _sha256_file(template)}},
            "content_hash": "sha256:" + "0" * 64,
        }],
    }
    (ghost / "prompts" / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (ghost / "prompts" / "versions.lock.json").write_text(
        json.dumps({"schema": "prompt-domain-lock-v1",
                    "entries": {"ghost-draft@1": manifest["scenarios"][0]["content_hash"]}},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return ghost


def _make_real_domains(root: pathlib.Path) -> None:
    """把真实域包复制到临时树（保持 manifest / lockfile 原样 ⇒ 校验链成立）。"""
    (root / "compiler" / "domains").mkdir(parents=True)
    for domain in ("design", "plan", "exec", "knowledge"):
        src = ROOT / "compiler" / "domains" / domain
        if src.exists():
            shutil.copytree(src, root / "compiler" / "domains" / domain)


class DomainTableTests(unittest.TestCase):
    """决策一：参数表本身。"""

    def test_table_is_not_empty(self):
        self.assertTrue(registry.DOMAIN_TABLE, "参数表为空 ⇒ 后续断言会平凡通过")

    def test_every_registered_domain_has_a_manifest_path(self):
        for domain, entry in registry.DOMAIN_TABLE.items():
            self.assertTrue(entry.get("manifest"), f"{domain} 缺 manifest 路径")
            self.assertTrue((ROOT / entry["manifest"]).is_file(),
                            f"{domain} 的 manifest 不存在：{entry['manifest']}")

    def test_knowledge_registers_manifest_only(self):
        """V7：knowledge 只登记 manifest 一项（未声明 go-live 范围）。"""
        self.assertEqual(set(registry.DOMAIN_TABLE["knowledge"].keys()), {"manifest"})

    def test_discovered_domains_are_all_registered(self):
        found = registry.discover_manifest_domains(ROOT)
        self.assertTrue(found, "磁盘上未发现任何域 manifest ⇒ 发现逻辑平凡通过")
        self.assertEqual(found, set(registry.DOMAIN_TABLE),
                         "磁盘域集合与登记集合不等（未登记域 / 登记失效）")

    def test_registry_module_lives_under_compiler_tests(self):
        """决策三：表落 `compiler/tests/` 侧 —— **不得**落 `compiler/domains/`。

        理由：`ADR-design-011` AC2(iv) 封堵「据 domains 数据返回门禁判定结果」，
        表是**门禁判据**、不是域声明数据。
        """
        self.assertEqual(_TESTS_DIR, pathlib.Path(registry.__file__).resolve().parent)
        self.assertNotIn("domains", _TESTS_DIR.parts)

    def test_domains_table_has_no_python_files(self):
        """AC2(iii)：`compiler/domains/**` 不得存在任何 `.py`（本表不得引入）。"""
        offenders = [p for p in (ROOT / "compiler" / "domains").rglob("*.py")]
        self.assertEqual([], offenders)


class ReconciliationTests(unittest.TestCase):
    """决策二：三类失配各自报违规。"""

    def _tree(self, tmp: str) -> pathlib.Path:
        root = pathlib.Path(tmp)
        _make_real_domains(root)
        _make_ghost(root)
        # ③ 域包残缺：目录存在、无 prompts/manifest.json
        orphan = root / "compiler" / "domains" / "orphan"
        orphan.mkdir(parents=True)
        (orphan / "role_read_allowlist.json").write_text("{}\n", encoding="utf-8")
        return root

    def test_unregistered_domain_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            violations = registry.reconciliation_violations(self._tree(d))
            self.assertTrue(any("ghost" in v and "未登记" in v for v in violations), violations)

    def test_broken_domain_package_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            violations = registry.reconciliation_violations(self._tree(d))
            self.assertTrue(any("orphan" in v and "残缺" in v for v in violations), violations)

    def test_broken_registration_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            root = self._tree(d)
            with _patched_table({"plan": {"manifest": "compiler/domains/plan/prompts/missing.json"}}):
                violations = registry.reconciliation_violations(root)
            self.assertTrue(any("plan" in v and "失效" in v for v in violations), violations)

    def test_manifest_domain_mismatch_is_reported(self):
        """登记失效的第二种：manifest 的 `domain` 字段与目录名不符。"""
        with tempfile.TemporaryDirectory() as d:
            root = self._tree(d)
            target = root / "compiler" / "domains" / "plan" / "prompts" / "manifest.json"
            data = json.loads(target.read_text(encoding="utf-8"))
            data["scenarios"][0]["domain"] = "not-plan"
            target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            with _patched_table({"plan": {"manifest": "compiler/domains/plan/prompts/manifest.json"}}):
                violations = registry.reconciliation_violations(root)
            self.assertTrue(any("plan" in v and "失效" in v for v in violations), violations)

    def test_lockfile_mismatch_is_reported(self):
        """登记失效的第三种：lockfile 等式链不匹配（走运行时入口 ⇒ 必被拒）。"""
        with tempfile.TemporaryDirectory() as d:
            root = self._tree(d)
            lock = root / "compiler" / "domains" / "plan" / "prompts" / "versions.lock.json"
            data = json.loads(lock.read_text(encoding="utf-8"))
            key = next(iter(data["entries"]))
            data["entries"][key] = "sha256:" + "1" * 64
            lock.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            with _patched_table({"plan": {"manifest": "compiler/domains/plan/prompts/manifest.json"}}):
                violations = registry.reconciliation_violations(root)
            self.assertTrue(any("plan" in v and "失效" in v for v in violations), violations)

    def test_manifest_outside_runtime_root_is_reported(self):
        """登记失效的第四种：manifest 路径不在运行时根内 ⇒ 运行时入口必拒。

        ⇒ 证明校验**走运行时入口**（路径在运行时根内 / domain == 目录名 / lockfile 等式链），
        而不是裸 `json.loads`（裸读不会因「不在运行时根」而失败）。

        ⚠️ 注入路径的**表键与路径域保持一致**（`compiler/domains/plan/prompts/` 之外
        但末两段仍是 `domains/plan`）⇒ 判别力落在「运行时根内」这一项上
        ⇒ 不会被「表键↔路径域」预检提前接管。
        """
        with tempfile.TemporaryDirectory() as d:
            root = self._tree(d)
            outside = root / "compiler" / "domains" / "plan" / "elsewhere" / "manifest.json"
            outside.parent.mkdir(parents=True, exist_ok=True)
            outside.write_text(json.dumps({
                "schema": "prompt-domain-manifest-v1",
                "scenarios": [{
                    "scenario_id": "x", "domain": "plan", "stage": "S1", "role": "r",
                    "variant": "default", "status": "draft", "version": 1,
                    "meta_vars": [], "layers": {},
                    "content_hash": "sha256:" + "0" * 64,
                }],
            }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            rel = "compiler/domains/plan/elsewhere/manifest.json"
            with _patched_table({"plan": {"manifest": rel}}):
                violations = registry.reconciliation_violations(root)
            self.assertTrue(any("plan" in v and "失效" in v for v in violations), violations)
            # 判别力归属：必须是**运行时入口**拒绝（而非表键↔路径域预检）
            self.assertFalse(any("指向别域" in v for v in violations), violations)

    def test_registration_pointing_to_another_domain_is_reported(self):
        """登记项指向**别域**的 manifest ⇒ 必须报「登记失效」（否则零违规通过）。

        ⚠️ `load_runtime_manifest` 只校验 manifest 自身 `domain` 字段 vs **路径所在
        目录名**，与**表键**无关 ⇒ 别名登记会全部通过校验 ⇒ 必须由对账侧补判。
        """
        with tempfile.TemporaryDirectory() as d:
            root = self._tree(d)
            with _patched_table({"plan": {"manifest": "compiler/domains/design/prompts/manifest.json"}}):
                violations = registry.reconciliation_violations(root)
            self.assertTrue(any("plan" in v and "失效" in v for v in violations), violations)

    def test_clean_tree_has_no_violations(self):
        """阴性对照：无失配 ⇒ 空集合（防「永远红」的假守卫）。"""
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            _make_real_domains(root)
            violations = registry.reconciliation_violations(root)
            self.assertEqual([], violations)

    def test_rollback_order_reversed_is_reported(self):
        """AC4（回滚可判）：**逆序**回退（先退参数化表、域包 manifest 仍在）⇒ 必被报为「未登记域」。

        ⇒ 由此固定回滚顺序为「**先**停用/移除 manifest，**再**退表」；
        逆序不会静默（不会「没人报错 ⇒ 看起来没事」）。
        """
        with tempfile.TemporaryDirectory() as d:
            root = self._tree(d)
            with _table_without("plan"):
                violations = registry.reconciliation_violations(root)
            self.assertTrue(any("plan" in v and "未登记" in v for v in violations), violations)

    def test_ignored_dirs_are_not_reported(self):
        """测试注入口：忽略指定目录（**仅**内部入口有该能力）。"""
        with tempfile.TemporaryDirectory() as d:
            root = self._tree(d)
            violations = registry._reconciliation_violations(root, ignored_dirs=("ghost", "orphan"))
            self.assertEqual([], violations)

    def test_public_entry_has_no_ignore_switch(self):
        """门禁的公开入口**不得**提供忽略/放行开关（fail-closed 不可被绕过）。

        ⚠️ 早期实现有 `ignored_dirs` 形参 ⇒ 任何调用方传一个域名即可静默关掉
        本 ADR 存在的理由 ⇒ 已移除；忽略能力只存在于私有名 `_reconciliation_violations`。
        """
        import inspect

        params = inspect.signature(registry.reconciliation_violations).parameters
        self.assertEqual(["root"], list(params), "公开门禁入口不得带任何可选形参")
        self.assertNotIn("ignored_dirs", params)

    def test_gate_call_path_uses_public_entry(self):
        """门禁实现调用的必须是**公开入口**（不得走带忽略开关的内部入口）。"""
        src = (_TESTS_DIR / "prompt_golive_gate.py").read_text(encoding="utf-8")
        self.assertIn("registry.reconciliation_violations(", src)
        self.assertNotIn("registry._reconciliation_violations(", src)


class EvidenceIsolationTests(unittest.TestCase):
    """AC6：证据按域取 —— 某域无证据 ⇒ `N/A`，**不得**回退读别域证据。"""

    def test_missing_domain_evidence_is_not_served_from_another_domain(self):
        gate = _load("prompt_golive_gate")
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            with _patched_table({"design": {"retry_evidence": "compiler/tests/fixtures/none.json"}}):
                self.assertEqual(gate.retry_status(root, "design"), "N/A")

    def test_unregistered_domain_has_no_evidence(self):
        gate = _load("prompt_golive_gate")
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(gate.retry_status(pathlib.Path(d), "no-such-domain"), "N/A")

    def test_registered_domain_without_evidence_is_na_even_if_other_domain_is_fresh(self):
        """**不串域**的核心反例：design 证据新鲜，plan/exec 未登记证据 ⇒ 仍须 `N/A`。

        旧实现忽略 `domain` 参数、只读全局 `RETRY_EVIDENCE` ⇒ plan/exec 会被误判 `enabled`。
        """
        gate = _load("prompt_golive_gate")
        self.assertEqual(gate.retry_status(ROOT, "design"), "enabled")
        for domain in ("plan", "exec"):
            self.assertEqual(gate.retry_status(ROOT, domain), "N/A", domain)

    def test_evidence_path_is_taken_per_domain(self):
        """把 design 的证据指向**别的域**的证据文件 ⇒ 该别域仍须 `N/A`（证据不外借）。"""
        gate = _load("prompt_golive_gate")
        other_evidence = "compiler/tests/fixtures/prompt_retry/evidence.json"
        with _patched_table({"design": {"retry_evidence": other_evidence},
                             "other": {"manifest": "compiler/domains/plan/prompts/manifest.json",
                                       "retry_evidence": other_evidence}}):
            self.assertEqual(gate.retry_status(ROOT, "other"), "enabled")
            self.assertEqual(gate.retry_status(ROOT, "exec"), "N/A")


class ParityTests(unittest.TestCase):
    """AC1：design 域结论逐项不变（回归护栏）。"""

    def test_design_matrix_and_violations_are_stable(self):
        gate = _load("prompt_golive_gate")
        matrix = gate.domain_matrix(ROOT, "design")
        self.assertTrue(matrix["in_scope"])
        self.assertEqual({k: "pass" for k in matrix["matrix"]}, matrix["matrix"])
        self.assertEqual([], gate.active_gate_violations(ROOT))

    def test_design_retry_status_still_enabled(self):
        gate = _load("prompt_golive_gate")
        self.assertEqual(gate.retry_status(ROOT, "design"), "enabled")


# ── G4（门禁不吸收域谓词 · AC5）──────────────────────────────────────────
#: knowledge 域判定谓词的真源（谓词编号 + 判定式标识符）
_PREDICATE_DOC = ROOT / "docs" / "architecture" / "knowledge-e2e-predicates.md"


def knowledge_predicate_tokens() -> list:
    """从谓词真源抽出**判定谓词**标识符（`KG*` 编号 + 判定式名）。

    ⚠️ 抽取失败 ⇒ 返回空列表（调用方**必须**另行断言非空，否则守卫平凡通过）。
    """
    if not _PREDICATE_DOC.is_file():
        return []
    text = _PREDICATE_DOC.read_text(encoding="utf-8")
    tokens = set(re.findall(r"\*\*(KG\d+)\*\*\s*\|\s*`([a-z_]+)`", text))
    names = {name for _, name in tokens}
    numbers = {number for number, _ in tokens}
    return sorted(names | numbers)


def knowledge_predicate_numbers() -> set:
    """真源中出现的**全部** `KG\\d+` 编号（不论其书写形态）。

    ⇒ 用于「词表抽取完整性」断言：抽出的编号集合必须等于全部编号集合
    ⇒ 谓词若以别的形态写入真源（表格行格式变了），完整性断言即红
    ⇒ 守卫覆盖面不会随文档格式漂移而静默缩小。
    """
    if not _PREDICATE_DOC.is_file():
        return set()
    return set(re.findall(r"\bKG\d+\b", _PREDICATE_DOC.read_text(encoding="utf-8")))


#: 判定谓词的**标识符**匹配（整词；避免 `citation_x` 命中 `citation_xy`）
def _predicate_hits(text: str, tokens) -> list:
    hits = []
    for token in tokens:
        pattern = r"(?<![A-Za-z0-9_])" + re.escape(token) + r"(?![A-Za-z0-9_])"
        for match in re.finditer(pattern, text):
            line = text.count("\n", 0, match.start()) + 1
            hits.append(f"{token}@{line}")
    return hits


#: 门禁实现 + 参数表（**扫描面**：AC5 只禁判定谓词，不禁声明式标识符）
_GATE_SCAN_TARGETS = ("compiler/tests/prompt_golive_gate.py",
                       "compiler/tests/domain_gate_registry.py")


class ModuleSingletonScopeTests(unittest.TestCase):
    """模块单例的**作用域**：同树复用、跨树不复用（防跨树污染）。"""

    def test_sibling_singleton_does_not_leak_across_trees(self):
        """sibling 单例**不得**跨树复用：另一棵树的门禁必须用另一棵树的参数表。

        ⚠️ 裸名索引（`sys.modules["domain_gate_registry"]`）会让 BASE 侧与 HEAD 侧
        共用同一张表 ⇒ parity 对照失真（本轮已修过一次的「双实例」问题的变体）。

        ⚠️ 在**子进程**里跑：跨树验证要动 `sys.modules`（同一进程内切换 kernel /
        registry）⇒ 若在父进程做，会污染后续用例的模块状态（本轮曾因此把
        `test_kernel_runner` 等打红）⇒ 子进程隔离。
        """
        import shutil
        import subprocess
        import textwrap

        other = pathlib.Path(tempfile.mkdtemp(prefix="other-tree-"))
        try:
            shutil.copytree(_TESTS_DIR, other / "tests")
            script = textwrap.dedent(f"""
                import importlib.util, pathlib, sys
                other = pathlib.Path({str(other)!r})
                spec = importlib.util.spec_from_file_location(
                    "prompt_golive_gate_other", other / "tests" / "prompt_golive_gate.py")
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                print(mod.registry.__file__)
            """)
            out = subprocess.run([sys.executable, "-c", script],
                                 capture_output=True, text=True, check=True).stdout.strip()
            self.assertIn(str(other), out,
                          f"另一棵树的门禁加载的仍是本树 registry ⇒ 跨树污染（实际 {out}）")
            self.assertNotIn(str(ROOT.resolve()), out)
        finally:
            shutil.rmtree(other, ignore_errors=True)

    def test_kernel_module_follows_the_tree_that_uses_it(self):
        """同进程内先后用两棵树 ⇒ `kernel` 必须**随树切换**（不得串树）。

        ⚠️ 这是本轮已修过一次的「双实例」问题的**变体**：裸名 `sys.modules["kernel"]`
        会让 BASE 侧与 HEAD 侧共用同一份 kernel ⇒ parity 对照失真。

        ⚠️ 在**子进程**里跑（跨树验证要切换 `sys.modules["kernel"]` ⇒ 父进程内做会
        污染后续用例的模块状态）。
        """
        import shutil
        import subprocess
        import textwrap

        other = pathlib.Path(tempfile.mkdtemp(prefix="other-tree-"))
        try:
            shutil.copytree(ROOT / "compiler", other / "compiler")
            script = textwrap.dedent(f"""
                import importlib.util, pathlib, sys
                other = pathlib.Path({str(other)!r})
                here = pathlib.Path({str(ROOT)!r})

                def load_reg(root, tag):
                    p = root / "compiler" / "tests" / "domain_gate_registry.py"
                    spec = importlib.util.spec_from_file_location(tag, p)
                    m = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(m)
                    return m

                a = load_reg(here, "reg_a")
                a._load_runtime_manifest(
                    here / "compiler" / "domains" / "design" / "prompts" / "manifest.json", here)
                print("A", sys.modules["kernel"].__file__)
                b = load_reg(other, "reg_b")
                b._load_runtime_manifest(
                    other / "compiler" / "domains" / "design" / "prompts" / "manifest.json", other)
                print("B", sys.modules["kernel"].__file__)
                print("B_PROMPT", sys.modules["kernel.prompt"].__file__)
            """)
            out = subprocess.run([sys.executable, "-c", script],
                                 capture_output=True, text=True, check=True).stdout
            lines = dict(line.split(" ", 1) for line in out.strip().splitlines())
            self.assertIn(str(ROOT.resolve()), lines["A"],
                          "本树加载后 kernel 未指向本树")
            self.assertIn(str(other.resolve()), lines["B"],
                          "kernel 未随树切换 ⇒ 跨树污染（BASE/HEAD parity 会失真）")
            self.assertIn(str(other.resolve()), lines["B_PROMPT"],
                          "kernel 子模块未随树切换 ⇒ 跨树污染")
        finally:
            shutil.rmtree(other, ignore_errors=True)


class GateAbsorbsNoDomainPredicateTests(unittest.TestCase):
    """AC5：门禁实现与参数化表**不得**出现域判定谓词。"""

    def test_predicate_token_list_is_not_empty(self):
        """真源可读且能抽出谓词 ⇒ 否则后续扫描会平凡通过。"""
        tokens = knowledge_predicate_tokens()
        self.assertTrue(tokens, f"谓词真源不可读或抽不出谓词：{_PREDICATE_DOC}")

    def test_predicate_extraction_is_complete(self):
        """词表抽取**完整**：抽出的 KG 编号集合 == 真源中出现的全部 KG 编号。

        ⇒ 真源若改了书写形态（表格行不再是「粗体编号 | 判定式名」两列），本断言即红
        ⇒ 守卫覆盖面不会随文档格式漂移而静默缩小（否则谓词进了门禁也不被扫出）。
        """
        extracted = {t for t in knowledge_predicate_tokens() if t.startswith("KG")}
        self.assertTrue(extracted, "抽不出任何 KG 编号 ⇒ 词表不完整")
        self.assertEqual(knowledge_predicate_numbers(), extracted,
                         "谓词词表抽取不完整（真源书写形态可能已变 ⇒ 抽取规则需同步）")

    def test_gate_implementation_has_no_domain_predicate(self):
        tokens = knowledge_predicate_tokens()
        self.assertTrue(tokens, "谓词词表为空 ⇒ 扫描平凡通过")
        for rel in _GATE_SCAN_TARGETS:
            path = ROOT / rel
            self.assertTrue(path.is_file(), rel)
            hits = _predicate_hits(path.read_text(encoding="utf-8"), tokens)
            self.assertEqual([], hits, f"{rel} 出现域判定谓词：{hits}")

    def test_predicate_scan_has_positive_control(self):
        """阳性对照：注入一个判定谓词标识符 ⇒ 必被扫出（否则守卫是空转）。"""
        tokens = knowledge_predicate_tokens()
        self.assertTrue(tokens, "谓词词表为空 ⇒ 阳性对照平凡通过")
        sample = "def judge(x):\n    return ingest_fidelity(x)\n"
        self.assertTrue(_predicate_hits(sample, tokens))

    def test_predicate_scan_has_negative_control(self):
        """阴性对照：声明式标识符（节点类型名 / 基础设施字段）⇒ 不得被扫出。"""
        tokens = knowledge_predicate_tokens()
        self.assertTrue(tokens, "谓词词表为空 ⇒ 阴性对照平凡通过")
        sample = 'KNOWN = {"SH", "REQ", "ADR"}\nPATH = "compiler/domains/design/prompts/manifest.json"\n'
        self.assertEqual([], _predicate_hits(sample, tokens))


# ── G5（不夸大关闭范围 · AC7）─────────────────────────────────────────────
class ClosureScopeRegistrationTests(unittest.TestCase):
    """AC7：调用方清单被登记 + 「运行时层未关闭」被显式登记（且不得被夸大）。"""

    def _callers_of_gate(self) -> list:
        """全仓 `active_gate_violations` 的调用方文件（相对路径，排序）。"""
        callers = []
        for path in ROOT.rglob("*.py"):
            rel = path.relative_to(ROOT).as_posix()
            if rel.startswith(".rddf/wt/") or "/.rddf/wt/" in rel:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            if "active_gate_violations" in text:
                callers.append(rel)
        return sorted(callers)

    def test_gate_callers_are_all_on_tests_side(self):
        """调用方清单 = 全仓实际调用点 ⇒ 必须**全部**在 `compiler/tests/` 侧。

        ⇒ 这是「运行时层未关闭」的**可执行**判据：一旦有人把门禁接进运行时
        （`compiler/kernel/**` 等产品路径），本断言即红 ⇒ 必须同时改 ADR 与文档。
        """
        callers = self._callers_of_gate()
        self.assertTrue(callers, "未找到调用方 ⇒ 断言平凡通过")
        outside = [c for c in callers if not c.startswith("compiler/tests/")]
        self.assertEqual([], outside, f"门禁出现了 tests 侧之外的调用方：{outside}")

    def test_kernel_runner_does_not_call_the_gate(self):
        """`compiler/kernel/runner.py` **不调用**本门禁（AC7 明文事实）。"""
        runner = ROOT / "compiler" / "kernel" / "runner.py"
        self.assertTrue(runner.is_file())
        self.assertNotIn("active_gate_violations", runner.read_text(encoding="utf-8"))

    def test_docs_do_not_claim_runtime_blocks_unregistered_domains(self):
        """文档层负向断言：仓内文档**不得**表述为「运行时已拦未登记的域」。

        口径：命中「运行时…(已拦|拦截|拦下|阻断|挡住)…未登记」的行必须同时含
        **否定语境**标记（不得 / 禁止 / 不表述 / 不应 / 不可表述）
        ⇒ 引用该禁令的句子合法；**断言**该事实的句子非法。

        ⚠️ 用**模式对**而非字面短语 ⇒ 同义表述（「运行时已经拦截未登记的域」）
        同样被拦（G5 要求覆盖「等价表述」）。
        """
        offenders = []
        for path in _repo_markdown_files(ROOT):
            for lineno, line in enumerate(
                    path.read_text(encoding="utf-8").splitlines(), start=1):
                if not _doc_claims_runtime_blocks_line(line):
                    continue
                offenders.append(f"{path.relative_to(ROOT).as_posix()}:{lineno}: {line.strip()}")
        self.assertEqual([], offenders)

    def test_doc_claim_scan_has_positive_control(self):
        """阳性对照：断言式表述必被扫出（否则负向断言是空转）。"""
        for claim in ("运行时已拦未登记的域",
                      "运行时已经拦截未登记的域",
                      "运行时拦下了未登记的域",
                      "运行时层已阻断未登记域"):
            self.assertTrue(_doc_claims_runtime_blocks({"x": [claim]}), claim)
        self.assertEqual([], _doc_claims_runtime_blocks({"x": ["不得表述为运行时已拦未登记的域"]}))


#: 否定语境标记（命中则该行是「引用禁令」而非「断言事实」⇒ 合法）
_DOC_NEGATION_MARKERS = ("不得", "禁止", "不表述", "不应", "不可表述", "不应表述")

#: 「运行时 + 拦截动作 + 未登记」的模式对（等价表述全覆盖）
_DOC_RUNTIME_BLOCK_RE = re.compile(
    r"运行时[^。；\n]{0,12}?(已拦|拦截|拦下|阻断|挡住)[^。；\n]{0,12}?未登记")


def _doc_claims_runtime_blocks_line(line: str) -> bool:
    """该行是否**断言**「运行时已拦未登记的域」。"""
    if not _DOC_RUNTIME_BLOCK_RE.search(line):
        return False
    return not any(word in line for word in _DOC_NEGATION_MARKERS)


def _doc_claims_runtime_blocks(lines_by_file: dict) -> list:
    """给定「文件 → 行列表」，返回断言「运行时已拦未登记的域」的违规行。"""
    offenders = []
    for name, lines in lines_by_file.items():
        for lineno, line in enumerate(lines, start=1):
            if _doc_claims_runtime_blocks_line(line):
                offenders.append(f"{name}:{lineno}: {line.strip()}")
    return offenders


def _repo_markdown_files(root: pathlib.Path) -> list:
    """仓内 markdown 文件（排除 worktree 副本与 git 目录）。"""
    out = []
    for path in root.rglob("*.md"):
        rel = path.relative_to(root).as_posix()
        if rel.startswith(".git/") or ".rddf/wt/" in rel or rel.startswith(".rddf/wt/"):
            continue
        out.append(path)
    return sorted(out)


if __name__ == "__main__":
    unittest.main()
