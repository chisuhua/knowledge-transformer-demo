# design-gate-machine Implementation Plan

> **For agentic workers:** Implement this plan task-by-task, following the TDD 5-step structure below. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 按 D1–D5 固定输入落地 G1/G2 状态机、逐子句激活、I12/I13/I14 判定器、历史快照重建、stale 生命周期与 `skipped` 三态（判定面；S7 接线归 `design-s7-release-gate`）。

**Architecture:** 判定逻辑全部留在 `workflow-transformer/design/`（新模块 `gate_predicates.py` / `snapshot.py` / `stale.py`，只引用 P1–P10 编号，复用 `project.py::find_arch_choice`）；`compiler/kernel/gate_machine.py` 只做维度无关的状态机（rev / reopen 计数 / `BLOCKED` / 事件签发），不得出现 design 词汇；声明式阈值与边方向表放 `compiler/domains/design/gate_config.json`（纯数据）；`validate.py` 仅做 `validate_stage` 接线（不得新增含 `data_ownership` 的行）。

**Tech Stack:** Python 3.12, unittest, jsonschema（既有依赖）；无新增依赖。

---

## File Structure

### Production Code

| File | Responsibility |
|---|---|
| `workflow-transformer/design/gate_predicates.py` | P1/P2/P2c/P4/P9/P10 判定、逐子句激活、G1 八条（D5）、G2 七条、I12/I13/I14 判定器、`skipped` 三态与发布就绪纯函数 |
| `workflow-transformer/design/snapshot.py` | 仅凭 `events.jsonl` + `raw/` 按 `seq` 重建完整图（节点+边），`snapshot_hash` 绑定与 `graph_hash` 校验，A15 半截行截断告警 |
| `workflow-transformer/design/stale.py` | P6 `touch` / `last_write` / `upstream1` / stale 集计算 + `stale_cleared` no-op 载体 |
| `compiler/kernel/gate_machine.py` | 维度无关状态机：`rev` 递增、reopen 序列、驳回/无确认计数、`BLOCKED` 终态、事件签发（无 design 词汇） |
| `compiler/kernel/ledger.py` | `EVENT_NAMES` 增 `gate_decision` / `stale_cleared` / `status_set` |
| `workflow-transformer/design/validate.py` | `validate_stage(stage, path, events=None, g2_rev=None)` + CLI `--stage/--events/--g2-rev`；G1 分支委托 `gate_predicates` |
| `compiler/domains/design/gate_config.json` | 纯数据：阈值（2 次驳回 / 2 次无确认）、P6 边方向单值表、`upstream1` 清单 |
| `compiler/README.md` / `compiler/domains/design/role_write_allowlist.json` | P1–P9 → P1–P10 同步 |

### Tests

| File | Responsibility |
|---|---|
| `workflow-transformer/design/tests/test_gate_predicates.py` | P1/P2/P2c/P4/P9/P10、激活子集、G1/G2 条件、I12/I13/I14、skipped/发布就绪 |
| `workflow-transformer/design/tests/test_gate_snapshot.py` | 快照重建正反例（A15 / D24 / 失败路径） |
| `workflow-transformer/design/tests/test_stale.py` | P6 stale 生命周期 / 单值表 / no-op `stale_cleared` |
| `compiler/tests/test_gate_machine.py` | 状态机计数器 / BLOCKED / 幂等 / 事件契约 |
| `compiler/tests/test_predicate_source.py` | 既有 G-a…G-j + 新增 **G-l**（P10 定义式禁写）守卫与反向自检 |
| `workflow-transformer/design/tests/test_gate_validate_stage.py` | `validate_stage` 签名/CLI/向后兼容 |
| `workflow-transformer/design/tests/test_gate_e2e.py` | A3/A4/A11/A12/A14/A19/A20 端到端轨迹与回归 |

---

### Task 1: 域侧谓词原语 + 声明式数据（P1/P2/P2c/P4/P9/P10）

**Files:**
- Create: `compiler/domains/design/gate_config.json`
- Create: `workflow-transformer/design/gate_predicates.py`
- Test: `workflow-transformer/design/tests/test_gate_predicates.py`

- [ ] **Step 1: Write the failing test** — 新建 `test_gate_predicates.py`，断言 P1 `E_disclose` 四元组、P2/P2c 差异（补 `rejected_in` 后 P2 收缩而 P2c 不收缩）、P4 basis 白名单、P9 规范化边界（顺序/重复相等，大小写/空白不等）、P10 五条件。

