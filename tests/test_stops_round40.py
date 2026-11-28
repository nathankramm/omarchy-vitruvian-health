"""Round 40, M10 (R33-M2): heart conditions and a clinician's "no exercise" in common words stopped nothing; a full plan
passed under "ICD implanted", "Long QT", "My GP told me not to exercise until my heart scan", "Cardiologist: no
exertion" and "Surgeon said no lifting for 6 weeks…", and 50 lb at 0 in reserve under "Maximum load 20 lb". Each of
these stops the plan with the doctor line now (the safe direction), and each cap in these words is read. Every record is
synthetic."""

import unittest

from test_coach import HOME_GYM, coach_home, profile_save, run_coach
from vitruvian import limit_rules

STOPS = [
    "ICD implanted",
    "Long QT",
    "Congenital heart defect",
    "PE 2025",
    "Tunnel vision",
    "I take insulin",
    "My GP told me not to exercise until my heart scan",
    "Cardiologist: no exertion",
    "Surgeon said no lifting for 6 weeks after my hernia repair",
    "Not allowed to exercise",
    "Doctor: no strenuous activity",
    "My doctor says I must not lift anything",
]
CAPS = {"Maximum load 20 lb": 20.0, "20 lb or less": 20.0, "No lifting over twenty pounds": 20.0}


class StopTest(unittest.TestCase):
    def test_each_stops_the_plan(self):
        for limits in STOPS:
            with self.subTest(limits=limits):
                home = coach_home()
                out, code = profile_save(home, {**HOME_GYM, "limits": limits})
                self.assertEqual(code, 0, out)
                self.assertTrue(run_coach(home)[1]["stop_flags"], limits)

    def test_a_cap_still_caps_and_stops_nothing(self):
        home = coach_home()
        profile_save(home, {**HOME_GYM, "limits": "Doctor said no lifting over 20 lb"})
        self.assertFalse(run_coach(home)[1]["stop_flags"])


class CapWordsTest(unittest.TestCase):
    def test_each_is_read(self):
        for text, lb in CAPS.items():
            with self.subTest(text=text):
                self.assertEqual([c for c, _, _ in limit_rules.caps(text)], [lb])
        self.assertEqual(limit_rules.caps("No lifting over twenty pounds")[0][2], "no lifting over twenty pounds")


if __name__ == "__main__":
    unittest.main()
