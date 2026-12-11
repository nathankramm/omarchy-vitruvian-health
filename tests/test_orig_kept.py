"""Round 42, B3 (R24-E9 again): an Add stored `orig.fasting`, and a row's value and unit text, exactly as the agent
wrote them, so a name, an MRN and an email an agent copied into `fasting_as_written` stayed in the append-only index
after Undo and in every backup, and a value padded to 300,000 characters was stored whole. The record keeps a plain
value and unit as written, or the value as stored, and nothing else. Every identity is synthetic."""

import json
import os
import unittest

import helpers
from test_add import LAB, row, write_proposal

ID = "Patient: Jane Q. Public, DOB 02/01/1960, MRN 12345678, jane@example.com"


def saved_rows(rows, confirm=()):
    """`confirm`: the rows that wait for a look, confirmed as the person would."""
    home = helpers.new_home()
    helpers.write_index(home, [helpers.entry("height", 180, "2026-10-01")])
    out, code = helpers.run(home, "add", LAB)
    assert code == 0, out
    write_proposal(home, out["request_id"], rows)
    helpers.run(home, "proposal-check", "--request", out["request_id"])
    if confirm:
        done, code = helpers.run(home, "approve", out["request_id"], *map(str, confirm))
        assert code == 0, done
    with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
        text = f.read()
    return home, text, [json.loads(line) for line in text.splitlines()][1:]


class OrigKeptTest(unittest.TestCase):
    def test_no_words_from_the_fasting_field_are_kept(self):
        _, text, entries = saved_rows([row(1, "ldl_c", "LDL", "104", "mg/dL", fasting_as_written=ID)])
        self.assertEqual([e["metric"] for e in entries], ["ldl_c"])
        for word in ("Jane", "12345678", "jane@example.com", "1960"):
            self.assertNotIn(word, text)
        self.assertEqual(entries[0]["orig"], {"value": "104", "unit": "mg/dL"})

    def test_a_padded_value_or_unit_is_kept_as_stored(self):
        # a value that starts with a zero waits for a look (round 62, R62-2), and keeps its stored form once confirmed
        _, text, entries = saved_rows(
            [row(1, "ldl_c", "LDL", "0" * 3000 + "52", "mg/dL"), row(2, "hdl_c", "HDL", "48", "mg/dL" + " " * 3000)],
            confirm=[1],
        )
        self.assertLess(len(text), 4000)
        got = {e["metric"]: e["orig"] for e in entries}
        self.assertEqual(got["ldl_c"], {"value": "52", "unit": "mg/dL"})
        self.assertEqual(got["hdl_c"], {"value": "48", "unit": "mg/dL"})

    def test_a_plain_number_keeps_how_it_was_written(self):
        _, _, entries = saved_rows([row(1, "ldl_c", "LDL", "< 100", "mg/dL"), row(2, "hdl_c", "HDL", "52.0", "mg/dL")])
        self.assertEqual(sorted(e["orig"]["value"] for e in entries), ["52.0", "< 100"])


if __name__ == "__main__":
    unittest.main()
