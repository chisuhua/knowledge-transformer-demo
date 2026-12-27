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
import re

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

#: P-7b canary 串 · 公开 id 模式（资格规则①）。与 `schema/common.schema.json#/$defs/id.pattern`
#: 同值（schema 为真源，测试锁定两者一致）；编号可枚举 ⇒ 既非秘密指纹、又是假阳性源。
_CANARY_ID_PATTERN = r"^(ADR|DSN|EXT|SH|V|N|R|A|C|D|T|O|E|S|M|F)-[0-9]{3}$"
_CANARY_ID_RE = re.compile(_CANARY_ID_PATTERN)
#: P-7b canary 串 · 内容长度门槛（资格规则③；**起步值 12，只许上调、不得下调**）
_CANARY_MIN_LEN = 12
#: 写集字段规格里的列表索引通配（`options[]` ⇒ 任一 int 下标）
_ANY_INDEX = object()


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


def _leaf_entries(value, path: tuple, out: list) -> None:
    """收集 value 内全部字符串叶子并记录**来源路径**（供 canary 写集按来源排除）。

    路径段 = dict 键名（str）或 list/tuple 下标（int），相对节点根。
    """
    if isinstance(value, str):
        out.append((path, value))
    elif isinstance(value, dict):
        for k, v in value.items():
            _leaf_entries(v, path + (k,), out)
    elif isinstance(value, (list, tuple)):
        for i, v in enumerate(value):
            _leaf_entries(v, path + (i,), out)


def _strip(value, hidden: list, *, path: tuple = (), entries: list | None = None):
    """递归剥离 `_STRIPPED_KEYS`；被剥离的字符串叶子记入 hidden（及来源 entries）。"""
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            if k in _STRIPPED_KEYS:
                _leaf_strings(v, hidden)
                if entries is not None:
                    _leaf_entries(v, path + (k,), entries)
                continue
            out[k] = _strip(v, hidden, path=path + (k,), entries=entries)
        return out
    if isinstance(value, list):
        return [_strip(v, hidden, path=path + (i,), entries=entries)
                for i, v in enumerate(value)]
    if isinstance(value, tuple):
        return tuple(_strip(v, hidden, path=path + (i,), entries=entries)
                     for i, v in enumerate(value))
    return value


def _payload_strings(node: dict) -> list:
    """节点载荷的字符串叶子（排除结构字段：其值区分度低、易与正常文本重合）。"""
    out: list = []
    for k, v in node.items():
        if k in _STRUCTURAL_KEYS:
            continue
        _leaf_strings(v, out)
    return out


def _payload_entries(node: dict) -> list:
    """节点载荷的字符串叶子 + 来源路径（与 `_payload_strings` 同遍历口径）。"""
    out: list = []
    for k, v in node.items():
        if k in _STRUCTURAL_KEYS:
            continue
        _leaf_entries(v, (k,), out)
    return out


def _project_choice(node: dict, *, full: bool, entries: list | None = None) -> tuple[dict, list]:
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
            if entries is not None:
                _leaf_entries(node[k], (k,), entries)
    return out, hidden


def _project_node(node: dict, *, full_choice: bool,
                  entries: list | None = None) -> tuple[dict, list]:
    """投影单个节点；返回 (投影节点, 隐藏标记候选)。"""
    if node.get("type") == "CHOICE":
        return _project_choice(node, full=full_choice, entries=entries)
    hidden: list = []
    out = {}
    for k, v in node.items():
        if k in _STRIPPED_KEYS:
            _leaf_strings(v, hidden)
            if entries is not None:
                _leaf_entries(v, (k,), entries)
            continue
        out[k] = _strip(v, hidden, path=(k,), entries=entries)
    return out, hidden


def _project_scope_with_entries(role: str, graph: dict, allowlist: list, *,
                                selected_choices: dict | None = None) -> tuple[dict, list]:
    """一次投影产出 `(scope, entries)`：`scope` 形状同 `project_role_scope`；
    `entries` = 隐藏候选来源 `(node_type, path, value)`（范围外节点 id + 载荷叶子 +
    被剥离字段叶子）—— `hidden_markers` 与 `derive_canary_tokens` **同源**于本函数。"""
    allowed = {t for t in (allowlist or []) if isinstance(t, str)}
    full_choice = role in _FULL_CHOICE_ROLES
    nodes = graph.get("nodes") if isinstance(graph, dict) else None
    if not isinstance(nodes, list):
        nodes = []
    projected: list = []
    hidden_content: list = []
    hidden_ids: list = []
    entries: list = []
    for node in nodes:
        if not isinstance(node, dict):
            continue
        ntype = node.get("type")
        nid = str(node.get("id", ""))
        if ntype not in allowed:
            # 范围外节点：其 id 与载荷内容都不可见
            if len(nid) >= _MIN_ID_MARKER_LEN:
                hidden_ids.append(nid)
                entries.append((ntype, ("id",), nid))
            payload = _payload_entries(node)
            hidden_content.extend(v for _, v in payload)
            entries.extend((ntype, p, v) for p, v in payload)
            continue
        if ntype == "CHOICE" and selected_choices is not None and nid not in selected_choices:
            # 未在已决映射内 ⇒ 该 CHOICE 不进本角色视野
            if len(nid) >= _MIN_ID_MARKER_LEN:
                hidden_ids.append(nid)
                entries.append((ntype, ("id",), nid))
            payload = _payload_entries(node)
            hidden_content.extend(v for _, v in payload)
            entries.extend((ntype, p, v) for p, v in payload)
            continue
        node_entries: list = []
        pnode, phidden = _project_node(node, full_choice=full_choice, entries=node_entries)
        projected.append(pnode)
        hidden_content.extend(phidden)
        entries.extend((ntype, p, v) for p, v in node_entries)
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
    scope = {"k2": out, "visible_targets": tuple(visible_targets),
             "hidden_markers": tuple(sorted(markers))}
    return scope, entries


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
    scope, _entries = _project_scope_with_entries(
        role, graph, allowlist, selected_choices=selected_choices)
    return scope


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


