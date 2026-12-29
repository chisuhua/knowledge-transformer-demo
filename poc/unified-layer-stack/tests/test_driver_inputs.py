"""AC-A1 / AC-A2 / T1 / T2：入口签名、DTO 键集、输入非法矩阵、端口协议与 ul2 逐次核对。"""
from __future__ import annotations

import copy
import inspect
import json
import os
import pathlib
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

import _driver_fixtures as F  # noqa: E402

from unified_layer_poc import driver, rules  # noqa: E402
from unified_layer_poc.assess import StructuredInputError  # noqa: E402
from unified_layer_poc.canonical import canonical_json, sha256_ref  # noqa: E402
from unified_layer_poc.driver import (  # noqa: E402
    DTO_KEYS,
    _build_subject,
    apply_candidate_patch,
    run_one_arm,
)


class _Base(unittest.TestCase):
    def setUp(self):
        self.work_dir = pathlib.Path(tempfile.mkdtemp(prefix="drv-input-"))
        self.addCleanup(shutil.rmtree, self.work_dir, ignore_errors=True)
        self.bundle, self.view, _bindings = F.make_bundle_and_view()
        self.seed = F.make_seed_input(
            bundle=self.bundle, view=self.view,
            store_root=str(self.work_dir / "store"))

    def _run(self, seed=None, view=None, port=None, work_dir=None):
        wd = work_dir or self.work_dir
        port = port or F.ScriptedPort(wd, F.positive_script())
        return run_one_arm(
            seed_input=seed if seed is not None else self.seed,
            bundle_view=view if view is not None else self.view,
            model_port=port, work_dir=str(wd))


class EntrypointTest(_Base):
    def test_signature_is_keyword_only(self):
        sig = inspect.signature(run_one_arm)
        self.assertEqual(list(sig.parameters),
                         ["seed_input", "bundle_view", "model_port", "work_dir"])
        self.assertTrue(all(p.kind is p.KEYWORD_ONLY for p in sig.parameters.values()))
        sig2 = inspect.signature(apply_candidate_patch)
        self.assertEqual(list(sig2.parameters), ["graph", "patch_text", "role"])
        self.assertTrue(all(p.kind is p.KEYWORD_ONLY for p in sig2.parameters.values()))

    def test_dto_keys_closed_and_json_serializable(self):
        out = self._run()
        self.assertEqual(set(out), set(DTO_KEYS))
        self.assertEqual(len(out), 14)
        json.dumps(out)
        self.assertEqual(set(out["release_result"]), {
            "release_present", "handoff_path", "handoff_sha256",
            "release_manifest_path", "loop_stop_reason",
            "post_release_check_handoff_ok", "handoff_schema_check_ok",
            "post_materialization_conditions_ok",
        })
        for row in out["native_chain_results"]:
            self.assertEqual(set(row), {"command", "exit_code", "report_sha256"})
        for row in out["constraint_results"]:
            self.assertEqual(set(row), {
                "binding_id", "rule_version", "params_hash", "result", "source_anchor_hash",
            })
        for row in out["layer_runs"]:
            self.assertEqual(set(row), {
                "effective_gate", "status", "objects_added", "residual_chain_hash",
                "layer_norm_report_hash", "failure_code",
            })
        self.assertEqual(len(out["layer_runs"]), 7)

    def test_requirement_path_missing_still_ok(self):
        self.assertFalse((ROOT / self.seed["requirement_path"]).exists())
        out = self._run()
        self.assertTrue(out["release_result"]["release_present"])


class T1OnlyL1ActivatedTest(_Base):
    def test_only_l1_calls(self):
        seed = copy.deepcopy(self.seed)
        seed["protocol"]["layer_gates"] = {"L1": 0.8, "L2": 0.8, "L3": 0.05, "L5": 0.05}
        out = self._run(seed=seed)
        self.assertEqual(set(out), set(DTO_KEYS))
        json.dumps(out)
        self.assertEqual(len(out["calls"]), 1)
        self.assertIsNone(out["calls"][0]["failure_class"])
        self.assertEqual(out["calls"][0]["role"], "D-SPEC")
        self.assertGreaterEqual(len(out["attempt_chain"]["records"]), 1)


