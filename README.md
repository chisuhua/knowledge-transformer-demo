# knowledge-transformer-demo

> 把**一句话需求**编译为**架构文档与决策** → 再编译为**实施计划与任务单** → 最后落到**实施与独立验证**的三层编译器参考实现。
>
> 本仓是**架构探索用 demo**：可运行、可回归、决策可追溯；不承诺生产可用，欢迎拿它来吵架构。

---

## 1. 它想验证什么

大多数「AI 写架构文档」的方案停在**生成文档**这一步：LLM 吐出 Markdown，然后人开始考古——需求从哪来、这个决策谁拍的、凭什么这么拆。

本仓的命题是：**把编译链做实**。

| 层 | 输入 | 输出 | 判定方式 |
|---|---|---|---|
| 设计编译器 | 需求图 `graph.json` | 11 份 artifact（架构文档 + ADR + 追溯图）+ 2 份用户台账 + `DesignHandoff` | I0–I11 十二条不变量（纯图算法，零模型调用） |
| 实施计划编译器 | `DesignHandoff` | 计划图 + 验证规格（工作包 / 依赖 / 关键路径 / 验收锚定） | P1–P9 不变量 fail-closed |
| 执行域 | `WorkOrder` | `Submission` → `Verdict` → 不可变归档 | E1–E8 + 状态机 |

关键主张：**模型不参与判定**。模型可以写文档、可以提选项，但「这份图自洽吗 / 这条依赖闭合吗 / 这个验收判据锚定得到吗」全部由确定性代码回答。

---

## 2. 快速开始

依赖：Python 3.10+、`jsonschema` 4.18+（含 `referencing`）。无其他第三方依赖。

```bash
pip install jsonschema

# 三层全量回归（设计 → 计划 → 执行）
bash workflow-transformer/run_all_system.sh

# 单独跑某层
python3 -m unittest discover -s workflow-transformer/design/tests
python3 -m unittest discover -s compiler/tests
sha256sum -c compiler/fixtures/SHA256SUMS
```

实测（2026-12-25，本机 Python 3.12）：

| 套件 | 结果 |
|---|---|
| `workflow-transformer/design/tests` | 436 tests · OK |
| `workflow-transformer/knowledge/tests` | 64 tests · OK |
| `workflow-transformer/plan/tests` | 21 tests · OK |
| `workflow-transformer/exec/tests` | 16 tests · OK |
| `compiler/tests` | 465 tests · OK |
| `compiler/fixtures/SHA256SUMS` | 7/7 OK |
| `docs/research/specs/SHA256SUMS` | 12/12 OK |

合计 **1002 项测试**，全绿。

> 守卫覆盖：`compiler/tests/test_adr_metadata.py`（ADR 元数据：change 路径死链 /
> 「关联 change」指向不存在的 change / ADR 缺必备元数据）、
> `compiler/tests/test_research_snapshot_integrity.py`（调研快照字节完整性 + 主文档
> 指纹表与 `SHA256SUMS.txt` 逐条一致）。两者均自带反例自检（注入违规即判红）。

---

## 3. 目录地图

```
knowledge-transformer-demo/
├── workflow-transformer/       三层编译器工程包（可运行参考实现）
│   ├── design/                ① 设计编译器：需求图 → 架构文档 + ADR + 追溯图
│   ├── plan/                  ② 实施计划编译器：handoff → 计划图 + 验证规格
│   ├── exec/                  ③ 执行域：WorkOrder → Submission → Verdict → 归档
│   └── *.md                   三层各自的架构方案与接口契约
├── compiler/                  ④ 维度无关的 E2E 运行时（kernel + 域包）
├── docs/adr/                  ⑤ 架构决策记录（ADR，19 篇）
├── docs/architecture/         ⑥ 架构主题文档（谓词真源 / patch 协议 / 投影 / 制品层）
├── docs/research/             ⑥' 调研参考库（KT 架构总纲 + 12 份附属规格 + 候选基线）
│                              —— 冻结快照，**非决策真源**；索引见 docs/research/README.md
├── openspec/changes/          ⑦ 变更提案与归档（proposal / design / tasks）
├── .rddf/                     ⑧ 工程治理台账（roadmap / improvements / reviews / plans）
└── AGENTS.md                  ⑨ agent 协作规约（rdd-workflow 协议块）
```

### ③ `workflow-transformer/knowledge/`：knowledge 域实现（第二域）

