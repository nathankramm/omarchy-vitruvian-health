"""D172: "Not at my gym" / "Don't have this" under each plan exercise takes its equipment out of
Your setup (two items ask which one; none for "other" or bodyweight), and the Plan tab says
"Your setup changed · Rewrite plan ›" until a plan is written for the setup as it is now."""

import json
import os
import unittest

import helpers
import scenarios
from test_coach import (
    HOME_GYM,
    OTHER_GEAR,
    check,
    exercise,
    home_with_setup,
    one_day,
    other,
    read,
    ready_home,
    run_coach,
    save_profile,
    valid_plan,
)

BENCH = exercise("barbell_bench_press", "Bench press", workaround="elbows tucked")
GOBLET = exercise()
PUSH_UP = exercise("push_up", "Push-up", workaround="hands on a bench, shoulder-width")


def planned(home, brief, *exercises, **over):
    out, code = check(home, valid_plan(brief, sessions=one_day(*exercises), **over))
    assert code == 0, out
    return plan_card(home)


def plan_card(home):
    return helpers.run(home, "card")[0]["plan"]


def by_name(card):
    return {e["name"]: e for s in card["sessions"] for e in s["exercises"]}


def equipment_of(home):
    return set(read(home, "training-profile.json")["equipment"])


def equipment(home):
    return set(read(home, "training-profile.json")["equipment"])


class LinkTest(unittest.TestCase):
    def test_one_item_two_items_and_bodyweight(self):
        home, b = ready_home()
        rows = by_name(planned(home, b, GOBLET, BENCH, PUSH_UP))
        goblet, bench, push_up = rows["Goblet squat"], rows["Bench press"], rows["Push-up"]
        self.assertEqual(
            (goblet["gear_link"], goblet["gear_choices"], goblet["gear_ask"]),
            ("Don't have this", [{"key": "dumbbells", "label": "dumbbells"}], ""),
        )
        self.assertEqual([c["label"] for c in bench["gear_choices"]], ["barbell, rack", "flat bench"])
        self.assertEqual(bench["gear_ask"], "Which one is missing?")
        self.assertEqual((push_up["gear_link"], push_up["gear_choices"]), ("", []))

    def test_bodyweight_ticked_in_the_setup_still_has_no_link(self):
        """profile-save keeps a ticked bodyweight; it is never offered for removal."""
        equipment = {**HOME_GYM["equipment"], "bodyweight": True}
        home, b = ready_home(equipment=equipment)
        self.assertIn("bodyweight", equipment_of(home))
        push_up = by_name(planned(home, b, PUSH_UP))["Push-up"]
        self.assertEqual((push_up["gear_link"], push_up["gear_choices"]), ("", []))

    def test_a_gym_says_not_at_my_gym(self):
        home, b = ready_home(where={"kind": "gym", "place": "Gold's Gym, Austin TX"})
        self.assertEqual(by_name(planned(home, b, GOBLET))["Goblet squat"]["gear_link"], "Not at my gym")

    def test_no_link_on_the_other_line(self):
        home, b = home_with_setup(scenarios.mockup(), OTHER_GEAR)
        # under Limits an item of the user's own says what it spares (round 28, review #15)
        ghd = other(item="GHD", workaround="arms crossed on the chest spare the shoulder")
        rows = by_name(planned(home, b, ghd, focus=["waist"]))
        self.assertEqual(
            (rows["GHD back extension"]["gear_link"], rows["GHD back extension"]["gear_choices"]), ("", [])
        )


class RemoveTest(unittest.TestCase):
    def test_one_item_leaves_the_setup_and_nothing_launches(self):
        home, b = ready_home()
        planned(home, b, GOBLET)
        with open(os.path.join(home, "request.json"), encoding="utf-8") as f:
            request = f.read()
        out, code = helpers.run(home, "setup-remove", "dumbbells")
        self.assertEqual((code, out["removed"]), (0, "dumbbells"), out)
        self.assertNotIn("launched", out)
        self.assertEqual(equipment(home), {"barbell_rack", "bench_flat"})
        with open(os.path.join(home, "request.json"), encoding="utf-8") as f:
            self.assertEqual(f.read(), request)

    def test_two_items_take_out_only_the_one_chosen(self):
        home, b = ready_home()
        planned(home, b, BENCH)
        helpers.run(home, "setup-remove", "bench_flat")
        self.assertEqual(equipment(home), {"barbell_rack", "dumbbells"})
        bench = by_name(plan_card(home))["Bench press"]
        self.assertEqual([c["key"] for c in bench["gear_choices"]], ["barbell_rack"])
        self.assertEqual(bench["gear_ask"], "")

    def test_what_the_setup_lacks_or_bodyweight_is_refused(self):
        home, _ = ready_home()
        self.assertNotEqual(helpers.run(home, "setup-remove", "rower")[1], 0)
        self.assertNotEqual(helpers.run(home, "setup-remove", "bodyweight")[1], 0)
        self.assertEqual(equipment(home), set(HOME_GYM["equipment"]))