class InputErrorCodesTest(_Base):
    def _expect_code(self, seed, view, code):
        with self.assertRaises(StructuredInputError) as ctx:
            self._run(seed=seed, view=view)
        self.assertEqual(ctx.exception.code, code)

    def test_five_codes(self):
        bad = copy.deepcopy(self.seed)
        bad["extra"] = 1
        self._expect_code(bad, self.view, "seed_input_invalid")

        bad = copy.deepcopy(self.seed)
        bad["requirement_sha256"] = "sha256:" + "0" * 64
        self._expect_code(bad, self.view, "seed_hash_mismatch")

        view = copy.deepcopy(self.view)
        view.pop("claims")
        self._expect_code(self.seed, view, "bundle_view_invalid")

        wd = self.work_dir / "not_a_dir"
        wd.write_text("x", encoding="utf-8")
        with self.assertRaises(StructuredInputError) as ctx:
            self._run(work_dir=wd)
        self.assertEqual(ctx.exception.code, "work_dir_invalid")

        bad = copy.deepcopy(self.seed)
        bad["protocol"]["store_root"] = str(self.work_dir.parent / "outside-store")
        self._expect_code(bad, self.view, "work_dir_escape")

    def test_symlink_escape(self):
        target = pathlib.Path(tempfile.mkdtemp(prefix="drv-escape-"))
        self.addCleanup(shutil.rmtree, target, ignore_errors=True)
        link = self.work_dir / "store-link"
        link.symlink_to(target, target_is_directory=True)
        bad = copy.deepcopy(self.seed)
        bad["protocol"]["store_root"] = str(link)
        # resolve() 后前缀比对：symlink 指向 work_dir 外 ⇒ 越界
        with self.assertRaises(StructuredInputError) as ctx:
            self._run(seed=bad)
        self.assertEqual(ctx.exception.code, "work_dir_escape")
        bad2 = copy.deepcopy(self.seed)
        bad2["protocol"]["store_root"] = str(self.work_dir / ".." / "beyond-store")
        with self.assertRaises(StructuredInputError) as ctx:
            self._run(seed=bad2)
        self.assertEqual(ctx.exception.code, "work_dir_escape")
        # 合法的 `<work_dir>.parent/store` 子树
        ok_seed = copy.deepcopy(self.seed)
        ok_seed["protocol"]["store_root"] = str(self.work_dir.parent / "store" / "sample")
        out = self._run(seed=ok_seed)
        self.assertTrue(out["release_result"]["release_present"])


