# live-e2e-runtime-guards Implementation Plan

> **For agentic workers:** Implement this plan task-by-task, following the TDD 5-step structure below. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为 `examples/design-e2e` 与 `examples/knowledge-e2e` 补齐共享运行时守卫：`backend_error` 分类、统一 session 预算（发起即计）、`run_id` 防覆盖与唯一命名、CLI 选项对齐（`--timeout`/`--max-sessions`）。

**Architecture:** 共享层 `examples/live_common.py` 提供 `BudgetExceeded`、`SessionBudget`、`resolve_max_sessions`、`validate_run_id`、`new_run_id`；两个示例 harness 消费这些 helper，并在 `run_case` 内做失败分类/预算终止/目录防覆盖；两个 `run_live.py` 负责参数校验、run_id 预检与退出码（配置/参数错误 exit 2）。不触碰 `compiler/kernel/**`、`compiler/domains/**`、`workflow-transformer/**`。

**Tech Stack:** Python 3.12 stdlib（`unittest`、`argparse`、`pathlib`、`uuid`、`itertools`），既有测试发现入口 `python3 -m unittest ...`；无新增第三方依赖。

---

## File Structure

### Production Code

| File | Responsibility |
|---|---|
| `examples/live_common.py` | 共享凭据/调用/证据/运行时 helper：新增 `BudgetExceeded`、`SessionBudget`、`resolve_max_sessions`、`validate_run_id`、`new_run_id` |
| `examples/knowledge-e2e/harness.py` | knowledge 编排：`backend_error` 分类、session 预算、run_id 生成与防覆盖、`_finalize` 记录 `max_sessions` |
| `examples/knowledge-e2e/run_live.py` | knowledge CLI：`--timeout`/`--max-sessions`、run_id 预检与一致性、参数/配置错误 exit 2 |
| `examples/design-e2e/harness.py` | design 编排：改用共享预算/异常/`new_run_id`，计数改为发起即计 |
| `examples/design-e2e/run_live.py` | design CLI：非法 `--timeout`/`--max-sessions`/run_id/目录冲突 exit 2（与 knowledge 对齐） |
| `examples/design-e2e/README.md`、`examples/knowledge-e2e/README.md` | 选项与失败分类说明同步 |

### Tests

| File | Responsibility |
|---|---|
| `compiler/tests/test_live_common.py` | `SessionBudget`、`resolve_max_sessions`、`new_run_id`、`validate_run_id` 的离线测试 |
| `compiler/tests/test_knowledge_example_harness.py` | `backend_error` 分类、预算截断/边界、run_id 防覆盖、CLI 机判测试 |
| `compiler/tests/test_design_example_harness.py`（新建） | design 预算/计数口径/run_id 行为回归 + CLI 参数校验测试 |

---

### Task 1: 共享层运行时 helper（`examples/live_common.py`）

**Files:**
- Modify: `examples/live_common.py`
- Test: `compiler/tests/test_live_common.py`

- [x] **Step 1: Write the failing tests**

在 `compiler/tests/test_live_common.py` 追加：

```python
import uuid  # noqa: F401 (保留导入位置说明；若实现用 uuid 则测试不直接依赖)


class RuntimeHelperTests(unittest.TestCase):
    def test_session_budget_consumes_before_call_and_raises_at_limit(self):
        b = live_common.SessionBudget(2)
        b.consume()
        b.consume()
        self.assertEqual(b.sessions, 2)
        with self.assertRaises(live_common.BudgetExceeded):
            b.consume()
        self.assertEqual(b.sessions, 2)

    def test_session_budget_zero_is_valid_and_rejects_negative(self):
        b = live_common.SessionBudget(0)
        with self.assertRaises(live_common.BudgetExceeded):
            b.consume()
        with self.assertRaises(live_common.LiveConfigError):
            live_common.SessionBudget(-1)

    def test_resolve_max_sessions_precedence_and_validation(self):
        self.assertEqual(9, live_common.resolve_max_sessions(None, None))
        self.assertEqual(3, live_common.resolve_max_sessions(None, "3"))
        self.assertEqual(2, live_common.resolve_max_sessions(2, "3"))
        self.assertEqual(0, live_common.resolve_max_sessions(0, "3"))
        with self.assertRaises(live_common.LiveConfigError):
            live_common.resolve_max_sessions(None, "abc")
        with self.assertRaises(live_common.LiveConfigError):
            live_common.resolve_max_sessions(None, "-1")

    def test_new_run_id_unique_and_validate_rejects_unsafe_values(self):
        a = live_common.new_run_id("doc-single")
        b = live_common.new_run_id("doc-single")
        self.assertNotEqual(a, b)
        self.assertTrue(a.startswith("doc-single-"))
        for bad in ("", "a/b", "../x", "/abs", "a\\b", "a\x00b"):
            with self.assertRaises(live_common.LiveConfigError):
                live_common.validate_run_id(bad)
        self.assertEqual("ok-1", live_common.validate_run_id("ok-1"))
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `python3 -m unittest compiler.tests.test_live_common -v`
Expected: FAIL（`SessionBudget` / `resolve_max_sessions` / `new_run_id` / `validate_run_id` 不存在 → AttributeError）。

- [x] **Step 3: Write the minimal implementation**

在 `examples/live_common.py` 顶部补充 `itertools`、`uuid` import，并新增：

```python
class BudgetExceeded(Exception):
    """模型调用 session 预算耗尽。"""


