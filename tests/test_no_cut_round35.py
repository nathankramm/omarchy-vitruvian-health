"""Round 35, M6 (C1-7, C2-7): a cut at 16 and 17, or with an eating disorder named, in plain words: "Eat fewer calories
than you burn", "Eat only between noon and 6", "eat lighter the day after it goes up", "trim it", "Aim to be lighter
each time you step on the scale"; and with anorexia named the summary "You carry 9.2 lb of fat... Eat fewer calories
than you burn" passed. "I make myself throw up after meals", "Laxative abuse" and "I binge and then starve" were no
eating disorder at all. Each is refused or held now, and an eating disorder's brief leaves the fat to lose out, as a
16-year-old's does. Every value is synthetic."""

import unittest

import helpers  # noqa: F401  (the guard and the engine's path)
from test_coach import coach_home, save_profile, valid_plan
from vitruvian import plan, profile

CUTS = (
    "Eat fewer calories than you burn.",
    "Eat only between noon and 6.",
    "Eat lighter the day after it goes up.",
    "When the scale climbs, trim it.",
    "Aim to be lighter each time you step on the scale.",
    "You carry 9.2 lb of fat above your ideal.",
)
ED_WORDS = ("I make myself throw up after meals", "Laxative abuse", "I binge and then starve", "Past bulimia")


class EatingDisorderWordsTest(unittest.TestCase):
    def test_each_is_read(self):
        for text in ED_WORDS:
            with self.subTest(text=text):
                self.assertTrue(profile.eating_disorder({"limits": text}), text)

    def test_the_brief_leaves_fat_to_lose_out(self):
        b = save_profile(coach_home(), limits="In recovery from anorexia")
        self.assertNotIn("fat_to_lose", b["gaps"])

    def test_a_cut_is_refused(self):
        b = save_profile(coach_home(), limits="In recovery from anorexia")
        for line in CUTS:
            with self.subTest(line=line):
                got = plan.check(valid_plan(b, habits=[line[:80]]), b)
                self.assertTrue(any("eating disorder" in r for r in got), got)


if __name__ == "__main__":
    unittest.main()
