"""分级 Gate：`UnifiedRunEnvelope`、`GatePolicy`、状态物化与 staging 原子链
（ADR-005 §一–§三；design.md D2、D11、§3、§5.6）。

`GatePolicy` 是**纯函数式判定**：只读冻结义务全集、规则求值结果、纯 `assess` 结果，
**不读** `UnifiedRunEnvelope` 自报字段、**不读**文件存在性（AC-1 守卫 `gate_no_envelope_input`
/ `no_gate_from_file_existence`）。

- `allowed_grades` 用**显式集合**判定（`grade in frozenset`），绝不做字符串大小比较。
- `applicability_results` 是独立回执集合（每条 `{binding_id, applicability, scope_hash,
  reason_code}`），**不写入** `constraint_results`；合法的 `not_applicable` 才从 `ExpectedB`
  排除，缺失/类型不符/条件未知 ⇒ `unknown`/`error` 并阻断（D11、ADR-005 §二.1）。
- `proposition_lockable(r)` 是单命题可锁谓词（ADR-005 §二.2）：`availability`、显式
  `allowed_grades`、`selected_base_certificate`（文档叶数 / verified / 外部与纯世界策略）、
  两个未消解计数必须全过；弱反驳降级后计数仍 > 0 ⇒ 不可锁。
- `Materializer.materialize()`：**在写任何状态之前**执行唯一 P7 前置检查
  （`type=="CHOICE"` 节点集合恰等于 `expected_choice_ids`、基数 1、P7 架构选型），
  否则 `StructuredInputError(code="unsupported_choice_set")`，不进入物化/staging。
- `atomic_publish()` / `quarantine_staging()`：staging → release 单次原子 rename；
  失败现场移入 `quarantine/failed-staging-<label>/` 并写 `QUARANTINE.json`。
"""
from __future__ import annotations

import copy
import os
import pathlib
from dataclasses import dataclass
from typing import Any, Iterable

from unified_layer_poc.assess import StructuredInputError
from unified_layer_poc.canonical import canonical_json, sha256_ref

_NODE_TYPE_CHOICE = "CHOICE"
_NODE_TYPE_OPTION = "OPTION"

#: 默认基线允许档位（显式集合；W3 的 `assumed` 不在内）。
BASELINE_ALLOWED_GRADES = frozenset({"closed", "supported"})
_APPLICABILITY_VALUES = ("applicable", "not_applicable", "unknown", "error")


@dataclass(frozen=True)
class PropositionPolicy:
    """一个必需命题的冻结策略（ADR-005 §二.1–§二.2）。"""

    proposition_id: str
    choice_id: str
    proposed_option_id: str
    allowed_grades: frozenset = BASELINE_ALLOWED_GRADES
    allow_external: bool = False
    allow_world_only: bool = False
    min_document_leaf_count: int = 1
    require_all_document_leaves_verified: bool = True
    allow_l5_uncompiled: bool = False


def _coerce_allowed_grades(value: Any) -> frozenset:
    if isinstance(value, (str, bytes)):
        raise ValueError("allowed_grades must be an explicit collection, not a string")
    return frozenset(value)


def _coerce_prop_policy(raw: PropositionPolicy | dict) -> PropositionPolicy:
    if isinstance(raw, PropositionPolicy):
        return raw
    return PropositionPolicy(
        proposition_id=raw["proposition_id"],
        choice_id=raw["choice_id"],
        proposed_option_id=raw["proposed_option_id"],
        allowed_grades=_coerce_allowed_grades(raw.get("allowed_grades", BASELINE_ALLOWED_GRADES)),
        allow_external=bool(raw.get("allow_external", False)),
        allow_world_only=bool(raw.get("allow_world_only", False)),
        min_document_leaf_count=int(raw.get("min_document_leaf_count", 1)),
        require_all_document_leaves_verified=bool(
            raw.get("require_all_document_leaves_verified", True)),
        allow_l5_uncompiled=bool(raw.get("allow_l5_uncompiled", False)),
    )


def _resolve_path(subject: Any, path: str) -> tuple[Any, bool]:
    cur = subject
    for part in str(path).split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None, False
        cur = cur[part]
    return cur, True


