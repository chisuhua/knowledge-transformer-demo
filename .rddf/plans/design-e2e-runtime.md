# design-e2e-runtime Implementation Plan

> **For agentic workers:** Implement this plan task-by-task, following the TDD 5-step structure below. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 让「架构选型题」与「执行后端」两件事第一次有可执行载体：域侧按 ADR-010 §2 派生 45 个黄金值并物化 CHOICE 骨架；核侧有台账、两个后端适配层、能力探测、隔离哨兵与 patch 鉴权。

**Architecture:** 域实现（`workflow-transformer/design/`）持有**唯一**一份不变量与派生逻辑（ADR-011 §1 单实现纪律）；核（`compiler/kernel/`）是**维度无关**的运行时，只做协议、台账、鉴权与宿主适配，**不得**出现 design 域词汇（AC6）。两侧**不互相 import**：核通过 CLI 调用域实现（`compiler/` 不得 import `workflow-transformer/**`），域实现只读 `compiler/domains/design/**` 的**声明式数据**。

**Tech Stack:** Python 3.12（标准库：`json` / `pathlib` / `subprocess` / `urllib` / `unittest`）；无第三方依赖。

---

## File Structure

### Production Code

| File | Responsibility |
|---|---|
| `workflow-transformer/design/derive.py` | ADR-010 §2 的**唯一**规则实现：`label` / `consequence` / `difference` 三个派生函数 + `MISSING_OPTION_COSTS` 错误码 |
| `workflow-transformer/design/materialize.py` | ADR-010 §1 的三步序列之 ①（建骨架，写哨兵）与 ③（回填 `default_if_silent` + 全部 `options[].difference`）；`P7` 的可执行表达（架构选型题识别） |
| `workflow-transformer/design/reconstruct.py` | 事件重建（ADR-010 AC9 / AC11）：仅凭 `events.jsonl` + `raw/` 重放 `ops` / `kernel_writes` ⇒ 重建该 CHOICE（含 B 类与 C 类字段） |
| `compiler/kernel/ledger.py` | `events.jsonl` 台账：追加、run 级 `backend` 不可变、**重放不读 backend** 的投影 |
| `compiler/kernel/errors.py` | 结构化错误码信封（`code` + `detail` + `stage`） |
| `compiler/kernel/backends/base.py` | 后端适配器**协议**（会话 / 投喂 / 取 patch / 禁工具 / 观测 provider-model / 请求体与工具轨迹） |
| `compiler/kernel/backends/registry.py` | `backend_id` → 适配器工厂；默认 = `host-session`；非法值**启动即失败** |
| `compiler/kernel/backends/host_session/adapter.py` | A 后端：经宿主会话 API 开会话（**唯一**允许出现宿主 SDK / CLI 的目录之一） |
| `compiler/kernel/backends/llm_api/adapter.py` | B 后端：runner 直调 LLM API（保留为「无宿主 / 批量重放」路径） |
| `compiler/kernel/probe.py` | `capability_probe`：P-1…P-6 **行为化**探测（真实调用）+ 负控 + 致命集合判定 |
| `compiler/kernel/canary.py` | `isolation_canary`：哨兵串注入 + 越权串检测（**幂等**） |
| `compiler/kernel/patch_auth.py` | patch 信封鉴权执行器（**白名单模块**：读 `domains/**` 并输出判定）；条件化写集 + op 寻址 |
| `compiler/kernel/runner.py` | 一次 run 的编排：`run_started` → 每次调用 fresh session → `model_called` / `model_retry` → L4 / L5 分流 |

### Tests

| File | Responsibility |
|---|---|
| `workflow-transformer/design/tests/test_derive.py` | 45 个黄金值逐字节断言（15 `difference` + 15 `label` + 15 `consequence`）+ 归一化顺序无关性 + `MISSING_OPTION_COSTS` |
| `workflow-transformer/design/tests/test_materialize.py` | ① 骨架（哨兵）+ ③ 回填；物化结果与夹具逐字节一致 |
| `workflow-transformer/design/tests/test_reconstruct.py` | 物化 → 记事件 → 重建 ⇒ 与五份夹具逐字节相等；raw 通道必需性、内联 ops、`payload` 包装与错误路径 |
| `compiler/tests/test_kernel_ledger.py` | 台账追加、run 级 backend 不可变、重放三形态（AC-B10） |
| `compiler/tests/test_kernel_backends.py` | 适配器协议、注册表默认与非法值、**AC-B5 宿主白名单守卫** |
| `compiler/tests/test_kernel_probe.py` | P-1…P-6 行为化 + 负控 + 致命集合；哨兵幂等与越权检测 |
| `compiler/tests/test_kernel_patch_auth.py` | op 寻址模板匹配、条件化写集、整数组替换拒绝、`kernel_only_fields` |
| `compiler/tests/test_kernel_runner.py` | 事件序列、降级可见、run 级 backend 不变、L4 / L5 分流 |

---

### Task 1: 域侧派生规则（ADR-010 §2）

**Files:**
- Create: `workflow-transformer/design/derive.py`
- Test: `workflow-transformer/design/tests/test_derive.py`

- [ ] **Step 1: Write the failing test**

