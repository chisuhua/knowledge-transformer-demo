# compiler-prompt-domain-rollout · design

## 0. 固定输入（来自 improvement §7，P0/P1 必带）

- **D1（接口形态）= A**：调用方产出 `K2/K3`，投影/过滤落 `workflow-transformer/design/`（plan/exec 各自域实现单点）；`compiler/kernel/prompt+runner` 仅装配/定界/hash/台账。禁止 kernel 侧注册表/插件回调加载域投影器；禁止 `compiler/domains/` 放可执行投影逻辑。
- **D2（allowlist 字段级）= C（B 落地）**：`role_read_allowlist.json` 保持节点类型粗筛真源；字段级隔离由投影器负责；行为级 canary 测试锁不可见字段不泄露（K2/prompt/raw/错误消息）。
- **D3（design prompt 重试）= A（分两挡）**：挡 1 必做（结构化失败项接口+可见性过滤+反例/canary+门禁机判，缺接口不得启用重试）；挡 2 仅同批接入生产者+端到端证据才宣告启用，否则 **N/A（未启用）**。

## 1. 落点与边界

| 能力 | 落点 | 说明 |
|---|---|---|
| allowlist 粗筛真源 | `compiler/domains/design/role_read_allowlist.json` | 声明式数据（D2） |
| K2 投影（design） | `workflow-transformer/design/prompt_projection.py` | 纯函数；不读 kernel 域语义；字段级过滤 |
| K3 过滤/规范化（design） | `workflow-transformer/design/prompt_projection.py`（同模块） | 结构化 `{code,target,field,reason}`；可见性过滤 |
| plan/exec 最小 prompt 包 | `compiler/domains/{plan,exec}/prompts/` | 声明式（manifest+md/txt+versions.lock） |
| go-live 门禁 | `compiler/tests/test_prompt_rollout_gate.py`（tests 侧） | 不把域语义判定塞进 kernel |

## 2. R1 allowlist（粗筛，D2）

目标（节点类型层，字段级由投影器+canary 约束）：
- `specifier`: `["SH","REQ","ASSUME","VOICE"]`（补 `VOICE`）
- `driver`: `["SH","REQ","ASSUME","NEED","DRIVER"]`（补齐缺失键）
- `architect`: `["SH","REQ","DRIVER","NEED","ASSUME","CHOICE"]`（去掉 `OPTION/TENSION`；CHOICE 仅允许投影器暴露已决 chosen 必要字段，recommendation/options 禁止）
- `evaluator`: `["SH","REQ","DRIVER","TENSION","OPTION","FINDING","CHOICE"]`（补 CHOICE 以支持评估上下文；仍受字段级投影）
- `author`: `["SH","REQ","DRIVER","TENSION","OPTION","FINDING","CHOICE","ADR","DESIGN"]`（补 ADR/DESIGN/CHOICE）
- `auditor`: `[]`（保持空读集；N/A/偏离说明：源方案表述“全部含 graph_hash”，但当前 allowlist 真源与 runner K2 注入模型以“只收 allowlist 上下文”为准；本 change 不放宽，行为级约束=不投影任何节点内容；如需放宽需 architect 裁决）

> 注：auditor 与源方案“全部”存在语义张力，按 D2 记录为显式偏离候选；本 change 不擅自放宽（避免泄露）。验收以“空集=不投影节点内容”机判。

## 3. R2 K2 投影契约（D1/D2）

函数：`project_prompt_context(role, graph, allowlist, *, selected_choices=None) -> str`

- 输入：`role` 字符串；`graph` dict（或快照）；`allowlist` 节点类型列表；`selected_choices` 可选（已决 choice/chosen 映射）。
- 输出：canonical JSON 字符串（UTF-8，键序稳定），仅含 allowlist 允许的节点类型；对 `CHOICE` 仅保留 `id/type/chosen/status`（不含 recommendation/options）；对其他类型保留 allowlist 视图下的非敏感字段（原样子集）。
- 确定性：同输入字节级一致；不读时钟/环境/随机。
- 空 allowlist => `"[]"`（稳定空投影，K2 块仍由 renderer 包裹）。
- K2 定界符碰撞：投影输出若含 `<<<CONTEXT_DATA>>>`/`<<<END_CONTEXT_DATA>>>` => 抛 `ValueError`（fail-closed；renderer 也有防线）。
- 不截断；`context_hash` 由 runner 对 K2 字符串计算（现有行为）。

## 4. R3 K3 结构化失败项（D1/D3 挡 1）

数据形状：`{"code": str, "target": str, "field": str, "reason": str}`（均非空字符串）。

函数：
- `normalize_failure_items(items) -> tuple[dict,...]`：校验形状/类型；去掉非字符串/缺键项时报错（fail-closed）。
- `filter_visible_failures(items, *, visible_ids, visible_fields=None) -> tuple[dict,...]`：仅保留 target 在 `visible_ids` 或字段命中允许范围的条目；reason 不得包含隐藏 canary（由调用方测试提供 canary 断言；函数本身做基于 visible_ids/visible_types 的结构过滤）。
- 排序/上限由 renderer 负责（现状）；本模块输出规范化后的可见子集。

D3 状态：design prompt 重试 = **N/A（未启用）**（无域校验器→结构化失败项生产者接线）。挡 1 交付接口+过滤+测试+门禁。

## 5. R4 plan/exec 最小包

- `compiler/domains/plan/prompts/`：scenario `plan-decomposer-draft`（domain=plan, stage=S1, role=decomposer, variant=default, status=draft, version=1）。
- `compiler/domains/exec/prompts/`：scenario `exec-implementer-draft`（domain=exec, stage=S1, role=implementer, variant=default, status=draft, version=1）。
- 模板仅通用指令，无域语义词汇；lockfile 由 `compute_content_hash` 计算。

## 6. R5 go-live 门禁（tests 侧）

矩阵（pass/fail/N/A）：
- K2 投影器产出：design pass（本 change）；plan/exec N/A（无投影器接线，包为 draft）。
- `context_rendered` 可写台账：pass（已落地）。
- `runner.py` 写 `prompt_hash`：pass（已落地）。
- 结构化失败项接口（启用 prompt 重试时）：design = pass(挡1接口)/N/A(未启用)；plan/exec N/A。
- read allowlist 对齐：design pass（本 change）；plan/exec N/A（未声明 go-live）。

门禁：`compiler/tests/test_prompt_rollout_gate.py`；缺项 => 对应场景不得标 active（测试断言）。

## 7. R7 结转项处置

- `context_rendered.allowlist` 差异：**不纳入本 change**（后续协议对齐；需同批定值域/改协议/实现/测试）。
- 历史基线守卫“未跟踪/浅克隆退化为空判定”：**纳入本 change**（新建 lockfile 会踩中）+ 反例。
- `canonical_source_sha256` 文案漏提 / `.rddf/plans/compiler-prompt-layer.md` 主仓漂移：**不纳入本 change 代码/文档修复**（归属 compiler-prompt-layer 结转清理/后续 docs 小修），在本 design 记录归属。

## 8. R4 证据（执行时回填）

- base SHA：`66693d0d11158818ff1d056f6c0732a806b0ef61`（worktree 创建时 HEAD；本 change 未改 `compiler/kernel/**`）
- `git diff --name-only <base>...HEAD -- compiler/kernel`：空（执行时核对 0 行）
- `git ls-files --others --exclude-standard -- compiler/kernel`：空（0 行）
