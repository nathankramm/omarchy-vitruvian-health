"""The plan brief's facts (the second apply round, D179): each is what the record holds, read
correctly, so the agent never has to work it out."""

import json
import os
import types
import unittest

import helpers
import oracle_vitruvian as oracle
import scenarios
from scenarios import d
from test_add import row, start_add, write_proposal
from test_coach import (
    HOME_GYM,
    KIDNEY_LINE,
    check,
    coach_home,
    egfr,
    exercise,
    home_with_setup,
    one_day,
    read,
    ready_home,
    run_coach,
    valid_plan,
)
from test_export import markdown
from vitruvian import brief, dictionary, plan, runs, units
from vitruvian.store import Store


def add(home, entries):
    with open(os.path.join(home, "index.jsonl"), "a", encoding="utf-8") as f:
        for e in entries:
            f.write(json.dumps(e, sort_keys=True) + "\n")


def brief_with(entries):
    home = coach_home()
    add(home, entries)
    run_coach(home)
    return home, read(home, "plan-brief.json")


def kidney(entry):
    return brief_with([entry])[1]["nutrition"]["protein_g_per_day"]["kidney"]


def censored(text, qualifier, value):
    e = egfr(value, 3)
    e["qualifier"] = qualifier
    e["orig"]["value"] = text
    return e


class CensoredEgfrTest(unittest.TestCase):
    """B4: "<60" is under 60 and ">59" is not, read by what it says (D163, M-07)."""

    def test_under_60_written_as_a_limit_caps(self):
        self.assertEqual(kidney(censored("<60", "<", 60.0)), KIDNEY_LINE)

    def test_at_most_60_caps(self):
        self.assertEqual(kidney(censored("≤60", "<=", 60.0)), KIDNEY_LINE)

    def test_over_59_is_at_least_60(self):
        self.assertEqual(kidney(censored(">59", ">", 59.0)), "")

    def test_over_45_may_still_be_under_60_and_stays_capped(self):
        self.assertEqual(kidney(censored(">45", ">", 45.0)), KIDNEY_LINE)

    def test_at_least_59_may_be_59_and_stays_capped(self):
        self.assertEqual(kidney(censored("≥59", ">=", 59.0)), KIDNEY_LINE)

    def test_a_plain_result_is_as_before(self):
        self.assertEqual(kidney(egfr(59, 3)), KIDNEY_LINE)
        self.assertEqual(kidney(egfr(60, 3)), "")

    def test_the_oracle_agrees(self):
        for value, qualifier, capped in (
            (60.0, "<", True),
            (60.0, "<=", True),
            (59.0, ">", False),
            (45.0, ">", True),
            (59.0, ">=", True),
            (60.0, ">=", False),
            (59.0, None, True),
            (60.0, None, False),
        ):
            self.assertEqual(oracle.kidney_limited(value, qualifier), capped, (value, qualifier))
            e = censored(f"{qualifier or ''}{value:g}", qualifier, value)
            self.assertEqual(kidney(e) != "", capped, (value, qualifier))


def fixed_ldl():
    """A lab read as 400, fixed to 140 and saved: the record holds 140, `orig` the document's 400."""
    home = coach_home()
    home, rid = start_add(home)
    write_proposal(home, rid, [row(1, "ldl_c", "LDL", "950", "mg/dL")])
    out, _ = helpers.run(home, "fix-row", rid, "1", "140", "mg/dL")
    assert out["row"]["status"] == "ok", out
    out, code = helpers.run(home, "approve", rid, "1", env={runs.TEST_WINDOW: "1"})
    assert code == 0, out
    return home


