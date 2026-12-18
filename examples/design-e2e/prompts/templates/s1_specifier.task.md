K2 上下文数据块给出原始需求（requirement 字段）。
内核已建 SH-001（唯一使用者）与 V-001（需求原文片段，attributed_to=SH-001），不要重复创建。

只创建以下 2 个节点与 2 条边（字段必须完整且非空，文本简明）：
1) {"op":"add_node","node":{"id":"N-001","type":"NEED","statement":"...","inference_basis":"...","confidence":"high","falsifier":"...","origin":"stated","subject":"SH-001"}}
2) {"op":"add_node","node":{"id":"R-001","type":"REQ","statement":"...","kind":"functional","acceptance":["..."],"strength":"hard"}}
3) {"op":"add_edge","edge":{"from":"V-001","to":"N-001","type":"expresses"}}
4) {"op":"add_edge","edge":{"from":"N-001","to":"R-001","type":"refines"}}
只输出 JSON。
