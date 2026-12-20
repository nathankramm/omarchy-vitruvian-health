"""D175: the behavior fixes of the wording audit (Part E), each pinned by name; D174's engine rules
that are behavior rather than a string; and the schema-51 migration. The QML-only fixes are in
tests/test_qml_d175.py."""

import datetime as dt
import json
import os
import shutil
import tempfile
import unittest
import zipfile

import helpers
import scenarios
from scenarios import d
from test_add import start_add
from test_coach import HOME_GYM, check, exercise, one_day, profile_save, ready_home, valid_plan
from vitruvian import (
    agent,
    changelog,
    dictionary,
    dose,
    export,
    intake,
    notes,
    plan,
    profile,
    proposal,
    units,
    verbs_coach,
    views_add,
)
from vitruvian.store import Store

TODAY = dt.date(2026, 10, 30)
NOW = dt.datetime(2026, 10, 30, 12, 0, tzinfo=dt.UTC)


def card_of(entries):
    home = helpers.new_home()
    helpers.write_index(home, entries)
    return helpers.run(home, "card")[0]


def sample_home():
    home = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
    shutil.copytree(os.path.join(helpers.FIXTURES, "sample"), home)
    return home


def write_json(home, name, data):
    with open(os.path.join(home, name), "w", encoding="utf-8") as f:
        json.dump(data, f)


class PlanCheckTypes(unittest.TestCase):
    """E1, E2: the refusals fire; a wrong type never raises."""

    def test_e1_wrong_types_are_refused_not_a_crash(self):
        home, b = ready_home()
        for over, reason in (
            ({"habits": 5}, "habits must be a list of lines"),
            ({"habits": [1]}, "habits must be a list of lines"),
            ({"summary": 5}, "summary must be non-empty text"),
            ({"food": 5}, "food must be non-empty text"),
            ({"sessions": [{"name": 5, "exercises": []}]}, "sessions[0] needs a name"),
        ):
            with self.subTest(over=over):
                out, code = check(home, valid_plan(b, **over))
                self.assertEqual(code, 1, out)
                self.assertTrue(any(reason in r for r in out["reasons"]), out["reasons"])

    def test_r5_a_wrong_id_or_kind_is_refused_with_or_without_an_other_line(self):
        for line in ("", "landmine"):
            home, _ = ready_home()
            if line:
                setup = json.loads(json.dumps(HOME_GYM))
                setup["equipment"]["other"] = {"text": line}
                self.assertEqual(profile_save(home, setup)[1], 0)
            helpers.run(home, "plan-brief")
            with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
                b = json.load(f)
            for bad in ([], ["a"], {}, {"a": 1}):
                landmine = {"id": "other", "name": "Landmine press", "item": "landmine", "loads": ["shoulder"]}
                dose = {"sets": 3, "reps": [8, 10], "rest_s": 90, "rir": 2, "workaround": "x", "bad_weather": ""}
                for ex in ({**exercise(), "id": bad}, {**landmine, **dose, "kind": bad}):
                    with self.subTest(line=line, ex=ex):
                        self.assertTrue(self.answers(plan.check, valid_plan(b, sessions=one_day(ex)), b))

    def test_r5_a_wrong_id_has_no_kind_and_no_session_time(self):
        for bad in ([], ["a"], {}, {"a": 1}):
            self.assertIsNone(self.answers(dose.kind_of, {"id": bad}, {}))
            self.assertIsNone(self.answers(dose.kind_of, {"id": "other", "kind": bad}, {}))
            self.assertIsNone(self.answers(dose.session_minutes, [{"id": bad}], {}))

    def answers(self, function, *args):
        """What the function returns; a raise fails the assertion, so a mutant that crashes is a kill."""
        try:
            return function(*args)
        except TypeError as e:
            self.fail(f"raised {e!r}")

    def test_e1_the_kidney_check_reads_only_text(self):
        brief = {"nutrition": {"protein_g_per_day": {"kidney": "line", "high": 75, "text": "75 g a day"}}}
        self.assertEqual(plan._check_kidney_protein({"habits": 5, "food": 3, "summary": None}, brief), [])

    def test_e2_no_none_days_in_a_refusal(self):
        out = plan._check_sessions([{}] * 8, {}, plan.Allowed([], {}), False, set(), 0)
        self.assertIn("8 sessions: at most 7", out)
        self.assertFalse([r for r in out if "None" in r], out)

    def test_e2_one_day_is_singular(self):
        out = plan._check_sessions([{}] * 2, {"days_per_week": 1}, plan.Allowed([], {}), False, set(), 0)
        self.assertIn("2 sessions: Your setup has 1 training day a week", out)

    def test_e2_one_untraced_number_is_refused_once(self):
        home, b = ready_home()
        out, code = check(home, valid_plan(b, summary="Lose fat, build muscle: walk 4,321 steps."))
        self.assertEqual(code, 1, out)
        self.assertEqual(len([r for r in out["reasons"] if "4,321" in r]), 1, out["reasons"])

    def test_e2_a_number_without_a_unit_is_still_refused(self):
        home, b = ready_home()
        out, _ = check(home, valid_plan(b, summary="Lose fat, build muscle: walk 4,321 easy blocks."))
        self.assertIn("the number 4,321 in the summary is not in the brief", out["reasons"])

    def test_e9_the_stop_line_is_the_engines_with_its_period(self):
        self.assertEqual(plan.DOCTOR, "See your doctor before starting.")
        brief = {"brief_id": "b", "stop_flags": ["x"], "training_profile": None}
        kept = plan.accept({"summary": "See your doctor before starting"}, brief, TODAY, NOW)
        self.assertEqual(kept["summary"], "See your doctor before starting.")
        self.assertEqual(plan._check_stop({"summary": "See your doctor before starting"}), [])


