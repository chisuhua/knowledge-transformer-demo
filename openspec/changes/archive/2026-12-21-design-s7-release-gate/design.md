# design-s7-release-gate · design

## 范围与固定输入

按 `.rddf/improvements/design-s7-release-gate.md` 的「固定输入（D1–D5）」+ architect 裁决 **D31**（commit `5d064c9`）执行：

- **D1**：`validate_stage` 扩 `"S7"`；S7 激活子集 = I0–I11 全量 + I12 + I13 + I14 S7 复跑行，**所有 S7 行来自真实评估**（I0–I11 取 `_run` 全量 `Report`；禁止复制不变量实现）；G1/G2 的 `rep.items` 不变，其 `activation_subset` 的 S7 行改真实评估。
- **D2（D31）**：`RolePatchEnvelope` 键集 = **封闭并集**（基础 12 项 ∪ {`g2_rev`}，13 键封顶）；`g2_rev` 仅当 `ops` 含 `add_edge` 且 `edge.type == "relaxes"` 时必填（`type(v) is int` 正整数、等于当前有效 G2 代次 = `gate_decision(gate=G2).rev`）；最终信封无 `relaxes` 禁带；未知顶层键拒；写入者 = runner；无有效 G2 事件 fail-closed；缺代次/回填失败不回喂 K3。
- **D3**：发布门函数消费 S7 激活子集经 `release_readiness()` 得 `{releasable, blockers}`；`release_readiness()` 唯一调用点 = 发布门；`consumer` 字面量保留；S7 的 `skipped` 记 FAIL、CLI 非零。
- **D4**：`check_e2e.py` CLI（位置参数 graph、`--events` 可选；退出码 0/1/2；stdout 逐条 blocker；经 S7 链路含 I0–I11 全量）。
- **D5**：不碰 kernel / schema / 五份主夹具 / SHA256SUMS；`compiler/domains/**` 无 `.py`；`validate.py` 新增行不含 `data_ownership`；builder 实施窗口内 `docs/adr/**` 与 `docs/architecture/*.md` 零 diff。

## 模块边界

| 文件 | 职责（改动） |
|---|---|
| `workflow-transformer/design/gate_predicates.py` | `activation_subset(stage, graph, events=None, report=None)`：S7 行真实评估（I0–I11 取 `Report`；I12/I13/I14 取 `evaluate_i12/13/14`）；去掉 `S7_NOT_WIRED`；`evaluate_i14` 的 S7 行 stage 标注 `S7` |
| `workflow-transformer/design/release_gate.py`（新建） | `release_gate(graph, events=None, report=None)`：S7 激活子集 → `release_readiness()` → `{releasable, blockers, consumer, activation_subset}`；**`release_readiness()` 的唯一调用点** |
| `workflow-transformer/design/validate.py` | `validate_stage(stage, path, events=None, g2_rev=None)` 扩 `"S7"`（走 `_run(path, stage=None)` 全量分支，**不得**套 `G2_CLOSED`/`G2_PARTIAL`）；`_load_events_arg` 透传 A15 截断告警；S7 的 skipped/fail 记 FAIL；`rep.activation_subset` / `rep.release_gate`；CLI `--stage S7`；`main()` 对 S7 同时按 `releasable` 决定退出码 |
| `workflow-transformer/design/check_e2e.py`（新建） | 发布链接线 CLI：graph + `--events` → `validate_stage("S7", ...)` → 退出码 0/1/2；stdout 逐条 blocker 的 invariant/result/code |
| `workflow-transformer/design/envelope_guard.py`（新建） | D31 域侧纯校验：`validate_envelope(envelope, ops=None, current_g2_rev=None)`（违反抛 `EnvelopeViolation`，`.to_dict()` → `{code, stage, role, offending_op, reason}`）；`current_g2_rev(events)`（取台账有效 `gate_decision(gate=G2)` 的 `rev`，无 → `None`） |
| `workflow-transformer/design/failure_codes.py` | `SECTION_CODES` 增 `"S7": "S7_RELEASE_GATE"`（A15 告警/发布门级 WARN 用的已登记段） |
| `examples/design-e2e/harness.py` | `parse_ops` 剥离模型原始 JSON 自报的 `g2_rev`（不构成违反）；`_run_phase` 在 `parse_ops` 后、`apply_ops` 前组装最终信封并调 `envelope_guard.validate_envelope`；准入失败抛 `EnvelopeAdmissionError`（**不回喂 K3**） |

