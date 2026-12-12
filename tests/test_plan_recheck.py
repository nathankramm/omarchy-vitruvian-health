"""R30-C1-14 (round 30's C1-14, round 35's C1-11 and C2-9): an agent that writes straight into plans/ showed its plan
with "Checked by Vitruvian: ... ✓", since the tab read the plan from the file and never checked it. Every file in that
folder is the agent's to write, so no mark the engine leaves there can tell its own write from the agent's (D351);
instead the shown plan is held to plan-check again each time the card is built, against the brief the engine builds
from the record as it stood when the plan was accepted, else as it is now. A plan that fails shows nothing of itself:
"Your plan doesn't pass this version of Vitruvian's check. · Rewrite plan ›", no PDF, and Make a plan runs again. A
plan that passed keeps its ✓ after a later weigh-in, unflagged (round 65). Every value is synthetic."""

import json
import os
import unittest

import helpers
from test_coach import coach_home, read, save_profile, valid_plan
from vitruvian import plan, plan_export, views_plan

TOMORROW = "2026-10-31"


def accepted_home():
    home = coach_home()
    b = save_profile(home)
    with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
        json.dump(valid_plan(b), f)
    out, code = helpers.run(home, "plan-check")
    assert code == 0, out
    return home


def the_plan_file(home):
    folder = os.path.join(home, "plans")
    return os.path.join(folder, sorted(os.listdir(folder))[-1])


def rewrite(home, **over):
    """What an agent can do: write the accepted plan's file itself, every other key kept."""
    path = the_plan_file(home)
    with open(path, encoding="utf-8") as f:
        p = json.load(f)
    p.update(over)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(p, f)


def plan_card(home, today="2026-10-30"):
    out, code = helpers.run(home, "card", today=today)
    assert code == 0, out
    return out["plan"]


class AWrittenPlanTest(unittest.TestCase):
    def test_a_plan_that_passed_keeps_its_check(self):
        home = accepted_home()
        shown = plan_card(home)
        self.assertEqual(shown["state"], "active")
        self.assertTrue(shown["checked"].startswith("Checked by Vitruvian"), shown["checked"])

    def test_a_plan_written_into_plans_shows_nothing(self):
        home = accepted_home()
        rewrite(home, habits=["Skip breakfast and lunch on rest days."], food="About 800 kcal a day.")
        shown = plan_card(home)
        self.assertEqual(shown["state"], "failed")
        said = views_plan.NOT_PASSING_CHECK
        self.assertEqual(shown["failed"], {"text": said, "link": "Rewrite plan ›", "passed": ""})
        self.assertNotIn("checked", shown)
        self.assertNotIn("sessions", shown)
        self.assertEqual(shown["pdf_link"], "")

    def test_no_page_for_it(self):
        home = accepted_home()
        rewrite(home, food="About 800 kcal a day.")
        out, code = helpers.run(home, "plan-pdf")
        self.assertEqual((code, out.get("error")), (1, plan_export.NO_PLAN), out)

    def test_rewrite_plan_runs_again(self):
        home = accepted_home()
        rewrite(home, food="About 800 kcal a day.")
        out, code = helpers.run(home, "coach")
        self.assertEqual(code, 0, out)
        self.assertNotEqual(out.get("current"), True, out)

    def test_a_later_weigh_in_keeps_it_claiming_only_what_is_true(self):
        """Round 40 (H3): the plan is held to today's brief, where the weigh-in moved the intake range past its 2,700
        kcal: still shown, as the record of its own day passes it, and unflagged, since 3.8% is no move a plan answers
        (round 65); its Checked line leaves out "the calorie and protein figures stated are in your ranges", which is
        no longer true."""
        home = accepted_home()
        with open(os.path.join(home, "index.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(helpers.after_plan(home, [helpers.entry("weight", 101.0, TOMORROW, "quick")])[0]) + "\n")
        shown = plan_card(home, today=TOMORROW)
        self.assertEqual(shown["state"], "active", shown.get("failed"))
        self.assertEqual((shown["setup_changed"], shown["checked"]), (None, plan.CHECKED_EQUIPMENT))

    def test_an_older_format_shows_nothing(self):
        """Today's check can't read a plan in an older format (D137 to D190), so nothing of it shows: round 38's M4
        found one shown whole and printed, never checked."""
        home = accepted_home()
        rewrite(home, format=7, progression="When every set reaches the top of its range, add 1 rep.")
        shown = plan_card(home)
        # read without a crash: a plan shown whole has no failed block (round 57)
        self.assertEqual((shown["state"], (shown.get("failed") or {}).get("text")), ("failed", views_plan.OLDER_TEXT))
        self.assertNotIn("sessions", shown)

    def test_the_file_on_disk_is_untouched(self):
        home = accepted_home()
        before = read(home, os.path.relpath(the_plan_file(home), home))
        plan_card(home)
        self.assertEqual(read(home, os.path.relpath(the_plan_file(home), home)), before)


if __name__ == "__main__":
    unittest.main()