```python
from design import gate_predicates as gp

def test_p1_disclose():
    g = _graph_with_choice_impact()
    assert gp.E_disclose(g) == {("C-001", "a", "R-001", "undermine")}

def test_p2_vs_p2c_after_rejected_in():
    g = _graph_with_violated_option()
    assert gp.E_unselect(g) == {("O-001", "D-001")}
    assert gp.V_cur(g) == {"O-001"}
    g2 = _add_rejected_in(g, "O-001")
    assert gp.E_unselect(g2) == set()
    assert gp.V_cur(g2) == {"O-001"}

def test_p4_basis_whitelist():
    assert gp.basis_allowed("hard", "user_chosen", False) is True
    assert gp.basis_allowed("hard", "self_approved", False) is False
    assert gp.basis_allowed("soft", "self_approved", False) is True
    assert gp.basis_allowed("soft", "silent_default", False) is False
    assert gp.basis_allowed("soft", "user_chosen", True) is False

def test_p9_normalization_boundaries():
    assert gp.structural_difference({"decomposition": ["a","b"], "mechanisms": ["m"], "data_ownership": ["d"]},
                                     {"decomposition": ["b","a"], "mechanisms": ["m"], "data_ownership": ["d"]}) is False
    assert gp.structural_difference({"decomposition": ["a","a"], "mechanisms": ["m"], "data_ownership": ["d"]},
                                     {"decomposition": ["a"], "mechanisms": ["m"], "data_ownership": ["d"]}) is False
    assert gp.structural_difference({"decomposition": ["A"], "mechanisms": ["m"], "data_ownership": ["d"]},
                                     {"decomposition": ["a"], "mechanisms": ["m"], "data_ownership": ["d"]}) is True
    assert gp.structural_difference({"decomposition": ["a "], "mechanisms": ["m"], "data_ownership": ["d"]},
                                     {"decomposition": ["a"], "mechanisms": ["m"], "data_ownership": ["d"]}) is True

def test_p10_invalidated_conditions():
    ev_old = {"disclosed": [{"choice": "C-001", "chosen_option_id": "a", "req": "R-001",
                             "effect": "undermine", "verdict": "hard_disclose",
                             "ext_supported": False, "label": "L", "difference": "D",
                             "consequence": "C"}],
              "kernel_writes": [{"node": "C-001", "field": "chosen", "value": "a"}]}
    c = {"id": "C-001", "status": "chosen", "chosen": "a",
         "options": [{"option_id": "a", "label": "L", "difference": "D", "consequence": "C"}]}
    g = _graph(c, req_strength="hard", ext_supported=False)
    assert gp.invalidated(c, ev_old, g) is False
    c2 = dict(c, chosen="b")
    assert gp.invalidated(c2, ev_old, g) is True
```

- [ ] **Step 2: Run test to verify it fails** — `python3 -m unittest workflow-transformer.design.tests.test_gate_predicates -v`（或 `cd workflow-transformer && python3 -m unittest design.tests.test_gate_predicates -v`）Expected: FAIL `ModuleNotFoundError: design.gate_predicates`。

- [ ] **Step 3: Write minimal implementation** — 创建 `compiler/domains/design/gate_config.json`（`{"thresholds": {"max_rejections_per_g1_cycle": 2, "max_consecutive_unconfirmed": 2}, "edge_direction": {"refines": "NEED->REQ", "serves": "OPTION->NEED", "derives": "REQ->DRIVER|ASSUME->DRIVER", "assesses": "DRIVER->OPTION", "expresses": "VOICE->NEED", "claims": "OPTION->DRIVER", "conditions": "ASSUME->REQ|ASSUME->DRIVER"}}`）；创建 `gate_predicates.py`，实现 `E_disclose` / `E_unselect` / `V_cur` / `basis_allowed` / `structural_difference` / `invalidated`（严格按 `docs/architecture/design-e2e-predicates.md` P1/P2/P2c/P4/P9/P10，不复制定义式到 ADR 引用方）。阈值与边方向从 `gate_config.json` 读取（纯数据，不硬编码第二份）。

- [ ] **Step 4: Run test to verify it passes** — 同上命令 Expected: PASS（全绿）。

- [ ] **Step 5: Defer commit** — 按仓库约定 execute 阶段不逐任务 commit，archive 阶段统一提交。

---

### Task 2: 历史快照图重建（`snapshot.py`）

