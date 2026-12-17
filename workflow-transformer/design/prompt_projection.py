"""Design 域 prompt 上下文投影（K2）与结构化失败项可见性过滤（K3）。

落点与边界（D1/D2/D3，compiler-prompt-domain-rollout）：

- K2 投影与 K3 可见性过滤的**域侧实现**都在本模块（`workflow-transformer/design/`）；
  内核（`compiler/kernel/prompt`）只做装配 / 定界 / 哈希 / 台账。
- K3 可见性过滤的**不变量**与内核已签批契约同源（归档
  `openspec/changes/archive/2026-12-17-compiler-prompt-layer/design.md` §3.5 +
  `docs/architecture/prompt-artifact-layer.md` §3）：仅保留
  ``target ∈ visible_targets ∪ written_targets`` 的条目；两者皆空 ⇒ 不放行任何条目
  （fail-closed）。内核同名实现 `kernel.prompt.filter_structured_failures` 是该不变量的
  参考实现，域侧实现由 parity 测试锁定同语义（`compiler/tests/test_prompt_rollout_gate.py`）。

纯函数：无时钟 / 环境 / 随机 / 文件 IO。
"""
from __future__ import annotations

import json

K2_OPEN = "<<<CONTEXT_DATA>>>"
K2_CLOSE = "<<<END_CONTEXT_DATA>>>"

#: CHOICE 字段级白名单（保守角色：architect 等只见 id/type/chosen/status）
_CHOICE_SAFE_FIELDS = ("id", "type", "chosen", "status")
#: 全字段角色（源方案 §6.3：Evaluator = 全部 OPTION + claims + CHOICE 全字段）
_FULL_CHOICE_ROLES = frozenset({"evaluator"})
#: 字段级剥离键（任意深度；保守角色的非 CHOICE 节点同样剥离）
_STRIPPED_KEYS = ("recommendation", "options")
#: 结构化失败项键集（D3 挡 1；机制真源 §3）
_FAILURE_KEYS = ("code", "target", "field", "reason")
#: 隐藏标记 · 内容值最短长度（低于此长度的词区分度低，易误伤正常失败项，如 "open"）
_MIN_CONTENT_MARKER_LEN = 6
#: 隐藏标记 · 标识符（节点 id）最短长度
_MIN_ID_MARKER_LEN = 4
#: 结构字段：其值不作为隐藏标记（区分度低，且易与正常文本重合，如 status="open"）
_STRUCTURAL_KEYS = ("type", "id", "status", "variant", "kind", "label")


