#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""设计域 · 历史快照图重建（仅凭 `events.jsonl` + `raw/`）。

按台账 `seq`（行序）重放**完整图**：节点 + `add_edge` / `remove_edge` /
`set_field` / `kernel_writes` / `raw_ref` 兜底。`snapshot_hash` 唯一绑定
（ADR-001 D30 / predicates P10）；失败一律抛 `SnapshotError`（带 code），
不得静默 skipped。
"""
from __future__ import annotations

import copy
import hashlib
import json
import pathlib

from reconstruct import ReconstructionError, _read_raw, _row_body, _set_path, _OPTION_FIELD


class SnapshotError(ValueError):
    def __init__(self, code: str, message: str, **detail):
        super().__init__(message)
        self.code = code
        self.detail = detail


def _canon(o) -> str:
    return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def graph_hash(g: dict) -> str:
    return "sha256:" + hashlib.sha256(_canon(g).encode()).hexdigest()[:16]


def parse_events_truncated(path) -> tuple[list, list]:
    """读台账：忽略空行；末行半截（JSON 解析失败）⇒ 截断到最后一个完整行 + 告警（A15）。"""
    warnings = []
    rows = []
    lines = pathlib.Path(path).read_text(encoding="utf-8").splitlines()
    nonempty = [(i, l) for i, l in enumerate(lines, 1) if l.strip()]
    for pos, (lineno, line) in enumerate(nonempty):
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            if pos == len(nonempty) - 1:
                warnings.append(f"events 末行半截（第 {lineno} 行）：{exc.msg} ⇒ 已截断")
                break
            raise SnapshotError("EVENTS_CORRUPT", f"events 第 {lineno} 行不是合法 JSON") from exc
    return rows, warnings


def _apply_op(state: dict, op: dict) -> None:
    nodes = state["nodes"]
    kind = op.get("op")
    if kind == "add_node":
        node = copy.deepcopy(op.get("node") or {})
        nid = node.get("id")
        if not nid:
            raise SnapshotError("SNAPSHOT_BAD_OP", "add_node 缺 node.id")
        existing = nodes.get(nid)
        if existing is not None and existing != node:
            raise SnapshotError("SNAPSHOT_DUPLICATE_NODE", f"节点被两次 add_node 且内容不同：{nid}")
        nodes[nid] = node
        return
    if kind == "add_edge":
        edge = {k: copy.deepcopy(v) for k, v in op.items() if k != "op"}
        state["edges"].append(edge)
        return
    if kind == "remove_edge":
        state["edges"] = [e for e in state["edges"] if not (
            e.get("from") == op.get("from") and e.get("to") == op.get("to")
            and e.get("type") == op.get("type"))]
        return
    if kind == "set_field" or ("field" in op and "node" in op):
        nid = op.get("node")
        node = nodes.get(nid)
        if node is None:
            raise SnapshotError("SNAPSHOT_BAD_OP", f"写入目标节点不存在：{nid}")
        field = op.get("field", "")
        m = _OPTION_FIELD.match(field)
        if m:
            oid, rest = m.groups()
            row = next((r for r in node.get("options", []) if r.get("option_id") == oid), None)
            if row is None:
                raise SnapshotError("SNAPSHOT_BAD_OP", f"options 寻址失败：{oid}")
            _set_path(row, rest, op.get("value"))
        else:
            _set_path(node, field, op.get("value"))
        return
    raise SnapshotError("SNAPSHOT_BAD_OP", f"未知 op：{kind!r}")


def reconstruct_at(events, seq: int | None = None, raw_dir=None) -> dict:
    """按行序重放到 `seq`（1-based 含端点；None = 全部）→ `{"nodes": {id: node}, "edges": [...]}`。"""
    rows = events
    if isinstance(events, (str, pathlib.Path)):
        rows, _ = parse_events_truncated(events)
    state = {"nodes": {}, "edges": []}
    limit = len(rows) if seq is None else min(seq, len(rows))
    for row in rows[:limit]:
        body = _row_body(row)
        if body.get("event") == "patch_applied" or "ops" in body:
            ops = body.get("ops")
            if ops is None and body.get("raw_ref"):
                try:
                    ops = _read_raw(raw_dir, body["raw_ref"])["ops"]
                except ReconstructionError as exc:
                    raise SnapshotError("SNAPSHOT_RAW_MISSING", str(exc)) from exc
            if ops is not None:
                for op in ops:
                    _apply_op(state, op)
        for entry in body.get("kernel_writes") or []:
            _apply_op(state, entry)
    return state


def _find_snapshot_event(rows: list, snapshot_hash: str):
    hits = []
    for idx, row in enumerate(rows, 1):
        body = _row_body(row)
        if body.get("event") == "gate_decision" and body.get("snapshot_hash") == snapshot_hash:
            hits.append((idx, body))
    if not hits:
        raise SnapshotError("SNAPSHOT_NOT_FOUND", f"台账里没有 snapshot_hash={snapshot_hash} 的事件")
    if len(hits) > 1:
        raise SnapshotError("SNAPSHOT_AMBIGUOUS", f"snapshot_hash={snapshot_hash} 命中多条事件")
    return hits[0]


def graph_for_snapshot(events, snapshot_hash: str, raw_dir=None) -> dict:
    """事件绑定的历史快照图（含节点 + 边）；校验 `graph_hash` 等式。"""
    rows = events
    if isinstance(events, (str, pathlib.Path)):
        rows, _ = parse_events_truncated(events)
    seq, body = _find_snapshot_event(rows, snapshot_hash)
    state = reconstruct_at(rows, seq=seq, raw_dir=raw_dir)
    g = {"nodes": list(state["nodes"].values()), "edges": state["edges"]}
    expected = body.get("graph_hash") or body.get("graph_hash_after")
    if expected and expected != graph_hash(g):
        raise SnapshotError("GRAPH_HASH_MISMATCH",
                            f"重建图哈希 {graph_hash(g)} != 事件记录的 {expected}")
    return g