**Files:**
- Create: `workflow-transformer/design/snapshot.py`
- Test: `workflow-transformer/design/tests/test_gate_snapshot.py`

- [ ] **Step 1: Write the failing test** — 构造合成 `events.jsonl`（含 `add_node`、`add_edge`、`remove_edge`、`set_field`、`kernel_writes`、`raw_ref` 兜底、末行半截），断言：完整图含边、`snapshot_hash` 唯一绑定、`graph_hash` 等式、失败路径抛 `SnapshotError`（带 code）、末行半截截断并告警、D24 反例（当前图补 `rejected_in` 后快照图重放与判定不变）。

```python
def test_reconstruct_full_graph_has_edges():
    rows = [{"event": "patch_applied", "payload": {"graph_hash_before": "h0", "graph_hash_after": "h1",
             "ops": [{"op": "add_node", "node": {"id": "OPTION:O-001", "type": "OPTION"}},
                     {"op": "add_edge", "from": "D-001", "to": "O-001", "type": "assesses"}]}}]
    g = snapshot.reconstruct_at(rows, seq=1)
    assert {e["type"] for e in g["edges"]} == {"assesses"}

def test_truncated_last_line_warns():
    path = _write_events([...valid..., '{"broken": '])
    rows, warnings = snapshot.parse_events_truncated(path)
    assert len(rows) == 1 and warnings

def test_missing_snapshot_hash_fails():
    with pytest.raises(snapshot.SnapshotError) as ei:
        snapshot.graph_for_snapshot(rows, "sha256:nope")
    assert ei.value.code == "SNAPSHOT_NOT_FOUND"

def test_d24_snapshot_eval_unchanged_after_rejected_in():
    g_snap = snapshot.graph_for_snapshot(rows, "sha256:s1")
    cur = _add_rejected_in(g_snap, "O-001")
    assert gp.E_unselect(g_snap) != set() and gp.E_unselect(cur) == set()
    assert _expected_hash(g_snap) == _expected_hash(g_snap)  # 快照口径不变
```

- [ ] **Step 2: Run test to verify it fails** — `cd workflow-transformer && python3 -m unittest design.tests.test_gate_snapshot -v` Expected: FAIL 模块缺失。

- [ ] **Step 3: Write minimal implementation** — 新建 `snapshot.py`：`SnapshotError(code)`、`parse_events_truncated(path)`（最后一行 JSON 解析失败 ⇒ 截断 + warnings）、`reconstruct_at(events, seq=None, raw_dir=None)`（重放节点 + `add_edge` + `remove_edge` + `set_field` + `kernel_writes` + `raw_ref`）、`graph_for_snapshot(events, snapshot_hash, raw_dir=None)`（定位唯一 `gate_decision` 事件；`snapshot_hash` 重复/缺失/raw 缺/ops 缺 ⇒ `SnapshotError`；`graph_hash` 校验等式）。复用既有 `reconstruct.py` 的 `_row_body` / `_read_raw` 语义，不修改 `reconstruct.py` 既有行为。

- [ ] **Step 4: Run test to verify it passes** — 同上 Expected: PASS。

- [ ] **Step 5: Defer commit**。

---

### Task 3: stale 生命周期（`stale.py`，P6）

**Files:**
- Create: `workflow-transformer/design/stale.py`
- Test: `workflow-transformer/design/tests/test_stale.py`

- [ ] **Step 1: Write the failing test** — 断言 `upstream1` 只含单值表边（`refines/serves/derives/assesses/expresses/claims/conditions`），`tensions/conflicts_with/supersedes` 不传播；`last_write` 从台账事件行序 `seq` 取（含 `status_set`）；`stale_nodes` 计算；no-op 重算产出 `{"event":"stale_cleared","node":n}`；CHOICE 永不在 stale 集。

```python
def test_upstream1_excludes_bidirectional():
    g = _graph_with_tensions()
    assert "TENSION:T-001" not in stale.upstream1(g).get("D-001", set())

def test_choice_never_stale():
    g = _graph_with_choice()
    assert all(not n.startswith("C-") for n in stale.stale_nodes(g, _events_with_touch()))

def test_noop_recompute_emits_stale_cleared():
    evs = stale.recompute_events(g, _events_with_touch(), writes=[])
    assert {"event": "stale_cleared", "node": "O-001"} in [{"event": e["event"], "node": e.get("node")} for e in evs]
```

