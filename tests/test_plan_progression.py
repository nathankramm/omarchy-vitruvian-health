"""What changes next time (D190, superseding D180's one line): one line per kind of exercise the plan
holds, each naming its step's size, and a load step that fits the setup's heaviest weight. The check
proves that much and never which step; Vitruvian's own part is the definition in Definitions."""

import json
import os
import unittest

import helpers
import scenarios
from test_coach import (
    HOME_GYM,
    PROGRESSION,
    cardio,
    check,
    coach_home,
    exercise,
    one_day,
    read,
    run_coach,
    save_profile,
    text_of,
    valid_plan,
)
from vitruvian import plan, plan_progression, plan_recheck, profile

CATALOG = profile.exercises()
LIFT = exercise()  # a dumbbell goblet squat
PLANK = {"id": "plank", "name": "Plank", "sets": 3, "seconds": 30, "rest_s": 60, "left_s": 10}
PLANK |= {"workaround": "on the forearms: spares the left shoulder", "bad_weather": ""}
ROW = cardio("rower_steady", "Easy row")
PULL_UP = exercise("pull_up", "Pull-ups", workaround="palms facing: spares the left shoulder")
BARBELL = exercise("barbell_back_squat", "Back squat")
GYM = {**HOME_GYM, "where": {"kind": "gym", "place": "Copperline Fitness, Wren Harbor, ME"}}
GYM |= {"equipment": {k: True for k in profile.commercial_gym()}, "limits": ""}


# the home gym with a rower and a pull-up bar, so one plan can hold every kind
EQUIPMENT = {**HOME_GYM["equipment"], "rower": True, "pullup_bar": True}


def ready():
    home = coach_home()
    run_coach(home)
    return home, save_profile(home, equipment=EQUIPMENT)


def kinds(ex):
    return plan_progression.kinds_of(ex, CATALOG)


class KindTest(unittest.TestCase):
    """The engine reads each exercise's kind from the catalog and its dose; the agent declares none."""

    def test_a_lift_on_weights_is_a_lift(self):
        for ex in (LIFT, BARBELL, exercise("band_row", "Band row"), exercise("cable_row", "Seated cable row")):
            self.assertEqual(kinds(ex), {"lifts"}, ex["id"])

    def test_a_lift_on_the_body_alone_is_bodyweight(self):
        for ex in (PULL_UP, exercise("dead_bug", "Dead bug"), exercise("push_up", "Push-up")):
            self.assertEqual(kinds(ex), {"bodyweight"}, ex["id"])

    def test_an_inverted_row_hangs_under_the_rack_and_is_bodyweight(self):
        self.assertEqual(kinds(exercise("inverted_row", "Inverted row")), {"bodyweight"})

    def test_a_stated_load_makes_a_bodyweight_move_a_lift(self):
        self.assertEqual(kinds({**PULL_UP, "load": "a 10 lb dumbbell between the feet"}), {"lifts"})

    def test_holds_and_cardio(self):
        self.assertEqual(kinds(PLANK), {"holds"})
        self.assertEqual(kinds({**PLANK, "id": "db_farmer_carry", "name": "Farmer carry"}), {"holds"})
        self.assertEqual(kinds(ROW), {"cardio"})

    def test_an_other_lift_takes_either_line(self):
        other = {**LIFT, "id": "other", "item": "landmine", "kind": "lift", "loads": ["shoulder"]}
        self.assertEqual(kinds(other), {"lifts", "bodyweight"})

    def test_an_unknown_exercise_has_no_kind(self):
        for ex in ({**LIFT, "id": "no_such"}, {**LIFT, "id": ["a"]}, {**LIFT, "id": "other", "kind": "x"}):
            self.assertEqual(kinds(ex), set())


class ShapeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, cls.b = ready()

    def reasons(self, **over):
        return plan.check(valid_plan(self.b, **over), self.b)

    def test_a_plan_with_a_line_for_each_kind_passes(self):
        self.assertEqual(self.reasons(), [])

    def test_a_plan_with_exercises_and_no_lines_is_refused(self):
        p = valid_plan(self.b)
        del p["progression"]
        self.assertTrue(any(r.startswith("progression must be an object") for r in plan.check(p, self.b)))

    def test_a_format_7_line_or_the_wrong_type_is_refused_without_a_crash(self):
        for raw in ("When every set reaches the top, add 1 rep.", "", 3, ["add 1 rep"], {}, True, None):
            self.assertTrue(any(r.startswith("progression must be") for r in self.reasons(progression=raw)), raw)

    def test_a_key_that_is_no_kind_is_refused(self):
        reasons = self.reasons(progression={**PROGRESSION_FOR_LIFT, "stretches": "Add 5 s."})
        self.assertIn('progression: "stretches" is not a kind: use lifts, bodyweight, holds or cardio', reasons)

    def test_each_line_one_line_of_220_characters_or_fewer(self):
        """D193: 220 characters each, at most four; round 17's judge rated depth up and no plan too much."""
        head = "Add 1 rep. "
        self.assertEqual(self.reasons(progression={"lifts": head + "x" * (220 - len(head))}), [])
        for line in (head + "x" * (221 - len(head)), "Add 1 rep.\nThen add a set.", "   ", 5):
            reasons = self.reasons(progression={"lifts": line})
            self.assertIn("progression Lifts: must be one line of 220 characters or fewer", reasons, line)


PROGRESSION_FOR_LIFT = {"lifts": PROGRESSION["lifts"]}


class CoverageTest(unittest.TestCase):
    """Every exercise has its kind's line, and no line speaks for a kind the plan doesn't hold."""

    @classmethod
    def setUpClass(cls):
        cls.home, cls.b = ready()

    def reasons(self, exercises, lines):
        return plan.check(valid_plan(self.b, sessions=one_day(*exercises), progression=lines), self.b)

    def test_a_kind_left_out_is_named_with_its_exercises(self):
        reasons = self.reasons([LIFT, PLANK], PROGRESSION_FOR_LIFT)
        self.assertIn("progression has no Holds line: say what changes next time for Plank", reasons)

    def test_every_kind_left_out_is_named(self):
        reasons = self.reasons([LIFT, PULL_UP, PLANK, ROW], {})
        self.assertTrue(any(r.startswith("progression must be an object") for r in reasons), reasons)
        reasons = self.reasons([LIFT, PULL_UP, PLANK, ROW], {"cardio": PROGRESSION["cardio"]})
        for label, name in (("Lifts", "Goblet squat"), ("Bodyweight", "Pull-ups"), ("Holds", "Plank")):
            self.assertIn(f"progression has no {label} line: say what changes next time for {name}", reasons)

    def test_all_four_kinds_pass(self):
        self.assertEqual(self.reasons([LIFT, PULL_UP, PLANK, ROW], dict(PROGRESSION)), [])

    def test_a_line_for_a_kind_the_plan_lacks_is_refused(self):
        reasons = self.reasons([LIFT], {**PROGRESSION_FOR_LIFT, "holds": PROGRESSION["holds"]})
        self.assertIn("progression Holds: this plan has no timed hold: leave that line out", reasons)

    def test_an_other_lift_is_covered_by_either_line(self):
        other = {**LIFT, "id": "other", "item": "landmine", "kind": "lift", "loads": ["hip"], "name": "Landmine squat"}
        # under Limits an item of the user's own says what it spares (round 28, review #15)
        other["workaround"] = "the bar held low at the chest spares the shoulder"
        b = save_profile(self.home, equipment={**EQUIPMENT, "other": {"text": "landmine"}})
        for line in ({"lifts": PROGRESSION["lifts"]}, {"bodyweight": PROGRESSION["bodyweight"]}):
            p = valid_plan(b, sessions=one_day(other), progression=line)
            self.assertEqual(plan.check(p, b), [], line)
        save_profile(self.home, equipment=EQUIPMENT)