class AddAndImport(unittest.TestCase):
    def test_e5_the_banner_keeps_dexa_and_lowers_the_rest(self):
        class View:
            def __init__(self, entries):
                self.record = type("R", (), {"entries": entries})
                self.store = type("S", (), {"read_json": lambda _s, _n: {"proposal": "p"}})()

            def date(self, day):
                return "Oct 25"

        doc = {"name": "dexa.pdf", "sha256": "0"}
        fat = {"proposal": "p", "source": "document", "metric": "body_fat_pct", "date": "2026-10-25", "doc": doc}
        self.assertEqual(intake.banner(View([fat]))["text"], "Added 1 value from your Oct 25 DEXA scan")
        lab = {**fat, "metric": "ldl_c", "doc": {"name": "labs.pdf", "sha256": "0"}}
        self.assertEqual(intake.banner(View([lab]))["text"], "Added 1 value from your Oct 25 lab report")

    def test_e6_a_failed_import_says_one_sentence_with_one_period(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "other.zip")
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("note.txt", "not an export")
        out, code = helpers.run(home, "import-apple-health", path)
        self.assertEqual(code, 1, out)
        with open(os.path.join(home, "status.json"), encoding="utf-8") as f:
            message = json.load(f)["message"]
        self.assertEqual(message, "This file is not an Apple Health export (export.zip).")
        self.assertEqual(out["error"], message)

    def test_e8_a_held_value_shows_as_read_with_plain_bounds(self):
        lo, hi = units.bounds("ldl_c")
        shown = f"{units.trimmed(lo)}–{units.trimmed(hi)} mg/dL"
        got = proposal._bounds_reason("ldl_c", 9000.0, None, ("9000", "mg/dL"))
        self.assertEqual(got, f"9000 mg/dL is outside {shown}: check it was read right.")
        self.assertNotIn(".0", got)

    def test_e8_a_value_in_another_unit_shows_the_converted_number(self):
        got = proposal._bounds_reason("ldl_c", 9000.0, None, ("232.7", "mmol/L"))
        self.assertTrue(got.startswith("9,000 mg/dL is outside"), got)

    def test_e12_an_unreadable_proposal_says_what_to_do(self):
        home, _ = start_add()
        with open(os.path.join(home, "proposal.json"), "w", encoding="utf-8") as f:
            f.write("not json")
        review = helpers.run(home, "card")[0]["held"]
        self.assertEqual(review["error_text"], views_add.UNREADABLE)
        self.assertFalse(review["ok"])

    def test_c1_a_held_row_has_no_status_word(self):
        self.assertEqual(
            views_add._status_text({"status": "held", "reason": "Unit unclear: check it was read right."}),
            "Unit unclear: check it was read right.",
        )

    def test_c1_no_date_says_fix_because_nothing_was_read(self):
        self.assertEqual(proposal.parse.date("", "us", TODAY), (None, "No date: add it with Fix."))


