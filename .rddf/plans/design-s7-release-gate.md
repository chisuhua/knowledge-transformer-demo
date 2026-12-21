# design-s7-release-gate Implementation Plan

> **For agentic workers:** Implement this plan task-by-task, following the TDD 5-step structure below. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 `design-gate-machine` 的判定器接到 S7 终态发布门：`validate_stage("S7")` 真评估 + `release_gate` 阻断 + `check_e2e` 发布链 + D31 信封 `g2_rev` 强制。

**Architecture:** 判定仍只在 `validate._run` / `gate_predicates`（不复制）；发布门 `release_gate.py` 是 `release_readiness()` 唯一调用点；`validate_stage("S7")` 组合全量 Report + 激活子集 + 发布门；`check_e2e.py` 只做 CLI 接线；`envelope_guard.py` 是 D31 域侧纯校验，`harness.py` 唯一真实提交通路接线。

**Tech Stack:** Python 3 标准库 `unittest`；无新依赖；不引入新持久化格式。

---

## File Structure

### Production Code

| File | Responsibility |
|---|---|
| `workflow-transformer/design/gate_predicates.py` | `activation_subset` S7 行真实评估；`evaluate_i12/13/14` 结果映射 |
| `workflow-transformer/design/release_gate.py` | 新建：S7 发布门，`release_readiness()` 唯一调用点 |
| `workflow-transformer/design/validate.py` | `validate_stage("S7")`、事件告警透传、CLI、`rep.release_gate` |
| `workflow-transformer/design/check_e2e.py` | 新建：发布链接线 CLI（exit 0/1/2） |
| `workflow-transformer/design/envelope_guard.py` | 新建：D31 封闭并集信封校验 + `current_g2_rev` |
| `workflow-transformer/design/failure_codes.py` | `SECTION_CODES` 增 `"S7": "S7_RELEASE_GATE"` |
| `examples/design-e2e/harness.py` | 剥离模型自报 `g2_rev`；`_run_phase` 组信封并调校验；`EnvelopeAdmissionError` 不回喂 K3 |

### Tests

| File | Responsibility |
|---|---|
| `workflow-transformer/design/tests/test_s7_activation.py` | 新建：S7 激活子集真评估（AC1/AC2/AC3/AC9） |
| `workflow-transformer/design/tests/test_gate_predicates.py` | 更新 `test_activation_subset_not_wired_marker`（AC7） |
| `workflow-transformer/design/tests/test_gate_validate_stage.py` | S7 支持 + `rep.items` 不变（AC1/AC7） |
| `workflow-transformer/design/tests/test_release_gate.py` | 新建：发布门端到端 + 单消费方 + skipped 阻断（AC4/AC3/AC9） |
| `workflow-transformer/design/tests/test_check_e2e.py` | 新建：CLI 契约（AC6/AC10） |
| `workflow-transformer/design/tests/test_envelope_guard.py` | 新建：D31 正反例（AC5） |
| `compiler/tests/test_design_example_harness.py` | 新增 harness 接线与剥离/错误分流测试（AC5） |

---

### Task 1: `gate_predicates.activation_subset` 的 S7 行真评估

**Files:**
- Modify: `workflow-transformer/design/gate_predicates.py`
- Test: `workflow-transformer/design/tests/test_s7_activation.py`
- Modify: `workflow-transformer/design/tests/test_gate_predicates.py`

- [ ] **Step 1: Write the failing test**

`workflow-transformer/design/tests/test_s7_activation.py`：

