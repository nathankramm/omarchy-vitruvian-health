"""Your setup's Limits line (C13, S10): what it reads and what a workaround must say. It only ever
asks for a workaround; it chooses nothing."""

import json
import os
import unittest

import helpers
from test_coach import HOME_GYM, check, coach_home, exercise, one_day, profile_save, read, ready_home, valid_plan
from vitruvian import plan, profile, read_yourself
from vitruvian.store import Store


def parts(text):
    return sorted(p["body_part"] for p in profile.limit_parts(text))


class WordMapTest(unittest.TestCase):
    def test_a_muscle_names_its_joints(self):
        for text, want in (
            ("Bad hamstring", ["hip", "knee"]),
            ("Tight quads", ["hip", "knee"]),
            ("Calf strain", ["ankle", "knee"]),
            ("Shin splints", ["ankle", "knee"]),
            ("Forearm pain", ["elbow", "wrist"]),
            ("Sore biceps", ["elbow", "shoulder"]),
            ("Triceps tendon", ["elbow", "shoulder"]),
            ("Glute strain", ["hip"]),
            ("Tight traps", ["upper_back"]),
            ("Lat strain", ["upper_back"]),
        ):
            self.assertEqual(parts(text), want, text)

    def test_the_other_words(self):
        for text, want in (
            ("Lumbar disc", ["lower_back"]),
            # round 28, review #5: a hernia is not the lower back
            ("Hernia repair", []),
            ("Weak core", ["lower_back"]),
            ("Sore abs", ["lower_back"]),
            ("Patella tendon", ["knee"]),
            ("Bad kneecap", ["knee"]),
            ("MCL tear", ["knee"]),
            ("Torn labrum", ["shoulder"]),
            ("Deltoid strain", ["shoulder"]),
        ):
            self.assertEqual(parts(text), want, text)

    def test_a_longer_phrase_wins(self):
        self.assertEqual(parts("Upper back is tight"), ["upper_back"])

    def test_a_word_inside_another_is_no_hit(self):
        self.assertEqual(parts("Latte drinker, no shinbone word"), [])


class SideTest(unittest.TestCase):
    def side(self, text):
        return {p["body_part"]: p["side"] for p in profile.limit_parts(text)}

    def test_each_phrase_keeps_its_side(self):
        self.assertEqual(self.side("left shoulder and right knee"), {"shoulder": "left", "knee": "right"})
        self.assertEqual(self.side("Right wrist, left hip"), {"wrist": "right", "hip": "left"})

    def test_one_side_for_the_whole_line(self):
        self.assertEqual(self.side("Pain on the left: shoulder"), {"shoulder": "left"})

    def test_a_side_in_another_phrase_of_the_line(self):
        self.assertEqual(self.side("Pain on the left, in the shoulder"), {"shoulder": "left"})

    def test_a_side_after_the_part(self):
        self.assertEqual(self.side("Knee hurts on the right"), {"knee": "right"})

    def test_both_sides_of_one_part(self):
        self.assertEqual(self.side("left and right knee"), {"knee": "both"})
        self.assertEqual(self.side("left knee, right knee"), {"knee": "both"})

    def test_no_side(self):
        self.assertEqual(self.side("Bad lower back"), {"lower_back": ""})


class MovesTest(unittest.TestCase):
    """C13: "No jumping." names no body part, and it is still a limit (M-21)."""

    @classmethod
    def setUpClass(cls):
        cls.home, cls.b = ready_home(limits="No jumping.", equipment={"plyo_box": True, "jump_rope": True})

    def test_the_move_is_read(self):
        self.assertEqual(profile.limit_moves("No jumping."), ["jump"])
        self.assertEqual(profile.limit_moves("Doctor says no running or overhead work"), ["overhead", "run"])
        self.assertEqual(profile.limit_moves("Bad knee"), [])

    def test_a_word_inside_another_is_no_move(self):
        self.assertEqual(profile.limit_moves("A trunk injury"), [])

    def test_the_brief_leaves_the_move_out(self):
        """Round 32: "No jumping" rules a box jump out, as "No deadlifts" does a deadlift."""
        rows = {e["id"]: e for e in self.b["exercises"]}
        self.assertNotIn("box_jump", rows)
        self.assertNotIn("jump_rope_steady", rows)
        self.assertEqual(rows["plank"]["loads_limit"], [])

    def test_it_is_refused_whatever_its_workaround(self):
        ex = exercise("box_jump", "Box jump", workaround="land softly to spare the knees")
        reasons = plan.check(valid_plan(self.b, sessions=one_day(ex)), self.b)
        self.assertTrue(any("Limits rule out jumping" in r for r in reasons), reasons)

    def test_the_setup_id_stays(self):
        """N-11: a key inside training_profile would raise "Your setup changed" on every plan."""
        self.assertNotIn("limit_moves", self.b["training_profile"])


