"""A habit adds something the days and Food don't already say, or there is none (D190,
2026-11-09): plan-check catches clear repeats, and whether a habit is worth it stays the agent's."""

import unittest

from test_coach import cardio, coach_home, exercise, one_day, run_coach, save_profile, text_of, valid_plan
from vitruvian import plan, plan_habits, profile

CATALOG = profile.exercises()
ROW = cardio("rower_steady", "Easy row to finish", minutes=10)


def repeats(habits, food="Protein 150–205 g a day, 40–50 g a meal across 4 meals.", exercises=(ROW,)):
    p = {"habits": habits, "food": food, "sessions": one_day(*exercises)}
    return plan_habits.check(p, CATALOG)


class RepeatTest(unittest.TestCase):
    def test_nathans_two_examples_are_refused(self):
        self.assertEqual(
            repeats(["Row easy after each lifting day"]),
            [
                'a habit repeats the days ("Row easy after each lifting day"): add what the sessions don\'t say, '
                "or leave it out"
            ],
        )
        self.assertEqual(
            repeats(["Protein at every meal"]),
            ['a habit repeats Food ("Protein at every meal"): add what the food line doesn\'t say, or leave it out'],
        )

    def test_a_habit_that_adds_something_passes(self):
        for habit in (
            "Spend the 5-minute warm-up on easy rowing and band pull-aparts.",
            "Walk 10 minutes after dinner.",
            "Keep a protein food at every meal, like eggs or Greek yogurt.",
            "Stand on one leg while you brush your teeth, each side.",
            "Row easy on the days you don't lift.",
        ):
            self.assertEqual(repeats([habit]), [], habit)

    def test_its_words_are_read_by_their_stem(self):
        """ "Rowing", "rower" and "row" are one word; so are "meal" and "meals"."""
        self.assertTrue(repeats(["Rowing, easy, after every session"]))
        self.assertTrue(repeats(["Protein at all your meals"]))
        self.assertTrue(repeats(["Steady rowing"], exercises=(cardio("rower_steady", "Rower, steady"),)))

    def test_a_cardios_effort_counts_as_the_days_words(self):
        """The day's line reads "easy pace": "Row easy" says it again (round 16's adversarial R13)."""
        steady = cardio("rower_steady", "Rower, steady")
        self.assertTrue(repeats(["Row easy after each lifting day"], exercises=(steady,)))
        self.assertEqual(repeats(["Row hard after each lifting day"], exercises=(steady,)), [])

    def test_the_catalog_name_counts_as_the_days_words(self):
        self.assertTrue(repeats(["Steady rowing after lifting"], exercises=(cardio("rower_steady", "Cool-down"),)))

    def test_one_exercise_must_hold_every_word(self):
        """Words spread over two exercises say something no one exercise does."""
        two = (cardio("rower_steady", "Easy row"), exercise("db_goblet_squat", "Goblet squat"))
        self.assertEqual(repeats(["Row and squat after lifting"], exercises=two), [])

    def test_a_habit_of_filler_alone_is_no_repeat(self):
        self.assertEqual(repeats(["Each day."]), [])

    def test_wrong_types_never_crash(self):
        for p in (
            {"habits": "Protein at every meal", "food": "Protein."},
            {"habits": [3, None], "food": 5, "sessions": [{"exercises": [{"id": ["a"], "name": 3}]}]},
            {"habits": ["Protein at every meal"], "sessions": "x"},
        ):
            self.assertIsInstance(plan_habits.check(p, CATALOG), list)


class CheckTest(unittest.TestCase):
    """The rule runs in plan-check with every other rule on habits."""

    @classmethod
    def setUpClass(cls):
        home = coach_home()
        run_coach(home)
        cls.b = save_profile(home, equipment={"barbell_rack": True, "dumbbells": {"weights": "5–50"}, "rower": True})

    def test_a_repeat_is_refused_and_a_new_line_passes(self):
        sessions = one_day(exercise(), ROW)
        p = valid_plan(self.b, sessions=sessions, habits=["Row easy after each lifting day", "Walk after dinner"])
        reasons = plan.check(p, self.b)
        self.assertTrue(any(r.startswith("a habit repeats the days") for r in reasons), reasons)
        self.assertEqual(plan.check(valid_plan(self.b, sessions=sessions, habits=["Walk after dinner"]), self.b), [])

    def test_no_habit_at_all_passes(self):
        self.assertEqual(plan.check(valid_plan(self.b, habits=[]), self.b), [])


class SkillTest(unittest.TestCase):
    def test_the_skill_says_the_rule_once(self):
        text = " ".join(text_of("agents", "skills", "vitruvian-coach", "SKILL.md").split())
        self.assertEqual(text.count("A habit adds what the days and Food don't already say, or there is none."), 1)

    def test_the_skill_example_habit_is_no_repeat(self):
        text = text_of("agents", "skills", "vitruvian-coach", "SKILL.md")
        habit = text.split('"habits":["')[1].split('"')[0]
        self.assertEqual(repeats([habit], exercises=(cardio("rower_intervals", "Row intervals"),)), [])


if __name__ == "__main__":
    unittest.main()
