"""Dimension-agnostic JSON -> Markdown renderer + render cache (ADR-design-008 §8).

Vocabulary-neutral: the renderer reads key order plus a layout mapping only and
does not interpret what the payload means. Layout data lives in the domain
package as plain JSON (`compiler/domains/<domain>/`). Cache entries live under
`<run_dir>/diagnostics/renders/`; a missing or hand-edited cache file only
invalidates the cache, never a verdict.
"""
from __future__ import annotations

import hashlib
import json
import pathlib

RENDER_DIR = ("diagnostics", "renders")


def content_hash(text: str) -> str:
    """Content anchor for a rendered document (`sha256:` + 16 hex chars)."""
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _scalar(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float)):
        return str(value)
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _cell(value) -> str:
    return _scalar(value).replace("|", "\\|").replace("\n", " ")


def _ordered_keys(data: dict, order) -> list:
    ordered = [k for k in (order or []) if k in data]
    ordered += [k for k in data if k not in ordered]
    return ordered


def _label(layout: dict, key: str) -> str:
    return (layout.get("labels") or {}).get(key, key)


def _table_columns(rows: list, columns) -> list:
    if columns:
        return list(columns)
    seen = []
    for row in rows:
        for key in row:
            if key not in seen:
                seen.append(key)
    return seen


def render_markdown(data: dict, layout: dict) -> str:
    """Render a JSON object to Markdown using a layout mapping (key order + labels)."""
    lines = [f"# {layout.get('title') or 'record'}", ""]
    skip = set(layout.get("skip_fields") or [])
    tables = layout.get("table_fields") or {}
    for key in _ordered_keys(data, layout.get("order")):
        if key in skip:
            continue
        value = data.get(key)
        label = _label(layout, key)
        if isinstance(value, list) and value and all(isinstance(row, dict) for row in value):
            columns = _table_columns(value, tables.get(key))
            lines.append(f"## {label}")
            lines.append("")
            lines.append("| " + " | ".join(_label(layout, c) for c in columns) + " |")
            lines.append("| " + " | ".join("---" for _ in columns) + " |")
            for row in value:
                lines.append("| " + " | ".join(_cell(row.get(c)) for c in columns) + " |")
            lines.append("")
        elif isinstance(value, list):
            lines.append(f"## {label}")
            lines.append("")
            if not value:
                lines.append("（无）")
            for item in value:
                lines.append(f"- {_cell(item)}")
            lines.append("")
        elif isinstance(value, dict):
            lines.append(f"## {label}")
            lines.append("")
            for sub in _ordered_keys(value, layout.get("sub_order")):
                lines.append(f"- **{_label(layout, sub)}**: {_cell(value.get(sub))}")
            lines.append("")
        else:
            lines.append(f"- **{label}**: {_cell(value)}")
    return "\n".join(lines).rstrip() + "\n"


def render_ref_for(gate: str, rev: int) -> str:
    return "/".join(RENDER_DIR) + f"/{gate}.rev{rev}.md"


def render_event(event: dict, layout: dict, gate: str, rev: int) -> tuple:
    """Render an event body; returns `(markdown, render_ref, render_hash)`."""
    text = render_markdown(event, layout)
    return text, render_ref_for(gate, rev), content_hash(text)


def write_cache(run_dir, rel_ref: str, markdown: str) -> dict:
    """Write a rendered document under `<run_dir>/diagnostics/renders/`.

    Returns `{"render_ref": rel_ref, "render_hash": <content hash>}`.
    """
    root = pathlib.Path(run_dir).resolve()
    target = (root / rel_ref).resolve()
    if root not in target.parents:
        raise ValueError(f"render_ref escapes run_dir: {rel_ref!r}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(markdown, encoding="utf-8")
    return {"render_ref": rel_ref, "render_hash": content_hash(markdown)}


def cache_valid(run_dir, event: dict) -> bool:
    """True iff the cached document matches the event's `render_hash`.

    A missing file or a hand-edited document only invalidates the cache.
    """
    ref = event.get("render_ref")
    expected = event.get("render_hash")
    if not ref or not expected:
        return False
    root = pathlib.Path(run_dir).resolve()
    target = (root / ref).resolve()
    if root not in target.parents or not target.is_file():
        return False
    try:
        text = target.read_text(encoding="utf-8")
    except OSError:
        return False
    return content_hash(text) == expected
