"""核侧状态机契约（A14/AC14）。"""
import importlib.util
import json
import pathlib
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

from kernel.ledger import Ledger  # noqa: E402
from kernel.gate_machine import GateMachine  # noqa: E402


class GateMachineTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.tmp.name) / "events.jsonl"
        self.ledger = Ledger(self.path, "run-1")
        self.m = GateMachine(self.ledger)

    def tearDown(self):
        self.tmp.cleanup()

    def test_rev_increments_and_payload_fields(self):
        row = self.m.decide("G2", payload={"snapshot_hash": "s1", "covers": ["C-1"]})
        self.assertEqual(row["payload"]["rev"], 1)
        self.assertEqual(row["payload"]["snapshot_hash"], "s1")
        row2 = self.m.decide("G2", payload={})
        self.assertEqual(row2["payload"]["rev"], 2)

    def test_same_rev_duplicate_rejected(self):
        self.m.decide("G2", rev=1, payload={})
        with self.assertRaises(ValueError):
            self.m.decide("G2", rev=1, payload={})

    def test_two_rejections_block(self):
        self.m.decide("G2", outcome="reject", payload={})
        row = self.m.decide("G2", outcome="reject", payload={})
        self.assertEqual(row["payload"]["status"], "BLOCKED")
        self.assertTrue(self.m.is_blocked())

    def test_two_unconfirmed_block(self):
        self.m.decide("G2", outcome="unconfirmed", payload={})
        row = self.m.decide("G2", outcome="unconfirmed", payload={})
        self.assertEqual(row["payload"]["status"], "BLOCKED")

    def test_all_violated_blocks(self):
        row = self.m.decide("G2", outcome="all_violated", payload={})
        self.assertEqual(row["payload"]["status"], "BLOCKED")

    def test_reset_for_g1(self):
        self.m.decide("G2", outcome="reject", payload={})
        self.m.reset_for_g1()
        self.assertEqual(self.m.counts(), {"rejections": 0, "unconfirmed": 0})
        m2 = GateMachine(Ledger(self.path, "run-1"))
        self.assertEqual(m2.counts(), {"rejections": 0, "unconfirmed": 0})

    def test_blocked_is_idempotent(self):
        self.m.decide("G2", outcome="reject", payload={})
        self.m.decide("G2", outcome="reject", payload={})
        n = len(self.ledger.events())
        with self.assertRaises(ValueError):
            self.m.decide("G2", payload={})
        self.assertEqual(len(self.ledger.events()), n)

    def test_event_names_and_helpers(self):
        self.m.record_stale_cleared("O-1")
        self.m.record_status_set("A-1", "accepted")
        names = [e["event"] for e in self.ledger.events()]
        self.assertEqual(names, ["stale_cleared", "status_set"])

    def test_record_snapshot_reanchored(self):
        row = self.m.record_snapshot_reanchored("G1", 1, "sha256:s1", "sha256:e3")
        self.assertEqual("snapshot_reanchored", row["event"])
        self.assertEqual({"gate": "G1", "rev": 1, "snapshot_hash": "sha256:s1",
                          "expected_hash": "sha256:e3",
                          "reason": "graph_hash_changed"}, row["payload"])
        names = [e["event"] for e in self.ledger.events()]
        self.assertIn("snapshot_reanchored", names)
        # 重锚不改变 rev / 计数（重放仍可复现）
        m2 = GateMachine(Ledger(self.path, "run-1"))
        self.assertEqual(1, m2.next_rev("G1"))

    def test_state_replayed_from_ledger(self):
        self.m.decide("G2", outcome="reject", payload={})
        m2 = GateMachine(Ledger(self.path, "run-1"))
        self.assertEqual(m2.counts()["rejections"], 1)


if __name__ == "__main__":
    unittest.main()
