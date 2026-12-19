"""Prompt 域 manifest / 版本锁 / 生命周期 与 内核块契约 的守卫测试。"""
import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
_KERNEL_DIR = ROOT / "compiler" / "kernel"
if "kernel" not in sys.modules:
    _spec = importlib.util.spec_from_file_location(
        "kernel", _KERNEL_DIR / "__init__.py", submodule_search_locations=[str(_KERNEL_DIR)])
    _module = importlib.util.module_from_spec(_spec)
    sys.modules["kernel"] = _module
    _spec.loader.exec_module(_module)

from kernel.prompt import (  # noqa: E402
    PromptError,
    compute_content_hash,
    compute_renderer_hash,
    load_kernel_manifest,
    load_manifest,
    load_runtime_manifest,
    resolve_scenario,
    resolve_scenario_for_call,
    runtime_manifest_paths,
    sha256_bytes,
    validate_lockfile,
    validate_manifest,
)

META = ["stage", "role", "instance", "variant", "run_id", "attempt"]


def _registered_domains() -> list:
    """已登记域的域名列表（来自按域参数表；显式路径加载：不依赖 cwd / 包布局）。

    ⚠️ 复用 `sys.modules` 里的**同名单例**（与门禁实现读的是同一张表）。
    ⚠️ 单例键**必须带绝对路径**（与 `prompt_golive_gate._load_sibling` /
    `test_domain_gate_registry._load` 同一形态）：裸名键会与路径键并存 ⇒ 进程里
    出现**两个** registry 实例 ⇒ 「同一张表」失实 + 跨树污染。
    """
    import importlib.util

    mod_path = (pathlib.Path(__file__).resolve().parent / "domain_gate_registry.py").resolve()
    key = f"domain_gate_registry@{mod_path}"
    mod = sys.modules.get(key)
    if mod is None:
        spec = importlib.util.spec_from_file_location(key, mod_path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    return sorted(mod.DOMAIN_TABLE)



def _lock_entries_of(lock: dict) -> dict:
    if isinstance(lock.get("entries"), dict):
        return dict(lock["entries"])
    out = {}
    for group in ("protocol", "renderer"):
        for version, value in (lock.get(group) or {}).items():
            out[f"{group}@{version}"] = value
    return out


def lockfile_history_violations(repo_root, lock_rel: str) -> list:
    """提交历史基线守卫（tests 侧：运行时不 shell out，遵守 AC-B5 宿主白名单）。

    R7(compiler-prompt-domain-rollout)：未提交 / 无历史基线的 lockfile 不得空通过
    （新建 lockfile 会踩中）；「未提交」与「浅克隆下 git log 取不到历史」分开判定：
    - lockfile 不在 HEAD 中（未跟踪或未提交）⇒ `<uncommitted>` 违规（fail-closed）
    - 在 HEAD 中但 git log 取不到历史（浅克隆边界）⇒ 以 HEAD 版本为基线继续校验，
      既不误报也不空过
    """
    repo_root = pathlib.Path(repo_root)
    current = _lock_entries_of(json.loads((repo_root / lock_rel).read_text(encoding="utf-8")))
    head = subprocess.run(["git", "cat-file", "-e", f"HEAD:{lock_rel}"],
                          cwd=str(repo_root), capture_output=True, text=True)
    if head.returncode != 0:
        # 不在 HEAD 中 ⇒ 无提交历史基线（fail-closed）
        return [f"<uncommitted>:{lock_rel}"]
    out = subprocess.run(["git", "log", "--format=%H", "--", lock_rel],
                         cwd=str(repo_root), capture_output=True, text=True)
    shas = [ln.strip() for ln in out.stdout.splitlines() if ln.strip()]
    if not shas:
        # 浅克隆边界：git log 取不到历史，改用 HEAD 版本作基线（不误报、不空过）
        blob = subprocess.run(["git", "show", f"HEAD:{lock_rel}"], cwd=str(repo_root),
                              capture_output=True, text=True, check=True).stdout
        old = _lock_entries_of(json.loads(blob))
        return [f"<HEAD>:{key}" for key, value in old.items() if current.get(key) != value]
    violations = []
    for sha in shas:
        blob = subprocess.run(["git", "show", f"{sha}:{lock_rel}"], cwd=str(repo_root),
                              capture_output=True, text=True, check=True).stdout
        old = _lock_entries_of(json.loads(blob))
        for key, value in old.items():
            if current.get(key) != value:
                violations.append(f"{sha[:10]}:{key}")
    return violations


def _write_prompts(root: pathlib.Path, overrides=None):
    prompts = root / "prompts"
    (prompts / "templates").mkdir(parents=True, exist_ok=True)
    (prompts / "templates" / "r.md").write_text("role {{role}}", encoding="utf-8")
    (prompts / "templates" / "t.md").write_text("task", encoding="utf-8")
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
    if overrides:
        entry.update(overrides)
    manifest = {"schema": "prompt-domain-manifest-v1", "scenarios": [entry]}
    path = prompts / "manifest.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    return prompts, path, entry


class ManifestSchemaTest(unittest.TestCase):
    def _accept(self, **overrides):
        with tempfile.TemporaryDirectory() as d:
            prompts, path, _ = _write_prompts(pathlib.Path(d), overrides or None)
            validate_manifest(json.loads(path.read_text(encoding="utf-8")), prompts)
            return load_manifest(path)["scenarios"][0]

    def _reject(self, mutate=None, overrides=None):
        with tempfile.TemporaryDirectory() as d:
            prompts, path, _ = _write_prompts(pathlib.Path(d), overrides)
            if mutate:
                data = json.loads(path.read_text(encoding="utf-8"))
                mutate(data, prompts)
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
        self._reject(overrides={"layers": {
            "role": {"path": "../x.md", "sha256": "sha256:" + "0" * 64},
            "task": {"path": "templates/t.md", "sha256": "sha256:" + "0" * 64}}})

    def test_bad_extension_rejected(self):
        def mutate(data, prompts):
            (prompts / "templates" / "r.py").write_text("x", encoding="utf-8")
            data["scenarios"][0]["layers"]["role"]["path"] = "templates/r.py"
        self._reject(mutate=mutate)

    def test_two_active_same_binding_key_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            prompts, path, entry = _write_prompts(pathlib.Path(d), {"status": "active"})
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
        def mutate(data, prompts):
            data["scenarios"][0]["layers"]["extra"] = data["scenarios"][0]["layers"]["task"]
        self._reject(mutate=mutate)


class LockfileTest(unittest.TestCase):
    def test_equality_chain_ok(self):
        with tempfile.TemporaryDirectory() as d:
            prompts, path, entry = _write_prompts(pathlib.Path(d))
            lock = {"schema": "prompt-domain-lock-v1",
                    "entries": {"s1@1": entry["content_hash"]}}
            (prompts / "versions.lock.json").write_text(json.dumps(lock), encoding="utf-8")
            validate_lockfile(prompts, json.loads(path.read_text(encoding="utf-8")))

    def test_missing_lock_entry_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            prompts, path, entry = _write_prompts(pathlib.Path(d))
            lock = {"schema": "prompt-domain-lock-v1", "entries": {}}
            (prompts / "versions.lock.json").write_text(json.dumps(lock), encoding="utf-8")
            with self.assertRaises(PromptError):
                validate_lockfile(prompts, json.loads(path.read_text(encoding="utf-8")))

    def test_history_baseline_only_additive(self):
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


class ResolveTest(unittest.TestCase):
    def _store(self, tmp: pathlib.Path, status: str = "active"):
        _, path, _ = _write_prompts(tmp, {"status": status})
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


class KernelBlockTest(unittest.TestCase):
    def test_kernel_equality_chain_and_renderer_hash(self):
        info = load_kernel_manifest()
        self.assertEqual(1, info["protocol_version"])
        self.assertEqual(1, info["renderer_version"])
        lock = json.loads((ROOT / "compiler" / "kernel" / "prompt"
                           / "versions.lock.json").read_text(encoding="utf-8"))
        self.assertEqual(info["protocol_hash"], lock["protocol"][str(info["protocol_version"])])
        self.assertEqual(info["renderer_hash"], lock["renderer"][str(info["renderer_version"])])

    def test_renderer_source_change_without_version_bump_is_red(self):
        info = load_kernel_manifest()
        canonical_bytes = (ROOT / "compiler" / "kernel" / "prompt"
                           / "canonical.py").read_bytes()
        fake = compute_renderer_hash(
            source_bytes=b"changed", canonical_bytes=canonical_bytes,
            protocol_version=info["protocol_version"],
            protocol_hash=info["protocol_hash"], renderer_version=info["renderer_version"])
        self.assertNotEqual(info["renderer_hash"], fake)

    def test_kernel_lock_history_additive_only(self):
        self.assertEqual([], lockfile_history_violations(
            ROOT, "compiler/kernel/prompt/versions.lock.json"))

    def test_k1_has_protocol_ops_only(self):
        text = (ROOT / "compiler" / "kernel" / "prompt" / "assets"
                / "k1_protocol.txt").read_text(encoding="utf-8")
        for verb in ("add_node", "add_edge", "set_field"):
            self.assertIn(verb, text)


class GoldenAndLifecycleTest(unittest.TestCase):
    def test_content_hash_golden_and_cross_process(self):
        with tempfile.TemporaryDirectory() as d:
            prompts, path, entry = _write_prompts(pathlib.Path(d))
            self.assertEqual(
                "sha256:04daac87426cb08136818f933b6acc305e1674f991e33a97778b9efabfbb4dcd",
                entry["content_hash"])
            code = (
                "import importlib.util, sys, pathlib\n"
                "root = pathlib.Path(sys.argv[1])\n"
                "kd = root / 'compiler' / 'kernel'\n"
                "spec = importlib.util.spec_from_file_location('kernel', kd / '__init__.py',"
                " submodule_search_locations=[str(kd)])\n"
                "m = importlib.util.module_from_spec(spec); sys.modules['kernel'] = m;"
                " spec.loader.exec_module(m)\n"
                "from kernel.prompt import load_manifest\n"
                "print(load_manifest(pathlib.Path(sys.argv[2]))['scenarios'][0]['content_hash'])\n"
            )
            out = subprocess.run([sys.executable, "-c", code, str(ROOT), str(path)],
                                 capture_output=True, text=True, check=True).stdout.strip()
            self.assertEqual(entry["content_hash"], out)

    def test_lifecycle_transitions_keep_content_hash(self):
        with tempfile.TemporaryDirectory() as d:
            prompts, path, entry = _write_prompts(pathlib.Path(d), {"status": "draft"})
            for status, default_ok, pin_ok in (
                    ("draft", False, True), ("active", True, True),
                    ("deprecated", False, True), ("retired", False, False)):
                data = json.loads(path.read_text(encoding="utf-8"))
                data["scenarios"][0]["status"] = status
                path.write_text(json.dumps(data), encoding="utf-8")
                self.assertEqual(entry["content_hash"],
                                 load_manifest(path)["scenarios"][0]["content_hash"])
                if default_ok:
                    self.assertEqual(1, resolve_scenario(path, "s1")["version"])
                else:
                    with self.assertRaises(PromptError):
                        resolve_scenario(path, "s1")
                if pin_ok:
                    self.assertEqual(
                        1, resolve_scenario_for_call(path, "s1", version=1)[0]["version"])
                else:
                    with self.assertRaises(PromptError):
                        resolve_scenario_for_call(path, "s1", version=1)

    def test_shared_role_template_change_without_version_bump_is_red(self):
        with tempfile.TemporaryDirectory() as d:
            prompts, path, _ = _write_prompts(pathlib.Path(d))
            data = json.loads(path.read_text(encoding="utf-8"))
            second = dict(data["scenarios"][0])
            second["scenario_id"] = "s2"
            second["role"] = "architect"
            second["content_hash"] = compute_content_hash(second, prompts)
            data["scenarios"].append(second)
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            load_manifest(path)
            (prompts / "templates" / "r.md").write_text(
                "role changed {{role}}", encoding="utf-8")
            new_role_sha = sha256_bytes((prompts / "templates" / "r.md").read_bytes())
            # 只升 s1 的引用（bump 后重新算 hash），未升版的 s2 仍被牵动 ⇒ 红
            first = data["scenarios"][0]
            first["layers"]["role"]["sha256"] = new_role_sha
            first["content_hash"] = compute_content_hash(first, prompts)
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            with self.assertRaises(PromptError):
                load_manifest(path)

    def test_template_tamper_with_history_baseline_is_red(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            prompts, path, entry = _write_prompts(root)
            lock = {"schema": "prompt-domain-lock-v1",
                    "entries": {"s1@1": entry["content_hash"]}}
            (prompts / "versions.lock.json").write_text(json.dumps(lock), encoding="utf-8")
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "t@t"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "t"], cwd=root, check=True)
            subprocess.run(["git", "add", "-A"], cwd=root, check=True)
            subprocess.run(["git", "commit", "-qm", "base"], cwd=root, check=True)
            lock_rel = "prompts/versions.lock.json"
            self.assertEqual([], lockfile_history_violations(root, lock_rel))
            (prompts / "templates" / "t.md").write_text("task!", encoding="utf-8")
            data = json.loads(path.read_text(encoding="utf-8"))
            e = data["scenarios"][0]
            e["layers"]["task"]["sha256"] = sha256_bytes(
                (prompts / "templates" / "t.md").read_bytes())
            e["content_hash"] = compute_content_hash(e, prompts)
            path.write_text(json.dumps(data), encoding="utf-8")
            (prompts / "versions.lock.json").write_text(json.dumps(
                {"schema": "prompt-domain-lock-v1",
                 "entries": {"s1@1": e["content_hash"]}}), encoding="utf-8")
            validate_lockfile(prompts, data)
            self.assertTrue(lockfile_history_violations(root, lock_rel))


