# Prompt 制品层 · 机制真源（分层、渲染、版本与守卫）

> 配套决策：`docs/adr/ADR-compiler-001-prompt-artifact-layer.md`
> 本文是 Prompt 制品层**机制细节的唯一真源**；ADR 只引用本文条款，不复制定义式。

## 1. 固定分层与组装顺序

每次渲染的 prompt 由且仅由五块按固定顺序拼接，块间以固定分隔符连接（当前约定：块间 `\n\n`；具体字节由 `renderer_version` 冻结）：

| 序 | 层 | 内容 | 归属 | 可被模板改 |
|---|---|---|---|---|
| 1 | K1 协议块 | 域无关输出协议：只输出 JSON 对象、协议级 op 仅 `add_node` / `add_edge` / `set_field`、不出现域节点/边/字段名、禁工具声明；`protocol_version` + `protocol_hash` 标识 | 内核固定模板 | 否 |
| 2 | D1 角色契约 | 角色职责 / 权限边界 / 稳定约束与示例 | 域 prompt 包（按角色） | 是 |
| 3 | D2 场景任务 | 该阶段（可含 variant）目标、预期产出范围、域内指引 | 域 prompt 包（按 scenario） | 是 |
| 4 | K2 上下文块 | 域上下文投影器输出，`<<<CONTEXT_DATA>>>` / `<<<END_CONTEXT_DATA>>>` 定界为纯数据；**不截断**；`context_hash` 记入台账 | 内核/runner 经域投影器 | 否 |
| 5 | K3 重试反馈块 | 仅同阶段重试环内（L1 schema / L2 不变量）追加在尾部；内核据结构化失败项生成、经可见性过滤；无重试输入时该块整体不存在 | 内核生成 | 否 |

**模型输出与信封分工**：K1 规定模型回答的语义部分为 JSON 对象（含 `ops`，op 动词仅上述三个）；`RolePatchEnvelope` 字段集以 `ADR-design-001` 约束 3 与 `design-e2e-patch-protocol.md` §1 为唯一真源，本文不增删字段；`ops` 为模型语义输出，其余非语义字段由 runner 回填或按协议校验，模型不计算哈希。三域共用同一协议级 op 动词集与信封语义：新增 op 动词 ⇒ 升级 `protocol_version`，属内核改动，不计入「新增域零改动」。

## 2. 域 Prompt 包与发现规则

- 落点：`compiler/domains/<domain>/prompts/manifest.json`、纯文本模板（只允许 `.md` / `.txt`；其余扩展名与任何可执行逻辑均不允许）与 `versions.lock.json`。按 `ADR-design-011` AC2(iii) 的窄修订，`prompts/` 下允许 `.md`/`.txt` 声明式纯文本，仍禁 `.py`。
- `manifest.json` 的 `scenarios[]` 字段：

| 字段 | 含义 |
|---|---|
| `scenario_id` / `domain` / `stage` / `role` / `variant` | 身份与绑定键 `(domain, stage, role, variant)`；`variant` 缺省 `"default"` |
| `status` | `draft \| active \| deprecated \| retired`（**不参与 `content_hash`**） |
| `version` | 单调递增整数 |
| `content_hash` | `"sha256:" + 完整 hex`；输入见 §4 |
| `meta_vars` | 模板可引用的内核标量变量名子集 |
| `layers` | `role` / `task` 相对路径 + 各自文件字节 SHA-256 |

- 路径守卫：`layers` 路径必须相对该 `prompts/` 根且为普通文件；禁止绝对路径、`..`、逃出根的符号链接。
- 绑定键每键**至多一个 `active`**。默认解析只取 `active`；显式钉选 `(scenario_id, version)` 允许非 `retired`，台账记 `prompt_source = active_default | explicit_pin`。`draft`/`deprecated` 仅可显式钉选；`retired` 不再解析。只读查询入口：内核 prompt 模块 `resolve(scenario_id, version)`（不改状态）。
- 运行时解析根只认 `compiler/domains/*/prompts/manifest.json`；对 `compiler/tests/fixtures/prompts/` 的 fixture manifest 路径显式调用运行时入口须报「不在运行时 manifest 根」。
- 适配器约束：域包与新增域只增声明式数据，内核源码不改（除首次落地时一次性同步的 `ADR-design-011` 窄修订与白名单口径）。

## 3. 模板语法、变量边界与可见性

