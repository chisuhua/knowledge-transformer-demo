# examples/design-e2e · design 域真实 LLM 端到端示例

把**一句话原始需求**喂给真实 LLM（`llm-api` 显式后端），经三个阶段产出 JSON patch，
落到设计编译器的图上；每一阶段由**域实现**判定是否失败，失败项经两层可见性过滤后
作为 K3 反馈回喂重试；收敛后由域实现投影出 artifact、2 份用户台账与 `DesignHandoff`，
并在证据目录留下可审计记录。

> 本目录是**独立示例**：不修改 `compiler/kernel/**`、`compiler/domains/**`、
> `workflow-transformer/design/**`。change `design-e2e-vertical-slice` 的落点已定为
> 本目录（原 `compiler/live/` 已撤回）。判定与投影全部复用既有实现。

## 链路

```
空运行目录 + raw_requirement
  └─ 内核前置：SH-001 / V-001（不是模型语义职责）
  └─ specifier      (S1_SPEC_DRAFT)  → NEED / REQ + 边
  └─ architect/evaluator (S4_EVALUATE) → DRIVER / OPTION×2 / CHOICE + 边
  └─ author         (S5_AUTHOR)      → ADR / DESIGN / ELEM / SCENARIO / MS + 边

每阶段：
  K1/D1/D2/K2/K3 确定性渲染
    → llm-api 真实 HTTP（一次调用 = 一个 session）
    → 解析 ops → 原子应用
    → 域侧 validate_structure（schema + 引用 + 原话保真）
    → 阶段契约（prompt 明确要求必须创建的节点/边/字段是否齐全）
    → 末阶段追加域侧全量 validate（I0–I11）
    → 失败项：produce_failure_items → filter_failure_items（visible ∪ written + hidden 守卫）
    → 作 K3 回喂，attempt ≤ 3

收敛后（全部调用域实现脚本）：
  validate.py → project.py → check_artifacts.py
  → ledger.py → check_ledgers.py → handoff.py → check_handoff.py
  → 断言产物内容与模型 patch 逐字段一致
```

## 目录

```
examples/design-e2e/
├── README.md
├── run_live.py                  CLI 入口
├── harness.py                   编排核心
├── prompts/                     Prompt 制品（manifest + role/task 模板，声明式）
├── cases/<case_id>/case.json     用例集（需求 + 期望 + 失败分类要求）
├── runs/<run_id>/               运行产物（gitignore；含 raw/ 与 events.jsonl）
└── evidence/<run_id>/           显式提升的验收证据（运行产物，gitignore；按需 git add -f）
```

## 依赖

- Python 3.10+、`jsonschema` 4.18+（含 `referencing`）
- 真实 LLM 凭据（四个环境变量，缺任一即 **fail**，不 skip）：
  `E2E_LLM_ENDPOINT` / `E2E_LLM_API_KEY` / `E2E_LLM_PROVIDER` / `E2E_LLM_MODEL`
- 可选：`E2E_LLM_TIMEOUT`（默认 120 秒）、`E2E_MAX_SESSIONS`（默认 9）
- 凭据加载、`llm-api` 调用、模型 JSON 解析与证据提升由共享基础设施 `examples/live_common.py` 提供

示例（通义千问 / DashScope 兼容端点）：

```bash
export E2E_LLM_ENDPOINT='https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions'
export E2E_LLM_API_KEY="$DASHSCOPE_API_KEY"
export E2E_LLM_PROVIDER='alibaba-token-plan-cn'
export E2E_LLM_MODEL='qwen3.8-flash'
```

## 运行

```bash
# 列出用例
python3 examples/design-e2e/run_live.py --list

# 跑单个用例
python3 examples/design-e2e/run_live.py --case notes-offline

# 跑全部用例并提升证据到 evidence/
python3 examples/design-e2e/run_live.py --all --promote-evidence

# 调参
python3 examples/design-e2e/run_live.py --case notes-offline \
  --max-attempts 3 --max-sessions 9 --timeout 120
```

退出码：`0` 所有选用例满足期望；`1` 有用例未满足；`2` 配置/参数错误。
未指定 `--run-id` 时自动生成唯一 run_id（同进程同秒不碰撞）；显式 `--run-id` 非法或
run 目录已存在时拒绝执行（exit 2）；`--timeout <= 0` / `--max-sessions < 0` 同样 exit 2。
`--list` 不需要凭据。session 计数为「发起即计」（失败调用也计入上限）。

