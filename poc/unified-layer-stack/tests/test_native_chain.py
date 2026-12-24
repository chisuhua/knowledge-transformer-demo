"""真实原生命令链测试（AC-12 ③④⑤；ADR-004 §四.2、ADR-005 §一/§三）。

只调用**未修改**的 `workflow-transformer/design/` 原生命令（隔离子进程），
断言：全绿链的产物文件名集合与已提交 example 终态一致；四处单点失败注入各自
在对应命令失败、失败现场进 quarantine、`release/` 从不出现；发布后对 `release/`
再跑 `check_handoff` rc=0 且 `handoff.schema.json` 校验通过；`s7_release=not_evaluated`
只出现在 `release-manifest.json`，不污染原生 `handoff.json`。
"""
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]  # poc/unified-layer-stack
FIXTURES = ROOT / "tests" / "fixtures" / "matrices"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from unified_layer_poc.gate import Materializer  # noqa: E402
from unified_layer_poc.native_chain import (  # noqa: E402
    INJECTABLE_FAILURES, POC_MANIFEST_FILE, example_native_file_set, execute_release_flow,
    run_native_chain,
)

CANDIDATE_GRAPH = FIXTURES / "candidate_graph.json"


def _materialized_graph():
    graph = json.loads(CANDIDATE_GRAPH.read_text(encoding="utf-8"))
    return Materializer(expected_choice_ids=["C-001"]).materialize(graph)


class NativeChainTest(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="uls-native-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def test_full_chain_produces_example_terminal_file_set(self):
        work = self.tmp / "chain"
        result = run_native_chain(graph=_materialized_graph(), workdir=work)
        self.assertTrue(result["ok"], result["commands"])
        self.assertEqual(len(result["commands"]), 7)
        self.assertTrue(all(c["returncode"] == 0 for c in result["commands"]))
        self.assertEqual(result["files"], example_native_file_set())
        self.assertTrue(result["native_handoff_sha256"].startswith("sha256:"))
        self.assertTrue(result["native_design_hash"].startswith("sha256:"))

    def test_single_point_failure_injections(self):
        graph = _materialized_graph()
        for point in INJECTABLE_FAILURES:
            with self.subTest(inject=point):
                work = self.tmp / f"inj-{point}"
                result = run_native_chain(graph=graph, workdir=work, inject_failure=point)
                self.assertFalse(result["ok"])
                self.assertEqual(result["failed_command"], point)
                # `check_handoff` 一例是「staging 已生成 handoff 后检查失败」
                self.assertEqual((work / "handoff.json").is_file(),
                                 point == "check_handoff")

    def test_release_flow_publishes_and_matches_example(self):
        run_root = self.tmp / "run"
        evidence = execute_release_flow(
            graph=_materialized_graph(),
            run_root=run_root,
            candidate_attempt_chain_hash="sha256:" + "c" * 64,
            bundle_hash="sha256:" + "b" * 64,
            report_hash="sha256:" + "r" * 64,
        )
        self.assertTrue(evidence["release_present"])
        self.assertTrue(evidence["handoff_publishable"])
        release = run_root / "release"
        self.assertTrue((release / "release-manifest.json").is_file())
        native_files = [f for f in evidence["release_files"] if f != POC_MANIFEST_FILE]
        self.assertEqual(native_files, example_native_file_set())
        # 发布后对 release/ 再跑未修改的 check_handoff
        self.assertEqual(evidence["post_release_check_handoff"]["returncode"], 0)
        self.assertTrue(evidence["post_release_check_handoff"]["ok"])
        # handoff.schema.json 校验通过
        self.assertTrue(evidence["handoff_schema_check"]["ok"])
        # s7_release 只出现在 release-manifest.json，不污染原生 handoff.json
        manifest = json.loads((release / "release-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["s7_release"], {"status": "not_evaluated",
                                                  "reason": "poc_scope"})
        handoff_text = (release / "handoff.json").read_text(encoding="utf-8")
        self.assertNotIn("s7_release", handoff_text)
        self.assertNotIn("not_evaluated", handoff_text)
        handoff = json.loads(handoff_text)
        self.assertEqual(handoff["approved_by"], "self")   # 诚实委派，不是 human

    def test_native_failure_quarantines_and_never_publishes(self):
        run_root = self.tmp / "run-fail"
        evidence = execute_release_flow(
            graph=_materialized_graph(),
            run_root=run_root,
            candidate_attempt_chain_hash="sha256:" + "c" * 64,
            bundle_hash="sha256:" + "b" * 64,
            report_hash="sha256:" + "r" * 64,
            inject_failure="check_handoff",
        )
        self.assertFalse(evidence["release_present"])
        self.assertFalse(evidence["handoff_publishable"])
        self.assertFalse((run_root / "release").exists())
        quarantine = evidence["quarantine"]
        self.assertTrue(quarantine["path"].startswith("quarantine/failed-staging-"))
        self.assertEqual(quarantine["record"]["loop_stop_reason"],
                         "publishable_candidate_found")
        self.assertIs(quarantine["record"]["handoff_publishable"], False)
        self.assertEqual(quarantine["record"]["staging_failure_reason"],
                         "handoff_approved_by_broken")
        self.assertTrue((run_root / quarantine["path"] / "QUARANTINE.json").is_file())
        # 失败现场在 quarantine 内；run 根下没有裸 handoff.json
        self.assertFalse((run_root / "handoff.json").exists())
        self.assertFalse((run_root / "draft" / "graph.json").exists())

    def test_knowledge_blocked_produces_draft_only(self):
        run_root = self.tmp / "run-blocked"
        evidence = execute_release_flow(
            graph=_materialized_graph(),
            run_root=run_root,
            candidate_attempt_chain_hash="sha256:" + "c" * 64,
            bundle_hash="sha256:" + "b" * 64,
            report_hash="sha256:" + "r" * 64,
            knowledge_blocked=True,
        )
        self.assertFalse(evidence["release_present"])
        self.assertFalse((run_root / "release").exists())
        diagnostics = evidence["draft_diagnostics"]
        self.assertIs(diagnostics["diagnostic"], True)
        self.assertIs(diagnostics["publishable"], False)
        self.assertIs(diagnostics["synthetic_selection"], True)
        self.assertNotEqual(diagnostics["loop_stop_reason"], "publishable_candidate_found")
        self.assertTrue((run_root / "draft" / "diagnostics.json").is_file())
        # 候选本身在 run 外沙箱里全绿（阻断只来自知识门禁）
        self.assertTrue(evidence["candidate_native_chain_green"])


if __name__ == "__main__":
    unittest.main()
