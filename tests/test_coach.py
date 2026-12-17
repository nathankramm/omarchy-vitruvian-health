"""Make a plan (D119–D122): the plan brief, the training profile, plan-check's rules against the
brief and the profile, the stop flag, and the index-only bar surfaces."""

import datetime as dt
import itertools
import json
import os
import re
import time
import types
import unittest

import helpers
import oracle_vitruvian as oracle
import scenarios
from scenarios import TODAY, d
from vitruvian import dose, plan, plan_intake, plan_progression, profile, verbs_coach

HOME_GYM = {
    "where": {"kind": "home", "place": "Austin, TX"},
    "equipment": {"barbell_rack": True, "bench_flat": True, "dumbbells": {"weights": "5–50"}},
    "days_per_week": 4,
    "minutes_per_session": 60,
    "limits": "Left shoulder hurts pressing overhead.",
    "experience": {"level": "3+", "note": "Bench 185 for 5. Enjoys rowing."},
}


BIRTH_YEAR = 1980


def profile_save(home, setup, birth_year=BIRTH_YEAR):
    """Your setup through profile-save, and (D163) the birth year through Your details."""
    out, code = helpers.run(home, "profile-save", json.dumps(setup))
    if code == 0 and birth_year is not None:
        saved, ok = helpers.run(home, "details-save", json.dumps({"birth_year": birth_year}))
        assert ok == 0, saved
    return out, code


def coach_home():
    """6'2" in a cut with every tape site measured and a fresh weight: all over ideal but the
    shoulders and chest, 4 % under (the focus candidates, D90)."""
    home = helpers.new_home()
    tape = scenarios.full_tape(scenarios.H74, 1.04, 2)
    under = [e for e in scenarios.full_tape(scenarios.H74, 0.96, 1) if e["metric"] in ("shoulders", "chest")]
    helpers.write_index(home, scenarios.mockup() + tape + under)
    return home


def read(home, name):
    with open(os.path.join(home, name), encoding="utf-8") as f:
        return json.load(f)


def run_coach(home, setup=True):
    """Make a plan: (the verb's output, plan-brief.json). Saves the home-gym setup first unless
    `setup` is False or one is saved (D124: no plan without Your setup)."""
    if setup and not os.path.exists(os.path.join(home, "training-profile.json")):
        out, code = profile_save(home, HOME_GYM)
        assert code == 0, out
    out, code = helpers.run(home, "coach")
    assert code == 0, out
    return out, read(home, "plan-brief.json")


def save_profile(home, **over):
    prof = json.loads(json.dumps(HOME_GYM))
    prof.update(over)
    out, code = profile_save(home, prof)
    assert code == 0, out
    out, code = helpers.run(home, "plan-brief")
    assert code == 0, out
    return read(home, "plan-brief.json")


def exercise(ex_id="db_goblet_squat", name="Goblet squat", **over):
    ex = {
        "id": ex_id,
        "name": name,
        "sets": 3,
        "reps": [8, 10],
        "rest_s": 90,
        "rir": 2,
        "workaround": "",
        "bad_weather": "",
    }
    ex.update(over)
    return ex


def cardio(ex_id, name, **over):
    ex = {"id": ex_id, "name": name, "minutes": 20, "effort": "easy", "workaround": "", "bad_weather": ""}
    ex.update(over)
    return ex


def one_day(*exercises):
    return [{"name": "Day 1", "exercises": list(exercises)}]


def accounted_rows(brief, p):
    """A row per ten ids for what `to_account` asks and the plan doesn't focus on: the rule's own test
    is tests/test_plan_check.py, and every other test's plan should simply meet it."""
    focus = p["focus"] if isinstance(p.get("focus"), list) else []
    ids = [u["id"] for u in brief.get("to_account") or [] if u["id"] not in focus]
    return [{"ids": ids[i : i + 10], "line": "These follow as the plan goes on."} for i in range(0, len(ids), 10)]


def protein_text(brief):
    """The brief's protein as a plan gives it: the daily range and one per-meal row (C21)."""
    protein = brief["nutrition"]["protein_g_per_day"]
    rows = protein.get("per_meal") or []
    return protein["text"] + (f", {rows[1]['text']}" if rows else "")


def waist_line(brief):
    """What a waist-first summary must state; C4's own test is in tests/test_plan_check.py."""
    waist = next(s for s in brief["sites"] if s["id"] == "waist")
    if brief["priority"] != "waist" or not waist["you"]:
        return ""
    return f"Your waist is {waist['you']} against an ideal of {waist['ideal']}. "


# one line per kind (D190), each with its step's size and no load step, so no setup's heaviest weight binds it;
# the rules' own tests are in tests/test_plan_progression.py
PROGRESSION = {
    "lifts": "When every set reaches the top of its range, add 1 rep.",
    "bodyweight": "When every set reaches the top of its range, add 1 rep.",
    "holds": "When every hold ends with its seconds in reserve, add 5 s.",
    "cardio": "When it feels easy at the same effort, add 2 min.",
}


def progression_for(p):
    """The line for each kind the plan's exercises hold, and no other."""
    catalog = profile.exercises()
    kinds = set()
    for s in p.get("sessions") or [] if isinstance(p.get("sessions"), list) else []:
        for ex in (s.get("exercises") or []) if isinstance(s, dict) and isinstance(s.get("exercises"), list) else []:
            if isinstance(ex, dict):
                kinds |= set(sorted(plan_progression.kinds_of(ex, catalog))[:1])
    return {k: PROGRESSION[k] for k in plan_progression.KINDS if k in kinds}


def calorie_line(brief):
    """With fat to lose the food line names one figure from the intake range (D190); its own test is
    in tests/test_plan_intake.py."""
    intake = (brief.get("nutrition") or {}).get("intake_kcal_per_day")
    if not intake or not plan_intake.fat_to_lose(brief) or brief.get("hold"):
        return ""
    return f" About {intake['low']:,} kcal a day."


def priority_parts(brief):
    """(focus, food's eating clause, summary) for the brief's priority: a plan may hold the weight (round 25, round
    29), so a test's plan follows the brief it was made for; each rule's own test names its own words."""
    if brief.get("priority") != "hold":
        return (
            ["waist"],
            "; eat a little under your daily energy use.",
            "Lose fat while building muscle: lift on most training days and eat protein at every meal.",
        )
    sites = [s["id"] for s in brief.get("sites") or [] if s.get("focus_allowed")]
    return sites[:2] or ["hold"], "; eat about what holds your weight steady.", "Build muscle at a steady weight."


# with no days named in Your setup, plan-check asks for a habit on a missed day (round 71)
MISSED_DAY = "Do the days in order. If you miss one, do it at your next chance and keep going."
MISSED = re.compile(r"\b(?:miss|skip)\w*\b", re.I)
DAY_WORD = re.compile(r"\b(?:days?|sessions?|workouts?)\b", re.I)


def with_missed_day(brief, p):
    """The plan with the missed-day habit added where plan-check asks for one and it has none: sessions, no days named,
    no stop."""
    habits, sessions = p.get("habits"), p.get("sessions")
    if brief.get("training_days") or brief.get("stop_flags") or not isinstance(habits, list):
        return p
    if not isinstance(sessions, list) or not sessions:
        return p
    # plan-check's own test: a miss or a skip, and a day, a session or a workout
    if any(isinstance(h, str) and MISSED.search(h) and DAY_WORD.search(h) for h in habits):
        return p
    return {**p, "habits": [*habits, MISSED_DAY]}


def valid_plan(brief, **over):
    focus, eating, summary = priority_parts(brief)
    p = {
        "format": plan.FORMAT,
        "brief_id": brief["brief_id"],
        "focus": focus,
        "sessions": one_day(exercise()),
        "habits": ["Walk after dinner"],
        "food": "Protein " + protein_text(brief) + eating + calorie_line(brief),
        "summary": summary,
    }
    p.update(over)
    if isinstance(p["summary"], str):
        p["summary"] = waist_line(brief) + p["summary"]
    p.setdefault("progression", progression_for(p))
    p.setdefault("accounted", accounted_rows(brief, p))
    return with_missed_day(brief, p)


def check(home, plan):
    """plan-check on `plan`, with the missed day's line added where the brief on file asks for one and the plan has
    none (round 71): a test about something else keeps testing it."""
    brief_path = os.path.join(home, "plan-brief.json")
    if isinstance(plan, dict) and os.path.exists(brief_path):
        with open(brief_path, encoding="utf-8") as f:
            plan = with_missed_day(json.load(f), plan)
    with open(os.path.join(home, "plan.json"), "w") as f:
        json.dump(plan, f)
    return helpers.run(home, "plan-check")


def ready_home(**profile):
    home = coach_home()
    save_profile(home, **profile)
    run_coach(home)
    return home, read(home, "plan-brief.json")


class BriefTest(unittest.TestCase):
    """D121: deterministic, engine-computed, nothing prescribed."""

    @classmethod
    def setUpClass(cls):
        cls.home, cls.brief = ready_home()

    def test_contents(self):
        b = self.brief
        for key in (
            "height",
            "sites",
            "weight",
            "body_fat",
            "gaps",
            "trends_4_weeks",
            "nutrition",
            "labs",
            "wearables_30_days",
            "stop_flags",
            "training_profile",
            "previous_plan",
            "body_parts",
        ):
            self.assertIn(key, b)
        self.assertEqual(b["height"], "6′2″")
        self.assertEqual(b["sites"][0]["id"], "waist", "waist first")
        self.assertEqual(b["body_fat"]["label"], "measured: measurement, 2026-10-20")
        self.assertEqual(b["training_profile"]["where"]["place"], "Austin, TX")
        self.assertEqual(b["training_profile"]["limit_parts"], [{"body_part": "shoulder", "side": "left"}])
        self.assertEqual({s["id"] for s in b["sites"] if s["focus_allowed"]}, {"shoulders", "chest"})
        for key in ('"rate', '"phase"', '"calories_kcal"', '"pace"'):
            self.assertNotIn(key, json.dumps(b))

    def test_nutrition_matches_the_oracle(self):
        n = self.brief["nutrition"]
        num = helpers.run(self.home, "card")[0]["numbers"]
        lo, hi = oracle.protein_range(num["ideal"]["weight_kg"])
        self.assertEqual((n["protein_g_per_day"]["low"], n["protein_g_per_day"]["high"]), (lo, hi))
        elo, ehi = oracle.energy_range(num["lean_kg"], 4)
        e = n["energy_kcal_per_day"]
        self.assertEqual((e["low"], e["high"], e["label"]), (elo, ehi, "estimate"))

    def test_no_energy_range_before_days_are_known(self):
        home = coach_home()
        helpers.run(home, "plan-brief")
        b = read(home, "plan-brief.json")
        self.assertIsNone(b["nutrition"]["energy_kcal_per_day"])
        self.assertIsNotNone(b["nutrition"]["protein_g_per_day"])

    def test_deterministic(self):
        helpers.run(self.home, "plan-brief")
        with open(os.path.join(self.home, "plan-brief.json"), "rb") as f:
            first = f.read()
        helpers.run(self.home, "plan-brief")
        with open(os.path.join(self.home, "plan-brief.json"), "rb") as f:
            self.assertEqual(f.read(), first)
        from vitruvian import brief

        b = json.loads(first)
        self.assertEqual(b["brief_id"], brief.brief_id(b))

    def test_the_trends_agree_with_the_oracle(self):
        from vitruvian import brief, store
        from vitruvian.record import Record

        home = helpers.new_home()
        entries = scenarios.height_only()
        weights = {TODAY - dt.timedelta(days=n): 98.0 + n * 0.05 for n in range(40)}
        entries += [helpers.entry("weight", kg, day.isoformat(), "quick") for day, kg in weights.items()]
        entries += [
            helpers.entry("waist", 100.0, d(30)),
            helpers.entry("waist", 99.0, d(16)),
            helpers.entry("waist", 98.5, d(2)),
        ]
        helpers.write_index(home, entries)
        record = Record(store.Store(home).read_index()[0], TODAY)
        weeks = brief.weight_weeks(record, TODAY)
        self.assertAlmostEqual(weeks[1]["mean_kg"] - weeks[0]["mean_kg"], oracle.trend(weights, TODAY) * 4, places=9)
        earlier, latest = brief.waist_change(record)
        self.assertEqual((earlier["value"], latest["value"]), oracle.waist_change([(30, 100.0), (16, 99.0), (2, 98.5)]))

    def test_the_prompt_is_printed_not_run(self):
        out, _ = run_coach(coach_home())
        self.assertFalse(out["launched"])
        prompt = out["command"][-1]
        for part in ("plan-brief.json", "vitruvian-coach/SKILL.md", "plan-check", "--data", "Ask me nothing"):
            self.assertIn(part, prompt)
        for gone in ("profile-save", "Interview", "interview"):
            self.assertNotIn(gone, prompt)


