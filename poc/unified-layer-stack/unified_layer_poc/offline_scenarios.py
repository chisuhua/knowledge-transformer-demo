"""离线场景与 `OfflineReplayPort`（契约 §7）。

在既有 PoC 包内（不新开目录）：导出预注册离线场景（`seed_input` / `bundle_view` / 场景端口）
与 `OfflineReplayPort`。端口扮演**端口**角色（不是 driver 的默认端口）：按队列返回结构化
patch **文本**与端口元数据；所有 patch 文本同样经 `apply_candidate_patch` 接纳；它在
`work_dir` 下写请求/响应回执文件并返回相对 `work_dir` 的真实路径与哈希。

`driver.py` **绝不自建默认端口**（`model_port` 必传）；离线场景只是预注册的调用方。
"""
from __future__ import annotations

import copy
import hashlib
import json
import pathlib

from unified_layer_poc import bridge
from unified_layer_poc.canonical import canonical_json, sha256_ref

#: 候选图骨架（离线场景的确定性输入；每类节点/边都满足原图 schema）
_CANDIDATE_GRAPH = {'version': '1.0', 'project': 'design-example-notes-offline', 'raw_requirement': '我需要一个离线个人笔记工具：打开就能记，不联网，单文件部署，手机也能只读查看。', 'goal': '我需要一个离线个人笔记工具：打开就能记，不联网，单文件部署，手机也能只读查看。', 'nodes': [{'id': 'SH-001', 'type': 'SH', 'role': '单一使用者', 'can_express': True, 'is_beneficiary': True}, {'id': 'V-001', 'type': 'VOICE', 'text': '我需要一个离线个人笔记工具：打开就能记，不联网，单文件部署，手机也能只读查看。', 'span': [0, 39], 'source': 'user#turn1', 'attributed_to': 'SH-001'}, {'id': 'N-001', 'type': 'NEED', 'statement': '需要一个打开即记、不联网、单文件部署且手机可只读查看的离线个人笔记工具。', 'inference_basis': 'V-001原文直接陈述使用场景与约束。', 'confidence': 'high', 'falsifier': '若用户不要求离线、单文件部署、手机只读查看或打开即记，则需求不成立。', 'origin': 'stated', 'subject': 'SH-001'}, {'id': 'R-001', 'type': 'REQ', 'statement': '提供离线个人笔记工具，支持打开即记、单文件部署、无网络使用及手机只读查看。', 'kind': 'functional', 'acceptance': ['打开即可记录笔记，无需联网', '可单文件部署运行', '手机端可只读查看笔记'], 'strength': 'hard'}, {'id': 'D-001', 'type': 'DRIVER', 'kind': 'constraint', 'metric': '离线可用性与单文件部署合规度', 'target': '打开即记、无网络、单文件部署、手机只读查看均满足', 'weight': 0.9, 'source_ref': 'R-001', 'measurement': {'method': '需求验收检查与功能测试', 'verifiable': True}}, {'id': 'O-001', 'type': 'OPTION', 'instance': 'A', 'style': '本地单文件优先方案', 'decomposition': ['单文件本地存储', '离线编辑入口', '手机只读导出视图'], 'mechanisms': ['浏览器本地存储', '单文件打包部署', '无网络资源依赖'], 'costs': ['实现手机只读视图适配成本', '单文件数据同步需导出导入'], 'data_ownership': ['笔记数据完全保存在本地文件', '不依赖云端账户与远程服务']}, {'id': 'O-002', 'type': 'OPTION', 'instance': 'B', 'style': '本地缓存加单文件导出方案', 'decomposition': ['本地缓存编辑', '单文件导出归档', '手机只读查看页'], 'mechanisms': ['本地缓存读写', '导出为单文件', '离线只读渲染'], 'costs': ['缓存与导出文件一致性维护成本', '手机查看需额外导出步骤'], 'data_ownership': ['笔记数据由用户本地缓存与导出文件持有', '不要求联网账户但需管理缓存数据']}, {'id': 'C-001', 'type': 'CHOICE', 'question': '在离线个人笔记工具中，选择本地单文件优先方案还是本地缓存加单文件导出方案？', 'options': [{'option_id': 'O-001', 'label': '本地单文件优先方案', 'consequence': '可直接围绕单文件完成打开即记与手机只读查看，数据边界清晰。', 'difference': '以单文件作为主要数据载体，减少缓存与导出的分离管理。'}, {'option_id': 'O-002', 'label': '本地缓存加单文件导出方案', 'consequence': '编辑体验可借助缓存，但需维护缓存与导出文件的一致性。', 'difference': '以本地缓存为编辑态、单文件为归档态，增加导出流程。'}], 'deadline_stage': 'GATE2', 'default_if_silent': 'O-001', 'status': 'pending', 'decider': 'SH-001', 'beneficiary': 'SH-001', 'recommendation': {'option': 'O-001', 'reason': '更直接满足单文件部署、无网络使用与手机只读查看的核心要求，数据所有权简单明确。', 'flip_condition': '若手机只读查看无法在单文件方案下可靠实现，或用户明确要求本地缓存编辑体验，则改选O-002。'}}, {'id': 'A-001', 'type': 'ADR', 'status': 'proposed', 'context': '需要实现离线个人笔记工具：打开就能记，不联网，单文件部署，手机也能只读查看。', 'decision': '采用 O-001 本地单文件优先方案，以本地单文件作为核心存储与部署形态。', 'consequences': {'positive': ['直接满足单文件部署与无网络使用要求', '数据所有权简单明确，便于本地备份与迁移'], 'negative': ['手机端以只读查看为主，移动端编辑能力受限'], 'tensions_resolved': []}, 'approved_by': 'self'}, {'id': 'DSN-001', 'type': 'DESIGN', 'adr_ref': 'A-001', 'approach': '以本地单文件笔记核心组件统一承载打开即记、离线运行、单文件部署与手机只读查看。', 'decomposition': [{'element_id': 'E-001', 'name': '离线笔记单文件核心组件', 'kind': 'component', 'responsibility': '负责加载和保存本地单文件笔记，并在无网络条件下提供记笔记与手机只读查看能力。', 'rationale': '集中承载核心读写与单文件边界，可显著降低部署和数据管理复杂度。'}], 'design_invariants': ['核心功能不依赖网络连接', '笔记数据以本地单文件为唯一权威存储', '手机只读查看不修改本地单文件内容'], 'mitigations': [{'consequence': '手机端以只读查看为主，移动端编辑能力受限', 'how': '明确移动端只读定位，并保留桌面端完整编辑能力与本地文件同步路径。'}]}, {'id': 'E-001', 'type': 'ELEM', 'name': '离线笔记单文件核心组件', 'kind': 'component', 'responsibility': '负责本地单文件笔记的打开、编辑、保存与只读展示。', 'source_reqs': ['R-001']}, {'id': 'S-001', 'type': 'SCENARIO', 'trigger': '用户打开离线个人笔记工具', 'steps': [{'from': 'SH-001', 'to': 'E-001', 'action': '加载本地单文件笔记并进入打开即记或手机只读查看视图'}]}, {'id': 'M-001', 'type': 'MS', 'deliverable': '可离线运行并支持单文件部署的个人笔记工具', 'depends_on': [], 'verifies_reqs': ['R-001'], 'exit_criteria': '在断网环境下可打开并记录笔记，数据保存于本地单文件，手机端可只读查看。'}], 'edges': [{'from': 'V-001', 'to': 'N-001', 'type': 'expresses'}, {'from': 'N-001', 'to': 'R-001', 'type': 'refines'}, {'from': 'R-001', 'to': 'D-001', 'type': 'derives'}, {'from': 'O-001', 'to': 'N-001', 'type': 'serves', 'how': '满足离线笔记核心需求'}, {'from': 'O-002', 'to': 'N-001', 'type': 'serves', 'how': '满足离线笔记核心需求'}, {'from': 'O-001', 'to': 'D-001', 'type': 'claims', 'impact': 'satisfied'}, {'from': 'O-002', 'to': 'D-001', 'type': 'claims', 'impact': 'neutral'}, {'from': 'D-001', 'to': 'O-001', 'type': 'assesses', 'impact': 'satisfied'}, {'from': 'D-001', 'to': 'O-002', 'type': 'assesses', 'impact': 'neutral'}, {'from': 'O-001', 'to': 'A-001', 'type': 'selected_as'}, {'from': 'O-002', 'to': 'A-001', 'type': 'rejected_in', 'note': '本地缓存加单文件导出方案增加缓存与导出链路，数据所有权和同步复杂度更高。'}, {'from': 'A-001', 'to': 'DSN-001', 'type': 'specifies'}, {'from': 'DSN-001', 'to': 'E-001', 'type': 'justifies'}, {'from': 'E-001', 'to': 'R-001', 'type': 'realizes'}, {'from': 'M-001', 'to': 'R-001', 'type': 'verifies'}]}