## 接口契约

### 1. S7 激活子集（`gate_predicates.activation_subset`）

签名：`activation_subset(stage: str, graph: dict, events: list | None = None, report=None) -> list[EvalItem]`

- `stage == "S7"` 时 `report` 必传（`None` ⇒ `ValueError`，fail-closed）；`report` 为 `validate.Report`（带 `.items` 三元组列表）。
- 结果映射：
  - **I0–I11**（S7）：`Report.items` 中该不变量段（section 首 token == `I{n}`）有 `FAIL` ⇒ `fail`（`reason="validate_report"`），否则 `pass`；`WARN` 不阻断（保持 `pass`）。I0–I11 的判定实现**只在 `validate._run`**，`gate_predicates` 不复制。
  - **I12**：`evaluate_i12(graph)`；`skipped` ⇒ `skipped`（`reason_code` 如 `NO_ARCH_CHOICE`）；有 fail ⇒ `fail`；否则 `pass`；stage 取激活阶段（S7 行 `"S7"`）。
  - **I13**：`evaluate_i13(graph, events)`；`skipped` ⇒ `skipped(no_events_ledger)`；fail ⇒ `fail`；否则 `pass`；stage `"S7"`。
  - **I14**：`evaluate_i14(graph, events)`；`skipped` ⇒ `skipped(no_events_ledger)`；fail ⇒ `fail`；否则 `pass`；**S7 行 stage 一律标注 `"S7"`**（不沿用 `evaluate_i14` 内部的 `G2` 标注）。
  - **结构 FAIL**：`Report.items` 含 `FAIL` 且 section ∈ {`Schema`, `引用完整性`, `端点类型`, `原话保真`} ⇒ 追加 `EvalItem("S7", "fail", "S7", "structural_fail", "S7_STRUCTURAL_FAIL")`（不重复 I0–I11 行）。
- G1/G2 激活子集：**不再输出 `not_wired`**；表内/补录的 S7 行（I13/I14）按上述真实评估（无 `events` ⇒ `skipped(no_events_ledger)`）。其余行（I0–I11 的 G1/G2 行）保持现状（`pass` / `validate_stage`）——`validate_stage("G1"/"G2")` 的 `rep.items` 不传新参数时不变。
- `_ACTIVATION` 表不改（I12 保留在 S7）。

### 2. 发布门（`release_gate.release_gate`）

```python
def release_gate(graph, events=None, report=None):
    items = gate_predicates.activation_subset("S7", graph, events, report=report)
    ready = gate_predicates.release_readiness(items)
    return {"releasable": ready["releasable"], "blockers": ready["blockers"],
            "consumer": ready["consumer"],
            "activation_subset": [i.to_dict() for i in items]}
```

- **`gate_predicates.release_readiness` 的唯一调用点 = `release_gate`**（非测试源码 AST/正则检查锁定；`validate_stage("S7")` 与 `check_e2e.py` 只调 `release_gate`）。
- `consumer` 字面量 `"design-s7-release-gate"` 保留不变（既有测试断言）。
- `releasable=false` 时 `blockers` 非空（fail / skipped / not_wired）。

### 3. `validate_stage("S7")` 与 CLI（`validate.py`）