class FixedLabTest(unittest.TestCase):
    """B5: what the user fixed is the value everywhere; `orig` stays the audit trail (Q10)."""

    @classmethod
    def setUpClass(cls):
        cls.home = fixed_ldl()
        cls.entries = [e for e in Store(cls.home).read_index()[0] if e.get("metric") == "ldl_c"]

    def test_the_record_keeps_both(self):
        e = self.entries[-1]
        self.assertEqual(e["orig"]["value"], "950")
        self.assertEqual(e["fixed"], {"value": "140", "unit": "mg/dL"})
        self.assertTrue(e["fixed_by_user"])

    def test_the_brief_shows_the_fix(self):
        run_coach(self.home)
        labs = {r["id"]: r for r in read(self.home, "plan-brief.json")["labs"]}
        self.assertEqual(labs["ldl_c"]["as_written"], "140 mg/dL")

    def test_health_shows_the_fix(self):
        card = helpers.run(self.home, "card")[0]
        labs = {r["id"]: r for r in card["health"]["labs"]}
        self.assertEqual(labs["ldl_c"]["text"], "140 mg/dL")

    def test_the_export_shows_the_fix(self):
        home = fixed_ldl()
        add(home, [lab_entry(120.0, 40)])
        text = markdown(home)
        self.assertIn("140 mg/dL", text)
        self.assertNotIn("950", text)

    def test_the_next_change_check_quotes_the_fix(self):
        home = fixed_ldl()
        home, rid = start_add(home)
        write_proposal(home, rid, [row(1, "ldl_c", "LDL", "600", "mg/dL", date="10/20/2026")])
        helpers.run(home, "proposal-check")
        # Review shows the person the earlier value; the agent's answer leaves it out (round 28, review E4)
        rows = helpers.run(home, "card")[0]["review"]["rows"]
        self.assertIn("LDL-C 140 → 600 mg/dL since", rows[0]["status_text"])

    def test_a_fix_in_another_unit_keeps_that_unit(self):
        home = coach_home()
        home, rid = start_add(home)
        write_proposal(home, rid, [row(1, "ldl_c", "LDL", "2.7", "mg/dL")])
        helpers.run(home, "fix-row", rid, "1", "2.7", "mmol/L")
        helpers.run(home, "approve", rid, "1", env={runs.TEST_WINDOW: "1"})
        run_coach(home)
        labs = {r["id"]: r for r in read(home, "plan-brief.json")["labs"]}
        self.assertEqual(labs["ldl_c"]["as_written"], "2.7 mmol/L")

    def test_an_older_fix_reads_as_its_stored_value(self):
        """Nothing rewrites a saved line: a fix from before `fixed` shows the value the record holds."""
        e = lab_entry(140.0, 3)
        e["orig"] = {"value": "950", "unit": "mg/dL", "label": "LDL"}
        e["fixed_by_user"] = True
        _, b = brief_with([e])
        labs = {r["id"]: r for r in b["labs"]}
        self.assertEqual(labs["ldl_c"]["as_written"], "140 mg/dL")


def lab_entry(value, days_ago):
    e = helpers.entry("ldl_c", value, d(days_ago), "document", unit="mg/dL")
    e["orig"] = {"value": f"{value:g}", "unit": "mg/dL", "label": "LDL"}
    return e


def planned_brief(entries, today="2026-10-30"):
    """plan-brief on a record: the brief verb is not gated, so a stale waist can be read."""
    home = helpers.new_home()
    helpers.write_index(home, scenarios.height_only() + entries)
    out, code = helpers.run(home, "plan-brief", today=today)
    assert code == 0, out
    return read(home, "plan-brief.json")


def lab(metric, value, days_ago, unit="mg/dL"):
    e = helpers.entry(metric, value, d(days_ago), "document", unit=unit)
    e["orig"] = {"value": f"{value:g}", "unit": unit, "label": metric}
    return e


def rows(b, key):
    return {r["id"]: r for r in b[key]}


def keys_of(value):
    if isinstance(value, dict):
        for k, v in value.items():
            yield k
            yield from keys_of(v)
    elif isinstance(value, list):
        for v in value:
            yield from keys_of(v)


class EveryValueIsCurrentTest(unittest.TestCase):
    """D185: the agent treats every value as current. A row keeps its date, and how old it is shows only
    in the display, where the person can act on it."""

    @classmethod
    def setUpClass(cls):
        entries = [
            helpers.entry("weight", 90.0, d(40), unit="kg"),
            helpers.entry("waist", 92.0, d(36)),
            helpers.entry("pushups", 30.0, d(200), unit="count"),
            lab("ldl_c", 112.0, 400),
            helpers.entry("resting_hr", 58.0, d(40), unit="bpm"),
            helpers.entry("lean_mass", 70.0, d(366), "document", unit="kg"),
        ]
        cls.b = planned_brief(entries)

    def test_no_row_says_it_is_old(self):
        self.assertNotIn("stale", set(keys_of(self.b)))

    def test_no_text_says_so_either(self):
        said = json.dumps(self.b, ensure_ascii=False)
        self.assertNotRegex(said, r"last (?:measured|tested) \d+ days ago|from your \w+ \d+ measurements")
        self.assertNotIn("no reading in the last", said)

    def test_every_row_keeps_its_date(self):
        self.assertEqual(rows(self.b, "sites")["waist"]["date"], str(d(36))[:10])
        self.assertEqual(rows(self.b, "labs")["ldl_c"]["date"], str(d(400))[:10])
        self.assertEqual(rows(self.b, "fitness")["pushups"]["date"], str(d(200))[:10])
        self.assertEqual(self.b["gaps"]["date"], str(d(36))[:10])