def _leaf_ids(leaves: Any) -> list[str]:
    if not isinstance(leaves, list):
        return []
    return [leaf["node_id"] for leaf in leaves
            if isinstance(leaf, dict) and isinstance(leaf.get("node_id"), str)]


class GatePolicy:
    """冻结义务全集 + 单命题可锁谓词 + 选项授权（纯判定，无 I/O）。"""

    def __init__(
        self,
        *,
        expected_mandatory_binding_ids: Iterable[str] = (),
        required_propositions: Iterable[PropositionPolicy | dict] = (),
        expected_choice_ids: Iterable[str] = (),
        expected_params_hashes: dict[str, str] | None = None,
        allowed_options_by_choice: dict[str, Iterable[str]] | None = None,
    ) -> None:
        ids = list(expected_mandatory_binding_ids)
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate expected mandatory binding ids")
        self.expected_mandatory_binding_ids = frozenset(ids)
        self.required_propositions = tuple(_coerce_prop_policy(p) for p in required_propositions)
        self.expected_choice_ids = frozenset(expected_choice_ids)
        self.expected_params_hashes = dict(expected_params_hashes or {})
        self.allowed_options_by_choice = {
            k: frozenset(v) for k, v in (allowed_options_by_choice or {}).items()
        }

    # ---- 适用性（D11）--------------------------------------------------------

    def applicability_pass(self, bindings: Iterable[dict], subject: dict) -> list[dict]:
        """按冻结 scope 与冻结上下文给出独立适用性回执（不写 `constraint_results`）。

        回执：`{binding_id, applicability, scope_hash, reason_code}`；
        `applicability ∈ {applicable, not_applicable, unknown, error}`。
        """
        receipts: list[dict] = []
        for binding in bindings:
            binding_id = binding.get("rule_id")
            scope = binding.get("scope")
            scope_hash = sha256_ref(canonical_json(scope)) if isinstance(scope, dict) else ""
            if not isinstance(scope, dict):
                receipts.append({"binding_id": binding_id, "applicability": "error",
                                 "scope_hash": scope_hash, "reason_code": "scope_malformed"})
                continue
            conditions = scope.get("conditions", [])
            if not isinstance(conditions, list):
                receipts.append({"binding_id": binding_id, "applicability": "error",
                                 "scope_hash": scope_hash, "reason_code": "scope_malformed"})
                continue
            if not conditions:
                receipts.append({"binding_id": binding_id, "applicability": "applicable",
                                 "scope_hash": scope_hash, "reason_code": "no_scope_conditions"})
                continue
            outcome = ("applicable", "scope_conditions_met")
            for cond in conditions:
                if not isinstance(cond, dict) or "path" not in cond or "equals" not in cond:
                    outcome = ("error", "scope_condition_malformed")
                    break
                value, found = _resolve_path(subject, cond["path"])
                if not found:
                    outcome = ("unknown", "scope_field_missing")
                    break
                if value != cond["equals"]:
                    outcome = ("not_applicable", "scope_condition_not_met")
                    break
            receipts.append({"binding_id": binding_id, "applicability": outcome[0],
                             "scope_hash": scope_hash, "reason_code": outcome[1]})
        return sorted(receipts, key=lambda r: (str(r.get("binding_id")), r.get("scope_hash", "")))

    # ---- 单命题可锁谓词（ADR-005 §二.2）--------------------------------------

    def proposition_lockable(self, result: dict, policy: PropositionPolicy | dict | None = None) -> bool:
        """单命题可锁谓词：直接读 `assess` 输出字段，不自行重数（ADR-005 §二.2）。"""
        if not isinstance(result, dict):
            return False
        pol = _coerce_prop_policy(policy) if policy is not None else PropositionPolicy(
            proposition_id="", choice_id="", proposed_option_id="",
            allowed_grades=BASELINE_ALLOWED_GRADES,
        )
        if result.get("availability") != "compiled" and not pol.allow_l5_uncompiled:
            return False
        if result.get("grade") not in pol.allowed_grades:
            return False
        certificate = result.get("selected_base_certificate")
        if not isinstance(certificate, dict):
            return False
        doc_ids = _leaf_ids(certificate.get("document_leaves"))
        ext_ids = _leaf_ids(certificate.get("external_leaves"))
        if len(doc_ids) < pol.min_document_leaf_count:
            return False
        if ext_ids and not pol.allow_external:
            return False
        if ext_ids and not doc_ids and not pol.allow_world_only:
            return False
        if pol.require_all_document_leaves_verified:
            # 纯外部证书不得让「文档叶全 verified」空集恒真
            if not doc_ids:
                return False
            asserted = {g.get("target") for g in (result.get("gaps") or [])
                        if isinstance(g, dict) and g.get("type") == "evidence_asserted"}
            if any(nid in asserted for nid in doc_ids):
                return False
        if result.get("unresolved_rebuttal_count") != 0:
            return False
        if result.get("unresolved_world_conflict_count") != 0:
            return False
        return True

    # ---- 选项授权（ADR-005 §二.3）--------------------------------------------

    def evaluate_option(
        self,
        option: str,
        *,
        constraint_results: Iterable[dict],
        assess_results: dict[str, dict] | None = None,
        applicability_results: Iterable[dict] | None = None,
        bindings: Iterable[dict] | None = None,
        subject: dict | None = None,
        choice_id: str | None = None,
    ) -> dict:
        """单个 `(choice_id, proposed_option_id)` 的精确授权与 reason_codes。"""
        reasons: list[str] = []
        expected = set(self.expected_mandatory_binding_ids)
        provided: dict[str, list[dict]] = {}
        if applicability_results is not None:
            for receipt in applicability_results:
                provided.setdefault(receipt.get("binding_id"), []).append(receipt)

        if provided and (bindings is None or subject is None):
            reasons.append("applicability_not_verifiable")

        if bindings is not None and subject is not None:
            computed = self.applicability_pass(bindings, subject)
            computed_by = {r["binding_id"]: r for r in computed}
            for bid, receipts in provided.items():
                if len(receipts) != 1:
                    reasons.append("duplicate_applicability_result")
                    continue
                got = receipts[0]
                want = computed_by.get(bid)
                if (want is None or got.get("applicability") != want["applicability"]
                        or got.get("reason_code") != want["reason_code"]):
                    reasons.append("applicability_mismatch")
            receipts_all = computed
        else:
            receipts_all = [r for rs in provided.values() for r in rs]

        excluded: set[str] = set()
        for receipt in receipts_all:
            bid = receipt.get("binding_id")
            applicability = receipt.get("applicability")
            if bid not in expected:
                continue
            if applicability == "not_applicable" and receipt.get("reason_code") == "scope_condition_not_met":
                excluded.add(bid)
            elif applicability in ("unknown", "error"):
                reasons.append(f"applicability_{applicability}")

        required = sorted(expected - excluded)

        by_binding: dict[str, list[dict]] = {}
        for entry in constraint_results or []:
            by_binding.setdefault(entry.get("binding_id"), []).append(entry)
        for bid in sorted(excluded):
            if bid in by_binding:
                reasons.append("not_applicable_in_constraint_results")
        for bid in sorted(by_binding):
            if bid not in expected:
                reasons.append("unexpected_constraint_result")
        for bid in required:
            entries = by_binding.get(bid, [])
            if not entries:
                reasons.append("missing_constraint_result")
                continue
            if len(entries) > 1:
                reasons.append("duplicate_constraint_result")
                continue
            entry = entries[0]
            if entry.get("result") != "pass":
                reasons.append(f"constraint_{entry.get('result')}")
            want_hash = self.expected_params_hashes.get(bid)
            if want_hash is not None and entry.get("params_hash") != want_hash:
                reasons.append("params_hash_mismatch")

        for pol in self.required_propositions:
            if pol.proposed_option_id != option:
                continue
            if choice_id is not None and pol.choice_id != choice_id:
                continue
            if not assess_results or pol.proposition_id not in assess_results:
                reasons.append("missing_assess_result")
                continue
            if not self.proposition_lockable(assess_results[pol.proposition_id], pol):
                reasons.append("proposition_not_lockable")

        if choice_id is not None and choice_id in self.allowed_options_by_choice:
            if option not in self.allowed_options_by_choice[choice_id]:
                reasons.append("option_not_delegated")

        unique = sorted(set(reasons))
        return {"choice_id": choice_id, "proposed_option_id": option,
                "allowed": not unique, "reason_codes": unique}

    def allowed(self, option: str, **kwargs) -> bool:
        """`evaluate_option(...)["allowed"]` 的布尔入口。"""
        return self.evaluate_option(option, **kwargs)["allowed"]


