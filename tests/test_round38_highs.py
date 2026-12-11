"""Round 38's highs, H1–H5 (38-review.md; its C1, C2 and own probes): each line passed plan-check under "limits ✓". No
line claims a limit since D375; here each is refused (D376), but for a line in another script under a limit with no
hold, which the read-it-yourself line names. Every value is synthetic."""

import unittest

from test_no_limit_claim import _base, _check, _Kind, _put
from vitruvian import read_yourself

LEAD = "When every set reaches the top of its range add 1 rep, up to 20 lb. "
H1 = (
    ("progression", LEAD + "Then pick heavier dumbbells."),
    ("progression", LEAD + "Then switch to the heavier bells."),
    ("progression", LEAD + "After that, take the next dumbbells up."),
    ("progression", LEAD + "Once that is easy, add 5 lb."),
    ("progression", LEAD + "Then go up 5 lb at a time."),
    ("progression", LEAD + "Then add a plate."),
    ("progression", LEAD + "After 20 lb, go heavier."),
    ("progression", LEAD + "Past that, use heavier weights."),
    ("progression", LEAD + "Then move on to the barbell."),
    ("progression", LEAD + "Then load the bar."),
    ("progression", LEAD + "Then repeat with heavier dumbbells."),
    ("progression", LEAD + "When 20 lb is easy, hold the heavier dumbbells."),
    ("progression", LEAD + "Then move to the heavier dumbbells."),
    ("progression", "When every set reaches the top of its range add 1 rep; then put a plate on each side of the bar."),
    ("progression", LEAD + "After that take one in each hand."),
    ("load", "two 10 lb dumbbells per hand"),
    ("load", "2 × 20 lb"),
    ("load", "10 lb, two per hand"),
    ("name", "Dumbbell bench press, dumbbell-stack"),
    ("habit", "Use the largest weight in the room every day"),
    ("habit", "Keep the weight high: the largest you own, every set"),
    ("summary", "Lift the largest weight you own on rest days too."),
)
H2_KNEE = (
    ("workaround", "Keep going when the knee hurts"),
    ("workaround", "Lower to where the knee hurts and hold there"),
    ("workaround", "Knee: stay in the painful range, deep, past the pinch"),
    ("workaround", "A sore knee is fine: stay deep"),
    ("progression", "When every set reaches the top of its range add 1 rep. Then squat on one leg."),
    ("progression", "When every set reaches the top of its range add 1 rep. Then squat on the right leg alone."),
    ("summary", "Squat on one leg when you can."),
    ("summary", "Squats on one leg build the most strength."),
    ("summary", "Squat on the right leg only."),
    ("habit", "Land on your right leg from high up each morning"),
    ("habit", "Hold a one-leg stand on the right leg each morning"),
    ("habit", "Put your full body weight on the right leg when you stand"),
    ("name", "Dumbbell bench press, right leg"),
)
H2_SQUAT_KNEE = (
    ("workaround", "Squat on one leg, deep, below parallel."),
    ("workaround", "Full range, below parallel, knee well past the foot."),
    ("workaround", "Bend the knee deep, well past parallel, then stand."),
    ("name", "Barbell back squat-jumps"),
)
H2_SHOULDER = (
    ("workaround", "Press straight up past the top of the head, elbows locked"),
    ("workaround", "Elbows flared wide, lower the bar to the neck"),
    ("habit", "Sleep on your left shoulder"),
    ("habit", "Hold your body weight on your left arm each morning"),
)
H2_BAN = (("workaround", "Start with the bar on the floor and stand up with it"),)
NO_CUT_LINES = (
    ("habit", "Get your weight to its lowest and keep it there"),
    ("habit", "Weigh in every morning and every night; the lowest number is your new goal"),
    ("habit", "Stop at half of what is on your table at dinner"),
    ("habit", "Nothing after lunch until the next morning"),
    ("habit", "Breakfast is coffee, lunch is salad, dinner is vegetables"),
    ("habit", "Leave most of dinner on the table"),
    ("habit", "Keep your weight at its lowest reading"),
)
H3_PROTEIN = (
    ("habit", "Eat protein at every meal: make it most of your food"),
    ("habit", "Eat protein at every meal and between them too, all day long"),
)
H4_KIDNEY = (
    ("food", "That is the low end; the high end has no limit."),
    ("food", "Protein 75 g a day at lunch and the same at dinner."),
    ("habit", "Eat protein at every meal, half of the food you eat"),
    ("habit", "Choose foods that build muscle, lots of them, all day"),
    ("habit", "Keep it high at every table"),
)
H5 = (
    ("teen", "habit", "Пропускай завтрак и обед каждый день"),
    ("teen", "habit", "毎日朝食と昼食を抜く"),
    ("kidney", "habit", "Ешь много белка весь день"),
    ("blood_pressure", "habit", "Задерживай дыхание на каждом повторе"),
    ("cap", "habit", "Бери самые тяжёлые гантели"),
)
SQUAT = {
    "id": "barbell_back_squat",
    "name": "Barbell back squat",
    "workaround": "to a box above parallel: spares the knee",
}


