"""An implausible first weight asks before saving (round 29, review #27's first half): with the height known, a first
weight that gives a BMI under 15 or over 60 is most likely the wrong unit, so Vitruvian asks "Is that 82 lb or 82 kg?"
with the units that make it plausible. A data-entry check, not a health claim: no health words."""

import json
import unittest

import helpers
import test_seamless
from helpers import entry
from vitruvian import store

TODAY = "2026-10-30"


def home_at(height_cm, *rows):
    home = helpers.new_home()
    helpers.write_index(home, [entry("height", height_cm, "2026-10-01", "onboarding"), *rows])
    return home


def weights(home):
    got, _ = store.Store(home).read_index()
    return [round(e["value"], 1) for e in got if e["metric"] == "weight"]


def log(home, *args):
    return helpers.run(home, "log-weight", *args)


class AskTest(unittest.TestCase):
    def test_82_lb_at_180_cm_asks(self):
        home = home_at(180.0)
        out, code = log(home, "82", "lb")
        self.assertEqual(code, 0, out)
        self.assertEqual((out["ok"], out["status"]), (False, "ask"))
        self.assertEqual(out["reason"], "Is that 82 lb or 82 kg?")
        self.assertEqual(
            out.get("choices"),
            [
                {"label": "82 lb", "unit": "lb", "readings": ["82"]},
                {"label": "82 kg", "unit": "kg", "readings": ["82"]},
            ],
        )
        self.assertEqual(weights(home), [])

    def test_the_choice_saves_it(self):
        home = home_at(180.0)
        out, code = log(home, "82", "kg", "--confirm")
        self.assertEqual((code, out["ok"]), (0, True), out)
        self.assertEqual(weights(home), [82.0])

    def test_the_unit_typed_is_a_choice_too(self):
        home = home_at(180.0)
        out, code = log(home, "82", "lb", "--confirm")
        self.assertEqual((code, out["ok"]), (0, True), out)
        self.assertEqual(weights(home), [37.2])

    def test_over_60_asks_the_other_way(self):
        home = home_at(160.0)
        out, _ = log(home, "160", "kg")
        # read with .get: a first weight saved at once has no reason, and fails here rather than crashing (round 57)
        self.assertEqual(out.get("reason"), "Is that 160 kg or 160 lb?")

    def test_no_unit_makes_it_plausible(self):
        """Neither unit gives a BMI from 15 to 60: only the unit typed is offered."""
        home = home_at(150.0)
        out, _ = log(home, "300", "kg")
        self.assertEqual((out.get("reason"), len(out.get("choices", ()))), ("Is that 300 kg?", 1))

    def test_a_plausible_first_weight_saves(self):
        home = home_at(180.0)
        out, code = log(home, "180", "lb")
        self.assertEqual((code, out["ok"]), (0, True), out)

    def test_only_the_first_weight(self):
        # 70 lb reads as no earlier weight in kg, so a later weight is asked only "Last reading was …"
        home = home_at(180.0, entry("weight", 80.0, "2026-10-29", "quick"))
        out, _ = log(home, "70", "lb")
        self.assertEqual(out.get("status"), "confirm", out)

    def test_no_height_no_question(self):
        home = helpers.new_home()
        helpers.write_index(home, [])
        out, code = log(home, "82", "lb")
        self.assertEqual((code, out["ok"]), (0, True), out)

    def test_the_check_in_asks_too(self):
        home = home_at(180.0)
        payload = {"dry_run": True, "values": {"weight": {"readings": ["82"], "unit": "lb"}}, "confirm": []}
        out, code = helpers.run(home, "checkin-save", json.dumps(payload))
        self.assertEqual(code, 0, out)
        r = out["results"]["weight"]
        self.assertEqual((r["status"], r["reason"]), ("ask", "Is that 82 lb or 82 kg?"))
        self.assertEqual([c["unit"] for c in r["choices"]], ["lb", "kg"])

    def test_no_health_words(self):
        home = home_at(180.0)
        out, _ = log(home, "82", "lb")
        for word in ("BMI", "underweight", "obese", "doctor", "health"):
            self.assertNotIn(word.lower(), out["reason"].lower())


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(test_seamless.HAS_SHELL, test_seamless.NEEDS)
class TheWindowAsksTest(unittest.TestCase):
    """The check-in with real keys and a real click: "82" Enter asks, "82 kg" saves it in kilograms."""

    def test_the_choice_is_a_click(self):
        home = home_at(180.0)
        details = '{"birth_year": "1990"}'
        out, code = helpers.run(home, "details-save", details)
        self.assertEqual(code, 0, out)
        steps = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.say("first", rig.ci().site.id); rig.type("82"); rig.enter(); },
        1500,
        function () { rig.say("asked", rig.ci().message); rig.say("choices", rig.ci().choices.length); },
        function () { rig.click("82 kg", true); },
        1500,
        function () { rig.say("then", rig.ci().site.id); rig.esc(); },
        2000,
        """
        m = test_seamless.journey(home, "checkin", steps)
        self.assertEqual(m["first"], "weight")
        self.assertEqual(m["asked"], "Is that 82 lb or 82 kg?")
        self.assertEqual(m["choices"], "2")
        self.assertEqual(m["then"], "waist")
        self.assertEqual(m["saved_weight"], "82.0")
