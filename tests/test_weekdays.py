"""Which days, in Your setup (round 70, the owner's Ask session): an optional detail beside days per week, kept in the
week's order, said in plain words on the setup line, carried by the plan brief, and held to by plan-check; with none
set, the setup is exactly as before."""

import json
import os
import unittest

import helpers
from test_coach import HOME_GYM, check, coach_home, exercise, profile_save, read, valid_plan

MON_THU = ["mon", "tue", "wed", "thu"]
NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday"]


def saved_home(days=None, **over):
    """(home, profile-save's output, its exit code) for the home gym with `days` as its weekdays."""
    home = coach_home()
    setup = json.loads(json.dumps({**HOME_GYM, **over}))
    if days is not None:
        setup["weekdays"] = days
    out, code = profile_save(home, setup)
    return home, out, code


def card_plan(home):
    card, code = helpers.run(home, "card")
    assert code == 0, card
    return card["plan"]


def brief_of(home):
    out, code = helpers.run(home, "plan-brief")
    assert code == 0, out
    return read(home, "plan-brief.json")


def without_time(home):
    saved = read(home, "training-profile.json")
    saved.pop("saved_at", None)
    return saved


class SaveTest(unittest.TestCase):
    def test_which_days_are_kept_in_the_weeks_order(self):
        home, out, code = saved_home(["thu", "Monday", "tue", "wed"])
        self.assertEqual(code, 0, out)
        self.assertEqual(read(home, "training-profile.json").get("weekdays"), MON_THU)

    def test_the_setup_line_says_them(self):
        home, out, code = saved_home(MON_THU)
        self.assertEqual(code, 0, out)
        self.assertIn(" · 4 days a week, Monday to Thursday · ", card_plan(home)["profile_line"])

    def test_days_apart_are_named_each(self):
        home, out, code = saved_home(["mon", "wed", "fri"], days_per_week=3)
        self.assertEqual(code, 0, out)
        self.assertIn(" · 3 days a week, Monday, Wednesday and Friday · ", card_plan(home)["profile_line"])

    def test_as_many_days_as_days_per_week(self):
        home, out, code = saved_home(MON_THU, days_per_week=3)
        self.assertEqual(code, 1, out)
        self.assertEqual(out.get("shown"), ["Which days must name 3 days, as many as Days per week, or none."])
        self.assertFalse(os.path.exists(os.path.join(home, "training-profile.json")))

    def test_each_day_once_and_only_days(self):
        for days, said in (
            (["mon", "mon", "tue", "wed"], "Which days must name each day once."),
            (["mon", "tue", "wed", "someday"], "Which days must be days of the week."),
            (["mongoose", "tue", "wed", "thu"], "Which days must be days of the week."),
        ):
            with self.subTest(days=days):
                _, out, code = saved_home(days)
                self.assertEqual((code, out.get("shown")), (1, [said]), out)

    def test_none_is_exactly_as_today(self):
        plain, out, code = saved_home()
        self.assertEqual(code, 0, out)
        empty, out, code = saved_home([])
        self.assertEqual(code, 0, out)
        self.assertNotIn("weekdays", read(plain, "training-profile.json"))
        self.assertEqual(without_time(plain), without_time(empty))
        self.assertIn(" · 4 days a week · ", card_plan(empty)["profile_line"])

    def test_the_form_shows_them_once_set(self):
        home, out, code = saved_home(MON_THU)
        self.assertEqual(code, 0, out)
        form = card_plan(home)["setup"]
        self.assertEqual(form["values"]["weekdays"], MON_THU)
        self.assertEqual([d["label"] for d in form["weekdays"]], ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])
        self.assertEqual(
            {k: form["labels"][k] for k in ("weekdays", "weekdays_open", "weekdays_clear")},
            {"weekdays": "Which days", "weekdays_open": "Which days ›", "weekdays_clear": "Clear"},
        )
        plain, _, _ = saved_home()
        self.assertEqual(card_plan(plain)["setup"]["values"]["weekdays"], [])

    def test_a_file_placed_by_hand_never_names_more_days_than_it_trains(self):
        home, out, code = saved_home()
        self.assertEqual(code, 0, out)
        placed = read(home, "training-profile.json")
        placed["weekdays"] = ["mon", "tue", "wed", "thu", "fri"]
        with open(os.path.join(home, "training-profile.json"), "w", encoding="utf-8") as f:
            json.dump(placed, f)
        shown = card_plan(home)
        # a form from before round 70 has no weekdays at all: that fails here, never raises
        self.assertEqual(shown["setup"]["values"].get("weekdays"), [])
        self.assertIn(" · 4 days a week · ", shown["profile_line"])
        self.assertNotIn("weekdays", brief_of(home)["training_profile"])


