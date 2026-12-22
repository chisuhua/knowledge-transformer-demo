# roadmap

## Phase Skeleton

| Phase | Theme | Status | Started | Done |
|---|---|---|---|---|
| phase-1 | design-e2e | active | 2026-12-10 | — |

## Change 表

| change | 范围 | 状态 | 进入条件 |
|---|---|---|---|
| `design-adr012-data-ownership` | ADR-design-012 落地：`OPTION` 增必填 `data_ownership`（schema 增量）+ **8 份图 / 24 个 OPTION** 补齐 + **首次建立** `compiler/fixtures/SHA256SUMS` + 同批重算 2 份 plan 夹具的 `design_hash` | **已归档**（2026-12-15，归档包 `openspec/changes/archive/2026-12-15-design-adr012-data-ownership/`；commit `66befd0`；守卫 39 项绿、`sha256sum -c` 6/6、D5 语义差分 8/8、沙箱回归 71/71 绿）。⚠️ **D7 判红**：红因 = 三份反例图**自始** schema 拦截（既存缺陷 ⇒ 判别力为零）⇒ **载体本身已落地**，**门禁演示断言的修复**待 **BL-5** |
| `design-adr010-carrier` | ADR-design-010 落地：五案例夹具补该 CHOICE（`options[]` = `OPTION` 全集，**不过滤**，偏离 **D24**）与 `assesses.note` + 同批重算 2 份 plan 夹具的 `design_hash` + 测试侧两条无载体前提 + **按 D25/D26 填 A/B/C 三类字段** | **已归档**（2026-12-15，归档包 `openspec/changes/archive/2026-12-15-design-adr010-carrier/`；提交 `c4fe6d2`（change 0，路径集**恰等于** `FROZEN_0`）+ `09f3f40`（关闭提交，60 份交付包）；另 `3354e9d`（测试侧翻转，**在 change 0 窗口之外**）与 `abadd36`（投影器确定性修复，用户裁决）。验收：compiler/tests 87 绿（连跑 6 次）、design/tests 88、plan/tests 21、exec/tests 16、`sha256sum -c` 6/6、沙箱全系统回归绿 ⇒ **BL-6 窗口已关闭**）。✅ **`AC-C0-2` 已收口**（2026-12-15，机器载体由 `design-e2e-runtime` 落地：`derive.py` + `test_derive.py`）；**`AC-C0-5` / `AC-C0-6` 保持未勾**：I12 执行属 `design-gate-machine`；⚠️ **实施期发现**：投影器集合迭代 ⇒ 跨进程字节不确定（已由 `abadd36` 一行修复，见 **BL-15**）；~~`ADR-010` §2 的 `difference` 规则有两处未写死（BL-16）~~ ✅ 已修（2026-12-15，architect 批次） | architect 裁决 010（**已 `Accepted`**，2026-12-14）；✅ **两道门均已解除**（2026-12-14）：BL-9 由偏离 **D25**/**D26** 裁决（010 §2.1）；010 已转 **`Accepted`**（签批判据 S1–S4 全满足，第 9 轮复审确认 BLOCKER 全闭）。⚠️ 开工前置只剩「按 D25/D26 填字段」这一实施动作（不依赖任何未决决策）；allowlist 条件化写集的**域实现**属 `design-e2e-runtime`（**数据形状已就位**）。⚠️ 原先的排序前置已满足：`design-adr012-data-ownership`（`66befd0`）与 `design-projection-hardening`（`bdc5ccf`…`b33d653`）均已落地，现由 `test_landing_order.py` 的 `CONSTRAINTS` 断言 |
| `design-projection-hardening` | 投影 fail-closed、`validate` 拆分、强制时钟、阶段视图与诊断通道、`check_artifacts` 双判定 | **已归档**（2026-12-15，归档包 `openspec/changes/archive/2026-12-15-design-projection-hardening/`） | `ADR-design-011` **已 `Accepted`** ✅；实施提交 C1–C7（`bdc5ccf`…`b33d653`）。⚠️ AC-A4 的「`serves` 缺 how」由 schema 拦截（非投影错误码）、AC-A10 的 E2E 差分半句仍未验收（`design-e2e-runtime` 已归档，但完整 E2E 入口/差值验收未执行）⇒ 两条在提案里记 `[~]`/注记，不静默勾选。change 0 已归档 |
| `design-e2e-runtime` | runner、`RoleExecutor`、patch 鉴权、事件台账与重放；**内核物化**（`add_node` + ADR-010 §2 派生 + 条件化写集域实现 + 选择期阻断）+ **执行后端**（宿主 OpenCode 会话为默认、LLM API 为保留实现；`capability_probe` / `isolation_canary`；台账 `backend` 字段） | **已归档**（2026-12-15；归档包 `openspec/changes/archive/2026-12-15-design-e2e-runtime/`，实现分支 `openspec/design-e2e-runtime` 已合入并清理；builder 批次）：域侧派生 + 物化 + 事件重建（`workflow-transformer/design/{derive,materialize,reconstruct}.py`，**45 个黄金值逐字节断言** = ADR-010 AC5 的机器载体；第 2 轮补 **R2**：`reconstruct.py` 仅凭 `events.jsonl` + `raw/` 重建 CHOICE，五份夹具逐字节相等）+ 核侧运行时（台账与重放 / 错误码 / 探测 / 哨兵 / 鉴权 / runner / 两个后端适配层）+ 读集 allowlist 真源 + 守卫 **G-j** 与遗留清扫。⚠️ **原 R7**（真实宿主会话的一次 run，ADR-002 AC-B2 / S4）已按用户 2026-12-15 裁决**拆出**为 ADR-002 转 `Accepted` 的独立取证项（见 **BL-19**），不再挂在本 change 的 AC 上。⚠️ **G1/G2 状态机（`gate_machine.py`）不在本 change**（归 `design-gate-machine`）。⏳ 原措辞：improvement 草稿已起草（2026-12-15，planner 阶段）：`.rddf/improvements/design-e2e-runtime.md`（7 段 + AC R1–R10）+ `.rddf/state/.planner-handoff.json`（`awaiting_builder=[design-e2e-runtime]`、`recommended_route=complex`）+ `.rddf/improvement-approved.md`「已批准提案」段 ⇒ **awaiting rdd-builder**（P0 生成 `proposal.md`）。⚠️ **流程走 rdd-workflow 增强层**：入口 = `rdd-arch`（✅ ADR-002 已起草）→ `rdd-planner`（✅ 本行）→ `rdd-builder`（下一步）→ `rdd-verifier`（验收）；**canonical 前置不可伪造**：`.rddf/improvements/<change>.md`、`.rddf/state/.planner-handoff.json`、`.rddf/state/.arch-handoff.json` 均须由对应 skill 真实产出 | `design-projection-hardening`（✅ 已实施）；真后端 = ADR-002（✅ 已起草，Status=`Proposed`）；⚠️ **ADR-010 §2 的派生规则已补齐**（**BL-16** ✅ 已修，2026-12-15，architect 批次）⇒ 内核实现与夹具不再漂移 |
| `compiler-prompt-layer` | Prompt 统一制品层（`ADR-compiler-001` 落地 · 内核）：`compiler/kernel/prompt/`（manifest/schema/路径守卫/active 唯一、生命周期 `resolve`、确定性渲染器、内核块资产与版本锁、K3 构造）+ `compiler/domains/design/prompts/` 声明式包 + `runner.py`/`ledger.py` 接线（`prompt_ref`/`prompt_source`/`prompt_hash`/`context_rendered`）+ 守卫与测试（`test_single_impl.py` 同步、`kernel/prompt/**` 语义词表守卫 + 阳性/阴性对照、§5 守卫矩阵）+ `live_e2e_test.py` 夹具迁移到 `compiler/tests/fixtures/prompts/`（图内容走 K2、失败反馈走 K3） | **已归档**（2026-12-17，归档包 `openspec/changes/archive/2026-12-17-compiler-prompt-layer/`；实现合入 `5678fc0`、归档提交 `66693d0`；verifier 验收 AC1–AC11 全 pass（`.rddf/reviews/compiler-prompt-layer-verify.md`）、critic 第 2 轮 `mergeable: yes`（`.rddf/reviews/compiler-prompt-layer-arch-review.md`）；回归 compiler/tests 234、design 111、plan 21、exec 16、`sha256sum -c` 6/6） | `ADR-compiler-001`（`Proposed`，oracle→critic 双审零 BLOCKER）；`ADR-design-011` 窄修订已落地（2026-12-16 用户批准）。开工门禁已解除（见「开工门禁（ADR-compiler-001 Prompt 制品层）」）；ADR AC 覆盖：AC1 / AC3 / AC4 / AC6 / AC7 / AC8 + AC2 前半 + AC5 变量边界与 K3 字节归属 |
| `compiler-prompt-domain-rollout` | Prompt 制品层域落地：K2 上下文投影器（读集受 allowlist 约束）+ K3 结构化失败项接口与可见性过滤 + `compiler/domains/design/role_read_allowlist.json` 对齐（补齐 + 收窄：`driver` 键、`specifier`→`VOICE`、`architect` 不得见 `OPTION`/`recommendation` 只给 `IntentBrief` 与已决 `CHOICE.chosen`、`evaluator`/`author`/`auditor` 对齐或显式偏离）+ `compiler/domains/{plan,exec}/prompts/` 场景包（AC2 后半「新增域不改内核源码」实测载体）+ go-live 门禁（AC9） | **已归档**（2026-12-18，归档包 `openspec/changes/archive/2026-12-18-compiler-prompt-domain-rollout/`；实现合入 `93fb124`、归档提交 `2fa1392`；verifier 验收 R1–R7（AC1–AC7）全 pass（`.rddf/state/verifier/.ac-verdict-compiler-prompt-domain-rollout.json`）、critic 第 2 轮 `mergeable: yes`（`.rddf/reviews/compiler-prompt-domain-rollout-p2.5-critic.md`）；回归 compiler/tests 258、design 126、plan 21、exec 16、`sha256sum -c` 6/6；R4 `compiler/kernel/**` 零 diff，base `66693d0`） | `compiler-prompt-layer` 已归档（2026-12-17，内核基线固定）⇒ plan/exec 场景包的 diff 按 `compiler/kernel/**` 为空判据验收（成立）；`ADR-compiler-001` AC2 后半 / AC5 / AC9 落地。⚠️ 残余（已登记）：architect 的 IntentBrief 化、auditor 快照/`graph_hash` 投影、author 冻结产物全集（按 2026-12-18 用户裁决登记为偏离，放宽需 architect 裁决）；D3 挡 2（design prompt 重试端到端）= N/A（无生产者接线，未启用） |
| `design-gate-machine` | G1/G2 状态机、逐子句激活、七条件、有界回退、stale 生命周期；**I12/I13/I14 判定器**（I12⑤ P2c 当前图 / I13 按 `info_snapshot_hash` 定位有效 gate_decision / I14 P1·P2 双向+`covers[]`+`expected_hash`）；**历史快照图重建**（首个独立子交付）；`skipped` 三态 + 激活子集（含 `not_wired`）+ 发布就绪纯函数；`validate_stage` 扩 G1/G2 + `--events`/`--g2-rev`。**判定面归本 change，S7 接线面归 `design-s7-release-gate`**（D2 critic 第三方案） | **已归档**（2026-12-21，归档包 `openspec/changes/archive/2026-12-21-design-gate-machine/`；实现提交 `56f19ae` / `831a673` / `85469ba`；verifier AC 18/18 pass（`.rddf/reviews/design-gate-machine-verify.md`）；critic 2 轮（第 2 轮 `mergeable: yes`）；归档提交 `2671c24`。原批准记录：2026-12-21，固定输入 D1–D5） | ✅ runtime 完成；✅ 条件 1 第三维载体已落地；✅ D1 已由 architect 裁决（commit `f101709`）；D2–D5 已定案；条件 6(b) 按 **ADR-008 降级口径**（只验 `info_snapshot_hash` 非空且等于 `snapshot_hash`）实现，008 转 `Accepted` 前不放宽 |
| `design-s7-release-gate` | S7 激活子集（I2 全集含 `selected_as`/`rejected_in`、I7 `relaxes`、I8 S5 复跑分支、I13 激活、I14 S7 复跑行）；信封 `g2_rev` 按 **D31** 封闭并集条件键（runner 回填 `gate_decision(gate=G2).rev`）；S7 发布门端到端消费 `skipped` 与发布就绪函数（`releasable=false`）；`check_e2e` 发布链接线 | **已归档**（2026-12-21，归档包 `openspec/changes/archive/2026-12-21-design-s7-release-gate/`；实现提交 `b1cf323` / `337294f`；verifier AC 11/11 pass（`.rddf/reviews/design-s7-release-gate-verify.md`；verdict `337294f`）；归档提交 `32983e9`；回归 design 281 / compiler 412 / knowledge 61 / plan 21 / exec 16、`sha256sum -c` 7/7；原批准记录：2026-12-21，固定输入 D1–D5，D2 = architect 裁决 D31 `5d064c9`） | `design-gate-machine` 已归档；D2 critic 定案见 `.rddf/reviews/design-gate-machine-d2-critic.md`；D31 审稿报告 `.rddf/reviews/D31-envelope-g2-rev.md` |
| `design-created-at-normalization` | ADR-design-004 落地：`created_at` 规范化（UTC 秒精度）+ 归一口/严格校验拆责 + `created_at` 移出内容哈希域 + §5 完整性补偿 + `run_clock` 契约 + knowledge 同规则 + 交付包刷新独立提交 | **已归档**（2026-12-22，归档包 `openspec/changes/archive/2026-12-22-design-created-at-normalization/`；实现提交 `fa3df6d` / `fec76b1`，关闭提交 `5dd20a0`（master tip `f5ede24`）；verifier AC 9/9 pass（`.rddf/reviews/design-created-at-normalization-verify.md`；verdict cache `ac_fingerprint = 72d09eaf…`）；归档提交 `222348a`；回归 compiler 422 / design 388 / knowledge 64 / plan 21 / exec 16、`sha256sum -c` 7/7；交付包刷新 `E` = 50 artifacts） | `ADR-design-004` 已 `Accepted`（2026-12-22）；改进提案 `.rddf/improvements/design-created-at-normalization.md` 已归档；attach `design-e2e/phase-1` |
| `design-doc-projection` | 架构文档与 ADR Markdown 投影、漂移检测、输出根与编号 | **已归档**（2026-12-22，归档包 `openspec/changes/archive/2026-12-22-design-doc-projection/`；实现提交 `9310093`（分支 `openspec/design-doc-projection` tip `3b5a8cf`）；verifier AC 9/9 pass（`.rddf/reviews/design-doc-projection-verify.md`；verdict `3b5a8cf`）；归档提交 `3763cc3`；回归 design 372 / compiler 412 / knowledge 61 / plan 21 / exec 16、`sha256sum -c` 7/7；原批准记录：2026-12-21，固定输入 D1–D7，metis 1 轮复审） | projection 完成；**ADR-design-007 已 `Accepted`**（2026-12-22 转正；`docs/adr/ADR-design-007-doc-output-namespace.md`；转正审稿 `.rddf/reviews/ADR-design-004-005-007-acceptance-review.md`）⇒ 正式落点已定（`<output_root>/<project_key>/<category>/…`，默认 `docs/generated/`） |
| `design-e2e-vertical-slice` | 真实模型切片、`check_e2e`、六类对抗、Accepted 申请包 | **已归档**（2026-12-20，归档包 `openspec/changes/archive/2026-12-20-design-e2e-vertical-slice/`；merge `b552531` + 归档记录 `de24819`；verifier 10/10 pass（`.rddf/reviews/design-e2e-vertical-slice-verify.md`）；3 例 live 证据 54 文件入库 `examples/design-e2e/evidence/vertical-slice-20261220/`；回归 compiler/tests 399 / design 164 / plan 21 / exec 16 / knowledge 61、`sha256sum -c` 7/7） | 上述全部 + ADR-008（或降级口径） |
| `compiler-gate-domain-param` | go-live 门禁的域登记改为**按域参数化**（`ADR-compiler-002`）：域相关硬编码收敛为按域参数表 + **双向对账 fail-closed**（未登记域 / 登记失效 / 域包残缺）+ `retry_status` 按域取证据（空证据不串域）+ 两处写死域集合测试改造 + lockfile 历史守卫覆盖 | **已归档**（2026-12-19，归档包 `openspec/changes/archive/2026-12-19-compiler-gate-domain-param/`） | `ADR-compiler-002`（`Proposed`；oracle→critic 双审零 BLOCKER）。⚠️ **须先于** `knowledge-qa-e2e` 落地 —— 顺序是硬的：先落域包 manifest 而门禁仍是旧硬编码 ⇒ 两处写死域集合测试**直接红** |
| `knowledge-qa-e2e` | knowledge（知识库问答）**第二域**落地（`ADR-knowledge-001`）：域实现 `workflow-transformer/knowledge/`（KG0–KG5 接地判定 + 确定性切片/检索 + 投影 + 结构化失败项）+ 声明式域包 `compiler/domains/knowledge/`（纯数据）+ 端到端示例 `examples/knowledge-e2e/` + 守卫扩展（`KG*` 定义式唯一 / schema 字节守卫 / 域包契约测试） | **已归档**（2026-12-19，归档包 `openspec/changes/archive/2026-12-19-knowledge-qa-e2e/`） | `ADR-knowledge-001`（`Proposed`；oracle→critic 双审零 BLOCKER）+ `compiler-gate-domain-param` **已落地**（参数化表就位）。审稿档案 `.rddf/reviews/knowledge-domain-architecture.md` |
| `live-e2e-runtime-guards` | examples live E2E 运行时守卫：`backend_error` 分类、`SessionBudget` / `E2E_MAX_SESSIONS` 预算、`run_id` 防覆盖与唯一命名、knowledge `--timeout` / `--max-sessions` CLI 对齐（`examples/live_common.py` + 两示例 harness/测试） | **已归档**（2026-12-20，归档包 `openspec/changes/archive/2026-12-20-live-e2e-runtime-guards/`；已批准改进提案 `live-e2e-runtime-guards`） | 无 ADR 决策变更；已 attach `design-e2e/phase-1`；metis 复审已折进；⚠️ 建议先于 `live-e2e-evidence-hardening`；开工前先提交未提交基线（`examples/live_common.py` 等） |
| `live-e2e-evidence-hardening` | examples live E2E 证据留存与可审计：环境指纹、prompt/raw 落盘与哈希、`prompt_hash`/`raw_hash`/`llm_duration_ms`/`prompt_ref` 事件字段、统一 `raw_manifest.json`（`examples/live_common.py` + 两示例 harness/测试） | **已归档**（2026-12-20，归档包 `openspec/changes/archive/2026-12-20-live-e2e-evidence-hardening/`；已批准改进提案 `live-e2e-evidence-hardening`） | 无 ADR 决策变更；已 attach `design-e2e/phase-1`；metis 复审已折进；⚠️ 建议后于 `live-e2e-runtime-guards`（共享文件交叠）；开工前先提交未提交基线（`examples/live_common.py` 等） |

## 已归档（2026-12-21 补归档）

> 2026-12-21 builder：3 个 change 已用 `openspec archive <name> --yes` 归档到 `openspec/changes/archive/2026-12-21-<name>/`（`phase3_archive.sh` 不适用：这 3 个 change 实施于主仓、无 worktree/分支/builder 状态文件，脚本以 exit 3 退出；无 `openspec/specs` delta ⇒ 归档后无 spec 变更）。

| change | 范围 | 验收 | 实现提交 | 备注 |
|---|---|---|---|---|
| `design-e2e-p2-carrier` | ADR-002 §4.4 P-2 判据载体重做（隔离探针 + 三段式 + `undecidable` 第三态） | `.rddf/reviews/design-e2e-p2-carrier-verify.md`（AC-P2C-1…10 全 pass；critic 2 轮，第 2 轮 `mergeable: yes`） | `0338939` / `94daaed` / `f5e64a3` | `skip_specs: true`；无 `openspec/specs` delta |
| `design-e2e-runtime-p2` | 真 E2E 链路四个已登记缺口 + `capability_probe.result` 三态 | `.rddf/reviews/design-e2e-runtime-p2-verify.md`（AC-P2-1…8 全 pass；critic 第 2 轮 APPROVE） | `0d84a4c` / `f63e473` | `skip_specs: true` |
| `design-p7-single-impl` | P7 谓词单实现收敛 + 代码侧守卫补判别力 | `.rddf/reviews/design-p7-single-impl-verify.md`（AC-P0-1…10 全 pass） | `aff24ce` / `6800d08` | `skip_specs: true`；其 Out of Scope 已由 `design-e2e-runtime-p2` 承接 |

## 落地顺序（**硬约束**，来源 `ADR-012` §5 + `ADR-003` AC7 / AC7′）

```
design-adr012-data-ownership  →  design-projection-hardening  →  design-adr010-carrier  →  artifact 重投影迁移提交
   （schema + 24 处 data_ownership      （投影器 fail-closed + 时钟）        （架构选型 CHOICE + assesses.note）   （五案例 × 11 份 = 55 份 artifacts）
     + 首次建立 SHA256SUMS
     + 同批重算 2 份 plan 夹具 design_hash）                              ↑ 载体落地后投影才恢复成功 ⇒ 重投影只能在这里
```

⚠️ **下游级联分两类（2026-12-13 builder 实施期实测，X5 → X6 两版）**：

| 类别 | 触发源 | 失效表现 | 处置 |
|---|---|---|---|
| **输入侧**（plan 夹具的 `design_hash` / `critical_path.computed_from`） | 改 design 图 ⇒ `h(g)` 变 | plan 层回归报「计划的 design_hash 与当前设计不一致，需重算」 | **同批重算**（012 的 change 已做；change 0 的 change **必须**做 ⇒ 其 AC-C0-8 的冻结路径集须补这 2 份） |
| **输出侧**（`artifacts/**`） | 改 design 图 ⇒ `h(g)` 变 | 已提交的产物与源图脱节 | **只能在载体落地后**执行一次 ⇒ 归**最后一步**。⚠️ **change A 处不可执行**（`ADR-003` AC3：推荐源缺失 ⇒ 整次中止、**零 artifact 写出**）⇒ 「产物刷新并入每个改夹具的 change」（X5 的解法）**被证伪** |

⇒ ⇒ **BL-3 的解法（修订）**：「同批」的锚点 = **该 change 自己造成的失效**，但**只对输入侧级联成立**；输出侧级联的锚点是「**载体已落地**」⇒ **不得并入「同批」**。
⇒ ⇒ **哪一段顺序是硬的**：「change A 早于 change 0」（`ADR-003` AC7 / AC7′）与「012 早于 change 0」（`ADR-010` **AC1(b)** 的路径集相等 + 既有节点字段差异集为空）是硬的；**012 与 change A 之间的相对次序未被任何 AC 约束** ⇒ 不得当作硬约束。「change 0 早于关闭提交」由 `ADR-003` AC3 + `ADR-011` **AC8** 第 2 条共同约束。

✅ **stale 窗口（BL-6）已关闭（2026-12-14）**：起点 = `66befd0`（源图被改），关闭提交 = `09f3f40`（60 份交付包重投影；详情见下方 **BL-6** 行）。关闭判据见 `ADR-011` AC8 与 `compiler/tests/test_landing_order.py::DeliveryFreshnessTest`。

**为什么是这个顺序**（两条硬判据交叉得出）：

| 判据 | 结论 |
|---|---|
| `ADR-003` **AC7**（change A 的验收）：`Positive.test_all_cases_pipeline` 的 DecisionMatrix 步骤的**唯一**失败原因必须是 `MISSING_ARCH_RECOMMENDATION` ⇒ **change A 执行时夹具里必须还没有载体** | ⇒ **change A 必须早于 change 0** |
| `ADR-003` **AC7′**（载体落地后）：五案例 DecisionMatrix 投影**成功**且 34 项全绿 ⇒ 载体落地时投影器必须**已经**按 P3 读同空间载体 | ⇒ **change A 必须早于 change 0** |
| `ADR-010` **AC1(b)**（第 5 版）：change 0 的提交路径集**恰等于** {五份 `graph.json`、2 份 plan 夹具、`SHA256SUMS`}，且**既有节点字段差异集为空** ⇒ 第三维补齐不得落进 change 0 ⇒ **012 的 change 必须早于 change 0** |
| `ADR-003` **AC3**（推荐源缺失 ⇒ **整次中止、零 artifact 写出**）+ `ADR-011` **AC8**（已提交的旧 artifact 必须被刷新一次） | ⇒ **重投影只能在载体落地后** ⇒ ⇒ **重投影晚于 change 0** |

| 破坏方式 | 先红的判据 |
|---|---|
| change 0 排在 change A **之前** | 投影器已 fail-closed 而夹具已有载体 ⇒ `Positive` 的 DecisionMatrix **成功** ⇒ **ADR-003 AC7 先红**（且 32 项非 Positive 仍绿，红得「不显眼」） |
| 012 的 change 排在 change 0 **之后** | change 0 的提交 diff 会**同时**含「CHOICE 节点」与「24 处第三维补齐」⇒ **命中 ADR-010 AC1(b)（第 5 版）的「既有节点字段差异集为空」** + **ADR-012 AC1 的提交序断言先红**，两个 change 的归因不可分离 |
| 012 的 change 与 change 0 **同批** | 两个 change 的 diff 混在一起 ⇒ 两个 ADR 的 AC **归因不可分离** |
| 重投影排在任何夹具改动**之前** | artifact 基线与夹具不一致 ⇒ **回归红**（**ADR-011 AC8**） |
| 重投影排在 change 0 **之前** | 载体未落地 ⇒ 投影整次中止 ⇒ 重投影写出 **0 份** ⇒ **提交为空** ⇒ 「旧 artifact 已刷新」**静默不成立**（无判据先红 ⇒ 只能靠人读提交发现） |
| 012 的 change 排在 change A **之后** / 两者互换 | **无判据先红**（该相对次序不是硬约束）⇒ **不得把惯例当硬约束** |

**该顺序已在 builder 批次落成可执行断言**（`compiler/tests/test_landing_order.py`）—— 不再只靠流程约定。断言对象 = **提交序列与提交 diff**（`git log` / `git diff-tree`），**不是** ADR 文本：
- **硬约束三条**：012 早于 change 0（AC1(b)）、change A 早于 change 0（AC7 / AC7′）、change 0 早于重投影（AC3 + ADR-011 AC8）；
- **前缀性质**（防「空集判据恒真」）：后一组落地 ⇒ 前一组必须全部落地 ⇒ 守卫从第一天起就不是空转；
- **路径签名识别步骤**（不靠提交信息文本）：012 = 首次新增 `SHA256SUMS`、change A = 首次修改 `project/validate/check_artifacts.py`、change 0 = 首次修改五份主夹具、重投影 = 首次修改 `artifacts/*.json`；
- **diff 路径集断言**：012 的提交路径集**恰为** D5 / D9 的冻结集（14 个文件）；**change 0 的 diff 路径集恰等于其冻结集**（2026-12-14 由子集语义改为相等语义，并补解析级内容判据；见 010 **AC1(b）** 与 roadmap **BL-2**）；change A 的 diff 不含任何夹具；
- **级联纪律**：改主夹具的提交**必须同批**重算 2 份 plan 夹具，且**不得**同时改 `artifacts/**`（输出侧独立成提交）；
- ⚠️ **012 与 change A 的相对次序不断言**（无 AC 约束它 ⇒ 把惯例当硬约束会让守卫误红）。

## 开工门禁（ADR-design-011 §6 / AC7）

**已解除（2026-12-13）**。历史：`design-projection-hardening` 曾为 **blocked**，原因不是技术不确定，而是**同一决策存在两份互斥的落点口径**：旧 proposal 写「就地改参考树、可立即开工」，新 ADR-011 写「域实现留原处但 E2E 运行时落 `compiler/`」。两条路线同时合法会导致第一个 commit 就写错目录。

**完成度**：§6 的 **10 项全部完成** —— architect 侧 **6 项**（ADR-001 / ADR-003 / projections.md / stage-validation.md / patch-protocol.md / 共享谓词真源）、planner 侧 **3 项**（本文件、`improvement`、`design-projection-hardening/proposal.md`）、builder 侧 **1 项**（根目录 `.gitignore`，commit `5fd5b3a`）✅。
⇒ ⇒ **`ADR-design-011` 已转 `Accepted`**（2026-12-13）⇒ 门禁**已解除**，`design-projection-hardening` **已归档**（原实施计划 `.rddf/plans/design-projection-hardening.md` 已随归档清理）。⚠️ ADR-011 §6 的 `.gitignore` 行原写「（仓库根，**当前不存在**）」，已按事实改为「**已存在**」（该行是**完成度标记**，非决策内容）。

## 开工门禁（ADR-compiler-001 Prompt 制品层 / `compiler-prompt-layer`）

**已解除（2026-12-17）**。`compiler-prompt-layer` 的进入条件（来源 `ADR-compiler-001` §6 同批同步清单剩余行 + planner 立项检查）已全部完成：

1. `compiler/README.md` + `compiler/kernel/README.md`：登记 `kernel/prompt` 与 `domains/<domain>/prompts/` 边界 —— 已落地（commit `8574411`；⚠️ 归属修正：原登记为「architect 侧」，实际由 **builder** 落盘）。
2. `docs/architecture/design-e2e-patch-protocol.md`：§1 模型语义输出 / runner 回填分工、§4 `prompt_ref` / `prompt_source`、prompt 快照路径 `raw/<role>-<n>.prompt.txt`、既有「11 项」与 §1 示例计数差事实性对齐 —— 已落地（commit `8680f06`，architect）。
3. 提交未入库架构文档基线：`docs/adr/ADR-compiler-001-prompt-artifact-layer.md`、`docs/architecture/prompt-artifact-layer.md`、`docs/adr/ADR-design-011-project-layout.md` 窄修订、`.rddf/reviews/ADR-compiler-001-prompt-artifact-layer.md` —— 已落地（commit `8680f06`）。
4. 立项后回填 `ADR-compiler-001` 元数据「关联 change」行 —— 已回填（指向 `compiler-prompt-layer` 与 `compiler-prompt-domain-rollout`；其中 `compiler-prompt-layer` 的状态文字仍为「已立项 · awaiting rdd-builder P0」，已滞后于归档事实；ADR 文本维护属 architect）。

⇒ 门禁已解除，`compiler-prompt-layer` 已于 2026-12-17 归档（见 Change 表）。

## 开工门禁（ADR-knowledge-001 + ADR-compiler-002 / 两个 knowledge 域 change）

**已解除（2026-12-19）**。进入条件与完成度：

1. 两篇 ADR 起草并双审 —— 完成 ✅（`ADR-knowledge-001` / `ADR-compiler-002`，均 `Proposed`；oracle 1 轮 + critic 4 轮，第 4 轮 `APPROVE` / `mergeable: yes` / **零 BLOCKER**；审稿档案 `.rddf/reviews/knowledge-domain-architecture.md`）。
2. 4 篇机制文档落盘并同批入审 —— 完成 ✅（`docs/architecture/knowledge-e2e-{predicates,patch-protocol,stage-validation,projections}.md`；谓词真源唯一，判定式不复制）。
3. 两份 improvement 草稿起草 + **metis 独立复审**（4 组 P0 全部折进）+ `pre_create_brainstorm_check.sh` **HARD-GATE 校验通过** —— 完成 ✅（`.rddf/improvements/{compiler-gate-domain-param,knowledge-qa-e2e}.md`）。
4. **拆分裁决**（跨域门禁改造与单域实现分两个 change；顺序硬约束）—— 完成 ✅（用户 2026-12-19 裁决；依据：混在一批会破坏回滚归因，且 `ADR-knowledge-001` 回滚路径第 3 步依赖 `ADR-compiler-002` AC4 的逆序）。

⇒ 门禁**已解除**，两个 change 进入 `awaiting_builder` 队列（`proposal.md` 归 **rdd-builder P0** 生成）。

⚠️ **ADR 的 `Status` 仍为 `Proposed`**：按本仓先例（`compiler-prompt-layer` 在 `ADR-compiler-001` 为 `Proposed` 时即立项并归档），`Proposed` **不阻塞开工**；**转 `Accepted` 属 architect 动作，不在本批 AC 内**。
⚠️ 两篇 ADR 的「关联 change」行仍是 `backlog: knowledge-qa-e2e` 占位 ⇒ **立项后回填**（architect 动作；`ADR-knowledge-001` → 两个 change，`ADR-compiler-002` → `compiler-gate-domain-param`）。
⚠️ 本批 metis 复审发现**真源 `knowledge-e2e-predicates.md` §12 缺 KG4 专属反例**（现有那条只红 KG3）⇒ 列为 `knowledge-qa-e2e` 的实施任务（builder 补机制真源条目，非 ADR 决策变更）。

## backlog（登记项，来源 `ADR-design-012` §5 / critic 复审 SF5）

| # | 登记内容 | owner | 触发条件 | 回滚 / 回退路径 |
|---|---|---|---|---|
| **BL-1** | ~~`ADR-design-010` AC1(a) 基准未定义~~ | architect（010 审稿） | — | **✅ 已裁决（2026-12-14，用户批准 010 定向开轮：oracle 第 2 轮 + critic 第 4 轮）**：010 第 5 版把 AC1(a) 写死为「基线 = **010 落地 change 首个提交的父提交**」，并定性为**落地期判据、不是签批判据**。⚠️ 原登记的「回滚路径（改选读法 (a)）」**同时作废**——读法 (a)（相对 010 起草时）自 `66befd0` 起**恒假且不可恢复**（历史不可改写），不是候选读法。断言载体 = `test_landing_order.py` 对 change 0 每个提交的 `must_not_contain=[graph.schema.json]`（**不新增测试**） |
| **BL-2** | ~~`ADR-design-010` AC1(b) 的「仅」与 change 0 的既有范围字面互斥~~ | architect（010 审稿） | — | **✅ 已裁决（同上）**：AC1(b) 改写为**路径集相等 + 解析级内容判据**（010 第 5 版），并把「仅」字面原本承载的两件事分别落到明确载体上 —— 归因可分离 = 路径集相等（照 `test_012_frozen_path_set` 的 `assertEqual` 形态）；「不得夹带第三维」= **既有节点字段差异集为空**（内容判据，不是关键字文本网）。⚠️ 原登记的「拆两个提交」回滚路径**被判更差并作废**：`identify_steps` 只把**首个**改夹具的提交认作 change 0 ⇒ 拆分后第二个提交**不受任何路径集判据约束** ⇒ 拆分是削弱守卫。排序约束「012 早于 change 0」的承载 = `CONSTRAINTS` + `prefix_violations`（不是内容断言） |
| **BL-3** | `ADR-design-011` **AC8** 要求 11 份 artifact 的重投影「**与时钟注入同批**」，但重投影还会被**夹具改动**触发 ⇒ 「同批」的锚点必须覆盖两种来源 | ADR-011 的下一轮审稿 | 011 获批开新一轮审稿额度时 | **解法（2026-12-13 builder 实施期实测，X6 修订）**：把级联**拆成两类** —— **输入侧**（plan 夹具的 `design_hash`）锚点 = 「该 change 自己造成的失效」⇒ **同批重算**；**输出侧**（`artifacts/**`）锚点 = 「**载体已落地**」⇒ **只能在 change 0 之后**执行一次（**不得**并入「同批」：change A 处投影整次中止、零写出 ⇒ 重投影提交会是空的） |
| **BL-4** | ~~`ADR-design-011` AC8 的「重投影提交」归属与 `ADR-design-003` AC3 / AC7 冲突~~ | architect | — | **✅ 已裁决（2026-12-13，用户批准 oracle 第 3 轮 + critic 第 4 轮 + 复审）**：AC8 重写为「**交付包新鲜度**」的**内容判据**（固定注入串 `PROJECT_CLOCK=1970-01-01T00:00:00Z` 下重跑 `project.py` + `handoff.py` ⇒ 已提交内容必须**逐字节相等**），归属 = **载体落地后的独立关闭提交**（不得并入 change 0 / change A）；`handoff.json` **并入**该提交（60 份 = 55 artifacts + 5 handoff）；ADR-012 的三处文本差异挂 **BL-7** |
| **BL-6** | ~~**stale 窗口当前处于开启态**~~ **✅ 已关闭（2026-12-14）**：窗口**起点** = `66befd0`（源图被改）⇒ **终点** = 关闭提交 `09f3f40`（60 份交付包按固定注入串重投影，路径集 == `git ls-files` glob 全集、状态全 `M`）；产物最后一次改动停在 `b274e5a`，源图在 `66befd0`（新增 `data_ownership`）被改 ⇒ **HEAD 的 60 份交付包已与源图失配**（五案例实测：artifact 信封 `graph_hash` 与 `handoff.json` 的 `design_hash` 全部与当前 `h(g)` 不等）；既有判据（`check_artifacts` 的 `graph_hash` 断言只在就地投影之后跑、回归只判 returncode）**自证** ⇒ 从未先红 | builder（窗口登记）+ planner（台账） | 载体落地（change 0）之后 | 窗口**起点** = `66befd0`，**终点** = **关闭提交**（`ADR-011` AC8 第 2 条）。⚠️ **纯净树上的连带红（2026-12-14 实测）**：在 `git archive HEAD` 的干净副本上直接跑 `plan/tests` ⇒ **4 项红**（`同步: 计划的 design_hash 与当前设计不一致`），因为 `validate_plan.py:44` 判的是 `plan.design_hash == handoff.design_hash`而 `handoff.json` 仍是窗口内旧值；`design/run_regression.sh` 会先就地重写五份 handoff ⇒ 该红在全系统回归里被掩盖（= 自证）。⇒ 这不是新缺陷、是**本窗口的既有后果**，关闭提交落地后自动消失；但**不得**为了让纯净树变绿而手改 `plan.design_hash` 或提前刷 handoff（后者违反 AC8 第 6 条）。⇒ plan↔**图** 的绑定另有不依赖 handoff 的判据：`design/tests/test_cascade.py`。**已落成机器判据**（`compiler/tests/test_landing_order.py::DeliveryFreshnessTest`）：① 存在性（change 0 落地 ⇒ 关闭提交必须存在）；② 路径集（`diff-tree` 路径集 == `git ls-files` 的 60 份 glob 全集、状态全 `M`、不混夹具/代码）；③ 内容（固定注入串重跑 ⇒ 逐字节相等，检查**关闭提交与 HEAD 两个**引用）。窗口开启期间判据显式 `skip`（**不可判定 ≠ 通过**），并有 5 条反例自检证明「一旦可判定就能红」 |
| **BL-7** | **`ADR-design-012` 有三处文本与本仓已 `Accepted` 的 `ADR-design-011` AC8 第 6 条不一致**：§5 第 5 步仍写「五案例 × 11 份 = **55 份**」；§后果风险与 §已知限制仍写「`handoff.json` 的重导出**当前无 owner**」并把 owner 指为 change 0 / change A（恰是 AC8 禁止的两个候选） | architect（改 ADR-012 的文本） | ADR-012 下次修订时 | **当前以 AC8 第 6 条的优先级声明为准**（可执行：60 份 / 独立关闭提交 / 不得并入 change 0 或 A）⇒ 不阻断；本行只为**消掉仓内的已知文本漂移**，**不得静默** |
| **BL-8** | **010 v4 的「物化期过滤」与 schema / P7 / P2b 三者互斥（本批新发现，比 BL-1/BL-2 更硬）**：按 S4 口径求值，`case2`/`case3`/`case4` 过滤后各只剩 **1 个**候选（`O-002`），而 `graph.schema.json` 的 CHOICE 分支 `options.minItems = 2` 与 **P7** 定义 D 的 `len ≥ 2` 都要求 ≥2 ⇒ **造不出合法载体**；且被过滤出题的候选**永远拿不到 `rejected_in` 边** ⇒ 与 **P2b**（要求 violated 候选必须 `rejected_in`）互灭；而 `E_unselect` 一旦按**当前图**求值即在 S5 后恒空 ⇒ 009 条件 4 与 ADR-008 I14 **双双真空**（假绿）。⇒ 根因不是算术问题，而是 **010 从未声明夹具/载体代表哪个求值阶段** | architect（010 审稿） | — | **✅ 已裁决（同上，登记为 ADR-001 偏离 D24）**：改为「**全候选入题 + 选择期阻断 + 快照锚定披露**」——`options[]` = `OPTION` 全集；I12⑤ 改用新谓词 **P2c**（当前图口径，真源在 `design-e2e-predicates.md` §3）；披露期望集与 `expected_hash` 一律按 **P2** 在**事件快照图**上求值。实测依据：五份夹具里 violated 候选**全部**已是 `rejected_in` 主体、`selected_as` 主体均非 violated ⇒ 现数据只与「全候选入题」自洽；沙箱注入实验（全候选 + `user_chosen` + 按 §2 派生）⇒ 五图 validate FAIL=0、`project.py` 全 rc=0 | |
| **BL-9** | ~~010 §2 未规定 CHOICE 节点自身必填字段的取值来源~~ | architect | — | **✅ 已裁决（2026-12-14，偏离 **D25** / **D26**；用户定案 N1 = 「允许代决：`defaulted` 仅限 `self_approved`」）**：010 §2.1 新增「节点自身字段的三类归属」——**A 机械派生**（`id`/`options[]` 四字段/`deadline_stage`/`default_if_silent`，判据 = AC5）、**B 事件写入**（`chosen`/`status`/`info_snapshot_hash`，判据 = AC9 + I12⑨）、**C 语义内容**（`question`/`reason`/`flip_condition`/`decider`/`beneficiary`/`proxy_note`，**S4 作者写、不模板化**，判据 = AC11 形态 + I12⑦ 主体准入 + AC9 重放）。**写权**：allowlist 新增**条件化写集**（`writer=kernel` ∧ 节点满足 **P7**），值层题维持原写集（偏离 D25 的第一项）。**静默默认**：`default_if_silent` := `recommendation.option`（定义式，语料 12/12）；`status=defaulted` **仅当** G2 事件 `basis=self_approved`（无台账 ⇒ 记 `skipped`）。**新错误码**：`ARCH_SUBJECT_UNDERIVABLE`（图级：该图无 `can_express=true` 的 SH）。⚠️ 本条**不解除** change 0 的 blocked：落地还需本批的守卫与 proposal 同步 + planner 状态标记 |
| **BL-5** | **三份反例图自始 schema 拦截 ⇒ 门禁演示断言自始假绿**：`sample/graph-pregate.json` / `sample/graph-broken.json` / `case/graph-nodegate.json` 自创建起（`b274e5a`）就缺 `attributed_to` 等当前 schema 必需字段 ⇒ `validate.py:142` 提前返回、**不变量根本不执行** ⇒ 三份图的 FAIL **全是** schema 错误（18 / 17 / 22 条），**没有一条**是它们各自的指定缺陷 ⇒ `run_regression.sh` 第三节只判退出码 ⇒ **判别力为零**（`ADR-012` 的 **D7 因此判红**） | **planner / architect**（先定「指定缺陷码清单」，再交 builder 实施） | `design-adr012-data-ownership` 的 D7 闭合前 | **解法**：① **先写下**三份反例图各自应触发的**具体缺陷码**（该清单从未存在 ⇒ 正是假绿的根因）；② 由**独立 change** 基于**当前**主夹具**重建**三图并各自注入**单点缺陷**（不是给旧副本打补丁——旧副本是 schema 演进前的化石）；③ 断言**具体缺陷码**而非退出码；④ 该 change **不改** 5 份主夹具与 `SHA256SUMS`（反例图不在 ADR-011 §5 的清单内）⇒ 不与 ADR-010 AC1(b) 冲突 |

| **BL-10** | 谓词守卫 `find_copies` **跳过代码围栏**（`test_predicate_source.py:64-70`）⇒ 定义式若被抄进 fenced block 即漏判。当前引用方的围栏里只有 `E_unselect(G)` 这类**调用**、无定义式 ⇒ 暂无误判风险 | builder | 下次改守卫时 | 若要覆盖围栏，需先确认 `patch-protocol` 等文档的示例围栏不会误红；本轮不阻塞 | 
| **BL-11** | `ADR-008` **AC7** 第一半（「S5 仅新增 ADR/DESIGN **节点** ⇒ `expected_hash` 不变」）在真实 S5 **恒不适用**：S5 必然同时新增 `selected_as` / `rejected_in` **边** ⇒ 前件永不成立 ⇒ 该半句成了空判据 | architect（008 下次修订） | ADR-008 转 `Accepted` 前 | 建议前件放宽为「只新增 ADR/DESIGN 节点与 `selected_as`/`rejected_in` 边 ⇒ `expected_hash` 不变（**求值图 = 本事件快照图，见 P2**）」；⚠️ 放宽后的 AC7 **只在快照锚定下成立**，否则期望集会随时间漂移 | 

| **BL-12** | ~~**真源 P1 的定义式有 bug（与 BL-9 / D25 无关，独立登记）**~~ **✅ 已修（2026-12-15，architect 批次）**：`design-e2e-predicates.md` 的 P1 原写作 `o = c.options[c.chosen]` —— `chosen` 是**选项 id 字符串**（`'a'` / `'O-001'`）而**不是数组下标** ⇒ 照抄即炸或静默取不到值 | architect（真源修正，不属方向性选择 ⇒ **不占 D**） | **已修**（2026-12-15） | **修法（已落地）**：P1 改为「按 `option_id == c.chosen` 匹配」；同步 §1 总表 P1 行（真源小节 + 主要引用方两列）与引用方记法（ADR-008 §4 表 / AC5 改为「`option_id == chosen` 的那个 option」）；真源新增「取选项的方式」理由行 + **黄金样例行**。⚠️ **行为增量（可证伪登记）**：修正前该式在五份夹具的 **17 道带 `recommendation` 的 CHOICE（值层 12 + 架构 5）上全部落空** ⇒ `E_disclose` 恒空 ⇒ I14 / I13 期望集恒空（静默真空）；修正后 **17/17 取回命中**，而 **`E_disclose` 的行数仍 = 1**（`case` 的 `C-002`→`R-002`）。按真源 §12 第 4 条属**恢复既有定义** ⇒ **不登记 D 条目**（文本证据：ADR-008 §1 事件样例 + 其 AC6 + 既有实现 `validate.py:361` 三处先行文本）。审稿留痕见 `.rddf/reviews/bl16-bl12-truth-source.md` |

| **BL-13** | **值层题的 `info_snapshot_hash` 缺失仍是静默 skipped**：`I12⑨` 只限架构题（偏离 D25 的作用域纪律），而 **I14** 对**每个** `status ≠ pending` 的 CHOICE 求值 ⇒ 值层题缺该字段时，I14 不可判且无人报错（`validate.py` 对它零检查） | architect（ADR-008 侧） | ADR-008 转 `Accepted` 前 | 与 BL-12 同类（**真源/实现缺口**，不属方向性选择 ⇒ 不占 D）；修法与 `ADR-008` I14 的实现同批（`validate.py` 增「非 pending 缺 `info_snapshot_hash` ⇒ FAIL」） | 

| **BL-14** | **值层题的同类字段（`question`/`recommendation.reason`/`flip_condition`/`proxy_note`）无内容判据**：010 §2.1 的 C 类判据**只裁决架构选型题**，值层题（既有 **12 道**）的同名字段既无形态判据也无引用判据 ⇒ 同一张图内两类题的内容可信度判据不对等。本文**无权**替值层题裁决其判据状态（critic 第 7 轮 S3） | architect（ADR-008 / ADR-001 侧） | 与 **BL-13** 同批处理 | 解法候选：把 C 类判据**扩展到值层题**（则既有 6 条非空 `proxy_note` 与既有 `question` 文案会先红 ⇒ 需一次性裁决「值层题题面需要多可信」）；或明文把值层题的这些字段标 `advisory` 并写进发布链的「不可判定 ≠ 通过」 | 
| **BL-15** | **投影器跨进程字节不确定**（实施期发现，2026-12-14）：`project.py` 生成 `deal_breakers` 时迭代**集合** ⇒ 迭代顺序随进程 `PYTHONHASHSEED` 变 ⇒ 同一候选违反 ≥2 条硬约束的图（`sample` 的 `O-003`、`case2` 的 `O-003`）两个独立进程投影**不逐字节一致** ⇒ 激活中的 `ADR-011 AC4(b)` 不满足、关闭提交的内容判据**红且不稳定**（6 跑 5 红 1 绿）。缺陷**先于**本 change 存在（载体落地前投影按设计 fail-closed ⇒ 该判据从未执行） | builder（已修） | — | **✅ 已修（2026-12-14，用户裁决「就地修复」）**：提交 `abadd36`（`for d in hard` → `for d in sorted(hard)`，**一行**，语义不变：breakers 是集合语义、顺序无语义），落在 change 0 窗口**之前**；交付包与关闭提交据此重生成。判据载体 = `compiler/tests/test_landing_order.py::DeliveryFreshnessTest::test_closing_commit_content_matches_reprojection`（连跑 6 次全绿）。证据见 `.rddf/reviews/design-adr010-carrier-discovery.md` |
| **BL-16** | ~~**`ADR-010` §2 的 `difference` 派生规则有两处未写死**~~ **✅ 已修（2026-12-15，architect 批次）**：① 集合元素的**连接符**；② **`+` / `-` 各装哪一侧**（只写了「相对推荐项的集合差」这一**基准**） | architect（真源补齐，不属方向性选择） | **已修**（2026-12-15；**机器载体**仍属 `design-e2e-runtime`） | **修法（已落地）**：ADR-010 **§2 补 ⑥⑦⑧⑨⑩**（连接符 `", "`；方向 `+` = 本候选多出 / `-` = 本候选缺少，两侧都相对推荐项；原样输出；只呈现两维（第三维 `data_ownership` 归 P9）；占位串 `"待派生"` 为哨兵值）+ **② 改为 Unicode 码位序** + **§1 三步序列**：因 `difference` 的基准属 ②，① 不可派生 ⇒ 派生**移到 ③**（与 `default_if_silent` 同批回填全部 `options[].difference`），① 写占位串；**§6 增哨兵发布门**（S5/S7 仍有 `"待派生"` ⇒ FAIL ⇒ 回 S4 物化，不 reopen G2）；**AC5 与三态表**：difference 半边归 `[待实现:design-e2e-runtime]`；**黄金样例** = 五图 45 个派生值（逐字节核对 45/45 相等）。⚠️ **同批同步**：patch 协议 §3（三步 + op 寻址约定 + 中间态）、ADR-001 **D21** 口径。审稿留痕见 `.rddf/reviews/bl16-bl12-truth-source.md` |
| **BL-17** | **值层题 `chosen ∉ options[].option_id` ⇒ `E_disclose` 恒空且无判据拦**：既有实现 `workflow-transformer/design/validate.py:360-362` 按 `option_id == chosen` 匹配 ⇒ **悬空 `chosen` 静默通过**；而 **I12③ 只限架构选型题（P7）** ⇒ 值层题**无任何覆盖** ⇒ 图可带着一个不存在的 `chosen` 走到 S7 而无人报错 | architect（ADR-008 侧；与 **BL-13** 同批可处理） | ADR-008 转 `Accepted` 前 | **修法**：① 在真源 P1（或 ADR-008 的 I14）登记「`chosen` 悬空 ⇒ 该题**不产出**期望行且**必须**报 FAIL（不得静默跳过）」；② 与 **BL-13**（值层题 `info_snapshot_hash` 缺失静默 skipped）同批裁决「值层题的**缺失语义**统一口径」。⚠️ 2026-12-15 由 BL-12 的修正**暴露**（修正前该式恒空 ⇒ 悬空与命中不可区分 ⇒ 问题被掩盖）；**本批只登记，不裁决** |
| **BL-18** | **架构选型题 ① 的空串占位清单含内核**无权写**的三个字段**：`ADR-010` §1 与 patch 协议 §3 的 ① 要求以**空串**占位满足 CHOICE `required` 的 `question`/`decider`/`beneficiary`，但**内核写集不含 C 类四字段**（ADR-010 §2.1 / allowlist `conditional_grants`）⇒ 按协议「任一不满足 ⇒ 整包拒绝」，**① 信封会被鉴权拒**；若改由 ② 写，则 ① 的节点不满足 `required` | architect（ADR-010 §1 + patch 协议 §3 的协议面；**v5 既有**，非本批引入） | `design-e2e-runtime` 立项前 | **修法**：① 的占位清单只保留 `default_if_silent`（内核确有写权）；`question`/`decider`/`beneficiary` 归 ② 写，并注明 ① 的 L1 **只校验本信封已写字段**（协议已有此规定，可容纳 ① 节点暂时不完整）。⚠️ **本批只登记**（critic 判为 v5 既有、不阻断本批两个目标） |
| **BL-19** | **ADR-002 转 `Accepted` 的独立取证项（原 `design-e2e-runtime` R7）**：在**真实宿主环境**留一条 `backend == "host-session"`、`backend_source == "default"` 且确有 `session_id` 的验收记录（ADR-002 AC-B2 / S4）；⚠️ 本机 `opencode` v2.4.1 无「按会话禁工具」入口 ⇒ P-2 不可判定 ⇒ 默认后端如实判为不可用（未伪造）；CI 无宿主 ⇒ 不得以跳过算绿 ⏳ **2026-12-20 更新**：llm-api 真模型主干已通（证据路径 = `examples/design-e2e/evidence/vertical-slice-20261220/`）；`backend == "host-session"` + `backend_source == "default"` 取证形态**仍未闭合**，归另立 change + architect 开放项 | architect / planner（ADR-002 转 `Accepted` 的判定权在 ADR-002） | ADR-002 转 `Accepted` 前 | **用户裁决（2026-12-15）**：从 `design-e2e-runtime` 的 AC 拆出为 ADR-002 的独立取证项；不阻断本 change 归档。⚠️ 取证需要提供「按会话禁工具」能力的宿主环境与凭据 |

## 外部待决（architect）

- **已起草**：**ADR-design-002**（执行后端）—— **2026-12-14 起草，Status=`Proposed`**（转 `Accepted` 的硬前置 = 至少一条 A 后端真实 run；该取证项已按用户 2026-12-15 裁决**拆出**为独立取证项，登记见 **BL-19**；ADR-002 自有判定权，不代判）。
- **已转 `Accepted`（2026-12-22 转正批次）**：**ADR-design-004**（`created_at` 规范化：UTC 秒精度 + `created_at` 移出哈希域；落地 change `design-created-at-normalization` 已立项并归档（2026-12-22；`.rddf/reviews/design-created-at-normalization-verify.md` AC 9/9 pass））、**ADR-design-005**（`handoff` / J1–J7 **不并入 S7**；无独立实施 change）、**ADR-design-007**（落盘命名空间：`docs/generated/<project_key>/<category>/…`；落地 change `design-doc-projection` 已归档 2026-12-22）。起草审稿报告 `.rddf/reviews/ADR-design-{004,005,007}-*.md`；转正审稿报告 `.rddf/reviews/ADR-design-004-005-007-acceptance-review.md`。
- **已起草、Status 仍 `Draft`**：ADR-design-003 / 008。（**010** 与 **011** 已 `Accepted`；**012** 为 `Proposed` 且其 change **已实施**。）
  - **008**（闸门披露）决定条件 6 的 (b) 半边；**010**（选择载体）是 change 0 的内容；**012**（数据归属载体）是 change `design-adr012-data-ownership` 的内容（**已实施**）；**011**（目录边界）的 §6 清单是 change A 的开工门禁（**10 项已全部完成 ⇒ 只差 Status 转换**）。
- ⚠️ **003 / 008 维持「不推进 Status」；010 已转 `Accepted`（2026-12-14）**：003 / 008 仍按「不用加审轮次收敛、用落地红灯判分」的方针（003：oracle 2 + critic 3，额度已尽）。**010 已按用户批准开定向轮**（oracle 第 2 轮 + critic 第 4 轮，两轮均 `REJECT`）⇒ 该方针在 010 上被「用户显式批准开轮」替换：BL-1 / BL-2 / BL-8 的判据缺陷已在 010 第 5 版写死，但 010 的签批判据 S1–S4 仍有两道门（BL-9 + §8 planner 行的状态标记）⇒ **（2026-12-14 更新）010 已转 `Accepted`、change 0 已实施**（`c4fe6d2` + `09f3f40`）、change A 亦已实施 ⇒ 本段关于「010 仍为 `Draft` / change 0 与 change A 维持 `blocked`」的表述**已过期**，仅留作追溯。其条款在各自 `Accepted` 前只按 improvement 的降级口径引用的口径**仍然有效**（历史登记）。
  - ✅ **011 已转 `Accepted`（2026-12-13）**：其 §6 清单**10 项全部完成**，且 **BL-4 的 AC8 归属冲突**已按用户批准开轮裁决（oracle 第 3 轮 `APPROVE` → critic 第 4 轮 `REJECT`（1 BLOCKER）→ 复审 `APPROVE_WITH_CONDITIONS` / `mergeable: yes`，零 BLOCKER）。**转 Accepted 的依据** = 其 §6 与 AC7 的十项完成 + 审稿闭合，**不适用**「真实模型垂直切片」（该条是 `ADR-001` 自身的自指签批判据，且 oracle 的裁定范围为 ADR-001/003/009；否则 change A → 垂直切片 → Accepted → change A 成环）。
<!-- AUTO-INDEX -->

## Fragment Index (auto-generated)

### Phases
- `phase-1` — design-e2e

### Features
- `feat-compiler-prompt-layer` — compiler-prompt-layer (refs: phase-1)
- `feat-design-e2e-runtime` — design-e2e-runtime (refs: phase-1)

### Objectives
- _(none)_

