"""R4 端到端证据：`llm-api` + 本地 stub HTTP server + 两轮真实 `run()`。

判别力要点（R4）：

- 断言 attempt=2 的 raw prompt 内 **K3 块的条目集合**（不是「两轮哈希不同」——模板含
  `尝试：{{attempt}}`，空 K3 时哈希也会变）。
- 反例：失败项为空 ⇒ attempt=2 的 prompt 不含 K3 块，且与 attempt=1 的差异仅为 attempt 数字。
- 复跑一致性只比对**确定性子集**（raw 字节 / `prompt_hash` / K3 内容）；**不**比较
  `session_id`（llm-api 适配器按对象地址生成）与 stub 端口。
- 证据产物（`compiler/tests/fixtures/prompt_retry/evidence.json`）= 本次运行的记录；
  门禁据此判「证据新鲜」并派生挡 2 状态。重新生成：
  `RDDF_WRITE_EVIDENCE=1 python3 -m unittest compiler.tests.test_prompt_retry_e2e -v`
"""
import hashlib
import importlib.util
import json
import pathlib
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = pathlib.Path(__file__).resolve().parents[2]
_TESTS = pathlib.Path(__file__).resolve().parent

# load kernel（与其它 compiler 测试同款：显式路径加载，不注入 sys.path —— 内核守卫禁止）
_KERNEL_DIR = ROOT / "compiler" / "kernel"
if "kernel" not in sys.modules:
    _spec = importlib.util.spec_from_file_location(
        "kernel", _KERNEL_DIR / "__init__.py", submodule_search_locations=[str(_KERNEL_DIR)])
    _module = importlib.util.module_from_spec(_spec)
    sys.modules["kernel"] = _module
    _spec.loader.exec_module(_module)

K3_OPEN = "<<<RETRY_FEEDBACK>>>"
K3_CLOSE = "<<<END_RETRY_FEEDBACK>>>"

#: 证据新鲜度涉及的源文件（改这些文件 ⇒ 证据陈旧 ⇒ 门禁 fail）。
#: 覆盖**决定观测字节与 K3 条目的全部来源**：域侧生产/过滤/编排、读集真源、
#: design 域 prompt 包（模板 + manifest）、内核 K1/K3 装配（renderer/canonical/资产）。
EVIDENCE_SOURCES = (
    "workflow-transformer/design/failure_codes.py",
    "workflow-transformer/design/failure_items.py",
    "workflow-transformer/design/prompt_projection.py",
    "workflow-transformer/design/prompt_retry.py",
    "workflow-transformer/design/validate.py",
    "compiler/domains/design/role_read_allowlist.json",
    "compiler/domains/design/role_write_allowlist.json",
    "workflow-transformer/design/schema/adr.schema.json",
    "workflow-transformer/design/schema/arch-doc.schema.json",
    "workflow-transformer/design/schema/common.schema.json",
    "workflow-transformer/design/schema/decision-matrix.schema.json",
    "workflow-transformer/design/schema/design.schema.json",
    "workflow-transformer/design/schema/driver-set.schema.json",
    "workflow-transformer/design/schema/graph.schema.json",
    "workflow-transformer/design/schema/handoff.schema.json",
    "workflow-transformer/design/schema/intent-brief.schema.json",
    "workflow-transformer/design/schema/option.schema.json",
    "workflow-transformer/design/schema/spec.schema.json",
    "workflow-transformer/design/schema/work-breakdown.schema.json",
    "compiler/domains/design/prompts/manifest.json",
    "compiler/domains/design/prompts/templates/specifier.role.md",
    "compiler/domains/design/prompts/templates/s1_spec_draft.task.md",
    "compiler/kernel/prompt/canonical.py",
    "compiler/kernel/prompt/manifest.json",
    "compiler/kernel/prompt/renderer.py",
    "compiler/kernel/prompt/assets/k1_protocol.txt",
)

EVIDENCE_PATH = ROOT / "compiler" / "tests" / "fixtures" / "prompt_retry" / "evidence.json"

