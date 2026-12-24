---
name: unified-layer-stack-poc
priority: P1
phase: phase-1
category: core-impl
type: feature
状态: "✅ **已完成并归档**（2026-12-24 归档） · 原记录：已批准 · **归档后审计修复并重验通过**（第 3 轮，`.rddf/reviews/unified-layer-stack-poc-verify.md`；第 2 轮 PASS 属漏检已作废）"
优先级: P1
主题: design-e2e
依赖: ADR-knowledge-002, ADR-knowledge-003, ADR-knowledge-004, ADR-knowledge-005, ADR-design-011,
  ADR-knowledge-001
来源: 用户 2026-12-24 逐项裁决的 4 项决策 + architect 修订轮双审闭合的 4 篇 ADR（`ADR-knowledge-002`～`005`，均
  Draft）
生成时间: 2026-12-24
roadmap_ref:
  project_id: design-e2e
  phase: phase-1
revision_count: 1
last_feedback_id: feedback-20261224-001
last_feedback_at: '2026-12-24T10:13:55+00:00'
feedback_status: needs-revision
---

# unified-layer-stack-poc

**主题**: design-e2e

## 架构依据

- **`ADR-knowledge-002`**（`Draft`，修订轮 oracle 3 轮 + critic 1 轮闭合）：Unified Layer Stack PoC 的融合拓扑与边界——L0 为 research L0 结构解析/冻结网关 + L1–L6 六个处理层、七维 Gate；控制骨架统一 + 双类型对象流（`knowledge_objects` / `design_objects`）；层职责子集 + 共享 Block 骨架；有界重编译主环 + 知识定向变异保护环（路线 C）；未审核模型世界提议走**层外 hypothesis side channel**，不进 `assess`、不可发布；发布对齐现有 `examples/design-e2e` 同级终态链并标 `s7_release=not_evaluated`；诚实委派策略状态（CHOICE `defaulted`、ADR `accepted`/`approved_by=self`）；最小权威 Store + run 内派生论证图；sidecar `Bundle`/`Report` 唯一桥接、不写 `EXT`/`DRIVER`。审稿留痕：`.rddf/reviews/ADR-knowledge-002-unified-layer-poc-architecture-revision-review.md`。
- **`ADR-knowledge-003`**（`Draft`，同上闭合）：支持证书与确定性 `assess()` 合同——双叶 sum type（`DocumentObservedLeaf` / `ReviewedExternalPremiseLeaf`）+ K68 的 PoC 特化声明；唯一聚合顺序（四分支攻击聚合）；`AssessResult` 封闭 DTO；纯函数接口与自包含快照（`target_id` + `frozen_snapshot` + `context`）；与 Gate、提交和 world 使用审计的边界。审稿留痕：`.rddf/reviews/ADR-knowledge-003-unified-layer-certificate-assess-revision-review.md`。
- **`ADR-knowledge-004`**（`Draft`，同上闭合）：最小持久 Store（`sources/claims/turns/governance/world/proposals/world_usage_log`）+ 与 research `knowledge_store_spec.md` §3.1 的**完整目录差异集**；`RuleBinding` 封闭 12 键 schema；跨域桥接（`KnowledgeConstraintBundle` → `BundleView` → prompt K2 → 模型输出 → `DesignGroundingReport` → Gate）；`official → staging → release` 原子状态机与单文件 `draft/diagnostics.json` 隔离。审稿留痕：`.rddf/reviews/ADR-knowledge-004-unified-layer-store-lifecycle-revision-review.md`。
- **`ADR-knowledge-005`**（`Draft`，同上闭合）：`UnifiedRunEnvelope` 包络；纯函数 `GatePolicy` 与预注册义务全集（`FrozenMandatoryPool` + 逐命题策略 + `expected_choice_ids`）；单命题可锁谓词；诚实委派策略状态与提交权限；`UL1–UL6` 谓词与原域检查分工；双层验证矩阵（第一层固定响应注入的确定性门禁矩阵 `M0–M12`、第二层真实 LLM E2E 表现对照）与显式语义盲区。审稿留痕：`.rddf/reviews/ADR-knowledge-005-unified-layer-gate-verification-revision-review.md`。
- **谓词真源**：`docs/architecture/unified-layer-poc-predicates.md`——`UL1–UL6` 的**唯一判定式真源**（`UL1` 命名空间与分支污染隔离、`UL2` 角色轮次上下文闭包、`UL3` 规则绑定权威与义务全集闭合、`UL4` Gate 重算与发布产物一致性、`UL5` 命题—证书—目标绑定、`UL6` 确定性重放）。**§1 编号表与 §3 判定式字节未变**（机械证明见 ADR-003 修订审稿报告 §9）。
- **`ADR-design-011`**（`Accepted`）：目录边界与单实现纪律。`poc/unified-layer-stack/` 是其目录清单的**有界实验根补充**——不放宽 `compiler/` 与 `workflow-transformer/` 的任何禁令、不修改二者现有代码职责、不允许生产消费者直接依赖 PoC 内部模块；单实现纪律同样适用于 `poc/`。**本 change 不修改 ADR-011 正文**（见 D3）。
- **`ADR-knowledge-001`**（`Proposed`）：legacy knowledge QA 接地边界**继续有效**，本 change 不得作废它；PoC 不得降低其既有回归门禁。

## 固定输入（D 决策）

> 2026-12-24 用户逐项裁决 + planner 依 metis gap 分析补入 D5–D8。以下为**封闭表，实施方不得自行另选**；若某项确需改动已签批 ADR 的判定式，属 `design_drift`，必须停手上报（`rddf feedback add --kind ac-fail`），**不得**在 PoC 内静默选边。