class WorkaroundTest(unittest.TestCase):
    """M-25: a workaround says what it spares; what it says is the agent's (Q42, 5-review)."""

    @classmethod
    def setUpClass(cls):
        cls.home, cls.b = ready_home()

    def reasons(self, workaround):
        ex = exercise("barbell_bench_press", "Bench press", workaround=workaround)
        return [r for r in plan.check(valid_plan(self.b, sessions=one_day(ex)), self.b) if "workaround" in r]

    def test_nothing_needs_a_workaround(self):
        self.assertEqual(len(self.reasons("")), 1)

    def test_x_is_refused(self):
        self.assertTrue(any("must say what it spares" in r for r in self.reasons("x")))
        self.assertTrue(any("must say what it spares" in r for r in self.reasons("go carefully")))

    def test_the_part_passes(self):
        self.assertEqual(self.reasons("the floor keeps the left shoulder out of range"), [])

    def test_a_word_of_the_limits_line_passes(self):
        """5-review, C13: "overhead" for a shoulder limit, "left arm" for a left shoulder."""
        self.assertEqual(self.reasons("the press never goes overhead"), [])
        self.assertEqual(self.reasons("the left arm stays low"), [])

    def test_another_body_word_passes(self):
        """F06: a cue that names the joint it moves is a real workaround."""
        self.assertEqual(self.reasons("by the end of each set the elbows stay tucked"), [])

    def test_a_plain_word_of_the_limits_line_is_not_enough(self):
        self.assertFalse(profile.spares_a_limit("at the end of it", "Pain at the desk"))


class SavedSetupTest(unittest.TestCase):
    """M-31: a word the map learns reaches a setup saved before it."""

    def test_limit_parts_are_read_again_on_load(self):
        home = coach_home()
        out, code = profile_save(home, {**HOME_GYM, "limits": "Bad hamstring"})
        self.assertEqual(code, 0, out)
        path = os.path.join(home, "training-profile.json")
        saved = read(home, "training-profile.json")
        saved["limit_parts"] = []
        with open(path, "w", encoding="utf-8") as f:
            json.dump(saved, f)
        got = [p["body_part"] for p in profile.load(Store(home))["limit_parts"]]
        self.assertEqual(got, ["hip", "knee"])


class CheckedLineTest(unittest.TestCase):
    def test_a_move_read_or_not_is_never_claimed(self):
        """D375: "No jumping" and "Be gentle" are both the read-it-yourself line's, never the checked line's."""
        for limits in ("No jumping.", "Be gentle"):
            with self.subTest(limits=limits):
                words = read_yourself.person_words({"limits": limits})
                self.assertEqual(read_yourself.line(words), read_yourself.LEAD.format(limits.rstrip(".")))
        self.assertEqual(plan.checked_lines(), (plan.CHECKED_LINE, ""))


class SkillTest(unittest.TestCase):
    def test_the_skill_says_read_the_whole_line(self):
        with open(os.path.join(helpers.REPO, "agents", "skills", "vitruvian-coach", "SKILL.md"), encoding="utf-8") as f:
            skill = f.read()
        self.assertIn("read the whole `limits` line, not only `limit_parts`", skill)
        self.assertIn("a word of the line", skill)


class SetupChangedTest(unittest.TestCase):
    def test_a_saved_setup_whose_parts_change_says_so(self):
        """N-11: a word the map learns moves the setup's id, and "Your setup changed" is accurate."""
        home, b = ready_home(limits="Bad hamstring")
        spared = exercise(workaround="a short range spares the hamstring")
        out, code = check(home, valid_plan(b, sessions=one_day(spared)))
        self.assertEqual(code, 0, out)
        self.assertIsNone(helpers.run(home, "card")[0]["plan"]["setup_changed"])
        name = os.path.join("plans", "2026-10-30.json")
        accepted = read(home, name)
        accepted["setup_id"] = profile.setup_id({**b["training_profile"], "limit_parts": []})
        with open(os.path.join(home, name), "w", encoding="utf-8") as f:
            json.dump(accepted, f)
        self.assertEqual(helpers.run(home, "card")[0]["plan"]["setup_changed"]["text"], "Your setup changed")


if __name__ == "__main__":
    unittest.main()