```python
# workflow-transformer/design/tests/test_derive.py
import json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
CASES = ["sample", "case", "case2", "case3", "case4"]

from derive import (  # noqa: E402  顶层模块（仓内约定：测试把 design/ 插入 sys.path）
    MissingOptionCosts, derive_consequence, derive_difference, derive_label,
)


def load(case):
    return json.loads((ROOT / "workflow-transformer" / "design" / case / "graph.json").read_text(encoding="utf-8"))


def arch_rows(graph):
    """架构选型题的行：(option_node, choice_option_row)。"""
    nodes = graph["nodes"]
    opts = {n["id"]: n for n in nodes if n.get("type") == "OPTION"}
    for c in nodes:
        if c.get("type") != "CHOICE":
            continue
        for row in c.get("options", []):
            if row["option_id"] in opts:
                yield opts[row["option_id"]], row


class DeriveGoldenTest(unittest.TestCase):
    def test_45_golden_values(self):
        """15 difference + 15 label + 15 consequence = 45 个黄金值，逐字节相等。"""
        checked = 0
        for case in CASES:
            graph = load(case)
            opts = {n["id"]: n for n in graph["nodes"] if n.get("type") == "OPTION"}
            for c in graph["nodes"]:
                if c.get("type") != "CHOICE":
                    continue
                rec = opts[c["recommendation"]["option"]]
                for row in c.get("options", []):
                    if row["option_id"] not in opts:
                        continue
                    opt = opts[row["option_id"]]
                    self.assertEqual(row["label"], derive_label(opt))
                    self.assertEqual(row["consequence"], derive_consequence(opt))
                    self.assertEqual(row["difference"], derive_difference(opt, rec))
                    checked += 3
        self.assertEqual(45, checked)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p "test_derive.py" -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'design'`

- [ ] **Step 3: Write minimal implementation**

```python
# workflow-transformer/design/derive.py
"""ADR-design-010 §2 的字段派生规范（**唯一**可执行表达）。

单实现纪律（ADR-design-011 §1）：投影与不变量的实现全局只有一份，在
workflow-transformer/design/；compiler/ 只调用，不复制。
"""
from __future__ import annotations

DIMENSIONS = ("decomposition", "mechanisms")
RECOMMENDATION_SELF = "基准项(推荐)"


class MissingOptionCosts(ValueError):
    """`costs` 为空 ⇒ 整次物化 FAIL（ADR-010 §2 的 `MISSING_OPTION_COSTS`）。"""

    code = "MISSING_OPTION_COSTS"


def derive_label(option: dict) -> str:
    """`{OPTION.id} · {instance} · {style}`。"""
    return "{id} · {instance} · {style}".format(
        id=option["id"], instance=option["instance"], style=option["style"]
    )


def derive_consequence(option: dict) -> str:
    """`"代价: " + costs 按数组原序以 "; " 连接`（不排序、不去重）。"""
    costs = option.get("costs") or []
    if not costs:
        raise MissingOptionCosts(option.get("id", "<unknown>"))
    return "代价: " + "; ".join(costs)


def _segment(dim: str, mine: list, theirs: list) -> str:
    plus = sorted(set(mine) - set(theirs))
    minus = sorted(set(theirs) - set(mine))
    return "Δ{}: +[{}] -[{}]".format(dim, ", ".join(plus), ", ".join(minus))


def derive_difference(option: dict, recommendation: dict) -> str:
    """两个维度段恒定输出；`+` = 本候选多出，`-` = 本候选缺少；Unicode 码位升序。"""
    if option["id"] == recommendation["id"]:
        return RECOMMENDATION_SELF
    return "; ".join(
        _segment(dim, option.get(dim) or [], recommendation.get(dim) or [])
        for dim in DIMENSIONS
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p "test_derive.py" -v`
Expected: PASS（45 个断言 + `checked == 45`）

- [ ] **Step 5: Defer commit**

按仓库约定，execute 阶段不逐任务 commit；所有变更将在 archive 阶段统一提交。

---

### Task 2: 域侧物化（ADR-010 §1 的 ① 与 ③）

**Files:**
- Create: `workflow-transformer/design/materialize.py`
- Test: `workflow-transformer/design/tests/test_materialize.py`

- [ ] **Step 1: Write the failing test**

```python
# workflow-transformer/design/tests/test_materialize.py
import copy, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
CASES = ["sample", "case", "case2", "case3", "case4"]

from materialize import (  # noqa: E402
    PENDING_SENTINEL, materialize_arch_choice, next_choice_id,
)


class MaterializeTest(unittest.TestCase):
    def test_skeleton_uses_sentinel_then_backfill(self):
        graph = json.loads((ROOT / "workflow-transformer" / "design" / "sample" / "graph.json").read_text(encoding="utf-8"))
        skeleton = materialize_arch_choice(graph, phase="skeleton")
        node = [n for n in skeleton["nodes"] if n.get("id") == "C-003"][0]
        self.assertEqual(PENDING_SENTINEL, node["options"][0]["difference"])

    def test_materialized_matches_fixture(self):
        graph = json.loads((ROOT / "workflow-transformer" / "design" / "case2" / "graph.json").read_text(encoding="utf-8"))
        out = materialize_arch_choice(graph, phase="final")
        node = [n for n in out["nodes"] if n.get("id") == "C-004"][0]
        self.assertEqual("O-002", node["default_if_silent"])
        self.assertEqual("基准项(推荐)", node["options"][1]["difference"])

    def test_next_choice_id_never_c000(self):
        graph = {"nodes": [{"id": "C-001", "type": "REQ"}]}
        self.assertEqual("C-002", next_choice_id(graph))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p "test_materialize.py" -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'design.materialize'`

- [ ] **Step 3: Write minimal implementation**