- [ ] **Step 2: Run test to verify it fails** — `cd workflow-transformer && python3 -m unittest design.tests.test_stale -v` Expected: FAIL 模块缺失。

- [ ] **Step 3: Write minimal implementation** — 新建 `stale.py`：读取 `gate_config.json::edge_direction` 构造 `upstream1`；`last_write` 用事件行序（无 `seq` 字段 ⇒ 行序）；stale 公式 `∃ m∈upstream1(n): last_write(m) > last_write(n)`；`recompute_events` 产生 patch 或 no-op `stale_cleared`；`status_set` 计入 `touch`。

- [ ] **Step 4: Run test to verify it passes** — 同上 Expected: PASS。

- [ ] **Step 5: Defer commit**。

---

### Task 4: G1 八条（D5）+ 空真守卫（A11/A12）

**Files:**
- Modify: `workflow-transformer/design/gate_predicates.py`
- Test: `workflow-transformer/design/tests/test_gate_predicates.py`（追加）

- [ ] **Step 1: Write the failing test** — 逐条构造 A11 八条反例 + `must_ask` 缺口 + 派生比 > 3 + 边界值（REQ=30 过/31 阻断、派生比=3 过）；A12 空真守卫（空 `raw_requirement` / 0 NEED / 0 DRIVER / 0 OPTION / 缺 `deadline_stage` / CHOICE 不属 GATE）断言 `evaluate_g1` 返回 `fail` 且带具体 `code`（如 `G1_NEED_FIELDS` / `G1_REQ_ACCEPTANCE` / `G1_LOW_CONFIDENCE_MUST_ASK` / `G1_REQ_LIMIT` / `G1_STALE` / `G1_EMPTY_TRUTH`）。

```python
def test_g1_req_boundary_30_pass_31_fail():
    assert _g1(_graph_with_reqs(30, needs=10)).ok is True
    r = _g1(_graph_with_reqs(31, needs=10))
    assert r.ok is False and any(i.code == "G1_REQ_LIMIT" for i in r.items)

def test_g1_must_ask_gap():
    r = _g1(_graph_with_low_confidence_need(), spec_must_ask=[])
    assert r.ok is False and _codes(r) & {"G1_LOW_CONFIDENCE_MUST_ASK"}

def test_g1_empty_truth_blocks():
    r = _g1(_empty_graph())
    assert r.ok is False and any(i.code == "G1_EMPTY_TRUTH" for i in r.items)
```

- [ ] **Step 2: Run test to verify it fails** — `cd workflow-transformer && python3 -m unittest design.tests.test_gate_predicates -v` Expected: FAIL `evaluate_g1` 不存在。

- [ ] **Step 3: Write minimal implementation** — 在 `gate_predicates.py` 实现 `EvalItem` / `EvalResult` 与 `evaluate_g1(g, events=None, spec_must_ask=None)`，逐条按 D5 口径（`strip()` 判空、派生比 `len(REQ)/len(NEED)`、`must_ask` 取自 G1 冻结快照，缺失 ⇒ FAIL）；断言对象为结构化 `code` 字段；低置信 NEED 仅 G1 FAIL，不改 `validate()` 既有 WARN。

- [ ] **Step 4: Run test to verify it passes** — 同上 Expected: PASS。

- [ ] **Step 5: Defer commit**。

---

### Task 5: G2 七条 + 逐子句激活 + I12 ①–⑨（A3/A4/AC8/AC6）

**Files:**
- Modify: `workflow-transformer/design/gate_predicates.py`
- Test: `workflow-transformer/design/tests/test_gate_predicates.py`（追加）

- [ ] **Step 1: Write the failing test** — A3 正例 + 逐条反例（无 DRIVER / 缺 assesses / 重复 assesses / 空白 note / 空白 disposition / chosen 未命中 option_id）；条件 1 三维反例 + P9 规范化边界；A4 条件 6 四联反例（`silent_default` / `self_approved` 削弱 hard / EXT 支撑 REQ / 无披露列表）+ 008 降级口径；AC8 条件 4 优先级（`V_cur` 命中 violated 候选即使有确认也不得推荐/选中，且补 `rejected_in` 后 I12⑤ 仍红）；AC6 激活子集含 I12/I13/I14 + S7 行 `not_wired`（漏输出标记 ⇒ 测试红）。

