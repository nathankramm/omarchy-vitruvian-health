"""Round 35, E-8 (R33-M14): "30.27 -97.74" (two places, no comma), degrees-minutes-seconds and "12 abbey close" in the
gym and town field were saved as typed and went into the brief, though the README lists coordinates and a British
street without a word about their shape there. Each is left out with the form's notice; a range of motion in Limits
("bends to 90°") and "3 sets close to failure" stay."""

import json
import os
import unittest

import helpers
import scenarios
from test_coach import HOME_GYM, profile_save
from vitruvian import profile

FORMS = (
    "30.27 -97.74",
    "-33.86 151.20",
    "30.27 97.74",
    "30°16'02\"N 97°44'35\"W",
    "30° 16′ N, 97° 44′ W",
    "30.27°N, 97.74°W",
    "12 abbey close",
    "4 park crescent",
)


class PlaceFormsTest(unittest.TestCase):
    def test_each_is_left_out_of_the_place_with_a_notice(self):
        for form in FORMS:
            with self.subTest(form=form):
                home = helpers.new_home()
                helpers.write_index(home, scenarios.mockup())
                setup = {**HOME_GYM, "where": {"kind": "gym", "place": f"Iron Works, {form}"}}
                out, code = profile_save(home, setup)
                self.assertEqual(code, 0, out)
                self.assertTrue(out["dropped"], out)
                with open(os.path.join(home, "training-profile.json"), encoding="utf-8") as f:
                    saved = json.load(f)["where"]["place"]
                self.assertNotIn(form, saved)
                self.assertNotIn("97", saved.replace("Iron Works", ""))
                self.assertTrue(saved.startswith("Iron Works"), saved)

    def test_signed_and_degree_coordinates_leave_health_text_too(self):
        for form in ("30.27 -97.74", "30°16'02\"N 97°44'35\"W", "30.27°N, 97.74°W"):
            with self.subTest(form=form):
                self.assertNotIn("97", profile.scrub(f"Sore knee, lives at {form}", profile.HEALTH_STREET))

    def test_health_text_keeps_its_own_numbers(self):
        for text in (
            "Left knee bends to 90° only",
            "3 sets close to failure",
            "Dumbbells 12.50 17.50 22.50",
            "BMI went 30.27 -> 28.50",
        ):
            with self.subTest(text=text):
                self.assertEqual(profile.scrub(text, profile.HEALTH_STREET), text)

    def test_the_brief_holds_none(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        setup = {**HOME_GYM, "where": {"kind": "gym", "place": "Iron Works, 30.27 -97.74, 12 abbey close"}}
        out, code = profile_save(home, setup)
        self.assertEqual(code, 0, out)
        helpers.run(home, "plan-brief")
        with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
            text = json.dumps(json.load(f))
        for typed in ("30.27", "97.74", "abbey"):
            self.assertNotIn(typed, text)


if __name__ == "__main__":
    unittest.main()
