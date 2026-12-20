# design-gate-machine · design

## 范围与固定输入

按 `.rddf/improvements/design-gate-machine.md` 的「固定输入（D1–D5）」执行：
D1 = 偏离 D30 / 谓词 P10 `Invalidated(c)`；D2 = critic 第三方案（判定面归本 change，S7 接线面归 `design-s7-release-gate`）；D3 = 库 API + `validate_stage`；D4 = 事件/接口契约；D5 = G1 八条口径。

## 模块边界

- `workflow-transformer/design/gate_predicates.py`：P1/P2/P2c/P4/P9/P10 判定、G1/G2 条件、I12/I13/I14 判定器、`skipped` 三态与发布就绪纯函数。
- `workflow-transformer/design/snapshot.py`：按台账 `seq` 重建完整图（节点+边）、`snapshot_hash` 绑定、`graph_hash` 校验、A15 截断告警。
- `workflow-transformer/design/stale.py`：P6 stale 生命周期（边方向表读 `gate_config.json`）。
- `compiler/kernel/gate_machine.py`：维度无关状态机（rev / 计数 / `BLOCKED` / 事件签发），无 design 词汇。
- `compiler/kernel/ledger.py`：`EVENT_NAMES` 增 `gate_decision` / `stale_cleared` / `status_set`。
- `compiler/domains/design/gate_config.json`：阈值与边方向单值表（纯数据）。
- `workflow-transformer/design/validate.py`：`validate_stage(stage, path, events=None, g2_rev=None)` + CLI；判定委托域模块（新行不含 `data_ownership`）。

## 实施基线（A22）

| ADR | sha256 |
|---|---|
| `docs/adr/ADR-design-001-e2e-flow.md` | `00fbb9c5a37ea7d44366b983c2c812e7440c99a7bf4603c1396e6b2245f71fe7` |
| `docs/adr/ADR-design-003-projector.md` | `42fe783cfe4fdd206a8332d6131f1e6f123bb1a2ecb361e3a1d3e84d9661fd57` |
| `docs/adr/ADR-design-009-g2-gate.md` | `bbf9a546293de75f3972704b0a4b9932b2d1ca980cdfbf038e14cb7dd5225e8e` |

## 实施影响评估

基线 ADR（001 / 003 / 009）在本 change 实施期间**无变更**（对照上表 hash）。若任一变更 ⇒ 须补「实现影响评估」条目。

## 遗留

- 编译器侧 evidence 产物（`compiler/tests/fixtures/prompt_retry/evidence.json`）因 `validate.py` 变更而重算（仅 `validate.py` 的 `source_sha256` 行变化；确定性可复现）。
- `design-s7-release-gate`（S7 激活子集 / 信封 `g2_rev` 生产侧 / 发布门端到端 / `check_e2e`）不在本 change。