FAILURE_ITEM = {"code": "I2_GROUNDING", "target": "REQ-001",
                "field": "realizes", "reason": "缺少 realizes 入边"}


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
    """本地 stub HTTP server（llm-api 的 endpoint）。"""

    def __enter__(self):
        self.server = HTTPServer(("127.0.0.1", 0), _StubHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.endpoint = f"http://127.0.0.1:{self.server.server_port}/v1/chat"
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()


def _load_gate():
    """门禁模块（证据哈希口径与写端同源）。"""
    spec = importlib.util.spec_from_file_location("prompt_golive_gate_e2e",
                                                  _TESTS / "prompt_golive_gate.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_gate = _load_gate()


def _k3_items_from_prompt(text):
    """从 prompt 文本解析 K3 块条目（无块 ⇒ 空元组）。"""
    if K3_OPEN not in text or K3_CLOSE not in text:
        return ()
    body = text.split(K3_OPEN, 1)[1].split(K3_CLOSE, 1)[0].strip()
    return tuple(json.loads(body))


def _normalize(text, *, run_id, attempt):
    """把随运行变化的字段掩码（run_id / attempt）⇒ 得到可跨运行比对的确定性子集。

    设计域模板把 `{{run_id}}` 与 `{{attempt}}` 写进正文 ⇒ prompt 字节（含 `prompt_hash`）
    本就随运行变化；跨运行可比的是掩码后的字节 + K3 内容。
    """
    return text.replace(run_id, "<RUN_ID>").replace(f"尝试：{attempt}", "尝试：<ATTEMPT>")


def _run_attempt(stub, run_dir, *, attempt, k3, run_id):
    from kernel.prompt import PromptCall
    from kernel.runner import RunOptions, run

    call = PromptCall(domain="design", scenario_id="design-specifier-draft",
                       stage="S1_SPEC_DRAFT", role="specifier", instance="default",
                       variant="default", attempt=attempt, version=1, k2="[]", k3=tuple(k3))
    result = run(RunOptions(ledger_path=run_dir / "events.jsonl", run_id=run_id,
                             profile="standalone", backend="llm-api",
                             backend_kwargs={"endpoint": stub.endpoint, "provider": "stub",
                                             "model": "stub"},
                             clock="1970-01-01T00:00:00Z",
                             prompt=call))
    raw_path = run_dir / "raw" / f"specifier-{attempt}.prompt.txt"
    return result, raw_path.read_text(encoding="utf-8")


class RetryE2ETests(unittest.TestCase):
    def _two_attempts(self, run_dir, *, second_k3):
        with _Stub() as stub:
            res1, raw1 = _run_attempt(stub, run_dir, attempt=1, k3=(), run_id="design-a1")
            res2, raw2 = _run_attempt(stub, run_dir, attempt=2, k3=second_k3,
                                      run_id="design-a2")
        return (res1, raw1), (res2, raw2)

    def test_second_attempt_prompt_carries_k3_items(self):
        with tempfile.TemporaryDirectory() as d:
            run_dir = pathlib.Path(d)
            (_, raw1), (_, raw2) = self._two_attempts(run_dir, second_k3=(FAILURE_ITEM,))
            self.assertEqual(_k3_items_from_prompt(raw1), ())
            self.assertEqual(_k3_items_from_prompt(raw2), (FAILURE_ITEM,))

    def test_empty_feedback_produces_no_k3_block(self):
        """反例：失败项为空 ⇒ attempt=2 的 prompt 不含 K3 块，且与 attempt=1 仅差 attempt 数字。"""
        with tempfile.TemporaryDirectory() as d:
            run_dir = pathlib.Path(d)
            (_, raw1), (_, raw2) = self._two_attempts(run_dir, second_k3=())
            self.assertNotIn(K3_OPEN, raw2)
            self.assertNotIn(K3_OPEN, raw1)
            self.assertEqual(_normalize(raw1, run_id="design-a1", attempt=1),
                             _normalize(raw2, run_id="design-a2", attempt=2))

    def test_two_attempts_use_distinct_run_ids(self):
        """同一 ledger 两次 run() ⇒ 两条 run_started（协议 §4：每个 run 各一条）。"""
        with tempfile.TemporaryDirectory() as d:
            run_dir = pathlib.Path(d)
            self._two_attempts(run_dir, second_k3=(FAILURE_ITEM,))
            events = [json.loads(line) for line in
                      (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines() if line]
            starts = [e for e in events if e["event"] == "run_started"]
            self.assertEqual(len(starts), 2)
            run_ids = {e["run_id"] for e in starts}       # run_id 在事件顶层（ledger.append）
            self.assertEqual(len(run_ids), 2)     # 两次尝试 ⇒ 两个不同 run_id
            attempts = [e["payload"]["attempt"] for e in events
                        if e["event"] == "context_rendered"]
            self.assertEqual(sorted(attempts), [1, 2])

    def test_deterministic_subset_is_reproducible(self):
        """复跑一致性只比对确定性子集（掩码后的 prompt 字节 / K3 内容）；不比较 session_id 与端口。"""
        raws = []
        for _ in range(2):
            with tempfile.TemporaryDirectory() as d:
                run_dir = pathlib.Path(d)
                (_, _), (_, raw2) = self._two_attempts(run_dir, second_k3=(FAILURE_ITEM,))
                raws.append(_normalize(raw2, run_id="design-a2", attempt=2))
        self.assertEqual(raws[0], raws[1])
        self.assertEqual(_k3_items_from_prompt(raws[0]), (FAILURE_ITEM,))

    def test_evidence_artifact_matches_reproducible_run(self):
        with tempfile.TemporaryDirectory() as d:
            run_dir = pathlib.Path(d)
            (_, raw1), (_, raw2) = self._two_attempts(run_dir, second_k3=(FAILURE_ITEM,))
            observed = {
                "attempt_sequence": [1, 2],
                "k3_items_attempt2": list(_k3_items_from_prompt(raw2)),
                "k3_items_attempt1": list(_k3_items_from_prompt(raw1)),
                "normalized_prompt_sha256": {
                    "attempt1": hashlib.sha256(
                        _normalize(raw1, run_id="design-a1", attempt=1).encode("utf-8")).hexdigest(),
                    "attempt2": hashlib.sha256(
                        _normalize(raw2, run_id="design-a2", attempt=2).encode("utf-8")).hexdigest(),
                },
                "source_sha256": {rel: _gate.evidence_source_digest(ROOT / rel)
                                  for rel in EVIDENCE_SOURCES},
            }
            if os_environ_write_evidence():
                EVIDENCE_PATH.parent.mkdir(parents=True, exist_ok=True)
                EVIDENCE_PATH.write_text(json.dumps(observed, ensure_ascii=False, indent=2)
                                         + "\n", encoding="utf-8")
                return
            self.assertTrue(EVIDENCE_PATH.exists(), "证据产物缺失（用 RDDF_WRITE_EVIDENCE=1 生成）")
            recorded = json.loads(EVIDENCE_PATH.read_text(encoding="utf-8"))
            # 覆盖自锁：证据记录的文件集合必须等于期望集合（不许静默缩小覆盖面）
            self.assertEqual(sorted(recorded["source_sha256"]), sorted(EVIDENCE_SOURCES))
            self.assertEqual(recorded["k3_items_attempt2"], observed["k3_items_attempt2"])
            self.assertEqual(recorded["k3_items_attempt1"], observed["k3_items_attempt1"])
            self.assertEqual(recorded["attempt_sequence"], observed["attempt_sequence"])
            self.assertEqual(recorded["source_sha256"], observed["source_sha256"])
            self.assertEqual(recorded["normalized_prompt_sha256"],
                             observed["normalized_prompt_sha256"])


def os_environ_write_evidence():
    import os
    return os.environ.get("RDDF_WRITE_EVIDENCE") == "1"


if __name__ == "__main__":
    unittest.main()