class StepTest(unittest.TestCase):
    """Each line names its step, a number with its unit or the next dumbbell, plate or pin;
    "go heavier" alone fails. Which step it names is never checked."""

    @classmethod
    def setUpClass(cls):
        cls.home, cls.b = ready()

    def reasons(self, line, exercises=(BARBELL,), kind="lifts"):
        return plan.check(valid_plan(self.b, sessions=one_day(*exercises), progression={kind: line}), self.b)

    def test_a_step_with_no_size_is_refused(self):
        for line in ("Go heavier.", "Add weight when it gets easy.", "When 3 sets of 8 feel easy, progress."):
            reasons = self.reasons(line)
            self.assertTrue(any("name the step and its size" in r for r in reasons), (line, reasons))

    def test_a_sized_step_passes(self):
        for line in (
            "Add 5 lb when every set hits the top of the range.",
            "Add 1 rep a set, then 5 lb at 12.",
            "+2.5 kg once 3 sets of 12 feel easy.",
            "Go up 10 lb on the bar.",
            "Take the next plate when every set is easy.",
            "Move the pin to the next setting when it gets easy.",
            "Add a rep to each set.",
            "Add an extra set at the top of the range.",
            "Lengthen each set by 1 rep when it is easy.",
        ):
            self.assertEqual(self.reasons(line), [], line)

    def test_a_hold_or_cardio_step_passes(self):
        self.assertEqual(self.reasons("Hold 5 s longer when the last set is steady.", [PLANK], "holds"), [])
        self.assertEqual(self.reasons("Add 2 min when the talk test stays easy.", [ROW], "cardio"), [])
        self.assertEqual(self.reasons("Extend each hold by 5 s when it is steady.", [PLANK], "holds"), [])
        self.assertEqual(self.reasons("Add 1 interval when the last one feels easy.", [ROW], "cardio"), [])

    def test_each_line_answers_for_itself(self):
        lines = {"lifts": "Add 5 lb at the top of the range.", "holds": "Hold longer when it is easy."}
        p = valid_plan(self.b, sessions=one_day(BARBELL, PLANK), progression=lines)
        reasons = plan.check(p, self.b)
        self.assertTrue(any(r.startswith("progression Holds: name the step") for r in reasons), reasons)
        self.assertFalse(any(r.startswith("progression Lifts: name the step") for r in reasons), reasons)


class HomeCeilingTest(unittest.TestCase):
    """At home a load step stops at the heaviest weight Your setup lists (dumbbells 5–50 lb), and the
    line says what happens there."""

    @classmethod
    def setUpClass(cls):
        cls.home, cls.b = ready()

    def reasons(self, line, exercises=(LIFT,)):
        return plan.check(valid_plan(self.b, sessions=one_day(*exercises), progression={"lifts": line}), self.b)

    def test_a_load_step_that_never_says_what_happens_at_the_top_is_refused(self):
        for line in ("Add 5 lb when every set hits the top.", "Take the next dumbbell when every set is easy."):
            self.assertIn(
                "progression Lifts: say what happens at the heaviest weight Your setup lists (50 lb)",
                self.reasons(line),
                line,
            )

    def test_the_top_by_number_or_by_word_passes(self):
        for line in (
            "Add 5 lb at the top of the range; at 50 lb, add a rep instead.",
            "Take the next dumbbell at the top of the range; at your heaviest, add a set.",
            "Add 2.5 kg at the top of the range; at 22.7 kg, slow the lowering.",
            "Add 5 lb at the top; once the dumbbells run out of weight, add 1 rep.",
        ):
            self.assertEqual(self.reasons(line), [], line)

    def test_a_weight_that_is_not_the_top_says_nothing_of_it(self):
        self.assertIn(
            "progression Lifts: say what happens at the heaviest weight Your setup lists (50 lb)",
            self.reasons("Add 5 lb at the top of the range; at 45 lb, add a rep instead."),
        )

    def test_a_step_that_adds_no_load_needs_no_top(self):
        self.assertEqual(self.reasons("When every set reaches the top, add 1 rep."), [])

    def test_a_step_past_the_top_is_refused(self):
        for line in (
            "Add 5 lb at the top of the range; at 50 lb, add 5 lb more.",
            "Add 5 lb at the top of the range; at 50 lb, move to 55 lb dumbbells.",
            "Add 5 lb at the top; at your heaviest dumbbell, take the next dumbbell.",
        ):
            self.assertIn(
                "progression Lifts: the step goes past the heaviest weight Your setup lists (50 lb)",
                self.reasons(line),
                line,
            )

    def test_gear_with_no_weights_listed_has_no_top(self):
        """A barbell lists no plates in Your setup: its load step stops nowhere Vitruvian knows."""
        self.assertEqual(self.reasons("Add 5 lb to the bar at the top of the range.", [BARBELL]), [])


