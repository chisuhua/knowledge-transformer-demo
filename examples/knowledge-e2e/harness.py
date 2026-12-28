#!/usr/bin/env python3
"""knowledge 域 E2E 示例编排（最小可审计实现）。"""
from __future__ import annotations

import copy
import json
import os
import pathlib
import sys
from typing import Callable

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXAMPLES_DIR = HERE.parent
KG = ROOT / "workflow-transformer" / "knowledge"
if str(EXAMPLES_DIR) not in sys.path:
    sys.path.insert(0, str(EXAMPLES_DIR))
if str(KG) not in sys.path:
    sys.path.insert(0, str(KG))
if str(ROOT / "compiler") not in sys.path:
    sys.path.insert(0, str(ROOT / "compiler"))

import failure_codes as fc  # type: ignore
import project as kg_project  # type: ignore
import prompt_projection as kg_prompt  # type: ignore
import retrieval as kg_retrieval  # type: ignore
import validate as kg_validate  # type: ignore
from live_common import (  # noqa: E402
    BudgetExceeded,
    LiveBackendError,
    LiveConfigError,
    SessionBudget,
    call_llm_api,
    compose_prompt,
    discover_cases as _discover_cases,
    environment_fingerprint,
    extract_json_object,
    load_llm_config as _load_llm_config,
    load_prompt_blocks,
    load_prompt_manifest,
    new_run_id,
    now_utc,
    promote_evidence as _promote_evidence,
    resolve_max_sessions,
    save_call_artifacts,
    sha256_bytes,
    sha256_text,
    validate_run_id,
)

RUNS_ROOT = HERE / "runs"
EVIDENCE_ROOT = HERE / "evidence"
CASES_ROOT = HERE / "cases"
DOMAIN_PROMPTS_DIR = ROOT / "compiler" / "domains" / "knowledge" / "prompts"

_PROMPT_ARTIFACT_CACHE = None


_PREDICATE_BY_CODE = {
    "KG0_INGEST": "KG0",
    "KG0_INGEST_AMBIGUOUS": "KG0",
    "KG1_CLOSURE": "KG1",
    "KG_CITATION_UNRESOLVED": "KG2",
    "KG_CITATION_NOT_VERBATIM": "KG3",
    "KG_CITATION_OUT_OF_SCOPE": "KG4",
    "KG5_BIJECTION": "KG5",
}


class ConfigError(Exception):
    pass


class InternalError(Exception):
    pass


def discover_cases() -> list:
    """用例 id 列表（排序）。"""
    return _discover_cases(CASES_ROOT)


def case_path(case_id: str) -> pathlib.Path:
    p = CASES_ROOT / case_id / "case.json"
    if not p.is_file():
        raise LiveConfigError(f"未知用例：{case_id}（可用：{', '.join(discover_cases())}）")
    return p


def load_llm_config(timeout: float | None = None) -> dict:
    """live 配置（委托共享基础设施）。"""
    return _load_llm_config(timeout)


def _prompt_artifact() -> tuple[dict, dict]:
    """领域 prompt 制品的 role/task 块与 prompt_ref（manifest 校验 + 哈希）。"""
    global _PROMPT_ARTIFACT_CACHE
    if _PROMPT_ARTIFACT_CACHE is None:
        manifest = load_prompt_manifest(DOMAIN_PROMPTS_DIR, runtime=True, repo_root=ROOT)
        entry = manifest["scenarios"][0]
        blocks = load_prompt_blocks(DOMAIN_PROMPTS_DIR, entry)
        prompt_ref = {
            "scenario_id": entry["scenario_id"],
            "version": entry["version"],
            "content_hash": entry["content_hash"],
        }
        _PROMPT_ARTIFACT_CACHE = (blocks, prompt_ref)
    return _PROMPT_ARTIFACT_CACHE


def _prompt_artifact_blocks() -> dict:
    """领域 prompt 制品的 role/task 块（manifest 校验 + 哈希）。"""
    return _prompt_artifact()[0]


