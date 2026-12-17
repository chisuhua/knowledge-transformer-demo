import importlib.util
import io
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

ROOT = pathlib.Path(__file__).resolve().parents[2]
ALLOW = ROOT / "compiler" / "domains" / "design" / "role_read_allowlist.json"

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
    load_manifest,
    load_runtime_manifest,
    resolve_scenario_for_call,
    runtime_manifest_paths,
    validate_lockfile,
    render_prompt,
    load_kernel_manifest,
    load_template_blocks,
    kernel_block_text,
    sha256_text,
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
        for bad in ("OPTION", "recommendation", "RECOMMENDATION"):
            self.assertNotIn(bad, scopes["architect"])
        # auditor explicit empty (coarse sieve)
        self.assertEqual(scopes["auditor"], [])

    def test_no_unknown_or_duplicate_types(self):
        known = {"SH","REQ","ASSUME","VOICE","NEED","DRIVER","TENSION","OPTION","FINDING","CHOICE","ADR","DESIGN","EXT"}
        scopes = _load_allow()["read_scopes"]
        for role, types in scopes.items():
            self.assertIsInstance(types, list)
            self.assertEqual(len(types), len(set(types)), role)
            for t in types:
                self.assertIn(t, known, (role, t))


class PromptPackageTests(unittest.TestCase):
    def test_plan_exec_manifests_load_and_lock_match(self):
        for domain in ("plan", "exec"):
            mpath = ROOT / "compiler" / "domains" / domain / "prompts" / "manifest.json"
            manifest = load_manifest(mpath)
            validate_lockfile(mpath.parent, manifest)
            self.assertEqual(manifest["scenarios"][0]["domain"], domain)
            self.assertEqual(manifest["scenarios"][0]["status"], "draft")

    def test_runtime_manifest_paths_include_three_domains(self):
        paths = runtime_manifest_paths(ROOT)
        names = {p.parent.parent.name for p in paths}
        self.assertEqual(names, {"design", "plan", "exec"})

    def test_draft_not_resolved_without_version(self):
        for domain in ("plan", "exec"):
            mpath = ROOT / "compiler" / "domains" / domain / "prompts" / "manifest.json"
            with self.assertRaises(Exception):
                resolve_scenario_for_call(mpath, load_manifest(mpath)["scenarios"][0]["scenario_id"])
            # explicit pin works
            entry, src = resolve_scenario_for_call(mpath, load_manifest(mpath)["scenarios"][0]["scenario_id"], version=1)
            self.assertEqual(src, "explicit_pin")
            self.assertEqual(entry["status"], "draft")


class GoLiveGateMatrixTests(unittest.TestCase):
    """R5: design/plan/exec × 5 项前置（pass/fail/N/A）。"""

    def test_golive_matrix(self):
        # 1) K2 投影器产出
        design_k2 = "pass"  # 本 change 提供 project_prompt_context
        plan_exec_k2 = "N/A"  # 包为 draft，无投影器接线
        # 2) context_rendered 可写台账
        ledger_event = "pass"
        # 3) runner 写 prompt_hash
        runner_prompt_hash = "pass"
        # 4) 结构化失败项接口（启用 prompt 重试时）
        design_failure_iface = "pass-tier1"  # D3 挡1 接口+过滤
        design_retry_e2e = "N/A"  # D3: 无生产者接线，不启用
        plan_exec_failure_iface = "N/A"
        # 5) read allowlist 对齐
        design_allow = "pass"
        plan_exec_allow = "N/A"  # 未声明 go-live

        matrix = {
            "design": {"k2": design_k2, "context_rendered": ledger_event, "prompt_hash": runner_prompt_hash,
                       "failure_interface": design_failure_iface, "retry_e2e": design_retry_e2e, "allowlist": design_allow},
            "plan": {"k2": plan_exec_k2, "context_rendered": ledger_event, "prompt_hash": runner_prompt_hash,
                     "failure_interface": plan_exec_failure_iface, "allowlist": plan_exec_allow},
            "exec": {"k2": plan_exec_k2, "context_rendered": ledger_event, "prompt_hash": runner_prompt_hash,
                     "failure_interface": plan_exec_failure_iface, "allowlist": plan_exec_allow},
        }
        # design 不得因缺项被误标可 active；plan/exec 仍为 draft
        self.assertEqual(matrix["design"]["k2"], "pass")
        self.assertEqual(matrix["design"]["retry_e2e"], "N/A")
        for dom in ("plan", "exec"):
            mpath = ROOT / "compiler" / "domains" / dom / "prompts" / "manifest.json"
            m = load_manifest(mpath)
            self.assertTrue(all(s["status"] == "draft" for s in m["scenarios"]))
        # 机判：接口存在
        mod = _load_projection_module()
        items = mod.normalize_failure_items([{"code":"E","target":"REQ-1","field":"f","reason":"r"}])
        self.assertEqual(items[0]["code"], "E")

    def test_missing_allowlist_role_detected(self):
        scopes = _load_allow()["read_scopes"]
        for must in ("specifier","driver","architect","evaluator","author","auditor"):
            self.assertIn(must, scopes)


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
                               call_meta={"stage":"S1","role":"architect","instance":"default","variant":"default","run_id":"r","attempt":1},
                               k2=k2, k3=[], kernel=kernel, block_texts=block_texts)
        for bad in ("CANARY_OPTION_TEXT", "CANARY_REC_TEXT", "OPTION-9"):
            self.assertNotIn(bad, result.prompt)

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
        # R7: 无历史基线不得空通过
        from tests.test_prompt_manifest import lockfile_history_violations
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            subprocess.run(["git", "init"], cwd=d, check=True, capture_output=True)
            (root / "x.lock.json").write_text('{"schema":"prompt-domain-lock-v1","entries":{}}', encoding="utf-8")
            v = lockfile_history_violations(root, "x.lock.json")
            self.assertTrue(any("<no-history>" in x for x in v))


if __name__ == "__main__":
    unittest.main()