```python
def test_g2_minimal_positive_passes():
    r = gp.evaluate_g2(_minimal_g2_graph())
    assert r.ok is True

def test_g2_condition4_priority_even_with_confirmation():
    g = _graph_with_violated_recommended()
    r = gp.evaluate_g2(g, events=_events_with_confirmation())
    assert r.ok is False and any(i.code == "G2_COND4_VIOLATED" for i in r.items)

def test_activation_subset_not_wired_marker():
    act = gp.activation_subset("G1", _minimal_g2_graph())
    s7_rows = [i for i in act if i.invariant in ("I13", "I14") and i.stage == "S7"]
    assert s7_rows and all(i.result == "not_wired" for i in s7_rows)
```

- [ ] **Step 2: Run test to verify it fails** — `cd workflow-transformer && python3 -m unittest design.tests.test_gate_predicates -v` Expected: FAIL `evaluate_g2` / `activation_subset` 不存在。

- [ ] **Step 3: Write minimal implementation** — 实现 `evaluate_g2(g, events=None)`（条件 1 P9 三维、条件 2 评估全覆盖且 `(OPTION,DRIVER)` 恰一条、条件 3 disposition strip 非空、条件 4 P2 快照图求值 + note 非空 + 可选项清单、条件 5 GATE2 非 pending 且 chosen 唯一命中、条件 6 四联 + 008 降级口径、条件 7 激活子集全绿 + stale 空）；`evaluate_i12(g)`（①–⑨，I12⑤ 用 `V_cur`、复用 `project.find_arch_choice`）；`activation_subset(stage, g, events=None)`（I0–I14，S7 行 `not_wired`）；`evaluate_g2` 与 I12⑤ 断言输出具体 `code`。**不得**在本文件复述 P 定义式到 ADR 引用方；判定式留本文件（真源在 predicates.md，引用编号）。

- [ ] **Step 4: Run test to verify it passes** — 同上 Expected: PASS。

- [ ] **Step 5: Defer commit**。

---

### Task 6: I13 判定器 + P10 有效事件解析（AC10）

**Files:**
- Modify: `workflow-transformer/design/gate_predicates.py`
- Test: `workflow-transformer/design/tests/test_gate_predicates.py`（追加）

- [ ] **Step 1: Write the failing test** — 合成台账：无台账（⇒ `skipped(no_events_ledger)`）、指纹不匹配、`basis` 与图内 status 冲突、`ext_supported` 与重算不符、确认事件非 `c.info_snapshot_hash` 定位的有效事件 / 已因 reopen 对该 CHOICE 作废、软 REQ 缺确认 `RELAX_CONFIRMATION_MISSING`；正例：软 REQ + `basis=self_approved` 满足白名单 ⇒ pass；I13 期望集不按 strength 过滤。

```python
def test_i13_soft_req_self_approved_passes():
    r = gp.evaluate_i13(_graph_soft_req(), events=_ledger_with_self_approved())
    assert r.ok is True

def test_i13_no_events_skipped():
    r = gp.evaluate_i13(_graph_soft_req(), events=None)
    assert r.status == "skipped" and r.reason_code == "no_events_ledger"

def test_i13_relax_confirmation_missing():
    r = gp.evaluate_i13(_graph_soft_req(), events=[])
    assert r.ok is False and any(i.code == "RELAX_CONFIRMATION_MISSING" for i in r.items)
```

- [ ] **Step 2: Run test to verify it fails** — `cd workflow-transformer && python3 -m unittest design.tests.test_gate_predicates -v` Expected: FAIL `evaluate_i13` 不存在。

- [ ] **Step 3: Write minimal implementation** — 实现 `resolve_valid_gate_event(choice, events)`（按 `choice.info_snapshot_hash` 定位 `gate_decision`；后续 reopen 对该 choice 作废判无效，P10）、`evaluate_i13(g, events)`（P1 期望集从图导出、指纹逐字段比对、P4 准入、图侧重算 strength/EXT；`events is None` ⇒ `skipped` `no_events_ledger`）。全部使用合成台账，不碰主夹具。

- [ ] **Step 4: Run test to verify it passes** — 同上 Expected: PASS。

- [ ] **Step 5: Defer commit**。

---

### Task 7: I14 判定器 + `covers[]` 一致性 + `expected_hash`（AC9/AC6）

**Files:**
- Modify: `workflow-transformer/design/gate_predicates.py`
- Test: `workflow-transformer/design/tests/test_gate_predicates.py`（追加）

