import copy
import hashlib
import importlib.util
import json
import os
import pathlib
import shutil
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
EX = ROOT / "examples" / "knowledge-e2e"


def _load_harness():
    spec = importlib.util.spec_from_file_location("knowledge_example_harness", EX / "harness.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


harness = _load_harness()


def _load_json(p):
    return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))


def _sha_file(p):
    return "sha256:" + hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def _answer_node(qid, attempt, pid, quote, text="根据文档可知。"):
    return {"id": f"{qid}::a{attempt}", "type": "ANSWER", "status": "answered",
            "text": text, "refusal_reason": "",
            "citations": [{"passage_id": pid, "quote": quote}]}


def _ops_for(qid, attempt, node):
    return {"ops": [{"op": "add_node", "node": node},
                    {"op": "add_edge", "edge": {"from": qid, "to": node["id"], "type": "answered_by"}}]}


def _candidate_passages(graph, qid):
    nodes = {n["id"]: n for n in graph["nodes"]}
    q = nodes[qid]
    return [nodes[pid] for pid in q.get("candidates") or []]


class HarnessTestBase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._old_runs = harness.RUNS_ROOT
        harness.RUNS_ROOT = pathlib.Path(self._tmp.name)
        self._old_clock = os.environ.get("PROJECT_CLOCK")
        os.environ["PROJECT_CLOCK"] = "1970-01-01T00:00:00Z"

    def tearDown(self):
        harness.RUNS_ROOT = self._old_runs
        if self._old_clock is None:
            os.environ.pop("PROJECT_CLOCK", None)
        else:
            os.environ["PROJECT_CLOCK"] = self._old_clock
        self._tmp.cleanup()

    def case(self, name):
        return EX / "cases" / name / "case.json"


class ExampleCasesTests(HarnessTestBase):
    def test_all_example_cases_converge(self):
        for name in ("doc-single", "doc-multi", "doc-unanswerable"):
            run = harness.run_case(self.case(name), run_id=name)
            self.assertEqual(run["classification"], "ok", (name, run))
            self.assertGreaterEqual(run["model_calls"]["sessions"], 1)
            run_dir = harness.RUNS_ROOT / name
            self.assertTrue((run_dir / "input_snapshot.json").is_file(), "证据目录必须含输入快照")
            self.assertTrue((run_dir / "graph.json").is_file())
            self.assertTrue((run_dir / "events.jsonl").is_file())
            raw_files = list((run_dir / "raw").glob("*.txt"))
            self.assertTrue(raw_files, "raw/ 应含原始文档字节")
            graph = _load_json(run_dir / "graph.json")
            snapshot = _load_json(run_dir / "input_snapshot.json")
            self.assertEqual([], harness.kg_project.reconcile_input_snapshot(snapshot, graph))


class CanaryTests(HarnessTestBase):
    """V3：模型输出含 DOC/PASSAGE/QUESTION 节点或 contains 边 ⇒ 必须被拒。"""

    def _run_with_ops(self, ops, run_id="canary"):
        def answerer(**kwargs):
            return {"ops": ops}
        return harness.run_case(self.case("doc-single"), answerer=answerer, run_id=run_id, max_attempts=1)

    def test_reject_doc_node(self):
        node = {"id": "evil", "type": "DOC", "title": "t", "text": "x", "sha256": "sha256:" + "0" * 64}
        run = self._run_with_ops([{"op": "add_node", "node": node}])
        self.assertEqual(run["classification"], "patch_invalid")
        graph = _load_json(harness.RUNS_ROOT / "canary" / "graph.json")
        self.assertFalse(any(n.get("id") == "evil" for n in graph["nodes"]))

    def test_reject_passage_and_question_nodes(self):
        for ntype in ("PASSAGE", "QUESTION"):
            node = {"id": "evil", "type": ntype, "text": "x", "start": 0, "end": 1, "candidates": []}
            run = self._run_with_ops([{"op": "add_node", "node": node}],
                                     run_id=f"canary-{ntype.lower()}")
            self.assertEqual(run["classification"], "patch_invalid", ntype)

    def test_reject_contains_edge(self):
        ops = [
            {"op": "add_node", "node": _answer_node("q1", 1, "p1", "x")},
            {"op": "add_edge", "edge": {"from": "d1", "to": "evil", "type": "contains"}},
        ]
        run = self._run_with_ops(ops)
        self.assertEqual(run["classification"], "patch_invalid")


