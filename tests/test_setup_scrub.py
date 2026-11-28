"""Your setup's address scrub (U2, D122): health text stays, an address does not, and the form says so."""

import os
import unittest

import helpers
from test_coach import HOME_GYM, profile_save


class ScrubTest(unittest.TestCase):
    """U2: D122's scrub stays, with a tighter shape where health text lives (Q21)."""

    def saved(self, **over):
        out, code = profile_save(helpers.new_home(), {**HOME_GYM, **over})
        self.assertEqual(code, 0, out)
        return out

    def test_health_text_survives(self):
        for text in (
            "Left knee: max 20 lb per Dr Lee",
            "8 weeks post-op per Dr Lee",
            "2 surgeries per Dr Lee",
            "No more than 3 sets a day",
            "Walk 2 miles on a trail",
        ):
            out = self.saved(limits=text)
            self.assertEqual((out["profile"]["limits"], out["dropped"]), (text, ""))

    def test_an_address_does_not(self):
        for text in ("123 Main St", "4001 S Lamar Blvd", "12 Oak Dr, Austin", "12 Oak Dr Austin"):
            out = self.saved(limits=f"Bad knee, {text}")
            self.assertNotIn(text.split(",")[0].replace(" Austin", ""), out["profile"]["limits"])
            self.assertEqual(out["dropped"], "An address was left out of Limits.")

    def test_dr_is_never_a_doctor_after_a_house_number(self):
        """The owner's two, side by side: the same words around "Dr", and only one is an address."""
        self.assertEqual(self.saved(limits="max 20 lb per Dr Lee")["profile"]["limits"], "max 20 lb per Dr Lee")
        out = self.saved(limits="12 Oak Dr Austin")
        self.assertEqual(out["profile"]["limits"], "Austin")
        self.assertEqual(out["dropped"], "An address was left out of Limits.")

    def test_a_street_in_any_case_or_shape_is_dropped(self):
        for text in ("12 oak dr Austin", "12 Oak Dr.", "12 N Oak Dr Austin", "4001 Old Mill Pond Dr Austin"):
            self.assertIn("Dr", text.replace("dr", "Dr"))
            self.assertEqual(self.saved(limits=text)["dropped"], "An address was left out of Limits.", text)

    def test_a_doctor_after_a_count_stays(self):
        for text in ("3 visits with Dr Lee", "2 scans ordered by Dr Lee", "Told by Dr Lee to rest", "See Dr Lee"):
            out = self.saved(limits=text)
            self.assertEqual((out["profile"]["limits"], out["dropped"]), (text, ""))

    def test_the_response_names_the_field(self):
        out = self.saved(limits="Bad knee, 123 Main St")
        self.assertEqual(out["dropped"], "An address was left out of Limits.")

    def test_each_field_with_one_is_named(self):
        out = self.saved(limits="123 Main St", experience={"level": "3+", "note": "4001 S Lamar Blvd"})
        self.assertEqual(out["dropped"], "An address was left out of Limits and Experience note.")

    def test_the_other_line_is_a_health_text_field_too(self):
        equipment = {"other": {"text": "landmine, 123 Main St"}}
        self.assertEqual(self.saved(equipment=equipment)["dropped"], "An address was left out of Other equipment.")
        self.assertEqual(self.saved(equipment={"other": {"text": "20 lb sandbag"}})["dropped"], "")

    def test_the_place_keeps_todays_pattern(self):
        """A gym's line is where an address belongs least: "Dr" there is still a street."""
        where = {"kind": "gym", "place": "Gold's Gym, 12 Oak Dr Lee, Austin"}
        out = self.saved(where=where)
        self.assertNotIn("Oak", out["profile"]["where"]["place"])
        self.assertEqual(out["dropped"], "An address was left out of Gym name or town.")

    def test_the_place_never_reads_a_measure_as_health_text(self):
        """Health text keeps "8 miles Road"; a gym's line has no measure to keep."""
        out = self.saved(where={"kind": "gym", "place": "Gold's Gym, 8 miles Road"})
        self.assertNotIn("miles", out["profile"]["where"]["place"])
        self.assertEqual(self.saved(limits="Walk 8 miles Road")["profile"]["limits"], "Walk 8 miles Road")

    def test_extra_spaces_are_no_address(self):
        self.assertEqual(self.saved(limits="Bad  knee")["dropped"], "")

    def test_the_window_shows_the_sentence(self):
        with open(os.path.join(helpers.REPO, "qml", "Panel.qml"), encoding="utf-8") as f:
            # beside Edit setup, on the Plan tab's actions line (round 18)
            self.assertIn('root.report("plan", "actions", result.dropped, false)', f.read())


if __name__ == "__main__":
    unittest.main()
