# compiler-gate-domain-param · design

> **决策不在本文**：方向性决策（域登记按域参数化 / 双向对账 fail-closed / 参数表落点 / 登记档位 / 门禁不吸收域谓词）见 `docs/adr/ADR-compiler-002-domain-parametrized-golive-gate.md`（Status=`Proposed`）。本文只写**本 change 的实现形状与兼容面**，不复述决策、不复制判定式。

## 1. 实现形状

```
compiler/tests/
├── domain_gate_registry.py    ★新增：按域参数表 + 磁盘发现 + 双向对账
├── prompt_golive_gate.py      修改：常量改为派生；active_gate_violations 扩为双向对账；
│                                      retry_status / _evidence_state 改为按域取证据
├── test_domain_gate_registry.py ★新增：表一致性 + 三类失配反例 + 证据隔离 + parity
├── test_prompt_rollout_gate.py  修改：两处写死域集合测试改造
└── test_prompt_manifest.py      修改：lockfile 历史基线守卫覆盖面 → 遍历全部已登记域
└── gate_parity_snapshot.py     ★新增：design 域结论的稳定 JSON 取值器
                                          （G1 parity 的「同一份取值代码」载体）
```

**参数表 schema**（每域一行）：

| 字段 | 类型 | 语义 | design 域当前取值 |
|---|---|---|---|
| `manifest` | str（**必填**，登记项） | 该域的 prompt manifest 路径 | `compiler/domains/design/prompts/manifest.json` |
| `projector` | str \| None | 域上下文投影器模块路径 | `workflow-transformer/design/prompt_projection.py` |
| `allowlist` | str \| None | 域读集 allowlist 路径 | `compiler/domains/design/role_read_allowlist.json` |
| `known_node_types` | frozenset | 该域的节点类型集合（校验偏离登记用） | design 的 16 种 |
| `allowlist_criteria` | dict | 该域的 allowlist 对齐判据（**各域自定义**） | design 的补齐 / 收窄 / 偏离登记要求 |
| `retry_producer` | str \| None | 该域的失败项生产器 | `workflow-transformer/design/failure_items.py` |
| `retry_driver` | str \| None | 该域的重试编排器（**登记但不消费**） | `workflow-transformer/design/prompt_retry.py` |
| `retry_evidence` | str \| None | 该域的端到端证据 | `compiler/tests/fixtures/prompt_retry/evidence.json` |

`plan` / `exec` 两域当前**只登记 `manifest`**（⇒ 门禁只对它们做**登记校验**，不进 go-live 五项前置）。

## 2. 兼容面（AC1 parity 的硬约束）

以下既有符号与调用**必须保持**（既有测试直接引用它们）：

| 符号 / 调用 | 位置 | 约束 |
|---|---|---|
| `prompt_golive_gate.DOMAIN_MANIFESTS` | `test_prompt_rollout_gate.py:239` | 保持为 `dict`；⇒ 改为**从表派生**的视图 |
| `prompt_golive_gate.KNOWN_NODE_TYPES` | `test_prompt_rollout_gate.py:151` | 保持 design 口径 |
| `prompt_golive_gate.check_allowlist_alignment(path)` | `test_prompt_rollout_gate.py:164` | **单参**调用必须仍可用 ⇒ 判据参数化后置可选参数 |
| `prompt_golive_gate.active_gate_violations(root)` | `test_prompt_rollout_gate.py:232` | 签名不变；**返回值语义扩展**（见 §3） |
| `prompt_golive_gate.retry_status(root, domain)` | `test_prompt_retry_gate.py:38,82` | **两参**签名必须仍可用 |
| `runtime_manifest_paths()` | `test_prompt_manifest.py:410,431` | 来自 kernel，**不改** |

⇒ 既有常量**不删除**、只改为派生视图 ⇒ design 域的 `domain_matrix` 与 `active_gate_violations` 结论**逐项不变**（parity 判据 G1）。

### 2.1 G1 parity 的**命令载体**（critic SHOULD_FIX #8 ⇒ 补登记）

`compiler/tests/gate_parity_snapshot.py` 是 G1「断言须用**命令**表达」的载体：

