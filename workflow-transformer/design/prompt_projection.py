"""Design 域 prompt 上下文投影（D1/D2/D3，compiler-prompt-domain-rollout）。

纯函数：无时钟/环境/随机/文件 IO。kernel 只消费产物（PromptCall.k2/k3）。
"""
from __future__ import annotations

import json

K2_OPEN = "<<<CONTEXT_DATA>>>"
K2_CLOSE = "<<<END_CONTEXT_DATA>>>"

#: CHOICE 字段级白名单（D2：architect 只可见已决 chosen 必要字段）
_CHOICE_SAFE_FIELDS = ("id", "type", "chosen", "status")
_FAILURE_KEYS = ("code", "target", "field", "reason")


def _canon(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _is_str(v) -> bool:
    return isinstance(v, str) and v != ""


def _project_choice(node: dict) -> dict:
    # 字段级隔离：不暴露 recommendation/options/其他自由文本
    out = {}
    for k in _CHOICE_SAFE_FIELDS:
        if k in node:
            out[k] = node[k]
    # 若缺 type，补上便于消费方识别（不引入新语义）
    out.setdefault("type", "CHOICE")
    out.setdefault("id", node.get("id", ""))
    return out


def _project_node(node: dict) -> dict:
    if node.get("type") == "CHOICE":
        return _project_choice(node)
    # 粗筛已按 type 过滤；此处做浅拷贝并移除明显敏感推荐字段（防守）
    out = {}
    for k, v in node.items():
        if k in ("recommendation", "options"):
            continue
        out[k] = v
    return out


def project_prompt_context(role: str, graph: dict, allowlist: list[str], *,
                           selected_choices: dict | None = None) -> str:
    """返回 K2 字符串（canonical JSON）。allowlist 为节点类型粗筛。"""
    allowed = {t for t in (allowlist or []) if isinstance(t, str)}
    nodes = graph.get("nodes") if isinstance(graph, dict) else None
    if not isinstance(nodes, list):
        nodes = []
    projected = []
    for node in nodes:
        if not isinstance(node, dict):
            continue
        ntype = node.get("type")
        if ntype not in allowed:
            continue
        projected.append(_project_node(node))
    # 稳定排序：按 (type,id)；缺失值排后
    projected.sort(key=lambda n: (str(n.get("type", "")), str(n.get("id", ""))))
    out = _canon(projected)
    if K2_OPEN in out or K2_CLOSE in out:
        raise ValueError("K2 delimiter collision in projected context")
    return out


def normalize_failure_items(items) -> tuple[dict, ...]:
    """校验并规范化结构化失败项（D3 挡 1）。fail-closed。"""
    if items is None:
        return tuple()
    if not isinstance(items, (list, tuple)):
        raise ValueError("failure items must be a list/tuple")
    out = []
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("failure item must be object")
        extra = set(item.keys()) - set(_FAILURE_KEYS)
        missing = set(_FAILURE_KEYS) - set(item.keys())
        if extra or missing:
            raise ValueError("failure item keys invalid")
        norm = {k: item[k] for k in _FAILURE_KEYS}
        for k, v in norm.items():
            if not isinstance(v, str) or v == "":
                raise ValueError(f"failure item field invalid: {k}")
        out.append(norm)
    return tuple(out)


def filter_visible_failures(items, *, visible_ids=None, visible_types=None,
                            forbidden_markers=None) -> tuple[dict, ...]:
    """按可见范围过滤 K3 条目（D2/D3）。

    - visible_ids: 允许暴露的 target/id 集合（None => 不按 id 放行）
    - visible_types: 允许暴露的 target 类型前缀/集合（None => 不按 type 放行）
    - forbidden_markers: 若 reason/target/field 含任一 marker => 丢弃（防泄露）
    """
    norm = normalize_failure_items(items)
    visible_ids = set(visible_ids or [])
    visible_types = set(visible_types or [])
    forbidden = tuple(m for m in (forbidden_markers or ()) if isinstance(m, str) and m)
    out = []
    for item in norm:
        target = item["target"]
        # 结构可见性：target 命中可见 id 或命中可见类型前缀（TYPE:... / TYPE-id）
        type_hit = False
        if visible_types:
            t = target.split(":", 1)[0].split("-", 1)[0]
            type_hit = t in visible_types
        id_hit = target in visible_ids if visible_ids else False
        if visible_ids or visible_types:
            if not (id_hit or type_hit):
                continue
        blob = "\n".join([item["code"], item["target"], item["field"], item["reason"]])
        if any(m in blob for m in forbidden):
            continue
        out.append(item)
    return tuple(out)