class KernelTamperTest(unittest.TestCase):
    def _copy_prompt_dir(self):
        import shutil
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        target = pathlib.Path(d.name) / "prompt"
        shutil.copytree(ROOT / "compiler" / "kernel" / "prompt", target)
        return target

    def _patch_kernel_dir(self, target):
        import kernel.prompt.manifest as manifest_module
        original = manifest_module.KERNEL_DIR
        manifest_module.KERNEL_DIR = target
        self.addCleanup(setattr, manifest_module, "KERNEL_DIR", original)

    def test_kernel_block_byte_change_without_version_bump_is_red(self):
        target = self._copy_prompt_dir()
        asset = target / "assets" / "k1_protocol.txt"
        asset.write_text(asset.read_text(encoding="utf-8") + "\nchanged\n", encoding="utf-8")
        self._patch_kernel_dir(target)
        with self.assertRaises(PromptError):
            load_kernel_manifest()

    def test_kernel_renderer_source_change_without_version_bump_is_red(self):
        target = self._copy_prompt_dir()
        renderer = target / "renderer.py"
        renderer.write_text(renderer.read_text(encoding="utf-8") + "\n# changed\n",
                            encoding="utf-8")
        self._patch_kernel_dir(target)
        with self.assertRaises(PromptError):
            load_kernel_manifest()

    def test_kernel_canonical_source_change_without_version_bump_is_red(self):
        target = self._copy_prompt_dir()
        canonical = target / "canonical.py"
        canonical.write_text(canonical.read_text(encoding="utf-8") + "\n# changed\n",
                             encoding="utf-8")
        self._patch_kernel_dir(target)
        with self.assertRaises(PromptError):
            load_kernel_manifest()


