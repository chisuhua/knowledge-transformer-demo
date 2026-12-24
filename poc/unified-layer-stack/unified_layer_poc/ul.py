"""`UL1–UL6` 唯一实现（判定式真源：`docs/architecture/unified-layer-poc-predicates.md`）。

本模块只提供 **唯一一份** PoC 跨域谓词实现；编号集合与真源 §1 总表完全相等
（`UL1`..`UL6`），不新增编号、不复制真源判定式文本（只读真源、代码实现）。
每个谓词消费**结构化证据**并返回 `{predicate_id, passed, reason_codes}`；
所有重算/哈希核对字段由调用方从实际对象字节取得，不采信 envelope 自报（§2 重算原则）。
"""
from __future__ import annotations

from typing import Any

from unified_layer_poc.canonical import canonical_json
from unified_layer_poc.gate import GatePolicy, PropositionPolicy
from unified_layer_poc.orchestrator import pollution_verdict

UL_IDS = ("UL1", "UL2", "UL3", "UL4", "UL5", "UL6")
PREDICATE_NAMES = {
    "UL1": "namespace_and_branch_isolation",
    "UL2": "role_context_pack_closure",
    "UL3": "rule_authority_and_obligation_closure",
    "UL4": "gate_release_consistency",
    "UL5": "proposition_certificate_alignment",
    "UL6": "deterministic_replay",
}
_HARD_BINDING_STATUS = frozenset({"registered", "human_approved"})
_RESULT_ENUM = frozenset({"pass", "fail", "unknown", "error"})
_APPLICABILITY_ENUM = frozenset({"applicable", "not_applicable", "unknown", "error"})


def _result(predicate_id: str, reasons: list[str], *, applicable: bool = True) -> dict:
    out = {"predicate_id": predicate_id, "passed": not reasons,
           "reason_codes": sorted(set(reasons))}
    if not applicable:
        out["applicable"] = False
    return out


def ul1_namespace_and_branch_isolation(evidence: dict) -> dict:
    reasons: list[str] = []
    allowed = set(evidence.get("allowed_sources") or [])
    reads = set(evidence.get("actual_read_requests") or [])
    if not reads <= allowed:
        reasons.append("namespace_violation")
    if set(evidence.get("snapshot_proposal_ids") or []):
        reasons.append("proposal_in_snapshot")
    formal = set(evidence.get("formal_basis_namespaces") or allowed)
    if not set(evidence.get("positive_basis_namespaces") or []) <= formal:
        reasons.append("proposal_basis_violation")

    events = evidence.get("proposal_events") or {}
    verdict = pollution_verdict(
        generated=events.get("generated") or (),
        written=events.get("written") or (),
        read=events.get("read") or (),
        injected=events.get("injected") or (),
    )
    branch_kind = evidence.get("branch_kind")
    contains = evidence.get("contains_unreviewed_proposal")
    if verdict["T"]:
        if branch_kind != "hypothesis_draft" or contains is not True:
            reasons.append("branch_kind_inconsistent")
        if evidence.get("handoff_publishable") is True:
            reasons.append("dirty_branch_publishable")
    else:
        if branch_kind != "clean" or contains is not False:
            reasons.append("branch_kind_inconsistent")
        if evidence.get("world_propose_call_count", 0) != 0:
            reasons.append("clean_branch_proposal_calls")
    return _result("UL1", reasons)


def ul2_role_context_pack_closure(evidence: dict) -> dict:
    reasons: list[str] = []
    expected = set(evidence.get("expected_view_refs") or [])
    rendered = set(evidence.get("rendered_context_refs") or [])
    actual = set(evidence.get("actual_view_refs") or [])
    if not rendered <= expected:
        reasons.append("rendered_outside_view")
    if actual != rendered:
        reasons.append("actual_view_mismatch")
    if list(evidence.get("render_block_hashes") or []) != list(
            evidence.get("request_block_hashes") or []):
        reasons.append("request_block_mismatch")
    if not set(evidence.get("referenced_context_ids") or []) <= expected:
        reasons.append("referenced_outside_view")
    if list(evidence.get("content_hash_mismatches") or []):
        reasons.append("content_hash_mismatch")
    if evidence.get("quote_verified") is not True:
        reasons.append("quote_check_failed")
    return _result("UL2", reasons)


