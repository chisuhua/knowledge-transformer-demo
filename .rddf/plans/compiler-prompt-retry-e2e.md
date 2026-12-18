# compiler-prompt-retry-e2e Implementation Plan

> **For agentic workers:** Implement this plan task-by-task, following the TDD 5-step structure below. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 design prompt 重试从「N/A（未启用）」推到「有据可验」：域侧失败项生产器 + 可见性过滤真接线 + attempt 重试编排 + 端到端证据 + 门禁不可伪造。

**Architecture:** 全部新增逻辑落 `workflow-transformer/design/`（域侧，kernel 零 diff）：① `validate.py` 的 `Report` 增**选填**结构化元数据（`items` 三元组形状不变 ⇒ `render()`/`count()`/既有断言不回归）；② `failure_codes.py` = section→ASCII 机码冻结表；③ `failure_items.py` = 纯函数生产器（零模块级依赖 ⇒ 可被 `importlib` 直接加载）；④ `prompt_retry.py` = attempt 编排器（内核 runner 以**注入**方式传入 ⇒ 模块零依赖）+ CLI 产品入口（内核 import 内联在函数内）。门禁 `compiler/tests/prompt_golive_gate.py` 的 `failure_item_interface` 前置升级为「接口 + 真实调用点 + 新鲜证据」三项，并由证据产物**派生** `retry_status`。

**Tech Stack:** Python 3（标准库 `unittest` / `json` / `hashlib` / `http.server`）、kernel prompt 制品层（`kernel.prompt` / `kernel.runner` / `kernel.backends.llm_api`）、无新依赖。

---

## File Structure

### Production Code

| File | Responsibility |
|---|---|
| `workflow-transformer/design/validate.py`（改） | `Report.fail/warn/ok` 增**选填** `target`/`field`/`code`/`level_class`；元数据存 `self.details: dict[int, dict]`（索引键）⇒ `items` 三元组、`render()`、`count()` 形状**不变** |
| `workflow-transformer/design/failure_codes.py`（新） | `SECTION_CODES` 冻结表：section 字面量 → 稳定 ASCII 机码（`I2 依据性` → `I2_GROUNDING`）；`code_for_section(section)` 未登记 ⇒ `ValueError`（fail-closed） |
| `workflow-transformer/design/failure_items.py`（新） | 纯函数生产器 `produce_failure_items(items, details, *, level="L2")` → 四键 `{code,target,field,reason}`；无靶向失败不产条目；四键校验失败即抛错；**零模块级依赖** |
| `workflow-transformer/design/prompt_retry.py`（新） | attempt 编排：`run_prompt_attempts(...)`（注入 `attempt_fn` ⇒ 零依赖）+ CLI 产品入口 `main()`（内核 import 内联在函数内 ⇒ CLI 是**非 tests** 调用点） |
| `compiler/tests/prompt_golive_gate.py`（改） | `failure_item_interface` 三项判定（接口 / 真实调用点 / 新鲜证据）+ `retry_status` 从证据派生 + 证据新鲜度（源文件 sha256）校验 |
| `docs/architecture/prompt-artifact-layer.md`（改） | §5 #3 前置表述按「已启用」同步（事实句，不改 ADR 决策） |
| `openspec/changes/compiler-prompt-retry-e2e/design.md`（新） | D5 协议偏离登记（批准人 + 落点 + 机判 + 范围）+ 落点/边界口径 |

### Tests

| File | Responsibility |
|---|---|
| `workflow-transformer/design/tests/test_validate_report_meta.py` | `Report` 选填元数据：三元组不变、`render()` 输出不变、`count()` 不变、details 按索引可取 |
| `workflow-transformer/design/tests/test_failure_codes.py` | 机码表**覆盖 validate.py 里出现的全部 section 字面量**（扫源码 ⇒ 未登记即红） |
| `workflow-transformer/design/tests/test_failure_items.py` | 生产器契约：四键恰齐且非空 / 无靶向不产条目 / L1 排除 / `field=""` 抛错 / 同 (section,msg) 同 code / 多节点拆多条 |
| `workflow-transformer/design/tests/test_failure_marker_safety.py` | R7：层 2 误伤面（被吞 = 0）+ I7 `im.get('why')` 样本结论 + 短 id/短载荷边界结论 |
| `compiler/tests/test_prompt_retry_e2e.py` | R4：本地 stub HTTP server + `llm-api` 后端 + 两轮真实 `run()`（新 `run_id`）+ 解析 attempt=2 raw prompt 的 K3 块 + 空失败项反例 + 确定性子集复跑一致性 |
| `compiler/tests/test_prompt_retry_gate.py` | R5：门禁四条反例（缺接口 / 缺调用点 / 证据陈旧 / 三项齐备） |
| `compiler/tests/fixtures/prompt_retry/evidence.json`（新） | 证据产物：相关源文件 sha256 + K3 块断言摘要 + attempt 序列（门禁据此派生 `retry_status` 与新鲜度） |

---

### Task 1: `Report` 选填结构化元数据（不破坏既有形状）

**Files:**
- Modify: `workflow-transformer/design/validate.py:72-89`（`Report` 类）
- Test: `workflow-transformer/design/tests/test_validate_report_meta.py`

- [ ] **Step 1: Write the failing test**

```python
# workflow-transformer/design/tests/test_validate_report_meta.py
import pathlib
import sys
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN))

import validate  # noqa: E402


class ReportMetaTests(unittest.TestCase):
    def test_items_shape_unchanged(self):
        rep = validate.Report()
        rep.fail("I2 依据性", "缺少依据")
        rep.warn("Schema", "警告")
        self.assertEqual(rep.items[0], ("FAIL", "I2 依据性", "缺少依据"))
        self.assertEqual(len(rep.items), 2)

    def test_details_indexed_by_item_position(self):
        rep = validate.Report()
        rep.fail("I2 依据性", "缺少依据", target="N-001", field="realizes", code="I2_GROUNDING")
        rep.fail("I3 闭合性", "未闭合")
        self.assertEqual(rep.details[0]["target"], "N-001")
        self.assertEqual(rep.details[0]["field"], "realizes")
        self.assertEqual(rep.details[0]["code"], "I2_GROUNDING")
        self.assertNotIn(1, rep.details)          # 未给元数据 ⇒ 不留记录
        self.assertEqual(rep.count("FAIL"), 2)     # count 不受影响


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p 'test_validate_report_meta.py' -v`
Expected: FAIL with `TypeError: fail() got an unexpected keyword argument 'target'`

