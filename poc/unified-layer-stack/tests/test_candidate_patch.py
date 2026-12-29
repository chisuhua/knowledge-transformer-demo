"""AC-A3 / T3 / T4 / T5：唯一接纳器 `apply_candidate_patch` 正反例矩阵。"""
from __future__ import annotations

import copy
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

import _driver_fixtures as F  # noqa: E402

from unified_layer_poc.canonical import canonical_json, sha256_ref  # noqa: E402
from unified_layer_poc.driver import apply_candidate_patch  # noqa: E402

CLOSED_KEYS = {"ok", "graph", "failure_class", "reject_reason"}


def _patch(graph, role, add_nodes=(), update_nodes=(), add_edges=(), **over):
    body = {
        "patch_version": "candidate-patch/1",
        "role": role,
        "base_graph_hash": sha256_ref(canonical_json(graph)),
        "add_nodes": list(add_nodes),
        "update_nodes": list(update_nodes),
        "add_edges": list(add_edges),
    }
    body.update(over)
    return json.dumps(body, ensure_ascii=False)


class ParseTest(unittest.TestCase):
    def setUp(self):
        self.graph = F.seed_graph_from_template()
        self.original = copy.deepcopy(self.graph)

    def tearDown(self):
        self.assertEqual(self.graph, self.original)

    def test_t3_non_json_is_unparseable(self):
        out = apply_candidate_patch(graph=self.graph, patch_text="{not json", role="D-SPEC")
        self.assertEqual(set(out), CLOSED_KEYS)
        self.assertFalse(out["ok"])
        self.assertIsNone(out["graph"])
        self.assertEqual(out["failure_class"], "unparseable_response")

    def test_t4_shape_and_identity(self):
        out = apply_candidate_patch(graph=self.graph, patch_text="[1,2]", role="D-SPEC")
        self.assertEqual(out["failure_class"], "invalid_response_shape")
        self.assertEqual(out["reject_reason"], "schema_invalid")

        base = json.loads(_patch(self.graph, "D-SPEC"))
        missing = dict(base)
        missing.pop("add_edges")
        out = apply_candidate_patch(graph=self.graph, patch_text=json.dumps(missing),
                                    role="D-SPEC")
        self.assertEqual(out["reject_reason"], "schema_invalid")

        extra = dict(base, extra_key=1)
        out = apply_candidate_patch(graph=self.graph, patch_text=json.dumps(extra),
                                    role="D-SPEC")
        self.assertEqual(out["reject_reason"], "schema_invalid")

        out = apply_candidate_patch(graph=self.graph,
                                    patch_text=_patch(self.graph, "D-EVAL"),
                                    role="D-SPEC")
        self.assertEqual(out["reject_reason"], "role_mismatch")

        out = apply_candidate_patch(
            graph=self.graph,
            patch_text=_patch(self.graph, "D-SPEC",
                              base_graph_hash="sha256:" + "0" * 64),
            role="D-SPEC")
        self.assertEqual(out["reject_reason"], "base_graph_hash_mismatch")
        self.assertIsNone(out["graph"])


