"""Round 63, item D: nothing in the check-in said which side to measure. Where the tape sites start it says "Measure
your right side, with the same tape each time.": one side, never both. Every value is synthetic."""

import os
import re
import unittest

import helpers
import scenarios
from vitruvian import dictionary

SIDE = "Measure your right side, with the same tape each time."


def checkin(rows):
    home = helpers.new_home()
    helpers.write_index(home, rows)
    card, code = helpers.run(home, "card")
    assert code == 0, card
    return card["checkin"]


class OneSideTest(unittest.TestCase):
    def test_the_line_leads_the_first_tape_site(self):
        sites = checkin(scenarios.height_only())["sites"]
        tape = [s for s in sites if s["id"] in dictionary.TAPE_SITES and s["included"]]
        self.assertEqual(tape[0]["lead"], SIDE)
        self.assertEqual([s["id"] for s in sites if s["lead"]], [tape[0]["id"]])

    def test_it_says_it_once_whatever_was_measured(self):
        sites = checkin(scenarios.mockup())["sites"]
        self.assertEqual([s["lead"] for s in sites if s["lead"]], [SIDE])
        first = next(s for s in sites if s["id"] in dictionary.TAPE_SITES and s["included"])
        self.assertEqual(first["lead"], SIDE)

    def test_no_site_asks_for_both_sides_or_the_left(self):
        both = re.compile(r"\b(?:left|each (?:arm|leg|side)|both (?:arms|legs|sides))\b", re.IGNORECASE)
        for site in checkin(scenarios.height_only())["sites"]:
            with self.subTest(site=site["id"]):
                self.assertIsNone(both.search(site["instruction"]))

    def test_the_check_in_paints_it_above_the_instruction(self):
        with open(os.path.join(helpers.REPO, "qml", "views", "CheckIn.qml"), encoding="utf-8") as f:
            qml = f.read()
        at = qml.index('objectName: "checkin-side"')
        self.assertIn("root.site.lead", qml[at : at + 400])
        self.assertLess(at, qml.index("root.site ? root.site.instruction"))


if __name__ == "__main__":
    unittest.main()
