import copy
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


validate = load_mod("validate")
fc = load_mod("failure_codes")


def sha256_text(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def base_graph(doc_text="Hello world. Second sentence.", passage_text="Hello world.", start=0, end=12):
    doc = {"id": "d1", "type": "DOC", "title": "Doc", "text": doc_text, "sha256": sha256_text(doc_text)}
    passage = {"id": "p1", "type": "PASSAGE", "start": start, "end": end, "text": passage_text}
    q = {"id": "q1", "type": "QUESTION", "text": "Q?", "candidates": ["p1"]}
    a = {"id": "a1", "type": "ANSWER", "status": "answered", "text": "A", "refusal_reason": "",
         "citations": [{"passage_id": "p1", "quote": passage_text}]}
    g = {
        "version": "1.0",
        "project": "kg",
        "documents_digest": "sha256:" + "0" * 64,
        "nodes": [doc, passage, q, a],
        "edges": [
            {"from": "d1", "to": "p1", "type": "contains"},
            {"from": "q1", "to": "a1", "type": "answered_by"},
        ],
    }
    return g


def codes(report):
    out = []
    for i, (level, section, msg) in enumerate(report.items):
        if level != "FAIL":
            continue
        meta = report.details.get(i) or {}
        code = meta.get("code")
        if code:
            out.append(code)
        else:
            # fallback by section
            try:
                out.append(fc.code_for_section(section))
            except Exception:
                pass
    return out


class ValidateV2Tests(unittest.TestCase):
    def test_kg0_pass(self):
        g = base_graph()
        rep = validate.validate_stage(g, "S0_INTAKE")
        self.assertTrue(rep.passed, codes(rep))

    def test_kg0_offset_mismatch(self):
        g = base_graph()
        g["nodes"][1]["end"] = 13  # one char off
        rep = validate.validate_stage(g, "S0_INTAKE")
        self.assertIn(fc.KG0_INGEST, codes(rep))

    def test_kg0_ambiguous_contains(self):
        g = base_graph()
        g["nodes"].append({"id": "d2", "type": "DOC", "title": "D2", "text": "Hello world.", "sha256": sha256_text("Hello world.")})
        g["edges"].append({"from": "d2", "to": "p1", "type": "contains"})
        rep = validate.validate_stage(g, "S0_INTAKE")
        self.assertIn(fc.KG0_INGEST_AMBIGUOUS, codes(rep))

    def test_kg1_answered_empty_citations(self):
        g = base_graph()
        g["nodes"][3]["citations"] = []
        rep = validate.validate_stage(g, "S2_ANSWER", question_id="q1")
        self.assertIn(fc.KG1_CLOSURE, codes(rep))
        # KG2/KG3/KG4 should not fire on empty citations
        self.assertNotIn(fc.KG_CITATION_UNRESOLVED, codes(rep))
        self.assertNotIn(fc.KG_CITATION_NOT_VERBATIM, codes(rep))
        self.assertNotIn(fc.KG_CITATION_OUT_OF_SCOPE, codes(rep))

    def test_kg2_unresolved_passage(self):
        g = base_graph()
        g["nodes"][3]["citations"] = [{"passage_id": "nope", "quote": "Hello world."}]
        rep = validate.validate_stage(g, "S2_ANSWER", question_id="q1")
        self.assertIn(fc.KG_CITATION_UNRESOLVED, codes(rep))
        self.assertNotIn(fc.KG_CITATION_OUT_OF_SCOPE, codes(rep))
        self.assertTrue(rep.passed is False)

    def test_kg3_not_verbatim(self):
        g = base_graph()
        g["nodes"][3]["citations"][0]["quote"] = "Hello wurld."
        rep = validate.validate_stage(g, "S2_ANSWER", question_id="q1")
        self.assertIn(fc.KG_CITATION_NOT_VERBATIM, codes(rep))
        self.assertNotIn(fc.KG_CITATION_OUT_OF_SCOPE, codes(rep))
        self.assertNotIn(fc.KG_CITATION_UNRESOLVED, codes(rep))

    def test_kg4_out_of_scope_but_exists_and_verbatim(self):
        # V2b KG4专属：p2 exists but not in candidates, quote from p2
        g = base_graph(doc_text="Hello world. Second sentence.", passage_text="Hello world.", start=0, end=12)
        # add p2 not in candidates
        g["nodes"].insert(2, {"id": "p2", "type": "PASSAGE", "start": 13, "end": 29, "text": "Second sentence."})
        g["edges"].append({"from": "d1", "to": "p2", "type": "contains"})
        # cite p2 with its own verbatim quote
        g["nodes"][4]["citations"] = [{"passage_id": "p2", "quote": "Second sentence."}]  # answer is index 4 now
        rep = validate.validate_stage(g, "S2_ANSWER", question_id="q1")
        c = codes(rep)
        self.assertIn(fc.KG_CITATION_OUT_OF_SCOPE, c)
        self.assertNotIn(fc.KG_CITATION_UNRESOLVED, c)
        self.assertNotIn(fc.KG_CITATION_NOT_VERBATIM, c)

    def test_kg3_text_containment_adversarial(self):
        # quote from out-of-candidate passage but passage_id points to in-candidate passage
        g = base_graph(doc_text="Hello world. Second sentence.", passage_text="Hello world.", start=0, end=12)
        g["nodes"].insert(2, {"id": "p2", "type": "PASSAGE", "start": 13, "end": 29, "text": "Second sentence."})
        g["edges"].append({"from": "d1", "to": "p2", "type": "contains"})
        # cite p1 but quote is from p2
        g["nodes"][4]["citations"] = [{"passage_id": "p1", "quote": "Second sentence."}]
        rep = validate.validate_stage(g, "S2_ANSWER", question_id="q1")
        c = codes(rep)
        self.assertIn(fc.KG_CITATION_NOT_VERBATIM, c)
        self.assertNotIn(fc.KG_CITATION_OUT_OF_SCOPE, c)

    def test_kg5_two_answers_same_question(self):
        g = base_graph()
        a2 = {"id": "a2", "type": "ANSWER", "status": "answered", "text": "A2", "refusal_reason": "",
              "citations": [{"passage_id": "p1", "quote": "Hello world."}]}
        g["nodes"].append(a2)
        g["edges"].append({"from": "q1", "to": "a2", "type": "answered_by"})
        rep = validate.validate_stage(g, "S3_GROUND")
        self.assertIn(fc.KG5_BIJECTION, codes(rep))

    def test_kg5_answer_without_in_edge(self):
        g = base_graph()
        # remove answered_by edge
        g["edges"] = [e for e in g["edges"] if e["type"] != "answered_by"]
        rep = validate.validate_stage(g, "S3_GROUND")
        self.assertIn(fc.KG5_BIJECTION, codes(rep))

    def test_kg5_single_scope_only_out_edge_count(self):
        # S2: single-scope should not require whole-graph in-edge uniqueness across other questions
        g = base_graph()
        # add second question without answer
        g["nodes"].append({"id": "q2", "type": "QUESTION", "text": "Q2?", "candidates": ["p1"]})
        rep = validate.validate_stage(g, "S2_ANSWER", question_id="q1")
        # should pass single-q KG5 for q1 even though q2 unanswered
        self.assertNotIn(fc.KG5_BIJECTION, codes(rep))

    def test_kg5_whole_scope_catches_unanswered_question(self):
        g = base_graph()
        g["nodes"].append({"id": "q2", "type": "QUESTION", "text": "Q2?", "candidates": ["p1"]})
        rep = validate.validate_stage(g, "S3_GROUND")
        self.assertIn(fc.KG5_BIJECTION, codes(rep))

    def test_v2c_unanswerable_empty_candidates_all_green(self):
        doc = {"id": "d1", "type": "DOC", "title": "Doc", "text": "", "sha256": sha256_text("")}
        q = {"id": "q1", "type": "QUESTION", "text": "Q?", "candidates": []}
        a = {"id": "a1", "type": "ANSWER", "status": "unanswerable", "text": "文档中没有提到。", "refusal_reason": "no evidence", "citations": []}
        g = {"version": "1.0", "project": "kg", "documents_digest": "sha256:" + "0" * 64,
             "nodes": [doc, q, a], "edges": [{"from": "q1", "to": "a1", "type": "answered_by"}]}
        rep = validate.validate_graph(g)
        self.assertTrue(rep.passed, codes(rep))

    def test_v2c_same_graph_answered_is_kg1_red(self):
        doc = {"id": "d1", "type": "DOC", "title": "Doc", "text": "", "sha256": sha256_text("")}
        q = {"id": "q1", "type": "QUESTION", "text": "Q?", "candidates": []}
        a = {"id": "a1", "type": "ANSWER", "status": "answered", "text": "guess", "refusal_reason": "", "citations": []}
        g = {"version": "1.0", "project": "kg", "documents_digest": "sha256:" + "0" * 64,
             "nodes": [doc, q, a], "edges": [{"from": "q1", "to": "a1", "type": "answered_by"}]}
        rep = validate.validate_graph(g)
        self.assertIn(fc.KG1_CLOSURE, codes(rep))


class CoordinateTests(unittest.TestCase):
    def test_crlf_and_trailing_space_green(self):
        text = "Hello world.\r\nSecond line.  "
        # passage includes CRLF and trailing spaces
        start = 0
        end = len(text)
        ptext = text[start:end]
        doc = {"id":"d1","type":"DOC","title":"D","text":text,"sha256":sha256_text(text)}
        p = {"id":"p1","type":"PASSAGE","start":start,"end":end,"text":ptext}
        q = {"id":"q1","type":"QUESTION","text":"Q?","candidates":["p1"]}
        a = {"id":"a1","type":"ANSWER","status":"answered","text":"ok","refusal_reason":"",
             "citations":[{"passage_id":"p1","quote":"Hello world.\r\nSecond line.  "}]}
        g = {"version":"1.0","project":"kg","documents_digest":"sha256:"+"0"*64,"nodes":[doc,p,q,a],
             "edges":[{"from":"d1","to":"p1","type":"contains"},{"from":"q1","to":"a1","type":"answered_by"}]}
        rep = validate.validate_graph(g)
        self.assertTrue(rep.passed, codes(rep))

    def test_fullwidth_vs_halfwidth_space_red(self):
        g = base_graph(doc_text="Hello\u3000world.", passage_text="Hello\u3000world.", start=0, end=12)
        g["nodes"][3]["citations"][0]["quote"] = "Hello world."  # half-width
        rep = validate.validate_stage(g, "S2_ANSWER", question_id="q1")
        self.assertIn(fc.KG_CITATION_NOT_VERBATIM, codes(rep))

    def test_nfc_nfd_red(self):
        nfc = "caf\u00e9"  # é
        nfd = "cafe\u0301"
        g = base_graph(doc_text=nfc, passage_text=nfc, start=0, end=len(nfc))
        g["nodes"][3]["citations"][0]["quote"] = nfd
        rep = validate.validate_stage(g, "S2_ANSWER", question_id="q1")
        self.assertIn(fc.KG_CITATION_NOT_VERBATIM, codes(rep))

    def test_combining_char_green_when_exact(self):
        text = "cafe\u0301!"
        g = base_graph(doc_text=text, passage_text=text, start=0, end=len(text))
        rep = validate.validate_graph(g)
        self.assertTrue(rep.passed, codes(rep))

    def test_emoji_green_when_exact(self):
        text = "ok 😀 done"
        # emoji is one codepoint in python
        start = text.index("😀")
        end = start + 1
        g = base_graph(doc_text=text, passage_text="😀", start=start, end=end)
        g["nodes"][3]["citations"][0]["quote"] = "😀"
        rep = validate.validate_graph(g)
        self.assertTrue(rep.passed, codes(rep))

    def test_json_escape_not_red_after_parse(self):
        # simulate parsed JSON string (already unescaped)
        quote = "line\nnext"
        text = "line\nnext end"
        g = base_graph(doc_text=text, passage_text="line\nnext", start=0, end=len("line\nnext"))
        g["nodes"][3]["citations"][0]["quote"] = quote
        rep = validate.validate_graph(g)
        self.assertTrue(rep.passed, codes(rep))

    def test_empty_quote_red(self):
        g = base_graph()
        g["nodes"][3]["citations"][0]["quote"] = ""
        rep = validate.validate_stage(g, "S2_ANSWER", question_id="q1")
        self.assertIn(fc.KG_CITATION_NOT_VERBATIM, codes(rep))

    def test_single_char_quote_green(self):
        g = base_graph(doc_text="Hello world.", passage_text="Hello world.", start=0, end=12)
        g["nodes"][3]["citations"][0]["quote"] = "H"
        rep = validate.validate_graph(g)
        self.assertTrue(rep.passed, codes(rep))

    def test_punctuation_quote_green(self):
        g = base_graph(doc_text="Hello world.", passage_text="Hello world.", start=0, end=12)
        g["nodes"][3]["citations"][0]["quote"] = "."
        rep = validate.validate_graph(g)
        self.assertTrue(rep.passed, codes(rep))

    def test_quote_equals_whole_passage_green(self):
        g = base_graph()
        rep = validate.validate_graph(g)
        self.assertTrue(rep.passed, codes(rep))

    def test_cross_passage_quote_red(self):
        # one citation cannot span two passages; here quote includes boundary across passages
        text = "Hello world. Second sentence."
        g = base_graph(doc_text=text, passage_text="Hello world.", start=0, end=12)
        g["nodes"].insert(2, {"id":"p2","type":"PASSAGE","start":13,"end":29,"text":"Second sentence."})
        g["edges"].append({"from":"d1","to":"p2","type":"contains"})
        g["nodes"][4]["citations"] = [{"passage_id":"p1","quote":"Hello world. Second"}]
        rep = validate.validate_stage(g, "S2_ANSWER", question_id="q1")
        self.assertIn(fc.KG_CITATION_NOT_VERBATIM, codes(rep))

    def test_repeated_text_same_doc_green(self):
        text = "Hi Hi"
        doc = {"id":"d1","type":"DOC","title":"D","text":text,"sha256":sha256_text(text)}
        p1 = {"id":"p1","type":"PASSAGE","start":0,"end":2,"text":"Hi"}
        p2 = {"id":"p2","type":"PASSAGE","start":3,"end":5,"text":"Hi"}
        q = {"id":"q1","type":"QUESTION","text":"Q?","candidates":["p1","p2"]}
        a = {"id":"a1","type":"ANSWER","status":"answered","text":"ok","refusal_reason":"",
             "citations":[{"passage_id":"p2","quote":"Hi"}]}
        g = {"version":"1.0","project":"kg","documents_digest":"sha256:"+"0"*64,"nodes":[doc,p1,p2,q,a],
             "edges":[{"from":"d1","to":"p1","type":"contains"},{"from":"d1","to":"p2","type":"contains"},{"from":"q1","to":"a1","type":"answered_by"}]}
        rep = validate.validate_graph(g)
        self.assertTrue(rep.passed, codes(rep))

    def test_identical_text_two_docs_green(self):
        t = "Same."
        d1 = {"id":"d1","type":"DOC","title":"D1","text":t,"sha256":sha256_text(t)}
        d2 = {"id":"d2","type":"DOC","title":"D2","text":t,"sha256":sha256_text(t)}
        p1 = {"id":"p1","type":"PASSAGE","start":0,"end":5,"text":"Same."}
        p2 = {"id":"p2","type":"PASSAGE","start":0,"end":5,"text":"Same."}
        q = {"id":"q1","type":"QUESTION","text":"Q?","candidates":["p2"]}
        a = {"id":"a1","type":"ANSWER","status":"answered","text":"ok","refusal_reason":"",
             "citations":[{"passage_id":"p2","quote":"Same."}]}
        g = {"version":"1.0","project":"kg","documents_digest":"sha256:"+"0"*64,"nodes":[d1,d2,p1,p2,q,a],
             "edges":[{"from":"d1","to":"p1","type":"contains"},{"from":"d2","to":"p2","type":"contains"},{"from":"q1","to":"a1","type":"answered_by"}]}
        rep = validate.validate_graph(g)
        self.assertTrue(rep.passed, codes(rep))

    def test_overlapping_passages_not_red(self):
        text = "abcdef"
        doc = {"id":"d1","type":"DOC","title":"D","text":text,"sha256":sha256_text(text)}
        p1 = {"id":"p1","type":"PASSAGE","start":0,"end":4,"text":"abcd"}
        p2 = {"id":"p2","type":"PASSAGE","start":2,"end":6,"text":"cdef"}
        q = {"id":"q1","type":"QUESTION","text":"Q?","candidates":["p1"]}
        a = {"id":"a1","type":"ANSWER","status":"answered","text":"ok","refusal_reason":"",
             "citations":[{"passage_id":"p1","quote":"bc"}]}
        g = {"version":"1.0","project":"kg","documents_digest":"sha256:"+"0"*64,"nodes":[doc,p1,p2,q,a],
             "edges":[{"from":"d1","to":"p1","type":"contains"},{"from":"d1","to":"p2","type":"contains"},{"from":"q1","to":"a1","type":"answered_by"}]}
        rep = validate.validate_graph(g)
        self.assertTrue(rep.passed, codes(rep))


def _codes_of(graph, stage="S3_GROUND", question_id=None):
    if stage == "S3_GROUND":
        rep = validate.validate_stage(graph, stage)
    else:
        rep = validate.validate_stage(graph, stage, question_id=question_id)
    return set(codes(rep))


class ReverseSelfCheckTests(unittest.TestCase):
    """V2a ⑥：把谓词故意实现错 ⇒ 对应反例必须抓得住。

    每个用例：(1) 真实现抓得住定向反例；(2) 故意写错的实现对该反例返回绿；
    (3) 把反例断言套在错实现上必须 AssertionError（证明反例有判别力）。
    """

    def _assert_catches(self, expected_code, real_codes, wrong_codes):
        self.assertIn(expected_code, real_codes)
        self.assertNotIn(expected_code, wrong_codes)
        with self.assertRaises(AssertionError):
            self.assertIn(expected_code, wrong_codes)

    def _kg0_offset_graph(self):
        g = base_graph()
        g["nodes"][1]["end"] = 13
        return g

    def test_kg0_ingest_reverse(self):
        graph = self._kg0_offset_graph()
        real = _codes_of(graph, "S0_INTAKE")

        def wrong(graph):
            # 错实现：只判区间不越界，不判切片文本一致
            nodes, edges, _out, inc = validate._index(graph)
            out = set()
            for n in graph.get("nodes", []):
                if not isinstance(n, dict) or n.get("type") != "PASSAGE":
                    continue
                cedges = validate._contains_in_edges(inc, edges, n.get("id"))
                if len(cedges) != 1:
                    out.add(fc.KG0_INGEST)
                    continue
                doc = nodes.get(cedges[0].get("from"))
                if isinstance(doc, dict) and not (0 <= n.get("start", -1) < n.get("end", -1) <= len(doc.get("text", ""))):
                    out.add(fc.KG0_INGEST)
            return out

        self._assert_catches(fc.KG0_INGEST, real, wrong(graph))

    def test_kg0_ambiguous_reverse(self):
        g = base_graph()
        g["nodes"].append({"id": "d2", "type": "DOC", "title": "D2", "text": "Hello world.", "sha256": sha256_text("Hello world.")})
        g["edges"].append({"from": "d2", "to": "p1", "type": "contains"})
        real = _codes_of(g, "S0_INTAKE")

        def wrong(graph):
            # 错实现：只取第一条 contains 入边（忽略归属不唯一）
            nodes, edges, _out, inc = validate._index(graph)
            out = set()
            for n in graph.get("nodes", []):
                if not isinstance(n, dict) or n.get("type") != "PASSAGE":
                    continue
                cedges = validate._contains_in_edges(inc, edges, n.get("id"))
                if len(cedges) >= 1:
                    doc = nodes.get(cedges[0].get("from"))
                    if isinstance(doc, dict) and isinstance(doc.get("text"), str) and n.get("text") != doc["text"][n.get("start", 0):n.get("end", 0)]:
                        out.add(fc.KG0_INGEST)
                else:
                    out.add(fc.KG0_INGEST)
            return out

        self._assert_catches(fc.KG0_INGEST_AMBIGUOUS, real, wrong(g))

    def test_kg1_reverse(self):
        g = base_graph()
        g["nodes"][3]["citations"] = []
        real = _codes_of(g, "S2_ANSWER", "q1")

        def wrong(graph):
            # 错实现：只看 status 与文本，漏判 citations 为空
            out = set()
            for n in graph.get("nodes", []):
                if isinstance(n, dict) and n.get("type") == "ANSWER" and n.get("status") not in ("answered", "unanswerable"):
                    out.add(fc.KG1_CLOSURE)
            return out

        self._assert_catches(fc.KG1_CLOSURE, real, wrong(g))

    def test_kg2_reverse(self):
        g = base_graph()
        g["nodes"][3]["citations"] = [{"passage_id": "nope", "quote": "Hello world."}]
        real = _codes_of(g, "S2_ANSWER", "q1")

        def wrong(graph):
            # 错实现：不可达引用直接跳过（不报 KG2）
            nodes, _edges, _out, inc = validate._index(graph)
            out = set()
            for n in graph.get("nodes", []):
                if not isinstance(n, dict) or n.get("type") != "ANSWER":
                    continue
                for c in n.get("citations") or []:
                    p, _doc, status = validate._passage_doc(nodes, inc, c.get("passage_id"))
                    if status != "ok":
                        continue  # 错：静默放行不可达引用
            return out

        self._assert_catches(fc.KG_CITATION_UNRESOLVED, real, wrong(g))

    def test_kg3_reverse_text_containment(self):
        # V2b 文本包含对抗反例：quote 取自 p2，但 passage_id=p1
        g = base_graph()
        g["nodes"].insert(2, {"id": "p2", "type": "PASSAGE", "start": 13, "end": 29, "text": "Second sentence."})
        g["edges"].append({"from": "d1", "to": "p2", "type": "contains"})
        g["nodes"][4]["citations"] = [{"passage_id": "p1", "quote": "Second sentence."}]
        real = _codes_of(g, "S2_ANSWER", "q1")

        def wrong(graph):
            # 错实现：只要 quote 出现在任一 DOC 原文中就放行（文本包含判定）
            doc_texts = [n.get("text", "") for n in graph.get("nodes", []) if isinstance(n, dict) and n.get("type") == "DOC"]
            out = set()
            for n in graph.get("nodes", []):
                if not isinstance(n, dict) or n.get("type") != "ANSWER":
                    continue
                for c in n.get("citations") or []:
                    q = c.get("quote")
                    if not any(isinstance(t, str) and q in t for t in doc_texts):
                        out.add(fc.KG_CITATION_NOT_VERBATIM)
            return out

        self._assert_catches(fc.KG_CITATION_NOT_VERBATIM, real, wrong(g))

    def test_kg4_reverse(self):
        g = base_graph()
        g["nodes"].insert(2, {"id": "p2", "type": "PASSAGE", "start": 13, "end": 29, "text": "Second sentence."})
        g["edges"].append({"from": "d1", "to": "p2", "type": "contains"})
        g["nodes"][4]["citations"] = [{"passage_id": "p2", "quote": "Second sentence."}]
        real = _codes_of(g, "S2_ANSWER", "q1")

        def wrong(graph):
            # 错实现：不判候选集闭包（只看引用可达/逐字）
            nodes, _edges, _out, inc = validate._index(graph)
            out = set()
            for n in graph.get("nodes", []):
                if not isinstance(n, dict) or n.get("type") != "ANSWER":
                    continue
                for c in n.get("citations") or []:
                    p, _doc, status = validate._passage_doc(nodes, inc, c.get("passage_id"))
                    if status != "ok":
                        out.add(fc.KG_CITATION_UNRESOLVED)
                        continue
                    if not isinstance(c.get("quote"), str) or c["quote"] not in p.get("text", ""):
                        out.add(fc.KG_CITATION_NOT_VERBATIM)
            return out

        self._assert_catches(fc.KG_CITATION_OUT_OF_SCOPE, real, wrong(g))

    def test_kg5_reverse(self):
        g = base_graph()
        g["nodes"].append({"id": "a2", "type": "ANSWER", "status": "answered", "text": "A2", "refusal_reason": "",
                           "citations": [{"passage_id": "p1", "quote": "Hello world."}]})
        g["edges"].append({"from": "q1", "to": "a2", "type": "answered_by"})
        real = _codes_of(g, "S3_GROUND")

        def wrong(graph):
            # 错实现：只判每题至少一条出边（漏判一一对应）
            nodes, _edges, _out, _inc = validate._index(graph)
            out = set()
            for e in graph.get("edges", []):
                if isinstance(e, dict) and e.get("type") == "answered_by":
                    if validate._node_type(nodes, e.get("from")) != "QUESTION" or validate._node_type(nodes, e.get("to")) != "ANSWER":
                        out.add(fc.KG5_BIJECTION)
            # wrong: 不检查数量（一题多答 / 孤儿答案都放行）
            return out

        self._assert_catches(fc.KG5_BIJECTION, real, wrong(g))


if __name__ == "__main__":
    unittest.main()
