"""check_e2e CLI 契约：退出码 0/1/2、stdout blockers、输入/台账错误路径。"""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = DESIGN / "check_e2e.py"
sys.path.insert(0, str(DESIGN))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import _s7_fixtures as fx  # noqa: E402


def _write_events(rows, d):
    p = pathlib.Path(d) / "events.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                 encoding="utf-8")
    return str(p)


class CheckE2ETest(unittest.TestCase):
    def _run(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *args],
                              capture_output=True, text=True)

    def test_missing_graph_exit_2(self):
        r = self._run()
        self.assertEqual(2, r.returncode)

    def test_missing_events_file_exit_2(self):
        r = self._run(str(fx.SAMPLE), "--events", "/no/such/file.jsonl")
        self.assertEqual(2, r.returncode)

    def test_no_events_blocks_exit_1(self):
        r = self._run(str(fx.SAMPLE))
        self.assertEqual(1, r.returncode)
        self.assertIn("BLOCK", r.stdout)

    def test_positive_full_ledger_exit_0(self):
        g = fx.load_graph(fx.SAMPLE)
        rows = fx.full_s7_ledger(g)
        with tempfile.TemporaryDirectory() as d:
            ev = _write_events(rows, d)
            r = self._run(str(fx.SAMPLE), "--events", ev)
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertIn("可发布", r.stdout)

    def test_events_corrupt_exit_2_without_traceback(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "bad.jsonl"
            p.write_text('{"event":"patch_applied"}\nnot-json\n{"event":"x"}\n',
                         encoding="utf-8")
            r = self._run(str(fx.SAMPLE), "--events", str(p))
        self.assertEqual(2, r.returncode)
        self.assertNotIn("Traceback", r.stderr)

    def test_snapshot_ambiguous_exit_2(self):
        g = fx.load_graph(fx.SAMPLE)
        rows = fx.full_s7_ledger(g)
        first_ev = next(r for r in rows if r.get("event") == "gate_decision")
        rows.append(dict(first_ev))  # 同一 snapshot_hash 两条事件 → SNAPSHOT_AMBIGUOUS
        with tempfile.TemporaryDirectory() as d:
            ev = _write_events(rows, d)
            r = self._run(str(fx.SAMPLE), "--events", ev)
        self.assertEqual(2, r.returncode)
        self.assertIn("不可发布", r.stdout)

    def test_bad_graph_json_exit_2(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "g.json"
            p.write_text("{not json", encoding="utf-8")
            r = self._run(str(p))
        self.assertEqual(2, r.returncode)
        self.assertNotIn("Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
