"""每用例现场构造的驱动夹具工厂（不共享可变状态）。

全部输入通过既有真源（`bridge.build_bundle` / `build_bundle_view` / `canonical`）派生，
候选图模板取自 `tests/fixtures/matrices/candidate_graph.json`（只读加载 + 深拷贝）。
"""
from __future__ import annotations

import copy
import hashlib
import json
import pathlib

from unified_layer_poc import bridge
from unified_layer_poc.canonical import canonical_json, sha256_ref

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIXTURE_GRAPH = ROOT / "tests" / "fixtures" / "matrices" / "candidate_graph.json"
REPO_ROOT = ROOT.parents[1]

CLAIM_HASH = "sha256:" + "1" * 64
WORLD_HASH = "sha256:" + "2" * 64

TEMPLATE = json.loads(FIXTURE_GRAPH.read_text(encoding="utf-8"))
TEMPLATE_NODES = {n["id"]: n for n in TEMPLATE["nodes"]}
TEMPLATE_EDGES = [dict(e) for e in TEMPLATE["edges"]]

SEED_NODE_TYPES = ("SH", "VOICE", "CHOICE", "DESIGN", "ELEM", "SCENARIO", "MS")
SEED_EDGE_TYPES = ("decomposes", "justifies", "composes", "depends_on", "exposes", "consumes")
STAGE_NODE_TYPES = ("NEED", "REQ", "OPTION", "DRIVER", "ADR")


def _make_claim(claim_id: str = "c1", **over) -> dict:
    claim = {
        "claim_id": claim_id,
        "namespace": "kb",
        "content_type": "verbatim",
        "provenance": "observed",
        "modality": "asserted",
        "hedge": False,
        "conditions": [],
        "initial_status": "verified",
        "effective_status": "verified",
        "source_hash": CLAIM_HASH,
        "anchor": "p1",
        "quote": "离线可用",
    }
    claim.update(over)
    return claim


def _make_world(world_ref: str = "w1", **over) -> dict:
    world = {
        "world_ref": world_ref,
        "namespace": "world",
        "world_tier": "W1",
        "status": "active",
        "review_record": "rr-1",
        "valid_until": "2099-01-01T00:00:00Z",
        "as_of": "2020-01-01T00:00:00Z",
        "registry_version": 1,
        "source_ref": "src-1",
        "source_hash": WORLD_HASH,
        "anchor": "w-anchor",
        "quote": "世界依据",
    }
    world.update(over)
    return world


def _make_binding(rule_id: str, *, target_path: str, expected, source_ref: dict,
                  claim_id: str | None = None, world_ref: str | None = None) -> dict:
    ref = {"source_hash": source_ref.get("source_hash", CLAIM_HASH),
           "anchor": source_ref.get("anchor", "p1"),
           "quote": source_ref.get("quote", "离线可用")}
    if claim_id:
        ref["claim_id"] = claim_id
    else:
        ref["world_ref"] = world_ref
    return {
        "rule_id": rule_id,
        "rule_version": "1",
        "binding_status": "registered",
        "source_ref": ref,
        "target_path": target_path,
        "operator": "exact_string_equals",
        "selector": "scalar",
        "expected": expected,
        "scope": {},
        "mandatory": True,
        "required_support": None,
        "on_unknown": "block",
    }


def make_bundle_and_view(*, include_world: bool = True):
    """返回 (bundle, view, bindings)：过 `bridge` 校验，哈希自洽。"""
    claim = _make_claim()
    world = _make_world()
    bindings = [
        _make_binding("rb1", target_path="opt.modality", expected="asserted",
                      source_ref=claim, claim_id="c1"),
    ]
    if include_world:
        bindings.append(_make_binding("rb2", target_path="req.necessity", expected="hard",
                                      source_ref=world, world_ref="w1"))
    bundle = bridge.build_bundle(
        claims=[claim],
        world_entries=[world] if include_world else [],
        rule_bindings=bindings,
        view_version=1,
        registry_version=1,
    )
    view = bridge.build_bundle_view(
        bundle,
        allowed_namespaces=["kb", "world"] if include_world else ["kb"],
        role="evaluator",
        phase="pre_gate",
    )
    return bundle, view, bindings


