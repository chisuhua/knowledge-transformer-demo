# ADR-design-001 审稿报告

## 意图检查点

- 意图来源：用户明确要求「先梳理 design 的 E2E 过程，含 LLM，最终产出架构设计与 ADR」，并限定「暂不考虑 plan/exec」。范围边界可判定。
- 歧义 / slop / 边界情况：未单独调 metis——目标场景、终点产物、范围边界均由用户或方案给出；机制细节留待主题文档。
- 审查域：其他审查（项目内架构文档，非 `~/.config/opencode/**` 治理面）。

## 第 1 轮 oracle

- 判定：`REJECT`（非通过）。
- 输入：ADR 全文（当时位于 `docs/architecture/`，审查中按用户约定移到 `docs/adr/` 并已告知）。

### finding 逐条处置

| # | finding（归纳） | 处置 |
|---|---|---|
| 1 | 阶段顺序与 I1/I2/I5/I7 冲突，全量校验器不能用于中间态 | 已补「阶段校验子集化」约束；`StageValidationMatrix` 细节移交主题文档 `design-e2e-stage-validation.md` |
| 1 | `project.py` 中间态读首个 ADR 负面后果，未过 Author 无 ADR | 同上；并撤回「不改投影器 / 零改动」承诺，投影器是否可修由 ADR-design-003 另决 |
| 1 | G1 选项 consequence 与 CHOICE schema 必填冲突 | 已补明确规则：Driver 在 S2 生成后果，G1 展示须等后果齐备，禁止空占位 |
| 2 | 三构件不足：缺文档/ADR 投影器、patch 信封、执行完整性 | 已补运行协议约束：runner + RoleExecutor、`RolePatchEnvelope`、原子提交 + 事件台账、阶段上下文投影器、`check_e2e` |
| 2 | G1/G2 快照不能替代重放日志 | 已纳入 patch 台账与原始输出哈希；细节放 `design-e2e-patch-protocol.md` |
| 3 | GATE 把 WARN 当通过；缺评补 neutral 仍显示矩阵无空格 | 已补「逐条判定 8/6 条」约束；`check_e2e` 与「矩阵无空格」语义缺口列入 AC5/AC9 与主题文档 |
| 3 | 状态机缺 AWAITING_HUMAN / 阻塞 / 驳回 / Proposed / 终态 | 状态机细节移交 `design-e2e-gates.md`，本文只保留决策与边界 |
| 4 | 会话边界不是天然隔离；IntentBrief 不含 `chosen` | 已补「隔离必须可验证」约束与 AC7（canary + 工具轨迹 + 真实 provider/model）；IntentBrief 字段缺口记入主题文档 |
| 5 | claims/serves.how/falsifier 接缝丢失；推荐取首个存活候选 | 已补 AC8 语义哨兵、AC9 决策一致性；投影缺陷交 ADR-design-003 |
| 5 | AC1/AC4/AC5 只证结构不证可用 | AC1 改为新需求注入空目录；补 AC8–AC10 |
| 6 | `created_at` 污染下游 `inputs.hash`；handoff 可选与 S7 必过矛盾 | 拆为 ADR-design-004 与 ADR-design-005；AC6 改为三种重放分层 |
| 替代方案 | A 理由过强、B 被过度否定、C 理由错误、D 不应称过渡 | 已改写选项表：新增 E（选定，A/B 正交后移 ADR-design-002），修正 A/B/C/D 理由 |
| 下一步 | 真实模型垂直切片后才转 Accepted | 已写入「已知限制」：状态保持 Draft，当前只能声称结构演示可运行 |

### 未闭合 / 后续

- oracle 的 REJECT 尚未复审闭合；按预算允许 1 次复审（只验 BLOCKER 闭合）。
- critic（arch 档）尚未执行，须在 oracle 闭合后进行。
- 状态不得转 Accepted，关联 change 保持 `backlog: design-e2e-flow`。
