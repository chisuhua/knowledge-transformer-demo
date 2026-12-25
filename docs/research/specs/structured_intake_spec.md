# 结构化内容统一摄入规格（草案）

状态：附属规格（草案；接口设计，非已实现能力）
核心架构：《knowledge_transformer_architecture_v3.md》
当前版本：v3.16.4-draft

## 范围

本规格定义 Unified Intake Framework：以版本固定的输入快照、L0 格式分发、可插拔确定性 Extractor、多态 Anchor、统一 Claim 包络、格式限定的证明范围及增量依赖分析，把代码和表格纳入现有 L0–L6 编译管道。代码是第一种实例，由 `code_intake_spec` 承载语言与工具细节；表格是第二种实例，由本规格承载单元格锚点、行级命题、表头绑定、公式依赖与值语义。JSON/YAML 与图像只预留适配接口，不宣称本版本支持其完整抽取。

统一的是入库契约，不是所有格式的解析算法。领域（软件、财务、科研）决定实体词典和业务规则；格式（代码、表格、文本）决定解析器和定位方法，两者不能互相替代。插件不得直接写 Knowledge Store，不增加 L 层、Gate 维度、Path 或 LLM 调用点。确定性工具不属于 C6：C6 是现有 L5 的 LLM 深度冲突分析调用点。

本规格的公共字段与校验契约是代码和表格实例的共同定义，实例仅扩展，不另行定义同名字段。主文档 §10 是 K1–K94 的唯一权威；本规格只说明落点。草案若与主文档冲突，以主文档为准；草案尚未实现时，不得在能力位图中声称相应能力已编译。

## 依赖

主文档 §0.5 定义 claim 分层与 K68；§3.4 定义 C1–C12；§4 定义统一层栈；§5–§6 定义 append-only、Sandbox 与 Turn；§7.6–§7.9 定义证据资格、失效投影与世界知识；§9 定义评测；§10 登记 K87–K94。`knowledge_store_spec` 定义存储和治理，`argument_graph_spec` 定义论证图，`session_and_intake_spec` 定义待编译入口，`evaluation_spec` 定义评测口径，`dag_retrieval_spec` 定义物理索引，`checkpoint_recovery_spec` 定义恢复，`multi_tenant_spec` 定义 base/overlay 隔离。

## 核心定义

### 3.1 架构与职责边界

```text
不可变 SourceSnapshot + IntakeManifest
                 │
          L0 Dispatch（规则）
                 │
     ┌───────────┼────────────┐
  TextAdapter  CodeAdapter  TabularAdapter
  既有文本解析  AST / LSP    Workbook / CSV parser
     └───────────┼────────────┘
                 │
       ExtractionBundle（候选，不是发布）
                 │
 L1 忠实校验 / 精确锚定 / 谱系内去重
                 │
 L2 对齐 → L3 关系与确定性推理 → L4 规范
                 │
 L5 一致性 + dependency-impact 子步骤（旧称 L4.5）
                 │
 L6 Sandbox 校验 → 单次原子提交 → 版本化视图
```

L0 工具可直接产生结构候选，但合法 claim 仍须经 L1 接受。`dependency-impact` 是 L5 的内部确定性子步骤，不是编号 4.5 的新层。L3 继续只执行已登记的确定性推理，不新增“代码行为 LLM 推理”。需要语义解释时，只能复用现有 C1/C2/C4 等允许位置产生标注为 `inferred` 的候选；候选不因来源是代码而具备 evidence 资格。

### 3.2 输入快照与编译范围

```text
SourceSnapshot:
  source_id: str                     # 稳定逻辑文档/仓库文件身份
  doc_hash: sha256                   # 原始文件字节哈希
  source_version: str | null        # commit/workbook revision 等
  content_format: text | code | tabular | structured | image
  media_type: str
  layer: base | overlay:{user_id}
  lineage_id: str                    # 仓库+分支或文档谱系；包含租户层
  snapshot_ref: str                  # 指向可解析的不可变原始字节

IntakeManifest:
  manifest_id: str
  source_snapshots: SourceSnapshot[]
  target_layer: str
  base_view_version: str
  plugin_registry_version: str
  extraction_config_hash: sha256
  coverage_policy: strict | partial_with_gaps
  requested_units: str[]             # 文件/工作表/声明的表格区域
```

文件扩展名只作提示。Dispatch 使用 media type、容器签名和规则化内容探测，分歧记录 `format_ambiguous`，禁止静默按文本展开二进制或按 CSV 猜测任意文件。混合容器由父快照派生子单元，子单元保留父 `doc_hash`、确定性 selector 和内容哈希，不能丢掉宿主来源。未知格式拒绝编译并给出缺口，不调用 LLM 选择解析器。

`content_format` 不等于 `source_domain`；后者继续用于世界知识注册表。文件中的代码和表格仍是文档来源，引用走 `citations`，不因工具解析而自动进入 W1 或 `world_citations`。

### 3.3 Extractor 插件契约

```text
Extractor:
  plugin_id, plugin_version, supported_formats
  toolchain_fingerprint, config_schema, scope_registry_version
  probe(snapshot) -> FormatDecision
  extract(snapshot, frozen_context, config) -> ExtractionBundle
  resolve(anchor, snapshot) -> ResolvedPayload
  diff(old_bundle, new_bundle) -> ChangeSet

ExtractionBundle:
  source_refs, candidate_claims, source_bindings
  dependency_edges, verification_candidates, diagnostics
  unit_coverage, replay_manifest, bundle_hash
```

`frozen_context` 固定 parser/grammar、LSP/compiler、依赖及项目配置、locale、日期系统、公式引擎与函数白名单。插件执行同一冻结输入时，语义产物、排序与 `bundle_hash` 必须一致；运行耗时、日志时间戳等非语义字段不计入该哈希。输出顺序按稳定键排序，不依赖并行完成顺序。工具升级或配置变化必须形成新的编译记录，不能假装源码变更。

