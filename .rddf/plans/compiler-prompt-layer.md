# compiler-prompt-layer Implementation Plan

> **For agentic workers:** Implement this plan task-by-task, following the TDD 5-step structure below. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 落地 `ADR-compiler-001` 的 Prompt 制品层内核机制（manifest/schema 校验、版本锁、确定性渲染器、K3 构造、runner/ledger 接线、语义词表守卫、夹具迁移），domain 侧 go-live 前置留归 `compiler-prompt-domain-rollout`。

**Architecture:** `compiler/kernel/prompt/` 是域无关的纯函数层：`canonical.py` / `errors.py` 提供字节与错误契约；`manifest.py` 负责 schema、路径守卫、内容哈希与 lockfile 校验、生命周期解析；`renderer.py` 负责模板语法、五层固定组装（K1→D1→D2→K2→K3）与哈希。`runner.py` 在 `RunOptions.prompt` 非空时经上述入口渲染单一 fragment 并接线台账；legacy `fragments` 路径保持不变。域声明式包在 `compiler/domains/design/prompts/`（本 change 仅 `draft` scenario）。字节级口径以 `openspec/changes/compiler-prompt-layer/design.md` 为唯一实施规格。

**Tech Stack:** Python 3 stdlib（`json`/`hashlib`/`pathlib`/`subprocess`/`dataclasses`/`unittest`）；git CLI（仅测试侧读 lockfile 提交历史）；既有 `compiler/kernel/` 包结构（`kernel.prompt`）。

---

## File Structure

### Production Code

| File | Responsibility |
|---|---|
| `compiler/kernel/prompt/__init__.py` | 对外 API 导出（`PromptError` / `PromptCall` / 加载与解析 / `render_prompt` / 哈希工具） |
| `compiler/kernel/prompt/errors.py` | `PromptError(KernelError)` + 错误码口径 |
| `compiler/kernel/prompt/canonical.py` | `canonical_json_bytes` / `sha256_bytes` / `sha256_text` |
| `compiler/kernel/prompt/manifest.py` | manifest schema/路径守卫/`content_hash` 复算/lockfile 校验/生命周期解析/运行时根检查 |
| `compiler/kernel/prompt/renderer.py` | 模板语法、五层组装、K2 定界、K3 构造、`prompt_hash`/`context_hash`/`renderer_hash` |
| `compiler/kernel/prompt/assets/k1_protocol.txt` | K1 固定协议块（域无关） |
| `compiler/kernel/prompt/manifest.json` | 内核块 manifest（`protocol_version/protocol_hash`、`renderer_version/renderer_hash`） |
| `compiler/kernel/prompt/versions.lock.json` | 内核版本锁（append-only） |
| `compiler/domains/design/prompts/manifest.json` | design 域 scenario 清单（`status: draft`） |
| `compiler/domains/design/prompts/templates/specifier.role.md` | D1 角色契约样例（design） |
| `compiler/domains/design/prompts/templates/s1_spec_draft.task.md` | D2 场景任务样例（design） |
| `compiler/domains/design/prompts/versions.lock.json` | design 域版本锁 |
| `compiler/kernel/ledger.py` | `EVENT_CONTEXT_RENDERED = "context_rendered"` 入 `EVENT_NAMES`（只加此一项） |
| `compiler/kernel/runner.py` | `RunOptions.prompt` + prompt 模式接线（fail-closed / 快照 / `prompt_ref` / `prompt_source`） |

### Tests

| File | Responsibility |
|---|---|
| `compiler/tests/test_prompt_manifest.py` | manifest schema / 路径守卫 / active 唯一 / 等式链 / lockfile 历史基线 / 生命周期解析 / 运行时根拒绝 fixture |
| `compiler/tests/test_prompt_render.py` | 确定性（跨进程）/ 五层顺序 / 模板语法 / K2 定界与碰撞 / K3 排序截断 / 字节与哈希 |
| `compiler/tests/test_prompt_runner.py` | runner prompt 模式 / legacy 兼容 / fail-closed / 快照与 `request_body` / `context_rendered` / `prompt_ref` |
| `compiler/tests/test_single_impl.py`（改） | `DATA_DRIVEN_WHITELIST` 前缀例外、扩展白名单、`kernel/prompt/**` 语义词表守卫 + 阴性/阳性对照 |
| `compiler/tests/fixtures/prompts/manifest.json` + `templates/*.md` | `live_e2e_test.py` 夹具 prompt（fixture manifest） |
| `compiler/tests/live_e2e_test.py`（改） | 三段内联 f-string → fixture 模板渲染（K2 数据 / K3 失败反馈） |

---

### Task 1: 内核 prompt API 骨架（errors + canonical）

**Files:**
- Create: `compiler/kernel/prompt/__init__.py`
- Create: `compiler/kernel/prompt/errors.py`
- Create: `compiler/kernel/prompt/canonical.py`
- Test: `compiler/tests/test_prompt_render.py`

- [ ] **Step 1: Write the failing test**

```python
# compiler/tests/test_prompt_render.py（头部：与 test_kernel_runner.py 同款的 kernel 包注册）
import hashlib
import importlib.util
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
_KERNEL_DIR = ROOT / "compiler" / "kernel"
if "kernel" not in sys.modules:
    _spec = importlib.util.spec_from_file_location(
        "kernel", _KERNEL_DIR / "__init__.py", submodule_search_locations=[str(_KERNEL_DIR)])
    _module = importlib.util.module_from_spec(_spec)
    sys.modules["kernel"] = _module
    _spec.loader.exec_module(_module)

from kernel.prompt import canonical_json_bytes, sha256_text  # noqa: E402


class CanonicalTest(unittest.TestCase):
    def test_canonical_bytes_sorted_compact_utf8(self):
        self.assertEqual(b'{"a":1,"b":"x"}', canonical_json_bytes({"b": "x", "a": 1}))
        self.assertEqual("中文".encode("utf-8"), canonical_json_bytes("中文"))

    def test_sha256_text_full_hex_with_prefix(self):
        expected = "sha256:" + hashlib.sha256(b"abc").hexdigest()
        self.assertEqual(expected, sha256_text("abc"))
        self.assertEqual(64 + len("sha256:"), len(sha256_text("abc")))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_prompt_render.py" -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'kernel.prompt'`.

- [ ] **Step 3: Write minimal implementation**

`compiler/kernel/prompt/canonical.py`：
```python
"""canonical JSON 与哈希串（域无关纯函数）。"""
import hashlib
import json


def canonical_json_bytes(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))
```

`compiler/kernel/prompt/errors.py`：
```python
"""Prompt 制品层结构化错误（code 承载事实，见 kernel/errors.py 口径）。"""
from kernel.errors import KernelError


class PromptError(KernelError):
    code = "PROMPT_ERROR"

    def __init__(self, detail: str = "", *, code: str | None = None):
        super().__init__(detail)
        if code is not None:
            self.code = code
```

`compiler/kernel/prompt/__init__.py`：先只导出 `PromptError` / `canonical_json_bytes` / `sha256_bytes` / `sha256_text`。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s compiler/tests -p "test_prompt_render.py" -v`
Expected: PASS。

- [ ] **Step 5: Defer commit**

按仓库约定，execute 阶段不逐任务 commit；所有变更将在 archive 阶段统一提交。

---

### Task 2: 域 manifest schema / 路径守卫 / `content_hash` 复算

**Files:**
- Create: `compiler/kernel/prompt/manifest.py`
- Test: `compiler/tests/test_prompt_manifest.py`

- [ ] **Step 1: Write the failing test**

```python
# compiler/tests/test_prompt_manifest.py（同款 kernel 包注册；下同）
import json
import pathlib
import tempfile
import unittest

