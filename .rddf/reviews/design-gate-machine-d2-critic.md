# design-gate-machine · D2 范围分歧 critic 定夺报告

## 背景

用户 2026-12-20 裁决：D2（I12/I13/I14 执行、历史快照图重建、skipped 发布门通道归属）由 oracle + metis 给推荐，再由 critic 定夺（选哪个或第三种方案）。

- oracle（咨询，`ses_d6bd82290ffeZvKZjDxeG9cBTm`）：部分纳入 —— 本 change 含 I12 + 快照重建 + I14 闸门内 + skipped 产出/契约/聚合纯函数；另立 `design-s7-release-gate` 承接 I13 S7 执行、S7 发布门接线、I14 S7 全量。
- metis（`ses_d6bd82270ffeyNaVfUNomZzJNT`）：全纳入 —— I12/I13/I14 全量（I14 按 008 Draft 降级标注）+ 快照重建（首个独立子交付）+ skipped 发布就绪判定函数（不接真实发布管线/文档投影）。

## critic 定夺

session `ses_d6bbbd873ffeOR5Rj0FI0pfliv` — profile: plan — **APPROVE_WITH_CONDITIONS**，`mergeable: yes`，`scope_exceeded: false`。

定案 = **第三方案「判定面归本 change，接线面归 follow-up `design-s7-release-gate`」**（不取 oracle、不取 metis，取两者交集再前推一步）：

- **D2-1 纳入本 change（判定面）**：
  - I12 ①–⑨ 全量执行（I12⑤ 按 P2c `V_cur(当前图)`）；
  - G1 八条 + G2 七条条件在 G1/G2 闸门内求值（条件 6(b) 按 008 Draft 降级口径；条件 4 求值图 = 事件快照图）；
  - 历史快照图重建作为**首个独立子交付**（按台账 `seq` 重建完整图：节点 + `add_edge`/`remove_edge`/`set_field`/`kernel_writes`/`raw_ref` 兜底）；
  - I14 判定器（P1/P2 双向集合 + `covers[]` 一致性 + `expected_hash`），在 G1/G2 激活；同一函数具备 S7 复跑能力但 S7 激活行只登记不执行；
  - I13 判定器（P1 期望集 + 按 `c.info_snapshot_hash` 定位有效事件的确认指纹 + P4 准入 + 图侧重算 strength/EXT）+ ADR-010 AC4 六反例 + 软 REQ 正例（全部用合成台账，不依赖信封 `g2_rev` 生产侧协议）；
  - `skipped` 三态契约（`pass|fail|skipped + reason_code`）+ 激活子集字段（AC6）+ 发布就绪判定纯函数（未消解 `skipped` ⇒ `releasable=false`）；
  - 接线对象 = `validate_stage` 扩 G1/G2 + `--events` / `--g2-rev`（不传新参数行为逐字节不变）。
- **D2-2 另立 `design-s7-release-gate`**（硬排在 design-gate-machine 之后）：`validate_stage` 的 S7 激活子集（I2 全集含 `selected_as`/`rejected_in`、I7 `relaxes`、I8 S5 复跑分支、I13 激活、I14 S7 复跑行）；信封 `g2_rev` 生产侧强制；S7 发布门端到端消费 `skipped` 与就绪函数；`check_e2e` 发布链接线。
- **D2-3 求值图参数**：I12⑤ 一律当前图（P2c）；条件 4 / I14 / `expected_hash` / `unselectable[]` 一律事件快照图（P2）；显式传入禁默认当前图。
- **D2-4 快照重建子交付边界**：`snapshot_hash` 唯一对应（事件 + 前后状态）；`graph_hash` 校验等式须实现且反例可红；重建失败 = FAIL（具体 section/code），不得记 `skipped`；禁新持久化格式 / schema 改动；`raw_ref` 仅兜底。
- **D2-5 接线与激活纪律**：「判定器已落地但阶段未接线」的行（I14 之 S7 行、I13 之 S7 行）必须输出显式「未接线（归 `design-s7-release-gate`）」标记，不得静默 `skipped`、不得判通过。
- **D2-6 守卫兼容**：条件 1（P9 三维含 `data_ownership`）判定不得写进 `validate.py` 新增行（`test_landing_order.py` 全历史扫描陷阱）；判定落新域模块；复用 `find_arch_choice`；复用 `protected_root_fields.json`。

## SHOULD_FIX（planner 写草稿时同批处理）

- `.rddf/improvements/design-gate-machine.md` Scope / What Changes / Acceptance 须同批更新（补 I13 判定器 + AC4 六反例 + 快照重建子交付 + `skipped` 三态与就绪函数；Out of Scope 补 `design-s7-release-gate` 四项）。
- `.rddf/roadmap.md` `design-gate-machine` 行范围列同步 + 登记 backlog 行 `design-s7-release-gate`（硬排序后于 design-gate-machine）。
- AC6 激活子集断言补：I13/I14 的 S7 行须输出显式「未接线」标记且该标记有反例。
- 就绪判定纯函数需登记唯一消费方名称 + 至少一条合成消费测试。

## NITS

- metis 结论段中与定案相悖的表述（D2-f「validate_stage …S7 由本 change 落」；「不建议任何一项全部另立」）加「已被 D2 定案取代」注记。
- `check_e2e` 全仓不存在经核实成立。

## 关联

- D1（A19 vs ADR-009 冲突）由 architect 裁决并已落文档：偏离 D30 / 谓词 P10 —— 见 `.rddf/reviews/D30-conflict-invalidation-scope.md`，commit `f101709`。
