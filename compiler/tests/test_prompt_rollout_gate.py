import importlib.util
import json
import pathlib
import subprocess
import sys
import unittest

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
    load_manifest,
    resolve_scenario_for_call,
    runtime_manifest_paths,
    validate_lockfile,
)


def _load_allow():
    return json.loads(ALLOW.read_text(encoding="utf-8"))


def _load_projection_module():
    mod_path = ROOT / "workflow-transformer" / "design" / "prompt_projection.py"
    spec = importlib.util.spec_from_file_location("prompt_projection", mod_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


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


class GoLiveGateTests(unittest.TestCase):
    def test_design_go_live_matrix_d3_tier1(self):
        # D3: design prompt retry not enabled (no producer wired) => N/A for end-to-end, but interface exists.
        # We assert the interface exists (挡 1) and no active-by-default bypass.
        mod = _load_projection_module()
        items = mod.normalize_failure_items([{"code":"E","target":"REQ-1","field":"f","reason":"r"}])
        self.assertEqual(items[0]["code"], "E")
        out = mod.filter_visible_failures(items, visible_ids={"REQ-1"}, visible_types={"REQ"})
        self.assertEqual(len(out), 1)

    def test_r4_kernel_diff_evidence_placeholder(self):
        # R4 需要在执行记录中给出 base SHA + 双证据；本测试确保命令可执行。
        base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(ROOT), capture_output=True, text=True)
        self.assertEqual(base.returncode, 0)
        sha = base.stdout.strip()
        self.assertTrue(len(sha) >= 7)


if __name__ == "__main__":
    unittest.main()