class DesignDomainPackageTest(unittest.TestCase):
    def test_design_package_loads_and_scenario_is_draft(self):
        manifest = load_runtime_manifest(
            ROOT / "compiler" / "domains" / "design" / "prompts" / "manifest.json")
        statuses = {s["status"] for s in manifest["scenarios"]}
        self.assertEqual({"draft"}, statuses)

    def test_runtime_lock_chain_valid(self):
        paths = runtime_manifest_paths()
        self.assertTrue(paths)
        for path in paths:
            manifest = load_runtime_manifest(path)
            self.assertTrue(manifest["scenarios"])

    def test_domain_lock_history_additive_only(self):
        self.assertEqual([], lockfile_history_violations(
            ROOT, "compiler/domains/design/prompts/versions.lock.json"))

    def test_all_registered_domain_lockfiles_have_history_baseline(self):
        """全部**已登记**域的 lockfile 都受历史基线守卫约束（不只 design 一条）。

        登记集合来自参数表（`domain_gate_registry`）⇒ 新增域自动纳入覆盖面。
        """
        registered = _registered_domains()
        self.assertTrue(registered, "登记集合为空 ⇒ 断言平凡通过")
        for domain in registered:
            rel = f"compiler/domains/{domain}/prompts/versions.lock.json"
            if not (ROOT / rel).is_file():
                continue
            self.assertEqual([], lockfile_history_violations(ROOT, rel), rel)


class RuntimeBoundaryTest(unittest.TestCase):
    def test_runtime_rejects_fixture_path(self):
        fixture = ROOT / "compiler" / "tests" / "fixtures" / "prompts" / "manifest.json"
        with self.assertRaises(PromptError) as ctx:
            load_runtime_manifest(fixture)
        self.assertIn("不在运行时 manifest 根", str(ctx.exception))

    def test_runtime_root_set_excludes_fixture(self):
        fixture = (ROOT / "compiler" / "tests" / "fixtures" / "prompts"
                   / "manifest.json").resolve()
        self.assertNotIn(fixture, runtime_manifest_paths())


if __name__ == "__main__":
    unittest.main()
