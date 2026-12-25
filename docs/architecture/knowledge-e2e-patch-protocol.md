# knowledge E2E · Patch 契约（域增量）

> 配套决策：`docs/adr/ADR-knowledge-001-deterministic-grounding.md`
> 配套真源：`docs/architecture/knowledge-e2e-predicates.md`（判定式唯一真源，本文只引编号）
> 用途：规定 **knowledge 域特有**的图模型、节点字段、引用载体、写鉴权与受保护字段。

## 0. 本文与通用协议的关系（先说清「不重复什么」）

通用 patch 协议**跨域共用**，本文**不重述、不复制**其定义式，一律指针引用：

| 通用内容 | 唯一真源 | 本文处理 |
|---|---|---|
| `RolePatchEnvelope` 字段集（基础 12 项 + 条件键 `g2_rev` 的封闭并集，见 `ADR-design-001` **D31**）、`ops` 与模型语义/信封回填的分工 | `docs/architecture/design-e2e-patch-protocol.md` §1 | **指针**，不复制 |
| 原子提交 / 幂等 / 基线校验 / 禁止根替换 / 写前鉴权 / 阶段子集校验 | 同上 §2 | **指针**；本文只写 knowledge 的**具体清单**（§4、§5） |
| 事件台账的事件名与字段 | 同上 §4 | **指针**；本文不新增事件名（§1 零改动声明） |
| 失败分流 L1–L5 | 同上 §6 | **指针**；本文只给 domain 特有的 code 表（§6） |
| prompt 五层组装、K2/K3 可见性、manifest/版本锁 | `docs/architecture/prompt-artifact-layer.md` | **指针** |
| 接地性谓词 | `docs/architecture/knowledge-e2e-predicates.md` | **指针**（本文只引编号） |

⚠️ 引用规约同 design 域：**引用方写「见 `knowledge-e2e-predicates.md` **KG3**」，不得把判定式抄过来**。本文出现 KG 编号处一律只写编号 + 一句用途。

## 1. 协议级零改动声明

| 项 | 结论 |
|---|---|
| 协议级 op 动词集 | **不变**：`add_node` / `add_edge` / `set_field`（`prompt-artifact-layer.md` §1） |
| `RolePatchEnvelope` 字段集 | **不变**（基础 12 项，通用协议 §1 的封闭并集；knowledge 域无 `relaxes` 触发边 ⇒ 信封恒为基础 12 项，条件键 `g2_rev` 不出现；见 `ADR-design-001` **D31**） |
| prompt 五层组装 / K2 定界 / K3 排序与上限 | **不变**（机制真源 §1、§3） |
| 内核事件名 | **不新增** |
| `compiler/kernel/**` | **零改动**。knowledge 域的artifact 投影器、失败项生产器、判定实现一律落在 `workflow-transformer/knowledge/`（单实现纪律，见 `ADR-design-011` §1） |

⚠️ 「零改动」是本域的**验收判据之一**（见 `ADR-knowledge-001` Verification 章）：任何需要在 `compiler/kernel/**` 加 knowledge 专属分支的做法，都等于承认「内核维度无关」这一命题失败 ⇒ 该做法应触发**重新裁决**，而不是就地加 if。

## 2. 图模型

### 2.1 节点类型

| 类型 | 语义 | 谁写 |
|---|---|---|
| `DOC` | 一份输入文档 | **摄取前置**（无模型） |
| `PASSAGE` | 文档的一个片段（切片） | **摄取前置**（无模型） |
| `QUESTION` | 一个用户问题 | **用户 / 编排层**（无模型） |
| `ANSWER` | 对一个问题的回答 | **模型角色 `answerer`** |

### 2.2 边类型

| 边 | 端点类型 | 谁写 | 语义 |
|---|---|---|---|
| `contains` | `DOC` → `PASSAGE` | 摄取前置（无模型） | 片段归属文档（**唯一**归属 ⇒ KG0/KG2 的「归属唯一」判据） |
| `answered_by` | `QUESTION` → `ANSWER` | **模型角色 `answerer`** | 题答对应（**恰好一条** ⇒ KG5） |

