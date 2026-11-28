"""A symptom is never a body part (round 28, review #5). Preparticipation screening sends anyone with a sign or symptom
of heart disease to a doctor before exercise of any intensity (ACSM's algorithm, Riebe et al. 2015, as Whitfield et al.
2017 reproduce it; the 2023 PAR-Q+), so a symptom in Limits stops the plan as a blood-pressure stop does: the Plan tab
says so, and plan-check refuses any training plan until it is removed. "Hernia" is not the lower back, and a condition
the check can't read is named in the attention color, never dimmed."""

import unittest

import helpers
from test_coach import check, coach_home, read, run_coach, save_profile, valid_plan
from test_limits_truth import planned
from test_plan_notes import card
from vitruvian import plan, profile

SYMPTOMS = (
    "Chest pain when running",
    "I get dizzy on the rower",
    "Felt faint after squats",
    "Short of breath climbing stairs",
    "Palpitations at night",
)


def stopped(limits):
    home = coach_home()
    save_profile(home, limits=limits)
    run_coach(home)
    return home, read(home, "plan-brief.json")


class NeverABodyPartTest(unittest.TestCase):
    def test_chest_pain_is_not_the_chest(self):
        self.assertEqual(profile.limit_parts("Chest pain when running"), [])
        self.assertEqual(profile.limit_parts("Short of breath, chest tightness, palpitations"), [])

    def test_each_symptom_is_a_stop_never_checked(self):
        """Round 32: a symptom is a stop of its own, never a phrase merely not checked."""
        for limits in SYMPTOMS:
            with self.subTest(limits=limits):
                self.assertEqual(profile.limits_split(limits), ([], []))
                self.assertEqual(profile.limits_stops(limits), [limits])

    def test_a_part_beside_it_is_still_read(self):
        text = "Bad left knee; chest pain when running"
        self.assertEqual(profile.limits_split(text), (["left knee"], []))
        self.assertEqual(profile.limits_stops(text), ["chest pain when running"])


class StopTest(unittest.TestCase):
    def test_each_symptom_stops_the_plan(self):
        for limits in SYMPTOMS:
            with self.subTest(limits=limits):
                home, b = stopped(limits)
                self.assertEqual([f["id"] for f in b["stop_flags"]], ["symptom"])
                self.assertIn("Ask your doctor before training with this.", b["stop_flags"][0]["text"])
                out, code = check(home, valid_plan(b))
                self.assertEqual(code, 1, out)
                self.assertTrue(any("a stop flag is active" in r for r in out["reasons"]), out)

    def test_the_plan_tab_says_so(self):
        home, b = stopped("Chest pain when running")
        tab = card(home)["plan"]
        self.assertEqual(
            tab["stop"],
            "Your setup names chest pain when running. Ask your doctor before training with this. "
            "Remove it from Limits when your doctor clears you.",
        )
        out, code = check(
            home,
            {
                **valid_plan(b),
                "focus": [],
                "sessions": [],
                "habits": [],
                "food": "",
                "progression": {},
                "accounted": [],
                "summary": plan.DOCTOR,
            },
        )
        self.assertEqual(code, 0, out)
        tab = card(home)["plan"]
        self.assertEqual((tab["summary"], tab["sessions"], tab["checked"]), (plan.DOCTOR, [], ""))

    def test_a_symptom_in_the_experience_note_too(self):
        home = coach_home()
        save_profile(home, experience={"level": "3+", "note": "I black out sometimes on heavy squats"})
        run_coach(home)
        self.assertEqual([f["id"] for f in read(home, "plan-brief.json")["stop_flags"]], ["symptom"])

    def test_removed_it_plans_again(self):
        home, _ = stopped("Chest pain when running")
        self.assertEqual(save_profile(home, limits="Bad left knee")["stop_flags"], [])


class NotCheckedTest(unittest.TestCase):
    def test_a_hernia_is_not_the_lower_back(self):
        self.assertEqual(profile.limit_parts("Hernia"), [])
        self.assertEqual(
            profile.limits_lines({"limits": "Hernia"}),
            ("", "Vitruvian can't read: Hernia."),
        )

    def test_a_heart_condition_and_blood_thinners_are_named(self):
        for limits, lead in (("Heart condition", "Stops the plan: "), ("On blood thinners", "Vitruvian can't read: ")):
            with self.subTest(limits=limits):
                read_line, unread = profile.limits_lines({"limits": limits})
                self.assertEqual(read_line, "")
                self.assertTrue(unread.startswith(lead), unread)

    def test_the_card_carries_both_lines(self):
        home, _ = planned("Left shoulder and blood thinners")
        setup = card(home)["plan"]["setup"]
        self.assertEqual(setup["limits_read"], "Limits read: left shoulder")
        self.assertEqual(setup["limits_unread"], "Vitruvian can't read: blood thinners.")

    def test_the_window_paints_the_unread_line_in_the_attention_color(self):
        for path, name in (("SetupForm.qml", "limits-unread"), ("Plan.qml", "plan-limits-unread")):
            with open(f"{helpers.REPO}/qml/views/{path}", encoding="utf-8") as f:
                text = f.read()
            at = text.index(f'objectName: "{name}"')
            block = text[at : text.index("}", at)]
            self.assertIn("attention", block)
            self.assertNotIn("dim: true", block)


if __name__ == "__main__":
    unittest.main()