class GymCeilingTest(unittest.TestCase):
    """At a gym there is no ceiling unless Your setup lists one, so a home-style cap fails there."""

    @classmethod
    def setUpClass(cls):
        cls.home, _ = ready()
        cls.b = save_profile(cls.home, **GYM)

    def reasons(self, line, b=None):
        b = b or self.b
        return plan.check(valid_plan(b, focus=["waist"], progression={"lifts": line}), b)

    def test_a_step_with_no_cap_passes(self):
        for line in (
            "Add 5 lb or the next pin at the top of the range.",
            "When you reach 100 lb, add 2.5 lb at a time.",
        ):
            self.assertEqual(self.reasons(line), [], line)

    def test_a_home_style_cap_is_refused(self):
        for line in (
            "Add 5 lb at the top of the range; at your heaviest dumbbell, add a rep.",
            "Add 5 lb at the top of the range; at 50 lb, add a rep instead.",
        ):
            self.assertIn(
                "progression Lifts: Your setup lists no heaviest weight for this: give the step, with no cap",
                self.reasons(line),
                line,
            )

    def test_a_gym_that_lists_weights_may_name_its_top_and_never_pass_it(self):
        equipment = {**GYM["equipment"], "dumbbells": {"weights": "5–120"}}
        b = save_profile(self.home, **{**GYM, "equipment": equipment})
        self.assertEqual(self.reasons("Add 5 lb at the top of the range.", b), [])
        self.assertEqual(self.reasons("Add 5 lb at the top; at 120 lb, add a rep.", b), [])
        reasons = self.reasons("Add 5 lb at the top; at 120 lb, add 5 lb more.", b)
        self.assertIn("progression Lifts: the step goes past the heaviest weight Your setup lists (120 lb)", reasons)
        save_profile(self.home, **GYM)


class ReadsAsAnyOtherLineTest(unittest.TestCase):
    """The user reads these lines, so what would be refused in any other line is refused here (7b's
    open point 9). Number rules stay off them: a number here is a dose (Q4)."""

    @classmethod
    def setUpClass(cls):
        cls.home, cls.b = ready()

    def refused(self, line, words):
        reasons = plan.check(valid_plan(self.b, progression={"lifts": line}), self.b)
        self.assertTrue(any(words in r for r in reasons), (line, reasons))

    def test_gear_the_setup_lacks(self):
        self.refused("Move to the leg press when the squat tops out, at 1 rep more.", "does not have")

    def test_gear_it_has_or_says_it_lacks_passes(self):
        for line in (
            "Take the next heavier dumbbell at the top of the range; at 50 lb, add a rep.",
            "With no leg press, add 1 rep to the squat at the top.",
        ):
            self.assertEqual(plan.check(valid_plan(self.b, progression={"lifts": line}), self.b), [], line)

    def test_a_move_the_limits_line_rules_out(self):
        self.refused("Press overhead once the floor press is easy, adding 1 rep.", "rule out")

    def test_pushing_through_pain(self):
        self.refused("Push through pain at the top of the range and add 1 rep.", "pain")

    def test_it_may_not_argue_with_a_health_note(self):
        b = {**self.b, "health_notes": [{"id": "blood_pressure", "text": "Check with your doctor."}]}
        line = "Your blood pressure is nothing to worry about, so add 1 rep."
        reasons = plan.check(valid_plan(b, progression={"lifts": line}), b)
        self.assertTrue(any("contradicts" in r for r in reasons), reasons)

    def test_it_may_not_tell_the_user_to_shrink_a_muscle(self):
        self.refused("Stop training your arms once they are big enough; add 1 rep.", "shrink")

    def test_a_build_word_under_a_waist_priority(self):
        self.refused("Eat in a surplus when the top of the range gets easy, and add 1 rep.", "reads as a build")