class InputMatrixTest(_Base):
    def _mutations(self):
        def m_proto(mut):
            def apply(seed):
                mut(seed["protocol"])
            return apply

        def m_graph(mut):
            def apply(seed):
                mut(seed["seed_graph"])
            return apply

        return [
            ("max_candidate_attempts bool", m_proto(
                lambda p: p.__setitem__("max_candidate_attempts", True))),
            ("max_candidate_attempts zero", m_proto(
                lambda p: p.__setitem__("max_candidate_attempts", 0))),
            ("max_candidate_attempts str", m_proto(
                lambda p: p.__setitem__("max_candidate_attempts", "3"))),
            ("layer_gates bool", m_proto(
                lambda p: p["layer_gates"].__setitem__("L1", True))),
            ("layer_gates out of range", m_proto(
                lambda p: p["layer_gates"].__setitem__("L1", 1.5))),
            ("meta_vars unknown key", m_proto(
                lambda p: p["meta_vars"].__setitem__("arm", "x"))),
            ("meta_vars arm name", m_proto(
                lambda p: p["meta_vars"].__setitem__("run_label", "baseline-run"))),
            ("meta_vars token", m_proto(
                lambda p: p["meta_vars"].__setitem__("instance", "kb-x"))),
            ("preselection_policy", m_proto(
                lambda p: p.__setitem__("preselection_policy",
                                        {"author_input_binding": "other"}))),
            ("id_slots req mismatch", m_proto(
                lambda p: p["id_slots"].__setitem__("req", ["R-999"]))),
            ("id_slots adr mismatch", m_proto(
                lambda p: p["id_slots"].__setitem__("adr", ["A-999"]))),
            ("store_root missing", m_proto(lambda p: p.pop("store_root"))),
            ("native_inject_failure bad", m_proto(
                lambda p: p.__setitem__("native_inject_failure", "nope"))),
            ("seed_graph NEED", m_graph(lambda g: g["nodes"].append(
                dict(F.TEMPLATE_NODES["N-001"])))),
            ("seed_graph REQ", m_graph(lambda g: g["nodes"].append(
                dict(F.TEMPLATE_NODES["R-001"])))),
            ("seed_graph OPTION", m_graph(lambda g: g["nodes"].append(
                dict(F.TEMPLATE_NODES["O-001"])))),
            ("seed_graph DRIVER", m_graph(lambda g: g["nodes"].append(
                dict(F.TEMPLATE_NODES["D-001"])))),
            ("seed_graph ADR", m_graph(lambda g: g["nodes"].append(
                dict(F.TEMPLATE_NODES["A-001"])))),
            ("seed_graph two CHOICE", m_graph(lambda g: g["nodes"].append(
                copy.deepcopy(next(n for n in g["nodes"] if n["type"] == "CHOICE"))))),
            ("seed_graph options<2", m_graph(
                lambda g: next(n for n in g["nodes"] if n["type"] == "CHOICE")
                ["options"].__setitem__(slice(1, None), []))),
            ("seed_graph forbidden edge", m_graph(
                lambda g: g["edges"].append({"from": "O-001", "to": "A-001",
                                              "type": "selected_as"}))),
            ("seed_graph schema", m_graph(
                lambda g: g["nodes"][0].pop("type"))),
        ]

    def test_negative_matrix(self):
        for name, mutate in self._mutations():
            with self.subTest(case=name):
                seed = copy.deepcopy(self.seed)
                mutate(seed)
                if name.startswith("seed_graph"):
                    seed["seed_graph_sha256"] = sha256_ref(
                        canonical_json(seed["seed_graph"]))
                with self.assertRaises(StructuredInputError) as ctx:
                    self._run(seed=seed)
                self.assertEqual(ctx.exception.code, "seed_input_invalid", name)

    def test_exception_translation(self):
        seed = copy.deepcopy(self.seed)
        seed["protocol"]["bundle"]["bundle_hash"] = "sha256:" + "0" * 64
        with self.assertRaises(StructuredInputError):
            self._run(seed=seed)
        seed = copy.deepcopy(self.seed)
        seed["protocol"]["gate_policy"]["expected_mandatory_binding_ids"] = ["rb1", "rb1"]
        with self.assertRaises(StructuredInputError) as ctx:
            self._run(seed=seed)
        self.assertEqual(ctx.exception.code, "seed_input_invalid")

    def test_bundle_view_bundle_hash_mismatch(self):
        other_bundle, other_view, _ = F.make_bundle_and_view(include_world=False)
        with self.assertRaises(StructuredInputError) as ctx:
            self._run(view=other_view)
        self.assertEqual(ctx.exception.code, "bundle_view_invalid")