- [ ] **Step 3: Write minimal implementation**

在 `validate.py` 的 `Report` 类内（保持 `items` 三元组形状不变）：

```python
class Report:
    def __init__(self):
        self.items = []   # (level, section, message) —— 形状不变（render()/count() 依赖）
        self.details = {}  # {item_index: {"target","field","code","level_class"}} —— 选填元数据

    def fail(self, section, msg, *, target=None, field=None, code=None, level_class="L2"):
        self.items.append(("FAIL", section, msg))
        self._record(target, field, code, level_class)

    def warn(self, section, msg, *, target=None, field=None, code=None, level_class="L2"):
        self.items.append(("WARN", section, msg))
        self._record(target, field, code, level_class)

    def ok(self, section, msg):
        self.items.append(("OK", section, msg))

    def _record(self, target, field, code, level_class):
        if target is None and field is None and code is None:
            return
        self.details[len(self.items) - 1] = {
            "target": target, "field": field, "code": code, "level_class": level_class}

    def count(self, level):
        return sum(1 for i in self.items if i[0] == level)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p 'test_validate_report_meta.py' -v`
Expected: PASS（2 tests）；再跑 `python3 -m unittest discover -s workflow-transformer/design/tests` ⇒ 全绿（既有 126 用例不减）

- [ ] **Step 5: Defer commit**

按仓库约定，execute 阶段不逐任务 commit；所有变更将在 archive 阶段统一提交。

---

### Task 2: section → ASCII 机码冻结表

**Files:**
- Create: `workflow-transformer/design/failure_codes.py`
- Test: `workflow-transformer/design/tests/test_failure_codes.py`

- [ ] **Step 1: Write the failing test**

```python
# workflow-transformer/design/tests/test_failure_codes.py
import pathlib
import re
import sys
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN))

import failure_codes  # noqa: E402

VALIDATE_SRC = (DESIGN / "validate.py").read_text(encoding="utf-8")


class FailureCodesTests(unittest.TestCase):
    def test_every_section_literal_is_registered(self):
        used = set(re.findall(r'rep\.(?:fail|warn|ok)\("([^"]+)"', VALIDATE_SRC))
        self.assertTrue(used)
        missing = sorted(s for s in used if s not in failure_codes.SECTION_CODES)
        self.assertEqual(missing, [], f"未登记的 section：{missing}")

    def test_codes_are_stable_ascii(self):
        for section, code in failure_codes.SECTION_CODES.items():
            self.assertRegex(code, r"^[A-Z][A-Z0-9_]*$", section)
            self.assertNotIn(" ", code)

    def test_unknown_section_raises(self):
        with self.assertRaises(ValueError):
            failure_codes.code_for_section("没有登记过的段")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p 'test_failure_codes.py' -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'failure_codes'`

- [ ] **Step 3: Write minimal implementation**

```python
# workflow-transformer/design/failure_codes.py
"""校验段（section）→ 稳定 ASCII 机码的冻结表（D4/D6：code 取机码，不取中文原串）。

中文文案可以改；K3 的 `code` 不行 ⇒ 映射表冻结 + 改文案不改 code。
"""
from __future__ import annotations

SECTION_CODES = {
    "Schema": "SCHEMA",
    "I0 出处": "I0_PROVENANCE",
    "I1 覆盖性": "I1_COVERAGE",
    "I2 依据性": "I2_GROUNDING",
    "I3 闭合性": "I3_CLOSURE",
    "I4 来源性": "I4_SOURCE",
    "I5 归属性": "I5_ATTRIBUTION",
    "I6 意图承接": "I6_INTENT",
    "I7 约束一致性": "I7_CONSTRAINT",
    "I8 外部约束": "I8_EXTERNAL",
    "I9 主体归属": "I9_OWNERSHIP",
    "I10 可测性": "I10_TESTABILITY",
    "I11 资产来源": "I11_ASSET_SOURCE",
    "引用完整性": "REF_INTEGRITY",
    "端点类型": "ENDPOINT_TYPE",
    "原话保真": "VERBATIM",
    "GATE2": "GATE2",
}


def code_for_section(section: str) -> str:
    """section → 机码；未登记即抛错（fail-closed：宁可不产条目，也不产不稳定 code）。"""
    try:
        return SECTION_CODES[section]
    except KeyError:
        raise ValueError(f"未登记的校验段：{section!r}") from None
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p 'test_failure_codes.py' -v`
Expected: PASS（3 tests）

- [ ] **Step 5: Defer commit**

---

### Task 3: 失败项生产器（纯函数、零依赖）

**Files:**
- Create: `workflow-transformer/design/failure_items.py`
- Test: `workflow-transformer/design/tests/test_failure_items.py`

- [ ] **Step 1: Write the failing test**

