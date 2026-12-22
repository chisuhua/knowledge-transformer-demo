import hashlib
import importlib.util
import pathlib
import unittest

HERE = pathlib.Path(__file__).resolve().parents[1]


def load_mod(name):
    path = HERE / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"knowledge_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


project = load_mod("project")


def sha256_text(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def graph():
    text = "Hello world. Second sentence."
    return {
        "version": "1.0",
        "project": "kg",
        "documents_digest": "tmp",
        "nodes": [
            {"id": "d1", "type": "DOC", "title": "D", "text": text, "sha256": sha256_text(text)},
            {"id": "p1", "type": "PASSAGE", "start": 0, "end": 12, "text": "Hello world."},
            {"id": "q1", "type": "QUESTION", "text": "Q?", "candidates": ["p1"]},
            {"id": "a1", "type": "ANSWER", "status": "answered", "text": "A", "refusal_reason": "",
             "citations": [{"passage_id": "p1", "quote": "Hello world."}]},
        ],
        "edges": [
            {"from": "d1", "to": "p1", "type": "contains"},
            {"from": "q1", "to": "a1", "type": "answered_by"},
        ],
    }


class ProjectTests(unittest.TestCase):
    def test_project_all_has_hash_chain_and_fields(self):
        g = graph()
        art = project.project_all(g)
        self.assertEqual(art["answers"]["graph_hash"], project.graph_hash(g))
        self.assertEqual(art["grounding_report"]["graph_hash"], project.graph_hash(g))
        self.assertEqual(art["qa_index"]["graph_hash"], project.graph_hash(g))
        self.assertEqual(["p1"], art["answers"]["items"][0]["candidates"])
        self.assertEqual(0, art["qa_index"]["passages"][0]["start"])
        self.assertEqual(12, art["qa_index"]["passages"][0]["end"])
        self.assertIn("documents_digest", art["qa_index"])

    def test_fail_closed_missing_citations(self):
        g = graph()
        del g["nodes"][3]["citations"]
        with self.assertRaises(Exception):
            project.project_answers(g)

    def test_fail_closed_invalid_refusal_reason(self):
        g = graph()
        g["nodes"][3]["refusal_reason"] = "should be empty"
        with self.assertRaises(Exception):
            project.project_answers(g)

    def test_fail_closed_missing_passage_start(self):
        g = graph()
        del g["nodes"][1]["start"]
        with self.assertRaises(Exception):
            project.project_all(g)

    def test_documents_digest_changes_on_doc_change(self):
        g = graph()
        d1 = project.compute_documents_digest(g)
        g["nodes"][0]["text"] = "Changed."
        g["nodes"][0]["sha256"] = sha256_text("Changed.")
        g["nodes"][1]["text"] = "Changed."
        g["nodes"][1]["end"] = 8
        d2 = project.compute_documents_digest(g)
        self.assertNotEqual(d1, d2)

    def test_hash_chain_recomputable_per_question(self):
        g = graph()
        art = project.project_all(g)
        answers = art["answers"]
        for item in answers["items"]:
            body = {k: v for k, v in item.items() if k != "hash"}
            self.assertEqual(project.h(body), item["hash"])
        self.assertEqual(
            [{"kind": "question", "id": it["question_id"], "hash": it["hash"]} for it in answers["items"]],
            answers["inputs"],
        )
        report = art["grounding_report"]
        self.assertEqual(
            [{"kind": "question", "id": it["question_id"], "hash": it["hash"]} for it in report["items"]],
            report["inputs"],
        )

    def test_sentinel_seam_fields_pass_through(self):
        # 接缝消费者矩阵：摘录 / 片段 id / 区间哨兵 / 拒答理由 / 候选集 / 文档摘要
        text = "0123456789ABCDEF"
        start, end, sentinel = 7, 13, "789ABC"
        self.assertEqual(text[start:end], sentinel)
        g = {
            "version": "1.0", "project": "kg", "documents_digest": "tmp",
            "nodes": [
                {"id": "d1", "type": "DOC", "title": "D", "text": text, "sha256": sha256_text(text)},
                {"id": "p1", "type": "PASSAGE", "start": start, "end": end, "text": sentinel},
                {"id": "q1", "type": "QUESTION", "text": "Q?", "candidates": ["p1"]},
                {"id": "a1", "type": "ANSWER", "status": "answered", "text": "A", "refusal_reason": "",
                 "citations": [{"passage_id": "p1", "quote": sentinel}]},
            ],
            "edges": [
                {"from": "d1", "to": "p1", "type": "contains"},
                {"from": "q1", "to": "a1", "type": "answered_by"},
            ],
        }
        art = project.project_all(g)
        ans = art["answers"]["items"][0]
        # 摘录 / 片段 id / 区间 哨兵原值透传（不得被 0 或缺省值替代）
        self.assertEqual(ans["citations"][0]["quote"], sentinel)
        self.assertEqual(ans["citations"][0]["passage_id"], "p1")
        self.assertEqual(ans["citations"][0]["start"], start)
        self.assertEqual(ans["citations"][0]["end"], end)
        self.assertEqual(ans["refusal_reason"], "")
        # 候选集与图内逐项相等
        self.assertEqual(ans["candidates"], g["nodes"][2]["candidates"])
        self.assertEqual(art["grounding_report"]["items"][0]["candidates"], ["p1"])
        # qa-index 区间哨兵 + 原文区间一致 + 文档摘要
        passage = art["qa_index"]["passages"][0]
        self.assertEqual(passage["start"], start)
        self.assertEqual(passage["end"], end)
        self.assertEqual(passage["passage_id"], "p1")
        self.assertEqual(passage["text"], text[passage["start"]:passage["end"]])
        self.assertEqual(art["qa_index"]["documents_digest"], project.compute_documents_digest(g))
        # 台账含摘录 / 片段 id / 区间 / 拒答理由列
        self.assertIn(sentinel, art["ledger_md"])
        self.assertIn("passage_id: p1", art["ledger_md"])
        self.assertIn(f"start: {start} | end: {end}", art["ledger_md"])
        self.assertIn("拒答理由", art["ledger_md"])

    def test_unanswerable_refusal_reason_passes_through(self):
        g = {
            "version": "1.0", "project": "kg", "documents_digest": "tmp",
            "nodes": [
                {"id": "d1", "type": "DOC", "title": "D", "text": "", "sha256": sha256_text("")},
                {"id": "q1", "type": "QUESTION", "text": "Q?", "candidates": []},
                {"id": "a1", "type": "ANSWER", "status": "unanswerable", "text": "没有找到依据。",
                 "refusal_reason": "no evidence in candidates", "citations": []},
            ],
            "edges": [{"from": "q1", "to": "a1", "type": "answered_by"}],
        }
        art = project.project_all(g)
        self.assertEqual(art["answers"]["items"][0]["refusal_reason"], "no evidence in candidates")
        self.assertIn("no evidence in candidates", art["ledger_md"])

    def test_mark_stale_after_upstream_change(self):
        g = graph()
        art = project.project_all(g)
        fresh = project.mark_stale(art, g)
        self.assertFalse(fresh["answers"]["stale"])
        self.assertFalse(fresh["answers"]["items"][0]["stale"])
        self.assertFalse(fresh["grounding_report"]["stale"])
        self.assertFalse(fresh["qa_index"]["stale"])

        g2 = graph()
        # 上游变化：改 q1 的 answer 文本（该题答案条目哈希必变）
        g2["nodes"][3]["text"] = "Changed answer"
        stale = project.mark_stale(art, g2)
        self.assertTrue(stale["answers"]["stale"])
        self.assertTrue(stale["answers"]["items"][0]["stale"])
        self.assertTrue(stale["grounding_report"]["stale"])

        # 上游变化：题候选集变（grounding-report 的逐题条目哈希随之变）
        g3 = graph()
        g3["nodes"].insert(2, {"id": "p2", "type": "PASSAGE", "start": 13, "end": 29, "text": "Second sentence."})
        g3["edges"].append({"from": "d1", "to": "p2", "type": "contains"})
        for n in g3["nodes"]:
            if n["id"] == "q1":
                n["candidates"] = ["p1", "p2"]
        stale3 = project.mark_stale(art, g3)
        self.assertTrue(stale3["grounding_report"]["items"][0]["stale"])
        self.assertTrue(stale3["answers"]["items"][0]["stale"])

    def test_mark_stale_only_affected_question(self):
        g = graph()
        g["nodes"].append({"id": "p2", "type": "PASSAGE", "start": 13, "end": 29, "text": "Second sentence."})
        g["edges"].append({"from": "d1", "to": "p2", "type": "contains"})
        g["nodes"].append({"id": "q2", "type": "QUESTION", "text": "Q2?", "candidates": ["p2"]})
        g["nodes"].append({"id": "a2", "type": "ANSWER", "status": "answered", "text": "A2", "refusal_reason": "",
                           "citations": [{"passage_id": "p2", "quote": "Second sentence."}]})
        g["edges"].append({"from": "q2", "to": "a2", "type": "answered_by"})
        art = project.project_all(g)
        g2 = graph()
        g2["nodes"].append({"id": "p2", "type": "PASSAGE", "start": 13, "end": 29, "text": "Second sentence."})
        g2["edges"].append({"from": "d1", "to": "p2", "type": "contains"})
        g2["nodes"].append({"id": "q2", "type": "QUESTION", "text": "Q2?", "candidates": ["p2"]})
        g2["nodes"].append({"id": "a2", "type": "ANSWER", "status": "answered", "text": "A2 changed", "refusal_reason": "",
                            "citations": [{"passage_id": "p2", "quote": "Second sentence."}]})
        g2["edges"].append({"from": "q2", "to": "a2", "type": "answered_by"})
        stale = project.mark_stale(art, g2)
        flags = {it["question_id"]: it["stale"] for it in stale["answers"]["items"]}
        self.assertEqual(flags, {"q1": False, "q2": True})

    def test_reconcile_input_snapshot_ok_and_tamper_red(self):
        g = graph()
        snapshot = {
            "schema": "knowledge-input-snapshot-v1",
            "docs": [{"id": "d1", "title": "D.txt", "sha256": g["nodes"][0]["sha256"], "text": g["nodes"][0]["text"]}],
            "questions": [],
        }
        self.assertEqual([], project.reconcile_input_snapshot(snapshot, g))
        # 文档字节变了但图未重摄取：图内谓词仍绿，只有图外对账能发现
        new_text = "Hello world. Second sentence. EDITED"
        tampered = {
            "schema": "knowledge-input-snapshot-v1",
            "docs": [{"id": "d1", "title": "D.txt", "sha256": sha256_text(new_text), "text": new_text}],
            "questions": [],
        }
        violations = project.reconcile_input_snapshot(tampered, g)
        self.assertTrue(violations)
        self.assertIn("d1", violations[0])
        # KG0 只看图内一致性 ⇒ 仍绿（检测点在图外）
        val = load_mod("validate")
        self.assertTrue(val.validate_graph(g).passed)
        # 反向：图内 DOC.sha256 被改（但文档未变）也报对账不一致
        g2 = graph()
        g2["nodes"][0]["sha256"] = sha256_text("other")
        self.assertTrue(project.reconcile_input_snapshot(snapshot, g2))


class KnowledgeClockTest(unittest.TestCase):
    def test_normalizes_like_design_and_rejects_invalid(self):
        self.assertEqual("2030-01-02T03:04:05Z",
                         project.resolve_clock("2030-01-02T03:04:05.999+00:00"))
        with self.assertRaises(project.ProjectionError) as cm:
            project.resolve_clock("not-a-clock")
        self.assertEqual("INVALID_CLOCK", cm.exception.code)

    def test_missing_clock_fails_closed(self):
        import os
        old = os.environ.pop("PROJECT_CLOCK", None)
        try:
            with self.assertRaises(project.ProjectionError):
                project.resolve_clock()
        finally:
            if old is not None:
                os.environ["PROJECT_CLOCK"] = old

    def test_h_golden_vector_drops_top_level_created_at(self):
        obj = {"id": "X-1", "created_at": "2030-01-02T03:04:05Z",
               "v": 1, "nested": {"created_at": "other"}}
        self.assertEqual("sha256:d3b0af9fbb6653b8", project.h(obj))


if __name__ == "__main__":
    unittest.main()
