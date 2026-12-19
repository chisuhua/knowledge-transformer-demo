"""knowledge 域校验器（KG0–KG5）。

真源：docs/architecture/knowledge-e2e-predicates.md（本文不复制判定式）。
公开入口：validate_graph / validate_stage。
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

from jsonschema import Draft202012Validator

try:
    from . import failure_codes as fc
except Exception:
    import importlib.util, pathlib, sys
    _p = pathlib.Path(__file__).resolve().with_name('failure_codes.py')
    _spec = importlib.util.spec_from_file_location('_knowledge_failure_codes', _p)
    fc = importlib.util.module_from_spec(_spec)
    sys.modules.setdefault('_knowledge_failure_codes', fc)
    _spec.loader.exec_module(fc)


STAGES = ("S0_INTAKE", "S1_RETRIEVE", "S2_ANSWER", "S3_GROUND")


class Report:
    def __init__(self) -> None:
        self.items: list[tuple[str, str, str]] = []  # (level, section, message)
        self.details: dict[int, dict[str, Any]] = {}

    def fail(self, section: str, msg: str, *, target=None, field=None, code=None, level_class="L2"):
        self.items.append(("FAIL", section, msg))
        self._record(target, field, code, level_class)

    def warn(self, section: str, msg: str, *, target=None, field=None, code=None, level_class="L2"):
        self.items.append(("WARN", section, msg))
        self._record(target, field, code, level_class)

    def ok(self, section: str, msg: str):
        self.items.append(("OK", section, msg))

    def _record(self, target, field, code, level_class):
        if target is None and field is None and code is None and level_class == "L2":
            return
        self.details[len(self.items) - 1] = {
            "target": target,
            "field": field,
            "code": code,
            "level_class": level_class,
        }

    @property
    def passed(self) -> bool:
        return not any(level == "FAIL" for level, _, _ in self.items)

    def codes(self) -> list[str]:
        out = []
        for i, (level, _section, _msg) in enumerate(self.items):
            if level != "FAIL":
                continue
            meta = self.details.get(i) or {}
            code = meta.get("code")
            if code:
                out.append(code)
        return out


def _sha256_text(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def _load_schema() -> dict:
    from pathlib import Path
    p = Path(__file__).resolve().parent / "schema" / "graph.schema.json"
    return json.loads(p.read_text(encoding="utf-8"))


_SCHEMA = None
_VALIDATOR = None


def _validator() -> Draft202012Validator:
    global _SCHEMA, _VALIDATOR
    if _VALIDATOR is None:
        _SCHEMA = _load_schema()
        _VALIDATOR = Draft202012Validator(_SCHEMA)
    return _VALIDATOR


def _index(graph: dict):
    nodes = {n["id"]: n for n in graph.get("nodes", []) if isinstance(n, dict) and "id" in n}
    edges = [e for e in graph.get("edges", []) if isinstance(e, dict)]
    out: dict[str, list[dict]] = {}
    inc: dict[str, list[dict]] = {}
    for e in edges:
        out.setdefault(e.get("from"), []).append(e)
        inc.setdefault(e.get("to"), []).append(e)
    return nodes, edges, out, inc


def _node_type(nodes, nid):
    n = nodes.get(nid)
    return n.get("type") if isinstance(n, dict) else None


def validate_schema(graph: dict, rep: Report) -> None:
    v = _validator()
    errors = sorted(v.iter_errors(graph), key=lambda e: list(e.path))
    for err in errors:
        path = ".".join(str(x) for x in err.path) or "$"
        rep.fail("Schema", f"{path}: {err.message}", target=path, field="schema", code=fc.SCHEMA)
    if not errors:
        rep.ok("Schema", "schema valid")


def validate_ref_integrity(graph: dict, rep: Report) -> None:
    nodes, edges, _out, _inc = _index(graph)
    before = len([i for i in rep.items if i[0] == "FAIL"])
    for e in edges:
        et = e.get("type")
        frm = e.get("from")
        to = e.get("to")
        if frm not in nodes:
            rep.fail("引用完整性", f"edge {et} from 不存在: {frm}", target=str(frm), field="from", code=fc.REF_INTEGRITY)
        if to not in nodes:
            rep.fail("引用完整性", f"edge {et} to 不存在: {to}", target=str(to), field="to", code=fc.REF_INTEGRITY)
        if frm in nodes and to in nodes:
            ft = nodes[frm].get("type")
            tt = nodes[to].get("type")
            if et == "contains" and (ft, tt) != ("DOC", "PASSAGE"):
                rep.fail("引用完整性", f"contains 端点类型非法: {ft}->{tt}", target=str(frm), field="type", code=fc.REF_INTEGRITY)
            if et == "answered_by" and (ft, tt) != ("QUESTION", "ANSWER"):
                rep.fail("引用完整性", f"answered_by 端点类型非法: {ft}->{tt}", target=str(frm), field="type", code=fc.REF_INTEGRITY)
    # candidates refs checked later but also basic integrity helpful
    for n in graph.get("nodes", []):
        if not isinstance(n, dict) or n.get("type") != "QUESTION":
            continue
        for cid in n.get("candidates", []) or []:
            if cid not in nodes:
                rep.fail("引用完整性", f"QUESTION {n.get('id')} candidates 引用不存在节点: {cid}", target=n.get("id"), field="candidates", code=fc.REF_INTEGRITY)
            elif nodes[cid].get("type") != "PASSAGE":
                rep.fail("引用完整性", f"QUESTION {n.get('id')} candidates 引用非 PASSAGE: {cid}", target=n.get("id"), field="candidates", code=fc.REF_INTEGRITY)
    if len([i for i in rep.items if i[0] == "FAIL"]) == before:
        rep.ok("引用完整性", "references valid")


def _contains_in_edges(inc, edges, passage_id):
    # incoming edges to passage that are contains
    return [e for e in inc.get(passage_id, []) if e.get("type") == "contains"]


def check_kg0(graph: dict, rep: Report) -> None:
    nodes, edges, _out, inc = _index(graph)
    before = len([i for i in rep.items if i[0] == "FAIL"])
    # DOC sha256
    for n in graph.get("nodes", []):
        if not isinstance(n, dict) or n.get("type") != "DOC":
            continue
        text = n.get("text")
        sha = n.get("sha256")
        if isinstance(text, str) and isinstance(sha, str):
            expected = _sha256_text(text)
            if sha != expected:
                rep.fail("KG0 摄取保真", f"DOC {n.get('id')} sha256 与 text 不一致", target=n.get("id"), field="sha256", code=fc.KG0_INGEST)
    # PASSAGE checks
    for n in graph.get("nodes", []):
        if not isinstance(n, dict) or n.get("type") != "PASSAGE":
            continue
        pid = n.get("id")
        cedges = _contains_in_edges(inc, edges, pid)
        if len(cedges) != 1:
            code = fc.KG0_INGEST_AMBIGUOUS if len(cedges) > 1 else fc.KG0_INGEST
            rep.fail("KG0 摄取保真", f"PASSAGE {pid} contains 入边数量非法: {len(cedges)}", target=pid, field="contains", code=code)
            continue
        doc_id = cedges[0].get("from")
        doc = nodes.get(doc_id)
        if not isinstance(doc, dict) or doc.get("type") != "DOC":
            rep.fail("KG0 摄取保真", f"PASSAGE {pid} 的 contains 来源不是 DOC: {doc_id}", target=pid, field="contains", code=fc.KG0_INGEST)
            continue
        doc_text = doc.get("text")
        start = n.get("start")
        end = n.get("end")
        ptext = n.get("text")
        if not isinstance(start, int) or not isinstance(end, int) or not isinstance(doc_text, str) or not isinstance(ptext, str):
            rep.fail("KG0 摄取保真", f"PASSAGE {pid} 字段类型非法", target=pid, field="start/end/text", code=fc.KG0_INGEST)
            continue
        if not (0 <= start < end <= len(doc_text)):
            rep.fail("KG0 摄取保真", f"PASSAGE {pid} 区间越界: [{start},{end}) len={len(doc_text)}", target=pid, field="start/end", code=fc.KG0_INGEST)
            continue
        if doc_text[start:end] != ptext:
            rep.fail("KG0 摄取保真", f"PASSAGE {pid} 文本与 DOC 切片不一致", target=pid, field="text", code=fc.KG0_INGEST)
    if len([i for i in rep.items if i[0] == "FAIL"]) == before:
        rep.ok("KG0 摄取保真", "ingest fidelity ok")


def _answers_for_question(graph: dict, qid: str, nodes, inc):
    # answers linked by answered_by edge from qid
    out = []
    for e in graph.get("edges", []):
        if not isinstance(e, dict):
            continue
        if e.get("type") == "answered_by" and e.get("from") == qid:
            aid = e.get("to")
            n = nodes.get(aid)
            if isinstance(n, dict) and n.get("type") == "ANSWER":
                out.append(n)
    return out


def _question_for_answer(graph: dict, aid: str):
    srcs = []
    for e in graph.get("edges", []):
        if not isinstance(e, dict):
            continue
        if e.get("type") == "answered_by" and e.get("to") == aid:
            srcs.append(e.get("from"))
    return srcs


def check_kg1(graph: dict, rep: Report) -> None:
    nodes, _edges, _out, _inc = _index(graph)
    before = len([i for i in rep.items if i[0] == "FAIL"])
    for n in graph.get("nodes", []):
        if not isinstance(n, dict) or n.get("type") != "ANSWER":
            continue
        aid = n.get("id")
        status = n.get("status")
        text = n.get("text")
        refusal = n.get("refusal_reason")
        citations = n.get("citations")
        if status not in ("answered", "unanswerable"):
            rep.fail("KG1 答案形态闭包", f"ANSWER {aid} status 非法: {status!r}", target=aid, field="status", code=fc.KG1_CLOSURE)
            continue
        if not isinstance(text, str) or not isinstance(refusal, str) or not isinstance(citations, list):
            rep.fail("KG1 答案形态闭包", f"ANSWER {aid} 字段类型非法", target=aid, field="text/refusal_reason/citations", code=fc.KG1_CLOSURE)
            continue
        if status == "answered":
            if len(citations) < 1 or text.strip() == "" or refusal != "":
                rep.fail("KG1 答案形态闭包", f"ANSWER {aid} answered 形态非法", target=aid, field="citations/text/refusal_reason", code=fc.KG1_CLOSURE)
        else:
            if len(citations) != 0 or refusal.strip() == "" or text.strip() == "":
                rep.fail("KG1 答案形态闭包", f"ANSWER {aid} unanswerable 形态非法", target=aid, field="citations/text/refusal_reason", code=fc.KG1_CLOSURE)
    if len([i for i in rep.items if i[0] == "FAIL"]) == before:
        rep.ok("KG1 答案形态闭包", "answer closure ok")


def _passage_doc(nodes, inc, passage_id):
    p = nodes.get(passage_id)
    if not isinstance(p, dict) or p.get("type") != "PASSAGE":
        return None, None, "missing"
    cedges = [e for e in inc.get(passage_id, []) if e.get("type") == "contains"]
    if len(cedges) != 1:
        return p, None, "ambiguous"
    doc = nodes.get(cedges[0].get("from"))
    if not isinstance(doc, dict) or doc.get("type") != "DOC":
        return p, None, "missing_doc"
    return p, doc, "ok"


def check_kg2_kg3_kg4(graph: dict, rep: Report, *, question_scope: str | None = None) -> None:
    nodes, _edges, _out, inc = _index(graph)
    before = len([i for i in rep.items if i[0] == "FAIL"])
    # build answer->question map
    answer_to_q: dict[str, str] = {}
    for e in graph.get("edges", []):
        if isinstance(e, dict) and e.get("type") == "answered_by":
            # only record when from is QUESTION
            if _node_type(nodes, e.get("from")) == "QUESTION" and _node_type(nodes, e.get("to")) == "ANSWER":
                answer_to_q.setdefault(e.get("to"), e.get("from"))
    for n in graph.get("nodes", []):
        if not isinstance(n, dict) or n.get("type") != "ANSWER":
            continue
        aid = n.get("id")
        qid = answer_to_q.get(aid)
        if question_scope is not None and qid != question_scope:
            continue
        citations = n.get("citations")
        if not isinstance(citations, list):
            continue
        q = nodes.get(qid) if qid else None
        cand = set(q.get("candidates") or []) if isinstance(q, dict) else set()
        for idx, c in enumerate(citations):
            if not isinstance(c, dict):
                rep.fail("Schema", f"ANSWER {aid} citations[{idx}] 非对象", target=aid, field=f"citations[{idx}]", code=fc.SCHEMA)
                continue
            pid = c.get("passage_id")
            quote = c.get("quote")
            if not isinstance(pid, str) or not isinstance(quote, str):
                rep.fail("Schema", f"ANSWER {aid} citations[{idx}] 字段类型非法", target=aid, field=f"citations[{idx}]", code=fc.SCHEMA)
                continue
            p, _doc, status = _passage_doc(nodes, inc, pid)
            if status != "ok":
                # KG2 unresolved / ambiguous ownership
                rep.fail("KG2 引用可达", f"ANSWER {aid} citation[{idx}] passage 不可达: {pid} ({status})", target=aid, field=f"citations[{idx}].passage_id", code=fc.KG_CITATION_UNRESOLVED)
                # cannot do KG3/KG4 reliably when unresolved; skip to avoid wrong code
                continue
            # KG3
            ptext = p.get("text") if isinstance(p, dict) else None
            if not isinstance(ptext, str) or quote.strip() == "" or quote not in ptext:
                rep.fail("KG3 引用逐字保真", f"ANSWER {aid} citation[{idx}] quote 非逐字子串", target=aid, field=f"citations[{idx}].quote", code=fc.KG_CITATION_NOT_VERBATIM)
            # KG4
            if qid is None:
                # no owning question; KG5 will catch, but KG4 cannot assert membership
                rep.fail("KG5 题答一一对应", f"ANSWER {aid} 缺少 answered_by 来源问题", target=aid, field="answered_by", code=fc.KG5_BIJECTION)
            elif pid not in cand:
                rep.fail("KG4 候选集闭包", f"ANSWER {aid} citation[{idx}] passage 不在候选集: {pid}", target=aid, field=f"citations[{idx}].passage_id", code=fc.KG_CITATION_OUT_OF_SCOPE)
    if len([i for i in rep.items if i[0] == "FAIL"]) == before:
        rep.ok("KG2 引用可达", "citation resolvable ok")
        rep.ok("KG3 引用逐字保真", "citation verbatim ok")
        rep.ok("KG4 候选集闭包", "candidate closure ok")


def check_kg5(graph: dict, rep: Report, *, scope: str = "whole", question_id: str | None = None) -> None:
    nodes, _edges, _out, inc = _index(graph)
    before = len([i for i in rep.items if i[0] == "FAIL"])
    # map question -> answers via answered_by edges from existing QUESTION to existing ANSWER
    q_to_answers: dict[str, list[str]] = {}
    a_to_qs: dict[str, list[str]] = {}
    for e in graph.get("edges", []):
        if not isinstance(e, dict) or e.get("type") != "answered_by":
            continue
        frm, to = e.get("from"), e.get("to")
        if _node_type(nodes, frm) == "QUESTION" and _node_type(nodes, to) == "ANSWER":
            q_to_answers.setdefault(frm, []).append(to)
            a_to_qs.setdefault(to, []).append(frm)
    questions = [n["id"] for n in graph.get("nodes", []) if isinstance(n, dict) and n.get("type") == "QUESTION"]
    answers = [n["id"] for n in graph.get("nodes", []) if isinstance(n, dict) and n.get("type") == "ANSWER"]
    if scope == "single":
        if question_id is None:
            rep.fail("KG5 题答一一对应", "single scope 缺少 question_id", target=None, field="question_id", code=fc.KG5_BIJECTION)
        else:
            outs = q_to_answers.get(question_id, [])
            if len(outs) != 1:
                rep.fail("KG5 题答一一对应", f"QUESTION {question_id} answered_by 出边数量非法: {len(outs)}", target=question_id, field="answered_by", code=fc.KG5_BIJECTION)
    elif scope == "whole":
        for qid in questions:
            outs = q_to_answers.get(qid, [])
            if len(outs) != 1:
                rep.fail("KG5 题答一一对应", f"QUESTION {qid} answered_by 出边数量非法: {len(outs)}", target=qid, field="answered_by", code=fc.KG5_BIJECTION)
        for aid in answers:
            ins = a_to_qs.get(aid, [])
            if len(ins) != 1:
                rep.fail("KG5 题答一一对应", f"ANSWER {aid} answered_by 入边数量非法: {len(ins)}", target=aid, field="answered_by", code=fc.KG5_BIJECTION)
            else:
                qid = ins[0]
                if qid not in nodes or nodes[qid].get("type") != "QUESTION":
                    rep.fail("KG5 题答一一对应", f"ANSWER {aid} 来源问题不存在: {qid}", target=aid, field="answered_by", code=fc.KG5_BIJECTION)
    else:
        rep.fail("KG5 题答一一对应", f"未知 scope: {scope}", target=None, field="scope", code=fc.KG5_BIJECTION)
    if len([i for i in rep.items if i[0] == "FAIL"]) == before:
        rep.ok("KG5 题答一一对应", f"qa bijection ok ({scope})")


def check_candidates_exist(graph: dict, rep: Report) -> None:
    nodes, _edges, _out, _inc = _index(graph)
    before = len([i for i in rep.items if i[0] == "FAIL"])
    for n in graph.get("nodes", []):
        if not isinstance(n, dict) or n.get("type") != "QUESTION":
            continue
        for cid in n.get("candidates", []) or []:
            p = nodes.get(cid)
            if not isinstance(p, dict) or p.get("type") != "PASSAGE":
                rep.fail("引用完整性", f"QUESTION {n.get('id')} candidate 不存在或非 PASSAGE: {cid}", target=n.get("id"), field="candidates", code=fc.REF_INTEGRITY)
    if len([i for i in rep.items if i[0] == "FAIL"]) == before:
        rep.ok("引用完整性", "candidates exist")


def validate_stage(graph: dict, stage: str, *, question_id: str | None = None) -> Report:
    rep = Report()
    validate_schema(graph, rep)
    if any(level == "FAIL" and section == "Schema" for level, section, _ in rep.items):
        # schema failures are terminal for semantic checks
        return rep
    validate_ref_integrity(graph, rep)
    if stage == "S0_INTAKE":
        check_kg0(graph, rep)
        return rep
    if stage == "S1_RETRIEVE":
        check_kg0(graph, rep)
        check_candidates_exist(graph, rep)
        return rep
    if stage == "S2_ANSWER":
        # stage contract checked by orchestrator; KG subset only
        check_kg1(graph, rep)
        check_kg2_kg3_kg4(graph, rep, question_scope=question_id)
        check_kg5(graph, rep, scope="single", question_id=question_id)
        return rep
    if stage == "S3_GROUND":
        check_kg0(graph, rep)
        check_kg1(graph, rep)
        check_kg2_kg3_kg4(graph, rep)
        check_kg5(graph, rep, scope="whole")
        return rep
    rep.fail("Schema", f"未知 stage: {stage}", target="stage", field="stage", code=fc.SCHEMA)
    return rep


def validate_graph(graph: dict) -> Report:
    return validate_stage(graph, "S3_GROUND")