```python
import pathlib, sys, unittest
DESIGN = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN))
import gate_predicates as gp

class _FakeReport:
    def __init__(self, items): self.items = items

def _s7_graph():
    # 最小图：只用 activation_subset 的结构（I12 走 evaluate_i12）
    return {"nodes": [], "edges": []}

class S7ActivationTest(unittest.TestCase):
    def test_s7_requires_report(self):
        with self.assertRaises(ValueError):
            gp.activation_subset("S7", _s7_graph(), None)

    def test_s7_report_fail_becomes_activation_fail(self):
        rep = _FakeReport([("FAIL", "I2 依据性", "x")])
        rows = gp.activation_subset("S7", {"nodes": [], "edges": []}, None, report=rep)
        i2 = [r for r in rows if r.invariant == "I2"][0]
        self.assertEqual("fail", i2.result)
        self.assertEqual("S7", i2.stage)

    def test_g1_activation_s7_rows_are_real_not_not_wired(self):
        g = {"nodes": [{"id": "V-001", "type": "VOICE"}], "edges": []}
        rows = gp.activation_subset("G1", g, None)
        s7 = [r for r in rows if r.invariant in ("I13", "I14") and r.stage == "S7"]
        self.assertTrue(s7)
        self.assertTrue(all(r.result == "skipped" for r in s7))
        self.assertTrue(all(r.reason == "no_events_ledger" for r in s7))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p 'test_s7_activation.py' -v`
Expected: FAIL（`activation_subset` 不接受 `report` 关键字 ⇒ TypeError；G1 S7 行仍 `not_wired`）

- [ ] **Step 3: Write minimal implementation**

`gate_predicates.py` 中：

```python
def _report_inv_failed(report, inv: str) -> bool | None:
    """从 validate.Report 的 items 推导不变量结果；有 FAIL ⇒ True，否则 False。"""
    for lvl, section, _msg in getattr(report, "items", []):
        tok = section.split()[0] if section else ""
        if lvl == "FAIL" and tok == inv:
            return True
    return False


def _report_structural_failed(report) -> bool:
    structural = {"Schema", "引用完整性", "端点类型", "原话保真"}
    return any(lvl == "FAIL" and section in structural
               for lvl, section, _msg in getattr(report, "items", []))


def _eval_result_of(ev_res):
    """EvalResult → (result, reason, code)。skipped 优先；fail 次之。"""
    if ev_res.status == "skipped":
        return "skipped", ev_res.reason_code or "skipped", ev_res.reason_code or ""
    if not ev_res.ok:
        fail_item = next((i for i in ev_res.items if i.result == "fail"), None)
        if fail_item:
            return "fail", fail_item.reason or fail_item.code, fail_item.code
        return "fail", "fail", ""
    return "pass", ev_res.reason_code or "evaluated", ""


def activation_subset(stage: str, graph: dict, events: list | None = None,
                      report=None) -> list:
    table = _ACTIVATION.get(stage) or {}
    if stage == "S7":
        if report is None:
            raise ValueError("activation_subset('S7'): 需要 validate.Report（fail-closed）")
    rows = []
    i12_res = evaluate_i12(graph)
    i13_res = evaluate_i13(graph, events)
    i14_res = evaluate_i14(graph, events)

    def real_row(inv: str, act_stage: str) -> EvalItem:
        if inv == "I12":
            res, reason, code = _eval_result_of(i12_res)
            return EvalItem(inv, res, act_stage, reason, code)
        if inv == "I13":
            res, reason, code = _eval_result_of(i13_res)
            return EvalItem(inv, res, "S7", reason, code)
        if inv == "I14":
            res, reason, code = _eval_result_of(i14_res)
            return EvalItem(inv, res, "S7" if act_stage == "S7" else act_stage, reason, code)
        raise KeyError(inv)

    if stage == "S7":
        if _report_structural_failed(report):
            return [EvalItem("S7", "fail", "S7", "structural_fail", "S7_STRUCTURAL_FAIL")]
        for inv, act_stage in table.items():
            if inv in ("I12", "I13", "I14"):
                rows.append(real_row(inv, act_stage))
                continue
            if inv.startswith("I") and inv[1:].isdigit() and 0 <= int(inv[1:]) <= 11:
                failed = _report_inv_failed(report, inv)
                rows.append(EvalItem(inv, "fail" if failed else "pass", act_stage,
                                     "validate_report", ""))
                continue
            rows.append(EvalItem(inv, "pass", act_stage, "validate_stage", ""))
        return rows

    for inv, act_stage in table.items():
        if inv in ("I13", "I14") and act_stage == "S7":
            rows.append(real_row(inv, "S7"))
            continue
        if inv == "I12":
            rows.append(real_row(inv, act_stage))
            continue
        if inv == "I14" and act_stage == "G2":
            rows.append(real_row(inv, "G2"))
            continue
        rows.append(EvalItem(inv, "pass", act_stage, "validate_stage", ""))
    if stage in ("G1", "G2"):
        for inv in ("I13", "I14"):
            if not any(r.invariant == inv and r.stage == "S7" for r in rows):
                rows.append(real_row(inv, "S7"))
    return rows
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p 'test_s7_activation.py' -v`
Expected: PASS

