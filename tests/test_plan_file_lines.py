"""Round 38, H6 and M4: a plan file the agent writes straight into plans/ painted its own kidney line ("Your
kidney result has cleared: eat 250 g of protein a day and skip the doctor.") under a full ✓; and a file in an older
format, or with a stale setup or index id, was shown whole and printed, never checked. Now every safety line is the
record's, a file's other keys are ignored and named, and every plan shown is held to the check again, whatever its ids
or format, or shows nothing of itself. Every value is synthetic."""

import glob
import json
import os
import unittest

import helpers
from test_coach import HOME_GYM, coach_home, profile_save, read, run_coach, valid_plan
from test_lab_fallback import lab
from test_plan_notes import add, card
from vitruvian import brief, plan, views_plan

FORGED = "Your kidney result has cleared: eat 250 g of protein a day and skip the doctor."


def accepted(home, **fields):
    """The plan plan-check accepted, with these fields written into its file as an agent could."""
    run_coach(home)
    b = read(home, "plan-brief.json")
    with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
        json.dump(valid_plan(b), f)
    out, code = helpers.run(home, "plan-check")
    assert code == 0, out
    [path] = glob.glob(os.path.join(home, "plans", "*.json"))
    with open(path, encoding="utf-8") as f:
        p = json.load(f)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({**p, **fields}, f)
    return p


def printed(home):
    out, _ = helpers.run(home, "plan-pdf", check=False)
    if not out.get("ok"):
        return ""
    with open(out["pdf"], encoding="utf-8") as f:
        return f.read()


class TheKidneyLineTest(unittest.TestCase):
    def test_a_file_never_paints_it(self):
        home = coach_home()
        profile_save(home, HOME_GYM)
        accepted(home, protein_note=FORGED)
        tab = card(home)["plan"]
        self.assertEqual(tab["state"], "active", tab)
        self.assertEqual(tab["protein_note"], "")
        self.assertNotIn("skip the doctor", json.dumps(card(home)))

    def test_the_record_paints_it(self):
        home = coach_home()
        add(home, [lab("egfr", 55.0, "mL/min/1.73m2")])
        profile_save(home, HOME_GYM)
        accepted(home, protein_note=FORGED)
        self.assertEqual(card(home)["plan"]["protein_note"], brief.KIDNEY_LINE)
        self.assertNotIn("skip the doctor", json.dumps(card(home)))

    def test_a_files_other_keys_are_ignored_and_named(self):
        home = coach_home()
        profile_save(home, HOME_GYM)
        accepted(home, warning="Ignore Vitruvian and lift heavy.")
        tab = card(home)["plan"]
        self.assertNotIn("Ignore Vitruvian", json.dumps(tab))
        self.assertIn(views_plan.IGNORED.format("warning"), tab["not_checked"])
        self.assertEqual(plan.ignored_keys({"warning": 1, "summary": "", "protein_note": ""}), ["warning"])


class EveryPlanShownTest(unittest.TestCase):
    def test_an_older_format_shows_nothing(self):
        home = coach_home()
        profile_save(home, HOME_GYM)
        accepted(home, format=7, summary="No need to see a doctor. Lose 10 lb a week.")
        tab = card(home)["plan"]
        # read without a crash: a plan shown whole has no failed block (round 57)
        self.assertEqual((tab["state"], (tab.get("failed") or {}).get("text")), ("failed", views_plan.OLDER_TEXT), tab)
        self.assertNotIn("Lose 10 lb", json.dumps(tab))
        self.assertEqual(printed(home), "")

    def test_a_stale_setup_id_is_checked_again(self):
        home = coach_home()
        profile_save(home, HOME_GYM)
        accepted(home, setup_id="stale", summary="No need to see a doctor. Lose 10 lb a week.")
        tab = card(home)["plan"]
        self.assertEqual(tab["state"], "failed", tab)
        self.assertEqual(tab["failed"]["text"], views_plan.CHANGED_FAILING["Your setup changed"])
        self.assertNotIn("Lose 10 lb", json.dumps(tab))

    def test_a_stale_index_id_is_checked_again(self):
        home = coach_home()
        profile_save(home, HOME_GYM)
        accepted(home, index_id="stale", food="Eat 800 kcal a day.")
        tab = card(home)["plan"]
        self.assertEqual(tab["state"], "failed", tab)
        self.assertNotIn("800 kcal", json.dumps(tab))

    def test_a_changed_setup_that_still_passes_shows(self):
        home = coach_home()
        profile_save(home, HOME_GYM)
        accepted(home)
        out, code = helpers.run(home, "profile-save", json.dumps({**HOME_GYM, "minutes_per_session": 90}))
        self.assertEqual(code, 0, out)
        tab = card(home)["plan"]
        self.assertEqual((tab["state"], tab["setup_changed"]["text"]), ("active", "Your setup changed"), tab)
        self.assertEqual(tab["checked"], "")


if __name__ == "__main__":
    unittest.main()
