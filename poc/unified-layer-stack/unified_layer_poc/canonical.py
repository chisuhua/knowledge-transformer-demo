"""canonical JSON 与完整 SHA-256（D5 / design.md §D5）。

canonical JSON 的参数固定进 `input_manifest.canonical_json_params`（不得在别处改写口径）。
哈希一律**完整 64 hex**，**不截断**；原 design 域的 16 位 `h()` 只作 `native_design_hash`
单独记录，不参与 PoC 的任何哈希链。
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

CANONICAL_JSON_PARAMS: dict[str, Any] = {
    "sort_keys": True,
    "separators": [",", ":"],
    "ensure_ascii": False,
    "encoding": "utf-8",
}


def canonical_json(obj: Any) -> bytes:
    """规范化 JSON 字节：键排序、紧凑分隔符、不转义非 ASCII、UTF-8 编码。"""
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    """完整 SHA-256（64 位小写 hex）。"""
    return hashlib.sha256(data).hexdigest()


def sha256_ref(data: bytes) -> str:
    """记录里使用的哈希字段格式：`sha256:<64 hex>`（与 design 域 `h()` 的前缀口径一致）。

    原域的 16 位截断 `h()` 另存为 `native_design_hash`，**不**与本格式混用。
    """
    return "sha256:" + sha256_hex(data)


def sha256_json(obj: Any) -> str:
    """`canonical_json` 之后的完整 SHA-256。"""
    return sha256_hex(canonical_json(obj))