def _prompt_ref() -> dict:
    """prompt 制品回指（scenario_id / version / content_hash）。"""
    return dict(_prompt_artifact()[1])


def _compose_live_prompt(prompt: str) -> str:
    """在 K2/K3 投影前加上 role/task 制品块（含输出格式约束）。"""
    return compose_prompt(_prompt_artifact_blocks(), prompt)


def make_live_answerer(cfg: dict, *, run_id_prefix: str = "live") -> Callable[..., dict]:
    """按题调用模型的 answerer（模型只产 ops：ANSWER + answered_by）。

    先落盘 prompt（后端失败也保留）→ 调用模型 → 落盘 raw → 再解析 JSON；
    证据字段经返回值 / 异常属性 evidence 传给 run_case 写入 s2_attempt。
    """
    def answerer(*, graph, question, attempt, failure_items, prompt):
        qid = question["id"]
        run_id = f"{run_id_prefix}:{qid}:a{attempt}"
        raw_dir = RUNS_ROOT / run_id_prefix / "raw"
        ledger_path = raw_dir / f"llm-{qid}-a{attempt}.jsonl"
        full_prompt = _compose_live_prompt(prompt)
        label = f"llm-{qid}-a{attempt}"
        saved = save_call_artifacts(raw_dir, label, full_prompt)
        evidence = {
            "prompt_hash": saved["prompt_sha256"],
            "raw_hash": None,
            "llm_duration_ms": None,
            "prompt_ref": _prompt_ref(),
        }
        try:
            call = call_llm_api(cfg, full_prompt, run_id=run_id, ledger_path=ledger_path)
        except Exception as exc:
            evidence["llm_duration_ms"] = getattr(exc, "duration_ms", None)
            try:
                exc.evidence = evidence
            except Exception:
                pass
            raise
        raw_text = call["raw_text"]
        saved = save_call_artifacts(raw_dir, label, full_prompt, raw_text)
        evidence["prompt_hash"] = saved["prompt_sha256"]
        evidence["raw_hash"] = saved["raw_sha256"]
        evidence["llm_duration_ms"] = call.get("duration_ms")
        try:
            payload = extract_json_object(raw_text)
            if not isinstance(payload, dict) or not isinstance(payload.get("ops"), list):
                raise ValueError("模型输出不是合法 JSON ops")
        except Exception as exc:
            try:
                exc.evidence = evidence
            except Exception:
                pass
            raise
        return {"ops": payload["ops"], "evidence": evidence}
    return answerer


def promote_evidence(run_dir: pathlib.Path, run_id: str,
                     evidence_root: pathlib.Path = EVIDENCE_ROOT) -> pathlib.Path:
    """证据提升（显式动作）：raw/ 本体留在 run 目录，证据只记 sha256 与大小。"""
    return _promote_evidence(
        run_dir, run_id, evidence_root,
        copy_names=("run.json", "events.jsonl", "graph.json", "input_snapshot.json",
                    "qa-index.json", "台账-问答.md"),
        raw_manifest_name="raw_manifest.json",
        raw_manifest_schema="raw-manifest-v1",
    )


def resolve_clock(clock: str | None = None, *, restored: str | None = None) -> str:
    """ADR-design-004：委托域实现（单一规范时钟口径），不再静默回退默认值。"""
    return kg_project.resolve_clock(clock, restored=restored)


def clock_from_events(events_path: pathlib.Path, *, run_id: str | None = None) -> str:
    """从 `events.jsonl` 的 `run_clock` 事件恢复规范时钟串（ADR-design-004 D8）。"""
    events_path = pathlib.Path(events_path)
    rows = []
    for line in events_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ConfigError(f"events.jsonl 坏行：{exc}") from exc
        if isinstance(ev, dict) and ev.get("event") == "run_clock":
            rows.append(ev)
    if len(rows) != 1:
        raise ConfigError(f"run_clock 事件须恰一条，实际 {len(rows)} 条")
    row = rows[0]
    payload = row.get("payload")
    clock = payload.get("clock") if isinstance(payload, dict) else row.get("clock")
    if not kg_project.is_canonical_clock(clock):
        raise ConfigError(f"run_clock 非规范串：{clock!r}")
    if run_id is not None and row.get("run_id") != run_id:
        raise ConfigError(f"run_clock run_id 不匹配：{row.get('run_id')!r} != {run_id!r}")
    return clock