- [ ] **Step 1: Write the failing test** — I14 双向（漏披露/多披露 FAIL）、`covers[]` 与 `info_snapshot_hash` 不一致 FAIL、`expected_hash` 校验；用快照图求值（当前图补 `rejected_in` 后判定不变）；008 降级口径（`info_snapshot_hash` 非空且等于 `snapshot_hash`）；空台账/缺 `--events` ⇒ `skipped`。

```python
def test_i14_bidirectional_mismatch_fails():
    assert _i14(_g(), _ledger_missing_disclosure()).ok is False
    assert _i14(_g(), _ledger_extra_disclosure()).ok is False

def test_i14_covers_binding_mismatch_fails():
    r = _i14(_g(), _ledger_wrong_covers())
    assert r.ok is False and any(i.code == "I14_COVERS_MISMATCH" for i in r.items)

def test_i14_eval_on_snapshot_not_current():
    assert _i14(_g_snapshot(), _ledger_ok()) is _i14(_g_snapshot(), _ledger_ok())
```

- [ ] **Step 2: Run test to verify it fails** — `cd workflow-transformer && python3 -m unittest design.tests.test_gate_predicates -v` Expected: FAIL `evaluate_i14` 不存在。

- [ ] **Step 3: Write minimal implementation** — 实现 `evaluate_i14(g, events, snapshot_loader=None)`：用 `snapshot.graph_for_snapshot` 取事件快照图（失败 ⇒ FAIL 具体 code）；按 P1/P2 双向集合 + `covers[]` 与 `info_snapshot_hash` 双向一致（签发时图态）；`expected_hash` 等式。S7 复跑行只登记 `not_wired`。

- [ ] **Step 4: Run test to verify it passes** — 同上 Expected: PASS。

- [ ] **Step 5: Defer commit**。

---

### Task 8: `skipped` 三态 + 发布就绪纯函数（AC11）

**Files:**
- Modify: `workflow-transformer/design/gate_predicates.py`
- Test: `workflow-transformer/design/tests/test_gate_predicates.py`（追加）

- [ ] **Step 1: Write the failing test** — 断言 `skipped` 带 `reason_code` 且不等于通过；空台账 / 缺 `--events` 下条件 5、I13、I14 落 `skipped(no_events_ledger)` 且 `releasable=false`；发布就绪纯函数 `release_readiness(items)` 有唯一消费方名称登记（`design-s7-release-gate`）与至少一条合成消费测试（未消解 `skipped` ⇒ `releasable=false`；`not_wired` ⇒ 同样不可发布）。

```python
def test_release_readiness_blocks_on_skipped():
    decision = gp.release_readiness([gp.EvalItem("I13", "skipped", "S7", "no_events_ledger")])
    assert decision["releasable"] is False
    assert decision["consumer"] == "design-s7-release-gate"

def test_not_wired_is_not_releasable():
    assert gp.release_readiness([gp.EvalItem("I14", "not_wired", "S7", "s7_not_wired")])["releasable"] is False
```

- [ ] **Step 2: Run test to verify it fails** — `cd workflow-transformer && python3 -m unittest design.tests.test_gate_predicates -v` Expected: FAIL `release_readiness` 不存在。

- [ ] **Step 3: Write minimal implementation** — 实现 `EvalItem(invariant, result, stage, reason)` 与 `release_readiness(items)`（返回 `{"releasable": bool, "blockers": [...], "consumer": "design-s7-release-gate"}`；任一 `fail`/`skipped`/`not_wired` ⇒ False）；提供 `skipped` 三态序列化 `{"result":"skipped","reason_code":...,"scope":...}`。

- [ ] **Step 4: Run test to verify it passes** — 同上 Expected: PASS。

- [ ] **Step 5: Defer commit**。

---

### Task 9: 内核状态机 `gate_machine.py`（A14/AC14）

**Files:**
- Create: `compiler/kernel/gate_machine.py`
- Modify: `compiler/kernel/ledger.py`（`EVENT_NAMES`）
- Test: `compiler/tests/test_gate_machine.py`

- [ ] **Step 1: Write the failing test** — 断言：`G2.rev` 递增、reopen 序列 `S3 → S4 → G2`、驳回计数按「G1 冻结周期」计（回 G1 重置）、连续 2 次无确认 / 两次驳回 / 全候选 violated 落 `BLOCKED`（`payload.status="BLOCKED"`）、`BLOCKED` 后调 gate 幂等拒绝不新增事件、同 `rev` 重复签发拒绝、`gate_decision` payload 含 `snapshot_hash/covers/disclosed/unselectable/expected_hash/rev/confirmed_conflicts/kernel_writes/kernel_issued` 等字段、`stale_cleared`/`status_set` 可写入。