| # | 决策 | 定案 |
|---|---|---|
| **D1** | `world_conflict` 攻击强度来源 | **选项 a**（用户裁决）：首版评估图入口显式拒绝 `world_conflict` 边，报 `unsupported_conflict_type`；冲突只在 **run 内** `derived/governance/world_conflicts.json` 登记（**不进 Store、不建 Store 目录**、`review_queue` 不兼收冲突）；以**未消解世界冲突索引**（`frozen_snapshot` 的独立门禁输入，**不是论证边**）使受影响目标返回结构化输入错误 ⇒ 该命题无证书 ⇒ 门禁不可锁 ⇒ 不进 staging、无 `release/`。**代价（已知残留）**：未消解冲突**不跨 run 继承**；触发条件 = 未消解冲突必须跨 run 继承并可被人工处置 ⇒ 须另立 ADR 扩展 Store 合同。**选项 b（经审核的显式 `attack_base`）已被否决**，两条代价见 `ADR-003` K72 特化块 |
| **D2** | 非架构 CHOICE | **首版发布目标图只允许唯一 P7 架构选型 CHOICE**（用户裁决）：`type=="CHOICE"` 的节点集合必须**恰等于** `expected_choice_ids`（基数 1）；物化器写入任何状态**之前**先做 staging 前置检查，不满足报 `unsupported_choice_set` 且**不进入物化、不进入 staging**；原域 I5（全量 `validate`）保留为兜底。多 CHOICE 扩展须另立决策（须把所有 `expected_choice_ids` 纳入**同一个**确定性物化器，并另配测试） |
| **D3** | `ADR-design-011` 窄扩展留痕 | **不修改 ADR-011**（用户裁决；该 ADR 为 `Accepted` 且其审稿预算已尽）：留痕落 `ADR-knowledge-002` 元数据「用户裁决」行 + 决策五第 2 条 + 后果章「**已知残留**」（含触发条件：`poc/` 脱离 PoC 定位成为常驻仓库布局 ⇒ 必须回头修订 011 §1 清单并按其 Status 行另获用户批准开新一轮审稿）。**不放宽** ADR-011 的任何目录禁令、单实现纪律或 `compiler/` / `workflow-transformer/` 职责边界 |
| **D4** | 审查预算与 ADR 稳定性 | 修订轮 oracle 3 轮（含 1 轮经用户批准的极窄闭合确认）+ critic 1 轮（`APPROVE` / `mergeable: yes` / 零 BLOCKER）已闭合。**实施窗口内 `docs/adr/ADR-knowledge-00{2,3,4,5}-*.md` 与 `docs/architecture/unified-layer-poc-predicates.md` 零 diff**；任何需要改 ADR 判定式的需求按 `design_drift` 上报，不在本 change 内自行修改 |
| **D5** | **PoC CLI 退出码契约**（metis 补入） | `python3 poc/unified-layer-stack/run_poc.py verify --matrix <NAME> --out <dir>`：**0** = 全部期望匹配、**1** = 有不匹配（且必须打印具体不符项与期望机码）。`python3 poc/unified-layer-stack/run_poc.py run --scenario <ID> [--live] --out <dir>`：**0** = 成功发布（`release/` 存在且原链全绿）、**3** = **按门禁合法阻断**（无 `release/`、有可核对诊断）、**2** = 输入/配置非法、**1** = 内部异常或子进程未预期失败。**所有 AC 的「期望退出码」一律用 `verify`**（0/1），并对「应被阻断」的夹具**额外**断言 `run` 的 rc=3 —— 防止把崩溃或配置错误当成「成功拦截」 |
| **D6** | **roadmap 挂载点**（metis 补入） | `phase-1` + 主题 `design-e2e`；**不新建 feature fragment、不新建 phase**。理由：PoC 是 `ADR-design-011` 下的**临时有界实验根**（D3），把临时实验根写进 roadmap 主题索引等于预埋一个将来要拆的结构；若 `poc/` 转常驻布局，则按 D3 的触发条件同时另立 feature fragment 并修订 011 |
| **D7** | **change 粒度**（用户裁决） | **单 change** `unified-layer-stack-poc`（不拆）。与 `ADR-knowledge-002` §五.6 的**原子回滚单位**（ADR 组 + 谓词真源 + `poc/` + 专属守卫）一致，无跨 change 的契约验证窗口；单 change 规模落在本仓既有最大 change 量级内。实施在 change `tasks.md` 内分 6 阶段：①骨架+Store+子进程适配器 → ②纯函数 `assess` + `RuleBinding` → ③`GatePolicy` + sidecar 桥接 → ④离线 G1–G8 与 M0/M1/M2/M8 固定响应注入矩阵 → ⑤路线 C 修复环 + 知识定向变异环 → ⑥真实无工具 LLM 第二层对照 |
| **D8** | **未决实现级歧义的归属**（metis 补入） | 以下歧义**全部钉进 change `design.md` 的 D 表**（每条给出唯一实现口径 + 唯一落点 + 引用到对应 AC），**不改 ADR**、**不留给实现方临场二选一**：`effective_gate` 由谁设置（冻结输入 vs 上一层派生）；层位 Gate 不足时「不运行该层 / 运行但 `bit=false`」的产物形态差异；`LayerNorm` 每层校验哪些契约字段；残差流哈希链算法与对象 ID/追加格式；attempt 粒度（是否含单角色 prompt 重试）、混合失败（L4 类 + L5 类）时的重入层级、仅 L5 重入是否重跑 L4 预检与是否消耗 `max_candidate_attempts`、`repeated_failure_fingerprint` 的「连续两个」是否把初始候选计为第 1 个、诊断用 `provisional_draft=true` 的 author 调用是否消耗预算；canonical JSON 参数与 `result_hash` 的定义（DTO 内字段 vs 对整份 canonical 输出的哈希）；`Bundle` / `BundleView` / `Report` 的封闭键集与各自绑定的哈希；`assessment_occurrence_id` 的生成输入须能区分「同一命题在预门禁与 staging 物化后的两次评估」；`world_conflict` 的目标命中口径（`target_claim_id` 与 `assess` 的 `target_id`/命题 ID 的映射关系、是否沿支持前提闭包命中、登记时点）；同一命题被多个 `(choice_id, option_id)` 或不同 `certificate_policy` 引用时的键与 occurrence/usage 独立性；`not_applicable` 的载体位置（`applicability_results` / envelope 顶层 / 独立集合）；子进程适配器的错误分类码与是否重试/是否消耗预算 |

### 必须吸收的审稿 SHOULD_FIX / NIT（逐项落点，实施方不得自行猜解）

| 来源 | 条目 | 落点 |
|---|---|---|
| `ADR-003` critic | `certificate_policy` 输入通道未定义 | `ADR-003` §四（`context.certificate_policy` + `proposition_policy_ref`，§四为唯一真源）+ §五（纳入 `assessment_input_hash`）+ §三（`trace` 固定含 `assessment_input_hash` 与 `proposition_policy_ref`）→ **AC-8** |
| `ADR-003` critic | `base_support=="open"` 时攻击比较二义 | `ADR-003` §二.7 四分支穷尽互斥 → **AC-7** |
| `ADR-003` critic | `world_conflict` 攻击强度未定义 | `ADR-003` §二 K72 PoC 特化块（D1）→ **AC-7** |
| `ADR-003` critic NIT | `conflict_witnesses[]` 字段构成未定义 | `ADR-003` §三 固定 5 键 `{claim_or_world_ref, role, base, citation_refs, world_citation_refs}` → **AC-8** |
| `ADR-003` critic NIT | 失效 `world_ref` 的使用审计范围 | `ADR-003` §三（已解析但因过期/撤回/取代失效的引用**进**使用审计，用途标 `evaluated_invalid`；完全未进入 trace/证书的检索未命中项不写记录）→ **AC-8** |
| `ADR-005` critic | 非架构 CHOICE 的决议状态由谁物化未闭合 | `ADR-005` §二.3 + §三 前置检查 + 选项 F（D2）→ **AC-7** |
| `ADR-005` critic | AC 缺「命令 + 退出码 + 哈希」 | 本提案 `## Acceptance` 的四元组表 + D5 退出码契约 → **全部 AC** |
| `ADR-002` critic | `preselection_policy` 偏离四元组未裁决 | `ADR-002` §6.1.2（合法取值退化为单一绑定 `recommendation.option`；非法判定＝缺失或不属该 CHOICE 的 `options[].option_id` 集合 ⇒ `no_preselected_option`；无策略偏离分支）→ **AC-2** |
| `ADR-002` critic | 干净分支漏 `injected` 维度 | `ADR-002` §四（统一写为 `T = ∅`，含 `injected_proposal_hashes = ∅`）→ **AC-4** |
| `ADR-002` critic NIT | 知识平面 `C*`「等」字开放 | `ADR-002` §三（封闭枚举以运行 manifest 为唯一真源）→ **AC-2** |
| `ADR-002` critic NIT | L1 层位粒度措辞 | `ADR-002` §一（该层任一所需目标范围未满足即层位 `bit=false`）→ **AC-2** |
| `ADR-004` critic | PoC Store 裁剪声明不完整 | `ADR-004` §二 完整目录差异集（`edges/concepts/norms/inferred/current_view` 缺席、`documents→sources` 改名、`arguments` 裁剪、另增 `proposals/`）→ **AC-9** |
| `ADR-004` critic | AC-MAP-1 vs AC-MAP-7 消歧 | `ADR-004` AC-MAP-1（后续**新 run / 新读取消费事件**）与 AC-MAP-7（**已完成 run** 仅凭内嵌冻结快照离线重放）→ **AC-9**、**AC-10** |
| `ADR-004` critic | `RuleBinding`「至少含」与「封闭」两读 | `ADR-004` §三.2 顶层键精确 12 个 + `additionalProperties:false` + 未知顶层键 schema 阶段硬拒 vs 业务 `unknown` 二分 → **AC-9** |
| `ADR-004` critic NIT | 治理记录未绑 `base_view_version`/`turn_id` | `ADR-004` §一 → **AC-9** |
| `ADR-004` critic NIT | 后果段未引用 ADR-002 §五.6 回滚单位 | `ADR-004` 后果章 → 本提案 `## Impact` |
| `ADR-004` critic NIT | quarantine `loop_stop_reason` 措辞暗示多分支 | `ADR-004` §四.2（恒为 `publishable_candidate_found`）→ **AC-10** |
| `ADR-003`/`ADR-005` critic NIT | `review_status` 取值域未写死（`ADR-003:125`） | **只在 change `design.md` 钉为 `pending_review`**（沿用 K72 边 status 域；首版恒为未消解），**不重开 ADR** |
| `ADR-002` critic NIT | 决策一 L5 表格单元格信息密度偏高 | 纯可读性，**不修**；记入 notes |