from kernel.prompt import PromptError, compute_content_hash, load_manifest, validate_manifest

META = ["stage", "role", "instance", "variant", "run_id", "attempt"]


def _write_manifest(root: pathlib.Path, entry_overrides=None):
    prompts = root / "prompts"
    (prompts / "templates").mkdir(parents=True, exist_ok=True)
    (prompts / "templates" / "r.md").write_text("role {{role}}", encoding="utf-8")
    (prompts / "templates" / "t.md").write_text("task", encoding="utf-8")
    from kernel.prompt import sha256_bytes
    role_sha = sha256_bytes((prompts / "templates" / "r.md").read_bytes())
    task_sha = sha256_bytes((prompts / "templates" / "t.md").read_bytes())
    entry = {
        "scenario_id": "s1", "domain": "design", "stage": "S1", "role": "specifier",
        "variant": "default", "status": "draft", "version": 1, "meta_vars": META,
        "layers": {
            "role": {"path": "templates/r.md", "sha256": role_sha},
            "task": {"path": "templates/t.md", "sha256": task_sha},
        },
    }
    entry["content_hash"] = compute_content_hash(entry, prompts)
    if entry_overrides:
        entry.update(entry_overrides)
    manifest = {"schema": "prompt-domain-manifest-v1", "scenarios": [entry]}
    path = prompts / "manifest.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    return prompts, path, entry


class ManifestSchemaTest(unittest.TestCase):
    def _accept(self, **overrides):
        with tempfile.TemporaryDirectory() as d:
            prompts, path, _ = _write_manifest(pathlib.Path(d))
            validate_manifest(json.loads(path.read_text(encoding="utf-8")), prompts)
            return load_manifest(path)

    def _reject(self, mutate=None, overrides=None):
        with tempfile.TemporaryDirectory() as d:
            prompts, path, _ = _write_manifest(pathlib.Path(d), overrides)
            if mutate:
                data = json.loads(path.read_text(encoding="utf-8"))
                mutate(data)
                path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            with self.assertRaises(PromptError):
                load_manifest(path)

    def test_valid_manifest_ok(self):
        entry = self._accept()
        self.assertEqual("default", entry["variant"])

    def test_unknown_scenario_key_rejected(self):
        self._reject(overrides={"extra": 1})

    def test_bad_status_rejected(self):
        self._reject(overrides={"status": "shipped"})

    def test_bad_meta_var_rejected(self):
        self._reject(overrides={"meta_vars": ["stage", "graph"]})

    def test_layer_path_escape_rejected(self):
        self._reject(overrides={"layers": {"role": {"path": "../x.md",
                                                     "sha256": "sha256:" + "0" * 64},
                                          "task": {"path": "templates/t.md",
                                                   "sha256": "sha256:" + "0" * 64}}})

    def test_bad_extension_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            prompts, path, entry = _write_manifest(pathlib.Path(d))
            (prompts / "templates" / "r.py").write_text("x", encoding="utf-8")
            data = json.loads(path.read_text(encoding="utf-8"))
            data["scenarios"][0]["layers"]["role"]["path"] = "templates/r.py"
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(PromptError):
                load_manifest(path)

    def test_two_active_same_binding_key_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            prompts, path, entry = _write_manifest(pathlib.Path(d), {"status": "active"})
            data = json.loads(path.read_text(encoding="utf-8"))
            second = dict(data["scenarios"][0])
            second["scenario_id"] = "s2"
            second["version"] = 2
            second["content_hash"] = compute_content_hash(second, prompts)
            data["scenarios"].append(second)
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(PromptError):
                load_manifest(path)

    def test_content_hash_mismatch_rejected(self):
        self._reject(overrides={"content_hash": "sha256:" + "0" * 64})

    def test_unknown_layers_key_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            prompts, path, entry = _write_manifest(pathlib.Path(d))
            data = json.loads(path.read_text(encoding="utf-8"))
            data["scenarios"][0]["layers"]["extra"] = data["scenarios"][0]["layers"]["task"]
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(PromptError):
                load_manifest(path)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_prompt_manifest.py" -v`
Expected: FAIL — `ImportError`（`compute_content_hash` / `load_manifest` / `validate_manifest` 不存在）。

- [ ] **Step 3: Write minimal implementation**

`compiler/kernel/prompt/manifest.py`（要点，逐条对齐 design.md §2.2）：
```python
"""域 prompt manifest：schema 校验、路径守卫、content_hash 复算。"""
import json
import pathlib

from kernel.prompt.canonical import canonical_json_bytes, sha256_bytes, sha256_text
from kernel.prompt.errors import PromptError

META_CLOSED_SET = ("stage", "role", "instance", "variant", "run_id", "attempt")
STATUSES = ("draft", "active", "deprecated", "retired")
BINDING_FIELDS = ("domain", "stage", "role", "variant")
REQUIRED = ("scenario_id", "domain", "stage", "role", "status", "version",
            "meta_vars", "layers", "content_hash")
ALLOWED_SCENARIO_KEYS = set(REQUIRED) | {"variant"}
ALLOWED_LAYER_KEYS = ("role", "task")
ALLOWED_SUFFIXES = (".md", ".txt")


def _fail(msg: str) -> None:
    raise PromptError(msg, code="PROMPT_MANIFEST_INVALID")


def _block_text(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8").rstrip("\n")


def _resolve_layer(prompts_root: pathlib.Path, rel: str) -> pathlib.Path:
    if not isinstance(rel, str) or not rel or rel.startswith("/"):
        _fail("layer path must be relative")
    pure = pathlib.PurePosixPath(rel)
    if any(part == ".." for part in pure.parts):
        _fail("layer path must not contain ..")
    root = prompts_root.resolve()
    target = (root / pure)
    if not target.exists() or not target.is_file():
        _fail("layer file missing")
    if target.resolve().parent != root and root not in target.resolve().parents:
        _fail("layer path escapes prompts root")
    if target.resolve().suffix not in ALLOWED_SUFFIXES:
        _fail("layer extension not allowed")
    return target


def compute_content_hash(entry: dict, prompts_root: pathlib.Path) -> str:
    layers = {}
    for key in ALLOWED_LAYER_KEYS:
        item = entry["layers"][key]
        path = _resolve_layer(prompts_root, item["path"])
        layers[item["path"]] = sha256_bytes(path.read_bytes())
    material = {
        "scenario_id": entry["scenario_id"],
        "domain": entry["domain"],
        "stage": entry["stage"],
        "role": entry["role"],
        "variant": entry.get("variant", "default"),
        "version": entry["version"],
        "meta_vars": list(entry["meta_vars"]),
        "layers": layers,
    }
    return sha256_text(canonical_json_bytes(material).decode("utf-8"))


def validate_manifest(manifest: dict, prompts_root: pathlib.Path) -> list:
    if not isinstance(manifest, dict) or set(manifest) != {"schema", "scenarios"}:
        _fail("manifest top-level keys invalid")
    if manifest["schema"] != "prompt-domain-manifest-v1":
        _fail("manifest schema id invalid")
    scenarios = manifest["scenarios"]
    if not isinstance(scenarios, list) or not scenarios:
        _fail("scenarios must be a non-empty list")
    seen_pair = set()
    seen_active = set()
    out = []
    for raw in scenarios:
        entry = dict(raw)
        unknown = set(entry) - ALLOWED_SCENARIO_KEYS
        missing = set(REQUIRED) - set(entry)
        if unknown or missing:
            _fail("scenario keys invalid")
        entry.setdefault("variant", "default")
        if not isinstance(entry["version"], int) or isinstance(entry["version"], bool) or entry["version"] < 1:
            _fail("version must be int >= 1")
        if entry["status"] not in STATUSES:
            _fail("status invalid")
        if not isinstance(entry["meta_vars"], list) or len(set(entry["meta_vars"])) != len(entry["meta_vars"]):
            _fail("meta_vars must be unique list")
        for name in entry["meta_vars"]:
            if name not in META_CLOSED_SET:
                _fail("meta_vars contains closed-set violation")
        if set(entry["layers"]) != set(ALLOWED_LAYER_KEYS):
            _fail("layers keys invalid")
        for key in ALLOWED_LAYER_KEYS:
            item = entry["layers"][key]
            if not isinstance(item, dict) or set(item) != {"path", "sha256"}:
                _fail("layer item shape invalid")
            path = _resolve_layer(prompts_root, item["path"])
            if item["sha256"] != sha256_bytes(path.read_bytes()):
                _fail("layer sha256 mismatch")
        pair = (entry["scenario_id"], entry["version"])
        if pair in seen_pair:
            _fail("duplicate (scenario_id, version)")
        seen_pair.add(pair)
        if entry["status"] == "active":
            binding = tuple(entry[f] for f in BINDING_FIELDS)
            if binding in seen_active:
                _fail("duplicate active binding key")
            seen_active.add(binding)
        if entry["content_hash"] != compute_content_hash(entry, prompts_root):
            _fail("content_hash mismatch")
        out.append(entry)
    return out


def load_manifest(path: pathlib.Path) -> dict:
    try:
        manifest = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raise PromptError("manifest unreadable", code="PROMPT_MANIFEST_INVALID")
    scenarios = validate_manifest(manifest, pathlib.Path(path).parent)
    return {"schema": manifest["schema"], "scenarios": scenarios}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s compiler/tests -p "test_prompt_manifest.py" -v`