```
# BASE 侧（实现前的基线提交）与 HEAD 侧跑**同一份**取值代码 ⇒ 输出逐字节相等
git archive <BASE> | tar -x -C /tmp/base
cp compiler/tests/gate_parity_snapshot.py /tmp/base/compiler/tests/
python3 /tmp/base/compiler/tests/gate_parity_snapshot.py /tmp/base > /tmp/base.json
python3 compiler/tests/gate_parity_snapshot.py > /tmp/head.json
diff /tmp/base.json /tmp/head.json      # 期望：无输出
```

⚠️ 快照取 `matrix` / `reasons` / `preconditions` / `in_scope` **与**
`active_gate_violations`（**排序后**的列表）⇒ 集合语义（AC1 要求「违规集合相等」，
顺序不属契约）。`test_domain_gate_registry.py::ParityTests` 是**工作区内**的回归护栏
（防后续改动悄悄漂移），**不替代**上面这条 BASE/HEAD 跨提交对照。

⚠️ **单例键带绝对路径**（critic SHOULD_FIX #4）：`domain_gate_registry` 与 `kernel`
的模块单例键均含**绝对路径** ⇒ 同一进程内**另一棵树**（BASE/HEAD 对照、worktree 与
主树并存）**不会**复用本树实例 ⇒ 跨树污染被排除；同一棵树内仍复用同一实例 ⇒
「测试改表」与「门禁读表」落在同一张表上（补丁真实生效）。

### 2.2 门禁入口**不提供**放行开关（critic SHOULD_FIX #1）

`reconciliation_violations(root)` 的签名**只有** `root` ⇒ 任何调用方都无法传
「忽略某目录」而静默关掉本 ADR 存在的理由。测试注入改走**私有名**
`_reconciliation_violations(root, *, ignored_dirs=())`；并有两条机判守护：
公开入口无任何可选形参 + 门禁实现**不**调用私有名入口。

## 3. 函数契约扩展（必须显式承认）

`active_gate_violations(root)` 的返回值从「仅 `active` 前置类违规」扩为：

```
返回值 = 失配类违规 ∪ `active` 前置类违规
```

⚠️ **返回值可能因「失配类违规」而非空 —— 与该域有无 `active` 场景无关** ⇒ 调用方**不得**默认「返回空 ⇒ 无问题」；本仓现有唯一调用方 `test_prompt_rollout_gate.py:232` 的断言 `assertEqual([], active_gate_violations(ROOT))` 仍成立（当前磁盘无失配）⇒ **不改该断言**，但**新增**两条反例断言（未登记域 / 域包残缺必被报出）。

## 4. 关闭范围（不得夸大）

| 层 | 状态 |
|---|---|
| 门禁函数内 | ✅ 关闭（决策二的改动生效于此） |
| CI 门禁层 | ✅ 生效（调用方**全部**在 `compiler/tests/` 侧） |
| **运行时层** | ❌ **未关闭** —— `compiler/kernel/runner.py` **不调用**本门禁 ⇒ 被标 `active` 的场景在运行时**不会**被拦 |

⇒ **登记落点（本 change 的写集边界内）**：本 change 只碰 `compiler/tests/**`（improvement 的
In Scope 明文），而 `docs/architecture/**` 属 `arch_paths`（architect 写集）⇒ 本 change **不改**
architect 的机制文档。改为**在契约测试侧把该事实变成可执行判据**：

| 登记项 | 实现 |
|---|---|
| 调用方清单 | `compiler/tests/test_domain_gate_registry.py::ClosureScopeRegistrationTests::test_gate_callers_are_all_on_tests_side` —— 扫全仓调用点，断言**全部**在 `compiler/tests/` 侧 ⇒ 有人把门禁接进运行时即红 |
| 「运行时层未关闭」 | 同文件 `test_kernel_runner_does_not_call_the_gate` —— 断言 `compiler/kernel/runner.py` 不含该调用 |
| 文档不得夸大 | 同文件 `test_docs_do_not_claim_runtime_blocks_unregistered_domains` —— 扫仓内 markdown，禁「运行时已拦未登记域」等价**断言**（**引用禁令**的句子合法 ⇒ 按否定语境豁免） |