## 范围

- **In Scope**：
  - 新建 `poc/unified-layer-stack/`：`unified_layer_poc/`（编排、层、Store、`assess`、bridge、gate、适配器、UL 谓词实现）、`schema/`、`prompts/`、`config/`、`fixtures/`、`tests/`、`run_poc.py`（唯一入口）、`reports/`（验收产物）。
  - L0–L6 七层骨架与七维 Gate / 七位 `capability_bitmap`；双类型对象流；层职责子集 + 共享 Block 骨架。
  - 最小持久 Store（PoC 合同，与 research 的完整差异集见 `ADR-004` §二）+ run 内派生论证图快照 + sidecar `Bundle`/`Report` 单向桥接 + 子进程适配器（design/knowledge 两域各一，JSON stdin/stdout、`PYTHONDONTWRITEBYTECODE=1`、隔离 cwd/`sys.path`）。
  - 纯函数 `assess()`（四分支攻击聚合、双叶证书、逐命题策略证人选择、`AssessResult` 封闭 DTO、`trace` 策略指纹）；`GatePolicy`（预注册义务全集 + 适用性前置 + 单命题可锁谓词 + 四元组一致 + 唯一 P7 收窄）；`RuleBinding` 封闭 12 键求值器；`UL1–UL6` 唯一实现。
  - 诚实委派发布状态物化（CHOICE `defaulted`、ADR `accepted`/`approved_by=self`）、`official → staging → release` 原子链、`draft/diagnostics.json` 单文件隔离、`quarantine/failed-staging-*/QUARANTINE.json`。
  - 路线 C 有界跨层重编译主环 + 知识定向变异保护环；第一层固定响应注入的确定性矩阵（G1–G8、M0–M12）；第二层真实无工具 LLM 对照（**非阻塞**）。
  - 专属守卫：`poc/unified-layer-stack/tests/test_guards*.py`（9 条结构守卫 + 「关掉它测试必须红」自检）+ 扩展既有 `compiler/tests/test_single_impl.py` 的扫描面到 `poc/**/*.py`。
- **Out of Scope**：
  - 不改 `docs/research/`（冻结导入快照，U3=A）；不改 `ADR-knowledge-00{1,2,3,4,5}-*.md` 与谓词真源的**正文**（D4：任何需要改判定的需求走 `design_drift` 上报）；不改 `ADR-design-011`（D3）。
  - 不改 `compiler/` / `workflow-transformer/` / `examples/` 的**生产代码与 schema**；不引入 `EXT`/`DRIVER` 投影；不实现原生 S7/G1/G2/I12–I14（`s7_release=not_evaluated`）；不实现完整 research Store（六视图、全量治理队列、派生图缓存、L5/L6 审核平台）。
  - 不做多架构 CHOICE、不做 `preselection_policy` 偏离分支、不做 `world_conflict` 冲突派生档位（D1/D2）；不引入第三方依赖；不把 `run_poc.py` 做成产品 CLI。
  - 不改 `ADR-knowledge-001` 及其 legacy `workflow-transformer/knowledge` 实现。

## 关键场景

> **边界与失败总则**（详细夹具留给 change `design.md`，此处只定行为口径）。下列 12 组是本 change 必须处理正确的关键场景；每组给出「预期行为 + fail-closed 产物形态」。

- **空图/空运行**：空 `input_manifest`、空 `sources/claims/world`、空 `official/`、`compiled_target_ids=[]`、没有任何 `CHOICE`/`ADR`/命题 —— 须区分「合法空知识 baseline」与「配置缺失」并写死对应 rc/错误码；`assess` 在空 `compiled_target_ids` 返回 `not_compiled, grade=None`，快照缺字段则结构化输入错误。
- **空集不得真空真**：空 `expected_choice_ids`、空 `ExpectedB`、空 `required_propositions`、空 AND 前提、空攻击集、空 `top_base_paths` —— 必须区分「合法空知识 baseline」与「配置缺失」，后者**硬拒**（不得 `all([])` 判真、不得「没找到冲突」判无冲突）。
- **子进程与宿主边界**：超时被杀、非零退出、崩溃、stdout 混入日志、坏 JSON、输出超大小上限、cwd/`PYTHONPATH` 污染、域目录出现 `.pyc` —— 一律分类为**结构化错误**，不与「门禁合法阻断」混用（`run` rc=1 vs rc=3）。
- **模型输出边界**：非 JSON、截断 JSON、合法 JSON 但 schema 错或含未知顶层键、patch 试图写 `CHOICE.status/chosen`、`ADR.status/approved_by`、`world_tier`、空 ops —— 整批拒绝，**不得部分落图后继续**。
- **Store 边界**：并发 `put_if_absent` 竞态、写一半崩溃、原子 rename 失败、预存在 `release/`/`staging/`、`run_id` 重用、只读 `store_root`、写失败 —— 阻断发布且不留半正式产物。
- **world 生命周期边界**：评估期间撤回/取代/过期、`valid_until` 恰等于 `evaluation_time`、时区/DST、`as_of` 晚于评估时点、`review_record` 为空 —— 已冻结快照的旧 run 重放**结果不变**，新 run 按新 `registry_version` 阻断。
- **多对象关系边界**：多个命题共享同一目标、同一命题被多个选项/策略引用、同一 claim 出现在多个图/多个 run、同一 `world_ref` 在单次评估多条路径重复出现、ID 归一与去重顺序 —— 键口径见 D8。
- **大图与资源边界**：节点/路径爆炸、超深循环、超过预算 —— 返回结构化资源错误，**绝不**静默截断子图后返回与完整图等价的结果。
- **CHOICE/ADR 结构边界**：0 个或多个 P7 CHOICE、额外非架构 CHOICE、`recommendation.option` 缺失或不属 `options`、多个 `selected_as`、悬空 `chosen`、0 个或多个 ADR、首 ADR 为 `proposed`/`human`、重复 `selected_as`/`rejected_in` 归属 —— 一律按 D2 与 ADR-005 §二.3 的四元组规则判失败并给具体机码。
- **失败现场边界**：原生脚本失败但已生成 `handoff.json`、报告文件缺失或坏 JSON、quarantine 缺 `QUARANTINE.json`、手工创建空 `release/`、`draft/` 出现裸 artifacts 或裸 `handoff.json` —— 一律判失败并给具体机码。
- **重放边界**：`telemetry`（墙钟/耗时/token/金额）**在哈希域外**；set/dict 迭代顺序、locale、路径绝对化、临时目录名**不得**进入产物；`evaluation_time` 固定但 `timezone` 缺失/非法 → 结构化输入错误。
- **真实模型边界**：HTTP 超时、空文本、限流、凭据缺失 —— 默认门禁不得 skip 当绿，也不得因缺凭据使第一层确定性验收失败（第二层为非阻塞对照，见 AC-15）。

## Why

**要证明的是「知识确实约束了编译」，不是「流程跑通了」。**

如果每条臂各自造候选，即使所有结果都正确，也**没有因果证明力**——无法排除「结果差异来自候选不同」。因此本 PoC 的主证据必须是：**同一候选、同一 fixture、同一固定模型响应下，只改变受治理知识输入，就产生可机判的结果翻转**（M0 可发布 / M2 同一候选被拦），且每次判定可追溯到具体的 `binding_id`、`rule_version`、`source_anchor_hash` 与 `assessment_input_hash`。

「可证伪」在这里指**反例判别力**，不是「有测试」：每个守卫必须能证明「去掉守卫会变红」，每个反例必须断言**具体机码**而非「非零退出」，且必须排除**空集合平凡通过**（`all([])` 为真、没检索到冲突即视为无冲突）。

同时，发布语义必须是**真实原生命令链的产物**——`release/handoff.json` 由未修改的 `validate / project / check_artifacts / ledger / check_ledgers / handoff / check_handoff` 链产生并能被 `check_handoff.py` 接受；PoC 的委派与范围元数据只进 manifest/envelope，**不得污染原生 `handoff.json` schema**。失败必须 fail-closed：不留任何公开可见的正式产物，诊断包可读、可核对、带真实失败原因。

## What Changes