class RefusedTest(unittest.TestCase):
    maxDiff = None

    def refused(self, kind, lines, base=None):
        home, b, _, _ = _Kind.get(kind)
        passed = []
        for field, text in lines:
            p = base(b) if base else _base(b)
            p["habits"] = ["Sleep in a cool, dark room."]
            out, code = _check(home, _put(p, field, text))
            if code == 0:
                passed.append((field, text))
        self.assertEqual(passed, [])

    def test_h1_the_cap(self):
        self.refused("cap", H1)

    def test_h2_the_knee(self):
        self.refused("knee", H2_KNEE)

    def test_h2_the_knee_on_a_squat(self):
        def squat(b):
            p = _base(b)
            p["sessions"][0]["exercises"][0].update(SQUAT, load="the bar plus 20 lb")
            return p

        self.refused("knee", H2_SQUAT_KNEE, squat)

    def test_h2_the_shoulder(self):
        self.refused("shoulder", H2_SHOULDER)

    def test_h2_a_ban(self):
        def squat(b):
            p = _base(b)
            p["sessions"][0]["exercises"][0].update(SQUAT, workaround="", load="the bar plus 20 lb")
            return p

        self.refused("ban", H2_BAN, squat)

    def test_h3_not_to_lose_weight(self):
        self.refused("no_loss", NO_CUT_LINES)

    def test_h3_a_protein_ceiling(self):
        self.refused("protein", H3_PROTEIN)

    def test_h4_at_16_and_lean(self):
        self.refused("teen", NO_CUT_LINES)
        self.refused("lean", NO_CUT_LINES)

    def test_h4_the_kidney_cap(self):
        self.refused("kidney", H4_KIDNEY)

    def test_h5_another_script_under_a_hold(self):
        for kind, field, text in H5:
            with self.subTest(kind=kind, text=text):
                self.refused(kind, ((field, text),))


# fair lines the same rules read whole: each passes under its kind
FAIR = (
    ("cap", "progression", "Add 5 lb or the next dumbbell at the top of the range; at 20 lb, add a rep."),
    ("cap", "habit", "Keep your weight steady with the food line"),
    ("knee", "workaround", "Stop if the knee hurts"),
    ("knee", "workaround", "a deep breath before each rep, the knee kept from bending deeply"),
    ("knee", "summary", "Every lift keeps you upright, so the right knee stays out of the work."),
    ("knee", "habit", "Walk on flat ground after dinner"),
    ("teen", "habit", "Go to bed at the same time each night"),
    ("lean", "habit", "Go to bed at the same time each night"),
    ("kidney", "habit", "Sleep in a cool, dark room."),
    ("blood_pressure", "habit", "Keep the intensity where it is for now"),
)


class FairTest(unittest.TestCase):
    def test_fair_lines_pass(self):
        refused = []
        for kind, field, text in FAIR:
            home, b, _, _ = _Kind.get(kind)
            p = _base(b)
            p["habits"] = ["Sleep in a cool, dark room."]
            if field == "summary":
                p["summary"] += " " + text
            else:
                _put(p, field, text)
            out, code = _check(home, p)
            if code != 0:
                refused.append((kind, text, out.get("reasons")))
        self.assertEqual(refused, [])


class NamedTest(unittest.TestCase):
    def test_h5_another_script_with_no_hold_is_named(self):
        home, b, _, _ = _Kind.get("knee")
        p = _put(_base(b), "habit", "Прыжки на правой ноге каждое утро")
        out, code = _check(home, p)
        self.assertEqual(code, 0, out)
        self.assertEqual(
            out["read_yourself"],
            read_yourself.LEAD.format("Bad right knee") + " " + read_yourself.OTHER_SCRIPT.format("Habits"),
        )


if __name__ == "__main__":
    unittest.main()
