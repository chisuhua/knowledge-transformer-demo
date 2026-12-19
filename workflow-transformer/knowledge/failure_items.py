"""结构化失败项生产器（knowledge 域）。

四键：code/target/field/reason，均非空字符串。
未登记 section => code_for_section 抛 ValueError（fail-closed），调用方应映射 internal_error 并阻断。
"""
from __future__ import annotations

_FAILURE_KEYS = ("code", "target", "field", "reason")


def _code_for_section(section):
    try:
        from . import failure_codes
        return failure_codes.code_for_section(section)
    except Exception:
        import importlib.util
        import pathlib
        import sys
        path = pathlib.Path(__file__).resolve().with_name("failure_codes.py")
        spec = importlib.util.spec_from_file_location("_knowledge_failure_codes", path)
        module = importlib.util.module_from_spec(spec)
        sys.modules.setdefault("_knowledge_failure_codes", module)
        spec.loader.exec_module(module)
        return module.code_for_section(section)


def _normalize(item):
    for key in _FAILURE_KEYS:
        value = item.get(key)
        if not isinstance(value, str) or value == "":
            raise ValueError(f"结构化失败项字段非法：{key}")
    return {key: item[key] for key in _FAILURE_KEYS}


def _parts(report):
    if isinstance(report, dict):
        items = report.get("items")
        details = report.get("details")
    else:
        items = getattr(report, "items", None)
        details = getattr(report, "details", None)
    if not isinstance(items, list) or not isinstance(details, dict):
        raise ValueError("失败项输入形状非法（需 items 三元组 + details 索引映射）")
    return items, details


def produce_failure_items(report, *, level="L2"):
    items, details = _parts(report)
    out = []
    for index, entry in enumerate(items):
        if not isinstance(entry, (list, tuple)) or len(entry) != 3:
            raise ValueError("失败项输入条目形状非法（应为三元组）")
        item_level, section, msg = entry
        if item_level != "FAIL":
            continue
        meta = details.get(index) or {}
        if meta.get("level_class", "L2") != level:
            continue
        target = meta.get("target")
        field = meta.get("field")
        if not target or not field:
            # 无靶向/无字段：本域不产条目（不可行动）；但调用方仍看到原始 Report FAIL。
            continue
        code = meta.get("code") or _code_for_section(section)
        out.append(_normalize({"code": code, "target": target, "field": field, "reason": msg}))
    return tuple(out)
