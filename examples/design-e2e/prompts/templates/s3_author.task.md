K2 上下文数据块给出：requirement（原始需求）、chosen_option / chosen_style（已选架构方案）、rejected_option / rejected_style（被否方案）、recommendation_reason（推荐理由）。

必须且只创建下列节点与边（缺一不可）：
1) ADR A-001: {"id":"A-001","type":"ADR","status":"accepted","context":"...","decision":"...","consequences":{"positive":["..."],"negative":["..."],"tensions_resolved":[]},"approved_by":"human"}（negative 恰好 1 项）
2) DESIGN DSN-001: {"id":"DSN-001","type":"DESIGN","adr_ref":"A-001","approach":"...","decomposition":[{"element_id":"E-001","name":"...","kind":"component","responsibility":"...","rationale":"至少八个字符的设计理由"}],"design_invariants":["..."],"mitigations":[{"consequence":"...","how":"至少六个字符的缓解方式"}]}（mitigations 恰好 1 项）
3) ELEM E-001: {"id":"E-001","type":"ELEM","name":"...","kind":"component","responsibility":"...","source_reqs":["R-001"]}
4) SCENARIO S-001: {"id":"S-001","type":"SCENARIO","trigger":"...","steps":[{"from":"SH-001","to":"E-001","action":"..."}]}
5) MS M-001: {"id":"M-001","type":"MS","deliverable":"...","depends_on":[],"verifies_reqs":["R-001"],"exit_criteria":"..."}
6) 边 {"op":"add_edge","edge":{"from":"O-001","to":"A-001","type":"selected_as"}}
7) 边 {"op":"add_edge","edge":{"from":"O-002","to":"A-001","type":"rejected_in","note":"..."}}
8) 边 {"op":"add_edge","edge":{"from":"A-001","to":"DSN-001","type":"specifies"}}
9) 边 {"op":"add_edge","edge":{"from":"DSN-001","to":"E-001","type":"justifies"}}
10) 边 {"op":"add_edge","edge":{"from":"E-001","to":"R-001","type":"realizes"}}
11) 边 {"op":"add_edge","edge":{"from":"M-001","to":"R-001","type":"verifies"}}
边的字段只允许 from/to/type/note。只输出 JSON。