def _parse_field_spec(spec):
    """写集字段规格 `CHOICE.options[].consequence` ⇒ `(node_type, 路径模式)`。

    `[]` = 任一 int 列表下标（`_ANY_INDEX`）；路径按前缀匹配（字段及其后代叶子同属该来源）。
    """
    if not isinstance(spec, str) or "." not in spec:
        return None
    parts = spec.split(".")
    node_type = parts[0]
    segments: list = []
    for part in parts[1:]:
        if not part:
            continue
        count = 0
        while part.endswith("[]"):
            part = part[:-2]
            count += 1
        segments.append(part)
        segments.extend([_ANY_INDEX] * count)
    return node_type, tuple(segments)


def _path_matches(path: tuple, pattern: tuple) -> bool:
    """`path` 是否以 `pattern` 为前缀（`_ANY_INDEX` 匹配任一 int 下标）。"""
    if len(path) < len(pattern):
        return False
    for actual, want in zip(path, pattern):
        if want is _ANY_INDEX:
            if not isinstance(actual, int):
                return False
        elif actual != want:
            return False
    return True


def _write_specs_for_role(write_allowlist, role: str) -> tuple[set, tuple]:
    """本角色写集：`roles[role].node_types` + 字段来源规格 + `conditional_grants[writer==role]`。

    `kernel_only_fields` **不排除**（内核可写 ≠ 角色可写）；`writer == "kernel"` 的条件授权
    不计入任何角色写集。
    """
    roles = (write_allowlist or {}).get("roles") if isinstance(write_allowlist, dict) else None
    role_spec = roles.get(role) if isinstance(roles, dict) else None
    if not isinstance(role_spec, dict):
        role_spec = {}
    node_types = {t for t in (role_spec.get("node_types") or []) if isinstance(t, str)}
    field_specs: list = []
    for raw in role_spec.get("fields") or []:
        parsed = _parse_field_spec(raw)
        if parsed is not None:
            field_specs.append(parsed)
    grants = (write_allowlist or {}).get("conditional_grants") \
        if isinstance(write_allowlist, dict) else None
    for grant in grants or []:
        if not isinstance(grant, dict) or grant.get("writer") != role:
            continue
        for raw in grant.get("fields") or []:
            parsed = _parse_field_spec(raw)
            if parsed is not None:
                field_specs.append(parsed)
    return node_types, tuple(field_specs)


def _source_writable(node_type, path: tuple, node_types: set, field_specs: tuple) -> bool:
    """候选来源是否被本角色写集覆盖（按节点类型 / 字段来源，**不按值**）。"""
    if node_type in node_types:
        return True
    for spec_type, pattern in field_specs:
        if spec_type == node_type and _path_matches(path, pattern):
            return True
    return False


def derive_canary_tokens(role: str, graph: dict, read_allowlist, write_allowlist, *,
                         schema_enums, corpus: str,
                         min_len: int = _CANARY_MIN_LEN) -> tuple:
    """P-7b 域侧越权 canary 串派生（纯函数；ADR-design-013 §2 / AC-R9）。

    - **候选**：`hidden_markers` 的**同一投影来源**（`_project_scope_with_entries`）；
      排除本角色**写集**覆盖的节点类型 / 字段来源（自写内容不是越权内容）；
    - **资格规则**：排除公开 id 模式 / schema 枚举取值 / 长度 `< min_len` /
      与 `corpus` 子串碰撞（`token in corpus`，大小写敏感）；
    - 返回排序元组；恒为 `project_role_scope(...)["hidden_markers"]` 的子集；
    - `min_len` 默认取模块常量 `_CANARY_MIN_LEN`（**只许上调、不得下调**：
      传入更小值抛 `ValueError`）。
    """
    if not isinstance(min_len, int) or isinstance(min_len, bool) or min_len < _CANARY_MIN_LEN:
        raise ValueError(
            "canary 长度门槛只许上调（>= %d），收到 %r" % (_CANARY_MIN_LEN, min_len))
    scope, entries = _project_scope_with_entries(role, graph, read_allowlist)
    hidden = set(scope["hidden_markers"])
    node_types, field_specs = _write_specs_for_role(write_allowlist, role)
    enums = {v for v in (schema_enums or ()) if isinstance(v, str)}
    text = corpus if isinstance(corpus, str) else ""
    tokens = set()
    for node_type, path, value in entries:
        if not isinstance(value, str) or value not in hidden:
            continue
        if _source_writable(node_type, path, node_types, field_specs):
            continue
        if _CANARY_ID_RE.match(value):
            continue
        if value in enums:
            continue
        if len(value) < min_len:
            continue
        if value in text:
            continue
        tokens.add(value)
    return tuple(sorted(tokens))
