"""架构选型 CHOICE 的事件重建（ADR-design-010 AC9 / AC11）。

输入只有 run 目录的两样东西：`events.jsonl` 与 `raw/`（角色调用的原始输出）。
本模块**只重放、不派生**：所有写入都来自台账里的 `ops` / `kernel_writes`；
raw 只在事件把 ops 作为**不可变内容引用**（`raw_ref`）时提供载荷（patch 协议 §4）。

重放的对象是**节点本身**：`patch_applied` 的 ops 与 `kernel_writes`、`gate_decision`
的 `kernel_writes` 依次落到内存节点上。B 类（`chosen`/`status`/`info_snapshot_hash`）
与 C 类（`question`/`recommendation`/`decider`/`beneficiary`/`proxy_note`）都在台账里
有完整值 ⇒ 不靠 raw 补，只在事件没内联 ops 时才读 raw。
"""
from __future__ import annotations

import copy
import json
import pathlib
import re

_OPTION_FIELD = re.compile(r"^options\[([^\]]+)\]\.(.+)$")


class ReconstructionError(ValueError):
    """台账 / raw 不足以重建该节点（缺事件、缺 raw、寻址失败）。"""

    code = "RECONSTRUCTION_FAILED"

    def __init__(self, message: str, **detail):
        super().__init__(message)
        self.detail = detail


def load_events(path) -> list:
    """读 `events.jsonl`（空行忽略）。"""
    rows = []
    for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def _row_body(row: dict) -> dict:
    """事件体：兼容核侧台账的 `payload` 包装与协议的平铺字段。"""
    if isinstance(row.get("payload"), dict):
        body = dict(row["payload"])
        body.setdefault("event", row.get("event"))
        return body
    return row


def _read_raw(raw_dir, raw_ref: str) -> dict:
    """按 `raw_ref` 读 raw 输出（RolePatchEnvelope JSON），取它的 `ops`。"""
    if raw_dir is None:
        raise ReconstructionError("事件只给了 raw_ref，但没有提供 raw/ 目录", raw_ref=raw_ref)
    base = pathlib.Path(raw_dir)
    ref = pathlib.Path(raw_ref)
    for cand in (base / ref, base / "raw" / ref, base / ref.name):
        if not cand.is_file():
            continue
        try:
            doc = json.loads(cand.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ReconstructionError("raw 输出不是合法 JSON 信封", raw_ref=raw_ref) from exc
        if not isinstance(doc, dict) or not isinstance(doc.get("ops"), list):
            raise ReconstructionError("raw 输出缺少 ops 数组", raw_ref=raw_ref)
        return doc
    raise ReconstructionError("raw 文件不存在", raw_ref=raw_ref)


def _set_path(target: dict, path: str, value) -> None:
    """按点分路径写字段（中间层不存在时建 dict）。"""
    parts = path.split(".")
    cur = target
    for part in parts[:-1]:
        nxt = cur.get(part)
        if not isinstance(nxt, dict):
            nxt = {}
            cur[part] = nxt
        cur = nxt
    cur[parts[-1]] = copy.deepcopy(value)


def _apply_set_field(node: dict, field: str, value) -> None:
    """支持 `options[<option_id>].<field>` 的 op 寻址与普通（点分）字段。"""
    match = _OPTION_FIELD.match(field)
    if match:
        option_id, rest = match.groups()
        row = next((r for r in node.get("options", []) if r.get("option_id") == option_id), None)
        if row is None:
            raise ReconstructionError(
                "options 寻址失败：没有该 option_id", option_id=option_id, field=field)
        _set_path(row, rest, value)
        return
    _set_path(node, field, value)


def _apply_op(nodes: dict, op: dict) -> None:
    """应用一条写入：`add_node` / `set_field` / 字段写（kernel_writes 形态）。"""
    kind = op.get("op")
    if kind == "add_node":
        node = copy.deepcopy(op.get("node") or {})
        node_id = node.get("id")
        if not node_id:
            raise ReconstructionError("add_node 缺 node.id")
        existing = nodes.get(node_id)
        if existing is not None and existing != node:
            raise ReconstructionError("同一节点被两次 add_node 且内容不同", node_id=node_id)
        nodes[node_id] = node
        return
    if kind == "add_edge":
        return  # 边不是 CHOICE 节点字段（本模块只重建节点）
    if kind == "set_field" or ("field" in op and "node" in op):
        node_id = op.get("node")
        node = nodes.get(node_id)
        if node is None:
            raise ReconstructionError("写入目标节点尚未建立", node_id=node_id, field=op.get("field"))
        _apply_set_field(node, op.get("field", ""), op.get("value"))
        return
    raise ReconstructionError("未知的写入形态", op=op)


def _apply_event(nodes: dict, row: dict, raw_dir) -> None:
    body = _row_body(row)
    if body.get("event") == "patch_applied" or "ops" in body:
        ops = body.get("ops")
        if ops is None and body.get("raw_ref"):
            ops = _read_raw(raw_dir, body["raw_ref"])["ops"]
        if ops is not None:
            for op in ops:
                _apply_op(nodes, op)
    for entry in body.get("kernel_writes") or []:
        _apply_op(nodes, entry)


def reconstruct_choice(events, raw_dir=None, choice_id=None) -> dict:
    """仅凭 `events.jsonl` + `raw/` 重建一个 CHOICE 节点。

    `events` 可以是 `events.jsonl` 的路径或已解析的事件行列表；`raw_dir` 是 run 目录
    （含 `raw/`）或 `raw/` 目录本身。未给 `choice_id` 时要求台账里恰好一个 CHOICE。
    """
    rows = load_events(events) if isinstance(events, (str, pathlib.Path)) else list(events)
    nodes: dict = {}
    for row in rows:
        _apply_event(nodes, row, raw_dir)
    if choice_id is not None:
        node = nodes.get(choice_id)
        if node is None:
            raise ReconstructionError("台账里没有该节点", choice_id=choice_id)
    else:
        choices = [n for n in nodes.values() if n.get("type") == "CHOICE"]
        if len(choices) != 1:
            raise ReconstructionError("无法唯一确定要重建的 CHOICE 节点", count=len(choices))
        node = choices[0]
    return copy.deepcopy(node)
