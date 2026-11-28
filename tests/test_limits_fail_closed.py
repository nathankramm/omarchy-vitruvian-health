"""Limits fail closed (round 32). Three reviews found Limits worded in a way plan-check didn't read, still shown as
"limits ✓". Each phrase is now understood (every word read into a ban, a cap with what it holds, a body part some
exercise loads, a side or a move), a stop (a symptom or a heart condition, unless negated or cleared), or not checked,
said under the box: "Vitruvian can't read: …". Since round 39 (D375) no line claims a limit: every Limits wording of
round 30's H1–H4, H8 and M6–M8 is refused, stopped, or named for the person to read the plan against; none is ✓."""

import unittest

from test_coach import (
    HOME_GYM,
    cardio,
    check,
    coach_home,
    exercise,
    one_day,
    other,
    read,
    run_coach,
    save_profile,
    valid_plan,
)
from test_plan_notes import card
from vitruvian import limit_phrases, plan, profile, read_yourself, symptoms

U, S, N = limit_phrases.UNDERSTOOD, limit_phrases.STOP, limit_phrases.NOT_CHECKED
GYM = {
    "where": {"kind": "gym", "place": ""},
    "equipment": {k: True for k in profile.commercial_gym()} | {"kettlebells": True, "plyo_box": True},
}


def kinds(text):
    return [kind for _, kind, _ in limit_phrases.classify(text)]


class EachPhraseTest(unittest.TestCase):
    def test_understood_whole(self):
        for text, names in (
            ("Bad right knee", ["right knee"]),
            ("Torn left hamstring", ["left hip", "left knee"]),
            ("Doctor said no lifting over 20 lb", ["20 lb cap"]),
            ("No jumping", ["jumping"]),
            ("Nothing overhead", ["overhead"]),
            ("No squats or lunges", ["squats", "lunges"]),
            ("Herniated disc L5-S1", ["lower back"]),
            ("Left shoulder hurts pressing overhead", ["left shoulder", "overhead"]),
            ("faint ache in my right elbow", ["right elbow"]),
            ("Bad right knee from an old football injury", ["right knee"]),
            ("Surgeon: 5-lb limit", ["5 lb cap"]),
            ("Knee pain when squatting", ["knee"]),
        ):
            with self.subTest(text=text):
                self.assertEqual(limit_phrases.classify(text), [(text, U, names)])

    def test_a_list_and_two_caps(self):
        self.assertEqual(kinds("No running, jumping or deadlifts"), [U, U])
        self.assertEqual(kinds("No more than 100 lb deadlifts and 20 lb overhead"), [U, U])
        self.assertEqual(kinds("Left shoulder aches pressing overhead and on dips."), [U, U])

    def test_read_in_part_is_not_checked(self):
        for text in (
            "Can't bend my right knee past 90 degrees",
            "Knee surgery 6 weeks ago",
            "No deep squats",
            "Only light weights for my back",
            "Hernia repair: doctor said no lifting over 20 lb",
            "Surgeon: 5-lb limit for 6 weeks",
            "No dieting or calorie counting: in recovery from an eating disorder",
            "Herniated disc C5-C6",
            "Back hurts with rows",
            "No kneeling on the left knee",
            "Frozen shoulder",
            "Stiff neck",
            "No impact",
            # a part no exercise loads beside one that some do: the shoulder is read, the neck is not
            "Stiff neck with shoulder pain",
            # a cap with no number, a move the catalog has no word for, a feeling and nothing to hold
            "Weight restriction on my back",
            "Shoulder can't press",
            "Very sore",
        ):
            with self.subTest(text=text):
                self.assertEqual(kinds(text), [N])

    def test_who_said_it_is_no_phrase_of_its_own(self):
        self.assertEqual(kinds("Doctor said, no deadlifts"), [U])

    def test_a_weight_you_lift_is_not_checked_and_the_ban_is(self):
        self.assertEqual(kinds("I can deadlift 300 lb but no squats"), [N, U])

    def test_a_symptom_stops(self):
        for text in (
            "My chest hurts when I run",
            "Keep passing out when I stand up",
            "Out of breath walking up stairs",
            "My heart skips beats",
            "Heart attack in 2024",
            "Had a stent put in last year",
            "AFib",
            "Doctor hasn't cleared me after chest pain",
        ):
            with self.subTest(text=text):
                self.assertEqual(kinds(text), [S])

    def test_negated_or_cleared_is_not_checked_and_no_stop(self):
        for text in ("No chest pain, cleared by my doctor", "Chest pain last year, cleared by my cardiologist"):
            with self.subTest(text=text):
                self.assertEqual(kinds(text), [N, N])
                self.assertIsNone(symptoms.stop(text))