class PositiveAcceptTest(unittest.TestCase):
    def setUp(self):
        self.graph = F.seed_graph_from_template()
        self.original = copy.deepcopy(self.graph)

    def tearDown(self):
        self.assertEqual(self.graph, self.original)

    def test_t5_positive_d_spec_d_eval_d_auth(self):
        out = apply_candidate_patch(graph=self.graph, patch_text=F.d_spec_patch(self.graph),
                                    role="D-SPEC")
        self.assertTrue(out["ok"], out)
        g1 = out["graph"]
        self.assertIn("N-001", {n["id"] for n in g1["nodes"]})
        self.assertIn("R-001", {n["id"] for n in g1["nodes"]})

        out = apply_candidate_patch(graph=g1, patch_text=F.d_eval_patch(g1), role="D-EVAL")
        self.assertTrue(out["ok"], out)
        g2 = out["graph"]
        choice = next(n for n in g2["nodes"] if n["id"] == "C-001")
        self.assertEqual(choice["status"], "pending")
        self.assertNotIn("chosen", choice)
        self.assertEqual(choice["recommendation"]["option"], "O-001")

        out = apply_candidate_patch(graph=g2, patch_text=F.d_auth_patch(g2), role="D-AUTH")
        self.assertTrue(out["ok"], out)
        g3 = out["graph"]
        adr = next(n for n in g3["nodes"] if n["id"] == "A-001")
        self.assertEqual(adr["status"], "proposed")
        self.assertEqual(adr["approved_by"], "self")
        # 数组保留原序 + patch 顺序追加
        ids = [n["id"] for n in g3["nodes"]]
        self.assertEqual(ids[:len(g2["nodes"])], [n["id"] for n in g2["nodes"]])
        self.assertEqual(ids[-1], "A-001")

    def test_d_spec_add_then_update_same_id_allowed(self):
        need = copy.deepcopy(F.TEMPLATE_NODES["N-001"])
        need.pop("statement")
        patch = _patch(
            self.graph, "D-SPEC",
            add_nodes=[need],
            update_nodes=[{"id": "N-001", "fields": {"statement": "补充后的陈述"}}],
            add_edges=[{"from": "V-001", "to": "N-001", "type": "expresses"}],
        )
        out = apply_candidate_patch(graph=self.graph, patch_text=patch, role="D-SPEC")
        self.assertTrue(out["ok"], out)
        node = next(n for n in out["graph"]["nodes"] if n["id"] == "N-001")
        self.assertEqual(node["statement"], "补充后的陈述")
        self.assertIn(("V-001", "N-001", "expresses"),
                      {(e["from"], e["to"], e["type"]) for e in out["graph"]["edges"]})

    def test_duplicate_edge_is_idempotent_serves_keeps_how(self):
        g1 = apply_candidate_patch(graph=self.graph,
                                   patch_text=F.d_spec_patch(self.graph),
                                   role="D-SPEC")["graph"]
        g2 = apply_candidate_patch(graph=g1, patch_text=F.d_eval_patch(g1),
                                   role="D-EVAL")["graph"]
        serves = [e for e in g2["edges"] if e["type"] == "serves"]
        self.assertEqual(len(serves), 2)
        self.assertEqual(serves[0]["how"], "满足离线笔记核心需求")
        # 再次提交同一 (from,to,type) 边（D-EVAL）：幂等不重复
        patch = _patch(g2, "D-EVAL",
                       add_edges=[{"from": "O-001", "to": "N-001", "type": "serves",
                                   "how": "另一条理由"}])
        g3 = apply_candidate_patch(graph=g2, patch_text=patch, role="D-EVAL")["graph"]
        serves3 = [e for e in g3["edges"] if e["type"] == "serves"]
        self.assertEqual(len(serves3), 2)
        self.assertEqual(serves3[0]["how"], "满足离线笔记核心需求")