Expected: PASS（9 用例）。

- [ ] **Step 5: Defer commit**

同 Task 1。

---

### Task 3: 版本锁等式链 + 提交历史基线

**Files:**
- Modify: `compiler/kernel/prompt/manifest.py`
- Test: `compiler/tests/test_prompt_manifest.py`

- [ ] **Step 1: Write the failing test**

```python
class LockfileTest(unittest.TestCase):
    def test_equality_chain_ok(self):
        with tempfile.TemporaryDirectory() as d:
            prompts, path, entry = _write_manifest(pathlib.Path(d))
            lock = {"schema": "prompt-domain-lock-v1",
                    "entries": {"s1@1": entry["content_hash"]}}
            (prompts / "versions.lock.json").write_text(json.dumps(lock), encoding="utf-8")
            validate_lockfile(prompts, json.loads(path.read_text(encoding="utf-8")))

    def test_missing_lock_entry_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            prompts, path, entry = _write_manifest(pathlib.Path(d))
            lock = {"schema": "prompt-domain-lock-v1", "entries": {}}
            (prompts / "versions.lock.json").write_text(json.dumps(lock), encoding="utf-8")
            with self.assertRaises(PromptError):
                validate_lockfile(prompts, json.loads(path.read_text(encoding="utf-8")))

    def test_history_baseline_only_additive(self):
        # 用一个临时 git 仓：第 1 提交 = {s1@1: h1}，第 2 提交 = {s1@1: h1, s1@2: h2} ⇒ OK；
        # 若第 2 提交改 h1 ⇒ 红
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            lock = root / "versions.lock.json"
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "t@t"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "t"], cwd=root, check=True)
            lock.write_text(json.dumps({"schema": "prompt-domain-lock-v1",
                                        "entries": {"s1@1": "sha256:" + "a" * 64}}))
            subprocess.run(["git", "add", "versions.lock.json"], cwd=root, check=True)
            subprocess.run(["git", "commit", "-qm", "one"], cwd=root, check=True)
            good = {"schema": "prompt-domain-lock-v1",
                    "entries": {"s1@1": "sha256:" + "a" * 64, "s1@2": "sha256:" + "b" * 64}}
            lock.write_text(json.dumps(good))
            self.assertEqual([], lockfile_history_violations(root, "versions.lock.json"))
            bad = {"schema": "prompt-domain-lock-v1",
                   "entries": {"s1@1": "sha256:" + "c" * 64, "s1@2": "sha256:" + "b" * 64}}
            lock.write_text(json.dumps(bad))
            self.assertTrue(lockfile_history_violations(root, "versions.lock.json"))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_prompt_manifest.py" -v`
Expected: FAIL — `validate_lockfile` / `lockfile_history_violations` 未定义。

- [ ] **Step 3: Write minimal implementation**

`manifest.py` 追加：
```python
LOCK_SCHEMA = "prompt-domain-lock-v1"


def load_lockfile(prompts_root: pathlib.Path) -> dict:
    path = prompts_root / "versions.lock.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raise PromptError("lockfile unreadable", code="PROMPT_MANIFEST_INVALID")
    if not isinstance(data, dict) or set(data) != {"schema", "entries"} \
            or data["schema"] != LOCK_SCHEMA or not isinstance(data["entries"], dict):
        raise PromptError("lockfile shape invalid", code="PROMPT_MANIFEST_INVALID")
    return data


def validate_lockfile(prompts_root: pathlib.Path, manifest: dict) -> None:
    lock = load_lockfile(prompts_root)
    entries = lock["entries"]
    wanted = {f'{e["scenario_id"]}@{e["version"]}': e["content_hash"]
              for e in manifest["scenarios"]}
    if set(entries) != set(wanted):
        raise PromptError("lockfile keys mismatch manifest", code="PROMPT_HASH_MISMATCH")
    for key, value in wanted.items():
        if entries.get(key) != value:
            raise PromptError("lockfile hash mismatch: " + key, code="PROMPT_HASH_MISMATCH")


def lockfile_history_violations(repo_root: pathlib.Path, lock_rel: str) -> list:
    """对比 lockfile 每个提交版本：只允许新增键，既有键不得改值/删除。"""
    import subprocess
    out = subprocess.run(["git", "log", "--format=%H", "--", lock_rel],
                         cwd=str(repo_root), capture_output=True, text=True, check=True)
    current = json.loads((repo_root / lock_rel).read_text(encoding="utf-8"))["entries"]
    violations = []
    for sha in [ln.strip() for ln in out.stdout.splitlines() if ln.strip()]:
        blob = subprocess.run(["git", "show", f"{sha}:{lock_rel}"], cwd=str(repo_root),
                              capture_output=True, text=True, check=True).stdout
        old = json.loads(blob)["entries"]
        for key, value in old.items():
            if current.get(key) != value:
                violations.append(f"{sha[:10]}:{key}")
    return violations
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s compiler/tests -p "test_prompt_manifest.py" -v`
Expected: PASS。

- [ ] **Step 5: Defer commit**

同 Task 1。

---

### Task 4: 生命周期解析 API + 运行时根守卫

**Files:**
- Modify: `compiler/kernel/prompt/manifest.py`、`compiler/kernel/prompt/__init__.py`
- Test: `compiler/tests/test_prompt_manifest.py`

- [ ] **Step 1: Write the failing test**

