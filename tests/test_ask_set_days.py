"""Ask your agent may change Your setup's training days, and only those (round 70, the owner's Ask session): after the
person's yes in its chat, from the run of the Ask the window opened while it runs; never from a terminal, Make a plan's
run, another agent's or an Ask that has ended. The window shows the change with Undo, which puts back exactly what was
there, and Keep, until the person answers it: a plan passing for the new days leaves it (round 71, item 64)."""

import json
import os
import subprocess
import time
import unittest

import helpers
from test_ask_launch import WINDOW, ask, read
from test_coach import HOME_GYM, check, coach_home, exercise, profile_save, valid_plan

BIN = os.path.join(helpers.ENGINE_ROOT, "bin", "vitruvian")
MON_THU = ["mon", "tue", "wed", "thu"]
NOT_ASK = (
    "Only Ask your agent, opened from Vitruvian's window, can change your training days. You can change them in "
    "Your setup on the Plan tab."
)
PLAN_RUN = "Make a plan doesn't change Your setup. Ask your agent can change your training days after you say yes."
ENDED = "This Ask has ended, so it can't change Your setup. Open Ask your agent again from Vitruvian's window."
PERSON_ONLY = "Only you can do this, in Vitruvian's window. Your agent can't."
LINE = {
    "title": "Your agent changed Your setup:",
    "details": "4 days a week, Monday to Thursday.",
    "text": "Your agent changed Your setup: 4 days a week, Monday to Thursday.",
    "undo": "Undo",
    "keep": "Keep",
}


def under(home, marker, *args):
    """A verb run from an agent's shell: bash stays its parent and carries `marker`, as an agent carries its prompt."""
    script = '"$0" "${@:2}"; rc=$?; : done; exit $rc'
    proc = subprocess.run(
        ["bash", "-c", script, BIN, marker, *args], capture_output=True, text=True, env=helpers.engine_env(home)
    )
    try:
        return json.loads(proc.stdout), proc.returncode
    except ValueError:
        return {"ok": False, "error": proc.stdout + proc.stderr}, proc.returncode


def mark(request_id):
    return f"Vitruvian request {request_id}. Read the brief."


def setup_of(home):
    saved = read(home, "training-profile.json")
    saved.pop("saved_at", None)
    return saved


def three_days():
    """The owner's case: a home setup on 3 days a week, no days named, a plan on file, then an Ask opened."""
    home = coach_home()
    out, code = profile_save(home, {**HOME_GYM, "days_per_week": 3})
    assert code == 0, out
    out, code = helpers.run(home, "coach")
    assert code == 0, out
    out, code = check(home, valid_plan(read(home, "plan-brief.json")))
    assert code == 0, out
    out, code = ask(home)
    assert code == 0, out
    return home, read(home, "ask.json")["request_id"]


def card(home):
    out, code = helpers.run(home, "card")
    assert code == 0, out
    return out


def window(home, *args):
    return helpers.run(home, *args, env=WINDOW, check=False)


def four_day_plan(home, request_id):
    """What the agent does next: a fresh brief, a plan on Monday to Thursday, and its check, all from its own run."""
    out, code = under(home, mark(request_id), "plan-brief")
    assert code == 0, out
    days = ("Monday: upper body", "Tuesday: lower body", "Wednesday: upper body", "Thursday: lower body")
    sessions = [{"name": d, "exercises": [exercise()]} for d in days]
    with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
        json.dump(valid_plan(read(home, "plan-brief.json"), sessions=sessions), f)
    return under(home, mark(request_id), "plan-check")


