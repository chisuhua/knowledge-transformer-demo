# compiler-prompt-domain-rollout · 验收报告（verifier）

- 验收日期：2026-12-18
- 角色：verifier（角色内建验收，非 subagent）
- 判定缓存（记账落点）：`.rddf/state/verifier/.ac-verdict-compiler-prompt-domain-rollout.json`
  （`codebase_commit` = 实现分支 tip；`verification_state` = `passed`；`failed_acs` = `[]`）
- 审稿记录：`.rddf/reviews/compiler-prompt-domain-rollout-p2.5-critic.md`（critic 第 1 轮 REJECT → 第 2 轮 `mergeable: yes`，无 BLOCKER）
- 归档包：`openspec/changes/archive/2026-12-18-compiler-prompt-domain-rollout/`；实现合入 `93fb124`、归档提交 `2fa1392`

## 判据来源

`openspec/changes/compiler-prompt-domain-rollout/proposal.md` 的 `## Acceptance` 段（7 条勾选项 R1–R7）；锚点 = `ADR-compiler-001` AC2 后半 / AC5 / AC9 + 机制真源 `docs/architecture/prompt-artifact-layer.md` §1/§3/§5。用户确认的 D1–D4 为固定输入（improvement §7 + design.md §0）。

## 逐条判定与证据

| AC | 判据摘要 | 判定 | 证据（工具 → 事实） |
|---|---|---|---|
| AC-1 | R1 design allowlist 对齐 + 逐角色断言 + 偏离登记 + 行为级 canary | pass（0.95） | Read `compiler/domains/design/role_read_allowlist.json` → `driver` 存在；`specifier⊇VOICE`；`author⊇{ADR,DESIGN,CHOICE}`；`architect` 不含 `OPTION`；`auditor=[]`；`_meta.read_isolation.roles` 六角色齐备且 `approver`/`landing`/`machine_check` 全非空（批准人 `user@2026-12-18`）。Bash 全量测试 → `compiler/tests` 258 OK，含 K2 / 渲染后 prompt / `raw/<role>-<attempt>.prompt.txt` 三处 canary 断言（不含 `CANARY_OPTION_TEXT`/`CANARY_REC_TEXT`/`OPTION-9`）+ K3 隐藏内容守卫用例 |
| AC-2 | R2 K2 投影契约（落点/确定性/allowlist 受限/不截断/碰撞处理/design 记录） | pass（0.95） | Read `workflow-transformer/design/prompt_projection.py` → `project_prompt_context` / `project_role_scope` 落在域侧（D1），纯函数、canonical JSON、稳定排序、空 allowlist ⇒ `"[]"`、碰撞抛错。Bash → `git diff --name-only 66693d0..HEAD -- compiler/kernel` 与 `git ls-files --others --exclude-standard -- compiler/kernel` 均空 ⇒ kernel 零源码改动（仅装配/定界/哈希/台账）。Bash → design/tests 126 OK（确定性、碰撞、`selected_choices` 收窄用例）。Read design.md §3 → 落点/契约/残余边界在案 |
| AC-3 | R3 K3 结构化失败项 + 可见性过滤 + canary + 缺接口不得启用重试（机判） | pass（0.95） | Read `prompt_projection.py` → `normalize_failure_items`（四键恰齐、非空串、fail-closed）/ `filter_visible_failures`（`visible ∪ written`、target 级、范围为空即不放行）/ `filter_failure_items`（层 2 隐藏内容守卫，标记机器派生）。Bash → parity 用例与内核 `kernel.prompt.filter_structured_failures` 同参同结果（4 组含空范围）；fail-closed / canary 丢弃用例全绿。Read `compiler/kernel/prompt/renderer.py:79-100` → K3 字节入 prompt、`context_hash` 只覆盖 K2、空则不生成 K3 块。Read design.md §0/§4 → design prompt 重试显式 **N/A（未启用）**，未伪造 E2E |
| AC-4 | R4 plan/exec 实测载体 + kernel 零 diff 双证据 + 三域发现 + draft 解析口径 | pass（0.95） | Bash → `compiler/domains/{plan,exec}/prompts/` 各含 manifest + `.md` 模板 + `versions.lock.json`（status=draft）。Bash → `PromptPackageTests` 24 OK：manifest/lock 校验通过、`runtime_manifest_paths` 发现 `{design,plan,exec}`、无 version 解析 draft 被拒 / 显式 pin 返回 `explicit_pin`。Bash → kernel 双证据均空（base `66693d0`）。Read design.md §8 → base SHA 与判据在案 |
| AC-5 | R5 go-live 门禁（矩阵由实际状态判定 + 反例 + 缺项不得 active + D3 如实判定） | pass（0.95） | Read `compiler/tests/prompt_golive_gate.py` → 5 项前置全部读实际制品/源码（投影器暴露面 / 台账 `EVENT_NAMES` 解析 / runner `prompt_hash` 写入 / 失败项接口 / allowlist 补齐+收窄+偏离登记完整性）；`active_gate_violations` 要求标 `active` 的场景全部适用前置 pass。Bash → 反例 6 条全绿（缺投影器、标 active 被拒、偏离缺批准人被拒、缺 `driver` 被拒、前置齐备不误拒、仓库无 active 场景）；变异抽验（`active_gate_violations` 改 `return []`）⇒ 3 条用例变红 ⇒ 非恒真。Read design.md §6 → 门禁位置写死、design 第 4 项 `pass-tier1`/重试 N/A |
| AC-6 | R6 回归与同步（用例数不低于基线 / 测试名不减 / 不新增 skip / 夹具校验 / 文档同步 / 不改 ADR） | pass（0.95） | Bash → compiler 258（基线 234）、design 126（基线 111）、plan 21、exec 16 全绿；`sha256sum -c compiler/fixtures/SHA256SUMS` 6/6 OK；输出无 skipped 标注。Bash → 基线 236 个测试名 → 现 260 个，差集为空（既有测试名不减）。Bash → `git diff --name-only 66693d0..HEAD -- docs/adr/` 空 ⇒ 未改 ADR 决策内容。Read `docs/architecture/prompt-artifact-layer.md` §5 #2 → 已同步（architect 已收窄 + 登记制为满足路径 + 残留项归属） |
| AC-7 | R7 结转项确定性处置（无「或」式未决） | pass（0.95） | Read design.md §7 → 三条结转项各有确定结果：`context_rendered.allowlist` = 不纳入（后续协议对齐）；历史基线守卫 = 纳入本 change + 反例；`canonical_source_sha256` 文案 / 主仓计划漂移 = 不纳入并记录归属。Read `compiler/tests/test_prompt_manifest.py:47-80` → 守卫口径：不在 `HEAD` ⇒ `<uncommitted>` 违规（fail-closed）；在 `HEAD` 但 `git log` 取不到历史（浅克隆边界）⇒ 以 `HEAD` 版本为基线继续校验（不误报、不空过）。Bash → plan/exec 新建 lockfile 已纳入守卫覆盖 |