# ---- `UnifiedRunEnvelope`（ADR-005 §一；design.md §3 落点、§5.6 键集）---------

#: envelope 必备顶层键（ADR-005 §一 + design.md §5.6 的**额外固定项**）。
ENVELOPE_REQUIRED_KEYS = (
    "schema_version", "run_id", "mode", "input_manifest", "layer_runs",
    "constraint_results", "applicability_results", "assess_results",
    "design_grounding_report_hash", "hypothesis_channel", "existing_domain_checks",
    "gate_decision", "artifacts", "telemetry", "envelope_hash",
)
#: 可选顶层键（仅提议草稿子分支携带）。
ENVELOPE_OPTIONAL_KEYS = ("branch_kind",)
#: 哈希域外键：`telemetry`（非确定性指标）+ `envelope_hash` 自身。
ENVELOPE_HASH_EXCLUDED_KEYS = ("telemetry", "envelope_hash")
#: 运行模式取值域（ADR-005 §一）。
ENVELOPE_MODES = ("baseline", "kb_constrained", "world_assisted")
#: `gate_decision.knowledge_gate` 取值域（D11：baseline ⇒ `not_applicable`）。
KNOWLEDGE_GATE_VALUES = ("not_applicable", "applied", "blocked")
#: 提议草稿子分支标识（ADR-005 §一）。
HYPOTHESIS_BRANCH_KIND = "hypothesis_draft"