def _canon(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _leaf_strings(value, out: list) -> None:
    """收集 value 内全部字符串叶子（供隐藏标记派生）。"""
    if isinstance(value, str):
        out.append(value)
    elif isinstance(value, dict):
        for v in value.values():
            _leaf_strings(v, out)
    elif isinstance(value, (list, tuple)):
        for v in value:
            _leaf_strings(v, out)


def _strip(value, hidden: list):
    """递归剥离 `_STRIPPED_KEYS`；被剥离的字符串叶子记入 hidden。"""
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            if k in _STRIPPED_KEYS:
                _leaf_strings(v, hidden)
                continue
            out[k] = _strip(v, hidden)
        return out
    if isinstance(value, list):
        return [_strip(v, hidden) for v in value]
    if isinstance(value, tuple):
        return tuple(_strip(v, hidden) for v in value)
    return value


def _payload_strings(node: dict) -> list:
    """节点载荷的字符串叶子（排除结构字段：其值区分度低、易与正常文本重合）。"""
    out: list = []
    for k, v in node.items():
        if k in _STRUCTURAL_KEYS:
            continue
        _leaf_strings(v, out)
    return out


def _project_choice(node: dict, *, full: bool) -> tuple[dict, list]:
    """投影 CHOICE 节点；返回 (投影节点, 该节点贡献的隐藏标记候选)。"""
    if full:
        # 源方案 §6.3：Evaluator 可见 CHOICE 全字段
        return dict(node), []
    out = {k: node[k] for k in _CHOICE_SAFE_FIELDS if k in node}
    out.setdefault("type", "CHOICE")
    out.setdefault("id", node.get("id", ""))
    hidden: list = []
    for k in _STRIPPED_KEYS:
        if k in node:
            _leaf_strings(node[k], hidden)
    return out, hidden


def _project_node(node: dict, *, full_choice: bool) -> tuple[dict, list]:
    """投影单个节点；返回 (投影节点, 隐藏标记候选)。"""
    if node.get("type") == "CHOICE":
        return _project_choice(node, full=full_choice)
    hidden: list = []
    out = {}
    for k, v in node.items():
        if k in _STRIPPED_KEYS:
            _leaf_strings(v, hidden)
            continue
        out[k] = _strip(v, hidden)
    return out, hidden


def project_role_scope(role: str, graph: dict, allowlist: list, *,
                       selected_choices: dict | None = None) -> dict:
    """一次投影产出该角色的可见范围（K2 权威 + K3 同范围）。

    - `allowlist`：该角色的节点类型粗筛（D2 真源）
    - `selected_choices`：可选 `{choice_id: chosen}`；提供时**只投影映射内的 CHOICE**
      （已决口径），未提供则不做已决收窄（未决 CHOICE 的 id/status 仍会进 K2，
      但不含 recommendation/options）。
    - `full_choice`：字段级策略按角色（源方案 §6.3：Evaluator = CHOICE 全字段；
      其余角色只见 id/type/chosen/status）。

    返回：`{"k2": str, "visible_targets": tuple[str, ...], "hidden_markers": tuple[str, ...]}`
    """
    allowed = {t for t in (allowlist or []) if isinstance(t, str)}
    full_choice = role in _FULL_CHOICE_ROLES
    nodes = graph.get("nodes") if isinstance(graph, dict) else None
    if not isinstance(nodes, list):
        nodes = []
    projected: list = []
    hidden_content: list = []
    hidden_ids: list = []
    for node in nodes:
        if not isinstance(node, dict):
            continue
        ntype = node.get("type")
        nid = str(node.get("id", ""))
        if ntype not in allowed:
            # 范围外节点：其 id 与载荷内容都不可见
            if len(nid) >= _MIN_ID_MARKER_LEN:
                hidden_ids.append(nid)
            hidden_content.extend(_payload_strings(node))
            continue
        if ntype == "CHOICE" and selected_choices is not None and nid not in selected_choices:
            # 未在已决映射内 ⇒ 该 CHOICE 不进本角色视野
            if len(nid) >= _MIN_ID_MARKER_LEN:
                hidden_ids.append(nid)
            hidden_content.extend(_payload_strings(node))
            continue
        pnode, phidden = _project_node(node, full_choice=full_choice)
        projected.append(pnode)
        hidden_content.extend(phidden)
    # 稳定排序：按 (type,id)；缺失值排后
    projected.sort(key=lambda n: (str(n.get("type", "")), str(n.get("id", ""))))
    # 可见 target 与 K2 投影同序（同一次投影的产物 ⇒ K2/K3 同范围）
    visible_targets = [str(n.get("id", "")) for n in projected if n.get("id")]
    out = _canon(projected)
    if K2_OPEN in out or K2_CLOSE in out:
        raise ValueError("K2 delimiter collision in projected context")
    # 全局可见值集合：出现在 K2 里的值不算隐藏内容（避免误伤正常失败项）
    visible_values: list = []
    for node in projected:
        _leaf_strings(node, visible_values)
    visible_set = set(visible_values)
    markers = set(hidden_ids)
    for value in hidden_content:
        if len(value) < _MIN_CONTENT_MARKER_LEN or value in visible_set:
            continue
        markers.add(value)
    return {"k2": out, "visible_targets": tuple(visible_targets),
            "hidden_markers": tuple(sorted(markers))}


def project_prompt_context(role: str, graph: dict, allowlist: list, *,
                           selected_choices: dict | None = None) -> str:
    """返回 K2 字符串（canonical JSON）。allowlist 为节点类型粗筛。"""
    return project_role_scope(role, graph, allowlist,
                              selected_choices=selected_choices)["k2"]


def normalize_failure_items(items) -> tuple:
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


def filter_visible_failures(items, *, visible_targets=(), written_targets=()) -> tuple:
    """K3 可见性过滤（层 1）：与内核已签批契约同一不变量。

    仅保留 `target ∈ visible_targets ∪ written_targets` 的条目；两者皆空 ⇒ 不放行任何条目
    （fail-closed：缺接口/缺范围不得启用重试）。判定在 target 级（不猜节点类型）。
    """
    norm = normalize_failure_items(items)
    allowed = {t for t in (visible_targets or ()) if isinstance(t, str)}
    allowed |= {t for t in (written_targets or ()) if isinstance(t, str)}
    return tuple(item for item in norm if item["target"] in allowed)


def filter_failure_items(items, *, visible_targets=(), written_targets=(),
                         hidden_markers=()) -> tuple:
    """K3 可见性过滤（层 1 + 层 2 隐藏内容守卫）。

    层 2 在层 1 之上再丢弃「载荷里含该角色不可见内容」的条目；隐藏标记由
    `project_role_scope` 从图内**机器派生**（范围外节点的 id/载荷 + 被剥离字段的值），
    不依赖调用方手填。
    """
    kept = filter_visible_failures(items, visible_targets=visible_targets,
                                   written_targets=written_targets)
    markers = tuple(m for m in (hidden_markers or ()) if isinstance(m, str) and m)
    if not markers:
        return kept
    out = []
    for item in kept:
        blob = "\n".join([item["code"], item["target"], item["field"], item["reason"]])
        if any(m in blob for m in markers):
            continue
        out.append(item)
    return tuple(out)