class WhoMayTest(unittest.TestCase):
    def test_the_open_ask_changes_the_days_and_nothing_else(self):
        home, rid = three_days()
        before = setup_of(home)
        out, code = under(home, mark(rid), "ask-set-days", "4", "--weekdays", "mon,tue,wed,thu")
        self.assertEqual((code, out.get("ok"), out.get("changed")), (0, True, True), out)
        after = setup_of(home)
        self.assertEqual((after["days_per_week"], after.get("weekdays")), (4, MON_THU))
        rest = {k: x for k, x in after.items() if k not in ("days_per_week", "weekdays")}
        self.assertEqual(rest, {k: x for k, x in before.items() if k != "days_per_week"})

    def test_a_terminal_is_refused(self):
        home, _ = three_days()
        before = setup_of(home)
        out, code = helpers.run(home, "ask-set-days", "4", "--weekdays", "mon,tue,wed,thu", check=False)
        self.assertEqual((code, out.get("error")), (1, NOT_ASK), out)
        self.assertEqual(setup_of(home), before)

    def test_the_window_is_no_ask(self):
        home, _ = three_days()
        out, code = window(home, "ask-set-days", "4")
        self.assertEqual((code, out.get("error")), (1, NOT_ASK), out)

    def test_another_agent_run_is_refused(self):
        home, _ = three_days()
        before = setup_of(home)
        out, code = under(home, mark("01OTHERAGENTRUN0000000000"), "ask-set-days", "4")
        self.assertEqual((code, out.get("error")), (1, NOT_ASK), out)
        self.assertEqual(setup_of(home), before)

    def test_make_a_plans_run_is_refused(self):
        home, _ = three_days()
        before = setup_of(home)
        out, code = helpers.run(home, "coach")
        self.assertEqual(code, 0, out)
        coach_id = read(home, "request.json")["request_id"]
        out, code = under(home, mark(coach_id), "ask-set-days", "4")
        self.assertEqual((code, out.get("error")), (1, PLAN_RUN), out)
        self.assertEqual(setup_of(home), before)

    def test_an_ask_that_has_ended_is_refused(self):
        home, first = three_days()
        before = setup_of(home)
        # its terminal closed past its first minute, and the person opened Ask again
        then = time.time() - 120
        os.utime(os.path.join(home, "ask.json"), (then, then))
        out, code = ask(home)
        self.assertEqual(code, 0, out)
        self.assertNotEqual(read(home, "ask.json")["request_id"], first)
        out, code = under(home, mark(first), "ask-set-days", "4")
        self.assertEqual((code, out.get("error")), (1, ENDED), out)
        self.assertEqual(setup_of(home), before)


class CheckedTest(unittest.TestCase):
    def test_days_from_one_to_seven(self):
        home, rid = three_days()
        for days in ("0", "8", "four", "-1", "4.5"):
            with self.subTest(days=days):
                out, code = under(home, mark(rid), "ask-set-days", days)
                self.assertEqual((code, out.get("error")), (1, "Days a week must be a whole number from 1 to 7."))

    def test_as_many_distinct_weekdays_as_days(self):
        home, rid = three_days()
        before = setup_of(home)
        for days, said in (
            ("mon,tue,wed", "weekdays must name 4 days, as many as Days per week, or none"),
            ("mon,mon,tue,wed", "weekdays must name each day once"),
            ("mon,tue,wed,someday", "weekdays must be days of the week"),
        ):
            with self.subTest(days=days):
                out, code = under(home, mark(rid), "ask-set-days", "4", "--weekdays", days)
                self.assertEqual((code, out.get("error")), (1, said), out)
        self.assertEqual(setup_of(home), before)

    def test_no_weekdays_names_none(self):
        home, rid = three_days()
        out, code = under(home, mark(rid), "ask-set-days", "4")
        self.assertEqual(code, 0, out)
        self.assertEqual(setup_of(home)["days_per_week"], 4)
        self.assertNotIn("weekdays", setup_of(home))

    def test_the_same_days_change_nothing(self):
        home, rid = three_days()
        out, code = under(home, mark(rid), "ask-set-days", "3")
        self.assertEqual((code, out.get("changed")), (0, False), out)
        self.assertEqual(out.get("text"), "Your setup already trains 3 days a week.")
        self.assertIsNone(card(home).get("setup_change"))


