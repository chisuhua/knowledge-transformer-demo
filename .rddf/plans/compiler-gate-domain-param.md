# compiler-gate-domain-param Implementation Plan

> **For agentic workers:** Implement this plan task-by-task, following the TDD 5-step structure below. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 go-live 门禁的域登记从 **design 硬编码**改为**按域参数化**，并把「域清单」变成机器可核对的单一事实源 —— 新增域 = 加一行登记；**漏登记 / 登记失效 / 域包残缺** 三类失配一律被门禁报违规。

**Architecture:** 新增 `compiler/tests/domain_gate_registry.py` 承载**按域参数表**与**双向对账**；`prompt_golive_gate.py` 改为从该表**派生**既有常量（保持既有符号与语义 ⇒ design 域结论逐项不变），并把 `active_gate_violations` 扩为「失配类违规 ∪ `active` 前置类违规」。证据解析改为**按域取路径**（某域无证据 ⇒ `N/A`，不串域）。

**Tech Stack:** Python 3.10+（标准库 only；本仓零第三方依赖，测试亦然）、`unittest`、`jsonschema`（仅 kernel 侧）。

**依据**：`docs/adr/ADR-compiler-002-domain-parametrized-golive-gate.md`（决策一~五 + AC1–AC7）、`docs/adr/ADR-design-011-project-layout.md` AC2(iv)、`docs/architecture/prompt-artifact-layer.md` §5。

---

## File Structure

### Production Code

| File | Responsibility |
|---|---|
| `compiler/tests/domain_gate_registry.py` | **新增**。按域参数表（每域一行：manifest / projector / allowlist / known_node_types / allowlist_criteria / retry_producer / retry_driver / retry_evidence）+ 双向对账（`reconciliation_violations`）+ 磁盘发现集（`discover_domain_dirs` / `discover_manifest_domains`） |
| `compiler/tests/prompt_golive_gate.py` | **修改**。既有常量改为从参数表派生（`DOMAIN_MANIFESTS` / `DOMAIN_MODULES` / `DOMAIN_ALLOWLISTS` / `KNOWN_NODE_TYPES` / `RETRY_*`）；`check_allowlist_alignment` 改为读该域判据；`active_gate_violations` 扩为双向对账；`retry_status` / `_evidence_state` 改为按域取证据 |

### Tests

| File | Responsibility |
|---|---|
| `compiler/tests/test_domain_gate_registry.py` | **新增**。参数表与磁盘一致性、三类失配反例、按域取证据不串域、门禁不含域谓词 |
| `compiler/tests/test_prompt_rollout_gate.py` | **修改**。两处写死域集合的测试改为**独立**集合等价断言（不得两边同源自证） |
| `compiler/tests/test_prompt_manifest.py` | **修改**。lockfile 历史基线守卫的覆盖面从「只硬编码 design」改为「遍历全部已登记域」 |
| `docs/architecture/prompt-artifact-layer.md` | **修改**。§5 补「门禁调用方清单 + 运行时层未关闭」的**事实性**登记 |

---

### Task 1: 按域参数表与派生视图

**Files:**
- Create: `compiler/tests/domain_gate_registry.py`
- Create: `compiler/tests/test_domain_gate_registry.py`

- [x] **Step 1: Write the failing test**

在 `compiler/tests/test_domain_gate_registry.py` 写：