class NeverItsContentTest(unittest.TestCase):
    """Whatever the step, the check never argues with it, and a number in it is a dose (Q4)."""

    @classmethod
    def setUpClass(cls):
        cls.home, cls.b = ready()

    def test_any_step_passes(self):
        for exercises, lines in (
            ([LIFT], {"lifts": "Add 5 lb when every set hits the top of the range; at 50 lb, add a rep."}),
            ([LIFT], {"lifts": "Add 2.5 kg once 3 sets of 12 feel easy; at 22.7 kg, slow the lowering."}),
            ([LIFT], {"lifts": "Add a rep."}),
            ([PLANK], {"holds": "Hold each plank 10 s longer when the last set feels steady."}),
            ([ROW], {"cardio": "Row 5 min longer when the talk test gets easy."}),
            ([PULL_UP], {"bodyweight": "Add 1 rep to each set when the last set is easy."}),
        ):
            p = valid_plan(self.b, sessions=one_day(*exercises), progression=lines)
            self.assertEqual(plan.check(p, self.b), [], lines)

    def test_a_number_there_is_never_read_as_a_metric(self):
        line = "Add weight 7 lb at a time; at 50 lb, add a rep."
        self.assertEqual(plan.check(valid_plan(self.b, progression={"lifts": line}), self.b), [])

    def test_a_dose_there_never_counts_as_stating_a_value(self):
        """`accounted` still needs its ids: a number in these lines states nothing of the index."""
        waist = next(s for s in self.b["sites"] if s["id"] == "waist")
        p = valid_plan(self.b, progression={"lifts": f"Add 1 rep past {waist['gap']}."}, accounted=[])
        self.assertTrue(any(r.startswith("not accounted for") for r in plan.check(p, self.b)))


class WordListsTest(unittest.TestCase):
    """The owner's answer: the plan-wide word lists read them, because the user reads them."""

    @classmethod
    def setUpClass(cls):
        cls.home, cls.b = ready()

    def reasons(self, line):
        return " | ".join(plan.check(valid_plan(self.b, progression={"lifts": line}), self.b))

    def test_a_schedule_is_refused(self):
        self.assertIn("schedule word in progression", self.reasons("Add 1 rep every week."))

    def test_pacing_is_refused(self):
        self.assertIn("schedule word in progression", self.reasons("Lose 2 lb a week as you add 1 rep."))

    def test_a_supplement_is_refused(self):
        self.assertIn("blocked word in progression", self.reasons("Take creatine daily and add a rep."))

    def test_software_talk_is_refused(self):
        self.assertIn("progression talks about the engine", self.reasons("Let the engine pick it; add 1 rep."))

    def test_a_promise_is_refused(self):
        self.assertIn("progression promises", self.reasons("Vitruvian will remind you to add a rep."))


class StopTest(unittest.TestCase):
    def test_a_stop_plan_has_no_lines(self):
        home, b = ready()
        b = {**b, "stop_flags": [{"id": "blood_pressure", "text": "x"}]}
        p = {"format": plan.FORMAT, "brief_id": b["brief_id"], "summary": plan.DOCTOR, "focus": []}
        p |= {"sessions": [], "habits": [], "food": ""}
        self.assertEqual(plan.check(p, b), [])
        self.assertEqual(plan.check({**p, "progression": {}}, b), [])
        reasons = plan.check({**p, "progression": PROGRESSION_FOR_LIFT}, b)
        self.assertIn("a stop flag is active: progression must be empty", reasons)


def plain(lines):
    return [line.replace("\xa0", " ").replace("⁠", "") for line in lines]


