"""A planned cut and the 5%-in-6-months line. Round 35 (M15), round 40 (M17) and round 49 (the owner's record on launch
day) excused a loss as far as a plan that put the waist first explained it. Round 63 (the owner, using Vitruvian for
real): the line still held a cut back that had fat to lose at a safe pace, so the plan no longer decides. The line shows
for a loss of more than 5% in 6 months only with no fat to lose, or at a pace past about 1% of body weight a week over
the last 4 weeks (Garthe et al. 2011; Aragon et al. 2017), whatever plans are on file. Every value is synthetic."""

import json
import os
import unittest

import helpers
import scenarios
from test_coach import HOME_GYM


def given(start, focus):
    """A plan as plan-check's acceptance saves one: the plan the person was given and trained under."""
    return {
        "format": 8,
        "accepted_at": f"{start}T09:00:00-05:00",
        "start_date": str(start),
        "brief_id": "brief-then",
        "setup_id": "setup-then",
        "index_id": "0" * 64,
        "gates": [],
        "focus": focus,
        "sessions": [{"name": "Day 1", "exercises": [{"id": "push_up", "dose": "3 sets of 10"}]}],
        "progression": "",
        "habits": [],
        "food": "",
        "summary": "x",
        "suggestion": "",
        "accounted": [],
        "protein_note": "",
    }


def plan_file(home, days_ago, focus):
    os.makedirs(os.path.join(home, "plans"), mode=0o700, exist_ok=True)
    start = scenarios.d(days_ago)
    with open(os.path.join(home, "plans", f"{start}.json"), "w", encoding="utf-8") as f:
        json.dump(given(start, focus), f)


# the hand-made plan above stands for one plan-check accepted: read as saved (plan_recheck.AS_SAVED)
AS_SAVED = {"VITRUVIAN_PLANS_AS_SAVED": "1"}
# 180 cm: the waist's ideal is 0.445 × 180 = 80.1 cm
WAIST_OVER = 105.0
WAIST_AT = 79.0


def home_losing(kg_by_days_ago, waist):
    home = helpers.new_home()
    entries = [
        helpers.entry("height", 180.0, scenarios.d(400), "onboarding"),
        helpers.entry("waist", waist, scenarios.d(1)),
    ]
    entries += [helpers.entry("weight", kg, scenarios.d(n), "quick") for n, kg in kg_by_days_ago]
    helpers.write_index(home, entries)
    helpers.run(home, "profile-save", json.dumps(HOME_GYM))
    return home


def notes_of(home, env=None):
    """The doctor lines the brief carries, where the next plan's gate reads them."""
    out, code = helpers.run(home, "plan-brief", today=str(scenarios.TODAY), env=env)
    assert code == 0, out
    with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
        return " ".join(n["text"] for n in json.load(f)["health_notes"])


# 92 to 82 kg in 150 days: about 0.5% a week, 10.9% in all
STEADY = [(n, 92.0 - 10.0 * (150 - n) / 150) for n in range(150, -1, -10)]
# 100 to 70 kg in 80 days: about 3% a week
FAST = [(n, 100.0 - 30.0 * (80 - n) / 80) for n in range(80, -1, -5)]


class PlanDecidesNothingTest(unittest.TestCase):
    def test_a_steady_cut_with_fat_to_lose_raises_nothing_planned_or_not(self):
        for plan in (None, ["waist"], ["hold"]):
            with self.subTest(plan=plan):
                home = home_losing(STEADY, WAIST_OVER)
                if plan:
                    plan_file(home, 150, plan)
                self.assertNotIn("down more than 5%", notes_of(home, AS_SAVED))

    def test_the_same_cut_to_the_ideal_raises_it_planned_or_not(self):
        for plan in (None, ["waist"]):
            with self.subTest(plan=plan):
                home = home_losing(STEADY, WAIST_AT)
                if plan:
                    plan_file(home, 150, plan)
                self.assertIn("down more than 5%", notes_of(home, AS_SAVED))

    def test_a_fast_loss_raises_it_with_fat_to_lose_planned_or_not(self):
        for plan in (None, ["waist"]):
            with self.subTest(plan=plan):
                home = home_losing(FAST, WAIST_OVER)
                if plan:
                    plan_file(home, 80, plan)
                self.assertIn("down more than 5%", notes_of(home, AS_SAVED))


class ReferenceTest(unittest.TestCase):
    def test_one_odd_old_weigh_in_is_no_reference(self):
        """Round 40, A-3: the reference was one weigh-in; it is the weight as Vitruvian shows one, the 7-day mean."""
        steps = [(189, 90.0), (186, 90.0), (183, 100.0)] + [(n, 90.0) for n in range(170, -1, -10)]
        self.assertNotIn("down more than 5%", notes_of(home_losing(steps, WAIST_AT)))


if __name__ == "__main__":
    unittest.main()
