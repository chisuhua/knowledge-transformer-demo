"""Task 3 · 快照冻结与纯函数 `assess` 骨架：双叶、AND/OR 隔离、策略作为输入、封闭 DTO。

对应 plan Task 3 / design.md §D1、§D3、§D5、§5.1、§5.3。
"""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]  # poc/unified-layer-stack
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jsonschema import Draft202012Validator  # noqa: E402

from unified_layer_poc.assess import (  # noqa: E402
    StructuredInputError, assess, assess_result_schema, snapshot_content_hash,
)
from unified_layer_poc.canonical import canonical_json, sha256_ref  # noqa: E402

EVALUATOR_VERSION = "poc-assess/0.1"


def make_snapshot(nodes, support_edges, claims, world, rules=None, compiled=("c1",), conflicts=(),
                 attacks=()):
    edges = list(support_edges) + list(attacks)
    snap = {
        "compiled_target_ids": list(compiled),
        "arguments_graph": {"nodes": nodes, "support_edges": edges},
        "claims_projection": claims,
        "world_registry_projection": world,
        "rules_projection": rules or {},
        "unresolved_world_conflicts": list(conflicts),
        "evaluator_version": EVALUATOR_VERSION,
        "scope": {"namespace": "kb"},
        "visible_namespaces": ["kb"],
    }
    snap["frozen_snapshot_hash"] = snapshot_content_hash(snap)
    return snap


def claim_node(claim_id, premises=()):
    return {"id": claim_id, "type": "claim", "premises": list(premises)}


def world_node(world_ref):
    return {"id": world_ref, "type": "external_premise", "premises": []}


def claim_record(status="verified"):
    return {"content_type": "verbatim", "provenance": "observed", "effective_status": status,
            "source_hash": "sha256:" + "a" * 64, "anchor": "p1", "quote": "q"}


def world_record(tier="W1", status="active", valid_until="2099-01-01T00:00:00Z", review="rr-1"):
    return {"status": status, "world_tier": tier, "review_record": review,
            "valid_until": valid_until, "as_of": "2020-01-01T00:00:00Z",
            "registry_version": 3, "source_ref": "src-1"}


CTX = {"view_version": 5, "registry_version": 3, "evaluation_time": "2026-01-01T00:00:00Z",
       "timezone": "UTC", "visible_context_hash": "sha256:" + "b" * 64,
       "certificate_policy": {"allow_external": True, "allow_world_only": False,
                              "min_document_leaf_count": 1, "require_all_document_leaves_verified": False,
                              "allowed_grades": ["closed", "supported"]},
       "proposition_policy_ref": "prop:c1"}


