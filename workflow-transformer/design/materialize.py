"""架构选型 CHOICE 的物化（ADR-design-010 §1）。

三步序列里本模块负责 **①（内核 `add_node`）** 与 **③（内核 `set_field`）**；
②（Evaluator 写 `recommendation` 与 C 类四字段）由角色写入，不在本模块。

⚠️ ① 只能写**占位串** `"待派生"`（`difference` 的基准此刻尚不存在）⇒ 该串是
**哨兵值**：出现即表示该题尚未派生完成（ADR-010 §1 / §2 ⑩）。
"""
from __future__ import annotations

import copy

import project as project_mod
from derive import derive_consequence, derive_difference, derive_label

#: 哨兵占位串（① 写入、③ 消掉）
PENDING_SENTINEL = "待派生"


def option_nodes(graph: dict) -> dict:
    """图内 `OPTION` 节点表（id → 节点）。"""
    return {n["id"]: n for n in graph.get("nodes", []) if n.get("type") == "OPTION"}


def find_arch_choice(graph: dict):
    """返回该图的架构选型题节点（没有 ⇒ `None`）。

    ⚠️ **P7 的唯一实现**在 `project.find_arch_choice`（**定义 D 见真源
    `docs/architecture/design-e2e-predicates.md` §8**）⇒ 本模块**不持有第二份判定式**
    （真源 §8 明写「I12①、投影器取载体、`apply_patch` 的内核专属写权判定，**三者必须
    共用同一实现**」）。

    ⚠️ **旧实现已移除**：本模块曾持有一份**任一命中即认、且缺 `len ≥ 2`** 的本地判定式
    ⇒ 与真源定义 D 不一致 ⇒ 同一张图在投影侧与物化侧会被判成不同的「架构选型题」，
    且分歧落在**写侧**（`build_skeleton` 会据此产生写 op）。
    ⇒ 守卫：`compiler/tests/test_predicate_source.py` 的 **G-k**（代码侧单实现判据）。

    # 未决项 R2：取用策略未收敛 —— 本函数仍取**第一个**匹配，而真源 §8 要求
    # 「多于一个满足定义 D ⇒ I12① FAIL → `BLOCKED` 人工裁决」。**已登记**
    # （`openspec/changes/design-p7-single-impl/proposal.md` 遗留登记表），交
    # architect / planner 裁决；本 change **只收敛判定口径**，不越权改取用策略。
    # ⇒ G-k ④ 断言本标记在位 ⇒ R2 从「散文登记」变成「机判登记」。
    """
    hits = project_mod.find_arch_choice(graph)
    return hits[0] if hits else None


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