- [ ] **Step 5: Update existing assertion & defer commit**

在 `test_gate_predicates.py` 把 `test_activation_subset_not_wired_marker` 改为 `test_activation_subset_s7_rows_real`（断言 `skipped` + `reason=="no_events_ledger"`，不再断言 `not_wired`）。
按仓库约定，execute 阶段不逐任务 commit；所有变更在 archive 阶段统一提交（`COMMIT_IN_EXECUTE` 未设）。

---

### Task 2: `release_gate.py`（唯一消费方）

**Files:**
- Create: `workflow-transformer/design/release_gate.py`
- Test: `workflow-transformer/design/tests/test_release_gate.py`

- [ ] **Step 1: Write the failing test**

```python
import ast, pathlib, sys, unittest
DESIGN = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN))
import release_gate as rg
import gate_predicates as gp

class ReleaseGateTest(unittest.TestCase):
    def test_release_readiness_single_consumer(self):
        # 非测试源码里只有 release_gate.py 调用 release_readiness(
        callers = []
        for p in sorted(DESIGN.glob("*.py")):
            if p.name == "gate_predicates.py":
                continue
            tree = ast.parse(p.read_text(encoding="utf-8"))
            for n in ast.walk(tree):
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) \
                        and n.func.attr == "release_readiness":
                    callers.append(p.name)
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) \
                        and n.func.id == "release_readiness":
                    callers.append(p.name)
        self.assertEqual(["release_gate.py"], sorted(set(callers)))

    def test_release_gate_blocks_on_skipped_and_passes_on_pass(self):
        fake_rows = [gp.EvalItem("I13", "skipped", "S7", "no_events_ledger")]
        G = {"nodes": [], "edges": []}
        # 空图 ⇒ I12 skipped(NO_ARCH_CHOICE) ⇒ 阻断
        d = rg.release_gate(G, None, report=type("R", (), {"items": []})())
        self.assertFalse(d["releasable"])
        self.assertEqual("design-s7-release-gate", d["consumer"])
        self.assertTrue(any(b["result"] in ("skipped", "fail") for b in d["blockers"]))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p 'test_release_gate.py' -v`
Expected: FAIL（`release_gate` 模块不存在）

- [ ] **Step 3: Write minimal implementation**

`release_gate.py`：

```python
"""S7 发布门：S7 激活子集 → release_readiness（唯一调用点）。"""
from __future__ import annotations

import gate_predicates


def release_gate(graph, events=None, report=None):
    items = gate_predicates.activation_subset("S7", graph, events, report=report)
    ready = gate_predicates.release_readiness(items)
    return {
        "releasable": ready["releasable"],
        "blockers": ready["blockers"],
        "consumer": ready["consumer"],
        "activation_subset": [i.to_dict() for i in items],
    }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p 'test_release_gate.py' -v`
Expected: PASS

- [ ] **Step 5: Defer commit**（同 Task 1）

---

### Task 3: `validate_stage("S7")` + 告警透传 + `Report.release_gate` + CLI