- 接受阶段：`("G1", "G2", "S7")`；其余 `ValueError`（文案含 `S7`）。
- `_load_events_arg(events)` 改为返回 `(rows, warnings)`（内部 `parse_events_truncated` 的 A15 告警不再丢弃）；`events=None` ⇒ `(None, [])`；list 输入 ⇒ `(list(events), [])`；路径输入 ⇒ `parse_events_truncated`（`EVENTS_CORRUPT` / `FileNotFoundError` / `json` 错误向外抛，由调用方处理）。
- `validate_stage("S7", path, events=None, g2_rev=None)`：
  1. `rep = _run(path, stage=None)`（I0–I11 全量 + `_check_gate_prechecks`；**不套** `G2_CLOSED`/`G2_PARTIAL`）。
  2. `g = json.load(open(path))`。
  3. A15 告警：`for w in warnings: rep.warn("S7", w)`。
  4. 若结构自检未 FAIL（无 `Schema` FAIL）：`i12/i13/i14 = evaluate_i12/13/14(g, rows)`；把其失败/`skipped` 项记入 `rep.fail(invariant, f"{code}: {reason}", target=invariant, code=code)`（**skipped 记 FAIL，不得只记 WARN**），pass 项 `rep.ok(invariant, ...)`。schema FAIL 时跳过 predicate 评估（只留 Schema FAIL）。
  5. `gate = release_gate.release_gate(g, rows, report=rep)`；`rep.activation_subset = gate["activation_subset"]`；`rep.release_gate = {"releasable": gate["releasable"], "blockers": gate["blockers"], "consumer": gate["consumer"]}`。
  6. 返回 `rep`。
- `main()`：`--stage S7` 时若 `FAIL>0` **或** `not rep.release_gate["releasable"]` ⇒ 返回 1；否则 0。
- `--stage S7` 省略 `--events`：`rows=None` ⇒ I13/I14 `skipped(no_events_ledger)` ⇒ `rep.fail` + `releasable=false` ⇒ 非零退出。
- 台账读取错误（events 文件不存在 / 坏 JSON / `EVENTS_CORRUPT`）⇒ `validate_stage("S7")` 返回结构化 Report（`FAIL` 段 `S7`，code = `EVENTS_FILE_MISSING` / `EVENTS_CORRUPT`；`release_gate.releasable=false`、`blockers[0].code` 同码），不抛 traceback；`check_e2e` 对 `EVENTS_FILE_MISSING` / `EVENTS_CORRUPT` / `SNAPSHOT_*` / `GRAPH_HASH_MISMATCH` 返回 2。
- G1/G2 行为：不传新参数时 `rep.items` 不变（仅 `activation_subset` 的 S7 行改真评估，见 §1）；`g2_rev` 参数保持接受（既有契约）。

### 4. `check_e2e.py` CLI

```
python3 workflow-transformer/design/check_e2e.py <graph.json> [--events <path>]
```

- 位置参数 `graph.json` 缺失 ⇒ 打印 usage、退出 2。
- 省略 `--events` ⇒ 视为空台账（`events=None`）⇒ 门阻断 ⇒ 退出 1。
- 调 `validate.validate_stage("S7", graph, events=events_path)`（`events_path` 为 `None` 时传 `None`）；不复制判定逻辑。
- 异常映射：`FileNotFoundError` / `json.JSONDecodeError` / `snapshot.SnapshotError`（含 `EVENTS_CORRUPT`）⇒ stderr 打印一行、`exit 2`（不得 traceback）。
- `blockers` 中任一 `code` 以 `SNAPSHOT_` 开头（`SNAPSHOT_NOT_FOUND` / `SNAPSHOT_AMBIGUOUS` / `SNAPSHOT_FAILED` 等）⇒ 视为台账/快照损坏 ⇒ `exit 2`。
- 否则：`releasable` 真 ⇒ `0`；假 ⇒ `1`。
- stdout：沿用 `check_*.py` 风格，`=== check_e2e · S7 发布门 ===` + 逐条 `[BLOCK] <invariant> result=<r> code=<code>` + `结果: 可发布 / 不可发布`。

### 5. 信封校验（`envelope_guard.py`，D31）

`BASE_FIELDS = ("run_id","stage","role","instance","base_graph_hash","context_hash","provider","model","prompt_hash","ops","finish_reason","raw_output_hash")`
`ALLOWED_KEYS = frozenset(BASE_FIELDS) | {"g2_rev"}`

```python
class EnvelopeViolation(ValueError):
    def __init__(self, code, reason, *, stage="", role="", offending_op=None): ...
    def to_dict(self): return {"code":..., "stage":..., "role":..., "offending_op":..., "reason":...}

def has_relaxes_ops(ops) -> bool          # 任意 op["op"]=="add_edge" 且 op["edge"]["type"]=="relaxes"
def current_g2_rev(events) -> int | None  # events 可为 list 或 path；取最后一条 gate_decision(gate=G2) 的正整数 rev；无 → None
def validate_envelope(envelope, ops=None, current_g2_rev=None) -> None
```