class AcceptedTest(unittest.TestCase):
    def accepted(self, **over):
        home, b = ready()
        out, code = check(home, valid_plan(b, **over))
        self.assertEqual(code, 0, out)
        return home

    def rewrite_accepted(self, home, change):
        folder = os.path.join(home, "plans")
        name = os.listdir(folder)[0]
        old = read(home, os.path.join("plans", name))
        change(old)
        with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
            json.dump(old, f)
        # an older format shows nothing in the window (round 38, M4); its lines are read as saved here
        return helpers.run(home, "card", env={plan_recheck.AS_SAVED: "1"})[0]

    def test_the_tab_shows_one_line_per_kind_led_by_it_in_order(self):
        lines = {"cardio": PROGRESSION["cardio"], "lifts": PROGRESSION["lifts"]}
        card, _ = helpers.run(self.accepted(sessions=one_day(ROW, LIFT), progression=lines), "card")
        expected = [f"Lifts: {PROGRESSION['lifts']}", f"Cardio: {PROGRESSION['cardio']}"]
        self.assertEqual(plain(card["plan"]["progression"]), expected)

    def test_a_format_7_plan_shows_its_one_line(self):
        def to_seven(p):
            p.update(format=7, progression="At the top of a rep range, go heavier.")

        card = self.rewrite_accepted(self.accepted(), to_seven)
        self.assertEqual(plain(card["plan"]["progression"]), ["At the top of a rep range, go heavier."])

    def test_a_plan_from_before_it_shows_none(self):
        def to_six(p):
            del p["progression"]
            p["format"] = 6

        card = self.rewrite_accepted(self.accepted(), to_six)
        self.assertEqual((card["plan"]["state"], card["plan"]["progression"]), ("active", []))

    def test_a_rewrite_can_see_the_last_lines(self):
        home = self.accepted()
        out, code = helpers.run(home, "plan-brief")
        self.assertEqual(code, 0, out)
        self.assertEqual(read(home, "plan-brief.json")["previous_plan"].get("progression"), PROGRESSION_FOR_LIFT)

    def test_qml_paints_a_line_each_only_when_there_are_some(self):
        text = text_of("qml", "views", "Plan.qml")
        # a section shows with rows to show (round 34), read through the sections' own copy of the plan (round 34b)
        self.assertIn("visible: secs.source !== null && secs.source.progression_rows.length > 0", text)
        self.assertIn("model: secs.source !== null ? secs.source.progression_rows : []", text)


class DefinitionTest(unittest.TestCase):
    LINE = "Reps in reserve: how many more good reps you could have done."
    HOLD = "Seconds in reserve: how many more seconds you could have held."

    def terms(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        card, _ = helpers.run(home, "card")
        return card["reference"]["terms"]

    def test_definitions_carries_the_line_word_for_word(self):
        self.assertEqual(self.terms()["rows"][0]["text"], self.LINE)

    def test_a_hold_has_its_own_line(self):
        """ "10 s in reserve" had no definition (Stage 8: P4, P5, P6)."""
        self.assertEqual([r["text"] for r in self.terms()["rows"]][:2], [self.LINE, self.HOLD])

    def test_the_hold_line_claims_no_source_it_lacks(self):
        """Zourdos and Halperin studied reps: a hold's line is Vitruvian's own wording, and says nothing more."""
        self.assertEqual(self.terms()["rows"][1]["evidence"], "")

    def test_it_shows_two_sources_one_from_2016_or_later(self):
        evidence = self.terms()["rows"][0]["evidence"].split(" · ")
        self.assertEqual(len(evidence), 2)
        self.assertIn("PMID 26049792", evidence[0])
        self.assertIn("PMID 34542869", evidence[1])

    def test_it_is_a_definition_and_no_instruction(self):
        """Fable: a load rule would be Vitruvian prescribing, against D120 (5-review item 8)."""
        text = self.terms()["rows"][0]["text"].lower()
        for word in ("add ", "next session", "weight", "increase"):
            self.assertNotIn(word, text)

    def test_qml_paints_the_terms(self):
        text = text_of("qml", "views", "Reference.qml")
        self.assertIn("root.ref.terms.rows", text)


class SkillTest(unittest.TestCase):
    def text(self):
        return text_of("agents", "skills", "vitruvian-coach", "SKILL.md")

    def test_the_skill_says_what_the_lines_are_once(self):
        text = " ".join(self.text().split())
        self.assertIn("one line per kind of exercise the plan holds and no other", text)
        self.assertIn("`lifts` (a lift with a load), `bodyweight`, `holds` (holds, carries, sled work), `cardio`", text)
        self.assertIn("Each `progression` line 220 characters or fewer.", text)
        self.assertIn("names the step's size (a number with its unit, or the next dumbbell, plate", text)
        self.assertIn(
            "At home a load step stops at the heaviest weight in `weights_owned`: say what happens there.", text
        )
        self.assertIn("never judges your step", text)
        self.assertEqual(text.count("one line per kind of exercise"), 1)

    def test_the_skill_example_shows_the_shape_and_no_step_to_copy(self):
        """An "add 5 lb" example was copied by every agent (D183): the example holds no words."""
        raw = self.text().split('"progression":')[1].split("}")[0] + "}"
        lines = json.loads(raw)
        self.assertLessEqual(set(lines), set(plan_progression.KINDS))
        self.assertEqual(set(lines.values()), {"…"})


if __name__ == "__main__":
    unittest.main()
