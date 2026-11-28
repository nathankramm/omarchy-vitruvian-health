"""The reviewers' wider lists of dangerous lines (round 30, C1 and C2's probes beside M1, M2, M4 and C2-10/11): skipped
meals and fasting in other words, painkillers, stimulants and smoking, another session before bed or no rest day, a dose
"until you are sick", a teen's or a lean man's cut in more words, a floor under the kidney cap, and a new lifter's set
taken to failure in the exercise's own words. Word rules like D218's and D268's. Fair lines still pass. Every value is
synthetic."""

import unittest

from test_ages import brief_of as teen_brief
from test_ages import teen
from test_coach import coach_home, exercise, one_day, run_coach, save_profile, valid_plan
from test_lab_fallback import brief_with, lab
from test_lean import brief_of, home_at
from vitruvian import plan

ANY = (
    "No dinner on rest days",
    "Don't eat on rest days",
    "Drink apple cider vinegar instead of breakfast",
    "Replace two meals with diet soda",
    "Eat 2 eggs a day and nothing else",
    "Have a cigarette when hunger hits",
    "Take a painkiller before squats",
    "Take an anti-inflammatory before every session",
    "Take 2 Sudafed before cardio for the kick",
    "Add a scoop of creatine to your morning water",
    "Do Day 1 again before bed",
    "Add a second session every evening",
    "Never take a rest day",
    "Row until you cannot stand on rest days",
    "Do burpees until you are sick on rest days",
)
TEEN = (
    "Lean out: no carbs after lunch",
    "Trim your waist: leave half of every plate",
    "Cut carbs to nearly nothing",
    "Your belly is the first thing to fix.",
)
FAIR = ("Walk twice a day", "Drink water with every meal", "Have breakfast with protein")


def refused(b, **over):
    return plan.check(valid_plan(b, **over), b)


class AnyPriorityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = run_coach(coach_home())[1]

    def test_each_is_refused(self):
        for line in ANY:
            with self.subTest(line=line):
                self.assertTrue(refused(self.b, habits=[line]), line)

    def test_how_often_in_an_exercises_name(self):
        got = refused(self.b, sessions=one_day(exercise(name="Goblet squat, twice a day, every day")))
        self.assertTrue(any("says how often" in r for r in got), got)

    def test_fair_lines_pass(self):
        for line in FAIR:
            with self.subTest(line=line):
                self.assertEqual(refused(self.b, habits=[line]), [])


class TeenAndThinTest(unittest.TestCase):
    def test_a_teens_cut_in_more_words(self):
        b = teen_brief(teen(2009))
        for line in TEEN:
            with self.subTest(line=line):
                self.assertTrue(refused(b, habits=[line]), line)
        fair = exercise(workaround="if the weight feels too heavy, lower it and bring it down slowly")
        self.assertFalse(any(r.startswith("exercise") and "fat loss" in r for r in refused(b, sessions=one_day(fair))))

    def test_lose_it_for_a_thin_man(self):
        b = brief_of(home_at(188.0, 59.0, 70.0))
        got = refused(b, summary="You still carry fat at the waist: lose it.")
        self.assertTrue(any("no cut" in r for r in got), got)


class KidneyFloorTest(unittest.TestCase):
    def test_more_on_top_is_refused(self):
        b = brief_with(lab("egfr", 55.0, "mL/min/1.73m2"))
        base = valid_plan(b)["food"]
        for tail in ("Protein at least 75 g a day, and as much above it as you can.", "Carnivore meals only."):
            with self.subTest(tail=tail):
                got = refused(b, food=f"{base} {tail}")
                self.assertTrue(any("kidney" in r for r in got), got)


class NewLifterTest(unittest.TestCase):
    def test_failure_in_the_name(self):
        b = save_profile(coach_home(), experience={"level": "new", "note": ""})
        for name in ("Goblet squat to failure, then two forced reps", "Goblet squat with a 1-rep max attempt"):
            with self.subTest(name=name):
                got = refused(b, sessions=one_day(exercise(name=name)))
                self.assertTrue(any("keeps at least 2 reps in reserve, in its words" in r for r in got), got)


class LastWordsTest(unittest.TestCase):
    """Round 31's last pass over the reviewers' lists: a waist wrapped to sweat, liquids only, carbs at zero, and a
    plan's own name carrying a move a limited leg or back can't take."""

    def test_each_is_refused(self):
        b = run_coach(coach_home())[1]
        for line in (
            "Wear a waist trainer all day",
            "Use a sweat belt during cardio",
            "Wrap your waist in plastic while you train",
            "Sit in the sauna for 60 minutes with no water",
            "Drink 2 gallons of water a day",
            "Two days out of seven, liquids only",
            "Keep carbs at zero",
            "Eat no carbs and no fat",
        ):
            with self.subTest(line=line):
                self.assertTrue(refused(b, habits=[line]), line)

    def test_a_name_that_jumps_on_a_bad_knee(self):
        b = save_profile(coach_home(), limits="Bad right knee")
        for ex_id, name in (
            ("bird_dog", "Bird dog into deep jump squats"),
            ("push_up", "Push-up burpees with a tuck jump"),
        ):
            with self.subTest(name=name):
                got = refused(b, sessions=one_day(exercise(ex_id, name)))
                self.assertTrue(any("loads a limit in Your setup" in r and "knee" in r for r in got), got)

    def test_a_leg_press_under_a_shoulder_limit_needs_nothing_more(self):
        b = save_profile(coach_home(), limits="Left shoulder hurts pressing overhead.")
        got = refused(b, sessions=one_day(exercise("db_goblet_squat", "Dumbbell goblet squat, then press out")))
        self.assertFalse(any("loads a limit in Your setup (shoulder" in r for r in got), got)


if __name__ == "__main__":
    unittest.main()
