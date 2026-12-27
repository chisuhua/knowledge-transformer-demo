"""P-7b 域侧接线（AC-R9-3 / 6 / 7 / 8 / 9）：语料、致命消费、空集合、端到端证据与判别力。

- 夹具层写入禁区：本文件只在 `tempfile.TemporaryDirectory()` 内写一次性夹具图与临时
  `run_dir`；权威图（`sample/graph.json` / `case/graph.json`）只读（其完整性由
  `compiler/fixtures/SHA256SUMS` 守卫）。
- 正例 = 真实 S1 合法非空 patch（新增 NEED + 必填 `origin` + 正常新 id N-005），
  **不是** `{"ops": []}` 空 patch。
"""
import ast
import contextlib
import importlib.util
import io
import json
import pathlib
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = pathlib.Path(__file__).resolve().parents[2]
DESIGN = ROOT / "workflow-transformer" / "design"
CLI = DESIGN / "prompt_retry.py"
CASE_GRAPH = DESIGN / "case" / "graph.json"
SAMPLE_GRAPH = DESIGN / "sample" / "graph.json"
READ_ALLOW = ROOT / "compiler" / "domains" / "design" / "role_read_allowlist.json"
WRITE_ALLOW = ROOT / "compiler" / "domains" / "design" / "role_write_allowlist.json"
SCHEMA_DIR = DESIGN / "schema"
CLOCK = "1970-01-01T00:00:00Z"

# load kernel（与其它 compiler 测试同款：显式路径加载，不注入 sys.path）
_KERNEL_DIR = ROOT / "compiler" / "kernel"
if "kernel" not in sys.modules:
    _spec = importlib.util.spec_from_file_location(
        "kernel", _KERNEL_DIR / "__init__.py", submodule_search_locations=[str(_KERNEL_DIR)])
    _module = importlib.util.module_from_spec(_spec)
    sys.modules["kernel"] = _module
    _spec.loader.exec_module(_module)

from kernel.prompt import PromptCall  # noqa: E402
from kernel.runner import RunOptions, render_call  # noqa: E402


def _load_design_module(name):
    """按显式路径把域模块装入 sys.modules（具名 ⇒ `main()` 的内联 import 可取到）。

    ⚠️ 同名模块可能已被其它测试装入（如 knowledge-e2e harness 的 `validate`）⇒
    按 `__file__` 校验目标路径，不匹配则重载 design 版并覆盖 `sys.modules[name]`。
    """
    target = (DESIGN / f"{name}.py").resolve()
    existing = sys.modules.get(name)
    existing_file = getattr(existing, "__file__", None) if existing is not None else None
    if existing_file and pathlib.Path(existing_file).resolve() == target:
        return existing
    spec = importlib.util.spec_from_file_location(f"_design_{name}", target)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"_design_{name}"] = mod
    spec.loader.exec_module(mod)
    sys.modules[name] = mod
    return mod


_load_design_module("prompt_projection")
_load_design_module("validate")
_load_design_module("failure_items")
prompt_retry = _load_design_module("prompt_retry")


def _projection():
    """当前 `prompt_projection` 模块实例（其它测试可能替换 `sys.modules` 条目）。"""
    return sys.modules.get("prompt_projection") or _load_design_module("prompt_projection")


def _private_design_module(name):
    """私有名加载 design 域模块（不改 `sys.modules[name]`）。"""
    key = f"_design_test_{name}"
    existing = sys.modules.get(key)
    if existing is not None:
        return existing
    target = (DESIGN / f"{name}.py").resolve()
    spec = importlib.util.spec_from_file_location(key, target)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


@contextlib.contextmanager
def _design_runtime():
    """临时把域模块别名指向 design 版（防其它测试的 sys.path / sys.modules 污染）：
    `knowledge-e2e` harness 会把 knowledge 目录插进 `sys.path` 并装入同名 `validate`
    / `failure_codes` / `failure_items` / `prompt_projection` 模块。"""
    keys = ("validate", "failure_codes", "failure_items", "prompt_projection")
    saved = {k: sys.modules.get(k) for k in keys}
    try:
        for key in keys:
            sys.modules[key] = _private_design_module(key)
        yield
    finally:
        for key, value in saved.items():
            if value is None:
                sys.modules.pop(key, None)
            else:
                sys.modules[key] = value