检查顺序与错误码（违反即抛 `EnvelopeViolation`）：

| 检查 | code |
|---|---|
| envelope 非 dict | `ENVELOPE_NOT_OBJECT` |
| 未知顶层键（∉ `ALLOWED_KEYS`） | `ENVELOPE_UNKNOWN_KEY` |
| 缺基础 12 项（任一缺失） | `ENVELOPE_MISSING_BASE_FIELD` |
| `ops` 非 list | `ENVELOPE_OPS_INVALID` |
| 含 `relaxes` 且缺 `g2_rev` 键 | `ENVELOPE_RELAXES_G2_REV_MISSING` |
| 含 `relaxes` 且 `type(g2_rev) is not int` / `<= 0`（`bool`/`0`/负数/字符串/浮点/`None`） | `ENVELOPE_RELAXES_G2_REV_INVALID` |
| 含 `relaxes` 且 `current_g2_rev is None`（无有效 G2 事件） | `ENVELOPE_G2_REV_NO_VALID_G2_EVENT` |
| 含 `relaxes` 且 `g2_rev != current_g2_rev` | `ENVELOPE_RELAXES_G2_REV_MISMATCH` |
| 不含 `relaxes` 但信封带 `g2_rev` | `ENVELOPE_G2_REV_FORBIDDEN` |

- `ops` 缺省时取 `envelope.get("ops")`；`stage`/`role` 从 envelope 取（缺则 `""`）；`offending_op` = 首个含 `relaxes` 的 op 下标（无则 `None`）。
- 模型原始 JSON 的自报 `g2_rev` **不进入**最终信封：`harness.parse_ops` 在解析处剥离（见 §6），故 `ENVELOPE_G2_REV_FORBIDDEN` 只针对 runner 组装的最终信封。

### 6. `examples/design-e2e/harness.py` 接线（D31）

- `parse_ops(text)`：`extract_json` 后若顶层对象含 `g2_rev` 键 → **剥离**（`{k: v for k, v in obj.items() if k != "g2_rev"}`），再照旧校验/返回 `ops`（模型自报不构成违反、不采信）。
- 新增 `EnvelopeAdmissionError(RuntimeError)`（承载 `violation.to_dict()`）。
- 新增 `_assemble_envelope(ctx, phase, graph, rendered, call, ops, attempt) -> dict`：基础 12 项取值——
  `run_id=ctx.run_id`、`stage=phase.stage`、`role=phase.role`、`instance=f"{phase.role}-{attempt}"`、`base_graph_hash=canon_hash(graph)`、`context_hash=rendered.context_hash`、`provider=call.get("provider")`、`model=call.get("model")`、`prompt_hash=rendered.prompt_hash`、`ops=ops`、`finish_reason=call.get("finish_reason", "stop")`、`raw_output_hash=call.get("raw_output_hash") or call.get("raw_sha256")`；`g2_rev` 由 runner 从台账取得（`current_g2_rev(...)`，仅含 `relaxes` 的批才写入）。
- 新增 `_enforce_envelope(ctx, phase, graph, rendered, call, ops, attempt)`：读台账（`ctx.events_path`，可不存在 ⇒ 空）、`cur = envelope_guard.current_g2_rev(events)`；若 `ops` 含 `relaxes` 且 `cur is not None` → 信封加 `g2_rev=cur`；调 `envelope_guard.validate_envelope(envelope, ops, cur)`；捕获 `EnvelopeViolation` ⇒ 抛 `EnvelopeAdmissionError(violation.to_dict())`（**不产 K3 重试项**，即不进 `attempts` 的 `k3` 回喂）。
- `_run_phase` 的调用顺序：`ops = parse_ops(...)` 之后、`apply_ops(graph, ops)` 之前调用 `_enforce_envelope(...)`；`EnvelopeAdmissionError` 在通用 `except Exception` 之前单独 `raise`（不被吞成 `PATCH_INVALID` / K3）。
- 不做：不改 `compiler/kernel/**`、`ledger.py`；`patch_applied` 不追加 `g2_rev`（已知缺口：重放台账不保留审计值）；不改 `compiler/tests/live_e2e_test.py` 的 `parse_ops`（登记为 legacy 测试夹具、不计入强制接线点）。

