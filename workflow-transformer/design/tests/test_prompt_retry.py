import json
import pathlib
import sys
import tempfile
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN))

import prompt_retry  # noqa: E402


class RetryLoopTests(unittest.TestCase):
    def test_attempts_increment_and_stop_on_success(self):
        seen = []

        def attempt_fn(attempt, k3):
            seen.append((attempt, tuple(k3)))
            return {"ok": attempt >= 2, "failure_items": () if attempt >= 2 else (
                {"code": "I2_GROUNDING", "target": "N-001", "field": "realizes",
                 "reason": "缺依据"},)}

        result = prompt_retry.run_prompt_attempts(attempt_fn, max_attempts=3)
        self.assertEqual([a for a, _ in seen], [1, 2])
        self.assertEqual(seen[0][1], ())          # 第 1 轮无反馈
        self.assertEqual(len(seen[1][1]), 1)      # 第 2 轮带上第 1 轮失败项
        self.assertFalse(result["retry_exhausted"])

    def test_exhausts_and_reports(self):
        def attempt_fn(attempt, k3):
            return {"ok": False, "failure_items": (
                {"code": "I2_GROUNDING", "target": "N-001", "field": "realizes",
                 "reason": "缺依据"},)}

        result = prompt_retry.run_prompt_attempts(attempt_fn, max_attempts=3)
        self.assertTrue(result["retry_exhausted"])
        self.assertEqual(result["attempts"], 3)

    def test_no_failure_items_means_single_attempt(self):
        calls = []

        def attempt_fn(attempt, k3):
            calls.append(attempt)
            return {"ok": False, "failure_items": ()}

        result = prompt_retry.run_prompt_attempts(attempt_fn, max_attempts=3)
        self.assertEqual(calls, [1])
        self.assertFalse(result["retry_exhausted"])

    def test_max_attempts_is_three_by_default(self):
        self.assertEqual(prompt_retry.DEFAULT_MAX_ATTEMPTS, 3)

    def test_module_has_no_module_level_kernel_import(self):
        import ast
        tree = ast.parse((DESIGN / "prompt_retry.py").read_text(encoding="utf-8"))
        module_level = []
        for node in tree.body:
            if isinstance(node, ast.Import):
                module_level.extend(a.name for a in node.names)
            elif isinstance(node, ast.ImportFrom):
                module_level.append(node.module or "")
        self.assertFalse([m for m in module_level if m.split(".")[0] == "kernel"])

    def test_producer_is_called_by_this_module(self):
        # 门禁的「真实调用点」判据：生产者不是只被测试调用
        src = (DESIGN / "prompt_retry.py").read_text(encoding="utf-8")
        self.assertIn("produce_failure_items", src)