def _applicability_match(given: list[dict], recomputed: list[dict]) -> bool:
    def key(receipt: dict) -> tuple:
        return (receipt.get("binding_id"), receipt.get("applicability"),
                receipt.get("reason_code"))
    return sorted(key(r) for r in given) == sorted(key(r) for r in recomputed)


def ul3_rule_authority_and_obligation_closure(evidence: dict) -> dict:
    reasons: list[str] = []
    expected_ids = set(evidence.get("expected_applicable_ids") or [])
    receipts = list(evidence.get("applicability_receipts") or [])
    recomputed = list(evidence.get("recomputed_applicability") or [])
    if not _applicability_match(receipts, recomputed):
        reasons.append("applicability_mismatch")
    for receipt in receipts:
        applicability = receipt.get("applicability")
        if applicability not in _APPLICABILITY_ENUM:
            reasons.append("applicability_invalid")
        if applicability == "not_applicable":
            if receipt.get("reason_code") != "scope_condition_not_met":
                reasons.append("applicability_invalid")
            if receipt.get("binding_id") in expected_ids:
                reasons.append("not_applicable_in_constraint_results")

    frozen = evidence.get("frozen_pool") or {}
    statuses = evidence.get("binding_status_by_id") or {}
    results = list(evidence.get("constraint_results") or [])
    by_id: dict[str, list[dict]] = {}
    for entry in results:
        by_id.setdefault(entry.get("binding_id"), []).append(entry)
    for bid in sorted(by_id):
        if len(by_id[bid]) > 1:
            reasons.append("duplicate_obligation")
        if bid not in expected_ids:
            reasons.append("unexpected_obligation")
    for bid in sorted(expected_ids):
        entries = by_id.get(bid, [])
        if not entries:
            reasons.append("missing_obligation")
            continue
        entry = entries[0]
        if entry.get("result") not in _RESULT_ENUM:
            reasons.append("result_not_recomputed")
        if entry.get("recomputed_result") != entry.get("result"):
            reasons.append("result_not_recomputed")
        if entry.get("result") != "pass":
            reasons.append("mandatory_not_pass")
        if statuses.get(bid) not in _HARD_BINDING_STATUS:
            reasons.append("binding_not_authoritative")
        frozen_entry = frozen.get(bid)
        if not isinstance(frozen_entry, dict) or any(
            entry.get(k) != frozen_entry.get(k)
            for k in ("rule_version", "params_hash", "source_anchor_hash")
        ):
            reasons.append("params_or_version_mismatch")
    return _result("UL3", reasons)


def _gate_decision_matches(reported: list[dict], recomputed: list[dict]) -> bool:
    def norm(rows: list[dict]) -> list[tuple]:
        return sorted((r.get("choice_id"), r.get("proposed_option_id"), bool(r.get("allowed")))
                      for r in rows)
    return norm(reported) == norm(recomputed)


