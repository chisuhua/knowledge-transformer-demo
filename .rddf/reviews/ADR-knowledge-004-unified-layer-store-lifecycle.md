# 审稿报告 · ADR-knowledge-004-unified-layer-store-lifecycle

## 1. 结论与版本指纹

- **受审对象**：`docs/adr/ADR-knowledge-004-unified-layer-store-lifecycle.md`
- **审稿档位**：`arch`
- **当前 Status**：`Draft`（按用户要求保留）
- **oracle 最终结果**：`APPROVE`（标准复审轮，确认原 6 项 P0 闭合）
- **critic 第 1 轮判定行原文**：
  - `# 审查结论：APPROVE_WITH_CONDITIONS`
  - `mergeable: yes`
  - `scope_exceeded: false`
- **版本指纹与审稿后差异证明**：
  - critic 评审时 SHA-256：`2d6ba8e84a3760614e677f84cd3ea3f69747834a93188517883457c973e5e432`
  - 当前落盘 SHA-256：`18e91c4f987477fe6c2a6f6da252c078a6df63608a434e045329995923c65562`
  - 回代验证：仅还原元数据 `审稿报告` 占位行后哈希等于评审时哈希（`True`），决策正文零改动。

## 2. oracle 轮次与后续同步说明

- **提案级初审（oracle 第 1 轮）**：`判定: REJECT`。6 项 P0：草稿保留伪正式裸产物、sidecar 跨域校验缺可执行 RuleBinding/拒绝 EXT 双写、最小持久集与论证图 `arguments/` 边界、usage log 触发面/幂等、目录与 prompt runtime loader 不兼容、子进程与宿主读隔离。
- **Draft 标准复审（oracle 第 2 轮，只验 P0）**：`判定: APPROVE`。确认 P0-1～P0-6 全部闭合；核对用户裁决 `defaulted`、`accepted`、`approved_by=self` 均为合法枚举且满足 J4（`common.schema.json:24-29,52-63`、`check_handoff.py:80-83`）；确认 `s7_release=not_evaluated` 是用户裁决范围的诚实收口。oracle `下一步` 要求实现优先跑 AC-MAP-5～8 与 ADR-005 AC-MAP-4～8。
- **oracle 后的必要交叉同步**：为闭合 ADR-002 复审提出的 B1（候选期必填 `pending/proposed` 而非“不写 status”）和路线 C staging 失败链根，architect 在本文做了三处同步：①`official/` 保持 `pending/proposed/approved_by=self`；②staging 状态物化后先重算 assess/Report/GatePolicy 再跑原生命令链；③`diagnostics.json`/`release-manifest.json`/`QUARANTINE.json` 三终态记录 `candidate_attempt_chain_hash` 与 `loop_stop_reason`（quarantine 另记 `staging_failure_reason`）。staging 失败终态部分随后经用户批准的合并极窄 oracle 闭合确认一并审过并给 `APPROVE`；候选期状态同步行已明确列入 critic 输入，由 critic 对全文审出 `mergeable: yes`。

## 3. critic 第 1 轮完整誊写

profile: arch
# 审查结论：APPROVE_WITH_CONDITIONS
mergeable: yes
scope_exceeded: false

已核对的契约面：`ADR-knowledge-004` 全文（139 行）、交叉只读文件 ADR-002（§6.1/6.2/决策四/五）、ADR-003（§五审计边界）、ADR-005（§二/§三/UL 分工）、谓词真源 `unified-layer-poc-predicates.md`（UL1–UL4 判定式）、research 冻结快照 `knowledge_store_spec.md` 的 Store 目录与投影口径、`project.py:176-199`（`resolve_arch_selection` 取 `recommendation.option`，193-199 行证实）与 `handoff.py:92-98`（直接写 `handoff.json`，95-97 行证实）。逐项核对结果：候选期 `pending/proposed` 物化（004:93）与 ADR-002 §6.1 及 UL4 §2（predicates:87）一致；staging 物化后重算前置（004:98）与 ADR-005 §三（005:76）、ADR-002 §6.1.5、UL4 计算式（predicates:77-84）一致；QUARANTINE 链根字段与 `loop_stop_reason`/`staging_failure_reason` 分离（004:100）与 ADR-002 §6.2 ③、UL4 §4（predicates:89）一致；`proposals/` 单一日志 + `review_queue` 查询投影（004:43）无第二事实源；RuleBinding 对「LLM 提议硬否决（004:85 candidate 只进提示）/ 关键词冒充（004:84 精确算子白名单）/ 空集放行（004:86 + ADR-005 义务全集闭合）」三个逃逸面均排除；不写 Store `arguments/` 已在 004:54 显式声明为 PoC 裁剪（经 `knowledge_store_spec.md:37,46` 证实该目录确在 research 合同内），且选项 C 的否决理由成立。**未发现架构级 BLOCKER，但这不代表没有**——未跑任何构建/测试，文件系统态验证留给 build/verifier。

## 1. 必须修复 (BLOCKERS)
- 无。四类 arch BLOCKER（冲突已签批 ADR / 缺备选取舍回滚 / 同决策自相矛盾二义 / 伪决策）均未命中：对 ADR-011 的目录与单实现纪律仅做有界补充且未改原域代码；选项对比表（004:110-117）+ 后果段（004:119-126）+ 回滚路径（经 ADR-002 §五.6 组级覆盖）齐备；Status=Draft 且未决点（EXT 投影另立 ADR、AC 映射待回填）均显式标注为待决。