def load_case(case_path: pathlib.Path) -> dict:
    case = json.loads(case_path.read_text(encoding="utf-8"))
    base = case_path.parent
    docs = []
    for rel in case.get("docs", []):
        p = (base / rel).resolve()
        raw = p.read_bytes()
        try:
            text = raw.decode("utf-8")
        except Exception as e:
            raise ConfigError(f"invalid utf-8: {p}") from e
        doc_id = p.stem
        docs.append({"id": doc_id, "title": p.name, "text": text, "raw_sha256": sha256_bytes(raw), "bytes": raw})
    # id conflict
    ids = [d["id"] for d in docs]
    if len(ids) != len(set(ids)):
        raise ConfigError("DOC.id conflict")
    questions = case.get("questions") or []
    if len(questions) == 0:
        raise ConfigError("0 questions")
    return {"case": case, "docs": docs, "questions": questions}


def ingest(docs: list[dict]) -> dict:
    nodes = []
    edges = []
    for d in docs:
        nodes.append({"id": d["id"], "type": "DOC", "title": d["title"], "text": d["text"], "sha256": sha256_text(d["text"])})
        passages = kg_retrieval.slice_doc({"id": d["id"], "text": d["text"]})
        for p in passages:
            nodes.append(p)
            edges.append({"from": d["id"], "to": p["id"], "type": "contains"})
    graph = {"version":"1.0","project":"knowledge-qa","nodes":nodes,"edges":edges,"documents_digest":"pending"}
    graph["documents_digest"] = kg_project.compute_documents_digest(graph)
    return graph


def build_questions(graph: dict, questions: list[dict]) -> dict:
    g = copy.deepcopy(graph)
    passages = [n for n in g["nodes"] if n.get("type") == "PASSAGE"]
    for q in questions:
        cands = kg_retrieval.deterministic_candidates(q["text"], passages, limit=5)
        g["nodes"].append(kg_retrieval.make_question(q["id"], q["text"], cands))
    return g


def phase_contract_check(graph: dict, question_id: str, before_ids: set[str], before_edges: int) -> list[dict]:
    nodes = [n for n in graph.get("nodes", []) if n.get("id") not in before_ids and n.get("type") == "ANSWER"]
    new_edges = [e for e in graph.get("edges", []) if e.get("type") == "answered_by" and e.get("from") == question_id and e.get("to") in {n.get("id") for n in nodes}]
    if len(nodes) != 1 or len(new_edges) != 1:
        return [{"code":"PHASE_CONTRACT_MISSING","target":question_id,"field":"answered_by","reason":"S2 must produce exactly 1 ANSWER + 1 answered_by from question"}]
    # answer must have exactly one incoming answered_by from q
    aid = nodes[0]["id"]
    ins = [e for e in graph.get("edges", []) if e.get("type") == "answered_by" and e.get("to") == aid]
    if len(ins) != 1 or ins[0].get("from") != question_id:
        return [{"code":"PHASE_CONTRACT_MISSING","target":aid,"field":"answered_by","reason":"ANSWER must have exactly one answered_by from question"}]
    return []


