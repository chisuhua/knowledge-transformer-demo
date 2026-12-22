# design-created-at-normalization · design

> 依据：`.rddf/improvements/design-created-at-normalization.md`（固定输入 D1–D9 + Acceptance AC1–AC9）与 `docs/adr/ADR-design-004-created-at-normalization.md`（`Accepted`）。本文件定稿 D8 内「design.md 定稿」的细节，不改已定 D 决策的口径。

## 1. 时钟规范串与解析（`workflow-transformer/design/project.py`）

- 常量：
  ```python
  _CLOCK_RE = re.compile(
      r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,9}))?(Z|[+-]\d{2}:\d{2})$")
  _CANON_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
  ```
- `_normalize_clock(s) -> str`（`resolve_clock` 内部用）：
  1. 非 `str` 或 `s == ""` ⇒ `ProjectionError("INVALID_CLOCK", [{"clock": s}])`。
  2. `fullmatch(_CLOCK_RE)` 失败 ⇒ `INVALID_CLOCK`（自动拒小写 `t`/`z`、缺时区、`24:00`、`:60`、小数秒 0/10 位、含空白）。
  3. 时区：`Z` → offset 0；`±HH:MM` → `HH ≤ 23`、`MM ≤ 59` 且**拒 `-00:00`**（`+00:00` 合法）。
  4. 构造 `datetime.datetime(y, m, d, H, M, S)`（真实日期校验：2000 合法 / 1900 非法 / `2024-02-30` 非法）→ 失败 `INVALID_CLOCK`。
  5. UTC 转换：`dt - datetime.timedelta(minutes=offset_minutes)`；`OverflowError`/`ValueError`（如 `0001-01-01T00:00:00+01:00`）⇒ `INVALID_CLOCK`。
  6. 小数秒**丢弃**（向下截断；offset 为整分钟，与「UTC 转换后截断」等价）。
  7. 输出 `f"{utc.year:04d}-{utc.month:02d}-{utc.day:02d}T{utc.hour:02d}:{utc.minute:02d}:{utc.second:02d}Z"`（手写格式，避免 `strftime("%Y")` 对 <1000 年的平台差异）。
- `is_canonical_clock(s) -> bool`：`isinstance(s, str)` + `_CANON_RE.fullmatch(s)` + `datetime.datetime(...)` 构造成功（不归一、不改写）。
- `resolve_clock(clock=None, *, restored=None) -> str`：
  - `restored is not None`：
    - `not is_canonical_clock(restored)` ⇒ `INVALID_CLOCK`；
    - 显式 `clock` 非 `None`：`clock` 非 str/空串 ⇒ `INVALID_CLOCK`；`norm = _normalize_clock(clock)`；`norm != restored` ⇒ `INVALID_CLOCK`；否则返回 `restored`；
    - 否则若 `"PROJECT_CLOCK" in os.environ`：空串 ⇒ `INVALID_CLOCK`；`_normalize_clock(env) != restored` ⇒ `INVALID_CLOCK`；否则返回 `restored`；
    - 否则返回 `restored`。
  - 非重放：显式 `clock`（非 None）先校验 str/非空 → `_normalize_clock`；否则 `"PROJECT_CLOCK" in os.environ` → 空串 ⇒ `INVALID_CLOCK`，否则 `_normalize_clock(env)`；都无 ⇒ `MISSING_CLOCK`。
  - **不回退**：显式非法时不看 env，直接 `INVALID_CLOCK`。
- `project(graph_path, clock=None, *, restored=None)` / `project_stage` / `project_diagnose`：新增 keyword-only `restored=None`，传给 `resolve_clock`。
- 禁止 `datetime.now()/utcnow()/today()`（守卫按调用点判定，见 Task 7）。

## 2. 哈希域（`design/project.py`、`design/check_artifacts.py`、`knowledge/project.py`）

