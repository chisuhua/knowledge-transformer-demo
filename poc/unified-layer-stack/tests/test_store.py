"""Task 2 · 最小 Store：7 目录合同 + 只增不改 + 视图投影 + put_if_absent 幂等。

对应 plan Task 2 / AC-9（目录精确集合、治理投影双夹具、RuleBinding 封闭性在 Task 5）。
"""
import pathlib
import shutil
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]  # poc/unified-layer-stack
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from unified_layer_poc.store import Store, StoreError  # noqa: E402

FIXED_CLOCK = "1970-01-01T00:00:00Z"
SRC1 = "sha256:" + "1" * 64
SRC2 = "sha256:" + "2" * 64


def claim(claim_id="c1", initial_status="asserted"):
    return {"claim_id": claim_id, "content_type": "verbatim", "provenance": "observed",
            "modality": "asserted", "hedge": False, "conditions": [], "initial_status": initial_status}


def gov(event_id, claim_id, type_):
    return {"event_id": event_id, "claim_id": claim_id, "type": type_, "operator": "human",
            "review_record": "rr-1", "scope": {"scope_id": "s1"}, "grounds": ["g1"]}


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp(prefix="uls-store-"))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.store = Store(self.root, clock=lambda: FIXED_CLOCK)

    def test_store_dirs_exactly_seven(self):
        self.assertEqual(sorted(p.name for p in self.root.iterdir()),
                         ["claims", "governance", "proposals", "sources", "turns", "world", "world_usage_log"])

    def test_governance_projection_advances_and_replay_stable(self):
        v1 = self.store.commit_turn(claims=[claim()], governance=[gov("e1", "c1", "verified")],
                                     source_snapshot_hash=SRC1)
        self.assertEqual(self.store.project_effective_status(v1)["c1"], "verified")
        v2 = self.store.commit_turn(claims=[], governance=[gov("e2", "c1", "withdrawn")],
                                     source_snapshot_hash=SRC2)
        self.assertEqual(self.store.project_effective_status(v2)["c1"], "withdrawn")
        # 固定视图不得读取未来治理事件 ⇒ 旧视图重放不变
        self.assertEqual(self.store.project_effective_status(v1)["c1"], "verified")
        self.assertNotEqual(v2, v1)

    def test_put_if_absent_is_idempotent(self):
        first = self.store.put_if_absent("world_usage_log", occurrence="occ-1", world_ref="world:x@1",
                                         uses=[{"purpose": "answer", "result": "cited"}],
                                         assessment_input_hash="sha256:ai", result_hash="sha256:rr")
        second = self.store.put_if_absent(
            "world_usage_log", occurrence="occ-1", world_ref="world:x@1",
            uses=[{"purpose": "answer", "result": "cited"}],
            assessment_input_hash="sha256:ai", result_hash="sha256:rr")
        self.assertTrue(first["created"])
        self.assertFalse(second["created"])
        self.assertEqual(first["usage_id"], second["usage_id"])
        self.assertEqual(len(self.store.usage_records()), 1)

    def test_claim_is_immutable(self):
        self.store.commit_turn(claims=[claim()], governance=[], source_snapshot_hash=SRC1)
        with self.assertRaises(StoreError):
            self.store.commit_turn(claims=[claim(initial_status="verified")], governance=[],
                                   source_snapshot_hash=SRC1)

    def test_same_content_rewrite_is_idempotent(self):
        self.store.commit_turn(claims=[claim()], governance=[], source_snapshot_hash=SRC1)
        # 同内容重复提交不报错（幂等），但 view_version 仍单调递增
        v2 = self.store.commit_turn(claims=[claim()], governance=[], source_snapshot_hash=SRC1)
        self.assertEqual(v2, 2)

    def test_clock_must_be_injected(self):
        with self.assertRaises(StoreError):
            Store(self.root, clock=None)

    def test_schema_rejects_unknown_field(self):
        bad = claim()
        bad["rogue"] = 1
        with self.assertRaises(StoreError):
            self.store.commit_turn(claims=[bad], governance=[], source_snapshot_hash=SRC1)

    def test_schema_rejects_model_operator(self):
        bad = gov("e9", "c1", "verified")
        bad["operator"] = "model"
        with self.assertRaises(StoreError):
            self.store.commit_turn(claims=[], governance=[bad], source_snapshot_hash=SRC1)


if __name__ == "__main__":
    unittest.main()
