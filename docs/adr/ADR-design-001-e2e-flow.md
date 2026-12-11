# ADR-design-001 · design E2E 的执行架构：确定性 runner + 可插拔 RoleExecutor

## 元数据

| 项 | 值 |
|---|---|
| Status | Draft |
| Date | 2026-12-11 |
| Author | architect session（本仓库） |
| Parent | 无 |
| 关联 change | backlog: design-e2e-flow（尚未立项；planner 阶段补 openspec change 后回填） |
| AC 映射 | 本文 Verification 章 AC1–AC10；立项后映射到 change AC |
| 审稿报告 | `.rddf/reviews/ADR-design-001-e2e-flow.md` |

## 背景与问题

`workflow-transformer/design/` 已有确定性内核与 34 项回归测试，但没有 LLM 调用代码：NEED / DRIVER / OPTION / ADR 等语义节点是人工夹具。因此只能验证「给定一张图如何校验与投影」，不能验证「一句用户需求 → 架构文档 + ADR」。

要解决的问题：**design 维度的 E2E 应由谁执行状态跳转、模型如何交出语义、内核如何在中间态把关。**

范围边界：只覆盖 design；plan / exec 不在本文决策范围。终点是 S7 通过后的架构文档 + ADR + 双台账；`handoff.json` 是否 S7 必过由 ADR-design-005 另决。

## 决策边界（一文件一决策）

**本文唯一决策**：design E2E 采用**确定性 runner + 可插拔 RoleExecutor + 结构化 patch 协议**，内核按阶段夹逼校验与投影；状态跳转、重试判定、权限校验一律归 runner，不归模型。

**本文不决定**（另立单决策 ADR，都是影响方向的选择）：
- ADR-design-002：默认执行后端（OpenCode 会话 vs runner 直调 LLM API）
- ADR-design-003：是否给投影器「仅修正正确性与纯函数」的最小范围例外
- ADR-design-004：`created_at` 与派生 `inputs.hash` 的规范化重放规则
- ADR-design-005：`handoff.json` / J1–J7 是否 S7 必过
- ADR-design-006：Architect「真异构」的可判定规则

**机制细节不写进 ADR**，放架构主题文档（见 `.rddf/reviews` 的清单或 `docs/architecture/`）。

## 决策

流水线形态：

```
raw_requirement → [内核] VOICE/SH → [RoleExecutor] 语义 patch
  → [runner] 阶段鉴权 + 子集校验 → [GATE] 内核判定 + 用户确认
  → …… → [投影] docs/architecture/<slug>.md + docs/adr/ADR-<category>-<nnn>-<slug>.md
  → [check_e2e] 阶段反例 + 语义哨兵 + 决策一致性 → 发布
```

关键约束（是本文决策的可行性前提，不是新决策）：

1. **阶段校验子集化**：中间态不能调用要求最终图合法的全量校验器。G1 前 CHOICE 允许 `pending`；`REQ.realizes` 只在 AUTHOR / 终态检查；完整 I2 / I7 在 ADR 与 DESIGN 生成后检查；GATE 放行必须逐条判定 8 / 6 条条件，不能只看 FAIL 退出码（现有校验器把低置信、候选不足、TENSION 未处置只报 WARN）。
2. **G1 选项后果**：`CHOICE.options[].consequence` 由 Driver 在 S2 生成，G1 展示必须等后果齐备；禁止 Specifier 越权填写或空占位通过。
3. **运行协议**（细节见 `docs/architecture/design-e2e-patch-protocol.md`）：`RolePatchEnvelope{run_id,stage,role,instance,base_graph_hash,context_hash,provider,model,prompt_hash,ops,finish_reason,raw_output_hash}`；流式 token 只作传输，完整解析后在临时图原子应用；patch 幂等、Architect 独立 ID 命名空间、禁止根替换与过期基线提交。
4. **隔离必须可验证**：fresh session、只收 allowlist 上下文、不挂共享工作区/文件与会话搜索工具、patch 走独立 stdout 通道；用 canary 断言实际请求与工具轨迹未越权，记录真实 provider/model 后才允许声称异构。
5. **文档落盘约定**：架构文档 → `docs/architecture/<slug>.md`；决策文档 → `docs/adr/ADR-<category>-<nnn>-<slug>.md`；ADR 唯一编号、禁止覆盖；生成物不得落回旧 `design/<req-id>/doc|adr` 布局。

已有 schema、I0–I11、34 项反例测试保持不动；投影器是否可修正由 ADR-design-003 决定，本文**不承诺「零改动」**。