⚠️ **引用不是边**：引用携带 `quote`（摘录原文），而通用协议的边字段里**没有**承载「摘录文本」的字段；且引用必须与答案**原子**落盘（否则会出现「答案已写、引用边未写」的半截态）⇒ 引用采用 `ANSWER.citations[]` 内联数组（载体口径见真源 §2.2）。

### 2.3 schema 真源落点

knowledge 图的权威 schema 原件落 `workflow-transformer/knowledge/schema/graph.schema.json`，与 design 域同形（**原件只此一份**，禁止复制副本到 `compiler/fixtures/` 或示例目录——理由见 `ADR-design-011` AC3：副本会让字节守卫只覆盖副本）。

## 3. 节点字段（域特有 payload）

### 3.1 `DOC`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `id` | string | ✓ | 文档标识 |
| `title` | string（minLength 1） | ✓ | 展示名 |
| `text` | string | ✓ | **唯一落盘文本**（坐标空间的基准，见真源 §2.1） |
| `sha256` | string | ✓ | `sha256(DOC.text 的 UTF-8 字节)`。因摄取**不做任何归一化**（真源 §2.1）⇒ 它**等于原始输入字节的 SHA-256** ⇒ 可与图外 `input_snapshot.json` 的原始字节**直接对账** |

### 3.2 `PASSAGE`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `id` | string | ✓ | 片段标识 |
| `start` | integer ≥ 0 | ✓ | 相对所属 `DOC.text` 的起始码点下标 |
| `end` | integer > `start` | ✓ | 结束码点下标（半开） |
| `text` | string | ✓ | **必须**等于 `DOC.text[start:end]`（KG0） |

### 3.3 `QUESTION`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `id` | string | ✓ | 问题标识 |
| `text` | string（minLength 1） | ✓ | **用户原话**，不可被模型改写 |
| `candidates` | array of `PASSAGE.id` | ✓ | **冻结的候选集** `C_q`（检索前置写入；可为空数组 ⇒ 该题无召回） |

⚠️ `candidates` **必须冻结在图内**，不得每次投影现算（理由见真源 §2.3）。它是 KG4 的判据对象。

### 3.4 `ANSWER`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `id` | string | ✓ | 答案标识 |
| `status` | enum `answered` \| `unanswerable` | ✓ | 二分形态（KG1） |
| `text` | string | ✓ | 面向用户的回答文本（两种状态均非空） |
| `refusal_reason` | string | ✓ | 拒答理由。**schema 必填**：`status=unanswerable` 时必须非空，`status=answered` 时必须为空串（KG1）。⇒ 不存在「字段缺失」这一形态，缺失即 schema 红 |
| `citations` | array of `{passage_id, quote}` | ✓ | 引用数组（**两键**，见真源 §2.2）；`answered` 时 ≥1，`unanswerable` 时 =0（KG1） |

### 3.5 图根字段

| 字段 | 说明 |
|---|---|
| `version` / `project` / `nodes` / `edges` | 必备（同 design 域图根形状） |
| `documents_digest` | 本次输入文档集的内容摘要（`doc_id` + `sha256` 列表的规范哈希）。用于**陈旧检测**：文档字节变了而图未重摄取 ⇒ 旧引用偏移失效 |

⚠️ 输入文档的**原始字节**不落图，落 run 目录的输入快照（`examples/knowledge-e2e/runs/<run_id>/input_snapshot.json`），保证重放可复现（对照 design 域的同角色落点，见 `design-e2e-projections.md` §1）。

## 4. 写鉴权矩阵（域特有）

### 4.1 模型角色

knowledge 域只有**一个**模型角色：

| 角色 | 阶段 | 可写节点 | 可写字段 | 可写边 |
|---|---|---|---|---|
| `answerer` | `S2_ANSWER` | `ANSWER` | `ANSWER` 节点的全部字段（含 `citations[]`） | `answered_by` |

