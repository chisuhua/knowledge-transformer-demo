"""结构化失败项生产器（域侧；机制真源 §3 的 `{code,target,field,reason}` 四键）。

输入：`validate.Report` 的同形载体（`items` 三元组 + `details` 索引映射）。
输出：四键对象元组（值均非空字符串）；不合格即抛错（fail-closed）。

口径（D4 / D6）：

- `code`：优先用调用点给的显式 `code`，否则按 `section` 查冻结机码表；未登记 ⇒ 不产条目。
- `target`：节点 id；**无靶向失败（Schema 根错 / 依赖成环 / 缺边 / 引用不存在的节点）
  ⇒ 不产条目**（显式规则：这类失败不是「某节点的问题」，重试反馈无从定位）。
- `field`：关系名 / 字段名，**禁空串**。
- `reason`：失败文案。
- L1（Schema 级）与 L2（不变量级）分流：默认只出 L2。

模块级无 sibling import（`failure_codes` 冻结表按需加载）；**不 import validate / kernel**
⇒ 可被 importlib 直接加载（不依赖调用方设 `sys.path`）。
"""
from __future__ import annotations

_FAILURE_KEYS = ("code", "target", "field", "reason")


def _code_for_section(section):
    """按需加载同目录 `failure_codes`（避免模块级依赖 ⇒ importlib 可直接加载）。"""
    import importlib.util
    import pathlib
    import sys

    try:
        import failure_codes
        return failure_codes.code_for_section(section)
    except ImportError:
        path = pathlib.Path(__file__).resolve().with_name("failure_codes.py")
        spec = importlib.util.spec_from_file_location("_design_failure_codes", path)
        module = importlib.util.module_from_spec(spec)
        sys.modules.setdefault("_design_failure_codes", module)
        spec.loader.exec_module(module)
        return module.code_for_section(section)


def _normalize(item):
    for key in _FAILURE_KEYS:
        value = item.get(key)
        if not isinstance(value, str) or value == "":
            raise ValueError(f"结构化失败项字段非法：{key}")
    return {key: item[key] for key in _FAILURE_KEYS}


def _parts(report):
    # dict 优先（dict.items 是方法，不能用 getattr 取「items」字段）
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
    """把校验报告映射为结构化失败项元组；不合格即抛错（fail-closed）。"""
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
        if not target:
            continue                      # 无靶向失败 ⇒ 不产条目（D6）
        if not field:
            raise ValueError("结构化失败项字段非法：field（禁空串）")
        code = meta.get("code")
        if not code:
            try:
                code = _code_for_section(section)
            except ValueError:
                continue                  # 未登记段 ⇒ 不产条目（不产不稳定 code）
        out.append(_normalize({"code": code, "target": target,
                               "field": field, "reason": msg}))
    return tuple(out)