class LivePromptTests(unittest.TestCase):
    def test_live_prompt_includes_role_task_output_contract(self):
        prompt = harness._compose_live_prompt("question_id: q1\n")
        self.assertIn("只输出 JSON", prompt)
        self.assertIn("add_node", prompt)
        self.assertIn("answered_by", prompt)
        self.assertTrue(prompt.endswith("question_id: q1\n"))

    def test_harness_resolve_clock_fails_closed_without_env(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("PROJECT_CLOCK", None)
            with self.assertRaises(harness.kg_project.ProjectionError):
                harness.resolve_clock()

    def test_extract_json_object_tolerates_fence_and_prose(self):
        obj = {"ops": [{"op": "add_node"}]}
        for text in (
            json.dumps(obj, ensure_ascii=False),
            "```json\n" + json.dumps(obj, ensure_ascii=False) + "\n```",
            "结果如下：\n" + json.dumps(obj, ensure_ascii=False) + "\n完毕",
        ):
            self.assertEqual(obj, harness.extract_json_object(text))
        with self.assertRaises(ValueError):
            harness.extract_json_object("没有 JSON")


class KnowledgeCliTests(unittest.TestCase):
    def _run(self, *args):
        import subprocess
        import sys
        root = pathlib.Path(__file__).resolve().parents[2]
        env = {k: v for k, v in os.environ.items() if not k.startswith("E2E_LLM_")}
        return subprocess.run(
            [sys.executable, str(root / "examples/knowledge-e2e/run_live.py"), *args],
            capture_output=True, text=True, env=env)

    def test_help_has_timeout_and_max_sessions(self):
        p = self._run("--help")
        self.assertEqual(0, p.returncode)
        self.assertIn("--timeout", p.stdout)
        self.assertIn("--max-sessions", p.stdout)

    def test_list_does_not_require_credentials(self):
        self.assertEqual(0, self._run("--list").returncode)

    def test_invalid_timeout_and_max_sessions_exit_2(self):
        self.assertEqual(2, self._run("--case", "doc-single", "--timeout", "0").returncode)
        self.assertEqual(2, self._run("--case", "doc-single", "--max-sessions", "-1").returncode)

    def test_empty_run_id_exit_2(self):
        p = self._run("--case", "doc-single", "--run-id", "")
        self.assertEqual(2, p.returncode)
        self.assertIn("run_id", p.stderr)

    def test_missing_credentials_exit_2(self):
        self.assertEqual(2, self._run("--case", "doc-single").returncode)

    def test_cli_timeout_and_max_sessions_forwarded(self):
        import importlib.util
        root = pathlib.Path(__file__).resolve().parents[2]
        spec = importlib.util.spec_from_file_location(
            "knowledge_run_live", root / "examples/knowledge-e2e/run_live.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        cfg = {"endpoint": "e", "api_key": "SECRET-CLI-KEY", "provider": "p",
               "model": "m", "timeout": 33.0}
        captured = {}
        with mock.patch.dict(os.environ, dict({k: "1" for k in (
                "E2E_LLM_ENDPOINT", "E2E_LLM_API_KEY", "E2E_LLM_PROVIDER", "E2E_LLM_MODEL")},
                PROJECT_CLOCK="1970-01-01T00:00:00Z")):
            with mock.patch.object(mod.harness, "load_llm_config",
                                   lambda timeout=None: (captured.setdefault("timeout", timeout), cfg)[1]):
                def fake_run_case(case_path, *, answerer, run_id, max_attempts,
                                  max_sessions=None, environment=None):
                    captured["run_id"] = run_id
                    captured["max_sessions"] = max_sessions
                    captured["environment"] = environment
                    return {"classification": "ok", "model_calls": {"sessions": 1}}
                with mock.patch.object(mod.harness, "run_case", fake_run_case), \
                     mock.patch.object(mod.harness, "make_live_answerer",
                                       lambda cfg, run_id_prefix="": (lambda **kw: {"ops": []})):
                    rc = mod.main(["--case", "doc-single", "--timeout", "33",
                                   "--max-sessions", "2", "--run-id", "cli-check"])
        self.assertEqual(0, rc)
        self.assertEqual(33.0, captured["timeout"])
        self.assertEqual(2, captured["max_sessions"])
        self.assertEqual("cli-check", captured["run_id"])
        env = captured["environment"]
        self.assertEqual({
            "backend", "backend_source", "provider", "model",
            "endpoint", "timeout_s", "python", "clock"}, set(env))
        self.assertEqual("p", env["provider"])
        self.assertEqual(33.0, env["timeout_s"])
        self.assertNotIn("SECRET-CLI-KEY", json.dumps(env, ensure_ascii=False))


class RuntimeGuardTests(HarnessTestBase):
    def test_backend_error_not_patch_invalid_and_terminates(self):
        calls = []

        def answerer(*, graph, question, attempt, failure_items, prompt):
            calls.append(question["id"])
            raise harness.LiveBackendError("backend down")

        run = harness.run_case(self.case("doc-multi"), answerer=answerer,
                               run_id="backend-err", max_attempts=3)
        self.assertEqual("backend_error", run["classification"])
        self.assertEqual(["q1"], calls)
        item = run["failure_items"][0]
        self.assertEqual(("BACKEND_ERROR", "run", "llm-api"),
                         (item["code"], item["target"], item["field"]))
        self.assertTrue(item["reason"])

    def test_budget_exhaustion_stops_before_extra_call(self):
        calls = []

        def answerer(*, graph, question, attempt, failure_items, prompt):
            calls.append(question["id"])
            p = _candidate_passages(graph, question["id"])[0]
            return _ops_for(question["id"], attempt,
                            _answer_node(question["id"], attempt, p["id"], p["text"][:20]))

        run = harness.run_case(self.case("doc-multi"), answerer=answerer,
                               run_id="budget-1", max_sessions=1)
        self.assertEqual("budget_exceeded", run["classification"])
        self.assertLessEqual(len(calls), 1)
        self.assertEqual(1, run["model_calls"]["sessions"])
        self.assertEqual(1, run["model_calls"]["max_sessions"])
        self.assertEqual("BUDGET_EXCEEDED", run["failure_items"][0]["code"])

    def test_run_id_reuse_rejected_without_side_effects(self):
        harness.run_case(self.case("doc-single"), run_id="dup")
        run_dir = harness.RUNS_ROOT / "dup"
        before = {p.relative_to(run_dir).as_posix(): p.read_bytes()
                  for p in run_dir.rglob("*") if p.is_file()}
        called = []

        def answerer(**kwargs):
            called.append(1)
            return {"ops": []}

        with self.assertRaises(FileExistsError):
            harness.run_case(self.case("doc-single"), answerer=answerer, run_id="dup")
        self.assertEqual([], called)
        after = {p.relative_to(run_dir).as_posix(): p.read_bytes()
                 for p in run_dir.rglob("*") if p.is_file()}
        self.assertEqual(before, after)

    def test_invalid_max_sessions_env_is_config_error(self):
        with mock.patch.dict(os.environ, {"E2E_MAX_SESSIONS": "abc"}):
            run = harness.run_case(self.case("doc-single"), run_id="bad-env",
                                   max_attempts=1)
        self.assertEqual("config_error", run["classification"])
        self.assertEqual(0, run["model_calls"]["sessions"])

    def test_empty_run_id_rejected(self):
        before = sorted(p.name for p in harness.RUNS_ROOT.iterdir())
        with self.assertRaises(harness.LiveConfigError):
            harness.run_case(self.case("doc-single"), run_id="")
        self.assertEqual(before, sorted(p.name for p in harness.RUNS_ROOT.iterdir()))


class RetryTests(HarnessTestBase):
    def test_v4a_k3_feedback_bytes_attempt_and_clean_final(self):
        calls = []

        def answerer(*, graph, question, attempt, failure_items, prompt):
            calls.append({"attempt": attempt, "prompt": prompt, "failure_items": copy.deepcopy(failure_items)})
            qid = question["id"]
            p = _candidate_passages(graph, qid)[0]
            if attempt == 1:
                # 逐字不匹配：改最后一个码点
                quote = p["text"][:-1] + ("X" if p["text"][-1] != "X" else "Y")
            else:
                quote = p["text"][:20]
            return _ops_for(qid, attempt, _answer_node(qid, attempt, p["id"], quote))

        run = harness.run_case(self.case("doc-multi"), answerer=answerer, run_id="retry", max_attempts=3)
        self.assertEqual(run["classification"], "ok")
        # 只有第一题首轮失败（q1），第二题一轮过
        self.assertEqual([c["attempt"] for c in calls[:2]], [1, 2])
        self.assertNotIn("failure_feedback", calls[0]["prompt"])
        second = calls[1]["prompt"].encode("utf-8")
        self.assertIn(b"attempt: 2", second)
        self.assertIn(b"failure_feedback", second)
        for key in (b"code", b"target", b"field", b"reason"):
            self.assertIn(key, second)
        self.assertIn(b"KG_CITATION_NOT_VERBATIM", second)
        # 四键逐键非空
        fb = calls[1]["failure_items"]
        self.assertTrue(fb)
        for it in fb:
            for key in ("code", "target", "field", "reason"):
                self.assertTrue(isinstance(it[key], str) and it[key], (key, it))
        # K2 之外不含隐藏标识符：非候选片段 id 不得出现在 prompt
        graph = _load_json(harness.RUNS_ROOT / "retry" / "graph.json")
        q1 = next(n for n in graph["nodes"] if n.get("id") == "q1")
        candidate_ids = set(q1.get("candidates") or [])
        for n in graph["nodes"]:
            if n.get("type") == "PASSAGE" and n["id"] not in candidate_ids:
                self.assertNotIn(n["id"], calls[1]["prompt"])
        # 修正后终态全量谓词绿
        self.assertEqual({"pass"}, set(harness.predicate_results(graph).values()))

    def test_v4b_retry_exhaustion_validation_failure_keeps_distribution(self):
        def answerer(*, graph, question, attempt, failure_items, prompt):
            qid = question["id"]
            p = _candidate_passages(graph, qid)[0]
            quote = p["text"][:-1] + ("X" if p["text"][-1] != "X" else "Y")
            return _ops_for(qid, attempt, _answer_node(qid, attempt, p["id"], quote))

        run = harness.run_case(self.case("doc-single"), answerer=answerer, run_id="exhaust", max_attempts=3)
        self.assertEqual(run["classification"], "validation_failure")
        self.assertEqual(run["model_calls"]["sessions"], 3)
        self.assertGreaterEqual(run["failure_code_distribution"].get("KG_CITATION_NOT_VERBATIM", 0), 3)
        for it in run["failure_items"]:
            for key in ("code", "target", "field", "reason"):
                self.assertTrue(it.get(key), (key, it))

    def test_v4b_config_error_zero_sessions(self):
        with tempfile.TemporaryDirectory() as d:
            case_dir = pathlib.Path(d)
            (case_dir / "doc-a.txt").write_text("AlphaNote 支持离线使用。\n", encoding="utf-8")
            case = case_dir / "case.json"
            case.write_text(json.dumps({"docs": ["doc-a.txt"], "questions": []}), encoding="utf-8")
            called = []

            def answerer(**kwargs):
                called.append(1)
                return {"ops": []}

            run = harness.run_case(case, answerer=answerer, run_id="zeroq")
            self.assertEqual(run["classification"], "config_error")
            self.assertEqual(run["model_calls"]["sessions"], 0)
            self.assertEqual(called, [])

    def test_v4b_ingest_defect_internal_error_zero_sessions(self):
        def bad_ingest(docs):
            g = harness.ingest(docs)
            doc = next(n for n in g["nodes"] if n.get("type") == "DOC")
            p = next(n for n in g["nodes"] if n.get("type") == "PASSAGE")
            g["edges"].append({"from": doc["id"], "to": p["id"], "type": "contains"})
            return g

        called = []

        def answerer(**kwargs):
            called.append(1)
            return {"ops": []}

        run = harness.run_case(self.case("doc-single"), answerer=answerer, run_id="internal",
                               ingest_fn=bad_ingest)
        self.assertEqual(run["classification"], "internal_error")
        self.assertEqual(run["model_calls"]["sessions"], 0)
        self.assertEqual(called, [])
        self.assertEqual("KG0_INGEST_AMBIGUOUS", run["failure_items"][0]["code"])


class StageContractTests(HarnessTestBase):
    def _base(self):
        return {
            "nodes": [
                {"id": "q1", "type": "QUESTION", "text": "Q?", "candidates": []},
            ],
            "edges": [],
        }

    def test_zero_answer_violates(self):
        g = self._base()
        self.assertTrue(harness.phase_contract_check(g, "q1", {"q1"}, 0))

    def test_two_answers_violate(self):
        g = self._base()
        for i in (1, 2):
            g["nodes"].append({"id": f"a{i}", "type": "ANSWER", "status": "unanswerable",
                               "text": "t", "refusal_reason": "r", "citations": []})
            g["edges"].append({"from": "q1", "to": f"a{i}", "type": "answered_by"})
        self.assertTrue(harness.phase_contract_check(g, "q1", {"q1"}, 0))

    def test_one_answer_one_edge_passes(self):
        g = self._base()
        g["nodes"].append({"id": "a1", "type": "ANSWER", "status": "unanswerable",
                           "text": "t", "refusal_reason": "r", "citations": []})
        g["edges"].append({"from": "q1", "to": "a1", "type": "answered_by"})
        self.assertEqual([], harness.phase_contract_check(g, "q1", {"q1"}, 0))

    def test_two_incoming_edges_violate(self):
        g = self._base()
        g["nodes"].append({"id": "q2", "type": "QUESTION", "text": "Q2?", "candidates": []})
        g["nodes"].append({"id": "a1", "type": "ANSWER", "status": "unanswerable",
                           "text": "t", "refusal_reason": "r", "citations": []})
        g["edges"].append({"from": "q1", "to": "a1", "type": "answered_by"})
        g["edges"].append({"from": "q2", "to": "a1", "type": "answered_by"})
        self.assertTrue(harness.phase_contract_check(g, "q1", {"q1", "q2"}, 0))

    def test_harness_phase_contract_missing_classification(self):
        def answerer(*, graph, question, attempt, failure_items, prompt):
            qid = question["id"]
            ops = []
            for i in (1, 2):
                node = _answer_node(qid, attempt * 10 + i, "p1", "x")
                node["id"] = f"{qid}::a{attempt}_{i}"
                ops.append({"op": "add_node", "node": node})
                ops.append({"op": "add_edge", "edge": {"from": qid, "to": node["id"], "type": "answered_by"}})
            return {"ops": ops}

        run = harness.run_case(self.case("doc-single"), answerer=answerer, run_id="contract", max_attempts=1)
        self.assertEqual(run["classification"], "phase_contract_missing")


class ReplayTests(HarnessTestBase):
    def test_recording_replay_is_byte_identical_without_llm(self):
        run = harness.run_case(self.case("doc-multi"), run_id="rec")
        self.assertEqual(run["classification"], "ok")
        run_dir = harness.RUNS_ROOT / "rec"
        replayed = harness.replay_recording(run_dir)
        recorded_bytes = (run_dir / "graph.json").read_bytes()
        replayed_bytes = (json.dumps(replayed, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        self.assertEqual(recorded_bytes, replayed_bytes)

    def test_recording_replay_requires_snapshot_and_raw(self):
        harness.run_case(self.case("doc-single"), run_id="rec2")
        src = harness.RUNS_ROOT / "rec2"
        with tempfile.TemporaryDirectory() as d:
            copy1 = pathlib.Path(d) / "nosnap"
            shutil.copytree(src, copy1)
            (copy1 / "input_snapshot.json").unlink()
            with self.assertRaises(harness.ConfigError):
                harness.replay_recording(copy1)
            copy2 = pathlib.Path(d) / "noraw"
            shutil.copytree(src, copy2)
            (copy2 / "raw" / "doc-a.txt").write_text("tampered", encoding="utf-8")
            with self.assertRaises(harness.ConfigError):
                harness.replay_recording(copy2)

    def test_projection_replay_scope_normalized_equal(self):
        harness.run_case(self.case("doc-single"), run_id="proj")
        graph = _load_json(harness.RUNS_ROOT / "proj" / "graph.json")
        a1 = harness.kg_project.project_all(graph)
        a2 = harness.kg_project.project_all(graph)
        canon = lambda obj: json.dumps(obj, ensure_ascii=False, sort_keys=True)
        self.assertEqual(canon(a1["answers"]), canon(a2["answers"]))
        self.assertEqual(canon(a1["grounding_report"]), canon(a2["grounding_report"]))
        self.assertEqual(canon(a1["qa_index"]), canon(a2["qa_index"]))
        self.assertEqual(a1["ledger_md"], a2["ledger_md"])
        # 不承诺逐字节的 created_at 派生字段不存在于产物（ADR-design-004 未决前不声称逐字节）
        self.assertNotIn("created_at", canon(a1["answers"]))

    def test_live_rerun_compares_predicate_results_only(self):
        def answerer(text):
            def inner(*, graph, question, attempt, failure_items, prompt):
                qid = question["id"]
                p = _candidate_passages(graph, qid)[0]
                return _ops_for(qid, attempt, _answer_node(qid, attempt, p["id"], p["text"][:20], text=text))
            return inner

        r1 = harness.run_case(self.case("doc-single"), answerer=answerer("答案一。"), run_id="live1")
        r2 = harness.run_case(self.case("doc-single"), answerer=answerer("另一个答案。"), run_id="live2")
        self.assertEqual("ok", r1["classification"])
        self.assertEqual("ok", r2["classification"])
        g1 = _load_json(harness.RUNS_ROOT / "live1" / "graph.json")
        g2 = _load_json(harness.RUNS_ROOT / "live2" / "graph.json")
        cmp = harness.compare_live_rerun(g1, g2)
        self.assertTrue(cmp["predicates_equal"])
        self.assertEqual({"KG0", "KG1", "KG2", "KG3", "KG4", "KG5"}, set(cmp["results_a"].keys()))
        self.assertEqual({"pass"}, set(cmp["results_a"].values()))
        self.assertNotEqual(
            next(n["text"] for n in g1["nodes"] if n.get("type") == "ANSWER"),
            next(n["text"] for n in g2["nodes"] if n.get("type") == "ANSWER"),
        )


class RunClockTests(HarnessTestBase):
    CLOCK = "1970-01-01T00:00:00Z"

    def _events(self, run_dir):
        return [json.loads(line)
                for line in (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
                if line.strip()]

    def _copy_run(self, run_id, sub):
        dest = pathlib.Path(self._tmp.name) / sub / run_id
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(harness.RUNS_ROOT / run_id, dest)
        return dest

    def _write_events(self, dest, rows):
        (dest / "events.jsonl").write_text(
            "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in rows),
            encoding="utf-8")

    def test_run_clock_first_event_ok_run(self):
        run = harness.run_case(self.case("doc-single"), run_id="clock-ok")
        self.assertEqual("ok", run["classification"])
        events = self._events(harness.RUNS_ROOT / "clock-ok")
        self.assertEqual({
            "run_id": "clock-ok",
            "event": "run_clock",
            "payload": {"clock": self.CLOCK, "source": "injected"},
        }, events[0])
        self.assertEqual(1, sum(1 for e in events if e.get("event") == "run_clock"))
        self.assertTrue(harness.kg_project.is_canonical_clock(events[0]["payload"]["clock"]))

    def test_run_clock_on_early_config_error(self):
        run = harness.run_case(self.case("doc-single"), run_id="clock-cfg",
                               max_sessions=-1)
        self.assertEqual("config_error", run["classification"])
        events = self._events(harness.RUNS_ROOT / "clock-cfg")
        self.assertEqual("run_clock", events[0]["event"])
        self.assertEqual(1, sum(1 for e in events if e.get("event") == "run_clock"))

    def test_run_clock_on_budget_exceeded(self):
        run = harness.run_case(self.case("doc-multi"), run_id="clock-budget",
                               max_sessions=1)
        self.assertEqual("budget_exceeded", run["classification"])
        events = self._events(harness.RUNS_ROOT / "clock-budget")
        self.assertEqual("run_clock", events[0]["event"])
        self.assertEqual(1, sum(1 for e in events if e.get("event") == "run_clock"))

    def test_run_clock_on_backend_error(self):
        def answerer(*, graph, question, attempt, failure_items, prompt):
            raise harness.LiveBackendError("backend down")

        run = harness.run_case(self.case("doc-single"), answerer=answerer,
                               run_id="clock-backend", max_attempts=1)
        self.assertEqual("backend_error", run["classification"])
        events = self._events(harness.RUNS_ROOT / "clock-backend")
        self.assertEqual("run_clock", events[0]["event"])
        self.assertEqual(1, sum(1 for e in events if e.get("event") == "run_clock"))

    def test_run_clock_three_carriers_equal(self):
        harness.run_case(self.case("doc-single"), run_id="clock-carriers")
        run_dir = harness.RUNS_ROOT / "clock-carriers"
        events = self._events(run_dir)
        row = next(e for e in events if e.get("event") == "run_clock")
        run_json = _load_json(run_dir / "run.json")
        finished = [e for e in events if e.get("event") == "run_finished"][-1]
        self.assertEqual(row["payload"]["clock"], run_json["environment"]["clock"])
        self.assertEqual(row["payload"]["clock"], finished["clock"])

    def test_environment_clock_mismatch_rejected_before_mkdir(self):
        before = sorted(p.name for p in harness.RUNS_ROOT.iterdir())
        with self.assertRaises(harness.ConfigError):
            harness.run_case(self.case("doc-single"), run_id="clock-mismatch",
                             environment={"clock": "2000-01-01T00:00:00Z"})
        self.assertEqual(before, sorted(p.name for p in harness.RUNS_ROOT.iterdir()))

    def test_environment_clock_equal_accepted(self):
        run = harness.run_case(self.case("doc-single"), run_id="clock-env-ok",
                               environment={"clock": self.CLOCK, "backend": "llm-api"})
        self.assertEqual("ok", run["classification"])
        run_json = _load_json(harness.RUNS_ROOT / "clock-env-ok" / "run.json")
        self.assertEqual(self.CLOCK, run_json["environment"]["clock"])

    def test_clock_from_events_roundtrip(self):
        harness.run_case(self.case("doc-single"), run_id="clock-restore")
        events_path = harness.RUNS_ROOT / "clock-restore" / "events.jsonl"
        self.assertEqual(self.CLOCK, harness.clock_from_events(events_path))
        self.assertEqual(self.CLOCK,
                         harness.clock_from_events(events_path, run_id="clock-restore"))

    def test_clock_from_events_rejects_invalid_ledgers(self):
        def write(lines):
            p = pathlib.Path(self._tmp.name) / "events.jsonl"
            p.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in lines),
                         encoding="utf-8")
            return p

        good = {"run_id": "r", "event": "run_clock",
                "payload": {"clock": self.CLOCK, "source": "injected"}}
        cases = {
            "missing": [{"event": "run_finished", "clock": self.CLOCK}],
            "duplicate": [good, good],
            "noncanonical": [dict(good, payload={"clock": "1970-01-01T00:00:00+00:00",
                                                 "source": "injected"})],
            "bad_payload": [dict(good, payload={})],
        }
        for case, lines in cases.items():
            with self.subTest(case=case):
                with self.assertRaises(harness.ConfigError):
                    harness.clock_from_events(write(lines))
        with self.subTest(case="run_id_mismatch"):
            with self.assertRaises(harness.ConfigError):
                harness.clock_from_events(write([good]), run_id="other")
        # 顶层 clock 兼容形态
        self.assertEqual(self.CLOCK,
                         harness.clock_from_events(write([{"event": "run_clock",
                                                           "clock": self.CLOCK}])))

    def test_resolve_clock_restored_and_conflicts(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("PROJECT_CLOCK", None)
            self.assertEqual(self.CLOCK, harness.resolve_clock(restored=self.CLOCK))
        with mock.patch.dict(os.environ, {"PROJECT_CLOCK": self.CLOCK}):
            self.assertEqual(self.CLOCK, harness.resolve_clock(restored=self.CLOCK))
        with mock.patch.dict(os.environ, {"PROJECT_CLOCK": "2000-01-01T00:00:00Z"}):
            with self.assertRaises(harness.kg_project.ProjectionError) as cm:
                harness.resolve_clock(restored=self.CLOCK)
            self.assertEqual("INVALID_CLOCK", cm.exception.code)
        with mock.patch.dict(os.environ, {"PROJECT_CLOCK": ""}):
            with self.assertRaises(harness.kg_project.ProjectionError) as cm:
                harness.resolve_clock(restored=self.CLOCK)
            self.assertEqual("INVALID_CLOCK", cm.exception.code)

    def test_run_case_missing_clock_leaves_no_run_dir(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("PROJECT_CLOCK", None)
            before = sorted(p.name for p in harness.RUNS_ROOT.iterdir())
            with self.assertRaises(harness.kg_project.ProjectionError) as cm:
                harness.run_case(self.case("doc-single"), run_id="clock-missing")
            self.assertEqual("MISSING_CLOCK", cm.exception.code)
            self.assertEqual(before, sorted(p.name for p in harness.RUNS_ROOT.iterdir()))

    def test_resolve_clock_normalizes_explicit_before_compare(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("PROJECT_CLOCK", None)
            self.assertEqual(
                self.CLOCK,
                harness.resolve_clock("1970-01-01T00:00:00+00:00", restored=self.CLOCK))

    def test_resolve_clock_rejects_noncanonical_restored(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("PROJECT_CLOCK", None)
            with self.assertRaises(harness.kg_project.ProjectionError) as cm:
                harness.resolve_clock(restored="1970-01-01T00:00:00+00:00")
            self.assertEqual("INVALID_CLOCK", cm.exception.code)

    def test_replay_recording_rejects_tampered_run_clock(self):
        harness.run_case(self.case("doc-single"), run_id="clock-replay")
        src = harness.RUNS_ROOT / "clock-replay"
        events = self._events(src)
        clock_row = next(e for e in events if e.get("event") == "run_clock")

        dup = self._copy_run("clock-replay", "dup")
        self._write_events(dup, events + [clock_row])
        with self.assertRaises(harness.ConfigError):
            harness.replay_recording(dup)

        noncanon = self._copy_run("clock-replay", "noncanon")
        rows = [dict(e) for e in events]
        rows[0] = {**clock_row,
                   "payload": {"clock": "1970-01-01T00:00:00+00:00", "source": "injected"}}
        self._write_events(noncanon, rows)
        with self.assertRaises(harness.ConfigError):
            harness.replay_recording(noncanon)

        wrong_id = self._copy_run("clock-replay", "wrongid")
        rows = [dict(e) for e in events]
        rows[0] = {**clock_row, "run_id": "some-other-run"}
        self._write_events(wrong_id, rows)
        with self.assertRaises(harness.ConfigError):
            harness.replay_recording(wrong_id)

        bad_finished = self._copy_run("clock-replay", "badfinished")
        rows = [dict(e) for e in events]
        idx = next(i for i, e in enumerate(rows) if e.get("event") == "run_finished")
        rows[idx] = {**rows[idx], "clock": "2000-01-01T00:00:00Z"}
        self._write_events(bad_finished, rows)
        with self.assertRaises(harness.ConfigError):
            harness.replay_recording(bad_finished)

    def test_replay_recording_accepts_legacy_without_run_clock(self):
        harness.run_case(self.case("doc-single"), run_id="clock-legacy")
        dest = self._copy_run("clock-legacy", "legacy")
        events = self._events(dest)
        legacy = [e for e in events if e.get("event") != "run_clock"]
        self.assertLess(len(legacy), len(events))
        self._write_events(dest, legacy)
        replayed = harness.replay_recording(dest)
        recorded = (dest / "graph.json").read_bytes()
        replayed_bytes = (json.dumps(replayed, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        self.assertEqual(recorded, replayed_bytes)


class LiveEvidenceTests(HarnessTestBase):
    def _cfg(self):
        return {"endpoint": "https://example.invalid/v1/chat/completions",
                "api_key": "SECRET-KNOWLEDGE-KEY", "provider": "p",
                "model": "m", "timeout": 5.0}

    def _valid_raw_for_doc_single(self):
        loaded = harness.load_case(self.case("doc-single"))
        graph = harness.ingest(loaded["docs"])
        g = harness.build_questions(graph, loaded["questions"])
        q = next(n for n in g["nodes"] if n.get("type") == "QUESTION")
        pid = q["candidates"][0]
        p = next(n for n in g["nodes"] if n.get("id") == pid)
        node = _answer_node(q["id"], 1, pid, p["text"][:20])
        return json.dumps(_ops_for(q["id"], 1, node), ensure_ascii=False)

    def _events(self, run_dir):
        return [json.loads(line)
                for line in (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
                if line.strip()]

    def _domain_prompt_entry(self):
        manifest = json.loads((harness.DOMAIN_PROMPTS_DIR / "manifest.json")
                              .read_text(encoding="utf-8"))
        return manifest["scenarios"][0]

    def _assert_manifest_matches_disk_and_events(self, run_dir, dest, events):
        manifest = json.loads((dest / "raw_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual("raw-manifest-v1", manifest["schema"])
        entries = manifest["files"]
        self.assertEqual(sorted(e["name"] for e in entries),
                         [e["name"] for e in entries])
        by_name = {e["name"]: e for e in entries}
        for entry in entries:
            self.assertEqual({"name", "sha256", "size"}, set(entry))
            disk = run_dir / "raw" / entry["name"]
            self.assertTrue(disk.is_file(), entry["name"])
            self.assertEqual(_sha_file(disk), entry["sha256"])
            self.assertEqual(disk.stat().st_size, entry["size"])
        return by_name

    def test_live_success_records_artifacts_event_fields_and_manifest(self):
        cfg = self._cfg()
        raw_json = self._valid_raw_for_doc_single()
        calls = []

        def fake_call(cfg_, prompt, *, run_id, ledger_path):
            calls.append({"prompt": prompt, "run_id": run_id,
                          "ledger_path": ledger_path})
            return {"raw_text": raw_json, "provider": "p", "model": "m",
                    "session_id": "s1", "raw_output_hash": "sha256:x",
                    "duration_ms": 123}

        with mock.patch.object(harness, "call_llm_api", fake_call):
            answerer = harness.make_live_answerer(cfg, run_id_prefix="live-ok")
            run = harness.run_case(self.case("doc-single"), answerer=answerer,
                                   run_id="live-ok", max_attempts=1)
        self.assertEqual("ok", run["classification"])
        run_dir = harness.RUNS_ROOT / "live-ok"
        prompt_file = run_dir / "raw" / "llm-q1-a1.prompt.txt"
        raw_file = run_dir / "raw" / "llm-q1-a1.txt"
        self.assertTrue(prompt_file.is_file())
        self.assertTrue(raw_file.is_file())
        self.assertEqual(raw_json, raw_file.read_text(encoding="utf-8"))
        self.assertTrue(prompt_file.read_text(encoding="utf-8").endswith(
            calls[0]["prompt"]))
        # 输入文档 raw 不被新文件覆盖
        loaded = harness.load_case(self.case("doc-single"))
        self.assertEqual(loaded["docs"][0]["bytes"],
                         (run_dir / "raw" / "doc-a.txt").read_bytes())

        events = self._events(run_dir)
        attempt_ev = next(e for e in events
                          if e.get("event") == "s2_attempt" and e.get("accepted"))
        self.assertEqual(_sha_file(prompt_file), attempt_ev["prompt_hash"])
        self.assertEqual(_sha_file(raw_file), attempt_ev["raw_hash"])
        self.assertEqual(123, attempt_ev["llm_duration_ms"])
        entry = self._domain_prompt_entry()
        self.assertEqual({
            "scenario_id": entry["scenario_id"],
            "version": entry["version"],
            "content_hash": entry["content_hash"],
        }, attempt_ev["prompt_ref"])
        self.assertTrue(attempt_ev["ops"])

        run_json = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
        self.assertEqual({"clock": harness.resolve_clock()}, run_json["environment"])
        self.assertTrue(run_json.get("started_at"))
        self.assertTrue(run_json.get("finished_at"))
        for path in [run_dir / "run.json", run_dir / "events.jsonl",
                     *sorted((run_dir / "raw").glob("*"))]:
            self.assertNotIn("SECRET-KNOWLEDGE-KEY",
                             path.read_text(encoding="utf-8", errors="ignore"))

        dest = harness.promote_evidence(
            run_dir, "live-ok", pathlib.Path(self._tmp.name) / "evidence")
        by_name = self._assert_manifest_matches_disk_and_events(run_dir, dest, events)
        self.assertEqual(attempt_ev["prompt_hash"],
                         by_name["llm-q1-a1.prompt.txt"]["sha256"])
        self.assertEqual(attempt_ev["raw_hash"],
                         by_name["llm-q1-a1.txt"]["sha256"])

        replayed = harness.replay_recording(run_dir)
        recorded_bytes = (run_dir / "graph.json").read_bytes()
        replayed_bytes = (json.dumps(replayed, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        self.assertEqual(recorded_bytes, replayed_bytes)

    def test_live_patch_invalid_saves_prompt_and_raw_before_parse(self):
        cfg = self._cfg()

        def fake_call(cfg_, prompt, *, run_id, ledger_path):
            return {"raw_text": "这不是 JSON", "provider": "p", "model": "m",
                    "session_id": "s1", "raw_output_hash": None,
                    "duration_ms": 7}

        with mock.patch.object(harness, "call_llm_api", fake_call):
            answerer = harness.make_live_answerer(cfg, run_id_prefix="live-bad")
            run = harness.run_case(self.case("doc-single"), answerer=answerer,
                                   run_id="live-bad", max_attempts=1)
        self.assertEqual("patch_invalid", run["classification"])
        run_dir = harness.RUNS_ROOT / "live-bad"
        prompt_file = run_dir / "raw" / "llm-q1-a1.prompt.txt"
        raw_file = run_dir / "raw" / "llm-q1-a1.txt"
        self.assertTrue(prompt_file.is_file())
        self.assertTrue(raw_file.is_file())
        self.assertEqual("这不是 JSON", raw_file.read_text(encoding="utf-8"))
        event = next(e for e in self._events(run_dir)
                     if e.get("event") == "s2_attempt" and not e.get("accepted"))
        self.assertIn("error", event)
        self.assertEqual(_sha_file(prompt_file), event["prompt_hash"])
        self.assertEqual(_sha_file(raw_file), event["raw_hash"])
        self.assertEqual(7, event["llm_duration_ms"])
        entry = self._domain_prompt_entry()
        self.assertEqual(entry["content_hash"], event["prompt_ref"]["content_hash"])

    def test_live_backend_error_saves_prompt_only_and_manifest_skips_missing_raw(self):
        cfg = self._cfg()

        def fake_call(cfg_, prompt, *, run_id, ledger_path):
            err = harness.LiveBackendError("backend down")
            err.duration_ms = 33
            raise err

        with mock.patch.object(harness, "call_llm_api", fake_call):
            answerer = harness.make_live_answerer(cfg, run_id_prefix="live-err")
            run = harness.run_case(self.case("doc-single"), answerer=answerer,
                                   run_id="live-err", max_attempts=3)
        self.assertEqual("backend_error", run["classification"])
        run_dir = harness.RUNS_ROOT / "live-err"
        prompt_file = run_dir / "raw" / "llm-q1-a1.prompt.txt"
        raw_file = run_dir / "raw" / "llm-q1-a1.txt"
        self.assertTrue(prompt_file.is_file())
        self.assertFalse(raw_file.exists())
        self.assertTrue((run_dir / "raw" / "doc-a.txt").is_file())
        event = next(e for e in self._events(run_dir)
                     if e.get("event") == "s2_attempt" and not e.get("accepted"))
        self.assertIn("backend down", event["error"])
        self.assertEqual(_sha_file(prompt_file), event["prompt_hash"])
        self.assertIsNone(event["raw_hash"])
        self.assertEqual(33, event["llm_duration_ms"])
        entry = self._domain_prompt_entry()
        self.assertEqual(entry["scenario_id"], event["prompt_ref"]["scenario_id"])

        dest = harness.promote_evidence(
            run_dir, "live-err", pathlib.Path(self._tmp.name) / "evidence")
        by_name = self._assert_manifest_matches_disk_and_events(
            run_dir, dest, self._events(run_dir))
        self.assertIn("llm-q1-a1.prompt.txt", by_name)
        self.assertNotIn("llm-q1-a1.txt", by_name)

    def test_run_case_explicit_environment_is_written(self):
        env = {"clock": "1970-01-01T00:00:00Z", "backend": "llm-api",
               "backend_source": "explicit", "provider": "p", "model": "m",
               "endpoint": "https://e", "timeout_s": 5.0, "python": "x"}
        run = harness.run_case(self.case("doc-single"), run_id="env-pass",
                               environment=env)
        self.assertEqual("ok", run["classification"])
        self.assertEqual(env, run["environment"])

    def test_legacy_evidence_manifest_not_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            ev_root = root / "evidence"
            legacy_dir = ev_root / "old-run"
            legacy_dir.mkdir(parents=True)
            legacy = {"schema": "knowledge-evidence-raw-manifest-v1",
                      "files": [{"name": "doc-a.txt", "sha256": "sha256:" + "0" * 64,
                                 "size": 3}]}
            (legacy_dir / "raw_manifest.json").write_text(
                json.dumps(legacy), encoding="utf-8")
            run_dir = root / "run"
            (run_dir / "raw").mkdir(parents=True)
            with self.assertRaises(FileExistsError):
                harness.promote_evidence(run_dir, "old-run", ev_root)
            self.assertEqual(legacy, json.loads(
                (legacy_dir / "raw_manifest.json").read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
