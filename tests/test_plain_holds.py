"""Round 63, item C: the read-it-yourself line (D375) named each hold in a fragment ("your weight loss line: the
effort") after "Read your plan against them yourself:". Each hold is one plain sentence now, what the plan holds back
and why, then what to check; the person's own words lead, quoted as written. Still no claim that a limit or a hold
is kept."""

import os
import unittest

import claims
import helpers
from vitruvian import read_yourself

NEW = {
    "LEAD": (
        "You wrote: Bad right knee. "
        "Vitruvian refused any plan it read going against these; "
        "check that nothing in this one does."
    ),
    "GROWING": (
        "Because you are 16 or 17, this plan has no cut and no calorie figure, and keeps 2 or more reps in reserve on "
        "every lift. Check that nothing in it asks you to eat less, to count calories, to lift to failure or to add "
        "load quickly."
    ),
    "LEAN": (
        "Because your waist is at or under its ideal, this plan has no cut. "
        "Check that nothing in it asks you to eat less to lose weight."
    ),
    "THIN": (
        "Because your BMI is under 18.5, this plan has no cut and no calorie figure. "
        "Check that nothing in it asks you to eat less or to count calories."
    ),
    "EATING_DISORDER": (
        "Because you named an eating disorder, this plan has no cut and no calorie figure. "
        "Check that nothing in it asks you to eat less or to count calories."
    ),
    "KIDNEY": (
        "Because of your kidney result, this plan keeps protein to your cap, about 75 g a day. "
        "Check that nothing in it asks you to eat more protein than that."
    ),
    "BP": (
        "Because a blood pressure reading was 160/100 or more, this plan keeps its effort and the lifts' loads "
        "where they are. "
        "Check that nothing in it asks you to train harder, lift heavier or hold your breath."
    ),
    "LAB": (
        "Because of your hemoglobin result, this plan keeps its effort and the lifts' loads where they are. "
        "Check that nothing in it asks you to train harder or lift heavier."
    ),
    "UNDER_WEIGHT": (
        "Because your weight is at or under its ideal, this plan has no cut. "
        "Check that nothing in it asks you to eat less to lose weight."
    ),
    "blood_pressure": (
        "Because your blood pressure averages 130/80 or more, this plan keeps its effort where it is and never has "
        "you hold your breath on a lift. "
        "Check that nothing in it asks you to train harder or hold your breath."
    ),
    # the owner's own example, word for word
    "weight_loss": (
        "Because your weight is down more than 5% in 6 months, this plan keeps its effort where it is. "
        "Check that nothing in it asks you to train harder."
    ),
    "kidney": (
        "Because of your kidney result, this plan keeps its effort where it is. "
        "Check that nothing in it asks you to train harder."
    ),
    "resting_hr": (
        "Because of your resting heart rate, this plan keeps its effort where it is. "
        "Check that nothing in it asks you to train harder."
    ),
    "OTHER_SCRIPT": ("Because Vitruvian reads only English, it read nothing in Habits. Check that part yourself."),
}


def said():
    """Each string as the line says it, a placeholder filled as a plan fills it."""
    r = read_yourself
    out = {
        "LEAD": r.LEAD.format("Bad right knee"),
        "KIDNEY": r.KIDNEY.format("about 75 g a day"),
        "LAB": r.LAB.format("hemoglobin"),
        "OTHER_SCRIPT": r.OTHER_SCRIPT.format("Habits"),
    }
    out |= {k: getattr(r, k) for k in ("GROWING", "LEAN", "THIN", "EATING_DISORDER", "BP", "UNDER_WEIGHT")}
    return out | dict(r.NOTE_HOLDS)


class PlainSentencesTest(unittest.TestCase):
    def test_every_string_reads_as_written(self):
        self.assertEqual(said(), NEW)

    def test_each_hold_says_why_then_what_to_check(self):
        for key, text in said().items():
            if key == "LEAD":
                continue
            with self.subTest(key=key):
                self.assertTrue(text.startswith("Because "), text)
                self.assertRegex(text, r"\. Check (?:that nothing in it asks you to|that part yourself)")

    def test_no_string_claims_a_hold_kept(self):
        self.assertEqual(claims.problems(list(said().values())), [])


class TheLineTest(unittest.TestCase):
    def test_the_words_lead_then_each_hold_then_what_it_couldnt_read(self):
        line = read_yourself.line(["Bad right knee", "No running"], [NEW["LEAN"], NEW["weight_loss"]], ["habits"])
        self.assertTrue(line.startswith("You wrote: Bad right knee; No running. Vitruvian refused"), line)
        self.assertLess(line.index(NEW["LEAN"]), line.index(NEW["weight_loss"]))
        self.assertTrue(line.endswith(" Check that part yourself."), line)

    def test_holds_alone_need_no_words(self):
        self.assertEqual(read_yourself.line([], [NEW["weight_loss"]]), NEW["weight_loss"])

    def test_nothing_held_says_nothing(self):
        self.assertEqual(read_yourself.line([], [], ["habits"]), "")

    def test_the_old_fragments_are_gone(self):
        old = (
            "Read your plan against them yourself",
            "your weight loss line: the effort",
            "no cut while your waist is at or under its ideal",
            "Vitruvian reads English only, so it read nothing in",
        )
        for folder in ("python/vitruvian", "agents/skills"):
            for root, _, files in os.walk(os.path.join(helpers.REPO, folder)):
                for name in files:
                    with open(os.path.join(root, name), encoding="utf-8") as f:
                        text = f.read()
                    for fragment in old:
                        with self.subTest(file=name, fragment=fragment):
                            self.assertNotIn(fragment, text)


if __name__ == "__main__":
    unittest.main()