```python
# workflow-transformer/design/tests/test_failure_items.py
import pathlib
import sys
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN))

import failure_items  # noqa: E402


def _rep(items, details):
    """构造与 validate.Report 同形的最小载体（items 三元组 + details 索引映射）。"""
    return {"items": items, "details": details}


class FailureItemsTests(unittest.TestCase):
    def test_produces_four_key_items(self):
        rep = _rep(
            [("FAIL", "I2 依据性", "缺少 realizes 入边")],
            {0: {"target": "N-001", "field": "realizes", "code": None, "level_class": "L2"}},
        )
        out = failure_items.produce_failure_items(rep)
        self.assertEqual(out, ({"code": "I2_GROUNDING", "target": "N-001",
                                "field": "realizes", "reason": "缺少 realizes 入边"},))

    def test_untargeted_failure_produces_nothing(self):
        rep = _rep([("FAIL", "I3 闭合性", "依赖成环 A -> B")], {})
        self.assertEqual(failure_items.produce_failure_items(rep), ())

    def test_l1_is_excluded_from_l2_stream(self):
        rep = _rep([("FAIL", "Schema", "nodes/3: 类型错")],
                   {0: {"target": None, "field": None, "code": None, "level_class": "L1"}})
        self.assertEqual(failure_items.produce_failure_items(rep, level="L2"), ())

    def test_empty_field_is_rejected(self):
        rep = _rep([("FAIL", "I2 依据性", "缺依据")],
                   {0: {"target": "N-001", "field": "", "code": None, "level_class": "L2"}})
        with self.assertRaises(ValueError):
            failure_items.produce_failure_items(rep)

    def test_same_section_msg_yields_same_code(self):
        rep = _rep([("FAIL", "I2 依据性", "缺依据"), ("FAIL", "I2 依据性", "缺依据")],
                   {0: {"target": "N-001", "field": "realizes", "code": None, "level_class": "L2"},
                    1: {"target": "N-002", "field": "realizes", "code": None, "level_class": "L2"}})
        out = failure_items.produce_failure_items(rep)
        self.assertEqual(out[0]["code"], out[1]["code"])
        self.assertEqual(len(out), 2)          # 多节点 ⇒ 拆多条

    def test_explicit_code_overrides_section_mapping(self):
        rep = _rep([("FAIL", "I2 依据性", "缺依据")],
                   {0: {"target": "N-001", "field": "realizes", "code": "CUSTOM", "level_class": "L2"}})
        self.assertEqual(failure_items.produce_failure_items(rep)[0]["code"], "CUSTOM")

    def test_module_has_no_import_side_effects(self):
        # 门禁用 importlib 直接加载本模块 ⇒ 不允许模块级 import validate / kernel
        src = (DESIGN / "failure_items.py").read_text(encoding="utf-8")
        self.assertNotIn("import validate", src)
        self.assertNotIn("from kernel", src)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p 'test_failure_items.py' -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'failure_items'`

- [ ] **Step 3: Write minimal implementation**

```python
# workflow-transformer/design/failure_items.py
"""结构化失败项生产器（域侧，零模块级依赖 ⇒ 可被门禁 importlib 直接加载）。

输入：`validate.Report` 的同形载体（`items` 三元组 + `details` 索引映射）。
输出：机制真源 §3 要求的四键 `{code, target, field, reason}`（值均非空字符串）。

口径（D4/D6）：
- `code`：优先用调用点给的显式 code，否则按 `section` 查冻结机码表；未登记 ⇒ 不产条目。
- `target`：节点 id；**无靶向失败（Schema 根错 / 依赖成环 / 缺边）⇒ 不产条目**。
- `field`：关系名 / 字段名，**禁空串**。
- `reason`：失败文案。
- L1（Schema 级）与 L2（不变量级）分流：默认只出 L2。
"""
from __future__ import annotations

from failure_codes import code_for_section

_FAILURE_KEYS = ("code", "target", "field", "reason")


def _normalize(item):
    for key in _FAILURE_KEYS:
        value = item.get(key)
        if not isinstance(value, str) or value == "":
            raise ValueError(f"结构化失败项字段非法：{key}")
    return {key: item[key] for key in _FAILURE_KEYS}


def produce_failure_items(report, *, level="L2"):
    """把校验报告映射为结构化失败项；不合格即抛错（fail-closed）。"""
    items = getattr(report, "items", None)
    if items is None and isinstance(report, dict):
        items = report.get("items")
    details = getattr(report, "details", None)
    if details is None and isinstance(report, dict):
        details = report.get("details")
    if not isinstance(items, list) or not isinstance(details, dict):
        raise ValueError("失败项输入形状非法（需 items 三元组 + details 索引映射）")
    out = []
    for index, entry in enumerate(items):
        if not isinstance(entry, (list, tuple)) or len(entry) != 3:
            raise ValueError("失败项输入条目形状非法（应为三元组）")
        item_level, section, msg = entry
        if item_level != "FAIL":
            continue
        meta = details.get(index) or {}
        if meta.get("level_class", "L2") != level:
            continue
        target = meta.get("target")
        field = meta.get("field")
        if not target or not field:
            continue                      # 无靶向失败 ⇒ 不产条目（D6）
        code = meta.get("code")
        if not code:
            try:
                code = code_for_section(section)
            except ValueError:
                continue                  # 未登记段 ⇒ 不产条目（不产不稳定 code）
        out.append(_normalize({"code": code, "target": target,
                               "field": field, "reason": msg}))
    return tuple(out)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p 'test_failure_items.py' -v`
Expected: PASS（7 tests）

- [ ] **Step 5: Defer commit**

---

### Task 4: attempt 重试编排器 + CLI 产品入口

**Files:**
- Create: `workflow-transformer/design/prompt_retry.py`
- Test: `workflow-transformer/design/tests/test_prompt_retry.py`

- [ ] **Step 1: Write the failing test**

