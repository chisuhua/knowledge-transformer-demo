"""Task 6 · 子进程适配器：6 类错误码、环境隔离、原生命令真实退出码（D12、AC-10）。"""
import hashlib
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]  # poc/unified-layer-stack
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from unified_layer_poc.adapters.base import (  # noqa: E402
    Adapter, FAILURE_CODES, classify,
)
from unified_layer_poc.adapters.design import DESIGN_COMMANDS, DesignAdapter  # noqa: E402
from unified_layer_poc.adapters.knowledge import (  # noqa: E402
    KNOWLEDGE_OPS, KnowledgeAdapter,
)


def _base_graph():
    def sha(text):
        return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()

    doc_text = "Hello world. Second sentence."
    passage_text = "Hello world."
    return {
        "version": "1.0", "project": "kg", "documents_digest": "sha256:" + "0" * 64,
        "nodes": [
            {"id": "d1", "type": "DOC", "title": "Doc", "text": doc_text,
             "sha256": sha(doc_text)},
            {"id": "p1", "type": "PASSAGE", "start": 0, "end": len(passage_text),
             "text": passage_text},
            {"id": "q1", "type": "QUESTION", "text": "Q?", "candidates": ["p1"]},
            {"id": "a1", "type": "ANSWER", "status": "answered", "text": "A",
             "refusal_reason": "",
             "citations": [{"passage_id": "p1", "quote": passage_text}]},
        ],
        "edges": [
            {"from": "d1", "to": "p1", "type": "contains"},
            {"from": "q1", "to": "a1", "type": "answered_by"},
        ],
    }


class AdapterFailureTest(unittest.TestCase):
    def setUp(self):
        self.adapter = Adapter()

    def test_six_failure_codes(self):
        self.assertEqual(set(FAILURE_CODES), {
            "timeout", "nonzero_exit", "bad_json", "stdout_polluted",
            "output_too_large", "spawn_failed",
        })
        self.assertEqual(classify(self.adapter.run(["sh", "-c", "exit 7"])), "nonzero_exit")
        self.assertEqual(classify(self.adapter.run(["sh", "-c", "echo not-json"])), "bad_json")
        self.assertEqual(classify(self.adapter.run(["sh", "-c", "sleep 5"], timeout=0.1)), "timeout")
        self.assertEqual(
            classify(self.adapter.run(["sh", "-c", "echo x >&2; echo {}"])), "stdout_polluted")
        self.assertEqual(
            classify(self.adapter.run(["sh", "-c", "head -c 99999 /dev/zero"], limit=1024)),
            "output_too_large")
        self.assertEqual(classify(self.adapter.run(["/nonexistent/binary"])), "spawn_failed")
        # 成功 ⇒ classify 为 None，且载荷可解析
        ok = self.adapter.run(["sh", "-c", "echo '{\"ok\": true}'"])
        self.assertIsNone(classify(ok))
        self.assertEqual(ok.payload, {"ok": True})

    def test_isolated_env(self):
        r = self.adapter.run(["sh", "-c", "echo $PYTHONPATH; echo $PYTHONDONTWRITEBYTECODE"])
        lines = r.stdout.splitlines()
        self.assertEqual(lines[0], "")       # PYTHONPATH 为空
        self.assertEqual(lines[1], "1")      # PYTHONDONTWRITEBYTECODE=1

    def test_design_adapter_exposes_seven_commands(self):
        adapter = DesignAdapter()
        self.assertEqual(len(DESIGN_COMMANDS), 7)
        self.assertEqual(set(DESIGN_COMMANDS), {
            "validate", "project", "check_artifacts", "ledger",
            "check_ledgers", "handoff", "check_handoff",
        })
        for name in DESIGN_COMMANDS:
            argv = adapter.command(name)
            self.assertTrue(pathlib.Path(argv[0]).is_absolute())
            self.assertEqual(pathlib.Path(argv[1]).name, name + ".py")
            self.assertTrue(pathlib.Path(argv[1]).is_file())
        with self.assertRaises(ValueError):
            adapter.command("not_a_command")

    def test_design_adapter_consumes_real_exit_code_and_writes_no_pyc(self):
        adapter = DesignAdapter()
        sample = adapter.domain_dir / "sample"
        good = adapter.run("validate", str(sample / "graph.json"))
        self.assertTrue(good["ok"], good)
        self.assertEqual(good["returncode"], 0)
        self.assertIsNone(good["failure_code"])
        broken = adapter.run("validate", str(sample / "graph-broken.json"))
        self.assertEqual(broken["failure_code"], "nonzero_exit")
        self.assertNotEqual(broken["returncode"], 0)
        self.assertFalse(broken["ok"])
        self.assertEqual(list(adapter.domain_dir.rglob("*.pyc")), [])

    def test_knowledge_adapter_validates_and_projects_via_subprocess(self):
        adapter = KnowledgeAdapter()
        self.assertEqual(set(KNOWLEDGE_OPS), {
            "validate_graph", "validate_stage", "project_grounding_report",
            "project_answers", "project_all",
        })
        good = adapter.run("validate_graph", _base_graph())
        self.assertTrue(good["ok"], good)
        self.assertEqual(good["payload"]["failed"], 0)

        bad_graph = _base_graph()
        bad_graph["nodes"][1]["end"] += 1  # KG0 offset 失配
        bad = adapter.run("validate_graph", bad_graph)
        self.assertEqual(bad["failure_code"], "nonzero_exit")
        self.assertGreater(bad["payload"]["failed"], 0)

        proj = adapter.run("project_grounding_report", _base_graph())
        self.assertTrue(proj["ok"], proj)
        self.assertIn("graph_hash", proj["payload"])
        self.assertEqual(list(adapter.domain_dir.rglob("*.pyc")), [])

        with self.assertRaises(ValueError):
            adapter.command("not_an_op")
        with self.assertRaises(ValueError):
            adapter.run("validate_stage", _base_graph())  # 缺 stage


if __name__ == "__main__":
    unittest.main()
