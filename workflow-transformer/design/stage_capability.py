#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阶段能力矩阵 —— **声明式数据**，不含判定逻辑。

判定的实现仍在域实现（`project.py` / `validate.py`）：本模块只回答「这个阶段
允许缺什么、能不能发布」，不回答「这张图是否合格」。

真源：`docs/architecture/design-e2e-stage-validation.md` §2 的阶段矩阵；
未在真源中裁决的阶段**不在此臆造** —— `capability_of()` 对未知阶段返回
`known: False`，由调用方决定是否报错（`project_stage` 只把它写进 stage_view）。
"""

# 阶段 → 该阶段结束时**尚可缺失**的节点类型（依 §2 的「本阶段产出」列推出）
MAY_OMIT = {
    "S1": ["DRIVER", "OPTION", "ELEM", "ADR", "DESIGN", "MS"],
    "S1.5": ["DRIVER", "OPTION", "ELEM", "ADR", "DESIGN", "MS"],
    "G1": ["DRIVER", "OPTION", "ELEM", "ADR", "DESIGN", "MS"],
    "S2": ["OPTION", "ELEM", "ADR", "DESIGN", "MS"],
    "S3": ["ELEM", "ADR", "DESIGN", "MS"],
    "S4": ["ELEM", "ADR", "DESIGN", "MS"],
    "G2": ["ELEM", "ADR", "DESIGN", "MS"],
    "S5": ["ELEM", "MS"],
    "S6": [],
    "S7": [],
}

# 阶段视图永不发布（ADR-003 AC6）；发布资格只在终态 `project()` 取得
PUBLISHABLE = {s: False for s in MAY_OMIT}


def capability_of(stage):
    """返回该阶段的声明式能力；未知阶段不臆造，`known=False`。"""
    if stage not in MAY_OMIT:
        return {"stage": stage, "known": False,
                "may_omit": None, "publishable": False}
    return {"stage": stage, "known": True,
            "may_omit": list(MAY_OMIT[stage]),
            "publishable": PUBLISHABLE[stage]}


# 允许缺省的节点类型集合里**不允许**出现的类型（防止把 S1 写成「什么都能缺」）
ALL_NODE_TYPES = ("VOICE", "SH", "NEED", "REQ", "ASSUME", "EXT", "CHOICE", "DRIVER",
                  "TENSION", "OPTION", "ADR", "DESIGN", "ELEM", "SCENARIO", "MS")