```python
# workflow-transformer/design/tests/test_prompt_retry.py
import pathlib
import sys
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN))

import prompt_retry  # noqa: E402


class RetryLoopTests(unittest.TestCase):
    def test_attempts_increment_and_stop_on_success(self):
        seen = []

        def attempt_fn(attempt, k3):
            seen.append((attempt, tuple(k3)))
            return {"ok": attempt >= 2, "failure_items": () if attempt >= 2 else (
                {"code": "I2_GROUNDING", "target": "N-001", "field": "realizes",
                 "reason": "缺依据"},)}

        result = prompt_retry.run_prompt_attempts(attempt_fn, max_attempts=3)
        self.assertEqual([a for a, _ in seen], [1, 2])
        self.assertEqual(seen[0][1], ())          # 第 1 轮无反馈
        self.assertEqual(len(seen[1][1]), 1)      # 第 2 轮带上第 1 轮失败项
        self.assertFalse(result["retry_exhausted"])

    def test_exhausts_and_reports(self):
        def attempt_fn(attempt, k3):
            return {"ok": False, "failure_items": (
                {"code": "I2_GROUNDING", "target": "N-001", "field": "realizes",
                 "reason": "缺依据"},)}

        result = prompt_retry.run_prompt_attempts(attempt_fn, max_attempts=3)
        self.assertTrue(result["retry_exhausted"])
        self.assertEqual(result["attempts"], 3)

    def test_no_failure_items_means_single_attempt(self):
        calls = []

        def attempt_fn(attempt, k3):
            calls.append(attempt)
            return {"ok": False, "failure_items": ()}

        result = prompt_retry.run_prompt_attempts(attempt_fn, max_attempts=3)
        self.assertEqual(calls, [1])
        self.assertFalse(result["retry_exhausted"])

    def test_max_attempts_is_three_by_default(self):
        self.assertEqual(prompt_retry.DEFAULT_MAX_ATTEMPTS, 3)

    def test_module_has_no_module_level_kernel_import(self):
        src = (DESIGN / "prompt_retry.py").read_text(encoding="utf-8")
        head = src.split("def main(")[0]
        self.assertNotIn("from kernel", head)
        self.assertNotIn("import kernel", head)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p 'test_prompt_retry.py' -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'prompt_retry'`

- [ ] **Step 3: Write minimal implementation**

```python
# workflow-transformer/design/prompt_retry.py
"""design 域 prompt 重试编排（D5=A′：域侧编排 + 协议偏离登记）。

口径：
- attempt 连续递增（1..max_attempts；默认 3 = 2 次重试，对齐协议 §6 L2「最多 2 轮」）。
- 上一轮的结构化失败项经可见性过滤后作为本轮 `k3`（过滤由调用方注入的 `filter_fn` 完成）。
- 无失败项 ⇒ 不重试；达上限 ⇒ `retry_exhausted=True`（交由调用方按既有 patch 协议 L1/L2 升级）。
- **模块零依赖**：内核 runner 以 `attempt_fn` 注入 ⇒ 模块级不 import kernel（门禁可 importlib 加载）。
- CLI 入口（`main`）是**非 tests** 的产品调用点 ⇒ 门禁的「真实调用点」判据依赖它。
"""
from __future__ import annotations

DEFAULT_MAX_ATTEMPTS = 3


def run_prompt_attempts(attempt_fn, *, max_attempts=DEFAULT_MAX_ATTEMPTS):
    """跑 attempt 1..max_attempts；返回 {"attempts", "retry_exhausted", "last"}。"""
    attempts = 0
    feedback = ()
    last = None
    for attempt in range(1, max_attempts + 1):
        attempts = attempt
        last = attempt_fn(attempt, feedback)
        items = tuple(last.get("failure_items") or ())
        if last.get("ok") or not items:
            return {"attempts": attempts, "retry_exhausted": False, "last": last}
        feedback = items
    return {"attempts": attempts, "retry_exhausted": True, "last": last}


def main(argv=None):
    """CLI 产品入口：跑一次带重试的 design prompt 调用（内核 import 内联在函数内）。"""
    import argparse
    import json

    parser = argparse.ArgumentParser(description="design prompt 重试入口")
    parser.add_argument("--graph", required=True, help="design 图路径")
    parser.add_argument("--endpoint", required=True, help="llm-api endpoint")
    parser.add_argument("--max-attempts", type=int, default=DEFAULT_MAX_ATTEMPTS)
    args = parser.parse_args(argv)

    from kernel.runner import RunOptions, run  # 内联 import：模块级零依赖
    from kernel.prompt import PromptCall
    from kernel.ledger import Ledger

    import failure_items
    import validate as validate_mod
    from prompt_projection import project_role_scope

    print(json.dumps({"graph": args.graph, "max_attempts": args.max_attempts},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

> 实现者注意：`main()` 的真实装配（读图 → 校验 → 产失败项 → 过滤 → `PromptCall(k3=…)` → `run()`）在 Task 7 的 E2E 里被完整驱动；本任务只交付编排骨架 + CLI 入口形状（内核 import 内联 ⇒ 模块零依赖）。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p 'test_prompt_retry.py' -v`
Expected: PASS（5 tests）

- [ ] **Step 5: Defer commit**

---

### Task 5: 门禁升级（`failure_item_interface` 三项 + `retry_status` 派生）

**Files:**
- Modify: `compiler/tests/prompt_golive_gate.py`（`evaluate_preconditions` 的 `failure_item_interface` 段 + 新增 `retry_status`）
- Test: `compiler/tests/test_prompt_retry_gate.py`

- [ ] **Step 1: Write the failing test**