_SEED_NODE_TYPES = ("SH", "VOICE", "CHOICE", "DESIGN", "ELEM", "SCENARIO", "MS")
_SEED_EDGE_TYPES = ("decomposes", "justifies", "composes", "depends_on", "exposes", "consumes")

_CLAIM_HASH = "sha256:" + "1" * 64
_WORLD_HASH = "sha256:" + "2" * 64


def _nodes(graph: dict) -> dict:
    return {n["id"]: n for n in graph["nodes"] if isinstance(n, dict)}


def _seed_graph() -> dict:
    nodes = []
    for node in _CANDIDATE_GRAPH["nodes"]:
        if node["type"] not in _SEED_NODE_TYPES:
            continue
        clone = copy.deepcopy(node)
        if clone["type"] == "CHOICE":
            clone.pop("recommendation", None)
            clone["status"] = "pending"
            clone.pop("chosen", None)
        nodes.append(clone)
    keep_ids = {n["id"] for n in nodes}
    edges = [copy.deepcopy(e) for e in _CANDIDATE_GRAPH["edges"]
             if e["type"] in _SEED_EDGE_TYPES
             and e["from"] in keep_ids and e["to"] in keep_ids]
    return {
        "version": _CANDIDATE_GRAPH["version"],
        "project": _CANDIDATE_GRAPH["project"],
        "raw_requirement": _CANDIDATE_GRAPH["raw_requirement"],
        "goal": _CANDIDATE_GRAPH["goal"],
        "nodes": nodes,
        "edges": edges,
    }


