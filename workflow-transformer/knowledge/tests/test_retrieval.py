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


retrieval = load_mod("retrieval")


class RetrievalTests(unittest.TestCase):
    def test_slice_deterministic_and_coordinates_match(self):
        doc = retrieval.make_doc("d1", "D", "Alpha beta.\nGamma delta.\n\nEpsilon.")
        p1 = retrieval.slice_doc(doc, max_chars=100)
        p2 = retrieval.slice_doc(doc, max_chars=100)
        self.assertEqual(p1, p2)
        for p in p1:
            self.assertEqual(p["text"], doc["text"][p["start"]:p["end"]])
            self.assertGreater(p["end"], p["start"])

    def test_stable_tie_break(self):
        passages = [
            {"id": "d1::p2", "start": 10, "end": 20, "text": "B", "type": "PASSAGE"},
            {"id": "d1::p1", "start": 0, "end": 5, "text": "A", "type": "PASSAGE"},
        ]
        # deterministic_candidates sorts by key (doc,start,end,id)
        got = retrieval.deterministic_candidates("no match token xyz", passages, limit=2)
        self.assertEqual(["d1::p1", "d1::p2"], got)

    def test_no_scores_field(self):
        doc = retrieval.make_doc("d1", "D", "苹果 香蕉")
        passages = retrieval.slice_doc(doc)
        q = retrieval.make_question("q1", "苹果", retrieval.deterministic_candidates("苹果", passages))
        self.assertNotIn("score", q)
        for p in passages:
            self.assertNotIn("score", p)

    def test_zero_third_party_imports(self):
        src = (HERE / "retrieval.py").read_text(encoding="utf-8")
        # allow stdlib only; crude but effective guard
        banned = ["numpy", "faiss", "sklearn", "sentence_transformers", "openai", "tiktoken"]
        for b in banned:
            self.assertNotIn(b, src)

    def test_empty_doc_zero_passages(self):
        doc = retrieval.make_doc("d1", "D", "")
        self.assertEqual([], retrieval.slice_doc(doc))

    def test_whitespace_doc_zero_passages(self):
        doc = retrieval.make_doc("d1", "D", " \n\t\n")
        self.assertEqual([], retrieval.slice_doc(doc))


if __name__ == "__main__":
    unittest.main()