## 选项对比表（按 oracle 复核后修正）

| 选项 | 结论 | 理由（修正后） |
|---|---|---|
| **E. 确定性 runner + 可插拔 RoleExecutor**（选定） | 采纳 | A/B 都实现同一 patch 协议，执行后端选型正交后移 ADR-design-002；状态与权限不被模型持有 |
| A. 宿主 OpenCode 会话作执行器 | 保留为实现之一 | G-1 只约束 runner↔内核的 CLI/stdio，允许宿主会话；但会话边界**不是天然安全边界**，需 fresh session + canary 验证 |
| B. runner 内直调 LLM API | 保留为实现之一 | 原「必然耦合内核」的否决理由不成立：只要模型调用不进入 `validate.py`/`project.py` 就不耦合；真实代价是密钥/网络/可观测性 |
| C. 单一 agent 包办六角色 | 否决 | 字段权限可由 `apply_patch` 实现，故原理由不成立；真正缺陷是 Architect 缺独立发散、Evaluator/Auditor 自我确认，无法声称异构 |
| D. 人工夹具（现状） | 长期并存 | 是确定性回归、故障注入、录像重放的永久基线，不是「过渡形态」 |

## 后果 / 代价

**正面**：状态与权限归 runner，模型只产语义；A/B 后端可替换而不动内核；phase 校验子集化使中间态可测。

**负面**：新增 runner、patch 协议、阶段上下文投影器、文档/ADR 投影器与 `check_e2e`；隔离验证与会话日志需要额外基础设施；投影器若不能修正，需另建独立 E2E 投影链（ADR-design-003）。

**风险**：`created_at` 会通过上游 artifact 哈希污染下游 `inputs.hash`，仅排除时间戳不足以保证逐字节重放（ADR-design-004）；缺评补 `neutral`、推荐取首个存活候选、`serves.how` 被套话替换等投影缺陷会让「结构绿灯」不代表决策正确（ADR-design-003）；falsifier 目前不进双台账，设计内消费者未定。

## Verification（前瞻判据）

- [ ] **AC1** 只把 `raw_requirement` 字符串注入空运行目录，runner 在无人工填图下产出 NEED/REQ/CHOICE/ASSUME；模型不得读取人工答案图；至少用一个 fixture/prompt 之外的新需求。
- [ ] **AC2** 每个角色输出含完整 `RolePatchEnvelope` 且符合图 schema；写前权限违规（Specifier 写 DRIVER、Author 写 NEED）被拒。
- [ ] **AC3** GATE 1 的 8 条与 GATE 2 的 6 条逐条判定；未满足时状态不前进，且展示面列 Top-3 猜测风险。
- [ ] **AC4** 架构文档落在 `docs/architecture/<slug>.md`、ADR 落在 `docs/adr/ADR-<category>-<nnn>-<slug>.md`，两者带源图哈希、无手改漂移；不落回旧布局。
- [ ] **AC5** 注入反例（删 `serves`、硬需求削弱无 `relaxes`、VOICE span 篡改）必须报出指定 FAIL 文案。
- [ ] **AC6** 三种重放分层验收：同图重投影、基于输出日志的无 LLM 重放可逐字节；live 模型调用不承诺逐字节；规范化规则由 ADR-design-004 定义。
- [ ] **AC7** 角色隔离按实际执行边界验收：canary 放入 recommendation、其他 Architect 输出、原始图，断言请求/工具事件/最终输出均未越权；记录真实 provider/model。
- [ ] **AC8** 语义接缝：给 `falsifier`、`serves.how`、claim/assessment 依据放唯一哨兵，逐跳断言到达声明的消费者，而非只做字段名 grep。
- [ ] **AC9** 决策一致性：`CHOICE.recommendation`、DecisionMatrix、用户/系统选择、ADR `selected_as` 一致；缺评、空泛 acceptance、无依据 deal-breaker、占位符不得发布。
- [ ] **AC10** 六类对抗场景（截断流、重复/过期 patch、跨 Architect canary、删除 `assesses`、空泛判据/无依据 claim、falsifier/serves.how 接缝丢失）全部阻断发布。

## 已知限制

- 无真实模型执行记录；状态保持 Draft。oracle 判定 REJECT，闭合后须重新审查，之后才能转 Accepted。
- AC6 / 投影器修正 / 后端选型 / handoff 必过 / 异构规则均未定，见 ADR-design-002 ～ ADR-design-006。
