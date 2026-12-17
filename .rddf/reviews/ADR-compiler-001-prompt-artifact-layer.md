# ADR-compiler-001 审稿报告

## 意图检查点

- **意图来源**：用户本轮指令——在上一轮讨论基础上切换到 architect 继续深入架构设计，要求设计除 design 域外也适用于计划域、执行域，允许灵活添加不同场景，并支持长期维护管理。
- **范围边界**：本 ADR 只裁 prompt 制品层的分层 / 归属 / 渲染 / 版本与台账锚定 / 扩展与维护守卫及其与既有 kernel、信封的边界；不改 runner 状态机、patch 协议与信封字段集、域 schema / 校验语义、模型路由、隔离 P-2/P-4 载体、插件交付规格；不写具体 prompt 文案。
- **明确不在范围**：具体 design / plan / exec 的 prompt 文本与角色任务内容；RoleExecutor 实现；读集 allowlist 缺口修复本身（仅登记为前置依赖）。
- **审查域**：其他审查（项目内架构文档，非 `~/.config/opencode/**` 治理面）。
- **意图检查点处置**：意图已由用户明确给出且不存在多种合理解读，**未调 metis**；直接进入 oracle 审查（未与 oracle 并行）。

## oracle 第 1 轮

判定：`REJECT`（4 项 BLOCKER + 中等 / 低优先建议）。

| # | finding | 处置（v2） |
|---|---|---|
| B1 | 与 `ADR-design-011` AC2(iv) 与 `test_single_impl.py` 的 `DATA_DRIVEN_WHITELIST` AST 守卫冲突，且未登记同步项 | 新增 §6「同批原子同步清单」：把 prompt 包 loader/guard 归类为装载期配置 schema/完整性校验窄例外并同步修订 ADR-011 AC2(iv) 口径、测试白名单、两份 README 与 patch 协议 |
| B2 | `content_hash` 把 `status` 纳入会破坏生命周期迁移后的历史锚定；同版本改内容同批更新 hash 可静默通过；共享 D1 模板连带漂移 | 哈希输入改为仅不可变身份与渲染输入、排除 `status`、完整 `sha256:`；引入 append-only `prompt-versions.lock.json` 与基线 ref 比对；AC7 增同步篡改、共享模板、生命周期后哈希一致三类反例 |
| B3 | D2 变量插值与 K2 职责重叠、「内核保留值」无界旁路 | D1/D2 仅允许 `meta_vars` 声明的内核标量元数据闭集；图/allowlist 内容只走 K2 并计入 `context_hash`；取消内核保留值旁路；§5 登记读集 allowlist、投影器、`context_rendered` 等前置依赖；AC9 加 go-live 门禁 |
| B4 | K1 协议 op 集含糊（遗漏 `set_field`）、内核版本未锚定、`prompt_hash` 与线上字节脱节 | K1 钉死协议级三动词且禁域词汇；`prompt_ref` 增 `protocol_version` 与 `renderer_version`；规定单 fragment 原样投递、`prompt_hash` 等于传输字节哈希、落盘 `raw/<role>-<n>.prompt.txt`；AC3 黄金哈希与 AC6 传输捕获断言 |
| M1 | 缺少 prompt 试验/灰度合法通道 | 增 `draft` 状态、显式版本钉选与 `prompt_source` 台账字段；AC7 覆盖 |
| M2 | 未说明真实宿主单条 user 消息投递、禁工具仅为软约束、K2 数据定界 | §3 显式写明 A 后端现状与 `system` 通道归适配器审计；K2 固定定界符包裹为纯数据 |
| M3 | 渲染后 prompt 快照未落盘 | 规定存 `compiler/runs/<run_id>/raw/<role>-<attempt>.prompt.txt` 并对其算 `prompt_hash` |
| M4 | K3 重试反馈作用域未限 | 限定仅同阶段重试环（L1 schema / L2 不变量）；AC3 输入元组含 K3 错误列表 |
| L1 | 夹具模板与 `status` 枚举矛盾及路径逃逸 | 夹具模板移 `compiler/tests/fixtures/prompts/`，不进运行时 manifest；增 `layers` 路径守卫；完整 SHA-256 |
| L2 | AC1 词汇扫描仅 `*.py`、词表不全 | AC1 与 §4 维护守卫扩到 kernel 模板资产 `.md/.json` 并扩充词表 + 反例自检 |