def seed_graph_from_template() -> dict:
    """由候选图模板派生 §2.4 的 seed_graph（去掉 NEED/REQ/OPTION/DRIVER/ADR）。"""
    nodes = []
    for node in TEMPLATE["nodes"]:
        if node["type"] not in SEED_NODE_TYPES:
            continue
        clone = copy.deepcopy(node)
        if clone["type"] == "CHOICE":
            clone.pop("recommendation", None)
            clone["status"] = "pending"
            clone.pop("chosen", None)
        nodes.append(clone)
    keep_ids = {n["id"] for n in nodes}
    edges = [copy.deepcopy(e) for e in TEMPLATE_EDGES
             if e["type"] in SEED_EDGE_TYPES
             and e["from"] in keep_ids and e["to"] in keep_ids]
    return {
        "version": TEMPLATE["version"],
        "project": TEMPLATE["project"],
        "raw_requirement": TEMPLATE["raw_requirement"],
        "goal": TEMPLATE["goal"],
        "nodes": nodes,
        "edges": edges,
    }


def make_argument_graph(*, proposition_id: str = "p1", include_world: bool = True) -> dict:
    premises = ["c1", "w1"] if include_world else ["c1"]
    nodes = {
        proposition_id: {"id": proposition_id, "type": "proposition",
                         "premises": premises},
        "c1": {"id": "c1", "type": "claim"},
    }
    if include_world:
        nodes["w1"] = {"id": "w1", "type": "external_premise"}
    return {"nodes": nodes, "support_edges": []}


def make_seed_input(*, bundle: dict, view: dict, arm: str = "world_assisted",
                    case_id: str = "case-a1", store_root: str = "<AUTO>",
                    include_world: bool = True) -> dict:
    """按契约 §2.1 / §2.2 装配 seed_input。"""
    seed_graph = seed_graph_from_template()
    requirement_snapshot = {
        "requirement_id": "req-1",
        "text": "离线笔记工具，零外部依赖",
        "hard_constraints": ["offline", "no-external-service"],
    }
    required_propositions = [{
        "proposition_id": "p1",
        "choice_id": "C-001",
        "proposed_option_id": "O-001",
        "allowed_grades": ["closed", "supported"],
        "allow_external": include_world,
        "allow_world_only": False,
        "min_document_leaf_count": 1,
        "require_all_document_leaves_verified": True,
    }]
    protocol = {
        "arm": arm,
        "meta_vars": {"run_label": "run-label-1", "instance": "inst-1"},
        "view_version": 1,
        "registry_version": 1,
        "evaluation_time": "2026-01-01T00:00:00Z",
        "timezone": "UTC",
        "max_candidate_attempts": 3,
        "gate_policy": {
            "expected_mandatory_binding_ids": ["rb1", "rb2"] if include_world else ["rb1"],
            "required_propositions": required_propositions,
            "expected_choice_ids": ["C-001"],
            "expected_params_hashes": {},
            "allowed_options_by_choice": {"C-001": ["O-001", "O-002"]},
        },
        "preselection_policy": {"author_input_binding": "recommendation.option"},
        "layer_gates": {"L1": 0.8, "L2": 0.8, "L3": 0.8, "L5": 0.8},
        "bundle": bundle,
        "store_root": store_root,
        "native_inject_failure": None,
        "assess_inputs": {
            "argument_graph": make_argument_graph(include_world=include_world),
            "assess_scope": {"namespace": "kb"},
            "visible_namespaces": ["kb", "world"] if include_world else ["kb"],
            "unresolved_world_conflicts": [],
        },
        "id_slots": {
            "need": ["N-001"],
            "req": ["R-001"],
            "adr": ["A-001"],
        },
    }
    return {
        "case_id": case_id,
        "requirement_path": "does/not/exist/requirement.json",
        "requirement_snapshot": requirement_snapshot,
        "requirement_sha256": sha256_ref(canonical_json(requirement_snapshot)),
        "seed_graph": seed_graph,
        "seed_graph_sha256": sha256_ref(canonical_json(seed_graph)),
        "protocol": protocol,
    }


def _node(node_id: str) -> dict:
    return copy.deepcopy(TEMPLATE_NODES[node_id])


def d_spec_patch(graph: dict) -> str:
    return json.dumps({
        "patch_version": "candidate-patch/1",
        "role": "D-SPEC",
        "base_graph_hash": sha256_ref(canonical_json(graph)),
        "add_nodes": [_node("N-001"), _node("R-001")],
        "update_nodes": [],
        "add_edges": [
            {"from": "V-001", "to": "N-001", "type": "expresses"},
            {"from": "N-001", "to": "R-001", "type": "refines"},
        ],
    }, ensure_ascii=False)