## 既有测试变更清单（AC7）

| 测试 | 变更 |
|---|---|
| `workflow-transformer/design/tests/test_gate_predicates.py::G2Test::test_activation_subset_not_wired_marker` | 更新为 `test_activation_subset_s7_rows_real`：`activation_subset("G1", g)` 的 I13/I14 S7 行**不再** `not_wired`，无 events ⇒ `skipped` + `reason="no_events_ledger"` |
| `SkippedAndReadinessTest::test_release_readiness_blocks_on_skipped` | **保留不变**（`consumer` 断言保留） |
| `test_gate_validate_stage.py::test_unknown_stage_raises` | 保留（`S1` 仍抛）；新增 `S7` 支持断言 |
| `test_projection.py`（S4 仍抛） | 不修改 |
| `compiler/tests/live_e2e_test.py::parse_ops` | 不修改（登记 legacy 测试夹具） |
| `compiler/tests/test_design_example_harness.py` | 新增信封接线测试 |

## 实施基线

- 实施基线 HEAD = `203b75b76170020e00c2533ed484ca1c32ce6022`（D31 已在 `5d064c9` 落库；本 change 实施窗口内 `docs/adr/**` 与 `docs/architecture/*.md` 零 diff）。
- 基线文件哈希（自检用）：
  - `docs/adr/ADR-design-001-e2e-flow.md` — `be9aa3eda80bf8338b8889d15ea166625517ae1caef875a32cad4f19347cc94d`
  - `docs/adr/ADR-design-010-selection-carrier.md` — `0e095ad9c2c0e176a8ad1ee8c63a1b32683ea0d0e1d3d83be4bed0ea74cb7f2a`
  - `docs/architecture/design-e2e-patch-protocol.md` — `d42e8334fe817a354b167e7e532c1b185c7cac6485795b625117de58db2108fe`

## 实施影响评估

- 基线 ADR 无变更（D31 已由 architect 在 `5d064c9` 完成并同步 6 文档；本 change 不动 docs）。
- 不改 `graph.schema.json`、五份主夹具、`compiler/fixtures/SHA256SUMS`、`compiler/kernel/**`、`compiler/domains/**`。

## 实施期说明

- **既有缺陷修复（接线时暴露）**：`gate_predicates.evaluate_i12` 原在 `len(hits)==0` 时 `r.skipped(...)` 后又被结尾「无 fail ⇒ pass」覆盖 ⇒ 无架构选型题的 `skipped(NO_ARCH_CHOICE)` 不生效。本 change 在结尾 pass 前加 `if r.status == "skipped": return r`（AC2 要求无架构题 ⇒ skipped ⇒ `releasable=false`）。
- **evidence 重算**：`compiler/tests/fixtures/prompt_retry/evidence.json` 的 `source_sha256` 含 `validate.py` / `failure_codes.py`（本 change 变更）⇒ 用 `RDDF_WRITE_EVIDENCE=1 python3 -m unittest tests.test_prompt_retry_e2e.RetryE2ETests.test_evidence_artifact_matches_reproducible_run` 确定性重算（仅该 2 行变化）。
- **A15 告警**：`_load_events_arg` 返回 `(rows, warnings)`，S7 报告把告警记 `rep.warn("S7", w)`（`SECTION_CODES` 增 `"S7": "S7_RELEASE_GATE"`）；`check_e2e` 经 S7 链路同样可见。

## 遗留

- `patch_applied` 不追加 `g2_rev` ⇒ 重放台账不保留该审计值（D31 已知缺口）。
- 真实通路 `examples/design-e2e` 无 G1/G2 阶段（无 `gate_decision`）⇒ 接线后该规则在真实通路退化为「无有效 G2 ⇒ 恒拒」，正例仅合成台账单测可达（D31 已知缺口）。
- `docs/architecture/design-e2e-stage-validation.md:25`（S5 行补 D31 新增阻断点）为 scope_exceeded backlog（见 `.rddf/reviews/D31-envelope-g2-rev.md`），不在本 change。