## oracle 闭合复审（第 2 次调用，限 BLOCKER 闭合）

判定：`REJECT`（仅 BLOCKER 4 残留 1 处直接矛盾，另 3 项 BLOCKER 确认闭合）。

| # | 闭合结论 | 残留 / 处置 |
|---|---|---|
| B1 | 闭合 | 编辑提示：`AC2(iv)` 窄修订移至 §6 并注明「内核 prompt 模块首次落地时一次性同步」→ 已改 |
| B2 | 闭合 | — |
| B3 | 闭合 | 编辑提示：渲染输入元组补 `call_meta` 来源；旧措辞「allowlist 投影尚未产出某变量」→ 已改（元组补 `call_meta`；改为 K2 投影缺失则 scenario 不得 go-live） |
| B4 | 主体闭合，残留直接矛盾 | `RolePatchEnvelope` 字段逐项枚举共 12 键却声称「11 字段」与 AC6「恰好 11 项」互斥 ⇒ 改为直接引用 `ADR-design-001` 约束 3 / `design-e2e-patch-protocol.md` §1 为唯一真源，本 ADR 不自行枚举或计数；AC6 改为字段集与真源一致、不增删字段、不含 `prompt_ref`；§6 同步行标注既有「11 项」旧称与 §1 示例计数差由 architect 同批做事实性对齐（不改字段语义）→ 已按 oracle 给出的最小修法完成（纯机械文本对齐，无新设计取舍，未开启新审稿轮） |

## critic（arch 档）

第 1 轮判定：`REJECT`，`mergeable: no`，`scope_exceeded: false`（3 BLOCKER + 10 SHOULD_FIX + 4 NIT）。

### 处置（v3）

| # | finding | 处置 |
|---|---|---|
| B1 | AC1 词表把裸词 `design` 当域词汇，与 `ADR-design-011` AC6 的 `domains/design/...` 配置注入强制路径冲突（按字面实现现状 kernel 即红） | 词表改为**语义标识符**（schema 节点/边/字段名 + 角色名，整词/标识符匹配），明确排除裸目录名与 `domains/...` 路径字面量；增阳性 + 阴性对照（`CHOICE` 注入 ⇒ 红；既有 `patch_auth.py` 的 `domains/design/...` ⇒ 绿）；§6 同步 `test_single_impl.py` 匹配方式与阴性对照；§7 登记词表口径偏离 |
| B2 | 模板 `.md`/`.txt` 与 `ADR-design-011` AC2(iii)「只有 `.json`/`.yaml`」冲突，且机器守卫只查 `.py` 会假绿 | §2 显式裁决模板形态为纯文本 `.md`/`.txt`（声明式、无逻辑），§6/§7 按其修订程序窄修订 AC2(iii) 并同步守卫（允许 `.md`/`.txt`、仍禁 `.py` 与其他扩展名）；AC2 增「非允许扩展名被拒」 |
| B3 | K3 内容来源/读集/哈希归属未裁决，L2 失败行可泄露被隔离结构（如 Architect 的 `OPTION` 信息），确定性依赖尚未存在的失败行契约 | §1/§3 定义 K3 只来自内核规范化结构化失败项 `{code,target,field,reason}`，按该角色读集/本轮写入集合过滤（其余不入 K3，由 runner 路由/升级）；K3 字节入 `prompt_hash`、不入 `context_hash`；§5/AC9 登记结构化失败接口为 go-live 前置依赖；AC5 增隐藏 `OPTION`/`recommendation` 失败项不进 prompt 的反例 |
| SF1 | AC6 字节口径二义（`request_body()` 只返 fragments、宿主注入存在） | §3/AC6 固定字节域 = runner 交付后端的单一 fragment 字节（含全部层/分隔符），等于快照与 `request_body()` fragment 哈希；宿主注入字节排除并按 P-4 另记 |
| SF2 | §6 缺 `ADR-011` §1 目录清单与职责表两行；需边界/偏离登记节 | §6 增补两处新目录/锁文件；新增 §7「与既有 ADR 的边界 / 偏离登记」表 |
| SF3 | guard 等式链含糊、基线二选一、lockfile 落点未定 | §4 明确三向等式（重算 == manifest == lockfile）、基线固定为 lockfile 的 git 提交历史（逐版只允增键）、域锁落点 `compiler/domains/<domain>/prompts/versions.lock.json` |
| SF4 | K1 内核资产无哈希/基线，历史 `prompt_ref` 对内核块不可复算 | §4 增内核 `compiler/kernel/prompt/manifest.json` + `versions.lock.json`，`protocol_version/hash`、`renderer_version/hash` 进 `prompt_ref`；AC7 增同版本改内核块字节 ⇒ 红 |
| SF5 | 「新增域零改动」隐含 op 集共用假设未写明 | §1 写明共用 op 动词集假设；新增 op ⇒ 升 `protocol_version` 属内核改动、不计入零改动；AC2 同步 |
| SF6 | K2 权威措辞与既有真源不符（域上下文投影器，如 `IntentBrief`+`chosen`） | §3 改为「域上下文投影器（读集受 read allowlist 约束，投影结果以域真源为准）」 |
| SF7 | 出现未定义的「截断规则」 | §1/§3/AC4 明确 K2 不截断、`context_hash` 覆盖完整投影；`renderer_version` 锚定 K3 条目上限与排序规则 |
| SF8 | AC8「解析失败」可平凡满足 | §2/AC8 改为显式把 fixture manifest 路径交给运行时解析入口须报「不在运行时 manifest 根」，并断言解析根集合不含夹具路径 |
| SF9 | AC1 缺匹配方式与阴性对照 | 同 B1：标识符/整词匹配 + 阳性/阴性对照 |
| SF10 | 无回滚 / 退役路径 | §4 回滚口径：置 `retired` / 停用解析即可回到既有路径；版本锁与内核模块保留 |
| NIT1–3 | 锁文件落点、旧版本淘汰口径、历史查询入口 | §4 落点已写；旧版本/模板永不物理删除；`resolve(scenario_id, version)` 只读查询入口写入 §2 |

