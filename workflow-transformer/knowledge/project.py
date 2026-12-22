"""knowledge 域投影（graph -> artifacts）。

Fail-closed: 缺字段/非法形态 => ProjectionError。
不回写 graph。
"""
from __future__ import annotations

import copy
import datetime as _dt
import hashlib
import json
import os
import re
from typing import Any

try:
    from . import validate as validate_mod
except Exception:
    import importlib.util, pathlib, sys
    _p = pathlib.Path(__file__).resolve().with_name('validate.py')
    _spec = importlib.util.spec_from_file_location('_knowledge_validate', _p)
    validate_mod = importlib.util.module_from_spec(_spec)
    sys.modules.setdefault('_knowledge_validate', validate_mod)
    _spec.loader.exec_module(validate_mod)


class ProjectionError(Exception):
    def __init__(self, code: str, message: str, *, affected=None):
        super().__init__(message)
        self.code = code
        self.affected = list(affected or [])


def canon(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def h(obj: Any) -> str:
    """ADR-design-004：`created_at` 移出内容哈希域（非变异剔顶层键；当前 knowledge 产物无该字段，防御性 no-op）。"""
    if isinstance(obj, dict) and "created_at" in obj:
        obj = {k: v for k, v in obj.items() if k != "created_at"}
    return "sha256:" + hashlib.sha256(canon(obj).encode("utf-8")).hexdigest()[:16]


_CLOCK_RE = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})"
    r"(?:\.(\d{1,9}))?(Z|[+-]\d{2}:\d{2})$")
_CANON_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def is_canonical_clock(s: Any) -> bool:
    if not isinstance(s, str) or not _CANON_RE.fullmatch(s):
        return False
    try:
        _dt.datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]),
                     int(s[11:13]), int(s[14:16]), int(s[17:19]))
    except ValueError:
        return False
    return True


def _normalize_clock(s: Any) -> str:
    if not isinstance(s, str) or not s:
        raise ProjectionError("INVALID_CLOCK", "invalid clock", affected=[s])
    m = _CLOCK_RE.fullmatch(s)
    if not m:
        raise ProjectionError("INVALID_CLOCK", "invalid clock", affected=[s])
    y, mo, d, H, M, S = (int(x) for x in m.groups()[:6])
    tz = m.group(8)
    if tz == "Z":
        off = 0
    else:
        hh, mm = int(tz[1:3]), int(tz[4:6])
        if tz == "-00:00" or hh > 23 or mm > 59:
            raise ProjectionError("INVALID_CLOCK", "invalid clock", affected=[s])
        off = (1 if tz[0] == "+" else -1) * (hh * 60 + mm)
    try:
        dt = _dt.datetime(y, mo, d, H, M, S) - _dt.timedelta(minutes=off)
    except (ValueError, OverflowError):
        raise ProjectionError("INVALID_CLOCK", "invalid clock", affected=[s])
    return (f"{dt.year:04d}-{dt.month:02d}-{dt.day:02d}"
            f"T{dt.hour:02d}:{dt.minute:02d}:{dt.second:02d}Z")


def resolve_clock(clock: str | None = None, *, restored: str | None = None) -> str:
    """同 design/project.py::resolve_clock 的规范时钟口径（ADR-design-004 决策 1/2/3）。"""
    if restored is not None:
        if not is_canonical_clock(restored):
            raise ProjectionError("INVALID_CLOCK", "invalid restored clock", affected=[restored])
        if clock is not None:
            if not isinstance(clock, str) or not clock:
                raise ProjectionError("INVALID_CLOCK", "invalid clock", affected=[clock])
            if _normalize_clock(clock) != restored:
                raise ProjectionError("INVALID_CLOCK", "clock conflict", affected=[clock, restored])
            return restored
        if "PROJECT_CLOCK" in os.environ:
            env = os.environ["PROJECT_CLOCK"]
            if not env or _normalize_clock(env) != restored:
                raise ProjectionError("INVALID_CLOCK", "clock conflict", affected=[env, restored])
        return restored
    if clock is not None:
        if not isinstance(clock, str) or not clock:
            raise ProjectionError("INVALID_CLOCK", "invalid clock", affected=[clock])
        return _normalize_clock(clock)
    if "PROJECT_CLOCK" not in os.environ:
        raise ProjectionError("MISSING_CLOCK", "PROJECT_CLOCK required")
    env = os.environ["PROJECT_CLOCK"]
    if not env:
        raise ProjectionError("INVALID_CLOCK", "invalid clock", affected=[env])
    return _normalize_clock(env)


