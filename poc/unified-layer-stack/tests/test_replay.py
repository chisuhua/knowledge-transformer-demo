"""Task 12 · 确定性重放 + 幂等审计键 + 模式隔离（AC-10④⑦、UL6）。"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]  # poc/unified-layer-stack
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from unified_layer_poc.orchestrator import (  # noqa: E402
    envelope_without_telemetry_hash, mode_allowed_sources,
)
from unified_layer_poc.store import Store  # noqa: E402

SCRIPT = r"""
import json, sys
sys.path.insert(0, sys.argv[1])
from unified_layer_poc.bridge import build_bundle, build_bundle_view, build_report
from unified_layer_poc.canonical import sha256_ref
from unified_layer_poc.orchestrator import (
    next_occurrence_slot, envelope_without_telemetry_hash, usage_id,
)
from unified_layer_poc.store import Store

store_root = sys.argv[2]
occ = next_occurrence_slot(
    run_id="r1", attempt_index=0, stage="pre_gate", target_id="p1",
    proposition_id="p1", bundle_hash="sha256:" + "b" * 64,
    certificate_policy_hash="sha256:" + "c" * 64)
store = Store(store_root, clock=lambda: "1970-01-01T00:00:00Z")
receipt = store.put_if_absent(
    "world_usage_log", occurrence=occ, world_ref="w1",
    uses=[{"purpose": "answer", "result": "cited"}], assessment_input_hash="sha256:ai",
    result_hash="sha256:rr")
b = build_bundle(claims=[{"claim_id": "c1", "namespace": "kb"},
                         {"claim_id": "c2", "namespace": "world"}],
                 world_entries=[], rule_bindings=[], view_version=1, registry_version=1)
view_kb = build_bundle_view(b, allowed_namespaces=["kb"], role="evaluator", phase="pre_gate")
view_world = build_bundle_view(b, allowed_namespaces=["world"], role="evaluator", phase="pre_gate")
report = build_report(b, graph_hash="sha256:g", assessment_input_hashes=["sha256:ai"])
envelope = {
    "schema_version": "1", "run_id": "r1", "mode": "kb_constrained",
    "bundle_hash": b["bundle_hash"], "report_hash": report["report_hash"],
    "gate_decision": {"handoff_publishable": False, "per_choice": []},
    "telemetry": {"tokens": 123, "latency_ms": 4, "wall": "2026-12-24T00:00:00Z"},
}
usage_ids = [r["usage_id"] for r in store.usage_records()]
out = {
    "envelope_without_telemetry_hash": envelope_without_telemetry_hash(envelope),
    "gate_decision_hash": sha256_ref(json.dumps(envelope["gate_decision"], sort_keys=True,
        separators=(",", ":"), ensure_ascii=False).encode("utf-8")),
    "usage_id_set_hash": sha256_ref(json.dumps(sorted(usage_ids), sort_keys=True,
        separators=(",", ":"), ensure_ascii=False).encode("utf-8")),
    "usage_ids": usage_ids,
    "receipt_created": receipt["created"],
    "view_kb_claims": [c["claim_id"] for c in view_kb["claims"]],
    "view_world_claims": [c["claim_id"] for c in view_world["claims"]],
}
sys.stdout.write(json.dumps(out, sort_keys=True))
"""


class ReplayTest(unittest.TestCase):
    def setUp(self):
        self.store_root = pathlib.Path(tempfile.mkdtemp(prefix="uls-replay-"))
        self.addCleanup(shutil.rmtree, self.store_root, ignore_errors=True)

    def _run_in_subprocess(self, env_overrides):
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": tempfile.gettempdir(),
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONIOENCODING": "utf-8",
            "PYTHONPATH": "",
        }
        env.update(env_overrides)
        with tempfile.TemporaryDirectory(prefix="ulp-replay-cwd-") as cwd:
            proc = subprocess.run(
                [sys.executable, "-c", SCRIPT, str(ROOT), str(self.store_root)],
                cwd=cwd, env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def test_replay_identical_across_process_and_env(self):
        a = self._run_in_subprocess(
            {"PYTHONHASHSEED": "0", "TZ": "UTC", "LANG": "C", "LC_ALL": "C"})
        b = self._run_in_subprocess(
            {"PYTHONHASHSEED": "12345", "TZ": "Asia/Tokyo", "LANG": "C.UTF-8",
             "LC_ALL": "C.UTF-8"})
        self.assertEqual(a["envelope_without_telemetry_hash"],
                         b["envelope_without_telemetry_hash"])
        self.assertEqual(a["gate_decision_hash"], b["gate_decision_hash"])
        self.assertEqual(a["usage_id_set_hash"], b["usage_id_set_hash"])
        self.assertEqual(a["usage_ids"], b["usage_ids"])
        # 模式隔离：kb 视图只含 kb claim，world 视图只含 world claim
        self.assertEqual(a["view_kb_claims"], ["c1"])
        self.assertEqual(a["view_world_claims"], ["c2"])
        self.assertEqual(mode_allowed_sources("baseline"), [])
        self.assertEqual(mode_allowed_sources("world_assisted"), ["world"])

    def test_usage_idempotent_same_occurrence_same_world_ref(self):
        first = self._run_in_subprocess({"PYTHONHASHSEED": "1", "TZ": "UTC"})
        second = self._run_in_subprocess({"PYTHONHASHSEED": "2", "TZ": "Asia/Tokyo"})
        self.assertTrue(first["receipt_created"])
        self.assertFalse(second["receipt_created"])
        store = Store(self.store_root, clock=lambda: "1970-01-01T00:00:00Z")
        self.assertEqual(len(store.usage_records()), 1)   # 重放不增记录
        # telemetry 篡改不改确定性主体哈希
        env_a = {"gate_decision": {"allowed": True}, "telemetry": {"tokens": 1}}
        env_b = {"gate_decision": {"allowed": True}, "telemetry": {"tokens": 999}}
        self.assertEqual(envelope_without_telemetry_hash(env_a),
                         envelope_without_telemetry_hash(env_b))


if __name__ == "__main__":
    unittest.main()
