"""确定性检索/切片（零第三方依赖）。

- 切片：固定规则（按段落/换行分块，空白折叠仅用于边界判定不改原文；坐标基于原 DOC.text）。
- 排序：稳定，显式 tie-break（doc_id, start, end, passage_id）。
- 无分数语义。
"""
from __future__ import annotations

import hashlib
import re
from typing import Any


def sha256_text(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def make_doc(doc_id: str, title: str, text: str) -> dict:
    return {"id": doc_id, "type": "DOC", "title": title, "text": text, "sha256": sha256_text(text)}


def slice_doc(doc: dict, *, max_chars: int = 400) -> list[dict]:
    """Deterministic fixed chunking over DOC.text.

    Strategy: split by non-empty line blocks; if a block is longer than max_chars,
    split by fixed windows on codepoint indices. Coordinates are [start,end) on DOC.text.
    """
    text = doc["text"]
    if not isinstance(text, str) or text == "":
        return []
    passages: list[dict] = []
    # find paragraph-like spans (non-whitespace sequences separated by blank lines/newlines)
    # we keep original coordinates; split on double-newline or single newline boundaries deterministically.
    parts: list[tuple[int, int]] = []
    # Split into lines but preserve indices
    i = 0
    n = len(text)
    while i < n:
        # skip leading newlines
        while i < n and text[i] == "\n":
            i += 1
        if i >= n:
            break
        j = i
        while j < n and text[j] != "\n":
            j += 1
        # include contiguous non-empty lines as one block until blank line
        start = i
        end = j
        k = j
        while k < n:
            # consume newline
            if k < n and text[k] == "\n":
                k2 = k + 1
                # blank line ends block
                if k2 < n and text[k2] == "\n":
                    end = k  # end before blank line
                    k = k2
                    break
                # single newline: include next line into same block if not empty
                if k2 < n and text[k2] != "\n":
                    # extend to end of next line
                    k3 = k2
                    while k3 < n and text[k3] != "\n":
                        k3 += 1
                    end = k3
                    k = k3
                    continue
                else:
                    end = k
                    k = k2
                    break
            else:
                break
        # trim trailing spaces/tabs inside slice? no normalization; but avoid empty/whitespace-only
        span_text = text[start:end]
        if span_text.strip() != "":
            parts.append((start, end))
        i = k if k > j else j + 1
    if not parts:
        # fallback: whole text if non-whitespace
        if text.strip() != "":
            parts = [(0, len(text))]
    for (s, e) in parts:
        span_text = text[s:e]
        if len(span_text) <= max_chars:
            passages.append({"start": s, "end": e, "text": span_text})
        else:
            # fixed windows
            off = s
            while off < e:
                end2 = min(off + max_chars, e)
                # prefer break at whitespace boundary if within window (deterministic)
                if end2 < e:
                    window = text[off:end2]
                    # find last space
                    sp = window.rfind(" ")
                    if sp >= max(1, max_chars // 2):
                        end2 = off + sp + 1
                chunk = text[off:end2]
                if chunk.strip() != "":
                    passages.append({"start": off, "end": end2, "text": chunk})
                off = end2
    # assign stable ids
    out = []
    for idx, p in enumerate(passages):
        pid = f"{doc['id']}::p{idx+1}"
        out.append({"id": pid, "type": "PASSAGE", "start": p["start"], "end": p["end"], "text": p["text"]})
    return out


def build_contains_edges(doc_id: str, passages: list[dict]) -> list[dict]:
    return [{"from": doc_id, "to": p["id"], "type": "contains"} for p in passages]


def deterministic_candidates(question_text: str, passages: list[dict], *, limit: int = 5) -> list[str]:
    """Deterministic candidate selection (no scores).

    Rule: prefer passages sharing at least one significant token (lowercased, len>=2)
    with question; tie-break by (doc_id inferred from passage id prefix, start, end, passage_id).
    If none match, return first N passages by same tie-break.
    """
    q_tokens = {t.lower() for t in re.findall(r"[\w\u4e00-\u9fff]+", question_text) if len(t) >= 2}

    def key(p):
        pid = p["id"]
        doc_id = pid.split("::", 1)[0] if "::" in pid else pid
        return (doc_id, int(p["start"]), int(p["end"]), pid)

    ordered = sorted(passages, key=key)
    matched = []
    for p in ordered:
        p_tokens = {t.lower() for t in re.findall(r"[\w\u4e00-\u9fff]+", p.get("text", "")) if len(t) >= 2}
        if q_tokens and (q_tokens & p_tokens):
            matched.append(p)
    chosen = matched if matched else ordered
    return [p["id"] for p in chosen[:limit]]


def make_question(qid: str, text: str, candidates: list[str]) -> dict:
    return {"id": qid, "type": "QUESTION", "text": text, "candidates": list(candidates)}
