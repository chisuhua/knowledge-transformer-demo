# 代码摄入与静态分析规格（草案）

状态：附属规格（草案；统一摄入框架的代码实例）
核心架构：《knowledge_transformer_architecture_v3.md》
当前版本：v3.16.0-draft

## 范围

本规格是 `structured_intake_spec` 的代码实例，保留 L0-SA-fast / L0-SA-deep、符号身份与哈希、代码依赖影响分析、跨格式一致性、检索接入与代码评估集的具体设计。公共 SourceSnapshot、Extractor、Claim 包络、PolymorphicAnchor、ScopeRef、核验记录和 Turn 原子提交以 `structured_intake_spec:§3` / `structured_intake_spec:§6` 为准，本规格不再复制其权威定义。

代码是普通的被编译文档来源，不因静态分析自动进入世界知识 W1、获得更强证据资格或免于检索衰减。L0-SA 是 L0 的确定性子通道，不增加 L 层、Gate、Path 或 C1–C12 调用点。旧称 L4.5 的 blast-radius 改为 L5 内部 dependency-impact 子步骤。C6 是 LLM 深度冲突分析，不是确定性工具的白名单编号。与主文档冲突时以主文档为准。

## 依赖

主文档 §0.5、§3.4、§4–§6、§7.6、§7.8、§9、§10（K87–K94）；`structured_intake_spec` 定义公共框架，`knowledge_store_spec` 定义存储，`argument_graph_spec` 定义 evidence 与支持链，`evaluation_spec` 定义评测，`dag_retrieval_spec` 定义索引，`multi_tenant_spec` 定义层隔离。

## 核心定义

### 3.1 §0.5 分层维度适配

| 维度 | 代码实例取值 | 约束 |
|---|---|---|
| content_format | code | 格式，不是来源权威或世界知识 source_domain |
| claim_kind | code_declaration / code_relation / code_behavior | 不占用 modality |
| modality | assertion；若源含道义则按既有规则 | 继续与 obligation / permission / prohibition 分轨 |
| content_type / provenance | 原始声明 verbatim / observed；解释 inferred / inferred | 规范化摘要、行为解释不得冒充 verbatim |
| extraction_confidence | extracted / heuristic / ambiguous | 确定性程度，不决定 status |
| evidence_scope | syntactic_existence / type_validity / import_relation / call_relation 等注册范围 | 未实际核验的范围不得因工具名自动获得 |

代码声明初始为 asserted。独立确定性核验或人工审核通过后，在治理记录中追加具体 checked_scope 并投影 verified；不改初始记录。有效 observed/verbatim/asserted 也可按 K68 作为源声明 evidence，但只能支持其实际范围。

### 3.2 CodeClaim 与代码扩展

```text
CodeClaim extends IntakeClaim:
  content_format: code
  claim_kind: code_declaration | code_relation | code_behavior
  anchor.anchor_type: code_symbol       # inferred 产物可无直接 anchor，必须有 premises
  extension:
    language: str
    code_kind: function_sig | type_def | interface_def | const | import | call_rel | inherit_rel
    repository_id: str
    symbol_id: str
    symbol_hashes: { sig_hash, body_hash | null }
    dependency_context_hash: sha256
    byte_span: [start, end]             # 原始 UTF-8 byte 半开区间
    line_range: [first, last]           # 仅展示
```

符号 ID 使用稳定的仓库/模块/限定名方案（可兼容 SCIP）；不能保证跨版本唯一对应时标 `symbol_identity_ambiguous`。符号签名哈希包含声明标识、参数及返回/类型等；body_hash 覆盖函数体，常量值与导入目标另纳入对应事实 hash。哈希算法、AST 规范化和注释处理固定版本，配置变更不是源码变更。

**动态语言降级策略：** 对 Python、JavaScript/TypeScript、Ruby 等缺乏静态符号表的语言，`symbol_id` 以文件路径 + 词法作用域路径作为 fallback（如 `src/utils.py::class Foo::method bar`）。当 monkey-patch、动态 `import()` 或运行时 `sys.path` 变化导致同一物理符号在不同分析上下文中产生不同 symbol_id 时，标 `symbol_identity_ambiguous` 并在 blast-radius 中采取保守策略：(a) 去重仅在 `symbol_identity_ambiguous=false` 时执行同符号比较；(b) blast-radius 对 `symbol_identity_ambiguous` 符号同时沿文件内词法作用域和跨文件 import 两个方向传播影响，并追加 `identity_ambiguous_blast_widened` 缺口；(c) 跨语言调用（FFI/gRPC/REST 接口）的符号身份映射作为未来扩展预留，首期标 `cross_language_unmapped`。`body_hash` 为 null 的 code_kind 完整清单：`interface_def`、`type_def`（无函数体的纯声明）、`import`、`inherit_rel`。