插件只读输入、不执行源项目脚本、宏、UDF 或不可信代码，不自动联网补依赖。LSP/编译器在受限沙箱中运行，项目配置也作为输入审计；timeout、缺失依赖与不支持语法产生显式诊断。非文本插件禁止调用 LLM；文本原有 C3 互校验职责保持不变，不能作为插件逃逸口。

### 3.4 统一 Claim 包络与维度正交

```text
IntakeClaim extends Claim:
  content: str                       # 源载荷的无损表示，不是自然语言摘要
  normalized_content: str            # 确定性检索表示；不独立授予证据资格
  content_format: text | code | tabular | structured | image
  claim_kind: str                    # code_declaration/row_fact/formula_expression 等
  modality: assertion | obligation | permission | prohibition
  content_type: verbatim | inferred | synthesized | hypothesis | hypothesis_verified
  provenance: observed | computed | inferred | hypothesized
  extraction_confidence: extracted | heuristic | ambiguous
  evidence_scope: ScopeRef           # 单条命题的声明范围
  anchor: PolymorphicAnchor | null
  source_refs: SourceRef[]
  extension: CodeExtension | TabularExtension | other
```

现有 `status`、`authority`、`qualifier`、hedge、时间和治理字段不变。`modality` 继续表示道义/陈述模态，禁止塞入 `code_declaration`、`table` 或 `world`。格式由 `content_format` 表示，命题类别由 `claim_kind` 表示；世界知识依旧是独立注册表对象，不是新 Claim 子类。

`extracted` 仅表示直接抽取，不表示已核验；`heuristic` 表示使用显式规则假设；`ambiguous` 表示无法唯一定位或解释。抽取初始状态为 `asserted`，`verified` 必须经独立规则/人工核验记录投影得到。原文忠实且锚点有效的 `asserted` claim 可以按 K68 成为 evidence，不必先 verified；有定位或载荷歧义的候选不能成为 `verbatim` evidence。

`observed + verbatim` 指源快照确实含有该载荷；`computed` 指由输入和规则计算出来，`inferred` 指解释或推理。后两者只能经 `reasoning_step` 与完整 premises 参与支持链，不因确定性、重放或编译通过取得 observed 资格。规范化文本、类型转换结果和公式重算不得冒充原文。

### 3.5 多态 Anchor 与解析性

```text
PolymorphicAnchor:
  anchor_type: text_span | code_symbol | tabular_cell | json_path | image_region
  source_id, doc_hash, snapshot_ref
  selector: format_specific_selector
  payload_hash: sha256
  payload_encoding: utf8_exact | canonical_source_payload
  quote: str | null                  # 有逐字文本时保留；不是所有载荷都用文本 quote
  context_refs: AnchorRef[]          # 表头/单位/上下文；参与命题所需语义
```

文本适配器保留既有 `doc_id / section / span / quote`；代码 selector 包含文件、符号和 byte span；表格 selector 是 `CellRef[]`。共同要求是：在所引用的不可变 `doc_hash` 下精确解析载荷及上下文，验证 `payload_hash`，不得回退到“最新文件里附近同名对象”。UTF-8 span 以原始字节半开区间定位，行号仅作展示；表格不能伪造不存在的字符 span。

`resolve()` 返回 `valid / missing_snapshot / selector_missing / payload_mismatch / ambiguous`，结果须包含所选 binding 的 `turn_id` 与 `doc_hash` 以便审计追溯。选择算法为先按 `doc_hash` 过滤再在匹配集合内按 `turn_id` 取最新的两步策略：

```text
resolve(claim_ref, query_context):
    bindings = all_source_bindings(claim_ref)
    if query_context specifies (turn_id, doc_hash):
        match = exact_match(bindings, turn_id, doc_hash)
        return valid(match) | selector_missing | payload_mismatch
    if query_context specifies doc_hash only:
        subset = filter(bindings, doc_hash)
        return valid(latest_by_turn_id(subset)) | missing_snapshot
    if query_context specifies turn_id only:
        subset = filter(bindings, turn_id)
        if len(subset) > 1: return ambiguous    # 同 turn_id 多 binding
        return valid(subset[0]) | missing_snapshot
    # 都不指定
    return ambiguous                             # 查询方须显式约束
```

无匹配 binding 时返回 `missing_snapshot`，不静默回退到旧版本。只有 valid 能通过锚点校验，其他情况产生 `anchor_unresolvable` 缺口。JSON path 与图像区域未实现的 resolver 不得输出 valid。

原 claim 的 anchor 永不重写。同一事实在新快照中保持不变时，可以追加 `SourceBinding(claim_ref, new_doc_hash, new_anchor, turn_id)`；旧 claim 仍保留旧 anchor。新绑定不等于新证据来源或独立佐证，必须作为与 claim 同次校验的追加记录；引用展示具体选用的版本绑定，不能无声重锚定。

### 3.6 Scope 注册表：范围而非证据强弱等级

```text
ScopeRef:
  scope_id: str
  scope_registry_version: str
  target_refs: str[]                 # 符号/单元格/输入实例等
  context_hash: sha256

ScopeDefinition:
  format, predicate_family, allowed_predicates
  required_context, verification_methods
  entails_scope_ids: str[]           # 经规则登记的蕴含，不靠数值等级
```

证明范围分成观测、结构约束、实例计算、领域语义四类，但它们不是由低到高的强度排序。`type_validity` 不蕴含行为正确，`formula_evaluation` 不蕴含财务正确，单元格存在不蕴含整表完整。跨格式 scope 只有明确的同谓词适配规则才可比较；未知或不可比较必须 fail-closed。

