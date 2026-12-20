"""Round 63, item A (amends D178): Make a plan waited for a check-in once the waist or the weight was 28 days old, and
for the values waiting in Review, so the owner could not make a plan from numbers two weeks past the limit. It runs on
the latest numbers now; the line under it says how old they are, and what Review still holds. It waits only for a
waist and a weight recorded once, and for a job already running. Rewrite plan always writes a new plan. Every value is
synthetic."""

import json
import os
import unittest

import helpers
import scenarios
import test_notes
from test_add import check as check_rows
from test_add import row, write_proposal
from test_coach import HOME_GYM, profile_save
from test_plan_answered import passed_home
from vitruvian import verbs_coach

CHECK_IN = "Start check-in ›"


def home_of(entries):
    home = helpers.new_home()
    helpers.write_index(home, entries)
    out, code = profile_save(home, HOME_GYM)
    assert code == 0, out
    return home


def person(weight_ago, waist_ago):
    return [
        helpers.entry("height", scenarios.H74, scenarios.d(900), "onboarding"),
        helpers.entry("weight", 100.0, scenarios.d(weight_ago)),
        helpers.entry("waist", 105.0, scenarios.d(waist_ago)),
    ]


def coach_of(home):
    card, code = helpers.run(home, "card")
    assert code == 0, card
    return card["plan"]["coach"]


class OldNumbersTest(unittest.TestCase):
    def test_an_old_waist_never_holds_the_plan_back(self):
        home = home_of(person(40, 40))
        coach = coach_of(home)
        self.assertEqual((coach["enabled"], coach["reason"], coach["link"]), (True, "", ""))
        # the weight is as old as the waist here: its row says the same day
        day = helpers.run(home, "card")[0]["body"]["weight"]["note"].removeprefix("from ")
        nudge = {"text": f"Your waist is from {day}. A check-in would sharpen this plan", "link": CHECK_IN}
        self.assertEqual(coach["nudges"], [{**nudge, "action": "checkin"}])
        out, code = helpers.run(home, "coach")
        self.assertEqual(code, 0, out)
        # the agent starts (a test only prints its command)
        self.assertEqual((out.get("dry_run"), out["kind"]), (True, "coach"), out)

    def test_an_old_weight_beside_a_current_waist_names_the_weight(self):
        coach = coach_of(home_of(person(400, 0)))
        self.assertTrue(coach["enabled"])
        self.assertEqual(len(coach["nudges"]), 1)
        self.assertTrue(coach["nudges"], coach)
        self.assertTrue(coach["nudges"][0]["text"].startswith("Your weight is from "), coach["nudges"])
        self.assertTrue(coach["nudges"][0]["text"].endswith(". A check-in would sharpen this plan"))

    def test_current_numbers_say_nothing(self):
        coach = coach_of(home_of(person(2, 2)))
        self.assertEqual((coach["enabled"], coach["nudges"]), (True, []))

    def test_old_is_past_28_days(self):
        self.assertEqual(coach_of(home_of(person(28, 28)))["nudges"], [])
        self.assertEqual(len(coach_of(home_of(person(29, 29)))["nudges"]), 1)

    def test_under_a_stop_nothing_would_sharpen_the_doctor_line(self):
        home = home_of(person(40, 40))
        with open(os.path.join(home, "index.jsonl"), "a", encoding="utf-8") as f:
            for e in test_notes.bp(2, 182, 95):
                f.write(json.dumps(e) + "\n")
        coach = coach_of(home)
        self.assertEqual((coach["enabled"], coach["nudges"]), (True, []))

    def test_no_weight_ever_still_waits(self):
        entries = [e for e in person(2, 2) if e["metric"] != "weight"]
        home = home_of(entries)
        out, code = helpers.run(home, "coach")
        self.assertEqual((code, out["error"]), (1, verbs_coach.NEEDS_WAIST))
        coach = coach_of(home)
        self.assertEqual((coach["enabled"], coach["link"], coach["nudges"]), (False, CHECK_IN, []))

    def test_no_waist_ever_still_waits(self):
        home = home_of([e for e in person(2, 2) if e["metric"] != "waist"])
        out, code = helpers.run(home, "coach")
        self.assertEqual((code, out["error"]), (1, verbs_coach.NEEDS_WAIST))

    def test_the_old_gates_are_gone(self):
        for name in ("CHECK_IN_FIRST", "WEIGH_IN_FIRST", "REVIEW_FIRST"):
            self.assertFalse(hasattr(verbs_coach, name), name)