class DatedWeightTest(unittest.TestCase):
    """B3: which weight, and which weeks (M-39, M-40, M-43)."""

    def test_the_trend_names_both_weeks_with_their_days(self):
        weights = [helpers.entry("weight", 94.0, d(n), unit="kg") for n in (29, 30, 31)]
        weights += [helpers.entry("weight", 91.0, d(n), unit="kg") for n in (1, 2)]
        b = planned_brief(weights + [helpers.entry("waist", 92.0, d(3))])
        text = b["trends_4_weeks"]["weight"]
        self.assertRegex(text, r"^−6\.6 lb over 4 weeks \(weekly averages, week of \d{4}-\d\d-\d\d, 3 days → ")
        self.assertTrue(text.endswith(", 2 days)"), text)

    def test_seven_days_are_an_average(self):
        b = planned_brief(
            [helpers.entry("weight", 91.0, d(n), unit="kg") for n in (0, 1, 2)] + [helpers.entry("waist", 92.0, d(3))]
        )
        self.assertEqual((b["weight"]["kind"], b["weight"]["date"]), ("7-day average", str(d(0))[:10]))

    def test_a_lone_weight_is_the_latest(self):
        b = planned_brief([helpers.entry("weight", 91.0, d(40), unit="kg"), helpers.entry("waist", 92.0, d(3))])
        self.assertEqual((b["weight"]["kind"], b["weight"]["date"]), ("latest", str(d(40))[:10]))

    def test_no_weight_has_no_kind(self):
        b = planned_brief([helpers.entry("waist", 92.0, d(3))])
        self.assertEqual((b["weight"]["you"], b["weight"]["kind"]), (None, None))


class PerMealTest(unittest.TestCase):
    """B18: the approved range split for 3, 4 and 5 meals, by engine arithmetic. The agent picks."""

    def test_the_three_rows_for_150_to_205(self):
        got = [(r["meals"], r["low"], r["high"]) for r in brief.per_meal(150, 205)]
        self.assertEqual(got, [(3, 50, 70), (4, 40, 50), (5, 30, 40)])

    def test_the_text_carries_the_count(self):
        """5-review item 6: "30–40 g a meal" alone can't be added up."""
        rows = brief.per_meal(150, 205)
        self.assertEqual(rows[1]["text"], "40–50 g a meal across 4 meals")
        self.assertEqual([r["text"].split()[-2] for r in rows], ["3", "4", "5"])

    def test_the_oracle_agrees(self):
        for low, high in ((150, 205), (130, 180), (165, 225)):
            got = [(r["meals"], r["low"], r["high"]) for r in brief.per_meal(low, high)]
            self.assertEqual(got, oracle.per_meal(low, high))

    def test_it_splits_the_brief_range(self):
        _, b = brief_with([])
        protein = b["nutrition"]["protein_g_per_day"]
        got = [(r["meals"], r["low"], r["high"]) for r in protein["per_meal"]]
        self.assertEqual(got, oracle.per_meal(protein["low"], protein["high"]))

    def test_never_under_a_kidney_cap(self):
        """Q50: a rounded split could sum past a safety number, so protein stays one number."""
        _, b = brief_with([egfr(55, 3)])
        self.assertEqual(b["nutrition"]["protein_g_per_day"]["per_meal"], [])


LATER = "2026-11-25"


def pushups(value, days_ago):
    return helpers.entry("pushups", value, d(days_ago), unit="count")