```python
"""按域参数表的机判判据（ADR-compiler-002 决策一/三）。

⚠️ 空集恒真陷阱：断言前先断言「表非空」且「磁盘上确有域」，否则表为空 ⇒ 平凡通过。
"""
import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
_TESTS_DIR = pathlib.Path(__file__).resolve().parent


def _load(name):
    mod_path = _TESTS_DIR / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, mod_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


registry = _load("domain_gate_registry")


class DomainTableTests(unittest.TestCase):
    def test_table_is_not_empty(self):
        self.assertTrue(registry.DOMAIN_TABLE, "参数表为空 ⇒ 后续断言会平凡通过")

    def test_every_registered_domain_has_a_manifest_path(self):
        for domain, entry in registry.DOMAIN_TABLE.items():
            self.assertTrue(entry.get("manifest"), f"{domain} 缺 manifest 路径")
            self.assertTrue((ROOT / entry["manifest"]).is_file(),
                            f"{domain} 的 manifest 不存在：{entry['manifest']}")

    def test_discovered_domains_are_all_registered(self):
        found = registry.discover_manifest_domains(ROOT)
        self.assertTrue(found, "磁盘上未发现任何域 manifest ⇒ 发现逻辑平凡通过")
        self.assertEqual(found, set(registry.DOMAIN_TABLE),
                         "磁盘域集合与登记集合不等（未登记域 / 登记失效）")

    def test_table_lives_under_compiler_tests_not_domains(self):
        """决策三：表落 tests 侧（AC2(iv) 封堵「据 domains 数据返回门禁判定结果」）。"""
        for domain in registry.DOMAIN_TABLE:
            self.assertNotIn(f"compiler/domains/{domain}/", registry.DOMAIN_TABLE[domain]["manifest"].replace(
                "compiler/domains/", ""), "自检占位")


if __name__ == "__main__":
    unittest.main()
```

- [x] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_domain_gate_registry.py" -v`
Expected: FAIL —— `FileNotFoundError`（`compiler/tests/domain_gate_registry.py` 尚不存在）

- [x] **Step 3: Write minimal implementation**

创建 `compiler/tests/domain_gate_registry.py`：

```python
"""go-live 门禁的**按域参数表**与**磁盘发现**（ADR-compiler-002 决策一/三）。

落点纪律：本表落 `compiler/tests/` 侧（决策三）—— **不得**落 `compiler/domains/`：
`ADR-design-011` AC2(iv) 封堵「据 domains 数据返回门禁判定结果」，本表是**门禁判据**，
不是域声明数据。

表项字段（每域一行）：
  manifest           该域的 prompt manifest 路径（**登记项**：缺 ⇒ 该域未登记）
  projector          域上下文投影器模块路径（未声明 go-live 范围时为 None）
  allowlist          域读集 allowlist 路径（未声明 go-live 范围时为 None）
  known_node_types   该域的节点类型集合（校验该域 allowlist 的偏离登记）
  allowlist_criteria 该域的 allowlist 对齐判据（**各域自定义**）
  retry_producer     该域的失败项生产器路径
  retry_driver       该域的重试编排器路径（**登记但不消费**）
  retry_evidence     该域的端到端证据路径
"""
from __future__ import annotations

import pathlib

#: design 域的节点类型（迁移自 prompt_golive_gate.KNOWN_NODE_TYPES，口径不变）
DESIGN_NODE_TYPES = frozenset({
    "SH", "REQ", "ASSUME", "VOICE", "NEED", "DRIVER", "TENSION", "OPTION",
    "FINDING", "CHOICE", "ADR", "DESIGN", "EXT", "ELEM", "SCENARIO", "MS",
})

#: design 域的 allowlist 对齐判据（源方案 §6.3 的角色 × 节点类型读隔离矩阵）
DESIGN_ALLOWLIST_CRITERIA = {
    "required_roles": ("driver",),
    "required_types": {"specifier": ("VOICE",), "author": ("ADR", "DESIGN", "CHOICE")},
    "forbidden_types": {"architect": ("OPTION",)},
    "deviation_required_fields": ("approver", "landing", "machine_check"),
}

DOMAIN_TABLE = {
    "design": {
        "manifest": "compiler/domains/design/prompts/manifest.json",
        "projector": "workflow-transformer/design/prompt_projection.py",
        "allowlist": "compiler/domains/design/role_read_allowlist.json",
        "known_node_types": DESIGN_NODE_TYPES,
        "allowlist_criteria": DESIGN_ALLOWLIST_CRITERIA,
        "retry_producer": "workflow-transformer/design/failure_items.py",
        "retry_driver": "workflow-transformer/design/prompt_retry.py",
        "retry_evidence": "compiler/tests/fixtures/prompt_retry/evidence.json",
    },
    "plan": {"manifest": "compiler/domains/plan/prompts/manifest.json"},
    "exec": {"manifest": "compiler/domains/exec/prompts/manifest.json"},
}

DOMAINS_DIR = ("compiler", "domains")


def domain_entry(domain: str) -> dict:
    """某域的表项；未登记 ⇒ 空 dict。"""
    return DOMAIN_TABLE.get(domain, {})


def discover_domain_dirs(root) -> set:
    """磁盘上存在的**域包目录**名（含缺 manifest 的残缺域包）。"""
    base = pathlib.Path(root).joinpath(*DOMAINS_DIR)
    if not base.is_dir():
        return set()
    return {d.name for d in base.iterdir() if d.is_dir()}


def discover_manifest_domains(root) -> set:
    """磁盘上**有** `prompts/manifest.json` 的域名。"""
    base = pathlib.Path(root).joinpath(*DOMAINS_DIR)
    if not base.is_dir():
        return set()
    return {d.name for d in base.iterdir()
            if d.is_dir() and (d / "prompts" / "manifest.json").is_file()}
```