| 格式 | scope_id | 能支持的命题 | 不能据此推出 |
|---|---|---|---|
| 文本 | textual_assertion | 文档明确陈述了某内容 | 内容现实为真 |
| 代码 | syntactic_existence | 指定快照中的声明/语法节点存在 | 类型通过、目标解析、运行行为 |
| 代码 | type_validity | 固定工具和项目上下文下类型检查通过 | 完整运行正确性 |
| 代码 | import_relation / call_relation | 导入目标/静态调用目标在固定上下文被解析 | 动态派发或实际运行一定调用 |
| 代码 | execution_observation | 固定测试输入与环境下记录的观测 | 所有输入上的 behavioral_correctness |
| 表格 | cell_value | 文件指定单元格存储该载荷 | 业务正确、未声明的单位或范围 |
| 表格 | table_structure | 明确的行列、表头与区域绑定 | 整表业务语义已验证 |
| 表格 | cell_type_validity | 声明的类型/locale 规则校验通过 | 数值真实、公式结果正确 |
| 表格 | formula_expression / formula_reference | 文件中公式文本/可解析静态依赖存在 | 缓存新鲜、复算通过 |
| 表格 | formula_evaluation | 固定引擎、输入与规则下算得该结果 | observed evidence、业务正确 |
| 表格 | business_rule_validity | 明确业务规则在绑定输入下通过 | 规则本身正确或业务总体正确 |

测试/计算日志若作为文档重新提交，只能支持“该日志记录了该结果”；不能借重新入库把原计算升级为无条件事实。领域规则需要文件依据；若使用世界知识条目，须显式绑定 `world_ref` 并遵守 K71 的外部前提档位封顶。

### 3.7 核验记录与回答资格

```text
VerificationRecord:
  target_claim_ref, source_refs
  operator: rule:parser | rule:compiler | rule:formula_engine | human:reviewer
  checked_scope: ScopeRef
  toolchain_fingerprint, input_context_hash
  result: pass | fail | unknown
  grounds_ref, turn_id, base_view_version
```

核验 pass 只覆盖 `checked_scope`；unknown 不得按 pass 处理。AST parse pass 不能写成 type check pass，LSP 启发式解析不能写成编译器证明。对原始声明 existence 的核验可以形成 verified 投影，但不额外授予其他 scope。

`scope_check(evidence, required_predicate, context)` 在完整支持证明的每个必需前提上执行：目标、时间、单位、条件和 scope 必须相容；结果为 `compatible / insufficient / incomparable / unknown`。只有 compatible 可作为该前提的直接支持；其余输出 `evidence_scope_insufficient` 或 `evidence_scope_unknown` 缺口，不因高检索分数绕过。直接引文也执行 scope 检查；L3 未编译时仍可回答“源文件记载 X”，不能回答未获证明的派生结论。

原六档 `grade`、`availability` 与 AND/OR 聚合规则保持不变，不新增档位。范围不足使对应支持路径不可用，返回缺口并按既有规则重算；不写回 claim.status/confidence。含 external_premise 的路径继续受世界知识封顶，不得判 closed。

## 代码实例

### 4.1 CodeAdapter 与 CodeExtension

代码实例的双通道工具、语言支持与评测细节见 `code_intake_spec`。公共字段继承 §3，不再单独定义 CodeClaim 的证据资格。

```text
CodeExtension:
  language, code_kind, repository_id, symbol_id
  symbol_hashes: { sig_hash, body_hash | null }
  dependency_context_hash: sha256
  byte_span: [start, end]
  line_range: [first, last]
```

fast 通道只抽取 AST 直接可见的声明、导入文本和调用表达式；直接看见调用名称不等于确认被调目标。deep 通道在冻结 LSP/依赖上下文中补强目标、类型与关系；补强以新记录或新 claim 追加，不改 fast 的历史产物。成功工具解析也必须说明实际检查的 scope。

### 4.2 符号身份、去重与两类变化

同一 `lineage_id + layer + symbol_id + claim_kind` 内比较对应事实内容和 `sig_hash`；跨符号同签名不能去重。同一签名声明不因函数体变化产生冗余 supersedes；新快照可追加 SourceBinding，但 body 载荷或 behavior 命题的变化另行处理。签名 hash 不能替代所有 code_kind 的事实 hash，常量值、导入目标等各自纳入内容比较。

签名变更沿静态结构依赖反向传播“需要重新核查”，不是证明调用方有错。body-only 变化首先影响读取该 body 的推理步及显式 behavior/值依赖，然后按 K44 论证链传播；不沿所有 import/call 边泛滥。没有完备行为依赖图时输出 `behavior_dependency_incomplete`，不能声称局部影响已穷尽。边需记录 `impact_kind=structure|behavior|value` 与目标解析状态。

代码-文档冲突必须确认同实体、同谓词、可比条件及互斥内容。文档描述参数数目与代码签名不同可登记冲突；文档说“线程安全”而只抽出函数签名，应输出行为证据缺口，不把它误报为代码反驳了文档。

## 表格实例

### 5.1 格式范围与处理单元

首期设计覆盖 XLSX（包括读取 XLSM 的数据、绝不执行宏）及 CSV/TSV；旧 XLS、加密工作簿、外部数据连接、图表语义、透视表自动刷新和宏执行不在首期能力范围内。CSV 方言、编码、header rows、locale 与列类型必须由配置或唯一规则确定，不能静默猜测；CSV 文本以 `=` 开头不自动当公式，也不执行。

工作簿按工作表和明确 table region 分单元；保留隐藏工作表/行/列标记，不能因为 UI 隐藏而把它们当不存在。默认抽取全部声明区域，筛选可见行需要显式策略且写入 manifest；不同筛选策略不能共用去重或评测上下文。

### 5.2 tabular_cell Anchor 与 CellRef