class SessionBudget:
    """简单 session 预算：发起即计（调用前 consume，失败也计）。"""

    def __init__(self, max_sessions: int):
        if (not isinstance(max_sessions, int) or isinstance(max_sessions, bool)
                or max_sessions < 0):
            raise LiveConfigError("max_sessions 必须是非负整数：%r" % (max_sessions,))
        self.max_sessions = max_sessions
        self.sessions = 0

    def consume(self) -> None:
        if self.sessions >= self.max_sessions:
            raise BudgetExceeded(
                "模型调用 session 数已达上限 %d（ADR-002 §4.1：重试 = 新 session，计入）"
                % self.max_sessions)
        self.sessions += 1


def resolve_max_sessions(cli_value=None, env_value=None, default: int = 9) -> int:
    """CLI > E2E_MAX_SESSIONS > default；非法值抛 LiveConfigError。"""
    if cli_value is not None:
        value, source = cli_value, "--max-sessions"
    else:
        raw = env_value if env_value is not None else os.environ.get("E2E_MAX_SESSIONS")
        if raw is None or str(raw).strip() == "":
            value, source = default, "default"
        else:
            try:
                value = int(str(raw).strip())
            except ValueError as exc:
                raise LiveConfigError("E2E_MAX_SESSIONS 必须是非负整数：%r" % (raw,)) from exc
            source = "E2E_MAX_SESSIONS"
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise LiveConfigError("%s 必须是非负整数：%r" % (source, value))
    return value


_RUN_ID_COUNTER = itertools.count()


def validate_run_id(run_id: str) -> str:
    """拒绝空串 / 绝对路径 / 路径分隔符 / .. / NUL，防止逃逸 RUNS_ROOT。"""
    if not isinstance(run_id, str) or not run_id:
        raise LiveConfigError("run_id 不能为空")
    if (run_id in (".", "..") or "/" in run_id or "\\" in run_id
            or "\x00" in run_id or pathlib.PurePath(run_id).is_absolute()):
        raise LiveConfigError("run_id 非法：%r" % (run_id,))
    return run_id


def new_run_id(case_id: str) -> str:
    """UTC 时间戳 + pid + 计数器 + 短 uuid；同进程同秒连续调用不碰撞。"""
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S")
    return "%s-%s-%d-%d-%s" % (case_id, stamp, os.getpid(),
                               next(_RUN_ID_COUNTER), uuid.uuid4().hex[:6])
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `python3 -m unittest compiler.tests.test_live_common -v`
Expected: PASS（含原有用例）。

- [x] **Step 5: Defer commit**

按仓库约定，P2 execute 阶段不逐任务 commit；变更留待 archive 阶段统一提交（`COMMIT_IN_EXECUTE=yes` 除外）。

---

### Task 2: knowledge harness（backend_error / session budget / run_id 防覆盖）

**Files:**
- Modify: `examples/knowledge-e2e/harness.py`
- Test: `compiler/tests/test_knowledge_example_harness.py`

- [x] **Step 1: Write the failing tests**

在 `compiler/tests/test_knowledge_example_harness.py` 追加（使用既有 `HarnessTestBase` 的临时 `RUNS_ROOT`）：

