# compiler/ · E2E 运行时（维度无关）

> 配套决策：`docs/adr/ADR-design-011-project-layout.md`（目录边界）、`ADR-design-001-e2e-flow.md`（执行架构）

## 边界（一句话）

**搬走的是 E2E 运行时，不是域实现；冻结的是「新增代码的位置」，不是「缺陷」。**

| 目录 | 装什么 | 不装什么 |
|---|---|---|
| `compiler/kernel/` | **维度无关**的运行时：runner、`RolePatchEnvelope`、`apply_patch` 鉴权执行器、`events.jsonl` 与重放、GATE 状态机骨架、结构化错误码信封、canonical hash 副本 | **任何 design 域词汇**（`assesses` / `CHOICE` / `OPTION` / `REQ` …）——AC6 禁 |
| `compiler/kernel/backends/<backend_id>/` | **宿主适配层**（`ADR-design-002` §3）：开会话 / 投喂 allowlist 上下文 / 从独立 stdout 通道取回 patch / 按会话禁工具 / 观测 provider-model / 提供请求体与工具轨迹 | **协议与状态机**（仍在 `kernel/` 其余部分）；宿主 SDK 类型**不得**出现在 `kernel/` 其余部分（白名单判据见 `ADR-design-002` AC-B5） |
| `compiler/kernel/prompt/` | **Prompt 制品层内核部分**（`ADR-compiler-001`）：K1 固定协议块资产、确定性渲染器、domain manifest 装载与版本校验（`manifest.json` / `versions.lock.json`）；域无关，不含域语义词 | 域 prompt 文本内容、域判定逻辑 |
| `compiler/domains/design/` | **只有声明式数据**（`.json` / `.yaml`）：角色可见范围 allowlist、受保护根字段清单、门禁阈值与清单、错误码目录 | **任何 `.py`**（AC2(iii) 平铺规则）——判定逻辑一律在域实现 |
| `compiler/domains/<domain>/prompts/` | 各域 **Prompt 声明式包**（`ADR-compiler-001`）：`manifest.json`、`.md`/`.txt` 纯文本模板、`versions.lock.json`；只放声明式数据 | 任何 `.py` / 可执行逻辑（判定仍在域实现） |
| `compiler/fixtures/` | 只读输入图 + `SHA256SUMS` 字节守卫基线 | run 产物 |
| `compiler/runs/<run_id>/` | 单个 run 的自包含产物（图快照、artifacts、handoff、双台账、`raw/`、`events.jsonl`、`diagnostics/`） | ——（**gitignore**） |
| `compiler/tests/` | e2e 编排测试、落点边界断言（AST）、谓词真源守卫、文档一致性守卫 | —— |

## 硬约束（AC2 / AC6）

1. **单实现**：投影与不变量的实现**全局只有一份**，在 `workflow-transformer/design/`。`compiler/` **不得**另写投影或不变量实现，**不得** import `workflow-transformer/**` 的符号。
2. **`domains/**` 只放数据**：不得存在任何 `.py`。
3. **数据驱动逃逸口封堵**：`compiler/` 读 `domains/**` 的数据**只允许用于配置注入**（allowlist、受保护字段、阈值透传给域实现的 CLI 参数）；**不得据其返回不变量/门禁判定结果**。允许「读 `domains/**` 并输出判定/抛违规」的模块**必须**逐路径列入白名单：**`compiler/kernel/patch_auth.py`** 与 **`compiler/kernel/gate_machine.py`**（新增须改 ADR-011）。**窄例外（`ADR-compiler-001`，2026-12-16 用户批准）**：`compiler/kernel/prompt/` 对 `domains/<domain>/prompts/manifest.json` 的装载期 schema / 哈希 / 路径完整性校验属配置注入的装载校验，不产出域不变量或门禁判定（校验失败为配置错误，fail-closed 拒载）。
4. **判定实体在域实现**：I0–I14 / `validate_stage` 与 P1/P2/P3/P5 fail-closed 全部在 `workflow-transformer/design/`；`compiler/` 只调用。
5. **不复制谓词**：`docs/architecture/design-e2e-predicates.md` 是**全部机判谓词的唯一真源**（P1–P10）。`compiler/**` 里的任何代码**不得**复制谓词定义；`domains/design/` 里也**不得**存谓词的第二份表达。

## 本目录当前状态（2026-12-15）

骨架已建立，**运行时已部分落地**：change `design-e2e-runtime` 落下了 `kernel/` 的运行时（台账与重放 / 错误码 / 能力探测 / 隔离哨兵 / patch 鉴权 / run 编排 / 两个后端适配层）与 `domains/design/role_read_allowlist.json`（读集 allowlist 真源），`tests/` 也从**只有守卫**变成守卫 + 运行时判据。

⚠️ **仍未落地**：G1/G2 状态机（`kernel/gate_machine.py`）归 change `design-gate-machine`；`backend == "host-session"` 真实宿主会话 E2E 取证归另立 change + architect 开放项（roadmap **BL-19**）；`kernel/prompt/` 与 `domains/<domain>/prompts/` 已随 `compiler-prompt-layer` / `compiler-prompt-domain-rollout` 落地。真实模型 `llm-api` 端到端示例见 `examples/design-e2e/`（落点已定为该目录，原 `compiler/live/` 撤回）。
落地的第一个 change = `design-adr012-data-ownership`（schema 增量 + 全部图补字段 + 建立 `compiler/fixtures/SHA256SUMS` 基线）。

## 真 E2E 测试（live）

`compiler/tests/live_e2e_test.py` 含两个显式运行的 live 测试（文件名**不以 `test_` 开头** ⇒ 不进入默认 `unittest discover`）：

```bash
# 第一个真 E2E：requirement → 真实 host-session 模型 → patch(ops) → 域校验 → 产物落盘
python3 compiler/tests/live_e2e_test.py -v -k HostSession

# llm-api 后端真实 HTTP run（需 E2E_LLM_* 环境变量；缺环境变量/provider 不可用 ⇒ fail，不得 skip）
E2E_LLM_ENDPOINT=https://.../v1/chat/completions \
E2E_LLM_API_KEY=... E2E_LLM_PROVIDER=... E2E_LLM_MODEL=... \
  python3 compiler/tests/live_e2e_test.py -v -k LlmApi
```

- HostSession 测试：只注入 requirement；真实 fresh host session 产 JSON patch；原子应用并写 `patch_applied` 台账；跑 `validate.py` / `project.py` / `check_artifacts.py`；断言最终 artifact 内容来自模型 patch。验证失败会带错误反馈换新 session 重试。
- 产物落 `compiler/runs/<run_id>/`（含 `graph.json` / `events.jsonl` / `raw/` / `artifacts/`，gitignore）。
- ⚠️ HostSession 测试**直接调用 host-session 适配层**，不经过 `runner.run()` 的准入探测：P-2 仍是开放项（`role_calls_isolated=False` ⇒ `undecidable`，见 ADR-002 §4.4 / BL-19），本测试不声称默认后端已通过 P-2 准入。