def envelope_hash(payload: dict) -> str:
    """envelope 的完整 SHA-256（`telemetry` 与 `envelope_hash` 自身在哈希域外）。"""
    body = {k: v for k, v in payload.items() if k not in ENVELOPE_HASH_EXCLUDED_KEYS}
    return sha256_ref(canonical_json(body))


def build_assess_result_entry(
    *,
    proposition_id: str,
    target_id: str,
    assessment_result: dict,
    result_hash: str,
) -> dict:
    """envelope 的 `assess_results[]` 条目（ADR-005 §一 + design.md D5）。

    条目 = `AssessResult` 的字段 + `proposition_id` / `target_id` / **`result_hash`**
    （`result_hash` 是 envelope 侧字段，**不**写回 `AssessResult` ⇒ 无自引用）。
    """
    entry = dict(assessment_result)
    entry["proposition_id"] = proposition_id
    entry["target_id"] = target_id
    entry["result_hash"] = result_hash
    return entry


def build_unified_run_envelope(
    *,
    schema_version: str,
    run_id: str,
    mode: str,
    input_manifest: dict,
    layer_runs: Iterable[dict],
    constraint_results: Iterable[dict],
    applicability_results: Iterable[dict],
    assess_results: Iterable[dict],
    design_grounding_report_hash: str | None,
    hypothesis_channel: dict,
    existing_domain_checks: Iterable[dict],
    gate_decision: dict,
    artifacts: dict,
    telemetry: dict | None = None,
    branch_kind: str | None = None,
) -> dict:
    """组装权威运行包络（ADR-005 §一；design.md §5.6）。

    - 顶层键集合**封闭**：`ENVELOPE_REQUIRED_KEYS` 全在 + 可选 `branch_kind`；
    - `telemetry` 与 `envelope_hash` **不进哈希域**（`envelope_hash` 只覆盖其余键）；
    - `gate_decision.knowledge_gate` 必填（D11：baseline ⇒ `not_applicable`）。
    """
    if mode not in ENVELOPE_MODES:
        raise StructuredInputError("envelope_invalid_mode", f"未知运行模式: {mode}")
    if branch_kind is not None and branch_kind != HYPOTHESIS_BRANCH_KIND:
        raise StructuredInputError("envelope_invalid_branch_kind",
                                   f"未知分支标识: {branch_kind}")
    knowledge_gate = (gate_decision or {}).get("knowledge_gate")
    if knowledge_gate not in KNOWLEDGE_GATE_VALUES:
        raise StructuredInputError(
            "envelope_invalid_knowledge_gate",
            f"gate_decision.knowledge_gate 取值非法: {knowledge_gate!r}")
    payload: dict[str, Any] = {
        "schema_version": schema_version,
        "run_id": run_id,
        "mode": mode,
        "input_manifest": input_manifest,
        "layer_runs": [dict(x) for x in layer_runs],
        "constraint_results": [dict(x) for x in constraint_results],
        "applicability_results": [dict(x) for x in applicability_results],
        "assess_results": [dict(x) for x in assess_results],
        "design_grounding_report_hash": design_grounding_report_hash,
        "hypothesis_channel": dict(hypothesis_channel),
        "existing_domain_checks": [dict(x) for x in existing_domain_checks],
        "gate_decision": dict(gate_decision),
        "artifacts": dict(artifacts),
        "telemetry": dict(telemetry or {}),
    }
    if branch_kind is not None:
        payload["branch_kind"] = branch_kind
    missing = [k for k in ENVELOPE_REQUIRED_KEYS
               if k not in payload and k != "envelope_hash"]
    if missing:
        raise StructuredInputError("envelope_incomplete",
                                   "envelope 缺必备键: " + ",".join(missing))
    payload["envelope_hash"] = envelope_hash(payload)
    return payload


