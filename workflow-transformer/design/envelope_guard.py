"""D31 · `RolePatchEnvelope` 封闭并集键集校验（域侧纯函数，kernel 零 diff）。

合法顶层键 = 基础 12 项 ∪ {`g2_rev`}（13 键封顶）。`g2_rev` 仅当 `ops` 含
`add_edge` 且 `edge.type == "relaxes"` 时必填（`type(v) is int` 正整数、等于
当前有效 G2 代次 = `gate_decision(gate=G2).rev`）；无 `relaxes` 的最终信封禁止
携带；未知顶层键拒收。写入者 = runner（取值来自台账），模型自报在解析处剥离。
"""
from __future__ import annotations

import json
import pathlib

BASE_FIELDS = (
    "run_id", "stage", "role", "instance", "base_graph_hash", "context_hash",
    "provider", "model", "prompt_hash", "ops", "finish_reason", "raw_output_hash",
)
ALLOWED_KEYS = frozenset(BASE_FIELDS) | {"g2_rev"}


class EnvelopeViolation(ValueError):
    """结构化信封违规（`code` 稳定；`to_dict()` 五键对齐 patch 协议 §3）。"""

    def __init__(self, code: str, reason: str, *, stage: str = "", role: str = "",
                 offending_op=None):
        super().__init__(f"{code}: {reason}")
        self.code = code
        self.reason = reason
        self.stage = stage
        self.role = role
        self.offending_op = offending_op

    def to_dict(self) -> dict:
        return {"code": self.code, "stage": self.stage, "role": self.role,
                "offending_op": self.offending_op, "reason": self.reason}


def _row_body(row: dict) -> dict:
    if isinstance(row.get("payload"), dict):
        body = dict(row["payload"])
        body.setdefault("event", row.get("event"))
        return body
    return row


def has_relaxes_ops(ops) -> bool:
    for op in ops or []:
        if not isinstance(op, dict) or op.get("op") != "add_edge":
            continue
        edge = op.get("edge")
        if isinstance(edge, dict) and edge.get("type") == "relaxes":
            return True
    return False


def current_g2_rev(events):
    """台账有效 `gate_decision(gate=G2)` 的 `rev`（最后一条正整数）；无 → None。"""
    if events is None:
        return None
    if isinstance(events, (str, pathlib.Path)):
        rows = []
        try:
            text = pathlib.Path(events).read_text(encoding="utf-8")
        except OSError:
            return None
        for line in text.splitlines():
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    else:
        rows = list(events)
    last = None
    for row in rows:
        if not isinstance(row, dict):
            continue
        body = _row_body(row)
        if body.get("event") != "gate_decision" or body.get("gate") != "G2":
            continue
        rev = body.get("rev")
        if type(rev) is int and rev > 0:
            last = rev
    return last


def validate_envelope(envelope, ops=None, current_g2_rev=None) -> None:
    """校验 runner 组装的最终信封；违反即抛 `EnvelopeViolation`。"""
    if not isinstance(envelope, dict):
        raise EnvelopeViolation("ENVELOPE_NOT_OBJECT", "信封必须是对象")
    stage = envelope.get("stage") if isinstance(envelope.get("stage"), str) else ""
    role = envelope.get("role") if isinstance(envelope.get("role"), str) else ""
    unknown = sorted(set(envelope) - ALLOWED_KEYS)
    if unknown:
        raise EnvelopeViolation("ENVELOPE_UNKNOWN_KEY",
                                f"未知顶层键: {unknown[0]}", stage=stage, role=role)
    for k in BASE_FIELDS:
        if k not in envelope:
            raise EnvelopeViolation("ENVELOPE_MISSING_BASE_FIELD",
                                    f"缺基础字段: {k}", stage=stage, role=role)
    if ops is None:
        ops = envelope.get("ops")
    if not isinstance(ops, list):
        raise EnvelopeViolation("ENVELOPE_OPS_INVALID", "ops 必须是数组",
                                stage=stage, role=role)
    first_idx = next(
        (i for i, op in enumerate(ops)
         if isinstance(op, dict) and op.get("op") == "add_edge"
         and isinstance(op.get("edge"), dict)
         and op["edge"].get("type") == "relaxes"),
        None,
    )
    if first_idx is not None:
        if current_g2_rev is None:
            raise EnvelopeViolation("ENVELOPE_G2_REV_NO_VALID_G2_EVENT",
                                    "台账无有效 gate_decision(gate=G2) 事件",
                                    stage=stage, role=role, offending_op=first_idx)
        if "g2_rev" not in envelope:
            raise EnvelopeViolation("ENVELOPE_RELAXES_G2_REV_MISSING",
                                    "含 relaxes 的提交批必须携带 g2_rev",
                                    stage=stage, role=role, offending_op=first_idx)
        v = envelope["g2_rev"]
        if type(v) is not int or v <= 0:
            raise EnvelopeViolation("ENVELOPE_RELAXES_G2_REV_INVALID",
                                    f"g2_rev 须为正整数（got {v!r}）",
                                    stage=stage, role=role, offending_op=first_idx)
        if v != current_g2_rev:
            raise EnvelopeViolation(
                "ENVELOPE_RELAXES_G2_REV_MISMATCH",
                f"g2_rev={v} != 当前有效 G2 代次 {current_g2_rev}",
                stage=stage, role=role, offending_op=first_idx)
    elif "g2_rev" in envelope:
        raise EnvelopeViolation("ENVELOPE_G2_REV_FORBIDDEN",
                                "无 relaxes 的批禁止携带 g2_rev",
                                stage=stage, role=role)
    return None
