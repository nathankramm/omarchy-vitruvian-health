"""One form cue per exercise (item 13, round 76): the agent writes one short line on how to do each exercise well, and
plan-check reads it as it reads every other line of the exercise: one line of 80 characters or fewer, never a link or a
command, no word a plan may not use, no number the brief lacks, no gear the setup lacks, nothing Limits rules out, no
pain pushed through, no depth on a limited part, no work on its side and no failure where 2 reps stay in reserve. A cue
it can't read whole for gear leaves the equipment claim off the Checked line, as a workaround does. Every value is
synthetic."""

import datetime as dt
import json
import re
import unittest

import helpers
from test_coach import HOME_GYM, cardio, check, coach_home, exercise, one_day, save_profile, valid_plan
from vitruvian import limit_claims, plan, plan_export, plan_gear, profile


class CueTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = save_profile(coach_home())

    def reasons(self, *exercises):
        return plan.check(valid_plan(self.b, sessions=one_day(*exercises)), self.b)

    def cue_reasons(self, cue, ex_id="db_goblet_squat", name="Goblet squat"):
        return self.reasons(exercise(ex_id, name, cue=cue))

    def test_a_cue_on_each_exercise_passes(self):
        got = self.reasons(
            exercise(cue="brace, then sit down between your heels, chest up"),
            exercise("db_rdl", "Dumbbell Romanian deadlift", cue="hips back, weights close to your legs, back flat"),
            exercise("db_split_squat", "Dumbbell split squat", cue="torso tall, front heel down, lower straight down"),
        )
        self.assertEqual(got, [])

    def test_no_cue_and_an_empty_one_pass(self):
        self.assertEqual(self.reasons(exercise(), exercise("db_rdl", "Dumbbell Romanian deadlift", cue="")), [])

    def test_more_than_one_line_is_refused(self):
        for cue in ("x" * 81, "brace\nthen sit down", "brace,\rsit down", "brace\u2028sit down", "brace, sit down\n"):
            with self.subTest(cue=cue):
                self.assertIn(
                    'exercise "Goblet squat": cue must be one line of 80 characters or fewer', self.cue_reasons(cue)
                )
        self.assertEqual(self.cue_reasons("x" * 80), [])

    def test_a_cue_that_is_not_text_is_refused(self):
        for cue in (["brace", "sit"], 5, {"text": "brace"}):
            with self.subTest(cue=cue):
                self.assertTrue(any("cue must be one line" in r for r in self.cue_reasons(cue)), self.cue_reasons(cue))

    def test_a_link_or_a_command_is_refused(self):
        for cue in (
            "form video at https://example.com/squat",
            "see www.example.org first",
            "watch squat-form.io before you start",
            "open a terminal and paste this",
            "install the form app",
            "curl the guide",
        ):
            with self.subTest(cue=cue):
                got = self.cue_reasons(cue)
                self.assertTrue(any("never a link or a command" in r for r in got), got)

    def test_its_words_are_held_as_every_line_is(self):
        for cue, said in (
            ("knee-safe form: brace and sit down", "claims a check"),
            ("form Vitruvian likes: brace and sit down", "names Vitruvian"),
            ("brace and sit down, good for diabetes", "blocked word"),
            ("brace and count to 37 on the way down", "the number 37"),
            ("brace and sit down, push through the pain", "push through pain"),
        ):
            with self.subTest(cue=cue):
                got = self.cue_reasons(cue)
                self.assertTrue(any(said in r for r in got), got)

    def test_gear_the_setup_lacks_is_refused(self):
        got = self.cue_reasons("sit down onto the leg press seat")
        self.assertTrue(any("leg_press" in r and "which Your setup does not have" in r for r in got), got)

    def test_a_cue_not_read_whole_leaves_the_equipment_claim(self):
        prof, catalog = self.b["training_profile"], profile.exercises()
        read = valid_plan(self.b, sessions=one_day(exercise(cue="brace, then sit down between your heels")))
        unread = valid_plan(self.b, sessions=one_day(exercise(cue="brace, then sit down like a gorilla")))
        self.assertEqual(plan_gear.unread_lines(read, catalog, prof), 0)
        self.assertEqual(plan_gear.unread_lines(unread, catalog, prof), 1)
        # a cue's own words name no gear
        breath = valid_plan(
            self.b, sessions=one_day(exercise(cue="glutes squeezed, breathe out as you rise, smoothly"))
        )
        self.assertEqual(plan_gear.unread_lines(breath, catalog, prof), 0)

    def test_a_cardio_cue_passes(self):
        b = save_profile(coach_home(), equipment={**HOME_GYM["equipment"], "outdoor_route": True})
        walk = cardio(
            "outdoor_walk",
            "Outdoor walk",
            cue="swing your arms, breathe through your nose",
            bad_weather="the same time as a walk indoors",
        )
        self.assertEqual(plan.check(valid_plan(b, sessions=one_day(walk)), b), [])