def _nodes(graph: dict) -> dict[str, dict]:
    return {n["id"]: n for n in graph.get("nodes", []) if isinstance(n, dict) and "id" in n}


def compute_documents_digest(graph: dict) -> str:
    docs = []
    for n in graph.get("nodes", []):
        if isinstance(n, dict) and n.get("type") == "DOC":
            docs.append({"doc_id": n.get("id"), "sha256": n.get("sha256")})
    docs.sort(key=lambda x: (str(x.get("doc_id")), str(x.get("sha256"))))
    return "sha256:" + hashlib.sha256(canon(docs).encode("utf-8")).hexdigest()


def graph_hash(graph: dict) -> str:
    return h(graph)


def _question_answer_map(graph: dict) -> dict[str, dict]:
    nodes = _nodes(graph)
    q_to_a = {}
    for e in graph.get("edges", []):
        if not isinstance(e, dict) or e.get("type") != "answered_by":
            continue
        qid, aid = e.get("from"), e.get("to")
        if nodes.get(qid, {}).get("type") == "QUESTION" and nodes.get(aid, {}).get("type") == "ANSWER":
            q_to_a[qid] = nodes[aid]
    return q_to_a


def _require(condition: bool, code: str, msg: str):
    if not condition:
        raise ProjectionError(code, msg)


def _validate_for_projection(graph: dict) -> None:
    rep = validate_mod.validate_graph(graph)
    if not rep.passed:
        raise ProjectionError("VALIDATION_FAILED", f"graph not valid for projection: {rep.codes()[:5]}")


def _answer_entry(graph: dict, q: dict, a: dict) -> dict:
    nodes = _nodes(graph)
    # fail-closed required fields
    for field in ("status", "text", "refusal_reason", "citations"):
        _require(field in a, "MISSING_FIELD", f"ANSWER {a.get('id')} missing {field}")
    status = a["status"]
    text = a["text"]
    refusal = a["refusal_reason"]
    citations = a["citations"]
    _require(isinstance(status, str) and status in ("answered", "unanswerable"), "INVALID_STATUS", f"ANSWER {a.get('id')} invalid status")
    _require(isinstance(text, str), "INVALID_FIELD", f"ANSWER {a.get('id')} text must be string")
    _require(isinstance(refusal, str), "INVALID_FIELD", f"ANSWER {a.get('id')} refusal_reason must be string")
    _require(isinstance(citations, list), "INVALID_FIELD", f"ANSWER {a.get('id')} citations must be list")
    if status == "answered":
        _require(len(citations) >= 1, "INVALID_ANSWER", "answered requires citations")
        _require(text.strip() != "", "INVALID_ANSWER", "answered requires text")
        _require(refusal == "", "INVALID_ANSWER", "answered requires empty refusal_reason")
    else:
        _require(len(citations) == 0, "INVALID_ANSWER", "unanswerable requires empty citations")
        _require(refusal.strip() != "", "INVALID_ANSWER", "unanswerable requires refusal_reason")
        _require(text.strip() != "", "INVALID_ANSWER", "unanswerable requires text")
    norm_citations = []
    for i, c in enumerate(citations):
        _require(isinstance(c, dict), "INVALID_CITATION", f"citation {i} not object")
        _require("passage_id" in c and "quote" in c, "INVALID_CITATION", f"citation {i} missing keys")
        pid = c["passage_id"]
        quote = c["quote"]
        _require(isinstance(pid, str) and isinstance(quote, str), "INVALID_CITATION", f"citation {i} bad types")
        p = nodes.get(pid)
        _require(isinstance(p, dict) and p.get("type") == "PASSAGE", "CITATION_UNRESOLVED", f"citation passage missing: {pid}")
        for k in ("start", "end"):
            _require(k in p and isinstance(p[k], int), "MISSING_PASSAGE_FIELD", f"PASSAGE {pid} missing {k}")
        _require("text" in p and isinstance(p["text"], str), "MISSING_PASSAGE_FIELD", f"PASSAGE {pid} missing text")
        norm_citations.append({"passage_id": pid, "quote": quote, "start": p["start"], "end": p["end"]})
    entry = {
        "question_id": q["id"],
        "question": q.get("text", ""),
        "status": status,
        "answer": text,
        "refusal_reason": refusal,
        "citations": norm_citations,
        "candidates": list(q.get("candidates") or []),
    }
    entry["hash"] = h(entry)
    return entry