⚠️ **`answerer` 不得创建 `DOC` / `PASSAGE` / `QUESTION`，不得写 `contains` 边** ⇒ 模型在结构上无法把外部文档引入本次运行（这是「禁外部知识」**唯一可机判的部分**，见真源 §1.2）。

**本表的机读载体**：`compiler/domains/knowledge/role_write_allowlist.json`（纯数据，本轮**落地**）。形状与 design 域同名文件**同形**（`roles.<role>.{stage,node_types,fields,edges}`，见 `compiler/domains/design/role_write_allowlist.json`）——⚠️ **只取形状**，不复制 design 的语义（design 域的 `conditional_grants` / `kernel_only_fields` 是架构选型题特有的条件化写集，本域**没有**对应物 ⇒ 不设这两个键）。

⚠️ **`edges` 键的特别说明**：design 域的 `roles.*.edges`（如 `evaluator.edges = ["assesses"]`）**并未被内核 `patch_auth.py` 消费**（该执行器只读 `fields`，见 §4.4）⇒ 本域的 `edges` 键同样**不被内核消费**，但**必须**在数据里写明（写鉴权由域实现承担 ⇒ 域实现读它；契约测试也读它）。⇒ **不得**因为「内核不消费」就省掉这个键 —— 省略会让域实现与契约测试失去唯一真相源。

### 4.2 角色可见范围（读集）

`answerer` 的读集 = **该题候选集内的片段 + 该题问题文本**（K2 投影内容）。读集清单落在 `compiler/domains/knowledge/role_read_allowlist.json`（**只放数据**，判定逻辑在域实现）。

⚠️ 读集**必须收窄到候选集**：若把全部 `PASSAGE` 投影给模型，则 KG4 失去意义（模型能引的都在候选集内 ⇒ KG4 恒真）。⇒ 收窄判据是「投影内容 ⊆ `C_q`」，与 `prompt-artifact-layer.md` §5 前置 2 的「补齐 + 收窄」同型。

### 4.3 本域声明式包的文件集合（交付形态已钉死，不留「或」字）

**knowledge 域声明式包 = 下列 4 项**（全部本轮**落地**、全部纯数据）：

⚠️ **门禁有两层，不可混为一层**（这是本表的列口径）：

| 层 | 判什么 | 与「该域是否声明 go-live 范围」的关系 |
|---|---|---|
| **L1 登记校验** | 双向对账（未登记域 / 登记失效 / 域包残缺）+ manifest 校验（路径在运行时 manifest 根内 / `domain` 字段 == 目录名 / lockfile 等式链） | **无关** —— 已登记即评；「失配类违规」**不依赖**该域有无 `active` 场景（`ADR-compiler-002` 决策二） |
| **L2 go-live 五项前置** | `k2_projector` / `context_rendered_event` / `runner_prompt_hash` / `failure_item_interface` / `allowlist_alignment` | **有关** —— 须该域声明 go-live 范围才评；未声明 ⇒ 门禁矩阵记 `N/A`（附理由「未声明 go-live」，`ADR-compiler-002` 决策四） |

⇒ **「knowledge 未声明 go-live」只意味着 L2 不评，不意味着 L1 不评**：knowledge 的 `manifest.json` 是它的**唯一登记项**（决策四）⇒ 仍**参与 L1** 的双向对账与 manifest 校验。

