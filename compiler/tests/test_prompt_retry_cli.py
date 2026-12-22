"""产品入口（`workflow-transformer/design/prompt_retry.py::main`）可运行性验证。

判据（R5② 的行为侧）：CLI **不是壳** —— 直接运行（不设 PYTHONPATH）即：
- 真实跑一轮 prompt（`llm-api` 后端 → 本地 stub）；
- K2 字节由**投影**产出（不是硬编码 `[]`）；
- 读集取自 allowlist **真源** ⇒ specifier 能看到 VOICE（用户原话）；
- 退出码 0 + 输出可解析的摘要。
"""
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


class CliEntryTests(unittest.TestCase):
    def test_cli_runs_and_projects_k2_from_allowlist_source(self):
        with _Stub() as stub, tempfile.TemporaryDirectory() as d:
            run_dir = pathlib.Path(d) / "runs"
            proc = subprocess.run(
                [sys.executable, str(CLI), "--graph", str(CASE_GRAPH),
                 "--endpoint", stub.endpoint, "--role", "specifier",
                 "--clock", "1970-01-01T00:00:00Z",
                 "--run-dir", str(run_dir)],
                capture_output=True, text=True, cwd=str(ROOT))
            self.assertEqual(proc.returncode, 0, proc.stdout + "\n" + proc.stderr)
            summary = json.loads(proc.stdout.strip().splitlines()[-1])
            self.assertEqual(summary["attempts"], 1)
            self.assertFalse(summary["retry_exhausted"])

            raw_path = run_dir / "raw" / "specifier-1.prompt.txt"
            self.assertTrue(raw_path.exists(), "CLI 未落盘 prompt 快照")
            raw = raw_path.read_text(encoding="utf-8")
            # K2 来自投影（不是硬编码 []）
            self.assertNotIn("<<<CONTEXT_DATA>>>\n[]\n<<<END_CONTEXT_DATA>>>", raw)
            # 读集取自 allowlist 真源 ⇒ specifier 可见 VOICE（V-001 是 VOICE 节点）
            self.assertIn("V-001", raw)

    def test_cli_rejects_unknown_role(self):
        proc = subprocess.run(
            [sys.executable, str(CLI), "--graph", str(CASE_GRAPH),
             "--endpoint", "http://127.0.0.1:1/x", "--role", "no-such-role"],
            capture_output=True, text=True, cwd=str(ROOT))
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("allowlist", proc.stderr + proc.stdout)


if __name__ == "__main__":
    unittest.main()
