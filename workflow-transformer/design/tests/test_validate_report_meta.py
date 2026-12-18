import pathlib
import sys
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN))

import validate  # noqa: E402


class ReportMetaTests(unittest.TestCase):
    def test_items_shape_unchanged(self):
        rep = validate.Report()
        rep.fail("I2 依据性", "缺少依据")
        rep.warn("Schema", "警告")
        self.assertEqual(rep.items[0], ("FAIL", "I2 依据性", "缺少依据"))
        self.assertEqual(len(rep.items), 2)

    def test_details_indexed_by_item_position(self):
        rep = validate.Report()
        rep.fail("I2 依据性", "缺少依据", target="N-001", field="realizes", code="I2_GROUNDING")
        rep.fail("I3 闭合性", "未闭合")
        self.assertEqual(rep.details[0]["target"], "N-001")
        self.assertEqual(rep.details[0]["field"], "realizes")
        self.assertEqual(rep.details[0]["code"], "I2_GROUNDING")
        self.assertNotIn(1, rep.details)          # 未给元数据 ⇒ 不留记录
        self.assertEqual(rep.count("FAIL"), 2)     # count 不受影响

    def test_render_output_unchanged(self):
        import io
        import contextlib
        rep = validate.Report()
        rep.fail("I2 依据性", "缺少依据", target="N-001", field="realizes")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            validate.render(rep, "x.json")
        out = buf.getvalue()
        self.assertIn("[FAIL] I2 依据性: 缺少依据", out)
        self.assertIn("FAIL=1", out)

    def test_level_class_defaults_to_l2(self):
        rep = validate.Report()
        rep.fail("I2 依据性", "缺少依据", target="N-001", field="realizes")
        self.assertEqual(rep.details[0]["level_class"], "L2")

    def test_schema_failure_is_marked_l1(self):
        """真实 validate() 的 Schema 失败带 L1 分级（L1/L2 在真实链路可辨）。"""
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "bad.json"
            path.write_text("{}", encoding="utf-8")
            rep = validate.validate(str(path))
        hits = [(i, item) for i, item in enumerate(rep.items)
                if item[0] == "FAIL" and item[1] == "Schema"]
        self.assertTrue(hits, "空图应触发 Schema 失败")
        self.assertEqual(rep.details[hits[0][0]]["level_class"], "L1")


if __name__ == "__main__":
    unittest.main()