**Files:**
- Modify: `workflow-transformer/design/validate.py`
- Modify: `workflow-transformer/design/failure_codes.py`
- Test: `workflow-transformer/design/tests/test_gate_validate_stage.py`

- [ ] **Step 1: Write the failing test**

在 `test_gate_validate_stage.py` 追加：

```python
    def test_s7_runs_full_invariants_and_skips_on_missing_events(self):
        rep = validate.validate_stage("S7", _s7_graph_path())  # 构造合法全量图（见下）
        secs = {sec for lvl, sec, _ in rep.items}
        # I2/I7/I8 来自全量 _run（S7 不得误套 G2_CLOSED/G2_PARTIAL）
        self.assertIn("I2 依据性", secs)
        self.assertTrue(any(i["invariant"] == "I13" and i["result"] == "skipped"
                            for i in rep.activation_subset))
        self.assertFalse(rep.release_gate["releasable"])
        self.assertGreater(rep.count("FAIL"), 0)

    def test_s7_cli_without_events_exits_nonzero(self):
        rc = validate.main([_s7_graph_path(), "--stage", "S7"])
        self.assertEqual(1, rc)

    def test_s7_events_corrupt_raises_snapshot_error(self):
        import tempfile, snapshot as snap
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
            f.write('{"event":"patch_applied"}\nnot-json\n{"event":"x"}\n')
            p = f.name
        with self.assertRaises(snap.SnapshotError) as cm:
            validate.validate_stage("S7", _s7_graph_path(), events=p)
        self.assertEqual("EVENTS_CORRUPT", cm.exception.code)
```

（`_s7_graph_path()` 用 `workflow-transformer/design/sample/graph.json` 拷贝到 tmp 或合成图；沿用现有 `G2_FIXTURE`。）

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p 'test_gate_validate_stage.py' -v`
Expected: FAIL（`stage 'S7'` 抛 `ValueError`）

- [ ] **Step 3: Write minimal implementation**

- `failure_codes.py`：`SECTION_CODES` 增 `"S7": "S7_RELEASE_GATE"`。
- `validate.py`：
  - `_load_events_arg(events)` 返回 `(rows, warnings)`（路径分支 `rows, warnings = _snap.parse_events_truncated(events)`；`None` ⇒ `(None, [])`；list ⇒ `(list(events), [])`）。
  - `validate_stage` 接受 `"S7"`：
    ```python
    if stage not in ("G1", "G2", "S7"):
        raise ValueError(f"validate_stage: 阶段 {stage!r} 不在本 change 支持范围（仅 'G1'/'G2'/'S7'）")
    rows, warnings = _load_events_arg(events)
    if stage == "S7":
        import release_gate as rg
        rep = _run(path, stage=None)          # 全量 I0–I11（不走 G2_CLOSED/G2_PARTIAL）
        with open(path, encoding="utf-8") as f:
            g = json.load(f)
        for w in warnings:
            rep.warn("S7", w)
        schema_failed = any(lvl == "FAIL" and sec == "Schema" for lvl, sec, _ in rep.items)
        if not schema_failed:
            import gate_predicates as gp
            for inv, res in (("I12", gp.evaluate_i12(g)),
                             ("I13", gp.evaluate_i13(g, rows)),
                             ("I14", gp.evaluate_i14(g, rows))):
                if res.status == "skipped":
                    rep.fail(inv, f"{res.reason_code}: skipped", target=inv, code=res.reason_code)
                else:
                    for it in res.items:
                        if it.result == "fail":
                            rep.fail(inv, f"{it.code}: {it.reason}", target=inv, code=it.code)
                    if res.ok:
                        rep.ok(inv, res.reason_code or "ok")
        gate = rg.release_gate(g, rows, report=rep)
        rep.activation_subset = gate["activation_subset"]
        rep.release_gate = {k: gate[k] for k in ("releasable", "blockers", "consumer")}
        return rep
    ```
  - G1/G2 分支沿用 `rows`（原 `_load_events_arg` 返回值 → 现 tuple）。
  - `main()`：`rc = render(rep, target)`；若 `stage == "S7"` 且 `not rep.release_gate["releasable"]` ⇒ 返回 1；其余 `1 if rc else 0`。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p 'test_gate_validate_stage.py' -v`
