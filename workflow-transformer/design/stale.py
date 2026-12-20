#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""设计域 · P6 stale 生命周期（edge_direction 单值表读 gate_config.json）。"""
from __future__ import annotations

import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CONFIG_PATH = ROOT / "compiler" / "domains" / "design" / "gate_config.json"


def _config() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def upstream1(graph: dict) -> dict:
    """P6 `upstream1(n)`：仅单向依赖边（单值表见 gate_config.json）。"""
    types = set(_config().get("upstream1_edges") or [])
    up: dict = {}
    for e in graph.get("edges", []):
        if e.get("type") in types:
            up.setdefault(e.get("to"), set()).add(e.get("from"))
    return up


def last_write(events: list) -> dict:
    """P6 `last_write(n)`：台账行序 `seq`（无 seq 字段 ⇒ 行序）。"""
    lw: dict = {}
    for seq, row in enumerate(events or [], 1):
        body = row.get("payload") if isinstance(row.get("payload"), dict) else row
        # patch_applied ops
        for op in body.get("ops") or []:
            kind = op.get("op")
            if kind in ("add_node", "set_field") or ("field" in op and "node" in op):
                nid = (op.get("node") or {}).get("id") if kind == "add_node" else op.get("node")
                if nid:
                    lw[nid] = seq
            elif kind == "add_edge":
                for end in (op.get("from"), op.get("to")):
                    if end:
                        lw[end] = seq
            elif kind == "remove_edge":
                for end in (op.get("from"), op.get("to")):
                    if end:
                        lw[end] = seq
        # kernel_writes / status_set
        for w in body.get("kernel_writes") or []:
            nid = w.get("node")
            if nid:
                lw[nid] = seq
        if body.get("event") == "status_set" and body.get("node"):
            lw[body["node"]] = seq
        if body.get("event") == "stale_cleared" and body.get("node"):
            lw[body["node"]] = seq
    return lw


def stale_nodes(graph: dict, events: list) -> set:
    """P6: n 为 stale ⇔ ∃ m ∈ upstream1(n): last_write(m) > last_write(n)。

    CHOICE 不参与 stale（图内无入边指向 CHOICE ⇒ upstream1=∅）。
    """
    up = upstream1(graph)
    lw = last_write(events)
    stale = set()
    for n in graph.get("nodes", []):
        if n.get("type") == "CHOICE":
            continue
        nid = n.get("id")
        if any(lw.get(m, 0) > lw.get(nid, 0) for m in up.get(nid, set())):
            stale.add(nid)
    return stale


def recompute_events(graph: dict, events: list, writes: list | None = None) -> list:
    """stale 重算：有写 op 则产出 patch（由写者合并）；no-op ⇒ 逐节点写 `stale_cleared`。

    返回本函数新增的事件（list of dict）。
    """
    writes = writes or []
    touched = set()
    for w in writes:
        if w.get("op") == "add_node":
            touched.add((w.get("node") or {}).get("id"))
        elif w.get("node"):
            touched.add(w.get("node"))
    emitted = []
    for nid in sorted(stale_nodes(graph, events)):
        if nid in touched:
            continue
        emitted.append({"event": "stale_cleared", "node": nid})
    return emitted