def d_eval_patch(graph: dict) -> str:
    choice = _node("C-001")["recommendation"]
    return json.dumps({
        "patch_version": "candidate-patch/1",
        "role": "D-EVAL",
        "base_graph_hash": sha256_ref(canonical_json(graph)),
        "add_nodes": [_node("O-001"), _node("O-002"), _node("D-001")],
        "update_nodes": [{"id": "C-001", "fields": {"recommendation": choice}}],
        "add_edges": [
            {"from": "R-001", "to": "D-001", "type": "derives"},
            {"from": "O-001", "to": "D-001", "type": "claims", "impact": "satisfied"},
            {"from": "O-002", "to": "D-001", "type": "claims", "impact": "neutral"},
            {"from": "D-001", "to": "O-001", "type": "assesses", "impact": "satisfied"},
            {"from": "D-001", "to": "O-002", "type": "assesses", "impact": "neutral"},
            {"from": "O-001", "to": "N-001", "type": "serves", "how": "满足离线笔记核心需求"},
            {"from": "O-002", "to": "N-001", "type": "serves", "how": "满足离线笔记核心需求"},
        ],
    }, ensure_ascii=False)


def d_auth_patch(graph: dict) -> str:
    adr = _node("A-001")
    adr.pop("status", None)
    adr.pop("approved_by", None)
    return json.dumps({
        "patch_version": "candidate-patch/1",
        "role": "D-AUTH",
        "base_graph_hash": sha256_ref(canonical_json(graph)),
        "add_nodes": [adr],
        "update_nodes": [],
        "add_edges": [],
    }, ensure_ascii=False)


def positive_script(graph_after_l1: dict | None = None):
    """返回可按 call_meta 生成 patch 文本的脚本（角色 → 构造器）。"""
    return {"D-SPEC": d_spec_patch, "D-EVAL": d_eval_patch, "D-AUTH": d_auth_patch}


class ScriptedPort:
    """测试用 model_port：按 role 队列返回响应，写请求/响应回执到 work_dir。"""

    def __init__(self, work_dir: pathlib.Path, patches: dict, *, rendered=None):
        self.work_dir = pathlib.Path(work_dir)
        # role → builder（或 builder 列表：逐次消费；空则回落最后一个/None）
        self.patches = dict(patches)
        self.calls: list = []
        self.rendered = list(rendered if rendered is not None else ["claim:c1", "world:w1"])

    def _write(self, rel: str, payload: dict) -> tuple:
        path = self.work_dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        data = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
        path.write_bytes(data)
        return rel, "sha256:" + hashlib.sha256(data).hexdigest()

    def call(self, *, role, layer, bundle_view, call_meta):
        self.calls.append({"role": role, "layer": layer, "call_meta": copy.deepcopy(call_meta)})
        call_id = call_meta["call_id"]
        builder = self.patches.get(role)
        if isinstance(builder, list):
            builder = builder.pop(0) if len(builder) > 1 else builder[0]
        if isinstance(builder, dict):
            spec = builder
            patch_text = spec.get("patch")
            failure = spec.get("failure_class")
            if callable(patch_text):
                patch_text = patch_text(call_meta["base_graph"])
            if failure is not None:
                patch_text = None
        else:
            failure = None
            patch_text = builder(call_meta["base_graph"]) if callable(builder) else builder
        request_path, request_sha = self._write(
            f"raw/request-{call_id}.json",
            {"call_id": call_id, "role": role, "layer": layer,
             "base_graph": call_meta["base_graph"]},
        )
        content = patch_text
        if content is None:
            failure_class = failure or "empty_response"
            response_path = None
            response_sha = None
            error_path, _ = self._write(f"raw/error-{call_id}.json",
                                        {"failure_class": failure_class})
            content = None
        else:
            failure_class = None
            response_path, response_sha = self._write(
                f"raw/response-{call_id}.json", {"content": content})
            error_path = None
        return {
            "content": content,
            "http_status": 200 if failure_class is None else None,
            "observed_model": "test-model",
            "usage": {"prompt_tokens": 1, "completion_tokens": 2, "total_tokens": 3},
            "failure_class": failure_class,
            "request_path": request_path,
            "request_sha256": request_sha,
            "response_raw_path": response_path,
            "response_raw_sha256": response_sha,
            "error_record_path": error_path,
            "prompt_hash": "sha256:" + "a" * 64,
            "context_hash": "sha256:" + "b" * 64,
            "rendered_context_refs": list(self.rendered),
            "actual_view_refs": list(self.rendered),
            "render_block_hashes": ["block-1"],
            "request_block_hashes": ["block-1"],
            "content_hash_mismatches": [],
            "latency_ms": 5,
            "cost_minor": 3,
            "cost_complete": True,
        }