Expected: PASS

- [ ] **Step 5: Defer commit**（同 Task 1）

---

### Task 4: `check_e2e.py` 发布链接线

**Files:**
- Create: `workflow-transformer/design/check_e2e.py`
- Test: `workflow-transformer/design/tests/test_check_e2e.py`

- [ ] **Step 1: Write the failing test**

```python
import pathlib, subprocess, sys, tempfile, unittest
DESIGN = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = DESIGN / "check_e2e.py"

class CheckE2ETest(unittest.TestCase):
    def _run(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *args],
                              capture_output=True, text=True)

    def test_missing_graph_exit_2(self):
        r = self._run()
        self.assertEqual(2, r.returncode)

    def test_missing_events_file_exit_2(self):
        r = self._run(str(DESIGN / "sample" / "graph.json"), "--events", "/no/such/file")
        self.assertEqual(2, r.returncode)

    def test_no_events_blocks_exit_1(self):
        r = self._run(str(DESIGN / "sample" / "graph.json"))
        self.assertEqual(1, r.returncode)
        self.assertIn("BLOCK", r.stdout)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p 'test_check_e2e.py' -v`
Expected: FAIL（脚本不存在）

- [ ] **Step 3: Write minimal implementation**

`check_e2e.py`：

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S7 发布链接线：graph + events → S7 发布门 → 退出码 0/1/2。"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import validate  # noqa: E402


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    graph = None
    events = None
    it = iter(argv)
    for arg in it:
        if arg == "--events":
            events = next(it, None)
        elif graph is None and not arg.startswith("-"):
            graph = arg
        else:
            print("usage: check_e2e.py <graph.json> [--events <path>]", file=sys.stderr)
            return 2
    if not graph:
        print("usage: check_e2e.py <graph.json> [--events <path>]", file=sys.stderr)
        return 2
    print("=== check_e2e · S7 发布门 ===")
    try:
        rep = validate.validate_stage("S7", graph, events=events)
    except FileNotFoundError as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    except json.JSONDecodeError as exc:
        print(f"input error (bad JSON): {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # SnapshotError(EVENTS_CORRUPT) 等
        if getattr(exc, "code", "") in ("EVENTS_CORRUPT",) or exc.__class__.__name__ == "SnapshotError":
            print(f"ledger error: {exc}", file=sys.stderr)
            return 2
        raise
    gate = rep.release_gate
    for b in gate["blockers"]:
        print(f"  [BLOCK] {b.get('invariant')} result={b.get('result')} code={b.get('code','')}")
    snapshot_err = any(str(b.get("code", "")).startswith("SNAPSHOT_") for b in gate["blockers"])
    print("结果: " + ("可发布" if gate["releasable"] else "不可发布"))
    if snapshot_err:
        return 2
    return 0 if gate["releasable"] else 1


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p 'test_check_e2e.py' -v`
Expected: PASS

- [ ] **Step 5: Defer commit**（同 Task 1）

---

### Task 5: `envelope_guard.py`（D31）

**Files:**
- Create: `workflow-transformer/design/envelope_guard.py`
- Test: `workflow-transformer/design/tests/test_envelope_guard.py`

- [ ] **Step 1: Write the failing test**

```python
import pathlib, sys, unittest
DESIGN = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN))
import envelope_guard as eg

BASE = {k: "x" for k in eg.BASE_FIELDS}

def _env(**kw):
    e = dict(BASE); e["ops"] = []; e.update(kw); return e

def _relaxes_op():
    return {"op": "add_edge", "edge": {"from": "A-001", "to": "R-001", "type": "relaxes"}}