- D1 / D2 只允许字面文本 + `{{name}}` 单层替换；`name` 必须在 `meta_vars` 中声明且属于闭集 `{stage, role, instance, variant, run_id, attempt}`。**禁止**引用图/上下文投影值；禁止条件、循环、include、表达式求值、代码执行。
- 渲染为纯函数，输入元组 = `(manifest 条目, protocol_version/protocol_hash, renderer_version/renderer_hash, call_meta, K2 投影, K3 结构化条目)`；`call_meta = {stage, role, instance, variant, run_id, attempt}` 是 `meta_vars` 唯一取值来源。同输入逐字节确定；不含时间、环境、随机、宿主信息。未知/缺失变量、语法越界 ⇒ 渲染失败（fail-closed），不得静默空串。
- **K2 权威**：由该域上下文投影器产出，读集受既有 read allowlist 约束，投影结果以域真源为准（如 `IntentBrief` + 已决 `chosen`）；`raw_requirement`/`VOICE` 走 K2；prompt 包不得扩大读集。K2 整体进入且**不截断**，`context_hash` 覆盖完整投影；以固定定界符包裹为纯数据。
- **K3 来源与可见性**：
  - 条目只来自内核规范化后的结构化失败项 `{code, target, field, reason}`（域校验器/runner 在阶段校验边界产出）；不得拼接原始校验 stdout / 自由文本。
  - 仅当 `target` 位于本角色 **K2 同一可见范围**（其读集受 allowlist 约束）或本角色本轮写入集合时可进入 K3；其余失败项不进入 K3，由 runner 按 patch 协议 §6（L1/L2）处置（路由/升级）。
  - 确定性排序键 `(code, target, field, reason)` 字典序；默认上限 8 条（随 `renderer_version` 固定）。
  - K3 字节计入 `prompt_hash`，不计入 `context_hash`（后者只覆盖 K2 投影）。
  - 结构化失败项接口缺失 ⇒ 该域不得启用 prompt 重试（不拿原始 stdout 拼 K3）。

## 4. 版本、哈希与字节口径

- **域制品哈希**：`content_hash = "sha256:" + 完整 hex`，输入 = canonical JSON（UTF-8、键序稳定）`{scenario_id, domain, stage, role, variant, version, meta_vars, layers: {path: 文件字节 SHA-256}}`；**不含 `status`**。改文本必须新增 `version` + 新 `content_hash`。旧版本文件与条目不可变且**不物理删除**（`retired` 亦保留）；共享 D1 模板要改须新建路径 + 受影响场景全部升版本。
- **域版本锁**：`compiler/domains/<domain>/prompts/versions.lock.json`（append-only）记录每个 `(scenario_id, version)` 的 `content_hash`。守卫等式链（逐条相等）：`重算(工作树模板字节 + manifest 条目) == manifest.content_hash == lockfile[(scenario_id, version)]`；基线固定为**该 lockfile 的提交历史**（读取 `git log --format=%H -- <lockfile>` 的全部版本并逐版校验：只允许新增键，既有键哈希不得变化或删除），不取动态 merge-base。
- **内核块版本锚定**：`compiler/kernel/prompt/manifest.json` + 固定块资产 + `compiler/kernel/prompt/versions.lock.json`，同一等式链与历史基线。`protocol_version` ↔ `protocol_hash`（K1 字节）；`renderer_version` ↔ `renderer_hash`（层拼接 / K2 定界 / K3 排序上限规则与固定块资产规范序列化哈希）。同版本改内核块字节 ⇒ 红。
- **生命周期**：`draft`（仅精确钉选）→ `active`（默认）→ `deprecated`（仅精确钉选）→ `retired`（不再解析）；状态迁移不改 `content_hash`。回滚口径：scenario 置 `retired` / 停用解析即回到无该 scenario 的既有路径；已提交 lockfile 与内核模块保留。
- **台账锚定**：`model_called` payload 追加 `prompt_ref = {scenario_id, version, content_hash, protocol_version, protocol_hash, renderer_version, renderer_hash}` 与 `prompt_source`；既有 `prompt_hash` / `raw_output_hash` / `raw_ref` 语义不变；信封字段集不动（不含 `prompt_ref`）。
- **字节域**：渲染产出按固定分隔符合成的单一字符串，作为唯一 fragment 交给后端；`prompt_hash = "sha256:" + 完整 hex` 的字节域 = runner 交付给后端的该 fragment 字节（含全部层与分隔符），并原样落盘 `compiler/runs/<run_id>/raw/<role>-<attempt>.prompt.txt`。`session.request_body()` 的 fragments 必须恰为该单一字符串。宿主注入字节（`AGENTS.md` / skills 等，P-4）不入 `prompt_hash`，另按 P-4 记录。A 后端现状为单条 user 消息，K1 禁工具是 user 级软约束；未来 `system` 通道映射归 `backends/<backend_id>/` 并须进请求体审计。

## 5. 守卫矩阵与前置依赖