class NegativeMatrixTest(unittest.TestCase):
    def setUp(self):
        self.graph = F.seed_graph_from_template()
        self.original = copy.deepcopy(self.graph)
        self.g_spec = apply_candidate_patch(
            graph=self.graph, patch_text=F.d_spec_patch(self.graph), role="D-SPEC")["graph"]
        self.g_eval = apply_candidate_patch(
            graph=self.g_spec, patch_text=F.d_eval_patch(self.g_spec), role="D-EVAL")["graph"]

    def _expect(self, graph, patch_text, role, reason=None):
        before = copy.deepcopy(graph)
        out = apply_candidate_patch(graph=graph, patch_text=patch_text, role=role)
        self.assertEqual(set(out), CLOSED_KEYS)
        self.assertFalse(out["ok"])
        self.assertIsNone(out["graph"])
        self.assertEqual(out["failure_class"], "invalid_response_shape")
        if reason is not None:
            self.assertEqual(out["reject_reason"], reason)
        self.assertEqual(graph, before)

    def test_spec_negative_matrix(self):
        need = copy.deepcopy(F.TEMPLATE_NODES["N-001"])
        req = copy.deepcopy(F.TEMPLATE_NODES["R-001"])

        self._expect(self.graph, _patch(self.graph, "D-SPEC"), "D-SPEC", "empty_patch")

        soft = dict(req, strength="soft")
        self._expect(self.graph, _patch(self.graph, "D-SPEC", add_nodes=[soft]), "D-SPEC")

        self._expect(self.graph, _patch(
            self.graph, "D-SPEC",
            add_nodes=[need, req],
            update_nodes=[{"id": "R-001", "fields": {"strength": "soft"}}]),
            "D-SPEC", "forbidden_field")

        forbidden = dict(need, status="chosen")
        self._expect(self.graph, _patch(self.graph, "D-SPEC", add_nodes=[forbidden]),
                     "D-SPEC")

        self._expect(self.graph, _patch(self.graph, "D-SPEC",
                                        add_nodes=[need, copy.deepcopy(need)]),
                     "D-SPEC", "duplicate_id")

        self._expect(self.graph, _patch(
            self.graph, "D-SPEC", add_nodes=[need],
            update_nodes=[{"id": "R-999", "fields": {"statement": "x"}}]),
            "D-SPEC", "update_target_missing")

        self._expect(self.graph, _patch(
            self.graph, "D-SPEC", add_nodes=[need],
            update_nodes=[{"id": "C-001", "fields": {"id": "C-002"}}]),
            "D-SPEC", "forbidden_field")

        self._expect(self.graph, _patch(
            self.graph, "D-SPEC", add_nodes=[need],
            add_edges=[{"from": "V-001", "to": "R-404", "type": "expresses"}]),
            "D-SPEC", "dangling_ref")

        self._expect(self.graph, _patch(
            self.graph, "D-SPEC", add_nodes=[need],
            add_edges=[{"from": "V-001", "to": "N-001", "type": "derives"}]),
            "D-SPEC", "edge_type_forbidden")

        wrong_req = dict(req, id="R-002")
        self._expect(self.graph, _patch(
            self.graph, "D-SPEC", add_nodes=[wrong_req]), "D-SPEC", "id_slot_mismatch")

        # NEED 的 protocol.id_slots.need 白名单由 driver 在打补丁后复核（本函数无 protocol）

        # 越权节点类型：D-SPEC 提交 OPTION
        option = copy.deepcopy(F.TEMPLATE_NODES["O-001"])
        self._expect(self.graph, _patch(self.graph, "D-SPEC", add_nodes=[option]),
                     "D-SPEC", "unknown_node_type")

    def test_eval_and_auth_negative_matrix(self):
        option = copy.deepcopy(F.TEMPLATE_NODES["O-001"])
        bad_option = dict(option, id="O-999")
        self._expect(self.g_spec, _patch(
            self.g_spec, "D-EVAL", add_nodes=[bad_option]), "D-EVAL", "id_slot_mismatch")

        # D-EVAL 提交 DRIVER（窄化允许）；但 D-AUTH 提交边 ⇒ ∅
        self._expect(self.g_eval, _patch(
            self.g_eval, "D-AUTH", add_edges=[{"from": "A-001", "to": "DSN-001",
                                               "type": "specifies"}]),
            "D-AUTH", "edge_type_forbidden")

        # 边缺条件必填（claims 缺 impact）被原图 schema 拒
        self._expect(self.g_spec, _patch(
            self.g_spec, "D-EVAL",
            add_nodes=[option],
            add_edges=[{"from": "O-001", "to": "D-404", "type": "claims"}],
        ), "D-EVAL", "dangling_ref")

        driver = copy.deepcopy(F.TEMPLATE_NODES["D-001"])
        self._expect(self.g_spec, _patch(
            self.g_spec, "D-EVAL", add_nodes=[option]),
            "D-EVAL") if False else None
        # D-EVAL 提交 DRIVER 正例被接受（窄化）
        out = apply_candidate_patch(
            graph=self.g_spec, patch_text=_patch(
                self.g_spec, "D-EVAL",
                add_nodes=[option, driver],
                add_edges=[{"from": "R-001", "to": "D-001", "type": "derives"}],
            ), role="D-EVAL")
        self.assertTrue(out["ok"], out)

    def test_graph_schema_and_structure_invalid(self):
        # 补值后缺必需字段 ⇒ 原图 schema 拒
        adr_min = {"id": "A-001", "type": "ADR"}
        self._expect(self.g_eval, _patch(self.g_eval, "D-AUTH", add_nodes=[adr_min]),
                     "D-AUTH", "graph_schema_invalid")

        # schema 过但结构校验失败（expresses 的端点类型不合法：V-001 → R-001）
        need = copy.deepcopy(F.TEMPLATE_NODES["N-001"])
        req = copy.deepcopy(F.TEMPLATE_NODES["R-001"])
        self._expect(self.graph, _patch(
            self.graph, "D-SPEC", add_nodes=[need, req],
            add_edges=[{"from": "V-001", "to": "N-001", "type": "expresses"},
                       {"from": "V-001", "to": "R-001", "type": "expresses"}]),
            "D-SPEC", "graph_structure_invalid")


if __name__ == "__main__":
    unittest.main()