class HistoryTest(unittest.TestCase):
    """B15: the last earlier values of a lab or a test, read for direction and never traced."""

    def test_a_third_ldl_shows_two_earlier_values_newest_first(self):
        _, b = brief_with([lab("ldl_c", v, ago) for v, ago in ((140, 200), (120, 100), (112, 3))])
        row = rows(b, "labs")["ldl_c"]
        self.assertEqual(row["as_written"], "112 mg/dL")
        self.assertEqual(
            row["history"], [{"value": "120 mg/dL", "date": d(100)[:10]}, {"value": "140 mg/dL", "date": d(200)[:10]}]
        )

    def test_it_stops_at_three(self):
        days = (400, 300, 200, 100, 3)
        _, b = brief_with([lab("ldl_c", 100 + i, ago) for i, ago in enumerate(days)])
        row = rows(b, "labs")["ldl_c"]
        self.assertEqual([h["value"] for h in row["history"]], ["103 mg/dL", "102 mg/dL", "101 mg/dL"])

    def test_a_lab_keeps_the_labs_own_unit(self):
        _, b = brief_with([lab("ldl_c", 120, 100, "mmol/L"), lab("ldl_c", 112, 3)])
        row = rows(b, "labs")["ldl_c"]
        self.assertEqual(row["history"][0]["value"], "120 mmol/L")

    def test_a_fitness_test_carries_its_own(self):
        _, b = brief_with([pushups(20, 100), pushups(32, 3)])
        row = rows(b, "fitness")["pushups"]
        self.assertEqual(row["history"], [{"value": "20", "date": d(100)[:10]}])

    def test_a_row_with_one_value_or_none_has_an_empty_history(self):
        _, b = brief_with([pushups(32, 3)])
        by_id = rows(b, "fitness")
        self.assertEqual((by_id["pushups"]["history"], by_id["sit_to_stand"]["history"]), ([], []))

    def test_the_same_day_is_not_earlier(self):
        _, b = brief_with([lab("ldl_c", 120, 3), lab("ldl_c", 112, 3)])
        self.assertEqual(rows(b, "labs")["ldl_c"]["history"], [])

    def test_a_history_value_never_traces(self):
        """Traced, last year's LDL-C could be stated as today's."""
        home = coach_home()
        add(home, [lab("ldl_c", 167, 100), lab("ldl_c", 112, 3)])
        b = run_coach(home)[1]
        out, code = check(home, valid_plan(b, habits=["Keep 167 mg/dL in mind"]))
        self.assertEqual(code, 1, out)
        self.assertIn("167 mg/dL", " ".join(out["reasons"]))