def default_fake_answerer(*, graph: dict, question: dict, attempt: int, failure_items: list[dict], prompt: str = "") -> dict:
    # deterministic local "model": if candidates exist, cite first candidate with exact quote; else unanswerable
    nodes = {n["id"]: n for n in graph["nodes"] if isinstance(n, dict)}
    q = nodes[question["id"]]
    cands = q.get("candidates") or []
    if not cands:
        ans = {"id": f"{q['id']}::a{attempt}", "type":"ANSWER","status":"unanswerable","text":"文档中没有相关信息。","refusal_reason":"no supporting passage in candidates","citations":[]}
    else:
        p = nodes[cands[0]]
        ans = {"id": f"{q['id']}::a{attempt}", "type":"ANSWER","status":"answered","text":"根据文档可知。","refusal_reason":"","citations":[{"passage_id":p["id"],"quote":p["text"][: min(len(p["text"]), 20)]}]}
    return {"ops":[{"op":"add_node","node":ans},{"op":"add_edge","edge":{"from":q["id"],"to":ans["id"],"type":"answered_by"}}]}


def apply_ops(graph: dict, ops: list[dict], *, allowed_node_types=None, allowed_edge_types=None) -> dict:
    g = copy.deepcopy(graph)
    nodes = {n["id"]: n for n in g.get("nodes", [])}
    allowed_node_types = set(allowed_node_types or {"ANSWER"})
    allowed_edge_types = set(allowed_edge_types or {"answered_by"})
    for op in ops:
        if op.get("op") == "add_node":
            node = op.get("node")
            if not isinstance(node, dict) or node.get("id") in nodes:
                raise ValueError("invalid add_node")
            if node.get("type") not in allowed_node_types:
                raise ValueError(f"node type not allowed: {node.get('type')}")
            g.setdefault("nodes", []).append(node)
            nodes[node["id"]] = node
        elif op.get("op") == "add_edge":
            edge = op.get("edge")
            if not isinstance(edge, dict):
                raise ValueError("invalid add_edge")
            if edge.get("type") not in allowed_edge_types:
                raise ValueError(f"edge type not allowed: {edge.get('type')}")
            if edge.get("from") not in nodes or edge.get("to") not in nodes:
                raise ValueError("edge endpoint missing")
            g.setdefault("edges", []).append(edge)
        else:
            raise ValueError("unsupported op")
    return g


def _failure_items_from_report(rep, fallback_target: str) -> list[dict]:
    items = []
    for i, (level, section, msg) in enumerate(rep.items):
        if level != "FAIL":
            continue
        meta = rep.details.get(i) or {}
        code = meta.get("code") or fc.code_for_section(section)
        items.append({
            "code": code,
            "target": str(meta.get("target") or fallback_target),
            "field": str(meta.get("field") or "unknown"),
            "reason": msg,
        })
    return items


def predicate_results(graph: dict) -> dict:
    """KG0–KG5 全量判定结果（live 重跑比对用；不比对答案文本）。"""
    rep = kg_validate.validate_graph(graph)
    failed = {_PREDICATE_BY_CODE[c] for c in rep.codes() if c in _PREDICATE_BY_CODE}
    return {f"KG{i}": ("fail" if f"KG{i}" in failed else "pass") for i in range(6)}


def compare_live_rerun(graph_a: dict, graph_b: dict) -> dict:
    ra, rb = predicate_results(graph_a), predicate_results(graph_b)
    return {"predicates_equal": ra == rb, "results_a": ra, "results_b": rb}