```text
TabularSelector:
  sheet_id: str                      # 当前快照中的确定性标识
  sheet_name: str                    # 展示；不作为唯一跨版本身份
  table_id: str
  region: str                        # A1:E20 或 CSV 行列区间
  cells: CellRef[]

CellRef:
  row_index: int                     # 1-based；绑定 doc_hash
  col_index: int                     # 1-based；绑定 doc_hash
  address: str                       # XLSX A1；CSV rNcM
  role: entity | predicate | value | condition | header | unit | formula | cached_value
  column_id: str                     # 快照内唯一；重复列名也不冲突
  col_name: str | null                # 展示别名，不是身份键
  header_refs: AnchorRef[]
  merge_master: str | null
  payload_hash: sha256
```

锚点必须覆盖该命题所用的所有单元格与必需上下文。多级表头记录完整 header path 及其单元格；重复列名使用不同 column_id，不能按名称合并。“收入”列如果上层表头区分“2025”“2026”，只引用底层表头不够。

合并单元格只在主格存储观测；其他覆盖格记录 merge relation，不能复制出多份独立 evidence。表头填充或 row span 解释可以作为结构绑定规则记录，但不伪造原单元格值。PDF/OCR 表格必须继承宿主页和区域锚点及解析退化标记，不能假装原生 XLSX 的精确坐标；本首期不实现该适配器。

行列坐标只在指定 doc_hash 内有效。跨版本行重排、列插入、sheet rename 都不能直接沿旧坐标找新事实。若没有稳定身份声明，就只比较版本内的事实与绑定，并登记对应关系未知。

### 5.3 RowClaim：行级命题，单元格级证据

RowClaim 是一行中同一实体和条件下的一条可比较命题，不是任意整行拼接。宽表可按谓词拆成多个 RowClaim；每条保留实体格、值格、条件格、表头和单位的 CellRef。聚合整行表示仅用于检索，不作为未经拆分的事实原子。

```text
TabularExtension:
  sheet_id, table_id
  row_identity: {
    mode: snapshot_coordinate | declared_key
    key_columns: str[]
    key_value: str | null
    key_validation_ref: str | null
  }
  subject_ref: str
  predicate_ref: str
  value_refs: AnchorRef[]
  condition_refs: AnchorRef[]
  unit_refs: AnchorRef[]
  observed_payload: str              # 源载荷无损序列化
  typed_value: object | null         # 派生解释，带规则；不替代源载荷
  type_interpretation_ref: str | null
  row_hash, schema_hash, formula_hash | null
```

`declared_key` 必须由配置/文件 schema 显式声明，并验证非空、唯一、类型稳定。主键重复或缺失时退为 snapshot_coordinate 并输出 `row_identity_ambiguous`，不静默按整行内容猜唯一实体。跨工作簿匹配另需 lineage 映射，不能因主键文本相同而自动认定同一业务对象。

`content` 保存 participating source payload 的规范无损编码；`normalized_content` 可以是“项目=Alpha；2026收入（万元）=100”，但它不代替原文。如果主体、单位或日期是推断出来而非有源绑定，该解释应另建 inferred 产物，不把原 RowClaim 提升为确定事实。

### 5.4 值、类型、日期与单位

```text
CellPayload:
  raw_value, raw_type                # 原始存储载荷
  display_value: str | null          # 派生显示文本，注明格式规则
  typed_value: object | null         # 派生类型解释
  value_state: present | blank | empty_string | missing | error
  number_format, locale, date_system
  formula_text: str | null
  cached_value: object | null
  cache_provenance: str | null
```

blank、empty_string、missing、0 与 error 必须区分；缺失不能静默归零，公式返回空字符串不能视为从未填值。单元格错误值作为源观测保留，并阻断依赖计算。数值 payload 与显示四舍五入结果分别保存，比较时不能用“显示相同”推断原值相同。

1900/1904 日期系统、序列日兼容规则、时区（若源给出）、千分位和小数分隔符写入冻结配置。`03/04/2026` 等存在 locale 歧义时不得猜测。百分比、货币、万元/元、科学计数和有效位数保留来源；单位换算是 computed reasoning，若规则来自 world 注册表须显式 world_ref，不可由模型隐式填单位。

### 5.5 公式文本、缓存与复算三轨

公式单元格至少区分“文件写了公式 F”“文件保存了缓存值 V”“在引擎 E 和输入 I 下算得 R”。前两者是不同的源观测 claim：formula_expression 与缓存 cell_value；缓存只能支持“文件缓存为 V”，不能默认支持当前公式值或业务值。第三者为 computed 结论，`content_type=inferred`，必须以 reasoning_step 和前提链参与回答。

```text
FormulaReplay:
  formula_anchor, engine_id, engine_version
  function_allowlist_hash, config_hash
  input_bindings: {anchor_ref, doc_hash, typed_interpretation_ref}[]
  dependency_graph_hash
  result: value | error | unknown
  result_hash, replay_log_ref
  deterministic: bool
```

解析依赖与求值分开：formula_reference 只说明引用存在；成功求值也只说明在给定引擎下执行成功。external links 必须经显式导入形成固定快照；未导入时输出缺口。volatile 函数、循环引用、迭代计算、UDF、宏、自定义外部函数和不支持函数在首期阻断相关计算；不能退回旧缓存冒充成功。空值算术、错误传播、舍入规则和引擎差异在支持白名单内明确定义；未覆盖时返回 unknown。

### 5.6 公式依赖与增量变化

表格依赖图在结构上与代码依赖图同用 `dependent → prerequisite` 方向，但边保留 format、impact_kind、formula anchor 和解析状态，不能把 formula_reference 边混成 calls。范围引用记录区域及展开规则；依赖无法精确展开时标 incomplete，不声称闭包完整。

| 变更 | 直接影响 | 传播规则 |
|---|---|---|
| row_hash 变化 | 对应值/条件命题 | 沿 value/formula 和论证依赖传播 |
| schema_hash 变化 | 使用该表头、列类型、单位或表结构的 claim | 重新解析相关区域；禁止沿旧列号对应 |
| formula_hash 变化 | 公式表达式及其计算结果 | 沿反向 formula/value 依赖传播 |
| 仅格式变化 | display 派生表示 | 若涉及单位、百分比或日期解释，仍属于语义上下文变化 |
| 行排序/列插入 | 坐标与来源绑定 | 主键验证后追加新绑定；否则对应未知，不能静默迁移 |

