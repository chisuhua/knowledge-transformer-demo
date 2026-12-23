"""S7 发布门：S7 激活子集 → `release_readiness()`（**唯一**调用点）。

消费方登记：`design-s7-release-gate`（`gate_predicates.release_readiness` 返回的
`consumer` 字面量保留）。`validate_stage("S7")` 与 `check_e2e.py` 都只调本模块，
不得各自直接调 `release_readiness`。
"""
from __future__ import annotations

import gate_predicates


def release_gate(graph, events=None, report=None, raw_dir=None):
    """返回 `{releasable, blockers, consumer, activation_subset}`（含 S7 激活子集）。"""
    items = gate_predicates.activation_subset("S7", graph, events, report=report,
                                               raw_dir=raw_dir)
    ready = gate_predicates.release_readiness(items)
    return {
        "releasable": ready["releasable"],
        "blockers": ready["blockers"],
        "consumer": ready["consumer"],
        "activation_subset": [i.to_dict() for i in items],
    }