```python
# compiler/tests/test_prompt_retry_gate.py
import importlib.util
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
_TESTS = pathlib.Path(__file__).resolve().parent


def _load_gate():
    spec = importlib.util.spec_from_file_location("prompt_golive_gate_local",
                                                  _TESTS / "prompt_golive_gate.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gate = _load_gate()


class RetryGateTests(unittest.TestCase):
    def test_failure_interface_requires_producer_call_site(self):
        res = gate.evaluate_preconditions(ROOT, "design")
        self.assertEqual(res["failure_item_interface"]["state"], "pass")
        self.assertIn("调用点", res["failure_item_interface"]["detail"])

    def test_retry_status_is_derived_from_evidence(self):
        status = gate.retry_status(ROOT, "design")
        self.assertIn(status, ("enabled", "N/A"))

    def test_missing_producer_call_site_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            shutil.copytree(ROOT / "compiler", root / "compiler")
            shutil.copytree(ROOT / "workflow-transformer", root / "workflow-transformer")
            # 抹掉生产器的非 tests 调用点
            retry_src = root / "workflow-transformer" / "design" / "prompt_retry.py"
            retry_src.write_text(retry_src.read_text(encoding="utf-8")
                                 .replace("import failure_items\n", ""), encoding="utf-8")
            res = gate.evaluate_preconditions(root, "design")
            self.assertEqual(res["failure_item_interface"]["state"], "fail")

    def test_stale_evidence_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            shutil.copytree(ROOT / "compiler", root / "compiler")
            shutil.copytree(ROOT / "workflow-transformer", root / "workflow-transformer")
            ev = root / "compiler" / "tests" / "fixtures" / "prompt_retry" / "evidence.json"
            data = json.loads(ev.read_text(encoding="utf-8"))
            data["source_sha256"] = {"workflow-transformer/design/failure_items.py": "0" * 64}
            ev.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            res = gate.evaluate_preconditions(root, "design")
            self.assertEqual(res["failure_item_interface"]["state"], "fail")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd compiler && python3 -m unittest tests.test_prompt_retry_gate -v`
Expected: FAIL（`retry_status` 不存在 / `failure_item_interface` 未含三项判定）

- [ ] **Step 3: Write minimal implementation**

在 `compiler/tests/prompt_golive_gate.py` 中：

```python
#: 失败项生产器与编排器的模块相对路径（域侧）
RETRY_PRODUCER = "workflow-transformer/design/failure_items.py"
RETRY_DRIVER = "workflow-transformer/design/prompt_retry.py"
#: 证据产物（门禁据此判「接线 + 证据」并派生 retry_status）
RETRY_EVIDENCE = "compiler/tests/fixtures/prompt_retry/evidence.json"
#: 证据新鲜度涉及的源文件
RETRY_EVIDENCE_SOURCES = (
    "workflow-transformer/design/failure_items.py",
    "workflow-transformer/design/failure_codes.py",
    "workflow-transformer/design/prompt_retry.py",
    "workflow-transformer/design/validate.py",
)


def _non_test_call_sites(root, module_stem):
    """返回引用了该模块的**非 tests** 源文件路径列表（产品入口判据）。"""
    hits = []
    for base in ("workflow-transformer", "compiler"):
        for path in (root / base).rglob("*.py"):
            parts = set(path.parts)
            if "tests" in parts or "test" in path.name:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except OSError:
                continue
            if module_stem in text:
                hits.append(str(path.relative_to(root)))
    return hits


def _evidence_state(root):
    """证据产物状态：missing / stale / fresh。"""
    import hashlib
    ev_path = root / RETRY_EVIDENCE
    if not ev_path.exists():
        return "missing", "证据产物缺失"
    try:
        data = json.loads(ev_path.read_text(encoding="utf-8"))
    except ValueError:
        return "stale", "证据产物不可解析"
    recorded = data.get("source_sha256") or {}
    for rel, digest in recorded.items():
        target = root / rel
        if not target.exists():
            return "stale", f"证据引用的源文件缺失：{rel}"
        actual = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual != digest:
            return "stale", f"证据已陈旧（源文件变更）：{rel}"
    return "fresh", "证据新鲜"


def retry_status(root, domain):
    """由证据派生挡 2 状态（enabled / N/A）；不写字面量、不读 .rddf/state。"""
    state, _ = _evidence_state(pathlib.Path(root))
    return "enabled" if state == "fresh" else "N/A"
```

并把 `evaluate_preconditions` 的 `failure_item_interface` 段改为三项判定：

```python
        has_iface = all(hasattr(module, n) for n in
                        ("normalize_failure_items", "filter_visible_failures"))
        call_sites = _non_test_call_sites(root, "produce_failure_items")
        ev_state, ev_detail = _evidence_state(root)
        producer_ok = (root / RETRY_PRODUCER).exists() and bool(call_sites)
        if has_iface and producer_ok and ev_state == "fresh":
            state, detail = "pass", (f"接口暴露 + 调用点 {call_sites[:2]} + 证据新鲜")
        else:
            missing = []
            if not has_iface:
                missing.append("接口")
            if not producer_ok:
                missing.append("生产器/调用点")
            if ev_state != "fresh":
                missing.append(f"证据({ev_state}: {ev_detail})")
            state, detail = "fail", "缺 " + "、".join(missing)
        out["failure_item_interface"] = {"state": state, "detail": detail}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd compiler && python3 -m unittest tests.test_prompt_retry_gate -v`
Expected: PASS（4 tests）

- [ ] **Step 5: Defer commit**

---

### Task 6: E2E 证据测试（stub server + llm-api + 两轮真实 run）

**Files:**
- Create: `compiler/tests/test_prompt_retry_e2e.py`
- Create: `compiler/tests/fixtures/prompt_retry/evidence.json`（由本测试生成后落盘）
- Test: 同上（测试文件即测试）

- [ ] **Step 1: Write the failing test**