def ul4_gate_release_consistency(evidence: dict) -> dict:
    reasons: list[str] = []
    expected_choices = set(evidence.get("expected_choice_ids") or [])
    gate_decision = evidence.get("gate_decision") or {}
    recomputed_gate = evidence.get("recomputed_gate") or {}
    reported_rows = list(gate_decision.get("per_choice") or [])
    recomputed_rows = list(recomputed_gate.get("per_choice") or [])
    if not _gate_decision_matches(reported_rows, recomputed_rows):
        reasons.append("gate_decision_mismatch")
    if gate_decision.get("handoff_publishable") != recomputed_gate.get("handoff_publishable"):
        reasons.append("gate_decision_mismatch")

    # 全有或全无：每个 expected choice 必须有唯一被授权选项
    authorized_choices = {}
    for row in recomputed_rows:
        if row.get("allowed") and row.get("proposed_option_id"):
            authorized_choices.setdefault(row.get("choice_id"), set()).add(
                row.get("proposed_option_id"))
    all_choices_authorized = (
        expected_choices == set(authorized_choices)
        and all(len(v) == 1 for v in authorized_choices.values())
    )
    h1 = evidence.get("staging_graph_hash")
    h2 = evidence.get("report_graph_hash")
    h3 = evidence.get("post_assess_design_snapshot_hash")
    native = evidence.get("native_chain") or {}
    should_publish = bool(
        all_choices_authorized
        and evidence.get("pre_gate_conditions_ok") is True
        and evidence.get("post_materialization_conditions_ok") is True
        and h1 and h1 == h2 == h3
        and native.get("all_exit_codes_zero") is True
        and native.get("reports_consistent") is True
        and evidence.get("usage_log_receipts_complete") is True
    )
    if (recomputed_gate.get("handoff_publishable") is True) != should_publish:
        reasons.append("publishable_miscalculated")

    chain_hash = evidence.get("candidate_attempt_chain_hash")
    terminal = evidence.get("terminal_evidence")
    if not isinstance(terminal, dict) or terminal.get("candidate_attempt_chain_hash") != chain_hash:
        reasons.append("attempt_chain_mismatch")
    if evidence.get("handoff_outside_release") is True:
        reasons.append("handoff_outside_release")

    if not should_publish:
        if evidence.get("release_present") is True:
            reasons.append("release_present_when_not_publishable")
        quarantine = evidence.get("quarantine_record")
        if quarantine is not None:
            if terminal.get("loop_stop_reason") != "publishable_candidate_found":
                reasons.append("quarantine_stop_reason_invalid")
            if quarantine.get("handoff_publishable") is not False:
                reasons.append("quarantine_publishable_flag_invalid")
            if not quarantine.get("staging_failure_reason"):
                reasons.append("quarantine_failure_reason_missing")
        else:
            draft = evidence.get("draft_diagnostics") or {}
            if draft.get("diagnostic") is not True or draft.get("publishable") is not False:
                reasons.append("draft_diagnostics_invalid")
            if draft.get("synthetic_selection") is not True:
                reasons.append("draft_diagnostics_invalid")
            if draft.get("loop_stop_reason") == "publishable_candidate_found" or not draft.get(
                    "loop_stop_reason"):
                reasons.append("draft_loop_stop_reason_invalid")
        return _result("UL4", reasons)

    # 发布许可成立：release/manifest 与哈希链必须逐项对账
    if evidence.get("release_present") is not True:
        reasons.append("release_missing")
    manifest = evidence.get("release_manifest")
    if not isinstance(manifest, dict):
        reasons.append("release_manifest_missing")
    else:
        if manifest.get("loop_stop_reason") != "publishable_candidate_found":
            reasons.append("manifest_loop_stop_reason_invalid")
        if manifest.get("publication_scope") != "example_equivalent_handoff":
            reasons.append("manifest_scope_invalid")
        s7 = manifest.get("s7_release")
        if not isinstance(s7, dict) or s7.get("status") != "not_evaluated":
            reasons.append("manifest_s7_invalid")
        recomputed = evidence.get("manifest_recomputed_hashes") or {}
        for key in ("native_handoff_sha256", "native_design_hash", "bundle_hash", "report_hash"):
            if not manifest.get(key) or manifest.get(key) != recomputed.get(key):
                reasons.append("manifest_hash_mismatch")
        if manifest.get("candidate_attempt_chain_hash") != chain_hash:
            reasons.append("attempt_chain_mismatch")
    if evidence.get("handoff_approved_by") != "self":
        reasons.append("handoff_approved_by_invalid")
    return _result("UL4", reasons)


