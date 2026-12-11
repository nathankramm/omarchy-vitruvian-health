"""Limits tell the truth (round 25, review #5; round 39, D375): the box says what the check reads ("Limits read: left
shoulder") and what it can't ("Vitruvian can't read: stiff neck."), and no line claims a limit kept: the Plan tab, its
PDF and plan-check's output name every limit for the person to read the plan against. A part is read when some catalog
exercise loads it (no exercise loads the neck), and so are a move ("No jumping") and a load cap."""

import unittest

from test_coach import check, coach_home, read, run_coach, save_profile, valid_plan
from test_plan_notes import card
from vitruvian import plan, profile, read_yourself

PARTIAL = (plan.CHECKED_LINE, "", read_yourself.LEAD.format("Left shoulder and a stiff neck"))
# this plan's exercises load no limit: no workaround's words to name


def limits_read(prof):
    """Both lines under the Limits box as one: "Limits read: left shoulder · Vitruvian can't read: stiff neck."."""
    return " · ".join(t for t in profile.limits_lines(prof) if t)


def planned(limits):
    home = coach_home()
    save_profile(home, limits=limits)
    run_coach(home)
    b = read(home, "plan-brief.json")
    out, code = check(home, valid_plan(b))
    assert code == 0, out
    return home, out


class TheSetupLineTest(unittest.TestCase):
    def test_a_stiff_neck_is_not_checked(self):
        text = limits_read({"limits": "Stiff neck, can't look up", "limit_parts": []})
        self.assertEqual(text, "Vitruvian can't read: Stiff neck, can't look up.")

    def test_a_shoulder_and_a_neck(self):
        prof = {"limits": "Left shoulder and a stiff neck"}
        self.assertEqual(
            limits_read(prof),
            "Limits read: left shoulder · Vitruvian can't read: stiff neck.",
        )

    def test_a_torn_rotator_cuff_is_the_shoulder(self):
        self.assertEqual(limits_read({"limits": "Torn left rotator cuff"}), "Limits read: left shoulder")

    def test_a_bulging_disk_is_the_lower_back(self):
        prof = {"limits": "Left shoulder and a bulging disk"}
        self.assertEqual(limits_read(prof), "Limits read: left shoulder, lower back")

    def test_a_load_cap_is_checked(self):
        got = limits_read({"limits": "Doctor said no lifting over 20 lb"})
        self.assertEqual(got, "Limits read: 20 lb cap")

    def test_a_long_phrase_is_cut_at_a_word(self):
        text = limits_read({"limits": "Tired after long shifts at the warehouse on the weekends most months"})
        self.assertIn("Vitruvian can't read: Tired after long shifts at the warehouse on the…", text)


class TheCheckedLineTest(unittest.TestCase):
    def test_no_limit_is_claimed_read_or_not(self):
        """D375: the checked line is the same whatever Limits says; the limits are the read-it-yourself line's."""
        self.assertEqual(plan.checked_lines(), (plan.CHECKED_LINE, ""))
        self.assertNotIn("limit", plan.CHECKED_LINE + plan.CHECKED_PROTEIN)
        self.assertNotIn("shoulder", plan.CHECKED_LINE)

    def test_the_line_quotes_limits_whole(self):
        prof = {"limits": "Left shoulder and a stiff neck. Tired after long shifts at the warehouse on the weekends"}
        self.assertEqual(
            read_yourself.line(read_yourself.person_words(prof)),
            read_yourself.LEAD.format(
                "Left shoulder and a stiff neck; Tired after long shifts at the warehouse on the weekends"
            ),
        )

    def test_plan_check_and_the_tab_say_the_same(self):
        home, out = planned("Left shoulder and a stiff neck")
        self.assertEqual((out["checked"], out["not_checked"], out["read_yourself"]), PARTIAL)
        tab = card(home)["plan"]
        self.assertEqual((tab["checked"], tab["not_checked"], tab["read_yourself"]), PARTIAL)


class TheDiskIsHeldTest(unittest.TestCase):
    def test_a_deadlift_needs_a_workaround_for_a_bulging_disk(self):
        from test_coach import exercise, one_day

        home = coach_home()
        b = save_profile(home, limits="Left shoulder and a bulging disk")
        got = plan.check(valid_plan(b, sessions=one_day(exercise("barbell_deadlift", "Deadlift"))), b)
        self.assertTrue(any("loads a limit in Your setup (lower_back)" in r for r in got), got)


if __name__ == "__main__":
    unittest.main()