class SetupChangedTest(unittest.TestCase):
    def test_appears_after_a_change_and_clears_after_a_rewrite(self):
        home, b = ready_home()
        self.assertIsNone(planned(home, b, GOBLET, BENCH)["setup_changed"])
        helpers.run(home, "setup-remove", "dumbbells")
        self.assertEqual(plan_card(home)["setup_changed"], {"text": "Your setup changed", "link": "Rewrite plan ›"})
        # Rewrite plan: Make a plan exactly as today, then the agent's new plan passes
        _, brief = run_coach(home)
        self.assertEqual(set(brief["training_profile"]["equipment"]), {"barbell_rack", "bench_flat"})
        out, code = check(home, valid_plan(brief, sessions=one_day(PUSH_UP)))
        self.assertEqual(code, 0, out)
        self.assertIsNone(plan_card(home)["setup_changed"])

    def test_any_setup_edit_counts(self):
        home, b = ready_home()
        planned(home, b, GOBLET)
        save_profile(home, days_per_week=3)
        self.assertIsNotNone(plan_card(home)["setup_changed"])

    def test_a_plan_from_before_d172_uses_its_brief_on_disk(self):
        home, b = ready_home()
        planned(home, b, GOBLET)
        folder = os.path.join(home, "plans")
        (name,) = os.listdir(folder)
        accepted = read(home, os.path.join("plans", name))
        del accepted["setup_id"]
        with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
            json.dump(accepted, f)
        self.assertIsNone(plan_card(home)["setup_changed"])
        helpers.run(home, "setup-remove", "dumbbells")
        self.assertIsNotNone(plan_card(home)["setup_changed"])
        # another brief on disk: the plan's setup is unknown, so no line
        helpers.run(home, "plan-brief")
        self.assertIsNone(plan_card(home)["setup_changed"])

    def test_no_plan_no_line(self):
        home, _ = ready_home()
        self.assertIsNone(plan_card(home)["setup_changed"])


class ViewTest(unittest.TestCase):
    def test_the_links_and_the_rewrite(self):
        with open(os.path.join(helpers.REPO, "qml", "views", "Plan.qml"), encoding="utf-8") as f:
            qml = f.read()
        self.assertIn('root.host.run(["setup-remove", key]', qml)
        self.assertIn("root.removeGear(exercise.modelData.gear_choices[0].key, exercise.slot)", qml)
        self.assertIn("model: exercise.modelData.gear_choices", qml)
        rewrite = qml.split('objectName: "setup-changed"', 1)[1].split("// a stop flag", 1)[0]
        self.assertIn('onClicked: root.host.coach(false, "", true)', rewrite)

    def test_one_space_either_side_of_the_dot(self):
        """D173: "Your setup changed · Rewrite plan ›" with single spaces, not a Row's wider gap. Round 18: one
        component for every sentence and its link, the dot kept with the sentence so no line starts with it."""
        with open(os.path.join(helpers.REPO, "qml", "views", "Plan.qml"), encoding="utf-8") as f:
            qml = f.read()
        rewrite = qml.split('objectName: "setup-changed"', 1)[0].rsplit("VLinkedLine {", 1)[1]
        self.assertEqual(rewrite.strip(), "")
        with open(os.path.join(helpers.REPO, "qml", "VLinkedLine.qml"), encoding="utf-8") as f:
            line = f.read()
        self.assertIn("spacing: oneSpace.advanceWidth", line)
        # the dot only when sentence and link share a line: never left hanging at a line's end
        self.assertIn('visible: root.link !== "" && root.oneLine', line)
        self.assertNotIn('+ " ·"', qml)

    def test_the_link_stands_in_its_column_past_the_doses(self):
        """Round 20 (amends D173's place): "Don't have this" on the name's line, in a column past the day's doses,
        the same place on every row, with or without a gray line; the gray line names only the equipment the name
        doesn't say."""
        with open(os.path.join(helpers.REPO, "qml", "views", "Plan.qml"), encoding="utf-8") as f:
            qml = f.read()
        # round 34: each layout's days name it where they show
        link = qml.split('"gear-link"', 1)[1].split("onClicked", 1)[0]
        self.assertIn("x: session.linkX", link)
        # on the name's line, or the second line of a row with no room past its dose; never a line of its own (round 36)
        below = "y: session.linkBelow ? lines.y + detailsLine.y : name.baselineOffset - gearLink.baselineOffset"
        self.assertIn(below, link)
        self.assertNotIn("linkUnder", qml)
        self.assertIn("shown: exercise.linkShown", link)
        gray = qml.split('"gear-line"', 1)[1].split("}", 1)[0]
        # round 25: the safety cue, then the gear ("elbows tucked… · barbell, rack"); round 76: the form cue before both
        self.assertIn(
            "pieces: [exercise.modelData.cue, exercise.modelData.workaround, exercise.modelData.gear_shown]", gray
        )


if __name__ == "__main__":
    unittest.main()