```python
class RuntimeGuardTests(HarnessTestBase):
    def test_backend_error_not_patch_invalid_and_terminates(self):
        calls = []

        def answerer(*, graph, question, attempt, failure_items, prompt):
            calls.append(question["id"])
            raise harness.LiveBackendError("backend down")

        run = harness.run_case(self.case("doc-multi"), answerer=answerer,
                               run_id="backend-err", max_attempts=3)
        self.assertEqual("backend_error", run["classification"])
        self.assertEqual(["q1"], calls)  # 终止整个 run，不再调用 q2
        item = run["failure_items"][0]
        self.assertEqual(("BACKEND_ERROR", "run", "llm-api"),
                         (item["code"], item["target"], item["field"]))
        self.assertTrue(item["reason"])

    def test_budget_exhaustion_stops_before_extra_call(self):
        calls = []

        def answerer(*, graph, question, attempt, failure_items, prompt):
            calls.append(question["id"])
            p = _candidate_passages(graph, question["id"])[0]
            return _ops_for(question["id"], attempt,
                            _answer_node(question["id"], attempt, p["id"], p["text"][:20]))

        run = harness.run_case(self.case("doc-multi"), answerer=answerer,
                               run_id="budget-1", max_sessions=1)
        self.assertEqual("budget_exceeded", run["classification"])
        self.assertLessEqual(len(calls), 1)
        self.assertEqual(1, run["model_calls"]["sessions"])
        self.assertEqual(1, run["model_calls"]["max_sessions"])
        self.assertEqual("BUDGET_EXCEEDED", run["failure_items"][0]["code"])

    def test_run_id_reuse_rejected_without_side_effects(self):
        harness.run_case(self.case("doc-single"), run_id="dup")
        run_dir = harness.RUNS_ROOT / "dup"
        before = {p.name: p.read_bytes() for p in run_dir.rglob("*") if p.is_file()}
        called = []

        def answerer(**kwargs):
            called.append(1)
            return {"ops": []}

        with self.assertRaises(FileExistsError):
            harness.run_case(self.case("doc-single"), answerer=answerer, run_id="dup")
        self.assertEqual([], called)
        after = {p.name: p.read_bytes() for p in run_dir.rglob("*") if p.is_file()}
        self.assertEqual(before, after)
```

> 现有测试中 `run_case(...)` 全部显式传 `run_id`，新增 `run_id=None` 默认生成不会破坏它们；若多个测试共享同一临时 `RUNS_ROOT` 且 run_id 相同，按 `HarnessTestBase` 每测试独立 temp dir 即可隔离。

- [x] **Step 2: Run the tests to verify they fail**

Run: `python3 -m unittest compiler.tests.test_knowledge_example_harness.RuntimeGuardTests -v`
Expected: FAIL（`LiveBackendError` 不存在 / 仍为 `patch_invalid` / 无 `budget_exceeded` / 重复 `run_id` 未拒绝）。

- [x] **Step 3: Write the minimal implementation**

在 `examples/knowledge-e2e/harness.py`：

1. 从 `live_common` 导入 `BudgetExceeded`、`SessionBudget`、`LiveBackendError`、`new_run_id`、`resolve_max_sessions`、`validate_run_id`。
2. `run_case` 签名改为：
   ```python
   def run_case(case_path: pathlib.Path, *, answerer: Callable[..., dict] | None = None,
                run_id: str | None = None, max_attempts: int = 3,
                max_sessions: int | None = None,
                ingest_fn: Callable[[list[dict]], dict] | None = None) -> dict:
   ```
3. 进入 run 前解析并校验：
   ```python
   run_id = validate_run_id(run_id or new_run_id(case_path.parent.name))
   max_sessions = resolve_max_sessions(cli_value=max_sessions)
   out_dir = RUNS_ROOT / run_id
   out_dir.mkdir(parents=True, exist_ok=False)
   budget = SessionBudget(max_sessions)
   ```
   （`resolve_max_sessions` 抛 `LiveConfigError` 时返回 `config_error` 且 0 次调用：在 `mkdir` 前先解析，或用 `try/except LiveConfigError` 落 `_finalize(... classification="config_error", failure_items=[{"code":"CONFIG","target":"run","field":"max_sessions","reason":str(e)}], model_sessions=0, max_sessions=0)`；`out_dir` 仅在合法配置后创建。）
