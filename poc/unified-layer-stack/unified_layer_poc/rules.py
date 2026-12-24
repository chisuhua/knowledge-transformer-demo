"""`RuleBinding` 封闭 12 键求值器（ADR-004 §三.2；design.md §5.4、D13）。

**键集合封闭**：顶层恰好 12 个键（schema `additionalProperties:false`）⇒ 未知顶层键 = **结构错误**
（schema 阶段硬拒），**不是**业务 `unknown`。
**取值域**：operator / selector 的值域由本模块判定 ⇒ 未登记 ⇒ `unknown`（ADR-004 §三.2），不在 schema 层
硬拒——否则「算子未登记 ⇒ unknown」这条 ADR 规则将不可达。

**unknown 与 error 的分流**（ADR-004 §三.2）：
- 目标路径不存在 / 不在白名单 / 类型不符 / 来源哈希或锚点失效 / 算子或 selector 未登记 /
  必需评估未编译 ⇒ `unknown`；
- 工具执行异常 ⇒ `error`。

`mandatory=true` 时 `fail`/`unknown`/`error` 一律阻断锁定 —— 该判定属门禁层（UL3，Task 9），
本模块只出事实；`can_veto()` 给出「该绑定可否用于硬门禁」的判据（`candidate` 只能进提示/诊断通道）。
**适用性（scope 满足与否）亦属 UL3 的 `applicability_results`**，本模块不判定。
"""
from __future__ import annotations

import json
import pathlib
from dataclasses import dataclass

from jsonschema import Draft202012Validator

from unified_layer_poc.canonical import canonical_json, sha256_ref

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_SCHEMA_PATH = ROOT / "schema" / "rule_binding.schema.json"

#: 白名单目标路径（ADR-004 §三.2「白名单字段路径」）。
ALLOWED_TARGET_PATHS = frozenset({
    "opt.modality", "opt.hedge", "opt.conditions", "opt.claim_ids",
    "req.necessity", "req.priority", "req.constraints", "ref",
})
#: 已实现的精确算子（ADR-004 §三.2 首版 5 个）。
IMPLEMENTED_OPERATORS = frozenset({
    "exact_string_equals", "string_in_set", "exact_set_equals", "number_compare", "reference_valid",
})
IMPLEMENTED_SELECTORS = frozenset({"scalar", "list_all", "list_none"})
_HARD_GATE_STATUS = ("registered", "human_approved")


class SchemaError(Exception):
    """绑定结构非法（schema 阶段硬拒）——与业务 `unknown` 严格区分。"""


@dataclass(frozen=True)
class RuleResult:
    """求值结果；字段覆盖 UL3 要求的 5 项，另加 `reason_code`（机判归因）。"""

    binding_id: str
    rule_version: str
    params_hash: str
    result: str          # pass | fail | unknown | error
    reason_code: str
    source_anchor_hash: str


_SCHEMA_CACHE: dict | None = None
_VALIDATOR: Draft202012Validator | None = None


def rule_binding_schema() -> dict:
    """封闭 schema 的唯一真源（`schema/rule_binding.schema.json`）。"""
    global _SCHEMA_CACHE
    if _SCHEMA_CACHE is None:
        _SCHEMA_CACHE = json.loads(pathlib.Path(DEFAULT_SCHEMA_PATH).read_text(encoding="utf-8"))
    return _SCHEMA_CACHE


def _validator() -> Draft202012Validator:
    global _VALIDATOR
    if _VALIDATOR is None:
        _VALIDATOR = Draft202012Validator(rule_binding_schema())
    return _VALIDATOR


def validate_rule_binding(binding: dict) -> dict:
    """校验绑定的封闭结构；非法 ⇒ `SchemaError`（**不是**业务 `unknown`）。"""
    errors = sorted(_validator().iter_errors(binding), key=lambda e: list(e.path))
    if errors:
        raise SchemaError("; ".join(
            f"{'/'.join(str(p) for p in e.path) or '<root>'}: {e.message}" for e in errors))
    return binding


def can_veto(binding: dict) -> bool:
    """该绑定能否用于硬门禁；`candidate`（含 LLM 提议）只能进提示/诊断通道。"""
    return binding.get("binding_status") in _HARD_GATE_STATUS


def _params_hash(binding: dict) -> str:
    return sha256_ref(canonical_json({k: v for k, v in binding.items() if k != "rule_id"}))


def _source_anchor_hash(binding: dict) -> str:
    src = binding["source_ref"]
    return sha256_ref(canonical_json({
        "source_hash": src["source_hash"], "anchor": src["anchor"], "quote": src["quote"]}))


def _resolve(subject: dict, path: str):
    cur = subject
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None, False
        cur = cur[part]
    return cur, True