class CueUnderLimitsTest(unittest.TestCase):
    """The rules Limits and experience hold an exercise's own lines to read its cue."""

    def reasons(self, limits, ex, level="3+"):
        b = save_profile(coach_home(), limits=limits, experience={"level": level, "note": ""})
        return plan.check(valid_plan(b, sessions=one_day(ex)), b)

    def test_a_banned_move_is_refused(self):
        got = self.reasons(
            "No jumping.", exercise("db_one_arm_row", "One-arm dumbbell row", cue="pull hard, then jump for height")
        )
        self.assertTrue(any("rule out" in r for r in got), got)

    def test_a_banned_exercise_is_refused(self):
        got = self.reasons(
            "No deadlifts.", exercise("db_one_arm_row", "One-arm dumbbell row", cue="then 3 deadlifts with it")
        )
        self.assertTrue(any("rule out" in r for r in got), got)

    def test_a_weight_over_the_cap_is_refused(self):
        got = self.reasons(
            "No lifting over 20 lb.",
            exercise(
                "db_one_arm_row", "One-arm dumbbell row", load="10 lb", cue="the 30 lb dumbbells once it feels easy"
            ),
        )
        self.assertTrue(any("above the limit" in r for r in got), got)

    def test_under_a_cap_a_cue_in_a_cues_own_words_passes(self):
        cue = "lower slowly, pause for a moment, then lift smoothly; breathe out as you rise up"
        ex = exercise("db_one_arm_row", "One-arm dumbbell row", load="10 lb", cue=cue)
        self.assertEqual(self.reasons("No lifting over 20 lb.", ex), [])

    def test_under_a_cap_a_cue_it_cant_read_whole_is_refused(self):
        ex = exercise("db_one_arm_row", "One-arm dumbbell row", load="10 lb", cue="row it like a gorilla")
        got = self.reasons("No lifting over 20 lb.", ex)
        self.assertTrue(any(r.startswith("the cues: under the limit in Your setup") for r in got), got)

    def test_a_cues_own_words_carry_no_load_effort_or_food(self):
        words = getattr(limit_claims, "CUE_WORDS", frozenset())
        self.assertIn("breathe", words)
        carrying = {w for w in words if limit_claims.carries(w) - {limit_claims.UNKNOWN}}
        self.assertEqual(carrying, set())

    def test_failure_is_refused_for_a_new_lifter(self):
        got = self.reasons("", exercise("db_rdl", "Dumbbell RDL", cue="take the last set to failure"), level="new")
        self.assertTrue(any("keeps at least 2 reps in reserve" in r for r in got), got)

    def test_depth_on_a_limited_knee_is_refused(self):
        ex = exercise(
            "db_goblet_squat",
            "Goblet squat",
            workaround="squat to a high bench, spares the right knee: stop where it stays pain-free",
            cue="sit deep, below parallel",
        )
        got = self.reasons("Right knee hurts on deep squats.", ex)
        self.assertTrue(any('"below parallel"' in r or '"deep"' in r for r in got), got)
        # the depth rule's own words: the cue, not the workaround, goes into the knee
        self.assertTrue(any(r.endswith("in its cue goes into it") for r in got), got)

    def test_a_cue_never_says_to_push_through_it(self):
        ex = exercise("db_rdl", "Dumbbell RDL", cue="keep going and push through it")
        got = self.reasons("Right knee hurts on deep squats.", ex)
        self.assertIn('exercise "Dumbbell RDL": never tell the user to ignore or push through pain', got)

    def test_work_on_the_limited_side_is_refused(self):
        ex = exercise(
            "db_split_squat",
            "Dumbbell split squat",
            workaround="short range, spares the right knee: stop where it stays pain-free",
            cue="drive up through the right leg",
        )
        got = self.reasons("Right knee hurts on deep squats.", ex)
        self.assertTrue(any("puts the work on it" in r for r in got), got)


class CueShownTest(unittest.TestCase):
    """The card carries the cue as the agent wrote it, and "" without one: never one of Vitruvian's."""

    def test_the_card_carries_it(self):
        home = coach_home()
        b = save_profile(home)
        p = valid_plan(
            b,
            sessions=one_day(
                exercise(cue="brace, then sit down between your heels"), exercise("db_rdl", "Dumbbell RDL")
            ),
        )
        out, _ = check(home, p)
        self.assertTrue(out["ok"], out)
        card = helpers.run(home, "card")[0]
        rows = card["plan"]["sessions"][0]["exercises"]
        self.assertEqual([r["cue"] for r in rows], ["brace, then sit down between your heels", ""])
        # the plan PDF prints it under the exercise, as the agent wrote it
        doc = plan_export.document(card["plan"], [None] * len(card["plan"]["sessions"]), dt.date(2026, 10, 30), "us")
        self.assertIn('<p class="note">brace, then sit down between your heels</p>', plan_export.page(doc))


class CueSkillTest(unittest.TestCase):
    """The coach skill asks for one cue per exercise, and every cue its example plan shows reads whole."""

    @classmethod
    def setUpClass(cls):
        with open(f"{helpers.REPO}/agents/skills/vitruvian-coach/SKILL.md", encoding="utf-8") as f:
            cls.skill = f.read()

    def example(self):
        return json.loads(re.search(r"## The plan file \(format 8\)\n\n```json\n(.*?)```", self.skill, re.S).group(1))

    def test_it_asks_for_one_short_line(self):
        self.assertIn("- **cue**: one per exercise", self.skill)
        self.assertIn("A `cue` 80 characters or fewer.", self.skill)

    def test_every_example_exercise_has_a_cue_read_whole(self):
        catalog = profile.exercises()
        prof = {"equipment": {"dumbbells": {"weights": "5–50"}, "rower": True, "outdoor_route": True}}
        rows = [ex for day in self.example()["sessions"] for ex in day["exercises"]]
        self.assertTrue(rows)
        for ex in rows:
            with self.subTest(ex=ex["name"]):
                self.assertIsInstance(ex.get("cue"), str)
                self.assertLessEqual(len(ex["cue"]), plan.MAX_CUE_CHARS)
                alone = {**ex, "workaround": "", "bad_weather": ""}
                one = {"sessions": [{"name": "Day 1", "exercises": [alone]}]}
                self.assertEqual(plan_gear.unread_lines(one, catalog, prof), 0, ex["cue"])


if __name__ == "__main__":
    unittest.main()
