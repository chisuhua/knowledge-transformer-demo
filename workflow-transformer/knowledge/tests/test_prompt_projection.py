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


pp = load_mod("prompt_projection")


class PromptProjectionTests(unittest.TestCase):
    def test_k2_contains_only_candidates(self):
        g = {
            "nodes": [
                {"id":"d1","type":"DOC","title":"D","text":"abc def","sha256":"sha256:"+"0"*64},
                {"id":"p1","type":"PASSAGE","start":0,"end":3,"text":"abc"},
                {"id":"p2","type":"PASSAGE","start":4,"end":7,"text":"def"},
                {"id":"q1","type":"QUESTION","text":"Q?","candidates":["p1"]},
            ],
            "edges": []
        }
        k2 = pp.project_role_scope(g, "q1")
        ids = [c["passage_id"] for c in k2["candidates"]]
        self.assertEqual(["p1"], ids)
        self.assertNotIn("p2", str(k2))

    def test_filter_hides_non_visible_target(self):
        items = [
            {"code":"KG3","target":"p2","field":"quote","reason":"bad"},
            {"code":"KG3","target":"p1","field":"quote","reason":"bad"},
        ]
        out = pp.filter_failure_items(items, visible_targets={"p1","q1","a1"}, written_targets={"a1"})
        self.assertEqual(["p1"], [x["target"] for x in out])

    def test_retry_feedback_four_keys_and_attempt(self):
        fb = pp.build_retry_feedback([{"code":"C","target":"t","field":"f","reason":"r"}], attempt=2)
        self.assertEqual(2, fb["attempt"])
        self.assertEqual(["code","target","field","reason"], list(fb["items"][0].keys()))


if __name__ == "__main__":
    unittest.main()