class SetupRefusals(unittest.TestCase):
    def test_e13_a_bad_weights_box_names_the_field_not_a_path(self):
        home = helpers.new_home()
        setup = {**HOME_GYM, "equipment": {**HOME_GYM["equipment"], "dumbbells": {"weights": "heavy"}}}
        out, code = helpers.run(home, "profile-save", json.dumps(setup))
        self.assertEqual(code, 1, out)
        said = "must be a list like 35, 53, 75 or a range like 5–50, in pounds"
        self.assertEqual(out["shown"], [f"Dumbbell weights {said}."])
        self.assertEqual(out["reasons"], [f"equipment.dumbbells.weights {said}"])

    def test_e13_an_unmapped_refusal_never_shows_its_path(self):
        self.assertEqual(profile.shown_reasons(["nope.x is odd"]), ["Vitruvian could not save Your setup. Try again."])

    def test_c8_one_day_a_week(self):
        saved = {**HOME_GYM, "days_per_week": 1, "equipment": {}, "limit_parts": []}
        self.assertIn("· 1 day a week ·", profile.line(saved, "us"))


class CardRules(unittest.TestCase):
    def test_e7_agent_names_are_proper_nouns(self):
        card = card_of(scenarios.height_only())
        self.assertTrue(card["onboarding"]["agent_line"].startswith("Yours is Claude, your Omarchy default."))
        self.assertEqual(
            [agent.display_name(n) for n in ("codex", "gemini", "opencode", "")], ["Codex", "Gemini", "OpenCode", ""]
        )

    def test_e14_one_display_spelling_for_every_lab_unit(self):
        for written, shown in (
            ("IU/L", "U/L"),
            ("uIU/mL", "µIU/mL"),
            # TSH's own unit spelled as printed (round 38, G-10)
            ("mIU/L", "mIU/L"),
            ("ug/L", "µg/L"),
            ("mL/min/1.73m2", "mL/min/1.73 m²"),
            ("mg/dL", "mg/dL"),
        ):
            with self.subTest(written=written):
                self.assertEqual(units.lab_unit(written), shown)

    def test_e14_ranges_change_typography_only(self):
        for written, shown in (
            ("100-199", "100–199"),
            ("4.8 - 5.6", "4.8–5.6"),
            (">39", "> 39"),
            ("<90", "< 90"),
            (">=50", "≥ 50"),
            ("", ""),
            (None, ""),
        ):
            with self.subTest(written=written):
                self.assertEqual(units.range_text(written), shown)

    def test_e14_percent_touches_its_number(self):
        self.assertEqual(units.with_unit("5.3", "%"), "5.3%")
        self.assertEqual(units.with_unit("92", "mg/dL"), "92 mg/dL")
        self.assertEqual(units.with_unit("7", ""), "7")

    def test_e14_health_review_and_the_export_share_the_mapping(self):
        lab = scenarios.height_only() + [
            helpers.entry(
                "alt",
                30.0,
                d(3),
                "document",
                orig={"value": "30", "unit": "IU/L", "label": "ALT"},
                lab_range="0-44",
            )
        ]
        row = next(r for r in card_of(lab)["health"]["labs"] if r["id"] == "alt")
        self.assertEqual((row["text"], row["lab_range"]), ("30 U/L", "0–44"))

    def test_e15_no_reading_in_30_days_says_so(self):
        old = scenarios.height_only() + [helpers.entry("resting_hr", 55.0, d(40), "apple_health")]
        row = next(r for r in card_of(old)["health"]["daily"] if r["id"] == "resting_hr")
        # D514: plain words where "—" was
        self.assertEqual(row["mean30"], "No data in 30 days")

    def test_e15_the_brief_never_quotes_the_dash(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup() + [helpers.entry("resting_hr", 55.0, d(40), "apple_health")])
        profile_save(home, HOME_GYM)
        helpers.run(home, "plan-brief")
        with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
            wearables = json.dumps(json.load(f)["wearables_30_days"], ensure_ascii=False)
        for words in ("—", "No data in 30 days"):
            self.assertNotIn(words, wearables)

    def test_e16_one_line_says_what_a_plan_needs(self):
        p = card_of(scenarios.height_only())["plan"]
        # D187: the line says what Make a plan waits for, and links to the check-in
        self.assertEqual(p["coach"]["reason"], "Make a plan waits for a weigh-in and a waist measurement.")
        self.assertEqual(p["text"], "")

    def test_e18_definitions_height_units_for_a_us_user(self):
        groups = card_of(scenarios.height_only())["reference"]["groups"]
        height = next(r for g in groups for r in g["rows"] if r["id"] == "height")
        self.assertEqual(height["units"], "ft and in, cm")

    def test_e19_the_dead_helpers_are_gone(self):
        self.assertFalse(hasattr(units, "ago_text"))
        self.assertFalse(hasattr(views_add, "unmeasured_text"))

    def test_e20_a_date_next_year_keeps_its_year_on_the_fitness_line(self):
        tests = [helpers.entry("pushups", 30.0, "2026-10-04", "checkin")]
        status = card_of(scenarios.height_only() + tests)["health"]["fitness_status"]
        self.assertEqual(status["text"], "Due Jan 3, 2027")

    def test_b11_dates_read_the_same_for_a_metric_user(self):
        self.assertEqual(units.date_text("2026-11-02", "metric", TODAY), "Nov 2")
        self.assertEqual(units.date_text("2027-01-03", "metric", TODAY), "Jan 3, 2027")

    def test_b7_the_stop_line_and_a_missing_side(self):
        record = type(
            "R", (), {"of": lambda _s, m: [{"date": "2026-10-29", "value": 122}] if m == "bp_diastolic" else []}
        )
        text = notes.bp_stop(record(), TODAY, "us")
        self.assertEqual(
            text,
            "Blood pressure –/122 mmHg on Oct 29. Seek medical care now."
            " If the reading is wrong, remove it in Records.",
        )

    def test_c4_a_soft_doctor_line_follows_one_fact(self):
        self.assertEqual(
            notes.WEIGHT_NOTE, "Your weight is down more than 5% in 6 months. Consider checking with your doctor."
        )
        self.assertEqual(
            notes.BP_NOTE,
            "Your 14-day average blood pressure is 130/80 mmHg or more. Consider checking with your doctor.",
        )