class SetupTest(unittest.TestCase):
    """D124: Your setup is set in Vitruvian and saved by the engine."""

    def test_save_and_load(self):
        home, _ = ready_home()
        saved = read(home, "training-profile.json")
        self.assertEqual(saved["format"], 2)
        self.assertEqual(saved["equipment"]["dumbbells"], {"range_lb": [5, 50]})
        form = helpers.run(home, "card")[0]["plan"]["setup"]
        self.assertTrue(form["ready"])
        v = form["values"]
        self.assertEqual(
            (v["kind"], v["place"], v["days_per_week"], v["minutes_per_session"], v["level"]),
            ("home", "Austin, TX", 4, 60, "3+"),
        )
        self.assertEqual(v["equipment"], {"barbell_rack": "", "bench_flat": "", "dumbbells": "5–50"})

    def test_no_address_zip_or_coordinates_is_stored(self):
        home = coach_home()
        where = {"kind": "gym", "place": "Gold's Gym, 123 Main St, Austin TX 00000"}
        save_profile(home, where=where, limits="knee, near 30.2672, -97.7431 there is a track")
        saved = read(home, "training-profile.json")
        self.assertEqual(saved["where"]["place"], "Gold's Gym, Austin TX")
        text = json.dumps(saved)
        for gone in ("00000", "123 Main", "30.2672", "97.7431"):
            self.assertNotIn(gone, text)

    def test_a_commercial_gym_pre_ticks_the_list(self):
        from vitruvian import profile

        form = helpers.run(coach_home(), "card")[0]["plan"]["setup"]
        self.assertFalse(form["ready"])
        self.assertEqual(form["presets"]["gym"], profile.commercial_gym())
        self.assertEqual(form["presets"]["home"], [])
        self.assertIn("dumbbells", form["presets"]["gym"])
        self.assertEqual([k["label"] for k in form["kinds"]], ["Gym", "Home"])
        self.assertEqual([m["value"] for m in form["minutes"]], [30, 45, 60, 90])
        self.assertEqual([d["value"] for d in form["days"]], [1, 2, 3, 4, 5, 6, 7])
        self.assertEqual([lv["label"] for lv in form["levels"]], ["New", "1–3 years", "Over 3 years"])
        self.assertEqual({e["id"] for e in form["equipment"] if e["weights"]}, {"dumbbells", "kettlebells"})

    def test_choices_outside_the_form_are_refused(self):
        home = coach_home()
        for over in (
            {"minutes_per_session": 50},
            {"days_per_week": 0},
            {"experience": {"level": "pro"}},
            {"address": "1 Elm St"},
        ):
            with self.subTest(over=over):
                out, code = profile_save(home, {**HOME_GYM, **over})
                self.assertEqual(code, 1, out)

    def test_the_limits_line_names_body_parts(self):
        from vitruvian import profile

        self.assertEqual(
            profile.limit_parts("Left shoulder hurts pressing overhead"), [{"body_part": "shoulder", "side": "left"}]
        )
        self.assertEqual(
            profile.limit_parts("Upper back is tight; my knees ache"),
            [{"body_part": "upper_back", "side": ""}, {"body_part": "knee", "side": ""}],
        )
        self.assertEqual(profile.limit_parts("Bad lower back"), [{"body_part": "lower_back", "side": ""}])
        self.assertEqual(profile.limit_parts(""), [])

    def test_the_plan_tab_line(self):
        home, _ = ready_home()
        line = helpers.run(home, "card")[0]["plan"]["profile_line"]
        self.assertEqual(
            line, "Home: barbell, rack, flat bench, dumbbells 5–50 lb · 4 days a week · 60 min · left shoulder"
        )

    def test_make_a_plan_needs_a_setup(self):
        home = coach_home()
        out, code = helpers.run(home, "coach")
        self.assertEqual(code, 1, out)
        self.assertEqual((out.get("error"), out.get("setup")), ("Save Your setup on the Plan tab first.", True))
        card, _ = helpers.run(home, "card")
        self.assertTrue(card["coach"]["enabled"], "the button opens Your setup first")


class PlanCheckTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, cls.brief = ready_home()

    def reasons(self, **over):
        return check(self.home, valid_plan(self.brief, **over))

    def assertFailsWith(self, text, **over):
        out, code = self.reasons(**over)
        self.assertEqual(code, 1, out)
        self.assertTrue(any(text in r for r in out["reasons"]), out["reasons"])

    def test_valid(self):
        out, code = self.reasons()
        self.assertEqual(code, 0, out)
        self.assertEqual(out["checked"], plan.CHECKED_LINE)

    def test_an_untraced_number_fails_and_a_traced_one_passes(self):
        self.assertFailsWith("2,000 kcal is outside your intake range", food="Eat 2,000 kcal a day.")
        self.assertFailsWith("73 lb", sessions=one_day(exercise(load="73 lb dumbbells")))
        out, code = self.reasons(sessions=one_day(exercise(load="50 lb dumbbells")))
        self.assertEqual(code, 0, out)
        high = self.brief["nutrition"]["intake_kcal_per_day"]["high"]
        protein = protein_text(self.brief)
        food = f"Protein {protein}. Eat a little under your daily energy use, about {high:,} kcal a day."
        out, code = self.reasons(food=food)
        self.assertEqual(code, 0, out)

    def test_a_date_is_not_a_number_to_trace(self):
        """Oct 20 is in the brief as a date; 20 lb is not a number in it. Since D165 "20 lb" also
        fails on its unit, so the summary's unit-less 20 is what the date rule guards. A barbell states
        no weights: on dumbbells 5–50, 20 lb is the user's own (D181)."""
        squat = exercise("barbell_back_squat", "Back squat", load="with 20 lb")
        self.assertFailsWith("20 lb is not in the brief", sessions=one_day(squat))
        self.assertFailsWith("the number 20", summary="Lose fat and keep muscle: walk 20 easy blocks.")

    def test_the_summary_keeps_its_number_rule(self):
        self.assertFailsWith("the summary: 4,321 steps", summary="Walk 4,321 steps.")

    def test_a_limit_without_a_workaround_fails(self):
        press = exercise("barbell_overhead_press", "Overhead press")
        reason = "loads a limit in Your setup (shoulder, overhead): give a workaround"
        self.assertFailsWith(reason, sessions=one_day(press))
        press["workaround"] = "a forward angle instead of straight overhead"
        out, code = self.reasons(sessions=one_day(press))
        self.assertEqual(code, 0, out)

    def test_unknown_equipment_or_body_part(self):
        self.assertFailsWith("is not an id in data/exercises.json", sessions=one_day(exercise("smith_squat")))
        self.assertFailsWith('"equipment" is not an exercise key', sessions=one_day(exercise(equipment=["dumbbells"])))

    def test_more_sessions_than_days(self):
        sessions = [{"name": f"Day {i}", "exercises": [exercise()]} for i in range(5)]
        self.assertFailsWith("Your setup has 4 training days a week", sessions=sessions)

    def test_wording_rules_stay(self):
        self.assertFailsWith("schedule word in the summary: behind", summary="You are a little behind.")
        self.assertFailsWith("blocked word in a habit: ozempic", habits=["Ask about Ozempic"])
        self.assertFailsWith("talks about the engine", summary="The engine says lift.")
        self.assertFailsWith("is over its ideal", focus=["waist", "neck"])

    def test_limits_on_length(self):
        self.assertFailsWith("4 habits", habits=["a", "b", "c", "d"])
        self.assertFailsWith("words; at most 120", summary=" ".join(["lift"] * 200))
        self.assertFailsWith("schedule word in the summary: by <date>", summary="You can be lean by March.")

    def test_wrong_brief_id(self):
        self.assertFailsWith("brief_id", brief_id="0" * 64)


class EquipmentTest(unittest.TestCase):
    def test_a_rower_needs_a_rower(self):
        """Fails with no rower in the profile, then passes once the rower is added."""
        home, b = ready_home()
        row = cardio("rower_steady", "Easy row")
        out, code = check(home, valid_plan(b, sessions=one_day(row)))
        self.assertEqual(code, 1)
        self.assertIn('exercise "Easy row" needs "rower", which Your setup does not have', out["reasons"])
        b = save_profile(home, equipment={**HOME_GYM["equipment"], "rower": True})
        out, code = check(home, valid_plan(b, sessions=one_day(row)))
        self.assertEqual(code, 0, out)

    def test_bodyweight_is_always_there(self):
        home, b = ready_home(equipment={})
        push = exercise("bodyweight_squat", "Bodyweight squat")
        out, code = check(home, valid_plan(b, sessions=one_day(push)))
        self.assertEqual(code, 0, out)

    def test_no_setup_no_plan(self):
        home = coach_home()
        helpers.run(home, "plan-brief")
        b = read(home, "plan-brief.json")
        out, code = check(home, valid_plan(b))
        self.assertEqual(code, 1)
        # plan-check holds Make a plan's own gates (round 38, C1-F16); plan.check still says it on its own
        self.assertEqual(out.get("error"), verbs_coach.NO_SETUP, out)
        self.assertTrue(any("Your setup is not saved yet" in r for r in plan.check(valid_plan(b), b)))


class StopFlagTest(unittest.TestCase):
    """An active stop flag: the plan is only "See your doctor before starting" (2026-10-31)."""

    def stop_home(self, s=182, dia=95):
        import test_notes

        home = coach_home()
        with open(os.path.join(home, "index.jsonl"), "a") as f:
            for e in test_notes.bp(2, s, dia):
                f.write(json.dumps(e) + "\n")
        return home

    def test_the_doctor_line_only(self):
        home = self.stop_home()
        out, code = helpers.run(home, "coach")
        self.assertEqual(code, 0, out)  # no setup needed under a stop flag
        b = read(home, "plan-brief.json")
        self.assertEqual(b["stop_flags"][0]["id"], "blood_pressure")
        self.assertIn("182/95 mmHg", b["stop_flags"][0]["text"])
        out, code = check(home, valid_plan(b))
        self.assertEqual(code, 1)
        self.assertTrue(any("summary must be only" in r for r in out["reasons"]))
        doctor = {
            "format": plan.FORMAT,
            "brief_id": b["brief_id"],
            "focus": [],
            "sessions": [],
            "habits": [],
            "food": "",
        }
        out, code = check(home, {**doctor, "summary": "See your doctor before starting.", "suggestion": "A sled"})
        self.assertEqual(code, 1, out)
        self.assertIn("a stop flag is active: suggestion must be empty", out["reasons"])  # D158
        out, code = check(home, {**doctor, "summary": "See your doctor before starting."})
        self.assertEqual(code, 0, out)
        card, _ = helpers.run(home, "card")
        self.assertTrue(card["plan"]["coach"]["enabled"], "Make a plan stays clickable")
        self.assertIn("182/95 mmHg", card["plan"]["stop"])
        self.assertEqual(card["plan"]["sessions"], [])
        self.assertTrue(card["quick"]["status"].startswith("Waist: "), "the index keeps tracking")

    def test_180_120_exactly_is_no_flag(self):
        _, b = run_coach(self.stop_home(180, 120))
        self.assertEqual(b["stop_flags"], [])


