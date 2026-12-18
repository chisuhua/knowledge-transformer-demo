K2 上下文数据块给出：requirement（原始需求）、need_statement（N-001 NEED 的 statement）、req_statement（R-001 REQ 的 statement）；SH-001 为唯一使用者。

必须且只创建下列节点与边（缺一不可）：
1) DRIVER D-001: {"id":"D-001","type":"DRIVER","kind":"constraint","metric":"...","target":"...","weight":0.9,"source_ref":"R-001","measurement":{"method":"...","verifiable":true}}
2) OPTION O-001: {"id":"O-001","type":"OPTION","instance":"A","style":"...","decomposition":["..."],"mechanisms":["..."],"costs":["..."],"data_ownership":["..."]}（data_ownership 必须是字符串数组，不能是字符串）
3) OPTION O-002: {"id":"O-002","type":"OPTION","instance":"B","style":"...","decomposition":["..."],"mechanisms":["..."],"costs":["..."],"data_ownership":["..."]}（data_ownership 必须是字符串数组，不能是字符串）
4) CHOICE C-001: {"id":"C-001","type":"CHOICE","question":"...","options":[{"option_id":"O-001","label":"...","consequence":"...","difference":"..."},{"option_id":"O-002","label":"...","consequence":"...","difference":"..."}],"deadline_stage":"GATE2","default_if_silent":"O-001","status":"user_chosen","chosen":"O-001","decider":"SH-001","beneficiary":"SH-001","recommendation":{"option":"O-001","reason":"...","flip_condition":"..."}}
5) 边 {"op":"add_edge","edge":{"from":"R-001","to":"D-001","type":"derives"}}
6) 边 {"op":"add_edge","edge":{"from":"O-001","to":"N-001","type":"serves","how":"至少四字"}}
7) 边 {"op":"add_edge","edge":{"from":"O-002","to":"N-001","type":"serves","how":"至少四字"}}
8) 边 {"op":"add_edge","edge":{"from":"O-001","to":"D-001","type":"claims","impact":"satisfied"}}
9) 边 {"op":"add_edge","edge":{"from":"O-002","to":"D-001","type":"claims","impact":"neutral"}}
10) 边 {"op":"add_edge","edge":{"from":"D-001","to":"O-001","type":"assesses","impact":"satisfied"}}
11) 边 {"op":"add_edge","edge":{"from":"D-001","to":"O-002","type":"assesses","impact":"neutral"}}
边的字段只允许 from/to/type/impact/how。只输出 JSON。