def project_answers(graph: dict) -> dict:
    _validate_for_projection(graph)
    gh = graph_hash(graph)
    q_to_a = _question_answer_map(graph)
    items = []
    for q in [n for n in graph.get("nodes", []) if isinstance(n, dict) and n.get("type") == "QUESTION"]:
        a = q_to_a.get(q["id"])
        _require(a is not None, "MISSING_ANSWER", f"question missing answer: {q['id']}")
        items.append(_answer_entry(graph, q, a))
    items.sort(key=lambda x: x["question_id"])
    return {
        "schema": "knowledge-answers-v1",
        "graph_hash": gh,
        "inputs": [{"kind": "question", "id": it["question_id"], "hash": it["hash"]} for it in items],
        "items": items,
    }


def project_grounding_report(graph: dict) -> dict:
    _validate_for_projection(graph)
    gh = graph_hash(graph)
    q_to_a = _question_answer_map(graph)
    # collect failure codes by revalidating (should be green but keep structure)
    rep = validate_mod.validate_graph(graph)
    items = []
    for q in [n for n in graph.get("nodes", []) if isinstance(n, dict) and n.get("type") == "QUESTION"]:
        a = q_to_a.get(q["id"])
        _require(a is not None, "MISSING_ANSWER", f"question missing answer: {q['id']}")
        citations = a.get("citations") or []
        used = [c.get("passage_id") for c in citations if isinstance(c, dict)]
        candidates = list(q.get("candidates") or [])
        diff = sorted(set(candidates) - set([u for u in used if isinstance(u, str)]))
        item = {
            "question_id": q["id"],
            "answer_id": a.get("id"),
            "status": a.get("status"),
            "candidates": candidates,
            "used_passage_ids": used,
            "unused_candidates": diff,
            "predicates": {"KG0": "pass", "KG1": "pass", "KG2": "pass", "KG3": "pass", "KG4": "pass", "KG5": "pass"},
        }
        item["hash"] = h(item)
        items.append(item)
    items.sort(key=lambda x: x["question_id"])
    failure_code_distribution = {}
    for c in rep.codes():
        failure_code_distribution[c] = failure_code_distribution.get(c, 0) + 1
    return {
        "schema": "knowledge-grounding-report-v1",
        "graph_hash": gh,
        "inputs": [{"kind": "question", "id": it["question_id"], "hash": it["hash"]} for it in items],
        "items": items,
        "failure_code_distribution": failure_code_distribution,
    }


def project_qa_index(graph: dict) -> dict:
    _validate_for_projection(graph)
    gh = graph_hash(graph)
    docs = []
    for n in graph.get("nodes", []):
        if isinstance(n, dict) and n.get("type") == "DOC":
            docs.append({"doc_id": n["id"], "title": n.get("title",""), "sha256": n["sha256"], "text_len": len(n.get("text",""))})
    docs.sort(key=lambda x: x["doc_id"])
    passages = []
    # map passage->doc
    nodes = _nodes(graph)
    p_to_doc = {}
    for e in graph.get("edges", []):
        if isinstance(e, dict) and e.get("type") == "contains" and nodes.get(e.get("from"),{}).get("type")=="DOC" and nodes.get(e.get("to"),{}).get("type")=="PASSAGE":
            p_to_doc[e["to"]] = e["from"]
    for n in graph.get("nodes", []):
        if isinstance(n, dict) and n.get("type") == "PASSAGE":
            for k in ("start","end","text"):
                _require(k in n, "MISSING_PASSAGE_FIELD", f"PASSAGE {n.get('id')} missing {k}")
            passages.append({
                "passage_id": n["id"], "doc_id": p_to_doc.get(n["id"]),
                "start": n["start"], "end": n["end"], "text": n["text"],
            })
    passages.sort(key=lambda x: (str(x.get("doc_id")), int(x["start"]), int(x["end"]), str(x["passage_id"])))
    digest = compute_documents_digest(graph)
    return {
        "schema": "knowledge-qa-index-v1",
        "graph_hash": gh,
        "documents_digest": digest,
        "inputs": [{"kind":"documents_digest","id":"documents_digest","hash":h({"documents_digest":digest, "graph_hash":gh})}],
        "docs": docs,
        "passages": passages,
    }


