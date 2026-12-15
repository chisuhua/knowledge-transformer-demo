# design-e2e-runtime · 验收报告

> 角色：verifier（只验不改）。执行者：build agent 会话，2026-12-15（**第 2 轮**）。
> 判据来源：`openspec/changes/design-e2e-runtime/proposal.md` 的 `## Acceptance` 段
> （= `.rddf/improvements/design-e2e-runtime.md` 的 `## Acceptance` 段，**逐字节相同**），
> 共 **9 条**（R1、R2、R3、R4、R5、R6、R8、R9、R10；原 **R7** 已按用户 2026-12-15 裁决
> 拆出为 ADR-002 转 `Accepted` 的独立取证项，登记于 `.rddf/roadmap.md` **BL-19**）。
> 判决缓存：`.rddf/state/verifier/.ac-verdict-design-e2e-runtime.json`
> （`codebase_commit` = 实现分支 tip `deff8c1`，含 R7 拆出的文档同步提交；代码未变，回归复跑全绿）。
> 审计日志：`.rddf/state/verifier/.ac-verification.jsonl`。

## 一、结论

| 判定 | 条数 | AC |
|---|---|---|
| pass | **9** | R1、R2、R3、R4、R5、R6、R8、R9、R10 |
| fail | 0 | — |

`verification_state = passed`；`route = archive-ready`（loop 1/3，第 1 轮失败已修复）。
第 1 轮的两条失败项处置：

- **R2**：第 2 轮 builder 补上域侧事件重建（`workflow-transformer/design/reconstruct.py`，
  8 条测试），本轮验收通过。
- **R7**：非代码缺口（本机宿主 `opencode` v2.4.1 无「按会话禁工具」入口 ⇒ P-2 不可判定 ⇒
  默认后端如实判为不可用）。用户 2026-12-15 裁决 → **拆出为 ADR-002 转 `Accepted` 的
  独立取证项**（BL-19），本 change 的判据集为 9 条。

## 二、逐条判定

### R1（45 个黄金值逐字节）— pass（0.95）

- 证据：`python3 -m unittest discover -s workflow-transformer/design/tests -p "test_derive.py" -v`
  ⇒ `test_45_golden_values ... ok`（`Ran 6 tests, OK`）；断言 `counted == 45`。
- 证据：域侧全套 `Ran 108 tests, OK`。
- 推理：派生规则域侧单实现（`derive.py`），逐字节复现五份夹具的
  **15 difference + 15 label + 15 consequence**；哨兵占位串在物化第三步消掉。

### R2（仅凭 events.jsonl + raw/ 重建该 CHOICE）— **pass（0.95）**

- 证据：`python3 -m unittest discover -s workflow-transformer/design/tests -p "test_reconstruct.py" -v`
  ⇒ 8 tests OK，其中：
  - `test_reconstruct_matches_fixture_bytewise`：五份夹具「物化 → 记事件 → 重建」**逐字节相等**；
  - `test_reconstruct_covers_b_and_c_fields`：B 类 `chosen`/`status`/`info_snapshot_hash` 与
    C 类 `question`/`recommendation`（含 `reason`/`flip_condition`）/`decider`/`beneficiary`/`proxy_note`
    全部在重建结果里；
  - `test_raw_channel_is_required_when_ops_are_referenced`：`raw_ref` 形态下缺 raw 文件 ⇒ 抛错；
  - `test_inline_ops_reconstruct_without_raw_dir`：ops 内联时无需 raw，结果相同；
  - `test_payload_wrapped_rows_are_accepted`：核侧 `payload` 包装形态同样可重建；
  - `test_unknown_option_addressing_is_rejected` / `test_missing_choice_is_rejected`：错误寻址 / 无节点不静默。
