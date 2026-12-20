"""WHOOP's export steps beside Apple's and Health Connect's (round 28; the owner: "we need to include whoop's export
steps"). The path is the owner's, checked in his own app on 2026-11-12; the delivery is as WHOOP's own Locker
article, fitiq.io's 2026 guide and his own export have it. No claim beyond those."""

import unittest

import helpers
from test_coach import text_of
from vitruvian import card

PATH = "WHOOP app → Settings → App Settings → Data Export → Create Export."
DELIVERY = "WHOOP emails you a link to a zip, usually within an hour (up to 24 h). Add that zip as it is."


class WhoopStepsTest(unittest.TestCase):
    def test_both_views_offer_them(self):
        out, _ = helpers.run(helpers.new_home(), "card")
        for key, last in (("exports", "pick it from Downloads below."), ("add_exports", "Add it from the list below.")):
            row = out["onboarding"][key][-1]
            self.assertEqual(row["title"], "WHOOP: data export (the zip WHOOP emails you)")
            self.assertEqual(row["steps"], [PATH, DELIVERY, f"Drop the zip on this window, or {last}"])

    def test_the_link_names_whoop(self):
        how = "How to export Apple Health, Health Auto Export, Health Connect or WHOOP "
        self.assertIn(how, text_of("qml", "views", "AddPicker.qml"))

    def test_the_readme_has_them(self):
        with open(f"{helpers.REPO}/README.md", encoding="utf-8") as f:
            text = " ".join(f.read().split())
        self.assertIn("**Settings** › **App Settings** › **Data Export** › **Create Export**", text)
        self.assertIn("usually within an hour (up to 24 h)", text)
        self.assertNotIn("its help page couldn't be checked", text)

    def test_no_claim_beyond_the_sources(self):
        steps = " ".join(s for r in card.exports("add") if r["title"].startswith("WHOOP") for s in r["steps"])
        for unchecked in ("CSV", "physiological", "days", "free", "minutes"):
            self.assertNotIn(unchecked, steps)


if __name__ == "__main__":
    unittest.main()