def project_ledger_md(graph: dict, answers: dict) -> str:
    lines = ["# 台账-问答", "", f"- graph_hash: {answers['graph_hash']}", ""]
    for item in answers["items"]:
        lines.append(f"## {item['question_id']}")
        lines.append("")
        lines.append(f"- 问题: {item['question']}")
        lines.append(f"- 状态: {item['status']}")
        lines.append(f"- 回答: {item['answer']}")
        lines.append(f"- 拒答理由: {item['refusal_reason']}")
        lines.append("- 引用:")
        if item["citations"]:
            for c in item["citations"]:
                lines.append(f"  - passage_id: {c['passage_id']} | start: {c['start']} | end: {c['end']} | quote: {c['quote']}")
        else:
            lines.append("  - (none)")
        lines.append("")
    return "\n".join(lines)


def project_all(graph: dict) -> dict:
    answers = project_answers(graph)
    report = project_grounding_report(graph)
    qa_index = project_qa_index(graph)
    ledger = project_ledger_md(graph, answers)
    # add downstream hashes
    ledger_hash = h({"graph_hash": answers["graph_hash"], "items": answers["inputs"]})
    qa_index["inputs"] = [{"kind":"documents_digest","id":"documents_digest","hash":h({"documents_digest":qa_index["documents_digest"], "graph_hash":qa_index["graph_hash"]})}]
    return {
        "answers": answers,
        "grounding_report": report,
        "qa_index": qa_index,
        "ledger_md": ledger,
        "ledger_hash": ledger_hash,
    }


def mark_stale(artifacts: dict, graph: dict) -> dict:
    """Return a copy of projected artifacts with stale flags.

    Upstream change => downstream marked stale; per-question granularity:
    only questions whose projected entry hash changed are marked stale
    (unaffected subgraphs stay fresh).
    """
    out = copy.deepcopy(artifacts)
    gh = graph_hash(graph)
    if "answers" in out:
        art = out["answers"]
        art["stale"] = art.get("graph_hash") != gh
        try:
            current = {it["question_id"]: it for it in project_answers(graph)["items"]}
        except ProjectionError:
            current = {}
        for item in art.get("items", []):
            cur = current.get(item.get("question_id"))
            item["stale"] = cur is None or cur.get("hash") != item.get("hash")
    if "grounding_report" in out:
        art = out["grounding_report"]
        art["stale"] = art.get("graph_hash") != gh
        try:
            current = {it["question_id"]: it for it in project_grounding_report(graph)["items"]}
        except ProjectionError:
            current = {}
        for item in art.get("items", []):
            cur = current.get(item.get("question_id"))
            item["stale"] = cur is None or cur.get("hash") != item.get("hash")
    if "qa_index" in out:
        art = out["qa_index"]
        art["stale"] = art.get("graph_hash") != gh
        try:
            cur = project_qa_index(graph)
            if art.get("documents_digest") != cur.get("documents_digest"):
                art["stale"] = True
        except ProjectionError:
            art["stale"] = True
    return out


def reconcile_input_snapshot(snapshot: dict, graph: dict) -> list[str]:
    """图外对账点：input_snapshot 原始字节 sha256 vs 图内 DOC.sha256。

    文档字节变更但未重摄取时，图内谓词仍绿；只有本对账能发现。
    返回违规描述列表（空列表 = 对账通过）。
    """
    violations: list[str] = []
    snap_docs: dict[str, dict] = {}
    if isinstance(snapshot, dict):
        for d in snapshot.get("docs", []) or []:
            if isinstance(d, dict) and isinstance(d.get("id"), str):
                snap_docs[d["id"]] = d
    graph_docs = {
        n.get("id"): n
        for n in (graph.get("nodes", []) if isinstance(graph, dict) else [])
        if isinstance(n, dict) and n.get("type") == "DOC"
    }
    for did in sorted(graph_docs):
        gd = graph_docs[did]
        sd = snap_docs.get(did)
        if sd is None:
            violations.append(f"DOC {did} 缺失于 input_snapshot")
            continue
        snap_sha = sd.get("sha256")
        if not isinstance(snap_sha, str) or snap_sha != gd.get("sha256"):
            violations.append(
                f"DOC {did} 字节哈希不一致: snapshot={snap_sha!r} graph={gd.get('sha256')!r}"
            )
    for did in sorted(set(snap_docs) - set(graph_docs)):
        violations.append(f"input_snapshot 文档 {did} 不在图内（未摄取或已删除）")
    return violations