```python
class ResolveTest(unittest.TestCase):
    def _store(self, tmp: pathlib.Path, status: str = "active"):
        prompts, path, entry = _write_manifest(tmp, {"status": status})
        return path

    def test_resolve_scenario_requires_active_without_version(self):
        with tempfile.TemporaryDirectory() as d:
            path = self._store(pathlib.Path(d), status="draft")
            with self.assertRaises(PromptError):
                resolve_scenario(path, "s1")

    def test_resolve_for_call_pin_allows_draft(self):
        with tempfile.TemporaryDirectory() as d:
            path = self._store(pathlib.Path(d), status="draft")
            entry, source = resolve_scenario_for_call(path, "s1", version=1)
            self.assertEqual("explicit_pin", source)
            self.assertEqual(1, entry["version"])

    def test_resolve_for_call_pin_rejects_retired(self):
        with tempfile.TemporaryDirectory() as d:
            path = self._store(pathlib.Path(d), status="retired")
            with self.assertRaises(PromptError):
                resolve_scenario_for_call(path, "s1", version=1)
            self.assertEqual(1, resolve_scenario(path, "s1", version=1)["version"])

    def test_runtime_entry_rejects_fixture_manifest(self):
        with self.assertRaises(PromptError) as ctx:
            load_runtime_manifest(ROOT / "compiler" / "tests" / "fixtures" / "prompts" / "manifest.json")
        self.assertIn("不在运行时 manifest 根", str(ctx.exception))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_prompt_manifest.py" -v`
Expected: FAIL — `resolve_scenario` / `resolve_scenario_for_call` / `load_runtime_manifest` 未定义。

- [ ] **Step 3: Write minimal implementation**

`manifest.py` 追加（运行时根 = `compiler/domains/*/prompts/manifest.json`）：
```python
RUNTIME_ROOT_MSG = "不在运行时 manifest 根"


def runtime_manifest_paths(repo_root: pathlib.Path | None = None) -> list:
    root = pathlib.Path(repo_root) if repo_root else pathlib.Path(__file__).resolve().parents[2]
    return sorted(p.resolve() for p in (root / "compiler" / "domains").glob("*/prompts/manifest.json"))


def load_runtime_manifest(path, repo_root=None) -> dict:
    target = pathlib.Path(path).resolve()
    if target not in runtime_manifest_paths(repo_root):
        raise PromptError(RUNTIME_ROOT_MSG + "：" + str(path), code="PROMPT_PATH")
    manifest = load_manifest(target)
    domain = target.parent.parent.name
    for entry in manifest["scenarios"]:
        if entry["domain"] != domain:
            raise PromptError("manifest domain mismatch", code="PROMPT_MANIFEST_INVALID")
    validate_lockfile(target.parent, manifest)
    return manifest


def _all_entries(path: pathlib.Path) -> list:
    return load_manifest(path)["scenarios"]


def resolve_scenario(path: pathlib.Path, scenario_id: str, version: int | None = None) -> dict:
    entries = [e for e in _all_entries(path) if e["scenario_id"] == scenario_id]
    if version is not None:
        entries = [e for e in entries if e["version"] == version]
    else:
        entries = [e for e in entries if e["status"] == "active"]
    if len(entries) != 1:
        raise PromptError("scenario resolve failed: " + scenario_id, code="PROMPT_RESOLVE")
    return entries[0]


def resolve_scenario_for_call(path: pathlib.Path, scenario_id: str,
                              version: int | None = None) -> tuple:
    if version is None:
        entry = resolve_scenario(path, scenario_id)
        return entry, "active_default"
    entry = resolve_scenario(path, scenario_id, version=version)
    if entry["status"] == "retired":
        raise PromptError("retired scenario cannot be resolved for call", code="PROMPT_RESOLVE")
    return entry, "explicit_pin"
```
> 注：设计 §4 的签名是 `resolve_scenario(scenario_id, version=None)`（全局查找）——实施时提供模块级 `resolve_scenario(path, scenario_id, version=None)`，并在 `__init__.py` 暴露；`load_runtime_manifest(path)` 以「显式路径参数 + 根集合比对」实现 AC8 的拒绝语义（消息字面量含「不在运行时 manifest 根」）。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s compiler/tests -p "test_prompt_manifest.py" -v`
Expected: PASS（但 `test_runtime_entry_rejects_fixture_manifest` 需 fixture manifest 存在——本任务先建 `compiler/tests/fixtures/prompts/manifest.json` + 两个模板的最小占位并算好 content_hash；若尚未建，可把该用例放到 Task 11 再启用，禁止 skip）。

- [ ] **Step 5: Defer commit**

同 Task 1。

---

### Task 5: 渲染器（模板语法 + 五层组装 + K2/K3 + 哈希）

**Files:**
- Create: `compiler/kernel/prompt/renderer.py`
- Test: `compiler/tests/test_prompt_render.py`

- [ ] **Step 1: Write the failing test**

```python
from kernel.prompt import PromptError, render_prompt

ENTRY = {
    "scenario_id": "s1", "domain": "design", "stage": "S1", "role": "specifier",
    "variant": "default", "status": "active", "version": 1,
    "meta_vars": ["stage", "role", "instance", "variant", "run_id", "attempt"],
    "layers": {"role": {"path": "templates/r.md", "sha256": "sha256:" + "0" * 64},
               "task": {"path": "templates/t.md", "sha256": "sha256:" + "0" * 64}},
    "content_hash": "sha256:" + "0" * 64,
}
META = {"stage": "S1", "role": "specifier", "instance": "specifier-1",
        "variant": "default", "run_id": "run-1", "attempt": 1}
KERNEL = {"protocol_version": 1, "protocol_hash": "sha256:" + "1" * 64,
          "renderer_version": 1, "renderer_hash": "sha256:" + "2" * 64}
K1 = "K1 protocol"


def _render(**kw):
    texts = {"role": "R {{role}} {{stage}}", "task": "T {{{{{role}}}}} {{attempt}}"}
    args = dict(entry=ENTRY, call_meta=META, k2="hello", k3=(), kernel=KERNEL,
                block_texts={"k1": K1, "role": texts["role"], "task": texts["task"]})
    args.update(kw)
    return render_prompt(**args)


class RenderTest(unittest.TestCase):
    def test_layer_order_and_substitution(self):
        r = _render()
        self.assertTrue(r.prompt.startswith(K1 + "\n\nR specifier S1\n\n"))
        self.assertIn("T {{role}} 1", r.prompt)
        self.assertTrue(r.prompt.endswith("<<<CONTEXT_DATA>>>\nhello\n<<<END_CONTEXT_DATA>>>"))
        self.assertEqual("sha256:" + __import__("hashlib").sha256(r.prompt.encode()).hexdigest(),
                         r.prompt_hash)

    def test_unknown_var_and_missing_var_fail(self):
        with self.assertRaises(PromptError):
            _render(block_texts={"k1": K1, "role": "x {{nope}}", "task": "t"})
        with self.assertRaises(PromptError):
            _render(call_meta={k: v for k, v in META.items() if k != "run_id"})

    def test_unclosed_and_bad_syntax_fail(self):
        for bad in ("x {{name", "x {% if y %}", "x {# c #}", "x ${y}"):
            with self.assertRaises(PromptError):
                _render(block_texts={"k1": K1, "role": bad, "task": "t"})

    def test_k2_delimiter_collision_fails(self):
        with self.assertRaises(PromptError):
            _render(k2="a <<<END_CONTEXT_DATA>>> b")

    def test_k2_not_substituted(self):
        r = _render(k2="literal {{stage}}")
        self.assertIn("literal {{stage}}", r.prompt)

    def test_k3_sorted_truncated_absent_when_empty(self):
        items = [{"code": f"c{i:02d}", "target": "t", "field": "f", "reason": "r"}
                 for i in range(10)]
        r = _render(k3=tuple(items))
        self.assertIn("<<<RETRY_FEEDBACK>>>", r.prompt)
        body = r.prompt.split("<<<RETRY_FEEDBACK>>>\n")[1].split("\n<<<END_RETRY_FEEDBACK>>>")[0]
        self.assertIn('"code":"c00"', body)
        self.assertNotIn('"code":"c08"', body)
        self.assertNotIn("<<<RETRY_FEEDBACK>>>", _render(k3=()).prompt)

    def test_k3_bytes_in_prompt_hash_not_context_hash(self):
        a = _render()
        b = _render(k3=({"code": "c", "target": "t", "field": "f", "reason": "r"},))
        self.assertEqual(a.context_hash, b.context_hash)
        self.assertNotEqual(a.prompt_hash, b.prompt_hash)

    def test_context_hash_covers_k2(self):
        self.assertEqual("sha256:" + __import__("hashlib").sha256(b"hello").hexdigest(),
                         _render().context_hash)

    def test_cross_process_deterministic(self):
        import subprocess
        script = ("import sys; sys.path.insert(0, 'compiler');"
                  "from kernel.prompt import render_prompt; ...")
        # 两个独立进程（不同 PYTHONHASHSEED）各渲染一次，比对 stdout 的 sha256
        outs = [subprocess.run([sys.executable, "-c", script], capture_output=True, text=True,
                               env={**__import__("os").environ, "PYTHONHASHSEED": seed},
                               check=True).stdout for seed in ("1", "2")]
        self.assertEqual(outs[0], outs[1])
