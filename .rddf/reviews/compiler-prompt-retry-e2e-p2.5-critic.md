# compiler-prompt-retry-e2e · P2.5 critic 审稿记录（2 轮）

> 审稿记录（过程日志）不进 design.md；design.md 只保留决策与残余边界。
> 复审口径：第 2 轮只判「第 1 轮 BLOCKER 是否闭合」+「本轮新增 diff 是否引入新 BLOCKER」。
> 预算：critic 2/2 轮（第 2 轮 APPROVE，无 BLOCKER，未再开第 3 轮）。

## 第 1 轮（REJECT，`mergeable: no`，`scope_exceeded: false`）

profile：`plan, build`。BLOCKER 3 个：

1. **域侧失败项生产在真实输入上恒为空** —— `validate.py` 全仓 `target/field/code` 只出现在函数签名，无真实调用点传元数据 ⇒ `Report.details` 恒空 ⇒ `produce_failure_items()` 恒返回 `()` ⇒ `prompt_retry.py` attempt 恒 1、`retry_exhausted` 恒 False、K3 恒空；现有测试用常量 `FAILURE_ITEM` 或桩 Report 绕过了真实校验器。
2. **`main()` 的 K2/K3 不同源、读集与 allowlist 真源分叉** —— `prompt_retry.py` 硬编码 `k2="[]"`，而 K3 用非空 allowlist 算范围；默认 allowlist 与 `role_read_allowlist.json#read_scopes` 不一致（specifier 看不到 VOICE，却多看 DRIVER/NEED/CHOICE）。
3. **R5「不可伪造」两项判据可平凡满足 / 覆盖不全** —— 调用点判定为纯子串扫描（注释即可变绿）；证据新鲜度只覆盖 5 个自报文件（缺模板 / allowlist / kernel）；注册入口 `main()` 无测试执行且需 `PYTHONPATH=compiler` 才能跑。

## 第 1 轮处置（提交 `27814dd`）

| # | BLOCKER | 处置 |
|---|---|---|
| 1 | 失败项生产恒为空 | `validate.py` 37 处业务 `rep.fail(...)` 补齐非空 `target/field`（其余 5 处文档化无靶向类别由 `failure_items.py` 显式跳过）；`test_failure_items.py` 新增真实 `validate.validate()` 删 `realizes` 边产 ≥1 条结构化失败项用例 |
| 2 | K2/K3 不同源 + 读集分叉 | `prompt_retry.py` 改为先 `project_role_scope` 算 scope → `run_one(..., scope)` → 同一 scope 过滤；`_read_scope()` 读 `role_read_allowlist.json#read_scopes[role]` 真源；`main()` 自注入 `<repo>/compiler` 到 `sys.path`；新增 `test_prompt_retry_cli.py` 无 PYTHONPATH 实跑 CLI |
| 3 | 门禁判据可平凡满足 / 覆盖不全 | `prompt_golive_gate.py` 改 AST `ast.Call` 识别真实调用点；证据新鲜度扩到 13 个源文件并统一 digest（domain manifest 去 status）；E2E 断言记录集合与 `EVIDENCE_SOURCES` 精确相等；新增注释/字符串反例测试 |

## 第 2 轮（APPROVE，`mergeable: yes`，`scope_exceeded: false`）

无 BLOCKER：第 1 轮 3 个 BLOCKER 均判定闭合（闭合证据见上表；`test_failure_items.py` 真实校验输入用例、`test_prompt_retry_cli.py` 实跑 CLI、`test_prompt_retry_gate.py` AST 反例；`compiler/kernel` 本轮零 diff）。本轮新增 diff 扫描未见新 BLOCKER。

### SHOULD_FIX（未返工，记录为遗留）

1. `workflow-transformer/design/prompt_retry.py:110` — `main` 的 `--allowlist` help 文案仍写「节点类型 allowlist（JSON 数组文件）」，实现已改为按 `_read_scope()` 读 `read_scopes[role]` 结构；默认路径与真实 allowlist 文件可用，但 help 与行为不一致。
2. `compiler/tests/prompt_golive_gate.py:271-291`（`_evidence_state`）— 门禁只校验已记录条目是否新鲜，不校验记录集合是否覆盖期望源文件集合；完整性目前靠 `test_prompt_retry_e2e.py:214-216` 的测试自锁兜住。建议门禁也做缺项 fail（防门禁与测试脱钩）。

### NITS（未返工）

- `compiler/tests/prompt_golive_gate.py:213-223`（`_calls_function`）— AST 按函数名匹配，存在同名函数误报的理论可能（误报方向为 fail 风险略高），可接受。

### 用户裁决

P2.5 HARD pause：用户于 2026-12-18 选择 **merge**（直接归档）；上述 SHOULD_FIX / NITS 记入本审稿记录作 backlog，不在本 change 返工。