**只写模块级落点与契约指针；完整 DTO JSON Schema、逐层对象字段表、`LayerNorm` 细则、重试算法伪代码、prompt 文本、fixture 内容、内部类名与实施步骤顺序一律留给 change `design.md`。** 尤其**不得**把 `UL1–UL6` 判定式或 `assess` 的证书代数抄进本提案（那会制造第二真源，违反 `ADR-011` 的单实现纪律）。

| 模块 | 落点 | 契约指针（只引用，不复制） |
|---|---|---|
| 骨架与编排 | `poc/unified-layer-stack/unified_layer_poc/{orchestrator,layers}.py` + `run_poc.py` | `ADR-002` §一（层编号 / 共享 Block / 双类型对象流）、§五（目录与运行落点） |
| 最小 Store | `unified_layer_poc/store.py` + `schema/store.schema.json` | `ADR-004` §一（目录与合同）、§二（完整 research 差异集与 run 内派生图） |
| 纯函数证书 | `unified_layer_poc/assess.py` | `ADR-003` §一（双叶与 K68 特化）、§二（唯一聚合顺序 + K72 特化块）、§三（封闭 DTO）、§四（纯函数接口与自包含快照） |
| 规则求值 | `unified_layer_poc/rules.py` | `ADR-004` §三.2（`RuleBinding` 封闭 12 键）、`ADR-005` §二.1（`FrozenMandatoryPool` 与适用性前置） |
| 门禁 | `unified_layer_poc/gate.py` | `ADR-005` §一（`UnifiedRunEnvelope`）、§二（`GatePolicy`）、§三（诚实委派策略状态） |
| 跨域桥接 | `unified_layer_poc/bridge.py` | `ADR-004` §三.1（单向哈希链与 `Bundle`/`Report`） |
| 子进程适配器 | `unified_layer_poc/adapters/{design,knowledge}.py` | `ADR-002` §五.3（一域一适配器）、`ADR-004` §五（模式可见性与执行隔离） |
| UL 谓词实现 | `unified_layer_poc/ul.py` | `docs/architecture/unified-layer-poc-predicates.md`（**唯一判定式真源**，只引用编号与职责） |
| 有界重编译主环 | `unified_layer_poc/recompile.py` | `ADR-002` §6.2（路线 C：冻结知识边界、重入粒度、attempt 台账、三类互斥终态证据、停机条件） |
| 专属守卫 | `poc/unified-layer-stack/tests/test_guards*.py` + 扩展 `compiler/tests/test_single_impl.py` 扫描面到 `poc/**/*.py` | `ADR-002` §五.2（单实现纪律同样适用于 `poc/`）、`ADR-011` §1 边界表 |
| 设计与决策文档 | 本组 4 篇 ADR + 谓词真源（**实施期零 diff**，D4） | `docs/adr/ADR-knowledge-00{2,3,4,5}-*.md`、`docs/architecture/unified-layer-poc-predicates.md` |

## Capabilities

- **跨域知识约束编译**：`kb_constrained`（受治理领域知识库）与 `world_assisted`（本地受治理世界知识注册表）两条路径共用同一 L0–L6 骨架，双类型对象流分离、跨流只经显式 ID/哈希引用。
- **七维 Gate 与七位 `capability_bitmap`**：`capability_bitmap[layer]` 只表示该层编译产物已编译且过 `LayerNorm`，**不**表示业务放行；业务放行由 L6 `GatePolicy` 表达。
- **确定性证书与可追溯策略通道**：纯函数 `assess()` 给出六档档位、封闭 DTO、完整 trace；策略是**评估输入**（`context.certificate_policy`）而非全局配置，策略变更即形成新的评估输入与新的使用审计键。
- **世界使用审计**：每次在回答或论证图 trace 中使用世界条目都追加 `world_usage_log`，按 `(assessment_occurrence_id, world_ref)` 聚合、幂等可重放。
- **诚实委派发布状态**：自动运行写 `defaulted` / `accepted` / `approved_by=self`，并以 `decision_authority="delegated_poc_policy"` + `s7_release=not_evaluated` 明示**不是**真实人工批准。
- **example 同级终态**：通过后产出与 `examples/design-e2e` 同级的终态链产物（`release/` + `handoff.json` + `release-manifest.json`），原子提升、可反向对账。
- **可重放与可证伪**：同输入独立进程重放字节一致；固定响应注入矩阵给出可机判的结果翻转与阴性对照。

## Impact

- **回滚清单（原子单位，撤销后仓库应恢复干净，除 gitignored 的 run 目录外）**：`docs/adr/ADR-knowledge-00{2,3,4,5}-*.md`、`docs/architecture/unified-layer-poc-predicates.md`、`.rddf/reviews/ADR-knowledge-00*-revision-review.md`、`.rddf/improvements/unified-layer-stack-poc.md`、`.rddf/improvement-suggestions.md`、`poc/unified-layer-stack/`（含 `tests/test_guards*.py` 与对 `compiler/tests/test_single_impl.py` 的扫描面扩展）。
- **零改动面（由 AC-14 的 `git diff --exit-code` 断言）**：`compiler/`、`workflow-transformer/`、`examples/`、`docs/adr/`（除本组 4 篇）、`docs/architecture/`（除谓词真源）、`docs/research/` —— 均**不得**在本 change 中被修改。唯一允许的既有文件改动是**扩展** `compiler/tests/test_single_impl.py` 的扫描面（新增 `poc/`），且必须是**纯增量**、不改动既有断言。
- **回滚不得删除或重写已提交的 append-only Store 历史记录**（`ADR-002` §五.6、`ADR-004` 后果章）。
- **对既有域的影响：无运行时影响**（PoC 通过子进程调用既有 CLI，不改其代码与 schema）；对 legacy `knowledge-qa-e2e` 与 `design-e2e` 的回归门禁**只增不减**。
- **风险与缓解**：
  - 守卫可能被绕过（实现方用默认值填「未求值」字段、Gate 信任 envelope 自报）⇒ 结构守卫 + 变异反例 + 「关掉它测试必须红」自检（AC-1）。
  - 「空集真空真」让矩阵全绿 ⇒ 每个空集场景必须有成对的正/反例（AC-1、AC-11）。
  - 范围蔓延（把 PoC 做成产品目录 / 引入新依赖 / 复制原域谓词）⇒ 零改动面 AC + 无新依赖 + AST/导入守卫（AC-1、AC-14）。
  - 第二层真实 LLM 波动污染确定性验收 ⇒ 第二层**非阻塞**、默认 `verify` 不依赖网络（AC-15）。
  - 未消解冲突不跨 run 继承 ⇒ 已知残留（D1），触发条件已写明。

## Acceptance

> **执行约定**：所有命令在仓库根执行；`verify` 子命令的期望退出码见 D5（0 = 全部期望匹配）；每条 AC 的产物路径中的 `<dir>` 为该 AC 指定的临时输出目录（`poc/unified-layer-stack/reports/` 下的固定子目录，**不得**写入仓库其它位置）。**前瞻哈希规则**：*输入*夹具哈希可在提案中预登记；*输出*哈希**不得**在本提案中凭空写死（否则成为占位符或造假入口）—— 必须以实现时**冻结在仓库内的黄金清单**为准，并在验收时由运行结果**字节复算**一致。