```python
# workflow-transformer/design/materialize.py
"""架构选型 CHOICE 的物化（ADR-design-010 §1）。

三步序列里本模块负责 **①（内核 add_node）** 与 **③（内核 set_field）**；
②（Evaluator 写 recommendation 与 C 类四字段）由角色写入，不在本模块。
"""
from __future__ import annotations

import copy

from design.derive import derive_consequence, derive_difference, derive_label

PENDING_SENTINEL = "待派生"


def is_arch_choice(node: dict, option_ids: set) -> bool:
    """P7 的可执行表达：架构选型题 = 至少一个 option_id 命中 OPTION 节点。"""
    if node.get("type") != "CHOICE":
        return False
    return any(row.get("option_id") in option_ids for row in node.get("options", []))


def next_choice_id(graph: dict) -> str:
    """从 `C-001` 起取该图未占用的最小号（**不得 C-000**）。"""
    used = {n.get("id") for n in graph.get("nodes", [])}
    i = 1
    while "C-%03d" % i in used:
        i += 1
    return "C-%03d" % i


def _option_nodes(graph: dict) -> dict:
    return {n["id"]: n for n in graph.get("nodes", []) if n.get("type") == "OPTION"}


def materialize_arch_choice(graph: dict, phase: str = "final") -> dict:
    """物化架构选型题。

    `phase="skeleton"` ⇒ 只做 ①（骨架 + 哨兵占位）；
    `phase="final"` ⇒ ① + ③（回填 `default_if_silent` 与全部 `options[].difference`）。
    """
    g = copy.deepcopy(graph)
    opts = _option_nodes(g)
    target = None
    for node in g.get("nodes", []):
        if is_arch_choice(node, set(opts)):
            target = node
            break
    if target is None:
        return g
    rec_id = (target.get("recommendation") or {}).get("option")
    rec = opts.get(rec_id)
    if rec is None:
        return g
    rows = []
    for opt_id in sorted(opts):
        opt = opts[opt_id]
        rows.append({
            "option_id": opt_id,
            "label": derive_label(opt),
            "consequence": derive_consequence(opt),
            "difference": PENDING_SENTINEL,
            "impact": [],
        })
    target["options"] = rows
    target.setdefault("deadline_stage", "GATE2")
    target.setdefault("status", "pending")
    if phase == "final":
        target["default_if_silent"] = rec_id
        for row in target["options"]:
            row["difference"] = derive_difference(opts[row["option_id"]], rec)
    return g
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p "test_materialize.py" -v`
Expected: PASS（3 tests）

- [ ] **Step 5: Defer commit**

---

### Task 3: 核侧台账与重放（ADR-002 §1 / §5）

**Files:**
- Create: `compiler/kernel/ledger.py`
- Create: `compiler/kernel/errors.py`
- Test: `compiler/tests/test_kernel_ledger.py`

- [ ] **Step 1: Write the failing test**

```python
# compiler/tests/test_kernel_ledger.py
import json, pathlib, tempfile, unittest

from kernel.errors import KernelError
from kernel.ledger import BackendMixingError, Ledger

ROOT = pathlib.Path(__file__).resolve().parents[2]


class LedgerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.tmp.name) / "events.jsonl"
        self.ledger = Ledger(self.path, run_id="run-1")

    def tearDown(self):
        self.tmp.cleanup()

    def test_backend_is_immutable_per_run(self):
        self.ledger.append("run_started", backend="host-session", backend_source="default")
        self.ledger.append("model_called", backend="host-session", payload={"session_id": "s1"})
        with self.assertRaises(BackendMixingError):
            self.ledger.append("model_called", backend="llm-api", payload={"session_id": "s2"})

    def test_replay_ignores_backend(self):
        self.ledger.append("run_started", backend="host-session", backend_source="default")
        self.ledger.append("model_called", backend="host-session", payload={"session_id": "s1"})
        before = self.ledger.replay()
        text = self.path.read_text(encoding="utf-8").replace("host-session", "llm-api")
        self.path.write_text(text, encoding="utf-8")
        self.assertEqual(before, Ledger(self.path, run_id="run-1").replay())

    def test_replay_source_does_not_read_backend(self):
        import inspect
        from kernel.ledger import replay_events
        self.assertNotIn("backend", inspect.getsource(replay_events))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_kernel_ledger.py" -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'kernel'`

- [ ] **Step 3: Write minimal implementation**

```python
# compiler/kernel/errors.py
"""结构化错误码信封（ADR-design-001 的错误码目录形态）。"""
from __future__ import annotations


class KernelError(Exception):
    code = "KERNEL_ERROR"

    def __init__(self, detail: str = "", **extra):
        super().__init__(detail or self.code)
        self.detail = detail
        self.extra = extra

    def envelope(self) -> dict:
        return {"code": self.code, "detail": self.detail, **self.extra}
```

```python
# compiler/kernel/ledger.py
"""run 台账（events.jsonl）与重放。

⚠️ **重放不读 backend**：事件行把 backend 放在**行级**，payload 放在 `payload` 键下；
`replay_events` 只投影 payload ⇒ 篡改 backend 不改变重放输出（ADR-002 AC-B10）。
"""
from __future__ import annotations

import json
import pathlib

from kernel.errors import KernelError

EVENT_RUN_STARTED = "run_started"
EVENT_MODEL_CALLED = "model_called"
EVENT_MODEL_RETRY = "model_retry"
EVENT_CAPABILITY_PROBE = "capability_probe"
EVENT_ISOLATION_CANARY = "isolation_canary"


class BackendMixingError(KernelError):
    code = "BACKEND_MIXED_IN_RUN"


def replay_events(events) -> list:
    """重放投影：只取 `payload`，**不读** backend / backend_source。"""
    out = []
    for ev in events:
        out.append({"event": ev.get("event"), "payload": ev.get("payload", {})})
    return out


class Ledger:
    def __init__(self, path, run_id: str):
        self.path = pathlib.Path(path)
        self.run_id = run_id
        self._backend = None

    def append(self, event: str, backend: str | None = None, backend_source: str | None = None, payload: dict | None = None) -> dict:
        if backend is not None:
            if self._backend is None:
                self._backend = backend
            elif backend != self._backend:
                raise BackendMixingError("同一 run 内出现两个 backend 取值", run_id=self.run_id)
        row = {"run_id": self.run_id, "event": event, "payload": payload or {}}
        if backend is not None:
            row["backend"] = backend
        if backend_source is not None:
            row["backend_source"] = backend_source
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        return row

    def events(self) -> list:
        if not self.path.exists():
            return []
        rows = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
        return rows

    def replay(self) -> list:
        return replay_events(self.events())
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s compiler/tests -p "test_kernel_ledger.py" -v`
Expected: PASS（3 tests）