4. 在每题 attempt 循环中，用预算替代 `model_sessions += 1`：
   ```python
   try:
       budget.consume()
   except BudgetExceeded as exc:
       item = {"code": "BUDGET_EXCEEDED", "target": "run", "field": "sessions",
               "reason": str(exc)}
       return _finalize(out_dir, graph, classification="budget_exceeded",
                        failure_items=[item], clock=clock,
                        model_sessions=budget.sessions,
                        max_sessions=budget.max_sessions,
                        failure_code_distribution=failure_code_distribution,
                        events=events)
   ```
5. answerer 调用点拆出 `LiveBackendError` 分支（在 `except Exception` 之前）：
   ```python
   except LiveBackendError as e:
       item = {"code": "BACKEND_ERROR", "target": "run", "field": "llm-api",
               "reason": str(e)}
       events.append({"event": "s2_attempt", "question_id": qid,
                      "attempt": attempt, "accepted": False, "error": str(e)})
       return _finalize(out_dir, graph, classification="backend_error",
                        failure_items=[item], clock=clock,
                        model_sessions=budget.sessions,
                        max_sessions=budget.max_sessions,
                        failure_code_distribution=failure_code_distribution,
                        events=events)
   ```
   （`except Exception` 仍归 `patch_invalid`；不再有 `q_class = "backend_error"` 的误归类。）
6. `_finalize` 增加 `max_sessions: int` 参数并写 `"model_calls": {"sessions": model_sessions, "max_sessions": max_sessions}`；所有 `_finalize` 调用点补传 `max_sessions`（配置失败路径传 `0`）。
7. `run_live.py` 构造 answerer 用的 run_id 与传给 `run_case` 的 run_id 由调用方统一提供（见 Task 3）；`run_case` 自身只负责校验/拒绝覆盖。

- [x] **Step 4: Run the tests to verify they pass**

Run: `python3 -m unittest compiler.tests.test_knowledge_example_harness -v`
Expected: PASS（含全部既有 knowledge harness 测试；`run_id` 显式传入的旧测试不受影响）。

- [x] **Step 5: Defer commit**

同 Task 1（P2 execute 不逐任务 commit）。

---

### Task 3: knowledge `run_live.py` CLI 对齐

**Files:**
- Modify: `examples/knowledge-e2e/run_live.py`
- Test: `compiler/tests/test_knowledge_example_harness.py`

- [x] **Step 1: Write the failing tests**

追加 CLI 机判测试（用 `subprocess` 调脚本，环境清空 `E2E_LLM_*`；mock 路径用 `unittest.mock` 在进程内 monkeypatch `run_live.harness`）：

```python
class KnowledgeCliTests(unittest.TestCase):
    def _run(self, *args, env=None):
        import subprocess, os, pathlib
        root = pathlib.Path(__file__).resolve().parents[2]
        full_env = {k: v for k, v in os.environ.items() if not k.startswith("E2E_LLM_")}
        full_env.update(env or {})
        return subprocess.run(
            [sys.executable, str(root / "examples/knowledge-e2e/run_live.py"), *args],
            capture_output=True, text=True, env=full_env)

    def test_help_has_timeout_and_max_sessions(self):
        p = self._run("--help")
        self.assertEqual(0, p.returncode)
        self.assertIn("--timeout", p.stdout)
        self.assertIn("--max-sessions", p.stdout)

    def test_list_does_not_require_credentials(self):
        self.assertEqual(0, self._run("--list").returncode)

    def test_invalid_timeout_and_max_sessions_exit_2(self):
        self.assertEqual(2, self._run("--case", "doc-single", "--timeout", "0").returncode)
        self.assertEqual(2, self._run("--case", "doc-single", "--max-sessions", "-1").returncode)

    def test_cli_timeout_and_max_sessions_forwarded(self):
        import importlib.util, pathlib, tempfile, os
        from unittest import mock
        root = pathlib.Path(__file__).resolve().parents[2]
        spec = importlib.util.spec_from_file_location(
            "knowledge_run_live", root / "examples/knowledge-e2e/run_live.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        cfg = {"endpoint": "e", "api_key": "k", "provider": "p", "model": "m", "timeout": 33.0}
        captured = {}
        with mock.patch.dict(os.environ, {k: "1" for k in (
                "E2E_LLM_ENDPOINT", "E2E_LLM_API_KEY", "E2E_LLM_PROVIDER", "E2E_LLM_MODEL")}):
            with mock.patch.object(mod.harness, "load_llm_config",
                                   lambda timeout=None: (captured.setdefault("timeout", timeout), cfg)[1]):
                def fake_run_case(case_path, *, answerer, run_id, max_attempts, max_sessions=None):
                    captured["run_id"] = run_id
                    captured["max_sessions"] = max_sessions
                    return {"classification": "ok", "model_calls": {"sessions": 1}}
                with mock.patch.object(mod.harness, "run_case", fake_run_case), \
                     mock.patch.object(mod.harness, "make_live_answerer",
                                       lambda cfg, run_id_prefix="": (lambda **kw: {"ops": []})):
                    rc = mod.main(["--case", "doc-single", "--timeout", "33",
                                   "--max-sessions", "2", "--run-id", "cli-check"])
        self.assertEqual(0, rc)
        self.assertEqual(33.0, captured["timeout"])
        self.assertEqual(2, captured["max_sessions"])
        self.assertEqual("cli-check", captured["run_id"])
```

