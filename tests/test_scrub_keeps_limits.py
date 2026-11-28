"""The address scrub never takes an injury out of Limits (round 30, H9). "No deep squats: 1 bad knee gives way" saved as
"No deep squats:" and "Had 2 knee surgeries along the way" as "Had": a number then any words then "way" read as a
street, the knee reached neither the agent nor plan-check, and the form said an address was left out. In health text a
street has a street's shape, its name and last word capitalized, and a match naming a body part is never one."""

import json
import unittest

import helpers
from test_coach import HOME_GYM, profile_save

KEPT = (
    ("Had 2 knee surgeries along the way", "knee"),
    ("No deep squats: 1 bad knee gives way", "knee"),
    ("No jumping after 2 ankle sprains this way", "ankle"),
    ("Dizziness 3 times last drive", None),
    ("Asthma, 2 puffs before cardio. Place inhaler nearby", None),
    ("Had 2 Knee Surgeries Along The Way", "knee"),
)


def saved(limits):
    home = helpers.new_home()
    out, code = profile_save(home, {**HOME_GYM, "limits": limits})
    assert code == 0, out
    with open(f"{home}/training-profile.json", encoding="utf-8") as f:
        return out, json.load(f)


class KeptTest(unittest.TestCase):
    def test_each_injury_is_kept_whole(self):
        for limits, part in KEPT:
            with self.subTest(limits=limits):
                out, prof = saved(limits)
                self.assertEqual(prof["limits"], limits)
                self.assertNotIn("address", out.get("dropped", ""))
                if part:
                    self.assertIn(part, [p["body_part"] for p in prof["limit_parts"]])

    def test_a_street_still_goes(self):
        out, prof = saved("Bad left knee; I live at 12 Oak Way")
        self.assertEqual(prof["limits"], "Bad left knee; I live at")
        self.assertIn("An address was left out of Limits.", out.get("dropped", ""))


if __name__ == "__main__":
    unittest.main()