```python
def h(obj):
    if isinstance(obj, dict) and "created_at" in obj:
        obj = {k: v for k, v in obj.items() if k != "created_at"}   # 顶层浅拷贝，非变异
    return "sha256:" + hashlib.sha256(canon(obj).encode()).hexdigest()[:16]
```
- 顶层 `created_at` 剔除；**嵌套** `created_at` 仍参与哈希；输入对象不被修改。
- 黄金向量（三副本共用）：`{"id":"X-1","created_at":"2030-01-02T03:04:05Z","v":1,"nested":{"created_at":"other"}}` → `sha256:d3b0af9fbb6653b8`（换顶层 `created_at` 值结果不变）。
- 仅哈希图的副本（`handoff.py`、`check_handoff.py`、`check_ledgers.py`、`examples/design-e2e/harness.py::canon_hash`）**不改**、不纳入对照对。
- `knowledge/project.py`：`h` 同规则（knowledge 产物当前无 `created_at` ⇒ 防御性 no-op）；`resolve_clock` 同规范化/严格校验规则（复用同一实现？knowledge 可 import design? 跨域 import 不引入 — knowledge 现有独立实现；按 D4「同规则同向量」= 自带等价实现 + 黄金向量测试；不新增跨域 import）。
- `examples/knowledge-e2e/harness.py::resolve_clock` 委托 `kg_project.resolve_clock()`（单一实现），移除 `DEFAULT_CLOCK` 静默回退；`run_live.py` 与测试显式注入固定时钟。

## 3. `check_artifacts.py` §5 检查与稳定 FAIL 标识

- 终态 artifact = `artifacts/*.json` 中 `type` 属于既有映射者；**排除/判红** `stage_view`/`diagnostic`（打印 `FAIL` 并 rc=1）。空目录或 `spec` 缺失 ⇒ 明确 FAIL（不得 `KeyError`）。非 `.json` 忽略。
- 期望 `inputs` 边集合（按 `artifact_id`）：
  - `spec`: `[]`
  - `driver-set`: `{spec.id}`
  - `intent-brief`: `{driver-set.id}`
  - `option-*`: `{intent-brief.id}`
  - `decision-matrix`: `{driver-set.id} ∪ {option.id}`
  - `adr`: `{decision-matrix.id}`
  - `design`: `{adr.id}`
  - `arch-doc`: `{design.id}`（若存在 design）否则 `{adr.id}`
  - `work-breakdown`: `{arch-doc.id}`
  每份 artifact：`set(inputs[].artifact_id) == 期望集`（缺/多均 FAIL）+ 每条 `hash == h(upstream_obj)`。
- created_at：① 每份终态 artifact 为规范串（`is_canonical_clock` 规则内联）；② 全部终态 artifact 同值；③ ledger 检查：
  - ledger 路径 = `<graph_dir>/events.jsonl`（与 `graph.json` 同目录）。
  - 不存在 / 无 `run_clock` ⇒ 跳过 ③（不失败）。
  - 解析失败（坏 JSON 行）⇒ FAIL `"台账 JSON 损坏"`。
  - `run_clock` 行：`clock = row.payload.clock`（兼容 `row.clock`）；非规范 ⇒ FAIL；同 `run_id` 重复 ⇒ FAIL；任一 `clock` 与 artifacts `created_at` 不等 ⇒ FAIL。
- 稳定 FAIL 标识（测试断言这些子串）：
  - `"created_at 非规范串"`、`"created_at 跨 artifact 不一致"`、`"created_at 与 run_clock 不一致"`
  - `"run_clock 非规范"`、`"run_clock 重复"`、`"台账 JSON 损坏"`
  - `"inputs 边集合不一致"`、`"inputs hash 不一致"`
  - `"非终态 artifact"`、`"artifacts 缺 spec"`
- 现有 `check(cond, msg)` 结构保留；新检查用 `check(False, "FAIL标识 ...")` 风格产出可断言文本。

## 4. kernel `ledger.py` + `runner.py`

