import importlib.util
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
ALLOW = ROOT / "compiler" / "domains" / "design" / "role_read_allowlist.json"

_TESTS_DIR = pathlib.Path(__file__).resolve().parent


def _load_gate_module():
    """加载 go-live 门禁实现（显式路径加载，避免 sys.path 注入：内核守卫禁止）。"""
    mod_path = _TESTS_DIR / "prompt_golive_gate.py"
    spec = importlib.util.spec_from_file_location("prompt_golive_gate", mod_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


prompt_golive_gate = _load_gate_module()


def _load_lockfile_history_violations():
    """加载 lockfile 历史守卫实现（显式路径加载：不依赖 cwd / 包布局）。"""
    mod_path = _TESTS_DIR / "test_prompt_manifest.py"
    spec = importlib.util.spec_from_file_location("test_prompt_manifest_local", mod_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.lockfile_history_violations

# load kernel (same pattern as other compiler tests)
_KERNEL_DIR = ROOT / "compiler" / "kernel"
if "kernel" not in sys.modules:
    _spec = importlib.util.spec_from_file_location(
        "kernel", _KERNEL_DIR / "__init__.py", submodule_search_locations=[str(_KERNEL_DIR)])
    _module = importlib.util.module_from_spec(_spec)
    sys.modules["kernel"] = _module
    _spec.loader.exec_module(_module)

from kernel.prompt import (  # noqa: E402
    PromptCall,
    filter_structured_failures,
    load_manifest,
    load_runtime_manifest,
    resolve_scenario_for_call,
    runtime_manifest_paths,
    validate_lockfile,
    render_prompt,
    load_kernel_manifest,
    load_template_blocks,
    kernel_block_text,
)
from kernel.runner import RunOptions, run  # noqa: E402
from kernel.ledger import Ledger  # noqa: E402


def _load_allow():
    return json.loads(ALLOW.read_text(encoding="utf-8"))


def _load_projection_module():
    mod_path = ROOT / "workflow-transformer" / "design" / "prompt_projection.py"
    spec = importlib.util.spec_from_file_location("prompt_projection", mod_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _canary_graph():
    return {
        "nodes": [
            {"id": "REQ-001", "type": "REQ", "text": "must do X"},
            {"id": "DRIVER-1", "type": "DRIVER", "text": "fast"},
            {"id": "OPTION-9", "type": "OPTION", "text": "CANARY_OPTION_TEXT", "recommendation": "CANARY_REC_TEXT"},
            {"id": "CHOICE-1", "type": "CHOICE", "chosen": "OPTION-1", "status": "decided",
             "recommendation": "CANARY_REC_TEXT", "options": ["OPTION-1", "OPTION-9"]},
        ]
    }


def _gate_tree(dst, *, active=False, drop_projector=False, break_allowlist=False):
    """搭一棵最小可判的树（内核源 + 三域 manifest + design allowlist）。"""
    root = pathlib.Path(dst)
    (root / "compiler" / "kernel").mkdir(parents=True, exist_ok=True)
    for name in ("ledger.py", "runner.py"):
        shutil.copy(ROOT / "compiler" / "kernel" / name, root / "compiler" / "kernel" / name)

    # ① 先铺「证据自报的文件集合」（数据驱动，不写死清单）—— 证据新鲜度要校验它们
    ev_dst = root / "compiler" / "tests" / "fixtures" / "prompt_retry" / "evidence.json"
    ev_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "compiler" / "tests" / "fixtures" / "prompt_retry" / "evidence.json",
                ev_dst)
    recorded = json.loads(ev_dst.read_text(encoding="utf-8")).get("source_sha256") or {}
    for rel in recorded:
        src = ROOT / rel
        if not src.exists():
            continue
        dst = root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, dst)

    # ② 再按用例意图做「破坏」（必须晚于 ①，否则会被覆盖回去）
    # ⚠️ 未被破坏的文件必须**逐字节**拷贝（allowlist / manifest 在证据哈希集内 ⇒
    # 重新序列化会让证据「陈旧」⇒ 前置误判 fail）
    allow_dst = root / "compiler" / "domains" / "design" / "role_read_allowlist.json"
    allow_dst.parent.mkdir(parents=True, exist_ok=True)
    if break_allowlist:
        allow = json.loads(ALLOW.read_text(encoding="utf-8"))
        allow["_meta"]["read_isolation"]["roles"]["auditor"].pop("approver", None)
        allow_dst.write_text(json.dumps(allow, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        shutil.copy(ALLOW, allow_dst)
    manifest_dst = root / "compiler" / "domains" / "design" / "prompts" / "manifest.json"
    manifest_dst.parent.mkdir(parents=True, exist_ok=True)
    if active:
        manifest = json.loads((ROOT / "compiler" / "domains" / "design" / "prompts"
                               / "manifest.json").read_text(encoding="utf-8"))
        for scenario in manifest["scenarios"]:
            scenario["status"] = "active"
        manifest_dst.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        shutil.copy(ROOT / "compiler" / "domains" / "design" / "prompts" / "manifest.json",
                    manifest_dst)
    if drop_projector:
        (root / "workflow-transformer" / "design" / "prompt_projection.py").unlink(
            missing_ok=True)

    # ③ plan/exec 域包也要存在（参数表登记了它们；否则双向对账会报「登记失效」）
    #    同时补齐 design 的 lockfile/templates（证据哈希集可能没覆盖全部；对账会走 load_runtime_manifest）
    for domain in ("plan", "exec", "design", "knowledge"):
        src = ROOT / "compiler" / "domains" / domain
        dst = root / "compiler" / "domains" / domain
        if src.exists():
            shutil.copytree(src, dst, dirs_exist_ok=True)
    # design 的 manifest/allowlist 已按用例意图写好，别被 copytree 覆盖回去
    if active:
        manifest = json.loads((ROOT / "compiler" / "domains" / "design" / "prompts"
                               / "manifest.json").read_text(encoding="utf-8"))
        for scenario in manifest["scenarios"]:
            scenario["status"] = "active"
        manifest_dst.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        shutil.copy(ROOT / "compiler" / "domains" / "design" / "prompts" / "manifest.json",
                    manifest_dst)
    if break_allowlist:
        allow = json.loads(ALLOW.read_text(encoding="utf-8"))
        allow["_meta"]["read_isolation"]["roles"]["auditor"].pop("approver", None)
        allow_dst.write_text(json.dumps(allow, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        shutil.copy(ALLOW, allow_dst)
    return root


class AllowlistAlignmentTests(unittest.TestCase):
    def test_roles_present_and_aligned(self):
        scopes = _load_allow()["read_scopes"]
        # must include
        self.assertIn("driver", scopes)
        self.assertIn("VOICE", scopes["specifier"])
        for k in ("ADR", "DESIGN", "CHOICE"):
            self.assertIn(k, scopes["author"])
        for k in ("SH", "REQ", "DRIVER", "NEED", "ASSUME", "CHOICE"):
            self.assertIn(k, scopes["architect"])
        # must NOT include (D2/R1)
        self.assertNotIn("OPTION", scopes["architect"])
        # auditor explicit empty (coarse sieve)
        self.assertEqual(scopes["auditor"], [])

    def test_no_unknown_or_duplicate_types(self):
        known = prompt_golive_gate.KNOWN_NODE_TYPES
        scopes = _load_allow()["read_scopes"]
        for role, types in scopes.items():
            self.assertIsInstance(types, list)
            self.assertEqual(len(types), len(set(types)), role)
            for t in types:
                self.assertIn(t, known, (role, t))


class AllowlistDeviationTests(unittest.TestCase):
    """R1：与源方案 §6.3 的偏离必须逐角色登记（批准人 + 落点 + 机判），无陈旧条目。"""

    def test_alignment_check_has_no_violation(self):
        res = prompt_golive_gate.check_allowlist_alignment(ALLOW)
        self.assertEqual(res["violations"], [])

    def test_every_deviation_has_approver_landing_machine_check(self):
        data = _load_allow()
        scopes = data["read_scopes"]
        roles = data["_meta"]["read_isolation"]["roles"]
        self.assertEqual(set(roles), set(scopes))
        for role, entry in roles.items():
            self.assertIn("expected_types", entry, role)
            for field in ("approver", "landing", "machine_check"):
                self.assertTrue(str(entry.get(field, "")).strip(), (role, field))
            differs = sorted(entry["expected_types"]) != sorted(scopes[role])
            self.assertEqual(entry["status"], "deviation" if differs else "aligned", role)

    def test_approver_is_recorded_decision(self):
        roles = _load_allow()["_meta"]["read_isolation"]["roles"]
        for role, entry in roles.items():
            self.assertIn("@", entry["approver"], role)


class PromptPackageTests(unittest.TestCase):
    def test_plan_exec_manifests_load_and_lock_match(self):
        for domain in ("plan", "exec"):
            mpath = ROOT / "compiler" / "domains" / domain / "prompts" / "manifest.json"
            manifest = load_manifest(mpath)
            validate_lockfile(mpath.parent, manifest)
            self.assertEqual(manifest["scenarios"][0]["domain"], domain)
            self.assertEqual(manifest["scenarios"][0]["status"], "draft")

    def test_runtime_manifest_paths_match_registered_domains(self):
        """磁盘域集合 == 登记域集合（**独立**集合相等；⚠️ 不得两边同源自证）。

        两侧来源不同：磁盘侧来自内核 `runtime_manifest_paths()`（扫 `domains/**`），
        登记侧来自参数表派生的 `DOMAIN_MANIFESTS`（声明式登记）⇒ 不是恒真。
        """
        paths = runtime_manifest_paths(ROOT)
        disk = {p.parent.parent.name for p in paths}
        registered = set(prompt_golive_gate.DOMAIN_MANIFESTS)
        self.assertTrue(disk, "磁盘域集合为空 ⇒ 断言平凡通过")
        self.assertTrue(registered, "登记域集合为空 ⇒ 断言平凡通过")
        self.assertEqual(disk, registered)

    def test_draft_not_resolved_without_version(self):
        for domain in ("plan", "exec"):
            mpath = ROOT / "compiler" / "domains" / domain / "prompts" / "manifest.json"
            with self.assertRaises(Exception):
                resolve_scenario_for_call(mpath, load_manifest(mpath)["scenarios"][0]["scenario_id"])
            # explicit pin works
            entry, src = resolve_scenario_for_call(mpath, load_manifest(mpath)["scenarios"][0]["scenario_id"], version=1)
            self.assertEqual(src, "explicit_pin")
            self.assertEqual(entry["status"], "draft")


class GoLiveGateTests(unittest.TestCase):
    """R5：门禁结论由实际制品/源码状态判定；缺项 ⇒ active 被拒（反例可证）。"""

    def test_matrix_is_derived_from_artifacts(self):
        result = prompt_golive_gate.domain_matrix(ROOT, "design")
        self.assertTrue(result["in_scope"])
        # 这些值来自实际文件/源码（删掉实现或改坏 allowlist 会红）
        self.assertEqual(result["matrix"]["k2_projector"], "pass")
        self.assertEqual(result["matrix"]["context_rendered_event"], "pass")
        self.assertEqual(result["matrix"]["runner_prompt_hash"], "pass")
        self.assertEqual(result["matrix"]["failure_item_interface"], "pass")
        self.assertEqual(result["matrix"]["allowlist_alignment"], "pass")

    def test_undeclared_domains_are_not_a(self):
        for domain in ("plan", "exec", "knowledge"):
            result = prompt_golive_gate.domain_matrix(ROOT, domain)
            self.assertFalse(result["in_scope"])
            for name in prompt_golive_gate.PRECONDITIONS:
                self.assertEqual(result["matrix"][name], "N/A")
                self.assertIn("未声明 go-live", result["reasons"][name])

    def test_knowledge_active_scenario_is_rejected(self):
        """V7：knowledge 未声明 go-live ⇒ 强行把它某场景置 active 必被门禁报违规。"""
        with tempfile.TemporaryDirectory() as d:
            root = _gate_tree(d)
            manifest_path = root / "compiler" / "domains" / "knowledge" / "prompts" / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["scenarios"][0]["status"] = "active"
            manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            violations = prompt_golive_gate.active_gate_violations(root)
            self.assertTrue(any(v.startswith("knowledge/") for v in violations),
                            f"knowledge active 未触发违规: {violations}")

    def test_no_active_scenario_violates_gate(self):
        self.assertEqual(prompt_golive_gate.active_gate_violations(ROOT), [])

    def test_all_domain_manifests_are_registered(self):
        """磁盘上每个域包都在登记表里（未登记 ⇒ 门禁会静默跳过 ⇒ 用例兜住）。

        两侧来源不同：磁盘侧走 glob，登记侧走参数表派生视图 ⇒ 非自证。
        """
        found = {p.parent.parent.name
                 for p in (ROOT / "compiler" / "domains").glob("*/prompts/manifest.json")}
        registered = set(prompt_golive_gate.DOMAIN_MANIFESTS)
        self.assertTrue(found, "磁盘域集合为空 ⇒ 断言平凡通过")
        self.assertTrue(registered, "登记域集合为空 ⇒ 断言平凡通过")
        self.assertEqual(found, registered)

    def test_unregistered_domain_is_reported_by_gate(self):
        """决策二：磁盘有未登记域包 ⇒ `active_gate_violations` 必须报违规（不得静默跳过）。"""
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            ghost = root / "compiler" / "domains" / "ghost" / "prompts"
            ghost.mkdir(parents=True)
            (ghost / "manifest.json").write_text(json.dumps({
                "schema": "prompt-domain-manifest-v1",
                "scenarios": [{
                    "scenario_id": "ghost-draft", "domain": "ghost", "stage": "S1",
                    "role": "ghost", "variant": "default", "status": "draft",
                    "version": 1, "meta_vars": [], "layers": {},
                    "content_hash": "sha256:" + "0" * 64,
                }],
            }, ensure_ascii=False, indent=2), encoding="utf-8")
            violations = prompt_golive_gate.active_gate_violations(root)
            self.assertTrue(any("ghost" in v and "未登记" in v for v in violations), violations)

    def test_broken_domain_package_is_reported_by_gate(self):
        """域包残缺（目录在、无 manifest）⇒ 门禁必须报违规（不在 manifest glob 内 ⇒ 靠目录扫描发现）。"""
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            orphan = root / "compiler" / "domains" / "orphan"
            orphan.mkdir(parents=True)
            (orphan / "role_read_allowlist.json").write_text("{}\n", encoding="utf-8")
            violations = prompt_golive_gate.active_gate_violations(root)
            self.assertTrue(any("orphan" in v and "残缺" in v for v in violations), violations)

    def test_missing_projector_makes_matrix_fail(self):
        with tempfile.TemporaryDirectory() as d:
            root = _gate_tree(d, drop_projector=True)
            result = prompt_golive_gate.domain_matrix(root, "design")
            self.assertEqual(result["matrix"]["k2_projector"], "fail")
            self.assertEqual(result["matrix"]["failure_item_interface"], "fail")

    def test_active_without_prerequisites_is_rejected(self):
        """反例：场景标 active 但前置缺失 ⇒ 门禁必须报违规。"""
        with tempfile.TemporaryDirectory() as d:
            root = _gate_tree(d, active=True, drop_projector=True)
            violations = prompt_golive_gate.active_gate_violations(root)
            self.assertTrue(violations)
            # 断言**整体集合**（不依赖 `violations[0]` 的顺序）⇒ 失配类违规
            # 排在前面时，失败信息仍指向真正的成因。
            self.assertTrue(any("k2_projector" in v for v in violations), violations)

    def test_active_with_unregistered_deviation_is_rejected(self):
        """反例：偏离登记缺批准人 ⇒ allowlist 前置不通过 ⇒ active 被拒。"""
        with tempfile.TemporaryDirectory() as d:
            root = _gate_tree(d, active=True, break_allowlist=True)
            result = prompt_golive_gate.domain_matrix(root, "design")
            self.assertEqual(result["matrix"]["allowlist_alignment"], "fail")
            violations = prompt_golive_gate.active_gate_violations(root)
            self.assertTrue(violations)
            self.assertTrue(any("allowlist_alignment" in v for v in violations), violations)

    def test_active_with_all_prerequisites_passes(self):
        """反例对照：前置齐备时 active 不被误拒（门禁不空转）。"""
        with tempfile.TemporaryDirectory() as d:
            root = _gate_tree(d, active=True)
            self.assertEqual(prompt_golive_gate.active_gate_violations(root), [])

    def test_missing_required_role_blocks_active(self):
        """反例：allowlist 缺必填角色（driver）⇒ 补齐判据不通过 ⇒ active 被拒。"""
        with tempfile.TemporaryDirectory() as d:
            root = _gate_tree(d, active=True)
            allow_path = root / "compiler" / "domains" / "design" / "role_read_allowlist.json"
            allow = json.loads(allow_path.read_text(encoding="utf-8"))
            allow["read_scopes"].pop("driver")
            allow_path.write_text(json.dumps(allow, ensure_ascii=False, indent=2), encoding="utf-8")
            result = prompt_golive_gate.domain_matrix(root, "design")
            self.assertEqual(result["matrix"]["allowlist_alignment"], "fail")
            self.assertIn("补齐失败", result["reasons"]["allowlist_alignment"])
            self.assertTrue(prompt_golive_gate.active_gate_violations(root))

    def test_structured_failure_interface_is_fail_closed(self):
        mod = _load_projection_module()
        self.assertEqual(mod.filter_visible_failures(
            [{"code": "E", "target": "REQ-1", "field": "f", "reason": "r"}]), tuple())


class CanaryWiringTests(unittest.TestCase):
    """R1/R2/R3 行为级 canary：K2 + rendered prompt + raw prompt 文件均不含隐藏标识符。"""

    def test_k2_and_rendered_prompt_hide_canary(self):
        mod = _load_projection_module()
        allow = _load_allow()["read_scopes"]["architect"]
        k2 = mod.project_prompt_context("architect", _canary_graph(), allow)
        for bad in ("CANARY_OPTION_TEXT", "CANARY_REC_TEXT", "OPTION-9"):
            self.assertNotIn(bad, k2)
        # render through kernel renderer
        mpath = ROOT / "compiler" / "domains" / "design" / "prompts" / "manifest.json"
        manifest = load_manifest(mpath)
        entry = manifest["scenarios"][0]
        kernel = load_kernel_manifest()
        block_texts = {"k1": kernel_block_text(kernel)}
        block_texts.update(load_template_blocks(mpath.parent, entry))
        result = render_prompt(entry=entry,
                               call_meta={"stage": "S1", "role": "architect", "instance": "default", "variant": "default", "run_id": "r", "attempt": 1},
                               k2=k2, k3=[], kernel=kernel, block_texts=block_texts)
        for bad in ("CANARY_OPTION_TEXT", "CANARY_REC_TEXT", "OPTION-9"):
            self.assertNotIn(bad, result.prompt)

    def test_k3_hidden_content_guard_drops_canary_item(self):
        """R3：K3 只含可见范围条目，且不可见内容不得借失败项进入 K3。"""
        mod = _load_projection_module()
        scope = mod.project_role_scope("architect", _canary_graph(),
                                       _load_allow()["read_scopes"]["architect"])
        items = [{"code": "E1", "target": "REQ-001", "field": "text", "reason": "见 CANARY_REC_TEXT"}]
        kept = mod.filter_failure_items(items, visible_targets=scope["visible_targets"],
                                        hidden_markers=scope["hidden_markers"])
        self.assertEqual(kept, tuple())
        # 范围外 target 一律不得进入 K3
        out_of_scope = [{"code": "E2", "target": "OPTION-9", "field": "text", "reason": "x"}]
        self.assertEqual(mod.filter_failure_items(out_of_scope, visible_targets=scope["visible_targets"]), tuple())

    def test_k3_filter_parity_with_kernel_reference(self):
        """域侧过滤与内核已签批实现同一不变量（parity）。"""
        mod = _load_projection_module()
        items = [
            {"code": "E1", "target": "REQ-001", "field": "text", "reason": "r"},
            {"code": "E2", "target": "OPTION-9", "field": "text", "reason": "r"},
        ]
        ours = list(mod.filter_visible_failures(items, visible_targets={"REQ-001"}))
        theirs = filter_structured_failures(items, visible_targets={"REQ-001"})
        self.assertEqual(ours, theirs)

    def test_runner_raw_snapshot_hides_canary(self):
        mod = _load_projection_module()
        allow = _load_allow()["read_scopes"]["architect"]
        k2 = mod.project_prompt_context("architect", _canary_graph(), allow)
        # design manifest has specifier scenario; use explicit pin of specifier/draft? easier use specifier allow but ensure canary hidden
        # better use specifier scenario which exists
        allow_spec = _load_allow()["read_scopes"]["specifier"]
        k2s = mod.project_prompt_context("specifier", _canary_graph(), allow_spec)
        with tempfile.TemporaryDirectory() as d:
            run_dir = pathlib.Path(d) / "r1"
            run_dir.mkdir()
            ledger = run_dir / "events.jsonl"
            prompt_call = PromptCall(domain="design", scenario_id="design-specifier-draft", stage="S1_SPEC_DRAFT",
                                     role="specifier", instance="default", variant="default", attempt=1, version=1,
                                     k2=k2s, k3=())
            # run() requires backend; use echo/llm-api not available. Instead call lower-level: _prepare_prompt + manual snapshot check via render
            from kernel.runner import _prepare_prompt
            result, src = _prepare_prompt(RunOptions(ledger_path=ledger, prompt=prompt_call, run_id="r1"))
            snapshot = run_dir / "raw" / "specifier-1.prompt.txt"
            self.assertTrue(snapshot.exists())
            raw = snapshot.read_text(encoding="utf-8")
            for bad in ("CANARY_OPTION_TEXT", "CANARY_REC_TEXT", "OPTION-9"):
                self.assertNotIn(bad, raw)
                self.assertNotIn(bad, result.prompt)
            self.assertEqual(src, "explicit_pin")


class LockfileHistoryGuardTests(unittest.TestCase):
    def test_no_history_lockfile_is_rejected(self):
        # R7: 无历史基线不得空通过（新建 lockfile 会踩中）
        lockfile_history_violations = _load_lockfile_history_violations()
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            subprocess.run(["git", "init"], cwd=d, check=True, capture_output=True)
            (root / "x.lock.json").write_text('{"schema":"prompt-domain-lock-v1","entries":{}}', encoding="utf-8")
            v = lockfile_history_violations(root, "x.lock.json")
            self.assertTrue(any("<uncommitted>" in x or "<no-history>" in x for x in v))

    def test_new_domain_lockfiles_have_history_baseline(self):
        # R7 覆盖面：新建的 plan/exec lockfile 同样受守卫约束
        lockfile_history_violations = _load_lockfile_history_violations()
        for rel in ("compiler/domains/plan/prompts/versions.lock.json",
                    "compiler/domains/exec/prompts/versions.lock.json"):
            self.assertEqual([], lockfile_history_violations(ROOT, rel))


if __name__ == "__main__":
    unittest.main()