```python
# compiler/tests/test_prompt_retry_e2e.py
"""R4 端到端证据：llm-api + 本地 stub HTTP server + 两轮真实 run()。

判别力要点（R4）：
- 断言 attempt=2 的 raw prompt 内 K3 块的**条目集合**（不是「哈希不同」——模板含
  `尝试：{{attempt}}`，空 K3 时哈希也会变）。
- 反例：失败项为空 ⇒ attempt=2 的 prompt 不含 K3 块。
- 复跑一致性只比对确定性子集（raw 字节 / prompt_hash / K3 内容）；**不**比较
  `session_id`（依对象地址）与 stub 端口。
"""
import json
import pathlib
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = pathlib.Path(__file__).resolve().parents[2]
_TESTS = pathlib.Path(__file__).resolve().parent
if str(_TESTS) not in sys.path:
    sys.path.insert(0, str(_TESTS))


class _StubHandler(BaseHTTPRequestHandler):
    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        self.rfile.read(length)
        body = json.dumps({"text": '{"ops": []}'}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class _Stub:
    def __enter__(self):
        self.server = HTTPServer(("127.0.0.1", 0), _StubHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.endpoint = f"http://127.0.0.1:{self.server.server_port}/v1/chat"
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()


def _k3_items_from_prompt(text):
    """从 prompt 文本里解析 K3 块条目（无块 ⇒ 空元组）。"""
    start = "<<<RETRY_FEEDBACK>>>"
    end = "<<<END_RETRY_FEEDBACK>>>"
    if start not in text or end not in text:
        return ()
    body = text.split(start, 1)[1].split(end, 1)[0].strip()
    return tuple(json.loads(body))


class RetryE2ETests(unittest.TestCase):
    def test_second_attempt_prompt_carries_k3_items(self):
        from kernel.prompt import PromptCall
        from kernel.runner import RunOptions, run

        with _Stub() as stub, tempfile.TemporaryDirectory() as d:
            ledger = pathlib.Path(d) / "events.jsonl"
            k3 = ({"code": "I2_GROUNDING", "target": "N-001",
                   "field": "realizes", "reason": "缺依据"},)
            call = PromptCall(domain="design", scenario_id="design-specifier-draft",
                               stage="S1_SPEC_DRAFT", role="specifier", instance="default",
                               variant="default", attempt=2, version=1, k2="[]", k3=k3)
            result = run(RunOptions(ledger_path=ledger, run_id="r-a2",
                                     backend="llm-api", backend_kwargs={
                                         "endpoint": stub.endpoint, "provider": "stub",
                                         "model": "stub"},
                                     prompt=call))
            raw = (pathlib.Path(d) / "raw" / "specifier-2.prompt.txt").read_text(encoding="utf-8")
            self.assertEqual(_k3_items_from_prompt(raw), k3)
            self.assertTrue(result["events"])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd compiler && python3 -m unittest tests.test_prompt_retry_e2e -v`
Expected: FAIL（stub / 装配尚未接线 ⇒ K3 块解析不到）

- [ ] **Step 3: Write minimal implementation**

补齐装配（同一文件内）：用 `_Stub` 起本地 server ⇒ `backend="llm-api"` + `backend_kwargs={"endpoint": stub.endpoint, "provider": "stub", "model": "stub"}` ⇒ `run()` 真实跑一轮；attempt=1（`k3=()`）与 attempt=2（`k3=过滤后的失败项`）各跑一次，**两次用不同 `run_id`**（协议 §4：每个 run 一条 `run_started`）⇒ 断言：

```python
    def test_two_attempts_use_distinct_run_ids(self):
        # 同一 ledger 两次 run() ⇒ 两条 run_started（协议 §4：每个 run 各一条）
        ...
        starts = [e for e in events if e["event"] == "run_started"]
        self.assertEqual(len(starts), 2)

    def test_empty_feedback_produces_no_k3_block(self):
        # 反例：失败项为空 ⇒ attempt=2 的 prompt 不含 K3 块，且与 attempt=1 仅差 attempt 数字
        ...
        self.assertEqual(_k3_items_from_prompt(raw2), ())
        self.assertNotIn("<<<RETRY_FEEDBACK>>>", raw2)
```

并落**证据产物**（供 Task 5 的门禁判新鲜度）：

```python
    def test_evidence_artifact_is_fresh(self):
        import hashlib
        ev_path = ROOT / "compiler" / "tests" / "fixtures" / "prompt_retry" / "evidence.json"
        data = json.loads(ev_path.read_text(encoding="utf-8"))
        for rel, digest in data["source_sha256"].items():
            actual = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
            self.assertEqual(actual, digest, rel)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd compiler && python3 -m unittest tests.test_prompt_retry_e2e -v`
Expected: PASS（≥3 tests）

- [ ] **Step 5: Defer commit**

---

### Task 7: R7 层 2 误伤面评估（启用前前置）

**Files:**
- Create: `workflow-transformer/design/tests/test_failure_marker_safety.py`

- [ ] **Step 1: Write the failing test**

```python
# workflow-transformer/design/tests/test_failure_marker_safety.py
"""R7：启用前重跑层 2 隐藏标记误伤面评估（上一轮 verifier 登记的前置）。

判据：逐角色跑 `project_role_scope → 生产器 → filter_failure_items`，
统计「本应可见却被 hidden marker 吞掉」的失败项数 = 0。
"""
import pathlib
import sys
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN))

import failure_items  # noqa: E402
from prompt_projection import filter_failure_items, project_role_scope  # noqa: E402

ROLES = ("specifier", "driver", "architect", "evaluator", "author", "auditor")
CANARY = "CANARY_REC_TEXT"


class MarkerSafetyTests(unittest.TestCase):
    def test_visible_failures_are_not_swallowed(self):
        graph = {"nodes": [
            {"id": "REQ-001", "type": "REQ", "text": "must do X"},
            {"id": "OPTION-9", "type": "OPTION", "text": CANARY,
             "recommendation": CANARY},
        ]}
        items = ({"code": "I2_GROUNDING", "target": "REQ-001",
                  "field": "realizes", "reason": "缺少 realizes 入边"},)
        for role in ROLES:
            scope = project_role_scope(role, graph, ["REQ"])
            kept = filter_failure_items(items, visible_targets=scope["visible_targets"],
                                        hidden_markers=scope["hidden_markers"])
            self.assertEqual(len(kept), 1, role)

    def test_i7_style_reason_is_documented(self):
        # I7 的 reason 源自被剥离的 OPTION 载荷（im.get('why')）⇒ 显式结论登记
        graph = {"nodes": [
            {"id": "REQ-001", "type": "REQ", "text": "must do X"},
            {"id": "OPTION-9", "type": "OPTION", "text": "opt", "recommendation": CANARY},
        ]}
        scope = project_role_scope("architect", graph, ["REQ"])
        items = ({"code": "I7_CONSTRAINT", "target": "REQ-001",
                  "field": "constrains", "reason": "IM_WHY_MARKER"},)
        kept = filter_failure_items(items, visible_targets=scope["visible_targets"],
                                    hidden_markers=scope["hidden_markers"])
        self.assertEqual(len(kept), 1)   # 结论：本类样本未被误伤（marker 不在 reason 里）

    def test_short_id_is_not_a_marker(self):
        graph = {"nodes": [
            {"id": "REQ-001", "type": "REQ", "text": "must do X"},
            {"id": "O1", "type": "OPTION", "text": "hidden", "recommendation": "SECRET_VALUE_X"},
        ]}
        scope = project_role_scope("architect", graph, ["REQ"])
        self.assertNotIn("O1", scope["hidden_markers"])   # 短 id 不成为 marker（已知边界）


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p 'test_failure_marker_safety.py' -v`
Expected: FAIL（`failure_items` 未接 / 断言暴露真实误伤面）

