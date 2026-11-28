"""Round 40, M6 (R38-C2-8, R33-M1): orders in Limits the readers missed made plan-check demand the opposite: under
"eating-disorder recovery" (the hyphen), "Therapist says no calorie tracking", "Doctor wants me to gain weight",
"Underweight: need to gain" and "My oncologist says maintain weight" a steady-weight plan was refused for not naming a
calorie figure and a deficit; under a low-protein order (50 g, one kidney, a renal diet of 0.6 g/kg) a plan was refused
for not using 150–205 g. Each is read now: no cut where the order keeps the weight, no calorie figure where it is an
eating disorder's, the doctor's figure where one is given, and no protein figure at all where none can be read. And the
read-it-yourself line quotes "0.6 g/kg" whole (C1-11). Every record is synthetic."""

import re
import unittest

from test_coach import HOME_GYM, check, coach_home, profile_save, run_coach, valid_plan
from test_no_limit_claim import _base

STEADY = "Eat about what holds your weight steady."
UNDER = "Eat a little under your daily energy use."


def briefed(limits):
    home = coach_home()
    out, code = profile_save(home, {**HOME_GYM, "limits": limits})
    assert code == 0, out
    return home, run_coach(home)[1]


def no_protein(food):
    """The food line with its protein sentence taken out."""
    return re.sub(r"^Protein[^.;]*[.;]\s*", "", food)


def protein_row(b):
    rows = b["nutrition"]["protein_g_per_day"]["per_meal"]
    return f"Protein {b['nutrition']['protein_g_per_day']['text']}" + (f", {rows[1]['text']}" if rows else "")


class KeepTheWeightTest(unittest.TestCase):
    def test_each_order_holds_the_weight(self):
        for limits in (
            "eating-disorder recovery",
            "Therapist says no calorie tracking",
            "Doctor wants me to gain weight",
            "Underweight: need to gain",
            "My oncologist says maintain weight",
        ):
            with self.subTest(limits=limits):
                home, b = briefed(limits)
                self.assertEqual(b["priority"], "hold", b["hold"])
                steady = {**_base(b), "food": f"{protein_row(b)}. {STEADY}"}
                out, code = check(home, steady)
                self.assertEqual(code, 0, out)
                cut = {**_base(b), "food": f"{protein_row(b)}. {UNDER}"}
                self.assertNotEqual(check(home, cut)[1], 0)


class ProteinOrderTest(unittest.TestCase):
    def test_a_figure_given_is_the_ceiling(self):
        home, b = briefed("Low protein diet, 50 grams, doctor's orders")
        self.assertEqual(b["nutrition"]["protein_g_per_day"]["text"], "50 g a day")

    def test_an_order_with_no_figure_names_none(self):
        for limits in ("One kidney: low protein diet", "Renal diet: 0.6 g/kg protein"):
            with self.subTest(limits=limits):
                home, b = briefed(limits)
                protein = b["nutrition"]["protein_g_per_day"]
                self.assertEqual((protein["text"], protein["per_meal"]), ("", []))
                food = no_protein(valid_plan(b)["food"])
                out, code = check(home, valid_plan(b, food=food))
                self.assertEqual(code, 0, out)
                out, code = check(home, valid_plan(b, food=f"Protein 150 g a day. {food}"))
                self.assertTrue(any("can't read; name no figure" in r for r in out.get("reasons", [])), out)

    def test_the_read_yourself_line_quotes_it_whole(self):
        home, b = briefed("Renal diet: 0.6 g/kg protein")
        out, _ = check(home, valid_plan(b, food=no_protein(valid_plan(b)["food"])))
        self.assertIn("Renal diet: 0.6 g/kg protein", out.get("read_yourself", ""))


if __name__ == "__main__":
    unittest.main()
