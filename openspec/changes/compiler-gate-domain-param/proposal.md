# compiler-gate-domain-param

**ac_sharing**: full
**source_improvement**: compiler-gate-domain-param
**siblings**: []

## Why

新增一个域在当前仓里**没有合法路径**：域相关常量在 `prompt_golive_gate.py` 里全是 **design 硬编码**（域→投影器 / 域→allowlist / 域→已知节点类型 / allowlist 补齐收窄判据 / 重试产物路径），两处测试又把域集合**写死**（`{"design","plan","exec"}` 与「磁盘 manifest 目录名集合 == 登记集合」）。

⇒ 结果是：**磁盘上出现未登记的域包时，`active_gate_violations` 会静默跳过它**（该函数只遍历登记集合）—— 漏登面在 CI 层就存在，而当前只靠一条测试断言兜底（**测试是「发现」，不是「门禁」**：CI 红与门禁拦阻是两种失效语义）。

同时 `retry_status(root, domain)` **忽略 `domain` 参数**、只读全局 `RETRY_EVIDENCE` ⇒ 某域缺证据却回退读别域证据时，「无证据」会被误判成 `enabled`。

⇒ 本 change 把「域清单」变成机器可核对的单一事实源：**新增域 = 加一行登记**；**漏登记 = 门禁报违规**。

| 依据 | 取什么 |
|---|---|
| `docs/adr/ADR-compiler-002-domain-parametrized-golive-gate.md`（Status=`Proposed`） | 决策一~五（域登记按域参数化 / 双向对账 fail-closed / 落点 / knowledge 登记档位 / 门禁不吸收域谓词）+ Verification **AC1–AC7**。**本文只引用编号，不复制其判定式与表** |
| `docs/adr/ADR-design-011-project-layout.md` **AC2(iv)** | 数据驱动逃逸口封堵：读 `domains/**` 数据只能用于配置注入；产出判定/抛违规的模块须逐路径列入白名单（现为 `patch_auth.py` / `gate_machine.py`）⇒ **参数化表落 `compiler/tests/` 侧**（`ADR-compiler-002` 决策三） |
| `docs/architecture/prompt-artifact-layer.md` **§5** | go-live 五项前置与「场景标 `active` 的前提」 |
| `.rddf/reviews/knowledge-domain-architecture.md` | 本批 2 篇 ADR + 4 篇机制文档的审稿档案（含 oracle 1 轮 + critic 4 轮） |

**不构成开工前置**：`ADR-compiler-002` 的 Status 为 `Proposed` 而非 `Accepted`。按本仓先例（`compiler-prompt-layer` 在 `ADR-compiler-001` 为 `Proposed` 时即立项并归档），**`Proposed` 不阻塞立项**；但**转 `Accepted` 属 architect 动作，不在本 change 的 AC 内**。

## What Changes

**In Scope**:

- `compiler/tests/prompt_golive_gate.py`：域相关常量（域→投影器 / 域→allowlist / 域→manifest / 域→已知节点类型 / allowlist 判据 / 重试产物路径）收敛为**一张按域参数表**；`active_gate_violations` 改为**双向对账**（磁盘发现集 ∪ 登记表集，三类失配各自报违规）；`retry_status` / `_evidence_state` 改为**按域取证据**（某域无证据 ⇒ 挡 2 状态 `N/A`，**不串域**）；`retry_driver` **登记但不消费**（保持既有判定不变）。
- `compiler/tests/` 侧**新契约测试**：参数化表 ↔ 磁盘双向对账；三类失配反例；design parity；按域取证据不串域；门禁不含域谓词；调用方清单与「运行时层未关闭」事实登记。
- `compiler/tests/test_prompt_rollout_gate.py`：两处**写死域集合**的测试改为**独立**集合等价断言（磁盘域集合 == 登记集合；**不得**两边同源自证）。
- `compiler/tests/test_prompt_manifest.py`：lockfile **历史基线守卫**覆盖新增域（当前只硬编码 design 一条）。