class WindowTest(unittest.TestCase):
    def changed(self):
        home, rid = three_days()
        out, code = under(home, mark(rid), "ask-set-days", "4", "--weekdays", "mon,tue,wed,thu")
        self.assertEqual(code, 0, out)
        return home, rid

    def test_the_line_says_the_change_with_undo(self):
        home, _ = self.changed()
        self.assertEqual(card(home).get("setup_change"), LINE)

    def test_undo_puts_back_exactly_what_was_there_and_not_the_plan(self):
        home, rid = three_days()
        before = setup_of(home)
        plan_before = read(home, "plan-check.json")
        out, code = under(home, mark(rid), "ask-set-days", "4", "--weekdays", "mon,tue,wed,thu")
        self.assertEqual(code, 0, out)
        out, code = window(home, "setup-undo")
        self.assertEqual((code, out.get("text")), (0, "Your setup is back to 3 days a week."), out)
        # the plan on file was written for these days: nothing to rewrite
        self.assertNotIn("rewrite", out)
        self.assertEqual(setup_of(home), before)
        self.assertEqual(read(home, "plan-check.json"), plan_before)
        self.assertIsNone(card(home).get("setup_change"))

    def test_undo_puts_back_the_days_named_before(self):
        home = coach_home()
        out, code = profile_save(home, {**HOME_GYM, "days_per_week": 3, "weekdays": ["mon", "wed", "fri"]})
        self.assertEqual(code, 0, out)
        out, code = ask(home)
        self.assertEqual(code, 0, out)
        before = setup_of(home)
        out, code = under(
            home, mark(read(home, "ask.json")["request_id"]), "ask-set-days", "4", "--weekdays", "mon,tue,wed,thu"
        )
        self.assertEqual(code, 0, out)
        out, code = window(home, "setup-undo")
        self.assertEqual(out.get("text"), "Your setup is back to 3 days a week, Monday, Wednesday and Friday.", out)
        self.assertEqual(setup_of(home), before)

    def test_two_changes_undo_to_before_both(self):
        home, rid = three_days()
        before = setup_of(home)
        for args in (("4", "--weekdays", "mon,tue,wed,thu"), ("5",)):
            out, code = under(home, mark(rid), "ask-set-days", *args)
            self.assertEqual(code, 0, out)
        out, code = window(home, "setup-undo")
        self.assertEqual(code, 0, out)
        self.assertEqual(setup_of(home), before)

    def test_only_the_window_answers_it(self):
        home, rid = self.changed()
        for run in (lambda v: helpers.run(home, v, check=False), lambda v: under(home, mark(rid), v)):
            for verb in ("setup-undo", "setup-keep"):
                with self.subTest(verb=verb):
                    out, code = run(verb)
                    self.assertEqual(code, 1, out)
        self.assertEqual(card(home).get("setup_change"), LINE)
        self.assertEqual(setup_of(home)["days_per_week"], 4)

    def test_keep_takes_the_line_away(self):
        home, _ = self.changed()
        out, code = window(home, "setup-keep")
        self.assertEqual(code, 0, out)
        self.assertIsNone(card(home).get("setup_change"))
        self.assertEqual(setup_of(home)["days_per_week"], 4)

    def test_the_persons_own_save_takes_the_line_away(self):
        home, _ = self.changed()
        out, code = profile_save(home, {**HOME_GYM, "days_per_week": 2}, birth_year=None)
        self.assertEqual(code, 0, out)
        self.assertIsNone(card(home).get("setup_change"))

    def test_the_persons_save_of_the_same_days_answers_it_too(self):
        # their own save of Your setup, the agent's days kept, is their answer: the line goes and stays gone
        home, _ = self.changed()
        out, code = profile_save(home, {**HOME_GYM, "days_per_week": 4, "weekdays": MON_THU}, birth_year=None)
        self.assertEqual(code, 0, out)
        self.assertIsNone(card(home).get("setup_change"))
        out, code = window(home, "setup-undo")
        self.assertEqual(code, 1, out)
        self.assertEqual(setup_of(home)["days_per_week"], 4)

    def test_a_setup_no_longer_as_the_agent_left_it_shows_no_line(self):
        # the line never says what isn't so: days written by anything but Undo, Keep or the person's save (a copy of
        # Your setup put back by hand) leave no line naming the agent's
        home, _ = self.changed()
        saved = read(home, "training-profile.json")
        saved["days_per_week"] = 5
        saved.pop("weekdays", None)
        with open(os.path.join(home, "training-profile.json"), "w", encoding="utf-8") as f:
            json.dump(saved, f)
        self.assertEqual(setup_of(home)["days_per_week"], 5)
        self.assertIsNone(card(home).get("setup_change"))

    def test_the_plan_for_it_passing_leaves_the_line(self):
        # The owner's Ask session (round 71, item 64): the plan for the new days passed and took the line with it
        # before they saw it. It stays until Undo or Keep.
        home, rid = self.changed()
        # before it comes, the tab says the setup changed without a second Rewrite to answer: the plan on file named
        # no weekdays, so it fails the check with them
        shown = card(home)["plan"].get("failed") or {}
        self.assertEqual(shown.get("text"), "Your setup changed, and your plan doesn't pass Vitruvian's check with it.")
        self.assertEqual(shown.get("link"), "")
        out, code = four_day_plan(home, rid)
        self.assertEqual(code, 0, out)
        after = card(home)
        self.assertEqual(after.get("setup_change"), LINE)
        self.assertIsNone(after["plan"]["setup_changed"])
        self.assertEqual([s["day"] for s in after["plan"]["sessions"]], ["Monday", "Tuesday", "Wednesday", "Thursday"])

    def test_nothing_but_the_person_ends_it(self):
        home, rid = self.changed()
        out, code = four_day_plan(home, rid)
        self.assertEqual(code, 0, out)
        for verb in (("plan-check",), ("plan-brief",), ("ask-brief",), ("ask-weekly", "weight")):
            with self.subTest(verb=verb[0]):
                out, code = under(home, mark(rid), *verb)
                self.assertEqual(code, 0, out)
                self.assertEqual(card(home).get("setup_change"), LINE)
        for verb in (("log-weight", "80"), ("coach-confirm",)):
            with self.subTest(verb=verb[0]):
                helpers.run(home, *verb, check=False)
                self.assertEqual(card(home).get("setup_change"), LINE)

    def test_undo_after_the_plan_passed_says_what_the_plan_still_has(self):
        home, rid = three_days()
        before = setup_of(home)
        out, code = under(home, mark(rid), "ask-set-days", "4", "--weekdays", "mon,tue,wed,thu")
        self.assertEqual(code, 0, out)
        out, code = four_day_plan(home, rid)
        self.assertEqual(code, 0, out)
        out, code = window(home, "setup-undo")
        self.assertEqual(code, 0, out)
        self.assertEqual(out.get("text"), "Your setup is back to 3 days a week. Your plan still has 4 days.", out)
        self.assertEqual(out.get("rewrite"), "Rewrite plan ›")
        self.assertEqual(setup_of(home), before)
        after = card(home)
        self.assertIsNone(after.get("setup_change"))
        # the Plan tab's own state for a setup changed under its plan, its Rewrite plan link offered again
        tab = after["plan"].get("failed") or after["plan"].get("setup_changed") or {}
        self.assertTrue(tab.get("text", "").startswith("Your setup changed"), after["plan"])
        self.assertEqual(tab.get("link"), "Rewrite plan ›")

    def test_keep_after_the_plan_passed_keeps_both(self):
        home, rid = self.changed()
        out, code = four_day_plan(home, rid)
        self.assertEqual(code, 0, out)
        out, code = window(home, "setup-keep")
        self.assertEqual(code, 0, out)
        after = card(home)
        self.assertIsNone(after.get("setup_change"))
        self.assertEqual(setup_of(home)["days_per_week"], 4)
        self.assertIsNone(after["plan"]["setup_changed"])
        self.assertEqual(len(after["plan"]["sessions"]), 4)

    def test_a_plan_that_still_passes_says_the_change_without_rewrite(self):
        home, rid = three_days()
        # 2 days a week: the plan on file still passes the check (4 moves the energy range past its food figure)
        out, code = under(home, mark(rid), "ask-set-days", "2")
        self.assertEqual(code, 0, out)
        self.assertEqual(card(home)["plan"].get("setup_changed"), {"text": "Your setup changed", "link": ""})
        out, code = window(home, "setup-keep")
        self.assertEqual(code, 0, out)
        # once the line is answered, the tab offers its Rewrite again
        self.assertEqual(card(home)["plan"]["setup_changed"]["link"], "Rewrite plan ›")

    def test_the_energy_estimate_follows_the_days(self):
        home, rid = three_days()
        then = read(home, "plan-brief.json")["nutrition"]["energy_kcal_per_day"]["basis"]
        self.assertIn("for 3 training days a week", then)
        out, code = under(home, mark(rid), "ask-set-days", "4", "--weekdays", "mon,tue,wed,thu")
        self.assertEqual(code, 0, out)
        out, code = under(home, mark(rid), "plan-brief")
        self.assertEqual(code, 0, out)
        now = read(home, "plan-brief.json")["nutrition"]["energy_kcal_per_day"]["basis"]
        self.assertIn("for 4 training days a week", now)