class AssessSkeletonTest(unittest.TestCase):
    def setUp(self):
        self.snapshot = make_snapshot(
            nodes={"c1": claim_node("c1"), "w1@1": world_node("w1@1")},
            support_edges=[{"from": "w1@1", "to": "c1", "type": "supports"}],
            claims={"c1": claim_record()},
            world={"w1@1": world_record()})

    def test_pure_function_no_io(self):
        before = canonical_json(self.snapshot)
        a = assess(target_id="c1", frozen_snapshot=self.snapshot, context=CTX)
        b = assess(target_id="c1", frozen_snapshot=self.snapshot, context=CTX)
        self.assertEqual(a, b)
        self.assertEqual(canonical_json(self.snapshot), before)  # 不写不改输入

    def test_output_keys_are_exactly_ten(self):
        result = assess(target_id="c1", frozen_snapshot=self.snapshot, context=CTX)
        self.assertEqual(sorted(result), sorted([
            "availability", "grade", "gaps", "citations", "world_citations",
            "selected_base_certificate", "conflict_witnesses",
            "unresolved_rebuttal_count", "unresolved_world_conflict_count", "trace"]))

    def test_certificate_policy_is_input_not_global(self):
        ctx2 = dict(CTX, certificate_policy=dict(CTX["certificate_policy"], allow_external=False))
        a = assess(target_id="c1", frozen_snapshot=self.snapshot, context=CTX)
        b = assess(target_id="c1", frozen_snapshot=self.snapshot, context=ctx2)
        self.assertNotEqual(a["trace"]["assessment_input_hash"], b["trace"]["assessment_input_hash"])

    def test_trace_carries_strategy_fingerprint(self):
        result = assess(target_id="c1", frozen_snapshot=self.snapshot, context=CTX)
        for key in ("assessment_input_hash", "proposition_policy_ref", "canonical_certificate_hash",
                    "applied_caps", "path_trace", "attack_trace", "conflict_index_hit",
                    "uncomputed_fields", "required_premises"):
            self.assertIn(key, result["trace"])

    def test_not_compiled_when_target_absent(self):
        result = assess(target_id="cX", frozen_snapshot=self.snapshot, context=CTX)
        self.assertEqual(result["availability"], "not_compiled")
        self.assertIsNone(result["grade"])
        self.assertTrue(any(g["type"] == "not_compiled" for g in result["gaps"]))

    def test_expired_premise_is_kept_in_required_premises(self):
        snap = make_snapshot(
            nodes={"c1": claim_node("c1"), "w1@1": world_node("w1@1")},
            support_edges=[{"from": "w1@1", "to": "c1", "type": "supports"}],
            claims={"c1": claim_record()},
            world={"w1@1": world_record(valid_until="2020-01-01T00:00:00Z")})
        result = assess(target_id="c1", frozen_snapshot=snap, context=CTX)
        self.assertIn("w1@1", [p["node_id"] for p in result["trace"]["required_premises"]])
        self.assertTrue(any(g["type"] == "invalid_premise" for g in result["gaps"]))

    def test_snapshot_hash_mismatch_is_structured_error(self):
        bad = dict(self.snapshot, frozen_snapshot_hash="sha256:" + "0" * 64)
        with self.assertRaises(StructuredInputError) as cm:
            assess(target_id="c1", frozen_snapshot=bad, context=CTX)
        self.assertEqual(cm.exception.code, "snapshot_hash_mismatch")

    def test_missing_context_field_is_structured_error(self):
        ctx = dict(CTX)
        ctx.pop("certificate_policy")
        with self.assertRaises(StructuredInputError) as cm:
            assess(target_id="c1", frozen_snapshot=self.snapshot, context=ctx)
        self.assertEqual(cm.exception.code, "context_incomplete")


if __name__ == "__main__":
    unittest.main()