```

（跨进程用例的实现以「把同一输入经 `render_prompt` 的 golden 哈希打印」为准；模板/输入在脚本内联或从 fixture 读——两种写法均可，只要两进程输入与 env 仅 `PYTHONHASHSEED` 不同。）

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_prompt_render.py" -v`
Expected: FAIL — `render_prompt` 未定义。

- [ ] **Step 3: Write minimal implementation**

`compiler/kernel/prompt/renderer.py`（要点，逐条对齐 design.md §3）：
```python
"""Prompt 确定性渲染器：模板语法、五层组装、K2 定界、K3 构造与哈希。"""
import re

from kernel.prompt.canonical import canonical_json_bytes, sha256_bytes, sha256_text
from kernel.prompt.errors import PromptError

SEPARATOR = "\n\n"
K2_OPEN = "<<<CONTEXT_DATA>>>"
K2_CLOSE = "<<<END_CONTEXT_DATA>>>"
K3_OPEN = "<<<RETRY_FEEDBACK>>>"
K3_CLOSE = "<<<END_RETRY_FEEDBACK>>>"
K3_SORT_KEY = ("code", "target", "field", "reason")
K3_LIMIT = 8
_NAMED_VAR = re.compile(r"^[a-z][a-z0-9_]*$")


def _fail(msg: str) -> None:
    raise PromptError(msg, code="PROMPT_RENDER")


def _substitute(text: str, meta_vars, call_meta) -> str:
    out = []
    i = 0
    n = len(text)
    allowed = set(meta_vars)
    while i < n:
        if text.startswith("{{{{", i):
            out.append("{{")
            i += 4
            continue
        if text.startswith("{{", i):
            end = text.find("}}", i + 2)
            if end < 0:
                _fail("unclosed placeholder")
            name = text[i + 2:end]
            if not _NAMED_VAR.match(name) or name not in allowed:
                _fail("unknown placeholder: " + name)
            if name not in call_meta:
                _fail("missing call_meta: " + name)
            out.append(str(call_meta[name]))
            i = end + 2
            continue
        if text.startswith("{%", i) or text.startswith("{#", i) or text.startswith("${", i):
            _fail("unsupported template syntax")
        out.append(text[i])
        i += 1
    return "".join(out)


def _validate_call_meta(call_meta) -> None:
    closed = {"stage", "role", "instance", "variant", "run_id", "attempt"}
    if set(call_meta) != closed:
        _fail("call_meta keys must be the closed set")
    for key in ("stage", "role", "instance", "variant", "run_id"):
        if not isinstance(call_meta[key], str) or not call_meta[key]:
            _fail("call_meta str field invalid: " + key)
    if not isinstance(call_meta["attempt"], int) or isinstance(call_meta["attempt"], bool) \
            or call_meta["attempt"] < 1:
        _fail("call_meta attempt invalid")


def _k3_block(items) -> str:
    normalized = []
    for item in items:
        if not isinstance(item, dict) or set(item) != set(K3_SORT_KEY) \
                or any(not isinstance(item[k], str) for k in K3_SORT_KEY):
            _fail("structured failure item shape invalid")
        normalized.append({k: item[k] for k in K3_SORT_KEY})
    if not normalized:
        return ""
    normalized.sort(key=lambda it: tuple(it[k] for k in K3_SORT_KEY))
    normalized = normalized[:K3_LIMIT]
    body = canonical_json_bytes(normalized).decode("utf-8")
    return K3_OPEN + "\n" + body + "\n" + K3_CLOSE


def render_prompt(*, entry, call_meta, k2, k3, kernel, block_texts) -> "RenderResult":
    _validate_call_meta(call_meta)
    if not isinstance(k2, str) or K2_OPEN in k2 or K2_CLOSE in k2:
        _fail("k2 delimiter collision or invalid")
    k1 = block_texts["k1"].rstrip("\n")
    d1 = _substitute(block_texts["role"].rstrip("\n"), entry["meta_vars"], call_meta)
    d2 = _substitute(block_texts["task"].rstrip("\n"), entry["meta_vars"], call_meta)
    k2_block = K2_OPEN + "\n" + k2 + "\n" + K2_CLOSE
    k3_block = _k3_block(k3 or ())
    blocks = [k1, d1, d2, k2_block] + ([k3_block] if k3_block else [])
    prompt = SEPARATOR.join(blocks)
    ref = {
        "scenario_id": entry["scenario_id"], "version": entry["version"],
        "content_hash": entry["content_hash"],
        "protocol_version": kernel["protocol_version"], "protocol_hash": kernel["protocol_hash"],
        "renderer_version": kernel["renderer_version"], "renderer_hash": kernel["renderer_hash"],
    }
    return RenderResult(prompt=prompt, prompt_hash=sha256_text(prompt),
                        context_hash=sha256_text(k2), prompt_ref=ref)
```
`RenderResult` 用 `dataclasses.dataclass(frozen=True)` 定义（`prompt` / `prompt_hash` / `context_hash` / `prompt_ref`）。`filter_structured_failures(items, *, visible_targets, written_targets)` 同期实现：仅保留 `target ∈ visible_targets ∪ written_targets`。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s compiler/tests -p "test_prompt_render.py" -v`
Expected: PASS。

- [ ] **Step 5: Defer commit**

同 Task 1。

---

### Task 6: 内核块资产 + 内核 manifest / 版本锁 + `renderer_hash` 守卫

**Files:**
- Create: `compiler/kernel/prompt/assets/k1_protocol.txt`
- Create: `compiler/kernel/prompt/manifest.json`
- Create: `compiler/kernel/prompt/versions.lock.json`
- Modify: `compiler/kernel/prompt/renderer.py`（`compute_renderer_hash` 工具）
- Test: `compiler/tests/test_prompt_manifest.py`

- [ ] **Step 1: Write the failing test**

```python
class KernelBlockTest(unittest.TestCase):
    def test_kernel_equality_chain_and_renderer_hash(self):
        info = load_kernel_manifest()
        self.assertEqual(1, info["protocol_version"])
        self.assertEqual(1, info["renderer_version"])
        lock = json.loads((ROOT / "compiler" / "kernel" / "prompt" / "versions.lock.json").read_text())
        self.assertEqual(info["protocol_hash"], lock["protocol"][str(info["protocol_version"])])
        self.assertEqual(info["renderer_hash"], lock["renderer"][str(info["renderer_version"])])

    def test_renderer_source_change_without_version_bump_is_red(self):
        # 重算时把 renderer.py 的字节哈希换成一个不同值 ⇒ 必须与 manifest.renderer_hash 不等
        info = load_kernel_manifest()
        fake = compute_renderer_hash(source_bytes=b"changed", protocol_version=info["protocol_version"],
                                     protocol_hash=info["protocol_hash"],
                                     renderer_version=info["renderer_version"])
        self.assertNotEqual(info["renderer_hash"], fake)

    def test_kernel_lock_history_additive_only(self):
        self.assertEqual([], lockfile_history_violations(
            ROOT, "compiler/kernel/prompt/versions.lock.json"))

    def test_k1_has_protocol_ops_only(self):
        text = (ROOT / "compiler/kernel/prompt/assets/k1_protocol.txt").read_text(encoding="utf-8")
        for verb in ("add_node", "add_edge", "set_field"):
            self.assertIn(verb, text)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_prompt_manifest.py" -v`
