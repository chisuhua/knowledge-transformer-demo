"""Task 13 · 第二层 live 报告（非阻塞）：字段齐全 + 0 正确 cpc=undefined + skipped 不使 rc 非 0。"""
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]  # poc/unified-layer-stack
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from run_poc import main as run_cli  # noqa: E402
from unified_layer_poc.live_report import build_live_report  # noqa: E402


class LiveReportTest(unittest.TestCase):
    def test_skipped_live_report_fields_and_rc_zero(self):
        out = pathlib.Path(tempfile.mkdtemp(prefix="uls-live-"))
        self.addCleanup(shutil.rmtree, out, ignore_errors=True)
        rc = run_cli(["run", "--scenario", "live-world-assisted", "--live",
                      "--out", str(out)])
        self.assertEqual(rc, 0)
        report = json.loads((out / "live-e2e-report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["replay_mode"], "non_deterministic_model")
        for key in ("denominators", "failed_samples", "cpc", "semantic_blind_spots",
                    "s7_release"):
            self.assertIn(key, report)
        self.assertEqual(report["cpc"], "undefined")   # 0 正确 ⇒ undefined
        self.assertEqual(report["s7_release"], "not_evaluated")
        self.assertEqual(report["status"], "skipped")
        self.assertTrue(report["skip_reason"])
        # 已知残留**显式登记**（AC-15 的诚实登记，不得静默处理）
        self.assertIn("known_residuals", report)
        self.assertTrue(report["known_residuals"])
        self.assertIs(report["live_backend_wired"], False)
        # 正确数非 0 时 cpc 有定义；语义盲区清单固定存在且不宣称语义已证
        report2 = build_live_report(enabled=True, correct_count=2)
        self.assertNotEqual(report2["cpc"], "undefined")
        self.assertEqual(report2["semantic_blind_spots"], report["semantic_blind_spots"])
        self.assertTrue(report2["not_claiming_semantic_superiority"])


if __name__ == "__main__":
    unittest.main()
