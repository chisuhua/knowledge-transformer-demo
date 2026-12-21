#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S7 发布链接线：graph + events → S7 发布门 → 退出码 0/1/2。

用法:
    python3 check_e2e.py <graph.json> [--events <path>]

退出码: 0 可发布 / 1 发布门阻断 / 2 输入或台账损坏（文件不存在、坏 JSON、
EVENTS_CORRUPT、SNAPSHOT_* 等）。
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import snapshot as snapshot_mod  # noqa: E402
import validate  # noqa: E402

USAGE = "usage: check_e2e.py <graph.json> [--events <path>]"


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    graph = None
    events = None
    it = iter(argv)
    try:
        for arg in it:
            if arg == "--events":
                events = next(it)
            elif arg.startswith("-"):
                print(USAGE, file=sys.stderr)
                return 2
            elif graph is None:
                graph = arg
            else:
                print(USAGE, file=sys.stderr)
                return 2
    except StopIteration:
        print(USAGE, file=sys.stderr)
        return 2
    if not graph:
        print(USAGE, file=sys.stderr)
        return 2

    print("=== check_e2e · S7 发布门 ===")
    try:
        rep = validate.validate_stage("S7", graph, events=events)
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        print(f"input/ledger error: {exc}", file=sys.stderr)
        return 2
    except snapshot_mod.SnapshotError as exc:
        print(f"ledger error [{getattr(exc, 'code', 'SNAPSHOT')}]: {exc}", file=sys.stderr)
        return 2

    gate = rep.release_gate
    for b in gate["blockers"]:
        print(f"  [BLOCK] {b.get('invariant')} result={b.get('result')} "
              f"code={b.get('code', '')}")
    snapshot_codes = {"GRAPH_HASH_MISMATCH", "EVENTS_FILE_MISSING", "EVENTS_CORRUPT"}
    snapshot_err = any(str(b.get("code", "")).startswith("SNAPSHOT_")
                       or str(b.get("code", "")) in snapshot_codes
                       for b in gate["blockers"])
    print("结果: " + ("可发布" if gate["releasable"] else "不可发布"))
    if snapshot_err:
        return 2
    return 0 if gate["releasable"] else 1


if __name__ == "__main__":
    sys.exit(main())
