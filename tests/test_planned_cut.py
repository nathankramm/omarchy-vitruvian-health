"""Round 35, M15 (A-2): a 92 to 82 kg cut over 150 days, on the day it ended, raised "Your weight is down more than 5%
in 6 months. Consider checking with your doctor." and held the next plan's intensity. The criterion is unintentional
loss (Gaddey and Holder 2021; McMinn et al. 2011), so a loss made while a plan's priority was the cut is left out of
the line and its gate; the same loss with no cut planned still raises it. Round 37: only a plan that passes plan-check
counts as planned; one written straight into plans/ is no plan the person was given (R30-C1-14's class, D372). Round
49 (the owner's record on launch day): a loss made under a plan a later rule refuses, or under an earlier plan, was
still that plan's; a plan counts as given when its file carries plan-check's acceptance (D444). Every value is
synthetic."""

import json
import os
import unittest

import helpers
import scenarios
from test_coach import HOME_GYM


def given(start, focus, sessions=None):
    """A plan as plan-check's acceptance saves one (accept()'s keys: its instant, its first day, its brief's id, its
    sessions), whose words today's check refuses ("x" for a summary, a bare session): the plan the person was given and
    trained under, which a later rule fails (round 49)."""
    return {
        "format": 8,
        "accepted_at": f"{start}T09:00:00-05:00",
        "start_date": str(start),
        "brief_id": "brief-then",
        "setup_id": "setup-then",
        "index_id": "0" * 64,
        "gates": [],
        "focus": focus,
        "sessions": [{"name": "Day 1", "exercises": [{"id": "push_up", "dose": "3 sets of 10"}]}]
        if sessions is None
        else sessions,
        "progression": "",
        "habits": [],
        "food": "",
        "summary": "x",
        "suggestion": "",
        "accounted": [],
        "protein_note": "",
    }


