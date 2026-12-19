"""knowledge 域失败码表（冻结）。

真源：docs/architecture/knowledge-e2e-patch-protocol.md §6。
code 取稳定 ASCII 机码；未登记 section 抛 ValueError（fail-closed）。
"""
from __future__ import annotations

SECTION_CODES = {
    "KG0 摄取保真": "KG0_INGEST",
    "KG1 答案形态闭包": "KG1_CLOSURE",
    "KG2 引用可达": "KG_CITATION_UNRESOLVED",
    "KG3 引用逐字保真": "KG_CITATION_NOT_VERBATIM",
    "KG4 候选集闭包": "KG_CITATION_OUT_OF_SCOPE",
    "KG5 题答一一对应": "KG5_BIJECTION",
    "Schema": "SCHEMA",
    "引用完整性": "REF_INTEGRITY",
}

# KG0 有两种情形：普通摄取缺陷 vs 归属不唯一（internal_error）
KG0_INGEST = "KG0_INGEST"
KG0_INGEST_AMBIGUOUS = "KG0_INGEST_AMBIGUOUS"
KG1_CLOSURE = "KG1_CLOSURE"
KG_CITATION_UNRESOLVED = "KG_CITATION_UNRESOLVED"
KG_CITATION_NOT_VERBATIM = "KG_CITATION_NOT_VERBATIM"
KG_CITATION_OUT_OF_SCOPE = "KG_CITATION_OUT_OF_SCOPE"
KG5_BIJECTION = "KG5_BIJECTION"
SCHEMA = "SCHEMA"
REF_INTEGRITY = "REF_INTEGRITY"


def code_for_section(section: str) -> str:
    try:
        return SECTION_CODES[section]
    except KeyError as e:
        raise ValueError(f"未登记的校验段：{section!r}") from e
