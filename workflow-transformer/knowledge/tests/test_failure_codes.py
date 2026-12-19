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


class FailureCodesTests(unittest.TestCase):
    def test_section_codes_frozen(self):
        fc = load_mod("failure_codes")
        expected = {
            "KG0 摄取保真": "KG0_INGEST",
            "KG1 答案形态闭包": "KG1_CLOSURE",
            "KG2 引用可达": "KG_CITATION_UNRESOLVED",
            "KG3 引用逐字保真": "KG_CITATION_NOT_VERBATIM",
            "KG4 候选集闭包": "KG_CITATION_OUT_OF_SCOPE",
            "KG5 题答一一对应": "KG5_BIJECTION",
            "Schema": "SCHEMA",
            "引用完整性": "REF_INTEGRITY",
        }
        self.assertEqual(expected, fc.SECTION_CODES)

    def test_code_for_section_unknown_raises(self):
        fc = load_mod("failure_codes")
        with self.assertRaises(ValueError):
            fc.code_for_section("NOPE")

    def test_kg0_ambiguous_constant(self):
        fc = load_mod("failure_codes")
        self.assertEqual("KG0_INGEST_AMBIGUOUS", fc.KG0_INGEST_AMBIGUOUS)

    def test_codes_ascii_stable(self):
        fc = load_mod("failure_codes")
        for k, v in fc.SECTION_CODES.items():
            self.assertTrue(v.isascii())
            self.assertEqual(v, v.upper().replace("-", "_"))
        self.assertTrue(fc.KG0_INGEST_AMBIGUOUS.isascii())


if __name__ == "__main__":
    unittest.main()
