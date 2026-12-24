"""Task 8 · 编排器三件事：D6/D9 occurrence 槽位、D8 冲突登记、AC-4 的 T=∅ 污染判定。"""
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]  # poc/unified-layer-stack
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from unified_layer_poc.orchestrator import (  # noqa: E402
    ConflictRegistry, next_occurrence_slot, pollution_verdict,
)


class OrchestratorTest(unittest.TestCase):
    """D6/D9 occurrence 槽位、D8 冲突登记、AC-4 的 T=∅ 污染判定。"""

    def test_occurrence_id_is_deterministic_and_input_sensitive(self):
        base = dict(run_id="r1", attempt_index=0, stage="pre_gate", target_id="c1",
                    proposition_id="p1", bundle_hash="sha256:" + "a" * 64,
                    certificate_policy_hash="sha256:" + "b" * 64)
        a = next_occurrence_slot(**base)
        self.assertEqual(a, next_occurrence_slot(**dict(base)))          # 同输入同槽位
        self.assertEqual(len(a), 32)
        self.assertNotEqual(a, next_occurrence_slot(**dict(base, stage="post_materialization")))
        # D9 修正：策略不同 ⇒ occurrence 不同 ⇒ usage_id 不同
        self.assertNotEqual(
            a, next_occurrence_slot(**dict(base, certificate_policy_hash="sha256:" + "c" * 64)))
        with self.assertRaises(Exception):
            next_occurrence_slot(**dict(base, stage="bogus"))

    def test_conflict_registry_expands_targets_at_registration_time(self):
        reg = ConflictRegistry()
        reg.register(conflict_id="wc-1", world_ref="W-x", target_claim_ids=["c9"])
        self.assertEqual(reg.targets("wc-1"), ["c9"])
        self.assertTrue(reg.hits("c9"))
        self.assertFalse(reg.hits("c1"))

        # D8：登记时沿支持前提闭包展开（p2 -> p1 -> c9），运行期只判成员
        graph = {"nodes": [
            {"id": "c9"}, {"id": "c1"},
            {"id": "p1", "premises": ["c9"]},
            {"id": "p2", "premises": ["p1"]},
        ]}
        reg.register(conflict_id="wc-2", world_ref="W-y",
                     target_claim_ids=["c9"], graph=graph)
        self.assertEqual(reg.targets("wc-2"), ["c9", "p1", "p2"])
        self.assertTrue(reg.hits("p2"))
        self.assertFalse(reg.hits("c1"))

    def test_pollution_empty_branch(self):
        v = pollution_verdict(generated=set(), written=set(), read=set(), injected=set())
        self.assertEqual(v["T"], [])
        self.assertEqual(v["branch_kind"], "clean")
        self.assertFalse(v["contains_unreviewed_proposal"])
        json.dumps(v)  # 可 JSON 序列化（落盘 POLLUTION matrix）

    def test_pollution_generated_but_never_read_is_still_dirty(self):
        # 反例①：写了 proposal 但零读取零注入 ⇒ 仍 T≠∅
        h = "sha256:" + "1" * 64
        v = pollution_verdict(generated={h}, written={h}, read=set(), injected=set())
        self.assertNotEqual(v["T"], [])
        self.assertIn(h, v["T"])
        self.assertEqual(v["branch_kind"], "hypothesis_draft")
        self.assertTrue(v["contains_unreviewed_proposal"])

    def test_pollution_injection_only_is_dirty(self):
        # 反例②：零生成/零写/零读但 prompt 注入 ⇒ 仍 T≠∅（漏 injected 维度会误判干净）
        h = "sha256:" + "2" * 64
        v = pollution_verdict(generated=set(), written=set(), read=set(), injected={h})
        self.assertNotEqual(v["T"], [])
        self.assertEqual(v["T"], [h])
        self.assertEqual(v["branch_kind"], "hypothesis_draft")
        self.assertTrue(v["contains_unreviewed_proposal"])


if __name__ == "__main__":
    unittest.main()