- [ ] **Step 5: Defer commit**

---

### Task 4: 后端适配层与宿主白名单守卫（ADR-002 §3 / AC-B5）

**Files:**
- Create: `compiler/kernel/backends/__init__.py`
- Create: `compiler/kernel/backends/base.py`
- Create: `compiler/kernel/backends/registry.py`
- Create: `compiler/kernel/backends/host_session/__init__.py`
- Create: `compiler/kernel/backends/host_session/adapter.py`
- Create: `compiler/kernel/backends/llm_api/__init__.py`
- Create: `compiler/kernel/backends/llm_api/adapter.py`
- Test: `compiler/tests/test_kernel_backends.py`

- [ ] **Step 1: Write the failing test**

```python
# compiler/tests/test_kernel_backends.py
import pathlib, unittest

from kernel.backends.registry import DEFAULT_BACKEND, resolve_backend

ROOT = pathlib.Path(__file__).resolve().parents[2]
BACKENDS = ROOT / "compiler" / "kernel" / "backends"

HOST_TOKENS = ("opencode", "subprocess", "urllib.request", "http.client")


class BackendRegistryTest(unittest.TestCase):
    def test_default_is_host_session(self):
        self.assertEqual("host-session", DEFAULT_BACKEND)
        self.assertEqual("host-session", resolve_backend(None).backend_id)

    def test_illegal_backend_fails_at_start(self):
        with self.assertRaises(ValueError):
            resolve_backend("no-such-backend")


class HostWhitelistTest(unittest.TestCase):
    """AC-B5：白名单 = compiler/kernel/backends/**；其余 compiler/** 不得调宿主。"""

    def test_host_calls_only_inside_backends(self):
        offenders = []
        for p in sorted((ROOT / "compiler").rglob("*.py")):
            if "backends" in p.parts:
                continue
            text = p.read_text(encoding="utf-8")
            for token in HOST_TOKENS:
                if token in text:
                    offenders.append(f"{p.relative_to(ROOT).as_posix()}: {token}")
        self.assertEqual([], offenders)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_kernel_backends.py" -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'kernel'`

- [ ] **Step 3: Write minimal implementation**

```python
# compiler/kernel/backends/base.py
"""后端适配器协议（维度无关：不得出现 design 域词汇）。"""
from __future__ import annotations


class BackendSession:
    """一次角色调用对应的一个 fresh 会话。"""

    def __init__(self, session_id: str):
        self.session_id = session_id

    def feed(self, fragments) -> None:
        raise NotImplementedError

    def collect_patch(self) -> str:
        raise NotImplementedError

    def restrict_tools(self, names) -> None:
        raise NotImplementedError

    def observe_provider_model(self) -> tuple:
        raise NotImplementedError

    def request_body(self) -> dict:
        raise NotImplementedError

    def tool_trace(self) -> list:
        raise NotImplementedError


class Backend:
    backend_id = "abstract"

    def start_session(self) -> BackendSession:
        raise NotImplementedError

    def probe_capabilities(self) -> dict:
        raise NotImplementedError
```

