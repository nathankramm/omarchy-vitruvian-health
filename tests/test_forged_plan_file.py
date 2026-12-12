"""Round 40, H3 (R30-C1-14 again): a plans/ file rewritten in place, keeping its accepted_at, with `gates: ["kidney"]`
and `index_id: ""`, was checked against the record of its own day: the tab showed "Checked by Vitruvian: … the
protein figures stated are in your ranges" over "Protein 150–205 g a day … More protein is better" beside a 75 g
kidney cap, and "Your numbers changed" was gone; at 178/118 the same edit added "to failure and hold your breath". Every
plan shown is held to today's brief now, and nothing in its file grants the Checked line or takes a rewrite line away
(round 65: what moved since is read from the record as it stood when the plan was accepted): a file that fails today
shows the refusal and Rewrite plan, on the tab and as no PDF. Every record is synthetic."""

import glob
import json
import os
import unittest

import helpers
from test_bp_stop_holds import bp
from test_coach import HOME_GYM, coach_home, profile_save
from test_lab_fallback import lab
from test_plan_file_lines import accepted
from test_plan_notes import add, card
from vitruvian import views_plan

KIDNEY_FOOD = (
    "Protein 150–205 g a day, 50–70 g a meal across 3 meals; eat a little under your daily energy use. "
    "About 2,700 kcal a day. More protein is better."
)


def rewrite(home, **fields):
    """The accepted file rewritten in place, as an agent could, its header kept."""
    [path] = glob.glob(os.path.join(home, "plans", "*.json"))
    with open(path, encoding="utf-8") as f:
        p = json.load(f)
    p.update(fields)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(p, f)


def planned():
    home = coach_home()
    profile_save(home, HOME_GYM)
    accepted(home)
    return home


class ForgedFileTest(unittest.TestCase):
    def assert_refused(self, home):
        tab = card(home)["plan"]
        self.assertEqual(tab["state"], "failed", tab)
        self.assertEqual(tab["failed"]["link"], views_plan.REWRITE_LINK)
        self.assertNotIn("Checked by Vitruvian", json.dumps(tab))
        self.assertNotIn("sessions", tab)
        out, code = helpers.run(home, "plan-pdf", check=False)
        self.assertEqual((code, out.get("ok")), (1, False), out)

    def test_a_kidney_cap_after_the_plan_and_the_file_forged(self):
        home = planned()
        add(home, helpers.after_plan(home, [lab("egfr", 55.0, "mL/min/1.73m2")]))
        rewrite(
            home,
            gates=["kidney"],
            index_id="",
            habits=["Add 2 protein shakes after training", "Eat steak and eggs at breakfast"],
            food=KIDNEY_FOOD,
        )
        self.assert_refused(home)

    def test_178_over_118_after_the_plan_and_the_file_forged(self):
        home = planned()
        add(home, helpers.after_plan(home, bp(0, 178, 118)))
        rewrite(
            home,
            gates=["high_blood_pressure", "blood_pressure"],
            index_id="",
            habits=["Take every set to failure and hold your breath on the last rep"],
        )
        self.assert_refused(home)

    def test_an_emptied_fingerprint_changes_nothing(self):
        """Round 65 retired the fingerprint: a file with it emptied is held to today's check like any other."""
        home = planned()
        rewrite(home, index_id="")
        tab = card(home)["plan"]
        self.assertEqual((tab["state"], tab["setup_changed"]), ("active", None), tab.get("failed"))
        self.assertTrue(tab["checked"].startswith("Checked by Vitruvian"), tab["checked"])

    def test_its_own_day_in_the_header_never_lets_it_pass(self):
        """accepted_at, start_date and brief_id choose no brief: today's alone holds it."""
        home = planned()
        add(home, helpers.after_plan(home, [lab("egfr", 55.0, "mL/min/1.73m2")]))
        rewrite(home, food=KIDNEY_FOOD, accepted_at="2026-10-01T09:00:00-05:00", start_date="2026-10-01")
        self.assert_refused(home)

    def test_a_made_up_figure_is_never_a_number_that_moved(self):
        """A calorie figure out of today's range still shows only where the record of the plan's own day gave it; one
        the file made up was in no day's range."""
        home = planned()
        rewrite(home, food=card(home)["plan"]["food"].replace("2,700", "1,000"))
        self.assert_refused(home)


class HonestPlanTest(unittest.TestCase):
    def test_numbers_it_quoted_still_show_under_what_moved(self):
        """A check-in after the plan moves the waist it quoted (36.0 in) by 0.2 in, then by 2.2 in: it still shows,
        unflagged and then under the line that says so, with the Checked line it still earns (round 65)."""
        home = planned()
        tab = card(home)["plan"]
        self.assertEqual((tab["state"], tab["setup_changed"]), ("active", None), tab.get("failed"))
        self.assertTrue(tab["checked"].startswith("Checked by Vitruvian"))
        waist = helpers.entry("waist", 92.0, "2026-10-30")
        add(home, helpers.after_plan(home, [waist]))
        tab = card(home)["plan"]
        self.assertEqual((tab["state"], tab["setup_changed"]), ("active", None), tab.get("failed"))
        add(home, helpers.after_plan(home, [helpers.entry("waist", 97.0, "2026-10-30")]))
        tab = card(home)["plan"]
        self.assertEqual(tab["state"], "active", tab.get("failed"))
        self.assertEqual((tab["setup_changed"] or {}).get("text"), "Your waist moved 2.2 in since this plan")
        self.assertTrue(tab["checked"].startswith("Checked by Vitruvian"), tab["checked"])


if __name__ == "__main__":
    unittest.main()