class AttackAggregationTest(unittest.TestCase):
    """四分支攻击聚合 + 冲突索引门禁输入（design.md D5/D8、ADR-003 §二.7）。"""

    CTX = CTX

    def _snap(self, *, attacker_base=None, attacker_has_path=True, conflict_index=()):
        """目标 c1 由 verified 文档叶 d1 支撑（base=closed）；可选挂一个攻击者。"""
        nodes = {"c1": claim_node("c1"), "d1": claim_node("d1")}
        edges = [{"from": "d1", "to": "c1", "type": "supports"}]
        claims = {"d1": claim_record("verified")}
        world = {}
        attacks = []
        if attacker_base is not None:
            nodes["a1"] = claim_node("a1")
            claims["a1"] = claim_record(attacker_base)
            if not attacker_has_path:
                # 攻击者自身无完整支持路径 ⇒ 其 pre-attack base = open
                nodes["a1"] = claim_node("a1", premises=("expired@1",))
                nodes["expired@1"] = world_node("expired@1")
                world["expired@1"] = world_record(valid_until="2020-01-01T00:00:00Z")
                claims.pop("a1", None)
            attacks.append({"from": "a1", "to": "c1", "type": "attacks", "resolved": False})
        return make_snapshot(nodes, edges, claims, world, conflicts=conflict_index, attacks=attacks)

    def _grade(self, snapshot):
        return assess(target_id="c1", frozen_snapshot=snapshot, context=self.CTX)

    def test_branch_no_attack_keeps_base(self):
        # 分支②：攻击集为空 ⇒ 不降级（closed 保持 closed）
        self.assertEqual(self._grade(self._snap())["grade"], "closed")

    def test_branch_weak_attack_downgrades_one(self):
        # 分支④：弱攻击（supported < closed）合计只降一级
        r = self._grade(self._snap(attacker_base="asserted"))
        self.assertEqual(r["grade"], "supported")
        self.assertEqual(r["unresolved_rebuttal_count"], 1)

    def test_branch_strong_attack_is_conflicted(self):
        # 分支③：强度 ≥ base_support ⇒ conflicted（旁路档位）
        r = self._grade(self._snap(attacker_base="verified"))
        self.assertEqual(r["grade"], "conflicted")
        self.assertEqual(r["unresolved_rebuttal_count"], 1)
        self.assertTrue(r["conflict_witnesses"])

    def test_branch_open_base_skips_comparison(self):
        # 分支①：base_support=open ⇒ 跳过强弱比较，保持 open（不得 conflicted）
        snap = self._snap(attacker_base="asserted", attacker_has_path=False)
        # 让目标自身也无完整支持路径 ⇒ base_support=open
        snap = make_snapshot(
            nodes={"c1": claim_node("c1"), "w1@1": world_node("w1@1"), "a1": claim_node("a1"),
                   "expired@1": world_node("expired@1")},
            support_edges=[{"from": "w1@1", "to": "c1", "type": "supports"}],
            claims={}, world={"w1@1": world_record(valid_until="2020-01-01T00:00:00Z"),
                              "expired@1": world_record(valid_until="2020-01-01T00:00:00Z")},
            attacks=[{"from": "a1", "to": "c1", "type": "attacks", "resolved": False}])
        r = self._grade(snap)
        self.assertEqual(r["grade"], "open")
        self.assertEqual(r["unresolved_rebuttal_count"], 1)
        self.assertEqual(r["unresolved_world_conflict_count"], 0)
        self.assertIn("unresolved_world_conflict_count", r["trace"]["uncomputed_fields"])

    def test_conflict_index_hit_raises_structured_error(self):
        conflict = {"conflict_id": "cf-1", "world_ref": "world:x@1",
                    "target_proposition_ids": ["c1"], "registry_version": 3,
                    "detected_by": "l5", "review_status": "pending_review"}
        with self.assertRaises(StructuredInputError) as cm:
            self._grade(self._snap(conflict_index=[conflict]))
        self.assertEqual(cm.exception.code, "unsupported_conflict_type")
        self.assertEqual(cm.exception.payload["conflict_id"], "cf-1")

    def test_conflict_index_for_other_target_is_ignored(self):
        conflict = {"conflict_id": "cf-2", "world_ref": "world:x@1",
                    "target_proposition_ids": ["cOther"], "registry_version": 3,
                    "detected_by": "l5", "review_status": "pending_review"}
        self.assertEqual(self._grade(self._snap(conflict_index=[conflict]))["grade"], "closed")

    def test_attack_on_intermediate_node_is_rejected(self):
        # ADR-003 §二.7：挂在中间节点上的攻击 ⇒ unsupported_attack_target（不静默忽略）
        snap = make_snapshot(
            nodes={"c1": claim_node("c1"), "d1": claim_node("d1"), "a1": claim_node("a1")},
            support_edges=[{"from": "d1", "to": "c1", "type": "supports"}],
            claims={"d1": claim_record("verified"), "a1": claim_record("verified")},
            world={},
            attacks=[{"from": "a1", "to": "d1", "type": "attacks", "resolved": False}])
        with self.assertRaises(StructuredInputError) as cm:
            self._grade(snap)
        self.assertEqual(cm.exception.code, "unsupported_attack_target")



