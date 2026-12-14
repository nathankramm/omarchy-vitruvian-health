"""A plan with no days named says how to handle a missed day (round 71, the owner's Ask session): with no weekdays in
Your setup, plan-check asks for one habit on doing the days in order and on a missed day; it counts beside the three
habits, reads whole under every hold, and is never asked of a plan on named days, of the doctor's plan, or of a plan
the person already has."""

import json
import os
import unittest

import helpers
from test_ages import brief_of as teen_brief
from test_ages import teen
from test_coach import MISSED_DAY, check, coach_home, exercise, save_profile, valid_plan
from test_holds_read import growing_plan
from test_lab_fallback import brief_with, lab
from test_lean import brief_of, home_at
from test_notes import bp
from test_plan_notes import planned
from test_weekdays import PlanCheckTest as OnDays
from test_weekdays import card_plan
from vitruvian import plan

NEED = f'with no days named in Your setup, one habit says what to do about a missed day, for example "{MISSED_DAY}"'


def without_it(p):
    return {**p, "habits": [h for h in p["habits"] if h != MISSED_DAY]}


class AskedTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = save_profile(coach_home())

    def test_the_line_is_the_example(self):
        self.assertEqual(MISSED_DAY, "Do the days in order. If you miss one, do it at your next chance and keep going.")
        self.assertLessEqual(len(MISSED_DAY), 80)

    def test_asked_with_no_days_named(self):
        self.assertNotIn("training_days", self.b)
        got = plan.check(without_it(valid_plan(self.b)), self.b)
        self.assertEqual(got, [NEED])

    def test_with_it_the_plan_passes(self):
        p = valid_plan(self.b)
        self.assertIn(MISSED_DAY, p["habits"])
        self.assertEqual(plan.check(p, self.b), [])

    def test_in_its_own_words(self):
        for line in (
            "If you skip a session, do it the next day and carry on.",
            "Missed a workout? Do it next time, then keep the order.",
        ):
            with self.subTest(line=line):
                p = without_it(valid_plan(self.b))
                self.assertEqual(plan.check({**p, "habits": [*p["habits"], line]}, self.b), [])

    def test_a_habit_without_a_day_is_not_it(self):
        p = without_it(valid_plan(self.b))
        got = plan.check({**p, "habits": [*p["habits"], "Never miss protein at breakfast."]}, self.b)
        self.assertIn(NEED, got)

    def test_beside_the_three_habits(self):
        three = ["Walk after dinner.", "Stretch the hips after each session.", "Keep a water bottle by the rack."]
        p = {**without_it(valid_plan(self.b)), "habits": [*three, MISSED_DAY]}
        self.assertEqual(plan.check(p, self.b), [])
        four = {**p, "habits": [*three, "Stand up every hour.", MISSED_DAY]}
        self.assertIn("4 habits; at most 3, and one on a missed day", plan.check(four, self.b))

    def test_two_missed_day_lines_count_the_second(self):
        three = ["Walk after dinner.", "Stretch the hips after each session.", "Keep a water bottle by the rack."]
        p = {**valid_plan(self.b), "habits": [*three, MISSED_DAY, "If you skip a day, do it next."]}
        self.assertIn("4 habits; at most 3, and one on a missed day", plan.check(p, self.b))


class NotAskedTest(unittest.TestCase):
    def test_not_on_named_days(self):
        case = OnDays()
        home, b = case.ready()
        sessions = [{"name": "Monday: upper body", "exercises": [exercise()]}]
        p = valid_plan(b, sessions=sessions)
        self.assertNotIn(MISSED_DAY, p["habits"])
        out, code = check(home, p)
        self.assertEqual(code, 0, out)

    def test_not_of_a_plan_with_no_sessions(self):
        # no days, none to miss: such a plan is refused for its sessions, never asked for a line on a missed day
        b = save_profile(coach_home())
        got = plan.check({**without_it(valid_plan(b)), "sessions": []}, b)
        self.assertTrue(got, "a plan with no sessions passed")
        self.assertNotIn(NEED, got)

    def test_not_of_the_doctors_plan(self):
        import test_notes

        home = coach_home()
        with open(os.path.join(home, "index.jsonl"), "a") as f:
            for e in test_notes.bp(2, 182, 95):
                f.write(json.dumps(e) + "\n")
        out, code = helpers.run(home, "coach")
        self.assertEqual(code, 0, out)
        with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
            b = json.load(f)
        doctor = {
            "format": plan.FORMAT,
            "brief_id": b["brief_id"],
            "focus": [],
            "sessions": [],
            "habits": [],
            "food": "",
            "summary": "See your doctor before starting.",
        }
        out, code = check(home, doctor)
        self.assertEqual(code, 0, out)


class UnderEachHoldTest(unittest.TestCase):
    """Read whole under every hold: at 16, in recovery from an eating disorder, lean, under the kidney cap, under a
    blood-pressure line."""

    def test_read_whole(self):
        holds = {
            "16": (teen_brief(teen(2009)), growing_plan),
            "recovery": (save_profile(coach_home(), limits="In recovery from anorexia"), valid_plan),
            "lean": (brief_of(home_at(180.0, 75.0, 0.445 * 180, bf=12.0)), valid_plan),
            "kidney": (brief_with(lab("egfr", 55.0, "mL/min/1.73m2")), valid_plan),
            "pressure": (planned(bp(1, 178, 118))[1], valid_plan),
        }
        for name, (b, made) in holds.items():
            with self.subTest(hold=name):
                p = made(b)
                self.assertIn(MISSED_DAY, p["habits"])
                got = plan.check(p, b)
                self.assertFalse([r for r in got if r.startswith("Habits: ")], got)
                self.assertNotIn(NEED, got)


class AlreadyAcceptedTest(unittest.TestCase):
    """A plan the person has from before round 71 has no such line: it keeps showing, as it was accepted."""

    def test_it_still_shows(self):
        home = coach_home()
        b = save_profile(home)
        out, code = helpers.run(home, "coach")
        self.assertEqual(code, 0, out)
        with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
            b = json.load(f)
        out, code = check(home, valid_plan(b))
        self.assertEqual(code, 0, out)
        # the plan as accepted before the line was asked for
        folder = os.path.join(home, "plans")
        (name,) = os.listdir(folder)
        path = os.path.join(folder, name)
        with open(path, encoding="utf-8") as f:
            accepted = json.load(f)
        accepted["habits"] = [h for h in accepted["habits"] if h != MISSED_DAY]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(accepted, f)
        shown = card_plan(home)
        self.assertEqual(shown["state"], "active", shown.get("failed"))
        self.assertNotIn(MISSED_DAY, shown["habits"])
        self.assertIsNone(shown.get("failed"))


if __name__ == "__main__":
    unittest.main()