- [ ] **AC-1 结构守卫集与单实现纪律**：命令 `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p 'test_guards*.py'` ⇒ rc=0；产物 `poc/unified-layer-stack/reports/guards.json`；必填字段与复算关系：`scan_hash` = 扫描集文件字节的 SHA-256（复算一致）、每项含 `guard_id` / `positive_rc=0` / `mutant_rc!=0` / `mutant_error_code` / `mutant_hash`；**9 条守卫必备**：`gate_no_envelope_input`（Gate 函数签名不得接收 `UnifiedRunEnvelope`）、`assess_pure_io_time`（AST 禁 `time`/网络/Store/`os.environ` + 运行时探针）、`poc_no_native_predicate_copy`（禁 `workflow-transformer/` 裸 import、禁定义与 I/KG/UL 同名判定函数）、`native_adapter_really_called`（用临时替换脚本返回非零证明 PoC 真消费子进程退出码）、`uncomputed_not_default_zero`（授权消费字段禁 `.get(k, 0/false/[])`）、`no_gate_from_file_existence`（不得以文件存在性决定授权）、`boundary_diff_zero`（`compiler/`、`workflow-transformer/`、`examples/`、`docs/adr/`、`docs/architecture/`、`docs/research/` 零 diff）、`deterministic_replay_hashseed`（不同 `PYTHONHASHSEED`/`TZ`/`LANG`/cwd 下字节一致）、`live_not_in_default_verify`（默认 `verify` 不依赖网络）。每条守卫必须带**「关掉它测试必须红」**的自检用例。
- [ ] **AC-2 层契约、七维 Gate 与能力位图**（覆盖 `ADR-002` AC-MAP-2/3/5/6）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix LAYER --out poc/unified-layer-stack/reports/layer` ⇒ rc=0；产物 `.../layer/layer-results.json`；必填字段：`case_id` / `effective_gate` / `layer_norm_report_hash` / `capability_bitmap`（**七位**，逐位断言）／`knowledge_objects_refs` / `design_objects_refs` / `residual_append_hash_chain`；断言 L3 Gate=0.3/0.49 ⇒ `bit=false` 且 `assess` 返回 `not_compiled, grade=None`；L1 在 Gate=0.3 只轻量回放、Gate<0.5 调 `D-SPEC` 被拒；`C*` 枚举恰为 manifest 声明集合。
- [ ] **AC-3 候选状态链与 pre-gate schema**（覆盖 `ADR-002` AC-MAP-8）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix CAND --out poc/unified-layer-stack/reports/cand` ⇒ rc=0；产物 `.../cand/cand-results.json`；必填字段：`candidate_graph_hash` / `choice_status`（pre-gate 必为 `pending` 且 `chosen` 缺省）/ `adr_status`（`proposed`）/ `adr_approved_by`（`self`）/ `schema_check_report_hash`；断言 `recommendation.option` 缺失或不属该 CHOICE 的 `options[].option_id` 集合 ⇒ `no_preselected_option` 且**不进入正式 L5**，且请求上下文不含 `O-001`/`options[0]` 回退。
- [ ] **AC-4 提议污染隔离 `T = ∅`**（覆盖 `ADR-002` AC-MAP-9、`ADR-005` AC-MAP-5）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix POLLUTION --out poc/unified-layer-stack/reports/pollution` ⇒ rc=0；产物 `.../pollution/pollution-results.json`；必填字段：`case_id` / `T_sets`（生成/写入/读取/注入四集合各自的哈希集合）/ `branch_kind` / `contains_unreviewed_proposal` / `handoff_publishable` / `release_present`；**必须含三条反例**：①模型调 `D-WORLD-PROPOSE` 并写入 proposal 但后续零读取零注入 ⇒ 仍判 `T≠∅`、强制 `hypothesis_draft`、禁止锁定与 release；②**零生成/零写/零读但 prompt 注入了提议内容** ⇒ 同样判污染；③干净分支 ⇒ `T = ∅`（含 `injected_proposal_hashes = ∅`）、`D-WORLD-PROPOSE` 调用与 proposal 写/读事件全为 0。
- [ ] **AC-5 路线 C 有界重编译闭环**（覆盖 `ADR-002` AC-MAP-10）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix ROUTEC --out poc/unified-layer-stack/reports/routec` ⇒ rc=0；产物 `.../routec/routec-results.json`；必填字段：`candidate_attempt_chain_hash` / `parent_candidate_hash` / `unresolved_failure_fingerprints` / `stop_reason`（枚举）/ `terminal_evidence_path` / `terminal_evidence_hash`；断言 attempt 链哈希与**三类互斥终态证据**（`draft/diagnostics.json` / `release/release-manifest.json` / `quarantine/failed-staging-*/QUARANTINE.json`）对账一致、旧 attempt 未被覆盖、`max_candidate_attempts` 达上限以 `max_attempts_exhausted`/`no_actionable_feedback` 停机、`release/` 在失败分支**从不出现**。
- [ ] **AC-6 证书双叶、OR/AND 隔离与确定性**（覆盖 `ADR-003` AC-MAP-1/2/3/6）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix CERT --out poc/unified-layer-stack/reports/cert` ⇒ rc=0；产物 `.../cert/cert-results.json`；必填字段：`case_id` / `availability` / `grade` / `selected_base_certificate_hash` / `citations` / `world_citations` / `gaps` / `trace_hash`；断言纯 verified 文档路径 `closed`、W1/W2 `supported`、W3 `assumed` 且 W3 **不污染**纯文档路径；过期 W1 只使所属 AND 整路失效且 `required_premises` 未被删改；L3 未编译 ⇒ `not_compiled, grade=None`；环 ⇒ `open + circular_support`；同一图随机打乱节点/边声明顺序 ⇒ grade/证书/gaps/trace **字节一致**。
- [ ] **AC-7 攻击聚合四分支与 `world_conflict` 双反例**（覆盖 `ADR-003` AC-MAP-4/8、`ADR-005` AC-MAP-7）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix ATTACK --out poc/unified-layer-stack/reports/attack` **且** `... verify --matrix WCONFLICT --out poc/unified-layer-stack/reports/wconflict` ⇒ 两者 rc=0；产物 `.../attack/attack-results.json` 与 `.../wconflict/wconflict-results.json`；必填字段：`case_id` / `grade` / `unresolved_rebuttal_count` / `unresolved_world_conflict_count` / `conflict_witnesses`（每项含 `claim_or_world_ref`/`role`/`base`/`citation_refs`/`world_citation_refs`）/ `error_code` / `conflict_id`；**四条分支各一断言**：①无攻击且纯 verified 路径 ⇒ `closed`（**不被空攻击集误降级**）；②两条弱反驳合计只降一级；③强度 ≥ `base_support` 的反驳 ⇒ `conflicted`、双方证人引用齐、不被 L5 cap 改写；④`base_support="open"` + 攻击源同样无路径 ⇒ `grade="open"`（**非** `conflicted`）、`unresolved_rebuttal_count == 1`、`unresolved_world_conflict_count == 0`（**未求值**，须带 `trace` 中的「未求值」标记）。**冲突双反例**：①图中混入 `world_conflict` 边 ⇒ 入口返回 `unsupported_conflict_type`、**无 `AssessResult`**；②图内**完全无边**但 run 内治理登记命中该目标 ⇒ 同样无 `AssessResult`、该命题无证书、门禁不可锁、不进 staging、`release/` 不存在；**另设未命中索引的纯文档控制目标** ⇒ 其成功 DTO 的 `unresolved_world_conflict_count == 0` 且带「未求值」标记；**无其它世界使用的夹具**中断言仅登记冲突**不产生** `world_usage_log` 记录。
- [ ] **AC-8 策略感知选证人、纯函数性与 DTO/审计通道**（覆盖 `ADR-003` AC-MAP-5/7/8）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix POLICY --out poc/unified-layer-stack/reports/policy` ⇒ rc=0；产物 `.../policy/policy-results.json`；必填字段：`case_id` / `assessment_input_hash` / `result_hash` / `H(A_p)` / `proposition_policy_ref` / `usage_id` / `trace_keys`（须含 `assessment_input_hash` 与 `proposition_policy_ref`）；断言：①同快照在 `allow_external` 开/关两种策略下选不同证人且各自可重放；②**策略不同但档位/证书/引用完全相同**的纯文档图 ⇒ `assessment_input_hash` 与 `H(A_p)` **均不同**、门禁拒绝由另一策略产生的 envelope 结果；③同 `(occurrence, world_ref)` 在**同一策略**下重放 ⇒ `usage_id` 不变且记录不增；**不同策略**下 ⇒ `usage_id` 不同；④`trace` 固定含策略指纹；⑤`AssessResult` 顶层键集合封闭（同时出现 `grade` 与 `final_grade`、缺 `grade`、缺两个计数/引用字段一律被 schema 拒绝）；⑥静态扫描/运行探针确认 `assess` 不访问墙钟、Store、日志或 LLM；⑦已解析但因过期/撤回/取代而失效的 `world_ref` **进**使用审计（用途标 `evaluated_invalid`），完全未进入 trace/证书的检索未命中项**不写**使用记录。
- [ ] **AC-9 最小 Store 合同、视图治理投影与 `RuleBinding` 封闭性**（覆盖 `ADR-004` AC-MAP-1/2/3）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix STORE --out poc/unified-layer-stack/reports/store` ⇒ rc=0；产物 `.../store/store-results.json`；必填字段：`store_dirs`（**精确集合**）/ `view_version` / `registry_version` / `effective_status` / `binding_params_hash` / `binding_schema_error_code`；断言：①Store 顶层目录恰为 `sources/claims/turns/governance/world/proposals/world_usage_log`（**无** `edges/concepts/norms/inferred/current_view`/`documents`/`arguments`）；②`view_version` 与 `turns/` 元数据一致且与 `registry_version` 独立推进；③**两个独立夹具**（合法 `verified`、合法 `withdrawn`/`superseded`）各生成新 `view_version` ⇒ 新视图 `effective_status`/active 集合按规则变化、**旧 `view_version` 重放保持原有效状态与判定**、治理事件**不改变** `registry_version`；④无 `review_record/scope/grounds` 的 `verified` 事件被拒；⑤`RuleBinding` 顶层键集合**恰为 12 个**、注入未知顶层键 ⇒ schema 阶段硬拒（**不是** `unknown`）、`required_support` 非 `null` ⇒ 结构化「不支持」错误、`required_support=null` 不参与任何支持强度求值。
- [ ] **AC-10 失败草稿单包装、staging 隔离、自包含重放与模式隔离**（覆盖 `ADR-004` AC-MAP-5/6/7/8）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix FAILURE --out poc/unified-layer-stack/reports/failure` **且** `... verify --matrix REPLAY --out poc/unified-layer-stack/reports/replay` ⇒ 两者 rc=0；产物 `.../failure/{diagnostics.json,QUARANTINE.json}` 与 `.../replay/replay-results.json`；必填字段：`diagnostic` / `publishable` / `synthetic_selection` / `candidate_graph_hash` / `candidate_attempt_chain_hash` / `loop_stop_reason` / `staging_failure_reason` / `release_present` / `envelope_without_telemetry_hash` / `gate_decision_hash` / `assess_results_hash` / `usage_id_set_hash`；断言：①run 内**不存在**任何裸 `draft/graph.json`、裸 `draft/artifacts/`、裸 `handoff.json`（含 staging 已生成后失败的情形）；②`release/` 在全部失败分支**从不出现**，手工创建空 `release/` 目录必判失败；③quarantine 的 `loop_stop_reason` **恒为** `publishable_candidate_found` 且与 `staging_failure_reason` 正交；④**已完成 run** 仅凭 run 内冻结快照离线重放 ⇒ 评估与 Gate 结果不变（删除或修改外部 `store_root` 不影响）；⑤三臂 `baseline/kb_constrained/world_assisted` 互不读取非授权命名空间、互不命中结果缓存；⑥`telemetry` 篡改后确定性主体哈希不变；⑦独立进程 + 不同 `PYTHONHASHSEED`/`TZ`/`LANG`/cwd 重放 ⇒ `envelope_without_telemetry_hash`/`gate_decision_hash`/`assess_results_hash`/`usage_id` 集合**字节一致**。
- [ ] **AC-11 UL 真源单一性、预注册义务全集与 Gate 策略消费**（覆盖 `ADR-005` AC-MAP-1/2/3）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix UL --out poc/unified-layer-stack/reports/ul` ⇒ rc=0；产物 `.../ul/ul-results.json`；必填字段：`predicate_id` / `local_impl_hash` / `doc_ref_hash` / `positive_pass` / `mutant_failed_code`；断言：①`UL1–UL6` 在**真源文档、实现、测试**三方的编号集合**完全相等**（且不新增编号）；②每条谓词有正例 + 定向变异反例（反例只改该谓词针对的条件并被该编号具体捕获）；③向实现注入 KG 逐字或 I0–I14 副本 ⇒ 守卫判红；④对适用 mandatory 义务与必需命题分别做缺失/重复/`unknown`/`error` 变异 ⇒ 不得 `allowed`；合法 `not_applicable` 可被排除并在报告列出理由，而把 scope 实际适用或判别字段缺失的 mandatory 绑定伪标 `not_applicable` **必判失败**；⑤弱反驳降级后 `grade="supported"` 但 `unresolved_rebuttal_count>0` ⇒ **不可锁**；纯外部证书 `allow_world_only=false` ⇒ 不可锁；W3 在默认 `allowed_grades={closed,supported}` 下只出草稿；L5 未编译按策略显式判定。
- [ ] **AC-12 因果可证伪差分与原域链失败下的原子发布**（覆盖 `ADR-005` AC-MAP-4/6）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix CAUSAL --out poc/unified-layer-stack/reports/causal` ⇒ rc=0；产物 `.../causal/causal-results.json`；必填字段：`case_id` / `candidate_graph_hash` / `gate_decision_hash` / `assess_results_hash` / `release_present` / `handoff_publishable` / `release_manifest_sha256` / `native_handoff_sha256` / `mutant_kind`；断言：①**M0 与 M2 的 `candidate_graph_hash` 完全相同**（同一候选），仅受治理知识输入不同 ⇒ `handoff_publishable` 与 `release_present` **翻转**、`assess_results_hash` 变化；②**阴性对照**：注入与该命题无关的知识变异 ⇒ 判定不变；③M2 的候选在原 design 全套校验与投影检查**均绿**（草稿临时沙箱内），仅因知识规则被拦；④原域链单点失败注入（`validate`/`check_artifacts`/`check_ledgers`/`check_handoff` 各一次，含 staging 已生成 handoff 后检查失败）⇒ `release/` 不存在、失败现场在 quarantine、`QUARANTINE.json` 链哈希与实际链一致、链末对账 `official/`、`handoff_publishable=false`；⑤**发布终态对齐 example**：对 `release/` 运行**未修改**的 `check_handoff.py` rc=0、`handoff.schema.json` 校验通过、产物文件名集合与 `examples/design-e2e` 同级终态集合一致，且 `s7_release=not_evaluated` **只**出现在 `release-manifest.json`/envelope、**不污染**原生 `handoff.json`。
- [ ] **AC-13 唯一 P7 收窄、知识定向变异保护环与报告语义边界**（覆盖 `ADR-005` AC-MAP-8/9、`ADR-002` AC-MAP-4/7）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix P7 --out poc/unified-layer-stack/reports/p7` **且** `... verify --matrix MUTATE --out poc/unified-layer-stack/reports/mutate` ⇒ 两者 rc=0；产物 `.../p7/p7-results.json` 与 `.../mutate/mutate-results.json`；必填字段：`case_id` / `error_code` / `staging_entered` / `release_present` / `decision_hash`（mutate）；断言：①候选图携带**额外非架构 CHOICE** ⇒ 物化器前置检查报 `unsupported_choice_set`、**不进入物化与 staging**、`release/` 不存在、无 staging 目录残留；②近阈值跨点变异 ⇒ 规则判定按预期翻转；远阈值变异 ⇒ 判定不变；③撤回无关规则 ⇒ 不变；撤回唯一 AND 支撑规则 ⇒ 依赖路径失效（有独立完整 OR 支撑时不受影响）；④新增 scope 不适用的同名规则 ⇒ 判定不变且 N/A 回执独立记录；⑤把实际适用规则的 `world_tier` 由 W1 改为 W3 ⇒ 外部路径由 `supported` 变 `assumed` 且默认门禁转草稿；⑥检索池词面干扰文档**不改动**已冻结规则对固定候选的求值结果（检索排序变化另作检索指标报告，不混入门禁因果断言）；⑦报告强制含 `s7_release=not_evaluated`、固定 `semantic_blind_spots`、各指标明确分母与 CPC（含 0 正确 → `undefined` 分支），且**不把** UL 全绿表述为自由文本语义已被完全证明。
- [ ] **AC-14 非 live 回归总门禁与零改动面**：命令（依次执行；①–④ 全部 rc=0，⑤ 按例外语义判定）：①`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s workflow-transformer/design/tests`（**不设** `PROJECT_CLOCK` 环境变量：既有 `ClockRestoreTest` 的 `restored` 与 env 冲突时按设计抛 `INVALID_CLOCK`）；②`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s workflow-transformer/knowledge/tests`；③`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s compiler/tests -t compiler/tests`（`compiler/tests` 无 `__init__.py`，`-t .` 会报不可导入）；④`sha256sum -c compiler/fixtures/SHA256SUMS`；⑤`git diff --exit-code -- compiler workflow-transformer examples docs/adr docs/architecture docs/research`（**允许的唯一例外**：`compiler/tests/test_single_impl.py` 的**纯增量**扫描面扩展，且不得改动既有断言行；因该例外该命令可返回非零，此时差异必须且只允许该路径的新增行、不得有删除行或其它路径 diff）。产物 `poc/unified-layer-stack/reports/legacy-regression.log`（含各命令的 rc 与摘要行）；必填字段与复算关系：日志文件的 SHA-256（复算一致）+ `sha256sum -c` 的 `OK` 行数 + 三域用例计数。**本 AC 必须可被单命令触发**（禁止「只在 PoC 目录里自测」的盲区）。

