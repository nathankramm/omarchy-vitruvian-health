"""What the blind labeler found missing from the catalog (D184): with bands and a barbell a plan had no
lateral raise, no vertical pull and no loaded calf raise, so a shoulder or calf focus had no id to use. The
catalog is a menu: these widen what the agent may choose, and Vitruvian chooses none of them."""

import unittest

import helpers
from test_coach import profile_save, read
from vitruvian import profile

ROWS = {
    "band_lateral_raise": ("bands", "shoulders", True),
    "band_lat_pull": ("bands", "shoulders", False),
    "barbell_calf_raise": ("barbell_rack", "calf", True),
}
BANDS_AND_BARBELL = {
    "where": {"kind": "home", "place": ""},
    "equipment": {"bands": True, "barbell_rack": True},
    "days_per_week": 3,
    "minutes_per_session": 45,
    "limits": "",
    "experience": {"level": "3+", "note": ""},
}


class CatalogTest(unittest.TestCase):
    def test_each_row_says_what_it_is(self):
        catalog = profile.exercises()
        for key, (gear, site, isolation) in ROWS.items():
            row = catalog[key]
            with self.subTest(key=key):
                self.assertEqual(row["equipment"], [gear])
                self.assertEqual(row["targets"], site)
                self.assertEqual(row["isolation"], isolation)
                self.assertEqual(row["kind"], "lift")
                self.assertFalse(row["outdoor"])

    def test_every_load_is_a_body_part(self):
        parts = set(profile.body_parts())
        for key in ROWS:
            self.assertLessEqual(set(profile.exercises()[key]["loads"]), parts, key)

    def test_a_lateral_raise_loads_the_shoulder(self):
        self.assertIn("shoulder", profile.exercises()["band_lateral_raise"]["loads"])

    def test_the_brief_offers_them_to_that_setup(self):
        home = helpers.new_home()
        helpers.write_index(home, [helpers.entry("height", 180.0, "2026-10-01", "onboarding")])
        out, code = profile_save(home, BANDS_AND_BARBELL)
        self.assertEqual(code, 0, out)
        helpers.run(home, "plan-brief")
        offered = {e["id"] for e in read(home, "plan-brief.json")["exercises"]}
        self.assertLessEqual(set(ROWS), offered)


if __name__ == "__main__":
    unittest.main()
