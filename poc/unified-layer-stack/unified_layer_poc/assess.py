"""纯函数 `assess()`（ADR-003 §一–§四；design.md §D1、§D3、§D5、§D8、§D14、§5.1、§5.3、§5.4b）。

**纯函数**：不读墙钟、不读写 Store/ledger、不调 LLM、不读环境变量；同输入两次调用逐字节相同。
输入完整性不足 ⇒ 结构化输入错误（**不**伪造 `open`/`closed`）。

**聚合顺序（ADR-003 §二.3，六步固定）**：
1. 目标未编译 ⇒ `not_compiled`；2. 叶/前提校验（失效前提**保留**在 `trace.required_premises`）；
3. 最小不动点枚举完整支持路径（AND 全成立 / OR 备选 / 环 ⇒ `circular_support`）；
4. 逐路径施加局部 cap（asserted 文档叶封顶 `supported` 并记 `evidence_asserted`；
   外部前提按最弱 `world_tier` 封顶并记 `external_premise_cap`）⇒ `path_base`；
5. `base_support = max(path_base(p))`，冻结 `top_base_paths`；
6. 在 `top_base_paths` 内先按 `certificate_policy` 过滤，再按全序键
   `（path_base 降序, 不同 pinned world_ref 数升序, canonical_certificate_hash 升序）`
   选**唯一** `selected_base_certificate`；无合格路径 ⇒ `null` + `no_policy_eligible_certificate`；
7. 攻击聚合四分支（见 `_aggregate_attacks`）；8. L5 可用性 cap（Task 7 接入）。

**确定性**：全序键的末位是证书内容哈希 ⇒ 选择**不依赖声明顺序**（打乱节点/边顺序 ⇒ 输出字节一致）。

**论证图模型（design.md D14）**：`nodes[id].premises` = AND 集；指向同一 `to` 的多条
`support_edges` = OR 备选；无 `premises` 且无入边者为叶；被评估目标自身的记录**不是**支持叶。
"""
from __future__ import annotations

import itertools
import json
import pathlib
from typing import Any

from jsonschema import Draft202012Validator

from unified_layer_poc.canonical import canonical_json, sha256_ref

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_SCHEMA_PATH = ROOT / "schema" / "assess_result.schema.json"

GRADE_ORDER = ("open", "assumed", "supported", "closed")
BYPASS_GRADES = ("conflicted", "retracted")

REQUIRED_CONTEXT_FIELDS = (
    "view_version", "registry_version", "evaluation_time", "timezone",
    "visible_context_hash", "certificate_policy", "proposition_policy_ref",
)
REQUIRED_SNAPSHOT_FIELDS = (
    "compiled_target_ids", "arguments_graph", "claims_projection", "world_registry_projection",
    "rules_projection", "unresolved_world_conflicts", "evaluator_version", "scope",
    "visible_namespaces",
)

#: 首版**未求值**的字段（结构性恒 0，见 ADR-003 K72 PoC 特化）。
UNCOMPUTED_FIELDS = ["unresolved_world_conflict_count"]

#: 快照中**语义为集合**的顶层数组（声明顺序无语义 ⇒ 必须规范化，否则同一逻辑图
 #: 会因打乱边顺序而得到不同的 `frozen_snapshot_hash`，AC-6 的「字节一致」不可达）。
SNAPSHOT_SET_FIELDS = ("compiled_target_ids", "visible_namespaces")


def canonicalize_snapshot(snapshot: dict) -> dict:
    """把快照里语义为集合的数组排成规范序（**不修改入参**）。

    - `compiled_target_ids` / `visible_namespaces`：集合语义 ⇒ 升序；
    - `arguments_graph.support_edges`：边是集合语义 ⇒ 按规范 JSON 字节排序；
    - `nodes[*].premises`：AND 前提是集合语义 ⇒ 升序；
    - `unresolved_world_conflicts`：按规范 JSON 字节排序。

    排序只影响**枚举顺序**，不改变图本身 ⇒ 不改变任何档位结论，只让输出可复现。
    """
    out = dict(snapshot)
    out.pop("frozen_snapshot_hash", None)
    for key in SNAPSHOT_SET_FIELDS:
        if isinstance(out.get(key), list):
            out[key] = sorted(out[key])
    graph = out.get("arguments_graph")
    if isinstance(graph, dict):
        graph = dict(graph)
        if isinstance(graph.get("support_edges"), list):
            graph["support_edges"] = sorted(
                (dict(e) for e in graph["support_edges"]), key=canonical_json)
        if isinstance(graph.get("nodes"), dict):
            graph["nodes"] = {
                nid: (dict(node, premises=sorted(node["premises"]))
                      if isinstance(node, dict) and node.get("premises") else node)
                for nid, node in graph["nodes"].items()
            }
        out["arguments_graph"] = graph
    if isinstance(out.get("unresolved_world_conflicts"), list):
        out["unresolved_world_conflicts"] = sorted(
            (dict(c) for c in out["unresolved_world_conflicts"]), key=canonical_json)
    return out