class EnvelopeGuardTest(unittest.TestCase):
    def test_base_12_no_relaxes_passes(self):
        eg.validate_envelope(_env(), [], None)

    def test_unknown_key_rejected(self):
        with self.assertRaises(eg.EnvelopeViolation) as cm:
            eg.validate_envelope(_env(extra_key=1), [], None)
        self.assertEqual("ENVELOPE_UNKNOWN_KEY", cm.exception.code)

    def test_missing_base_field_rejected(self):
        e = _env(); del e["run_id"]
        with self.assertRaises(eg.EnvelopeViolation) as cm:
            eg.validate_envelope(e, [], None)
        self.assertEqual("ENVELOPE_MISSING_BASE_FIELD", cm.exception.code)

    def test_relaxes_requires_positive_int_matching_current(self):
        ops = [_relaxes_op()]
        for bad in (None, True, 0, -1, "1", 1.0):
            e = _env(g2_rev=bad)
            with self.assertRaises(eg.EnvelopeViolation) as cm:
                eg.validate_envelope(e, ops, 2)
            self.assertIn(cm.exception.code, ("ENVELOPE_RELAXES_G2_REV_INVALID",
                                              "ENVELOPE_RELAXES_G2_REV_MISSING"))
        with self.assertRaises(eg.EnvelopeViolation) as cm:
            eg.validate_envelope(_env(g2_rev=1), ops, 2)
        self.assertEqual("ENVELOPE_RELAXES_G2_REV_MISMATCH", cm.exception.code)
        eg.validate_envelope(_env(g2_rev=2), ops, 2)

    def test_relaxes_without_g2_event_rejected(self):
        with self.assertRaises(eg.EnvelopeViolation) as cm:
            eg.validate_envelope(_env(g2_rev=1), [_relaxes_op()], None)
        self.assertEqual("ENVELOPE_G2_REV_NO_VALID_G2_EVENT", cm.exception.code)

    def test_no_relaxes_with_g2_rev_forbidden(self):
        with self.assertRaises(eg.EnvelopeViolation) as cm:
            eg.validate_envelope(_env(g2_rev=1), [], 1)
        self.assertEqual("ENVELOPE_G2_REV_FORBIDDEN", cm.exception.code)

    def test_current_g2_rev_reads_last_g2_rev_and_ignores_others(self):
        rows = [{"event": "gate_decision", "payload": {"gate": "G2", "rev": 1}},
                {"event": "gate_decision", "payload": {"gate": "G1", "rev": 9}},
                {"event": "gate_decision", "payload": {"gate": "G2", "rev": 3}}]
        self.assertEqual(3, eg.current_g2_rev(rows))
        self.assertIsNone(eg.current_g2_rev([]))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p 'test_envelope_guard.py' -v`
Expected: FAIL（模块不存在）

- [ ] **Step 3: Write minimal implementation**

`envelope_guard.py`（BASE_FIELDS 12 项；`validate_envelope` 按 design.md §5 的检查顺序与错误码；`current_g2_rev(events)` 读 list 或 path）。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p 'test_envelope_guard.py' -v`
Expected: PASS

- [ ] **Step 5: Defer commit**（同 Task 1）

---

### Task 6: `examples/design-e2e/harness.py` 接线（D31）

**Files:**
- Modify: `examples/design-e2e/harness.py`
- Test: `compiler/tests/test_design_example_harness.py`

- [ ] **Step 1: Write the failing test**

在 `test_design_example_harness.py` 增：

