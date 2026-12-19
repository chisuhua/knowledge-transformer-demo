#!/usr/bin/env python3
"""knowledge 域 E2E 示例编排（最小可审计实现）。"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import pathlib
import shutil
import sys
from typing import Callable

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
KG = ROOT / "workflow-transformer" / "knowledge"
if str(KG) not in sys.path:
    sys.path.insert(0, str(KG))
if str(ROOT / "compiler") not in sys.path:
    sys.path.insert(0, str(ROOT / "compiler"))

import failure_codes as fc  # type: ignore
import project as kg_project  # type: ignore
import prompt_projection as kg_prompt  # type: ignore
import retrieval as kg_retrieval  # type: ignore
import validate as kg_validate  # type: ignore

RUNS_ROOT = HERE / "runs"
EVIDENCE_ROOT = HERE / "evidence"
CASES_ROOT = HERE / "cases"
REQUIRED_ENV = ("E2E_LLM_ENDPOINT", "E2E_LLM_API_KEY", "E2E_LLM_PROVIDER", "E2E_LLM_MODEL")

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


class LiveConfigError(ConfigError):
    pass


class InternalError(Exception):
    pass


def discover_cases() -> list:
    """用例 id 列表（排序）。"""
    return sorted(p.parent.name for p in CASES_ROOT.glob("*/case.json"))


def case_path(case_id: str) -> pathlib.Path:
    p = CASES_ROOT / case_id / "case.json"
    if not p.is_file():
        raise LiveConfigError(f"未知用例：{case_id}（可用：{', '.join(discover_cases())}）")
    return p


def load_llm_config(timeout: float | None = None) -> dict:
    """live 配置：缺任一凭据变量 ⇒ fail（不得 skip）。"""
    missing = [k for k in REQUIRED_ENV if not os.environ.get(k)]
    if missing:
        raise LiveConfigError(
            "live example requires credentials; fail (not skip). missing: " + ", ".join(missing))
    provider = os.environ["E2E_LLM_PROVIDER"].strip()
    model = os.environ["E2E_LLM_MODEL"].strip()
    for key, value in (("E2E_LLM_PROVIDER", provider), ("E2E_LLM_MODEL", model)):
        if not value or value.lower() in ("fake", "unknown"):
            raise LiveConfigError(f"{key} 不得为空 / fake / unknown：{value!r}")
    return {
        "endpoint": os.environ["E2E_LLM_ENDPOINT"].strip(),
        "api_key": os.environ["E2E_LLM_API_KEY"],
        "provider": provider,
        "model": model,
        "timeout": float(timeout if timeout is not None else os.environ.get("E2E_LLM_TIMEOUT", "120")),
    }


def _call_live_model(cfg: dict, prompt: str, *, run_id: str, ledger_path: pathlib.Path) -> str:
    """走内核 llm-api 后端调用模型（与 design 示例同形，不复制后端）。"""
    from kernel.runner import RunOptions, run as run_kernel  # type: ignore
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    result = run_kernel(RunOptions(
        ledger_path=ledger_path,
        backend="llm-api",
        backend_source="explicit",
        run_id=run_id,
        fragments=[prompt],
        backend_kwargs={
            "endpoint": cfg["endpoint"],
            "api_key": cfg["api_key"],
            "provider": cfg["provider"],
            "model": cfg["model"],
            "timeout": cfg["timeout"],
        },
    ))
    if result.get("failed"):
        raise RuntimeError(f"llm-api run failed: {result.get('reason', '')}")
    patch = result.get("patch") or ""
    if not patch.strip():
        raise RuntimeError("模型返回空文本")
    return patch


def make_live_answerer(cfg: dict, *, run_id_prefix: str = "live") -> Callable[..., dict]:
    """按题调用模型的 answerer（模型只产 ops：ANSWER + answered_by）。"""
    def answerer(*, graph, question, attempt, failure_items, prompt):
        run_id = f"{run_id_prefix}:{question['id']}:a{attempt}"
        ledger_path = RUNS_ROOT / run_id_prefix / "raw" / f"llm-{question['id']}-a{attempt}.jsonl"
        patch = _call_live_model(cfg, prompt, run_id=run_id, ledger_path=ledger_path)
        payload = json.loads(patch)
        if not isinstance(payload, dict) or not isinstance(payload.get("ops"), list):
            raise ValueError("模型输出不是合法 JSON ops")
        return payload
    return answerer


def promote_evidence(run_dir: pathlib.Path, run_id: str,
                     evidence_root: pathlib.Path = EVIDENCE_ROOT) -> pathlib.Path:
    """证据提升（显式动作）：raw/ 本体留在 run 目录，证据只记 sha256 与大小。"""
    run_dir = pathlib.Path(run_dir)
    dest = evidence_root / run_id
    if dest.exists():
        raise FileExistsError(f"证据目录已存在：{dest}")
    dest.mkdir(parents=True)
    for name in ("run.json", "events.jsonl", "graph.json", "input_snapshot.json",
                 "qa-index.json", "台账-问答.md"):
        src = run_dir / name
        if src.is_file():
            shutil.copy2(src, dest / name)
    if (run_dir / "artifacts").is_dir():
        shutil.copytree(run_dir / "artifacts", dest / "artifacts")
    raw_dir = run_dir / "raw"
    raw_manifest = []
    if raw_dir.is_dir():
        for p in sorted(raw_dir.iterdir()):
            if p.is_file():
                data = p.read_bytes()
                raw_manifest.append({"name": p.name, "sha256": _sha256_bytes(data), "size": len(data)})
    (dest / "raw_manifest.json").write_text(
        json.dumps({"schema": "knowledge-evidence-raw-manifest-v1", "files": raw_manifest},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return dest


def _sha256_bytes(b: bytes) -> str:
    return "sha256:" + hashlib.sha256(b).hexdigest()


def _sha256_text(s: str) -> str:
    return "sha256:" + hashlib.sha256(s.encode("utf-8")).hexdigest()


def resolve_clock() -> str:
    c = os.environ.get("PROJECT_CLOCK")
    if not c:
        raise ConfigError("PROJECT_CLOCK missing")
    return c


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
        docs.append({"id": doc_id, "title": p.name, "text": text, "raw_sha256": _sha256_bytes(raw), "bytes": raw})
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
        nodes.append({"id": d["id"], "type": "DOC", "title": d["title"], "text": d["text"], "sha256": _sha256_text(d["text"])})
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
        if recorded is not None and _sha256_bytes(raw) != recorded:
            raise ConfigError(f"raw bytes hash mismatch for {d['id']}")
        docs.append({"id": d["id"], "title": d.get("title", ""), "text": raw.decode("utf-8"),
                     "raw_sha256": _sha256_bytes(raw), "bytes": raw})
    graph = ingest(docs)
    graph = build_questions(graph, snap.get("questions") or [])
    events_path = run_dir / "events.jsonl"
    if not events_path.is_file():
        raise ConfigError("missing events.jsonl")
    for line in events_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        ev = json.loads(line)
        if ev.get("event") == "s2_attempt" and ev.get("accepted"):
            graph = apply_ops(graph, ev["ops"], allowed_node_types={"ANSWER"}, allowed_edge_types={"answered_by"})
    return graph


def run_case(case_path: pathlib.Path, *, answerer: Callable[..., dict] | None = None, run_id: str = "run-test",
             max_attempts: int = 3, ingest_fn: Callable[[list[dict]], dict] | None = None) -> dict:
    clock = os.environ.get("PROJECT_CLOCK", "1970-01-01T00:00:00Z")
    out_dir = RUNS_ROOT / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    events: list[dict] = []
    try:
        loaded = load_case(case_path)
    except ConfigError as e:
        graph = {"version": "1.0", "project": "knowledge-qa", "nodes": [], "edges": [], "documents_digest": "pending"}
        return _finalize(out_dir, graph, classification="config_error",
                         failure_items=[{"code": "CONFIG", "target": "case", "field": "input", "reason": str(e)}],
                         clock=clock, model_sessions=0, events=events)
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
        return _finalize(out_dir, graph, classification=cls, failure_items=[{"code":codes[0] if codes else fc.KG0_INGEST,"target":"graph","field":"ingest","reason":"S0 failed"}], clock=clock, model_sessions=0, events=events)

    # S1
    graph = build_questions(graph, questions)
    rep1 = kg_validate.validate_stage(graph, "S1_RETRIEVE")
    if not rep1.passed:
        return _finalize(out_dir, graph, classification="config_error", failure_items=[{"code":(rep1.codes() or [fc.REF_INTEGRITY])[0],"target":"graph","field":"candidates","reason":"S1 failed"}], clock=clock, model_sessions=0, events=events)

    model_sessions = 0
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
            model_sessions += 1
            before_ids = {n["id"] for n in graph["nodes"]}
            qnode = next(n for n in graph["nodes"] if n.get("id") == qid)
            visible_targets = {qid} | set(qnode.get("candidates") or [])
            prompt = kg_prompt.render_prompt(
                graph, qid, attempt=attempt, failure_items=q_failures,
                visible_targets=visible_targets, written_targets=written_targets,
            )
            try:
                out = answerer(graph=copy.deepcopy(graph), question=q, attempt=attempt, failure_items=q_failures, prompt=prompt)
                ops = out.get("ops")
                if not isinstance(ops, list):
                    raise ValueError("ops missing")
                trial = apply_ops(graph, ops, allowed_node_types={'ANSWER'}, allowed_edge_types={'answered_by'})
            except Exception as e:
                q_failures = [{"code":"PATCH_INVALID","target":qid,"field":"ops","reason":str(e)}]
                final_failure_items = q_failures
                q_class = "patch_invalid"
                events.append({"event":"s2_attempt","question_id":qid,"attempt":attempt,"accepted":False,"error":str(e)})
                continue
            for n in trial["nodes"]:
                if n.get("id") not in before_ids:
                    written_targets.add(n.get("id"))
            pc = phase_contract_check(trial, qid, before_ids, 0)
            if pc:
                q_failures = pc
                final_failure_items = pc
                q_class = "phase_contract_missing"
                events.append({"event":"s2_attempt","question_id":qid,"attempt":attempt,"ops":ops,"accepted":False,"failure_codes":[x["code"] for x in pc]})
                if attempt == max_attempts:
                    break
                continue
            rep = kg_validate.validate_stage(trial, "S2_ANSWER", question_id=qid)
            if rep.passed:
                graph = trial
                solved = True
                q_failures = []
                q_class = None
                events.append({"event":"s2_attempt","question_id":qid,"attempt":attempt,"ops":ops,"accepted":True})
                break
            # collect failure items
            q_failures = _failure_items_from_report(rep, qid)
            for it in q_failures:
                code = it["code"]
                failure_code_distribution[code] = failure_code_distribution.get(code,0)+1
            final_failure_items = q_failures
            q_class = "validation_failure"
            events.append({"event":"s2_attempt","question_id":qid,"attempt":attempt,"ops":ops,"accepted":False,"failure_codes":[x["code"] for x in q_failures]})
        if not solved:
            classification = q_class or "validation_failure"
            return _finalize(out_dir, graph, classification=classification, failure_items=final_failure_items, clock=clock, model_sessions=model_sessions, failure_code_distribution=failure_code_distribution, events=events)

    # S3
    rep3 = kg_validate.validate_stage(graph, "S3_GROUND")
    if not rep3.passed:
        items = _failure_items_from_report(rep3, "graph")
        for it in items:
            failure_code_distribution[it["code"]] = failure_code_distribution.get(it["code"], 0) + 1
        return _finalize(out_dir, graph, classification="validation_failure", failure_items=items, clock=clock, model_sessions=model_sessions, failure_code_distribution=failure_code_distribution, events=events)

    # project
    artifacts = kg_project.project_all(graph)
    (out_dir / "artifacts").mkdir(exist_ok=True)
    (out_dir / "artifacts" / "answers.json").write_text(json.dumps(artifacts["answers"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "artifacts" / "grounding-report.json").write_text(json.dumps(artifacts["grounding_report"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "qa-index.json").write_text(json.dumps(artifacts["qa_index"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "台账-问答.md").write_text(artifacts["ledger_md"], encoding="utf-8")
    return _finalize(out_dir, graph, classification="ok", failure_items=[], clock=clock, model_sessions=model_sessions, failure_code_distribution=failure_code_distribution, events=events)


def _finalize(out_dir: pathlib.Path, graph: dict, *, classification: str, failure_items: list[dict], clock: str, model_sessions: int, failure_code_distribution=None, events: list[dict] | None = None) -> dict:
    (out_dir / "graph.json").write_text(json.dumps(graph, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    run = {
        "schema":"knowledge-e2e-run-v1",
        "classification": classification,
        "failure_items": failure_items,
        "failure_code_distribution": failure_code_distribution or {},
        "model_calls": {"sessions": model_sessions},
        "environment": {"clock": clock},
        "graph_hash": kg_project.graph_hash(graph),
    }
    (out_dir / "run.json").write_text(json.dumps(run, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # events.jsonl (complete attempt ops for recording replay)
    all_events = list(events or [])
    all_events.append({"event": "run_finished", "classification": classification, "clock": clock})
    (out_dir / "events.jsonl").write_text(
        "".join(json.dumps(ev, ensure_ascii=False) + "\n" for ev in all_events), encoding="utf-8")
    return run