class MakeAPlanTest(unittest.TestCase):
    def test_the_name_and_where_it_shows(self):
        home, _ = ready_home()
        card, _ = helpers.run(home, "card")
        self.assertEqual(card["coach"]["label"], "Make a plan")
        self.assertIn({"id": "coach", "label": "Make a plan"}, card["menu"]["items"])
        bar_surfaces = json.dumps({k: card[k] for k in ("bar", "quick", "dropdown")}, ensure_ascii=False)
        self.assertNotIn("Make a plan", bar_surfaces)

    def test_disabled_while_a_plan_is_being_made(self):
        home = coach_home()
        run_coach(home)
        card, _ = helpers.run(home, "card")
        self.assertTrue(card["waiting"]["coach"])
        self.assertFalse(card["coach"]["enabled"])
        self.assertEqual(
            card["coach"]["reason"],
            "Claude is writing your plan in a terminal window; the plan shows here once it passes Vitruvian's check.",
        )
        out, code = helpers.run(home, "coach")
        self.assertEqual(code, 1)

    def test_a_failing_draft_keeps_waiting(self):
        """Live 2026-10-31: the first draft failed and the window stopped waiting."""
        home, b = ready_home()
        check(home, valid_plan(b, food="x" * 300))
        later = time.time() + 5
        os.utime(os.path.join(home, "plan-check.json"), (later, later))
        card, _ = helpers.run(home, "card")
        self.assertTrue(card["waiting"]["coach"])
        self.assertEqual(card["plan"]["state"], "failed")

    def test_a_passing_plan_ends_the_wait(self):
        home, b = ready_home()
        check(home, valid_plan(b))
        later = time.time() + 5
        os.utime(os.path.join(home, "plan-check.json"), (later, later))
        card, _ = helpers.run(home, "card")
        self.assertFalse(card["waiting"]["coach"])
        self.assertTrue(card["coach"]["enabled"])
        self.assertEqual(card["plan"]["state"], "active")
        self.assertEqual(card["plan"]["sessions"][0]["exercises"][0]["gear"], "dumbbells")

    def test_needs_data(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out, code = helpers.run(home, "coach")
        self.assertEqual((code, out["error"]), (1, "A plan needs a weigh-in and a waist measurement first."))

    def test_values_waiting_to_be_checked_never_hold_it(self):
        """Round 63 (amends D178's family of gates): the plan runs on the record as it is, and the line under Make a
        plan names what still waits to be checked."""
        import test_add

        home, rid = test_add.start_add(coach_home())
        test_add.write_proposal(home, rid, test_add.LIPIDS)
        out, code = test_add.check(home)
        self.assertEqual(code, 0, out)
        save_profile(home)
        out, code = helpers.run(home, "coach")
        self.assertEqual(code, 0, out)


class IndexOnlyTest(unittest.TestCase):
    """D119: the hover and the dropdown show the index only; nothing upholds the plan."""

    def test_no_plan_or_phase_on_the_bar_surfaces(self):
        home, b = ready_home()
        check(home, valid_plan(b))
        card, _ = helpers.run(home, "card")
        shown = json.dumps({k: card[k] for k in ("bar", "quick", "dropdown")}, ensure_ascii=False).lower()
        for word in (
            "plan",
            "phase",
            '"cut"',
            "build",
            "maintain",
            "coach",
            "this week",
            "walk after dinner",
            "protein",
        ):
            self.assertNotIn(word, shown)
        self.assertEqual((card["bar"]["attention"], card["bar"]["spinning"]), (False, False))
        keys = {"setup", "status", "weight", "checkin", "held", "add", "open"}
        self.assertEqual(set(card["dropdown"]), keys)


def home_with_setup(entries, setup):
    home = helpers.new_home()
    helpers.write_index(home, entries)
    out, code = profile_save(home, setup)
    assert code == 0, out
    helpers.run(home, "plan-brief")
    return home, read(home, "plan-brief.json")


class PriorityTest(unittest.TestCase):
    """D125: the brief's priority sets the plan's direction; plan-check enforces it."""

    @classmethod
    def setUpClass(cls):
        cls.waist_home, cls.waist_brief = ready_home()
        cls.hold_home, cls.hold_brief = home_with_setup(scenarios.at_ideal(), HOME_GYM)

    def fails(self, home, plan, text):
        out, code = check(home, plan)
        self.assertEqual(code, 1, out)
        self.assertTrue(any(text in r for r in out["reasons"]), out["reasons"])

    def test_the_priority(self):
        self.assertEqual(self.waist_brief["priority"], "waist")
        self.assertEqual(self.hold_brief["priority"], "hold")

    def test_the_threshold(self):
        """D129: "waist" needs a gap over twice the allowable error (2 x 1.2 cm), not tape noise."""
        from vitruvian import brief

        def namespace(body):
            """No weight and no birth year: only the waist's gap decides (round 25)."""
            store = types.SimpleNamespace(read_json=lambda name: {})
            return types.SimpleNamespace(
                body={**body, "weight": None, "height_cm": 180.0}, store=store, today=dt.date(2026, 10, 30)
            )

        def at(gap_cm):
            return brief.priority(namespace({"tape": [{"id": "waist", "gap_cm": gap_cm}]}))

        self.assertEqual(at(1.22), "hold")  # round 2's near-ideal person: one allowable error
        self.assertEqual(at(2.4), "hold")
        self.assertEqual(at(2.45), "waist")
        self.assertEqual(at(-3.0), "hold")
        self.assertEqual(brief.priority(namespace({"tape": []})), "hold")

    def test_waist_first(self):
        b, h = self.waist_brief, self.waist_home
        self.fails(h, valid_plan(b, focus=["shoulders"]), 'focus must start with "waist"')
        self.fails(h, valid_plan(b, focus=["waist", "shoulders", "chest", "biceps_flexed"]), "at most 3")
        self.fails(h, valid_plan(b, food="Protein at every meal."), "eat a little under daily energy use")
        self.fails(h, valid_plan(b, summary="Lift on most training days."), "must frame a recomposition")
        self.fails(h, valid_plan(b, habits=["Eat above maintenance"]), '"eat above" reads as a build')
        self.fails(h, valid_plan(b, summary="Lose fat while building muscle, then bulk."), '"bulk" reads as a build')

    def test_hold(self):
        b, h = self.hold_brief, self.hold_home
        food = "Protein " + protein_text(b) + "; eat about what holds your weight steady."
        plan = valid_plan(b, focus=["hold"], food=food, summary="Keep lifting and keep protein high.")
        out, code = check(h, plan)
        self.assertEqual(code, 0, out)
        self.fails(h, {**plan, "food": "Eat a little under your energy use, steady."}, 'food must not say "under"')
        self.fails(h, {**plan, "food": "Protein at every meal."}, "holds the weight steady")
        self.fails(h, {**plan, "focus": ["waist"]}, "the waist is not the priority")


LINEMAN = {
    "where": {"kind": "gym", "place": "Gold's Gym, Austin TX"},
    "equipment": {
        k: True for k in ("barbell_rack", "bench_flat", "cable_stack", "leg_press", "lat_pulldown", "rower", "sled")
    },
    "days_per_week": 4,
    "minutes_per_session": 90,
    "limits": "Right knee: old meniscus tear, deep squats hurt.",
    "experience": {"level": "3+", "note": ""},
}


class CatalogTest(unittest.TestCase):
    """D126: exercises come from data/exercises.json; it says what they need and load."""

    def test_the_brief_lists_only_what_the_setup_allows(self):
        _, b = ready_home()
        ids = {e["id"] for e in b["exercises"]}
        self.assertIn("db_goblet_squat", ids)
        self.assertNotIn("rower_steady", ids)
        self.assertNotIn("trap_bar_deadlift", ids)
        press = next(e for e in b["exercises"] if e["id"] == "barbell_overhead_press")
        self.assertEqual(press["loads_limit"], ["shoulder", "overhead"])

    def test_the_pack_lineman_plan(self):
        """The round-1 plan: "Trap-bar" without a trap bar, and rower intervals without a knee
        workaround, both fail; both pass once fixed."""
        home, b = home_with_setup(scenarios.mockup(), LINEMAN)
        rdl = exercise("barbell_rdl", "Trap-bar or barbell Romanian deadlift")
        rows = cardio("rower_intervals", "Rower intervals", minutes=12, effort="intervals", hard_s=60, easy_s=60)
        out, code = check(home, valid_plan(b, focus=["waist"], sessions=one_day(rdl, rows)))
        self.assertEqual(code, 1, out)
        self.assertIn(
            'exercise "Trap-bar or barbell Romanian deadlift" names "trap_bar" equipment,'
            " which Your setup does not have",
            out["reasons"],
        )
        self.assertIn(
            'exercise "Rower intervals" loads a limit in Your setup (knee): give a workaround', out["reasons"]
        )
        rdl["name"] = "Barbell Romanian deadlift"
        rows["workaround"] = "short strokes that keep the right knee from bending deeply"
        out, code = check(home, valid_plan(b, focus=["waist"], sessions=one_day(rdl, rows)))
        self.assertEqual(code, 0, out)
        b = save_profile(home, **{**LINEMAN, "equipment": {**LINEMAN["equipment"], "trap_bar": True}})
        rdl["name"] = "Trap-bar or barbell Romanian deadlift"
        out, code = check(home, valid_plan(b, focus=["waist"], sessions=one_day(rdl, rows)))
        self.assertEqual(code, 0, out)

    def test_names_find_their_equipment(self):
        from vitruvian import plan

        self.assertEqual(plan.named_equipment("Trap-bar deadlift"), ["trap_bar"])
        self.assertEqual(plan.named_equipment("Dumbbell bench press, partial range"), ["dumbbells"])
        self.assertEqual(plan.named_equipment("Goblet squat"), [])

    def test_the_catalog_is_well_formed(self):
        from vitruvian import profile

        cat = profile.exercises()
        self.assertGreaterEqual(len(cat), 100)
        keys, parts = set(profile.equipment_labels()), set(profile.body_parts())
        for e in cat.values():
            self.assertTrue(set(e["equipment"]) <= keys, e["id"])
            self.assertTrue(set(e["loads"]) <= parts, e["id"])
        for knee in (
            "barbell_back_squat",
            "db_lunge",
            "leg_press",
            "db_step_up",
            "rower_steady",
            "bike_steady",
            "outdoor_run",
        ):
            self.assertIn("knee", cat[knee]["loads"], knee)
        for shoulder in ("barbell_overhead_press", "db_shoulder_press", "dip"):
            self.assertIn("shoulder", cat[shoulder]["loads"], shoulder)
        for back in ("barbell_deadlift", "barbell_rdl", "kb_swing"):
            self.assertIn("lower_back", cat[back]["loads"], back)


BICEPS_GYM = {**HOME_GYM, "equipment": {**HOME_GYM["equipment"], "pullup_bar": True}, "limits": ""}


def biceps_over():
    """Hold priority (everything at ideal) with the flexed biceps 6 % over its ideal (D131)."""
    from oracle_vitruvian import RATIO

    arm = scenarios.entry("biceps_flexed", round(RATIO["biceps_flexed"] * scenarios.H74 * 1.06, 2), d(1))
    return scenarios.at_ideal() + [arm]


class OverIdealTest(unittest.TestCase):
    """D131: a site over its ideal keeps compound lifts and never gets isolation work or focus."""

    @classmethod
    def setUpClass(cls):
        cls.home, cls.brief = home_with_setup(biceps_over(), BICEPS_GYM)

    def plan(self, *exercises, focus=("hold",)):
        food = "Protein " + protein_text(self.brief) + "; eat about what holds it steady."
        return valid_plan(
            self.brief, focus=list(focus), sessions=one_day(*exercises), food=food, summary="Keep lifting."
        )

    def test_the_brief_marks_each_site(self):
        b = self.brief
        self.assertEqual(b["priority"], "hold")
        status = {s["id"]: s["status"] for s in b["sites"]}
        self.assertEqual(status["biceps_flexed"], "over")
        self.assertEqual(status["waist"], "at")
        curl = next(e for e in b["exercises"] if e["id"] == "db_curl")
        self.assertEqual((curl["targets"], curl["isolates_over_ideal"]), ("biceps_flexed", True))
        row = next(e for e in b["exercises"] if e["id"] == "db_one_arm_row")
        self.assertFalse(row["isolates_over_ideal"])

    def test_a_curl_is_refused_rows_and_pull_ups_are_not(self):
        out, code = check(self.home, self.plan(exercise("db_curl", "Dumbbell curl")))
        self.assertEqual(code, 1, out)
        self.assertIn(
            'exercise "Dumbbell curl" isolates biceps_flexed, which is over its ideal: use compound lifts',
            out["reasons"],
        )
        rows = exercise("db_one_arm_row", "One-arm dumbbell row")
        pulls = exercise("pull_up", "Pull-ups")
        out, code = check(self.home, self.plan(rows, pulls))
        self.assertEqual(code, 0, out)

    def test_an_over_site_is_never_focus(self):
        out, code = check(self.home, self.plan(exercise(), focus=("biceps_flexed",)))
        self.assertEqual(code, 1, out)
        self.assertIn('focus "biceps_flexed" is over its ideal: remove it; compound lifts maintain it', out["reasons"])

    def test_over_means_past_twice_the_allowable_error(self):
        from vitruvian import brief

        # the biceps' allowable error is 0.6 cm: over past 1.2 cm
        self.assertEqual(brief.site_status({"id": "biceps_flexed", "gap_cm": 1.25}, False), "over")
        self.assertEqual(brief.site_status({"id": "biceps_flexed", "gap_cm": 1.15}, False), "at")
        self.assertEqual(brief.site_status({"id": "biceps_flexed", "gap_cm": -2.0}, True), "under")


class DoseTest(unittest.TestCase):
    """D137: every lift states sets, reps, rest and reps in reserve; every cardio item minutes and
    effort; a session fits the setup's minutes with a 5-minute warm-up."""

    @classmethod
    def setUpClass(cls):
        cls.home, cls.brief = ready_home(equipment={**HOME_GYM["equipment"], "rower": True})

    def reasons(self, *exercises):
        out, code = check(self.home, valid_plan(self.brief, sessions=one_day(*exercises)))
        return code, out.get("reasons", [])

    def test_a_lift_needs_every_part(self):
        for key in ("sets", "reps", "rest_s", "rir"):
            ex = exercise()
            del ex[key]
            code, reasons = self.reasons(ex)
            self.assertEqual(code, 1, key)
            self.assertTrue(any(f"needs {key}" in r for r in reasons), reasons)
        code, reasons = self.reasons(exercise(reps=[10, 8]))
        self.assertIn("needs reps", " ".join(reasons))
        code, reasons = self.reasons(exercise(minutes=20))
        self.assertIn('exercise "Goblet squat": minutes is not part of a lift', reasons)

    def test_cardio_needs_minutes_and_effort(self):
        code, reasons = self.reasons(cardio("rower_steady", "Easy row", effort="hard"))
        self.assertIn("needs effort", " ".join(reasons))
        code, reasons = self.reasons(cardio("rower_intervals", "Row intervals", effort="intervals", hard_s=60))
        self.assertIn('exercise "Row intervals" needs easy_s', " ".join(reasons))
        row = cardio("rower_steady", "Easy row")
        del row["minutes"]
        self.assertIn("needs minutes", " ".join(self.reasons(row)[1]))
        self.assertEqual(self.reasons(cardio("rower_steady", "Easy row", sets=3))[0], 1)

    PLANK = {
        "id": "plank",
        "name": "Plank",
        "sets": 3,
        "seconds": 30,
        "rest_s": 60,
        "left_s": 10,
        "workaround": "on the forearms, elbows under the shoulders",
    }

    def test_a_hold_counts_its_seconds(self):
        code, reasons = self.reasons(self.PLANK)
        self.assertEqual(code, 0, reasons)
        self.assertIn("needs seconds", " ".join(self.reasons({**self.PLANK, "seconds": None})[1]))

    def test_a_timed_item_stops_with_seconds_left_never_reps_in_reserve(self):
        """D147, D180: planks, carries and holds state "N s in reserve"; plan-check refuses rir."""
        # a carry loads the shoulder (round 28), and this setup limits the left one
        carry = {
            "id": "db_farmer_carry",
            "name": "Farmer carry",
            "sets": 3,
            "seconds": 40,
            "rest_s": 60,
            "workaround": "arms long at your sides spare the shoulder",
        }
        for ex in ({**self.PLANK, "rir": 2}, {**carry, "rir": 2}, {**carry, "left_s": 10, "rir": 1}):
            code, reasons = self.reasons(ex)
            self.assertEqual(code, 1, ex)
            self.assertIn(
                f'exercise "{ex["name"]}": a timed item states its effort as left_s (N s in reserve), never rir',
                reasons,
            )
        self.assertEqual(self.reasons({**carry, "left_s": 10})[0], 0)
        no_left = dict(self.PLANK)
        del no_left["left_s"]
        for ex in (no_left, {**self.PLANK, "left_s": 0}, {**self.PLANK, "left_s": 30}, {**self.PLANK, "left_s": 5.5}):
            code, reasons = self.reasons(ex)
            self.assertEqual(code, 1, ex)
            self.assertIn('exercise "Plank" needs left_s (N s in reserve): a whole number from 1 to 29', reasons)
        self.assertEqual(self.reasons({**self.PLANK, "left_s": 29})[0], 0)
        self.assertEqual(self.reasons({**self.PLANK, "left_s": 1})[0], 0)
        lift_left = exercise(left_s=2)
        self.assertIn('exercise "Goblet squat": left_s is not part of a lift', self.reasons(lift_left)[1])

    def test_an_accepted_format_4_hold_shows_without_reps_in_reserve(self):
        from vitruvian import profile, views_plan

        old = {"format": 4, "sessions": [{"name": "Day 1", "exercises": [{**self.PLANK, "rir": 2}]}]}
        del old["sessions"][0]["exercises"][0]["left_s"]
        shown = views_plan._sessions(old, 60)[0]
        self.assertEqual(shown["exercises"][0]["prescription"], "3 × 30 s · rest 60 s")
        self.assertEqual(shown["minutes"], "about 10 of your 60 min, warm-up included")
        self.assertIn("plank", profile.exercises())

    def test_the_session_fits_the_setup(self):
        """sets × (reps × 4 s + rest) + cardio minutes + 5 min against the setup's 60 minutes."""
        exact = exercise(sets=10, reps=30, rest_s=210)  # 10 × (120 + 210) s = 55 min, + 5 = 60
        self.assertEqual(self.reasons(exact)[0], 0)
        code, reasons = self.reasons({**exact, "rest_s": 211})
        self.assertEqual(code, 1)
        self.assertIn('sessions[0] ("Day 1") takes about 61 min with the warm-up: Your setup allows 60 min', reasons)
        self.assertEqual(self.reasons(cardio("rower_steady", "Easy row", minutes=55))[0], 0)
        self.assertEqual(self.reasons(cardio("rower_steady", "Easy row", minutes=56))[0], 1)
        # a range counts its top
        self.assertEqual(self.reasons(exercise(sets=10, reps=[20, 30], rest_s=211))[0], 1)

    def test_the_plan_tab_states_the_dose(self):
        self.assertEqual(
            dose.text({"sets": 4, "reps": [6, 8], "rest_s": 120, "rir": 2}, "lift"),
            "4 × 6–8 reps · rest 120 s · 2 reps in reserve",
        )
        self.assertEqual(
            dose.text({"minutes": 15, "effort": "intervals", "hard_s": 60, "easy_s": 90}, "cardio"),
            "15 min · 6 rounds of 60 s hard, 90 s easy",
        )
        self.assertEqual(dose.text({"minutes": 30, "effort": "easy"}, "cardio"), "30 min · easy pace (full sentences)")
        self.assertEqual(
            dose.text({"sets": 3, "reps": 12, "rest_s": 60, "rir": 1}, "lift"),
            "3 × 12 reps · rest 60 s · 1 rep in reserve",
        )
        self.assertEqual(
            dose.text({"sets": 3, "seconds": 30, "rest_s": 60, "left_s": 10}, "hold"),
            "3 × 30 s · rest 60 s · 10 s in reserve",
        )

    def test_long_intervals_read_in_minutes(self):
        """ "240 s hard, 180 s easy" asked the reader to divide (Stage 8, P3)."""
        got = dose.text({"minutes": 21, "effort": "intervals", "hard_s": 240, "easy_s": 180}, "cardio")
        self.assertEqual(got, "21 min · 3 rounds of 4 min hard, 3 min easy")

    def test_a_minute_or_a_part_of_one_stays_in_seconds(self):
        got = dose.text({"minutes": 15, "effort": "intervals", "hard_s": 60, "easy_s": 150}, "cardio")
        self.assertEqual(got, "14 min · 4 rounds of 60 s hard, 150 s easy")

    def test_two_minutes_is_where_minutes_start(self):
        got = dose.text({"minutes": 12, "effort": "intervals", "hard_s": 120, "easy_s": 90}, "cardio")
        self.assertEqual(got, "10 min 30 s · 3 rounds of 2 min hard, 90 s easy")

    def test_the_rounds_are_worked_out_here(self):
        """ "The person must do the arithmetic to find four rounds" (Stage 8, P4 and P1)."""
        got = dose.text({"minutes": 16, "effort": "intervals", "hard_s": 120, "easy_s": 120}, "cardio")
        self.assertEqual(got, "16 min · 4 rounds of 2 min hard, 2 min easy")

    def test_p4s_line_adds_up(self):
        """ "14 min · about 4 rounds" of a 4-minute round didn't (round 9, P4): 3 rounds fit, in 12 min."""
        got = dose.text({"minutes": 14, "effort": "intervals", "hard_s": 120, "easy_s": 120}, "cardio")
        self.assertEqual(got, "12 min · 3 rounds of 2 min hard, 2 min easy")

    def test_only_whole_rounds_count_and_the_line_never_says_about(self):
        got = dose.text({"minutes": 20, "effort": "intervals", "hard_s": 240, "easy_s": 180}, "cardio")
        self.assertEqual(got, "14 min · 2 rounds of 4 min hard, 3 min easy")

    def test_part_of_a_minute_is_said_exactly(self):
        got = dose.text({"minutes": 9, "effort": "intervals", "hard_s": 30, "easy_s": 70}, "cardio")
        self.assertEqual(got, "8 min 20 s · 5 rounds of 30 s hard, 70 s easy")

    def test_under_a_minute_reads_in_seconds(self):
        got = dose.text({"minutes": 1, "effort": "intervals", "hard_s": 20, "easy_s": 20}, "cardio")
        self.assertEqual(got, "40 s · 1 round of 20 s hard, 20 s easy")

    def test_one_round_reads_as_one(self):
        got = dose.text({"minutes": 7, "effort": "intervals", "hard_s": 240, "easy_s": 180}, "cardio")
        self.assertEqual(got, "7 min · 1 round of 4 min hard, 3 min easy")

    def test_a_round_longer_than_the_minutes_is_still_one_and_says_its_own_time(self):
        got = dose.text({"minutes": 2, "effort": "intervals", "hard_s": 240, "easy_s": 180}, "cardio")
        self.assertEqual(got, "7 min · 1 round of 4 min hard, 3 min easy")

    def test_the_time_and_the_rounds_agree_on_every_dose(self):
        """One rule: the line's time is its rounds times the round, whatever the agent wrote."""
        for minutes, hard, easy in itertools.product((1, 7, 14, 15, 25, 60), (15, 30, 60, 120, 240), (20, 60, 90, 180)):
            ex = {"minutes": minutes, "effort": "intervals", "hard_s": hard, "easy_s": easy}
            text = dose.text(ex, "cardio")
            self.assertNotIn("about", text)
            shown = re.match(r"(?:(\d+) min)? ?(?:(\d+) s)? · (\d+) rounds?", text)
            seconds = int(shown[1] or 0) * 60 + int(shown[2] or 0)
            self.assertEqual(seconds, int(shown[3]) * (hard + easy), text)

    def test_the_session_counts_what_the_line_says(self):
        """So "about 44 of your 45 min" adds up with the lines above it."""
        ex = {"minutes": 14, "effort": "intervals", "hard_s": 120, "easy_s": 120}
        self.assertEqual(dose.minutes(ex, "cardio"), 12)
        ex = {"minutes": 12, "effort": "intervals", "hard_s": 120, "easy_s": 90}
        self.assertEqual(dose.minutes(ex, "cardio"), 10.5)

    def test_a_steady_effort_counts_its_minutes(self):
        self.assertEqual(dose.minutes({"minutes": 14, "effort": "easy"}, "cardio"), 14)


MINIMAL_TOWN = {
    "where": {"kind": "home", "place": "Duluth, MN"},
    "equipment": {"bands": True, "dumbbells": {"weights": "5–25"}, "outdoor_route": True},
    "days_per_week": 3,
    "minutes_per_session": 30,
    "limits": "",
    "experience": {"level": "1-3", "note": ""},
}


class HabitsAndWeatherTest(unittest.TestCase):
    def test_d127_habits_without_time_framing(self):
        home, b = ready_home()
        out, code = check(home, valid_plan(b, habits=["Walk after dinner this week"]))
        self.assertEqual(code, 1, out)
        self.assertTrue(any("schedule word in a habit: this week" in r for r in out["reasons"]))
        check(home, valid_plan(b))
        card = helpers.run(home, "card")[0]
        # with no days named, the missed day's line beside it (round 71)
        self.assertEqual(card["plan"]["habits"], ["Walk after dinner", MISSED_DAY])
        plan_qml = text_of("qml", "views", "Plan.qml")
        self.assertIn('text: "Habits"', plan_qml)
        self.assertNotIn("This week", plan_qml)

    def test_d128_an_outdoor_item_needs_a_bad_weather_alternative(self):
        home, b = home_with_setup(scenarios.mockup(), MINIMAL_TOWN)
        self.assertEqual(b["town"], "Duluth, MN")
        walk = cardio("outdoor_brisk_walk", "Outdoor brisk walk")
        out, code = check(home, valid_plan(b, focus=["waist"], sessions=one_day(walk)))
        self.assertEqual(code, 1, out)
        self.assertIn('exercise "Outdoor brisk walk" is outdoors: give one bad_weather alternative', out["reasons"])
        walk["bad_weather"] = "in snow or ice: the band circuit at home instead"
        out, code = check(home, valid_plan(b, focus=["waist"], sessions=one_day(walk)))
        self.assertEqual(code, 0, out)
        card = helpers.run(home, "card")[0]
        self.assertEqual(card["plan"]["sessions"][0]["exercises"][0]["bad_weather"], walk["bad_weather"])

    def test_no_town_no_alternative_needed(self):
        home, b = home_with_setup(scenarios.mockup(), {**MINIMAL_TOWN, "where": {"kind": "home", "place": ""}})
        walk = cardio("outdoor_brisk_walk", "Outdoor brisk walk")
        out, code = check(home, valid_plan(b, focus=["waist"], sessions=one_day(walk)))
        self.assertEqual(code, 0, out)


def text_of(*parts):
    with open(os.path.join(helpers.REPO, *parts), encoding="utf-8") as f:
        return f.read()


class SetupInPlaceTest(unittest.TestCase):
    """D124: Your setup lives in the Plan tab, read as QML text (no live shell in tests)."""

    def test_make_a_plan_with_no_setup_opens_it_first(self):
        panel = text_of("qml", "Panel.qml")
        self.assertIn(
            "if (justSaved !== true && root.card !== null && root.card.plan"
            ' && !root.card.plan.setup.ready && root.card.plan.stop === "") {',
            panel,
        )
        self.assertIn("root.startAfterSave = true;", panel)
        # Save starts the plan without re-reading the old card (live, 2026-10-31)
        self.assertIn("root.coach(true);", panel)
        self.assertIn('root.go("setup");', panel)
        # Save starts the plan when Make a plan opened the setup
        self.assertIn("if (root.startAfterSave) {", panel)

    def test_edit_setup_swaps_the_tab_in_place(self):
        plan = text_of("qml", "views", "Plan.qml")
        self.assertIn("active: root.editing && root.plan !== null", plan)
        self.assertIn("sourceComponent: SetupForm {", plan)
        self.assertIn('onClicked: root.host.go("setup")', plan)
        self.assertIn("readonly property bool active: !root.editing", plan)
        panel = text_of("qml", "Panel.qml")
        self.assertNotIn('"id": "setup"', panel, "not a new tab")
        self.assertIn('"plan": "Plan"', panel)
        form = text_of("qml", "views", "SetupForm.qml")
        self.assertIn("root.setup.presets[id].forEach", form, "a kind starts from its preset")
        self.assertIn("root.host.saveSetup(", form)

    def test_the_menu_opens_the_setup_when_none_is_saved(self):
        # the row opens the window on Make a plan's question (round 69), which opens Your setup first, as the tab does
        self.assertIn('root.openWindow("plan", "coach");', text_of("qml", "BarWidget.qml"))
        panel = text_of("qml", "Panel.qml")
        self.assertIn("if (result && result.setup === true) {", panel)
        self.assertIn("root.startAfterSave = true;", panel)


class NoInterviewTest(unittest.TestCase):
    def test_the_skill_asks_nothing(self):
        skill = text_of("agents", "skills", "vitruvian-coach", "SKILL.md")
        # D158 brings back a named gym's web lookup, but never the interview's "confirm or correct"
        for gone in ("Where do you train", "Anything changed", "interview", "profile-save", "confirm or correct", "?"):
            self.assertNotIn(gone, skill)
        self.assertIn("Ask the user nothing.", skill)


class NoAdherenceTest(unittest.TestCase):
    """D122, D124: Vitruvian does not uphold the plan: no logging, tracking, prompts or reminders."""

    WORDS = (
        "adherence",
        "streak",
        "remind",
        "logged",
        "workout_log",
        "meal",
        "did_you",
        "completed",
        "skipped_session",
    )

    def keys(self, x, out):
        if isinstance(x, dict):
            for k, v in x.items():
                out.append(k.lower())
                self.keys(v, out)
        elif isinstance(x, list):
            for v in x:
                self.keys(v, out)
        return out

    def test_no_field_verb_or_prompt_tracks_the_plan(self):
        home, b = ready_home()
        check(home, valid_plan(b))
        card, _ = helpers.run(home, "card")
        keys = self.keys(card, [])
        for word in self.WORDS:
            self.assertFalse([k for k in keys if word in k], word)
        from vitruvian import cli

        words = ("workout", "meal", "done", "train", "remind")
        self.assertFalse([v for v in cli.verbs() if any(w in v for w in words)])
        for parts in (("qml", "QuickView.qml"), ("qml", "BarDropdown.qml"), ("qml", "views", "Plan.qml")):
            text = text_of(*parts).lower()
            for phrase in ("did you train", "log your workout", "log a workout", "mark as done", "reminder"):
                self.assertNotIn(phrase, text)


class AgentTestTest(unittest.TestCase):
    def test_prints_the_launch_then_sees_the_file(self):
        home = helpers.new_home()
        out, code = helpers.run(home, "agent-test")
        self.assertEqual((code, out["launched"]), (0, False))
        self.assertIn("agent-test.json", out["command"][-1])
        status, _ = helpers.run(home, "agent-test", "status")
        self.assertEqual(status["state"], "waiting")
        with open(os.path.join(home, "agent-test.json"), "w") as f:
            f.write('{"ok":true}')
        status, _ = helpers.run(home, "agent-test", "status")
        self.assertEqual(status["state"], "passed")

    def test_status_creates_nothing(self):
        home = helpers.new_home()
        out, _ = helpers.run(home, "agent-test", "status")
        self.assertEqual(out["state"], "none")
        self.assertFalse(os.path.exists(home))


if __name__ == "__main__":
    unittest.main()


NAMED_GYM = {
    **HOME_GYM,
    "where": {"kind": "gym", "place": "Gold's Gym, Austin TX"},
    "equipment": {"barbell_rack": True, "bench_flat": True, "dumbbells": {"weights": "5–50"}},
    "limits": "",
}
SLED_LINE = "Your gym's site lists a sled; tick it in Your setup to add sled work"


class GymOrHomeTest(unittest.TestCase):
    """D158: where you train is Gym or Home; labels per choice; a named gym may get one
    suggestion line, and exercises still use only ticked equipment."""

    def _saved_as(self, kind):
        home = coach_home()
        save_profile(home)
        path = os.path.join(home, "training-profile.json")
        saved = read(home, "training-profile.json")
        saved["where"]["kind"] = kind
        with open(path, "w", encoding="utf-8") as f:
            json.dump(saved, f)
        return home, saved

    def test_minimal_and_none_read_as_home_with_their_equipment(self):
        for kind in ("minimal", "none"):
            with self.subTest(kind=kind):
                home, saved = self._saved_as(kind)
                setup = helpers.run(home, "card")[0]["plan"]["setup"]
                self.assertEqual(setup["values"]["kind"], "home")
                self.assertEqual(
                    setup["values"]["equipment"], {"barbell_rack": "", "bench_flat": "", "dumbbells": "5–50"}
                )
                helpers.run(home, "plan-brief")
                brief_prof = read(home, "plan-brief.json")["training_profile"]
                self.assertEqual(brief_prof["where"]["kind"], "home")
                self.assertEqual(brief_prof["equipment"], saved["equipment"])
                line = helpers.run(home, "card")[0]["plan"]["profile_line"]
                self.assertTrue(line.startswith("Home: barbell, rack, flat bench, dumbbells 5–50 lb"), line)

    def test_minimal_and_none_are_no_longer_choices(self):
        home = coach_home()
        for kind in ("minimal", "none", "commercial"):
            with self.subTest(kind=kind):
                out, code = profile_save(home, {**HOME_GYM, "where": {"kind": kind}})
                self.assertEqual(code, 1, out)
        setup = helpers.run(home, "card")[0]["plan"]["setup"]
        self.assertEqual([k["id"] for k in setup["kinds"]], ["gym", "home"])
        self.assertEqual(set(setup["presets"]), {"gym", "home"})

    def test_the_text_box_label_follows_the_choice(self):
        setup = helpers.run(coach_home(), "card")[0]["plan"]["setup"]
        self.assertEqual(setup["place_label"], {"gym": "Gym name and town", "home": "Town (optional)"})
        self.assertEqual(setup["place_hint"], {"gym": "e.g. Gold's Gym, Austin, TX", "home": "e.g. Austin, TX"})
        boxes = {e["id"]: e["weights_label"] for e in setup["equipment"] if e["weights"]}
        self.assertEqual(
            boxes, {"dumbbells": "Dumbbells · Weights you have", "kettlebells": "Kettlebells · Weights you have"}
        )
        self.assertNotIn("max", setup["labels"])
        form = text_of("qml", "views", "SetupForm.qml")
        self.assertIn("root.setup.place_label[root.kind]", form)
        self.assertIn('placeholder: root.kind !== "" && root.setup ? root.setup.place_hint[root.kind]', form)
        self.assertIn("text: weightsBox.modelData.weights_label", form)

    def test_the_brief_carries_the_gym_name(self):
        _, b = home_with_setup(scenarios.mockup(), NAMED_GYM)
        self.assertEqual(b["gym"], "Gold's Gym, Austin TX")
        _, b = home_with_setup(scenarios.mockup(), HOME_GYM)
        self.assertEqual(b["gym"], "")

    def test_unticked_gym_equipment_in_an_exercise_still_fails(self):
        home, b = home_with_setup(scenarios.mockup(), NAMED_GYM)
        sled = {"id": "sled_push", "name": "Sled push", "sets": 3, "seconds": 30, "rest_s": 90, "left_s": 10}
        sled.update(workaround="", bad_weather="")
        out, code = check(home, valid_plan(b, focus=["waist"], sessions=one_day(sled), suggestion=SLED_LINE))
        self.assertEqual(code, 1, out)
        self.assertTrue(any("sled" in r for r in out["reasons"]), out["reasons"])

    def test_a_suggestion_line_passes_and_shows(self):
        home, b = home_with_setup(scenarios.mockup(), NAMED_GYM)
        out, code = check(home, valid_plan(b, focus=["waist"], suggestion=SLED_LINE))
        self.assertEqual(code, 0, out)
        card = helpers.run(home, "card")[0]
        self.assertEqual(card["plan"]["suggestion"], SLED_LINE)
        self.assertIn("secs.source.suggestion", text_of("qml", "views", "Plan.qml"))

    def test_the_suggestion_paints_with_the_agents_summary_not_under_food(self):
        """Under Food it read as advice on food (round 9, P3); it is the agent's words, so it sits with the agent's
        summary under "Written by your agent", never in Vitruvian's header (round 40, H2)."""
        qml = text_of("qml", "views", "Plan.qml")
        sections = qml.split("component Sections: Column {", 1)[1].split("\n    // ---- every row", 1)[0]
        summary = sections.split('text: "Summary"', 1)[1]
        self.assertIn("secs.source.suggestion", summary)
        self.assertNotIn("suggestion", qml.split("id: header", 1)[1].split('objectName: "plan-body"', 1)[0])

    def test_a_suggestion_names_only_unticked_gear_for_a_named_gym(self):
        home, b = home_with_setup(scenarios.mockup(), NAMED_GYM)
        for line, why in (
            ("Your gym's site lists dumbbells; tick them in Your setup", "which Your setup already has"),
            ("Your gym looks well equipped", "names no equipment"),
            ("Your gym has a sled\nand a rower", "one line"),
        ):
            with self.subTest(line=line):
                out, code = check(home, valid_plan(b, focus=["waist"], suggestion=line))
                self.assertEqual(code, 1, out)
                self.assertTrue(any(why in r for r in out["reasons"]), out["reasons"])
        home, b = home_with_setup(scenarios.mockup(), HOME_GYM)
        out, code = check(home, valid_plan(b, focus=["waist"], suggestion=SLED_LINE))
        self.assertEqual(code, 1, out)
        self.assertIn("suggestion is only for a named gym: leave it empty", out["reasons"])


GYM_LIST = {
    **HOME_GYM,
    "where": {"kind": "gym", "place": "Gold's Gym, Austin TX"},
    "limits": "",
}


class GymGridTest(unittest.TestCase):
    """D159: a gym shows only its name and uses the standard list; "Edit equipment ›" reveals the
    grid; switching between Gym and Home clears the box."""

    def _gym(self, drop=()):
        from vitruvian import profile

        equipment = {k: True for k in profile.commercial_gym() if k not in drop}
        return home_with_setup(scenarios.mockup(), {**GYM_LIST, "equipment": equipment})

    def test_a_gym_saves_the_standard_list_with_no_grid(self):
        from vitruvian import profile

        home, b = self._gym()
        self.assertEqual(set(b["training_profile"]["equipment"]), set(profile.commercial_gym()))
        setup = helpers.run(home, "card")[0]["plan"]["setup"]
        self.assertFalse(setup["values"]["equipment_open"])
        self.assertEqual(setup["labels"]["edit_equipment"], "Edit gym equipment ›")
        form = text_of("qml", "views", "SetupForm.qml")
        self.assertIn('visible: root.kind === "home" || (root.kind === "gym" && root.equipmentOpen)', form)
        self.assertIn('visible: root.kind === "gym" && !root.equipmentOpen', form)
        self.assertIn("onClicked: root.equipmentOpen = true", form)

    def test_edit_equipment_removes_a_rower_and_the_plan_cannot_use_it(self):
        home, b = self._gym(drop=("rower",))
        self.assertNotIn("rower_steady", {e["id"] for e in b["exercises"]})
        self.assertTrue(helpers.run(home, "card")[0]["plan"]["setup"]["values"]["equipment_open"])
        row = cardio("rower_steady", "Rower steady")
        out, code = check(home, valid_plan(b, focus=["waist"], sessions=one_day(row)))
        self.assertEqual(code, 1, out)
        self.assertIn('exercise "Rower steady" needs "rower", which Your setup does not have', out["reasons"])
        home, b = self._gym()
        out, code = check(home, valid_plan(b, focus=["waist"], sessions=one_day(row)))
        self.assertEqual(code, 0, out)

    def test_home_is_never_open_and_switching_clears_the_box(self):
        home = coach_home()
        save_profile(home)
        self.assertFalse(helpers.run(home, "card")[0]["plan"]["setup"]["values"]["equipment_open"])
        form = text_of("qml", "views", "SetupForm.qml")
        pick = form[form.index("function pickKind(id)") : form.index("function toggle(id)")]
        self.assertIn('placeField.text = "";', pick)
        self.assertIn("root.equipmentOpen = false;", pick)
        load = form[form.index("function load()") : form.index("function pickKind(id)")]
        self.assertNotIn("pickKind", load)


NEW_KEYS = (
    "smith_machine",
    "plyo_box",
    "medicine_ball",
    "jump_rope",
    "stair_climber",
    "elliptical",
    "battle_ropes",
    "suspension_trainer",
)


class GymLineTest(unittest.TestCase):
    """D163: a standard gym's summary reads "Gym: <name and town> · standard equipment", listing
    only what was removed or added."""

    def line(self, equipment):
        from vitruvian import profile

        home = coach_home()
        setup = {**HOME_GYM, "where": {"kind": "gym", "place": "Gold's Gym, Austin TX"}, "equipment": equipment}
        out, code = profile_save(home, setup)
        self.assertEqual(code, 0, out)
        return helpers.run(home, "card")[0]["plan"]["profile_line"], profile.commercial_gym()

    def test_the_standard_list(self):
        from vitruvian import profile

        line, _ = self.line(dict.fromkeys(profile.commercial_gym(), True))
        self.assertEqual(
            line, "Gym: Gold's Gym, Austin TX · standard equipment · 4 days a week · 60 min · left shoulder"
        )

    def test_removed_and_added(self):
        from vitruvian import profile

        gear = {k: True for k in profile.commercial_gym() if k != "rower"}
        gear["kettlebells"] = {"weights": "53"}
        gear["other"] = {"text": "GHD"}
        line, _ = self.line(gear)
        self.assertEqual(
            line,
            "Gym: Gold's Gym, Austin TX · standard equipment without rower, plus kettlebell 53 lb, GHD"
            " · 4 days a week · 60 min · left shoulder",
        )

    def test_home_still_lists_its_gear(self):
        home, _ = ready_home()
        self.assertTrue(helpers.run(home, "card")[0]["plan"]["profile_line"].startswith("Home: barbell"))


class NewEquipmentTest(unittest.TestCase):
    """D159: eight equipment keys, each with catalog exercises and the joints they load."""

    def test_new_keys_have_exercises(self):
        from vitruvian import profile

        cat = profile.exercises().values()
        parts = set(profile.body_parts())
        for key in NEW_KEYS:
            with self.subTest(key=key):
                self.assertIn(key, profile.equipment_labels())
                mine = [e for e in cat if key in e["equipment"]]
                self.assertGreaterEqual(len(mine), 2)
                for e in mine:
                    self.assertTrue(e["loads"] and set(e["loads"]) <= parts, e["id"])
                    self.assertEqual(profile.exercises()[e["id"]], e)
                self.assertTrue(profile.equipment_words()[key])

    def test_the_commercial_list_gains_three(self):
        from vitruvian import profile

        gym = profile.commercial_gym()
        for key in ("smith_machine", "stair_climber", "elliptical"):
            self.assertIn(key, gym)
        for key in ("plyo_box", "medicine_ball", "jump_rope", "battle_ropes", "suspension_trainer"):
            self.assertNotIn(key, gym)

    def test_a_catalog_name_names_only_its_own_equipment(self):
        from vitruvian import plan, profile

        for e in profile.exercises().values():
            self.assertTrue(set(plan.named_equipment(e["name"])) <= set(e["equipment"]), e["id"])
        self.assertEqual(plan.named_equipment("Smith machine squat"), ["smith_machine"])
        self.assertEqual(plan.named_equipment("Leg press machine"), ["leg_press", "machines_other"])

    def test_a_home_smith_machine_plans_its_squat(self):
        setup = {**HOME_GYM, "equipment": {"smith_machine": True}, "limits": ""}
        home, b = home_with_setup(scenarios.mockup(), setup)
        squat = exercise("smith_machine_squat", "Smith machine squat")
        out, code = check(home, valid_plan(b, focus=["waist"], sessions=one_day(squat)))
        self.assertEqual(code, 0, out)
        jump = exercise("box_jump", "Box jump", reps=5)
        out, code = check(home, valid_plan(b, focus=["waist"], sessions=one_day(jump)))
        self.assertIn('exercise "Box jump" needs "plyo_box", which Your setup does not have', out["reasons"])


OTHER_GEAR = {**HOME_GYM, "equipment": {**HOME_GYM["equipment"], "other": {"text": "GHD, landmine"}}}


def other(item="GHD", name="GHD back extension", loads=("lower_back", "hip"), **over):
    ex = exercise("other", name, item=item, kind="lift", loads=list(loads))
    ex.update(over)
    return ex


class OtherEquipmentTest(unittest.TestCase):
    """D159: "other" has its own line; the agent may use it outside the catalog, and Vitruvian
    checks the item, the declared loads against the limits, and the dose."""

    def test_the_line_is_saved_and_the_brief_carries_it(self):
        home, b = home_with_setup(scenarios.mockup(), OTHER_GEAR)
        self.assertEqual(b["other_equipment"], "GHD, landmine")
        self.assertEqual(b["training_profile"]["equipment"]["other"], {"text": "GHD, landmine"})
        plan_card = helpers.run(home, "card")[0]["plan"]
        self.assertEqual(plan_card["setup"]["values"]["equipment"]["other"], "GHD, landmine")
        row = next(e for e in plan_card["setup"]["equipment"] if e["id"] == "other")
        self.assertEqual((row["text"], row["text_hint"]), (True, "e.g. GHD, landmine"))
        self.assertIn("dumbbells 5–50 lb, GHD, landmine · 4 days", plan_card["profile_line"])
        self.assertIn('"text": root.ticked[e.id]', text_of("qml", "views", "SetupForm.qml"))

    def test_an_exercise_using_a_listed_item_passes_and_shows(self):
        home, b = home_with_setup(scenarios.mockup(), OTHER_GEAR)
        # under Limits an item of the user's own says what it spares (round 28, review #15)
        ghd = other(item="ghd", workaround="arms crossed on the chest spare the shoulder")
        out, code = check(home, valid_plan(b, focus=["waist"], sessions=one_day(ghd)))
        self.assertEqual(code, 0, out)
        ex = helpers.run(home, "card")[0]["plan"]["sessions"][0]
        self.assertEqual(ex["exercises"][0]["gear"], "ghd")
        self.assertEqual(ex["exercises"][0]["prescription"], "3 × 8–10 reps · rest 90 s · 2 reps in reserve")
        self.assertTrue(ex["minutes"].startswith("about "), ex["minutes"])

    def test_an_item_not_in_the_line_fails(self):
        home, b = home_with_setup(scenarios.mockup(), OTHER_GEAR)
        out, code = check(home, valid_plan(b, focus=["waist"], sessions=one_day(other(item="reverse hyper"))))
        self.assertEqual(code, 1, out)
        self.assertIn(
            'exercise "GHD back extension": "reverse hyper" is not in Your setup\'s "other" line (GHD, landmine)',
            out["reasons"],
        )
        home, b = home_with_setup(scenarios.mockup(), HOME_GYM)
        out, code = check(home, valid_plan(b, focus=["waist"], sessions=one_day(other())))
        self.assertEqual(code, 1, out)
        self.assertTrue(any("needs equipment in Your setup's" in r for r in out["reasons"]), out["reasons"])

    def test_under_a_limit_its_declared_loads_need_a_workaround_too(self):
        """Round 28, review #15 (bench C03q): a landmine press declared as loading only the hip, under a shoulder
        limit, no longer passes with limits ✓: an item of the user's own says what it spares."""
        home, b = home_with_setup(scenarios.mockup(), OTHER_GEAR)
        press = other(item="landmine", name="Landmine press", loads=("hip",))
        out, code = check(home, valid_plan(b, focus=["waist"], sessions=one_day(press)))
        self.assertEqual(code, 1, out)
        self.assertTrue(any('"Landmine press" loads a limit in Your setup' in r for r in out["reasons"]), out)

    def test_a_limited_joint_needs_a_workaround(self):
        home, b = home_with_setup(scenarios.mockup(), OTHER_GEAR)
        press = other(item="landmine", name="Landmine press", loads=("shoulder", "elbow"))
        out, code = check(home, valid_plan(b, focus=["waist"], sessions=one_day(press)))
        self.assertEqual(code, 1, out)
        self.assertIn(
            'exercise "Landmine press" loads a limit in Your setup (shoulder): give a workaround', out["reasons"]
        )
        press["workaround"] = "the angled path keeps the left shoulder below overhead"
        out, code = check(home, valid_plan(b, focus=["waist"], sessions=one_day(press)))
        self.assertEqual(code, 0, out)

    def test_declarations_are_checked(self):
        home, b = home_with_setup(scenarios.mockup(), OTHER_GEAR)
        for ex, why in (
            (other(kind="sprint"), "needs kind: lift, hold or cardio"),
            (other(loads=()), "needs loads"),
            (other(loads=("spleen",)), "needs loads"),
            (other(item=""), "needs item"),
            (other(rir=None), "needs rir"),
            (exercise(item="GHD"), 'item is only for an exercise with id "other"'),
            (exercise(loads=["hip"]), 'loads is only for an exercise with id "other"'),
        ):
            with self.subTest(why=why):
                out, code = check(home, valid_plan(b, focus=["waist"], sessions=one_day(ex)))
                self.assertEqual(code, 1, out)
                self.assertTrue(any(why in r for r in out["reasons"]), out["reasons"])

    def test_the_name_still_names_only_owned_gear(self):
        home, b = home_with_setup(scenarios.mockup(), OTHER_GEAR)
        sled = other(item="landmine", name="Landmine sled push", loads=("knee",))
        out, code = check(home, valid_plan(b, focus=["waist"], sessions=one_day(sled)))
        self.assertIn(
            'exercise "Landmine sled push" names "sled" equipment, which Your setup does not have', out["reasons"]
        )


# where the brief carries each dictionary group (D160): a new group needs a carrier here
BRIEF_CARRIERS = {
    "body": ("sites", "body_measures"),
    "fitness": ("fitness",),
    "daily": ("wearables_30_days",),
    "labs": ("labs",),
}
# one wearable row stands for two metrics
ROW_METRICS = {"bp": ("bp_systolic", "bp_diastolic")}


def every_metric():
    """One value for every dictionary metric (the tape at its ideal, the rest mid-bounds in its
    canonical unit), plus one result outside the dictionary, saved before D163."""
    from vitruvian import dictionary

    rows = scenarios.full_tape(scenarios.H74, 1.0, 1)
    for m in dictionary.metrics():
        if m["id"] in dictionary.TAPE_SITES:
            continue
        lo, hi = m["bounds"]
        rows.append(helpers.entry(m["id"], round((lo + hi) / 2, 1), d(1), unit=m["canonical_unit"]))
    odd = helpers.entry(None, 9.1, d(4), "document", unit="umol/L", label="HOMOCYSTEINE", lab_range="5–15")
    return scenarios.height_only() + rows + [odd]


def carried(b):
    """The metric ids the brief carries a value for."""
    ids = set()
    for key in ("sites", "body_measures", "fitness", "wearables_30_days", "labs"):
        for row in b[key]:
            if row.get("you", row.get("latest", row.get("as_written"))) is not None:
                ids.update(ROW_METRICS.get(row["id"], (row["id"],)))
    return ids


class CompleteBriefTest(unittest.TestCase):
    """D160: Vitruvian is the index; the brief carries all of it for the agent."""

    def test_every_metric_with_a_value_is_in_the_brief(self):
        from vitruvian import dictionary

        home = helpers.new_home()
        helpers.write_index(home, every_metric())
        out, code = helpers.run(home, "plan-brief")
        self.assertEqual(code, 0, out)
        b = read(home, "plan-brief.json")
        self.assertEqual(set(dictionary.GROUPS), set(BRIEF_CARRIERS), "a new group needs a brief carrier")
        missing = sorted({m["id"] for m in dictionary.metrics()} - carried(b))
        self.assertEqual(missing, [], "metrics with a value the brief does not carry")
        # D163: a result outside the dictionary stays in the file, never in the brief
        self.assertNotIn("other_results", b)
        self.assertNotIn("HOMOCYSTEINE", json.dumps(b))

    def test_each_lab_carries_its_role_and_note(self):
        """D163: the brief carries each lab's role and the evidence note for the agent."""
        home = helpers.new_home()
        helpers.write_index(home, every_metric())
        helpers.run(home, "plan-brief")
        labs = {r["id"]: r for r in read(home, "plan-brief.json")["labs"]}
        self.assertEqual(
            (labs["egfr"]["role"], labs["tsh"]["role"], labs["ldl_c"]["role"]), ("gate", "gate", "outcome")
        )
        self.assertEqual(labs["lpa_molar"]["role"], "context")
        self.assertIn("prefer eGFR-cystatin C", labs["egfr"].get("note", ""))
        self.assertEqual(labs["ldl_c"].get("note"), "The main target in cholesterol guidelines.")

    def test_every_date_is_iso(self):
        """D163: every date in plan-brief.json is YYYY-MM-DD, labs and wearables included."""
        import re

        home = helpers.new_home()
        helpers.write_index(home, every_metric())
        profile_save(home, HOME_GYM)
        helpers.run(home, "plan-brief")
        b = read(home, "plan-brief.json")
        month = re.compile(r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2}\b")

        def walk(x, where):
            if isinstance(x, dict):
                for k, val in x.items():
                    if k in ("date", "start_date") and val is not None:
                        self.assertRegex(val, r"^\d{4}-\d{2}-\d{2}$", f"{where}.{k}")
                    walk(val, f"{where}.{k}")
            elif isinstance(x, list):
                for i, val in enumerate(x):
                    walk(val, f"{where}[{i}]")
            elif isinstance(x, str):
                self.assertIsNone(month.search(x), f"{where}: {x}")

        walk(b, "brief")
        self.assertTrue(b["labs"] and all(r["date"] == "2026-10-29" for r in b["labs"]), b["labs"])
        self.assertTrue(all(r["date"] == "2026-10-29" for r in b["wearables_30_days"]), b["wearables_30_days"])

    def test_the_fitness_block(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup() + [helpers.entry("pushups", 32, d(3), unit="reps")])
        helpers.run(home, "plan-brief")
        fit = {r["id"]: r for r in read(home, "plan-brief.json")["fitness"]}
        self.assertEqual(list(fit), ["vo2max", "pushups", "one_leg_stand", "sit_to_stand"])
        self.assertEqual((fit["pushups"]["latest"], fit["pushups"]["date"]), ("32", "2026-10-27"))
        self.assertTrue(all(r["ideal"] for r in fit.values()))
        self.assertEqual((fit["vo2max"]["latest"], fit["vo2max"]["date"]), (None, None))

    def test_body_measures_and_ids(self):
        _, b = ready_home()
        measures = {r["id"]: r for r in b["body_measures"]}
        self.assertEqual(set(measures), {"height", "weight", "body_fat_pct"})
        self.assertEqual(measures["body_fat_pct"]["date"], "2026-10-20")
        self.assertTrue(all("id" in r for r in b["labs"] + b["wearables_30_days"]))


def egfr(value, days_ago, label="eGFR"):
    e = helpers.entry("egfr", value, d(days_ago), "document", unit="mL/min/1.73m2")
    e["orig"] = {"value": str(value), "unit": "mL/min/1.73m2", "label": label}
    e["doc"] = {"sha256": "e" * 64, "name": "kidney.pdf"}
    return e


KIDNEY_LINE = (
    "Your eGFR is under 60, so your protein range is moderate. Creatinine-based eGFR can read under the true "
    "value in muscular people or with creatine; a cystatin C test can check it. Consider checking "
    "with your doctor."
)


class KidneyTest(unittest.TestCase):
    """D163: under an eGFR of 60 the protein range is 0.8 g/kg of the ideal weight (KDIGO 2024),
    with the kidney line; a same-day eGFR labeled cystatin C wins; plan-check refuses more."""

    def brief_with(self, *labs):
        home = coach_home()
        with open(os.path.join(home, "index.jsonl"), "a", encoding="utf-8") as f:
            f.writelines(json.dumps(e, sort_keys=True) + "\n" for e in labs)
        save_profile(home)
        return home, read(home, "plan-brief.json")

    def ideal_kg(self, home):
        return helpers.run(home, "card")[0]["numbers"]["ideal"]["weight_kg"]

    def test_egfr_55_caps_protein_and_adds_the_line(self):
        home, b = self.brief_with(egfr(55, 3))
        cap = oracle.kidney_protein(self.ideal_kg(home))
        p = b["nutrition"]["protein_g_per_day"]
        self.assertEqual((p["low"], p["high"], p["text"]), (cap, cap, f"{cap} g a day"))
        self.assertEqual(p["kidney"], KIDNEY_LINE)
        self.assertIn("0.36 g per lb of the ideal weight", p["basis"])
        self.assertIn("KDIGO 2024", p["basis"])

    def test_a_same_day_cystatin_c_egfr_of_75_lifts_the_cap(self):
        home, b = self.brief_with(egfr(55, 3), egfr(75, 3, "eGFR Cystatin C"))
        lo, hi = oracle.protein_range(self.ideal_kg(home))
        p = b["nutrition"]["protein_g_per_day"]
        self.assertEqual((p["low"], p["high"], p["kidney"]), (lo, hi, ""))
        labs = {r["id"]: r for r in helpers.run(home, "card")[0]["health"]["labs"]}
        self.assertEqual(labs["egfr"]["text"], "75 mL/min/1.73 m²")

    def test_the_cystatin_c_egfr_wins_whichever_was_saved_last(self):
        _, b = self.brief_with(egfr(75, 3, "eGFR Cystatin C"), egfr(55, 3))
        self.assertEqual(b["nutrition"]["protein_g_per_day"]["kidney"], "")

    def test_a_same_day_cystatin_c_egfr_of_55_keeps_the_cap(self):
        _, b = self.brief_with(egfr(75, 3), egfr(55, 3, "eGFRcr-cys"))
        self.assertEqual(b["nutrition"]["protein_g_per_day"]["kidney"], KIDNEY_LINE)

    def test_the_latest_date_wins_over_an_older_cystatin_c(self):
        _, b = self.brief_with(egfr(75, 20, "eGFR (cystatin C)"), egfr(55, 3))
        self.assertEqual(b["nutrition"]["protein_g_per_day"]["kidney"], KIDNEY_LINE)

    def test_60_is_not_under_60(self):
        _, b = self.brief_with(egfr(60, 3))
        self.assertEqual(b["nutrition"]["protein_g_per_day"]["kidney"], "")
        _, b = self.brief_with(egfr(59, 3))
        self.assertEqual(b["nutrition"]["protein_g_per_day"]["kidney"], KIDNEY_LINE)

    def test_plan_check_refuses_a_higher_protein_number(self):
        home, b = self.brief_with(egfr(55, 3))
        run_coach(home)
        b = read(home, "plan-brief.json")
        cap = b["nutrition"]["protein_g_per_day"]["high"]
        out, code = check(home, valid_plan(b))
        self.assertEqual(code, 0, out)
        for food in (
            f"Protein {cap + 5} g a day; eat a little under your daily energy use.",
            f"Protein {cap}–{cap + 40} g a day; eat a little under your daily energy use.",
            "Protein 1.6 g per kg; eat a little under your daily energy use.",
        ):
            with self.subTest(food=food):
                out, code = check(home, valid_plan(b, food=food))
                self.assertEqual(code, 1, out)
                self.assertTrue(any(r.startswith("protein must stay at") for r in out["reasons"]), out["reasons"])
        # under the cap protein is said only in Food's own words (round 37): a habit restating it is refused, read whole
        # or not
        out, code = check(home, valid_plan(b, habits=[f"Spread {cap} g of protein over the day"]))
        self.assertEqual(code, 1, out)
        self.assertTrue(any(r.startswith("Habits: under the kidney protein cap") for r in out["reasons"]), out)

    def test_the_plan_tab_shows_the_line(self):
        home, b = self.brief_with(egfr(55, 3))
        run_coach(home)
        b = read(home, "plan-brief.json")
        out, code = check(home, valid_plan(b))
        self.assertEqual(code, 0, out)
        self.assertEqual(helpers.run(home, "card")[0]["plan"]["protein_note"], KIDNEY_LINE)
        # round 34b: the tab reads the plan's words through its own copy; round 40: Vitruvian's line, in its header
        self.assertIn("root.content.protein_note", text_of("qml", "views", "Plan.qml"))

    def test_the_skill_keeps_protein_moderate(self):
        skill = text_of("agents", "skills", "vitruvian-coach", "SKILL.md")
        self.assertIn("nutrition.protein_g_per_day.kidney", skill)


def with_previous_plan(entries, start):
    home = helpers.new_home()
    helpers.write_index(home, entries)
    os.makedirs(os.path.join(home, "plans"), mode=0o700)
    accepted = {"format": 7, "accepted_at": start + "T09:00:00-05:00", "start_date": start, "brief_id": "x"}
    accepted.update(focus=["waist"], sessions=[], habits=[], food="", summary="An older plan.", suggestion="")
    with open(os.path.join(home, "plans", f"{start}.json"), "w", encoding="utf-8") as f:
        json.dump(accepted, f)
    out, code = helpers.run(home, "plan-brief")
    assert code == 0, out
    return home, read(home, "plan-brief.json")


def written_lab(metric, value, unit, written_unit, lab_range, ago=3):
    orig = {"value": str(value), "unit": written_unit, "label": metric.upper()}
    return helpers.entry(metric, float(value), scenarios.d(ago), "document", unit=unit, orig=orig, lab_range=lab_range)


class LabsAsWrittenTest(unittest.TestCase):
    """N-3, R2: the window keeps one spelling per unit (D174); the brief keeps what the lab wrote."""

    @classmethod
    def setUpClass(cls):
        cls.home = coach_home()
        with open(os.path.join(cls.home, "index.jsonl"), "a", encoding="utf-8") as f:
            for e in (
                written_lab("alt", 22, "U/L", "IU/L", "0-44"),
                written_lab("egfr", 96, "mL/min/1.73m2", "mL/min/1.73m2", ">59"),
            ):
                f.write(json.dumps(e, sort_keys=True) + "\n")
        run_coach(cls.home)
        cls.brief = read(cls.home, "plan-brief.json")
        cls.labs = {r["id"]: r for r in cls.brief["labs"]}

    def test_labs_keep_what_the_lab_wrote(self):
        self.assertEqual((self.labs["alt"]["as_written"], self.labs["alt"]["range"]), ("22 IU/L", "0-44"))
        self.assertEqual((self.labs["egfr"]["as_written"], self.labs["egfr"]["range"]), ("96 mL/min/1.73m2", ">59"))

    def refusals(self, summary):
        return plan.check(valid_plan(self.brief, summary=summary), self.brief)

    def test_labs_trace_in_either_spelling(self):
        """N-3, R3: a lab's number traces in the lab's spelling and in the window's."""
        tail = "Lose fat and keep muscle."
        for line in ("96 mL/min/1.73m2", "96 mL/min/1.73 m²", "22 IU/L", "22 U/L"):
            with self.subTest(line=line):
                self.assertEqual(self.refusals(f"{tail} Your lab read {line}."), [])
        for line in ("15 mL/min/1.73 m²", "15 mL/min/1.73m2", "47 IU/L", "47 U/L"):
            with self.subTest(line=line):
                self.assertTrue(any(line in r for r in self.refusals(f"{tail} Your lab read {line}.")))

    def test_the_window_keeps_its_one_spelling(self):
        rows = {r["id"]: r for r in helpers.run(self.home, "card")[0]["health"]["labs"]}
        self.assertEqual((rows["alt"]["text"].split(" ", 1)[1], rows["alt"]["lab_range"]), ("U/L", "0–44"))
        self.assertEqual((rows["egfr"]["text"].split(" ", 1)[1], rows["egfr"]["lab_range"]), ("mL/min/1.73 m²", "> 59"))


class SincePreviousPlanTest(unittest.TestCase):
    """D160: waist, weight and each site from the previous plan's start date to now."""

    def test_changes_since_the_previous_plan(self):
        entries = scenarios.height_only() + [
            helpers.entry("waist", 100.0, d(30)),
            helpers.entry("waist", 99.0, d(12)),
            helpers.entry("waist", 96.5, d(2)),
            helpers.entry("weight", 100.0, d(25)),
            helpers.entry("weight", 98.0, d(0)),
            helpers.entry("chest", 105.0, d(30)),
            helpers.entry("chest", 106.0, d(1)),
            helpers.entry("neck", 40.0, d(1)),
        ]
        _, b = with_previous_plan(entries, d(10))
        since = b["since_previous_plan"]
        self.assertIsNotNone(since, "a previous plan gives the changes since it")
        self.assertEqual(since["start_date"], "2026-10-20")
        # the waist on or before the start (Oct 18), not the earliest (Sep 30)
        self.assertEqual(since["waist"], "−1.0 in (39.0 in on 2026-10-18 → 38.0 in on 2026-10-28)")
        self.assertEqual(since["weight"], "−4.4 lb (220.5 lb on 2026-10-05 → 216.1 lb on 2026-10-30)")
        self.assertEqual([s["id"] for s in since["sites"]], ["chest"], "neck has nothing before the start")
        self.assertTrue(since["sites"][0]["change"].startswith("+0.4 in (41.3 in on 2026-09-30"))

    def test_none_without_a_previous_plan(self):
        _, b = ready_home()
        self.assertIsNone(b["since_previous_plan"])

    def test_nothing_new_since_the_start(self):
        entries = scenarios.height_only() + [helpers.entry("waist", 100.0, d(30))]
        _, b = with_previous_plan(entries, d(10))
        self.assertIsNotNone(b["since_previous_plan"])
        self.assertEqual(b["since_previous_plan"]["waist"], None)


def details_home(entries, birth_year):
    home = helpers.new_home()
    helpers.write_index(home, entries)
    out, code = profile_save(home, HOME_GYM, birth_year=birth_year)
    assert code == 0, out
    helpers.run(home, "plan-brief")
    return home, read(home, "plan-brief.json")


def index_lines(home):
    with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


class BirthYearTest(unittest.TestCase):
    """D160, D162, D163: a required birth year, kept in Your details; the brief carries the age,
    recomputed every time; no ideal, gap or estimate uses it."""

    def test_the_age_is_carried_and_the_ideal_is_unchanged(self):
        home, young = details_home(scenarios.mockup(), "1995")
        card_young = helpers.run(home, "card")[0]
        home, aged = details_home(scenarios.mockup(), "1960")
        card_aged = helpers.run(home, "card")[0]
        self.assertEqual((young["age_years"], aged["age_years"]), (30, 65))
        self.assertNotIn("birth_year", aged["training_profile"])
        self.assertEqual([s["ideal"] for s in aged["sites"]], [s["ideal"] for s in young["sites"]])
        self.assertEqual(aged["weight"]["ideal"], young["weight"]["ideal"])
        self.assertEqual(aged["nutrition"], young["nutrition"])
        self.assertEqual(aged["gaps"], young["gaps"])
        self.assertEqual(card_aged["body"], card_young["body"])
        self.assertEqual(card_aged["details"]["values"]["birth_year"], "1960")
        for name in ("ideal.py", "gaps.py", "bodyfat.py"):
            source = text_of("python", "vitruvian", name)
            self.assertNotIn("birth", source)
            self.assertNotIn("age_years", source)

    def test_the_age_is_recomputed_each_year(self):
        home, b = details_home(scenarios.mockup(), 1988)
        self.assertEqual(b["age_years"], 37)
        helpers.run(home, "plan-brief", today="2027-01-05")
        self.assertEqual(read(home, "plan-brief.json")["age_years"], 38)

    def test_a_year_is_required_and_only_a_year(self):
        home = coach_home()
        for bad in ("", None, "1850", "2027", "88", "nineteen", "1988-05-01", 1988.5, True):
            with self.subTest(bad=bad):
                out, code = helpers.run(home, "details-save", json.dumps({"birth_year": bad}))
                self.assertEqual(code, 1, out)
                self.assertEqual(out["reasons"], ["Enter a birth year from 1900 to 2026."])
        out, code = helpers.run(home, "details-save", json.dumps({}))
        self.assertEqual(code, 1, out)
        self.assertFalse(os.path.exists(os.path.join(home, "details.json")))

    def test_your_setup_no_longer_takes_it(self):
        home = coach_home()
        out, code = helpers.run(home, "profile-save", json.dumps({**HOME_GYM, "birth_year": 1988}))
        self.assertEqual(code, 1, out)
        self.assertIn("birth_year is not a setup key", out["reasons"])
        setup = helpers.run(home, "card")[0]["plan"]["setup"]
        self.assertNotIn("birth_year", setup["labels"])
        self.assertNotIn("birthField", text_of("qml", "views", "SetupForm.qml"))

    def test_an_older_setups_year_migrates_to_your_details(self):
        """A setup saved before D163 kept the year: it reads from there and moves on the next save."""
        home = coach_home()
        save_profile(home)
        os.remove(os.path.join(home, "details.json"))
        old = read(home, "training-profile.json")
        old["birth_year"] = 1975
        with open(os.path.join(home, "training-profile.json"), "w", encoding="utf-8") as f:
            json.dump(old, f)
        card = helpers.run(home, "card")[0]
        self.assertEqual((card["details"]["values"]["birth_year"], card["details"]["focus"]), ("1975", ""))
        self.assertFalse(os.path.exists(os.path.join(home, "details.json")), "a read verb changes no file")
        helpers.run(home, "plan-brief")
        b = read(home, "plan-brief.json")
        self.assertEqual(b["age_years"], 50)
        self.assertNotIn("birth_year", b["training_profile"], "the brief carries the age, not the setup's year")
        out, code = helpers.run(home, "profile-save", json.dumps(HOME_GYM))
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.exists(os.path.join(home, "details.json")), "Save moves the year to Your details")
        self.assertEqual(read(home, "details.json")["birth_year"], 1975)
        self.assertNotIn("birth_year", read(home, "training-profile.json"))
        helpers.run(home, "plan-brief")
        self.assertEqual(read(home, "plan-brief.json")["age_years"], 50)

    def test_no_year_opens_your_details_on_make_a_plan(self):
        home = coach_home()
        out, code = profile_save(home, HOME_GYM, birth_year=None)
        self.assertEqual(code, 0, out)
        details = helpers.run(home, "card")[0]["details"]
        self.assertEqual(details["focus"], "birth_year")
        out, code = helpers.run(home, "coach")
        self.assertEqual(code, 1, out)
        self.assertEqual((out["error"], out["details"]), ("Add your birth year in Your details first.", True))
        self.assertFalse(os.path.exists(os.path.join(home, "request.json")))
        helpers.run(home, "details-save", json.dumps({"birth_year": "1988"}))
        details = helpers.run(home, "card")[0]["details"]
        self.assertEqual(details["focus"], "")
        self.assertEqual(helpers.run(home, "coach")[1], 0)
        panel = text_of("qml", "Panel.qml")
        self.assertIn("if (result && result.details === true) {", panel)
        self.assertIn("root.startAfterDetails = true;", panel)
        self.assertIn('if (root.details.focus === "birth_year")', text_of("qml", "views", "Details.qml"))
        # the menu's row opens the window on Make a plan's question, which opens Your details first (round 69)
        self.assertIn('root.openWindow("plan", "coach");', text_of("qml", "BarWidget.qml"))