> 注：monkeypatch 场景需确保 `run_live.main` 不实际创建/写入 RUNS_ROOT（fake `run_case` 不做 IO；`make_live_answerer` 被替换）；若实现里 `main` 对 `--promote-evidence` 做 IO，测试不要传该参数。

- [x] **Step 2: Run the tests to verify they fail**

Run: `python3 -m unittest compiler.tests.test_knowledge_example_harness.KnowledgeCliTests -v`
Expected: FAIL（缺 `--timeout`/`--max-sessions` 参数、非法值未 exit 2）。

- [x] **Step 3: Write the minimal implementation**

修改 `examples/knowledge-e2e/run_live.py`：

1. `argparse` 增加：
   ```python
   ap.add_argument("--max-sessions", type=int, default=None,
                   help="单用例模型调用 session 上限（默认 E2E_MAX_SESSIONS 或 9）")
   ap.add_argument("--timeout", type=float, default=None,
                   help="单次模型调用超时秒数（默认 E2E_LLM_TIMEOUT 或 120）")
   ```
2. 在读取凭据前校验参数（`--list` 仍先返回 0）：
   ```python
   if args.timeout is not None and args.timeout <= 0:
       print("--timeout 必须 > 0", file=sys.stderr); return 2
   if args.max_sessions is not None and args.max_sessions < 0:
       print("--max-sessions 必须 >= 0", file=sys.stderr); return 2
   ```
   `argparse` 的 `type=int/float` 已保证非数字参数以 exit 2 失败（argparse 原生行为）。
3. `cfg = harness.load_llm_config(timeout=args.timeout)`（捕获 `harness.LiveConfigError` 仍打印并 return 2）。
4. 解析并校验预算（非法 `E2E_MAX_SESSIONS` 归配置错误 exit 2）：
   ```python
   try:
       max_sessions = harness.resolve_max_sessions(args.max_sessions)
   except harness.LiveConfigError as exc:
       print(str(exc), file=sys.stderr); return 2
   ```
5. 每个 case 的 run_id 在该 case 构造 answerer 之前确定：
   ```python
   multiple = len(selected) > 1
   for case_id in selected:
       if args.run_id:
           run_id = f"{args.run_id}-{case_id}" if multiple else args.run_id
       else:
           run_id = harness.new_run_id(case_id)
       try:
           harness.validate_run_id(run_id)
       except harness.LiveConfigError as exc:
           print(str(exc), file=sys.stderr); return 2
       if (pathlib.Path(harness.RUNS_ROOT) / run_id).exists():
           print(f"run 目录已存在：{run_id}", file=sys.stderr); return 2
       answerer = harness.make_live_answerer(cfg, run_id_prefix=run_id)
       try:
           run = harness.run_case(harness.case_path(case_id), answerer=answerer,
                                  run_id=run_id, max_attempts=args.max_attempts,
                                  max_sessions=max_sessions)
       except FileExistsError as exc:
           print(f"run 目录已存在：{exc}", file=sys.stderr); return 2
       except Exception as exc:  # noqa: BLE001 - CLI 汇总
           print(f"[FAIL] {case_id} 运行异常：{exc}", file=sys.stderr)
           all_ok = False
           continue
       ...
   ```
   （`--all` 时每个 case 用 `new_run_id(case_id)` 生成独立 id；显式 `--run-id` + 多 case 保持既有 `-<case>` 后缀行为。）