**Out of Scope**:

- **任何域的落地**（`compiler/domains/knowledge/**` 等）⇒ 归 change B `knowledge-qa-e2e`。
- `compiler/kernel/**` 任何改动；`compiler/domains/**` 任何改动。
- 把门禁接进 `compiler/kernel/runner.py`（**运行时层未关闭**是既成事实 ⇒ 另案，不得在本 change 顺手接）。
- knowledge 域的场景 / prompt 包 / 允许范围。
- `ADR-design-011` 白名单的修改（决策三的落点使本 change **无需**改白名单）。
- 任何**业务谓词**进入门禁（`ADR-compiler-002` 决策五）。

### 变更项（逐条；逐字取自 improvement 的 `## What Changes` 节）

1. **参数化表**（落 `compiler/tests/` 侧，**不进** `compiler/domains/` —— `ADR-design-011` AC2(iv) 封堵「据 domains 数据返回门禁判定结果」；依据是「tests 目录豁免 + 迁移成本」）。
2. **双向对账**（决策二）：三类失配各自报违规 —— 未登记域 / 登记失效（路径不存在 · `domain` 与目录名不符 · lockfile 不匹配）/ 域包残缺（`compiler/domains/<d>/` 存在但无 `prompts/manifest.json`，**须另外扫目录**才能发现）。manifest 校验**必须走内核运行时入口**（路径在运行时根内 + `domain` == 目录名 + lockfile 等式链），**不得**裸 `json.loads`。
3. **按域取证据**（决策四末段）：证据解析按 `domain` 取路径，空证据不串域。
4. **函数契约扩展的显式承认**：返回值 = 失配类违规 ∪ `active` 前置类违规 ⇒ 可能与「该域有无 `active` 场景」无关 ⇒ 既有调用方须同步，**不得**默认「返回空 ⇒ 无问题」。

**顺序约束（硬）**：本 change **必须先于** change B 落地 —— 先落域包 manifest 而门禁仍是旧硬编码 ⇒ 两处写死集合的测试直接红；本 change 先落 ⇒ 两处集合测试一路绿。
## Capabilities

- **C1 域清单单一事实源**：新增域的合法动作 = **加一行登记**；不再需要「改 N 处硬编码 + 补 N 处测试」。
- **C2 漏登记在 CI 层被拦**：磁盘出现未登记域包 / 登记失效 / 域包残缺 ⇒ 门禁报违规（**独立于**该域有无 `active` 场景）。
- **C3 证据按域隔离**：某域缺证据不再被误判成 `enabled`（消除「门禁绿但证据实为别域」的假绿）。
- **C4 后续域的骨架**：参数化表 + 双向对账 + 冻结判据，是 change B（knowledge 域）直接复用的骨架。

## Impact

- **触碰面**：**只有 `compiler/tests/**`**（`prompt_golive_gate.py` + 两个既有测试文件 + 新契约测试）。**不碰** `compiler/kernel/**`、**不碰** `compiler/domains/**`、**不碰** `workflow-transformer/**`。
- **既有结论不变**：design 域的 go-live 结论与 `active_gate_violations` 的既有判定**逐项不变**（G1 parity 判据兜住）；`ADR-design-011` 的白名单**无需修改**。
- **已知脆弱点（留痕）**：参数化表的合法性完全挂在 `compiler/tests/` 目录被 AST 守卫跳过的现状上 ⇒ 若该跳过范围收窄，或门禁实现迁出 tests 侧 ⇒ 门禁实现本身即成 AC2(iv) 违规模块 ⇒ **须先改 `ADR-design-011` 白名单**；触发条件出现时本决策必须重审。
- **回滚**：删除参数化表与新契约测试、把两处集合测试改回原样即可 ⇒ **不涉及任何域包** ⇒ 回滚归因清晰（这是与 change B 分开的直接收益）。