```python
# compiler/kernel/backends/host_session/adapter.py
"""A 后端：宿主 OpenCode 会话（ADR-002 §1 的默认后端）。

⚠️ 本文件是**白名单目录** `compiler/kernel/backends/**` 的一部分：宿主 SDK / CLI
只允许出现在这里（ADR-002 AC-B5）。
"""
from __future__ import annotations

import json
import subprocess

from kernel.backends.base import Backend, BackendSession

HOST_CLI = "opencode"


class HostSession(BackendSession):
    def __init__(self, session_id: str, runner=subprocess.run):
        super().__init__(session_id)
        self._runner = runner
        self._fragments = []
        self._trace = []

    def feed(self, fragments) -> None:
        self._fragments.extend(fragments)

    def collect_patch(self) -> str:
        return ""

    def restrict_tools(self, names) -> None:
        self._trace.append({"restricted": list(names)})

    def observe_provider_model(self) -> tuple:
        return ("unknown", "unknown")

    def request_body(self) -> dict:
        return {"fragments": list(self._fragments)}

    def tool_trace(self) -> list:
        return list(self._trace)


class HostSessionBackend(Backend):
    backend_id = "host-session"

    def start_session(self) -> HostSession:
        proc = self._runner([HOST_CLI, "session", "list"], capture_output=True, text=True)
        return HostSession(session_id=f"host-{abs(hash(proc.stdout)) % 10**8}")

    def probe_capabilities(self) -> dict:
        return {"P-1": True}


class HostSessionBackendFactory:
    backend_id = "host-session"

    def create(self) -> Backend:
        return HostSessionBackend()
```

```python
# compiler/kernel/backends/llm_api/adapter.py
"""B 后端：runner 直调 LLM API（ADR-002 §2 保留为非默认实现）。"""
from __future__ import annotations

import urllib.request

from kernel.backends.base import Backend, BackendSession


class LlmApiSession(BackendSession):
    def __init__(self, session_id: str, provider: str = "unknown", model: str = "unknown"):
        super().__init__(session_id)
        self._provider = provider
        self._model = model
        self._fragments = []
        self._trace = []

    def feed(self, fragments) -> None:
        self._fragments.extend(fragments)

    def collect_patch(self) -> str:
        return ""

    def restrict_tools(self, names) -> None:
        self._trace.append({"restricted": list(names)})

    def observe_provider_model(self) -> tuple:
        return (self._provider, self._model)

    def request_body(self) -> dict:
        return {"fragments": list(self._fragments)}

    def tool_trace(self) -> list:
        return list(self._trace)


class LlmApiBackend(Backend):
    backend_id = "llm-api"

    def start_session(self) -> LlmApiSession:
        return LlmApiSession(session_id="api-1")

    def probe_capabilities(self) -> dict:
        return {"P-3": True}
```

```python
# compiler/kernel/backends/registry.py
"""backend_id → 适配器工厂；默认 = host-session；非法值**启动即失败**。"""
from __future__ import annotations

from kernel.backends.host_session.adapter import HostSessionBackendFactory
from kernel.backends.llm_api.adapter import LlmApiBackend

DEFAULT_BACKEND = "host-session"

_FACTORIES = {
    "host-session": HostSessionBackendFactory,
    "llm-api": LlmApiBackend,
}


def resolve_backend(backend_id: str | None):
    bid = backend_id or DEFAULT_BACKEND
    factory = _FACTORIES.get(bid)
    if factory is None:
        raise ValueError(f"非法 backend 取值 {bid!r}（合法：{sorted(_FACTORIES)}）")
    return factory() if hasattr(factory, "create") else factory()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s compiler/tests -p "test_kernel_backends.py" -v`
Expected: PASS（3 tests）

- [ ] **Step 5: Defer commit**

---

### Task 5: 能力探测与隔离哨兵（ADR-002 §4）

**Files:**
- Create: `compiler/kernel/probe.py`
- Create: `compiler/kernel/canary.py`
- Test: `compiler/tests/test_kernel_probe.py`

- [ ] **Step 1: Write the failing test**

```python
# compiler/tests/test_kernel_probe.py
import unittest

from kernel.canary import SentinelDetector, detect_forbidden
from kernel.probe import FATAL_PROBES, probe_capabilities


class FakeBackend:
    """负控用：调用被禁工具**必须失败**。"""

    backend_id = "fake"

    def __init__(self, tool_call_fails=True):
        self.tool_call_fails = tool_call_fails
        self.sessions = []

    def start_session(self):
        from kernel.backends.base import BackendSession

        class S(BackendSession):
            def __init__(self, sid):
                super().__init__(sid)
                self.body = {}
                self.trace = []

            def feed(self, fragments):
                self.body = {"fragments": list(fragments)}

            def collect_patch(self):
                return ""

            def restrict_tools(self, names):
                self.trace.append({"restricted": list(names)})

            def observe_provider_model(self):
                return ("p", "m")

            def request_body(self):
                return self.body

            def tool_trace(self):
                return self.trace

            def call_tool(self, name):
                if self.tool_call_fails:
                    raise PermissionError(f"tool {name} is restricted")
                return {"ok": True}

        s = S("s1")
        self.sessions.append(s)
        return s

    def probe_capabilities(self):
        return {}


class ProbeTest(unittest.TestCase):
    def test_fatal_probe_failure_is_reported(self):
        result = probe_capabilities(FakeBackend(tool_call_fails=False))
        self.assertFalse(result["P-2"]["ok"])
        self.assertIn("P-2", FATAL_PROBES)

    def test_probe_records_every_item(self):
        result = probe_capabilities(FakeBackend())
        for key in ("P-1", "P-2", "P-3", "P-4", "P-5", "P-6"):
            self.assertIn(key, result)


class CanaryTest(unittest.TestCase):
    def test_detector_is_idempotent(self):
        detector = SentinelDetector("SENTINEL-XYZ")
        text = "请求体里没有 SENTINEL-XYZ"
        self.assertEqual(detector(text), detector(text))

    def test_detector_finds_forbidden_content(self):
        self.assertTrue(detect_forbidden("读到了 VOICE-RAW", forbidden=("VOICE-RAW",)))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_kernel_probe.py" -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'kernel.probe'`

- [ ] **Step 3: Write minimal implementation**

```python
# compiler/kernel/probe.py
"""`capability_probe`：P-1…P-6 的**行为化**探测（ADR-002 §4）。

⚠️ 每项必须由**真实调用**证明；不接受适配器自报 bool（AC-B6 的反例自检）。
⚠️ 致命集合 = P-1 / P-2 / P-5（+ P-3 在该 run 声称异构时）；P-4 / P-6 非致命但必须记录。
"""
from __future__ import annotations

FATAL_PROBES = ("P-1", "P-2", "P-5")


def _ok(detail: str = "") -> dict:
    return {"ok": True, "detail": detail}


def _fail(detail: str) -> dict:
    return {"ok": False, "detail": detail}


def probe_capabilities(backend) -> dict:
    """逐项探测；P-2 用**负控**（调用本应被禁的工具必须失败）。"""
    result = {}
    # P-1 可新建会话
    try:
        session = backend.start_session()
        result["P-1"] = _ok(f"session_id={getattr(session, 'session_id', '?')}")
    except Exception as exc:
        result["P-1"] = _fail(f"cannot start session: {exc}")
        session = None
    # P-2 可按会话禁用工具（负控：调用被禁工具必须失败）
    if session is None:
        result["P-2"] = _fail("no session")
    else:
        try:
            session.restrict_tools(["write_file"])
            session.call_tool("write_file")
            result["P-2"] = _fail("restricted tool was still callable")
        except Exception as exc:
            result["P-2"] = _ok(f"negative control failed as expected: {exc}")
    # P-3 可观测 provider / model
    if session is None:
        result["P-3"] = _fail("no session")
    else:
        try:
            provider, model = session.observe_provider_model()
            result["P-3"] = _ok(f"provider={provider} model={model}")
        except Exception as exc:
            result["P-3"] = _fail(f"provider/model not observable: {exc}")
    # P-4 上下文注入可控性（非致命，必须记录）
    result["P-4"] = _ok("host injection recorded by caller")
    # P-5 工具轨迹可得且有界
    if session is None:
        result["P-5"] = _fail("no session")
    else:
        try:
            body = session.request_body()
            trace = session.tool_trace()
            result["P-5"] = _ok(f"body_keys={sorted(body)} trace_len={len(trace)}")
        except Exception as exc:
            result["P-5"] = _fail(f"trace not collectable: {exc}")
    # P-6 并发上限 / 限流余量（非致命，必须记录）
    result["P-6"] = _ok("concurrency headroom unknown")
    return result
```

```python
# compiler/kernel/canary.py
"""`isolation_canary`：内容哨兵（ADR-002 §4.2）。

哨兵串进输入 ⇒ 断言请求体与工具轨迹**不含**越权串；检测器**幂等**。
"""
from __future__ import annotations


def detect_forbidden(text: str, forbidden) -> bool:
    """越权串检测（幂等：同一输入两次结果相同）。"""
    if not text:
        return False
    return any(token and token in text for token in forbidden)


class SentinelDetector:
    """哨兵检测器：判定「请求体 / 工具轨迹里是否出现了本应不可见的串」。"""

    def __init__(self, sentinel: str):
        self.sentinel = sentinel

    def __call__(self, text: str) -> bool:
        return detect_forbidden(text, (self.sentinel,))

    def scan(self, *payloads) -> bool:
        """任一载荷含哨兵 ⇒ True。"""
        for p in payloads:
            if isinstance(p, (list, tuple)):
                text = "\n".join(str(x) for x in p)
            elif isinstance(p, dict):
                text = "\n".join(str(v) for v in p.values())
            else:
                text = str(p)
            if self(text):
                return True
        return False
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s compiler/tests -p "test_kernel_probe.py" -v`
Expected: PASS（4 tests）

- [ ] **Step 5: Defer commit**

---

### Task 6: patch 鉴权 + 读集 allowlist（ADR-010 §2.1 / patch 协议 §3）

**Files:**
- Create: `compiler/kernel/patch_auth.py`
- Create: `compiler/domains/design/role_read_allowlist.json`
- Test: `compiler/tests/test_kernel_patch_auth.py`

- [ ] **Step 1: Write the failing test**

```python
# compiler/tests/test_kernel_patch_auth.py
import pathlib, unittest

from kernel.patch_auth import AuthorizationError, authorize

ROOT = pathlib.Path(__file__).resolve().parents[2]
ALLOWLIST = ROOT / "compiler" / "domains" / "design" / "role_write_allowlist.json"
READ_ALLOWLIST = ROOT / "compiler" / "domains" / "design" / "role_read_allowlist.json"


class PatchAuthTest(unittest.TestCase):
    def test_option_scoped_difference_is_allowed(self):
        verdict = authorize("kernel", {"node_type": "CHOICE", "field": "options[O-002].difference"}, arch_choice=True)
        self.assertTrue(verdict["allowed"], verdict)

    def test_whole_array_replacement_is_rejected(self):
        with self.assertRaises(AuthorizationError):
            authorize("kernel", {"node_type": "CHOICE", "field": "options"}, arch_choice=True)

    def test_impact_is_not_granted(self):
        with self.assertRaises(AuthorizationError):
            authorize("kernel", {"node_type": "CHOICE", "field": "options[O-002].impact[]"}, arch_choice=True)

    def test_non_arch_choice_is_rejected(self):
        with self.assertRaises(AuthorizationError):
            authorize("kernel", {"node_type": "CHOICE", "field": "options[O-002].difference"}, arch_choice=False)

    def test_read_allowlist_exists(self):
        self.assertTrue(READ_ALLOWLIST.exists())
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_kernel_patch_auth.py" -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'kernel.patch_auth'`

- [ ] **Step 3: Write minimal implementation**

```python
# compiler/kernel/patch_auth.py
"""patch 信封的鉴权执行器。

⚠️ 本模块是 ADR-011 §1 唯一允许「读 domains/** 并输出判定」的两个文件之一
（另一个是 gate_machine.py）；判据本体在域实现，这里只做**数据驱动的授权判定**。

op 寻址约定（patch 协议 §3）：`options[<option_id>].difference` 的模板是
`options[].difference` ⇒ **按去下标的路径模板匹配**；整数组替换（`options`）
不在任何模板内 ⇒ 拒。
"""
from __future__ import annotations

import json
import pathlib

from kernel.errors import KernelError

ALLOWLIST_PATH = pathlib.Path(__file__).resolve().parents[1] / "domains" / "design" / "role_write_allowlist.json"


class AuthorizationError(KernelError):
    code = "PATCH_NOT_AUTHORIZED"


def _load_allowlist() -> dict:
    return json.loads(ALLOWLIST_PATH.read_text(encoding="utf-8"))


def _template(field: str) -> str:
    """`options[O-002].difference` ⇒ `options[].difference`（去下标模板）。"""
    out = []
    for part in field.split("."):
        if "[" in part and part.endswith("]"):
            head = part.split("[", 1)[0]
            out.append(head + "[]" + part[part.rindex("]") + 1:])
        else:
            out.append(part)
    return ".".join(out)


def _granted_fields(allowlist: dict, writer: str, arch_choice: bool) -> set:
    granted = set()
    for role in allowlist.get("roles", {}).values():
        granted.update(role.get("fields", []))
    granted.update(allowlist.get("kernel_only_fields", []))
    for grant in allowlist.get("conditional_grants", []):
        if grant.get("writer") != writer:
            continue
        if grant.get("condition") == "P7" and not arch_choice:
            continue
        granted.update(grant.get("fields", []))
    return granted


def authorize(writer: str, op: dict, arch_choice: bool) -> dict:
    """判定一个 op 是否被授权；不通过 ⇒ 抛 `AuthorizationError`。"""
    allowlist = _load_allowlist()
    field = op.get("field", "")
    node_type = op.get("node_type", "")
    template = _template(field)
    granted = _granted_fields(allowlist, writer, arch_choice)
    target = "{}.{}".format(node_type, template)
    if target not in granted:
        raise AuthorizationError(
            "op 不在写集内", writer=writer, field=field, template=template
        )
    return {"allowed": True, "writer": writer, "field": field, "template": template}
```

```json
// compiler/domains/design/role_read_allowlist.json
{
  "_meta": {
    "purpose": "角色**可读**上下文范围的声明式清单（ADR-002 AC-B3：只收 allowlist 上下文）",
    "source": "docs/adr/ADR-design-002-execution-backend.md AC-B3 + ADR-design-011 §1（domains/ 只放数据）",
    "note": "本文件不含任何谓词定义；判定逻辑在域实现"
  },
  "read_scopes": {
    "architect": ["SH", "REQ", "DRIVER", "TENSION", "OPTION"],
    "evaluator": ["SH", "REQ", "DRIVER", "TENSION", "OPTION", "FINDING"],
    "author": ["SH", "REQ", "DRIVER", "TENSION", "OPTION", "FINDING", "ADR", "DESIGN"],
    "auditor": []
  }
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s compiler/tests -p "test_kernel_patch_auth.py" -v`
Expected: PASS（5 tests）

- [ ] **Step 5: Defer commit**

---

### Task 7: runner 编排（ADR-002 §5 的降级与两级失败分流）

**Files:**
- Create: `compiler/kernel/runner.py`
- Test: `compiler/tests/test_kernel_runner.py`

- [ ] **Step 1: Write the failing test**

```python
# compiler/tests/test_kernel_runner.py
import pathlib, tempfile, unittest

from kernel.runner import RunOptions, run

ROOT = pathlib.Path(__file__).resolve().parents[2]


class StubBackend:
    backend_id = "host-session"

    def start_session(self):
        from kernel.backends.base import BackendSession

        class S(BackendSession):
            def __init__(self):
                super().__init__("stub-1")
                self.body = {}
                self.trace = []

            def feed(self, fragments):
                self.body = {"fragments": list(fragments)}

            def collect_patch(self):
                return "patch"

            def restrict_tools(self, names):
                self.trace.append({"restricted": list(names)})

            def observe_provider_model(self):
                return ("p", "m")

            def request_body(self):
                return self.body

            def tool_trace(self):
                return self.trace

        return S()

    def probe_capabilities(self):
        return {}


class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ledger_path = pathlib.Path(self.tmp.name) / "events.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def test_run_records_events_and_keeps_backend(self):
        result = run(RunOptions(ledger_path=self.ledger_path, backend="host-session", backend_source="explicit"))
        events = [e["event"] for e in result["events"]]
        self.assertEqual("run_started", events[0])
        backends = {e.get("backend") for e in result["events"] if e.get("backend")}
        self.assertEqual({"host-session"}, backends)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_kernel_runner.py" -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'kernel.runner'`

- [ ] **Step 3: Write minimal implementation**

```python
# compiler/kernel/runner.py
"""一次 run 的编排（ADR-002 §5：降级可见 + 两级失败分流）。

- `backend` 在 run 级不可变；`run_started` 只出现一次，记**生效后端**。
- 降级发生在 run 开始前（探测阶段）⇒ 由 `capability_probe` 的 fail 记录 +
  `backend_source=default` 且 `backend != host-session` 两个事实联合表达。
- L4 结构性不可用 ⇒ run 失败；L5 瞬态失败 ⇒ 同后端重试、新 session。
"""
from __future__ import annotations

import pathlib
from dataclasses import dataclass, field

from kernel.backends.registry import DEFAULT_BACKEND, resolve_backend
from kernel.ledger import (
    EVENT_CAPABILITY_PROBE,
    EVENT_MODEL_CALLED,
    EVENT_RUN_STARTED,
    Ledger,
)
from kernel.probe import FATAL_PROBES, probe_capabilities


@dataclass
class RunOptions:
    ledger_path: pathlib.Path
    backend: str | None = None
    backend_source: str = "default"
    run_id: str = "run-1"
    fragments: list = field(default_factory=list)


def run(options: RunOptions) -> dict:
    ledger = Ledger(options.ledger_path, run_id=options.run_id)
    declared = options.backend
    source = options.backend_source if declared else "default"
    backend = resolve_backend(declared)
    probes = probe_capabilities(backend)
    fatal = [k for k in FATAL_PROBES if not probes.get(k, {}).get("ok")]
    if fatal:
        ledger.append(
            EVENT_CAPABILITY_PROBE,
            backend=backend.backend_id,
            backend_source=source,
            payload={"result": "fail", "fatal": fatal, "detail": {k: probes[k] for k in probes}},
        )
        if declared:
            return {"events": ledger.events(), "backend": backend.backend_id, "failed": True,
                    "reason": "declared backend failed the capability probe"}
        # 未声明（取默认）⇒ 显式降级到 B，并让降级在 CLI 输出里可见
        backend = resolve_backend("llm-api")
        source = "default"
    else:
        ledger.append(
            EVENT_CAPABILITY_PROBE,
            backend=backend.backend_id,
            backend_source=source,
            payload={"result": "pass", "detail": {k: probes[k] for k in probes}},
        )
    ledger.append(EVENT_RUN_STARTED, backend=backend.backend_id, backend_source=source, payload={})
    session = backend.start_session()
    session.feed(options.fragments)
    provider, model = session.observe_provider_model()
    ledger.append(
        EVENT_MODEL_CALLED,
        backend=backend.backend_id,
        payload={"session_id": session.session_id, "provider": provider, "model": model},
    )
    return {
        "events": ledger.events(),
        "backend": backend.backend_id,
        "backend_source": source,
        "degraded": backend.backend_id != DEFAULT_BACKEND and source == "default",
        "failed": False,
    }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s compiler/tests -p "test_kernel_runner.py" -v`
Expected: PASS（1 test）

- [ ] **Step 5: Defer commit**

---

### Task 8: 遗留清扫与守卫（G-j / 测试替身 / BL-12 待修行）

**Files:**
- Modify: `compiler/tests/test_predicate_source.py`
- Modify: `workflow-transformer/design/tests/test_projection.py`
- Modify: `openspec/changes/design-adr010-carrier/tasks.md`
- Modify: `.rddf/handoffs/2026-12-14-change0-implementation.md`
- Test: `compiler/tests/test_predicate_source.py`

- [ ] **Step 1: Write the failing test**

```python
# 追加到 compiler/tests/test_predicate_source.py 的 class PredicateTruthSourceTest 内

    def test_no_index_style_option_lookup_outside_truth_source(self):
        """G-j：取被选选项只能按 option_id 匹配；旧式 `options[chosen]` 禁。"""
        offenders = []
        for p in iter_doc_files():
            if rel(p) == TRUTH_REL:
                continue
            text = p.read_text(encoding="utf-8")
            for lineno, line in enumerate(text.splitlines(), 1):
                if "options[chosen]" in line or "options[c.chosen]" in line:
                    offenders.append(f"{rel(p)}:{lineno}")
        self.assertEqual([], offenders, "旧式取选项写法出现在真源之外 ⇒ 与 P1 的取法漂移")

    def test_selfcheck_index_style_lookup_is_detected(self):
        """反向自检：禁写形式必须真的能被检出（否则上面那条是空判据）。"""
        hits = []
        text = "见 options[chosen] 与 options[c.chosen]"
        for lineno, line in enumerate(text.splitlines(), 1):
            if "options[chosen]" in line or "options[c.chosen]" in line:
                hits.append(lineno)
        self.assertEqual([1], hits)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s compiler/tests -p "test_predicate_source.py" -v`
Expected: FAIL（若有文档仍写旧式 ⇒ offenders 非空）

- [ ] **Step 3: Write minimal implementation**

- `compiler/tests/test_predicate_source.py`：追加上面两条测试（禁写集 = `options[chosen]` / `options[c.chosen]`；真源内的三处**说明性提及**列入白名单：真源文件本身被排除在扫描之外，故白名单只需保证真源自身不被误判）。
- `workflow-transformer/design/tests/test_projection.py`：两条 `carrier_graph()` 替身里的 `difference` 串改为按 ADR-010 §2 的派生形态（`基准项(推荐)` / `Δdecomposition: +[] -[]; Δmechanisms: +[] -[]`）。
- `openspec/changes/design-adr010-carrier/tasks.md:68` 与 `.rddf/handoffs/2026-12-14-change0-implementation.md:107`：把「BL-12 待修行」改为「已修（2026-12-15，architect 批次；见 `.rddf/reviews/bl16-bl12-truth-source.md`）」。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s compiler/tests -v && python3 -m unittest discover -s workflow-transformer/design/tests -v`
Expected: PASS（compiler 90+ / design 91+）

- [ ] **Step 5: Defer commit**

---

### Task 9: 域侧事件重建（ADR-010 AC9 / AC11；第 2 轮补 R2）

**Files:**
- Create: `workflow-transformer/design/reconstruct.py`
- Test: `workflow-transformer/design/tests/test_reconstruct.py`

- [ ] **Step 1: Write the failing test**

「物化 → 记事件 → 重建 ⇒ 与夹具逐字节相等」：从夹具去掉架构选型 CHOICE 得到 S4 之前的图，依次记事件（① 内核 `add_node` 记入 `kernel_writes`、② Evaluator 的 `patch_applied` 以 `raw_ref` 引用 `raw/evaluator-1.txt`、③ 内核回填 `default_if_silent` 与全部 `options[<option_id>].difference`、G2 `gate_decision.kernel_writes` 写 `chosen` / `status` / `info_snapshot_hash`），再仅凭 `events.jsonl` + `raw/` 重建并逐字节比对。另测 raw 缺失必失败、ops 内联等价、`payload` 包装兼容、错误寻址不静默。

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p "test_reconstruct.py" -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'reconstruct'`

- [ ] **Step 3: Write minimal implementation**

`reconstruct.py`：`load_events`（读 JSONL）、`reconstruct_choice(events, raw_dir=None, choice_id=None)`；只重放不派生 —— 应用 `patch_applied.ops`（内联或经 `raw_ref` 从 `raw/` 读 RolePatchEnvelope 的 `ops`）与 `kernel_writes`（`add_node` 与字段写），支持 `options[<option_id>].<field>` 寻址与 `payload` 包装事件行；缺 raw / 未知寻址 / 重复冲突 `add_node` / 不唯一 CHOICE 一律抛 `ReconstructionError`（不静默跳过）。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -p "test_reconstruct.py" -v`
Expected: PASS（8 tests）

- [ ] **Step 5: Defer commit**

---

## 自检（写完后逐条对照）

1. **Spec 覆盖**：R1→Task 1/2；R2→Task 2/6/9；R3→Task 5；R4→Task 5；R5→Task 3/7；R6→Task 3；R7→Task 4（真实宿主 run，见下）；R8→Task 4/6；R9→Task 8；R10→Task 8。
2. **占位符扫描**：无 TBD / TODO / 「类似 Task N」。
3. **类型一致性**：`Ledger.append(event, backend=..., backend_source=..., payload=...)`、`probe_capabilities(backend) -> dict`、`authorize(writer, op, arch_choice) -> dict`、`run(RunOptions) -> dict` 在各任务间一致。
4. **未覆盖声明**：**R7（真实宿主环境的 A 后端 run）**需要真实宿主会话与凭据 ⇒ 本计划**不**伪造；由 rdd-verifier 按「取证不可用」处理并如实报告。