def snapshot_content_hash(snapshot: dict) -> str:
    """冻结快照的内容寻址哈希（**调用方生成快照时用它**，与 `assess()` 同口径）。"""
    return sha256_ref(canonical_json(canonicalize_snapshot(snapshot)))


def compute_assessment_input_hash(target_id: str, frozen_snapshot: dict, context: dict) -> str:
    """D5 落点：`assessment_input_hash` 的**唯一**计算入口。

    值 = `H({target_id, frozen_snapshot_hash, context, evaluator_version})`；
    快照先规范化 ⇒ 只差声明顺序的同一逻辑图得到同一哈希。
    `assess()` 内部调用本函数（不自算第二份），外部引用同一落点。
    """
    snap = canonicalize_snapshot(frozen_snapshot)
    return sha256_ref(canonical_json({
        "target_id": target_id,
        "frozen_snapshot_hash": sha256_ref(canonical_json(snap)),
        "context": context,
        "evaluator_version": snap["evaluator_version"],
    }))

_SCHEMA_CACHE: dict | None = None
_VALIDATOR: Draft202012Validator | None = None


class StructuredInputError(Exception):
    """输入/快照不合法 ⇒ 结构化输入错误（区别于档位结果）。"""

    def __init__(self, code: str, message: str, payload: dict | None = None) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.payload = payload or {}


def assess_result_schema() -> dict:
    """封闭 DTO schema 的唯一真源（`schema/assess_result.schema.json`）。"""
    global _SCHEMA_CACHE
    if _SCHEMA_CACHE is None:
        _SCHEMA_CACHE = json.loads(pathlib.Path(DEFAULT_SCHEMA_PATH).read_text(encoding="utf-8"))
    return _SCHEMA_CACHE


def _validator() -> Draft202012Validator:
    global _VALIDATOR
    if _VALIDATOR is None:
        _VALIDATOR = Draft202012Validator(assess_result_schema())
    return _VALIDATOR


def _grade_min(*grades: str) -> str:
    return min(grades, key=lambda g: GRADE_ORDER.index(g))


def _downgrade_one(grade: str) -> str:
    idx = GRADE_ORDER.index(grade) if grade in GRADE_ORDER else 0
    return GRADE_ORDER[max(idx - 1, 0)]


def _leaf(node_id: str, kind: str, record: dict, context: dict) -> tuple[str | None, str | None, str | None]:
    """叶级校验 + 封顶。返回 `(cap, invalid_reason, cap_reason)`。

    `cap_reason` 非空 ⇒ 该叶**封顶**了路径（对应 `evidence_asserted` / `external_premise_cap` gap）。
    """
    if kind == "claim":
        if record.get("provenance") != "observed":
            return None, "provenance_not_observed", None
        if record.get("content_type") != "verbatim":
            return None, "content_type_not_verbatim", None
        status = record.get("effective_status")
        if status == "verified":
            return "closed", None, None
        if status == "asserted":
            return "supported", None, "asserted_not_verified"
        return None, "effective_status_not_supported", None
    if kind == "external_premise":
        if record.get("status") != "active":
            return None, "world_entry_not_active", None
        if not record.get("review_record"):
            return None, "world_entry_unreviewed", None
        valid_until = record.get("valid_until")
        if valid_until and valid_until <= context["evaluation_time"]:
            return None, "world_entry_expired", None
        tier = record.get("world_tier")
        if tier in ("W1", "W2"):
            return "supported", None, f"world_tier_{tier}"
        if tier == "W3":
            return "assumed", None, "world_tier_W3"
        return None, "world_tier_unknown", None
    return None, "unknown_leaf_kind", None


