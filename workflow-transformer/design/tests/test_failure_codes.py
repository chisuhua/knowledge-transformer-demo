import pathlib
import re
import sys
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN))

import failure_codes  # noqa: E402

VALIDATE_SRC = (DESIGN / "validate.py").read_text(encoding="utf-8")


class FailureCodesTests(unittest.TestCase):
    def test_every_section_literal_is_registered(self):
        used = set(re.findall(r'rep\.(?:fail|warn|ok)\("([^"]+)"', VALIDATE_SRC))
        self.assertTrue(used)
        missing = sorted(s for s in used if s not in failure_codes.SECTION_CODES)
        self.assertEqual(missing, [], f"未登记的 section：{missing}")

    def test_codes_are_stable_ascii(self):
        for section, code in failure_codes.SECTION_CODES.items():
            self.assertRegex(code, r"^[A-Z][A-Z0-9_]*$", section)
            self.assertNotIn(" ", code)

    def test_unknown_section_raises(self):
        with self.assertRaises(ValueError):
            failure_codes.code_for_section("没有登记过的段")

    def test_codes_are_unique(self):
        codes = list(failure_codes.SECTION_CODES.values())
        self.assertEqual(len(codes), len(set(codes)))


if __name__ == "__main__":
    unittest.main()