class FailedPlan(unittest.TestCase):
    """B6: the tab says one sentence; the reasons reach the agent with Rewrite plan."""

    def failed_home(self, with_plan):
        home, b = ready_home()
        if with_plan:
            check(home, valid_plan(b))
        out, code = check(home, valid_plan(b, focus=["nope"]))
        self.assertEqual(code, 1, out)
        return home, out["reasons"]

    def test_no_reasons_on_the_card(self):
        home, _ = self.failed_home(with_plan=False)
        p = helpers.run(home, "card")[0]["plan"]
        self.assertNotIn("reasons", p)
        self.assertEqual(
            p["failed"],
            {"text": "Your agent's last plan didn't pass Vitruvian's check.", "link": "Rewrite plan ›", "passed": ""},
        )
        self.assertEqual(p["text"], "")

    def test_an_older_plan_stays_below(self):
        home, _ = self.failed_home(with_plan=True)
        p = helpers.run(home, "card")[0]["plan"]
        self.assertEqual(p["failed"]["passed"], "The plan below is your last plan that passed.")

    def test_the_reasons_go_to_the_agent(self):
        home, reasons = self.failed_home(with_plan=False)
        store = Store(home)
        self.assertEqual(verbs_coach.last_reasons(store), reasons)
        prompt = verbs_coach.plan_prompt(home, "us", reasons)
        # the reasons go in request.json, never on the agent's command line (round 28, review E8)
        self.assertTrue(prompt.startswith("Your last plan.json failed plan-check: its reasons are in "), prompt)
        self.assertIn("request.json under last_reasons", prompt)
        self.assertNotIn(reasons[0], prompt)
        self.assertNotIn("failed plan-check", verbs_coach.plan_prompt(home, "us"))


class Definitions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        groups = card_of(scenarios.mockup())["reference"]["groups"]
        cls.groups = {g["id"]: g for g in groups}
        cls.rows = {r["id"]: r for g in groups for r in g["rows"]}

    def test_b9_a_citation_shows_without_its_finding(self):
        self.assertTrue(self.rows["ldl_c"]["evidence"])
        for line in self.rows["ldl_c"]["evidence"].split("\n"):
            self.assertRegex(line, r"(PMID \d+|\d)$")
        self.assertNotIn("for_the_plan", self.rows["ldl_c"])

    def test_c12_a_derived_site_names_its_ratio(self):
        self.assertEqual(
            self.rows["neck"]["source"],
            "Derived from the anchor using ANSUR II proportions: ideal = 0.217 × your height.",
        )

    def test_c12_the_shared_note_shows_once_under_body(self):
        self.assertIn("4,082 U.S. Army men", self.groups["body"]["note"])
        self.assertEqual(self.groups["labs"]["note"], "")

    def test_c3_the_estimate_line(self):
        measure = self.rows["body_fat_pct"]["measure"]
        self.assertIn("Army one-site equation (2023)", measure)
        self.assertIn("Estimate, on average about 3 points under a DEXA scan. A DEXA scan is more precise.", measure)

    def test_lp_a_entries_carry_their_unit_and_the_name_stays_lp_a(self):
        self.assertTrue(self.rows["lpa_mass"]["line"].startswith("Lp(a), mg/dL · "))
        self.assertTrue(self.rows["lpa_molar"]["line"].startswith("Lp(a), nmol/L · "))
        self.assertEqual(dictionary.get("lpa_mass")["label"], "Lp(a)")
        self.assertEqual(dictionary.get("lpa_molar")["label"], "Lp(a)")