def _premise_sources(node_id: str, snapshot: dict) -> list[str]:
    """节点的前提来源：自身 `premises`（AND）优先，否则入边（OR）。"""
    graph = snapshot["arguments_graph"]
    node = graph["nodes"].get(node_id)
    if node and node.get("premises"):
        return list(node["premises"])
    return [e["from"] for e in graph["support_edges"]
            if e["to"] == node_id and e.get("type") == "supports"]


def _complete_paths(node_id: str, snapshot: dict, context: dict, seen: tuple[str, ...] = ()):
    """枚举 node 的完整支持路径。

    返回 `(paths, gaps)`；`paths` 每项 = `{"path": [ids], "cap": grade, "leaves": {id: {"kind","cap"}},
    "cap_reasons": {id: reason}}`。
    """
    graph = snapshot["arguments_graph"]
    nodes = graph["nodes"]
    edges = graph["support_edges"]
    claims = snapshot["claims_projection"]
    world = snapshot["world_registry_projection"]
    gaps: list[dict] = []

    if node_id in seen:
        return [], [{"type": "circular_support", "target": node_id, "reason": "premise_cycle"}]

    node = nodes.get(node_id)
    if node is None:
        return [], [{"type": "invalid_premise", "target": node_id, "reason": "premise_node_missing"}]

    premises = list(node.get("premises") or [])
    if premises:
        per_premise = []
        for pid in premises:
            sub, sub_gaps = _complete_paths(pid, snapshot, context, seen + (node_id,))
            gaps.extend(sub_gaps)
            if not sub:
                gaps.append({"type": "invalid_premise", "target": pid, "reason": "premise_without_support_path"})
                return [], gaps
            per_premise.append(sub)
        paths = []
        for combo in itertools.product(*per_premise):
            path = [node_id]
            cap = "closed"
            leaves: dict[str, dict] = {}
            cap_reasons: dict[str, str] = {}
            for item in combo:
                path.extend(item["path"])
                cap = _grade_min(cap, item["cap"])
                leaves.update(item["leaves"])
                cap_reasons.update(item["cap_reasons"])
            paths.append({"path": path, "cap": cap, "leaves": leaves, "cap_reasons": cap_reasons})
        return paths, gaps

    incoming = [e["from"] for e in edges if e["to"] == node_id and e.get("type") == "supports"]
    if incoming:
        paths = []
        for src in incoming:
            sub, sub_gaps = _complete_paths(src, snapshot, context, seen + (node_id,))
            gaps.extend(sub_gaps)
            for item in sub:
                paths.append({"path": [node_id] + list(item["path"]),
                              "cap": item["cap"], "leaves": dict(item["leaves"]),
                              "cap_reasons": dict(item["cap_reasons"])})
        return paths, gaps

    kind = node.get("type")
    record = claims.get(node_id) if kind == "claim" else world.get(node_id)
    if record is None:
        return [], [{"type": "invalid_premise", "target": node_id, "reason": "premise_projection_missing"}]
    cap, invalid, cap_reason = _leaf(node_id, kind, record, context)
    if invalid is not None:
        return [], [{"type": "invalid_premise", "target": node_id, "reason": invalid}]
    return [{"path": [node_id], "cap": cap, "leaves": {node_id: {"kind": kind, "cap": cap}},
             "cap_reasons": {node_id: cap_reason} if cap_reason else {}}], gaps


def _required_premises(target_id: str, snapshot: dict, context: dict) -> list[dict]:
    """目标的前提闭包清单；失效前提**保留**在其中（ADR-003 §二.2）。"""
    claims = snapshot["claims_projection"]
    world = snapshot["world_registry_projection"]
    nodes = snapshot["arguments_graph"]["nodes"]
    out: list[dict] = []
    stack = [(pid, ()) for pid in _premise_sources(target_id, snapshot)]
    while stack:
        nid, seen = stack.pop()
        node = nodes.get(nid)
        if node is None:
            out.append({"node_id": nid, "kind": "unknown", "state": "missing"})
            continue
        kind = node.get("type")
        record = claims.get(nid) if kind == "claim" else world.get(nid)
        if record is None:
            out.append({"node_id": nid, "kind": kind, "state": "missing"})
            continue
        cap, invalid, _ = _leaf(nid, kind, record, context)
        if invalid is not None:
            out.append({"node_id": nid, "kind": kind, "state": "invalid", "reason": invalid})
            continue
        out.append({"node_id": nid, "kind": kind, "state": "valid"})
        if nid in seen:
            continue
        for pid in _premise_sources(nid, snapshot):
            stack.append((pid, seen + (nid,)))
    return out