```python
    def test_parse_ops_strips_model_g2_rev(self):
        h = self.h
        ops = h.parse_ops('{"ops": [{"op": "add_node", "node": {"id": "N-001", "type": "NEED"}}], "g2_rev": 7}')
        self.assertEqual(1, len(ops))

    def test_enforce_envelope_rejects_relaxes_without_g2_event(self):
        h = self.h
        ctx = self._ctx(1)
        phase = h._phases()[0]
        rendered = type("R", (), {"context_hash": "sha256:c", "prompt_hash": "sha256:p"})()
        call = {"provider": "p", "model": "m", "raw_sha256": "sha256:r"}
        ops = [{"op": "add_edge", "edge": {"from": "A-001", "to": "R-001", "type": "relaxes"}}]
        with self.assertRaises(h.EnvelopeAdmissionError):
            h._enforce_envelope(ctx, phase, {"nodes": [], "edges": []}, rendered, call, ops, 1)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd compiler && python3 -m unittest tests.test_design_example_harness -v`
Expected: FAIL（`EnvelopeAdmissionError` / `_enforce_envelope` 不存在；`parse_ops` 仍未剥离）

- [ ] **Step 3: Write minimal implementation**

`harness.py`：
- `parse_ops`：`obj = extract_json(text)` 后，若 `isinstance(obj, dict) and "g2_rev" in obj` ⇒ 剥离（dict comprehension 去掉 `g2_rev`）。
- 增 `class EnvelopeAdmissionError(RuntimeError)`（`self.payload = payload`）；`_assemble_envelope(...)` 与 `_enforce_envelope(...)` 按 design.md §6 实现（import `envelope_guard`，`current_g2_rev` 读 `ctx.events_path` 行；`EnvelopeViolation` → 抛 `EnvelopeAdmissionError(exc.to_dict())`）。
- `_run_phase`：在 `ops = parse_ops(...)` 之后、`apply_ops(graph, ops)` 之前调 `_enforce_envelope(ctx, phase, graph, rendered, call, ops, attempt)`；并让 `EnvelopeAdmissionError` 不被通用 `except Exception` 吞掉（`except EnvelopeAdmissionError: raise` 放在前面）。

- [ ] **Step 4: Run test to verify it passes**

Run: `cd compiler && python3 -m unittest tests.test_design_example_harness -v`
Expected: PASS

- [ ] **Step 5: Defer commit**（同 Task 1）

---

### Task 7: 守卫兼容、回归与遗留清扫

**Files:**
- Test: `compiler/tests/test_single_impl.py`（无改动，仅验证）
- Test: `workflow-transformer/design/tests/test_s7_activation.py`（补 AC2/AC9 变异自检用例）

- [ ] **Step 1: Add empty-truth / mutation self-check test**

在 `test_s7_activation.py` 增 `test_empty_graph_not_all_pass_and_releasable_false`（最小合法 schema 空图 ⇒ I12 skipped ⇒ `releasable=false`）与 `test_mutation_self_check_i7_failure_blocks`（I7 失败图 `releasable=false`；把 I7 行改 pass 的差分列表 `releasable=true` ⇒ 证明门非空转）。

- [ ] **Step 2: Run targeted tests**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p 'test_s7_activation.py' -v`
Expected: PASS

- [ ] **Step 3: Run guards & regressions**

Run:
```
cd compiler && PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_single_impl tests.test_landing_order tests.test_predicate_source -v
python3 -m unittest discover -s compiler/tests
python3 -m unittest discover -s workflow-transformer/design/tests
python3 -m unittest discover -s workflow-transformer/knowledge/tests
python3 -m unittest discover -s workflow-transformer/plan/tests
python3 -m unittest discover -s workflow-transformer/exec/tests
sha256sum -c compiler/fixtures/SHA256SUMS
```
Expected: 全绿；`sha256sum -c` 7/7；`compiler/kernel/**`、`compiler/domains/**`、schema、五份主夹具、`docs/**` 零 diff。

- [ ] **Step 4: Cleanup sweep**

grep 本 change 范围内的 `TODO|FIXME|print(` 临时调试 / `@unittest.skip` / 未替换 mock；均须清除或写明「本次不做」交由用户。

- [ ] **Step 5: Defer commit / hand to archive**

按仓库约定由 archive 阶段统一提交；提交前 `git status` 确认只含本 change 实施文件。