def replay_recording(run_dir: pathlib.Path):
    """录像重放：input_snapshot + events.jsonl(accepted ops) + raw/ ⇒ 确定性重建 graph。"""
    run_dir = pathlib.Path(run_dir)
    snap_path = run_dir / "input_snapshot.json"
    if not snap_path.is_file():
        raise ConfigError("missing input_snapshot.json")
    snap = json.loads(snap_path.read_text(encoding="utf-8"))
    docs = []
    raw_dir = run_dir / "raw"
    for d in snap.get("docs", []) or []:
        raw_path = raw_dir / f"{d['id']}.txt"
        if not raw_path.is_file():
            raise ConfigError(f"missing raw/{d['id']}.txt")
        raw = raw_path.read_bytes()
        recorded = d.get("sha256")
        if recorded is not None and sha256_bytes(raw) != recorded:
            raise ConfigError(f"raw bytes hash mismatch for {d['id']}")
        docs.append({"id": d["id"], "title": d.get("title", ""), "text": raw.decode("utf-8"),
                     "raw_sha256": sha256_bytes(raw), "bytes": raw})
    graph = ingest(docs)
    graph = build_questions(graph, snap.get("questions") or [])
    events_path = run_dir / "events.jsonl"
    if not events_path.is_file():
        raise ConfigError("missing events.jsonl")
    events = []
    for line in events_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ConfigError(f"events.jsonl 坏行：{exc}") from exc
    if any(isinstance(ev, dict) and ev.get("event") == "run_clock" for ev in events):
        clock = clock_from_events(events_path, run_id=run_dir.name)
        for ev in events:
            if (isinstance(ev, dict) and ev.get("event") == "run_finished"
                    and "clock" in ev and ev.get("clock") != clock):
                raise ConfigError(
                    f"run_finished.clock 与 run_clock 不一致：{ev.get('clock')!r} != {clock!r}")
    for ev in events:
        if (isinstance(ev, dict) and ev.get("event") == "s2_attempt"
                and ev.get("accepted")):
            graph = apply_ops(graph, ev["ops"], allowed_node_types={"ANSWER"}, allowed_edge_types={"answered_by"})
    return graph


