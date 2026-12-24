"""Task 6 · sidecar 桥接：Bundle / BundleView / Report 哈希绑定与封闭 schema（D7）。"""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]  # poc/unified-layer-stack
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from unified_layer_poc.bridge import (  # noqa: E402
    BridgeSchemaError, build_bundle, build_bundle_view, build_report,
    validate_bundle, validate_bundle_view, validate_report,
)
from unified_layer_poc.canonical import canonical_json, sha256_ref  # noqa: E402

SRC_HASH = "sha256:" + "a" * 64


def binding(rule_id, source_ref):
    return {
        "rule_id": rule_id, "rule_version": "v1", "binding_status": "registered",
        "source_ref": source_ref,
        "target_path": "opt.modality", "operator": "exact_string_equals",
        "selector": "scalar", "expected": "asserted", "scope": {"conditions": []},
        "mandatory": True, "required_support": None, "on_unknown": "block",
    }


class BridgeTest(unittest.TestCase):
    def setUp(self):
        self.claims = [
            {"claim_id": "c1", "namespace": "kb/a", "modality": "asserted"},
            {"claim_id": "c2", "namespace": "kb/b", "modality": "hedged"},
        ]
        self.world_entries = [{"world_ref": "w1", "namespace": "world", "world_tier": "W1"}]
        self.rule_bindings = [
            binding("R-1", {"claim_id": "c1", "source_hash": SRC_HASH, "anchor": "p1", "quote": "q"}),
            binding("R-2", {"claim_id": "c2", "source_hash": SRC_HASH, "anchor": "p2", "quote": "q"}),
            binding("R-3", {"world_ref": "w1", "source_hash": SRC_HASH, "anchor": "w1", "quote": "q"}),
        ]
        self.bundle = build_bundle(
            claims=self.claims,
            world_entries=self.world_entries,
            rule_bindings=self.rule_bindings,
            view_version=3,
            registry_version=2,
            source_snapshot_hash="sha256:" + "1" * 64,
            world_snapshot_hash="sha256:" + "2" * 64,
        )

    def test_report_binds_bundle_and_assessment_hashes(self):
        rep = build_report(bundle=self.bundle, graph_hash="sha256:g",
                           assessment_input_hashes=["sha256:h1"])
        self.assertEqual(rep["bundle_hash"], self.bundle["bundle_hash"])
        self.assertEqual(rep["graph_hash"], "sha256:g")
        self.assertEqual(rep["assessment_input_hash"], ["sha256:h1"])
        self.assertNotIn("visible_context_hash", rep)     # 不绑定（D7）
        self.assertNotIn("telemetry", rep)
        body = {k: v for k, v in rep.items() if k != "report_hash"}
        self.assertEqual(rep["report_hash"], sha256_ref(canonical_json(body)))

    def test_bundle_view_filters_visibility_and_binds_hashes(self):
        view = build_bundle_view(self.bundle, allowed_namespaces=["kb/a"],
                                 role="evaluator", phase="pre_gate")
        self.assertEqual([c["claim_id"] for c in view["claims"]], ["c1"])
        self.assertEqual([b["rule_id"] for b in view["rule_bindings"]], ["R-1"])
        self.assertEqual(view["world_entries"], [])
        self.assertEqual(view["bundle_hash"], self.bundle["bundle_hash"])
        self.assertEqual(view["allowed_namespaces_hash"], sha256_ref(canonical_json(["kb/a"])))
        self.assertEqual(view["role"], "evaluator")
        self.assertEqual(view["phase"], "pre_gate")
        body = {k: v for k, v in view.items() if k != "view_hash"}
        self.assertEqual(view["view_hash"], sha256_ref(canonical_json(body)))

        other = build_bundle_view(self.bundle, allowed_namespaces=["kb/b", "world"],
                                  role="evaluator", phase="pre_gate")
        self.assertEqual({c["claim_id"] for c in other["claims"]}, {"c2"})
        self.assertEqual([w["world_ref"] for w in other["world_entries"]], ["w1"])
        self.assertEqual({b["rule_id"] for b in other["rule_bindings"]}, {"R-2", "R-3"})
        self.assertNotEqual(other["allowed_namespaces_hash"], view["allowed_namespaces_hash"])
        self.assertNotEqual(other["view_hash"], view["view_hash"])

        # 缺 namespace ⇒ 不可见（fail-closed）
        anonymous = build_bundle(
            claims=[{"claim_id": "c3"}], world_entries=[], rule_bindings=[],
            view_version=1, registry_version=1,
        )
        view2 = build_bundle_view(anonymous, allowed_namespaces=["kb/a"],
                                  role="evaluator", phase="pre_gate")
        self.assertEqual(view2["claims"], [])

    def test_closed_schemas_reject_extra_keys_and_missing_hashes(self):
        rep = build_report(self.bundle, graph_hash="sha256:g", assessment_input_hashes=[])
        for rogue in ("visible_context_hash", "telemetry"):
            with self.assertRaises(BridgeSchemaError):
                validate_report(dict(rep, **{rogue: "x"}))
        broken = dict(rep)
        broken.pop("bundle_hash")
        with self.assertRaises(BridgeSchemaError):
            validate_report(broken)

        with self.assertRaises(BridgeSchemaError):
            validate_bundle(dict(self.bundle, rogue_field=1))
        missing = dict(self.bundle)
        missing.pop("rules_hash")
        with self.assertRaises(BridgeSchemaError):
            validate_bundle(missing)

        view = build_bundle_view(self.bundle, allowed_namespaces=["kb/a"],
                                 role="evaluator", phase="pre_gate")
        with self.assertRaises(BridgeSchemaError):
            validate_bundle_view(dict(view, visible_context_hash="x"))

        # 声明顺序无关：打乱 claims / world / rules 输入顺序 ⇒ 同一 bundle_hash
        shuffled = build_bundle(
            claims=list(reversed(self.claims)),
            world_entries=list(reversed(self.world_entries)),
            rule_bindings=list(reversed(self.rule_bindings)),
            view_version=3, registry_version=2,
            source_snapshot_hash="sha256:" + "1" * 64,
            world_snapshot_hash="sha256:" + "2" * 64,
        )
        self.assertEqual(shuffled, self.bundle)


if __name__ == "__main__":
    unittest.main()