def _proposition_policy(raw: dict) -> PropositionPolicy:
    return PropositionPolicy(
        proposition_id=raw.get("proposition_id", ""),
        choice_id=raw.get("choice_id", ""),
        proposed_option_id=raw.get("proposed_option_id", ""),
        allowed_grades=frozenset(raw.get("allowed_grades", ("closed", "supported"))),
        allow_external=bool(raw.get("allow_external", False)),
        allow_world_only=bool(raw.get("allow_world_only", False)),
        min_document_leaf_count=int(raw.get("min_document_leaf_count", 1)),
        require_all_document_leaves_verified=bool(
            raw.get("require_all_document_leaves_verified", True)),
        allow_l5_uncompiled=bool(raw.get("allow_l5_uncompiled", False)),
    )


def ul5_proposition_certificate_alignment(evidence: dict) -> dict:
    reasons: list[str] = []
    policy_gate = GatePolicy()
    recomputed = {r.get("proposition_id"): r for r in (evidence.get("recomputed") or [])}
    cited = list(evidence.get("assess_results") or [])
    for required in evidence.get("required_props") or []:
        prop_id = required.get("proposition_id")
        matches = [r for r in cited if r.get("proposition_id") == prop_id]
        if len(matches) == 0:
            reasons.append("missing_proposition_result")
            continue
        if len(matches) > 1:
            reasons.append("duplicate_proposition_result")
            continue
        entry = matches[0]
        if entry.get("target_id") != prop_id:
            reasons.append("target_mismatch")
        if entry.get("has_final_grade") is True:
            reasons.append("extra_final_grade")
        rec = recomputed.get(prop_id)
        if not isinstance(rec, dict) or rec.get("target_id") != prop_id:
            reasons.append("missing_recomputed_certificate")
        elif entry.get("result_hash") != rec.get("result_hash"):
            reasons.append("result_hash_mismatch")
        policy = _proposition_policy(dict(required, proposition_id=prop_id))
        if not policy_gate.proposition_lockable(entry, policy):
            reasons.append("certificate_policy_not_met")

    quad = evidence.get("quad") or {}
    option_space = set(quad.get("option_space") or [])
    proposed = quad.get("proposed_option")
    if proposed not in option_space:
        reasons.append("option_not_in_choice")
    if not (proposed == quad.get("recommendation_option") == quad.get("chosen")
            == quad.get("selected_as_source")):
        reasons.append("quad_mismatch")
    if quad.get("all_options_owned") is not True:
        reasons.append("option_without_ownership")
    return _result("UL5", reasons)


def ul6_deterministic_replay(evidence: dict) -> dict:
    if evidence.get("replay_mode") != "fixed_response":
        return _result("UL6", [], applicable=False)
    reasons: list[str] = []
    if canonical_json(evidence.get("first")) != canonical_json(evidence.get("second")):
        reasons.append("deterministic_payload_mismatch")
    if evidence.get("usage_ids_first") != evidence.get("usage_ids_second"):
        reasons.append("usage_id_mismatch")
    if evidence.get("usage_log_added_second", 0) != 0:
        reasons.append("usage_record_added")
    if evidence.get("response_mapping_consistent") is not True:
        reasons.append("response_mapping_mismatch")
    return _result("UL6", reasons)


_PREDICATES = {
    "UL1": ul1_namespace_and_branch_isolation,
    "UL2": ul2_role_context_pack_closure,
    "UL3": ul3_rule_authority_and_obligation_closure,
    "UL4": ul4_gate_release_consistency,
    "UL5": ul5_proposition_certificate_alignment,
    "UL6": ul6_deterministic_replay,
}


def evaluate_predicate(predicate_id: str, evidence: dict) -> dict:
    """按编号调用唯一实现（未知编号抛 KeyError，不静默通过）。"""
    return _PREDICATES[predicate_id](evidence)


__all__ = ["UL_IDS", "PREDICATE_NAMES", "evaluate_predicate"] + [
    f.__name__ for f in _PREDICATES.values()]
