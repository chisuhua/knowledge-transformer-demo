# 审稿报告 · ADR-knowledge-005-unified-layer-gate-verification（含 UL 谓词真源）

## 1. 结论与版本指纹

- **受审对象**：
  - `docs/adr/ADR-knowledge-005-unified-layer-gate-verification.md`
  - `docs/architecture/unified-layer-poc-predicates.md`（`UL1–UL6` 唯一谓词真源草案，随 ADR-005 评审生效条件）
- **审稿档位**：`arch`
- **当前 Status**：ADR 保持 `Draft`（按用户要求）；谓词真源保持“草案（待用户决定 ADR 转 Proposed 后生效）”。
- **oracle 最终结果**：`APPROVE`（经用户批准的超标准预算闭合确认，见第 2 节）
- **critic 第 1 轮判定行原文**：
  - `# 审查结论：APPROVE`
  - `mergeable: yes`
  - `scope_exceeded: false`
- **版本指纹与审稿后差异证明**：
  - critic 评审时 ADR-005 SHA-256：`639797018f4a0231a5b98b0dbe0ea4aa0eff20a645089953c162ac801b1450ff`；谓词真源 SHA-256：`a6deb1a8f6a23efbf8a2056ff03c9727cfb004f777add28d03b73fd45734878a`（谓词真源自 critic 评审后未改）。
  - ADR-005 当前落盘 SHA-256：`3ccf83ce17648e7e96f758c571b3fc15c9765e50abff7385460d1e5f9eea9574`。
  - 回代验证：仅还原 ADR-005 元数据 `审稿报告` 占位行后，SHA-256 与评审时哈希一致（`True`），决策正文零改动。

## 2. oracle 轮次与预算例外留痕（本篇经历了超常规预算，全部有用户显式批准）

1. **提案级 oracle 第 1 轮**：`判定: REJECT`。6 项 P0：精确 `(choice,option)` 授权与整 handoff staging、ADR 接受权限与原子发布、预注册义务全集防空真、UL 与 KG/K 单实现归属、S7 裁切口径（后由用户裁决）、补 M10–M12 与收窄因果措辞。
2. **Draft 标准 oracle 复审（第 2 轮）**：`判定: REJECT`。P0-1 等大部分闭合，剩两点：UL4 允许空 `release/` 目录（与 AC 要求目录不存在冲突）、UL3 对 `not_applicable` 例外表述含混。
3. **用户批准的第 1 次预算例外（严格限定闭合确认）**：`判定: REJECT`。确认 (A) 空 `release/` 与 (C) 路线 C/DTO/物化接口已闭合，但公共状态段第 30 行仍写 `not_applicable`“只用于 baseline”，与 UL3 独立 `applicability_results` 冲突。oracle 给出逐字修法。
4. **architect 按原句完成第 30 行替换后，用户再次显式批准一次合并极窄预算例外**：一次 oracle 同时核验第 30 行替换与 ADR-002 的 staging 后失败三终态补丁。判定行原文：**`判定: APPROVE`**。oracle 明确“核验项 ① 已闭合”（第 30 行与 UL3、双向用例 `:128`、ADR-005 `:55` 完全一致）及“核验项 ② 已闭合”，`下一步` 原文：“将核验项 ①、②对应的 ADR-005 与 ADR-002 oracle 保留 BLOCKER 均标记为闭合；本轮无需进一步文档补丁。”
5. 至此 ADR-005 满足“oracle 先于 critic、无未闭合 oracle BLOCKER”后进入 critic 第 1 轮，获 `APPROVE`。

## 3. critic 第 1 轮完整誊写

profile: arch
# 审查结论：APPROVE
mergeable: yes
scope_exceeded: false

## 1. 必须修复 (BLOCKERS)

未发现架构级 BLOCKER。说明：本审已完整读取两份主审产物，并对照 ADR-002（§四/§6.1/§6.2/§五）、ADR-003（§二/§三/§五）、ADR-004（§一/§三/§四/§五）及原域代码事实（`project.py:159-199,469-487`、`validate.py:355-370`、`handoff.py:62-67`、`check_handoff.py:80-83`、`check_artifacts.py:206-217`、`common.schema.json:26-28,59-62`、`ADR-knowledge-001:52-71`）逐项核对。这**不代表没有**问题——PoC 代码未实施，机判行为只能到实现/验证阶段落实（见 §4）。

逐项核对结论（作为 APPROVE 的证据面）：