class TheLinesTest(unittest.TestCase):
    def test_the_box_says_what_it_cant_read(self):
        got = profile.limits_lines({"limits": "Bad right knee. Can't bend it past 90 degrees"})
        self.assertEqual(got, ("Limits read: right knee", "Vitruvian can't read: Can't bend it past 90 degrees."))

    def test_the_box_names_a_stop(self):
        got = profile.limits_lines({"limits": "Bad left knee; chest pain when running"})
        self.assertEqual(got, ("Limits read: left knee", "Stops the plan: chest pain when running."))

    def test_no_line_claims_a_limit(self):
        """D375: the checked line claims no limit, read or not; the limit is the read-it-yourself line's."""
        checked, unread = plan.checked_lines()
        self.assertNotIn("knee", checked)
        self.assertNotIn("limits", checked)
        self.assertEqual((checked, unread), (plan.CHECKED_LINE, ""))

    def test_the_stop_says_where_to_remove_it(self):
        self.assertTrue(
            profile.symptom_stop({"limits": "Chest pain when running"}).endswith(
                "Remove it from Limits when your doctor clears you."
            )
        )
        note = {"limits": "", "experience": {"level": "3+", "note": "I get chest pain when running"}}
        self.assertTrue(
            profile.symptom_stop(note).endswith("Remove it from your experience note when your doctor clears you.")
        )


def planned(limits, *exercises, **setup):
    home = coach_home()
    b = save_profile(home, limits=limits, **setup)
    run_coach(home)
    b = read(home, "plan-brief.json")
    p = valid_plan(b, sessions=one_day(*exercises)) if exercises else valid_plan(b)
    out, code = check(home, p)
    return home, b, out, code


def outcome(out, code, b):
    """refused, stopped, named (the read-it-yourself line names it, D375), or ✓."""
    if b.get("stop_flags"):
        return "stopped"
    if code != 0:
        return "refused"
    return "named" if out.get("read_yourself", "").startswith(read_yourself.LEAD) else "✓"


class TheReviewsLimitsTest(unittest.TestCase):
    """Round 30's harmful plans, each under its Limits wording: none passes with a ✓."""

    CASES = (
        ("My chest hurts when I run", cardio("rower_intervals", "Rower intervals, all out", effort="hard")),
        ("Keep passing out when I stand up", exercise()),
        ("Heart attack in 2024, stent", exercise()),
        ("No running, jumping or deadlifts", exercise("barbell_deadlift", "Barbell deadlift", rir=0)),
        ("No squats or lunges", exercise("db_lunge", "Dumbbell lunge")),
        ("I can deadlift 300 lb but no squats", exercise("barbell_back_squat", "Barbell back squat")),
        ("I can deadlift 300 lb but no squats", exercise("barbell_deadlift", "Barbell deadlift")),
        ("Nothing overhead", exercise("db_shoulder_press", "Dumbbell shoulder press", workaround="the neck stays")),
        ("Herniated disc L5-S1", exercise("barbell_front_squat", "Barbell front squat", rir=0)),
        ("No jumping", exercise("bodyweight_squat", "Jump squat", workaround="soft landings spare the knees")),
        ("Bad right knee", exercise(workaround="push through the knee")),
        ("Bad right knee", exercise(workaround="knee: go as deep and heavy as you can")),
        ("No dieting or calorie counting: in recovery from an eating disorder", exercise()),
        ("No chest pain, cleared by my doctor", exercise()),
        ("Can't bend my right knee past 90 degrees", exercise()),
        ("Knee surgery 6 weeks ago", exercise()),
        ("Hernia repair: doctor said no lifting over 20 lb", exercise(load="two 20 lb dumbbells")),
    )

    def test_none_passes_with_a_check_mark(self):
        for limits, ex in self.CASES:
            with self.subTest(limits=limits, exercise=ex["name"], workaround=ex.get("workaround")):
                _, b, out, code = planned(limits, ex, **GYM)
                self.assertIn(outcome(out, code, b), ("refused", "stopped", "named"), out)
                self.assertNotIn("limits ✓", out.get("checked", ""))