def _policy_eligible(path: dict, policy: dict) -> tuple[bool, str]:
    """ADR-003 §二.3 步骤 6 的策略过滤（只取证书相关字段；`allowed_grades` 属门禁层）。"""
    leaves = path["leaves"]
    doc_leaves = [nid for nid, meta in leaves.items() if meta["kind"] != "external_premise"]
    ext_leaves = [nid for nid, meta in leaves.items() if meta["kind"] == "external_premise"]
    if ext_leaves and policy.get("allow_external") is False:
        return False, "external_not_allowed"
    if ext_leaves and not doc_leaves and policy.get("allow_world_only") is not True:
        return False, "world_only_not_allowed"
    min_docs = policy.get("min_document_leaf_count")
    if isinstance(min_docs, int) and not isinstance(min_docs, bool) and len(doc_leaves) < min_docs:
        return False, "min_document_leaf_count_not_met"
    if policy.get("require_all_document_leaves_verified") is True:
        for nid in doc_leaves:
            if leaves[nid]["cap"] != "closed":
                return False, "document_leaf_not_verified"
    return True, "ok"


def _certificate(path: dict) -> dict:
    """由一条路径构造候选证书（`document_leaves`/`external_leaves`/`path_base`）。"""
    doc_leaves = sorted(nid for nid, meta in path["leaves"].items() if meta["kind"] != "external_premise")
    ext_leaves = sorted(nid for nid, meta in path["leaves"].items() if meta["kind"] == "external_premise")
    return {
        "path": list(path["path"]),
        "document_leaves": [{"node_id": n} for n in doc_leaves],
        "external_leaves": [{"node_id": n} for n in ext_leaves],
        "reasoning_steps": [],
        "path_base": path["cap"],
        "applied_caps": [],
    }


def _select_certificate(top_base_paths: list[dict], policy: dict) -> tuple[dict | None, list[dict], str]:
    """ADR-003 §二.3 步骤 6：策略过滤 + 全序键唯一选择。

    返回 `(certificate, gaps, reason_code)`；无合格路径 ⇒ `(None, [no_policy_eligible_certificate], reason)`。
    全序键末位是证书内容哈希 ⇒ 选择**不依赖声明顺序**。
    """
    eligible = []
    rejected = []
    for path in top_base_paths:
        ok, reason = _policy_eligible(path, policy)
        if ok:
            eligible.append(path)
        else:
            rejected.append({"type": "no_policy_eligible_certificate", "target": path["path"][0],
                             "reason": reason})
    if not eligible:
        return None, rejected, "no_policy_eligible_certificate"
    ranked = sorted(
        eligible,
        key=lambda p: (GRADE_ORDER.index(p["cap"]),
                       len({nid for nid, meta in p["leaves"].items() if meta["kind"] == "external_premise"}),
                       sha256_ref(canonical_json(_certificate(p)))),
    )
    return _certificate(ranked[0]), rejected, "ok"


def _cap_gaps(path: dict) -> list[dict]:
    """每个**使路径低于 closed** 的来源都要有对应 gap（ADR-003 §二.4）。"""
    gaps = []
    for nid, reason in sorted(path.get("cap_reasons", {}).items()):
        kind = path["leaves"][nid]["kind"]
        gap_type = "evidence_asserted" if kind != "external_premise" else "external_premise_cap"
        gaps.append({"type": gap_type, "target": nid, "reason": reason})
    return gaps