## 用例集

| 用例 | 路径 | 期望 |
|---|---|---|
| `notes-offline` | 正常路径：单候选择优 | 必须收敛，产物断言全 pass |
| `budget-multi-option` | 多解路径：需求天然多解 | 必须收敛；检验阶段契约与重试链路 |
| `conflicting-constraints` | 对抗路径：需求内部约束冲突 | 允许未收敛，但**必须有明确失败分类**（不得「看起来成功」） |

期望字段（`case.json::expect`）：

- `must_converge`：是否要求收敛
- `accept_unconverged`：未收敛且带失败分类时是否算满足期望
- `require_failure_classification_on_unconverged`：未收敛时是否要求非空 `failure_classification`

## 失败分类

| 值 | 含义 |
|---|---|
| `patch_invalid` | 模型输出不是合法 JSON / ops 无法应用 |
| `phase_contract_missing` | 阶段契约缺节点 / 缺边 / 字段不符 |
| `validation_failure` | 域侧校验失败项用尽重试仍未收敛 |
| `budget_exceeded` | 模型调用 session 数超过上限 |
| `backend_error` | 真实后端调用失败（HTTP / 返回空文本等） |
| `verification_failed` | 收敛后领域脚本或产物断言失败 |
| `config_error` / `internal_error` | 配置缺失或示例自身异常 |

## 证据（`--promote-evidence`）

`evidence/<run_id>/` 包含：`run.json`（环境指纹、逐 attempt 的 prompt/raw 哈希、
K3 集合、`llm_duration_ms` / `duration_ms`、失败分类）、`events.jsonl`、`graph.json`、
`artifacts/*.json`、`handoff.json`、`台账-需求.md`、`台账-决策.md`、`validation.json`、
`raw_manifest.json`。

- `run.json.environment` 为固定 8 字段指纹（`backend` / `backend_source` / `provider` /
  `model` / `endpoint` / `timeout_s` / `python` / `clock`），**不含 `api_key`**；
  `started_at` / `finished_at` 记录运行起止（UTC）；
- raw 本体留在 `runs/<run_id>/raw/`：每次 attempt 落盘
  `<role>-a<n>.prompt.txt` / `<role>-a<n>.txt`（先落 prompt 再调用，后端失败也保留 prompt）；
- attempt 记录里 `llm_duration_ms` = 单次模型调用耗时，`duration_ms` = attempt 总耗时
  （解析/校验/应用），两者分离；
- `raw_manifest.json`：`schema="raw-manifest-v1"`，条目 `{name, sha256, size}` 按 name
  排序，sha256/size 可与 run 目录 raw 文件复算对账；`run.json.raw_files` 保留为
  **deprecated** 兼容字段（与 manifest 同源），新消费者请读 manifest；
- 「run + evidence 并读」：run 目录看原始 prompt/raw 本体，evidence 目录看 `run.json` /
  `events.jsonl` 与 manifest 清单；第三方只读证据目录即可复算 `graph_hash`
  （`graph.json` 与 `arch-doc.graph_hash`）并核对产物清单；
- 证据提升是显式动作，默认不自动写入 `evidence/`；`evidence/` 与 `runs/` 同属运行产物，
  已加入 `.gitignore`。如需归档入库，显式 `git add -f`（或调整 `.gitignore`）。

## 边界与取舍（如实声明）

- **阶段间为什么不是全量 validate（I0–I11）**：中间图的后续阶段节点尚未产生，全量不变量
  会把「未来阶段还没做」判成失败，反馈对当前角色不可行动。示例采用「域侧结构校验 +
  prompt 声明的阶段契约」做阶段间闸门；**终态仍由域侧全量 `validate.py` 把关**。
- **K3 过滤使用域侧 `prompt_projection`**：范围在调用前按当前图计算（不把本轮新节点当隐藏
  标记）；阶段契约类失败项来自 prompt 已声明的预期，不含隐藏图内容，故不经过隐藏内容守卫。
- **不覆盖**：P-2 隔离 / host-session 默认后端（需 architect 决策与独立 change）、
  G1/G2 状态机、ADR/架构文档 Markdown 投影、模型语义评分、六类对抗全集。
- **单实现**：本目录不复制投影/不变量实现；`compiler/domains/**` 保持纯声明式数据；
  `compiler/kernel/**` 零改动。
