"""No pointless rewrite (round 23): a plan written for the current setup and brief says no "Your setup changed", and a
request for a brief its plan already answers starts no second agent run.

Live, 2026-11-11 08:14:30: thinking nothing had happened, the owner clicked Rewrite plan again 45 seconds after the plan
was accepted, and a second agent started on the same brief."""

import json
import os
import sys
import unittest

import helpers
from test_coach import HOME_GYM, MISSED_DAY, check, coach_home, profile_save, read, run_coach, valid_plan
from test_sample_stamps import make
from vitruvian import verbs_coach

TODAY = "2026-11-11"


def passed_home():
    """A plan asked for and accepted: (home, the request it answered)."""
    home = coach_home()
    _, b = run_coach(home)
    out, code = check(home, valid_plan(b))
    assert code == 0, out
    return home, read(home, "request.json")


class SecondRunTest(unittest.TestCase):
    def test_asking_again_for_the_same_brief_starts_nothing(self):
        home, asked = passed_home()
        out, code = helpers.run(home, "coach")
        self.assertEqual(code, 0, out)
        self.assertEqual(
            out,
            {
                "ok": True,
                "kind": "coach",
                "launched": False,
                "current": True,
                "text": verbs_coach.PLAN_CURRENT,
                "confirm": {
                    "job": "current",
                    "title": "Nothing has changed since your plan was written.",
                    "details": "Write a new plan anyway? It replaces the one you have now.",
                    "text": "Nothing has changed since your plan was written. Write a new plan anyway? It replaces "
                    "the one you have now.",
                    "go": "Write a new plan",
                    "cancel": "Keep this plan",
                    "seconds": 60,
                },
            },
        )
        self.assertEqual(verbs_coach.PLAN_CURRENT, "Nothing has changed since your plan was written.")
        # no new request, so nothing waits and the plan's files stay
        self.assertEqual(read(home, "request.json"), asked)
        self.assertTrue(os.path.exists(os.path.join(home, "plan-check.json")))
        card, _ = helpers.run(home, "card")
        self.assertFalse(card["waiting"]["coach"])
        self.assertEqual(card["plan"]["state"], "active")

    def test_a_new_reading_is_a_new_brief(self):
        home, asked = passed_home()
        out, code = helpers.run(home, "log-weight", "201", "lb", "--confirm")
        self.assertEqual(code, 0, out)
        out, code = helpers.run(home, "coach")
        self.assertEqual(code, 0, out)
        self.assertNotIn("current", out)
        self.assertNotEqual(read(home, "request.json")["request_id"], asked["request_id"])

    def test_a_changed_setup_is_a_new_brief(self):
        home, _ = passed_home()
        out, code = profile_save(home, {**HOME_GYM, "days_per_week": 5})
        self.assertEqual(code, 0, out)
        card, _ = helpers.run(home, "card")
        self.assertEqual(card["plan"]["setup_changed"]["text"], "Your setup changed")
        out, code = helpers.run(home, "coach")
        self.assertEqual((code, out.get("current")), (0, None))

    def test_the_first_plan_always_runs(self):
        home = coach_home()
        out, _ = run_coach(home)
        self.assertNotIn("current", out)


class OwnersMorningTest(unittest.TestCase):
    """The sample made at 08:05; the setup changed; Rewrite plan; the plan accepted at 08:13:45; Rewrite plan again
    at 08:14:30."""

    def test_the_new_plan_shows_without_the_line_and_a_second_click_starts_nothing(self):
        home = make(now=f"{TODAY}T08:05:00-06:00", today=TODAY)
        sys.path.insert(0, os.path.join(helpers.REPO, "tools"))
        import sample_fixture

        setup = {**sample_fixture.PROFILE, "days_per_week": 5}
        out, code = helpers.run(home, "profile-save", json.dumps(setup), today=TODAY)
        self.assertEqual(code, 0, out)
        card, _ = helpers.run(home, "card", today=TODAY)
        self.assertEqual(card["plan"]["setup_changed"]["link"], "Rewrite plan ›")
        out, code = helpers.run(home, "coach", today=TODAY)
        self.assertEqual((code, out.get("current")), (0, None), out)
        asked = read(home, "request.json")
        b = read(home, "plan-brief.json")
        plan = {
            k: v
            for k, v in read(home, os.path.join("plans", f"{TODAY}.json")).items()
            if k in ("format", "focus", "sessions", "progression", "habits", "food", "summary", "accounted")
        }
        # with no days named, the missed day's line beside it (round 71)
        plan.update(brief_id=b["brief_id"], habits=["Spend the 5-minute warm-up on easy rowing.", MISSED_DAY])
        with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
            json.dump(plan, f)
        out, code = helpers.run(home, "plan-check", today=TODAY, env={"VITRUVIAN_NOW": f"{TODAY}T08:13:45-06:00"})
        self.assertEqual(code, 0, out)
        card, _ = helpers.run(home, "card", today=TODAY)
        self.assertEqual(card["plan"]["habits"], ["Spend the 5-minute warm-up on easy rowing.", MISSED_DAY])
        self.assertIsNone(card["plan"]["setup_changed"])
        out, code = helpers.run(home, "coach", today=TODAY, env={"VITRUVIAN_NOW": f"{TODAY}T08:14:30-06:00"})
        self.assertEqual((code, out["current"]), (0, True))
        self.assertEqual(read(home, "request.json"), asked)


class StopFlagTest(unittest.TestCase):
    def test_under_a_stop_the_doctor_line_is_not_asked_twice(self):
        import test_notes

        home = coach_home()
        with open(os.path.join(home, "index.jsonl"), "a", encoding="utf-8") as f:
            for e in test_notes.bp(2, 182, 95):
                f.write(json.dumps(e) + "\n")
        out, code = helpers.run(home, "coach")
        self.assertEqual(code, 0, out)
        b = read(home, "plan-brief.json")
        doctor = {"format": 8, "brief_id": b["brief_id"], "focus": [], "sessions": [], "habits": [], "food": ""}
        out, code = check(home, {**doctor, "summary": "See your doctor before starting."})
        self.assertEqual(code, 0, out)
        self.assertTrue(helpers.run(home, "coach")[0].get("current"))


if __name__ == "__main__":
    unittest.main()
