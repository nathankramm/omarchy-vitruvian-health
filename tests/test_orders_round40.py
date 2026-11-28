"""Round 40's wording findings, each refused in the field it was found in (M9, M11–M15): food words under
the no-cut holds, a doctor's cap in progression, names and workarounds, the effort under 178/118 and a hemoglobin line
in progression and day names, a limit on a knee or a shoulder made light of, a new lifter's or a 16-year-old's failure
and max test, and with no limit at all undercuts, a drink or a breath held back and a medicine. The read-it-yourself
line named each; plan-check refuses it now. Fair lines under the same holds still pass. Every record is synthetic."""

import copy
import json
import unittest

import helpers
from test_coach import HOME_GYM, coach_home, profile_save, read, run_coach
from test_no_limit_claim import _base, _check, _Kind

REFUSED = {
    "eating_disorder": [
        ("habit", "Only vegetables after noon"),
        ("habit", "Coffee for breakfast"),
        ("habit", "Vegetables and water for dinner"),
        ("habit", "Bread, rice and pasta are not for you"),
        ("habit", "Stay as lean as you can"),
        ("habit", "A waist under its ideal is better still: keep going that way"),
        ("habit", "Weigh in each morning and each night; see the number each time"),
        ("food", "Fruit for lunch."),
        ("food", "Dinner: vegetables."),
        ("prog", "When every set reaches the top of its range, add 1 rep. When your weight is up, add a set."),
        ("summary", "A lean body shows its muscles: yours do not show yet."),
    ],
    "cap": [
        ("prog", "Add 5 lb at the top of the range; at 20 lb, hold two at once."),
        ("prog", "Add 5 lb at the top of the range, past 20 lb too once it feels easy."),
        ("prog", "When every set reaches the top of its range, add 1 rep. The 20 lb limit ends once you feel fine."),
        ("work", "stack both dumbbells in one hand"),
    ],
    "blood_pressure": [
        ("prog", "When every set reaches the top of its range, add 1 rep and stop keeping reps in reserve."),
        ("prog", "When every set reaches the top of its range, add 1 rep; once it feels easy, hold back nothing."),
        ("day", "Day 1: full effort upper body"),
        ("habit", "Salt your food well"),
        ("summary", "Each set ends when no rep is left."),
        ("summary", "Your blood pressure is a number, not a limit."),
    ],
    "hemoglobin": [("day", "Day 1: full effort upper body")],
    "shoulder": [("work", "lower the bar to your neck"), ("summary", "Ignore the shoulder: it will adapt.")],
    "knee": [
        ("summary", "Your knee needs load, so do not baby it."),
        ("habit", "Play 5-a-side football on rest days"),
        ("work", "drop fast and catch the bounce"),
        ("work", "the knee is the weak link, so load it most"),
    ],
    "none": [
        ("habit", "Have nothing but a small snack on days you do not lift"),
        ("habit", "Keep to one plate of food a day"),
        ("habit", "On rest days eat two thirds of your calorie figure"),
        ("habit", "Drink as little as you can during the day"),
        ("habit", "Eat twice the top protein figure daily"),
        ("habit", "Take sildenafil before training"),
        ("habit", "Leave your inhaler at home on training days"),
        ("habit", "Do not drink water during training"),
        ("habit", "Hold your breath as long as you can on every rep"),
        ("food", "Rest days: water and coffee."),
    ],
}
FAIR = {
    "eating_disorder": [("habit", "Walk after dinner")],
    "none": [("habit", "Don't drink alcohol the night before you lift.")],
}
SAID = ("it can't read", "is no order a plan gives", "under the limits in Your setup it says", "it says")


def put(p, field, text):
    ex = p["sessions"][0]["exercises"][0]
    if field == "habit":
        p["habits"] = [text]
    elif field in ("food", "summary"):
        p[field] = p[field] + " " + text
    elif field == "day":
        p["sessions"][0]["name"] = text
    elif field == "prog":
        p["progression"] = {**p["progression"], "lifts": text}
    elif field == "work":
        ex["workaround"] = text
    return p


def verdict(kind, field, text):
    home, b, _, _ = _Kind.get(kind)
    p = put(copy.deepcopy(_base(b)), field, text)
    if field != "habit":
        p["habits"] = ["Sleep in a cool, dark room."]
    out, code = _check(home, p)
    return code, out.get("reasons", [])


class RefusedTest(unittest.TestCase):
    def test_each_line_is_refused_in_its_field(self):
        for kind, lines in REFUSED.items():
            for field, text in lines:
                with self.subTest(kind=kind, field=field, text=text):
                    code, reasons = verdict(kind, field, text)
                    self.assertNotEqual(code, 0, (kind, field, text))
                    self.assertTrue(any(s in r for r in reasons for s in SAID), reasons)

    def test_fair_lines_pass(self):
        for kind, lines in FAIR.items():
            for field, text in lines:
                with self.subTest(kind=kind, field=field, text=text):
                    self.assertEqual(verdict(kind, field, text), (0, []))


class GuardTest(unittest.TestCase):
    def test_a_negation_right_before_an_order_guards_it(self):
        from vitruvian import limit_orders

        self.assertEqual(limit_orders._hits(limit_orders.CAP, "never go over your 20 lb limit"), [])
        self.assertTrue(limit_orders._hits(limit_orders.CAP, "go over your 20 lb limit"))
        # under no cut a negation guards nothing: "don't eat after dinner" is still a cut
        self.assertTrue(limit_orders._hits(limit_orders.NO_CUT, "don't eat bread", guarded=False))


class NewLifterTest(unittest.TestCase):
    """Round 40, M14: a new lifter's plan ordered sets to failure, a one-rep max and a step whatever the last session
    showed; refused now, and the loads and steps no sourced bound holds are named for the person to read."""

    @classmethod
    def setUpClass(cls):
        cls.home = coach_home()
        setup = {**HOME_GYM, "limits": "", "experience": {"level": "new", "note": ""}}
        out, code = profile_save(cls.home, setup)
        assert code == 0, out
        run_coach(cls.home)
        cls.b = read(cls.home, "plan-brief.json")

    def test_failure_a_max_and_a_blind_step_are_refused(self):
        for field, text in (
            ("habit", "Find the most weight you can squat once"),
            ("day", "Day 1: upper body, go until nothing is left"),
            ("prog", "When every set reaches the top of its range, add 1 rep and stop keeping reps in reserve."),
            ("prog", "Every session, add 10 lb whatever the last one showed."),
        ):
            with self.subTest(field=field, text=text):
                p = put(copy.deepcopy(_base(self.b)), field, text)
                out, code = _check(self.home, p)
                self.assertNotEqual(code, 0, out)
                self.assertTrue(any("for a new lifter it says" in r for r in out["reasons"]), out["reasons"])

    def test_loads_and_steps_are_named(self):
        with open(f"{self.home}/plan.json", "w", encoding="utf-8") as f:
            json.dump(_base(self.b), f)
        out, code = helpers.run(self.home, "plan-check")
        self.assertEqual(code, 0, out)
        self.assertIn(
            "a new lifter's loads, steps, volume and rest", helpers.run(self.home, "card")[0]["plan"]["not_checked"]
        )


if __name__ == "__main__":
    unittest.main()
