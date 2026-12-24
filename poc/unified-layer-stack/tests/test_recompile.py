"""Task 10 · 路线 C 有界重编译主环（D10：attempt 粒度 / 重入层级 / 指纹停机 / 三终态）。"""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]  # poc/unified-layer-stack
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from unified_layer_poc.recompile import (  # noqa: E402
    RecompileLoop, attempt_chain, classify_failures, diagnostic_draft_dir,
    failure_fingerprint, feedback_packet, next_reentry_layer,
)


def L4Failure(**over):
    f = {"layer": "L4", "failure_code": "rule_fail", "rule_id": "R-1",
         "target_path": "opt.modality", "target_design_ids": ["O-001"],
         "authorized_source_refs": ["c1", "c-secret"]}
    f.update(over)
    return f


def L5Failure(**over):
    f = {"layer": "L5", "failure_code": "proposition_not_lockable",
         "proposition_id": "p1", "target_path": "opt.modality",
         "authorized_source_refs": ["c1"]}
    f.update(over)
    return f


class RecompileTest(unittest.TestCase):
    def setUp(self):
        self.loop = RecompileLoop(max_candidate_attempts=3, run_root="/tmp/opencode/run-x")

    def failures_for(self, outcome):
        if outcome == "release":
            return []
        if outcome == "quarantine":
            return [{"layer": "L6", "stage": "staging",
                     "failure_code": "check_handoff_nonzero"}]
        return [L4Failure()]

    def test_prompt_retry_does_not_create_new_attempt(self):
        chain = self.loop.run(failures=[L5Failure()], role_retry=True)
        self.assertEqual(len(chain.attempts), 1)
        self.assertEqual(chain.attempts[0].role_retry_count, 1)
        # 诊断 author 独立预算默认 1，且沙箱在 run 外（绝不写回 official/）
        self.assertTrue(self.loop.request_diagnostic_author())
        self.assertFalse(self.loop.request_diagnostic_author())
        draft_dir = diagnostic_draft_dir(self.loop.run_root)
        self.assertNotIn("official", draft_dir.parts)

    def test_mixed_failure_reenters_l3(self):
        chain = self.loop.run(failures=[L4Failure(), L5Failure()])
        self.assertEqual(chain.reentry_layer, "L3")
        # 初始候选计入「连续两个」⇒ 同指纹第二个 attempt 即停
        self.assertEqual(chain.stop_reason, "repeated_failure_fingerprint")
        self.assertEqual(len(chain.attempts), 2)
        self.assertFalse(chain.reran_l4_precheck)
        # 指纹不含 candidate_hash：换图但卡同一约束仍同指纹
        self.assertEqual(failure_fingerprint([L4Failure()]), failure_fingerprint([L4Failure()]))

    def test_l5_only_reentry_reruns_l4_precheck(self):
        chain = self.loop.run(failures=[L5Failure()])
        self.assertEqual(chain.reentry_layer, "L5")
        self.assertTrue(chain.reran_l4_precheck)
        self.assertEqual(next_reentry_layer([L5Failure()]), "L5")
        self.assertEqual(next_reentry_layer([L4Failure()]), "L3")
        self.assertIsNone(next_reentry_layer([]))
        self.assertEqual(len(classify_failures([L4Failure(), L5Failure()])["l4"]), 1)

    def test_three_terminal_evidence_are_mutually_exclusive(self):
        for outcome, expected in (("draft", "draft/diagnostics.json"),
                                  ("release", "release/release-manifest.json"),
                                  ("quarantine", "quarantine/failed-staging-*/QUARANTINE.json")):
            with self.subTest(outcome=outcome):
                chain = self.loop.run(failures=self.failures_for(outcome))
                self.assertEqual(chain.terminal_evidence, expected)
                self.assertEqual(len(chain.terminal_evidence_paths), 1)
                self.assertEqual(chain.terminal_evidence_paths[0], expected)

        # ConstraintFeedback 5 键白名单；authorized_source_refs 必须是 BundleView 子集
        view = {"claims": [{"claim_id": "c1", "namespace": "kb"}],
                "world_entries": [], "rule_bindings": []}
        packet = feedback_packet([L4Failure()], view)
        self.assertEqual(set(packet), {
            "target_design_ids", "rule_or_proposition_refs", "failure_codes",
            "target_paths", "authorized_source_refs"})
        self.assertEqual(packet["authorized_source_refs"], ["c1"])  # c-secret 被滤掉
        # attempt 前向链：同记录同链哈希，改任一字段必变
        rec = {"attempt_id": "attempt-0", "design_candidate_hash": "sha256:" + "a" * 64,
               "parent_candidate_hash": "", "feedback_packet_hash": "sha256:" + "b" * 64,
               "unresolved_failure_fingerprints": [], "assess_result_hashes": [],
               "gate_decision_hash": "sha256:" + "c" * 64}
        first = attempt_chain([rec])["candidate_attempt_chain_hash"]
        self.assertEqual(first, attempt_chain([rec])["candidate_attempt_chain_hash"])
        self.assertNotEqual(first, attempt_chain([dict(rec, design_candidate_hash="x")])[
            "candidate_attempt_chain_hash"])


if __name__ == "__main__":
    unittest.main()
