"""校验段（section）→ 稳定 ASCII 机码的冻结表（D4/D6：code 取机码，不取中文原串）。

中文文案可以改；K3 的 `code` 不行 —— 映射表冻结 ⇒ 改文案不改 code。
未登记的段 ⇒ `ValueError`（fail-closed：宁可不产条目，也不产不稳定 code）。
"""
from __future__ import annotations

SECTION_CODES = {
    "Schema": "SCHEMA",
    "I0 出处": "I0_PROVENANCE",
    "I1 覆盖性": "I1_COVERAGE",
    "I2 依据性": "I2_GROUNDING",
    "I3 闭合性": "I3_CLOSURE",
    "I4 来源性": "I4_SOURCE",
    "I5 归属性": "I5_ATTRIBUTION",
    "I6 意图承接": "I6_INTENT",
    "I7 约束一致性": "I7_CONSTRAINT",
    "I8 外部约束": "I8_EXTERNAL",
    "I9 主体归属": "I9_OWNERSHIP",
    "I10 可测性": "I10_TESTABILITY",
    "I11 资产来源": "I11_ASSET_SOURCE",
    "引用完整性": "REF_INTEGRITY",
    "端点类型": "ENDPOINT_TYPE",
    "原话保真": "VERBATIM",
    "GATE2": "GATE2",
    "I12": "I12_ARCH",
    "I13": "I13_RELAX",
    "I14": "I14_DISCLOSURE",
    "S7": "S7_RELEASE_GATE",
}


def code_for_section(section: str) -> str:
    """section → 机码；未登记即抛错（fail-closed）。"""
    try:
        return SECTION_CODES[section]
    except KeyError:
        raise ValueError(f"未登记的校验段：{section!r}") from None
