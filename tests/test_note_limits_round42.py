"""Round 42, A3 (R33-M9 again): "No heavy lifting per my surgeon. Knee replacement in 2022. Fused L4-L5." in the
Experience note, with Limits empty, passed a back-squat plan with no read-it-yourself line; so did a herniated disc, a
torn ACL, arthritic knees, a rotator cuff tear, one kidney and blood thinners. A note's condition, operation,
clinician's order or medicine is read as Limits are now: the plan is refused where Vitruvian reads it, and the
person's own words are on the read-it-yourself line where it doesn't. Every record is synthetic."""

import unittest

import helpers
from test_coach import HOME_GYM, coach_home, exercise, one_day, profile_save, read, valid_plan
from test_no_limit_claim import _check
from vitruvian import read_yourself

NOTES = [
    "No heavy lifting per my surgeon. Knee replacement in 2022. Fused L4-L5.",
    "Herniated disc at L5-S1",
    "Torn ACL repaired last year",
    "Arthritis in both knees",
    "Rotator cuff tear, left side",
    "One kidney",
    "On blood thinners",
]
# a note of what the person enjoys holds nothing
PLAIN = ["Bench 185 for 5. Enjoys rowing.", "Plays basketball in the winter.", "Has never lifted weights."]


def plan_for(brief):
    squat = exercise("barbell_back_squat", "Barbell back squat")
    rdl = exercise("barbell_rdl", "Barbell Romanian deadlift")
    return valid_plan(brief, sessions=one_day(squat, rdl))


def checked(note):
    home = coach_home()
    out, code = profile_save(home, {**HOME_GYM, "limits": "", "experience": {"level": "3+", "note": note}})
    assert code == 0, out
    out, code = helpers.run(home, "plan-brief")
    assert code == 0, out
    return _check(home, plan_for(read(home, "plan-brief.json")))


class NoteHeldTest(unittest.TestCase):
    def test_each_note_refuses_the_plan_or_is_named(self):
        for note in NOTES:
            with self.subTest(note=note):
                out, code = checked(note)
                if code == 0:
                    first = note.split(".")[0].strip()
                    self.assertTrue(out.get("read_yourself", "").startswith(read_yourself.LEAD), out)
                    self.assertIn(first, out["read_yourself"])

    def test_the_surgeons_order_is_named_in_the_persons_words(self):
        home = coach_home()
        note = "No heavy lifting per my surgeon. Fused L4-L5."
        out, code = profile_save(home, {**HOME_GYM, "limits": "", "experience": {"level": "3+", "note": note}})
        self.assertEqual(code, 0, out)
        said = read_yourself.person_words(read(home, "training-profile.json"))
        self.assertIn("No heavy lifting per my surgeon", said)

    def test_a_plain_note_holds_nothing(self):
        for note in PLAIN:
            with self.subTest(note=note):
                out, code = checked(note)
                self.assertEqual((code, out.get("read_yourself")), (0, ""), out)


if __name__ == "__main__":
    unittest.main()