源事实 supersedes 需同身份、同谓词、同条件、明确版本承继；schema 不兼容或身份未知时登记冲突/映射缺口，不随便替换历史。公式结果更新创建新的 computed 结论和推理步，不能改写历史结果。

### 5.7 端到端例子

工作表 Sales 中 A1 为“项目”，B1 为“收入（万元）”，A2 为 Alpha，B2 为 100，B3 公式为 `=SUM(B2:B2)`，缓存为 90。收入 RowClaim 引用 A2、B2、A1、B1，scope=cell_value，只能说明文件记载 Alpha 收入为 100 万元；不证明收入真实。

公式 claim 引用 B3 的公式载荷与 B2 依赖，缓存 claim 单独说明“文件保存的缓存是 90”。在受支持的 SUM 引擎下复算得到 100 时，产生 computed 结论，premises 展开 B2、公式文本、类型解释与引擎规则。90 与 100 的不一致登记 `cache_recompute_mismatch` 并进入 review_queue，不能覆盖缓存或把复算结果标为 observed。若缺少引擎规则或依赖不能解析，只输出计算缺口，不宣称公式错误。

## 统一增量、冲突与提交规则

### 6.1 变化模型与依赖投影

```text
ChangeSet:
  lineage_id, old_source_refs, new_source_refs
  changes: { identity, kind, old_hash, new_hash, affected_context }[]

DependencyEdge:
  dependent_ref, prerequisite_ref
  format, relation_kind
  impact_kind: structure | behavior | value | interpretation
  resolution: exact | heuristic | unresolved
  source_anchor_ref, context_hash
```

通用算法先按格式判定 ChangeSet，再按 edge impact_kind 选择直接受影响对象，最后依 K44 扩展到论证图。输出仅追加 `affected_by_upstream_change` 治理记录和 review_queue，形成 view-bound stale 投影；不改 claim.status/confidence/grade，不自动创建替换事实。依赖图 incomplete 时须同时报告 unknown affected region，不能用空闭包伪装无影响。

### 6.2 同源去重与跨格式对齐

精确去重键包含 layer、lineage、source identity、claim_kind、命题内容及必要上下文；格式专有 hash 是加速器，不代替完整相等判定。代码和文档、表格和文档之间只登记 `cross_modality_equiv` 候选或对齐边，不合并源 claim、锚点、权限或版本。两种格式表达同一来源信息不算独立佐证；任何候选边不能直接当作已证实的 supports。

实体重合只触发比较候选。正式冲突要求同实体、同谓词、同时间/条件/单位及互斥值；未知口径返回 comparability gap。跨格式冲突登记 `cross_modality_conflict`、`pending_review` 和双方证据，不由 LLM/格式优先级自动选边。overlay 可登记与 base 的冲突，但不能 supersede/失效化 base；依赖投影和重建须先过滤可见性。

### 6.3 Turn 原子性与失败隔离

一次 commit 可以映射成一次 Code Turn，但不是强制规则；一次显式提交的输入 manifest 才是原子边界。文档、代码、表格可以同批提交，不能把同一业务更新拆成不可审计的半版本。

`strict` 策略下任一 requested unit 失败即不提交；`partial_with_gaps` 在 Sandbox 中冻结成功集合、失败集合及其依赖缺口，整体发布该清单及全部通过校验的产物。成功集合中依赖失败单元的推导以 `gap_dependency_on_failed_unit` 标记发布，附明确的前提缺口和受影响路径，不作为完整结论使用但不阻断发布；此做法与 append-only 原则（K2/K21）一致——已成功产出的 claim 不因同 Turn 内其他单元的失败而被扣留。解析失败不删除历史 claim，但当前视图必须显示该来源更新失败、旧绑定仍属旧 doc_hash。不得把历史 claim 标成已在新快照重验，不得将 partial Turn 宣称 full coverage。`release_manifest` 须显式列出 `accepted_units`、`failed_units` 和 `gaps: [{claim_ref, reason, missing_prerequisite}]`。

`gap_dependency_on_failed_unit` 的下游消费区分两种情况：(a) claim 的全部必需前提均在成功集合中满足，仅可选支持路径涉及失败单元——正常发布，gap 仅标注该路径完整性受限，claim 可作为直接 evidence 使用；(b) claim 的必需前提涉及失败单元——发布但标记为 `incomplete_support`，回答生成中不可作为直接支持，只可作为引文或核查提示。修复 Turn 成功后，带 gap 标记的 claim 由 Recompile Detector（routing_controller_spec §4.10）自动触发增量重检测，不需要额外 Turn 升级；重检测通过后 gap 标记自然消除，旧治理记录保留以维持审计链。gap 粒度为每个受影响的 claim-prerequisite 对一条。

只有 Sandbox 校验完成、accepted units 的 L0–L6 必要产物及治理记录完整、提交清单与视图切换原子完成后，intake 才变为 compiled。L0/L1 完成只意味着候选形成，不是知识已发布；被 Gate 禁用的层明确 not_compiled，不要求伪造高层产物。源事实不存在、明确删除、解析失败是三个不同事件：未解析不能当作不存在或撤回。

恢复 compiling Turn 时丢弃未提交中间态；sandbox_ready 按固定源哈希和清单验证后整体提交或不提交。恢复不回填/修改历史锚点，索引由目标版本及冻结配置重建，不重新调用 LLM。

### 6.4 统一检索与资格分离

各格式均用 normalized_content 做语义索引，用原始载荷/锚点做引用。格式通道的分数必须校准到可比区间，或用版本化规则进行 rank fusion；未校准的 embedding 分数、PageRank 与时间值不能直接相加。缺失中心性不能当作格式惩罚，默认规则与配置须登记。

