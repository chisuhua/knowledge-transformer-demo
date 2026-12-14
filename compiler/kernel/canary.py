"""`isolation_canary`：内容哨兵（ADR-002 §4.2）。

⚠️ 与 `kernel/probe.py` **不得混用**：探测问宿主「能不能」，哨兵问「有没有泄漏」。
⚠️ 哨兵串进输入 ⇒ 断言**请求体与工具轨迹**不含越权串；检测器**幂等**（同一输入两次
扫描结果相同 ⇒ 判据落在检测器而非宿主结论）。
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
            if isinstance(payload, (list, tuple)):
                text = "\n".join(str(x) for x in payload)
            elif isinstance(payload, dict):
                text = "\n".join(str(v) for v in payload.values())
            else:
                text = str(payload)
            if self(text):
                return True
        return False