### 3.3 原文与规范化检索表示

`content` 与 anchor.quote 保留实际源声明文本，byte span 能精确回溯；`normalized_content` 是独立的确定性检索表示。例如原文 `func ProcessQueue(ctx context.Context, cfg QueueConfig) error` 可规范为 `ProcessQueue: accepts context.Context and QueueConfig, returns error`，但摘要不能标为原文逐字摘录。

```text
normalize_code_claim(kind, node):
    if kind == function_sig:
        return render_signature_template(node.name, node.params, node.return_type)
    if kind == type_def:
        return render_type_template(node.name, node.fields)
    if kind == import:
        return render_import_template(node.literal_path)
    return deterministic_source_summary(node)
```

模板输出只描述源中可见结构，不能把函数名解释成业务行为。未知类型不猜测，原始标识和值完整保留。语义 embedding 只读取 normalized_content，citation 仍引用真实载荷与具体来源版本绑定。

### 3.4 编译器核验与证明范围

AST parse 只能确认该节点在快照中可解析，不能宣称 type check pass。type_validity 必须有固定 compiler、项目依赖、编译选项和成功日志；import_relation / call_relation 必须有目标解析记录。LSP 使用显式假设时标 heuristic，动态派发无法唯一解析时标 ambiguous。

```text
accept_declaration(candidate):
    assert resolve(candidate.anchor).valid
    claim = L1_accept(candidate, initial_status=asserted)
    if independent_check_passed(claim, scope=syntactic_existence):
        append_verification(claim, operator=rule:parser, checked_scope=syntactic_existence)
    return claim
```

rule:compiler 是非 LLM 确定性核验操作者，不是 C6 子调用。每个 scope 需要对应独立核验结果；unknown 不能当 pass。编译器核验不得支持 behavioral_correctness。测试日志只证明指定输入、环境与记录下的观测，不能推广为所有输入上的正确性。`assess()` 和直接答案都按 `structured_intake_spec:§3.7` 检查 required scope。

## L0-SA 双通道与 Turn

### 4.1 L0-SA-fast（必选）

fast 使用固定 Tree-sitter grammar 或同等确定性 AST parser，输出声明、导入文本和源中可见关系候选。支持语言按实际安装 grammar 登记，不把“推荐 ≥25 种”当作已实现能力或延迟保证。

```text
l0_sa_fast(snapshot, frozen_config):
    ast, diagnostics = parse(snapshot.bytes, frozen_config.grammar)
    candidates = []
    for node in stable_source_order(ast):
        if node.is_declaration:
            candidates.append(source_candidate(node, scope=syntactic_existence))
        if node.is_import:
            candidates.append(import_literal_candidate(node))
        if node.is_call:
            candidates.append(call_expression_candidate(node,
                target_resolution=resolve_static_local_target_or_unknown(node)))
    return bundle(candidates, diagnostics, replay_manifest=frozen_config)
```

能看到调用名称不等于能确认被调目标。未解析目标保留候选和诊断，不产生伪精确 calls 边。退化 AST 区域按 K23 禁止产生 verbatim claim；其他完整区域能否提交由 coverage_policy 决定。

### 4.2 L0-SA-deep（可选）

deep 在冻结的 LSP/compiler、项目配置和依赖快照中补强类型与跨文件目标；首次索引、显式 deep_analyze 或明确编排任务可触发。插件不自行创建后台计划、不联网获取未知依赖、不执行项目脚本。跨文件调用精度取决于语言服务器和实际解析状态，不能以“deep”命名保证精确。

```text
l0_sa_deep(fast_bundle, frozen_project_context):
    resolved = resolve_targets_and_types(fast_bundle, frozen_project_context)
    return new_bundle_with_source_bindings_and_checks(resolved)
```