四因子组合（semantic、centrality、evidence relevance、temporal）是可校准的候选排序方案，不是证据强度公式。`evidence relevance` 依查询的 required scope 和投影状态计算，不能因 code/extracted 固定为 1.0；权重不在草案硬编码为生产阈值。排序、衰减不改变 claim/status/grade，结构代码也不自动等同 W1，不增加不衰减特权。

候选排序之后仍须校验完整支持证明、锚点、scope、时间与权限。scope 不足的代码可以作为引文或核查提示，但不能支撑行为断言；缓存值可检索，但不能充当当前公式结果。

## 评测与落地

### 7.1 与 evaluation_spec 的配合

既有 A/B/C 校准类别保持原义（evaluation_spec:§3.2）：A 为 Router/门控参数的直接校准，以人工标注为基准；B 为语义分类与对齐的分歧探测，模型意见仅进入审核队列；C 为不得由 LLM 判定对错的忠实性、锚点、数字、道义及确定性契约校验，由规则与人工抽样负责。插件抽取、scope/资格判定、重放和原子提交属于 C 类纪律，不能借 A/B 标签放宽。

另外设三个互相独立于校准类别的测试组：T1 契约测试覆盖载荷、锚点、scope、去重和重放；T2 对抗测试覆盖歧义表头、误导文档、缓存不一致、未支持函数与伪类型验证；T3 端到端测试覆盖混合输入、版本更新、依赖闭包、失败隔离、恢复与最终回答。每组内部按实际对象适用原 A/B/C 禁用边界，T2/T3 不授权 LLM 充当 oracle。所有指标报告样本数、分母、覆盖率和 unknown 比例；草案目标是待校准设计目标，不宣称已达成。

| 指标 | 口径 |
|---|---|
| Anchor Resolution Rate | valid 且载荷/上下文正确的锚点数 / 全部应可解析锚点数 |
| CellRef Precision / Recall | 正确引用的必要单元格集合与人工 gold 集的 P/R；表头、单位也计入 |
| RowClaim Completeness | 同时覆盖实体、谓词、值及所有必要条件/单位的 gold 命题比例 |
| Scope Compatibility Accuracy / Violation Rate | 判定 compatible/insufficient/incomparable/unknown 的正确率及越界支持比例 |
| Deterministic Replay Agreement | 冻结输入重跑的语义 bundle_hash 完全一致比例 |
| BRP / BRR | 分别报告代码结构、代码行为、表格公式/值依赖的影响集合 P/R |
| Provenance Violation Rate | 将派生值/缓存冒充 observed 或当前计算值的次数 / 相应回答断言数 |
| Atomic Visibility Violations | 故障注入测试中观察到半提交或旧产物伪新鲜的次数；预期为零 |
| Conflict Precision / Recall | 可比跨格式互斥命题的冲突 P/R，并报告口径未知比例 |

**口径统一声明：** 上表 `Anchor Resolution Rate` 为跨规格统一术语——分子（valid 且载荷/上下文正确的锚点数，missing/unknown/解析失败计失败）与分母（全部应可解析锚点数）唯一定义于此；`evaluation_spec:§4.6` 以 `锚点保真率` 为名引用同一指标，仅在该规格附加抽样验证方法（K1/K93 抽样、文本逐字比较 / 非文本格式 resolver 校验）与 ≥ 99% 的目标阈值。CellRef P/R、RowClaim 完整性、Scope Compatibility、Deterministic Replay、BRP/BRR、Provenance Violation、Atomic Visibility、Conflict P/R 同样以本表口径为准，各消费规格只附加测试组织方式，不得重新定义分子分母。

代码保留 ESA、CMCDR、CEUR、SBDA 专项口径，但不能只测召回、不测实体重合导致的误报。类型/数值/单位守恒由规则判分，语义命题与 gold affected set 由人工审核；LLM 不得裁决 gold。

### 7.2 黄金集、版本与故障用例

黄金条目固定原始源 hash、lineage、layer、view_version、registry_version、插件/grammar/toolchain/公式引擎、locale、scope registry、query、gold anchors、required scopes、完整支持链、预期缺口与 affected set。校准与测试按仓库/文档谱系及模板族隔离，不能把同一工作簿的相邻版本分到两边造成泄漏。历史回放禁止读未来 Turn、注册表版本、索引及缓存。

表格必测多级/重复表头、重复主键、重排和列插入、合并/隐藏单元格、blank/空字符串/0/error、日期系统、显示舍入、单位变化、缓存过期、循环/外链/volatile/UDF、不支持函数、解析失败与依赖失败。代码必测同签名不同符号、body-only 行为依赖、项目上下文变化、未解析调用、deep-pass 重跑、文档行为主张的 scope 缺口。混合测试验证同一 Turn 的冲突、权限和原子可见性。

### 7.3 首期边界与验收

首期实现公共包络、多态 resolver、CodeAdapter fast 与 TabularAdapter 原生文件抽取、声明范围校验、显式 SourceBinding 和 strict Turn；deep LSP、partial_with_gaps 与公式求值仅在各自测试集通过后启用。未实现能力必须 not_compiled，不能以设计文档替代运行记录。

### 7.4 并发模型

