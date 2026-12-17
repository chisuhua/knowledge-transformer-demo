"""核侧台账与重放（ADR-002 §1 / §5）的可执行判据。

用法：``python3 -m unittest discover -s compiler/tests -p "test_kernel_ledger.py"``
"""
import json
import importlib.util
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
# 把 `compiler/kernel` 注册成可导入包（**不**用 sys.path 注入：AC2(i) 禁它）
_KERNEL_DIR = ROOT / "compiler" / "kernel"
if "kernel" not in sys.modules:
    _spec = importlib.util.spec_from_file_location(
        "kernel", _KERNEL_DIR / "__init__.py", submodule_search_locations=[str(_KERNEL_DIR)])
    _module = importlib.util.module_from_spec(_spec)
    sys.modules["kernel"] = _module
    _spec.loader.exec_module(_module)

from kernel.errors import BackendMixingError  # noqa: E402
from kernel.ledger import EVENT_NAMES, EVENT_PATCH_APPLIED, Ledger, replay_events  # noqa: E402


class LedgerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.tmp.name) / "events.jsonl"
        self.ledger = Ledger(self.path, run_id="run-1")

    def tearDown(self):
        self.tmp.cleanup()

    def test_append_writes_jsonl(self):
        self.ledger.append("run_started", backend="host-session", backend_source="default", payload={})
        lines = self.path.read_text(encoding="utf-8").strip().splitlines()
        self.assertEqual(1, len(lines))
        row = json.loads(lines[0])
        self.assertEqual("run_started", row["event"])
        self.assertEqual("host-session", row["backend"])

    def test_unknown_event_is_rejected(self):
        with self.assertRaises(ValueError):
            self.ledger.append("not_an_event", backend="host-session")

    def test_patch_applied_event_is_recorded(self):
        """AC-P2-5：协议 §4 的 `patch_applied` 可写台账（ops + 前后图哈希）。"""
        self.assertIn(EVENT_PATCH_APPLIED, EVENT_NAMES)
        self.ledger.record_patch_applied("sha256:before", "sha256:after", [{"op": "set_field"}])
        row = self.ledger.events()[0]
        self.assertEqual("patch_applied", row["event"])
        self.assertEqual("sha256:before", row["payload"]["graph_hash_before"])
        self.assertEqual("sha256:after", row["payload"]["graph_hash_after"])
        self.assertEqual([{"op": "set_field"}], row["payload"]["ops"])

    def test_context_rendered_event_is_allowed(self):
        """ADR-compiler-001 同步：只新增 `context_rendered`，既有事件一个不少。"""
        self.assertIn("context_rendered", EVENT_NAMES)
        for name in ("run_started", "model_called", "model_retry",
                     "capability_probe", "isolation_canary", "patch_applied"):
            self.assertIn(name, EVENT_NAMES)
        self.ledger.append("context_rendered",
                           payload={"stage": "S1", "role": "specifier", "attempt": 1,
                                    "context_hash": "sha256:" + "0" * 64})
        row = self.ledger.events()[0]
        self.assertEqual("context_rendered", row["event"])
        self.assertEqual("sha256:" + "0" * 64, row["payload"]["context_hash"])

    def test_backend_is_immutable_per_run(self):
        """ADR-002 §5：作用域 = run 级不可变。"""
        self.ledger.append("run_started", backend="host-session", backend_source="default")
        self.ledger.append("model_called", backend="host-session", payload={"session_id": "s1"})
        with self.assertRaises(BackendMixingError):
            self.ledger.append("model_called", backend="llm-api", payload={"session_id": "s2"})

    def test_replay_ignores_backend_value(self):
        """AC-B10 ①：篡改台账里的后端取值后重放，输出逐字节相同。"""
        self.ledger.append("run_started", backend="host-session", backend_source="default")
        self.ledger.append("model_called", backend="host-session", payload={"session_id": "s1"})
        before = json.dumps(self.ledger.replay(), ensure_ascii=False, sort_keys=True)
        text = self.path.read_text(encoding="utf-8").replace("host-session", "llm-api")
        self.path.write_text(text, encoding="utf-8")
        after = json.dumps(Ledger(self.path, run_id="run-1").replay(), ensure_ascii=False, sort_keys=True)
        self.assertEqual(before, after)

    def test_replay_accepts_illegal_backend_value(self):
        """AC-B10 ②：原地替换为非法值仍重放成功（追加会触发混用失败 ⇒ 两者必须区分）。"""
        self.ledger.append("run_started", backend="host-session", backend_source="default")
        rows = [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines() if line.strip()]
        rows[0]["backend"] = "not-a-backend"
        self.path.write_text("\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in rows) + "\n",
                             encoding="utf-8")
        replayed = Ledger(self.path, run_id="run-1").replay()
        self.assertEqual(1, len(replayed))

    def test_replay_source_does_not_read_backend(self):
        """AC-B10 ③：源码级断言重放路径**不读**后端标识。"""
        import inspect
        self.assertNotIn("backend", inspect.getsource(replay_events))

    def test_replay_is_not_vacuous(self):
        """反向自检：重放投影非空（否则上面两条是空判据）。"""
        self.ledger.append("model_called", backend="host-session", payload={"session_id": "s1"})
        self.assertEqual([{"event": "model_called", "payload": {"session_id": "s1"}}], self.ledger.replay())


if __name__ == "__main__":
    unittest.main()