class CertificateSelectionTest(unittest.TestCase):
    """ADR-003 §二.3 步骤 6：策略过滤 + 全序键唯一选择；以及 cap gap 与确定性。"""

    CTX = CTX

    def _two_equal_paths(self, order=("d1", "d2")):
        nodes = {"c1": claim_node("c1"), "d1": claim_node("d1"), "d2": claim_node("d2")}
        edges = [{"from": n, "to": "c1", "type": "supports"} for n in order]
        claims = {"d1": claim_record("verified"), "d2": claim_record("verified")}
        return make_snapshot(nodes, edges, claims, {})

    def test_order_independence_byte_identical(self):
        # AC-6：打乱节点/边声明顺序 ⇒ grade/证书/gaps/trace 字节一致
        a = assess(target_id="c1", frozen_snapshot=self._two_equal_paths(("d1", "d2")), context=self.CTX)
        b = assess(target_id="c1", frozen_snapshot=self._two_equal_paths(("d2", "d1")), context=self.CTX)
        self.assertEqual(canonical_json(a), canonical_json(b))

    def test_snapshot_hash_is_order_insensitive_but_content_sensitive(self):
        # 规范化边界：打乱边顺序 = 同一逻辑图 ⇒ 同一内容哈希；改内容 ⇒ 哈希必须变
        self.assertEqual(snapshot_content_hash(self._two_equal_paths(("d1", "d2"))),
                         snapshot_content_hash(self._two_equal_paths(("d2", "d1"))))
        tampered = self._two_equal_paths()
        tampered["arguments_graph"]["support_edges"][0]["type"] = "attacks"
        self.assertNotEqual(snapshot_content_hash(tampered),
                            snapshot_content_hash(self._two_equal_paths()))

    def test_certificate_policy_filters_ineligible_path(self):
        # require_all_document_leaves_verified ⇒ asserted-only 路径不合格 ⇒ 无合格 top-base 路径
        nodes = {"c1": claim_node("c1"), "d1": claim_node("d1")}
        edges = [{"from": "d1", "to": "c1", "type": "supports"}]
        snap = make_snapshot(nodes, edges, {"d1": claim_record("asserted")}, {})
        ctx = dict(self.CTX, certificate_policy=dict(CTX["certificate_policy"],
                                                      require_all_document_leaves_verified=True))
        r = assess(target_id="c1", frozen_snapshot=snap, context=ctx)
        self.assertIsNone(r["selected_base_certificate"])
        self.assertTrue(any(g["type"] == "no_policy_eligible_certificate" for g in r["gaps"]))

    def test_min_document_leaf_count_filters(self):
        nodes = {"c1": claim_node("c1"), "d1": claim_node("d1")}
        edges = [{"from": "d1", "to": "c1", "type": "supports"}]
        snap = make_snapshot(nodes, edges, {"d1": claim_record("verified")}, {})
        ctx = dict(self.CTX, certificate_policy=dict(CTX["certificate_policy"], min_document_leaf_count=2))
        r = assess(target_id="c1", frozen_snapshot=snap, context=ctx)
        self.assertIsNone(r["selected_base_certificate"])

    def test_allow_external_false_rejects_world_only_path(self):
        nodes = {"c1": claim_node("c1"), "w1@1": world_node("w1@1")}
        edges = [{"from": "w1@1", "to": "c1", "type": "supports"}]
        snap = make_snapshot(nodes, edges, {}, {"w1@1": world_record()})
        ctx = dict(self.CTX, certificate_policy=dict(CTX["certificate_policy"], allow_external=False))
        r = assess(target_id="c1", frozen_snapshot=snap, context=ctx)
        self.assertIsNone(r["selected_base_certificate"])
        self.assertTrue(any(g["type"] == "no_policy_eligible_certificate" for g in r["gaps"]))

    def test_cap_gaps_are_produced(self):
        # asserted 文档叶 ⇒ evidence_asserted；外部前提 ⇒ external_premise_cap（两者在同一条 AND 路径上）
        nodes = {"c1": claim_node("c1", premises=("d1", "w1@1")),
                 "d1": claim_node("d1"), "w1@1": world_node("w1@1")}
        edges = [{"from": "d1", "to": "c1", "type": "supports"},
                 {"from": "w1@1", "to": "c1", "type": "supports"}]
        snap = make_snapshot(nodes, edges, {"d1": claim_record("asserted")}, {"w1@1": world_record("W3")})
        r = assess(target_id="c1", frozen_snapshot=snap, context=self.CTX)
        types = {g["type"] for g in r["gaps"]}
        self.assertIn("evidence_asserted", types)
        self.assertIn("external_premise_cap", types)

    def test_cycle_is_reported_and_not_self_boosting(self):
        nodes = {"c1": claim_node("c1"), "x1": claim_node("x1", premises=("c1",))}
        edges = [{"from": "x1", "to": "c1", "type": "supports"}]
        snap = make_snapshot(nodes, edges, {"c1": claim_record("verified")}, {})
        r = assess(target_id="c1", frozen_snapshot=snap, context=self.CTX)
        self.assertEqual(r["grade"], "open")
        self.assertTrue(any(g["type"] == "circular_support" for g in r["gaps"]))
        self.assertIsNone(r["selected_base_certificate"])

    def test_result_validates_against_closed_schema(self):
        r = assess(target_id="c1", frozen_snapshot=self._two_equal_paths(), context=self.CTX)
        errors = list(Draft202012Validator(assess_result_schema()).iter_errors(r))
        self.assertEqual([e.message for e in errors], [])



if __name__ == "__main__":
    unittest.main()