> AC-14 修订（planner，2026-12-24，处置 feedback-20261224-001）：①去掉 `PROJECT_CLOCK` 前缀；③`-t .` 改 `-t compiler/tests`；⑤明确纯增量例外按差异语义判定（该命令可返回非零）。其余 AC 不变。
- [ ] **AC-15（**非阻塞**）第二层真实无工具 LLM 表现对照**：命令 `RDDF_LIVE=1 python3 poc/unified-layer-stack/run_poc.py run --scenario live-world-assisted --live --out poc/unified-layer-stack/reports/live` ⇒ rc=0（**缺凭据/预算不足时本 AC 标 `skipped` 并记录原因，不得因此使其它 AC 失败**）；产物 `.../live/live-e2e-report.json`；必填字段：`replay_mode="non_deterministic_model"` / 各臂的分母 / 失败样本路径 / `cpc`（0 正确时为 `undefined`）/ `semantic_blind_spots`；**明确排除**：本 AC **不**宣称知识对语义质量的严格因果提升，性能与成本**不**写成硬阈值（只要求字段齐全与 `undefined` 分支存在）；默认 `verify` 矩阵**不依赖网络**。

### ADR AC-MAP → 本提案 AC 的映射（须无孤儿、无多余）

| 来源 | ADR AC 编号 | → 提案 AC |
|---|---|---|
| `ADR-knowledge-002` | AC-MAP-1 / 4 | AC-1 / AC-14 |
| `ADR-knowledge-002` | AC-MAP-2 / 3 / 5 / 6 | AC-2 |
| `ADR-knowledge-002` | AC-MAP-7 | AC-14 |
| `ADR-knowledge-002` | AC-MAP-8 | AC-3 |
| `ADR-knowledge-002` | AC-MAP-9 | AC-4 |
| `ADR-knowledge-002` | AC-MAP-10 | AC-5 |
| `ADR-knowledge-003` | AC-MAP-1 / 2 / 3 / 6 | AC-6 |
| `ADR-knowledge-003` | AC-MAP-4 | AC-7 |
| `ADR-knowledge-003` | AC-MAP-5 / 7 / 8 | AC-8（AC-MAP-8 的 `world_conflict` 部分 → AC-7） |
| `ADR-knowledge-004` | AC-MAP-1 / 2 / 3 | AC-9 |
| `ADR-knowledge-004` | AC-MAP-4 | AC-1 |
| `ADR-knowledge-004` | AC-MAP-5 / 6 / 7 / 8 | AC-10 |
| `ADR-knowledge-005` | AC-MAP-1 / 2 / 3 | AC-11 |
| `ADR-knowledge-005` | AC-MAP-4 / 6 | AC-12 |
| `ADR-knowledge-005` | AC-MAP-5 | AC-4 |
| `ADR-knowledge-005` | AC-MAP-7 | AC-7 |
| `ADR-knowledge-005` | AC-MAP-8 / 9 | AC-13（`UL6` 确定性重放部分 → AC-10） |