class BriefTest(unittest.TestCase):
    def test_the_brief_names_them(self):
        home, out, code = saved_home(MON_THU)
        self.assertEqual(code, 0, out)
        b = brief_of(home)
        self.assertEqual(b.get("training_days"), NAMES)
        self.assertEqual(b["training_profile"].get("weekdays"), MON_THU)

    def test_none_set_names_none(self):
        home, out, code = saved_home()
        self.assertEqual(code, 0, out)
        b = brief_of(home)
        # not there at all: the brief, and its id, are as they were before round 70
        self.assertNotIn("training_days", b)
        self.assertNotIn("weekdays", b["training_profile"])

    def test_make_a_plan_and_rewrite_keep_them(self):
        home, out, code = saved_home(MON_THU)
        self.assertEqual(code, 0, out)
        out, code = helpers.run(home, "coach")
        self.assertEqual(code, 0, out)
        b = read(home, "plan-brief.json")
        self.assertEqual(b.get("training_days"), NAMES)
        out, code = check(home, valid_plan(b, sessions=[{"name": "Monday: full body", "exercises": [exercise()]}]))
        self.assertEqual(code, 0, out)
        out, code = helpers.run(home, "coach", "--rewrite")
        self.assertEqual(code, 0, out)
        self.assertEqual(read(home, "plan-brief.json").get("training_days"), NAMES)
        self.assertEqual(read(home, "training-profile.json").get("weekdays"), MON_THU)


class PlanCheckTest(unittest.TestCase):
    def ready(self, days=MON_THU):
        home, out, code = saved_home(days)
        self.assertEqual(code, 0, out)
        out, code = helpers.run(home, "coach")
        self.assertEqual(code, 0, out)
        return home, read(home, "plan-brief.json")

    def test_a_plan_on_those_days_passes_and_shows_them(self):
        home, b = self.ready()
        sessions = [
            {"name": "Monday: upper body", "exercises": [exercise()]},
            {"name": "Thursday – lower body", "exercises": [exercise()]},
        ]
        out, code = check(home, valid_plan(b, sessions=sessions))
        self.assertEqual(code, 0, out)
        shown = card_plan(home)["sessions"]
        self.assertEqual(
            [(s["day"], s["title"]) for s in shown], [("Monday", "Upper body"), ("Thursday", "Lower body")]
        )

    def test_a_day_without_its_weekday_is_refused(self):
        home, b = self.ready()
        out, code = check(home, valid_plan(b, sessions=[{"name": "Day 1: upper body", "exercises": [exercise()]}]))
        self.assertEqual(code, 1, out)
        self.assertIn(
            'sessions[0] ("Day 1: upper body") must open with its day: Your setup trains on Monday to Thursday',
            out["reasons"],
        )

    def test_another_day_is_refused(self):
        home, b = self.ready()
        out, code = check(home, valid_plan(b, sessions=[{"name": "Friday: upper body", "exercises": [exercise()]}]))
        self.assertEqual(code, 1, out)
        self.assertIn(
            'sessions[0] ("Friday: upper body") is on Friday: Your setup trains on Monday to Thursday', out["reasons"]
        )

    def test_a_day_twice_or_out_of_order_is_refused(self):
        home, b = self.ready()
        sessions = [
            {"name": "Tuesday: upper body", "exercises": [exercise()]},
            {"name": "Monday: lower body", "exercises": [exercise()]},
            {"name": "Monday: full body", "exercises": [exercise()]},
        ]
        out, code = check(home, valid_plan(b, sessions=sessions))
        self.assertEqual(code, 1, out)
        order = 'sessions[1] ("Monday: lower body"): the days go in the week\'s order, Monday first'
        self.assertIn(order, out["reasons"])
        self.assertIn('sessions[2] ("Monday: full body"): Monday has a session already', out["reasons"])

    def test_with_none_set_a_plan_is_held_as_before(self):
        home, b = self.ready(days=None)
        out, code = check(home, valid_plan(b))
        self.assertEqual(code, 0, out)
        self.assertEqual(card_plan(home)["sessions"][0]["day"], "Day 1")


if __name__ == "__main__":
    unittest.main()