def _d_spec_patch(graph: dict) -> str:
    nodes = _nodes(_CANDIDATE_GRAPH)
    return json.dumps({
        "patch_version": "candidate-patch/1",
        "role": "D-SPEC",
        "base_graph_hash": sha256_ref(canonical_json(graph)),
        "add_nodes": [copy.deepcopy(nodes["N-001"]), copy.deepcopy(nodes["R-001"])],
        "update_nodes": [],
        "add_edges": [
            {"from": "V-001", "to": "N-001", "type": "expresses"},
            {"from": "N-001", "to": "R-001", "type": "refines"},
        ],
    }, ensure_ascii=False)


def _d_eval_body(graph: dict) -> dict:
    nodes = _nodes(_CANDIDATE_GRAPH)
    return {
        "patch_version": "candidate-patch/1",
        "role": "D-EVAL",
        "base_graph_hash": sha256_ref(canonical_json(graph)),
        "add_nodes": [copy.deepcopy(nodes["O-001"]), copy.deepcopy(nodes["O-002"]),
                      copy.deepcopy(nodes["D-001"])],
        "update_nodes": [{"id": "C-001",
                          "fields": {"recommendation": copy.deepcopy(
                              nodes["C-001"]["recommendation"])}}],
        "add_edges": [
            {"from": "R-001", "to": "D-001", "type": "derives"},
            {"from": "O-001", "to": "D-001", "type": "claims", "impact": "satisfied"},
            {"from": "O-002", "to": "D-001", "type": "claims", "impact": "neutral"},
            {"from": "D-001", "to": "O-001", "type": "assesses", "impact": "satisfied"},
            {"from": "D-001", "to": "O-002", "type": "assesses", "impact": "neutral"},
            {"from": "O-001", "to": "N-001", "type": "serves", "how": "满足离线笔记核心需求"},
            {"from": "O-002", "to": "N-001", "type": "serves", "how": "满足离线笔记核心需求"},
        ],
    }


def _d_eval_patch(graph: dict) -> str:
    return json.dumps(_d_eval_body(graph), ensure_ascii=False)


def _d_auth_patch(graph: dict) -> str:
    adr = copy.deepcopy(_nodes(_CANDIDATE_GRAPH)["A-001"])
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