class WiderChangesTest(unittest.TestCase):
    """B17: a retest and a measured body fat appear among what changed since the plan."""

    def home_with_plan(self, entries):
        home = coach_home()
        add(home, entries)
        b = run_coach(home)[1]
        out, code = check(home, valid_plan(b))
        self.assertEqual(code, 0, out)
        return home

    def later(self, home, entries):
        """The brief a month on, with these added since the plan."""
        add(home, entries)
        out, code = helpers.run(home, "plan-brief", today=LATER)
        self.assertEqual(code, 0, out)
        return read(home, "plan-brief.json")

    def test_a_retest_appears(self):
        home = self.home_with_plan([pushups(20, 40)])
        got = self.later(home, [helpers.entry("pushups", 32, "2026-11-20", unit="count")])["since_previous_plan"][
            "fitness"
        ]
        self.assertEqual([r["id"] for r in got], ["pushups"])
        self.assertTrue(got[0]["change"].startswith("+12 ("), got)

    def test_a_measured_body_fat_appears(self):
        scan = helpers.entry("body_fat_pct", 20.0, d(40), source="document", unit="%")
        home = self.home_with_plan([scan])
        later = self.later(home, [helpers.entry("body_fat_pct", 18.5, "2026-11-20", source="document", unit="%")])
        got = later["since_previous_plan"]["body_fat"]
        self.assertTrue(got.startswith("−0.5% (19.0% on"), got)

    def test_a_scale_is_no_end_of_a_change(self):
        scan = helpers.entry("body_fat_pct", 20.0, d(40), source="document", unit="%")
        home = self.home_with_plan([scan])
        later = self.later(home, [helpers.entry("body_fat_pct", 18.5, "2026-11-20", source="apple_health", unit="%")])
        self.assertIsNone(later["since_previous_plan"]["body_fat"])

    def test_a_retest_quoted_in_the_plan_passes(self):
        home = self.home_with_plan([pushups(20, 40)])
        b = self.later(home, [helpers.entry("pushups", 32, "2026-11-20", unit="count")])
        path = os.path.join(home, "plan.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(valid_plan(b, summary="Lose fat and keep muscle. Your push-ups went from 20 to 32."), f)
        out, code = helpers.run(home, "plan-check", today=LATER)
        self.assertEqual(code, 0, out)


def weigh_in(home):
    """Something new since the plan: a rewrite of the very brief its plan answers starts nothing (round 23)."""
    out, code = helpers.run(home, "log-weight", "201", "lb", "--confirm")
    assert code == 0, out


class PreviousSessionsTest(unittest.TestCase):
    """B7: a Rewrite sees what the last plan's sessions were, without its doses (N-5, M-55)."""

    def test_a_second_plan_sees_the_first_plans_exercises(self):
        home, first = ready_home()
        out, code = check(home, valid_plan(first))
        self.assertEqual(code, 0, out)
        weigh_in(home)
        run_coach(home)
        sessions = read(home, "plan-brief.json")["previous_plan"]["sessions"]
        self.assertEqual(sessions, [{"name": "Day 1", "exercises": ["Goblet squat"]}])

    def test_no_dose_reaches_the_brief(self):
        home, first = ready_home()
        check(home, valid_plan(first))
        weigh_in(home)
        run_coach(home)
        previous = read(home, "plan-brief.json")["previous_plan"]
        self.assertIsNotNone(previous)
        self.assertNotIn("reps", json.dumps(previous))

    def test_a_first_plan_has_none(self):
        self.assertIsNone(brief_with([])[1]["previous_plan"])


class AnchorsTest(unittest.TestCase):
    """B8: the ideal beside the value, so a plan may name 13.5% (Q15). No anchor moves."""

    @classmethod
    def setUpClass(cls):
        cls.home, cls.b = ready_home()

    def test_body_fat_carries_its_ideal(self):
        self.assertEqual(self.b["body_fat"]["ideal"], "13.5%")

    def test_a_plan_may_name_it(self):
        summary = "Lose fat toward 13.5% body fat while keeping muscle."
        self.assertEqual(plan.check(valid_plan(self.b, summary=summary), self.b), [])

    def test_the_gaps_carry_the_lean_mass_and_ffmi_ideals(self):
        ideal = oracle.ideal(scenarios.H74)
        gaps = self.b["gaps"]
        self.assertEqual(gaps["ideal_ffmi"], f"{ideal['ffmi']:.1f}")
        self.assertEqual(gaps["ideal_lean_mass"], f"{ideal['lean_kg'] / 0.45359237:.1f} lb")


class WeightsOwnedTest(unittest.TestCase):
    """B9, D181: the exact weights or the adjustable range, in the user's units; a metric plan never
    has to say lb (M-27)."""

    def owned(self, box, key="kettlebells", sysname="us"):
        setup = {**HOME_GYM, "equipment": {key: {"weights": box}}}
        home, _ = home_with_setup(scenarios.mockup(), setup)
        helpers.run(home, "--units", sysname, "plan-brief")
        return read(home, "plan-brief.json")["weights_owned"]

    def test_a_range(self):
        _, b = ready_home()
        self.assertEqual(b["weights_owned"], [{"id": "dumbbells", "label": "dumbbells", "range": "5–50 lb"}])

    def test_the_exact_weights(self):
        rows = self.owned("35, 53, 75")
        self.assertEqual(rows, [{"id": "kettlebells", "label": "kettlebells", "weights": ["35 lb", "53 lb", "75 lb"]}])

    def test_one_weight(self):
        self.assertEqual(self.owned("75")[0]["weights"], ["75 lb"])

    def test_no_weights_stated_is_no_row(self):
        self.assertEqual(self.owned(""), [])

    def test_a_half_weight_is_never_rounded_to_one_they_lack(self):
        self.assertEqual(self.owned("52.5")[0]["weights"], ["52.5 lb"])
        self.assertEqual(self.owned("7.5 kg", sysname="metric")[0]["weights"], ["7.5 kg"])

    def test_metric_units(self):
        self.assertEqual(self.owned("16, 24 kg", sysname="metric")[0]["weights"], ["16 kg", "24 kg"])
        self.assertEqual(self.owned("2-24 kg", "dumbbells", "metric")[0]["range"], "2–24 kg")

    def test_metric_units_and_a_plan_that_states_it(self):
        home, _ = ready_home()
        helpers.run(home, "--units", "metric", "plan-brief")
        b = read(home, "plan-brief.json")
        self.assertEqual(b["weights_owned"][0]["range"], "2.3–22.7 kg")
        ex = exercise("db_goblet_squat", "Goblet squat", load="the 23 kg dumbbells")
        with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
            json.dump(valid_plan(b, sessions=one_day(ex)), f)
        out, code = helpers.run(home, "--units", "metric", "plan-check")
        self.assertEqual(code, 0, out)

    def test_it_is_outside_the_setup(self):
        """N-11: a key inside `training_profile` would raise "Your setup changed" on every plan."""
        _, b = ready_home()
        self.assertNotIn("weights_owned", b["training_profile"])
        self.assertLess(list(b).index("weights_owned"), list(b).index("exercises"))


def lab_with_range(value, text):
    e = lab("ldl_c", value, 3)
    e["lab_range"] = text
    return e


class RangeStatusTest(unittest.TestCase):
    """B10: where a lab sits against its own printed range; a fact, for the agent only (M-17)."""

    def status(self, value, text):
        return brief.range_status(lab_with_range(value, text))

    def test_a_printed_range(self):
        self.assertEqual(self.status(112.0, "0-99"), "over")
        self.assertEqual(self.status(50.0, "60–99"), "under")
        self.assertEqual(self.status(80.0, "60-99"), "in")

    def test_the_ends_are_in(self):
        self.assertEqual((self.status(60.0, "60-99"), self.status(99.0, "60-99")), ("in", "in"))
        self.assertEqual((self.status(39.0, ">=39"), self.status(100.0, "<=100")), ("in", "in"))

    def test_one_sided_ranges(self):
        self.assertEqual(self.status(51.0, "> 39"), "in")
        self.assertEqual(self.status(30.0, "> 39"), "under")
        self.assertEqual(self.status(104.0, "< 100"), "over")
        self.assertEqual(self.status(90.0, "≤ 100"), "in")

    def test_what_cant_be_read_is_empty(self):
        self.assertEqual(self.status(112.0, "see report"), "")
        self.assertEqual(self.status(112.0, ""), "")
        self.assertEqual(brief.range_status({**lab_with_range(1.0, "0-99"), "orig": {"value": "pending"}}), "")

    def test_it_reads_a_fixed_value(self):
        e = {**lab_with_range(140.0, "0-99"), "fixed": {"value": "90", "unit": "mg/dL"}}
        self.assertEqual(brief.range_status(e), "in")

    def test_it_reaches_the_brief(self):
        b = planned_brief([helpers.entry("waist", 92.0, d(3)), lab_with_range(112.0, "0-99")])
        self.assertEqual(rows(b, "labs")["ldl_c"]["range_status"], "over")

    def test_a_lab_outside_its_range_is_to_be_accounted(self):
        b = planned_brief([helpers.entry("waist", 92.0, d(3)), lab_with_range(112.0, "0-99")])
        accounted = rows(b, "to_account")
        self.assertIn("ldl_c", accounted)
        self.assertEqual(accounted["ldl_c"]["kind"], "lab")

    def test_a_lab_inside_is_not(self):
        b = planned_brief([helpers.entry("waist", 92.0, d(3)), lab_with_range(80.0, "0-99")])
        self.assertNotIn("ldl_c", rows(b, "to_account"))

    def test_the_card_never_shows_it(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only() + [lab_with_range(112.0, "0-99")])
        self.assertNotIn("range_status", json.dumps(helpers.run(home, "card")[0]))


class LabsNotMeasuredTest(unittest.TestCase):
    def test_every_lab_with_no_value(self):
        b = planned_brief([helpers.entry("waist", 92.0, d(3)), lab("ldl_c", 112.0, 3)])
        ids = [r["id"] for r in b["labs_not_measured"]]
        self.assertNotIn("ldl_c", ids)
        self.assertIn("hba1c", ids)
        self.assertEqual(len(ids), len(dictionary.ids_in("labs")) - 1)

    def test_lp_a_in_either_unit_answers_for_both(self):
        b = planned_brief([helpers.entry("waist", 92.0, d(3)), lab("lpa_molar", 38.0, 3, "nmol/L")])
        ids = [r["id"] for r in b["labs_not_measured"]]
        self.assertNotIn("lpa_mass", ids)
        self.assertNotIn("lpa_molar", ids)

    def test_each_row_is_named(self):
        b = planned_brief([helpers.entry("waist", 92.0, d(3))])
        self.assertEqual(rows(b, "labs_not_measured")["hba1c"], {"id": "hba1c", "label": "HbA1c"})


class ReadingCountTest(unittest.TestCase):
    """B12: how many readings a 30-day verdict rests on (M-37, Q26). `met` stays as it is."""

    def daily(self, entries):
        return rows(planned_brief([helpers.entry("waist", 92.0, d(3))] + entries), "daily_ideals")

    def test_one_reading_is_one(self):
        steps = self.daily([helpers.entry("steps", 9000.0, d(3), unit="count")])["steps"]
        self.assertEqual((steps["readings_30_days"], steps["met"]), (1, True))

    def test_an_old_reading_is_out_of_the_window(self):
        entries = [helpers.entry("steps", 9000.0, d(n), unit="count") for n in (1, 2, 40)]
        self.assertEqual(self.daily(entries)["steps"]["readings_30_days"], 2)

    def test_no_reading_is_zero(self):
        self.assertEqual(self.daily([])["steps"]["readings_30_days"], 0)


class ShapeTest(unittest.TestCase):
    """B13: small shape fixes, each so the agent reads what the person reads."""

    def test_a_change_that_rounds_to_zero_has_no_sign(self):
        length = lambda cm: units.length_text(cm, "us")  # noqa: E731
        self.assertEqual(brief._signed(length, -0.04), "0.0 in")
        self.assertEqual(brief._signed(length, 0.04), "0.0 in")
        self.assertEqual(brief._signed(length, -2.54), "−1.0 in")
        self.assertEqual(brief._signed(length, 2.54), "+1.0 in")

    def test_a_gap_that_rounds_to_zero_is_at_ideal(self):
        # a gap as its shown You and Ideal subtract (round 40, G-9)
        v = types.SimpleNamespace(
            length=lambda cm: units.length_text(cm, "us"),
            gap=lambda r: units.shown_gap_cm(r["you_cm"], r["ideal_cm"], "us"),
        )

        def row(gap_cm, at_ideal):
            return {"you_cm": 90.0 + gap_cm, "ideal_cm": 90.0, "gap_cm": gap_cm, "at_ideal": at_ideal}

        self.assertEqual(brief.gap_text(v, row(-0.04, False)), "at ideal")
        self.assertEqual(brief.gap_text(v, row(-2.54, True)), "at ideal")
        self.assertEqual(brief.gap_text(v, row(-2.54, False)), "−1.0 in")

    def test_a_gap_is_its_shown_numbers_apart(self):
        """Round 40, G-9: "Waist 36.3 in · Ideal 31.6 in · 4.8 in over": the unrounded values gave 4.8."""
        you, ideal = 36.34 * units.CM_PER_IN, 31.56 * units.CM_PER_IN
        self.assertEqual(units.length_text(units.shown_gap_cm(you, ideal, "us"), "us"), "4.7 in")
        self.assertEqual(units.length_text(you - ideal, "us"), "4.8 in")

    def test_a_zero_gap_reads_none_as_the_card_says(self):
        self.assertEqual(brief.gap_amount(-1.0, "us", 1), "none")
        self.assertEqual(brief.gap_amount(0.0, "metric", 0), "none")
        self.assertEqual(brief.gap_amount(0.01, "us", 0), "none")
        self.assertEqual(brief.gap_amount(4.5359237, "us", 0), "10 lb")

    def test_an_empty_mean_is_null_in_both_blocks(self):
        b = planned_brief([helpers.entry("waist", 92.0, d(3)), helpers.entry("resting_hr", 58.0, d(40), unit="bpm")])
        self.assertIsNone(rows(b, "wearables_30_days")["resting_hr"]["mean_30_days"])
        self.assertIsNone(rows(b, "daily_ideals")["resting_hr"]["mean_30_days"])

    def test_a_fitness_test_says_its_unit(self):
        tests = rows(planned_brief([helpers.entry("waist", 92.0, d(3))]), "fitness")
        got = {k: tests[k]["unit"] for k in tests}
        want = {"vo2max": "mL/kg/min", "pushups": "count", "one_leg_stand": "s", "sit_to_stand": "score"}
        self.assertEqual(got, want)

    def test_the_stop_line_is_iso_in_the_brief_and_short_on_the_card(self):
        home = helpers.new_home()
        reading = [helpers.entry("bp_systolic", 188.0, d(1), unit="mmHg")]
        helpers.write_index(home, scenarios.mockup() + reading)
        helpers.run(home, "plan-brief")
        flag = read(home, "plan-brief.json")["stop_flags"][0]["text"]
        self.assertIn(f"on {str(d(1))[:10]}.", flag)
        self.assertRegex(helpers.run(home, "card")[0]["plan"]["stop"], r"on [A-Z][a-z]{2} \d+\.")


class SiteOverTest(unittest.TestCase):
    """B13, M-84, K11: "over" reads the site's own allowable, not the third reading's 5 mm floor."""

    def test_the_four_small_sites(self):
        for site, gap_cm in (("calf", 0.9), ("ankle", 0.9), ("thigh_above_knee", 0.9), ("wrist", 0.7)):
            self.assertTrue(oracle.site_over(site, gap_cm), site)
            self.assertEqual(brief.site_status({"id": site, "gap_cm": gap_cm}, False), "over", site)

    def test_the_oracle_agrees_on_every_site_either_side(self):
        for site, mm in oracle.ALLOW_MM.items():
            for gap_cm in (2 * mm / 10 - 0.05, 2 * mm / 10 + 0.05):
                want = "over" if oracle.site_over(site, gap_cm) else "at"
                self.assertEqual(brief.site_status({"id": site, "gap_cm": gap_cm}, False), want, (site, gap_cm))

    def test_the_waist_priority_keeps_its_threshold(self):
        self.assertEqual(brief.PRIORITY_ERRORS * dictionary.allowable_cm("waist"), 2.4)


class EstimateFloorTest(unittest.TestCase):
    """B13, M-88: 140 kg on a 62 cm waist printed "−15%": an estimate under the 2% bound is none."""

    def body(self, kg, waist_cm):
        home = helpers.new_home()
        helpers.write_index(
            home,
            scenarios.height_only()
            + [helpers.entry("weight", kg, d(1), unit="kg"), helpers.entry("waist", waist_cm, d(2))],
        )
        return helpers.run(home, "plan-brief")[1], read(home, "plan-brief.json")

    def test_an_impossible_estimate_is_no_estimate(self):
        _, b = self.body(140.0, 62.0)
        self.assertIsNone(b["body_fat"])
        self.assertIsNone(b["gaps"])

    def test_a_real_estimate_stands(self):
        _, b = self.body(95.0, 95.0)
        self.assertEqual(b["body_fat"]["pct"], "22%")

    def test_the_oracle_agrees(self):
        entries = [helpers.entry("weight", 140.0, d(1), unit="kg"), helpers.entry("waist", 62.0, d(2))]
        self.assertEqual(oracle.body_fat(scenarios.height_only() + entries, scenarios.TODAY), (None, None))


class ScaleMeasuresTest(unittest.TestCase):
    """B14, K6: D144 wins. A scale's body fat and lean mass never reach the brief."""

    def measures(self, *entries):
        return rows(planned_brief([helpers.entry("waist", 92.0, d(3)), *entries]), "body_measures")

    def scale(self, metric, value, source):
        return helpers.entry(metric, value, d(1), source, unit="%" if metric == "body_fat_pct" else "kg")

    def test_a_scales_reading_is_absent(self):
        for source in ("apple_health", "health_connect"):
            got = self.measures(self.scale("body_fat_pct", 24.0, source), self.scale("lean_mass", 70.0, source))
            self.assertNotIn("body_fat_pct", got)
            self.assertNotIn("lean_mass", got)

    def test_a_scan_stands_behind_a_later_scale_reading(self):
        scan = helpers.entry("body_fat_pct", 19.0, d(5), "document", unit="%")
        got = self.measures(scan, self.scale("body_fat_pct", 24.0, "health_connect"))
        self.assertEqual(got["body_fat_pct"]["latest"], "19.0%")

    def test_a_scales_weight_stands(self):
        got = self.measures(helpers.entry("weight", 90.0, d(1), "apple_health", unit="kg"))
        self.assertIn("weight", got)


if __name__ == "__main__":
    unittest.main()
