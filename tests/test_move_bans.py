"""A move Limits rules out is a ban (round 32). Under "No jumping" a box jump with a workaround passed with "limits ✓",
and under "Doctor said nothing overhead" a shoulder press did: no workaround makes a ruled-out move fit, as none makes
a deadlift fit "No deadlifts". A move Limits only names ("Left shoulder hurts pressing overhead") still asks for a
workaround."""

import unittest

from test_coach import coach_home, exercise, one_day, save_profile, valid_plan
from vitruvian import limit_rules, plan, profile

GYM = {
    "where": {"kind": "gym", "place": ""},
    "equipment": {k: True for k in profile.commercial_gym()}
    | {k: True for k in ("kettlebells", "plyo_box", "battle_ropes", "ski_erg", "pool", "medicine_ball", "jump_rope")},
}


def brief_for(limits):
    return save_profile(coach_home(), limits=limits, **GYM)


def reasons(b, *exercises):
    return plan.check(valid_plan(b, sessions=one_day(*exercises)), b)


def ruled_out(got, move):
    return any(f"Limits rule out {move}: choose a different exercise" in r for r in got)


class ReadTest(unittest.TestCase):
    def test_each_ban_word_rules_out_the_move(self):
        for text, moves in (
            ("No jumping", ["jump"]),
            ("Nothing overhead", ["overhead"]),
            ("Doctor said nothing overhead", ["overhead"]),
            ("Avoid any overhead work", ["overhead"]),
            ("No pressing overhead", ["overhead"]),
            ("Can't run", ["run"]),
            ("No running, jumping or deadlifts", ["run", "jump"]),
            ("Doctor says no running or overhead work", ["run", "overhead"]),
        ):
            with self.subTest(text=text):
                self.assertEqual(limit_rules.move_bans(text), moves)

    def test_a_move_only_named_is_no_ban(self):
        for text in ("Left shoulder hurts pressing overhead", "No pain when running", "nothing over 15 lb overhead"):
            with self.subTest(text=text):
                self.assertEqual(limit_rules.move_bans(text), [])


class RefusedTest(unittest.TestCase):
    def test_a_box_jump_with_a_workaround_is_refused_under_no_jumping(self):
        b = brief_for("No jumping")
        ex = exercise("box_jump", "Box jump", workaround="land softly to spare the knees")
        self.assertTrue(ruled_out(reasons(b, ex), "jumping"))

    def test_a_shoulder_press_with_a_workaround_is_refused_under_nothing_overhead(self):
        b = brief_for("Doctor said nothing overhead")
        ex = exercise("db_shoulder_press", "Dumbbell shoulder press", workaround="the shoulder stays below the ear")
        self.assertTrue(ruled_out(reasons(b, ex), "overhead"))

    def test_the_plans_own_name_is_read_too(self):
        b = brief_for("No jumping")
        got = reasons(b, exercise("bodyweight_squat", "Jump squat", workaround="soft landings spare the knees"))
        self.assertTrue(ruled_out(got, "jumping"))

    def test_the_brief_leaves_the_move_out(self):
        b = brief_for("No jumping")
        self.assertNotIn("box_jump", {e["id"] for e in b["exercises"]})

    def test_a_named_move_still_needs_only_a_workaround(self):
        b = brief_for("Left shoulder hurts pressing overhead")
        ex = exercise("db_shoulder_press", "Dumbbell shoulder press", workaround="a neutral grip spares the shoulder")
        got = reasons(b, ex)
        self.assertFalse(ruled_out(got, "overhead"), got)
        self.assertIn("db_shoulder_press", {e["id"] for e in b["exercises"]})


class ByIdTest(unittest.TestCase):
    """A move is the catalog id's, not its name's words (round 33, H3): under "Nothing overhead" battle rope slams, a
    ski erg and a swim passed with "limits ✓", and the README says a ruled-out move "rules out every exercise that
    does it"."""

    CASES = (
        ("Doctor said nothing overhead", "overhead", ("battle_rope_slams", "ski_erg", "swim", "db_triceps_extension")),
        ("No jumping", "jumping", ("jump_rope_steady", "jump_rope_intervals")),
        ("No running", "running", ("outdoor_intervals",)),
    )

    def test_the_brief_leaves_each_out(self):
        for limits, _, ids in self.CASES:
            b = brief_for(limits)
            for ex_id in ids:
                with self.subTest(limits=limits, ex_id=ex_id):
                    self.assertNotIn(ex_id, {e["id"] for e in b["exercises"]})

    def test_each_is_refused_whatever_its_name(self):
        catalog = profile.exercises()
        for limits, move, ids in self.CASES:
            b = brief_for(limits)
            for ex_id in ids:
                entry = catalog[ex_id]
                if entry["kind"] == "cardio":
                    ex = {"id": ex_id, "name": "Conditioning", "minutes": 10, "effort": "easy"}
                    ex |= {"workaround": "", "bad_weather": ""}
                else:
                    ex = exercise(ex_id, "Accessory work")
                with self.subTest(limits=limits, ex_id=ex_id):
                    self.assertTrue(ruled_out(reasons(b, ex), move), reasons(b, ex))

    def test_a_cap_on_overhead_holds_them_too(self):
        b = brief_for("nothing over 15 lb overhead")
        ex = exercise("db_triceps_extension", "Triceps extension", load="30 lb")
        got = reasons(b, ex)
        self.assertTrue(any("above the limit in Your setup" in r or "over the" in r for r in got), got)

    def test_every_catalog_move_is_one_limits_can_rule_out(self):
        for ex_id, entry in profile.exercises().items():
            with self.subTest(ex_id=ex_id):
                self.assertLessEqual(set(entry["moves"]), {"overhead", "jump", "run"})


if __name__ == "__main__":
    unittest.main()