同一未提交 Sandbox 中可整合 fast/deep 候选；已提交的 fast claim 不能原地改 extraction_confidence、scope 或 anchor。deep 成功以新治理核验、新关系 claim 或新 SourceBinding 追加；源码未变但分析配置变化也形成独立 Turn，并记录 analysis_context_changed。

**fast/deep 冲突解决协议：** 当 deep 发现 fast 的 AST 级产物在语义层面不正确时（如 Cgo 宏展开后的真实签名与 AST 所见不同、type alias 解析后的实际类型与字面声明不一致），处理规则如下：(a) fast claim 不可原地修改（append-only 纪律）；(b) deep 创建一条新的 `content_type=verified` claim，`scope` 覆盖 deep 实际检查的范围（如 `type_validity`），并在治理记录中追加 `deep_contradicts_fast` 标记与具体矛盾说明；(c) L5 冲突检测将两条 claim 登记为 `cross_pass_conflict`，进入 `review_queue`；(d) 检索和回答时，deep verified claim 的 `extraction_confidence` 高于 fast 的 `extracted`，在 scope 兼容的前提下优先作为支持证据，但不自动作废 fast claim——最终裁决由人工审核完成。

### 4.3 Code Turn 生命周期

一次 git commit 可映射成一个 Code Turn；非 git 项目、工作树快照或混合输入以显式 manifest 为边界。manifest 固定 source hashes、layer、lineage、base_view_version、工具配置与 requested units。

L0 fast/deep 产出候选，L1 做载荷/锚点校验与谱系内去重，L2 做概念对齐，L3 只编译既有确定性关系推理，L4 按原规则条件激活，L5 处理冲突及 dependency-impact，L6 通过 Sandbox 后整体提交并推进 view_version。未编译的层保留 capability/not_compiled，不伪造结果。行为语义候选只能来自已有合法抽取调用点，不在 L3 新增 LLM。

### 4.4 失败隔离与来源新鲜度

strict 下任一 requested file 失败不提交；partial_with_gaps 下冻结 accepted/failed units，在整个 Sandbox 校验通过后一次提交该清单及产物。依赖失败文件的推导以 `gap_dependency_on_failed_unit` 标记发布，附前提缺口和受影响路径，不作为完整结论使用但不阻断发布；此做法与 append-only 原则一致——已成功产出的 claim 不因同 Turn 内其他单元的失败而被扣留。失败不删除历史 claim，也不能将旧 doc_hash 的产物标成新 commit 已重验。`release_manifest` 须显式列出 accepted/failed units 与 gaps。

明确删除、解析失败、目标未解析各自记录不同原因；解析失败不产生 withdrawn 或“符号不存在”。intake.compiled 仅在整个已接受集合完成原子发布后成立，不在 L0/L1 候选阶段成立。

## Blast-radius：L5 内部子步骤

### 5.1 符号级去重与变化分类

只在同一 layer/lineage/symbol_id/claim_kind 内比较同一事实。相同 sig_hash 的同一声明不创建冗余 supersedes；不同符号的相同签名不合并。原声明未变但 doc_hash 变时追加通过验证的 SourceBinding，旧 claim 和 anchor 不改。

签名变化且能确认版本承继时创建新 claim 与 supersedes；身份或条件不明时登记冲突/映射缺口。body-only 不 supersede 未变签名，但 body 事实或直接读取该 body 的推理步需要新版本。

```text
blast_radius(change, graph):
    if change.kind == signature_changed:
        direct = reverse_dependents(change.symbol, impact_kind=structure)
    elif change.kind == body_changed:
        direct = body_readers(change.symbol) + explicit_behavior_dependents(change.symbol)
    else:
        direct = format_specific_dependents(change)
    affected = K44_argument_closure(direct)
    append_affected_records_and_review_items(affected)
    if graph.incomplete:
        append_gap(dependency_incomplete, graph.unknown_region)
```

结构依赖与行为依赖分轨。body-only 的影响可能沿显式行为/值前提链传到调用方，不能武断说”只影响自身”；但也不能沿所有 import/call 结构边全图扩散。签名变化得到的是”需要复核”的集合，不是”这些模块一定有缺陷”。