def _bundle_and_view():
    claim = {
        "claim_id": "c1",
        "namespace": "kb",
        "content_type": "verbatim",
        "provenance": "observed",
        "modality": "asserted",
        "hedge": False,
        "conditions": [],
        "initial_status": "verified",
        "effective_status": "verified",
        "source_hash": _CLAIM_HASH,
        "anchor": "p1",
        "quote": "离线可用",
    }
    world = {
        "world_ref": "w1",
        "namespace": "world",
        "world_tier": "W1",
        "status": "active",
        "review_record": "rr-1",
        "valid_until": "2099-01-01T00:00:00Z",
        "as_of": "2020-01-01T00:00:00Z",
        "registry_version": 1,
        "source_ref": "src-1",
        "source_hash": _WORLD_HASH,
        "anchor": "w-anchor",
        "quote": "世界依据",
    }
    bindings = [
        {
            "rule_id": "rb1",
            "rule_version": "1",
            "binding_status": "registered",
            "source_ref": {
                "claim_id": "c1",
                "source_hash": _CLAIM_HASH,
                "anchor": "p1",
                "quote": "离线可用",
            },
            "target_path": "opt.modality",
            "operator": "exact_string_equals",
            "selector": "scalar",
            "expected": "asserted",
            "scope": {},
            "mandatory": True,
            "required_support": None,
            "on_unknown": "block",
        },
        {
            "rule_id": "rb2",
            "rule_version": "1",
            "binding_status": "registered",
            "source_ref": {
                "world_ref": "w1",
                "source_hash": _WORLD_HASH,
                "anchor": "w-anchor",
                "quote": "世界依据",
            },
            "target_path": "req.necessity",
            "operator": "exact_string_equals",
            "selector": "scalar",
            "expected": "hard",
            "scope": {},
            "mandatory": True,
            "required_support": None,
            "on_unknown": "block",
        },
    ]
    bundle = bridge.build_bundle(
        claims=[claim],
        world_entries=[world],
        rule_bindings=bindings,
        view_version=1,
        registry_version=1,
    )
    view = bridge.build_bundle_view(
        bundle, allowed_namespaces=["kb", "world"], role="evaluator", phase="pre_gate")
    return bundle, view


def _seed_input(*, bundle: dict, view: dict, store_root: str, case_id: str) -> dict:
    seed_graph = _seed_graph()
    requirement_snapshot = {
        "requirement_id": "req-1",
        "text": "离线笔记工具，零外部依赖",
        "hard_constraints": ["offline", "no-external-service"],
    }
    protocol = {
        "arm": "world_assisted",
        "meta_vars": {"run_label": "offline-run", "instance": "offline-instance"},
        "view_version": 1,
        "registry_version": 1,
        "evaluation_time": "2026-01-01T00:00:00Z",
        "timezone": "UTC",
        "max_candidate_attempts": 3,
        "gate_policy": {
            "expected_mandatory_binding_ids": ["rb1", "rb2"],
            "required_propositions": [{
                "proposition_id": "p1",
                "choice_id": "C-001",
                "proposed_option_id": "O-001",
                "allowed_grades": ["closed", "supported"],
                "allow_external": True,
                "allow_world_only": False,
                "min_document_leaf_count": 1,
                "require_all_document_leaves_verified": True,
            }],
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
            "argument_graph": {
                "nodes": {
                    "p1": {"id": "p1", "type": "proposition",
                           "premises": ["c1", "w1"]},
                    "c1": {"id": "c1", "type": "claim"},
                    "w1": {"id": "w1", "type": "external_premise"},
                },
                "support_edges": [],
            },
            "assess_scope": {"namespace": "kb"},
            "visible_namespaces": ["kb", "world"],
            "unresolved_world_conflicts": [],
        },
        "id_slots": {"need": ["N-001"], "req": ["R-001"], "adr": ["A-001"]},
    }
    return {
        "case_id": case_id,
        "requirement_path": "offline/requirement.json",
        "requirement_snapshot": requirement_snapshot,
        "requirement_sha256": sha256_ref(canonical_json(requirement_snapshot)),
        "seed_graph": seed_graph,
        "seed_graph_sha256": sha256_ref(canonical_json(seed_graph)),
        "protocol": protocol,
    }


