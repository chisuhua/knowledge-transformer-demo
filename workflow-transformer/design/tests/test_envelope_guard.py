"""D31 信封 g2_rev 校验：封闭并集 + 条件键 + 反例集合。"""
import pathlib
import sys
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN))

import envelope_guard as eg  # noqa: E402

BASE = {k: "x" for k in eg.BASE_FIELDS}


def _env(**kw):
    e = dict(BASE)
    e["ops"] = []
    e.update(kw)
    return e


def _relaxes_op():
    return {"op": "add_edge", "edge": {"from": "A-001", "to": "R-001", "type": "relaxes"}}


class EnvelopeGuardTest(unittest.TestCase):
    def test_base_fields_is_12_and_allowed_is_13(self):
        self.assertEqual(12, len(eg.BASE_FIELDS))
        self.assertEqual(13, len(eg.ALLOWED_KEYS))

    def test_base_12_no_relaxes_passes(self):
        self.assertIsNone(eg.validate_envelope(_env(), [], None))

    def test_unknown_key_rejected(self):
        with self.assertRaises(eg.EnvelopeViolation) as cm:
            eg.validate_envelope(_env(extra_key=1), [], None)
        self.assertEqual("ENVELOPE_UNKNOWN_KEY", cm.exception.code)
        self.assertEqual("ENVELOPE_UNKNOWN_KEY", cm.exception.to_dict()["code"])

    def test_missing_base_field_rejected(self):
        e = _env()
        del e["run_id"]
        with self.assertRaises(eg.EnvelopeViolation) as cm:
            eg.validate_envelope(e, [], None)
        self.assertEqual("ENVELOPE_MISSING_BASE_FIELD", cm.exception.code)

    def test_non_object_rejected(self):
        with self.assertRaises(eg.EnvelopeViolation) as cm:
            eg.validate_envelope([], [], None)
        self.assertEqual("ENVELOPE_NOT_OBJECT", cm.exception.code)

    def test_relaxes_requires_g2_rev_key(self):
        with self.assertRaises(eg.EnvelopeViolation) as cm:
            eg.validate_envelope(_env(), [_relaxes_op()], 2)
        self.assertEqual("ENVELOPE_RELAXES_G2_REV_MISSING", cm.exception.code)

    def test_relaxes_requires_positive_int_matching_current(self):
        ops = [_relaxes_op()]
        for bad in (None, True, False, 0, -1, "1", 1.0):
            e = _env(g2_rev=bad)
            with self.assertRaises(eg.EnvelopeViolation) as cm:
                eg.validate_envelope(e, ops, 2)
            self.assertEqual("ENVELOPE_RELAXES_G2_REV_INVALID", cm.exception.code,
                             f"bad={bad!r}")
        with self.assertRaises(eg.EnvelopeViolation) as cm:
            eg.validate_envelope(_env(g2_rev=1), ops, 2)
        self.assertEqual("ENVELOPE_RELAXES_G2_REV_MISMATCH", cm.exception.code)
        self.assertIsNone(eg.validate_envelope(_env(g2_rev=2), ops, 2))

    def test_relaxes_without_g2_event_rejected(self):
        with self.assertRaises(eg.EnvelopeViolation) as cm:
            eg.validate_envelope(_env(g2_rev=1), [_relaxes_op()], None)
        self.assertEqual("ENVELOPE_G2_REV_NO_VALID_G2_EVENT", cm.exception.code)

    def test_no_relaxes_with_g2_rev_forbidden(self):
        with self.assertRaises(eg.EnvelopeViolation) as cm:
            eg.validate_envelope(_env(g2_rev=1), [], 1)
        self.assertEqual("ENVELOPE_G2_REV_FORBIDDEN", cm.exception.code)

    def test_ops_not_list_rejected(self):
        e = _env(ops="nope")
        with self.assertRaises(eg.EnvelopeViolation) as cm:
            eg.validate_envelope(e, None, None)
        self.assertEqual("ENVELOPE_OPS_INVALID", cm.exception.code)

    def test_current_g2_rev_reads_last_g2_rev_and_ignores_others(self):
        rows = [{"event": "gate_decision", "payload": {"gate": "G2", "rev": 1}},
                {"event": "gate_decision", "payload": {"gate": "G1", "rev": 9}},
                {"event": "gate_decision", "payload": {"gate": "G2", "rev": 3}},
                {"event": "gate_decision", "payload": {"gate": "G2", "rev": True}}]
        self.assertEqual(3, eg.current_g2_rev(rows))
        self.assertIsNone(eg.current_g2_rev([]))
        self.assertIsNone(eg.current_g2_rev(None))

    def test_current_g2_rev_accepts_path(self):
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
            f.write('{"event":"gate_decision","payload":{"gate":"G2","rev":4}}\n')
            p = f.name
        self.assertEqual(4, eg.current_g2_rev(p))


if __name__ == "__main__":
    unittest.main()