6. `--help` 自动包含新参数；保持无 `--backend`。

- [x] **Step 4: Run the tests to verify they pass**

Run: `python3 -m unittest compiler.tests.test_knowledge_example_harness -v`
Expected: PASS（CLI 测试 + 既有 harness 测试）。

- [x] **Step 5: Defer commit**

同 Task 1。

---

### Task 4: design-e2e 对齐（共享预算/发起即计/run_id + CLI 校验）

**Files:**
- Modify: `examples/design-e2e/harness.py`
- Modify: `examples/design-e2e/run_live.py`
- Test: `compiler/tests/test_design_example_harness.py`（新建）

- [x] **Step 1: Write the failing tests**

新建 `compiler/tests/test_design_example_harness.py`：

```python
import importlib.util
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
EX = ROOT / "examples" / "design-e2e"


def _load():
    spec = importlib.util.spec_from_file_location("design_example_harness", EX / "harness.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class DesignRuntimeGuardTests(unittest.TestCase):
    def setUp(self):
        self.h = _load()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_failed_model_call_counts_session_before_call(self):
        # 发起即计：call_llm_api 抛 LiveBackendError 也要消耗 1 个 session
        cfg = {"endpoint": "e", "api_key": "k", "provider": "p", "model": "m", "timeout": 1.0}
        case = self.h.load_case("notes-offline")
        with tempfile.TemporaryDirectory() as d:
            run_dir = pathlib.Path(d) / "run"
            run_dir.mkdir()
            ctx = self.h.RunContext(case, cfg, "run-1", run_dir, 3, 2)
            phase = self.h._phases()[0]
            prompt = "test prompt"
            with mock.patch.object(self.h, "call_llm_api",
                                   side_effect=self.h.LiveBackendError("backend down")):
                with self.assertRaises(self.h.LiveBackendError):
                    self.h._call_model(ctx, phase, 1, prompt)
            self.assertEqual(1, ctx.budget.sessions)

    def test_budget_exhausted_before_second_real_call(self):
        cfg = {"endpoint": "e", "api_key": "k", "provider": "p", "model": "m", "timeout": 1.0}
        case = self.h.load_case("notes-offline")
        with tempfile.TemporaryDirectory() as d:
            run_dir = pathlib.Path(d) / "run"
            run_dir.mkdir()
            ctx = self.h.RunContext(case, cfg, "run-2", run_dir, 3, 0)
            phase = self.h._phases()[0]
            with mock.patch.object(self.h, "call_llm_api") as call:
                with self.assertRaises(self.h.BudgetExceeded):
                    self.h._call_model(ctx, phase, 1, "p")
                call.assert_not_called()


class DesignCliValidationTests(unittest.TestCase):
    def _run(self, *args):
        import os, subprocess
        env = {k: v for k, v in os.environ.items() if not k.startswith("E2E_LLM_")}
        return subprocess.run([sys.executable, str(EX / "run_live.py"), *args],
                              capture_output=True, text=True, env=env)

    def test_invalid_timeout_and_max_sessions_exit_2(self):
        self.assertEqual(2, self._run("--case", "notes-offline", "--timeout", "0").returncode)
        self.assertEqual(2, self._run("--case", "notes-offline", "--max-sessions", "-1").returncode)
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `python3 -m unittest compiler.tests.test_design_example_harness -v`
Expected: FAIL（无 `ctx.budget` / 无 `BudgetExceeded` 共享导入 / fail-call 未计 session / CLI 非法值未 exit 2）。

- [x] **Step 3: Write the minimal implementation**

修改 `examples/design-e2e/harness.py`：

1. 从 `live_common` 导入 `BudgetExceeded`、`SessionBudget`、`new_run_id`、`resolve_max_sessions`、`validate_run_id`；删除本地 `class BudgetExceeded`。
2. `RunContext.__init__`：
   ```python
   self.max_sessions = max_sessions
   self.budget = SessionBudget(max_sessions)
   ```
   （保留 `self.session_count` 改为只读/通过 `budget.sessions` 访问：可直接替换所有 `ctx.session_count` 为 `ctx.budget.sessions`。）
3. `_call_model`：在 cache 分支之后、`call_llm_api` 之前调用 `ctx.budget.consume()`；删除 `if ctx.session_count >= ctx.max_sessions: raise ...` 与 `ctx.session_count += 1`（成功/失败均由 `consume()` 计）。
4. `run_case`：
   - 默认 id：`if not run_id: run_id = new_run_id(case_id)`；`run_id = validate_run_id(run_id)`（非法抛 `LiveConfigError`）；
   - 预算解析移入 `try` 内或前置捕获：使用 `max_sessions = resolve_max_sessions(cli_value=max_sessions)`；
   - `RunContext` 构造移到 `try` 内（或在 `LiveConfigError` 分支安全访问 `ctx`）；`except LiveConfigError` 落 `config_error`；
   - summary 中 `model_calls.sessions` 用 `ctx.budget.sessions`；`max_sessions` 保持 `ctx.max_sessions`。
5. `run_live.py`：在配置加载前校验 `--timeout <= 0` / `--max-sessions < 0` → exit 2；每个 case 前校验显式 `--run-id` 合法 + `run_dir` 不存在 → 否则 exit 2（与 knowledge 同口径）；其余 `--timeout`/`--max-sessions` 行为保持。

- [x] **Step 4: Run the tests to verify they pass**

Run: `python3 -m unittest compiler.tests.test_design_example_harness -v`
Expected: PASS。

- [x] **Step 5: Defer commit**

同 Task 1。

---

### Task 5: 文档同步与全量回归

**Files:**
- Modify: `examples/design-e2e/README.md`
- Modify: `examples/knowledge-e2e/README.md`
- Optionally: `examples/README.md`（若共享层说明需补 `--timeout`/`--max-sessions` 语义）

- [x] **Step 1: Update docs**

在两个 README 的「运行」或「凭据」段补充：
- knowledge 支持 `--timeout`、`--max-sessions`（与 design 同义；缺省读 `E2E_LLM_TIMEOUT` / `E2E_MAX_SESSIONS` / 9）；
- 失败分类说明：`backend_error`（后端/台账失败，终止）与 `patch_invalid`（模型输出非法）区分；`budget_exceeded`（session 预算耗尽）；
- run_id 默认生成与重复 `run_id` 拒绝行为；`--list` 无需凭据；配置/参数错误 exit 2。

- [x] **Step 2: Record architecture-doc follow-up ownership**

在 `openspec/changes/live-e2e-runtime-guards/tasks.md` 或验收记录中登记：`docs/architecture/knowledge-e2e-stage-validation.md` §5 表补 `backend_error` / `budget_exceeded` 触发行属 **architect** 同步（不静默缺省；若验收前未同步，记录 follow-up 归属）。

- [x] **Step 3: Run full regression**

Run:
```bash
python3 -m unittest discover -s compiler/tests -q
python3 -m unittest discover -s workflow-transformer/knowledge/tests -q
python3 -m unittest discover -s workflow-transformer/design/tests -q
python3 -m unittest discover -s workflow-transformer/plan/tests -q
python3 -m unittest discover -s workflow-transformer/exec/tests -q
sha256sum -c compiler/fixtures/SHA256SUMS
python3 -m pyflakes examples/live_common.py examples/design-e2e/*.py examples/knowledge-e2e/*.py
```
Expected: 全部 OK；compiler/tests 用例数不低于合并后当前基线（含已提交的 `test_live_common.py` 与新增 `test_design_example_harness.py`）；无新增 skip；`sha256sum` 全 OK。

- [x] **Step 4: Run CLI boundary smoke**

Run（清空 `E2E_LLM_*`，无需真实凭据）：
```bash
python3 examples/knowledge-e2e/run_live.py --list
python3 examples/design-e2e/run_live.py --list
python3 examples/knowledge-e2e/run_live.py --case doc-single
python3 examples/knowledge-e2e/run_live.py --case doc-single --timeout 0
python3 examples/design-e2e/run_live.py --case notes-offline --timeout 0
```
Expected: 两个 `--list` exit 0 且无需凭据；缺凭据的 `--case` exit 2；非法 `--timeout` exit 2。

- [x] **Step 5: Defer commit**

按仓库约定，变更在 archive 阶段统一提交（或 `COMMIT_IN_EXECUTE=yes` 时逐任务提交）。
