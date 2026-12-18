import pathlib
import subprocess
import sys
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
REPO = DESIGN.parents[1]
sys.path.insert(0, str(DESIGN))

import failure_items  # noqa: E402


def _rep(items, details):
    """构造与 validate.Report 同形的最小载体（items 三元组 + details 索引映射）。"""
    return {"items": items, "details": details}


class FailureItemsTests(unittest.TestCase):
    def test_produces_four_key_items(self):
        rep = _rep(
            [("FAIL", "I2 依据性", "缺少 realizes 入边")],
            {0: {"target": "N-001", "field": "realizes", "code": None, "level_class": "L2"}},
        )
        out = failure_items.produce_failure_items(rep)
        self.assertEqual(out, ({"code": "I2_GROUNDING", "target": "N-001",
                                "field": "realizes", "reason": "缺少 realizes 入边"},))

    def test_untargeted_failure_produces_nothing(self):
        rep = _rep([("FAIL", "I3 闭合性", "依赖成环 A -> B")], {})
        self.assertEqual(failure_items.produce_failure_items(rep), ())

    def test_l1_is_excluded_from_l2_stream(self):
        rep = _rep([("FAIL", "Schema", "nodes/3: 类型错")],
                   {0: {"target": None, "field": None, "code": None, "level_class": "L1"}})
        self.assertEqual(failure_items.produce_failure_items(rep, level="L2"), ())

    def test_empty_field_is_rejected(self):
        rep = _rep([("FAIL", "I2 依据性", "缺依据")],
                   {0: {"target": "N-001", "field": "", "code": None, "level_class": "L2"}})
        with self.assertRaises(ValueError):
            failure_items.produce_failure_items(rep)

    def test_missing_or_non_string_metadata_is_rejected(self):
        for meta in (
            {"target": "N-001", "field": None, "code": None, "level_class": "L2"},
            {"target": 123, "field": "realizes", "code": None, "level_class": "L2"},
            {"target": "N-001", "field": 456, "code": None, "level_class": "L2"},
        ):
            rep = _rep([("FAIL", "I2 依据性", "缺依据")], {0: meta})
            with self.assertRaises(ValueError):
                failure_items.produce_failure_items(rep)

    def test_importlib_direct_load_without_sys_path(self):
        """R1：生产器可被 importlib 直接加载（不依赖 sys.path）。"""
        code = (
            "import importlib.util, pathlib\n"
            f"p = pathlib.Path({str(DESIGN / 'failure_items.py')!r})\n"
            "spec = importlib.util.spec_from_file_location('fi_direct', p)\n"
            "m = importlib.util.module_from_spec(spec)\n"
            "spec.loader.exec_module(m)\n"
            "rep = {'items': [('FAIL', 'I2 依据性', '缺依据')], "
            "'details': {0: {'target': 'N-001', 'field': 'realizes', "
            "'code': None, 'level_class': 'L2'}}}\n"
            "out = m.produce_failure_items(rep)\n"
            "assert out[0]['code'] == 'I2_GROUNDING', out\n"
        )
        proc = subprocess.run([sys.executable, "-c", code], capture_output=True,
                              text=True, cwd=str(REPO))
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_same_section_msg_yields_same_code(self):
        rep = _rep([("FAIL", "I2 依据性", "缺依据"), ("FAIL", "I2 依据性", "缺依据")],
                   {0: {"target": "N-001", "field": "realizes", "code": None, "level_class": "L2"},
                    1: {"target": "N-002", "field": "realizes", "code": None, "level_class": "L2"}})
        out = failure_items.produce_failure_items(rep)
        self.assertEqual(out[0]["code"], out[1]["code"])
        self.assertEqual(len(out), 2)          # 多节点 ⇒ 拆多条

    def test_explicit_code_overrides_section_mapping(self):
        rep = _rep([("FAIL", "I2 依据性", "缺依据")],
                   {0: {"target": "N-001", "field": "realizes", "code": "CUSTOM", "level_class": "L2"}})
        self.assertEqual(failure_items.produce_failure_items(rep)[0]["code"], "CUSTOM")

    def test_module_has_no_validate_or_kernel_import(self):
        import re
        src = (DESIGN / "failure_items.py").read_text(encoding="utf-8")
        imports = re.findall(r"^\s*(?:import|from)\s+(\w+)", src, re.M)
        self.assertNotIn("validate", imports)
        self.assertNotIn("kernel", imports)

    def test_input_shape_is_validated(self):
        with self.assertRaises(ValueError):
            failure_items.produce_failure_items({"items": "not-a-list", "details": {}})

    def test_source_scope_excludes_other_validators(self):
        """R1：来源只限 validate.py（check_artifacts/check_ledgers/check_handoff 排除 ⇒ 机判）。"""
        import re
        src = (DESIGN / "failure_items.py").read_text(encoding="utf-8")
        imports = re.findall(r"^\s*(?:import|from)\s+(\w+)", src, re.M)
        for excluded in ("validate", "kernel", "check_artifacts", "check_ledgers",
                         "check_handoff"):
            self.assertNotIn(excluded, imports)

    def test_real_validator_produces_failure_items(self):
        """真实校验器 ⇒ 真失败项（不靠手搓 Report）。"""
        import json
        import tempfile

        import validate as validate_mod

        case = DESIGN / "case" / "graph.json"
        graph = json.loads(case.read_text(encoding="utf-8"))
        graph["edges"] = [e for e in graph["edges"] if e["type"] != "realizes"]
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "graph.json"
            path.write_text(json.dumps(graph), encoding="utf-8")
            report = validate_mod.validate(str(path))
        self.assertGreater(report.count("FAIL"), 0)
        self.assertTrue(report.details, "真实校验失败必须带靶向元数据")
        items = failure_items.produce_failure_items(report)
        self.assertGreaterEqual(len(items), 1)
        self.assertTrue(all(item["target"] and item["field"] for item in items))
        self.assertIn("I1_COVERAGE", {item["code"] for item in items})

    def test_accepts_report_object(self):
        import validate
        rep = validate.Report()
        rep.fail("I2 依据性", "缺少依据", target="N-001", field="realizes")
        out = failure_items.produce_failure_items(rep)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["code"], "I2_GROUNDING")


if __name__ == "__main__":
    unittest.main()
