"""路线 C 有界跨层重编译主环（ADR-002 §6.2；design.md D10）。

- **attempt 粒度**：attempt = 一个新候选图（`attempt_index` 递增）；单角色 **prompt 重试**
  在 attempt 内部（`role_retry_count`），**不**产生新 attempt、不消耗 `max_candidate_attempts`。
- **重入层级**：混合失败（L4 类 + L5 类）⇒ 重入最早失败层 **L3**；仅 L5 类 ⇒ 重入 **L5**
  （且**必须重跑 L4 预检** —— 若 L4 预检结论改变 ⇒ 升级为重入 L3）；仅 L4 类 ⇒ 重入 **L3**。
- **停机**：`max_candidate_attempts`（默认 3）；失败指纹键只取
  `(rule/binding 或 proposition ID, failure_code, target_path)`（**不含 candidate_hash**）；
  连续两个 attempt 指纹相同（初始候选 attempt 0 计入比较）⇒ `repeated_failure_fingerprint`。
- **诊断 author 预算**：`provisional_draft=true` 的 author 调用独立预算默认 **1**，不消耗
  `max_candidate_attempts`，输出只进 run 外临时沙箱，**绝不写回 `official/`**。
- **三终态证据**（互斥）：`draft/diagnostics.json` / `release/release-manifest.json` /
  `quarantine/failed-staging-*/QUARANTINE.json`。
- `feedback_packet()`：`ConstraintFeedback` **5 键白名单**，`authorized_source_refs` 为
  `BundleView` 授权来源的子集（K3 可见性过滤，越权引用被滤掉）。
"""
from __future__ import annotations

import pathlib
from dataclasses import dataclass, field
from typing import Iterable

from unified_layer_poc.canonical import canonical_json, sha256_ref

STOP_REASONS = (
    "publishable_candidate_found",
    "max_attempts_exhausted",
    "repeated_failure_fingerprint",
    "no_actionable_feedback",
    "evaluation_input_error",
)

TERMINAL_EVIDENCE = {
    "draft": "draft/diagnostics.json",
    "release": "release/release-manifest.json",
    "quarantine": "quarantine/failed-staging-*/QUARANTINE.json",
}

FEEDBACK_KEYS = (
    "target_design_ids", "rule_or_proposition_refs", "failure_codes",
    "target_paths", "authorized_source_refs",
)

_L4_LAYERS = frozenset({"L4"})
_L5_LAYERS = frozenset({"L5"})
_CHAIN_GENESIS = sha256_ref(canonical_json({"genesis": "candidate_attempt_chain"}))
#: 反馈可执行性判定用的**空视图**（只判失败集本身是否带可执行内容）。
_EMPTY_BUNDLE_VIEW = {"claims": [], "world_entries": [], "rule_bindings": []}


@dataclass(frozen=True)
class AttemptRecord:
    """一条候选 attempt 台账记录（前向链由 `attempt_chain` 计算）。"""

    attempt_id: str
    parent_candidate_hash: str
    feedback_packet_hash: str
    design_candidate_hash: str
    unresolved_failure_fingerprints: tuple = ()
    assess_result_hashes: tuple = ()
    gate_decision_hash: str = ""
    role_retry_count: int = 0

    def to_dict(self) -> dict:
        return {
            "attempt_id": self.attempt_id,
            "parent_candidate_hash": self.parent_candidate_hash,
            "feedback_packet_hash": self.feedback_packet_hash,
            "design_candidate_hash": self.design_candidate_hash,
            "unresolved_failure_fingerprints": list(self.unresolved_failure_fingerprints),
            "assess_result_hashes": list(self.assess_result_hashes),
            "gate_decision_hash": self.gate_decision_hash,
        }


@dataclass(frozen=True)
class RecompileResult:
    attempts: tuple
    reentry_layer: str | None
    reran_l4_precheck: bool
    stop_reason: str
    terminal_evidence: str
    terminal_evidence_paths: tuple = field(default_factory=tuple)
    candidate_attempt_chain_hash: str = ""


def classify_failures(failures: Iterable[dict]) -> dict:
    """按失败层分类（L4 类 / L5 类）。"""
    out = {"l4": [], "l5": [], "other": []}
    for failure in failures or []:
        layer = failure.get("layer")
        if layer in _L4_LAYERS:
            out["l4"].append(failure)
        elif layer in _L5_LAYERS:
            out["l5"].append(failure)
        else:
            out["other"].append(failure)
    return out