def _apply(operator: str, value, expected, subject: dict, reference_checker) -> tuple[str, str]:
    """把算子作用在单个值上，返回 `(result, reason_code)`。"""
    if operator == "exact_string_equals":
        if not isinstance(value, str):
            return ("unknown", "target_type_mismatch")
        if not isinstance(expected, str):
            return ("unknown", "expected_type_mismatch")
        return ("pass", "ok") if value == expected else ("fail", "not_equal")
    if operator == "string_in_set":
        if not isinstance(value, str):
            return ("unknown", "target_type_mismatch")
        if not isinstance(expected, list) or not all(isinstance(e, str) for e in expected):
            return ("unknown", "expected_type_mismatch")
        return ("pass", "ok") if value in expected else ("fail", "not_in_set")
    if operator == "exact_set_equals":
        if not isinstance(value, list) or not all(isinstance(e, str) for e in value):
            return ("unknown", "target_type_mismatch")
        if not isinstance(expected, list) or not all(isinstance(e, str) for e in expected):
            return ("unknown", "expected_type_mismatch")
        return ("pass", "ok") if set(value) == set(expected) else ("fail", "set_not_equal")
    if operator == "number_compare":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return ("unknown", "target_type_mismatch")
        if not isinstance(expected, dict) or set(expected) != {"op", "value"}:
            return ("unknown", "expected_type_mismatch")
        op, target = expected["op"], expected["value"]
        if op not in ("ge", "gt", "le", "lt", "eq"):
            return ("unknown", "expected_type_mismatch")
        if isinstance(target, bool) or not isinstance(target, (int, float)):
            return ("unknown", "expected_type_mismatch")
        outcome = {"ge": value >= target, "gt": value > target, "le": value <= target,
                   "lt": value < target, "eq": value == target}[op]
        return ("pass", "ok") if outcome else ("fail", "compare_failed")
    if operator == "reference_valid":
        if not isinstance(value, str):
            return ("unknown", "target_type_mismatch")
        if reference_checker is None:
            return ("unknown", "required_evaluation_not_compiled")
        try:
            ok = bool(reference_checker(value))
        except Exception:  # noqa: BLE001 - 工具执行异常 ⇒ error（区别于 unknown）
            return ("error", "reference_checker_failed")
        return ("pass", "ok") if ok else ("fail", "reference_invalid")
    return ("unknown", "operator_not_registered")


def evaluate(binding: dict, subject: dict, *, reference_checker=None) -> RuleResult:
    """对一条绑定求值（纯函数；不读墙钟/环境/Store）。"""
    validate_rule_binding(binding)
    params_hash = _params_hash(binding)
    anchor_hash = _source_anchor_hash(binding)

    def _out(result: str, reason: str) -> RuleResult:
        return RuleResult(binding["rule_id"], binding["rule_version"], params_hash, result, reason, anchor_hash)

    target_path = binding["target_path"]
    if target_path not in ALLOWED_TARGET_PATHS:
        return _out("unknown", "target_path_not_whitelisted")
    value, found = _resolve(subject, target_path)
    if not found:
        return _out("unknown", "target_not_found")

    sources = subject.get("sources")
    if isinstance(sources, dict):
        src = binding["source_ref"]
        key = "claim_id" if "claim_id" in src else "world_ref"
        record = sources.get(src.get(key))
        if record is None:
            return _out("unknown", "source_not_found")
        if (record.get("source_hash") != src["source_hash"]
                or record.get("anchor") != src["anchor"]
                or record.get("quote") != src["quote"]):
            return _out("unknown", "source_anchor_invalid")

    operator = binding["operator"]
    if operator not in IMPLEMENTED_OPERATORS:
        return _out("unknown", "operator_not_registered")
    selector = binding["selector"]
    if selector not in IMPLEMENTED_SELECTORS:
        return _out("unknown", "selector_not_registered")

    expected = binding["expected"]
    if selector == "scalar":
        if isinstance(value, (list, dict)):
            return _out("unknown", "target_type_mismatch")
        result, reason = _apply(operator, value, expected, subject, reference_checker)
        return _out(result, reason)

    if not isinstance(value, list):
        return _out("unknown", "target_type_mismatch")
    outcomes = [_apply(operator, item, expected, subject, reference_checker) for item in value]
    if any(o[0] == "error" for o in outcomes):
        return _out("error", "operator_execution_failed")
    if selector == "list_all":
        result = "pass" if all(o[0] == "pass" for o in outcomes) else "fail"
        reason = "ok" if result == "pass" else "not_all_satisfied"
    else:  # list_none
        result = "pass" if all(o[0] != "pass" for o in outcomes) else "fail"
        reason = "ok" if result == "pass" else "some_satisfied"
    return _out(result, reason)