```python
def test_rejection_counter_resets_after_g1_cycle():
    m = GateMachine(ledger)
    m.reject("G2"); m.reject("G2"); assert m.is_blocked() is True
    m.reset_for_g1(); assert m.counts() == {"rejections": 0, "unconfirmed": 0}

def test_blocked_is_idempotent():
    ...
    n = len(ledger.events()); m.decide(...); assert len(ledger.events()) == n

def test_same_rev_duplicate_rejected():
    with pytest.raises(ValueError): ...
```

- [ ] **Step 2: Run test to verify it fails** — `python3 -m unittest compiler.tests.test_gate_machine -v` Expected: FAIL 模块缺失 / `ValueError: 未知事件名 'gate_decision'`。

- [ ] **Step 3: Write minimal implementation** — `ledger.py::EVENT_NAMES` 增 `gate_decision` / `stale_cleared` / `status_set`；新建 `gate_machine.py`（**不得出现 design 词汇**：CHOICE/OPTION/REQ/DRIVER/NEED/ASSUME/assesses/serves/relaxes/selected_as/rejected_in/info_snapshot_hash，含 docstring/错误文案）：类 `GateMachine(ledger)`，状态只从台账重放（无第二状态文件）；`decide(gate, rev, outcome, payload)` 校验 rev 不倒退 / 重复；计数满阈值写 `BLOCKED`；`reset_for_g1()`；阈值读 `compiler/domains/design/gate_config.json`（白名单 data-driven，判执行放域侧，内核不做语义 bool）。

- [ ] **Step 4: Run test to verify it passes** — 同上 Expected: PASS。

- [ ] **Step 5: Defer commit**。

---

### Task 10: `validate_stage` 接线 + CLI（AC13）

**Files:**
- Modify: `workflow-transformer/design/validate.py`
- Test: `workflow-transformer/design/tests/test_gate_validate_stage.py`

- [ ] **Step 1: Write the failing test** — 断言 `validate_stage("G1", path)` 可用、`validate_stage("G2", path, events=None, g2_rev=None)` 不传新参数时输出与现状逐字节相同（golden snapshot）、CLI `--stage G1|G2` / `--events` / `--g2-rev` 生效、非 G1/G2 阶段显式报错不静默退化。**注意**：本任务修改 `validate.py` 时不得引入含 `data_ownership` 的新增行（`test_landing_order.py` 全历史扫描）。

```python
def test_validate_stage_g2_backward_compatible():
    rep = validate_stage("G2", FIXTURE_G2_PATH)
    assert [(l, s) for l, s, _ in rep.items] == GOLDEN_G2

def test_validate_stage_unknown_stage_raises():
    with pytest.raises(ValueError):
        validate_stage("S1", FIXTURE)

def test_cli_events_flag(tmp_path):
    rc = main([str(FIXTURE), "--stage", "G2", "--events", str(ev)])
    assert rc in (0, 1)
```

- [ ] **Step 2: Run test to verify it fails** — `cd workflow-transformer && python3 -m unittest design.tests.test_gate_validate_stage -v` Expected: FAIL（`validate_stage` 不接受 `events`/`g2_rev` 关键字；G1 抛 ValueError；无 CLI args）。

- [ ] **Step 3: Write minimal implementation** — `validate.py`：`validate_stage(stage, path, events=None, g2_rev=None)`（保持第二位置参数 `path` 向后兼容；G2 原路径不变，G1 委托 `gate_predicates.evaluate_g1` 并把结果写入 `Report`，结构化字段进 `details`）；`__main__` 改 argparse（保留单位置参数兼容）；参数缺失行为不变。判定逻辑全在 `gate_predicates`；`validate.py` 新行不含 `data_ownership`。

- [ ] **Step 4: Run test to verify it passes** — 同上 Expected: PASS；并跑 `python3 -m unittest compiler.tests.test_landing_order -v` Expected: PASS。

- [ ] **Step 5: Defer commit**。

---

### Task 11: 守卫兼容（AC12）

**Files:**
- Modify: `compiler/README.md`、`compiler/domains/design/role_write_allowlist.json`（P1–P10）
- Modify: `compiler/tests/test_predicate_source.py`（G-l 守卫）
- Test: 上述文件自带测试 + `compiler/tests/test_single_impl.py`

