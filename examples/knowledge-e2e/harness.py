#!/usr/bin/env python3
"""knowledge 域 E2E 示例编排（最小可审计实现）。"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import pathlib
import sys
from typing import Any, Callable

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
KG = ROOT / "workflow-transformer" / "knowledge"
if str(KG) not in sys.path:
    sys.path.insert(0, str(KG))
if str(ROOT / "compiler") not in sys.path:
    sys.path.insert(0, str(ROOT / "compiler"))

import failure_codes as fc  # type: ignore
import project as kg_project  # type: ignore
import retrieval as kg_retrieval  # type: ignore
import validate as kg_validate  # type: ignore
import prompt_projection as kg_prompt  # type: ignore

RUNS_ROOT = HERE / "runs"


class ConfigError(Exception):
    pass


class InternalError(Exception):
    pass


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


def default_fake_answerer(*, graph: dict, question: dict, attempt: int, failure_items: list[dict]) -> dict:
    # deterministic local "model": if candidates exist, cite first candidate with exact quote; else unanswerable
    nodes = {n["id"]: n for n in graph["nodes"] if isinstance(n, dict)}
    q = nodes[question["id"]]
    cands = q.get("candidates") or []
    if not cands:
        ans = {"id": f"{q['id']}::a{attempt}", "type":"ANSWER","status":"unanswerable","text":"文档中没有相关信息。","refusal_reason":"no supporting passage in candidates","citations":[]}
    else:
        p = nodes[cands[0]]
        # if previous failure asked for KG3, return corrected exact quote
        ans = {"id": f"{q['id']}::a{attempt}", "type":"ANSWER","status":"answered","text":"根据文档可知。","refusal_reason":"","citations":[{"passage_id":p["id"],"quote":p["text"][: min(len(p["text"]), 20)]}]}
        if any(it.get("code") == fc.KG_CITATION_NOT_VERBATIM for it in failure_items):
            ans["citations"][0]["quote"] = p["text"][: min(len(p["text"]), 20)]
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


def run_case(case_path: pathlib.Path, *, answerer: Callable[..., dict] | None = None, run_id: str = "run-test", max_attempts: int = 3) -> dict:
    clock = os.environ.get("PROJECT_CLOCK", "1970-01-01T00:00:00Z")
    loaded = load_case(case_path)
    docs = loaded["docs"]
    questions = loaded["questions"]
    out_dir = RUNS_ROOT / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    # input snapshot (raw bytes)
    snapshot = {"schema":"knowledge-input-snapshot-v1","docs":[{"id":d["id"],"title":d["title"],"sha256":d["raw_sha256"],"text":d["text"]} for d in docs],"questions":questions}
    (out_dir / "input_snapshot.json").write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    graph = ingest(docs)
    # S0
    rep0 = kg_validate.validate_stage(graph, "S0_INTAKE")
    if not rep0.passed:
        # config/internal classification
        codes = rep0.codes()
        cls = "internal_error" if fc.KG0_INGEST_AMBIGUOUS in codes else "config_error"
        return _finalize(out_dir, graph, classification=cls, failure_items=[{"code":codes[0] if codes else fc.KG0_INGEST,"target":"graph","field":"ingest","reason":"S0 failed"}], clock=clock, model_sessions=0)

    # S1
    graph = build_questions(graph, questions)
    rep1 = kg_validate.validate_stage(graph, "S1_RETRIEVE")
    if not rep1.passed:
        return _finalize(out_dir, graph, classification="config_error", failure_items=[{"code":(rep1.codes() or [fc.REF_INTEGRITY])[0],"target":"graph","field":"candidates","reason":"S1 failed"}], clock=clock, model_sessions=0)

    model_sessions = 0
    answerer = answerer or default_fake_answerer
    failure_code_distribution: dict[str,int] = {}
    final_failure_items: list[dict] = []
    classification = "ok"

    for q in questions:
        qid = q["id"]
        q_failures: list[dict] = []
        attempts = 0
        solved = False
        for attempt in range(1, max_attempts + 1):
            attempts = attempt
            model_sessions += 1
            before_ids = {n["id"] for n in graph["nodes"]}
            try:
                out = answerer(graph=copy.deepcopy(graph), question=q, attempt=attempt, failure_items=q_failures)
                ops = out.get("ops")
                if not isinstance(ops, list):
                    raise ValueError("ops missing")
                graph = apply_ops(graph, ops, allowed_node_types={'ANSWER'}, allowed_edge_types={'answered_by'})
            except Exception as e:
                q_failures = [{"code":"PATCH_INVALID","target":qid,"field":"ops","reason":str(e)}]
                final_failure_items = q_failures
                continue
            pc = phase_contract_check(graph, qid, before_ids, 0)
            if pc:
                q_failures = pc
                final_failure_items = pc
                classification = "phase_contract_missing"
                # remove bad nodes? simplest: keep and mark failed
                solved = False
                if attempt == max_attempts:
                    break
                continue
            rep = kg_validate.validate_stage(graph, "S2_ANSWER", question_id=qid)
            if rep.passed:
                solved = True
                q_failures = []
                break
            # collect failure items
            q_failures = []
            for i,(level,section,msg) in enumerate(rep.items):
                if level != "FAIL":
                    continue
                meta = rep.details.get(i) or {}
                code = meta.get("code") or ("SCHEMA" if section=="Schema" else "VALIDATION")
                q_failures.append({"code":code,"target":str(meta.get("target") or qid),"field":str(meta.get("field") or "unknown"),"reason":msg})
                failure_code_distribution[code] = failure_code_distribution.get(code,0)+1
            final_failure_items = q_failures
            classification = "validation_failure"
        if not solved:
            # budget exhausted
            if classification == "ok":
                classification = "validation_failure"
            result = _finalize(out_dir, graph, classification=classification if classification!="ok" else "budget_exceeded", failure_items=final_failure_items, clock=clock, model_sessions=model_sessions, failure_code_distribution=failure_code_distribution)
            return result

    # S3
    rep3 = kg_validate.validate_stage(graph, "S3_GROUND")
    if not rep3.passed:
        items = []
        for i,(level,section,msg) in enumerate(rep3.items):
            if level!="FAIL": continue
            meta=rep3.details.get(i) or {}
            code=meta.get("code") or "VALIDATION"
            items.append({"code":code,"target":str(meta.get("target") or "graph"),"field":str(meta.get("field") or "unknown"),"reason":msg})
            failure_code_distribution[code]=failure_code_distribution.get(code,0)+1
        return _finalize(out_dir, graph, classification="validation_failure", failure_items=items, clock=clock, model_sessions=model_sessions, failure_code_distribution=failure_code_distribution)

    # project
    artifacts = kg_project.project_all(graph)
    (out_dir / "artifacts").mkdir(exist_ok=True)
    (out_dir / "artifacts" / "answers.json").write_text(json.dumps(artifacts["answers"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "artifacts" / "grounding-report.json").write_text(json.dumps(artifacts["grounding_report"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "qa-index.json").write_text(json.dumps(artifacts["qa_index"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "台账-问答.md").write_text(artifacts["ledger_md"], encoding="utf-8")
    return _finalize(out_dir, graph, classification="ok", failure_items=[], clock=clock, model_sessions=model_sessions, failure_code_distribution=failure_code_distribution, artifacts=artifacts)


def _finalize(out_dir: pathlib.Path, graph: dict, *, classification: str, failure_items: list[dict], clock: str, model_sessions: int, failure_code_distribution=None, artifacts=None) -> dict:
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
    # events.jsonl minimal
    (out_dir / "events.jsonl").write_text(json.dumps({"event":"run_finished","classification":classification,"clock":clock}, ensure_ascii=False) + "\n", encoding="utf-8")
    (out_dir / "raw").mkdir(exist_ok=True)
    return run