def next_reentry_layer(failures: Iterable[dict]) -> str | None:
    """D10：混合取最早失败层；仅 L4 ⇒ L3；仅 L5 ⇒ L5；无失败 ⇒ None。"""
    grouped = classify_failures(failures)
    has_l4, has_l5 = bool(grouped["l4"]), bool(grouped["l5"])
    if has_l4 and has_l5:
        return "L3"
    if has_l4:
        return "L3"
    if has_l5:
        return "L5"
    if grouped["other"]:
        return "L3"
    return None


def failure_fingerprint(failures: Iterable[dict]) -> str | None:
    """未解失败指纹：键只取 `(rule/binding 或 proposition ID, failure_code, target_path)`。"""
    keys = set()
    for failure in failures or []:
        ident = (failure.get("rule_id") or failure.get("proposition_id")
                 or failure.get("binding_id") or "")
        keys.add((str(ident), str(failure.get("failure_code", "")),
                  str(failure.get("target_path", ""))))
    if not keys:
        return None
    return sha256_ref(canonical_json(sorted(keys)))


def attempt_chain(records: Iterable[dict]) -> dict:
    """前向链接 `candidate_attempt_chain_hash`（每条记录纳入前一链哈希）。"""
    prev = _CHAIN_GENESIS
    out = []
    for record in records or []:
        entry = dict(record, parent_attempt_chain_hash=prev)
        prev = sha256_ref(canonical_json(entry))
        out.append(entry)
    return {"records": out, "candidate_attempt_chain_hash": prev}


def feedback_packet(failures: Iterable[dict], bundle_view: dict) -> dict:
    """`ConstraintFeedback` 5 键白名单；`authorized_source_refs` 过滤为 BundleView 子集。"""
    allowed: set[str] = set()
    for claim in bundle_view.get("claims") or []:
        if isinstance(claim, dict) and claim.get("claim_id"):
            allowed.add(claim["claim_id"])
    for world in bundle_view.get("world_entries") or []:
        if isinstance(world, dict) and world.get("world_ref"):
            allowed.add(world["world_ref"])
    for binding in bundle_view.get("rule_bindings") or []:
        src = binding.get("source_ref") if isinstance(binding, dict) else None
        if isinstance(src, dict):
            if src.get("claim_id"):
                allowed.add(src["claim_id"])
            if src.get("world_ref"):
                allowed.add(src["world_ref"])

    targets, refs, codes, paths, requested = set(), set(), set(), set(), set()
    for failure in failures or []:
        targets.update(failure.get("target_design_ids") or [])
        refs.update(failure.get("rule_or_proposition_refs") or [])
        for key in ("rule_id", "proposition_id", "binding_id"):
            if failure.get(key):
                refs.add(failure[key])
        if failure.get("failure_code"):
            codes.add(failure["failure_code"])
        if failure.get("target_path"):
            paths.add(failure["target_path"])
        requested.update(failure.get("authorized_source_refs") or [])

    return {
        "target_design_ids": sorted(targets),
        "rule_or_proposition_refs": sorted(refs),
        "failure_codes": sorted(codes),
        "target_paths": sorted(paths),
        "authorized_source_refs": sorted(requested & allowed),
    }


def diagnostic_draft_dir(run_root: str | pathlib.Path) -> pathlib.Path:
    """诊断 author 的 run 外临时沙箱目录（**绝不**落在 `official/` 内）。"""
    root = pathlib.Path(run_root)
    return root.parent / (root.name + "-diagnostic-sandbox")