class DomainAttemptFnTests(unittest.TestCase):
    def test_attempt_fn_produces_and_filters_failures(self):
        graph = {"nodes": [
            {"id": "REQ-001", "type": "REQ", "text": "must do X"},
            {"id": "OPTION-9", "type": "OPTION", "text": "CANARY", "recommendation": "CANARY_REC"},
        ]}
        with tempfile.TemporaryDirectory() as d:
            graph_path = pathlib.Path(d) / "graph.json"
            graph_path.write_text(json.dumps(graph), encoding="utf-8")
            calls = []

            def run_one(attempt, k3, scope, graph):
                calls.append((attempt, tuple(k3)))

            def validate_graph(path):
                rep = validate_mod.Report()
                rep.fail("I2 依据性", "缺少 realizes 入边", target="REQ-001",
                         field="realizes")
                rep.fail("I3 闭合性", "依赖成环 A -> B")     # 无靶向 ⇒ 不产条目
                return rep

            import validate as validate_mod
            attempt_fn = prompt_retry.build_domain_attempt_fn(
                graph_path=str(graph_path), role="architect", allowlist=["REQ"],
                run_one=run_one, validate_graph=validate_graph)
            result = attempt_fn(1, ())
            self.assertEqual(len(result["failure_items"]), 1)
            self.assertEqual(result["failure_items"][0]["code"], "I2_GROUNDING")
            self.assertFalse(result["ok"])
            self.assertEqual(calls, [(1, ())])

    def test_scope_is_recomputed_each_round(self):
        """范围必须**按当轮图**重算：轮间图变化 ⇒ 新节点在本轮可见（不得复用上一轮 scope）。"""
        import json
        import tempfile

        import validate as validate_mod

        with tempfile.TemporaryDirectory() as d:
            graph_path = pathlib.Path(d) / "graph.json"

            def write_graph(node_ids):
                graph = {"nodes": [{"id": nid, "type": "REQ", "text": nid} for nid in node_ids]}
                graph_path.write_text(json.dumps(graph), encoding="utf-8")

            def run_one(attempt, k3, scope, graph):
                self.assertIn("visible_targets", scope)

            def validate_graph(path):
                with open(path, encoding="utf-8") as fh:
                    graph = json.load(fh)
                rep = validate_mod.Report()
                for node in graph["nodes"]:
                    rep.fail("I1 覆盖性", f"REQ {node['id']} 没有任何 ELEM 承载（缺 realizes 入边）",
                             target=node["id"], field="realizes")
                return rep

            attempt_fn = prompt_retry.build_domain_attempt_fn(
                graph_path=str(graph_path), role="architect", allowlist=["REQ"],
                run_one=run_one, validate_graph=validate_graph)

            write_graph(["REQ-001"])
            first = attempt_fn(1, ())
            self.assertEqual({i["target"] for i in first["failure_items"]}, {"REQ-001"})

            write_graph(["REQ-001", "REQ-002"])
            second = attempt_fn(2, first["failure_items"])
            # 第 2 轮：新节点 REQ-002 也在可见范围 ⇒ 证明 scope 按当轮图重算
            self.assertEqual({i["target"] for i in second["failure_items"]},
                             {"REQ-001", "REQ-002"})

    def test_attempt_fn_filters_out_of_scope_targets(self):
        graph = {"nodes": [{"id": "REQ-001", "type": "REQ", "text": "must do X"}]}
        with tempfile.TemporaryDirectory() as d:
            graph_path = pathlib.Path(d) / "graph.json"
            graph_path.write_text(json.dumps(graph), encoding="utf-8")

            def run_one(attempt, k3, scope, graph):
                pass

            def validate_graph(path):
                import validate as validate_mod
                rep = validate_mod.Report()
                rep.fail("I2 依据性", "缺依据", target="NOPE-999", field="realizes")
                return rep

            attempt_fn = prompt_retry.build_domain_attempt_fn(
                graph_path=str(graph_path), role="architect", allowlist=["REQ"],
                run_one=run_one, validate_graph=validate_graph)
            result = attempt_fn(1, ())
            self.assertEqual(result["failure_items"], ())   # target 不可见 ⇒ 被层 1 过滤
            self.assertTrue(result["ok"])

    def test_negative_wiring_mutation_leaks_canary(self):
        """R2 负向接线反例：真实 attempt 链路经层 1 + 层 2；去掉任一层 ⇒ canary 进 K3。"""
        import prompt_projection
        import validate as validate_mod

        graph = {"nodes": [
            {"id": "REQ-001", "type": "REQ", "text": "must do X"},
            {"id": "OPTION-9", "type": "OPTION", "text": "CANARY_OPTION_TEXT",
             "recommendation": "CANARY_REC_TEXT"},
        ]}
        with tempfile.TemporaryDirectory() as d:
            graph_path = pathlib.Path(d) / "graph.json"
            graph_path.write_text(json.dumps(graph), encoding="utf-8")

            def run_one(attempt, k3, scope, graph):
                pass

            def validate_graph(path):
                rep = validate_mod.Report()
                # 可见 target 但 reason 泄露隐藏载荷 ⇒ 层 2 必须拦
                rep.fail("I2 依据性", "泄露 CANARY_REC_TEXT", target="REQ-001",
                         field="realizes")
                # 范围外 target ⇒ 层 1 必须拦
                rep.fail("I2 依据性", "范围外 OPTION-9", target="OPTION-9",
                         field="realizes")
                return rep

            def build():
                return prompt_retry.build_domain_attempt_fn(
                    graph_path=str(graph_path), role="architect", allowlist=["REQ"],
                    run_one=run_one, validate_graph=validate_graph)

            real = build()(1, ())
            self.assertEqual(real["failure_items"], ())

            orig = prompt_projection.filter_failure_items
            try:
                # 变异①：两层过滤调用都去掉 ⇒ canary 与范围外条目进入 K3
                prompt_projection.filter_failure_items = lambda items, **kw: tuple(items)
                leaked = build()(1, ())
                blob = json.dumps(leaked["failure_items"], ensure_ascii=False)
                self.assertIn("CANARY_REC_TEXT", blob)
                self.assertIn("OPTION-9", blob)

                # 变异②：只保留层 1（去掉层 2）⇒ 可见 target 的 canary reason 仍泄露
                def layer1_only(items, **kw):
                    return prompt_projection.filter_visible_failures(
                        items, visible_targets=kw.get("visible_targets", ()),
                        written_targets=kw.get("written_targets", ()))

                prompt_projection.filter_failure_items = layer1_only
                leaked_l2 = build()(1, ())
                blob2 = json.dumps(leaked_l2["failure_items"], ensure_ascii=False)
                self.assertIn("CANARY_REC_TEXT", blob2)
                self.assertNotIn("OPTION-9", blob2)
            finally:
                prompt_projection.filter_failure_items = orig


if __name__ == "__main__":
    unittest.main()