Expected: FAIL — `load_kernel_manifest` / `compute_renderer_hash` 未定义。

- [ ] **Step 3: Write minimal implementation**

1. `assets/k1_protocol.txt`（域无关；**不得含** `DESIGN_TOKENS` 子串与语义词表词，例如不得写 `REQUIRED` / `OPTIONAL`）：
```
Reply with a single JSON object and nothing else.
It must contain an "ops" array. Each item uses one of these three op verbs only:
- {"op": "add_node", "node": {...}}
- {"op": "add_edge", "edge": {...}}
- {"op": "set_field", "node": "...", "field": "...", "value": ...}
Do not use any other op. Do not wrap the JSON in code fences. Do not call tools. Do not explain.
```
2. `renderer.py` 追加：
```python
def compute_renderer_hash(*, source_bytes: bytes, protocol_version: int,
                          protocol_hash: str, renderer_version: int) -> str:
    material = {
        "renderer_version": renderer_version,
        "separator": SEPARATOR, "k2_open": K2_OPEN, "k2_close": K2_CLOSE,
        "k3_open": K3_OPEN, "k3_close": K3_CLOSE,
        "k3_sort_key": list(K3_SORT_KEY), "k3_limit": K3_LIMIT,
        "protocol_version": protocol_version, "protocol_hash": protocol_hash,
        "renderer_source_sha256": sha256_bytes(source_bytes),
    }
    return sha256_text(canonical_json_bytes(material).decode("utf-8"))
```
3. `manifest.json` / `versions.lock.json`：按 design.md §2.4 形状生成（用一段一次性 python 打印出两个 hash 后手填，或直接由实现计算后写入）。
4. `manifest.py` 追加 `load_kernel_manifest()`：读 `manifest.json` + 校验 `protocol_hsh == sha256_text(block_text(assets/k1_protocol.txt))`、`renderer_hash == compute_renderer_hash(source_bytes=renderer.py 字节, ...)`、lockfile 等式链（`protocol`/`renderer` 两组）与历史基线；不匹配 ⇒ `PromptError(code="PROMPT_HASH_MISMATCH")`。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s compiler/tests -p "test_prompt_manifest.py" -v`
Expected: PASS。

- [ ] **Step 5: Defer commit**

同 Task 1。

---

### Task 7: design 域声明式 prompt 包（scenario 保持 `draft`）

**Files:**
- Create: `compiler/domains/design/prompts/manifest.json`
- Create: `compiler/domains/design/prompts/templates/specifier.role.md`
- Create: `compiler/domains/design/prompts/templates/s1_spec_draft.task.md`
- Create: `compiler/domains/design/prompts/versions.lock.json`
- Test: `compiler/tests/test_prompt_manifest.py`

- [ ] **Step 1: Write the failing test**

```python
class DesignDomainPackageTest(unittest.TestCase):
    def test_design_package_loads_and_scenario_is_draft(self):
        manifest = load_runtime_manifest(ROOT / "compiler" / "domains" / "design"
                                          / "prompts" / "manifest.json")
        statuses = {s["status"] for s in manifest["scenarios"]}
        self.assertEqual({"draft"}, statuses)

    def test_runtime_lock_chain_valid(self):
        for path in runtime_manifest_paths():
            manifest = load_runtime_manifest(path)
            self.assertTrue(manifest["scenarios"])
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_prompt_manifest.py" -v`
Expected: FAIL — `compiler/domains/design/prompts/manifest.json` 不存在。

- [ ] **Step 3: Write minimal implementation**

- `templates/specifier.role.md`（D1：角色契约，纯文本，可用 `{{role}}`/`{{stage}}`）
- `templates/s1_spec_draft.task.md`（D2：场景任务）
- `manifest.json`：一个 scenario（`scenario_id: "design-specifier-draft"`、`domain: "design"`、`stage: "S1_SPEC_DRAFT"`、`role: "specifier"`、`variant: "default"`、`status: "draft"`、`version: 1`、`meta_vars` 闭集子集、`layers` 两文件 + sha、`content_hash` 按 §2.2 计算）。
- `versions.lock.json`：`{"schema": "prompt-domain-lock-v1", "entries": {"design-specifier-draft@1": "<content_hash>"}}`。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s compiler/tests -p "test_prompt_manifest.py" -v`
Expected: PASS。

- [ ] **Step 5: Defer commit**

同 Task 1。

---

### Task 8: `ledger.py` 新增 `context_rendered`

**Files:**
- Modify: `compiler/kernel/ledger.py`
- Test: `compiler/tests/test_kernel_ledger.py`

- [ ] **Step 1: Write the failing test**

```python
def test_context_rendered_event_allowed(self):
    self.assertIn("context_rendered", ledger.EVENT_NAMES)
    # 既有事件仍全部在列（不得被替换掉）
    for name in ("run_started", "model_called", "model_retry",
                 "capability_probe", "isolation_canary", "patch_applied"):
        self.assertIn(name, ledger.EVENT_NAMES)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_kernel_ledger.py" -v`
Expected: FAIL — `context_rendered` 不在 `EVENT_NAMES`。

- [ ] **Step 3: Write minimal implementation**

`ledger.py`：
```python
EVENT_CONTEXT_RENDERED = "context_rendered"
# 加入 EVENT_NAMES 元组（只加这一项）
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s compiler/tests -p "test_kernel_ledger.py" -v`
Expected: PASS；既有用例全绿。

- [ ] **Step 5: Defer commit**

同 Task 1。

---

### Task 9: runner prompt 模式接线（legacy 路径不变）

**Files:**
- Modify: `compiler/kernel/runner.py`、`compiler/kernel/prompt/__init__.py`
- Test: `compiler/tests/test_prompt_runner.py`

- [ ] **Step 1: Write the failing test**

```python
# compiler/tests/test_prompt_runner.py（kernel 包注册同 test_kernel_runner.py）
# 用 Fake 后端（start_session 返回可控 session；observe 返回 ("p","m")）
def _write_domain(tmp, status="draft"):
    # 写最小 prompts 目录（manifest + role/task 模板 + lockfile）并返回 session
    ...

class PromptRunnerTest(unittest.TestCase):
    def test_legacy_run_without_prompt_unchanged(self):
        # 既有 RunOptions(fragments=["x"]) ⇒ model_called payload 不含 prompt_ref/prompt_hash
        opts = RunOptions(ledger_path=..., backend="stub", fragments=["x"])
        result = run(opts)
        row = [e for e in result["events"] if e["event"] == "model_called"][-1]
        self.assertNotIn("prompt_ref", row["payload"])
        self.assertNotIn("prompt_hash", row["payload"])

    def test_prompt_mode_ledger_snapshot_and_request_body(self):
        # RunOptions(prompt=PromptCall(...)) ⇒
        #  - session.request_body()["fragments"] == [渲染后的 prompt]
        #  - prompt_hash == sha256(该 fragment) == sha256(raw/<role>-<attempt>.prompt.txt)
        #  - model_called payload 含 prompt_ref / prompt_source / prompt_hash
        #  - 有一条 context_rendered 事件（payload 内嵌 context_hash）
        ...

    def test_render_failure_fail_closed_before_session(self):
        # scenario 不存在 / 未知变量 ⇒ 抛 PromptError；后端 start_session 未被调用；
        # ledger 无 model_called；raw/ 无 prompt 文件
        ...

    def test_multiple_fragments_rejected_in_prompt_mode(self):
        # options.fragments=["a"] + prompt=... ⇒ PromptError
        ...

    def test_snapshot_path_rejects_bad_role(self):
        # role="a/b" 或 attempt=0 ⇒ PromptError
        ...
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_prompt_runner.py" -v`
Expected: FAIL — `PromptCall` / `options.prompt` 不存在。