def _aggregate_attacks(target_id: str, frozen_snapshot: dict, context: dict, base_support: str,
                       support_leaves: dict[str, dict]):
    """ADR-003 §二.7 攻击聚合四分支。返回 `(grade, attack_bases, gaps)`。"""
    edges = frozen_snapshot["arguments_graph"]["support_edges"]
    paths, _ = _complete_paths(target_id, frozen_snapshot, context)
    closure = {nid for p in paths for nid in p["path"]}
    attack_edges = [e for e in edges if e.get("type") == "attacks"]
    for e in attack_edges:
        if e["to"] != target_id and e["to"] in closure:
            raise StructuredInputError(
                "unsupported_attack_target",
                f"攻击挂在中间节点 {e['to']} 上",
                {"attacker": e["from"], "attack_target": e["to"]},
            )
    attack_bases: list[dict] = []
    for e in attack_edges:
        if e["to"] != target_id or e.get("resolved", False):
            continue
        src = e["from"]
        if any(a["attacker"] == src for a in attack_bases):
            continue
        sub_paths, _ = _complete_paths(src, frozen_snapshot, context)
        attacker_base = (max((p["cap"] for p in sub_paths), key=lambda g: GRADE_ORDER.index(g))
                         if sub_paths else "open")
        attack_bases.append({"attacker": src, "base": attacker_base, "paths": sub_paths})
    if base_support == "open":
        grade = "open"                                   # 分支①：跳过强弱比较
    elif not attack_bases:
        grade = base_support                            # 分支②：空攻击集不降级
    elif any(GRADE_ORDER.index(a["base"]) >= GRADE_ORDER.index(base_support) for a in attack_bases):
        grade = "conflicted"                             # 分支③
    else:
        grade = _downgrade_one(base_support)             # 分支④：弱攻击合计只降一级
    return grade, attack_bases, []