## 失败项与路由建议

无失败项（AC1–AC7 全 pass，`failed_acs` 为空）。无需回 builder / planner 路由。

## 遗留清扫（本次范围内）

| 项 | 处置 |
|---|---|
| TODO / 半截实现 / 注释掉代码 / 临时调试日志 | 无（新增文件 `prompt_projection.py`、`prompt_golive_gate.py` 均为完整实现，无 TODO、无注释掉的代码块、无临时打印） |
| 被 skip 的测试 | 无新增 skip（全量输出无 skipped 标注；基线测试名集合不减：236 → 260） |
| 未替换的 mock / 占位实现 | 无（`compiler/tests/prompt_golive_gate.py` 的门禁判定读真实制品；`test_prompt_rollout_gate.py` 的反例用合成最小树触发真实判定） |
| 临时代码与 fallback 分支 | 无残留（`prompts/manifest.json` 的 draft 场景、`specs/` 空目录属产品数据形态；`tasks.md.archived-snapshot` 为 openspec 归档产物） |
| 硬编码结论字面量（critic 第 1 轮 BLOCKER 2） | 已消除：门禁结论全部由制品/源码状态计算，矩阵断言的是计算值 |
| 手填 marker / fail-open 默认（critic 第 1 轮 BLOCKER 1） | 已消除：层 1 与内核已签批不变量同语义（fail-closed + parity 测试），层 2 标记机器派生 |
| 审稿过程日志混入决策文档 | 已外移至 `.rddf/reviews/compiler-prompt-domain-rollout-p2.5-critic.md` |

## 登记但不在本 change 关闭的残余（已明确归属，非失败）

- architect 仍是节点类型粗筛而非源方案 §6.3 的 IntentBrief 内核投影；auditor 无快照 / `graph_hash` 投影；author 少读 ELEM/SCENARIO/MS 等冻结产物 —— 三者按 D4（用户裁决 2026-12-18）逐角色登记为偏离（批准人 + 落点 + 机判），放宽需 architect 裁决。
- D3 挡 2（design prompt 重试端到端）：**N/A**（无域校验器 → 结构化失败项生产者接线），未启用、未伪造 E2E；启用前需重跑层 2 隐藏标记误伤面评估。
- `context_rendered.allowlist` 协议差异、`canonical_source_sha256` 文案漏提、`.rddf/plans/compiler-prompt-layer.md` 主仓漂移：归属既有结转项，本 change 不处理。

## 已用轮次

- 验收轮次：**1 / 3**（首轮全 pass，未触发回 builder 回环）。
- critic 评审轮次：2 / 2（第 1 轮 REJECT → 修复 → 第 2 轮 `APPROVE_WITH_CONDITIONS`、`mergeable: yes`、无 BLOCKER；SHOULD_FIX/NITS 已在收口提交中处置并记录）。
