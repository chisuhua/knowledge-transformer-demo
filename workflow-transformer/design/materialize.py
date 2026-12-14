"""架构选型 CHOICE 的物化（ADR-design-010 §1）。

三步序列里本模块负责 **①（内核 `add_node`）** 与 **③（内核 `set_field`）**；
②（Evaluator 写 `recommendation` 与 C 类四字段）由角色写入，不在本模块。

⚠️ ① 只能写**占位串** `"待派生"`（`difference` 的基准此刻尚不存在）⇒ 该串是
**哨兵值**：出现即表示该题尚未派生完成（ADR-010 §1 / §2 ⑩）。
"""
from __future__ import annotations

import copy

from derive import derive_consequence, derive_difference, derive_label

#: 哨兵占位串（① 写入、③ 消掉）
PENDING_SENTINEL = "待派生"


def option_nodes(graph: dict) -> dict:
    """图内 `OPTION` 节点表（id → 节点）。"""
    return {n["id"]: n for n in graph.get("nodes", []) if n.get("type") == "OPTION"}


def is_arch_choice(node: dict, option_ids) -> bool:
    """**P7 的可执行表达**：架构选型题 = 至少一个 `option_id` 命中 `OPTION` 节点。

    ⚠️ 真源（`docs/architecture/design-e2e-predicates.md`）是谓词的**唯一**表述；
    本函数是该表述的**调用点**，不是第二份定义（ADR-011 §1 的单实现纪律）。
    """
    if node.get("type") != "CHOICE":
        return False
    return any(row.get("option_id") in option_ids for row in node.get("options", []))


def find_arch_choice(graph: dict):
    """返回该图的架构选型题节点（没有 ⇒ `None`）。"""
    opts = option_nodes(graph)
    for node in graph.get("nodes", []):
        if is_arch_choice(node, set(opts)):
            return node
    return None


def next_choice_id(graph: dict) -> str:
    """从 `C-001` 起取该图未占用的最小号（**不得 `C-000`**）。"""
    used = {n.get("id") for n in graph.get("nodes", [])}
    i = 1
    while "C-%03d" % i in used:
        i += 1
    return "C-%03d" % i


def build_skeleton(graph: dict, choice_id: str | None = None) -> dict:
    """① 内核 `add_node`：建架构选型题骨架（`difference` 写哨兵占位串）。"""
    g = copy.deepcopy(graph)
    opts = option_nodes(g)
    existing = find_arch_choice(g)
    if existing is not None:
        node = existing
    else:
        node = {
            "id": choice_id or next_choice_id(g),
            "type": "CHOICE",
            "question": "",
            "decider": "",
            "beneficiary": "",
            "proxy_note": "",
            "default_if_silent": "",
            "options": [],
        }
        g.setdefault("nodes", []).append(node)
    rows = []
    for opt_id in sorted(opts):
        opt = opts[opt_id]
        rows.append({
            "option_id": opt_id,
            "label": derive_label(opt),
            "consequence": derive_consequence(opt),
            "difference": PENDING_SENTINEL,
            "impact": [],
        })
    node["options"] = rows
    node.setdefault("deadline_stage", "GATE2")
    node.setdefault("status", "pending")
    return g


def backfill(graph: dict) -> dict:
    """③ 内核 `set_field`：回填 `default_if_silent` 与**全部** `options[].difference`。"""
    g = copy.deepcopy(graph)
    opts = option_nodes(g)
    node = find_arch_choice(g)
    if node is None:
        return g
    rec_id = (node.get("recommendation") or {}).get("option")
    rec = opts.get(rec_id)
    if rec is None:
        return g
    node["default_if_silent"] = rec_id
    for row in node.get("options", []):
        opt = opts.get(row.get("option_id"))
        if opt is None:
            continue
        row["difference"] = derive_difference(opt, rec)
    return g


def materialize_arch_choice(graph: dict, phase: str = "final") -> dict:
    """物化架构选型题。

    `phase="skeleton"` ⇒ 只做 ①（骨架 + 哨兵占位）；
    `phase="final"` ⇒ ① + ③（`default_if_silent` 与全部 `options[].difference`）。
    """
    g = build_skeleton(graph)
    if phase == "final":
        g = backfill(g)
    return g
