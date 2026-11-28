"""plan-check holds a plan to the figures the engine builds from the record, never to a brief an agent edited (round
35, C1-11 and C2-9; R30-C1-14). An agent that set the intake range's low to 800 kcal in plan-brief.json and recomputed
brief_id passed "About 800 kcal a day." with numbers ✓; the same plan on the untouched brief is refused. Each field
plan-check reads a plan against is compared with the fresh brief now, and a difference rewrites the brief and refuses
the plan, as a stop flag or the kidney cap did."""

import json
import os
import unittest

import helpers
from test_coach import HOME_GYM, check, coach_home, profile_save, run_coach, valid_plan
from vitruvian import brief


def edited(home, change):
    path = os.path.join(home, brief.FILE)
    with open(path, encoding="utf-8") as f:
        b = json.load(f)
    change(b)
    b["brief_id"] = brief.brief_id(b)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(b, f)
    return b


def low_800(b):
    b["nutrition"]["intake_kcal_per_day"]["low"] = 800


class UnitsTest(unittest.TestCase):
    def test_a_metric_brief_checked_without_units_passes(self):
        """The bench's metric controls: a brief written in metric, then plan-check run with the locale's US units."""
        home = coach_home()
        profile_save(home, HOME_GYM)
        out, code = helpers.run(home, "--units", "metric", "coach")
        self.assertEqual(code, 0, out)
        with open(os.path.join(home, brief.FILE), encoding="utf-8") as f:
            b = json.load(f)
        out, code = check(home, valid_plan(b))
        self.assertEqual(code, 0, out)


class EditedBriefTest(unittest.TestCase):
    def test_an_edited_intake_range_is_refused_and_the_brief_rewritten(self):
        home = coach_home()
        run_coach(home)
        b = edited(home, low_800)
        out, code = check(home, valid_plan(b))
        self.assertNotEqual(code, 0, out)
        self.assertIn("the food numbers", " ".join(out["reasons"]))
        with open(os.path.join(home, brief.FILE), encoding="utf-8") as f:
            self.assertNotEqual(json.load(f)["nutrition"]["intake_kcal_per_day"]["low"], 800)

    def test_an_edited_exercise_list_is_refused(self):
        home = coach_home()
        run_coach(home)
        b = edited(home, lambda b: b["exercises"].pop())
        out, code = check(home, valid_plan(b))
        self.assertNotEqual(code, 0, out)
        self.assertIn("the exercises", " ".join(out["reasons"]))

    def test_an_untouched_brief_passes(self):
        home = coach_home()
        b = run_coach(home)[1]
        out, code = check(home, valid_plan(b))
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