| # | 文件 | 内容 | 参与 **L1 登记校验** | 参与 **L2 go-live 前置** |
|---|---|---|---|---|
| 1 | `compiler/domains/knowledge/role_read_allowlist.json` | `answerer` 的**读集**声明 + `_meta`（purpose / source / note） | **否**（**非登记项** —— 决策四只登记 manifest） | **否**（未声明 go-live 范围） |
| 2 | `compiler/domains/knowledge/role_write_allowlist.json` | `answerer` 的**写集**（§4.1 的机读载体：节点 / 字段 / 边） | **否**（同上） | **否**（同上） |
| 3 | `compiler/domains/knowledge/protected_root_fields.json` | §5 的**受保护字段**清单 | **否**（同上） | **否**（同上） |
| 4 | `compiler/domains/knowledge/prompts/`：`manifest.json` + `templates/*.md` + `versions.lock.json` | 本域 **Prompt 制品包**（声明式，见 `prompt-artifact-layer.md` §2） | **是** —— `manifest.json` 是 knowledge 的**唯一登记项**（决策四）⇒ 参与双向对账与 manifest 三项校验；`templates/*.md` 与 `versions.lock.json` **随 manifest 的校验链**覆盖（`load_runtime_manifest` → `validate_lockfile`） | **否**（未声明 go-live 范围 ⇒ 矩阵 `N/A`） |

⚠️ **「不参与门禁判定」≠「不落地」**：域包文件是本域**声明式数据**的载体；其**存在**与「该域是否已声明 go-live 范围」是两件独立的事。前者**必须**落地（否则 AC3 的「读域包 + 断言写集」没有断言对象），后者只决定 **L2** 是否评它。二者不可互相推导。

⚠️ **本表是文件集合的唯一真源**：`ADR-knowledge-001` 的决策三（域包清单）与 AC3（断言对象）**必须引用本表** ⇒ 历史上已发生过一次漂移（ADR 曾点名一个本表没有的文件）。⇒ **可机判的一致性口径**（不是「逐字相等」）：① ADR 决策三含「§4.3」引用且声明项数 = **4**；② ADR AC3 引用本表的 **#2 / #3**（编号必须存在于本表）；③ 落地时由**域包契约测试**断言 ①②（**不是**「比对三处清单」——只有一处是清单）。

### 4.4 鉴权的**执行位置**（⚠️ 内核既有执行器不适用于本域）

内核的字段级写鉴权执行器 `compiler/kernel/patch_auth.py` **开箱不适用于 knowledge 域**：

| 事实 | 位置 | 后果 |
|---|---|---|
| 默认 allowlist 路径**硬编码** design 域 | `patch_auth.py:21` | 除非调用方显式传 `allowlist=`，它会去读 design 的写集 |
| `authorize()` 的 `arch_choice` 是**必传**参数 | `patch_auth.py:70` | 该参数是 design 域「架构选型题」的性质（P7），与本域无关 |
| `granted_paths()` **只读 `fields`**，不读 `edges` | `patch_auth.py:50-67` | design 的写集里 `roles.*.edges`（如 `evaluator.edges = ["assesses"]`）**并未被该执行器消费** ⇒ 「边写集」在既有机制里本就没有执行点 |

⇒ **裁决**：knowledge 域的写鉴权（节点类型 / 字段 / 边）**全部由域实现承担**（`workflow-transformer/knowledge/`），符合 `ADR-design-011` §1「判定实体在域实现」。

⇒ **代价**：内核的 `apply_patch` 鉴权路径在 knowledge 域**不走**（本轮 `compiler/kernel/**` 零改动，见 §1）⇒ knowledge 的写集校验是**域内自证**，不是内核强制。⇒ 对应的可执行判据必须落在**域包契约测试**（§5 末）与**示例层 canary 断言**上。

## 5. 受保护字段（禁止模型改写）

**清单的数据落点**：`compiler/domains/knowledge/protected_root_fields.json`（纯数据，**落地**；属 §4.3 的声明式包文件集合之一）。

| 对象 | 理由 | 强制方式 |
|---|---|---|
| `DOC.text` | 原文；模型改写它 = 模型重写用户输入（对照 design 域的 `raw_requirement` / `VOICE`） | 写鉴权：模型角色不在 `DOC` 写集内 |
| `DOC.title` / `DOC.sha256` | 原文标识与内容哈希 | 同上 |
| `PASSAGE.*`（含 `text` / `start` / `end`） | 摄取保真的基准（KG0 的地基） | 同上 |
| `QUESTION.text` | 用户原话 | 同上 |
| `QUESTION.candidates` | 候选集是 KG4 的判据基准；模型若能改它 ⇒ KG4 恒真 | 同上 |
| `contains` 边 | 片段归属 | 同上 |