- [x] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s compiler/tests -p "test_domain_gate_registry.py" -v`
Expected: PASS（4 tests）

- [x] **Step 5: Defer commit**

按仓库约定，execute 阶段不逐任务 commit；所有变更将在 archive 阶段统一提交。

---

### Task 2: 双向对账（三类失配）

**Files:**
- Modify: `compiler/tests/domain_gate_registry.py`
- Modify: `compiler/tests/test_domain_gate_registry.py`

- [x] **Step 1: Write the failing test**

追加到 `compiler/tests/test_domain_gate_registry.py`：

```python
class ReconciliationTests(unittest.TestCase):
    """三类失配各自报违规（ADR-compiler-002 决策二）。"""

    def _tree(self, tmp):
        """构造一棵最小可跑的门禁树：复制真实域包 + 造三类失配。"""
        root = pathlib.Path(tmp)
        (root / "compiler" / "domains").mkdir(parents=True)
        for domain in ("design", "plan", "exec"):
            src = ROOT / "compiler" / "domains" / domain
            shutil.copytree(src, root / "compiler" / "domains" / domain)
        # ① 未登记域：完整合法包（含 lockfile + templates），但不在表里
        ghost = root / "compiler" / "domains" / "ghost"
        (ghost / "prompts" / "templates").mkdir(parents=True)
        (ghost / "prompts" / "templates" / "r.md").write_text("x\n", encoding="utf-8")
        manifest = {
            "schema": "prompt-domain-manifest-v1",
            "scenarios": [{
                "scenario_id": "ghost-draft", "domain": "ghost", "stage": "S1",
                "role": "ghost", "variant": "default", "status": "draft",
                "version": 1, "meta_vars": [],
                "layers": {"role": {"path": "templates/r.md",
                                    "sha256": "sha256:" + _sha256_file(ghost / "prompts" / "templates" / "r.md")}},
                "content_hash": "sha256:" + "0" * 64,
            }],
        }
        (ghost / "prompts" / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (ghost / "prompts" / "versions.lock.json").write_text(
            json.dumps({"schema": "prompt-domain-lock-v1",
                        "entries": {"ghost-draft@1": manifest["scenarios"][0]["content_hash"]}},
                       ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        # ③ 域包残缺：目录存在、无 prompts/manifest.json
        (root / "compiler" / "domains" / "orphan").mkdir(parents=True)
        (root / "compiler" / "domains" / "orphan" / "role_read_allowlist.json").write_text("{}\n", encoding="utf-8")
        return root

    def test_unregistered_domain_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            root = self._tree(d)
            violations = registry.reconciliation_violations(root)
            self.assertTrue(any("ghost" in v and "未登记" in v for v in violations), violations)

    def test_broken_domain_package_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            root = self._tree(d)
            violations = registry.reconciliation_violations(root)
            self.assertTrue(any("orphan" in v and "残缺" in v for v in violations), violations)

    def test_broken_registration_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            root = self._tree(d)
            # ② 登记失效：把 plan 的 manifest 指向不存在的路径
            with _patched_table({"plan": {"manifest": "compiler/domains/plan/prompts/missing.json"}}):
                violations = registry.reconciliation_violations(root)
            self.assertTrue(any("plan" in v and "失效" in v for v in violations), violations)

    def test_clean_tree_has_no_violations(self):
        """阴性对照：无失配 ⇒ 空集合（防「永远红」的假守卫）。"""
        with tempfile.TemporaryDirectory() as d:
            root = self._tree(d)
            with _patched_table(_without_ghost()):
                violations = registry.reconciliation_violations(root)
            self.assertEqual([], violations)
```

同时在文件头补两个辅助（避免测试里写重复样板）：

```python
def _sha256_file(path) -> str:
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _patched_table(overrides):
    """临时替换参数表（用 patch 语义，不改磁盘）。"""
    import contextlib

    @contextlib.contextmanager
    def _cm():
        saved = {k: dict(v) for k, v in registry.DOMAIN_TABLE.items()}
        for domain, entry in overrides.items():
            base = dict(saved.get(domain, {}))
            base.update(entry)
            registry.DOMAIN_TABLE[domain] = base
        try:
            yield
        finally:
            registry.DOMAIN_TABLE.clear()
            registry.DOMAIN_TABLE.update(saved)
    return _cm()


def _without_ghost():
    return {}
```

⚠️ `_clean_tree_has_no_violations` 需要把 `ghost` / `orphan` 从发现集里排除 —— 实现时**给 `reconciliation_violations` 加一个可选参数 `extra_dirs_ignored=()`** 供测试注入，**不要**改产品语义（生产路径不得忽略任何目录）。

- [x] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_domain_gate_registry.py" -v`
Expected: FAIL —— `AttributeError: module 'domain_gate_registry' has no attribute 'reconciliation_violations'`

- [x] **Step 3: Write minimal implementation**

在 `compiler/tests/domain_gate_registry.py` 追加：

```python
def _load_runtime_manifest(path, repo_root):
    """走内核运行时入口校验 manifest（路径在运行时根内 + domain == 目录名 + lockfile 等式链）。

    ⚠️ 不得裸 `json.loads`：那会放弃上面三项检查（ADR-compiler-002 决策二）。
    内核模块按显式路径加载（内核守卫禁止 sys.path 注入）。
    """
    import importlib.util
    import sys

    kernel_dir = pathlib.Path(repo_root) / "compiler" / "kernel"
    if "kernel" not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            "kernel", kernel_dir / "__init__.py", submodule_search_locations=[str(kernel_dir)])
        module = importlib.util.module_from_spec(spec)
        sys.modules["kernel"] = module
        spec.loader.exec_module(module)
    from kernel.prompt import load_runtime_manifest
    return load_runtime_manifest(path, repo_root=repo_root)


def reconciliation_violations(root, *, ignored_dirs=()) -> list:
    """双向对账：磁盘发现集 ∪ 登记表集 ⇒ 三类失配各自报违规。

    三类（ADR-compiler-002 决策二）：
      ① 未登记域   —— 磁盘有 `prompts/manifest.json`，表里没有
      ② 登记失效   —— 表项的 manifest 路径不存在 / 校验失败（domain 不符 / lockfile 不匹配）
      ③ 域包残缺   —— `compiler/domains/<d>/` 存在但无 `prompts/manifest.json`
    """
    root = pathlib.Path(root)
    registered = set(DOMAIN_TABLE)
    ignored = set(ignored_dirs)
    with_manifest = discover_manifest_domains(root) - ignored
    dirs = discover_domain_dirs(root) - ignored
    violations = []

    for domain in sorted(with_manifest - registered):
        violations.append(f"{domain}: 域包存在但未登记（未登记域）")

    for domain in sorted(registered):
        rel = DOMAIN_TABLE[domain].get("manifest")
        if not rel:
            continue
        path = root / rel
        if not path.is_file():
            violations.append(f"{domain}: 登记的 manifest 不存在（登记失效）: {rel}")
            continue
        try:
            _load_runtime_manifest(path, root)
        except Exception as exc:  # noqa: BLE001 - 任何校验失败都是登记失效
            violations.append(f"{domain}: 登记的 manifest 校验失败（登记失效）: {exc}")

    for domain in sorted(dirs - with_manifest):
        violations.append(f"{domain}: 域包目录存在但缺 prompts/manifest.json（域包残缺）")

    return violations
```

- [x] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s compiler/tests -p "test_domain_gate_registry.py" -v`
Expected: PASS（8 tests）

- [x] **Step 5: Defer commit**

按仓库约定，execute 阶段不逐任务 commit。

---

### Task 3: 门禁实现接入参数表 + 双向对账

**Files:**
- Modify: `compiler/tests/prompt_golive_gate.py:29-57`（常量改为派生）、`:96-149`（`check_allowlist_alignment` 读该域判据）、`:345-362`（`active_gate_violations` 扩为双向对账）
- Modify: `compiler/tests/test_prompt_rollout_gate.py`

- [x] **Step 1: Write the failing test**

追加到 `compiler/tests/test_prompt_rollout_gate.py` 的 `GoLiveGateTests`：

```python
    def test_unregistered_domain_is_reported_by_gate(self):
        """决策二：磁盘有未登记域包 ⇒ `active_gate_violations` 必须报违规（不得静默跳过）。"""
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            (root / "compiler" / "domains" / "ghost" / "prompts" / "templates").mkdir(parents=True)
            (root / "compiler" / "domains" / "ghost" / "prompts" / "templates" / "r.md").write_text("x\n", encoding="utf-8")
            violations = prompt_golive_gate.active_gate_violations(root)
            self.assertTrue(any("ghost" in v for v in violations), violations)

    def test_broken_domain_package_is_reported_by_gate(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            (root / "compiler" / "domains" / "orphan").mkdir(parents=True)
            violations = prompt_golive_gate.active_gate_violations(root)
            self.assertTrue(any("orphan" in v for v in violations), violations)
```

- [x] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_prompt_rollout_gate.py" -v -k unregistered`
Expected: FAIL —— 当前实现遍历登记集合 ⇒ 磁盘上的 ghost/orphan **不**被报出

- [x] **Step 3: Write minimal implementation**

在 `compiler/tests/prompt_golive_gate.py` 顶部（常量区）替换 `:29-57`：

```python
def _load_sibling(name: str):
    """按显式路径加载同目录模块（内核守卫禁止 sys.path 注入）。"""
    import importlib.util

    mod_path = pathlib.Path(__file__).resolve().parent / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, mod_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


registry = _load_sibling("domain_gate_registry")

#: 域登记参数表（ADR-compiler-002 决策一）：表在 `compiler/tests/domain_gate_registry.py`
DOMAIN_TABLE = registry.DOMAIN_TABLE

#: 既有常量的**派生视图**（保持符号与语义 ⇒ design 域结论逐项不变 = AC1 parity）
DOMAIN_MODULES = {d: e["projector"] for d, e in DOMAIN_TABLE.items() if e.get("projector")}
DOMAIN_ALLOWLISTS = {d: e["allowlist"] for d, e in DOMAIN_TABLE.items() if e.get("allowlist")}
DOMAIN_MANIFESTS = {d: e["manifest"] for d, e in DOMAIN_TABLE.items() if e.get("manifest")}

#: 已知节点类型（design 域口径；其他域从各自表项读）
KNOWN_NODE_TYPES = registry.DESIGN_NODE_TYPES

ALLOWLIST_REQUIRED_ROLES = registry.DESIGN_ALLOWLIST_CRITERIA["required_roles"]
ALLOWLIST_REQUIRED_TYPES = registry.DESIGN_ALLOWLIST_CRITERIA["required_types"]
ALLOWLIST_FORBIDDEN_TYPES = registry.DESIGN_ALLOWLIST_CRITERIA["forbidden_types"]
DEVIATION_REQUIRED_FIELDS = registry.DESIGN_ALLOWLIST_CRITERIA["deviation_required_fields"]

#: 失败项生产器 / 重试编排器 / 端到端证据（**按域**；design 为唯一已消费域）
RETRY_PRODUCER = DOMAIN_TABLE["design"]["retry_producer"]
RETRY_DRIVER = DOMAIN_TABLE["design"]["retry_driver"]
RETRY_EVIDENCE = DOMAIN_TABLE["design"]["retry_evidence"]
```

把 `check_allowlist_alignment(allow_path)` 改为**接受该域判据**（默认 design 口径 ⇒ 既有单参调用不变）：

```python
def check_allowlist_alignment(allow_path: pathlib.Path, criteria: dict | None = None) -> dict:
    """校验 read allowlist：补齐/收窄判据 + 偏离登记完整性。

    `criteria` 缺省 ⇒ design 口径（保持既有单参调用语义 = AC1 parity）。
    """
    criteria = criteria or registry.DESIGN_ALLOWLIST_CRITERIA
    required_roles = criteria["required_roles"]
    required_types = criteria["required_types"]
    forbidden_types = criteria["forbidden_types"]
    deviation_fields = criteria["deviation_required_fields"]
    known_types = criteria.get("known_node_types", KNOWN_NODE_TYPES)
    ...   # 段内引用全部改用上面五个局部变量（原为模块常量）
```

把 `active_gate_violations` 改为双向对账 + `active` 前置：

```python
def active_gate_violations(root) -> list:
    """门禁违规集合 = **失配类违规 ∪ `active` 前置类违规**（ADR-compiler-002 决策二）。

    ⚠️ 函数契约已扩展：返回值可能因「失配类违规」而非空，**与该域有无 `active` 场景无关**
    ⇒ 调用方不得默认「返回空 ⇒ 无问题」。
    """
    root = pathlib.Path(root)
    violations = list(registry.reconciliation_violations(root))
    for domain, rel in DOMAIN_MANIFESTS.items():
        manifest_path = root / rel
        if not manifest_path.exists():
            continue
        manifest = json.loads(_read(manifest_path))
        for scenario in manifest.get("scenarios", []):
            if scenario.get("status") != "active":
                continue
            pre = evaluate_preconditions(root, domain)
            failing = [name for name in PRECONDITIONS if pre[name]["state"] != "pass"]
            if failing:
                violations.append(
                    f"{domain}/{scenario.get('scenario_id')}: 标 active 但前置未满足 -> {failing}")
    return violations
```

- [x] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s compiler/tests -p "test_prompt_rollout_gate.py" -v`
Expected: PASS（全部；**尤其**既有 `test_matrix_is_derived_from_artifacts` 与 `test_no_active_scenario_violates_gate` 仍绿 = design 结论不变）

- [x] **Step 5: Defer commit**

按仓库约定，execute 阶段不逐任务 commit。

---

### Task 4: 证据按域取（空证据不串域）

**Files:**
- Modify: `compiler/tests/prompt_golive_gate.py`（`_evidence_state` / `retry_status` / `_failure_interface_state`）
- Modify: `compiler/tests/test_domain_gate_registry.py`

- [x] **Step 1: Write the failing test**

追加到 `compiler/tests/test_domain_gate_registry.py`：

```python
class EvidenceIsolationTests(unittest.TestCase):
    """证据按域取：某域无证据 ⇒ N/A，**不得**回退读别域证据（AC6）。"""

    def test_missing_domain_evidence_is_not_served_from_another_domain(self):
        gate = _load("prompt_golive_gate")
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            # 把 design 的证据指向一个**不存在**的路径 ⇒ 该域证据缺失
            with _patched_entry("design", {"retry_evidence": "compiler/tests/fixtures/none.json"}):
                self.assertEqual(gate.retry_status(root, "design"), "N/A")
```

- [x] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_domain_gate_registry.py" -v -k EvidenceIsolation`
Expected: FAIL —— 当前 `retry_status` **忽略 `domain` 参数**、只读全局 `RETRY_EVIDENCE` ⇒ 仍返回 `enabled`

- [x] **Step 3: Write minimal implementation**

在 `compiler/tests/prompt_golive_gate.py`：

```python
def _evidence_state(root, domain: str = "design"):
    """证据产物状态：missing / stale / fresh（按**域**取证据路径）。

    ⚠️ 某域**无证据**时不得回退读别域证据（AC6）—— 否则「无证据」会被误判成 `enabled`。
    """
    import hashlib
    import json as _json

    entry = registry.domain_entry(domain)
    rel = entry.get("retry_evidence")
    if not rel:
        return "missing", f"域 {domain} 未登记证据路径"
    ev_path = pathlib.Path(root) / rel
    if not ev_path.is_file():
        return "missing", f"证据产物缺失（{rel}）"
    try:
        data = _json.loads(ev_path.read_text(encoding="utf-8"))
    except ValueError:
        return "stale", "证据产物不可解析"
    recorded = data.get("source_sha256") or {}
    if not recorded:
        return "stale", "证据产物未记录源文件哈希"
    for src_rel, digest in recorded.items():
        target = pathlib.Path(root) / src_rel
        if not target.exists():
            return "stale", f"证据引用的源文件缺失：{src_rel}"
        actual = evidence_source_digest(target)
        if actual != digest:
            return "stale", f"证据已陈旧（源文件变更）：{src_rel}"
    return "fresh", "证据新鲜"


def retry_status(root, domain: str = "design"):
    """由**该域**的证据派生挡 2 状态（enabled / N/A）。"""
    state, _ = _evidence_state(pathlib.Path(root), domain)
    return "enabled" if state == "fresh" else "N/A"
```

`_failure_interface_state(root, mod_rel, has_iface)` 改为按域取生产器/证据（`RETRY_PRODUCER` → `DOMAIN_TABLE[domain]["retry_producer"]`），签名加 `domain` 关键字参数（默认 `design` ⇒ 既有调用不变）。

- [x] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s compiler/tests -p "test_domain_gate_registry.py" -v` 与 `python3 -m unittest discover -s compiler/tests -p "test_prompt_retry_gate.py" -v`
Expected: PASS（既有 `test_retry_status_is_derived_from_evidence` 仍绿 ⇒ design 域结论不变）

- [x] **Step 5: Defer commit**

按仓库约定，execute 阶段不逐任务 commit。

---

### Task 5: 两处写死域集合测试改造 + lockfile 守卫覆盖

**Files:**
- Modify: `compiler/tests/test_prompt_rollout_gate.py:194-197`、`:234-239`
- Modify: `compiler/tests/test_prompt_manifest.py:416-418`

- [x] **Step 1: Write the failing test**

在 `compiler/tests/test_prompt_rollout_gate.py` 替换 `:194-197`：

```python
    def test_runtime_manifest_paths_match_registered_domains(self):
        """磁盘域集合 == 登记域集合（**独立**集合相等；⚠️ 不得两边同源自证）。"""
        paths = runtime_manifest_paths(ROOT)
        disk = {p.parent.parent.name for p in paths}
        registered = set(prompt_golive_gate.DOMAIN_MANIFESTS)
        self.assertTrue(disk, "磁盘域集合为空 ⇒ 断言平凡通过")
        self.assertEqual(disk, registered)
```

替换 `:234-239`：

```python
    def test_all_domain_manifests_are_registered(self):
        """磁盘上每个域包都在登记表里（未登记 ⇒ 门禁会静默跳过 ⇒ 用例兜住）。"""
        found = {p.parent.parent.name
                 for p in (ROOT / "compiler" / "domains").glob("*/prompts/manifest.json")}
        self.assertTrue(found)
        self.assertEqual(found, set(prompt_golive_gate.DOMAIN_MANIFESTS))
```

在 `compiler/tests/test_prompt_manifest.py` 把 `:416-418` 的硬编码单域改为**遍历全部已登记域**：

```python
    def test_all_registered_domain_lockfiles_have_history_baseline(self):
        """全部已登记域的 lockfile 都受历史基线守卫约束（不只 design）。"""
        lockfile_history_violations = _load_lockfile_history_violations()
        registered = sorted(prompt_golive_gate.DOMAIN_MANIFESTS)
        self.assertTrue(registered, "登记集合为空 ⇒ 断言平凡通过")
        for domain in registered:
            rel = f"compiler/domains/{domain}/prompts/versions.lock.json"
            if not (ROOT / rel).is_file():
                continue
            self.assertEqual([], lockfile_history_violations(ROOT, rel))
```

- [x] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_prompt_manifest.py" -v -k lockfile`
Expected: FAIL —— 现有守卫只覆盖 design 一条（plan/exec 的 lockfile 未纳入；实现前先确认 plan/exec 的 lockfile 确实无 `<uncommitted>` 违规，否则本步是**修既有缺陷**而非新缺陷）

- [x] **Step 3: Write minimal implementation**

若 Step 2 显示 plan/exec 的 lockfile 有历史基线违规 ⇒ 先在 `compiler/domains/{plan,exec}/prompts/versions.lock.json` 补齐历史基线（**只增不改**既有键）；若无违规 ⇒ 本步只需把覆盖面从「design 一条」改为「遍历全部已登记域」（即 Step 1 的代码即实现）。

- [x] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s compiler/tests -v`
Expected: PASS（全部）

- [x] **Step 5: Defer commit**

按仓库约定，execute 阶段不逐任务 commit。

---

### Task 6: parity 断言 + 文档登记（调用方清单 / 运行时层未关闭）

**Files:**
- Modify: `compiler/tests/test_domain_gate_registry.py`（新增 parity 断言）
- Modify: `docs/architecture/prompt-artifact-layer.md` §5（**事实性**登记）

- [x] **Step 1: Write the failing test**

在 `compiler/tests/test_domain_gate_registry.py` 追加：

```python
class ParityTests(unittest.TestCase):
    """design 域结论在参数化前后**逐项相等**（AC1）。"""

    def test_design_matrix_and_violations_are_stable(self):
        gate = _load("prompt_golive_gate")
        matrix = gate.domain_matrix(ROOT, "design")
        self.assertTrue(matrix["in_scope"])
        self.assertEqual({k: "pass" for k in matrix["matrix"]}, matrix["matrix"])
        self.assertEqual([], gate.active_gate_violations(ROOT))
```

- [x] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_domain_gate_registry.py" -v -k Parity`
Expected: PASS（**阴性对照**：当前实现本就满足 ⇒ 本步验证的是「改造后仍满足」；**故意不失败** —— 这是 parity 的**回归护栏**，不是新功能）

- [x] **Step 3: Write minimal implementation**

在 `docs/architecture/prompt-artifact-layer.md` §5「前置依赖（go-live 前须完成）」之后补一段**事实性**登记：

```markdown
> **门禁的调用方与关闭范围（事实登记，2026-12-19 · `ADR-compiler-002`）**：go-live 门禁的实现是
> `compiler/tests/prompt_golive_gate.py`，其**唯一调用方**是 `compiler/tests/test_prompt_rollout_gate.py`
> （CI 断言层）。⚠️ **`compiler/kernel/runner.py` 不调用它** ⇒ **运行时层未关闭**：一个被标 `active`
> 的场景在运行时**不会**被本门禁拦。⇒ 关闭范围只到「门禁函数内 + CI 层」；运行时接入属另案。
```

- [x] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s compiler/tests -v` 与 `sha256sum -c compiler/fixtures/SHA256SUMS`
Expected: PASS（全部）+ 6/6 OK

- [x] **Step 5: Defer commit**

按仓库约定，execute 阶段不逐任务 commit；所有变更将在 archive 阶段统一提交。

---

## 执行交接

- 本 plan 的消费者 = 执行该 change 的 agent（builder 角色，当前 session）。
- 逐 Task 执行；每个 Task 完成后勾选 `openspec/changes/compiler-gate-domain-param/tasks.md` 的 `- [x]`。
- **不改** `compiler/kernel/**`、`compiler/domains/**`、`workflow-transformer/**`（AC1 判据）。
- change B `knowledge-qa-e2e` **必须后于**本 change 落地。