## 2. 应该修复 (SHOULD_FIX)
- `ADR-knowledge-004:54`（对照 `knowledge_store_spec.md:37,46`）— PoC 裁剪声明不完整：research Store 目录集含 `documents/edges/concepts/norms/inferred/arguments`，PoC Store 为 `sources/claims/turns/governance/world/proposals/world_usage_log`（`documents`→`sources` 改名、`edges/concepts/norms/inferred` 整体缺席），但 §二只显式声明了 `arguments/` 一处裁剪。建议在该段把与 research 合同的全部目录差异一次性列全，避免实施方读出「除 arguments/ 外与 research 合同一致」的误读——这正是本 ADR 自己要求避免的「冒充完整合同」。
- `ADR-knowledge-004:132` vs `:138`（AC-MAP-1 与 AC-MAP-7）— AC-MAP-1 写「修改任一源字节或 world 条目后旧快照哈希/绑定检查立即失败」，AC-MAP-7 写「删除或后续修改 store_root 后仅凭 run 目录输入快照仍能重放出相同评估和 Gate 结果」。两句可调和（前者指新 run/新消费事件重读可变 Store，后者指已完成 run 的内嵌自包含快照），但现措辞并存时读起来像互斥。建议 AC-MAP-1 补限定「指后续新读取/新消费事件」，并注明与 AC-MAP-7 的已完成 run 重放不冲突。
- `ADR-knowledge-004:72` — 小节标题称「`RuleBinding` 封闭 schema」，字段列表却用「每项至少含」。封闭 schema 应一次枚举全部字段（或明说「以下为必填字段、附加字段按白名单登记」），否则「封闭」与「至少」两种口径让 schema 实现者无法判断未知字段是拒绝还是放行（与 004:86 的硬输入错误处置直接相关）。

## 3. 建议 (NITS)
- `ADR-knowledge-004:41` — 治理记录未明写绑定 `turn_id`/`base_view_version`（research `knowledge_store_spec.md:296` 口径）。「按 `view_version` 投影 `effective_status`」的排序键目前隐式依赖 `turns/` 表的映射，补一句可自足。
- `ADR-knowledge-004` 全文 — 后果段未交叉引用 ADR-002 §五.6 的原子回滚单位与 append-only Store 封存条款；回滚路径存在但在组级文档，本篇补一行引用可自足。
- `ADR-knowledge-004:100` — QUARANTINE 中 `loop_stop_reason` 的括注「修复环本身成功找到候选时保持」暗示存在其它取值；按 ADR-002 §6.2 进入 staging 的前提即 `publishable_candidate_found`，故 quarantine 中恒为该值，措辞可收紧消除多余分支。

## 4. 验证建议
- （推断，未验证）落地后构造 AC-MAP-1/AC-MAP-7 对照场景：修改 `store_root` 源字节后新 run 拒载/绑定检查失败，同一时刻已完成 run 仅凭内嵌快照重放结果不变——验证第 2 条 SHOULD_FIX 修后两判据可同时成立。
- （推断，未验证）RuleBinding schema 实现后做封闭性测试：注入未知字段与白名单外 `target_path`/算子，断言按 004:86 的 `unknown`/硬输入错误处置；对应 AC-MAP-3。
- （推断，未验证）按 UL4 反例索引（predicates §5 UL4 反例①-⑤）执行 quarantine/diagnostics/manifest 三终态对账测试，覆盖 004:100-101 新增字段。

## 4. SHOULD_FIX / NITS 处置（立项前吸收，不改已审字节）

1. **Store 目录全量差异（吸收口径）**：在 change `design.md` 对照表列全：research 的 `documents/` 在 PoC 由 `sources/`（原始快照）承担且 `documents` 元数据并入 Turn/source 清单；`edges/concepts/norms/inferred` 不建独立顶层权威目录（概念对齐/关系/规则中间产物放 run 派生对象或 `claims` 引用属性，明确不作为持久 L2–L4 成品存储合同）；`arguments/` 放 run `derived/`；PoC 额外新增 `turns/`（视图时点锚点）与 `proposals/`（假设提议单源日志）。并在文档中明示 PoC Store 只是最小实验合同。
2. **AC-MAP-1 vs AC-MAP-7 消歧**：AC-MAP-1 明确限定“后续**新 run / 新读取消费事件**基于可变 Store 新构造 Bundle 时，源字节/条目变动导致哈希变化或绑定失效”；AC-MAP-7 限定“**已完成 run** 仅凭 run 内冻结快照离线重放，结果不变”。两者作用时点不同，互不矛盾。
3. **RuleBinding 封闭键集**：将“每项至少含”改为固定精确键集合（`rule_id, rule_version, binding_status, source_ref, target_path, operator, selector, expected, scope, mandatory, required_support, on_unknown` 共 12 个顶层键，JSON schema `additionalProperties: false`；其中 `scope/quantifier` 的子结构也分别封闭），未知顶层键在 schema 阶段拒绝，不进入求值（区别于目标数据字段缺失产生的业务 `unknown`）。
4. **NITS**：`governance/` 事件显式写 `base_view_version`/`turn_id`（与 `turns/` 外键一致）以固定投影顺序；后果段补一行引用 ADR-002 §五.6 回滚单位；quarantine 中进入 staging 前提已保证 `loop_stop_reason` 恒为 `publishable_candidate_found`，直接写死该不变量并测试非该值进入 staging 属非法输入。