### 闭合复审（第 2 次 critic 调用，限 BLOCKER 闭合）

判定：`REJECT`，`mergeable: no`，`scope_exceeded: false`。
- **B1 = 部分闭合**（残留 BLOCKER）：新词表口径「schema 字段名 + 角色名」整词匹配若按字面扫全 kernel，现状已有命中（`patch_auth.py:10` 文档串 `writer=evaluator`、`backends/host_session/adapter.py:10` 的 `owner = architect`、`isolation_probe.py:89,90,94` / `base.py:102` 的 `/proc/<pid>/status`）⇒ AC1 在 t0 即红，阴性对照样例自身也是命中源。
- **B2 = 闭合**（模板形态裁决 + AC2(iii) 窄修订同步登记）；附 1 条 SHOULD_FIX（ADR-011 修订程序须记录用户批准来源）。
- **B3 = 决策面闭合**（来源/可见性过滤/哈希归属/接口依赖均裁决）；附 1 条 SHOULD_FIX（K3 过滤用 allowlist 读集 vs K2 用域真源投影 ⇒ 同一可见范围两套基准，design `architect` 读集含 `OPTION` 仍可经失败反馈泄露）。
- 其余 SHOULD_FIX / NIT：ADR-011 批准来源、K2/K3 可见性基准统一 + §5 登记过宽读集收窄、词表载体位置、K3 排序键与上限、K3 与 patch 协议 §6 交叉引用。

### 处置（v4，文档拆分 + ADR-011 窄修订）

- **按文档分工拆分**：决策留本 ADR；机制细节迁入新 `docs/architecture/prompt-artifact-layer.md`（唯一真源），ADR 只引用不复制定义；`ADR-design-011` 已按用户 2026-12-16 批准的窄修订同步（§1 目录/职责表、AC2(iii)/(iv)、AC6 词表口径，并加用户裁决元数据行）。
- **B1 残留修复**：机制真源 §5 守卫矩阵明确——① 既有 `test_single_impl.py::DESIGN_TOKENS` 对既有 `kernel/**/*.py` 口径不变（不含角色名/通用字段名，现状 `patch_auth.py` 文档串与 `/proc/<pid>/status` 保持绿）；② 新增词表守卫**仅扫 `compiler/kernel/prompt/**`**（模块 + 内核固定块模板资产），词表 = 各域**专属**语义标识符（排除 `status` 等通用词）∪ 域角色名，按标识符/整词匹配，排除裸目录名与 `domains/...` 路径字面量；词表载体放 `compiler/tests/`；阳性（`CHOICE`/`architect` 注入 ⇒ 红）与阴性（`/proc/<pid>/status`、`domains/design/...` 路径 ⇒ 绿）对照。ADR AC1 同步重写。
- **K2/K3 可见性统一**：机制真源 §3 K3 过滤基准改为「与 K2 同一可见范围（读集受 allowlist 约束）」；§5 前置依赖与 AC9 明确 read allowlist 需与源方案读隔离矩阵**对齐（含补齐与收窄，特别 design `architect` 的读集收窄）**。
- **其余项**：ADR-011 窄修订的用户批准来源写入 ADR 元数据「用户裁决」行、§6/§7 与 ADR-011 元数据；K3 排序键 `(code,target,field,reason)` 字典序 + 默认上限 8；K3 其余失败项处置指向 patch 协议 §6 L1/L2；词表载体放 tests 侧写入机制真源 §5 与 ADR §6 同步行。
- 用户于本回合批准 critic 第 3 轮定向闭合复审。