class WaitingInReviewTest(unittest.TestCase):
    def setUp(self):
        self.home = home_of(person(2, 2))
        out, code = helpers.run(self.home, "add-text", "LDL 104 mg/dL, HDL 52 mg/dL, triglycerides 88 mg/dL")
        self.assertEqual(code, 0, out)
        rows = [
            row(n, m, label, value, "mg/dL", unsure=True)
            for n, m, label, value in (
                (1, "ldl_c", "LDL", "104"),
                (2, "hdl_c", "HDL", "52"),
                (3, "triglycerides", "TG", "88"),
            )
        ]
        write_proposal(self.home, out["request_id"], rows)
        out, code = check_rows(self.home)
        self.assertEqual((code, out["saved"]), (0, 0), out)

    def test_values_waiting_never_hold_the_plan_back(self):
        coach = coach_of(self.home)
        self.assertTrue(coach["enabled"])
        waiting = {"text": "3 values to check aren't in this plan", "link": "Records ›", "action": "records"}
        self.assertEqual(coach["nudges"], [waiting])
        out, code = helpers.run(self.home, "coach")
        self.assertEqual(code, 0, out)

    def test_one_value_waiting_says_so(self):
        out, code = helpers.run(self.home, "approve", helpers.run(self.home, "card")[0]["held"]["id"], "1", "2")
        self.assertEqual(code, 0, out)
        self.assertEqual(coach_of(self.home)["nudges"][0]["text"], "1 value to check isn't in this plan")


class RunningJobTest(unittest.TestCase):
    def test_a_document_being_read_still_waits(self):
        home = home_of(person(40, 40))
        out, code = helpers.run(home, "add-text", "LDL 104 mg/dL")
        self.assertEqual(code, 0, out)
        out, code = helpers.run(home, "coach")
        self.assertEqual((code, out["error"]), (1, verbs_coach.DOCUMENT_FIRST))
        self.assertEqual(coach_of(home)["nudges"], [])


class RewriteTest(unittest.TestCase):
    def test_nothing_changed_asks_before_a_new_plan(self):
        """Round 77: the question whose Write a new plan goes on as Rewrite plan › does."""
        home, _ = passed_home()
        for verb in ("coach", "coach-confirm"):
            out, code = helpers.run(home, verb)
            self.assertEqual(code, 0, out)
            self.assertEqual((out["current"], out["text"]), (True, verbs_coach.PLAN_CURRENT), out)
            asked = out.get("confirm") or {}
            got = (asked.get("job"), asked.get("go"), asked.get("cancel"))
            self.assertEqual(got, ("current", "Write a new plan", "Keep this plan"), out)
            self.assertNotIn("link", out)

    def test_rewrite_plan_always_writes_one(self):
        home, asked = passed_home()
        out, code = helpers.run(home, "coach", "--rewrite")
        self.assertEqual(code, 0, out)
        self.assertNotIn("current", out)
        self.assertTrue(out.get("dry_run"), out)
        self.assertNotEqual(helpers.run(home, "card")[0]["waiting"]["coach"], False)

    def test_only_rewrite_is_taken(self):
        home, _ = passed_home()
        out, code = helpers.run(home, "coach", "--again")
        self.assertEqual((code, out["error"]), (1, "usage: coach [--rewrite] [--agent AGENT [--local-model MODEL]]"))


class WindowTest(unittest.TestCase):
    def read(self, name):
        with open(f"{helpers.REPO}/qml/{name}", encoding="utf-8") as f:
            return f.read()

    def test_the_plan_tab_paints_each_nudge_with_its_link(self):
        qml = self.read("views/Plan.qml")
        at = qml.index('objectName: "coach-nudge"')
        self.assertIn("root.plan.coach.nudges", qml[at - 300 : at])
        self.assertIn("root.coachLink(modelData.action)", qml[at : at + 500])

    def test_every_rewrite_link_rewrites(self):
        qml = self.read("views/Plan.qml")
        # Make a plan itself asks whether to replace the plan when nothing has changed (round 77)
        self.assertEqual(qml.count("onClicked: root.host.coach()\n"), 1)
        self.assertLess(qml.index("id: makePlan"), qml.index("onClicked: root.host.coach()\n"))
        self.assertEqual(qml.count('root.host.coach(false, "", true)'), 2)
        self.assertIn('root.host.coach(false, "", action === "rewrite")', qml)
        panel = self.read("Panel.qml")
        # the question first, then the plan, each with Rewrite's flag (round 69)
        self.assertIn('rewrite === true ? ["coach-confirm", "--rewrite"] : ["coach-confirm"]', panel)
        self.assertIn('(rewrite === true ? ["coach", "--rewrite"] : ["coach"]).concat(how)', panel)
        self.assertIn('else if (asked.job === "current")\n            root.coach(false, "", true);', panel)


if __name__ == "__main__":
    unittest.main()
