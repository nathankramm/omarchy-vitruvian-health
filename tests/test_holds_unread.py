"""The brief's own holds are read whole or the plan is refused (D323's reading, for the health lines; round 35's
recheck of round 30's M4 and round 33's M3-M5): under the kidney cap "Start at 75 g and climb", "Triple your usual meat
portions" and "Eat your body weight in grams" passed with nothing Not checked, the last under "limits ✓"; at 16 "Take 3
in off your waist" passed the same way. Since round 37 plan-check refuses a field it can't read whole under a hold
(test_holds_read.py), and since round 39 (D375) no line claims a hold: the read-it-yourself line names each, every time.
Every value is synthetic."""

import datetime as dt
import json
import os
import unittest

import helpers
import scenarios
from test_ages import TODAY, teen
from test_ages import brief_of as teen_brief
from test_coach import HOME_GYM, profile_save, read, valid_plan
from test_lab_fallback import lab
from vitruvian import card, limit_claims, read_yourself, store


def reading(home, p, today=None):
    with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
        json.dump(p, f)
    out, code = helpers.run(home, "plan-check", today=today) if today else helpers.run(home, "plan-check")
    assert code == 0, out
    return out["read_yourself"]


class TheReadingTest(unittest.TestCase):
    def test_a_field_read_whole_names_no_hold(self):
        p = {"food": "Protein 75 g a day. Eat about what holds your weight steady.", "habits": [], "summary": ""}
        self.assertEqual(limit_claims.unread_hold(p, limit_claims.KIDNEY), [])

    def test_words_not_read_whole_name_where(self):
        for line in ("Start at 75 g and climb.", "Triple your usual meat portions.", "Eat your body weight in grams."):
            with self.subTest(line=line):
                p = {"food": "Protein 75 g a day. " + line, "habits": [], "summary": ""}
                self.assertEqual(limit_claims.unread_hold(p, limit_claims.KIDNEY), ["Food"])

    def test_no_cut_and_effort(self):
        p = {"food": "", "habits": ["Take 3 in off your waist"], "summary": ""}
        self.assertEqual(limit_claims.unread_hold(p, limit_claims.NO_CUT), ["Habits"])
        p = {"food": "", "habits": ["Finish with burpees at a pace that leaves you gasping"], "summary": ""}
        self.assertEqual(limit_claims.unread_hold(p, limit_claims.EFFORT), ["Habits"])

    def test_the_line(self):
        self.assertEqual(
            read_yourself.line([], [read_yourself.KIDNEY.format("about 75 g a day")]),
            "Because of your kidney result, this plan keeps protein to your cap, about 75 g a day. "
            "Check that nothing in it asks you to eat more protein than that.",
        )


class ThroughTheVerbTest(unittest.TestCase):
    def test_the_kidney_cap(self):
        """Round 37: naming the cap left the person to read a new wording for himself; the plan is refused now."""
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup() + [lab("egfr", 55.0, "mL/min/1.73m2")])
        out, code = profile_save(home, HOME_GYM)
        assert code == 0, out
        out, code = helpers.run(home, "plan-brief")
        assert code == 0, out
        b = read(home, "plan-brief.json")
        base = valid_plan(b)
        with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
            json.dump(valid_plan(b, food=base["food"] + " Start at 75 g and climb."), f)
        out, code = helpers.run(home, "plan-check")
        self.assertEqual(code, 1, out)
        self.assertTrue(any(r.startswith("Food: under the kidney protein cap") for r in out["reasons"]), out)
        cap = read_yourself.KIDNEY.format(b["nutrition"]["protein_g_per_day"]["text"])
        self.assertEqual(
            reading(home, base), read_yourself.LEAD.format("Left shoulder hurts pressing overhead") + " " + cap
        )

    def test_at_16(self):
        home = teen(2009)
        self.assertEqual(teen_brief(home)["priority"], "growing")
        v = card.View(store.Store(home), {}, "us", dt.date.fromisoformat(TODAY), dt.datetime.now(dt.UTC))
        self.assertEqual(read_yourself.hold_names(v, None), [read_yourself.GROWING])
        p = {"food": "", "habits": ["Take 3 in off your waist"], "summary": ""}
        self.assertEqual(limit_claims.unread_hold(p, limit_claims.NO_CUT), ["Habits"])


if __name__ == "__main__":
    unittest.main()
