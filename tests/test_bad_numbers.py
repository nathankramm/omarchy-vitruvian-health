"""One bad number never breaks the window (round 25, review #19, low B5): every parsed and imported value must be
finite, and a line of the index that isn't UTF-8 is skipped and counted, never fatal. Before, one NaN weight in an
export was saved and `card` then exited 1 on every run, and one non-UTF-8 byte crashed every verb."""

import json
import os
import unittest

import helpers
import scenarios
from test_apple_health import make_zip, rec, run_import
from vitruvian import parse, store


def card_ok(home):
    out, code = helpers.run(home, "card")
    return code == 0 and isinstance(out, dict) and "schema" in out


class ImportedTest(unittest.TestCase):
    def test_a_nan_weight_is_skipped_and_the_card_reads(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        z = make_zip([rec("HKQuantityTypeIdentifierBodyMass", "NaN", "2026-10-28 08:00:00 -0500", unit="kg")])
        out, code = run_import(home, z)
        self.assertEqual(code, 0, out)
        weights = [e for e in store.Store(home).read_index()[0] if e["metric"] == "weight"]
        self.assertEqual(weights, [])
        # never written, not only skipped when read
        with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
            self.assertNotIn("NaN", f.read())
        self.assertTrue(card_ok(home))


class TheIndexTest(unittest.TestCase):
    def test_a_nan_already_saved_is_skipped_and_counted(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        with open(os.path.join(home, "index.jsonl"), "a", encoding="utf-8") as f:
            f.write('{"id":"01BAD","metric":"weight","value":NaN,"unit":"kg","date":"2026-10-28","source":"quick"}\n')
        entries, bad = store.Store(home).read_index()
        self.assertEqual(bad, 1)
        self.assertTrue(card_ok(home))

    def test_a_byte_that_isnt_utf8_is_skipped_and_counted(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        with open(os.path.join(home, "index.jsonl"), "ab") as f:
            f.write(b'{"id":"01BYTE","metric":"weight","value":80,"note":"\\xff\xff"}\n')
        entries, bad = store.Store(home).read_index()
        self.assertEqual(bad, 1)
        self.assertGreater(len(entries), 0)
        self.assertTrue(card_ok(home))


class ParsedTest(unittest.TestCase):
    def test_a_number_that_isnt_finite_is_no_number(self):
        for x in (float("nan"), float("inf"), -float("inf")):
            self.assertIsNone(parse.number(x, "us"), x)

    def test_a_checkin_with_infinity_is_refused(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        payload = '{"values": {"weight": {"readings": [Infinity], "unit": "kg"}}}'
        out, code = helpers.run(home, "checkin-save", payload)
        self.assertFalse(out.get("saved"))
        self.assertTrue(card_ok(home))
        self.assertEqual(json.dumps(out).count("Infinity"), 0)


if __name__ == "__main__":
    unittest.main()