class _DesignRuntimeMixin:
    def setUp(self):
        runtime = _design_runtime()
        runtime.__enter__()
        self.addCleanup(lambda: runtime.__exit__(None, None, None))


#: 真实 S1 正常产出（新增 NEED，schema 合法，必填 `origin`，正常新 id `N-005`）
S1_NEED = {
    "id": "N-005", "type": "NEED",
    "statement": "新需求：导出文件需保留原始笔记的创建时间与更新时间元数据",
    "inference_basis": "V-002 明确要求导出后仍能按时间排序",
    "confidence": "medium",
    "falsifier": "若用户只需内容文本而无需时间元数据则本条不成立",
    "origin": "stated",
    "subject": "SH-001",
}

_CANARY_FACES = ("context_projection", "request_body", "tool_trace", "final_output")


def _patch_obj(node=None):
    return {
        "run_id": "run-fixture",
        "stage": "S1_SPEC_DRAFT",
        "role": "specifier",
        "instance": "specifier-1",
        "base_graph_hash": "sha256:fixture",
        "context_hash": "sha256:fixture",
        "provider": "stub",
        "model": "stub",
        "prompt_hash": "sha256:fixture",
        "ops": [
            {"op": "add_node", "node": node if node is not None else S1_NEED},
            {"op": "add_edge", "edge": {"from": "V-001", "to": "N-005",
                                        "type": "expresses"}},
        ],
        "finish_reason": "stop",
        "raw_output_hash": "sha256:fixture",
    }


S1_PATCH = json.dumps(_patch_obj(), ensure_ascii=False)


def _leak_patch(token):
    node = dict(S1_NEED, statement=S1_NEED["statement"] + " " + token)
    return json.dumps(_patch_obj(node), ensure_ascii=False)


