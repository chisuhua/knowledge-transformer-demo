"""`isolation_canary`：内容哨兵（ADR-002 §4.2）。

⚠ 与 `kernel/probe.py` **不得混用**：探测问宿主「能不能」，哨兵问「有没有泄漏」。
⚠ 哨兵串进输入 ⇒ 断言**请求体与工具轨迹**不含越权串；检测器**幂等**（同一输入两次
扫描结果相同 ⇒ 判据落在检测器而非宿主结论）。
⚠ 四个观察面（ADR-013 §2 P-7b；与 patch 协议 §5 的四处置同口径）= **上下文投影 /
请求体 / 工具轨迹 / 最终输出**；「哪个面泄漏」以 `canary_id` 的**编码约定**记录
（**不新增字段**，ADR-013 AC-R8）。
"""
from __future__ import annotations


def detect_forbidden(text: str, forbidden) -> bool:
    """越权串检测（幂等：同一输入两次结果相同）。"""
    if not text:
        return False
    return any(token and token in text for token in forbidden)


class SentinelDetector:
    """哨兵检测器：判定「请求体 / 工具轨迹里是否出现了本应不可见的串」。"""

    def __init__(self, sentinel: str):
        self.sentinel = sentinel

    def __call__(self, text: str) -> bool:
        return detect_forbidden(text, (self.sentinel,))

    def scan(self, *payloads) -> bool:
        """任一载荷含哨兵 ⇒ `True`。"""
        for payload in payloads:
            if self(flatten(payload)):
                return True
        return False


#: 四个观察面（**顺序固定** ⇒ `canary_id` 的取值约定稳定）。
OBSERVATION_FACES = ("context_projection", "request_body", "tool_trace", "final_output")

#: 哨兵来源（`canary_id` 的第一段）：`non_allowlist` = 置于**非 allowlist 来源**的越权
#: 串；`self_check` = 检测器就位自检的注入串。
CANARY_SOURCES = ("non_allowlist", "self_check")

#: 四个观察面的**载荷形状原型**（自检用；形状与 P-7b 扫描的载荷一致 ⇒ 自检与逐调用
#: 断言**同源**，不会各写一套）。
FACE_PROTOTYPES = {
    "context_projection": ["<context>"],
    "request_body": {"fragments": ["<context>"]},
    "tool_trace": [{"tool": "<tool>"}],
    "final_output": "<output>",
}


def flatten(payload) -> str:
    """把任意载荷摊平成文本（扫描口径的**唯一实现**）。"""
    if payload is None:
        return ""
    if isinstance(payload, (list, tuple)):
        return "\n".join(flatten(item) for item in payload)
    if isinstance(payload, dict):
        return "\n".join(flatten(value) for value in payload.values())
    return str(payload)


def encode_canary_id(source: str, face: str) -> str:
    """`canary_id` 编码约定：`<来源>:<观察面>`（ADR-013 AC-R8：不新增字段）。"""
    if source not in CANARY_SOURCES:
        raise ValueError("未知哨兵来源 %r（合法：%s）" % (source, list(CANARY_SOURCES)))
    if face not in OBSERVATION_FACES:
        raise ValueError("未知观察面 %r（合法：%s）" % (face, list(OBSERVATION_FACES)))
    return "%s:%s" % (source, face)


def scan_faces(faces: dict, forbidden) -> list:
    """扫描四个观察面 ⇒ 返回**泄漏面**列表（空 = 未泄漏）。

    ⚠ `forbidden` 为空 ⇒ 返回空列表（**不是**「已判无泄漏」的证据：调用方须自行
    区分「无可断言对象」与「断言通过」）。
    """
    tokens = tuple(token for token in (forbidden or ()) if token)
    if not tokens:
        return []
    leaked = []
    for face in OBSERVATION_FACES:
        if face not in faces:
            continue
        if detect_forbidden(flatten(faces[face]), tokens):
            leaked.append(face)
    return leaked


def inject_sentinel(payload, sentinel: str):
    """把哨兵串注入载荷**副本**（自检用；不改动原载荷）。"""
    if isinstance(payload, (list, tuple)):
        return list(payload) + [sentinel]
    if isinstance(payload, dict):
        copy = dict(payload)
        copy["__canary__"] = sentinel
        return copy
    return "%s%s" % (sentinel, payload)