- `compiler/kernel/ledger.py`：`EVENT_NAMES` 增 `"run_clock"`（可加常量 `EVENT_RUN_CLOCK = "run_clock"`）。
- `compiler/kernel/runner.py`：
  - `RunOptions.clock: str | None = None`；CLI `--clock` 传 `RunOptions.clock`。
  - kernel 内不做 RFC3339 归一（`ADR-design-011` AC2(i)：kernel 不得 import `workflow-transformer`）⇒ kernel 只接受**规范串**，非规范/空串 ⇒ `KernelError` 子类 `InvalidClock`（`code = "INVALID_CLOCK"`）；缺时钟 ⇒ `MissingClock`（`code = "MISSING_CLOCK"`）。在 `compiler/kernel/errors.py` 新增这两个子类（若白名单只允许 ledger.py + runner.py，则子类定义在 `runner.py` 内继承 `KernelError` 并覆写 `code`）。
  - 解析顺序（`run()` 内、**写任何事件前**先算好）：
    1. 读 `ledger.events()` 中 `run_id == options.run_id` 且 `event == "run_clock"` 的行：同 run_id 多条 ⇒ `INVALID_CLOCK`；`clock` 非规范 ⇒ `INVALID_CLOCK`；`restored = payload.clock`（或顶层 `clock`）。
    2. `explicit = options.clock`；`env = os.environ.get("PROJECT_CLOCK")`。
       - 优先级：显式 > `PROJECT_CLOCK` > 恢复值。
       - 若存在 `restored`：显式/env 若已设置（含空串）必须与 `restored` **字符串相等**，否则 `INVALID_CLOCK`；返回 `restored`（`source="restored"`）。
       - 否则取显式（如设）/ env（如设或空串⇒`INVALID_CLOCK`）/ 都没有 ⇒ `MISSING_CLOCK`；校验规范串（不合法 ⇒ `INVALID_CLOCK`）。
    3. 事件写入顺序：`capability_probe` → `run_clock`（payload `{"clock": <canonical>, "source": "injected"|"restored"}`）→ `run_started`。
  - 受影响调用点/测试：`compiler/tests/test_kernel_runner.py`（`_options` 补 `clock`；事件顺序断言改为 `events[0]=capability_probe`, `events[1]=run_clock`, `events[2]=run_started`）、`compiler/tests/test_prompt_retry_e2e.py`、`compiler/tests/test_prompt_runner.py`、`workflow-transformer/design/prompt_retry.py:132`、`compiler/tests/live_e2e_test.py:485`、`examples/live_common.py:236` 均显式传规范 `clock`。

## 5. 提交顺序与交付包刷新

- 提交 1（kernel 支持）→ 提交 2（design 域 project.py + check_artifacts.py + tests）→ 提交 3（knowledge 域 + harness/run_live/README + tests）→ 提交 4（守卫兼容 + 回归）→ 提交 5（**独立交付包刷新**）。
- 刷新：在临时树用固定注入串 `PROJECT_CLOCK=1970-01-01T00:00:00Z PYTHONDONTWRITEBYTECODE=1` 重投影五案例 artifacts；将产出写回工作树后提交；`U`/`E` 机判，预期 `E` ≈ 50 份 artifacts 全 `M`（5 份 `spec.json` 不变），5 份 `handoff.json` 不变不入。代码提交与刷新提交之间 `DeliveryFreshnessTest` HEAD 判据暂时红属预期；刷新提交后 HEAD 全绿。

## 6. 已知限制

- 小秒截断使不同亚秒输入归一为同串（接受）；旧 run 非规范 `run_clock` 重放 ⇒ `INVALID_CLOCK`；`inputs[].hash` 不覆盖 `created_at`（由 §5 检查补）；不声称不同规范时钟下逐字节一致。
- kernel 不做归一（只接受规范串）——归一是 domain `resolve_clock` 的职责（`ADR-design-011` AC2(i) 禁 kernel import domain）。
