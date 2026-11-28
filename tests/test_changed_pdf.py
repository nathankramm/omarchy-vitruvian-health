"""A plan under "Your setup changed" says what it wasn't checked against, on the tab and in its PDF (round 33, G-10).
Under a changed setup the tab claims no check, and its PDF, the page taken to the gym, carried neither "Checked by
Vitruvian" nor "Not checked: … Read your plan against this yourself." Both now name what the plan wasn't held to:
"your setup as it is now", or "your numbers as they are now". Every value is synthetic."""

import datetime as dt
import json
import unittest

import helpers
from test_coach import HOME_GYM, check, valid_plan
from test_plan_notes import card, planned
from vitruvian import plan_export, views_plan

SAID = "Not checked: your setup as it is now. Read your plan against this yourself."


class ChangedTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, b = planned([])
        out, code = check(cls.home, valid_plan(b))
        assert code == 0, out
        changed = dict(HOME_GYM, days_per_week=HOME_GYM["days_per_week"] + 1)
        helpers.run(cls.home, "profile-save", json.dumps(changed))
        cls.tab = card(cls.home)["plan"]

    def test_the_tab_names_it(self):
        self.assertEqual(self.tab["setup_changed"], views_plan.REWRITE)
        self.assertEqual((self.tab["checked"], self.tab["not_checked"]), ("", SAID))

    def test_the_pdf_names_it(self):
        doc = plan_export.document(self.tab, [None] * len(self.tab["sessions"]), dt.date(2026, 10, 30), "us")
        self.assertEqual((doc["checked"], doc["not_checked"]), ("", SAID))
        page = plan_export.page(doc)
        # in Vitruvian's own block over the plan (round 40, H2)
        own = page.split('<section class="block vitruvian">', 1)[1].split("</section>", 1)[0]
        self.assertIn(f"<p>{SAID}</p>", own)
        self.assertNotIn('<p class="checked">', page)


if __name__ == "__main__":
    unittest.main()