class Export(unittest.TestCase):
    def markdown(self, home):
        return helpers.run(home, "export-copy")[0]["markdown"]

    def test_e17_an_empty_body_says_it_once(self):
        home = helpers.new_home()
        helpers.write_index(home, [])
        body = self.markdown(home).split("## Body\n", 1)[1].split("## ", 1)[0]
        self.assertIn("Needs a weigh-in and a waist measurement", body)
        self.assertNotIn("None yet", body)

    def test_e17_the_page_draws_the_note_alone(self):
        s = export.section("Body", ["You"], [], "Needs a weigh-in and a waist measurement")
        self.assertEqual(sum("note" in line for line in export._html_piece(s)), 1)
        self.assertEqual(export._fixed_pt(s), export.HEADING_PT + export.GAP_PT)

    def test_the_title_carries_the_year(self):
        self.assertTrue(self.markdown(sample_home()).startswith("# Vitruvian · Oct 30, 2026\n"))

    def test_the_body_fat_row_names_its_source(self):
        text = self.markdown(sample_home())
        self.assertIn("| Body fat (DEXA scan, Oct 21, and your weight since) | 17.6% | 13.5% |", text)

    def test_an_estimate_says_so_under_the_table(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.one_checkin())
        text = self.markdown(home)
        self.assertRegex(text, r"\| Body fat \(estimate from your waist on \w{3} \d+\) \|")
        self.assertIn("Estimate, on average about 3 points under a DEXA scan. A DEXA scan is more precise.", text)

    def test_rows_style_their_cells_as_the_window_does(self):
        tape = export.section("Tape", ["You"], [["Neck", "16 in", "15 in", "+1 in", "107%"]], cells=export.BODY_CELLS)
        row = next(line for line in export._html_piece(tape) if "Neck" in line)
        self.assertIn(
            '<td class="value"><span class="whole">16 in</span></td><td class=""><span class="whole">15 in</span></td>',
            row,
        )
        self.assertIn('<td class="dim">107%</td>', row)


class Schema51Migration(unittest.TestCase):
    """A folder written under schema 50 reads under 51: nothing on disk needed rewriting."""

    def test_an_old_failed_check_and_an_old_typed_note(self):
        home = sample_home()
        write_json(home, "plan-check.json", {"ok": False, "reasons": ["brief_id does not match plan-brief.json"]})
        os.utime(os.path.join(home, "plan-check.json"))
        with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
            f.write("{}")
        os.utime(os.path.join(home, "plan-check.json"), (2_000_000_000, 2_000_000_000))
        old_note = helpers.entry(
            "bp_systolic",
            128.0,
            d(2),
            "document",
            doc={"sha256": "1" * 64, "name": "Typed note, Oct 28, 2026"},
            proposal="old-typed",
        )
        with open(os.path.join(home, "index.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(old_note) + "\n")
        card = helpers.run(home, "card")[0]
        self.assertEqual(card["schema"], 127)
        self.assertNotIn("reasons", card["plan"])
        self.assertEqual(card["plan"]["failed"]["passed"], "The plan below is your last plan that passed.")
        typed = next(g for g in card["records"]["groups"] if g["id"] == "typed")
        self.assertTrue(typed["lines"])
        self.assertEqual(changelog.kind_of([old_note]), "typed")

    def test_the_window_paints_this_schema(self):
        with open(os.path.join(helpers.REPO, "qml", "Engine.qml"), encoding="utf-8") as f:
            self.assertIn("schema: 127", f.read().replace("property int ", "").replace("readonly ", ""))


if __name__ == "__main__":
    unittest.main()