class PersonOnlyTest(unittest.TestCase):
    """Every other write is the person's: an agent's run, the open Ask's too, is refused and nothing changes."""

    def test_an_agents_run_changes_nothing_else(self):
        home, rid = three_days()
        before = setup_of(home)
        index = os.path.getsize(os.path.join(home, "index.jsonl"))
        for args in (
            ("profile-save", json.dumps({**HOME_GYM, "days_per_week": 5})),
            ("setup-remove", "dumbbells"),
            ("details-save", json.dumps({"birth_year": 1950})),
            ("log-weight", "180"),
            ("delete-all", "--confirm", "delete"),
            ("zoom", "in"),
        ):
            with self.subTest(verb=args[0]):
                out, code = under(home, mark(rid), *args)
                self.assertEqual((code, out.get("error")), (1, PERSON_ONLY), out)
        self.assertEqual(setup_of(home), before)
        self.assertEqual(os.path.getsize(os.path.join(home, "index.jsonl")), index)

    def test_every_verb_is_someones(self):
        try:
            from vitruvian import agent_writes, cli
        except ImportError as e:
            self.fail(f"no table of who may run each verb: {e}")
        classes = list(agent_writes.CLASSES.values())
        for verb in cli.verbs():
            with self.subTest(verb=verb):
                self.assertEqual(sum(verb in c for c in classes), 1)
        self.assertEqual(set().union(*classes), set(cli.verbs()))


if __name__ == "__main__":
    unittest.main()