⚠️ **写鉴权是本域「防外部知识」的唯一结构性防线**：受保护字段一旦可被模型写，KG4 立刻失去判别力（模型可把外部片段追加进候选集）。⇒ 该断言的落点是 **`compiler/tests/` 侧的域包契约测试**（读域包 + 断言写集不含上述对象）**与示例层的 canary 断言**，**不是** go-live 门禁（knowledge 未声明 go-live 范围，且门禁不判域谓词，见 `ADR-compiler-002` 决策五）。

## 6. 失败分流（域特有码表）

通用 L1–L5 分流沿用通用协议 §6；本域只贡献**失败码**（用于 K3 重试反馈的 `code` 字段与失败分类）：

| 段（校验 section） | code | 语义 | 可回喂修 |
|---|---|---|---|
| `KG0 摄取保真` | `KG0_INGEST` | 切片与原文错位 / `DOC.sha256` 与 `DOC.text` 不符 | **否**（摄取是确定性前置，不经模型）⇒ 直接失败，不消耗重试预算 |
| `KG0 摄取保真` | `KG0_INGEST_AMBIGUOUS` | 一个 `PASSAGE` 挂多条 `contains` 入边（归属不唯一） | **否**（同上）⇒ 归 `internal_error`，**不进模型阶段** |
| `KG1 答案形态闭包` | `KG1_CLOSURE` | 状态空洞 / 矛盾形态 | 是 |
| `KG2 引用可达` | `KG_CITATION_UNRESOLVED` | 引用了图中不存在的片段 | 是 |
| `KG3 引用逐字保真` | `KG_CITATION_NOT_VERBATIM` | 摘录不是原文 | 是 |
| `KG4 候选集闭包` | `KG_CITATION_OUT_OF_SCOPE` | 引用了存在但未投影给该题的片段 | **视情况**（召回不足时回喂不一定能修 ⇒ 需与 `KG_CITATION_UNRESOLVED` 分码，见真源 §1.1） |
| `KG5 题答一一对应` | `KG5_BIJECTION` | 漏答 / 多答 / 孤儿答案 | 是 |
| `Schema` | `SCHEMA` | 节点/字段不合 schema | 是 |
| `引用完整性` | `REF_INTEGRITY` | 边端点不存在 / 类型不符 | 是 |

⚠️ **码表冻结**：`code` 取稳定 ASCII 机码，**不取中文原串**（同 design 域 `failure_codes.py` 的纪律）；中文文案可改，code 不可改。

⚠️ **未登记的段 ⇒ 判校验异常并阻断**（不是「不产失败项」）：域侧的 `code_for_section` 对未登记段**抛错**（同 design 域 `failure_codes.py` 的 `ValueError` 口径）；编排层接到该异常 ⇒ 归 `internal_error` 并**阻断本次运行**。⚠️ **不得**把「未登记段 ⇒ 不产失败项」实现成「失败项为空 ⇒ 接受」——在「失败项为空即接受」的编排里，那等于**静默放行**（fail-open），与本域的判定纪律相反。

## 7. 已知缺口（须在实施中显式处理，不得静默放过）

| 缺口 | 影响 | 处置 |
|---|---|---|
| 输入文档字节变更后的**旧引用偏移失效** | 文档改了但图未重摄取 ⇒ KG0 红（偏移对不上）⇒ 失败是可见的，但**失败信息**未直接说「文档已变」 | `documents_digest`（§3.5）用于识别；**文档变更必须重摄取**，不得只改 `sha256` |
| 超长文档的 K2 体积 | K2 **不截断**（机制真源 §3）⇒ 候选集过大时上下文不可控 | 由候选集大小限制（开放项 O2）控制；**不在投影层截断**（截断会静默改变 KG4 的判据范围） |
| `unanswerable` 的文本不受接地约束 | 拒答文本可含无据内容 | 显式盲区（真源 §10），**不得**用弱代理指标补 |