- 证据：`read workflow-transformer/design/reconstruct.py` ⇒ `reconstruct_choice(events, raw_dir, choice_id)`
  只重放 `ops` / `kernel_writes`（含 `options[<option_id>].difference` 寻址与 `add_node`），
  raw 仅作为不可变内容引用读取 RolePatchEnvelope 的 `ops`。

### R3（探测行为化 + 反例自检）— pass（0.9）

- 证据：`test_kernel_*.py -v` ⇒ `test_negative_control_must_be_refused_by_policy`、
  `test_missing_capability_is_not_a_refusal`、`test_fatal_set_is_p1_p2_p5` 均 ok。
- 推理：探测逐项由真实调用产生；「宿主没有该能力」不再被当成「宿主拒绝」。

### R4（哨兵幂等）— pass（0.9）

- 证据：`test_detector_is_idempotent` / `test_detector_is_not_vacuous` / `test_scan_covers_body_and_trace`。
- 推理：检测器幂等且能报出阳性。

### R5（backend run 级不可变 + 负控两条记录）— pass（0.9）

- 证据：`test_backend_is_immutable_per_run`、`test_probe_failure_is_recorded_before_start`、
  `test_default_backend_degradation_is_visible`；`runner.py` 探测事件不写行级后端标识
  （被探测后端进 payload）⇒ 降级不产生第二个后端取值。
- 推理：负控注入时台账同时出现 `capability_probe{result:fail}` 与 `run_started{backend:llm-api}`。

### R6（重放三形态）— pass（0.9）

- 证据：`test_replay_ignores_backend_value` / `test_replay_accepts_illegal_backend_value` /
  `test_replay_source_does_not_read_backend`。
- 推理：三条形态都有机器断言；事件行把后端标识放在行级、payload 单独一层。

### R8（宿主无关性可判）— pass（0.9）

- 证据：`test_host_calls_only_inside_backends` + `test_selfcheck_host_call_outside_backends_is_detected`。
- 推理：宿主调用只出现在 `compiler/kernel/backends/**`；守卫带反例自检可判红
  （作用域收窄到运行时代码，既有测试夹具本就调 subprocess）。

### R9（遗留清扫全绿）— pass（0.85）

- 证据：`compiler/tests/test_predicate_source.py` 的 G-j 守卫与两条自检在位（`index_style` 11 处命中）；
  两条测试替身串已改为两维度段恒定输出形态（`test_projection.py` 2 处 `Δdecomposition`）；
  `openspec/changes/design-adr010-carrier/tasks.md` 与 `.rddf/handoffs/2026-12-14-change0-implementation.md`
  两处 BL-12 均标闭合。

### R10（既有守卫不回退）— pass（0.95）

- 证据：compiler **130** / design **108** / plan **21** / exec **16** 全绿；`sha256sum -c` **6/6 OK**。
- 推理：design 比基线高 8 条是本轮 R2 新增判据，原有断言全绿；五份主夹具与 schema 字节基线未变。

## 三、遗留清扫复核（第 2 轮）

| 项 | 结果 |
|---|---|
| TODO / 半截实现 | 无（`reconstruct.py` 为完整实现 + 8 条测试） |
| 注释掉的代码 | 无 |
| 临时调试日志 | 无 |
| 被 skip 的测试 | 无 |
| 未替换的 mock | 无新增 mock；测试使用显式事件流与 raw 信封夹具 |
| 临时 fallback | 无新增临时分支；`reconstruct.py` 缺 raw / 寻址失败一律抛错，不静默 |

## 四、已用轮次

- verifier：**2 次执行**（loop 状态记 `loop_count = 1 / 3`，第 1 轮分类 `implementation_gap`
  路由 rdd-builder；第 2 轮通过，`route = archive-ready`）。
- 未触发 halt。

## 五、附：与归档门的关系

判决缓存 `verification_state = passed`、`failed_acs = []`，`codebase_commit` = 实现分支 tip
`deff8c1` ⇒ `archive_gate_check`（`STRICT_AC_GATE=yes`）不再因 AC 失败阻断。