### 第 3 轮定向闭合复审（用户 2026-12-16 批准）

判定：`APPROVE_WITH_CONDITIONS`，`mergeable: yes`，`scope_exceeded: false`，**零 BLOCKER**。

- **B1 残留 = 闭合**（逐条核对）：新守卫仅扫 `compiler/kernel/prompt/**`，第 2 轮四处命中点不在范围；既有 `DESIGN_TOKENS` 口径不变且现状 kernel 绿；排除通用词/裸目录名/路径字面量与整词匹配；词表载体在 tests 侧；阳性 + 阴性对照齐备。
- **文档拆分与 ADR-011 窄修订无新矛盾**：ADR↔机制真源引用逐条对应；ADR-011 `git diff` 6 hunk / +12 −3 严格落在用户已批准四项内（元数据用户裁决行、§1 清单/职责表、AC2(iii)/(iv)、AC6），§6 同步清单/AC7/已知限制/Status 未动；第 2 轮三条 SHOULD_FIX 随之闭合。
- **SHOULD_FIX（记录后处置）**：既有 kernel `.py` 内域角色名不在收窄后的 `DESIGN_TOKENS` 机判覆盖内 ⇒ 已登记为 ADR 负面/风险段与 ADR-011 AC6 段的残余风险（不改口径，另案清理）。
- **NITs 处置**：§6 的 ADR-011 行已标「已完成 · 2026-12-16」；ADR-011 AC6 改「不含纯角色名 token」；机制真源 §5 阴性样本补 `compiler/domains/<domain>/prompts/manifest.json`。

### 收口

- Status：`Draft` → **`Proposed`**（2026-12-16；oracle → critic 双审完成、零 BLOCKER，无需再开审稿轮）。
- 关联 change：`backlog: compiler-prompt-layer` 占位（architect 不创建 openspec change；待 planner 登记到 roadmap 后回填）。
- 机制真源：`docs/architecture/prompt-artifact-layer.md`（新建）。
- 已按用户 2026-12-16 批准落地 `ADR-design-011` 窄修订（四项）。
- 后继实施 change 待办（同步清单尚未落地的三行）：`compiler/tests/test_single_impl.py`、两份 README、`docs/architecture/design-e2e-patch-protocol.md`；及机制真源 §5 的 go-live 前置依赖。

### 立项后回填与开工门禁（2026-12-17，architect）

- planner 已立项：`.rddf/improvements/compiler-prompt-layer.md`（用户 2026-12-17 选方案 A：拆 `compiler-prompt-layer` + `compiler-prompt-domain-rollout` 两个 change）；ADR `关联 change` 行已回填为两者。
- `docs/architecture/design-e2e-patch-protocol.md` 同步完成：§1 模型语义输出 / runner 回填分工（并事实对齐信封字段数 **12 项**，旧称「11 项」；同步修 `ADR-design-002` 同处计数）、§4 `model_called` 示例与约束补 `prompt_ref` / `prompt_source`、prompt 快照路径 `raw/<role>-<n>.prompt.txt`。信封字段集未改。
- **`compiler/README.md` / `compiler/kernel/README.md` 未能在 architect 角色落盘**：`role-gate` 返回 `architect` 写集 = arch_paths + 治理面 + `.rddf/reviews`，不含 `compiler/**`（ADR §6 原「角色」列写 architect 与机器写集冲突）⇒ 已把该行角色改为 `builder`（由 builder 在 P0 前同批落盘），并保留本记录。
- 未入库架构文档基线（`ADR-compiler-001`、`prompt-artifact-layer.md`、`ADR-design-011` 窄修订、本审稿报告）与本次同步在同一批提交。