- `schema/graph.schema.json`：knowledge 图权威 schema（唯一原件，受 SHA256SUMS 守卫）
- `validate.py`：KG0–KG5 校验 + 阶段子集（S0/S1/S2/S3）
- `retrieval.py`：确定性切片/候选集（零第三方依赖）
- `project.py`：answers/grounding-report/qa-index/台账投影与 hash chain
- `prompt_projection.py`：K2 候选集收窄 + K3 失败项过滤
- `failure_codes.py` / `failure_items.py`：冻结机码与结构化失败项

### ④ `examples/knowledge-e2e/`：knowledge 端到端示例

- `cases/`：合成夹具（doc-single/doc-multi/doc-unanswerable）
- `docs/`：合成输入文档
- `harness.py`：S0–S3 编排（按题作答、重试、证据落盘）
- `run_live.py`：CLI（缺凭据 fail-not-skip）

### ⑤ `compiler/`：运行时与域实现的边界

这是本仓最容易被误读、也最值得吵的部分。铁律（见 `compiler/README.md` 与 `ADR-design-011`）：

1. **单实现**：投影与不变量的实现**全局只有一份**，在 `workflow-transformer/design/`；`compiler/` 不得另写投影、不得 import 它的符号。
2. **`domains/**` 只放数据**：只有 `.json` / `.yaml`，**不得存在任何 `.py`**——判定逻辑一律在域实现，域包只是声明式配置。
3. **判定实体在域实现**：`compiler/` 只调用，不复制。
4. **谓词唯一真源**：机判谓词的定义只写在 `docs/architecture/design-e2e-predicates.md`，代码与域包都不得复制第二份表达。

```
compiler/kernel/          维度无关内核：runner / RolePatchEnvelope / apply_patch 鉴权 /
                          events.jsonl 重放 / GATE 状态机骨架 / 结构化错误码信封 / canonical hash
compiler/kernel/backends/ 宿主适配层：llm_api、host_session（开会话、投喂 allowlist、取回 patch）
compiler/kernel/prompt/   Prompt 制品层：K1 固定协议块资产 + 确定性渲染器 + manifest 版本锚定
compiler/domains/<d>/     域声明式包：角色可见范围 allowlist / 受保护根字段 / 门禁阈值 / 错误码目录
compiler/domains/<d>/prompts/  域 Prompt 声明式包：manifest.json + 模板 + versions.lock.json
compiler/fixtures/        只读输入图 + SHA256SUMS 字节守卫基线
compiler/tests/           e2e 编排测试 + 落点边界断言（AST）+ 谓词真源守卫 + 文档一致性守卫
```

---

## 4. 决策记录

架构变更走 ADR，ADR 的状态与前置写在文档里，不靠记忆：

| ADR | 主题 | 状态 |
|---|---|---|
| [ADR-design-003](docs/adr/ADR-design-003-projector.md) | 投影器处置：最小修正 + 显式阶段能力矩阵 | **Accepted** |
| [ADR-design-004](docs/adr/ADR-design-004-created-at-normalization.md) | `created_at` 规范化与哈希域边界 | **Accepted** |
| [ADR-design-005](docs/adr/ADR-design-005-handoff-s7-gate.md) | `handoff` 与 J1–J7 是否并入 S7 | **Accepted** |
| [ADR-design-007](docs/adr/ADR-design-007-doc-output-namespace.md) | 生成文档的落盘命名空间、编号与漂移锚 | **Accepted** |
| [ADR-design-008](docs/adr/ADR-design-008-gate-disclosure.md) | 闸门披露：载体在台账，绑定按 CHOICE | **Accepted** |
| [ADR-design-010](docs/adr/ADR-design-010-selection-carrier.md) | 选择与确认的机判载体：内核物化的「架构选型 CHOICE」 | **Accepted** |
| [ADR-design-011](docs/adr/ADR-design-011-project-layout.md) | 目录边界：E2E 运行时另立 `compiler/` | **Accepted** |
| [ADR-design-012](docs/adr/ADR-design-012-data-ownership.md) | 「数据归属」维度载体：`OPTION` 层新增 `data_ownership` | **Accepted** |
| [ADR-design-002](docs/adr/ADR-design-002-execution-backend.md) | 默认执行后端：宿主 OpenCode 会话 | Proposed |
| [ADR-design-013](docs/adr/ADR-design-013-read-isolation.md) | 读侧隔离：能力面闸门化 + 系统面载体与残余风险指名 | **Accepted** |
| [ADR-compiler-001](docs/adr/ADR-compiler-001-prompt-artifact-layer.md) | Prompt 统一制品层：域声明式分层模板 + 内核确定性渲染 + 版本锚定 | **Accepted** |
| [ADR-compiler-002](docs/adr/ADR-compiler-002-domain-parametrized-golive-gate.md) | go-live 门禁的域登记改为按域参数化 | **Accepted** |
| [ADR-knowledge-001](docs/adr/ADR-knowledge-001-deterministic-grounding.md) | knowledge 域的形态与接地判定边界 | **Accepted** |
| [ADR-design-001](docs/adr/ADR-design-001-e2e-flow.md) | design E2E 执行架构：确定性 runner + 可插拔 RoleExecutor | **Accepted** |
| [ADR-design-009](docs/adr/ADR-design-009-g2-gate.md) | G2 闸门强度：逐子句激活表 + 有界回退状态机 | **Accepted** |
| [ADR-knowledge-002](docs/adr/ADR-knowledge-002-unified-layer-poc-architecture.md) | Unified Layer Stack PoC 的融合拓扑与边界 | Draft |
| [ADR-knowledge-003](docs/adr/ADR-knowledge-003-unified-layer-certificate-assess.md) | Unified Layer PoC 支持证书与确定性评估合同 | Draft |
| [ADR-knowledge-004](docs/adr/ADR-knowledge-004-unified-layer-store-lifecycle.md) | Unified Layer PoC 最小 Store、跨域桥接与工件生命周期 | Draft |
| [ADR-knowledge-005](docs/adr/ADR-knowledge-005-unified-layer-gate-verification.md) | Unified Layer PoC 分级 Gate、UL 谓词与验证矩阵 | Draft |