同一 `target_layer` 同时只允许一个 `compiling` 状态的 Turn（串行化）。base layer 的 Turn 影响所有租户，必须全局排他；overlay Turn 之间因 K75 层隔离可并行 compiling，但各自 Sandbox 独立，提交时按 `manifest_id` 的 FIFO 顺序做冲突重检测（类似 MVCC 乐观并发）。具体规则：(a) 两个 overlay Turn 并行 compiling 不阻断彼此，但后提交者须在 L5 重检测 base 和对方 overlay 的最新已提交视图是否引入新冲突；(b) base Turn 进入 compiling 时拒绝所有其他目标 base 的 pending Turn，排队等待；(c) Sandbox 提交使用 compare-and-swap（CAS）语义——`expected_view_version == current_view_version` 才允许提交，否则重检测（CAS 为跨规格统一术语：`knowledge_store_spec:§4.7` 的提交条件与 `checkpoint_recovery_spec:§3.4` 的 `frozen_parent_and_context_match_current_view` 校验均同此语义，不另立第二套）；(d) `checkpoint_recovery_spec` 的 `take_full_checkpoint()` 须等待所有 compiling Turn 到达一致点（either sandbox_ready 或 discard），不在并发写入中途取快照；(e) **Checkpoint fence（防止 TOCTOU livelock）：** `take_full_checkpoint()` 开始时即设置 barrier，所有后续到达的 Turn 请求（无论 base 或 overlay）均排队等待，不得进入 `compiling` 状态，直到 checkpoint 完成并解除 barrier；这保证 checkpoint 等待一致点的过程是有界的，不会被源源不断的新 Turn 永久推迟；(f) **CAS 重试策略：** overlay Turn CAS 失败后，由版本化配置决定最大重试次数（默认 3，不得由 LLM 或运行时模型改写），每次重试须重新获取 `current_view_version` 并重跑冲突重检测；若达到最大重试次数仍失败，该 Turn 进入 `pending_rebase` 状态——Sandbox 持久保留、`view_version` 不变、不提交，直到后续 Turn 或显式 `rebase_pending()` 调用解决；`pending_rebase` 不阻断其他 overlay Turn，只延迟该 Turn 自身的提交；该状态须记录在 `pending_turns` 审计日志中（`checkpoint_recovery_spec:§3.2.1`）。

### 7.5 插件生命周期与安全信任

**PluginRegistry 结构：**

```text
PluginRegistry:
  plugin_id: str                     # 全局唯一
  plugin_version: semver
  status: registered | active | deprecated | archived
  supported_formats: str[]
  toolchain_fingerprint: sha256       # 二进制/grammar 哈希，不仅是版本号
  config_schema: json_schema
  trust_level: core | verified | community
  deprecation_notice: { reason, deadline_turn_count } | null
```

注册流程：管理员审核 `plugin_id` 与 `toolchain_fingerprint` 后登记为 `active`。版本共存：同一 `plugin_id` 的多个版本可同时 active，Dispatch 按 `plugin_version` 优先选择 manifest 锁定版本。废弃与移除：`active → deprecated`（不再接受新 Turn，保留 resolve 和重放能力）→ `archived`（resolve 返回 `missing_snapshot`，相关 Turn 标 `replay_unavailable`）。新增不变量：插件废弃不改变已有 claim 的 status/anchor（K21 延伸）。

安全信任边界：(a) `core` 插件由项目维护方签名发布，`verified` 经第三方审计，`community` 无签名保证；(b) 插件在容器级沙箱中运行，限制文件系统访问（只读输入快照）、网络访问（禁止）和 CPU/内存配额；(c) overlay 不得向 base 注入插件——base 的 `plugin_registry_version` 独立于 overlay 注册表，base Turn 只使用 `core` 或 `verified` 级别插件；(d) LSP/compiler 沙箱检测到项目配置试图执行 `build.rs`、`go generate` 等代码时，输出 `plugin_sandbox_violation` 诊断并中止该单元。

### 7.6 规格版本迁移

Claim 和 ExtractionBundle 须包含 `schema_version` 字段（当前值 `3.15`）。`CheckpointState` 须包含 `spec_version`。迁移规则：(a) 新增必填字段时，历史 claim 按默认值投影（如 `content_format=text`），LayerNorm 不因缺失新字段失败；(b) 删除或重命名字段时，旧 claim 在视图中继续按旧 schema 投影，直到显式迁移 Turn 完成；(c) 迁移 Turn（`migration_turn`）是特殊 Turn 类型，`source_snapshots` 为空，`extraction_config_hash` 指向迁移脚本哈希，产物是对历史 claim 的批量 schema 补齐；(d) 迁移不改变 claim 的 `content`、`anchor` 或 `status`——仅补齐新字段和派生索引（K21 延伸）；(e) 黄金测试集按 `schema_version` 隔离，跨版本评测须显式声明兼容性映射。

验收需同时满足 K92 的冻结输入可重放、K93 的精确锚点解析、K94 的 scope/provenance 不越界，以及 K36/K85 的原子提交。新增格式只需登记插件、selector/resolver、claim extension、scope、diff/dependency 策略与黄金测试，不得复制一套状态机或另开证据特权。

## 不变式引用

| 编号 | 本规格落点；定义以主文档 §10 为准 |
|---|---|
| K1 / K5 / K23 | §3.5、§5.2–§5.4：多态载荷保真、上下文完整、退化不得产出 verbatim |
| K21 / K35 / K90 | §3.5、§4.2、§6.2：谱系内去重，历史锚点不改，追加来源绑定 |
| K36 / K67 / K85 | §6.3：候选与发布隔离，accepted units 的原子提交 |
| K40 / K41 / K89 | §6.2：跨格式冲突可比性与不自动选边 |
| K42 / K50 / K68 | §3.4、§3.7：抽取与核验分离、完整支持证明 |
| K44 / K63 / K64 / K91 | §4.2、§5.6、§6.1：按影响类型的闭包，只标受影响 |
| K48 / K49 | §3.1、§3.3：插件不调用 LLM，已有白名单不扩张 |
| K69–K73 | §3.6、§5.4：世界引用显式、外部前提封顶 |
| K74–K78 | §6.2：层隔离与覆盖层不改写基座 |
| K79–K82 | §6.4：索引可重建、不改变资格与档位 |
| K87 / K88 | §3.3、§3.7、§4.1：代码工具确定性与编译器证明边界 |
| K92 | §3.2–§3.3、§7.2：统一非文本抽取的冻结输入与重放 |
| K93 | §3.5、§5.2：多态锚点精确解析与追加绑定 |
| K94 | §3.6–§3.7、§5.5：格式 scope 与 observed/computed 资格隔离 |