def run_case(case_path: pathlib.Path, *, answerer: Callable[..., dict] | None = None,
             run_id: str | None = None, max_attempts: int = 3,
             max_sessions: int | None = None,
             ingest_fn: Callable[[list[dict]], dict] | None = None,
             environment: dict | None = None) -> dict:
    clock = resolve_clock()
    if environment is not None and "clock" in environment and environment["clock"] != clock:
        raise ConfigError(
            f"environment.clock 与解析时钟不一致：{environment['clock']!r} != {clock!r}")
    started_at = now_utc()
    if run_id is None:
        run_id = new_run_id(case_path.parent.name)
    run_id = validate_run_id(run_id)
    out_dir = RUNS_ROOT / run_id
    out_dir.mkdir(parents=True, exist_ok=False)
    events: list[dict] = [{
        "run_id": run_id,
        "event": "run_clock",
        "payload": {"clock": clock, "source": "injected"},
    }]

    def _finish(graph, **kwargs):
        return _finalize(out_dir, graph, environment=environment,
                         started_at=started_at, **kwargs)

    try:
        max_sessions = resolve_max_sessions(cli_value=max_sessions)
    except LiveConfigError as e:
        graph = {"version": "1.0", "project": "knowledge-qa", "nodes": [], "edges": [], "documents_digest": "pending"}
        return _finish(graph, classification="config_error",
                       failure_items=[{"code": "CONFIG", "target": "run", "field": "max_sessions", "reason": str(e)}],
                       clock=clock, model_sessions=0, max_sessions=0, events=events)
    budget = SessionBudget(max_sessions)
    try:
        loaded = load_case(case_path)
    except ConfigError as e:
        graph = {"version": "1.0", "project": "knowledge-qa", "nodes": [], "edges": [], "documents_digest": "pending"}
        return _finish(graph, classification="config_error",
                       failure_items=[{"code": "CONFIG", "target": "case", "field": "input", "reason": str(e)}],
                       clock=clock, model_sessions=0, max_sessions=budget.max_sessions, events=events)
    docs = loaded["docs"]
    questions = loaded["questions"]
    # input snapshot (raw bytes)
    snapshot = {"schema":"knowledge-input-snapshot-v1","docs":[{"id":d["id"],"title":d["title"],"sha256":d["raw_sha256"],"text":d["text"]} for d in docs],"questions":questions}
    (out_dir / "input_snapshot.json").write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    raw_dir = out_dir / "raw"
    raw_dir.mkdir(exist_ok=True)
    for d in docs:
        (raw_dir / f"{d['id']}.txt").write_bytes(d["bytes"])

    graph = (ingest_fn or ingest)(docs)
    # S0
    rep0 = kg_validate.validate_stage(graph, "S0_INTAKE")
    if not rep0.passed:
        # config/internal classification
        codes = rep0.codes()
        cls = "internal_error" if fc.KG0_INGEST_AMBIGUOUS in codes else "config_error"
        return _finish(graph, classification=cls, failure_items=[{"code":codes[0] if codes else fc.KG0_INGEST,"target":"graph","field":"ingest","reason":"S0 failed"}], clock=clock, model_sessions=0, max_sessions=budget.max_sessions, events=events)

    # S1
    graph = build_questions(graph, questions)
    rep1 = kg_validate.validate_stage(graph, "S1_RETRIEVE")
    if not rep1.passed:
        return _finish(graph, classification="config_error", failure_items=[{"code":(rep1.codes() or [fc.REF_INTEGRITY])[0],"target":"graph","field":"candidates","reason":"S1 failed"}], clock=clock, model_sessions=0, max_sessions=budget.max_sessions, events=events)

    answerer = answerer or default_fake_answerer
    failure_code_distribution: dict[str,int] = {}
    final_failure_items: list[dict] = []

    for q in questions:
        qid = q["id"]
        q_failures: list[dict] = []
        written_targets: set[str] = set()
        solved = False
        q_class = None
        for attempt in range(1, max_attempts + 1):
            try:
                budget.consume()
            except BudgetExceeded as e:
                item = {"code": "BUDGET_EXCEEDED", "target": "run", "field": "sessions",
                        "reason": str(e)}
                return _finish(graph, classification="budget_exceeded",
                               failure_items=[item], clock=clock,
                               model_sessions=budget.sessions,
                               max_sessions=budget.max_sessions,
                               failure_code_distribution=failure_code_distribution,
                               events=events)
            before_ids = {n["id"] for n in graph["nodes"]}
            qnode = next(n for n in graph["nodes"] if n.get("id") == qid)
            visible_targets = {qid} | set(qnode.get("candidates") or [])
            prompt = kg_prompt.render_prompt(
                graph, qid, attempt=attempt, failure_items=q_failures,
                visible_targets=visible_targets, written_targets=written_targets,
            )
            evidence: dict = {}
            try:
                out = answerer(graph=copy.deepcopy(graph), question=q, attempt=attempt, failure_items=q_failures, prompt=prompt)
                if isinstance(out, dict):
                    evidence = out.get("evidence") or {}
                ops = out.get("ops") if isinstance(out, dict) else None
                if not isinstance(ops, list):
                    raise ValueError("ops missing")
                trial = apply_ops(graph, ops, allowed_node_types={'ANSWER'}, allowed_edge_types={'answered_by'})
            except LiveBackendError as e:
                ev = getattr(e, "evidence", None)
                if ev is not None:
                    evidence = ev
                item = {"code": "BACKEND_ERROR", "target": "run", "field": "llm-api",
                        "reason": str(e)}
                events.append({"event":"s2_attempt","question_id":qid,"attempt":attempt,"accepted":False,"error":str(e), **evidence})
                return _finish(graph, classification="backend_error",
                               failure_items=[item], clock=clock,
                               model_sessions=budget.sessions,
                               max_sessions=budget.max_sessions,
                               failure_code_distribution=failure_code_distribution,
                               events=events)
            except Exception as e:
                ev = getattr(e, "evidence", None)
                if ev is not None:
                    evidence = ev
                q_failures = [{"code":"PATCH_INVALID","target":qid,"field":"ops","reason":str(e)}]
                final_failure_items = q_failures
                q_class = "patch_invalid"
                events.append({"event":"s2_attempt","question_id":qid,"attempt":attempt,"accepted":False,"error":str(e), **evidence})
                continue
            for n in trial["nodes"]:
                if n.get("id") not in before_ids:
                    written_targets.add(n.get("id"))
            pc = phase_contract_check(trial, qid, before_ids, 0)
            if pc:
                q_failures = pc
                final_failure_items = pc
                q_class = "phase_contract_missing"
                events.append({"event":"s2_attempt","question_id":qid,"attempt":attempt,"ops":ops,"accepted":False,"failure_codes":[x["code"] for x in pc], **evidence})
                if attempt == max_attempts:
                    break
                continue
            rep = kg_validate.validate_stage(trial, "S2_ANSWER", question_id=qid)
            if rep.passed:
                graph = trial
                solved = True
                q_failures = []
                q_class = None
                events.append({"event":"s2_attempt","question_id":qid,"attempt":attempt,"ops":ops,"accepted":True, **evidence})
                break
            # collect failure items
            q_failures = _failure_items_from_report(rep, qid)
            for it in q_failures:
                code = it["code"]
                failure_code_distribution[code] = failure_code_distribution.get(code,0)+1
            final_failure_items = q_failures
            q_class = "validation_failure"
            events.append({"event":"s2_attempt","question_id":qid,"attempt":attempt,"ops":ops,"accepted":False,"failure_codes":[x["code"] for x in q_failures], **evidence})
        if not solved:
            classification = q_class or "validation_failure"
            return _finish(graph, classification=classification, failure_items=final_failure_items, clock=clock, model_sessions=budget.sessions, max_sessions=budget.max_sessions, failure_code_distribution=failure_code_distribution, events=events)

    # S3
    rep3 = kg_validate.validate_stage(graph, "S3_GROUND")
    if not rep3.passed:
        items = _failure_items_from_report(rep3, "graph")
        for it in items:
            failure_code_distribution[it["code"]] = failure_code_distribution.get(it["code"], 0) + 1
        return _finish(graph, classification="validation_failure", failure_items=items, clock=clock, model_sessions=budget.sessions, max_sessions=budget.max_sessions, failure_code_distribution=failure_code_distribution, events=events)

    # project
    artifacts = kg_project.project_all(graph)
    (out_dir / "artifacts").mkdir(exist_ok=True)
    (out_dir / "artifacts" / "answers.json").write_text(json.dumps(artifacts["answers"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "artifacts" / "grounding-report.json").write_text(json.dumps(artifacts["grounding_report"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "qa-index.json").write_text(json.dumps(artifacts["qa_index"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "台账-问答.md").write_text(artifacts["ledger_md"], encoding="utf-8")
    return _finish(graph, classification="ok", failure_items=[], clock=clock, model_sessions=budget.sessions, max_sessions=budget.max_sessions, failure_code_distribution=failure_code_distribution, events=events)


def _finalize(out_dir: pathlib.Path, graph: dict, *, classification: str, failure_items: list[dict], clock: str, model_sessions: int, max_sessions: int = 0, failure_code_distribution=None, events: list[dict] | None = None, environment: dict | None = None, started_at: str | None = None) -> dict:
    (out_dir / "graph.json").write_text(json.dumps(graph, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    run = {
        "schema":"knowledge-e2e-run-v1",
        "classification": classification,
        "failure_items": failure_items,
        "failure_code_distribution": failure_code_distribution or {},
        "model_calls": {"sessions": model_sessions, "max_sessions": max_sessions},
        "environment": {"clock": clock} if environment is None else dict(environment),
        "started_at": started_at or now_utc(),
        "finished_at": now_utc(),
        "graph_hash": kg_project.graph_hash(graph),
    }
    (out_dir / "run.json").write_text(json.dumps(run, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # events.jsonl (complete attempt ops for recording replay)
    all_events = list(events or [])
    all_events.append({"event": "run_finished", "classification": classification, "clock": clock})
    (out_dir / "events.jsonl").write_text(
        "".join(json.dumps(ev, ensure_ascii=False) + "\n" for ev in all_events), encoding="utf-8")
    return run
