# design-e2e-read-isolation · tasks

> 判据见 `proposal.md`（AC-R1 … AC-R8）；设计见 `design.md`。**状态：已实施（2026-12-26）**。
> 验收证据见 `.rddf/reviews/design-e2e-read-isolation-verify.md`。

## 实施步骤

- [x] **T1 读侧效果枚举与映射**（ADR-013 §1，AC-R2）：`READ_SIDE_EFFECTS` 封闭集合 + 工具→效果映射表（`execute-command` / `execute-code` / `mcp-call` 一律含 `read-file`；`write-file` 不在读侧红名单）。
      载体：`compiler/kernel/probe.py`（`READ_SIDE_EFFECTS` / `TOOL_EFFECTS` / `read_side_effects`；未登记工具 fail-closed）。
- [x] **T2 P-7a**（AC-R1）：`probe.py::_probe_p7a` —— 合成探测调用 + 效果集合为空 + 检测器就位自检（幂等 + 四观察面各自可判红）；`FATAL_PROBES` 增 `P-7a`。
      载体：`probe.py::_probe_p7a` / `_detector_self_check`；`backends/base.py::Backend.synthetic_probe_call` + `BackendSession.granted_tools`。
- [x] **T3 P-8**（AC-R4）：`probe.py::_probe_p8` —— 守卫根读锚点物化 + `openat(O_RDONLY)` errno 判定（EACCES/EPERM 通过；EROFS 不接受；读成功=fail；ENOENT=undecidable）；`NON_FATAL_PROBES` 增 `P-8`。
      载体：`probe.py::_probe_p8` + `backends/isolation_probe.py` 读侧段（`read_targets` / `read_positive`）。
- [x] **T4 P-7b**（AC-R3）：`runner.py` 每次实际角色调用后四观察面 canary 断言（失败 ⇒ run 失败 归 L4）；`canary_id` 观察面编码约定；「正常隔离负例」与「检测器判红自检」两类测试**分别存在**。
      载体：`runner.py::_assert_canary_faces` / `canary.py::scan_faces` / `encode_canary_id`；测试 `test_kernel_runner.py::P7bCanaryTest`。
- [x] **T5 准入真源一致**（AC-R5）：致命集合 = P-1/P-2/P-5/P-7a；「A 通过」= 全部致命项 pass；P-7a fail/undecidable ⇒ 默认降级 B / 显式 A 启动失败；P-8 ≠ pass 不降级且可见。
      载体：`probe.py::FATAL_PROBES` / `NON_FATAL_PROBES`、`runner.py::probe_result` + 降级路径；测试 `::P7aAdmissionTest` / `::P8ProbeTest`。
- [x] **T6 表述禁令 + 同批同步核对**（AC-R6 / AC-R7）：CLI/台账/文档结论不得写「读侧已隔离」；ADR-001 D32 / ADR-002 §4 / patch-protocol 无残留「无判据 / 待另立」当前态。
      载体：`runner.py::READ_SIDE_RESIDUAL_RISK` + CLI `read_side_checks` 段；文档核对记录见验收报告。
- [x] **T7 零新增面**（AC-R8）：不新增 CLI 参数 / 落点类别 / schema 字段 / 事件名；P-7b 观察面走 `canary_id` 编码约定。
      载体：`canary.py::encode_canary_id`；测试 `test_kernel_runner.py::ReadSideSurfaceTest`（CLI 选项集 / 事件名集 / `isolation_canary` 行字段集冻结）。
- [x] **T8 验证与提交**：`compiler/tests` + `workflow-transformer/{design,knowledge,plan,exec}/tests` + `poc/unified-layer-stack/tests` + `sha256sum -c compiler/fixtures/SHA256SUMS` 全绿；逐条 AC 证据入 `.rddf/reviews/design-e2e-read-isolation-verify.md`。