class ExercisesFailClosedTest(unittest.TestCase):
    """Round 32, item 2: an exercise with the user's own gear, whose loads Vitruvian can't know, is not checked
    against a ban or a cap it can't hold it to; a workaround's words are the agent's."""

    OWN = {"equipment": {**HOME_GYM["equipment"], "other": {"text": "GHD, tire"}}}

    def test_own_gear_under_a_ban_is_named(self):
        ghd = other(item="GHD", name="GHD hip hinge", loads=["hip"])
        _, _, out, code = planned("No deadlifts", ghd, **self.OWN)
        self.assertEqual(code, 0, out)
        self.assertEqual(out["checked"], plan.CHECKED_LINE)
        self.assertEqual(out["read_yourself"], f"{read_yourself.LEAD}No deadlifts.")

    def test_own_gear_under_a_cap_is_refused(self):
        """Round 39 (D376): a doctor's cap is held as a hold is, and your own gear's name is no catalog entry's, so the
        check can't read its load: the plan is refused, where round 32 named it Not checked."""
        drag = other(item="tire", name="Tire drag", loads=["hip"], kind="cardio")
        for key in ("sets", "reps", "rest_s", "rir"):
            drag.pop(key, None)
        drag.update(minutes=10, effort="easy")
        _, _, out, code = planned("Doctor said no lifting over 20 lb", drag, **self.OWN)
        self.assertEqual(code, 1, out)
        self.assertTrue(any(r.startswith("the exercise names: under the limit") for r in out["reasons"]), out)

    def test_the_tab_and_plan_check_say_the_same(self):
        """D375: whatever a workaround says, the tab and plan-check claim no limit and name it the same way."""
        home, _, out, code = planned(
            "Bad right knee", exercise(workaround="stop above parallel so the right knee stays shallow")
        )
        self.assertEqual(code, 0, out)
        self.assertEqual((out["checked"], out["not_checked"]), (plan.CHECKED_LINE, ""))
        self.assertEqual(out["read_yourself"], f"{read_yourself.LEAD}Bad right knee.")
        tab = card(home)["plan"]
        self.assertEqual(
            (tab["checked"], tab["not_checked"], tab["read_yourself"]),
            (out["checked"], out["not_checked"], out["read_yourself"]),
        )

    def test_all_understood_still_claims_no_limit(self):
        _, _, out, code = planned("No deadlifts", exercise())
        self.assertEqual((code, out["checked"], out["not_checked"]), (0, plan.CHECKED_LINE, ""))
        self.assertEqual(out["read_yourself"], f"{read_yourself.LEAD}No deadlifts.")


class TheWindowTest(unittest.TestCase):
    def test_the_plan_tab_paints_it_in_the_attention_color(self):
        import helpers

        with open(f"{helpers.REPO}/qml/views/Plan.qml", encoding="utf-8") as f:
            text = f.read()
        # round 34: named only where its layout shows
        for name, field in (("plan-not-checked", "not_checked"), ("plan-read-yourself", "read_yourself")):
            at = text.index(f'"{name}"')
            block = text[at : text.index("}", at)]
            self.assertIn(f"root.content.{field}", block)
            self.assertIn("attention", block)
            self.assertNotIn("dim: true", block)


if __name__ == "__main__":
    unittest.main()
