# compiler-prompt-retry-e2e · verifier 验收报告

- **判据来源**：`openspec/changes/compiler-prompt-retry-e2e/proposal.md` 的 `## Acceptance`（8 条 AC：AC-1..AC-8；用户本次未另给验收条件）。
- **实现基线**：分支 tip `openspec/compiler-prompt-retry-e2e` = `e89c885b1c49b53161cafe98f282faa9ee8a404c`（worktree `.rddf/wt/compiler-prompt-retry-e2e`）。
- **verdict cache**：`.rddf/state/verifier/.ac-verdict-compiler-prompt-retry-e2e.json`（`verification_state=failed`，`failed_acs=[AC-1, AC-2, AC-7]`）。
- **已用轮次**：1/3（loop state `.rddf/state/verifier/compiler-prompt-retry-e2e.json`，route=`rdd-builder` / implementation_gap）。

## 逐条判定 + 证据

| AC | 判定 | 证据摘要 |
|---|---|---|
| AC-1 R1 失败项生产契约 | **fail** | `failure_items.py:20` 顶层 `from failure_codes import ...` ⇒ 用 `importlib.util.spec_from_file_location` 直接加载报 `ModuleNotFoundError: No module named 'failure_codes'`（违反「零依赖可被 importlib 直接加载」）；`test_failure_items.py` 未覆盖「四键缺一 / 非串 / 多键」反例；`grep level_class="L1" validate.py` 无匹配 ⇒ 真实校验链路无 L1/L2 分流标记（仅测试手工构造 L1）。三元组/`render()` 兼容断言通过。 |
| AC-2 R2 可见性过滤真接线 | **fail** | `prompt_retry.py:54-65` 已做每轮重算 scope + 传 `hidden_markers`；但全仓无 mutation 负向接线反例：`test_prompt_retry.py` 仅以 `NOPE-999` 测层 1，无 hidden marker/canary 经 attempt 链路进 K3/prompt/raw 的断言；`test_prompt_retry_e2e.py` 用常量 `FAILURE_ITEM`（无隐藏标记）；canary 测试只在 `test_prompt_rollout_gate.py` 直接测过滤函数/k2。 |
| AC-3 R3 重试编排/终止/可观测 | pass | `prompt_retry.py:22-39,127-145` attempt 连续递增、max 3、`retry_exhausted`、无失败项停止、新 `run_id`；`test_prompt_retry.py` 覆盖；无 `model_retry`；E2E 断言 `run_started` 2 条且 run_id 不同、`context_rendered` attempts `[1,2]`。 |
| AC-4 R4 E2E 证据形态 | pass | `test_prompt_retry_e2e.py`：llm-api + 本地 stub，解析 attempt=2 raw K3 块条目集合精确相等、空反馈无 K3 块、确定性复跑；`evidence.json` 记录 attempt 序列/K3/掩码后 sha256/13 源；kernel 零 diff。 |
| AC-5 R5 门禁与挡 2 状态 | pass | `prompt_golive_gate.py:200-320` 三项判定（接口/非 tests AST 真实调用点/证据新鲜度）+ `retry_status` 由证据派生；`test_prompt_retry_gate.py` + `test_prompt_rollout_gate.py` 反例齐全且全绿。 |
| AC-6 R6 协议偏离登记 | pass | `design.md §2` 含批准人 user@2026-12-18 + 落点 + 机判①-⑤ + 范围仅 L2 + 理由；机判为行为断言（上限 3、每轮重算 scope、AST 调用点、CLI 实跑）。 |
| AC-7 R7 启用前层 2 误伤面评估 | **fail** | `test_failure_marker_safety.py` 逐角色循环用硬编码 `VISIBLE_ITEM` 调 `filter_failure_items`，**未调用生产器 `produce_failure_items`**（AC 要求链路 `project_role_scope → 生产器 → filter_failure_items`）；I7 样本 `reason="IM_WHY_MARKER"` 并非源自被剥离的 OPTION 载荷（不在 hidden_markers 中），无法验证「应过滤/误伤」结论；短载荷 `<6` 边界仅有 design.md 登记、无断言。 |
| AC-8 R8 回归/同步/边界 | pass | 272 OK（基线 258）/ 160 OK（基线 126）/ 21 OK / 16 OK；`sha256sum -c compiler/fixtures/SHA256SUMS` 6/6 OK；`git diff b1148af...HEAD -- compiler/kernel` 与 `docs/adr` 均空；`live_e2e_test._structure_failures` 已登记 legacy test-only；机制真源已同步（新增句误引协议 §8 → 文档笔误，非阻断）。 |