class OfflineReplayPort:
    """离线回放端口：按队列返回结构化 patch **文本** + 端口元数据（§7）。

    队列项 = `{role, patch, failure_class?}`（`patch` 为 callable 时以 base_graph 调用生成文本）。
    队列耗尽 ⇒ 端口违约（抛异常 ⇒ rc=1），不伪装模型失败。
    """

    def __init__(self, *, work_dir: str | pathlib.Path, responses: list):
        self.work_dir = pathlib.Path(work_dir)
        self.responses = list(responses)
        self.calls = []

    def _write(self, rel: str, payload: dict) -> tuple:
        path = self.work_dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        data = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
        path.write_bytes(data)
        return rel, "sha256:" + hashlib.sha256(data).hexdigest()

    def call(self, *, role, layer, bundle_view, call_meta):
        if not self.responses:
            raise RuntimeError("OfflineReplayPort 队列耗尽（端口违约）")
        item = self.responses.pop(0)
        if item.get("role") != role:
            raise RuntimeError(
                f"OfflineReplayPort 脚本角色不符：期望 {item.get('role')} 实际 {role}")
        self.calls.append({"role": role, "layer": layer, "call_id": call_meta["call_id"]})
        call_id = call_meta["call_id"]
        request_path, request_sha = self._write(
            f"raw/request-{call_id}.json",
            {"call_id": call_id, "role": role, "layer": layer,
             "base_graph": call_meta["base_graph"]},
        )
        failure_class = item.get("failure_class")
        if failure_class is not None:
            error_path, _ = self._write(f"raw/error-{call_id}.json",
                                        {"failure_class": failure_class})
            return {
                "content": None,
                "http_status": None,
                "observed_model": None,
                "usage": None,
                "failure_class": failure_class,
                "request_path": request_path,
                "request_sha256": request_sha,
                "response_raw_path": None,
                "response_raw_sha256": None,
                "error_record_path": error_path,
                "prompt_hash": "sha256:" + "a" * 64,
                "context_hash": "sha256:" + "b" * 64,
                "rendered_context_refs": ["claim:c1"],
                "actual_view_refs": ["claim:c1"],
                "render_block_hashes": ["block-1"],
                "request_block_hashes": ["block-1"],
                "content_hash_mismatches": [],
                "latency_ms": 5,
                "cost_minor": 3,
                "cost_complete": False,
            }
        builder = item.get("patch")
        patch_text = (builder(call_meta["base_graph"]) if callable(builder)
                      else str(builder))
        response_path, response_sha = self._write(
            f"raw/response-{call_id}.json", {"content": patch_text})
        return {
            "content": patch_text,
            "http_status": 200,
            "observed_model": "offline-replay-model",
            "usage": {"prompt_tokens": 1, "completion_tokens": 2, "total_tokens": 3},
            "failure_class": None,
            "request_path": request_path,
            "request_sha256": request_sha,
            "response_raw_path": response_path,
            "response_raw_sha256": response_sha,
            "error_record_path": None,
            "prompt_hash": "sha256:" + "a" * 64,
            "context_hash": "sha256:" + "b" * 64,
            "rendered_context_refs": ["claim:c1"],
            "actual_view_refs": ["claim:c1"],
            "render_block_hashes": ["block-1"],
            "request_block_hashes": ["block-1"],
            "content_hash_mismatches": [],
            "latency_ms": 5,
            "cost_minor": 3,
            "cost_complete": True,
        }


def _positive_responses() -> list:
    return [
        {"role": "D-SPEC", "patch": _d_spec_patch},
        {"role": "D-EVAL", "patch": _d_eval_patch},
        {"role": "D-AUTH", "patch": _d_auth_patch},
    ]


def _gate_blocked_responses() -> list:
    """D-EVAL 只建 OPTION 不写 recommendation ⇒ 缺获准 option ⇒ Gate 阻断（draft）。"""
    def no_recommendation(graph: dict) -> str:
        nodes = _nodes(_CANDIDATE_GRAPH)
        patch = json.loads(_d_eval_patch(graph))
        patch["update_nodes"] = []
        patch["add_nodes"] = [copy.deepcopy(nodes["O-001"]), copy.deepcopy(nodes["O-002"])]
        patch["add_edges"] = [
            {"from": "O-001", "to": "D-001", "type": "claims", "impact": "satisfied"},
        ]
        return json.dumps(patch, ensure_ascii=False)

    return [
        {"role": "D-SPEC", "patch": _d_spec_patch},
        {"role": "D-EVAL", "patch": no_recommendation},
        {"role": "D-EVAL", "patch": no_recommendation},
        {"role": "D-EVAL", "patch": no_recommendation},
    ]


SCENARIOS = {
    "positive": {
        "case_id": "offline-positive",
        "responses": _positive_responses,
    },
    "gate-blocked": {
        "case_id": "offline-gate-blocked",
        "responses": _gate_blocked_responses,
    },
}


def build_seed_input(*, store_root: str, case_id: str = "positive") -> tuple:
    """返回 `(seed_input, bundle_view)`（离线场景预注册输入）。"""
    scenario = SCENARIOS.get(case_id)
    seed_case_id = scenario["case_id"] if scenario is not None else case_id
    bundle, view = _bundle_and_view()
    seed_input = _seed_input(bundle=bundle, view=view, store_root=store_root,
                             case_id=seed_case_id)
    return seed_input, view


def make_scenario_port(*, case_id: str, work_dir) -> OfflineReplayPort:
    scenario = SCENARIOS.get(case_id)
    if scenario is None:
        raise ValueError(f"unknown offline case: {case_id!r}")
    return OfflineReplayPort(work_dir=work_dir, responses=scenario["responses"]())
