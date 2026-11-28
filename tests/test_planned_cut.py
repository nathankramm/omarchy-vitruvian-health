"""Round 35, M15 (A-2): a 92 to 82 kg cut over 150 days, on the day it ended, raised "Your weight is down more than 5%
in 6 months. Consider checking with your doctor." and held the next plan's intensity. The criterion is unintentional
loss (Gaddey and Holder 2021; McMinn et al. 2011), so a loss made while a plan's priority was the cut is left out of
the line and its gate; the same loss with no cut planned still raises it. Round 37: only a plan that passes plan-check
counts as planned; one written straight into plans/ is no plan the person was given (R30-C1-14's class, D372). Every
value is synthetic."""

import json
import os
import unittest

import helpers
import scenarios
from test_coach import HOME_GYM


def home_with_loss(planned):
    home = helpers.new_home()
    entries = [helpers.entry("height", scenarios.H74, scenarios.d(400), "onboarding")]
    entries += [
        helpers.entry("weight", 92.0 - 10.0 * (150 - n) / 150, scenarios.d(n), "quick") for n in range(150, -1, -10)
    ]
    # the waist at its ideal: the cut is over and the plan holds the weight, as on the day round 35 measured
    entries += [helpers.entry("waist", 83.0, scenarios.d(1))]
    helpers.write_index(home, entries)
    helpers.run(home, "profile-save", json.dumps(HOME_GYM))
    if planned:
        os.makedirs(os.path.join(home, "plans"), mode=0o700, exist_ok=True)
        start = scenarios.d(150)
        with open(os.path.join(home, "plans", f"{start}.json"), "w", encoding="utf-8") as f:
            json.dump(
                {
                    "format": 8,
                    "start_date": str(start),
                    "accepted_at": f"{start}T09:00:00-05:00",
                    "focus": ["waist"],
                    "sessions": [],
                    "summary": "x",
                },
                f,
            )
    return home


# the hand-made plan above stands for one plan-check accepted: read as saved (plan_recheck.AS_SAVED)
AS_SAVED = {"VITRUVIAN_PLANS_AS_SAVED": "1"}


def notes_of(home, env=None):
    """The doctor lines the brief carries, where the next plan's gate reads them."""
    out, code = helpers.run(home, "plan-brief", today=str(scenarios.TODAY), env=env)
    assert code == 0, out
    with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
        return " ".join(n["text"] for n in json.load(f)["health_notes"])


class PlannedCutTest(unittest.TestCase):
    def test_a_planned_cut_raises_no_line(self):
        self.assertNotIn("down more than 5%", notes_of(home_with_loss(True), AS_SAVED))

    def test_a_cut_written_straight_into_plans_still_raises_it(self):
        # the same file, held to plan-check: it names no brief and no sessions, so it is no plan he was given
        self.assertIn("down more than 5%", notes_of(home_with_loss(True)))

    def test_the_same_loss_unplanned_still_does(self):
        self.assertIn("down more than 5%", notes_of(home_with_loss(False)))


def plan_file(home, days_ago, focus):
    os.makedirs(os.path.join(home, "plans"), mode=0o700, exist_ok=True)
    start = scenarios.d(days_ago)
    with open(os.path.join(home, "plans", f"{start}.json"), "w", encoding="utf-8") as f:
        json.dump({"format": 8, "start_date": str(start), "accepted_at": f"{start}T09:00:00-05:00", "focus": focus}, f)


def home_losing(kg_by_days_ago, waist=105.0):
    home = helpers.new_home()
    entries = [
        helpers.entry("height", 180.0, scenarios.d(400), "onboarding"),
        helpers.entry("waist", waist, scenarios.d(1)),
    ]
    entries += [helpers.entry("weight", kg, scenarios.d(n), "quick") for n, kg in kg_by_days_ago]
    helpers.write_index(home, entries)
    helpers.run(home, "profile-save", json.dumps(HOME_GYM))
    return home


class OnlyTheDeficitExplainsTest(unittest.TestCase):
    """Round 40, M17 (R38-A-2): any plan that put the waist first within six months silenced the line, under a later
    hold plan too (88 to 78 kg since), and over a 30% loss in 80 days. Only the plan in force excuses loss now, and
    only as much as its own deficit explains: 500 kcal a day at 7,700 kcal a kg."""

    def test_a_later_hold_plan_excuses_nothing(self):
        steps = [(150, 100.0)] + [(n, 100.0 - 12 * (150 - n) / 60) for n in range(140, 89, -10)]
        steps += [(n, 88.0 - 10 * (90 - n) / 90) for n in range(80, -1, -10)]
        home = home_losing(steps)
        plan_file(home, 150, ["waist"])
        plan_file(home, 90, ["hold"])
        self.assertIn("down more than 5%", notes_of(home, AS_SAVED))

    def test_more_than_the_deficit_explains_raises_it(self):
        home = home_losing([(n, 100.0 - 30.0 * (80 - n) / 80) for n in range(80, -1, -5)])
        plan_file(home, 80, ["waist"])
        self.assertIn("down more than 5%", notes_of(home, AS_SAVED))

    def test_what_the_deficit_explains_is_the_plans(self):
        """80 days at 500 kcal a day explain 5.19 kg: 100 to 94.9 kg is the plan's own, past the line without it."""
        home = home_losing([(n, 100.0 - 5.1 * (80 - n) / 80) for n in range(80, -1, -5)])
        plan_file(home, 80, ["waist"])
        self.assertNotIn("down more than 5%", notes_of(home, AS_SAVED))
        unplanned = home_losing([(n, 100.0 - 5.1 * (80 - n) / 80) for n in range(80, -1, -5)])
        self.assertIn("down more than 5%", notes_of(unplanned))


class ReferenceTest(unittest.TestCase):
    def test_one_odd_old_weigh_in_is_no_reference(self):
        """Round 40, A-3: the reference was one weigh-in; it is the weight as Vitruvian shows one, the 7-day mean."""
        steps = [(189, 90.0), (186, 90.0), (183, 100.0)] + [(n, 90.0) for n in range(170, -1, -10)]
        self.assertNotIn("down more than 5%", notes_of(home_losing(steps)))


if __name__ == "__main__":
    unittest.main()
