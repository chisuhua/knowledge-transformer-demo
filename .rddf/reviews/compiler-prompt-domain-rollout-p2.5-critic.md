# compiler-prompt-domain-rollout · P2.5 critic 审稿记录（2 轮）

> 审稿记录（过程日志）不进 design.md；design.md 只保留决策与残余边界。
> 复审口径：第 2 轮只判「第 1 轮 BLOCKER 是否闭合」+「本轮新增 diff 是否引入新 BLOCKER」。

## 第 1 轮（REJECT，`mergeable: no`，`scope_exceeded: false`）

profile：`plan, build`。BLOCKER 2 个：

1. **K3 契约分叉 / 默认 fail-open** —— 域侧 `filter_visible_failures(items, *, visible_ids=None, visible_types=None, forbidden_markers=None)` 与已签批契约（归档 `openspec/changes/archive/2026-12-17-compiler-prompt-layer/design.md:188` + 机制真源 §3 + 内核 `compiler/kernel/prompt/renderer.py:79-83`）三处分叉：缺 written-set 通道、用 `target.split(":")[0]` 猜节点类型、空范围**全量放行（fail-open）**；且本 change design.md §4 签名与实现不一致（未登记偏离）。
2. **R5 门禁是字面量自断言** —— `compiler/tests/test_prompt_rollout_gate.py` 的 go-live 矩阵是硬编码字符串后自断言（改字面量即改结论），缺项不会红；auditor 与源方案 §6.3 的冲突无批准人登记。

SHOULD_FIX（8 条）：`selected_choices` 契约空转；字段级隔离只到顶层；evaluator 补 CHOICE 被统一剥离架空；逐角色偏离未按 R1 登记；K2 未定义调用方须传已收窄图；真源 §5 #2 文案漂移；R7 守卫未覆盖 plan/exec lockfile；`<no-history>` 口径在浅克隆下可能误伤；`forbidden_markers` 依赖调用方提供。
NITS（3 条）：恒真断言 `assertNotIn("recommendation", ...)`；`role` 参数不参与判定；exec 模板正文场景标识。

## 第 1 轮处置（提交 `30d545d`）

| # | BLOCKER | 处置 |
|---|---|---|
| 1 | K3 契约分叉 / fail-open | 层 1 改为与内核**同一不变量**（`visible_targets ∪ written_targets`、target 级、空范围 fail-closed）；隐藏内容保护移到层 2（隐藏标记机器派生，不用调用方手填 `forbidden_markers`）；parity 测试（design + compiler 各一处）锁同语义；design.md §4 逐字重写并写明与归档 §3.5 的关系（实现该不变量，**无偏离**） |
| 2 | R5 门禁字面量自断言 | 新增 `compiler/tests/prompt_golive_gate.py`：前置全部读实际制品/源码判定；矩阵值改为算出来的值；active 门禁 = 适用前置须全 `pass`；补反例（缺投影器 / 标 active 被拒 / 偏离登记缺批准人被拒 / allowlist 缺必填角色被拒 / 前置齐备不误拒 / 仓库无 active 无违规）；allowlist 偏离逐角色登记（`_meta.read_isolation`，批准人 `user@2026-12-18` + 落点 + 机判） |

SHOULD_FIX 逐条：`selected_choices` 生效（只投影已决 CHOICE）+ 残余边界登记；字段级剥离改任意深度；字段级策略按角色（evaluator = CHOICE 全字段，源方案 §6.3）；偏离逐角色登记；K2 输入义务记残余边界；真源 §5 #2 事实句同步；R7 覆盖 plan/exec lockfile 且 `<no-history>` → `<uncommitted>` + HEAD 基线；`forbidden_markers` 改为机器派生层 2。
NITS：删恒真断言；`role` 现参与字段级策略判定；exec 模板场景标识保留。

## 第 2 轮（APPROVE_WITH_CONDITIONS，`mergeable: yes`，`scope_exceeded: false`）

无 BLOCKER：第 1 轮 2 个 BLOCKER 均判定闭合（闭合证据：域侧层 1 与内核参考实现同不变量 + parity 非恒真；门禁判定全部读制品/源码 + 反例真实触发 + 偏离登记基准真实且无陈旧条目；未越界到 kernel/域语义，R4 零 diff 仍成立）。

SHOULD_FIX（3 条）与处置（本轮收口提交，仅 SHOULD_FIX/NITS，不触发复审）：

1. **层 2 隐藏标记派生过宽**（`status="open"` 等低区分度词成为标记，会吞掉正常失败项）→ 派生规则收紧：结构字段（`type/id/status/variant/kind/label`）不计标记；内容标记长度 ≥ 6、id 标记长度 ≥ 4；对 K2 中已出现的可见值求差；补回归用例（`test_low_discriminative_values_are_not_hidden_markers`）。
2. **真源 §5 #2 未写明「已登记偏离即视为满足本前置」**（门禁实现与真源/ADR 字面存在口径缺口）→ 真源 §5 #2 补该句 + 残留项归属；ADR-compiler-001 不改（其 §5 前置定义委托真源）。
3. **design.md §9 混入审稿过程日志** → 外移至本文件，design.md 只留指针与决策。

NITS（4 条）处置：门禁 docstring 改为「§5 前置 1–3 的 5 项机判」（真源实际 3 条前置）；`EVENT_NAMES` 解析逐行去注释（避免注释里的名字被当成登记项）；新增「三域 manifest 全部登记在 `DOMAIN_MANIFESTS`」用例（防新增域被静默跳过）；R7 浅克隆分支违规前缀改为 `<HEAD>:`（与 sha 前缀区分）。

## 未采纳 / 遗留

- D3 挡 2（design prompt 重试端到端）：**N/A**（无域校验器→结构化失败项生产者接线），不伪造 E2E；重试启用前需重跑层 2 误伤面评估。
- architect 的 IntentBrief 化、auditor 的快照/graph_hash 投影、author 少读 ELEM/SCENARIO/MS：已按 D4 登记为偏离，归属后续（architect 裁决）。
- `context_rendered.allowlist` 协议差异、`canonical_source_sha256` 文案漏提、`.rddf/plans/compiler-prompt-layer.md` 主仓漂移：归属既有结转项，本 change 不处理。