- **跨文档一致性（focus 1）**：ADR-005 §四 UL1–UL6 摘要与 `unified-layer-poc-predicates.md` §3 判定式逐条对齐（UL1 的 `T≠∅` 非空即污染与干净分支零提议事件：ADR-005:87 / 真源:47-48，与 ADR-002:86 一致；UL3 的适用性前置、`applicability_results` 独立集合、双射闭合、`{registered, human_approved}` 绑定权威、非 mandatory 不 veto：ADR-005:55,89 / 真源:64-68，与 ADR-004:85-86 一致；UL4 的 ReleaseAuth 七合取、三终态证据区分 `loop_stop_reason` 与 `staging_failure_reason`、全 ADR `accepted/self`：ADR-005:90,152-153 / 真源:74-90，与 ADR-002:120、ADR-004:100-102 一致；UL5 的单 `grade` 字段纪律与两个未消解计数直读：ADR-005:56-59 / 真源:97，与 ADR-003:56,87-88 完全一致）。未发现 ADR 正文与真源对同一条件规定不同结果的矛盾；两份文档均只引用对方/原域，未复制 KG2–KG4、I0–I14 或 `assess` 内部闭包（真源:6 明写范围边界，:112-120 边界表自洽）。
- **GatePolicy 闭合（focus 2）**：`FrozenMandatoryPool` + 合法 `not_applicable` 只入 `applicability_results` 且必须由当前输入重算核对（ADR-005:55 / 真源:64），配合 AC-MAP-2 的双向变异（伪标 N/A 必判失败、漏项注入非空真，ADR-005:140,148）可阻断伪标 N/A 与空集放行；DTO 消费与 ADR-003 §三 唯一线上 `grade`（无 `final_grade` 别名）及 `unresolved_*_count` 直读一致（ADR-005:56-59 / ADR-003:81-88）；staging 物化后按新图重算 + 四元组 + 全 ADR `accepted/self` + 原生链全绿 + 原子 rename 由 ReleaseAuth（真源:74-82）与 ADR-004 §四.2（ADR-004:98-102）闭环，且“文件存在性只作发布后对账”的方向没有倒置（ADR-004:102 / ADR-005:45,66）。
- **代码事实（背景三条硬约束）**：均属实——I5 只查 status/chosen 存在性不查 `chosen∈options`（`validate.py:355-370`）；`resolve_arch_selection` 取 `recommendation.option` 且多 P7 CHOICE 抛错（`project.py:176-199`）；`handoff.py:67` 取首个 ADR 的 `approved_by`（默认 `human`）、J4 要求至少一条 ADR accepted（`check_handoff.py:82`）；枚举 `pending|user_chosen|defaulted` 与 `human|self` 属实（`common.schema.json:26-28,59-62`）。四元组一致设计因此确为“兼容未修改 `project.py`”的必要条件，不是伪约束。
- **语义边界（focus 3）**：M0–M12 是门禁机制因果矩阵，第二层明写“不单独宣称知识对语义质量的严格因果提升”（ADR-005:113）；路线 C 检索干扰项明写“不混入门禁因果断言”（ADR-005:120）；语义盲区显式保留且不设词面代理（ADR-005:122），与 ADR-001:65-71 红线一致。未发现把未决语义质量或 PoC 未实现能力写成已证结论；`s7_release=not_evaluated` 与 `publication_scope` 的诚实收口贯穿 envelope/manifest/AC（ADR-005:41,77,132,154；真源:88；ADR-004:101）。
- **决策完整性**：备选 B–E 均给出否决理由（ADR-005:126-132，含用户裁决的 E 项如实标注“未采纳（经用户裁决）”）；回滚路径由 ADR-002 §五.6 的组级原子回滚单位覆盖（含真源文档与专属守卫，ADR-002:98）。

## 2. 应该修复 (SHOULD_FIX)

- `docs/adr/ADR-knowledge-005-unified-layer-gate-verification.md:65`（§二.3）与 `:74`（§三）：**非架构 CHOICE 的决议状态由谁物化未闭合**。§二.3 允许发布图另含非架构 CHOICE 并“只要求它按原域规则决议”，而 §三 的物化器只写“每个获准 CHOICE”的 `chosen/defaulted`，且模型 patch 被禁写 `status/chosen`（ADR-002:80）。原域 I5 要求所有 CHOICE 非 `pending` 且有 `chosen`（`validate.py:355-366`）⇒ 若实施方把“获准 CHOICE”读成仅指 P7 架构选型（其授权与四元组路径），含非架构 CHOICE 的图在 staging 全量 `validate` 必失败且无补救路径；若读成“任何进入 `expected_choice_ids`/gate_decision 授权的 CHOICE”则可行。两种读法都自洽，文档未裁决 —— 实施方无法唯一判断。建议在 §二.3 或 §三 增加一句：非架构 CHOICE 是否纳入 `expected_choice_ids` 授权与同一物化器路径（或明写首版发布图不得含任何非 pending-决议 CHOICE 以外的额外 CHOICE）。不阻断：主目标场景（唯一 P7 架构选型 CHOICE）完全可判。
- `docs/adr/ADR-knowledge-005-unified-layer-gate-verification.md:145-154`（Verification）：承诺“所有 AC 给出命令、退出码与文件哈希证据”，但 AC-MAP-1–9 当前只写了场景判据、无任何具体命令——虽然以“立项后回填 change AC 编号”诚实声明了延后，建议在回填处把“命令 + 退出码 + 哈希”三项落为 planner 的硬检查项，避免回填时只剩场景描述。值得改但不阻断（arch 档 Verification 判据是前瞻性的，当前未违反“只写实测日志”的反向问题）。