> ADR 状态与「关联 change」由机器守卫校验（`compiler/tests/test_adr_metadata.py`）：
> change 路径死链、「关联 change」指向不存在的 change、ADR 缺必备元数据 ⇒ 判红。
> `ADR-design-001` / `ADR-design-009` 已于 2026-12-25 转 `Accepted`（commit `02714a0`）；
> 原「状态与权威性脱节」已由 `adr-governance-debt` 闭合（`test_adr_metadata.py` 增 `Status`
> ↔ 下游权威引用一致性判据）。

---

## 5. 工程治理：ADR → change → 独立验证

本仓自身用 **OpenSpec + rdd-workflow** 走变更生命周期，过程工件全部留痕（可翻，但不进主干逻辑）：

```
ADR（决策 + 签批判据）
  └→ .rddf/improvements/<name>.md      改进提案（5 段草稿）
       └→ openspec/changes/<name>/      proposal / design / tasks
            └→ .rddf/reviews/<name>-*   critic 审稿报告 + verifier 验收报告
                 └→ .rddf/roadmap.md    阶段推进
```

每个 change 的完成判据是**逐条 AC 有工具证据**，而不是「看起来做完了」；verifier 与 builder 分离，验收报告落在 `.rddf/reviews/`。

---

## 6. 已知边界（别当成熟产品用）

- **A 后端（宿主会话）真实 run 未取证**：ADR-002 仍为 `Proposed`（ADR-001 已于 2026-12-25 转 `Accepted`）。
  llm-api 后端的真实模型垂直切片已有 3 例 live 证据（`examples/design-e2e/evidence/vertical-slice-20261220/`，
  provider=`commandcode` / model=`deepseek/deepseek-v4.1-flash`），但 ADR-002 转 `Accepted` 的硬前置是
  **`backend == "host-session"`** 形态的合规取证（BL-19），该证据尚未取得，且本机无隔离执行启动器 ⇒ 不可伪造。
- **G1/G2 闸门状态机已落地**（`compiler/kernel/gate_machine.py`，`design-gate-machine` 已归档 2026-12-21），
  但其**生产编排接线**（runner / 签发入口）仍缺，`snapshot_reanchored` 无端到端生产取证。
- **`compiler/runs/`** 是运行产物目录，已 gitignore；仓内只有只读夹具与字节守卫基线。
- **`compiler/tests/live_e2e_test.py`** 里的 live 用例需真实 LLM 凭据（`E2E_LLM_API_KEY` 等），默认不进 `unittest discover`。
- **调研快照 `docs/research/` 与主线是两个对象**：research 讲 KT 知识编译系统，主线讲编译器运行时与门禁协议，
  唯一交点是 Unified Layer Stack PoC。research **不是决策真源**，且有同名异义术语（`Gate` / `G1`/`G2` / `K1`/`K2`/`K3`）——
  跨体系引用前先读 `docs/architecture/doc-terminology.md`（术语对照表；三层定位见 `docs/README.md`）。
- 领域案例（`sample` / `case`–`case4`）是为压测约束形态而构造的合成需求，不是真实用户数据。

---

## 7. License

[MIT](LICENSE) © 2026 Chi Suhua
