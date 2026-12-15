"""ADR-design-010 §2 的字段派生规范（**唯一**可执行表达）。

单实现纪律（ADR-design-011 §1）：投影与不变量的实现全局只有一份，在
`workflow-transformer/design/`；`compiler/` 只调用，不复制。

本模块**不含**任何 design 域词汇以外的依赖，也不做图遍历 —— 它只把
「一个 OPTION 节点」变成「一个可写入 CHOICE.options[] 的行」。
"""
from __future__ import annotations

#: 呈现的两个维度（第三维 `data_ownership` 归 P9，**不**呈现 —— ADR-010 §2 ⑨）
DIMENSIONS = ("decomposition", "mechanisms")

#: 相对推荐项自身时的整值输出（ADR-010 §2 ⑤）
RECOMMENDATION_SELF = "基准项(推荐)"


class MissingOptionCosts(ValueError):
    """`costs` 为空 ⇒ 整次物化 FAIL（ADR-010 §2 的 `MISSING_OPTION_COSTS`）。"""

    code = "MISSING_OPTION_COSTS"


def derive_label(option: dict) -> str:
    """`{OPTION.id} · {instance} · {style}`（含 id ⇒ 同题内必然唯一）。"""
    return "{id} · {instance} · {style}".format(
        id=option["id"],
        instance=option["instance"],
        style=option["style"],
    )


def derive_consequence(option: dict) -> str:
    """`"代价: " + costs 按数组原序以 "; " 连接`（不排序、不去重）。"""
    costs = option.get("costs") or []
    if not costs:
        raise MissingOptionCosts(option.get("id", "<unknown>"))
    return "代价: " + "; ".join(costs)


def _segment(dim: str, mine, theirs) -> str:
    """一个维度段：`Δ<dim>: +[本候选多出] -[本候选缺少]`（两侧都相对推荐项）。"""
    plus = sorted(set(mine) - set(theirs))
    minus = sorted(set(theirs) - set(mine))
    return "Δ{}: +[{}] -[{}]".format(dim, ", ".join(plus), ", ".join(minus))


def derive_difference(option: dict, recommendation: dict) -> str:
    """两个维度段**恒定输出**（某维度无差异仍输出 `+[] -[]`），以 `"; "` 连接。

    元素按 **Unicode 码位升序**（等价于 Python 默认 `sorted()`）；不做 locale /
    拼音 / 大小写 / 空白归一（ADR-010 §2 ②）。
    """
    if option["id"] == recommendation["id"]:
        return RECOMMENDATION_SELF
    return "; ".join(
        _segment(dim, option.get(dim) or [], recommendation.get(dim) or [])
        for dim in DIMENSIONS
    )