## 3. 建议 (NITS)

- `docs/adr/ADR-knowledge-005-unified-layer-gate-verification.md:56`：关于 `final_grade` 的括号注释较长（解释局部别名纪律），可压缩为对 ADR-003 §三 的一句引用——纯可读性，语义无歧义。
- `docs/architecture/unified-layer-poc-predicates.md:129`：UL4 反例⑤一条反例捆绑了四种失败模式（缺链哈希/错记位置/post-Gate 失败/原生失败），落地测试时宜拆为独立用例以便定位失败项；属测试组织建议，不改变判定式。

## 4. 验证建议

以下均交给 build/verifier 在立项后执行（本审未实跑，PoC 未实施，标注“推断，未验证”）：

1. **DTO 单实现守卫**：对 `AssessResult → GatePolicy` 消费路径跑 ADR-003 AC-MAP-8 的黄金 DTO 测试，断言线上 JSON 仅含 `grade` 且显式含两个 `unresolved_*_count` 字段；对 GatePolicy 注入“自行按边重数攻击”的变异必判红（推断，未验证）。
2. **UL 单实现 AST 守卫**：按真源 §1 编号纪律，实现文件 `UL*` 集合与真源 §1 表完全相等；向 `poc/` 注入 KG 逐字/`I0–I11` 副本或第二份 UL 判定式必判红（AC-MAP-1，推断，未验证）。
3. **三终态证据对账实测**：按 AC-MAP-6 执行 6 组失败注入（三类原域检查各一、post-materialization Gate 哈希不一致、staging 已产 `handoff.json` 后 `check_handoff` 失败、手工建空 `release/` 反例），断言 quarantine/`QUARANTINE.json` 链哈希与 `loop_stop_reason="publishable_candidate_found"` + `staging_failure_reason` 的正交记录，且 `release/` 从未出现（推断，未验证）。
4. **非架构 CHOICE 场景**：若按 SHOULD_FIX 第 1 条澄清后允许非架构 CHOICE，构造含 1 个 P7 架构 CHOICE + 1 个非架构 CHOICE 的 fixture，验证其决议状态的物化路径与 I5/原生链通过；若裁决为首版排除，则在 fixture 评审中强制断言发布图 CHOICE 集合（推断，未验证）。

## 4. SHOULD_FIX / NITS 处置（不触发返工，立项前吸收）

1. **非架构 CHOICE 决议状态（推荐首版收敛口径，请 planner 在 proposal/design 固定）**：首版发布目标图限制为**仅含唯一 P7 架构选型 CHOICE**（由 fixture 契约与 UL4/UL5 前置检查断言图中 `type=="CHOICE"` 节点恰为 `expected_choice_ids` 这一个节点），暂不允许图中额外携带未走 Gate 授权的额外非架构 CHOICE。这样避免“获准 CHOICE”指代歧义，也避开 `project.py` 与 I5 的额外分支。若未来要支持需求题/多 CHOICE，再把所有 `expected_choice_ids` 纳入同一个确定性物化器（按各题获授权的选项写 `chosen/defaulted`，非 OPTION 选项不套 `selected_as`）并另配测试。该首版收窄不削弱主目标场景，属于对未决实施分支的安全裁剪；planner 若希望首版就支持非架构 CHOICE，应先请用户确认后补一句明确规则。
2. **AC 命令化硬检查**：planner 立项回填 AC 映射时，每条 AC 必须同时写出：具体可执行命令（或唯一 CLI 子命令）、期望退出码、需核对的产物路径与完整哈希字段，不得只复制场景散文。
3. **NITS**：实现 schema 引用 ADR-003 §三即可，文档下次经授权修订时可删长括号；测试代码将 UL4 反例⑤拆成四个独立测试方法。