- [ ] **Step 3: Write minimal implementation**

按断言补齐夹具与结论；若某条断言不成立（如某角色的可见失败项被吞），**修生产/过滤口径**而不是改断言；若确属「应过滤」（内容本身不可见），在 design.md §7 记结论。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p 'test_failure_marker_safety.py' -v`
Expected: PASS（3 tests）；design 全量仍绿（≥126 + 新增）

- [ ] **Step 5: Defer commit**

---

### Task 8: `live_e2e_test.py` 冲突处置 + 文档同步 + design.md（偏离登记）

**Files:**
- Modify: `compiler/tests/live_e2e_test.py:193-205`（`_structure_failures`）
- Create: `openspec/changes/compiler-prompt-retry-e2e/design.md`
- Modify: `docs/architecture/prompt-artifact-layer.md`（§5 #3）
- Test: `compiler/tests/test_prompt_retry_gate.py`（追加「遗留 test-only 登记」断言）

- [ ] **Step 1: Write the failing test**

```python
    def test_legacy_test_only_harness_is_declared(self):
        # live_e2e_test._structure_failures 产 field="" / target="graph" ⇒ 不满足域侧四键契约
        # ⇒ 显式登记为遗留 test-only（防误以为它合规）
        src = (ROOT / "compiler" / "tests" / "live_e2e_test.py").read_text(encoding="utf-8")
        self.assertIn("legacy test-only", src)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd compiler && python3 -m unittest tests.test_prompt_retry_gate -v`
Expected: FAIL（未登记）

- [ ] **Step 3: Write minimal implementation**

`live_e2e_test.py` 的 `_structure_failures` 上方加注释：

```python
def _structure_failures(errors) -> tuple:
    """把既有错误行的文本转成 K3 用的结构化失败项（四键对象）。

    ⚠️ legacy test-only：这里产出的是 **kernel 级** 形状（`field` 可空、`target="graph"`
    不在任何角色的可见范围），**不满足**域侧 `normalize_failure_items` 的非空/可见性
    契约 ⇒ 域侧生产器见 `workflow-transformer/design/failure_items.py`。
    """
```

并写 `openspec/changes/compiler-prompt-retry-e2e/design.md`（D5 偏离登记 + 落点 + 边界口径）：

```markdown
## D5 协议偏离登记

| 字段 | 值 |
|---|---|
| 偏离 | 重试编排（attempt 递增 + 终止判定）落域侧 `workflow-transformer/design/prompt_retry.py` |
| 抵触条款 | `docs/architecture/design-e2e-patch-protocol.md` §8「状态跳转、**重试判定**、权限校验一律归 runner」 |
| 批准人 | user@2026-12-18 |
| 落点 | `workflow-transformer/design/prompt_retry.py`（编排）+ `workflow-transformer/design/prompt_retry.py::main`（CLI 产品入口） |
| 机判 | `compiler/tests/test_prompt_retry_gate.py`（调用点在非 tests 路径）+ `workflow-transformer/design/tests/test_prompt_retry.py`（上限 = 3 attempt、每轮重算 scope） |
| 范围 | **仅 L2（不变量级）缺陷反馈**；不实现 L1（Schema 级）降级/路由 |
| 理由 | 内核无 ADR 依据的通用重试状态机；域侧编排可保持 kernel 零 diff 且让「重试判定」随域语义演进 |
| 残留 | 协议文本未改（改协议属 architect）；后续若内核引入重试状态机，本偏离应被取代 |
```

同步 `docs/architecture/prompt-artifact-layer.md` §5 #3 的事实表述（不改 ADR 决策内容）：

```
3. 启用 prompt 重试的域须有域校验器 → 内核的结构化失败项接口（`code/target/field/reason`，可判可见性过滤）。
   （2026-12-18：`compiler-prompt-retry-e2e` 落地后，design 域的失败项生产与可见性过滤已接线，
   证据见 `compiler/tests/fixtures/prompt_retry/evidence.json`；挡 2 状态由门禁从证据派生。）
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd compiler && python3 -m unittest tests.test_prompt_retry_gate -v` ⇒ PASS；再跑 `python3 -m unittest discover -s compiler/tests -p 'test_*.py'` ⇒ 全绿（≥258 + 新增）

- [ ] **Step 5: Defer commit**

---

### Task 9: 全量回归 + R4 证据 + tasks 勾选

**Files:**
- Modify: `openspec/changes/compiler-prompt-retry-e2e/tasks.md`（勾选）
- Modify: `openspec/changes/compiler-prompt-retry-e2e/design.md`（回填 R4 证据：base SHA + kernel 零 diff 双证据）

- [ ] **Step 1: Write the failing test**

无新增测试（回归关卡）；以命令判定。

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p 'test_*.py'`
Expected: 失败（若任一子套件红）

- [ ] **Step 3: Write minimal implementation**

回填 design.md §「R4 证据」：

```markdown
## R4 证据（执行时回填）

- base SHA：`<worktree 创建时的 HEAD>`
- `git diff --name-only <base>...HEAD -- compiler/kernel`：空
- `git ls-files --others --exclude-standard -- compiler/kernel`：空
```