**`body_readers` 计算可行性：** `body_readers(symbol)` 的输入来源是 L2 对齐和 L3 确定性推理步中显式记录了”读取了该符号函数体”的 provenance 条目。Extractor 在 fast/deep 通道中不追踪 body 读取关系；body 读取的 provenance 在 L2-L3 产生 `impact_kind=behavior` 的 `DependencyEdge` 时同步登记。没有 provenance 条目的符号，`body_readers` 返回空集合并追加 `body_reader_provenance_absent` 缺口。`explicit_behavior_dependents` 通过配置或标注文件（如 `@depends_on_body(Foo)`）显式声明，未在配置中登记的符号不参与此集合。

**blast_radius 分支补全：** (a) 常量值变化（`const MAX_RETRY = 3 → 5`）：走 `format_specific_dependents` 分支，`impact_kind=value`，直接影响所有引用该常量值的 claim 和 computed 结论；(b) 类型别名变化（`type UserID = int → string`）：走 `signature_changed` 分支（类型定义的”签名”即其底层类型映射），`impact_kind=structure`，沿使用该类型别名的所有声明反向传播；(c) 签名 + body 同时变化：走 `signature_changed` 分支取其完整影响集合（签名变化的闭包已包含 body 变化的影响范围，因为调用方同时也是 body reader），不需要额外并集操作。

### 5.2 K44 / K63 / K64 的对齐

依赖边以 dependent→prerequisite 存储，影响分析反向遍历，再按论证边映射闭包。affected_by_upstream_change / stale 是 view-bound 派生标记，治理记录追加；不写回 status/confidence/grade，不自动生成替代内容。未知依赖必须报告 incomplete，不能声称空集合就是无影响。

## 跨格式交互与检索

### 6.1 统一排序接入

公共检索规则见 `structured_intake_spec:§6.4`。代码 normalized_content 与文档文本使用版本固定、经校准的语义通道；图中心性在结构图计算，文档可使用对应引用图。四因子融合为可校准候选策略，不能将 code/extracted 固定赋最高证据分，不能用未归一的 PageRank 直接相加。

证据相关性由 query.required_scope、时间、来源与投影状态决定；行为问题中函数签名可以相关但不足以直接支持答案。检索分数不决定证据资格或论证档位。

### 6.2 跨格式等价与边权

cross_modality_equiv 只记录同实体/命题的对齐候选，不合并 claim，不自动产生 supports，也不算独立佐证。跨格式边权只用于候选检索，需版本化校准；不在草案以固定 0.7 或最小证据分充当语义定理。

### 6.3 衰减边界

代码结构 claim 不自动等同 W1，不新增免衰减特权。沿用 dag_retrieval_spec 的 access_weight 规则，所有衰减只改变检索优先级，不影响内容、status、confidence、scope 或 assess.grade（K80/K82）。

### 6.4 跨格式冲突检测

entities_overlap 只生成候选。必须比较同一实体、同一谓词、同一适用时间/条件/单位，再确认互斥命题；登记 cross_modality_conflict、pending_review 与 review_queue，不自动偏向代码，不由模型裁决。

README 写“函数接受三个参数”而同版本签名只有两个，属于结构可比冲突。README 写“线程安全”但目前只有签名 evidence，属于 behavioral scope 缺口，不构成代码反驳。目标符号未解析时标 comparability unknown，不能仅凭同名自动登记冲突。

## 评估集设计

### 7.1 黄金查询五类

结构事实查询覆盖函数签名、类型字段和解析到的静态依赖；行为查询要求测试、文档或完整推理链，不能只靠声明；跨格式查询覆盖真实参数冲突及“结构不足以反驳行为”的反例；变更影响查询区分签名/body/上下文变化；证据边界查询测试并发正确、复杂度和动态派发的 scope 限制。

### 7.2 专项指标

| 指标 | 口径 | 草案参考目标（待校准，非结果） |
|---|---|---|
| ESA | code evidence 所需/已提供 scope 判定正确数 / 全部标注项；同时报告 unknown 与越界支持率 | ≥0.95 |
| CMCDR | gold 可比跨格式冲突中正确检测比例；另报 precision 防止实体重合误报 | recall ≥0.80 |
| BRP / BRR | gold affected set 的 P/R；结构和行为依赖分报 | P≥0.85，R≥0.90 |
| CEUR | gold 应由代码结构证据回答的查询中正确利用代码证据比例 | ≥0.80 |
| SBDA | 正确区分签名/body 变化及其对应依赖范围的用例比例 | ≥0.90 |