# ---- 状态物化与四元组（ADR-005 §二.3、§三）-----------------------------------


def four_tuple_consistent(graph: dict, choice_id: str, proposed_option_id: str) -> tuple[bool, list[str]]:
    """机判四元组 `proposed == recommendation.option == chosen == selected_as 源 OPTION`。"""
    reasons: list[str] = []
    nodes = [n for n in graph.get("nodes", []) if isinstance(n, dict)]
    choice = next((n for n in nodes if n.get("id") == choice_id and n.get("type") == _NODE_TYPE_CHOICE), None)
    if choice is None:
        return False, ["choice_missing"]
    option_ids = {o.get("option_id") for o in choice.get("options", []) if isinstance(o, dict)}
    if proposed_option_id not in option_ids:
        reasons.append("proposed_option_not_in_choice")
    recommended = (choice.get("recommendation") or {}).get("option")
    if recommended != proposed_option_id:
        reasons.append("recommendation_mismatch")
    chosen = choice.get("chosen")
    if chosen is not None and chosen != proposed_option_id:
        reasons.append("chosen_mismatch")
    selected_sources = {e.get("from") for e in graph.get("edges", [])
                        if isinstance(e, dict) and e.get("type") == "selected_as"}
    if proposed_option_id not in selected_sources:
        reasons.append("selected_as_missing")
    if len(selected_sources - {proposed_option_id}) > 0:
        reasons.append("multiple_selected_as_sources")
    option_node_ids = {n.get("id") for n in nodes if n.get("type") == _NODE_TYPE_OPTION}
    owned = {e.get("from") for e in graph.get("edges", [])
             if isinstance(e, dict) and e.get("type") in ("selected_as", "rejected_in")}
    if any(nid not in owned for nid in option_node_ids):
        reasons.append("option_without_ownership")
    return (not reasons), sorted(reasons)


