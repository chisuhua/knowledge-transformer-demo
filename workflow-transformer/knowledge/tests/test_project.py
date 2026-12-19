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


if __name__ == "__main__":
    unittest.main()