class PortProtocolTest(_Base):
    def _port_with(self, mutate):
        port = F.ScriptedPort(self.work_dir, F.positive_script())

        original_call = port.call

        def call(*, role, layer, bundle_view, call_meta):
            result = original_call(role=role, layer=layer, bundle_view=bundle_view,
                                   call_meta=call_meta)
            result = mutate(result, call_meta)
            return result

        port.call = call
        return port

    def _expect_port_breach(self, mutate, seed=None):
        with self.assertRaises(RuntimeError) as ctx:
            self._run(seed=seed, port=self._port_with(mutate))
        self.assertIn("port breach", str(ctx.exception))

    def test_port_raise(self):
        port = F.ScriptedPort(self.work_dir, F.positive_script())

        def boom(**kwargs):
            raise OSError("boom")

        port.call = boom
        with self.assertRaises(RuntimeError):
            self._run(port=port)

    def test_key_set_and_types(self):
        self._expect_port_breach(lambda r, m: {k: v for k, v in list(r.items())[1:]})
        self._expect_port_breach(lambda r, m: dict(r, extra=1))
        self._expect_port_breach(lambda r, m: dict(r, usage={"prompt_tokens": "1"}))
        self._expect_port_breach(lambda r, m: dict(r, failure_class="not_a_class"))
        self._expect_port_breach(lambda r, m: dict(r, latency_ms=-1))
        self._expect_port_breach(lambda r, m: dict(r, cost_complete="yes"))

    def test_failure_contract_and_path_escape(self):
        self._expect_port_breach(
            lambda r, m: dict(r, failure_class="empty_response", content=None,
                              error_record_path=None))
        self._expect_port_breach(
            lambda r, m: dict(r, response_raw_path=None, response_raw_sha256="sha256:" + "0" * 64))
        self._expect_port_breach(lambda r, m: dict(r, request_path="../escape.json"))

    def test_ul2_single_call_checks(self):
        self._expect_port_breach(lambda r, m: dict(r, actual_view_refs=[]))
        self._expect_port_breach(lambda r, m: dict(r, render_block_hashes=["other"]))
        self._expect_port_breach(lambda r, m: dict(r, content_hash_mismatches=["x"]))
        self._expect_port_breach(
            lambda r, m: dict(r, rendered_context_refs=["claim:not-in-view"],
                              actual_view_refs=["claim:not-in-view"]))

    def test_call_meta_keys_and_nulls(self):
        port = F.ScriptedPort(self.work_dir, F.positive_script())
        self._run(port=port)
        self.assertEqual(len(port.calls), 3)
        first = port.calls[0]["call_meta"]
        self.assertEqual(len(first), 11)
        self.assertEqual(set(first), {
            "call_id", "case_id", "arm", "attempt", "phase", "meta_vars",
            "requirement_snapshot", "base_graph", "author_context",
            "l4_precheck", "feedback_packet",
        })
        self.assertIsNone(first["author_context"])
        self.assertIsNone(first["l4_precheck"])
        self.assertIsNone(first["feedback_packet"])
        self.assertEqual(first["phase"], "candidate")
        auth_meta = port.calls[2]["call_meta"]
        self.assertIsNotNone(auth_meta["author_context"])
        self.assertIsNotNone(auth_meta["l4_precheck"])
        self.assertEqual(set(auth_meta["author_context"]), {
            "author_input_option_id", "recommendation_ref", "selection_policy_hash",
            "precheck_report_hash",
        })

    def test_base_graph_is_deepcopy_and_input_immutable(self):
        port = F.ScriptedPort(self.work_dir, F.positive_script())
        original_call = port.call

        def mutate_base(**kwargs):
            result = original_call(**kwargs)
            kwargs["call_meta"]["base_graph"]["nodes"].append({"id": "BAD"})
            return result

        port.call = mutate_base
        out = self._run(port=port)
        self.assertTrue(out["release_result"]["release_present"])

    def test_driver_does_not_write_raw_or_read_env(self):
        port = F.ScriptedPort(self.work_dir, F.positive_script())
        out1 = self._run(port=port)
        response_file = next((self.work_dir / "raw").glob("response-*.json"))
        before = response_file.read_bytes()
        os.environ["RDDF_LIVE"] = "1"
        try:
            wd2 = self.work_dir / "second"
            wd2.mkdir()
            seed2 = copy.deepcopy(self.seed)
            seed2["protocol"]["store_root"] = str(wd2 / "store")
            port2 = F.ScriptedPort(wd2, F.positive_script())
            out2 = self._run(seed=seed2, port=port2, work_dir=wd2)
        finally:
            os.environ.pop("RDDF_LIVE", None)
        self.assertEqual(response_file.read_bytes(), before)
        self.assertEqual(out1["release_result"]["release_present"],
                         out2["release_result"]["release_present"])
        self.assertEqual(out1["gate_decision"], out2["gate_decision"])
        self.assertEqual(out1["assess_results"], out2["assess_results"])

    def test_no_network_imports_in_new_modules(self):
        import ast

        forbidden = {"socket", "urllib", "http", "requests", "httpx", "aiohttp",
                     "ftplib", "smtplib", "telnetlib", "xmlrpc"}
        for name in ("driver.py", "offline_scenarios.py"):
            tree = ast.parse((ROOT / "unified_layer_poc" / name).read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn(alias.name.split(".")[0], forbidden)
                elif isinstance(node, ast.ImportFrom):
                    self.assertNotIn((node.module or "").split(".")[0], forbidden)


class SubjectFormulaTest(unittest.TestCase):
    def test_subject_formula(self):
        graph = F.seed_graph_from_template()
        bundle, view, _ = F.make_bundle_and_view()
        subject = _build_subject(graph, view, "C-001")
        self.assertEqual(subject["req"]["necessity"], "none")
        self.assertEqual(subject["req"]["priority"], "soft")
        self.assertEqual(subject["opt"]["modality"], "assumed")
        self.assertTrue(subject["opt"]["hedge"])
        self.assertFalse(subject["ref"])
        self.assertEqual(subject["opt"]["conditions"], [])
        self.assertEqual(subject["opt"]["claim_ids"], [])
        self.assertIn("c1", subject["sources"])
        self.assertEqual(subject["sources"]["c1"]["anchor"], "p1")

        # sources 缺字段条目不写入（不从 binding.source_ref 自抄）
        view2 = copy.deepcopy(view)
        view2["claims"][0].pop("anchor")
        subject2 = _build_subject(graph, view2, "C-001")
        self.assertNotIn("c1", subject2["sources"])

        # 有 REQ(hard) + recommendation + OPTION 四列表 ⇒ asserted/hard
        full = copy.deepcopy(F.TEMPLATE)
        nodes = {n["id"]: n for n in full["nodes"]}
        choice = nodes["C-001"]
        subject3 = _build_subject(full, view, "C-001")
        self.assertEqual(subject3["opt"]["modality"], "asserted")
        self.assertFalse(subject3["opt"]["hedge"])
        self.assertEqual(subject3["req"]["necessity"], "hard")
        self.assertEqual(subject3["req"]["priority"], "hard")
        self.assertTrue(subject3["ref"])
        self.assertIn("functional", subject3["req"]["constraints"])
        # 推荐缺失 ⇒ assumed
        choice.pop("recommendation")
        subject4 = _build_subject(full, view, "C-001")
        self.assertEqual(subject4["opt"]["modality"], "assumed")
        self.assertFalse(subject4["ref"])


class SpyRulesZeroOnModelFailureTest(_Base):
    def test_t6_model_failure_no_fail_open(self):
        port = F.ScriptedPort(self.work_dir, {
            "D-SPEC": {"patch": None, "failure_class": "empty_response"},
            "D-EVAL": {"patch": None, "failure_class": "empty_response"},
            "D-AUTH": {"patch": None, "failure_class": "empty_response"},
        })
        with mock.patch.object(rules, "evaluate", wraps=rules.evaluate) as spy_rules:
            out = self._run(port=port)
        self.assertEqual(spy_rules.call_count, 0)
        self.assertIsNone(out["candidate_graph"])
        self.assertEqual(out["calls"][0]["failure_class"], "empty_response")
        self.assertEqual(out["gate_decision"], {
            "handoff_publishable": False, "reason_codes": [], "per_choice": [],
        })
        self.assertEqual(out["gate_reason_codes"], [])
        self.assertEqual(out["layer_runs"], [])


if __name__ == "__main__":
    unittest.main()