| 守卫 | 判据 |
|---|---|
| manifest schema / 扩展名 / 路径 / active 唯一 | 非法字段、非 `.md`/`.txt`、逃根路径、重复 active 被拒；允许 fixture manifest 被运行时入口拒绝（非平凡：显式调用报「不在运行时 manifest 根」） |
| 域 lockfile 等式链与历史 | 工作树重算 == manifest == lockfile；lockfile 全部提交历史只允许新增键；共享 D1 改动牵动未升版引用方 ⇒ 红 |
| 内核块资产 | kernel manifest / versions.lock 等式链与历史；同版本改字节 ⇒ 红 |
| 生命周期 / 钉选 | 默认解析拒绝 `draft`/`deprecated`/`retired`；显式钉选仅非 `retired` 并记 `prompt_source`；`retired` 可精确只读查询且字节未删 |
| 语义词表守卫 | ① 既有 `compiler/tests/test_single_impl.py` 的 `DESIGN_TOKENS` 对既有 `compiler/kernel/**/*.py` 口径不变（不含角色名/通用字段名；现状 `patch_auth.py:10`、`isolation_probe.py` 的 `/proc/<pid>/status` 保持绿）；② 新增守卫仅扫 `compiler/kernel/prompt/**`（模块 + 内核固定块模板资产），词表 = 各域**专属**语义标识符（节点/边/字段名，排除 `status` 等通用词）∪ 域角色名，按标识符/整词匹配，排除裸目录名 `design`/`plan`/`exec` 与 `domains/...` 路径字面量；词表载体放 `compiler/tests/` 侧；阳性对照（注入 `CHOICE` 或 `architect` ⇒ 红）与阴性对照（含 `compiler/domains/<domain>/prompts/manifest.json` 与 `/proc/<pid>/status` 的样本 ⇒ 绿） |

**前置依赖（go-live 前须完成，缺失则 scenario 不得标 `active`）**：

1. 上下文投影器产出 K2；`context_rendered` 事件进入 `ledger.EVENT_NAMES`；`runner.py` 写 `prompt_hash`。
2. `compiler/domains/design/role_read_allowlist.json` 与源方案读隔离矩阵**对齐（含补齐与收窄）**：补齐缺失键（`driver`、`specifier`→`VOICE`、`author`→`ADR`/`DESIGN`/`CHOICE` 等）；收窄过宽读集（design `architect` 已收窄为不含 `OPTION`，与源方案 §6.3「只见 `IntentBrief`、不看选项/推荐」一致；CHOICE 的 `recommendation`/`options` 由域侧投影器按角色做字段级隔离）。与源方案的逐角色差异登记在 allowlist 的 `_meta.read_isolation`（批准人 + 落点 + 机判），机判见 `compiler/tests/test_prompt_rollout_gate.py`；**逐角色登记齐全即视为满足本前置**（登记须含批准人 + 落点 + 机判，且对应机判为绿）；残留项（architect 的 IntentBrief 化、auditor 的快照/`graph_hash` 投影、author 的冻结产物全集）归属后续 architect 裁决。
3. 启用 prompt 重试的域须有域校验器 → 内核的结构化失败项接口（`code/target/field/reason`，可判可见性过滤）。
   （2026-12-18：`compiler-prompt-retry-e2e` 落地后，design 域的失败项生产（`workflow-transformer/design/failure_items.py`）、可见性过滤接线与 attempt 重试编排（`prompt_retry.py`，域侧编排属对协议 §8「重试判定归 runner」的**已登记偏离**，见该 change 的 design.md §2）已就位；端到端证据见 `compiler/tests/fixtures/prompt_retry/evidence.json`，挡 2 状态由门禁**从证据派生**（`compiler/tests/prompt_golive_gate.py::retry_status`）。⚠️ 边界：重试**不含 patch 应用**，无靶向失败不产条目，`written_targets` 恒为空。）

> ⚠️ 2026-12-28 转正同步注（ADR-compiler-002 转 Accepted 批次；履行 compiler-gate-domain-param design.md §4 / verify G5 指定的 architect 交接）：go-live 门禁已按 ADR-compiler-002 参数化为 `compiler/tests/domain_gate_registry.py` 的 `DOMAIN_TABLE` 与 `compiler/tests/prompt_golive_gate.py`，并改为双向对账 fail-closed（未登记域 / 登记失效 / 域包残缺不依赖场景 `status` 即报违规，`active_gate_violations` 返回值可能因失配而非空）。`active_gate_violations` 的现存调用/引用点全部在 `compiler/tests/` 侧（`test_prompt_rollout_gate.py`、`test_domain_gate_registry.py`、`gate_parity_snapshot.py`，由 ClosureScopeRegistrationTests 机判）；`compiler/kernel/runner.py` 不调用该门禁 —— 运行时层未关闭仍成立（运行时接门禁属内核改动另案）。未声明 go-live 的域（knowledge、plan、exec）L1 登记校验仍评、L2 五项前置记 N/A（附理由「未声明 go-live」）。