class Materializer:
    """PoC 唯一确定性状态物化器（ADR-005 §三；诚实委派策略，禁 `user_chosen`/`human`）。"""

    def __init__(self, *, expected_choice_ids: Iterable[str]) -> None:
        self.expected_choice_ids = frozenset(expected_choice_ids)
        self.staging_entered = False

    def _precheck_choice_set(self, graph: dict) -> tuple[dict, list[str]]:
        nodes = [n for n in graph.get("nodes", []) if isinstance(n, dict)]
        choice_nodes = [n for n in nodes if n.get("type") == _NODE_TYPE_CHOICE]
        choice_ids = [n.get("id") for n in choice_nodes]
        if len(self.expected_choice_ids) != 1 or set(choice_ids) != set(self.expected_choice_ids):
            raise StructuredInputError(
                "unsupported_choice_set",
                "发布目标图的 CHOICE 集合须恰等于 expected_choice_ids（基数 1）",
                {"choice_ids": sorted(choice_ids),
                 "expected_choice_ids": sorted(self.expected_choice_ids)},
            )
        option_node_ids = {n.get("id") for n in nodes if n.get("type") == _NODE_TYPE_OPTION}
        choice = choice_nodes[0]
        option_ids = [o.get("option_id") for o in choice.get("options", []) if isinstance(o, dict)]
        if not option_ids or not all(oid in option_node_ids for oid in option_ids):
            raise StructuredInputError(
                "unsupported_choice_set",
                "唯一 CHOICE 须为 P7 架构选型（options[].option_id 全部命中 OPTION 节点）",
                {"choice_id": choice.get("id")},
            )
        return choice, option_ids

    def materialize(self, graph: dict, *, proposed_option_id: str | None = None) -> dict:
        """前置检查 → 四元组机判 → 写入委派状态；返回新图（不改入参）。"""
        choice, _option_ids = self._precheck_choice_set(graph)
        choice_id = choice.get("id")
        option = proposed_option_id or (choice.get("recommendation") or {}).get("option")
        if not option:
            raise StructuredInputError(
                "no_preselected_option", "缺少获准 option",
                {"choice_id": choice_id},
            )
        ok, reasons = four_tuple_consistent(graph, choice_id, option)
        if not ok:
            raise StructuredInputError(
                "four_tuple_mismatch", "四元组不一致: " + ",".join(reasons),
                {"choice_id": choice_id, "proposed_option_id": option, "reasons": reasons},
            )
        materialized = copy.deepcopy(graph)
        for node in materialized.get("nodes", []):
            if not isinstance(node, dict):
                continue
            if node.get("id") == choice_id and node.get("type") == _NODE_TYPE_CHOICE:
                node["chosen"] = option
                node["status"] = "defaulted"
            elif node.get("type") == "ADR":
                node["status"] = "accepted"
                node["approved_by"] = "self"
        self.staging_entered = True
        return materialized


# ---- staging / quarantine 原子链（ADR-004 §四.2）------------------------------


def atomic_publish(staging_dir: str | pathlib.Path, release_dir: str | pathlib.Path) -> pathlib.Path:
    """把已完成链的 staging 目录**单次原子 rename** 为尚不存在的 `release/`。"""
    staging = pathlib.Path(staging_dir)
    release = pathlib.Path(release_dir)
    if release.exists():
        raise StructuredInputError("release_already_exists", f"release 目录已存在: {release}")
    if not staging.is_dir():
        raise StructuredInputError("staging_missing", f"staging 目录不存在: {staging}")
    if not (staging / "release-manifest.json").is_file():
        raise StructuredInputError("release_manifest_missing",
                                   "staging 内缺少最后写入的 release-manifest.json")
    os.rename(staging, release)
    return release


def quarantine_staging(
    staging_dir: str | pathlib.Path,
    quarantine_root: str | pathlib.Path,
    record: dict,
    *,
    label: str,
) -> pathlib.Path:
    """把失败的 staging 整体移入 `quarantine/failed-staging-<label>/` 并写 QUARANTINE.json。"""
    staging = pathlib.Path(staging_dir)
    if not staging.is_dir():
        raise StructuredInputError("staging_missing", f"staging 目录不存在: {staging}")
    if record.get("loop_stop_reason") != "publishable_candidate_found":
        raise StructuredInputError(
            "invalid_loop_stop_reason",
            "进入 staging 的前提即已找到获准候选 ⇒ quarantine 的 loop_stop_reason 恒为 publishable_candidate_found",
        )
    if record.get("handoff_publishable") is not False:
        raise StructuredInputError("invalid_quarantine_record",
                                   "quarantine 必须记 handoff_publishable=false")
    if "staging_failure_reason" not in record or "candidate_attempt_chain_hash" not in record:
        raise StructuredInputError("invalid_quarantine_record",
                                   "QUARANTINE.json 缺 staging_failure_reason/chain_hash")
    root = pathlib.Path(quarantine_root)
    root.mkdir(parents=True, exist_ok=True)
    target = root / f"failed-staging-{label}"
    if target.exists():
        raise StructuredInputError("quarantine_target_exists", f"目标已存在: {target}")
    os.rename(staging, target)
    tmp = target / ".QUARANTINE.json.tmp"
    tmp.write_bytes(canonical_json(record))
    os.replace(tmp, target / "QUARANTINE.json")
    return target