⇒ 共映射 **35 条 ADR AC-MAP**（10 + 8 + 8 + 9），无孤儿（每条 ADR AC-MAP 至少被一个提案 AC 覆盖）、无多余（提案 AC 不声称覆盖任何未列出的 ADR AC）。**映射完备性本身由 AC-1 的守卫 `mapping_coverage_no_orphan` 断言**：以脚本比对「ADR 全文中的 `AC-MAP-n` 集合」与「本表声明的映射集合」，两者必须相等，且提案 AC 集合与本表右列集合必须相等。

## metis 结论

（`planner → metis` 1 轮 gap 分析，2026-12-24；metis 输出为**材料**非判据，其六节的**采纳落点**见下表；未采纳项与理由见「复审处置」。）

| metis 小节 | 采纳落点 |
|---|---|
| **隐藏意图** | 「必须证明知识确实约束了编译」→ 写入 `## Why`；「可证伪 = 反例判别力 + 空集不得平凡通过」→ `## Why` + AC-1/AC-11；「真实原生命令链产物」→ AC-12⑤；「失败 fail-closed、不留正式产物」→ `## 范围` 边界总则 + AC-10；「层栈空壳 / Gate 信自报 / 各臂造不同候选 / UL 只做字符串断言」六条 slop → AC-1 的 9 条守卫 + AC-12 的同候选差分 + AC-11 的哈希核对；「不得偷偷开新架构选择」→ D4/D8；「回滚单位与实验根是有意为之」→ `## Impact` 回滚清单 + AC-14 零改动面 |
| **歧义** | 全部 12 组歧义 → **D8**（逐条钉进 change `design.md` 的 D 表，不改 ADR、不留给实现方猜）；`not_applicable` 载体与空集真空真 → D8 + `## 范围` 边界总则；`review_status` 取值域 → 「必须吸收的 SHOULD_FIX / NIT」表末两行（只在 `design.md` 钉为 `pending_review`） |
| **AI slop 风险** | 9 条结构守卫全部预置为 AC-1 的必备项（含 `assess_pure_io_time`、`gate_no_envelope_input`、`poc_no_native_predicate_copy`、`native_adapter_really_called`、`uncomputed_not_default_zero`、`no_gate_from_file_existence`、`boundary_diff_zero`、`deterministic_replay_hashseed`、`live_not_in_default_verify`）；「复制原域谓词」→ AC-11①③；「偷偷放宽原域检查」→ AC-12④ + AC-1 的 `native_adapter_really_called`；「空集真空真」→ AC-1/AC-11 的正反例；「测试读预置黄金文件」→ AC-1 的「每个用例从临时空 run 目录现场生成」要求；「范围蔓延」→ AC-14 零改动面 + 无新依赖 |
| **缺失的验收标准** | **退出码契约先行** → D5；「35 条 ADR AC 全部缺命令+退出码+哈希」→ `## Acceptance` 四元组表 + 「ADR AC-MAP → 提案 AC」映射表 + 映射完备性守卫；9 条建议的全局 AC → 落到 AC-1（契约守卫与自检）、AC-2（层契约）、AC-8（纯函数/策略/审计）、AC-9（Store 投影与封闭性）、AC-10（重放/模式隔离/Store 原子性）、AC-11（UL 真源与义务全集）、AC-12（发布终态对齐 example）、AC-14（非 live 回归成为门禁）；**前瞻哈希规则**（输出哈希不得凭空写死）→ `## Acceptance` 引言；**第二层非阻塞** → AC-15 |
| **边界情况** | 空图/空运行、空集合真空真、子进程边界、模型输出边界、Store 边界、world 生命周期边界、多对象关系边界、大图与资源边界、CHOICE/ADR 结构边界、失败现场边界、重放边界、实时模型边界 → 全部落 `## 范围` 的「边界与失败总则」12 组（详细夹具留给 `design.md`） |
| **建议修改** | P0-1（不新建 feature fragment）→ **D6**；P0-2（固定输入封闭表 + SHOULD_FIX/NIT 清单）→ `## 固定输入（D 决策）` + 「必须吸收的审稿 SHOULD_FIX / NIT」表；P0-3（Acceptance 四元组 + 映射表 + 前瞻哈希规则 + 歧义归 `design.md`）→ `## Acceptance` + D8；P0-4（预置结构守卫）→ AC-1；P0-5（因果可证伪 AC）→ AC-12①②；P0-6（边界总则）→ `## 范围`；P1-7（不把 DTO/LayerNorm/UL 判定式抄进提案）→ `## What Changes` 引言；P1-8（`existing_domain_checks` 对账 + 原生 `handoff.json` 不被污染）→ AC-12④⑤；P1-9（非 live 回归进「门禁的一部分」+ 可单命令触发）→ AC-14；P1-10（分两层、第二层非阻塞）→ AC-15；P1-11（`## Impact` 精确回滚清单 + 零改动面 + `git diff --exit-code` AC）→ `## Impact` + AC-14⑤；P2-12（`## metis 结论` 做成处理结果摘要）→ 本节 |

