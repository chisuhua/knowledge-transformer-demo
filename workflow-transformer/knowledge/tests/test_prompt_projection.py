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

    def _prompt_graph(self):
        return {
            "nodes": [
                {"id":"d1","type":"DOC","title":"D","text":"abcdef","sha256":"sha256:"+"0"*64},
                {"id":"p1","type":"PASSAGE","start":0,"end":3,"text":"abc"},
                {"id":"p2","type":"PASSAGE","start":3,"end":6,"text":"def"},
                {"id":"q1","type":"QUESTION","text":"Q?","candidates":["p1"]},
            ],
            "edges": [],
        }

    def test_render_prompt_k2_only_candidates_no_hidden_ids(self):
        g = self._prompt_graph()
        prompt = pp.render_prompt(g, "q1", attempt=1)
        self.assertIn("p1", prompt)
        self.assertIn("abc", prompt)
        self.assertIn("question_id: q1", prompt)
        # 隐藏标识符：候选集之外片段 id / 文本不得出现
        self.assertNotIn("p2", prompt)
        self.assertNotIn("def", prompt)

    def test_render_prompt_k3_four_keys_bytes_and_attempt(self):
        g = self._prompt_graph()
        items = [{"code":"KG_CITATION_NOT_VERBATIM","target":"q1::a1","field":"citations[0].quote","reason":"not verbatim"}]
        prompt = pp.render_prompt(
            g, "q1", attempt=2, failure_items=items,
            visible_targets={"q1","p1"}, written_targets={"q1::a1"},
        )
        raw = prompt.encode("utf-8")
        self.assertIn(b"attempt: 2", raw)
        for key in (b"code", b"target", b"field", b"reason"):
            self.assertIn(key, raw)
        for value in (b"KG_CITATION_NOT_VERBATIM", b"q1::a1", b"citations[0].quote", b"not verbatim"):
            self.assertIn(value, raw)
        # 隐藏 target 不得泄漏进 prompt
        hidden = [{"code":"KG3","target":"hidden-target","field":"x","reason":"secret"}]
        prompt2 = pp.render_prompt(
            g, "q1", attempt=2, failure_items=hidden,
            visible_targets={"q1","p1"}, written_targets=set(),
        )
        self.assertNotIn("hidden-target", prompt2)
        self.assertNotIn("secret", prompt2)


if __name__ == "__main__":
    unittest.main()