class RecompileLoop:
    """有界重编译主环（模拟驱动的确定性骨架）。"""

    def __init__(self, *, max_candidate_attempts: int = 3,
                 max_diagnostic_author_calls: int = 1,
                 run_root: str | pathlib.Path = "run") -> None:
        self.max_candidate_attempts = max_candidate_attempts
        self.max_diagnostic_author_calls = max_diagnostic_author_calls
        self.diagnostic_author_calls = 0
        self.run_root = pathlib.Path(run_root)

    def request_diagnostic_author(self) -> bool:
        """申请一次诊断 author 调用（独立预算；默认 1）。"""
        if self.diagnostic_author_calls >= self.max_diagnostic_author_calls:
            return False
        self.diagnostic_author_calls += 1
        return True

    def _terminal(self, stop_reason: str, failures: list[dict]) -> tuple[str, tuple]:
        if stop_reason == "publishable_candidate_found":
            kind = "release"
        elif any(f.get("stage") == "staging" for f in failures):
            kind = "quarantine"
        else:
            kind = "draft"
        path = TERMINAL_EVIDENCE[kind]
        return path, (path,)

    def run(self, *, failures: Iterable[dict] | None = None,
            role_retry: bool = False,
            failure_sequence: list[list[dict]] | None = None) -> RecompileResult:
        """跑有界重试主环。

        `failure_sequence` 给出**逐 attempt 演化**的失败集（路线 C 的真实形态：
        每次 attempt 的反馈都不同）⇒ 可触发 `max_attempts_exhausted`；
        反馈**无可执行内容**（失败集不带 rule/proposition/failure_code/target_path）
        ⇒ `no_actionable_feedback` 停机（不空转烧 attempt 预算）。
        """
        failures = [dict(f) for f in (failures or [])]
        reentry_layer = next_reentry_layer(failures)
        reran_l4_precheck = reentry_layer == "L5"
        attempts: list[AttemptRecord] = []
        stop_reason = "no_actionable_feedback"
        prev_fp: str | None = None

        def _attempt_failures(index: int) -> list[dict]:
            if not failure_sequence:
                return failures
            if index < len(failure_sequence):
                return [dict(f) for f in failure_sequence[index]]
            return [dict(f) for f in failure_sequence[-1]]

        if role_retry:
            # prompt 重试在 attempt 内部：不创建新 attempt、不消耗 attempt 预算
            attempts.append(AttemptRecord(
                attempt_id="attempt-0", parent_candidate_hash="",
                feedback_packet_hash=sha256_ref(canonical_json([])),
                design_candidate_hash=sha256_ref(canonical_json({"attempt": 0})),
                unresolved_failure_fingerprints=tuple(
                    sorted({failure_fingerprint(failures)} - {None})),
                role_retry_count=1,
            ))
            stop_reason = ("no_actionable_feedback" if failures
                           else "publishable_candidate_found")
        else:
            prev_candidate = ""
            for attempt_index in range(self.max_candidate_attempts):
                attempt_failures = _attempt_failures(attempt_index)
                fp = failure_fingerprint(attempt_failures)
                packet = feedback_packet(attempt_failures, _EMPTY_BUNDLE_VIEW)
                actionable = bool(packet["failure_codes"] or packet["target_paths"]
                                  or packet["rule_or_proposition_refs"])
                record = AttemptRecord(
                    attempt_id=f"attempt-{attempt_index}",
                    parent_candidate_hash=prev_candidate,
                    feedback_packet_hash=sha256_ref(canonical_json(packet)),
                    design_candidate_hash=sha256_ref(canonical_json(
                        {"attempt": attempt_index, "failures": fp})),
                    unresolved_failure_fingerprints=tuple(sorted({fp} - {None})),
                    gate_decision_hash=sha256_ref(canonical_json(
                        {"attempt": attempt_index, "failures": attempt_failures})),
                )
                attempts.append(record)
                prev_candidate = record.design_candidate_hash
                if not attempt_failures:
                    stop_reason = "publishable_candidate_found"
                    break
                if not actionable:
                    stop_reason = "no_actionable_feedback"
                    break
                if prev_fp is not None and prev_fp == fp:
                    stop_reason = "repeated_failure_fingerprint"
                    break
                prev_fp = fp
            else:
                stop_reason = "max_attempts_exhausted"

        chain_info = attempt_chain([a.to_dict() for a in attempts])
        terminal_path, terminal_paths = self._terminal(stop_reason, failures)
        return RecompileResult(
            attempts=tuple(attempts),
            reentry_layer=reentry_layer,
            reran_l4_precheck=reran_l4_precheck,
            stop_reason=stop_reason,
            terminal_evidence=terminal_path,
            terminal_evidence_paths=terminal_paths,
            candidate_attempt_chain_hash=chain_info["candidate_attempt_chain_hash"],
        )
