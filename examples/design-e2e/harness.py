#!/usr/bin/env python3
"""design 域 E2E 示例（真实 LLM）—— 编排核心。

链路（复用既有资产，不复制任何域内不变量/投影实现）：

  空运行目录 + 原始需求
    → 内核前置（SH-001 / V-001）
    → 3 个语义阶段（specifier → architect/evaluator → author）
      每阶段：K1/D1/D2/K2/K3 渲染 → llm-api 真实 HTTP → 解析 ops → 原子应用
              → 域侧 validate_structure + 阶段契约（缺漏节点/边即判失败）
              → 末阶段追加域侧全量 validate（I0–I11）
              → 结构化失败项经域侧 prompt_projection 两层过滤 → 作 K3 回喂重试（≤3 次）
    → 领域脚本：validate / project / check_artifacts / ledger / check_ledgers / handoff / check_handoff
    → 断言产物内容来自模型 patch；run.json 记账；可选 evidence 提升。

边界：I0–I11 判定与投影只在 `workflow-transformer/design/`；内核事件/后端/渲染只在
`compiler/kernel/`；本文件只做编排。
"""
from __future__ import annotations

import copy
import datetime
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

EXAMPLE_DIR = pathlib.Path(__file__).resolve().parent
ROOT = EXAMPLE_DIR.parents[1]
DESIGN_DIR = ROOT / "workflow-transformer" / "design"
COMPILER_DIR = ROOT / "compiler"
PROMPTS_DIR = EXAMPLE_DIR / "prompts"
CASES_DIR = EXAMPLE_DIR / "cases"
RUNS_ROOT = EXAMPLE_DIR / "runs"
EVIDENCE_ROOT = EXAMPLE_DIR / "evidence"
ALLOWLIST_PATH = COMPILER_DIR / "domains" / "design" / "role_read_allowlist.json"

PROJECT_CLOCK = "1970-01-01T00:00:00Z"
DEFAULT_MAX_ATTEMPTS = 3
DEFAULT_MAX_SESSIONS = 9
REQUIRED_ENV = ("E2E_LLM_ENDPOINT", "E2E_LLM_API_KEY", "E2E_LLM_PROVIDER", "E2E_LLM_MODEL")

if str(COMPILER_DIR) not in sys.path:
    sys.path.insert(0, str(COMPILER_DIR))
if str(DESIGN_DIR) not in sys.path:
    sys.path.insert(0, str(DESIGN_DIR))

from kernel.errors import KernelError  # noqa: E402
from kernel.ledger import Ledger  # noqa: E402
from kernel.prompt import (  # noqa: E402
    canonical_json_bytes,
    kernel_block_text,
    load_kernel_manifest,
    load_manifest,
    load_template_blocks,
    render_prompt,
)
from kernel.prompt.renderer import K3_CLOSE, K3_LIMIT, K3_OPEN, K3_SORT_KEY  # noqa: E402
from kernel.runner import RunOptions, run as run_kernel  # noqa: E402

import failure_items as design_failure_items  # noqa: E402
import prompt_projection  # noqa: E402
import validate as design_validate  # noqa: E402


class LiveConfigError(Exception):
    """真实 LLM 配置缺失/非法（fail，不 skip）。"""


class BudgetExceeded(Exception):
    """模型调用 session 额度耗尽。"""


class LiveBackendError(Exception):
    """真实后端调用失败。"""


class VerificationError(Exception):
    """收敛后产物/断言校验失败。"""


class PhaseExhausted(Exception):
    """某阶段 attempt 用尽仍未收敛。"""

    def __init__(self, phase_name, classification, attempts, failure_items):
        super().__init__(f"{phase_name} 重试用尽（{classification}）")
        self.phase_name = phase_name
        self.classification = classification
        self.attempts = attempts
        self.failure_items = failure_items