⚠️ 机制文档（`docs/architecture/prompt-artifact-layer.md` §5）的对应登记**属 architect 写集**，
由 architect 在 ADR 转 `Accepted` 时一并处理 ⇒ 本 change **不越权**代改。

## 5. 两条防「假绿」的判据（必须实现到位）

| 判据 | 为什么 | 实现形态 |
|---|---|---|
| **集合相等不得两边同源** | 两处写死域集合测试若都读同一张登记表 ⇒ 恒真 | 磁盘侧从 `runtime_manifest_paths()` 取，登记侧从 `DOMAIN_MANIFESTS` 取；**两侧来源不同** |
| **空集恒真** | 表为空 / 发现逻辑返回空 ⇒ 断言平凡通过 | 每条断言前先 `assertTrue(集合非空)`（表非空、磁盘域非空、登记集合非空） |

## 6. 边界与已知脆弱点

| 项 | 说明 |
|---|---|
| **参数表合法性依赖目录豁免** | 表落 `compiler/tests/` 侧的理由是「tests 目录被 AST 守卫跳过」⇒ 若该跳过范围收窄，或门禁实现迁出 tests 侧 ⇒ 门禁实现本身即成 `ADR-design-011` AC2(iv) 违规模块 ⇒ **须先改 ADR-011 白名单**；触发条件出现时本决策必须重审（**已登记在 improvement 的风险段**） |
| **`retry_driver` 登记但不消费** | 该常量全仓零引用 ⇒ 参数化**不得**新增对它的强制校验（否则改变 design 域既有判定 ⇒ 破 parity） |
| **manifest 校验走运行时入口** | 不得裸 `json.loads` —— 那会放弃「路径在运行时根内 / `domain` == 目录名 / lockfile 等式链」三项检查 |
| **`allowlist_criteria` 按域自定义** | design 的判据是「角色 × 节点类型」粗筛；别的域可能是**集合关系** ⇒ 表项不可复用 design 的判据形态 |
| **域包残缺的发现路径** | `compiler/domains/<d>/` 存在但无 `prompts/manifest.json` ⇒ **不在** manifest glob 内 ⇒ 必须**另外扫目录**（且排除 `_` 前缀目录与 `__pycache__` —— 非域包） |
| **表键 ↔ manifest 路径的域必须一致** | `load_runtime_manifest` 只校验 manifest 自身 `domain` 字段 vs **路径所在目录名**，与**表键**无关 ⇒ 登记项若指向**别域**的 manifest，别名登记会零违规通过 ⇒ 对账侧必须补判 `路径所在域 == 表键` |
| **manifest 损坏时不得抛异常** | 前置类分支若裸 `json.loads` ⇒ manifest 不可解析即抛异常 ⇒ 返回值契约（失配类 ∪ 前置类）被异常打断，且其余域的前置类违规一并丢失 ⇒ 该分支跳过（损坏已由对账侧报为「登记失效」） |
| **`RETRY_PRODUCER` / `RETRY_DRIVER` / `RETRY_EVIDENCE` 是兼容视图** | 参数化后三者由表派生，但**无任何消费点**（`retry_driver` 按 ADR 决策四要求「登记但不消费」）⇒ 保留仅为向后兼容，不得据此新增校验（会破 parity） |

## 7. 与 change B 的关系

| 项 | 说明 |
|---|---|
| 顺序 | **B（`knowledge-qa-e2e`）必须后于本 change** —— 先落 knowledge 的域包 manifest 而门禁仍是旧硬编码 ⇒ 两处写死域集合测试**直接红** |
| 交接面 | 本 change 落地后，参数化表就位 ⇒ B 只需**加一行**登记 knowledge（**只登记 `manifest`** ⇒ 该域未声明 go-live 范围 ⇒ 门禁矩阵记 `N/A`） |
| 回滚 | 本 change **不涉及任何域包** ⇒ 回滚归因清晰（这是拆分带来的直接收益） |