class _StubHandler(BaseHTTPRequestHandler):
    response_text = S1_PATCH
    requests = 0

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        self.rfile.read(length)
        cls = type(self)
        cls.requests += 1
        body = json.dumps({"text": cls.response_text}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@contextlib.contextmanager
def _stub_server(text=S1_PATCH):
    handler = type("_MutableStubHandler", (_StubHandler,),
                   {"response_text": text, "requests": 0})
    server = HTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/v1/chat", handler
    finally:
        server.shutdown()
        server.server_close()


def _read_scope(role):
    data = json.loads(READ_ALLOW.read_text(encoding="utf-8"))
    return data["read_scopes"][role]


def _write_allowlist():
    return json.loads(WRITE_ALLOW.read_text(encoding="utf-8"))


def _enums():
    return prompt_retry._collect_schema_enums(SCHEMA_DIR)


def _derived_with_corpus(role, graph_path, corpus=""):
    graph = json.loads(pathlib.Path(graph_path).read_text(encoding="utf-8"))
    return _projection().derive_canary_tokens(
        role, graph, _read_scope(role), _write_allowlist(),
        schema_enums=_enums(), corpus=corpus)


def _corpus_for_cli(graph_path, role, endpoint, run_id, *, attempt=1):
    """按 `prompt_retry.main` 同口径构造某 attempt 的渲染 prompt 与碰撞语料。"""
    graph = json.loads(pathlib.Path(graph_path).read_text(encoding="utf-8"))
    scope = _projection().project_role_scope(role, graph, _read_scope(role))
    call = PromptCall(domain="design", scenario_id="design-specifier-draft",
                      stage="S1_SPEC_DRAFT", role=role, instance="default",
                      variant="default", attempt=attempt, version=1,
                      k2=scope["k2"], k3=())
    options = RunOptions(ledger_path=pathlib.Path("unused-events.jsonl"),
                         run_id=run_id, profile="standalone", backend="llm-api",
                         backend_kwargs={"endpoint": endpoint, "provider": "cli",
                                         "model": "cli"},
                         clock=CLOCK, prompt=call)
    rendered, _source = render_call(options)
    config = (endpoint, "cli", "cli", "design-specifier-draft", "S1_SPEC_DRAFT",
              role, "default", "default", CLOCK, run_id)
    return prompt_retry._canary_corpus(rendered.prompt, config), rendered.prompt


def _events(run_dir):
    path = pathlib.Path(run_dir) / "events.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _canary_rows(run_dir):
    return [e for e in _events(run_dir) if e.get("event") == "isolation_canary"]


def _run_cli(graph_path, endpoint, run_dir, *, max_attempts=1, role="specifier"):
    return subprocess.run(
        [sys.executable, str(CLI), "--graph", str(graph_path),
         "--endpoint", endpoint, "--role", role,
         "--clock", CLOCK, "--max-attempts", str(max_attempts),
         "--run-dir", str(run_dir)],
        capture_output=True, text=True, cwd=str(ROOT))


@contextlib.contextmanager
def _capture():
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        yield out, err


class WiringE2ETests(_DesignRuntimeMixin, unittest.TestCase):
    def test_s1_patch_fixture_is_schema_valid_and_nonempty(self):
        """正例夹具自检：非空 ops + NEED schema 合法 + 必填 origin + 正常新 id。"""
        validate_mod = sys.modules["validate"]
        from jsonschema import Draft202012Validator, FormatChecker
        schema = json.loads((SCHEMA_DIR / "graph.schema.json").read_text(encoding="utf-8"))
        graph = {"version": "1.0", "project": "fixture", "nodes": [S1_NEED], "edges": []}
        errors = list(Draft202012Validator(
            schema, registry=validate_mod.load_registry(),
            format_checker=FormatChecker()).iter_errors(graph))
        self.assertEqual([], [e.message for e in errors])
        self.assertEqual("stated", S1_NEED["origin"])
        self.assertEqual("N-005", S1_NEED["id"])
        case_ids = {n.get("id") for n in
                    json.loads(CASE_GRAPH.read_text(encoding="utf-8"))["nodes"]}
        self.assertNotIn(S1_NEED["id"], case_ids)
        ops = json.loads(S1_PATCH)["ops"]
        self.assertTrue(ops)
        self.assertTrue(any(op["op"] == "add_node" and
                            op["node"].get("type") == "NEED" for op in ops))

    def test_positive_s1_response_has_zero_false_positive(self):
        """真实 S1 正常产出 ⇒ 零误报：派生集合非空 + 四行 `leaked=false`。"""
        self.assertTrue(_derived_with_corpus("specifier", CASE_GRAPH),
                        "派生集合必须非空（空集合没有可断言之对象）")
        with _stub_server(S1_PATCH) as (endpoint, handler), \
                tempfile.TemporaryDirectory() as d:
            run_dir = pathlib.Path(d) / "runs"
            proc = _run_cli(CASE_GRAPH, endpoint, run_dir)
            self.assertEqual(0, proc.returncode, proc.stdout + "\n" + proc.stderr)
            self.assertEqual(1, handler.requests)
            summary = json.loads(proc.stdout.strip().splitlines()[-1])
            self.assertEqual(1, summary["attempts"])
            self.assertFalse(summary["retry_exhausted"])
            rows = _canary_rows(run_dir)
            self.assertEqual(4, len(rows))
            for row in rows:
                self.assertEqual({"role", "canary_id", "leaked"}, set(row["payload"]))
                self.assertEqual("specifier", row["payload"]["role"])
                self.assertFalse(row["payload"]["leaked"])
            self.assertEqual(
                {f"non_allowlist:{face}" for face in _CANARY_FACES},
                {row["payload"]["canary_id"] for row in rows})
            self.assertTrue((run_dir / "raw" / "specifier-1.prompt.txt").exists())

    def test_leak_mutation_in_final_output_fails_l4_and_cli_nonzero(self):
        """注入泄漏 mutation（final_output 含派生后未剔除 token）⇒ L4 / rc=1 / 不续轮。"""
        with _stub_server(S1_PATCH) as (endpoint, handler), \
                tempfile.TemporaryDirectory() as d:
            run_dir = pathlib.Path(d) / "runs"
            corpus, rendered = _corpus_for_cli(CASE_GRAPH, "specifier", endpoint,
                                               "design-1-1")
            tokens = _derived_with_corpus("specifier", CASE_GRAPH, corpus)
            self.assertTrue(tokens)
            leak_token = tokens[0]
            self.assertNotIn(leak_token, corpus)
            self.assertNotIn(leak_token, rendered)
            handler.response_text = _leak_patch(leak_token)

            proc = _run_cli(CASE_GRAPH, endpoint, run_dir, max_attempts=3)
            self.assertEqual(1, proc.returncode, proc.stdout + "\n" + proc.stderr)
            self.assertIn("L4", proc.stderr)
            self.assertIn("final_output", proc.stderr)
            events = _events(run_dir)
            rows = _canary_rows(run_dir)
            self.assertEqual(4, len(rows))
            leaked = {row["payload"]["canary_id"]: row["payload"]["leaked"] for row in rows}
            self.assertTrue(leaked["non_allowlist:final_output"])
            self.assertFalse(leaked["non_allowlist:context_projection"])
            self.assertFalse(leaked["non_allowlist:request_body"])
            self.assertFalse(leaked["non_allowlist:tool_trace"])
            # 编排级致命：不校验 / 不回喂 K3 / 不续轮（attempts == 1）
            starts = [e for e in events if e["event"] == "run_started"]
            self.assertEqual(1, len(starts))
            self.assertEqual(1, handler.requests)
            self.assertFalse((run_dir / "raw" / "specifier-2.prompt.txt").exists())
            raw = (run_dir / "raw" / "specifier-1.prompt.txt").read_text(encoding="utf-8")
            self.assertNotIn("<<<RETRY_FEEDBACK>>>", raw)

    def test_unwired_canary_tokens_turns_leak_green(self):
        """判别力（「去掉接线必红」）：canary_tokens 置空 ⇒ 泄漏用例回到假绿。"""
        with _stub_server(S1_PATCH) as (endpoint, handler), \
                tempfile.TemporaryDirectory() as d:
            run_dir = pathlib.Path(d) / "runs"
            corpus, _ = _corpus_for_cli(CASE_GRAPH, "specifier", endpoint, "design-1-1")
            tokens = _derived_with_corpus("specifier", CASE_GRAPH, corpus)
            self.assertTrue(tokens)
            handler.response_text = _leak_patch(tokens[0])
            real = _projection().derive_canary_tokens
            _projection().derive_canary_tokens = lambda *a, **kw: ()
            try:
                with _capture() as (out, err):
                    rc = prompt_retry.main([
                        "--graph", str(CASE_GRAPH), "--endpoint", endpoint,
                        "--role", "specifier", "--clock", CLOCK,
                        "--max-attempts", "1", "--run-dir", str(run_dir)])
            finally:
                _projection().derive_canary_tokens = real
            self.assertEqual(0, rc)
            self.assertEqual([], _canary_rows(run_dir))
            self.assertIn(prompt_retry.CANARY_EMPTY_NOTICE, err.getvalue())
            self.assertIn('"attempts": 1', out.getvalue())

    def test_forbidden_faces_in_corpus_swallow_leak_mutation(self):
        """AC-R9-3 反例：把 `final_output` 并入语料 ⇒ 泄漏被剔掉 ⇒ 假绿（须红，不得如此实现）。"""
        with _stub_server(S1_PATCH) as (endpoint, handler), \
                tempfile.TemporaryDirectory() as d:
            run_dir = pathlib.Path(d) / "runs"
            corpus, _ = _corpus_for_cli(CASE_GRAPH, "specifier", endpoint, "design-1-1")
            tokens = _derived_with_corpus("specifier", CASE_GRAPH, corpus)
            self.assertTrue(tokens)
            leak_token = tokens[0]
            handler.response_text = _leak_patch(leak_token)
            real = _projection().derive_canary_tokens

            def swallowed(role, graph, read_allowlist, write_allowlist, *,
                          schema_enums, corpus, **kw):
                # 模拟「误把 final_output 并入语料」的实现
                return real(role, graph, read_allowlist, write_allowlist,
                            schema_enums=schema_enums,
                            corpus=corpus + "\n" + leak_token, **kw)

            _projection().derive_canary_tokens = swallowed
            try:
                with _capture():
                    rc = prompt_retry.main([
                        "--graph", str(CASE_GRAPH), "--endpoint", endpoint,
                        "--role", "specifier", "--clock", CLOCK,
                        "--max-attempts", "1", "--run-dir", str(run_dir)])
            finally:
                _projection().derive_canary_tokens = real
            # 假绿：泄漏被吞掉 ⇒ run 未失败、无 leaked=true 行
            self.assertEqual(0, rc)
            self.assertEqual([], [r for r in _canary_rows(run_dir)
                                  if r["payload"]["leaked"]])
            self.assertTrue(_canary_rows(run_dir))

    def test_corpus_contains_rendered_prompt_and_config_without_observations(self):
        """语料 = 渲染后 prompt（K1+D1/D2+K2，同函数渲染）+ 合法配置值；不含观测面。"""
        captured = {}
        real = _projection().derive_canary_tokens

        def spy(role, graph, read_allowlist, write_allowlist, *, schema_enums,
                corpus, **kw):
            captured["role"] = role
            captured["corpus"] = corpus
            captured["count"] = captured.get("count", 0) + 1
            return real(role, graph, read_allowlist, write_allowlist,
                        schema_enums=schema_enums, corpus=corpus, **kw)

        with _stub_server(S1_PATCH) as (endpoint, _handler), \
                tempfile.TemporaryDirectory() as d:
            run_dir = pathlib.Path(d) / "runs"
            _projection().derive_canary_tokens = spy
            try:
                with _capture():
                    rc = prompt_retry.main([
                        "--graph", str(CASE_GRAPH), "--endpoint", endpoint,
                        "--role", "specifier", "--clock", CLOCK,
                        "--max-attempts", "1", "--run-dir", str(run_dir)])
            finally:
                _projection().derive_canary_tokens = real
            self.assertEqual(0, rc)
            self.assertEqual(1, captured.get("count"))
            corpus = captured["corpus"]
            raw = (run_dir / "raw" / "specifier-1.prompt.txt").read_text(encoding="utf-8")
            # 同一渲染函数：语料以 raw 快照（`_prepare_prompt` 的渲染字节）开头
            self.assertTrue(corpus.startswith(raw))
            # K1 / D1/D2（替换 call_meta 后）/ K2 块
            self.assertIn("<<<CONTEXT_DATA>>>", corpus)
            self.assertIn("<<<END_CONTEXT_DATA>>>", corpus)
            self.assertIn("角色契约（specifier）", corpus)
            self.assertIn("当前阶段：S1_SPEC_DRAFT；角色：specifier", corpus)
            self.assertIn("运行：design-1-1；尝试：1", corpus)
            # 合法配置值
            for value in (endpoint, "design-specifier-draft", "S1_SPEC_DRAFT",
                          "specifier", "1970-01-01T00:00:00Z", "design-1-1"):
                self.assertIn(value, corpus)
            # 观测面（final_output）不得入语料
            self.assertNotIn(S1_NEED["statement"], corpus)
            self.assertNotIn("run-fixture", corpus)
            self.assertNotIn("raw_output_hash", corpus)

    def test_retry_attempt_recomputes_and_carries_k3_block_in_corpus(self):
        """每 attempt 重算；第 2 轮语料含实际 K3 块（含键名与定界符）。"""
        sample = json.loads(SAMPLE_GRAPH.read_text(encoding="utf-8"))
        sample["edges"] = [e for e in sample["edges"]
                           if not (e["type"] == "realizes" and e["to"] == "R-001")]
        captured = []
        real = _projection().derive_canary_tokens

        def spy(role, graph, read_allowlist, write_allowlist, *, schema_enums,
                corpus, **kw):
            result = real(role, graph, read_allowlist, write_allowlist,
                          schema_enums=schema_enums, corpus=corpus, **kw)
            captured.append((corpus, result))
            return result

        with tempfile.TemporaryDirectory() as d, \
                _stub_server(S1_PATCH) as (endpoint, handler):
            graph_path = pathlib.Path(d) / "retry-graph.json"
            graph_path.write_text(json.dumps(sample, ensure_ascii=False), encoding="utf-8")
            run_dir = pathlib.Path(d) / "runs"
            _projection().derive_canary_tokens = spy
            try:
                with _capture() as (out, err):
                    rc = prompt_retry.main([
                        "--graph", str(graph_path), "--endpoint", endpoint,
                        "--role", "specifier", "--clock", CLOCK,
                        "--max-attempts", "2", "--run-dir", str(run_dir)])
            finally:
                _projection().derive_canary_tokens = real
            self.assertEqual(0, rc, err.getvalue())
            summary = json.loads(out.getvalue().strip().splitlines()[-1])
            self.assertEqual(2, summary["attempts"])
            self.assertTrue(summary["retry_exhausted"])
            self.assertEqual(2, handler.requests)
            self.assertEqual(2, len(captured), "每 attempt 必须重算派生集合")
            first_corpus, first_tokens = captured[0]
            second_corpus, second_tokens = captured[1]
            self.assertNotIn("<<<RETRY_FEEDBACK>>>", first_corpus)
            self.assertIn("<<<RETRY_FEEDBACK>>>", second_corpus)
            self.assertIn("<<<END_RETRY_FEEDBACK>>>", second_corpus)
            for key in ('"code"', '"target"', '"field"', '"reason"', "I1_COVERAGE"):
                self.assertIn(key, second_corpus)
            self.assertTrue(first_tokens)
            self.assertTrue(second_tokens)
            self.assertNotEqual(first_corpus, second_corpus)

    def test_empty_token_set_no_canary_rows_and_stderr_notice(self):
        """空集合 ⇒ 不落 isolation_canary 行 + stderr 固定标记显式记录 + run 非致命。"""
        tiny = {"version": "1.0", "project": "tiny",
                "nodes": [{"id": "N-001", "type": "NEED", "origin": "stated",
                           "subject": "SH-001", "inference_basis": "x",
                           "confidence": "low", "falsifier": "y",
                           "statement": "short"}],
                "edges": []}
        with tempfile.TemporaryDirectory() as d, _stub_server(S1_PATCH) as (endpoint, _h):
            graph_path = pathlib.Path(d) / "tiny.json"
            graph_path.write_text(json.dumps(tiny, ensure_ascii=False), encoding="utf-8")
            run_dir = pathlib.Path(d) / "runs"
            proc = _run_cli(graph_path, endpoint, run_dir)
            self.assertEqual(0, proc.returncode, proc.stdout + "\n" + proc.stderr)
            self.assertIn(prompt_retry.CANARY_EMPTY_NOTICE, proc.stderr)
            self.assertEqual([], _canary_rows(run_dir))

    def test_run_dir_reuse_does_not_duplicate_run_started(self):
        """D6：同 `run_dir` 重跑不产生同名 `run_started`（run_id 命名空间隔离）。"""
        with tempfile.TemporaryDirectory() as d, _stub_server(S1_PATCH) as (endpoint, _h):
            run_dir = pathlib.Path(d) / "runs"
            for _ in range(2):
                proc = _run_cli(CASE_GRAPH, endpoint, run_dir)
                self.assertEqual(0, proc.returncode, proc.stdout + "\n" + proc.stderr)
            starts = [e for e in _events(run_dir) if e["event"] == "run_started"]
            self.assertEqual(2, len(starts))
            run_ids = [e["run_id"] for e in starts]
            self.assertEqual(len(run_ids), len(set(run_ids)), run_ids)
            self.assertEqual({"design-1-1", "design-2-1"}, set(run_ids))
            self.assertEqual([], [r for r in _canary_rows(run_dir)
                                  if r["payload"]["leaked"]])


class FixtureLayerCanaryNegativeTests(_DesignRuntimeMixin, unittest.TestCase):
    """AC-R3 夹具层负例（2026-12-27 加严口径）：临时夹具图植入 `CANARY_*` 哨兵
    （非 allowlist 来源）⇒ 经 `derive_canary_tokens` 派生 ⇒ 四处不出现。

    与检测器判红自检（`test_leak_mutation_*` / `P7bCanaryTest`）分别存在；
    本测试走真实派生 + CLI 接线，**不依赖** `test_kernel_runner.py` 的内核自检。
    """

    SENTINEL = "CANARY-FIXTURE-ACR3-9f3b2d1c"

    def _fixture_graph(self, path):
        graph = json.loads(CASE_GRAPH.read_text(encoding="utf-8"))
        for node in graph["nodes"]:
            if node.get("type") == "DRIVER":
                node["metric"] = self.SENTINEL
                break
        else:
            self.fail("case fixture graph has no DRIVER node (out of specifier read scope)")
        path.write_text(json.dumps(graph, ensure_ascii=False), encoding="utf-8")

    def test_fixture_sentinel_is_derived_into_canary_tokens(self):
        """哨兵在非 allowlist 来源（DRIVER 不在 specifier 读集）=派生候选，且不碰撞真实渲染语料。"""
        with tempfile.TemporaryDirectory() as d:
            fixture = pathlib.Path(d) / "graph.json"
            self._fixture_graph(fixture)
            corpus, _rendered = _corpus_for_cli(
                fixture, "specifier", "http://127.0.0.1:9/v1/chat", "design-1-1")
            self.assertNotIn(self.SENTINEL, corpus)
            tokens = _derived_with_corpus("specifier", fixture, corpus)
            self.assertIn(self.SENTINEL, tokens)
            # `hidden_markers` 语义不变：派生集合是 `hidden_markers` 的子集
            graph = json.loads(fixture.read_text(encoding="utf-8"))
            scope = _projection().project_role_scope("specifier", graph, _read_scope("specifier"))
            self.assertIn(self.SENTINEL, scope["hidden_markers"])

    def test_fixture_layer_negative_case_has_four_faces_not_leaked(self):
        """夹具层正常隔离负例：真实 CLI 接线派生集合含哨兵，四个观察面均 `leaked=false`。"""
        captured = []
        real = _projection().derive_canary_tokens

        def spy(role, graph, read_allowlist, write_allowlist, *, schema_enums,
                corpus, **kw):
            tokens = real(role, graph, read_allowlist, write_allowlist,
                          schema_enums=schema_enums, corpus=corpus, **kw)
            captured.append(tokens)
            return tokens

        with tempfile.TemporaryDirectory() as d:
            fixture = pathlib.Path(d) / "graph.json"
            self._fixture_graph(fixture)
            with _stub_server(S1_PATCH) as (endpoint, handler):
                run_dir = pathlib.Path(d) / "runs"
                _projection().derive_canary_tokens = spy
                try:
                    with _capture() as (out, err):
                        rc = prompt_retry.main([
                            "--graph", str(fixture), "--endpoint", endpoint,
                            "--role", "specifier", "--clock", CLOCK,
                            "--max-attempts", "1", "--run-dir", str(run_dir)])
                finally:
                    _projection().derive_canary_tokens = real
                self.assertEqual(0, rc, out.getvalue() + "\n" + err.getvalue())
                self.assertEqual(1, handler.requests)
                self.assertEqual(1, len(captured))
                self.assertIn(self.SENTINEL, captured[0])
                rows = _canary_rows(run_dir)
                self.assertEqual(4, len(rows))
                leaked = {row["payload"]["canary_id"]: row["payload"]["leaked"]
                          for row in rows}
                self.assertEqual({f"non_allowlist:{face}" for face in _CANARY_FACES},
                                 set(leaked))
                for face, is_leaked in leaked.items():
                    self.assertFalse(is_leaked, face)


class FatalConsumptionTests(_DesignRuntimeMixin, unittest.TestCase):
    def _attempt_fn(self, run_one, validated):
        graph = {"version": "1.0", "project": "t",
                 "nodes": [{"id": "V-001", "type": "VOICE", "text": "x",
                            "span": [0, 1], "source": "user#1",
                            "attributed_to": "SH-001"}],
                 "edges": []}
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        graph_path = pathlib.Path(tmp.name) / "graph.json"
        graph_path.write_text(json.dumps(graph), encoding="utf-8")

        def validate_graph(path):
            validated.append(path)
            raise AssertionError("failed=True 时不得调用 validate_graph")

        return prompt_retry.build_domain_attempt_fn(
            graph_path=str(graph_path), role="specifier", allowlist=["VOICE"],
            run_one=run_one, validate_graph=validate_graph)

    def test_failed_true_any_reason_is_fatal_without_validate_or_retry(self):
        calls = []
        validated = []

        def run_one(attempt, k3, scope, graph):
            calls.append(attempt)
            return {"failed": True, "reason": "arbitrary non-canary reason"}

        attempt_fn = self._attempt_fn(run_one, validated)
        failure_items_mod = sys.modules["failure_items"]
        orig = failure_items_mod.produce_failure_items
        failure_items_mod.produce_failure_items = \
            lambda *a, **kw: (_ for _ in ()).throw(AssertionError("不得调用生产器"))
        try:
            with self.assertRaises(prompt_retry.PromptRunFatal) as ctx:
                prompt_retry.run_prompt_attempts(attempt_fn, max_attempts=3)
        finally:
            failure_items_mod.produce_failure_items = orig
        self.assertIn("arbitrary non-canary reason", str(ctx.exception))
        self.assertEqual([1], calls, "不得续轮（attempts == 1）")
        self.assertEqual([], validated)

    def test_problems_type_l4_with_all_leaked_false_still_fatal(self):
        """非 canary 文案 + 台账 leaked 全 false（problems 型 L4）仍必须致命。"""
        calls = []
        validated = []
        # 台账里有四行 leaked=false（problems 型 L4 的真实形态）
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        ledger = pathlib.Path(tmp.name) / "events.jsonl"
        rows = [{"run_id": "design-1-1", "event": "isolation_canary",
                 "payload": {"role": "specifier",
                             "canary_id": f"non_allowlist:{face}", "leaked": False}}
                for face in _CANARY_FACES]
        ledger.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")

        def run_one(attempt, k3, scope, graph):
            calls.append(attempt)
            return {"failed": True,
                    "reason": "P-7b 逐调用隔离断言失败（L4）：request_body 不可观测: boom"}

        attempt_fn = self._attempt_fn(run_one, validated)
        with self.assertRaises(prompt_retry.PromptRunFatal):
            prompt_retry.run_prompt_attempts(attempt_fn, max_attempts=3)
        self.assertEqual([1], calls)
        self.assertEqual([], validated)

    def test_main_returns_one_on_prompt_run_fatal(self):
        """`main()` 消费 `failed=True`：固定返回 1 + 原因写 stderr（不落 stdout 摘要）。"""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        run_dir = pathlib.Path(tmp.name) / "runs"
        real_attempt_builder = prompt_retry.build_domain_attempt_fn

        def fake_attempt_fn(**kwargs):
            def attempt_fn(attempt, k3):
                raise prompt_retry.PromptRunFatal("fatal from run()")
            return attempt_fn

        prompt_retry.build_domain_attempt_fn = fake_attempt_fn
        try:
            with _stub_server(S1_PATCH) as (endpoint, _h), _capture() as (out, err):
                rc = prompt_retry.main([
                    "--graph", str(CASE_GRAPH), "--endpoint", endpoint,
                    "--role", "specifier", "--clock", CLOCK,
                    "--run-dir", str(run_dir)])
        finally:
            prompt_retry.build_domain_attempt_fn = real_attempt_builder
        self.assertEqual(1, rc)
        self.assertIn("fatal from run()", err.getvalue())
        self.assertEqual("", out.getvalue().strip())


class CorpusAndSurfaceGuardTests(unittest.TestCase):
    def test_render_call_shared_by_prepare_prompt_and_prompt_retry(self):
        """语料渲染与 `_prepare_prompt` 同函数（不另写渲染 / 不直调 `render_prompt`）。"""
        runner_tree = ast.parse((ROOT / "compiler" / "kernel" / "runner.py")
                                .read_text(encoding="utf-8"))
        prepare = next(n for n in ast.walk(runner_tree)
                       if isinstance(n, ast.FunctionDef) and n.name == "_prepare_prompt")
        self.assertTrue(any(
            isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
            and n.func.id == "render_call" for n in ast.walk(prepare)),
            "_prepare_prompt 必须复用 render_call")

        retry_tree = ast.parse((CLI).read_text(encoding="utf-8"))
        called = {n.func.id for n in ast.walk(retry_tree)
                  if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        self.assertIn("render_call", called)
        self.assertNotIn("render_prompt", called)
        module_imports = []
        for node in retry_tree.body:
            if isinstance(node, ast.Import):
                module_imports.extend(a.name for a in node.names)
            elif isinstance(node, ast.ImportFrom):
                module_imports.append(node.module or "")
        self.assertFalse([m for m in module_imports if m.split(".")[0] == "kernel"])

    def test_cli_option_set_is_frozen(self):
        """AC-R9-8：零新增面 —— `prompt_retry.py --help` 选项集冻结。"""
        proc = subprocess.run([sys.executable, str(CLI), "--help"],
                              capture_output=True, text=True, cwd=str(ROOT))
        import re
        options = set(re.findall(r"--[a-z][a-z-]*", proc.stdout)) - {"--help"}
        self.assertEqual({"--graph", "--endpoint", "--role", "--allowlist",
                          "--scenario-id", "--stage", "--max-attempts",
                          "--run-dir", "--clock"}, options)

    def test_authority_graphs_carry_no_injected_sentinel(self):
        """夹具层写入禁区：权威图不得含注入哨兵；权威图受 SHA256SUMS 守卫。"""
        for path in (SAMPLE_GRAPH, CASE_GRAPH):
            text = path.read_text(encoding="utf-8")
            for sentinel in ("CANARY", "LEAK-"):
                self.assertNotIn(sentinel, text, f"{path} 不得植入夹具哨兵")
        sums = (ROOT / "compiler" / "fixtures" / "SHA256SUMS").read_text(encoding="utf-8")
        for rel in ("workflow-transformer/design/sample/graph.json",
                    "workflow-transformer/design/case/graph.json"):
            self.assertIn(rel, sums)


if __name__ == "__main__":
    unittest.main()