# ---------------------------------------------------------------- 通用工具
def canon_hash(graph: dict) -> str:
    """与 `workflow-transformer/design/project.py::h` 同口径的图哈希。"""
    raw = json.dumps(graph, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def sha256_text(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: pathlib.Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def extract_json(text: str):
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) >= 2 and lines[0].strip().startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    try:
        return json.loads(text)
    except Exception:
        pass
    start, end = text.find("{"), text.rfind("}")
    if start >= 0 and end > start:
        return json.loads(text[start:end + 1])
    raise ValueError("模型输出里没有 JSON 对象")


def parse_ops(text: str) -> list:
    obj = extract_json(text)
    ops = obj.get("ops") if isinstance(obj, dict) else None
    if not isinstance(ops, list) or not ops:
        raise ValueError("patch 缺少非空 ops 数组")
    for idx, op in enumerate(ops):
        if not isinstance(op, dict):
            raise ValueError("op[%d] 不是对象" % idx)
        kind = op.get("op")
        if kind not in ("add_node", "add_edge"):
            raise ValueError("op[%d] 非法：%r" % (idx, op))
        if kind == "add_node":
            extra = set(op) - {"op", "node"}
            if extra:
                raise ValueError("op[%d] 含额外键：%s" % (idx, sorted(extra)))
            node = op.get("node")
            if not isinstance(node, dict) or not node.get("id") or not node.get("type"):
                raise ValueError("op[%d] add_node 缺 node/id/type" % idx)
        else:
            extra = set(op) - {"op", "edge"}
            if extra:
                raise ValueError("op[%d] 含额外键：%s" % (idx, sorted(extra)))
            edge = op.get("edge")
            if not isinstance(edge, dict) or not all(edge.get(k) for k in ("from", "to", "type")):
                raise ValueError("op[%d] add_edge 缺 from/to/type" % idx)
    return ops


def apply_ops(graph: dict, ops: list) -> dict:
    """原子应用 patch：副本上应用，任一项失败即抛错（不污染原图）。"""
    g = copy.deepcopy(graph)
    node_ids = {n.get("id") for n in g.get("nodes", [])}
    for idx, op in enumerate(ops):
        if op["op"] == "add_node":
            node = copy.deepcopy(op["node"])
            if node["id"] in node_ids:
                raise ValueError("op[%d] 重复节点 id：%s" % (idx, node["id"]))
            g.setdefault("nodes", []).append(node)
            node_ids.add(node["id"])
        else:
            edge = copy.deepcopy(op["edge"])
            missing = [x for x in (edge["from"], edge["to"]) if x not in node_ids]
            if missing:
                raise ValueError("op[%d] 边端点不存在：%s" % (idx, missing))
            g.setdefault("edges", []).append(edge)
    return g


def _dedupe_items(items) -> list:
    seen = set()
    out = []
    for item in items:
        key = (item.get("code"), item.get("target"), item.get("field"), item.get("reason"))
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


def _synthetic(code: str, target: str, field: str, reason: str) -> dict:
    return {"code": code, "target": target, "field": field, "reason": reason}


# ---------------------------------------------------------------- 配置/用例/allowlist
def load_llm_config(timeout: float | None = None) -> dict:
    missing = [k for k in REQUIRED_ENV if not os.environ.get(k)]
    if missing:
        raise LiveConfigError(
            "真 LLM E2E 需要环境变量（缺失：%s）；缺凭据 ⇒ fail，不得 skip" % ", ".join(missing))
    provider = os.environ["E2E_LLM_PROVIDER"].strip()
    model = os.environ["E2E_LLM_MODEL"].strip()
    for key, value in (("E2E_LLM_PROVIDER", provider), ("E2E_LLM_MODEL", model)):
        if not value or value.lower() in ("fake", "unknown"):
            raise LiveConfigError("%s 不得为空 / fake / unknown：%r" % (key, value))
    return {
        "endpoint": os.environ["E2E_LLM_ENDPOINT"].strip(),
        "api_key": os.environ["E2E_LLM_API_KEY"],
        "provider": provider,
        "model": model,
        "timeout": float(timeout if timeout is not None
                         else os.environ.get("E2E_LLM_TIMEOUT", "120")),
    }


def discover_cases() -> list:
    return sorted(p.parent.name for p in CASES_DIR.glob("*/case.json"))


def load_case(case_id: str) -> dict:
    path = CASES_DIR / case_id / "case.json"
    if not path.is_file():
        raise LiveConfigError("未知用例：%s（可用：%s）" % (case_id, ", ".join(discover_cases())))
    case = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(case.get("requirement"), str) or not case["requirement"].strip():
        raise LiveConfigError("用例 %s 缺少 requirement" % case_id)
    case.setdefault("expect", {})
    return case


_ALLOWLIST_CACHE = None


def _allowlist_for(role: str) -> list:
    global _ALLOWLIST_CACHE
    if _ALLOWLIST_CACHE is None:
        data = json.loads(ALLOWLIST_PATH.read_text(encoding="utf-8"))
        _ALLOWLIST_CACHE = data.get("read_scopes") or {}
    scopes = _ALLOWLIST_CACHE
    if role not in scopes:
        raise LiveConfigError("allowlist 真源缺少角色 %r" % role)
    return list(scopes[role])


# ---------------------------------------------------------------- prompt 制品
_MANIFEST_CACHE = None
_KERNEL_MANIFEST_CACHE = None


def _entries() -> dict:
    global _MANIFEST_CACHE
    if _MANIFEST_CACHE is None:
        manifest = load_manifest(PROMPTS_DIR / "manifest.json")
        _MANIFEST_CACHE = {e["scenario_id"]: e for e in manifest["scenarios"]}
    return _MANIFEST_CACHE


def _kernel_manifest() -> dict:
    global _KERNEL_MANIFEST_CACHE
    if _KERNEL_MANIFEST_CACHE is None:
        _KERNEL_MANIFEST_CACHE = load_kernel_manifest()
    return _KERNEL_MANIFEST_CACHE


def _render_prompt(phase, k2, attempt, run_id, k3) -> object:
    entry = _entries()[phase.scenario_id]
    kernel = _kernel_manifest()
    blocks = {"k1": kernel_block_text(kernel)}
    blocks.update(load_template_blocks(PROMPTS_DIR, entry))
    call_meta = {
        "stage": entry["stage"], "role": entry["role"], "instance": "example-1",
        "variant": entry["variant"], "run_id": run_id, "attempt": attempt,
    }
    return render_prompt(
        entry=entry, call_meta=call_meta,
        k2=canonical_json_bytes(k2).decode("utf-8"),
        k3=tuple(k3), kernel=kernel, block_texts=blocks,
    )


def _parse_k3(prompt: str) -> list:
    if K3_OPEN not in prompt:
        return []
    body = prompt.split(K3_OPEN, 1)[1].split(K3_CLOSE, 1)[0].strip()
    return json.loads(body)


def _expected_k3(k3) -> list:
    normalized = [{k: it[k] for k in K3_SORT_KEY} for it in k3]
    normalized.sort(key=lambda it: tuple(it[k] for k in K3_SORT_KEY))
    return normalized[:K3_LIMIT]


# ---------------------------------------------------------------- 阶段定义
class Phase:
    def __init__(self, name, scenario_id, role, stage, expected_nodes, expected_edges,
                 expected_fields=(), full_validate=False):
        self.name = name
        self.scenario_id = scenario_id
        self.role = role
        self.stage = stage
        self.expected_nodes = tuple(expected_nodes)
        self.expected_edges = tuple(expected_edges)
        self.expected_fields = tuple(expected_fields)
        self.full_validate = full_validate

    @property
    def written_ids(self) -> tuple:
        return tuple(nid for nid, _ in self.expected_nodes)


def _phases() -> list:
    return [
        Phase(
            name="specifier",
            scenario_id="example-s1-specifier",
            role="specifier",
            stage="S1_SPEC_DRAFT",
            expected_nodes=[("N-001", "NEED"), ("R-001", "REQ")],
            expected_edges=[("V-001", "N-001", "expresses"),
                            ("N-001", "R-001", "refines")],
        ),
        Phase(
            name="architect",
            scenario_id="example-s2-evaluator",
            role="evaluator",
            stage="S4_EVALUATE",
            expected_nodes=[("D-001", "DRIVER"), ("O-001", "OPTION"),
                            ("O-002", "OPTION"), ("C-001", "CHOICE")],
            expected_edges=[("R-001", "D-001", "derives"),
                            ("O-001", "N-001", "serves"),
                            ("O-002", "N-001", "serves"),
                            ("O-001", "D-001", "claims"),
                            ("O-002", "D-001", "claims"),
                            ("D-001", "O-001", "assesses"),
                            ("D-001", "O-002", "assesses")],
            expected_fields=[("C-001", "chosen", "O-001")],
        ),
        Phase(
            name="author",
            scenario_id="example-s3-author",
            role="author",
            stage="S5_AUTHOR",
            expected_nodes=[("A-001", "ADR"), ("DSN-001", "DESIGN"), ("E-001", "ELEM"),
                            ("S-001", "SCENARIO"), ("M-001", "MS")],
            expected_edges=[("O-001", "A-001", "selected_as"),
                            ("O-002", "A-001", "rejected_in"),
                            ("A-001", "DSN-001", "specifies"),
                            ("DSN-001", "E-001", "justifies"),
                            ("E-001", "R-001", "realizes"),
                            ("M-001", "R-001", "verifies")],
            full_validate=True,
        ),
    ]


def _build_k2(phase_name: str, requirement: str, graph: dict) -> dict:
    nodes = {n.get("id"): n for n in graph.get("nodes", [])}
    if phase_name == "specifier":
        return {"requirement": requirement}
    if phase_name == "architect":
        need = nodes["N-001"]
        req = nodes["R-001"]
        return {
            "requirement": requirement,
            "need_statement": need.get("statement", ""),
            "req_statement": req.get("statement", ""),
        }
    if phase_name == "author":
        choice = nodes["C-001"]
        o1, o2 = nodes["O-001"], nodes["O-002"]
        chosen = choice.get("chosen") or (choice.get("recommendation") or {}).get("option") or "O-001"
        chosen_node = nodes.get(chosen) or o1
        rejected_id = "O-002" if chosen == "O-001" else "O-001"
        rejected_node = nodes.get(rejected_id) or o2
        reason = (choice.get("recommendation") or {}).get("reason", "")
        return {
            "requirement": requirement,
            "chosen_option": chosen,
            "chosen_style": chosen_node.get("style", ""),
            "rejected_option": rejected_id,
            "rejected_style": rejected_node.get("style", ""),
            "recommendation_reason": reason,
        }
    raise AssertionError("unknown phase: " + phase_name)


# ---------------------------------------------------------------- 校验辅助（全部调用域实现）
def _validate_struct(run_dir: pathlib.Path, tag: str, graph: dict):
    tmp = run_dir / (".candidate-%s.json" % tag)
    tmp.write_text(json.dumps(graph, ensure_ascii=False), encoding="utf-8")
    try:
        return design_validate.validate_structure(tmp)
    finally:
        tmp.unlink(missing_ok=True)


def _validate_full(run_dir: pathlib.Path, tag: str, graph: dict):
    tmp = run_dir / (".candidate-%s.json" % tag)
    tmp.write_text(json.dumps(graph, ensure_ascii=False), encoding="utf-8")
    try:
        return design_validate.validate(tmp)
    finally:
        tmp.unlink(missing_ok=True)


def _report_fails(report) -> list:
    return [msg for level, _sec, msg in report.items if level == "FAIL"]


def _fallback_domain_items(report, phase: Phase) -> list:
    sections = []
    for level, section, _msg in report.items:
        if level == "FAIL" and section not in sections:
            sections.append(section)
    target = phase.written_ids[0] if phase.written_ids else "patch"
    return [_synthetic("VALIDATION", target, "validation",
                       "域校验 FAIL：" + " / ".join(sections[:6]))]


def _domain_failure_items(report, scope: dict, phase: Phase) -> list:
    """域校验报告 → 四键失败项 → 两层可见性过滤。空/被滤空时给不泄漏的兜底。"""
    try:
        raw = list(design_failure_items.produce_failure_items(report))
    except Exception:
        raw = []
    if raw:
        kept = list(prompt_projection.filter_failure_items(
            raw,
            visible_targets=scope["visible_targets"],
            written_targets=phase.written_ids,
            hidden_markers=scope["hidden_markers"],
        ))
        if kept:
            return kept
    return _fallback_domain_items(report, phase)


def _phase_contract_items(candidate: dict, phase: Phase) -> list:
    """阶段契约：prompt 明确要求必须创建的节点/边/字段是否齐全。"""
    items = []
    nodes = {n.get("id"): n for n in candidate.get("nodes", [])}
    for nid, ntype in phase.expected_nodes:
        node = nodes.get(nid)
        if node is None:
            items.append(_synthetic("PHASE_NODE_MISSING", nid, "node",
                                    "必须创建节点 %s（type=%s），但输出中缺失" % (nid, ntype)))
        elif node.get("type") != ntype:
            items.append(_synthetic("PHASE_NODE_TYPE", nid, "type",
                                    "节点 %s 的 type 应为 %s，实际为 %r"
                                    % (nid, ntype, node.get("type"))))
    edge_set = {(e.get("from"), e.get("to"), e.get("type"))
                for e in candidate.get("edges", [])}
    for frm, to, etype in phase.expected_edges:
        if (frm, to, etype) not in edge_set:
            items.append(_synthetic("PHASE_EDGE_MISSING", frm, etype,
                                    "必须创建边 %s -[%s]-> %s，但输出中缺失" % (frm, etype, to)))
    for nid, field, expected in phase.expected_fields:
        node = nodes.get(nid)
        if node is None:
            continue
        actual = node.get(field)
        if actual != expected:
            items.append(_synthetic("PHASE_FIELD_MISMATCH", nid, field,
                                    "节点 %s 的 %s 应为 %r，实际为 %r"
                                    % (nid, field, expected, actual)))
    return items


# ---------------------------------------------------------------- 模型调用
class RunContext:
    def __init__(self, case: dict, cfg: dict, run_id: str, run_dir: pathlib.Path,
                 max_attempts: int, max_sessions: int):
        self.case = case
        self.cfg = cfg
        self.run_id = run_id
        self.run_dir = run_dir
        self.raw_dir = run_dir / "raw"
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.events_path = run_dir / "events.jsonl"
        self.ledger = Ledger(self.events_path, run_id=run_id)
        self.max_attempts = max_attempts
        self.max_sessions = max_sessions
        self.session_count = 0
        self.cache_reuse_count = 0
        self.cache = {}
        self.checks = []


def _call_model(ctx: RunContext, phase: Phase, attempt: int, prompt: str) -> dict:
    prompt_name = "%s-a%d.prompt.txt" % (phase.role, attempt)
    raw_name = "%s-a%d.txt" % (phase.role, attempt)
    prompt_path = ctx.raw_dir / prompt_name
    raw_path = ctx.raw_dir / raw_name
    prompt_path.write_text(prompt, encoding="utf-8")
    prompt_hash = sha256_text(prompt)

    if prompt_hash in ctx.cache:
        cached = ctx.cache[prompt_hash]
        ctx.cache_reuse_count += 1
        raw_path.write_text(cached["raw_text"], encoding="utf-8")
        return {
            "raw_text": cached["raw_text"],
            "prompt_file": "raw/" + prompt_name,
            "prompt_file_sha256": sha256_file(prompt_path),
            "raw_file": "raw/" + raw_name,
            "raw_sha256": sha256_text(cached["raw_text"]),
            "prompt_hash": prompt_hash,
            "session_id": cached["session_id"],
            "provider": cached["provider"],
            "model": cached["model"],
            "cached": True,
            "run_id": None,
            "reused_from": cached["label"],
        }

    if ctx.session_count >= ctx.max_sessions:
        raise BudgetExceeded(
            "模型调用 session 数已达上限 %d（ADR-002 §4.1：重试 = 新 session，计入）"
            % ctx.max_sessions)

    attempt_run_id = "%s:%s:a%d" % (ctx.run_id, phase.role, attempt)
    try:
        result = run_kernel(RunOptions(
            ledger_path=ctx.events_path,
            backend="llm-api",
            backend_source="explicit",
            run_id=attempt_run_id,
            fragments=[prompt],
            backend_kwargs={
                "endpoint": ctx.cfg["endpoint"],
                "api_key": ctx.cfg["api_key"],
                "provider": ctx.cfg["provider"],
                "model": ctx.cfg["model"],
                "timeout": ctx.cfg["timeout"],
            },
        ))
    except (KernelError, ValueError, OSError) as exc:
        raise LiveBackendError("llm-api 调用失败：%s" % exc) from exc

    if result.get("failed"):
        raise LiveBackendError("llm-api run failed：%s" % result.get("reason", ""))
    raw_text = result.get("patch") or ""
    if not raw_text.strip():
        raise LiveBackendError("模型返回空文本")

    called = [e for e in result.get("events", [])
              if e.get("event") == "model_called" and e.get("run_id") == attempt_run_id]
    payload = called[-1]["payload"] if called else {}
    provider = str(payload.get("provider", ""))
    model = str(payload.get("model", ""))
    if not provider or provider.strip().lower() in ("fake", "unknown"):
        raise LiveBackendError("台账 provider 非法：%r" % provider)
    if not model or model.strip().lower() in ("fake", "unknown"):
        raise LiveBackendError("台账 model 非法：%r" % model)

    raw_path.write_text(raw_text, encoding="utf-8")
    ctx.session_count += 1
    label = "%s-a%d" % (phase.role, attempt)
    ctx.cache[prompt_hash] = {
        "raw_text": raw_text,
        "session_id": payload.get("session_id", ""),
        "provider": provider,
        "model": model,
        "label": label,
    }
    return {
        "raw_text": raw_text,
        "prompt_file": "raw/" + prompt_name,
        "prompt_file_sha256": sha256_file(prompt_path),
        "raw_file": "raw/" + raw_name,
        "raw_sha256": sha256_text(raw_text),
        "prompt_hash": prompt_hash,
        "session_id": payload.get("session_id", ""),
        "provider": provider,
        "model": model,
        "raw_output_hash": payload.get("raw_output_hash"),
        "cached": False,
        "run_id": attempt_run_id,
    }


def _classify_failure(items) -> str:
    codes = {item.get("code", "") for item in (items or [])}
    if not codes:
        return "convergence_exhausted"
    if codes <= {"PATCH_INVALID"}:
        return "patch_invalid"
    if any(c.startswith("PHASE_") for c in codes):
        return "phase_contract_missing"
    return "validation_failure"


# ---------------------------------------------------------------- 单阶段执行
def _run_phase(ctx: RunContext, phase: Phase, graph: dict):
    allowlist = _allowlist_for(phase.role)
    k3 = ()
    attempts = []
    for attempt in range(1, ctx.max_attempts + 1):
        # 范围先算后跑：K3 过滤与当前图同源（拿到的是本轮图，不含本轮新产出节点）
        scope = prompt_projection.project_role_scope(phase.role, graph, allowlist)
        k2 = _build_k2(phase.name, ctx.case["requirement"], graph)
        rendered = _render_prompt(phase, k2, attempt, ctx.run_id, k3)

        sent_k3 = _parse_k3(rendered.prompt)
        expected_k3 = _expected_k3(k3)
        if sent_k3 != expected_k3:
            raise AssertionError("K3 块与预期失败项不一致（attempt=%d）" % attempt)
        if not k3 and K3_OPEN in rendered.prompt:
            raise AssertionError("空反馈不应出现 K3 块")

        rec = {
            "attempt": attempt,
            "phase": phase.name,
            "role": phase.role,
            "scenario_id": phase.scenario_id,
            "stage": phase.stage,
            "prompt_hash": rendered.prompt_hash,
            "context_hash": rendered.context_hash,
            "prompt_ref": dict(rendered.prompt_ref),
            "k3_sent": sent_k3,
            "cached": False,
            "run_id": None,
        }
        started = time.time()
        try:
            call = _call_model(ctx, phase, attempt, rendered.prompt)
        except BudgetExceeded:
            raise
        except Exception as exc:
            rec.update(result="error", error=str(exc), duration_ms=int((time.time() - started) * 1000))
            attempts.append(rec)
            raise

        rec.update({
            "run_id": call.get("run_id"),
            "prompt_file": call["prompt_file"],
            "prompt_file_sha256": call["prompt_file_sha256"],
            "raw_file": call["raw_file"],
            "raw_sha256": call["raw_sha256"],
            "session_id": call["session_id"],
            "provider": call["provider"],
            "model": call["model"],
            "cached": call["cached"],
        })
        if call.get("reused_from"):
            rec["reused_from"] = call["reused_from"]

        # 1) 解析 + 原子应用
        try:
            ops = parse_ops(call["raw_text"])
            candidate = apply_ops(graph, ops)
        except Exception as exc:
            items = [_synthetic("PATCH_INVALID", "patch", "ops",
                                "patch 输出非法或无法应用：%s" % exc)]
            rec.update(result="rejected", failure_items=items, error=str(exc),
                       duration_ms=int((time.time() - started) * 1000))
            attempts.append(rec)
            k3 = tuple(items)
            continue

        # 2) 阶段闸门：域侧结构校验 + 阶段契约（+ 末阶段全量不变量）
        items = []
        rep_struct = _validate_struct(ctx.run_dir, "%s-a%d" % (phase.name, attempt), candidate)
        if _report_fails(rep_struct):
            items.extend(_domain_failure_items(rep_struct, scope, phase))
        items.extend(_phase_contract_items(candidate, phase))
        if phase.full_validate and not _report_fails(rep_struct):
            rep_full = _validate_full(ctx.run_dir, "%s-a%d" % (phase.name, attempt), candidate)
            if _report_fails(rep_full):
                items.extend(_domain_failure_items(rep_full, scope, phase))
        items = _dedupe_items(items)

        if items:
            rec.update(result="rejected", failure_items=items,
                       duration_ms=int((time.time() - started) * 1000))
            attempts.append(rec)
            k3 = tuple(items)
            continue

        # 3) 接受：应用并记 patch_applied（与本次调用同一 run_id）
        before, after = canon_hash(graph), canon_hash(candidate)
        patch_ledger = Ledger(ctx.events_path, run_id=rec.get("run_id") or ctx.run_id)
        patch_ledger.record_patch_applied(before, after, ops)
        rec.update({
            "result": "accepted",
            "failure_items": [],
            "graph_hash_before": before,
            "graph_hash_after": after,
            "ops_count": len(ops),
            "duration_ms": int((time.time() - started) * 1000),
        })
        attempts.append(rec)
        return candidate, attempts

    last = attempts[-1] if attempts else {}
    last_items = last.get("failure_items") or []
    raise PhaseExhausted(phase.name, _classify_failure(last_items), attempts, last_items)


# ---------------------------------------------------------------- 领域脚本 / 断言
def _run_design_script(script: str, graph_path: pathlib.Path):
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PROJECT_CLOCK"] = PROJECT_CLOCK
    return subprocess.run(
        [sys.executable, str(DESIGN_DIR / script), str(graph_path)],
        capture_output=True, text=True, env=env, cwd=str(ROOT),
    )


def _write_validation_report(run_dir: pathlib.Path, graph: dict, report) -> None:
    obj = {
        "graph_hash": canon_hash(graph),
        "counts": {
            "FAIL": report.count("FAIL"),
            "WARN": report.count("WARN"),
            "OK": report.count("OK"),
        },
        "items": [{"level": lvl, "section": sec, "message": msg}
                  for lvl, sec, msg in report.items],
    }
    (run_dir / "validation.json").write_text(
        json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _assert_product(run_dir: pathlib.Path, graph: dict, requirement: str) -> list:
    checks = []

    def ck(name, cond, detail=""):
        checks.append({"name": name, "passed": bool(cond), "detail": str(detail)[:400]})

    arts_dir = run_dir / "artifacts"
    opt_instances = [n.get("instance") for n in graph.get("nodes", [])
                     if n.get("type") == "OPTION"]
    fixed = {"spec", "driver-set", "intent-brief", "decision-matrix",
             "adr", "design", "arch-doc", "work-breakdown"}
    expected = fixed | {"option-" + str(inst) for inst in opt_instances}
    found = {p.stem for p in arts_dir.glob("*.json")} if arts_dir.is_dir() else set()
    ck("artifact_set", found == expected, "expected=%s found=%s" % (sorted(expected), sorted(found)))

    arts = {}
    if arts_dir.is_dir():
        for p in arts_dir.glob("*.json"):
            arts[p.stem] = json.loads(p.read_text(encoding="utf-8"))

    nodes = {n.get("id"): n for n in graph.get("nodes", [])}

    def first_of(t):
        for n in graph.get("nodes", []):
            if n.get("type") == t:
                return n
        return None

    need = first_of("NEED") or {}
    req = first_of("REQ") or {}
    adr_node = first_of("ADR") or {}
    choice = first_of("CHOICE") or {}
    spec = arts.get("spec", {})
    adr = arts.get("adr", {})
    dm = arts.get("decision-matrix", {})
    arch = arts.get("arch-doc", {})
    wb = arts.get("work-breakdown", {})

    ck("spec.voices[0].text == requirement",
       bool(spec.get("voices")) and spec["voices"][0].get("text") == requirement,
       spec.get("voices", [{}])[0].get("text", "") if spec.get("voices") else "")
    ck("spec.goal == requirement", spec.get("goal") == requirement, spec.get("goal"))
    ck("spec.needs[0].statement == NEED.statement",
       bool(spec.get("needs")) and spec["needs"][0].get("statement") == need.get("statement"),
       need.get("statement", ""))
    ck("spec.reqs[0].statement == REQ.statement",
       bool(spec.get("reqs")) and spec["reqs"][0].get("statement") == req.get("statement"),
       req.get("statement", ""))

    adrs = adr.get("adrs") or []
    ck("adr.adrs[0].decision == ADR.decision",
       bool(adrs) and adrs[0].get("decision") == adr_node.get("decision"),
       adr_node.get("decision", ""))
    rec = dm.get("recommendation") or {}
    choice_rec = (choice.get("recommendation") or {}).get("option")
    ck("decision-matrix.recommendation.option == CHOICE.recommendation.option",
       rec.get("option") == choice_rec and bool(choice_rec),
       "%r vs %r" % (rec.get("option"), choice_rec))
    ck("arch-doc.graph_hash == canon_hash(graph)",
       arch.get("graph_hash") == canon_hash(graph),
       "%r vs %r" % (arch.get("graph_hash"), canon_hash(graph)))
    ck("arch-doc.elements contains E-001",
       "E-001" in {e.get("id") for e in arch.get("elements", [])})
    ck("work-breakdown.milestones contains M-001",
       "M-001" in {m.get("id") for m in wb.get("milestones", [])})

    handoff_path = run_dir / "handoff.json"
    handoff_ok = False
    if handoff_path.is_file():
        handoff = json.loads(handoff_path.read_text(encoding="utf-8"))
        handoff_ok = (handoff.get("design_hash") == canon_hash(graph)
                      and bool(handoff.get("elements")))
    ck("handoff.json design_hash == canon_hash(graph) 且 elements 非空", handoff_ok)

    ledgers = [name for name in ("台账-需求.md", "台账-决策.md")
               if (run_dir / name).is_file()]
    ck("2 份用户台账存在", len(ledgers) == 2, ",".join(ledgers))
    return checks


# ---------------------------------------------------------------- 运行单用例
def run_case(case: dict, cfg: dict, *, run_root: pathlib.Path = RUNS_ROOT,
             run_id: str | None = None, max_attempts: int = DEFAULT_MAX_ATTEMPTS,
             max_sessions: int | None = None) -> tuple:
    case_id = case["case_id"]
    if not run_id:
        run_id = "%s-%s-%d" % (case_id, time.strftime("%Y%m%dT%H%M%S"), os.getpid())
    run_dir = run_root / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    if max_sessions is None:
        max_sessions = int(os.environ.get("E2E_MAX_SESSIONS", str(DEFAULT_MAX_SESSIONS)))
    ctx = RunContext(case, cfg, run_id, run_dir, max_attempts, max_sessions)
    requirement = case["requirement"]
    started_at = _now()
    phases = _phases()
    phases_log = []
    current_graph = None
    outcome = "failed"
    classification = None
    failure_items = []

    try:
        # 内核前置：raw_requirement → SH / VOICE（不是模型语义职责）
        ctx.ledger.append("run_started", backend="llm-api", backend_source="explicit",
                          payload={"case_id": case_id, "example": "design-e2e"})
        graph = {
            "version": "1.0",
            "project": "design-example-" + case_id,
            "raw_requirement": requirement,
            "goal": requirement,
            "nodes": [],
            "edges": [],
        }
        bootstrap_ops = [
            {"op": "add_node", "node": {
                "id": "SH-001", "type": "SH", "role": "单一使用者",
                "can_express": True, "is_beneficiary": True}},
            {"op": "add_node", "node": {
                "id": "V-001", "type": "VOICE", "text": requirement,
                "span": [0, len(requirement)], "source": "user#turn1",
                "attributed_to": "SH-001"}},
        ]
        before = canon_hash(graph)
        graph = apply_ops(graph, bootstrap_ops)
        ctx.ledger.record_patch_applied(before, canon_hash(graph), bootstrap_ops)
        current_graph = graph

        for phase in phases:
            try:
                graph, attempts = _run_phase(ctx, phase, graph)
            except PhaseExhausted as exc:
                phases_log.append({
                    "name": phase.name, "role": phase.role,
                    "scenario_id": phase.scenario_id, "stage": phase.stage,
                    "converged": False, "attempts": exc.attempts,
                })
                outcome = "unconverged"
                classification = exc.classification
                failure_items = list(exc.failure_items)
                raise _StopOutcome()
            phases_log.append({
                "name": phase.name, "role": phase.role,
                "scenario_id": phase.scenario_id, "stage": phase.stage,
                "converged": True, "attempts": attempts,
            })
            current_graph = graph

        # 图落盘 + 域侧全量校验报告
        graph_path = run_dir / "graph.json"
        graph_path.write_text(json.dumps(graph, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8")
        full_report = design_validate.validate(graph_path)
        _write_validation_report(run_dir, graph, full_report)
        if _report_fails(full_report):
            raise VerificationError("全量域校验未通过：" + " | ".join(_report_fails(full_report)[:6]))

        # 领域脚本：投影 + 一致性 + 台账 + handoff
        for script in ("project.py", "check_artifacts.py", "ledger.py",
                       "check_ledgers.py", "handoff.py", "check_handoff.py"):
            proc = _run_design_script(script, graph_path)
            if proc.returncode != 0:
                raise VerificationError(
                    "%s 失败 rc=%s：%s %s" % (script, proc.returncode,
                                              proc.stdout[-600:], proc.stderr[-600:]))

        checks = _assert_product(run_dir, graph, requirement)
        ctx.checks = checks
        failed = [c for c in checks if not c["passed"]]
        if failed:
            raise VerificationError(
                "产物断言失败：" + " | ".join("%s(%s)" % (c["name"], c["detail"])
                                              for c in failed[:6]))
        outcome = "converged"
        classification = None
        failure_items = []
    except _StopOutcome:
        pass
    except BudgetExceeded as exc:
        outcome = "unconverged"
        classification = "budget_exceeded"
        failure_items = [_synthetic("BUDGET_EXCEEDED", "run", "sessions", str(exc))]
    except LiveConfigError as exc:
        outcome = "failed"
        classification = "config_error"
        failure_items = [_synthetic("CONFIG_ERROR", "env", "E2E_LLM_*", str(exc))]
    except LiveBackendError as exc:
        outcome = "failed"
        classification = "backend_error"
        failure_items = [_synthetic("BACKEND_ERROR", "run", "llm-api", str(exc))]
    except VerificationError as exc:
        outcome = "failed"
        classification = "verification_failed"
        failure_items = [_synthetic("VERIFICATION_FAILED", "run", "artifacts", str(exc))]
    except Exception as exc:  # noqa: BLE001 - 汇总落盘，不丢失失败分类
        outcome = "failed"
        classification = "internal_error"
        failure_items = [_synthetic("INTERNAL_ERROR", "run", "harness",
                                    "%s: %s" % (type(exc).__name__, exc))]

    summary = {
        "schema": "design-example-run-v1",
        "case_id": case_id,
        "title": case.get("title", ""),
        "requirement": requirement,
        "run_id": run_id,
        "started_at": started_at,
        "finished_at": _now(),
        "environment": {
            "backend": "llm-api",
            "backend_source": "explicit",
            "provider": cfg["provider"],
            "model": cfg["model"],
            "endpoint": cfg["endpoint"],
            "timeout_s": cfg["timeout"],
            "python": sys.version.split()[0],
            "clock": PROJECT_CLOCK,
        },
        "outcome": outcome,
        "failure_classification": classification,
        "failure_items": failure_items,
        "phases": phases_log,
        "model_calls": {
            "sessions": ctx.session_count,
            "cache_reuses": ctx.cache_reuse_count,
            "max_sessions": ctx.max_sessions,
        },
        "graph_hash": canon_hash(current_graph) if current_graph is not None else None,
        "checks": ctx.checks,
        "run_dir": str(run_dir),
        "artifacts": sorted(p.name for p in (run_dir / "artifacts").glob("*.json"))
        if (run_dir / "artifacts").is_dir() else [],
        "ledgers": [name for name in ("台账-需求.md", "台账-决策.md")
                    if (run_dir / name).is_file()],
        "handoff": "handoff.json" if (run_dir / "handoff.json").is_file() else None,
        "validation": "validation.json" if (run_dir / "validation.json").is_file() else None,
        "raw_files": [
            {"path": "raw/" + p.name, "sha256": sha256_file(p), "size": p.stat().st_size}
            for p in sorted(ctx.raw_dir.glob("*")) if p.is_file()
        ],
    }
    (run_dir / "run.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return summary, run_dir


class _StopOutcome(Exception):
    """内部信号：已记录 unconverged 结果，跳出主流程。"""


def case_satisfied(case: dict, summary: dict) -> bool:
    exp = case.get("expect", {})
    if summary.get("outcome") == "converged":
        return True
    if summary.get("outcome") == "unconverged":
        if not exp.get("accept_unconverged"):
            return False
        if exp.get("require_failure_classification_on_unconverged", True):
            return bool(summary.get("failure_classification"))
        return True
    return False


# ---------------------------------------------------------------- 证据提升
def promote_evidence(run_dir: pathlib.Path, run_id: str,
                     evidence_root: pathlib.Path = EVIDENCE_ROOT) -> pathlib.Path:
    dest = evidence_root / run_id
    if dest.exists():
        raise FileExistsError("证据目录已存在：%s" % dest)
    dest.mkdir(parents=True)
    for name in ("run.json", "events.jsonl", "graph.json", "handoff.json",
                 "台账-需求.md", "台账-决策.md", "validation.json"):
        src = run_dir / name
        if src.is_file():
            shutil.copy2(src, dest / name)
    if (run_dir / "artifacts").is_dir():
        shutil.copytree(run_dir / "artifacts", dest / "artifacts")
    return dest