## Acceptance

> 判据锚点 = `ADR-compiler-002` Verification **AC1–AC7**（本文只引编号）。**离线确定性**，不依赖任何模型凭据。

- [ ] **G1（design parity · AC1）**：以 `BASE` = 本 change 的基线提交，在 `BASE` 与 `HEAD` **两侧**分别取快照并逐项相等：① `domain_matrix(ROOT, "design")` 的五项前置**取值**与 **`reasons` / `detail` 文案**均相等；② `active_gate_violations(ROOT)` 的违规集合相等。⇒ 断言须用**命令**表达（同一份取值代码在两个 commit 上跑 ⇒ 两次输出逐字节相等），**不得**只比对工作区与索引。
- [ ] **G2（双向对账三类失配 · AC2）**：三类各构造一条反例且**均被报为违规**（不得静默跳过）：
  - **未登记域**：`compiler/domains/ghost/prompts/manifest.json` —— 必须是**完整合法包**（`manifest` 的 `domain` 字段 = `ghost` + `versions.lock.json` 等式链匹配 + `templates/*.md` + 正确 `content_hash`）⇒ **不得**用缺字段的假 manifest 充数（它会先死在 `load_runtime_manifest`，无法证明「未登记」检测）。
  - **登记失效**：三条各一条 —— 登记项的 manifest 路径**不存在** / `domain` 字段与目录名**不符** / lockfile **不匹配**。
  - **域包残缺**：`compiler/domains/orphan/` 有 JSON、无 `prompts/manifest.json` ⇒ 必须在**目录扫描**侧被发现（不在 manifest glob 内）。
  - 另须断言：校验**走运行时入口**（路径在运行时根内 + `domain` == 目录名 + lockfile 等式链），**不是**裸 `json.loads`；三类错误的错误信息可辨。
  - **回滚可判（AC4）**：**逆序**执行回退（先退参数化表、knowledge 的 manifest 仍在）⇒ 必被本条第一类判为「**未登记域**」报出（**不得静默**）⇒ 由此固定回滚顺序为「**先**停用/移除 manifest，**再**退表」。
- [ ] **G3（按域取证据不串域 · AC6）**：`retry_status(root, domain)` / `_evidence_state` **按 `domain` 参数**取证据路径；反例：把 design 的 `RETRY_EVIDENCE` 指向某未登记域 ⇒ 该域的挡 2 状态必须仍为 `N/A`（**不得**判成 `enabled`）；design 域自身结论不变（G1 已覆盖）。
- [ ] **G4（门禁不吸收域谓词 · AC5）**：门禁实现与参数化表中**不出现**任何**域判定谓词**（谓词编号与判定式标识符）；允许出现**声明式标识符**（节点类型名等基础设施字段）⇒ 断言为「词表扫描 + 阳性对照（注入一个判定谓词标识符 ⇒ 红）/ 阴性对照（声明式标识符 ⇒ 绿）」。
- [ ] **G5（不夸大关闭范围 · AC7）**：门禁**调用方清单**被登记（现状：仅 `compiler/tests/` 侧的测试）；`compiler/kernel/runner.py` **不调用**它这一事实被**显式登记为「运行时层未关闭」**；⇒ 追加**文档层**负向断言：仓内文档**不得**出现「运行时已拦未登记域」等价表述。
- [ ] **G6（两处写死集合测试改造 + lockfile 守卫覆盖）**：① 磁盘发现的域集合与登记集合**独立**相等（**不得**两边同源自证）；② 新增域的 `versions.lock.json` **已提交**（历史基线守卫不得报 `<uncommitted>`），且既有键**只增不改**。
- [ ] **G7（回归绿 + 无新增 skip）**：`python3 -m unittest discover -s compiler/tests` 全绿，用例数**不低于基线**且**无新增 skip**；`sha256sum -c compiler/fixtures/SHA256SUMS` 仍 6/6。