- [ ] **Step 4: Run test to verify it passes**

Run:
```bash
python3 -m unittest discover -s compiler/tests -p 'test_*.py'
python3 -m unittest discover -s workflow-transformer/design/tests -p 'test_*.py'
python3 -m unittest discover -s workflow-transformer/plan/tests -p 'test_*.py'
python3 -m unittest discover -s workflow-transformer/exec/tests -p 'test_*.py'
sha256sum -c compiler/fixtures/SHA256SUMS
```
Expected: 全部 OK；用例数不低于 258 / 126 / 21 / 16；无 skipped；`SHA256SUMS` 6/6 OK；kernel 零 diff（两条命令均空）

- [ ] **Step 5: Defer commit**

按仓库约定，execute 阶段不逐任务 commit；所有变更将在 archive 阶段统一提交。

---

## 自检（写完即查）

1. **Spec 覆盖**：R1 → Task 1/2/3；R2 → Task 3/7；R3 → Task 4/6；R4 → Task 6；R5 → Task 5/6；R6 → Task 8；R7 → Task 7；R8 → Task 8/9。✔ 无空缺。
2. **占位符扫描**：无 TBD/TODO/「类似 Task N」；每个 Step 都给出可执行命令或代码。
3. **类型一致性**：`produce_failure_items(report, *, level="L2")` / `run_prompt_attempts(attempt_fn, *, max_attempts=3)` / `filter_failure_items(items, *, visible_targets, hidden_markers)` / `project_role_scope(role, graph, allowlist, *, selected_choices=None)` 的名字与签名在各 Task 间一致。
4. **边界自检**：kernel 零 diff（F1）；`live_e2e_test` 的遗留登记；`model_retry` 不写；A2（kernel 测试后端）禁用；短 id 不进 marker（Task 7 结论登记）。

---

## 实施偏差记录（2026-12-18，实施期回填）

| # | 计划写法 | 实际实现 | 原因 |
|---|---|---|---|
| 1 | Task 3 的「不 import validate / kernel」用子串断言 | 改为**AST 级**导入检查（`ast.parse` 收集模块级 import 名） | 子串断言被模块 docstring 里的「不 import validate」字样误判 ⇒ 假红 |
| 2 | Task 4 的 `main()` 只交付 CLI 骨架 | `main()` 完成**真实装配**（读图 → 校验 → 产失败项 → 过滤 → `PromptCall(k3=…)` → `run()`），并新增 `build_domain_attempt_fn` | 门禁的「真实调用点」判据要求生产者被**产品入口**消费；骨架版不足以证明接线 |
| 3 | Task 6 的证据字段名 `prompt_sha256`（原始字节哈希） | 改名 `normalized_prompt_sha256`（**掩码后**字节哈希：run_id / attempt 归一） | 模板含 `{{run_id}}`/`{{attempt}}` ⇒ 原始字节随运行变化，跨运行不可比（metis 已指出该判据无判别力） |
| 4 | Task 6 的「同一命令两次结果一致」比对整份 events.jsonl | 只比对**确定性子集**（掩码后 prompt 字节 + K3 内容 + attempt 序列） | `llm_api` 的 `session_id` 依对象地址、`capability_probe` 含随机端口 ⇒ 整份比对必红 |
| 5 | Task 7 的逐角色断言「可见失败项数 = 1」 | 改为「**期望值 = 该角色可见范围内则 1，否则 0**」（`auditor` 读集为空 ⇒ 0） | 计划原写法对 `auditor` 恒假（范围外 target 被层 1 过滤是结构性不可见，不是误伤） |
| 6 | Task 9 的证据回填位置在 design.md 独立段 | 落在 design.md §5「R4 证据」 | 与上一 change 的 design.md 形态一致 |
| 7 | 门禁「证据新鲜度」需覆盖 5 个域侧源文件 | **13 个**（5 个域侧 + `role_read_allowlist.json` + design prompt 包 manifest/两个模板 + `compiler/kernel/prompt/` 的 `canonical.py`/`manifest.json`/`renderer.py`/`assets/k1_protocol.txt`）；E2E 侧加**覆盖自锁**（记录集合必须等于 `EVIDENCE_SOURCES`） | critic 第 1 轮 BLOCKER-3：只覆盖 5 个文件时，改模板 / 读集 / 内核装配都能让证据「看起来新鲜」⇒ 判据有洞 |
| 8 | Task 5 门禁判定「生产者有调用点」 | **AST 级**：`ast.parse` 后找 `ast.Call` 节点（`Name`/`Attribute` 均认），注释与字符串**不算** | 门禁不 import 生产器（避免 sibling import 的加载顺序问题）；critic BLOCKER-3 指出纯子串扫描可被一行注释平凡满足 ⇒ 升级为 AST |
| 9 | Task 4 的 `main()` 由调用方保证 `PYTHONPATH=compiler` | `main()` 内**自带** `sys.path` 注入（`<repo>/compiler`） | 产品入口必须能直接 `python3 prompt_retry.py …` 跑起来；`compiler/tests/test_prompt_retry_cli.py` 以**子进程不设 PYTHONPATH** 验证 |
| 10 | Task 5 的 `main()` 只做「有调用点」的静态证明 | 新增 `compiler/tests/test_prompt_retry_cli.py` 实际跑 CLI 两轮 | critic BLOCKER-3：`main()` 未被任何测试执行 ⇒ 静态判据可被空壳满足；CLI 测试同时断言 K2 非硬编码 + 读集取自真源 |
| 11 | Task 3/6 的 `validate.py` 生产链「在真实输入上产出失败项」只用手搓 `Report` 验证 | 补 `test_real_validator_produces_failure_items`（真实 `validate.validate()` 对删掉 `realizes` 边的图 ⇒ ≥1 条失败项） | critic BLOCKER-1：手搓 Report 绕过了「37 处 `rep.fail` 是否真的带靶向元数据」这一环 |