## 未来扩展预留说明

本草案以代码和表格两种结构差异极大的格式族验证了公共摄入框架的抽象能力。`PolymorphicAnchor` 的 `anchor_type` 已预留 `json_path` 和 `image_region`，`content_format` 已包含 `structured` 和 `image`。这些预留接口表明框架不排斥新格式，但本版本不宣称已实现其完整抽取、解析或评测设计。

新增格式实例须满足以下扩展契约，不需要改动公共包络、重建状态机或另开证据特权（§7.3 验收条件）：

- 登记独立的 `plugin_id`、`plugin_version`、`supported_formats` 与 `toolchain_fingerprint`；冻结输入下语义产物与 `bundle_hash` 可重放（K87/K92）。
- 定义格式专有的 `selector` 类型与 `resolve()` 实现；未实现的 resolver 不得输出 `valid`（§3.5）。
- 登记格式专有的 `claim_kind` 取值与对应的 `scope_id`；scope 以明确蕴含和目标上下文判断，不是强度线性排序（§3.6）。
- 定义 `diff()` 与 `DependencyEdge` 在该格式下的 `impact_kind` 语义与直接影响选择规则（§6.1）。
- 提供黄金测试集，覆盖载荷、锚点、scope、去重、重放、冲突与原子可见性（§7.1–7.2）。
- 不引入新的 LLM 调用点、Gate 维度、Path 或 L 层；非文本插件禁止调用 LLM（§3.1、§3.3）。

JSON/YAML/XML 是自然候选的下一类结构化格式。它们之间的差异大于代码与表格之间的差异：JSON 是无 schema 的嵌套键值、XML 可以有 schema/DTD/XPath/XSLT、YAML 有锚点引用和合并键。合格的首期设计至少需要定义 `json_pointer` 和 `xpath` 两套 selector、处理命名空间、区分"节点存在"与"节点值"两种 scope、处理 YAML 的多文档流与锚点解引用。这些设计需要在公共框架经过首批适配器（CodeAdapter fast + TabularAdapter XLSX/CSV）实现验证后再进行，以确保扩展基于生产数据而非纯草案推测。

图像格式需要 OCR 或视觉模型作为底层解析器，其确定性重放边界和 scope 定义与代码/表格有本质不同；预留 `image_region` 接口，但首期不设计该适配器。PDF/OCR 表格同样继承宿主页锚点和解析退化标记，不伪造原生坐标精度（§5.2）。

现有预留接口与扩展契约确保：未来新增格式实例时，只需登记插件、selector/resolver、claim extension、scope 和黄金测试，公共 SourceSnapshot、IntakeManifest、IntakeClaim、ExtractionBundle、ScopeRef、VerificationRecord 和 Turn 原子提交规则保持不变。

## 版本与变更

| 版本 | 日期 | 变更 |
|---|---|---|
| v3.15.0-draft | 2026-12-18 | 初始草案：统一 L0 Dispatch / Extractor 契约、多态 Anchor、Claim 包络、scope 偏序与核验隔离；代码和表格实例；RowClaim 与 CellRef；公式三轨、增量依赖、跨格式冲突、原子 Turn、检索与评测；引用 K92–K94。统一包络纠正原代码草案的 modality 复用、extracted=verified、C6 工具归属和 L4.5 新层歧义。 |
| v3.15.1-draft | 2026-12-18 | 审查修复 P1：§6.3 partial_with_gaps 改为发布成功产物并标记 `gap_dependency_on_failed_unit`，与 append-only（K2/K21）对齐，不再阻断依赖失败单元的推导发布；§3.5 `resolve()` 增加多 SourceBinding 默认选择策略（最新 `turn_id` + `doc_hash` 匹配），结果须含 binding 版本信息；`release_manifest` 须显式列出 gaps。 |
| v3.16.0-draft | 2026-12-18 | 架构再审修复（12 项 P1 + 2 项 P2）：§3.5 resolve() 补充完整决策树（doc_hash 先过滤→turn_id 取最新→都不指定返回 ambiguous）；§6.3 gap 消费规则区分必需前提 vs 可选路径，定义修复 Turn 升级机制；§7.4 新增并发模型（base 串行化、overlay 乐观并发 + CAS）；§7.5 新增 PluginRegistry 结构、插件生命周期（active→deprecated→archived）与安全信任边界（core/verified/community 分级、容器级沙箱）；§7.6 新增规格版本迁移策略（schema_version、migration_turn、默认值投影）；knowledge_store_spec §4.7 同步 partial_with_gaps 语义；argument_graph_spec §4.5 assess() 补 scope_check 步骤；dag_retrieval_spec §3.2 embedding 输入明确为 normalized_content。 |
| v3.16.1-draft | 2026-12-18 | 一行级修复 P1-07：§6.3 中 Recompile Detector 引用由失效的 `§2.5` 改为 `routing_controller_spec §4.10`。 |
| v3.16.2-draft | 2026-12-18 | 段落级修复 P1-11：§7.4(c) 标注 CAS 为跨规格统一术语，并声明 `knowledge_store_spec:§4.7` 提交条件与 `checkpoint_recovery_spec:§3.4` 校验同义。 |
| v3.16.3-draft | 2026-12-18 | 段落级修复 P1-12：§7.1 声明 `Anchor Resolution Rate` 为跨规格统一术语，`evaluation_spec:§4.6` 的 `锚点保真率` 为同一指标的别名引用；消费规格只附加抽样方法与目标阈值，不得重定义分子分母。 |
| v3.16.4-draft | 2026-12-18 | 段落级修复 P1-17/18：§7.4 新增 (e) checkpoint fence（`take_full_checkpoint()` 开始时设 barrier，后续 Turn 排队，防止 TOCTOU livelock）与 (f) CAS 重试策略（最大重试次数版本化配置，超限进入 `pending_rebase` 状态）。 |