- [ ] **Step 3: Write minimal implementation**

`kernel/prompt/__init__.py` 增 `PromptCall` dataclass（`domain` / `scenario_id` / `stage` / `role` / `instance` / `variant="default"` / `attempt=1` / `version=None` / `k2=""` / `k3=()`）。

`runner.py`：
```python
@dataclass
class RunOptions:
    ledger_path: pathlib.Path
    backend: str | None = None
    backend_source: str = "default"
    run_id: str = "run-1"
    fragments: list = field(default_factory=list)
    backend_kwargs: dict = field(default_factory=dict)
    prompt: object | None = None     # PromptCall | None

def _render_prompt_call(options):
    """返回 (result, prompt_source, snapshot_path, context_hash)；失败抛 PromptError。"""
    pc = options.prompt
    if not re.fullmatch(r"[a-z][a-z0-9_]*", pc.role or ""):
        raise PromptError("role invalid", code="PROMPT_RENDER")
    if not isinstance(pc.attempt, int) or isinstance(pc.attempt, bool) or pc.attempt < 1:
        raise PromptError("attempt invalid", code="PROMPT_RENDER")
    if options.fragments:
        raise PromptError("prompt mode must not pass fragments", code="PROMPT_RENDER")
    path = <runtime manifest path for pc.domain>  # compiler/domains/<domain>/prompts/manifest.json
    entry, source = resolve_scenario_for_call(path, pc.scenario_id, version=pc.version)
    kernel = load_kernel_manifest()
    block_texts = {"k1": ..., "role": ..., "task": ...}
    call_meta = {"stage": pc.stage, "role": pc.role, "instance": pc.instance,
                 "variant": pc.variant, "run_id": options.run_id, "attempt": pc.attempt}
    result = render_prompt(entry=entry, call_meta=call_meta, k2=pc.k2, k3=pc.k3,
                           kernel=kernel, block_texts=block_texts)
    raw_dir = pathlib.Path(options.ledger_path).parent / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    snapshot = raw_dir / f"{pc.role}-{pc.attempt}.prompt.txt"
    snapshot.write_bytes(result.prompt.encode("utf-8"))
    options.fragments = [result.prompt]
    return result, source
```
`run()`：开头若 `options.prompt is not None` 则 `render_result, source = _render_prompt_call(options)`（在**任何台账写入与 `start_session()` 之前**）——任何 `PromptError` 直接上抛（CLI 侧 `KernelError` ⇒ 退出码 1）。`run_started` 之后：`ledger.append(EVENT_CONTEXT_RENDERED, payload={"stage":..., "role":..., "attempt":..., "context_hash": result.context_hash})`；`model_called` payload 追加 `"prompt_hash": result.prompt_hash, "prompt_ref": dict(result.prompt_ref), "prompt_source": source`（仅在 prompt 模式；legacy 完全不变）。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s compiler/tests -p "test_prompt_runner.py" -v`
Expected: PASS；既有 `test_kernel_runner.py` 全绿（legacy 不倒退）。

- [ ] **Step 5: Defer commit**

同 Task 1。

---

### Task 10: `test_single_impl.py` 同步（白名单前缀 / 扩展白名单 / 词表守卫）

**Files:**
- Modify: `compiler/tests/test_single_impl.py`
- Test: `compiler/tests/test_single_impl.py`

- [ ] **Step 1: Write the failing test（新断言先写入）**

在 `SingleImplBoundaryTest` 增：
```python
    def test_iv_prompt_prefix_is_whitelisted_but_others_still_caught(self):
        # 现有 test_iv 用 _is_whitelisted(rel) 替代 rel(p) in DATA_DRIVEN_WHITELIST
        self.assertTrue(_is_whitelisted("compiler/kernel/prompt/manifest.py"))
        self.assertFalse(_is_whitelisted("compiler/kernel/other.py"))
        # 自检：非 prompt 路径的 data-driven judge 仍被报出
        src = "def judge(g):\n    r = load('domains/design/x.json')\n    return bool(r)\n"
        self.assertTrue(check_data_driven_judge(ast.parse(src)))

    def test_iii_domains_extension_whitelist(self):
        offenders = scan_domain_extensions(ROOT)
        self.assertEqual([], offenders)
        # 自检：四种形态
        self.assertTrue(any("x.txt" in o for o in scan_domain_extensions(
            _tmp_with("compiler/domains/design/x.txt"))))
        self.assertTrue(any("x.py" in o for o in scan_domain_extensions(
            _tmp_with("compiler/domains/design/prompts/x.py"))))
        self.assertEqual([], scan_domain_extensions(
            _tmp_with("compiler/domains/design/prompts/x.md")))
        self.assertTrue(any("x.md" in o for o in scan_domain_extensions(
            _tmp_with("compiler/domains/design/x.md"))))

    def test_prompt_vocab_guard_catches_tokens_and_ignores_paths(self):
        self.assertTrue(check_prompt_vocabulary_text("x = 'CHOICE'\n"))
        self.assertTrue(check_prompt_vocabulary_text("role = 'architect'\n"))
        self.assertFalse(check_prompt_vocabulary_text("p = '/proc/<pid>/status'\n"))
        self.assertFalse(check_prompt_vocabulary_text(
            "p = 'compiler/domains/<domain>/prompts/manifest.json'\n"))
        self.assertEqual([], scan_prompt_vocabulary())
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest compiler.tests.test_single_impl -v`
Expected: FAIL — `_is_whitelisted` / `scan_domain_extensions` / `check_prompt_vocabulary_text` / `scan_prompt_vocabulary` 未定义。

- [ ] **Step 3: Write minimal implementation**

- `DATA_DRIVEN_WHITELIST_PREFIXES = ("compiler/kernel/prompt/",)` + `_is_whitelisted(rel)`；`test_iv...` 改用它。
- `scan_domain_extensions(root)`：遍历 `root/compiler/domains/**` 所有文件：允许 `.json`/`.yaml`；`compiler/domains/<domain>/prompts/` 下额外允许 `.md`/`.txt`；其余报 offender。
- `PROMPT_SEMANTIC_TOKENS = DESIGN_TOKENS + ("specifier", "driver", "architect", "evaluator", "author", "auditor", "decomposer", "estimator", "reporter")`
- `check_prompt_vocabulary_text(text) -> list`：按行/整词正则 `(?<![A-Za-z0-9_])(token)(?![A-Za-z0-9_])` 匹配；命中行若是含 `domains/` 的路径字面量则跳过。
- `scan_prompt_vocabulary()`：对 `compiler/kernel/prompt/**` 下所有 `*.py` 与文本资产调用（`.py` 用 `ast` 取 `Name`/`Attribute`/字符串常量后做整词检查；资产文本直接整词扫描）。
- 保留旧 `test_iii_no_py_under_domains` 的语义：通过新 `scan_domain_extensions` 同时覆盖 `.py` 违规；旧测试可改为调用新 helper（不删断言）。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest compiler.tests.test_single_impl -v`
Expected: PASS（含既有 `DESIGN_TOKENS` / 反例自检全绿；`kernel/prompt/**` 新源码必须避开 `DESIGN_TOKENS` 子串 ⇒ 若红，改写法不改守卫口径）。

- [ ] **Step 5: Defer commit**

同 Task 1。

---

### Task 11: 夹具 manifest + `live_e2e_test.py` 迁移（K2 数据 / K3 失败反馈）

**Files:**
- Create: `compiler/tests/fixtures/prompts/manifest.json`
- Create: `compiler/tests/fixtures/prompts/templates/{specifier,phase2,author}.{role,task}.md`
- Modify: `compiler/tests/live_e2e_test.py`
- Test: `compiler/tests/test_prompt_render.py`（夹具渲染用例）

- [ ] **Step 1: Write the failing test**

```python
class FixturePromptTest(unittest.TestCase):
    FIXTURE = ROOT / "compiler" / "tests" / "fixtures" / "prompts" / "manifest.json"

    def test_fixture_manifest_loads_and_renders(self):
        manifest = load_manifest(self.FIXTURE)
        entry = next(e for e in manifest["scenarios"] if e["scenario_id"] == "fixture-s1-specifier")
        r = render_fixture_prompt("fixture-s1-specifier", k2='{"requirement":"x"}',
                                  call_meta={"stage": "S1", "role": "specifier", "instance": "i",
                                             "variant": "default", "run_id": "r", "attempt": 1})
        self.assertIn("<<<CONTEXT_DATA>>>", r.prompt)
        self.assertIn('"requirement":"x"', r.prompt)

    def test_fixture_templates_have_no_graph_interpolation(self):
        # D2/D1 模板不得含需求/节点字段插值文本；只允许空 meta_vars → 无 {{...}}
        for path in (self.FIXTURE.parent / "templates").glob("*.md"):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("{{", text, path.name)

    def test_live_e2e_has_no_inline_prompt_fstring(self):
        src = (ROOT / "compiler" / "tests" / "live_e2e_test.py").read_text(encoding="utf-8")
        self.assertNotIn("你是设计编译器的", src.split("def _phase1_prompt")[0] if False else src)
        self.assertNotIn("f\"\"\"你是", src)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_prompt_render.py" -v`
Expected: FAIL — fixture manifest / `render_fixture_prompt` 不存在。

- [ ] **Step 3: Write minimal implementation**

- fixture manifest：3 个 scenario（`fixture-s1-specifier` / `fixture-s2-mixed` / `fixture-s3-author`，`domain: "fixture"`，`status: "active"`，`version: 1`，`meta_vars: []`），层指向 fixture 模板，`content_hash` 按 §2.2 算；**不建** versions.lock.json。
- 模板：把三段旧 prompt 的静态部分移入 `templates/*.md`（去掉 `requirement`/`need['statement']`/`o1.style`/`reason` 等插值；加一句「上下文见 K2 数据块」）。
- `live_e2e_test.py`：
  - 新增 `render_fixture_prompt(scenario_id, k2, call_meta, k3=())`：`load_manifest(FIXTURE)` → entry → `render_prompt(...)`（block_texts 从 entry layers 读文件与 kernel K1）。
  - `_phase1_prompt(requirement)` / `_phase2_prompt(requirement, graph)` / `_phase3_prompt(requirement, graph)` 改为组装 `k2 = canonical_json_bytes({...}).decode()` 后调用 `render_fixture_prompt(...)`。
  - `_generate_phase` 中失败反馈：`errors` 行 → `k3 = _structure_failures(errors)`（`{code,target:"graph",field:"",reason}`），重试时把 `k3` 传给 `prompt_fn`（改为 `prompt_fn(graph, errors)`），不再字符串拼接反馈段。
  - 保留既有 ledger `model_called` payload 的 `prompt_hash` 计算（改用渲染后的 prompt 字符串哈希即可）。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s compiler/tests -p "test_prompt_render.py" -v`
Expected: PASS。

- [ ] **Step 5: Defer commit**

同 Task 1。

---

### Task 12: 夹具分离 + 只读文档一致性断言 + 全量回归

**Files:**
- Test: `compiler/tests/test_prompt_manifests.py` / `test_prompt_guards.py`（或并入前两文件）
- Verify only（不改 docs）

- [ ] **Step 1: Write the failing test**

```python
class RuntimeBoundaryTest(unittest.TestCase):
    def test_runtime_rejects_fixture_path(self):
        with self.assertRaises(PromptError) as ctx:
            load_runtime_manifest(ROOT / "compiler" / "tests" / "fixtures" / "prompts" / "manifest.json")
        self.assertIn("不在运行时 manifest 根", str(ctx.exception))

    def test_runtime_root_set_excludes_fixture(self):
        roots = runtime_manifest_paths()
        fixture = (ROOT / "compiler" / "tests" / "fixtures" / "prompts" / "manifest.json").resolve()
        self.assertNotIn(fixture, roots)

    def test_docs_sync_readonly_checks(self):
        proto = (ROOT / "docs" / "architecture" / "design-e2e-patch-protocol.md").read_text(encoding="utf-8")
        for needle in ("prompt_ref", "prompt_source", "raw/<role>-<n>.prompt.txt"):
            self.assertIn(needle, proto)
        for readme in (ROOT / "compiler" / "README.md", ROOT / "compiler" / "kernel" / "README.md"):
            text = readme.read_text(encoding="utf-8")
            self.assertIn("kernel/prompt", text)
            self.assertIn("domains/<domain>/prompts", text)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_prompt_*.py" -v`
Expected: FAIL — 缺失 helper/断言对象（若有）；补齐后转绿。

- [ ] **Step 3: Write minimal implementation**

把上述断言并入 `test_prompt_manifest.py`（`RuntimeBoundaryTest`）与新建 `test_prompt_guards.py`（文档只读断言：**不写** docs，只读）。

- [ ] **Step 4: Run full regression**

```bash
python3 -m unittest discover -s compiler/tests
python3 -m unittest discover -s workflow-transformer/design/tests
python3 -m unittest discover -s workflow-transformer/plan/tests
python3 -m unittest discover -s workflow-transformer/exec/tests
sha256sum -c compiler/fixtures/SHA256SUMS
```
Expected：`compiler/tests` ≥ 174 + 新增；design 111 / plan 21 / exec 16 不减少；`sha256sum` 6/6 OK；`compiler/tests/test_landing_order.py::DeliveryFreshnessTest` 不 skip 且绿。

- [ ] **Step 5: Defer commit**

同 Task 1。

---

## 自检（对照 `proposal.md` 与 `design.md`）

- [x] AC1 → Task 10（词表守卫 + 声明数据）
- [x] AC2 → Task 2 / 3 / 6 / 7（manifest/锁/字节形状/golden）
- [x] AC3 → Task 5（确定性 + fail-closed + 语法边界）
- [x] AC4 → Task 5（层序 + 内核块不可覆盖 + K3 语义 + K2 定界碰撞）
- [x] AC5a → Task 5（变量闭集 + K3 字节归属）
- [x] AC6 → Task 8 / 9（台账 + 字节域 + legacy）
- [x] AC7 → Task 3 / 6 / 8（基线守卫 + `renderer_hash` + 生命周期 + `context_rendered`）
- [x] AC8 → Task 11 / 12（夹具分离 + 运行时拒绝）
- [x] AC9 → Task 10 + Task 12（builder 同步项 + 只读一致性断言）
- [x] AC10 → Task 2/3/5/10 的反例自检
- [x] AC11 → Task 12 全量回归（基线 174/111/21/16）