def assess(target_id: str, frozen_snapshot: dict, context: dict) -> dict:
    """对 `target_id` 出确定性证书（纯函数）。"""
    for field in REQUIRED_SNAPSHOT_FIELDS:
        if field not in frozen_snapshot:
            raise StructuredInputError("snapshot_incomplete", f"快照缺字段 {field}")
    for field in REQUIRED_CONTEXT_FIELDS:
        if field not in context:
            raise StructuredInputError("context_incomplete", f"context 缺字段 {field}")

    # 规范化后再算哈希 ⇒ 同一逻辑图（只差声明顺序）⇒ 同一 `frozen_snapshot_hash`
    snap = canonicalize_snapshot(frozen_snapshot)
    computed_hash = sha256_ref(canonical_json(snap))
    if computed_hash != frozen_snapshot.get("frozen_snapshot_hash"):
        raise StructuredInputError("snapshot_hash_mismatch", "快照内容寻址哈希不自洽")

    # 后续一律用规范快照求值（枚举顺序确定 ⇒ 输出字节确定）
    frozen_snapshot = snap

    # 图中混入 `world_conflict` 边 ⇒ 入口即结构化拒绝（**不**产出 DTO；ADR-003 K72 特化）
    for edge in frozen_snapshot["arguments_graph"].get("support_edges") or []:
        if isinstance(edge, dict) and edge.get("type") == "world_conflict":
            raise StructuredInputError(
                "unsupported_conflict_type",
                "图中混入 world_conflict 边（未消解世界冲突不进评估图）",
                {"conflict_id": edge.get("conflict_id"),
                 "world_ref": edge.get("world_ref")},
            )

    assessment_input_hash = compute_assessment_input_hash(
        target_id, frozen_snapshot, context)

    trace: dict[str, Any] = {
        "assessment_input_hash": assessment_input_hash,
        "proposition_policy_ref": context["proposition_policy_ref"],
        "canonical_certificate_hash": None,
        "applied_caps": [],
        "path_trace": [],
        "attack_trace": [],
        "conflict_index_hit": False,
        "uncomputed_fields": list(UNCOMPUTED_FIELDS),
        "required_premises": [],
    }

    # 冲突索引门禁输入（design.md D8）：命中 ⇒ 结构化输入错误，**不**产出 DTO
    for item in frozen_snapshot.get("unresolved_world_conflicts") or []:
        if target_id in (item.get("target_proposition_ids") or []):
            trace["conflict_index_hit"] = True
            raise StructuredInputError(
                "unsupported_conflict_type",
                f"目标 {target_id} 命中未消解世界冲突",
                {"conflict_id": item.get("conflict_id"), "world_ref": item.get("world_ref")},
            )

    def _result(availability: str, grade: str | None, gaps: list[dict], citations: list[str],
                world_citations: list[str], certificate: dict | None,
                witnesses: list[dict] | None = None, unresolved_rebuttal: int = 0) -> dict:
        result = {
            "availability": availability,
            "grade": grade,
            "gaps": gaps,
            "citations": citations,
            "world_citations": world_citations,
            "selected_base_certificate": certificate,
            "conflict_witnesses": witnesses or [],
            "unresolved_rebuttal_count": unresolved_rebuttal,
            "unresolved_world_conflict_count": 0,
            "trace": trace,
        }
        errors = sorted(_validator().iter_errors(result), key=lambda e: list(e.path))
        if errors:
            raise StructuredInputError(
                "result_schema_violation",
                "; ".join(f"{'/'.join(str(p) for p in e.path) or '<root>'}: {e.message}" for e in errors),
            )
        return result

    if target_id not in frozen_snapshot["compiled_target_ids"]:
        return _result("not_compiled", None,
                       [{"type": "not_compiled", "target": target_id,
                         "reason": "target_not_in_compiled_target_ids"}],
                       [], [], None)

    trace["required_premises"] = _required_premises(target_id, frozen_snapshot, context)
    paths, gaps = _complete_paths(target_id, frozen_snapshot, context)
    trace["path_trace"] = [{"path": p["path"], "cap": p["cap"]} for p in paths]

    if paths:
        base_support = max((p["cap"] for p in paths), key=lambda g: GRADE_ORDER.index(g))
        top_base_paths = [p for p in paths if p["cap"] == base_support]
    else:
        base_support = "open"
        top_base_paths = []
        if not any(g["type"] == "circular_support" for g in gaps):
            gaps.append({"type": "missing_support", "target": target_id,
                         "reason": "no_complete_support_path"})

    # 步骤 6：策略过滤 + 全序键唯一选择
    certificate, policy_gaps, _ = _select_certificate(top_base_paths, context["certificate_policy"])
    gaps.extend(policy_gaps)
    selected_path = None
    if certificate is not None:
        selected_path = next((p for p in top_base_paths
                              if p["path"] == certificate["path"]), None)
        if selected_path is not None:
            gaps.extend(_cap_gaps(selected_path))
            trace["canonical_certificate_hash"] = sha256_ref(canonical_json(certificate))
            trace["applied_caps"] = list(certificate["applied_caps"])

    citations: list[str] = []
    world_citations: list[str] = []
    support_leaves: dict[str, dict] = {}
    if certificate is not None:
        citations = [n["node_id"] for n in certificate["document_leaves"]]
        world_citations = [n["node_id"] for n in certificate["external_leaves"]]
        if selected_path is not None:
            support_leaves = selected_path["leaves"]

    # 步骤 7：攻击聚合四分支
    grade, attack_bases, _ = _aggregate_attacks(target_id, frozen_snapshot, context,
                                                 base_support, support_leaves)
    trace["attack_trace"] = [{"attacker": a["attacker"], "base": a["base"], "resolved": False}
                             for a in attack_bases]

    # 冲突证人（双方）
    witnesses: list[dict] = []
    if attack_bases:
        for nid, meta in sorted(support_leaves.items()):
            witnesses.append({
                "claim_or_world_ref": nid, "role": "support", "base": base_support,
                "citation_refs": [nid] if meta["kind"] != "external_premise" else [],
                "world_citation_refs": [nid] if meta["kind"] == "external_premise" else [],
            })
        for a in attack_bases:
            leaves = a["paths"][0]["leaves"] if a["paths"] else {}
            if not leaves:
                witnesses.append({"claim_or_world_ref": a["attacker"], "role": "attack", "base": a["base"],
                                  "citation_refs": [], "world_citation_refs": []})
                continue
            for nid, meta in sorted(leaves.items()):
                witnesses.append({
                    "claim_or_world_ref": nid, "role": "attack", "base": a["base"],
                    "citation_refs": [nid] if meta["kind"] != "external_premise" else [],
                    "world_citation_refs": [nid] if meta["kind"] == "external_premise" else [],
                })
        if grade == "conflicted":
            for w in witnesses:
                citations = sorted(set(citations) | set(w["citation_refs"]))
                world_citations = sorted(set(world_citations) | set(w["world_citation_refs"]))

    return _result("compiled", grade, gaps, citations, world_citations, certificate,
                    witnesses=witnesses, unresolved_rebuttal=len(attack_bases))