class OnboardingYearTest(unittest.TestCase):
    """D163: onboarding asks the birth year right after the height (required, year only)."""

    def test_the_step_after_height(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        ob = helpers.run(home, "card")[0]["onboarding"]
        self.assertEqual((ob["has_height"], ob["has_birth_year"]), (True, False))
        self.assertEqual(ob["birth_year_title"], "Your birth year")
        helpers.run(home, "details-save", json.dumps({"birth_year": 1990}))
        self.assertTrue(helpers.run(home, "card")[0]["onboarding"]["has_birth_year"])
        qml = text_of("qml", "views", "Onboarding.qml")
        self.assertIn('!root.facts.has_birth_year ? "birth_year"', qml)
        self.assertIn('root.step = "birth_year";', qml)
        self.assertIn('root.step = "checkin";', qml.split("function enterYear()", 1)[1].split("function finish", 1)[0])
        self.assertIn("bottom: root.card ? root.card.details.year_min : 0", qml)
        self.assertIn("enabled: yearBox.acceptable", qml)


class YourDetailsTest(unittest.TestCase):
    """D163: Your details edits the height and the birth year; a changed height is a new entry."""

    def test_the_form(self):
        home = coach_home()
        d = helpers.run(home, "card")[0]["details"]
        self.assertEqual(d["title"], "Your details")
        self.assertEqual((d["labels"]["height"], d["labels"]["birth_year"]), ("Height", "Birth year"))
        self.assertEqual(d["recalc"], "Every ideal will be recalculated for your new height.")
        self.assertEqual((d["values"]["feet"], d["values"]["inches"]), ("6", "2"))
        self.assertEqual((d["year_min"], d["year_max"]), (1900, 2026))
        m = helpers.run(home, "--units", "metric", "card")[0]["details"]
        self.assertEqual(m["values"]["cm"], "188")

    def test_a_new_height_is_a_new_entry(self):
        home = coach_home()
        before = index_lines(home)
        out, code = helpers.run(
            home, "details-save", json.dumps({"birth_year": 1980, "height": {"feet": "6", "inches": "2"}})
        )
        self.assertEqual((code, out["height_changed"]), (0, False))
        self.assertEqual(index_lines(home), before, "the same height adds nothing")
        out, code = helpers.run(
            home, "details-save", json.dumps({"birth_year": 1980, "height": {"feet": "6", "inches": "3"}})
        )
        self.assertEqual((code, out["height_changed"]), (0, True))
        after = index_lines(home)
        self.assertEqual(after[: len(before)], before, "never an overwrite")
        self.assertEqual((after[-1]["metric"], after[-1]["source"]), ("height", "details"))
        self.assertAlmostEqual(after[-1]["value"], 75 * 2.54, places=2)
        card = helpers.run(home, "card")[0]
        self.assertEqual(card["body"]["height"], "6′3″")
        self.assertAlmostEqual(card["numbers"]["height_cm"], 75 * 2.54, places=2)

    def test_an_unreadable_height_is_refused(self):
        home = coach_home()
        out, code = helpers.run(home, "details-save", json.dumps({"birth_year": 1980, "height": {"text": "tall"}}))
        self.assertEqual(code, 1, out)
        self.assertFalse(os.path.exists(os.path.join(home, "details.json")))

    def test_reached_from_the_menu_and_the_height(self):
        card = helpers.run(coach_home(), "card")[0]
        self.assertIn({"id": "details", "label": "Your details"}, card["menu"]["items"])
        parts = card["body"]["definition_parts"]
        self.assertEqual((parts["before"], parts["height"]), ("The ideal at ", "6′2″"))
        body = text_of("qml", "views", "Body.qml")
        self.assertIn('onLinkActivated: root.host.go("details")', body)
        self.assertIn('"details": "details"', text_of("qml", "BarWidget.qml"))
        self.assertIn('"details": "Details"', text_of("qml", "Panel.qml"))

    def test_the_view_says_it_before_save(self):
        view = text_of("qml", "views", "Details.qml")
        self.assertIn("visible: root.heightEdited", view)
        self.assertIn("text: root.details ? root.details.recalc", view)
        self.assertLess(view.index("details-recalc"), view.index("root.details.labels.save"))
        self.assertIn("enabled: yearBox.acceptable", view)
        self.assertIn('onClicked: root.host.go("body")', view)


class NoNoteTest(unittest.TestCase):
    """D163: Make a plan has no note line (D160's note is gone): the agent's terminal stays open for
    the user to say anything, and lasting context lives in Limits and documents."""

    def test_no_note_anywhere(self):
        home, b = ready_home()
        self.assertNotIn("note", b)
        for verb in ("coach", "plan-brief"):
            out, code = helpers.run(home, verb, "--note", "traveling")
            self.assertEqual(code, 1, out)
        card = helpers.run(home, "card")[0]
        self.assertNotIn("note", card["plan"])
        self.assertNotIn("noteField", text_of("qml", "views", "Plan.qml"))
        self.assertNotIn("planNote", text_of("qml", "Panel.qml"))
        self.assertIn(
            'engine.run(rewrite === true ? ["coach-confirm", "--rewrite"] : ["coach-confirm"], function (result, '
            "code) {",
            text_of("qml", "Panel.qml"),
        )

    def test_the_skill_says_reply_in_the_terminal(self):
        skill = text_of("agents", "skills", "vitruvian-coach", "SKILL.md")
        self.assertNotIn("## The user's note", skill)
        self.assertIn("reply in the terminal", skill)
        self.assertIn("rewrite `plan.json` and run `plan-check` again", skill)


class UnitTraceTest(unittest.TestCase):
    """D165: a number with a known unit passes only when the brief holds that number in the same
    unit family; a number without a unit keeps the old rule."""

    @classmethod
    def setUpClass(cls):
        lab = helpers.entry("ldl_c", 112.0, d(5), "document", unit="mg/dL", lab_range="100–199")
        lab["orig"] = {"value": "112", "unit": "mg/dL", "label": "LDL-C"}
        lab["doc"] = {"sha256": "l" * 64, "name": "lipids.pdf"}
        cls.home = coach_home()
        with open(os.path.join(cls.home, "index.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(lab, sort_keys=True) + "\n")
        save_profile(cls.home)
        run_coach(cls.home)
        cls.brief = read(cls.home, "plan-brief.json")

    def habit(self, text):
        out, code = check(self.home, valid_plan(self.brief, habits=[text]))
        return code == 0, out

    def test_a_number_in_another_family_fails(self):
        """55 is the VO₂ max ideal (mL/kg/min); "55 bpm" is not in the brief."""
        self.assertIn(55, plan_numbers(self.brief))
        ok, out = self.habit("Keep your resting heart rate near 55 bpm")
        self.assertFalse(ok, out)
        self.assertIn("a habit: 55 bpm is not in the brief", out["reasons"])

    def test_the_same_number_in_its_family_passes(self):
        for text in (
            "Your resting heart rate ideal is 60 bpm or less",
            "Aim for 8,000 steps on most days",
            "Sleep 7 hours or more",
            "Your VO2 max ideal is 55 mL/kg/min",
            "Use the 50 pounds dumbbells for rows",
            "Eat 150–205 grams of protein a day",
        ):
            with self.subTest(text=text):
                ok, out = self.habit(text)
                self.assertTrue(ok, out)

    def test_a_spelling_of_another_unit_fails(self):
        ok, out = self.habit("Use the 50 kg dumbbells for rows")
        self.assertFalse(ok, out)

    def test_labs_trace_by_their_unit(self):
        self.assertTrue(self.habit("Your LDL-C was 112 mg/dL")[0])
        self.assertFalse(self.habit("Your LDL-C was 112 mmol/L")[0])
        # 100 is in the lab's range, written without a unit: "100 mg/dL" does not trace to it
        self.assertFalse(self.habit("Bring LDL-C under 100 mg/dL")[0])

    def test_both_ends_of_a_range(self):
        self.assertFalse(self.habit("Eat 150–260 grams of protein a day")[0])

    def test_a_number_without_a_unit_keeps_its_rule(self):
        self.assertTrue(self.habit("Walk 3 times after dinner")[0])
        waist = self.brief["sites"][0]["you"].split()[0]
        summary = f"Lose fat while building muscle: your waist is {waist} now, and protein stays high."
        out, code = check(self.home, valid_plan(self.brief, summary=summary))
        self.assertEqual(code, 0, out)


def plan_numbers(brief):
    from vitruvian import plan

    return plan.trace_numbers(brief)
