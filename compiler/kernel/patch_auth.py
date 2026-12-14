"""patch 信封的鉴权执行器。

⚠️ 本模块是 ADR-011 §1 允许「读 `domains/**` 并输出判定」的两个文件之一（另一个是
`gate_machine.py`）⇒ 判据本体在域实现，这里只做**数据驱动的授权判定**。

op 寻址约定（patch 协议 §3）：`options[<option_id>].difference` 的路径模板是
`options[].difference` ⇒ **按去下标的路径模板匹配**；整数组替换（`options`）不在任何
模板内 ⇒ 拒（那会触及未授权的路径 ⇒ 整包拒绝）。

⚠️ 条件化写集（偏离 D25）：`writer=kernel` / `writer=evaluator` 且**节点满足 P7**
（架构选型题）时才生效 ⇒ 调用方必须如实传入节点性质；本模块不复制 P7 的定义
（判据在域实现）。
"""
from __future__ import annotations

import json
import pathlib

from kernel.errors import PatchNotAuthorized

ALLOWLIST_PATH = pathlib.Path(__file__).resolve().parents[1] / "domains" / "design" / "role_write_allowlist.json"


def _load_allowlist(path=None) -> dict:
    p = pathlib.Path(path) if path else ALLOWLIST_PATH
    return json.loads(p.read_text(encoding="utf-8"))


def path_template(field: str) -> str:
    """`options[O-002].difference` ⇒ `options[].difference`（去下标模板）。"""
    parts = []
    for part in field.split("."):
        if "[" in part and part.endswith("]"):
            head = part.split("[", 1)[0]
            tail = part[part.rindex("]") + 1:]
            parts.append(head + "[]" + tail)
        else:
            parts.append(part)
    return ".".join(parts)


def _split_entry(entry: str) -> tuple:
    """`"<节点类型>.<字段路径>"` ⇒ `(节点类型, 字段路径)`。"""
    if "." in entry:
        head, tail = entry.split(".", 1)
        return head, tail
    return "", entry


def granted_paths(allowlist: dict, writer: str, arch_choice: bool) -> dict:
    """该 writer 在当前节点性质下被授权的 `{节点类型: {字段模板}}`。"""
    out = {}
    if writer == "kernel":
        entries = list(allowlist.get("kernel_only_fields", []))
    else:
        role = allowlist.get("roles", {}).get(writer, {})
        entries = list(role.get("fields", []))
    for grant in allowlist.get("conditional_grants", []):
        if grant.get("writer") != writer:
            continue
        if grant.get("condition") == "P7" and not arch_choice:
            continue
        entries.extend(grant.get("fields", []))
    for entry in entries:
        node_type, field = _split_entry(entry)
        out.setdefault(node_type, set()).add(field)
    return out


def authorize(writer: str, op: dict, arch_choice: bool, allowlist=None) -> dict:
    """判定一个 op 是否被授权；不通过 ⇒ 抛 `PatchNotAuthorized`。"""
    data = allowlist if allowlist is not None else _load_allowlist()
    node_type = op.get("node_type", "")
    field = op.get("field", "")
    template = path_template(field)
    allowed = granted_paths(data, writer, arch_choice).get(node_type, set())
    if template not in allowed:
        raise PatchNotAuthorized(
            "op 不在写集内",
            writer=writer, node_type=node_type, field=field, template=template,
        )
    return {"allowed": True, "writer": writer, "node_type": node_type,
            "field": field, "template": template}
