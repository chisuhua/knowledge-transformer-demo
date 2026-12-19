"""knowledge 域 prompt 投影（K2/K3）。

- K2: 只投影问题文本 + C_q 对应 PASSAGE（候选集收窄）。
- K3: 失败项四键；可见性过滤镜像 design 两层语义（visible ∪ written + hidden guard）。
"""
from __future__ import annotations

import json

K3_KEYS = ("code", "target", "field", "reason")


class ProjectionError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _nodes(graph: dict) -> dict[str, dict]:
    return {n["id"]: n for n in graph.get("nodes", []) if isinstance(n, dict) and "id" in n}


def project_role_scope(graph: dict, question_id: str) -> dict:
    nodes = _nodes(graph)
    q = nodes.get(question_id)
    if not isinstance(q, dict) or q.get("type") != "QUESTION":
        raise ProjectionError("INVALID_QUESTION", f"question not found: {question_id}")
    candidates = []
    for pid in q.get("candidates", []) or []:
        p = nodes.get(pid)
        if not isinstance(p, dict) or p.get("type") != "PASSAGE":
            # candidate closure should be validated elsewhere; fail-closed in projection
            raise ProjectionError("CANDIDATE_NOT_RESOLVED", f"candidate missing: {pid}")
        candidates.append({
            "passage_id": p["id"],
            "start": p["start"],
            "end": p["end"],
            "text": p["text"],
        })
    return {
        "question": {"id": q["id"], "text": q.get("text", "")},
        "candidates": candidates,
    }


def normalize_failure_item(item: dict) -> dict:
    out = {}
    for k in K3_KEYS:
        v = item.get(k)
        if not isinstance(v, str) or v == "":
            raise ProjectionError("INVALID_FAILURE_ITEM", f"missing/empty {k}")
        out[k] = v
    return out


def filter_failure_items(items: list[dict], *, visible_targets: set[str] | None = None,
                         written_targets: set[str] | None = None) -> list[dict]:
    """Two-layer visibility filter.

    - visible_targets: targets the role can see in K2/context.
    - written_targets: targets the role wrote in this attempt.
    An item is allowed if target in (visible ∪ written). Hidden targets are rejected.
    """
    visible = set(visible_targets or set())
    written = set(written_targets or set())
    allowed = visible | written
    out = []
    for raw in items:
        item = normalize_failure_item(raw)
        target = item["target"]
        if allowed and target not in allowed:
            # hidden guard: do not leak
            continue
        out.append(item)
    # deterministic sort
    out.sort(key=lambda x: (x["code"], x["target"], x["field"], x["reason"]))
    return out


def build_retry_feedback(items: list[dict], *, attempt: int) -> dict:
    norm = [normalize_failure_item(it) for it in items]
    norm.sort(key=lambda x: (x["code"], x["target"], x["field"], x["reason"]))
    return {"attempt": attempt, "items": norm}


def render_prompt(graph: dict, question_id: str, *, attempt: int = 1,
                  failure_items: list[dict] | None = None,
                  visible_targets: set[str] | None = None,
                  written_targets: set[str] | None = None) -> str:
    """渲染发给模型的 prompt 文本（K2 候选取窄 + K3 重试反馈块）。

    - K2 只含题干与 `C_q` 内的 PASSAGE（不泄露候选集之外的节点/文本）。
    - K3 失败项经两层可见性过滤后，以 `code/target/field/reason` 四键结构出现。
    """
    scope = project_role_scope(graph, question_id)
    lines = [
        f"question_id: {scope['question']['id']}",
        f"question_text: {scope['question']['text']}",
        f"attempt: {attempt}",
    ]
    for c in scope["candidates"]:
        lines.append(f"passage_id: {c['passage_id']}")
        lines.append(f"passage_range: {c['start']}:{c['end']}")
        lines.append(f"passage_text: {c['text']}")
    if failure_items:
        filtered = filter_failure_items(
            list(failure_items),
            visible_targets=visible_targets,
            written_targets=written_targets,
        )
        feedback = build_retry_feedback(filtered, attempt=attempt)
        lines.append("failure_feedback: " + json.dumps(feedback, ensure_ascii=False, sort_keys=True))
    return "\n".join(lines) + "\n"