## 失败项与路由建议

- **AC-1（implementation_gap）**：`failure_items.py` 改为能直接 importlib 加载（避免顶层 sibling import；如内联冻结表或延迟加载）；补四键缺一/非串/多键反例测试；真实 `validate.py` 的 L1/L2 分级要么落 `level_class="L1"` 要么修正契约登记。
- **AC-2（implementation_gap）**：补负向接线反例（去掉层 1 / 层 2 调用 ⇒ canary 出现在 K3/prompt/raw ⇒ 红），并让测试走 `build_domain_attempt_fn` 真实接线。
- **AC-7（implementation_gap）**：`test_failure_marker_safety.py` 改为用设计域夹具 + canary 图逐角色跑 `project_role_scope → produce_failure_items → filter_failure_items`；I7 样本的 reason 真正源自被剥离 OPTION 载荷并记录结论；补短载荷 `<6` 不进 marker 断言。

→ 路由：`rdd-builder`（P2 修复实现），loop 1/3。

## 遗留清扫复核

- 本次范围内新增/修改文件未发现 TODO/FIXME/临时调试日志/被 skip 测试/未替换 mock；`prompt_retry.py:141` 的 `print` 是 CLI 的 JSON 摘要输出（设计行为）。
- 无 kernel / docs/adr / fixtures 越界改动；`live_e2e_test.py::_structure_failures` 已按 AC 显式登记 legacy test-only。
- 备注：`docs/architecture/prompt-artifact-layer.md` 新增句仍写「协议 §8」，而协议只有 §1–§7（critic 第 1 轮已提为 SHOULD_FIX，设计文档已改 §1，真源句未同步）⇒ 记入 backlog，不阻断。

---

## 复验（第 2 轮，2026-12-18）

- **实现基线**：分支 tip `openspec/compiler-prompt-retry-e2e` = `8b04700ccc968967d68d65bc705f1b6852fdeb40`（修复提交：`8b04700`）。
- **verdict cache**：`.rddf/state/verifier/.ac-verdict-compiler-prompt-retry-e2e.json` 已更新为 `verification_state=passed`、`failed_acs=[]`；`.ac-verification.jsonl` 追加 exit_code=0 记录。
- **loop state**：`route=archive-ready`、`verification_state=passed`（loop_count 1/3 保留首轮失败记录）。

### 重验证据（AC-1 / AC-2 / AC-7 闭合）

| AC | 判定 | 证据 |
|---|---|---|
| AC-1 | pass | 子进程无 design `sys.path` 直接 `spec_from_file_location` 加载 `failure_items.py` 并调用 `produce_failure_items`：`rc 0` 返回四键项；`failure_codes` 改按需加载；补四键缺一/空串/非串/多键与缺失/非串元数据反例；真实 `validate.validate("{}")` 的 Schema FAIL 带 `level_class=L1`（`test_schema_failure_is_marked_l1` ok）。 |
| AC-2 | pass | `test_negative_wiring_mutation_leaks_canary`：真实 attempt 链路（scope→生产器→层1+2）过滤为空；变异去掉两层或只留层1 ⇒ `CANARY_REC_TEXT` / `OPTION-9` 进入 K3 失败项（对应断言失败）；E2E 已证明非空 K3 进入 raw prompt。 |
| AC-7 | pass | `test_failure_marker_safety.py` 改为设计域夹具 + canary 图逐角色跑 `project_role_scope → produce_failure_items → filter_failure_items`；可见项被吞数=0；I7 被剥离 OPTION 载荷 reason 结论=应过滤；短 id(<4)/短载荷(<6) 不进 marker 断言齐全。 |

### 第 2 轮全量回归

- compiler 272 OK（基线 258）/ design 164 OK（基线 126）/ plan 21 OK / exec 16 OK；`sha256sum -c compiler/fixtures/SHA256SUMS` 6/6 OK；`compiler/kernel`、`docs/adr` 零 diff；worktree 干净。
- `rddf rdd-verify`：`✅ aggregate exit 0 (states: ['passed'])`。

**结论**：AC-1..AC-8 全部 pass，归档门可放行。