分母固定在冻结黄金集，失败/unknown 不静默移除；目标不是生产门控阈值。公共锚点、重放、权限、原子可见性和 provenance 违规指标见 `structured_intake_spec:§7.1`。

### 7.3 与 evaluation_spec 的配合

采用独立测试组 T1/T2/T3（structured_intake_spec:§7.1）：T1 契约测试覆盖 AST/载荷/锚点/类型核验；T2 对抗测试覆盖同签名不同符号、伪类型验证、误导文档和未解析调用；T3 端到端测试覆盖混合 Turn、影响闭包、失败隔离、恢复和最终回答。

原 A/B/C 校准类别不变（evaluation_spec:§3.2）：A 仅以人工标签校准 Router/门控参数，B 仅以模型分歧产生审核候选，C 用规则与人工核验忠实性/锚点等，禁止 LLM oracle。代码抽取、scope/资格、重放及闭包的正确性遵守 C 类纪律；不能因测试组变化放宽禁用边界。阈值须按实际语言/工具/查询族标定。

### 7.4 黄金集构造

规则可从 AST、依赖图及 git 版本变化生成候选查询；人工审核 gold answer、evidence、required scopes、冲突和 affected set。规则变异制造最小签名变化、body-only 行为变化和文档不一致，不能由 LLM 裁决 gold。按仓库谱系和模板族隔离校准/测试，冻结工具配置、doc_hash、view_version 和 registry_version，历史回放禁止未来索引/缓存。

## 详细规则

### 8.1 K87–K91 落地约束

| 不变量 | 本规格落点；权威定义见主文档 §10 |
|---|---|
| K87 | §4.1–§4.2：冻结源码、工具链和上下文后的确定性抽取 |
| K88 | §3.4：编译器核验范围限定，调用目标与行为分离 |
| K89 | §6.4：可比跨格式冲突不自动选边 |
| K90 | §5.1：同符号同谱系去重，追加重锚定不修改历史 |
| K91 | §5.1–§5.2：结构/行为依赖分轨，闭包只标受影响 |

## 不变式引用

K1/K5/K23 约束 §3.3 原文与退化载荷；K21/K35 约束去重和历史不可改；K36/K67/K85 约束 §4.4 原子发布；K40/K41 约束跨格式冲突；K42/K50/K68 约束核验和完整支持证明；K44/K63/K64 约束影响投影；K48/K49 约束 LLM 调用边界；K74/K75 约束 layer/lineage 隔离；K79–K82 约束索引可重建与不改语义；K92–K94 约束公共确定性、多态锚点和 scope/provenance 隔离。不在本规格重新定义这些编号。

## 版本与变更

| 版本 | 日期 | 变更 |
|---|---|---|
| v3.14.0-draft | 2026-12-18 | 初始代码摄入草案：双通道、符号哈希、blast-radius、检索融合、跨格式冲突及五类评测；其公共字段与工具定位中的歧义由下一版本修正。 |
| v3.15.0-draft | 2026-12-18 | 纳入 structured_intake_spec 统一框架，作为代码实例。拆开 modality/content_format/claim_kind、原文/规范化表示、抽取/核验、AST/类型/运行行为；修正 C6 工具归属、L3 LLM 越界及 L4.5 新层表述；限制谱系内符号去重，增加追加 SourceBinding 与行为依赖传播；移除代码最高证据分和 W1 免衰减特权，保留专项评测并补精确率/unknown/版本隔离。 |
| v3.15.1-draft | 2026-12-18 | 同步 structured_intake_spec P1 修复：§4.4 partial_with_gaps 改为发布成功产物并标记 `gap_dependency_on_failed_unit`，与 append-only 原则对齐；`release_manifest` 须显式列出 gaps。 |
| v3.16.0-draft | 2026-12-18 | §3.2 新增动态语言 symbol_id 降级策略（文件路径+词法作用域 fallback、blast-radius 保守传播、body_hash=null 完整清单）；§4.2 新增 fast/deep 冲突解决协议（deep verified claim 追加 deep_contradicts_fast 标记，L5 登记 cross_pass_conflict，不自动作废 fast claim）；§5.1 补全 body_readers 计算可行性（L2-L3 provenance 条目来源）和 blast_radius 分支（常量值→format_specific/value、类型别名→signature/structure、签名+body 同时变化→signature 分支取并集）。 |