def save_plan(home, start, doc):
    os.makedirs(os.path.join(home, "plans"), mode=0o700, exist_ok=True)
    with open(os.path.join(home, "plans", f"{start}.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f)


def home_with_loss(planned):
    """`planned`: None, "given" (a plan plan-check accepted) or "written" (a file written straight into plans/)."""
    home = helpers.new_home()
    entries = [helpers.entry("height", scenarios.H74, scenarios.d(400), "onboarding")]
    entries += [
        helpers.entry("weight", 92.0 - 10.0 * (150 - n) / 150, scenarios.d(n), "quick") for n in range(150, -1, -10)
    ]
    # the waist at its ideal: the cut is over and the plan holds the weight, as on the day round 35 measured
    entries += [helpers.entry("waist", 83.0, scenarios.d(1))]
    helpers.write_index(home, entries)
    helpers.run(home, "profile-save", json.dumps(HOME_GYM))
    start = scenarios.d(150)
    if planned == "given":
        save_plan(home, start, given(start, ["waist"]))
    if planned == "written":
        doc = {"format": 8, "start_date": start, "accepted_at": f"{start}T09:00:00-05:00", "focus": ["waist"]}
        save_plan(home, start, {**doc, "sessions": [], "summary": "x"})
    return home


# the hand-made plan above stands for one plan-check accepted: read as saved (plan_recheck.AS_SAVED)
AS_SAVED = {"VITRUVIAN_PLANS_AS_SAVED": "1"}


def notes_of(home, env=None):
    """The doctor lines the brief carries, where the next plan's gate reads them."""
    out, code = helpers.run(home, "plan-brief", today=str(scenarios.TODAY), env=env)
    assert code == 0, out
    with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
        return " ".join(n["text"] for n in json.load(f)["health_notes"])


def plan_state(home):
    out, code = helpers.run(home, "card", today=str(scenarios.TODAY))
    assert code == 0, out
    return out["plan"]["state"]


class PlannedCutTest(unittest.TestCase):
    def test_a_planned_cut_raises_no_line(self):
        self.assertNotIn("down more than 5%", notes_of(home_with_loss("given"), AS_SAVED))

    def test_a_cut_written_straight_into_plans_still_raises_it(self):
        # it names no brief, no instant's acceptance and no sessions, so it is no plan he was given
        self.assertIn("down more than 5%", notes_of(home_with_loss("written"), AS_SAVED))
        self.assertIn("down more than 5%", notes_of(home_with_loss("written")))

    def test_the_same_loss_unplanned_still_does(self):
        self.assertIn("down more than 5%", notes_of(home_with_loss(None)))


class NewerCheckTest(unittest.TestCase):
    """Round 49 (the owner's record, 2026-11-28): the 5% line came back over a cut his plan asked for. The loss was
    made under the plan in force while it happened; a rule added after it was accepted refuses that plan today, or a
    newer plan has taken its place, and either took the whole excuse away. The deficit still bounds it: what no plan's
    own days and deficit explain still raises the line."""

    def test_a_loss_under_a_plan_a_newer_check_fails_is_the_plans(self):
        home = home_with_loss("given")
        self.assertEqual(plan_state(home), "failed")
        self.assertNotIn("down more than 5%", notes_of(home))

    def test_a_loss_under_an_earlier_plan_is_that_plans(self):
        """92 to 82 kg under the first plan's 147 days; the second, made 3 days ago, explains only its own days."""
        for focus in (["waist"], ["hold"]):
            with self.subTest(focus[0]):
                home = home_with_loss("given")
                save_plan(home, scenarios.d(3), given(scenarios.d(3), focus))
                self.assertNotIn("down more than 5%", notes_of(home, AS_SAVED))
                self.assertNotIn("down more than 5%", notes_of(home))

    def test_an_agents_plan_saved_into_plans_with_a_day_is_no_plan(self):
        """An agent's plan.json carries a brief's id and sessions but no instant plan-check accepted it at."""
        home = home_with_loss(None)
        start = scenarios.d(150)
        doc = given(start, ["waist"])
        del doc["accepted_at"]
        save_plan(home, start, doc)
        self.assertIn("down more than 5%", notes_of(home, AS_SAVED))

    def test_more_than_a_given_plan_explains_still_raises_it(self):
        """100 to 80 kg in 150 days: 500 kcal a day explain 9.7 kg of it."""
        home = home_losing([(n, 100.0 - 20.0 * (150 - n) / 150) for n in range(150, -1, -10)])
        save_plan(home, scenarios.d(150), given(scenarios.d(150), ["waist"]))
        self.assertIn("down more than 5%", notes_of(home))

    def test_a_loss_before_the_plan_began_still_raises_it(self):
        """100 to 93 kg in the 140 days before the plan, then flat: the plan's 30 days explain none of it."""
        steps = [(n, 100.0 - 7.0 * (170 - n) / 140) for n in range(170, 29, -10)] + [(n, 93.0) for n in (20, 10, 0)]
        home = home_losing(steps)
        save_plan(home, scenarios.d(30), given(scenarios.d(30), ["waist"]))
        self.assertIn("down more than 5%", notes_of(home))

    def test_a_plans_days_before_the_window_explain_nothing_in_it(self):
        """In force for 400 days, flat at 100 kg for the first 210, then 100 to 80 kg in the six months: the window's
        190 days explain 12.3 kg, never the 26 kg of all 400."""
        steps = [(n, 100.0) for n in range(400, 189, -10)] + [
            (n, 100.0 - 20.0 * (190 - n) / 190) for n in range(180, -1, -10)
        ]
        home = home_losing(steps)
        save_plan(home, scenarios.d(400), given(scenarios.d(400), ["waist"]))
        self.assertIn("down more than 5%", notes_of(home, AS_SAVED))


def plan_file(home, days_ago, focus):
    save_plan(home, scenarios.d(days_ago), given(scenarios.d(days_ago), focus))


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

    def test_a_loss_under_the_hold_plan_after_it_is_unexplained(self):
        """100 to 98 kg under the cut's 60 days, then 98 to 92 kg under the hold: the cut's deficit would explain all
        8 kg over 150 days, but the 6 kg came after it ended (round 49)."""
        steps = [(n, 100.0 - 2.0 * (150 - n) / 60) for n in range(150, 89, -10)]
        steps += [(n, 98.0 - 6.0 * (90 - n) / 90) for n in range(80, -1, -10)]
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
