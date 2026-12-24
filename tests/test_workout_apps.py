"""Export to workout app (round 80, items 120 and 121): one button on the Plan tab where Copy for Liftosaur was, and
the chooser it opens: Liftosaur, then HeavySet, always in that order, the one picked last saying "Last used", kept in
Vitruvian's own settings and nowhere before the first pick. Picking is the person's alone; reading the chooser is
anyone's. Every value is synthetic."""

import json
import os
import unittest

import helpers
from test_clipboard_person import PERSON_ONLY, clipboard, under
from test_liftosaur import DAY, sample_home

TITLE = "Export your plan's training days to your workout app"
LEAD = "Pick the app you log your workouts in."
ROWS = [
    ("liftosaur", "Liftosaur", "Free on iPhone, Android and the web. Scan a code or paste a link.", ""),
    (
        "heavyset",
        "HeavySet",
        "iPhone. Scan a code with a free Apple shortcut, then paste in HeavySet.",
        "Importing needs HeavySet's upgrade.",
    ),
]
NOTE = "Your progression and habits stay in Vitruvian; the app gets the training days."
NO_PLAN = "There's no plan to export: Export to workout app sends the plan the Plan tab shows."
BUTTON = "Export to workout app ›"


def chooser(home):
    out, code = helpers.run(home, "plan-apps", today=DAY)
    assert code == 0, out
    return out


def last(home):
    return [row["app"] for row in chooser(home)["rows"] if row["last"]]


class ChooserTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = sample_home()

    def test_the_button_where_copy_for_liftosaur_was(self):
        plan = helpers.run(self.home, "card", today=DAY)[0]["plan"]
        self.assertEqual((plan["pdf_link"], plan.get("workout_link")), ("Save plan as PDF", BUTTON))
        self.assertNotIn("liftosaur_link", plan)

    def test_its_words_and_rows_in_their_order(self):
        out = chooser(self.home)
        self.assertEqual((out["title"], out["lead"], out["note"]), (TITLE, LEAD, NOTE))
        self.assertEqual([(r["app"], r["name"], r["line"], r["quiet"]) for r in out["rows"]], ROWS)
        self.assertEqual((out["last_used"], out["back"], out["close"]), ("Last used", "‹ Workout apps", "Close"))

    def test_nothing_is_last_used_before_the_first_pick(self):
        self.assertEqual(last(sample_home()), [])

    def test_the_app_picked_last_says_so_and_the_order_stays(self):
        home = sample_home()
        for app in ("heavyset", "liftosaur", "heavyset"):
            with self.subTest(app=app):
                out, code = helpers.run(home, "plan-app-set", app, today=DAY)
                self.assertEqual((code, out.get("app")), (0, app), out)
                self.assertEqual(last(home), [app])
                self.assertEqual([r["app"] for r in chooser(home)["rows"]], ["liftosaur", "heavyset"])

    def test_it_is_kept_beside_the_other_settings(self):
        home = sample_home()
        self.assertEqual(helpers.run(home, "zoom", "set", "120", today=DAY)[1], 0)
        self.assertEqual(helpers.run(home, "plan-app-set", "liftosaur", today=DAY)[1], 0)
        with open(os.path.join(home, "preferences.json"), encoding="utf-8") as f:
            saved = json.load(f)
        self.assertEqual((saved.get("zoom_percent"), saved.get("workout_app")), (120, "liftosaur"))
        self.assertEqual(helpers.run(home, "zoom", "in", today=DAY)[1], 0)
        self.assertEqual(last(home), ["liftosaur"])

    def test_a_setting_not_an_app_is_no_pick(self):
        home = sample_home()
        with open(os.path.join(home, "preferences.json"), "w", encoding="utf-8") as f:
            json.dump({"workout_app": "strava"}, f)
        self.assertEqual(last(home), [])

    def test_only_the_two_apps(self):
        home = sample_home()
        for args in (("strava",), (), ("liftosaur", "heavyset")):
            with self.subTest(args=args):
                out, code = helpers.run(home, "plan-app-set", *args, today=DAY)
                self.assertEqual((code, out.get("error")), (1, "usage: plan-app-set liftosaur|heavyset"), out)
        self.assertEqual(last(home), [])
        out, code = helpers.run(home, "plan-apps", "heavyset", today=DAY)
        self.assertEqual((code, out.get("error")), (1, "usage: plan-apps"), out)


class NoPlanTest(unittest.TestCase):
    def test_no_plan_no_button_and_no_chooser(self):
        home = helpers.new_home()
        self.assertEqual(helpers.run(home, "card")[0]["plan"].get("workout_link"), "")
        for args in (("plan-apps",), ("plan-app-set", "heavyset")):
            with self.subTest(args=args):
                out, code = helpers.run(home, *args)
                self.assertEqual((code, out.get("error")), (1, NO_PLAN), out)
        self.assertFalse(os.path.exists(os.path.join(home, "preferences.json")))


class AgentRunTest(unittest.TestCase):
    """An agent's run reads the chooser and never picks: the pick is a setting, and settings are the person's."""

    @classmethod
    def setUpClass(cls):
        cls.home = sample_home()

    def test_picking_is_refused(self):
        out, code = under(self.home, clipboard()[1], "plan-app-set", "heavyset")
        self.assertEqual((code, out.get("error")), (1, PERSON_ONLY), out)
        self.assertEqual(last(self.home), [])

    def test_reading_still_works(self):
        out, code = under(self.home, clipboard()[1], "plan-apps")
        self.assertEqual((code, out.get("title")), (0, TITLE), out)


if __name__ == "__main__":
    unittest.main()