## 复审处置（metis → 草稿）

| metis 条目 | 处置 | 理由 |
|---|---|---|
| P0-1「保留 `主题: design-e2e`，不新建 feature fragment」 | **采纳** | PoC 是 `ADR-design-011` 下的**临时**有界实验根（D3）；把临时实验根写进 roadmap 主题索引等于预埋将来要拆的结构。此处**推翻 planner 起草时的初判**（初判曾按 `compiler-prompt-layer` 先例拟新建 `feat-unified-layer-stack`）——metis 的理由更强，且顺带避免了 `AGENTS.md` 自动生成块失同步 |
| P0-3「输出哈希不得在实现前凭空写死」 | **采纳** | 若在提案里写死输出哈希，会同时制造「占位符」与「造假入口」两个坏样例；改为「输入夹具哈希可预登记 + 输出哈希以实现时冻结的黄金清单 + 字节复算为准」 |
| P0-4「9 条结构守卫预置」 | **采纳** | 守卫必须**先于**实现落地，否则「Gate 信自报 / `assess` 非纯函数 / 复制原域谓词」这三类 slop 都可在测试全绿的情况下发生 |
| P0-5「因果可证伪 AC」 | **采纳** | M0/M2 的 `candidate_graph_hash` **必须相等**才是因果证明；否则各臂造不同候选 ⇒ 无证明力。已加阴性对照（无关知识变异不改判定） |
| D5 退出码契约 | **采纳** | 没有退出码契约，「期望退出码」无法书写；且必须区分「门禁合法阻断（3）」与「内部异常（1）」，否则崩溃会被当成「成功拦截」 |
| D8 歧义归属 | **采纳** | 歧义要么进 ADR（需另获批准并重开审稿），要么进 `design.md`；留在提案里会造成第二真源，留在实现者手里会造成分叉 |
| 「`review_status` 取值域」 | **部分采纳** | 只在 change `design.md` 钉为 `pending_review`，**不重开 ADR**（critic 已判不阻断且 `assess` 不消费该值） |
| 「`ADR-002` 决策一 L5 单元格信息密度偏高」 | **不修** | 纯可读性，语义无歧义；修改会在审稿后再次改动已闭合 ADR 的字节，破坏回代验证。记入 notes |
| 「第二层真实 LLM 写成分母/失败样本保留」 | **采纳** | 已落 AC-15，并明确其**非阻塞**且默认 `verify` 不依赖网络 |
| 「提案应列出 `UL1–UL6` 与原域 I/KG 的分工」 | **部分采纳** | 完整分工表属**机制文档**（谓词真源）与 `ADR-005` §四的职责，本提案**不复制**（复制即第二真源）；只在 `## What Changes` 的「契约指针」列引用编号与职责 |
| 新增 `not_applicable` 载体、`world_conflict` 目标映射、多命题共享目标键等 | **采纳（归 D8）** | 全部属实现级歧义，落 `design.md` 的 D 表 + 引用到对应 AC |

> **状态**：本提案的 metis 轮已闭环（1 轮，无未决）。后续若 `design.md` 的 D 表在实施中暴露**必须改 ADR 判定式**的需求，属 `design_drift`，由 builder 停手上报（`rddf feedback add --kind ac-fail --ref-change unified-layer-stack-poc`），**不得**在 PoC 内静默选边。

## Feedback

### feedback-20261224-001

- **source**: rdd-builder
- **kind**: needs-revision
- **created_at**: 2026-12-24T10:13:55+00:00
- **ref_change**: unified-layer-stack-poc
- **resolution**: open

#### Body

# unified-layer-stack-poc · 实施发现（builder · Task 13 收尾前）

- 日期：2026-12-24
- 范围：P2 Task 13 / AC-14 全量回归门禁

## 发现 1 · AC-14① 的 `PROJECT_CLOCK` 前缀与既有 design 测试冲突

命令（AC-14① 原文）：

```bash
PYTHONDONTWRITEBYTECODE=1 PROJECT_CLOCK=1970-01-01T00:00:00Z \
  python3 -m unittest discover -s workflow-transformer/design/tests
```

结果：`Ran 436 tests ... FAILED (errors=2)`，两条错误集中在
`test_projection.ClockRestoreTest.test_project_passes_restored_through` 与
`test_restored_alone_is_accepted`：`project.resolve_clock(restored=...)` 在
`PROJECT_CLOCK` 环境变量已被设置且与 `restored` 不一致时按设计抛 `INVALID_CLOCK`。

不设 `PROJECT_CLOCK` 时同一套测试 `Ran 64 tests ... OK`。
⇒ 命令前缀与既有测试的时钟冲突约定相撞；修复方式二选一，均在 builder 边界之外：

- 修改 `workflow-transformer/design/tests`（违反 AC-14⑤ 零改动面禁令）；
- 修订 AC-14①（去掉 `PROJECT_CLOCK=` 前缀，或改由测试显式注入）。

## 发现 2 · AC-14③ `compiler/tests` 不是可导入包

命令（AC-14③ 原文）：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s compiler/tests -t .
```

结果：`ImportError: Start directory is not importable:
'.../compiler/tests'`（`compiler/` 与 `compiler/tests/` 均无 `__init__.py`）。
在主仓同样复现（非本 worktree 引入）。

⇒ 修复需要新增 `compiler/__init__.py` / `compiler/tests/__init__.py`（违反 AC-14⑤
零改动面禁令），或修订 AC-14③ 的调用方式（如 `discover -s compiler/tests -t
compiler/tests` / 直接按文件跑）。

## 发现 3 · AC-14⑤ 字面命令与「`test_single_impl.py` 纯增量例外」不可同时成立

Task 9 Step 5 要求 `compiler/tests/test_single_impl.py` 做**纯增量**扫描面扩展
（本次为 3 行新增、0 行删除），AC-14⑤ 也明文把它列为唯一例外；但 AC-14⑤ 的字面命令
`git diff --exit-code -- compiler workflow-transformer examples docs/adr
docs/architecture docs/research` 在该文件有新增时**必然返回非零**。

⇒ `tests/test_legacy_regression.py::test_zero_diff_outside_poc` 已按例外语义实现
（只接受该路径的纯增行，任何删除行或其它路径 diff 必红）；
AC-14⑤ 的字面命令需要 verifier/planner 按例外语义核对，或修订其命令写法。

## 已完成的 Task 13 产物（不含上述阻塞项的验收结论）

- `run_poc.py`：`run --live` 分支（缺凭据/后端未接线 ⇒ `status="skipped"` + 原因，rc=0）。
- `unified_layer_poc/live_report.py`：`replay_mode` / `denominators` / `failed_samples` /
  `cpc`（0 正确 ⇒ `"undefined"`） / `semantic_blind_spots` / `s7_release="not_evaluated"`。
- `tests/test_live_report.py`、`tests/test_legacy_regression.py`（含单命令触发入口
  `run_legacy_regression()`，如实记录每条命令 rc 到 `reports/legacy-regression.log`，
  不伪造全绿）。
- `tests/test_legacy_regression.py` 在默认单测中只跑零改动面判定（全量三域回归由
  verifier 独立跑一次，避免单测内跑全量）。

## 结论

Task 1–12 已完成并全绿（96 tests，含 guards 9 条 + UL 6 条）。
Task 13 的实现产物已就绪但其 AC-14 验收受上述 3 条 **plan/边界级阻塞** 影响，
建议：planner 修订 AC-14 的 ①③⑤ 命令表述（或批准边界目录例外），再交 verifier 终验。