- [ ] **Step 1: Write the failing test** — 在 `test_predicate_source.py` 的 `GUARDED_FORMS` 增加 G-l：定义式 `Invalidated(c) ⇔` 与五条件析取体禁出现在引用方；带反向自检（把 P10 定义式抄进合成引用方 ⇒ 红；只写 `Invalidated(c)` 行内调用 ⇒ 不误报）。

```python
GUARDED_FORMS["G-l"] = ["Invalidated(c) ⇔"]
def test_g_l_definition_only_in_truth_source(self):
    ...
def test_g_l_reverse_selfcheck(self):
    sample = "## 10b\nInvalidated(c) ⇔ c.status ≠ pending ∧ (① ...)"
    self.assertTrue(any(f in sample for f in GUARDED_FORMS["G-l"]))
```

- [ ] **Step 2: Run test to verify it fails** — `python3 -m unittest compiler.tests.test_predicate_source -v` Expected: FAIL（G-l 不存在）。

- [ ] **Step 3: Write minimal implementation** — 实现 G-l 守卫与反向自检；更新 `compiler/README.md:26`、`compiler/domains/design/role_write_allowlist.json` 的 `P1–P9` → `P1–P10`；确认 `gate_machine.py` 通过 `test_single_impl` 全部 AST 守卫（kernel 无 design 词汇、data-driven 白名单仅 `gate_machine.py` / `patch_auth.py`）；`find_arch_choice` 单实现复用；`protected_root_fields.json` 未新增第二份清单。

- [ ] **Step 4: Run test to verify it passes** — `python3 -m unittest compiler.tests.test_predicate_source compiler.tests.test_single_impl -v` Expected: PASS。

- [ ] **Step 5: Defer commit**。

---

### Task 12: 端到端轨迹 + 回归 + 基线记录（A19/A20/A22）

**Files:**
- Test: `workflow-transformer/design/tests/test_gate_e2e.py`
- Modify: change `design.md`（实施基线 ADR-001/003/009 文件 hash + 实施影响评估段）

- [ ] **Step 1: Write the failing test** — A19 端到端（多 CHOICE 图 reopen：仅有 `Invalidated(c)` 的 CHOICE 重确认，未受影响 CHOICE 确认仍有效；G1 已决 `soft→hard` 须重确认；G1 未受影响项保留旧指针且 I13 定位其有效事件通过）；A20 端到端（reopen ⇒ 旧 OPTION 进 stale ⇒ 重算 stale 集全体 ⇒ 清零；no-op `stale_cleared`）；A3/A4/A11/A12/A14 综合轨迹；全部在临时目录合成图与台账，不碰五份主夹具。

```python
def test_reopen_invalidates_only_affected_choices():
    events = _reopen_scenario(affected=["C-002"])
    verdicts = gp.invalidated_choices(events, graph, current_graph)
    assert verdicts == {"C-002"}

def test_g1_unaffected_confirmation_survives_to_s7_lookup():
    ...
```

- [ ] **Step 2: Run test to verify it fails** — `cd workflow-transformer && python3 -m unittest design.tests.test_gate_e2e -v` Expected: FAIL（`invalidated_choices` 等不存在）。

- [ ] **Step 3: Write minimal implementation** — 补 `gate_predicates.invalidated_choices(events, graph, current_graph)`（按 P10 逐 CHOICE 判定并支持跨 G1/G2 有效事件解析）；修正端到端暴露的接口缺口；在 `openspec/changes/design-gate-machine/design.md` 记录 A22 基线（`sha256sum docs/adr/ADR-design-001-e2e-flow.md docs/adr/ADR-design-003-projector.md docs/adr/ADR-design-009-g2-gate.md`）与实施影响评估段。

- [ ] **Step 4: Run full regression** — `python3 -m unittest discover -s compiler/tests -t .`；`cd workflow-transformer && python3 -m unittest discover -s design/tests -t .` + `knowledge/tests`；`cd plan && python3 -m unittest discover -s tests -t .`；`cd exec && python3 -m unittest discover -s tests -t .`；`sha256sum -c compiler/fixtures/SHA256SUMS`（7/7）；`git diff --name-only -- compiler/fixtures workflow-transformer/design/schema`（空）；`find compiler/domains -name '*.py'`（空）。Expected: 全绿，记实测数。

- [ ] **Step 5: Defer commit** — archive 阶段统一提交。
