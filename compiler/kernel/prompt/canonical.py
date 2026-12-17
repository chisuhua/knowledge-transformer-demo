"""canonical JSON 与哈希串（域无关纯函数）。"""
from __future__ import annotations

import hashlib
import json


def canonical_json_bytes(obj) -> bytes:
    """canonical JSON：UTF-8、键序稳定、紧凑分隔符、无尾随换行。"""
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    """返回 ``"sha256:" + 完整 64 位小写 hex``。"""
    return "sha256:" + hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))
