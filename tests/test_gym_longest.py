"""A gym's longest setup (D191): every item a setup can tick, the weights stated where a box takes them and
the "other" line at its limit. Round 17's maximal sample is a gym, so its setup line must read whole on
the Plan tab and a plan against it must pass plan-check."""

import json
import os
import unittest

import helpers
from test_coach import coach_home, exercise, one_day, profile_save, read, run_coach, text_of, valid_plan
from vitruvian import plan, profile

OTHER = "GHD, landmine, reverse hyper, belt squat, sissy squat bench, Nordic bench, safety squat bar, cambered bar"
STATED = {
    "dumbbells": {"weights": "5–120"},
    "kettlebells": {"weights": "18, 26, 35, 44, 53, 62, 70, 88, 106"},
    "other": {"text": OTHER},
}


def every_item():
    with open(os.path.join(helpers.REPO, "data", "equipment.json"), encoding="utf-8") as f:
        rows = json.load(f)["equipment"]
    return {r["id"]: STATED.get(r["id"], True) for r in rows if not r.get("always")}


SETUP = {
    "where": {"kind": "gym", "place": "Kestrel Bay Barbell, Kestrel Bay, WA"},
    "equipment": every_item(),
    "days_per_week": 6,
    "minutes_per_session": 90,
    "limits": "Left shoulder aches pressing overhead and on dips.",
    "experience": {"level": "1-3", "note": "Likes the sled and the rower; avoids the treadmill."},
}


class LongestGymTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = coach_home()
        out, code = profile_save(cls.home, SETUP)
        assert code == 0, out
        run_coach(cls.home)
        cls.b = read(cls.home, "plan-brief.json")
        cls.card = helpers.run(cls.home, "card")[0]

    def test_the_setup_line_names_every_item_and_cuts_nothing(self):
        line = self.card["plan"]["profile_line"]
        self.assertEqual(line, profile.line(self.b["training_profile"], "us"))
        self.assertTrue(line.startswith("Gym: Kestrel Bay Barbell, Kestrel Bay, WA · standard equipment, plus "), line)
        labels = profile.equipment_labels()
        for key in set(every_item()) - set(profile.commercial_gym()) - {"other", "dumbbells", "kettlebells"}:
            self.assertIn(labels[key], line, key)
        plain = line.replace(chr(0x2060), "").replace(chr(0xA0), " ")
        for text in ("kettlebells 18, 26, 35, 44, 53, 62, 70, 88, 106 lb", OTHER, "6 days a week", "left shoulder"):
            self.assertIn(text, plain, text)
        self.assertNotIn("…", line)

    def test_the_tab_wraps_it_under_its_button(self):
        """VText wraps by word. Round 18: Edit setup sits on the actions' line, and the setup line wraps at
        the view's measure under it, never beside a button it would hang off."""
        qml = text_of("qml", "views", "Plan.qml")
        line = qml.split('objectName: "setup-line"', 1)[1].split("}", 1)[0]
        # the measure, or the setup's column's width where that is narrower (round 40, H2)
        self.assertIn("width: setupCol.room", line)
        self.assertIn("readonly property real room: Math.min(root.measure, setupCol.width)", qml)
        actions = qml.split('objectName: "plan-actions"', 1)[1].split('objectName: "plan-result"', 1)[0]
        self.assertIn('objectName: "edit-setup"', actions)
        self.assertIn("wrapMode: Text.WordWrap", text_of("qml", "VText.qml"))

    def test_a_plan_against_it_passes(self):
        sessions = one_day(
            exercise("trap_bar_deadlift", "Trap-bar deadlift"),
            exercise("db_bench_press", "Dumbbell bench press", workaround="elbows tucked: spares the left shoulder"),
            exercise("lat_pulldown", "Lat pulldown", workaround="pull to the chest, never behind: spares the shoulder"),
            {"id": "sled_push", "name": "Sled push", "sets": 4, "seconds": 20, "rest_s": 90, "left_s": 5}
            | {"workaround": "", "bad_weather": ""},
        )
        lines = {
            "lifts": "Add 5 lb or the next pin at the top of the range; at 120 lb dumbbells, add a rep.",
            "holds": "Every push ends with more than 5 s left: add 10 lb to the sled.",
        }
        p = valid_plan(self.b, sessions=sessions, progression=lines, focus=["waist"])
        self.assertEqual(plan.check(p, self.b), [])


if __name__ == "__main__":
    unittest.main()
