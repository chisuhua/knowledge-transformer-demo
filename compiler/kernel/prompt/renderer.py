"""Prompt 确定性渲染器：模板语法、五层组装、K2 定界、K3 构造与哈希。

字节级口径以 ``openspec/changes/compiler-prompt-layer/design.md`` §3 为准。
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from kernel.prompt.canonical import canonical_json_bytes, sha256_bytes, sha256_text
from kernel.prompt.errors import PromptError

SEPARATOR = "\n\n"
K2_OPEN = "<<<CONTEXT_DATA>>>"
K2_CLOSE = "<<<END_CONTEXT_DATA>>>"
K3_OPEN = "<<<RETRY_FEEDBACK>>>"
K3_CLOSE = "<<<END_RETRY_FEEDBACK>>>"
K3_SORT_KEY = ("code", "target", "field", "reason")
K3_LIMIT = 8
CALL_META_FIELDS = ("stage", "role", "instance", "variant", "run_id", "attempt")
_NAMED_VAR = re.compile(r"^[a-z][a-z0-9_]*$")


def _fail(detail: str):
    raise PromptError(detail, code="PROMPT_RENDER")


@dataclass(frozen=True)
class RenderResult:
    prompt: str
    prompt_hash: str
    context_hash: str
    prompt_ref: dict


def _validate_call_meta(call_meta) -> None:
    if not isinstance(call_meta, dict) or set(call_meta) != set(CALL_META_FIELDS):
        _fail("call_meta keys must be the closed set")
    for key in ("stage", "role", "instance", "variant", "run_id"):
        if not isinstance(call_meta[key], str) or not call_meta[key]:
            _fail("call_meta string field invalid: " + key)
    attempt = call_meta["attempt"]
    if not isinstance(attempt, int) or isinstance(attempt, bool) or attempt < 1:
        _fail("call_meta attempt invalid")


def _substitute(text: str, meta_vars, call_meta: dict) -> str:
    allowed = set(meta_vars)
    out = []
    i = 0
    n = len(text)
    while i < n:
        if text.startswith("{{{{", i):
            out.append("{{")
            i += 4
            continue
        if text.startswith("{{", i):
            end = text.find("}}", i + 2)
            if end < 0:
                _fail("unclosed placeholder")
            name = text[i + 2:end]
            if not _NAMED_VAR.match(name):
                _fail("bad placeholder name")
            if name not in allowed:
                _fail("undeclared placeholder: " + name)
            if name not in call_meta:
                _fail("missing call_meta: " + name)
            out.append(str(call_meta[name]))
            i = end + 2
            continue
        if (text.startswith("{%", i) or text.startswith("{#", i)
                or text.startswith("${", i)):
            _fail("unsupported template syntax")
        out.append(text[i])
        i += 1
    return "".join(out)


def filter_structured_failures(items, *, visible_targets=(), written_targets=()) -> list:
    """保留 target 落于 ``visible_targets ∪ written_targets`` 的结构化失败项。"""
    allowed = set(visible_targets) | set(written_targets)
    return [item for item in items
            if isinstance(item, dict) and item.get("target") in allowed]


def _k3_block(items) -> str:
    normalized = []
    for item in items:
        if not isinstance(item, dict) or set(item) != set(K3_SORT_KEY):
            _fail("structured item keys invalid")
        for key in K3_SORT_KEY:
            if not isinstance(item[key], str):
                _fail("structured item value invalid")
        normalized.append({k: item[k] for k in K3_SORT_KEY})
    if not normalized:
        return ""
    normalized.sort(key=lambda it: tuple(it[k] for k in K3_SORT_KEY))
    normalized = normalized[:K3_LIMIT]
    body = canonical_json_bytes(normalized).decode("utf-8")
    return K3_OPEN + "\n" + body + "\n" + K3_CLOSE


def render_prompt(*, entry, call_meta, k2, k3, kernel, block_texts) -> RenderResult:
    """五层固定组装（K1→D1→D2→K2→K3）并返回哈希结果（纯函数）。"""
    _validate_call_meta(call_meta)
    if not isinstance(k2, str):
        _fail("k2 must be str")
    if K2_OPEN in k2 or K2_CLOSE in k2:
        _fail("k2 delimiter collision")

    k1 = str(block_texts["k1"]).rstrip("\n")
    d1 = _substitute(str(block_texts["role"]).rstrip("\n"), entry["meta_vars"], call_meta)
    d2 = _substitute(str(block_texts["task"]).rstrip("\n"), entry["meta_vars"], call_meta)
    k2_block = K2_OPEN + "\n" + k2 + "\n" + K2_CLOSE
    k3_block = _k3_block(k3 or ())
    blocks = [k1, d1, d2, k2_block] + ([k3_block] if k3_block else [])
    prompt = SEPARATOR.join(blocks)

    ref = {
        "scenario_id": entry["scenario_id"],
        "version": entry["version"],
        "content_hash": entry["content_hash"],
        "protocol_version": kernel["protocol_version"],
        "protocol_hash": kernel["protocol_hash"],
        "renderer_version": kernel["renderer_version"],
        "renderer_hash": kernel["renderer_hash"],
    }
    return RenderResult(prompt=prompt, prompt_hash=sha256_text(prompt),
                        context_hash=sha256_text(k2), prompt_ref=ref)


def compute_renderer_hash(*, source_bytes: bytes, canonical_bytes: bytes,
                          protocol_version: int, protocol_hash: str,
                          renderer_version: int) -> str:
    """渲染规则材料 + 渲染器/规范序列化源码字节的哈希。"""
    material = {
        "renderer_version": renderer_version,
        "separator": SEPARATOR,
        "k2_open": K2_OPEN,
        "k2_close": K2_CLOSE,
        "k3_open": K3_OPEN,
        "k3_close": K3_CLOSE,
        "k3_sort_key": list(K3_SORT_KEY),
        "k3_limit": K3_LIMIT,
        "protocol_version": protocol_version,
        "protocol_hash": protocol_hash,
        "renderer_source_sha256": sha256_bytes(source_bytes),
        "canonical_source_sha256": sha256_bytes(canonical_bytes),
    }
    return sha256_text(canonical_json_bytes(material).decode("utf-8"))
