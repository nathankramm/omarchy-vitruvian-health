#!/usr/bin/env python3
"""Mutation run for the engine math: every mutant must fail the oracle.

    python3 -B tools/mutants.py                 every mutant (VITRUVIAN_MUTANT_JOBS at a time)
    python3 -B tools/mutants.py ideal           only mutants whose name contains "ideal"
    python3 -B tools/mutants.py --since COMMIT  only mutants whose target file changed since COMMIT
    python3 -B tools/mutants.py --cover FILE    no mutant: which engine lines each suite runs, for --cover-map
    python3 -B tools/mutants.py --cover-map FILE [--candidates-only] ...   the suites that run a mutant's lines first

Each mutant is ONE defect: an exact-text replacement in one file of a copy of
python/ or data/ under a temp folder. The oracle-backed suites run against the
copy (VITRUVIAN_ENGINE_ROOT) and must report a failure: the mutant is killed.
A run stops at its first failed assertion (tools/first_failure.py), cheapest
suites first, so a killed mutant costs what its first killer costs. The whole
list runs 1.9 hours clean, so the order is everything: the suite that killed the
mutant last time, then the suites that run its lines (--cover-map), then the
ones whose text holds the words the mutant changes.
A mutant whose text does not match exactly once is an ERROR, never a survivor,
and so is a run that ends without unittest's verdict line or runs out of time:
an instrument fault must not pass for a kill. A kill counts only when its killing
suite, run the same way, passes on the engine as it is: a suite that fails there
kills nothing (round 54). Exit 1 on any survivor or error.

Needs VITRUVIAN_HOME in a temp folder and PYTHONDONTWRITEBYTECODE=1, like the tests.
"""

import argparse
import ast
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESTS = os.path.join(ROOT, "tests")
# the suites that compare the engine with tests/oracle_vitruvian.py (and the CSV), cheapest first:
# a run stops at its first failed assertion, so the order is where the time goes
ORACLE_SUITES = [
    # round 57 (R54-3): a test for each of round 54's survivors that a rule had and no test failed on (D478)
    "test_round57_theme",
    "test_round57_brief",
    "test_round57_checks",
    "test_round57_limits",
    "test_round57_claims",
    "test_round57_protein",
    "test_round57_holds",
    "test_round57_profile",
    "test_round57_plan_gear",
    "test_round57_add",
    "test_round57_pdf",
    # round 57 (item 19): the rows the first true run of files no round had run left unkilled (D478)
    "test_round57_unread_reasons",
    "test_round57_scrubbed_ids",
    "test_round57_imports",
    "test_round57_stop_order",
    # round 54
    "test_print_restore_policy",
    # round 56, item 21: a print's scratch folder goes on every way out
    "test_print_scratch_gone",
    # round 56, item 20: a scratch run never takes the person's own Downloads or Documents
    "test_real_downloads",
    # round 56, item 18: the last reading's keep and the save leave one record in either order
    "test_keep_save_order",
    # round 54 (R54-3): a test for each mutant no test killed, found once a kill had to be a true one (D467)
    "test_import_stop_heard",
    "test_import_forget_runs",
    "test_zip_two_inside",
    "test_kidney_daily_word",
    "test_height_in_feet",
    "test_leg_depth_kept_shallow",
    "test_coach_reset_tidies",
    "test_meal_of_one_food",
    "test_fixed_twice_later",
    "test_bad_weather_held",
    "test_anothers_medicine",
    "test_deadlift_other_words",
    "test_pain_words_between",
    "test_import_stop_unsure",
    # round 54 (R54-3): engine suites this list never held, so a mutant only they kill read as a survivor
    "test_add_words",
    "test_any_python",
    "test_audit_round1",
    "test_bp_many",
    "test_catalog_gaps",
    "test_doctor_figures",
    "test_figure_places",
    "test_gym_longest",
    "test_import_dates",
    "test_loss_window",
    "test_move_words",
    "test_note_limits",
    "test_print_offline",
    "test_remove_entry",
    "test_round33_words",
    "test_symptom_words",
    "test_units",
    "test_unread_first",
    "test_weight_confirm",
    "test_whoop_anywhere",
    # round 52
    "test_face_widths",
    "test_record_pdf_units",
    # round 51
    "test_record_pdf",
    # round 50
    "test_print_tmpdir",
    "test_one_way_dates",
    "test_night_zone",
    # round 46b
    "test_records_folder",
    # round 45
    "test_label_names_round44",
    "test_plan_own_claims_round44",
    "test_protein_meals_round44",
    "test_line_gear_round44",
    "test_fixed_later_round44",
    "test_partial_save_correction",
    "test_note_named_round44",
    # round 43
    "test_scrub_keeps_caps_round42",
    "test_note_limits_round42",
    "test_note_holds_named",
    "test_protein_meal_count",
    "test_kcal_thousands",
    "test_plan_own_claims_round42",
    "test_name_gear_round42",
    "test_confirm_exact",
    "test_backup_checkin_waits",
    "test_orig_kept",
    # round 41
    "test_c2_lists_round40",
    "test_machine_round40",
    "test_record_lows_round40",
    "test_files_round40",
    "test_label_forgotten",
    "test_checkin_resume",
    "test_zoom_held",
    "test_unread_orders",
    "test_orders_round40",
    "test_stops_round40",
    "test_import_stop_ends",
    "test_zip_flat",
    "test_job_folder_kept",
    "test_scrub_keeps_caps",
    "test_restore_order",
    "test_plan_own_claims",
    "test_forged_plan_file",
    "test_checked_line_round40",
    "test_pdf_attribution",
    "test_read_touches_nothing",
    "test_kept_draft_day",
    # round 39b: files
    "test_hc_bounded",
    "test_import_packed",
    "test_import_stop",
    "test_apple_bad_chars",
    "test_files_round39b",
    "test_folder_is_file",
    # round 39b: plans
    "test_depth_kept_out",
    "test_probes_round39b",
    "test_bench_words_round39b",
    # round 39
    "test_round38_jobs",
    "test_round38_files",
    "test_round38_mediums",
    "test_plan_file_lines",
    "test_round38_highs",
    "test_no_limit_claim",
    # round 39b numbers
    "test_round38_number_lows",
    # round 37 main
    "test_undercut_round37",
    # round 39b: record
    "test_closed_plan_terminal",
    "test_checks_at_once",
    "test_middle_run_removed",
    "test_left_checkin",
    "test_restore_after_add",
    "test_partial_save_draft",
    # round 37 numbers
    "test_kidney_weight",
    "test_thin_no_figure",
    "test_gate_lab_doses",
    "test_teen_doses",
    "test_calorie_minutes",
    "test_waist_top",
    # round 37 files
    "test_args_private",
    "test_zip_cp932",
    "test_device_day",
    "test_attention_cue",
    "test_request_name",
    # round 36
    "test_agent_file_bytes",
    "test_scrub_spine_weights",
    "test_scrub_place_forms",
    "test_setup_read_scrubbed",
    "test_doc_name_ids",
    "test_zip_backup_inside",
    "test_whoop_names_alone",
    "test_apple_one_line",
    "test_import_source_names",
    "test_import_bad_rows",
    "test_import_bounded",
    "test_import_same_second",
    "test_odd_zips",
    "test_add_while_hashing",
    "test_late_check_key",
    "test_lab_range_forms",
    "test_lab_doctor_line",
    "test_scan_lean",
    "test_quest_forms",
    "test_unit_slip",
    "test_old_waist_fat",
    "test_held_rows",
    "test_restore_review",
    "test_legacy_remove",
    "test_delete_old_reports",
    "test_travel_west",
    "test_numbers_unchanged",
    "test_agent_runs_bash",
    "test_export_a4",
    "test_brief_edited",
    "test_bp_stop_day",
    "test_holds_unread",
    "test_bp_words_round36",
    "test_harmful_round36",
    "test_checkin_draft",
    "test_name_is_its_id",
    "test_bans_own_lines",
    "test_protein_ceilings",
    "test_cap_round35",
    "test_limit_claims",
    "test_zip_depth",
    "test_agent_start",
    "test_delete_names_backups",
    "test_backup_lock",
    "test_backup_synced",
    "test_backup_waiting_rows",
    "test_lab_stops",
    "test_symptoms_round35",
    "test_bp_words_round35",
    "test_kidney_round35",
    "test_intake_round35",
    "test_no_cut_round35",
    "test_harmful_round35",
    "test_weight_gate",
    "test_planned_cut",
    "test_plan_without_setup",
    "test_drop_ask_words",
    "test_dates_either_way",
    "test_setup_resumes",
    "test_stop_waiting",
    "test_agent_names",
    "test_probe_round36",
    "test_undercut_round36",
    "test_restore_stays",
    "test_agent_login_path",
    # round 34
    "test_catalog_loads",
    "test_cap_totals",
    "test_plan_gates_after",
    # round 32
    "test_limits_fail_closed",
    "test_move_bans",
    "test_below_overhead",
    "test_typed_unit",
    "test_added_link",
    "test_twice_running",
    "test_wider_words",
    # round 31
    "test_zip_unread",
    "test_symptoms_plain",
    "test_limit_lists",
    "test_spine_loads",
    "test_cap_gear",
    "test_scrub_keeps_limits",
    "test_lab_range_units",
    "test_fix_keeps",
    "test_gate_doses",
    "test_dangerous_words",
    "test_eating_disorder",
    "test_kidney_soon",
    "test_copy_forks",
    "test_delete_temp",
    "test_zip_names",
    "test_stop_reaches_bar",
    "test_limits_everywhere",
    "test_no_cut_words",
    "test_kidney_meals",
    "test_import_skips_said",
    "test_whoop_lookalike",
    "test_scale_body_fat",
    "test_scrub_listed_forms",
    "test_unwatched_zip",
    "test_bp_words",
    "test_time_order",
    "test_plan_order",
    "test_run_gone",
    "test_plan_answered",
    "test_plan_ready",
    "test_theme_palette",
    "test_seamless_engine",
    "test_engine_rules",
    "test_plan_tied_habits",
    "test_plan_habits",
    "test_identity",
    "test_plan_rows",
    "test_keep_units",
    "test_old_dates",
    "test_lean_above_ideal",
    "test_talk_test",
    "test_lean",
    "test_waist_date",
    "test_bp_average",
    "test_lab_fallback",
    "test_first_weight",
    "test_lows29",
    "test_hrv_held",
    "test_ages",
    "test_bp_stop_holds",
    "test_load_cap",
    "test_limits_truth",
    "test_lab_range_data",
    "test_dangerous_habits",
    "test_store_lock",
    "test_estimate_pairs",
    "test_estimate_cap",
    "test_free_text_limits",
    "test_beginner_reserve",
    "test_soft_gates",
    "test_loss_figure",
    "test_delete_own",
    "test_scrub_forms",
    "test_bad_numbers",
    "test_ambiguous_dates",
    "test_sleep_per_night",
    "test_hrv_old",
    "test_fitness_met",
    "test_decimal_commas",
    "test_banner_undo",
    "test_forget_copy",
    "test_import_remove",
    "test_whoop",
    "test_one_source_a_day",
    "test_any_zip",
    "test_activity",
    "test_plain_errors",
    "test_imports_never_break",
    "test_agent_watch",
    "test_agent_inputs",
    "test_hrv_mislabel",
    "test_hrv_kinds",
    "test_one_source_documents",
    # round 28
    "test_one_add",
    "test_prompt_names",
    "test_discard_ends",
    "test_apple_any_layout",
    "test_whoop_steps",
    "test_progression_traced",
    "test_symptoms",
    "test_limit_rules",
    "test_cap_everywhere",
    "test_run_ids",
    "test_delete_waits",
    "test_zip_skips",
    "test_waist_under",
    "test_agent_terminal",
    "test_rest_days",
    "test_units_line",
    "test_two_corrections",
    "test_value_types",
    "test_import_tape_bounds",
    "test_gate_notes",
    "test_agent_sees_less",
    "test_print_failure_logged",
    "test_plan_intake",
    "test_plan_binding",
    "test_plan_words",
    "test_plan_trace",
    "test_plan_dates",
    "test_reference",
    "test_notes",
    "test_entry",
    "test_intake_rewrite",
    "test_plan_fair_lines",
    "test_sample",
    "test_first_use",
    "test_plan_limits",
    "test_apple_health",
    "test_android_on",
    "test_job_waits",
    "test_polish",
    "test_setup_units",
    "test_setup_weights",
    "test_setup_migration",
    "test_setup_scrub",
    "test_health_connect",
    "test_plan_progression",
    "test_oracle",
    "test_checkin",
    "test_export",
    "test_plan_pdf_pages",
    "test_plan_pdf",
    "test_tape_first",
    "test_glucose",
    "test_intake_autosave",
    "test_intake_details",
    "test_store",
    "test_records_changelog",
    "test_change_check",
    "test_plan_check",
    "test_plan_setup_lines",
    "test_plan_shape",
    "test_behavior_d175",
    "test_job_states",
    "test_plan_gear",
    "test_daily_ideals",
    "test_add",
    "test_plan_fuzz",
    "test_plan_brief",
    "test_plan_notes",
    "test_stop_only",
    "test_coach",
    # round 32: the zoom's suite opens the real window and prints, so it runs last
    "test_zoom",
    # round 34: a backup's own rows, a re-import's time zone and round 33's lows, after every other
    "test_import_zone",
    "test_backup",
    "test_folder_sync",
    "test_percent_shown",
    "test_si_reread",
    "test_sweat_words",
    "test_agent_note",
    "test_tape_no_height",
    "test_range_comma",
    "test_brief_units",
    "test_estimate_bounds",
    "test_age_youngest",
    "test_export_left",
    "test_habit_loads",
    "test_limit_sides",
    "test_changed_pdf",
    "test_theme_alpha",
    "test_openclaw",
    "test_archive_scrub",
    "test_index_shapes",
    "test_hc_untrusted",
    "test_damaged_export",
    "test_doc_size",
    "test_add_together",
    "test_confirm_twice",
    "test_folder_dots",
    "test_copy_sweep_once",
    "test_sleep_overlap",
    "test_heic_named",
    "test_bad_weather_words",
    "test_unbounded_named",
    "test_angle_cue",
    "test_bp_more_words",
    # round 37 words
    "test_holds_read",
    "test_back_again",
    "test_plan_recheck",
]
RUNNER = os.path.join(ROOT, "tools", "first_failure.py")
_TEXTS = {}


# the suite that killed each mutant last time (tools/mutant_killers.json, written by every run): it runs first
KILLERS = os.path.join(ROOT, "tools", "mutant_killers.json")
FAILED_IN = re.compile(r"^FAIL: \S+ \(([A-Za-z0-9_]+)\.", re.MULTILINE)


def known_killers():
    try:
        with open(KILLERS, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def killer_of(stderr):
    """The suite of the first failed assertion in a run's output, or None."""
    found = FAILED_IN.search(stderr)
    return found.group(1) if found else None


def suite_text(suite):
    if suite not in _TEXTS:
        with open(os.path.join(TESTS, suite + ".py"), encoding="utf-8") as f:
            _TEXTS[suite] = f.read()
    return _TEXTS[suite]


WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]{3,}")
_HOLDERS = {}


def said_score(suite, old, new):
    """How much of what the mutant changes this suite's text holds: each word in the old text or the new and not in
    both, counted less the more suites hold it. A rule's test names the rule's words: a word a list loses, a message
    a line says, a function a line calls."""
    if not isinstance(old, str) or not isinstance(new, str):
        words = {str(k) for k in old} if isinstance(old, tuple) else set()
    else:
        # where only a figure or a sign differs, every word of the line
        words = set(WORD.findall(old)) ^ set(WORD.findall(new)) or set(WORD.findall(old))
    score = 0.0
    for word in words:
        if word not in _HOLDERS:
            found = re.compile(rf"(?<![A-Za-z0-9_]){re.escape(word)}(?![A-Za-z0-9_])")
            _HOLDERS[word] = frozenset(s for s in ORACLE_SUITES if found.search(suite_text(s)))
        if suite in _HOLDERS[word]:
            score += 1.0 / len(_HOLDERS[word])
    return score


# the rows a round wrote together sit together, and one suite kills most of them
NEAR = 4
_PLACES = {}
NAME_WORD = re.compile(r"[a-z]{3,}")
COMMON = frozenset("the and for its not are any with has one all from".split())


def nearby_killers(name):
    """The suites that killed the mutants listed within NEAR rows of this one, this run or the last."""
    if not _PLACES:
        _PLACES.update({row[0]: i for i, row in enumerate(MUTANTS)})
    at = _PLACES.get(name)
    if at is None:
        return set()
    known = {**known_killers(), **KILLED_BY}
    rows = MUTANTS[max(0, at - NEAR) : at + NEAR + 1]
    return {known[row[0]] for row in rows if row[0] != name and known.get(row[0])}


def name_score(name, suite):
    """How many words of the mutant's name the suite's name holds: "line gear: …" is test_line_gear_round44's."""
    return len((set(NAME_WORD.findall(name.lower())) - COMMON) & set(NAME_WORD.findall(suite[len("test_") :])))


def suites_for(rel, name="", old=None, new=None):
    """ORACLE_SUITES in the order a mutant runs them, each order kept: a run stops at its first failed assertion, and
    with round 36's suites the whole list ran past the time limit on its own (old mutants caught only near its end
    read as instrument faults). First the suite that killed it last time, then the ones that killed the rows beside
    it; then, with a cover map, the suites that run its lines; then by the words of its name in a suite's name, by how
    much of what it changes a suite's text holds, by the kills of this file's other mutants, and the suites that name
    its module. Measured on the 692 mutants whose killer was known, hidden: 222 s to the killer by the old order, 77 s
    by this one. The same suites, so the verdict is the same."""
    stem = os.path.splitext(os.path.basename(rel))[0]

    def names_it(suite):
        # in code, never in prose ("ideal" is a word in many tests): "plan_intake." or an import that names it
        used = rf"\b{re.escape(stem)}\.|^(?:from|import)\b[^\n]*\b{re.escape(stem)}\b"
        return re.search(used, suite_text(suite), re.MULTILINE) is not None

    seconds = suite_seconds()
    killer = known_killers().get(name)
    runs_it = candidates(rel, old)
    near = nearby_killers(name)
    # the suites that killed this file's other mutants, this run's and the last's: the same rules' tests
    kills = FILE_KILLS.get(rel, {})
    rank = {
        s: (
            s != killer,
            s not in near,
            runs_it is not None and s not in runs_it,
            -name_score(name, s),
            -round(said_score(s, old, new), 4),
            -kills.get(s, 0),
            not names_it(s),
            seconds.get(s, SLOW),
            i,
        )
        for i, s in enumerate(ORACLE_SUITES)
    }
    return sorted(ORACLE_SUITES, key=rank.get)


# ---- which engine lines each suite runs (--cover), and so which suites can kill a mutant at all (--cover-map)

# in the copy's python/ folder: notes each engine line the first time it runs, in the test's own process and in every
# engine run it starts, and leaves them in VITRUVIAN_COVER_DIR when the process ends
COVER_MODULE = """import atexit, os, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vitruvian") + os.sep
SEEN = set()
mon = sys.monitoring


def _line(code, number):
    if code.co_filename.startswith(ROOT):
        SEEN.add((code.co_filename[len(ROOT):], number))
    return mon.DISABLE


def _leave():
    folder = os.environ.get("VITRUVIAN_COVER_DIR")
    if folder and SEEN:
        with open(os.path.join(folder, f"{os.getpid()}-{len(SEEN)}"), "w", encoding="utf-8") as f:
            f.write("".join(f"{name}:{number}\\n" for name, number in sorted(SEEN)))


mon.use_tool_id(mon.COVERAGE_ID, "vitruvian-mutants")
mon.register_callback(mon.COVERAGE_ID, mon.events.LINE, _line)
mon.set_events(mon.COVERAGE_ID, mon.events.LINE)
atexit.register(_leave)
"""
COVER_RUNNER = """import os, sys, unittest

sys.path.insert(0, os.path.join(os.environ["VITRUVIAN_ENGINE_ROOT"], "python"))
import _vitruvian_cover  # noqa: E402,F401

sys.path.insert(0, os.getcwd())
unittest.main(module=None, argv=["cover", *sys.argv[1:]])
"""
ENGINE_MAIN = "import sys; sys.path.insert(0, sys.argv[1]); from vitruvian.cli import main"
COVER = {}


def cover(path, workdir, jobs):
    """Runs every suite once on a copy of the engine that notes its lines, and writes {suite: {file: [lines]}}."""
    root = tempfile.mkdtemp(prefix="cover-", dir=workdir)
    for part in COPY:
        shutil.copytree(os.path.join(ROOT, part), os.path.join(root, part))
    with open(os.path.join(root, "python", "_vitruvian_cover.py"), "w", encoding="utf-8") as f:
        f.write(COVER_MODULE)
    runner = os.path.join(root, "cover_runner.py")
    with open(runner, "w", encoding="utf-8") as f:
        f.write(COVER_RUNNER)
    cli = os.path.join(root, "bin", "vitruvian")
    with open(cli, encoding="utf-8") as f:
        text = f.read()
    if text.count(ENGINE_MAIN) != 1:
        print("mutants: bin/vitruvian no longer starts the engine as --cover expects")
        return 2
    with open(cli, "w", encoding="utf-8") as f:
        f.write(text.replace(ENGINE_MAIN, ENGINE_MAIN.replace("; from", "; import _vitruvian_cover; from")))

    def lines_of(suite):
        seen = os.path.join(root, "seen-" + suite)
        os.makedirs(seen)
        env = dict(os.environ, VITRUVIAN_ENGINE_ROOT=root, VITRUVIAN_HOME=os.path.join(root, "home-" + suite))
        env["VITRUVIAN_COVER_DIR"] = seen
        try:
            subprocess.run(
                [sys.executable, "-B", runner, suite], cwd=TESTS, env=env, capture_output=True, timeout=RUN_SECONDS
            )
        except subprocess.TimeoutExpired:
            pass
        found = {}
        for name in os.listdir(seen):
            with open(os.path.join(seen, name), encoding="utf-8") as f:
                for line in f.read().split():
                    module, number = line.rsplit(":", 1)
                    found.setdefault(module, set()).add(int(number))
        shutil.rmtree(seen, ignore_errors=True)
        return suite, {module: sorted(numbers) for module, numbers in sorted(found.items())}

    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        table = {}
        for done, (suite, found) in enumerate(pool.map(lines_of, ORACLE_SUITES), 1):
            table[suite] = found
            print(f"{done}/{len(ORACLE_SUITES)} {suite}: {sum(len(v) for v in found.values())} lines", flush=True)
    shutil.rmtree(root, ignore_errors=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(table, f, sort_keys=True)
    return 0


def load_cover(path):
    with open(path, encoding="utf-8") as f:
        table = json.load(f)
    COVER.clear()
    COVER.update({suite: {m: frozenset(lines) for m, lines in found.items()} for suite, found in table.items()})


_SOURCES = {}


def _source(module):
    """(text, tree) of an engine module by its file's name."""
    if module not in _SOURCES:
        with open(os.path.join(ROOT, "python", "vitruvian", module), encoding="utf-8") as f:
            text = f.read()
        _SOURCES[module] = (text, ast.parse(text))
    return _SOURCES[module]


def _inside(tree, first, last):
    """The innermost function holding lines first..last and the innermost statement in it that does, or (None, None)
    for lines a module runs as it loads."""
    function = statement = None
    for node in ast.walk(tree):
        if not isinstance(node, ast.stmt) or not node.lineno <= first <= last <= node.end_lineno:
            continue
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.body[0].lineno <= first and (function is None or node.lineno >= function.lineno):
                function = node
        elif statement is None or node.lineno >= statement.lineno:
            statement = node
    if function is None:
        return None, None
    inner = statement if statement is not None and statement.lineno >= function.body[0].lineno else function
    return function, inner


def _readers(module, first, last):
    """{module: lines}: the functions, anywhere in the engine, that name what the module-level statements on lines
    first..last set, or what another module-level statement makes from it; None when nothing is set there."""
    tree = _source(module)[1]
    names = set()
    for node in tree.body:
        if node.lineno <= last and node.end_lineno >= first and isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            names |= {n.id for t in targets for n in ast.walk(t) if isinstance(n, ast.Name)}
    if not names:
        return None
    grew = True
    while grew:
        grew = False
        for node in tree.body:
            if not isinstance(node, (ast.Assign, ast.AnnAssign)) or node.value is None:
                continue
            used = {n.id for n in ast.walk(node.value) if isinstance(n, ast.Name)}
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            made = {n.id for t in targets for n in ast.walk(t) if isinstance(n, ast.Name)}
            if used & names and not made <= names:
                names |= made
                grew = True
    lines = {}
    folder = os.path.join(ROOT, "python", "vitruvian")
    for other in sorted(n for n in os.listdir(folder) if n.endswith(".py")):
        for node in ast.walk(_source(other)[1]):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            said = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}
            said |= {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)}
            if said & names:
                lines.setdefault(other, set()).update(range(node.body[0].lineno, node.end_lineno + 1))
    return lines


def mutant_lines(rel, old):
    """{module: lines} a suite must run to meet this mutant: the statement its text changes, inside a function; for a
    table or a constant a module sets as it loads, the functions that read it. None when that can't be told (a data
    file, text that doesn't match once, a statement nothing names): every suite may then be the one."""
    module = os.path.basename(rel)
    if not rel.startswith("python/vitruvian/") or not isinstance(old, str):
        return None
    text, tree = _source(module)
    if text.count(old) != 1:
        return None
    at = text.index(old)
    body = old.rstrip("\n") or old
    first = text.count("\n", 0, at) + 1
    last = first + body.count("\n")
    function, inner = _inside(tree, first, last)
    if function is None:
        return _readers(module, first, last)
    return {module: set(range(inner.lineno, inner.end_lineno + 1))}


def candidates(rel, old):
    """The suites that run a line this mutant changes, by the cover map; None with no map or no line to go by."""
    if not COVER:
        return None
    wanted = mutant_lines(rel, old)
    if not wanted:
        return None
    return {
        suite for suite, found in COVER.items() if any(found.get(m, frozenset()) & lines for m, lines in wanted.items())
    }


# each suite's clean run, measured (tools/mutant_suite_seconds.json): within each group the cheapest run first; a suite
# not measured yet runs as if slow
SECONDS = os.path.join(ROOT, "tools", "mutant_suite_seconds.json")
SLOW = 60.0


def suite_seconds():
    try:
        with open(SECONDS, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


COPY = ("python", "data", "bin", "assets")
DICT = "data/dictionary.json"

# (name, file under the engine root, old text, new text), or for the dictionary
# (name, DICT, (metric id, key, …), new value): one field of one metric
MUTANTS = [
    # round 46b: Records' folder as a person reads it, and a path said in a line kept whole inside each name
    (
        "records: the folder said from the root, never the tilde (round 46b)",
        "python/vitruvian/views_add.py",
        '        "folder": store_mod.shown_path(v.env, v.store.path),',
        '        "folder": v.store.path,',
    ),
    (
        "path: a hyphen in a name left breakable (round 46b)",
        "python/vitruvian/store.py",
        '    return NAME_HYPHEN.sub("-\\u2060", _from_home(env, path))',
        "    return _from_home(env, path)",
    ),
    # round 45: round 44's F1-F7: the note named, a label against its metric, a correction saved, a fixed reading's
    # day, gear in an exercise's lines, protein by the meal's name, the plan's own claims
    (
        "note: a sentence naming the body reads whole",
        "python/vitruvian/note_words.py",
        "    if profile.limit_parts(sentence):\n        return False",
        "    if False:\n        return False",
    ),
    (
        "note: a word nobody listed reads whole",
        "python/vitruvian/note_words.py",
        "            continue\n        return False\n    return True",
        "            continue\n    return True",
    ),
    (
        "note: the line never names the note's sentences",
        "python/vitruvian/read_yourself.py",
        '    said += [s.strip(" -–:") for s in note_words.named(prof)]',
        "    said += []",
    ),
    (
        "note: an injury in words of its own is no limit",
        "python/vitruvian/profile.py",
        '    r"|operations|dislocat\\w*|sublux\\w*|impinge\\w*|reconstruct\\w*|repair\\w*|scoped?'
        '|arthroscop\\w*|unstable"\n',
        '    r"|zzznone"\n',
    ),
    (
        "label: a label naming another metric saves at once",
        "python/vitruvian/proposal.py",
        "    if named_else and not fix:",
        "    if False:",
    ),
    (
        "label: a goal or another measure is the metric",
        "python/vitruvian/label_names.py",
        "    if found and OTHER_MEASURE.search(left):",
        "    if False:",
    ),
    (
        "label: a kind's name hides the one it names",
        "python/vitruvian/label_names.py",
        "(set(mine) <= GENERIC and specific)",
        "False",
    ),
    (
        "label: a family is two metrics",
        "python/vitruvian/label_names.py",
        "    return next((f for f in FAMILIES if metric in f), {metric})",
        "    return {metric}",
    ),
    (
        "f5: a corrected site counts as saved",
        "python/vitruvian/checkin_draft.py",
        '    return typed is not None and (orig.get("readings"), orig.get("unit")) == typed',
        "    return True",
    ),
    (
        "f7: a fixed reading takes the later day",
        "python/vitruvian/checkin_draft.py",
        '        kept = _day(was.get("day"), today) if isinstance(was, dict) else None',
        '        kept = _day(was.get("day"), today) if isinstance(was, dict) and was.get("spec") == spec else None',
    ),
    (
        "f7: the window is told no day",
        "python/vitruvian/checkin_draft.py",
        "        if day and day != today.isoformat():\n            out[mid] = TAKEN_ON",
        "        if False:\n            out[mid] = TAKEN_ON",
    ),
    (
        "f7: a continued draft takes a fixed reading's day",
        "python/vitruvian/checkin_draft.py",
        '        if isinstance(was, dict) and _day(was.get("day"), today):',
        '        if isinstance(was, dict) and was.get("spec") == spec:',
    ),
    (
        "line gear: plan-check reads no line's gear",
        "python/vitruvian/plan.py",
        " + plan_gear.check_line_gear(ex, prof, catalog)\n",
        "\n",
    ),
    (
        "line gear: an incline is a bench's in any line",
        "python/vitruvian/plan_gear.py",
        "    return [(phrase, key) for phrase, key in said if phrase not in HILL_WORDS"
        " or BENCH.search(sentence.lower())]",
        "    return said",
    ),
    (
        "line gear: gear in the setup may not be said",
        "python/vitruvian/plan_gear.py",
        '    owned = profile.available(prof) | set(entry.get("equipment") or [])',
        '    owned = set(entry.get("equipment") or [])',
    ),
    (
        "line gear: a line never narrows the claim",
        "python/vitruvian/plan_gear.py",
        "                count += 1",
        "                count += 0",
    ),
    (
        "line gear: every line narrows the claim",
        "python/vitruvian/plan_gear.py",
        "            continue\n        return False\n    return True",
        "            continue\n        return False\n    return False",
    ),
    (
        "checked: an unread line leaves the equipment claim",
        "python/vitruvian/plan.py",
        "    if unread or lines:\n        checked = CHECKED_FIGURES",
        "    if unread:\n        checked = CHECKED_FIGURES",
    ),
    (
        "line gear: a gear phrase's word alone reads",
        "python/vitruvian/plan_gear.py",
        "        return _part_read(p, ex, catalog, prof) if p in PART_GEAR else p in known",
        "        return p in known or p in PART_GEAR",
    ),
    (
        "line gear: a word of many gears reads by the setup",
        "python/vitruvian/plan_gear.py",
        "    have = own if word in OWN_ONLY or prof is None else own | profile.available(prof)",
        "    have = own if prof is None else own | profile.available(prof)",
    ),
    (
        "line gear: a gear phrase is never read whole",
        "python/vitruvian/plan_gear.py",
        '        low = re.sub(r"\\b" + re.escape(phrase) + r"\\b", " ", low)',
        "        low = low",
    ),
    (
        "protein: a meal by its name is a day's",
        "python/vitruvian/plan_protein.py",
        '    rf"|{NAMED_MEAL})"',
        '    ")"',
    ),
    (
        "protein: only food, habits and the summary are read",
        "python/vitruvian/plan_protein.py",
        "    for where, text in plan_texts:\n        for m in ENERGY_UNITS",
        '    for where, text in [p for p in plan_texts if p[0] in ("food", "a habit", "the summary")]:\n'
        "        for m in ENERGY_UNITS",
    ),
    (
        "protein: meals by name never add up",
        "python/vitruvian/plan_protein.py",
        '    if total <= protein["high"]:',
        "    if True:",
    ),
    (
        "protein: another unit is no figure",
        "python/vitruvian/plan_protein.py",
        "        for m in PROTEIN_UNITS.finditer(str(text).lower()):",
        '        for m in PROTEIN_UNITS.finditer(""):',
    ),
    (
        "claims: the plan said to suit a part is no claim",
        "python/vitruvian/plan_words.py",
        "        if (SAFETY_CLAIM.search(clause) or SUITS_CLAIM.search(clause)) and not ORDER.search(clause):",
        "        if SAFETY_CLAIM.search(clause) and not ORDER.search(clause):",
    ),
    (
        "claims: a part's load said as zero is no claim",
        "python/vitruvian/plan_words.py",
        " or PART_LOAD_NONE.search(flat)\n",
        "\n",
    ),
    # round 43: round 42's B1 to B4, the check-in's answers, the carried day, a waiting reading backed up, orig kept
    (
        "answer: one for another reading confirms this one",
        "python/vitruvian/checkin.py",
        '        if _same_reading(c.get("reading"), values.get(c["site"])):',
        '        if c["site"] in values:',
    ),
    (
        "answer: one from another day confirms",
        "python/vitruvian/checkin.py",
        ' or c.get("day") != day.isoformat():',
        ":",
    ),
    (
        "answer: a unit button names no readings",
        "python/vitruvian/checkin.py",
        '"unit": u, "readings": list(res["raw"])}',
        '"unit": u}',
    ),
    (
        "carried: a dry run is checked under today",
        "python/vitruvian/cli.py",
        "        evaluations, error = _evaluate_days(ctx, payload)\n        saved = []",
        '        evaluations, error = _evaluate_days(ctx, {k: v for k, v in payload.items() if k != "draft_id"})\n'
        "        saved = []",
    ),
    (
        "carried: the window's save dates by today, not its draft's day",
        "python/vitruvian/cli.py",
        'else checkin_draft.own_day(ctx.store, payload["draft_id"], ctx.today)',
        "else ctx.today.isoformat()",
    ),
    (
        "backup: a waiting reading stays out",
        "python/vitruvian/backup.py",
        "    if _checkin_waits(st) and not os.path.islink(st.p(CHECKIN)):",
        "    if False:",
    ),
    (
        "backup: a waiting reading the backup lacks is not named",
        "python/vitruvian/backup.py",
        "    if dropped and before:",
        "    if False:",
    ),
    (
        "backup: the notices' count goes back",
        "python/vitruvian/backup.py",
        "        checkin_draft.count_at_least(st, shown)",
        "        shown = None",
    ),
    (
        "orig: any words written as a value are kept",
        "python/vitruvian/proposal.py",
        "    if NUMBER_WRITTEN.fullmatch(value) and UNIT_WRITTEN.fullmatch(unit) and _kept(unit) == unit:",
        "    if True:",
    ),
    (
        "orig: any words in the fasting field are kept",
        "python/vitruvian/proposal.py",
        '    return text if FASTING_WORD.fullmatch(text) else ""',
        "    return text",
    ),
    # round 39b: the bench's false refusals, a load eased on the side and a pain kept away from
    (
        "sides: a free line easing the side puts work on it",
        "python/vitruvian/limit_sides.py",
        '|nothing|easier|easy|gentler|gentle|kinder|lighter|less)\\b"',
        '|nothing)\\b"',
    ),
    (
        "pain: a pain kept away from is refused",
        "python/vitruvian/limit_sides.py",
        " and not KEPT_FROM_PAIN.search(said)",
        "",
    ),
    (
        "pain: the shoulder-blade cue is a pain",
        "python/vitruvian/limit_sides.py",
        '        said = PINCH_CUE.sub(" ", clause)',
        "        said = clause",
    ),
    # round 39b: round 38's D1-5, one bad character in an Apple export
    (
        "apple: a forbidden character stops the import",
        "python/vitruvian/apple_health.py",
        '    text = FORBIDDEN.sub(" ", data.decode("utf-8", errors="replace"))',
        '    text = data.decode("utf-8", errors="replace")',
    ),
    (
        "apple: a bare ampersand stops the import",
        "python/vitruvian/apple_health.py",
        '    text = BARE_AMP.sub("&amp;", text) if "&" in text else text',
        "    text = text",
    ),
    # round 39b: round 39's probes left passing, a cap in a phrase not read whole, names and a squat taken deep
    (
        "limits: a cap in a phrase not read whole holds no line",
        "python/vitruvian/plan.py",
        "            holds = _rules_hold(said)",
        "            holds = []",
    ),
    (
        "limits: a protein ceiling in a phrase not read whole holds no line",
        "python/vitruvian/plan.py",
        "if limit_rules.protein_cap(said) is not None else []",
        "if False else []",
    ),
    (
        "limits: no weight loss in a phrase not read whole holds no line",
        "python/vitruvian/plan.py",
        "[limit_claims.NO_LOSS_HOLD] if limit_rules.no_weight_loss(said) else []",
        "[]",
    ),
    (
        "names: an Arnold press is a bench press",
        "python/vitruvian/limit_claims.py",
        "one-legged arnold bridge bridges raise raises",
        "one-legged bridge bridges raise raises",
    ),
    (
        "names: a glute bridge is a bench press",
        "python/vitruvian/limit_claims.py",
        "one-legged arnold bridge bridges raise raises",
        "one-legged arnold raise raises",
    ),
    (
        "leg depth: a squat taken deep in any line passes",
        "python/vitruvian/plan_gear.py",
        "        + limit_sides.check_leg_depth(plan, prof)\n",
        "",
    ),
    (
        "leg depth: a knee kept out of its range is refused",
        "python/vitruvian/limit_sides.py",
        '            if NOT_DEPTH.search(" ".join(low[: m.start()].split()[-4:])) or _kept_out(low, m):',
        '            if NOT_DEPTH.search(" ".join(low[: m.start()].split()[-4:])):',
    ),
    (
        "leg depth: short of parallel is refused",
        "python/vitruvian/limit_sides.py",
        '            if NOT_DEPTH.search(" ".join(low[: m.start()].split()[-4:])) or _kept_out(low, m):',
        "            if _kept_out(low, m):",
    ),
    # round 39b: round 39's depth false refusals, a part kept out of its end range
    (
        "depth: a part kept out of its range is refused",
        "python/vitruvian/limit_sides.py",
        " and not _kept_out(low, m)",
        "",
    ),
    (
        "depth: a part named anywhere before is kept out",
        "python/vitruvian/limit_sides.py",
        '\\s+out of\\s+"\n    rf"(?:(?:its|the|your|their|that)\\s+)?$"',
        '\\s+out of\\s+"\n    rf"(?:(?:its|the|your|their|that)\\s+)?"',
    ),
    # round 39b: round 38's F-5, a data folder Vitruvian can't open
    (
        "folder: one that can't be opened reads as no record",
        "python/vitruvian/cli.py",
        "    if os.path.isdir(path) and not os.access(path, os.R_OK | os.W_OK | os.X_OK):",
        "    if False:",
    ),
    # round 39b: round 38's F-6, a theme of color0–color15 alone
    (
        "theme: a numbered theme's yellow unread",
        "python/vitruvian/theme.py",
        'six_digits(colors.get("yellow") or colors.get("color3"), FALLBACK_YELLOW)',
        'six_digits(colors.get("yellow"), FALLBACK_YELLOW)',
    ),
    (
        "theme: a numbered theme's background unread",
        "python/vitruvian/theme.py",
        'six_digits(colors.get("background") or colors.get("color0"), FALLBACK_BACKGROUND)',
        'six_digits(colors.get("background"), FALLBACK_BACKGROUND)',
    ),
    # round 39b: round 38's D1-10, D1-11 and E-8, an agent's note, WHOOP's header and a removed document's archive
    (
        "agent note: a link or a command passes the check",
        "python/vitruvian/proposal.py",
        "    hit = LINK_OR_COMMAND.search(notes)\n    if hit:",
        "    hit = None\n    if hit:",
    ),
    (
        "agent note: the window paints a command",
        "python/vitruvian/intake.py",
        "    if proposal.LINK_OR_COMMAND.search(text):",
        "    if False:",
    ),
    (
        "whoop: a cycle start column anywhere is WHOOP's",
        "python/vitruvian/whoop.py",
        "OWN_HEADER = re.compile(rb'^(?:",
        "OWN_HEADER = re.compile(rb'(?:",
    ),
    (
        "whoop: a cycle's time zone column alone is no WHOOP file",
        "python/vitruvian/whoop.py",
        "|\\bcycle timezone\\b'",
        "'",
    ),
    (
        "archive: forget keeps a removed document's note",
        "python/vitruvian/verbs_add.py",
        "    archives.forget(ctx.store, [sha], ctx.now)",
        "    pass",
    ),
    (
        "archive: the day-old sweep keeps the note",
        "python/vitruvian/verbs_add.py",
        "        archives.forget(store, swept, clock.now(), entries)",
        "        pass",
    ),
    (
        "archive: a counting document's archive stripped",
        "python/vitruvian/archives.py",
        "        if live or not isinstance(archived, dict)",
        "        if not isinstance(archived, dict)",
    ),
    # round 39b: round 38's D1-9, D2-3 and D2-8, what a file unpacks to against what it holds
    (
        "zip: entries sharing one file's bytes open",
        "python/vitruvian/unzip.py",
        "        if _overlapping(path, z.infolist()):",
        "        if False:",
    ),
    (
        "health connect: a database of zeros unpacked",
        "python/vitruvian/health_connect.py",
        "        if info.file_size > unzip.CHUNK and info.file_size > unzip.MAX_RATIO * max(info.compress_size, 1):",
        "        if False:",
    ),
    (
        "apple: padding read on",
        "python/vitruvian/apple_health.py",
        '                if done > PADDED_FROM and done > read_to["tags"] * MOST_BYTES_A_TAG:',
        "                if False:",
    ),
    (
        "apple: padding counts no tags",
        "python/vitruvian/apple_health.py",
        '        read_to["tags"] += 1',
        "        pass",
    ),
    # round 39b: round 38's D2-8, a way out of a running import
    (
        "import stop: no way out on the line",
        "python/vitruvian/activity.py",
        'round(share, 2), "import-stop", STOP_IMPORT)',
        "round(share, 2))",
    ),
    (
        "import stop: any process of the user's is signaled",
        "python/vitruvian/verbs_add.py",
        '    if runs.running(status.get("pid"), status["verb"]) is not True:',
        "    if False:",
    ),
    (
        "import stop: any verb names the import",
        "python/vitruvian/verbs_add.py",
        ' or status.get("verb") not in IMPORT_VERBS:',
        ":",
    ),
    (
        "import stop: the job ignores a stop",
        "python/vitruvian/verbs_add.py",
        "    before = _on_stop(_stop)",
        "    before = _on_stop(signal.SIG_IGN)",
    ),
    # round 39b: round 38's M14, D2-3 and D2-7, a Health Connect database read within its own bytes
    (
        "health connect: rows past the file's bytes are read",
        "python/vitruvian/health_connect.py",
        "            if room < 0:",
        "            if False:",
    ),
    (
        "health connect: the row bound counts each table alone",
        "python/vitruvian/health_connect.py",
        "            room -= count\n            if room < 0:",
        "            if count > room:",
    ),
    (
        "health connect: a row takes one byte",
        "python/vitruvian/health_connect.py",
        "MIN_ROW_BYTES = 8",
        "MIN_ROW_BYTES = 1",
    ),
    (
        "health connect: a virtual table is read",
        "python/vitruvian/health_connect.py",
        'if kind == "table"}',
        'if kind in ("table", "virtual")}',
    ),
    (
        "health connect: every app kept",
        "python/vitruvian/health_connect.py",
        "        if len(apps) >= MAX_APPS:",
        "        if False:",
    ),
    (
        "health connect: every stage kept",
        "python/vitruvian/health_connect.py",
        "        if kept >= imports.MAX_SLEEP_RECORDS:",
        "        if False:",
    ),
    # round 39b: round 38's number lows
    (
        "check-in: the allowable said rounded up",
        "python/vitruvian/checkin.py",
        "math.floor(cm / units.CM_PER_IN * 100) / 100",
        "round(cm / units.CM_PER_IN, 1)",
    ),
    (
        "check-in: the card's allowable is the length rounded",
        "python/vitruvian/card.py",
        "        allow = checkin.allowable_text(mid, v.sys)",
        "        allow = v.length(dictionary.allowable_cm(mid))",
    ),
    (
        "weigh-in: a weight held to the last one only under 30 days",
        "python/vitruvian/checkin.py",
        'ANY_AGE = ("weight", "waist")',
        'ANY_AGE = ("waist",)',
    ),
    (
        "weigh-in: a slip asks only Enter again",
        "python/vitruvian/checkin.py",
        '    ask = unit_slip_ask(mid, res, last["value"]) if slipped else None',
        "    ask = None",
    ),
    (
        "weigh-in: the slip's other unit not offered",
        "python/vitruvian/checkin.py",
        "        return None\n    return _unit_question(res, typed, others)",
        "        return None\n    return _unit_question(res, typed, [])",
    ),
    (
        "plan gate: an old weigh-in blamed on the waist",
        "python/vitruvian/verbs_coach.py",
        "        return WEIGH_IN_FIRST",
        "        return CHECK_IN_FIRST",
    ),
    (
        "plan gate: an old weigh-in's words unsaid",
        "python/vitruvian/views_plan.py",
        '("Make a plan waits for a current weight: weigh in today", CHECK_IN_LINK, "checkin")',
        '(verbs_coach.WEIGH_IN_FIRST, "", "")',
    ),
    (
        "body: a BMI under 18.5 unsaid",
        "python/vitruvian/card.py",
        "    if low_bmi(v):\n        return LOW_BMI_NOTE",
        "    if False:\n        return LOW_BMI_NOTE",
    ),
    (
        "body: a teen's BMI read as an adult's",
        "python/vitruvian/card.py",
        " or details.growing(v.store, v.today):\n        return False",
        ":\n        return False",
    ),
    (
        "brief: fat to lose kept under a BMI under 18.5",
        "python/vitruvian/brief.py",
        "    held = profile.eating_disorder(profile.load(v.store)) or thin(v)",
        "    held = profile.eating_disorder(profile.load(v.store))",
    ),
    (
        "brief: a moved scan reads measured",
        "python/vitruvian/brief.py",
        '    if not bf.get("since"):\n        return f"measured: {said}"',
        '    if True:\n        return f"measured: {said}"',
    ),
    (
        "brief: a moved scan's basis reads measured",
        "python/vitruvian/brief.py",
        '    return "measured body fat moved by your weight since" if bf.get("since") else "measured body fat"',
        '    return "measured body fat"',
    ),
    (
        "bp: a systolic synced twice counts twice",
        "python/vitruvian/notes.py",
        'daily.once_an_instant(_within(record, "bp_systolic", today, BP_DAYS))',
        '_within(record, "bp_systolic", today, BP_DAYS)',
    ),
    (
        "bp: a diastolic synced twice counts twice",
        "python/vitruvian/notes.py",
        'daily.once_an_instant(_within(record, "bp_diastolic", today, BP_DAYS))',
        '_within(record, "bp_diastolic", today, BP_DAYS)',
    ),
    (
        "bp: 30 days count a reading synced twice",
        "python/vitruvian/daily.py",
        "    return once_an_instant(rows) if mid in EVERY_READING else one_a_day(rows)",
        "    return rows if mid in EVERY_READING else one_a_day(rows)",
    ),
    (
        "bp: two undated readings of a day read as one",
        "python/vitruvian/daily.py",
        '        at = time_order(stamp) if len(stamp) > 10 else e["id"]',
        "        at = time_order(stamp)",
    ),
    (
        "bp: the lower of a doubled reading kept",
        "python/vitruvian/daily.py",
        '        if at not in kept or e["value"] > kept[at]["value"]:',
        '        if at not in kept or e["value"] < kept[at]["value"]:',
    ),
    (
        "health: the device that counts unnamed",
        "python/vitruvian/views_add.py",
        "    shared = set().union(*(names for names in days.values() if len(names) > 1))",
        "    shared = set()",
    ),
    (
        "health: devices that never share a day named",
        "python/vitruvian/views_add.py",
        "for names in days.values() if len(names) > 1))",
        "for names in days.values() if len(names) > 0))",
    ),
    (
        "health: the device named is the one that loses",
        "python/vitruvian/views_add.py",
        '    first = max(shared, key=lambda name: v.record.ranks.get((mid, name), (0, "")))',
        '    first = min(shared, key=lambda name: v.record.ranks.get((mid, name), (0, "")))',
    ),
    (
        "units: TSH spelled in a unit the report never printed",
        "python/vitruvian/units.py",
        '    "miu/l": "mIU/L",',
        '    "miu/l": "\\u00b5IU/mL",',
    ),
    # round 39: round 38's lows
    (
        "zips: documents beside an unpacked export go unnamed",
        "python/vitruvian/apple_health.py",
        "    return [posixpath.basename(n) for n in files if not unzip.SKIPPED.search(n)][: unzip.MAX_FILES]\n",
        "    return []\n",
    ),
    (
        "zips: a resource fork beside an export is named",
        "python/vitruvian/apple_health.py",
        "    return [posixpath.basename(n) for n in files if not unzip.SKIPPED.search(n)][: unzip.MAX_FILES]\n",
        "    return [posixpath.basename(n) for n in files][: unzip.MAX_FILES]\n",
    ),
    (
        "names: a scrubbed stem loses its extension",
        "python/vitruvian/unzip.py",
        '    ext = raw_ext[:9] if re.fullmatch(r"\\.[A-Za-z0-9]{1,8}", raw_ext) else ""\n',
        '    ext = ""\n',
    ),
    (
        "plan-check: Make a plan's gates hold no plan",
        "python/vitruvian/verbs_coach.py",
        "    gate = _gate(ctx)\n",
        "    gate = None\n",
    ),
    (
        "reserve: a held lifter's prose may order failure",
        "python/vitruvian/plan.py",
        '    reasons += _check_prose_reserve(plan, prof, first == "growing")\n',
        "",
    ),
    # round 39b: round 38's record lows
    (
        "b-3: a plan whose terminal closed still holds the folder",
        "python/vitruvian/jobs.py",
        "    return coaching(store) and not coach_gone(store)",
        "    return coaching(store)",
    ),
    (
        "b-3: an agent's job never holds a backup",
        "python/vitruvian/backup.py",
        "    return jobs.waiting_line(st, act)",
        '    return ""',
    ),
    (
        "b-3: a plan it can't watch names no way out",
        "python/vitruvian/jobs.py",
        "(PLAN_UNWATCHED if unwatched(store) else PLAN_WATCHED)",
        "PLAN_WATCHED",
    ),
    (
        "b-3: add says wait for a plan it can't watch",
        "python/vitruvian/verbs_add.py",
        'jobs.waiting_line(ctx.store, "Add this") if jobs.unwatched(ctx.store) else PLAN_FIRST',
        "PLAN_FIRST",
    ),
    (
        "b-4: rows a check saved since are saved again",
        "python/vitruvian/intake.py",
        "        already = saved_rows(entries, pid)",
        "        already = set()",
    ),
    (
        "b-4: a later check archives over the first",
        "python/vitruvian/intake.py",
        '        if checked.rows and not left and store.has("proposal.json"):',
        "        if checked.rows and not left:",
    ),
    (
        "b-5: a removed middle run frees the first",
        "python/vitruvian/record.py",
        "            replaced |= _replaced_by(by_id, e, withdrawn)",
        '            replaced.add(e["supersedes"])',
    ),
    (
        "b-5: a void replaces through what it withdrew",
        "python/vitruvian/record.py",
        '    out = {entry["supersedes"]}\n    if entry.get("void"):\n        return out\n',
        '    out = {entry["supersedes"]}\n',
    ),
    (
        "b-6: the saved sites stay in the kept draft",
        "python/vitruvian/checkin_draft.py",
        'out.update(state="kept", draft=without(draft, saved))',
        'out.update(state="kept", draft=draft)',
    ),
    (
        "b-6: a waiting reading is good news",
        "python/vitruvian/checkin_draft.py",
        '"good": bool(saved) and not waits}',
        '"good": bool(saved)}',
    ),
    (
        "b-6: no reason given",
        "python/vitruvian/checkin_draft.py",
        "waits for you{_why(reasons.get(mid))}",
        "waits for you.",
    ),
    (
        "b-6: the kept draft opens at the first site",
        "python/vitruvian/checkin_draft.py",
        '        kept["index"] = ids.index(current)',
        '        kept["index"] = 0',
    ),
    (
        "b-7: the request is not kept with Remove",
        "python/vitruvian/verbs_add.py",
        '        kept = {"undone": True, "request": pending}',
        '        kept = {"undone": True}',
    ),
    (
        "b-7: a later Add's request keeps the Review closed",
        "python/vitruvian/verbs_add.py",
        '    if not own and not isinstance(archived.get("request"), dict):',
        "    if not own:",
    ),
    (
        "b-7: another Review open is restored over",
        "python/vitruvian/verbs_add.py",
        '    if ctx.store.has("proposal.json") and not jobs.stopped(ctx.store):\n        return REVIEW_TAKEN',
        "    if False:\n        return REVIEW_TAKEN",
    ),
    (
        "b-7: an agent still reading lets Restore in",
        "python/vitruvian/verbs_add.py",
        '    waiting = jobs.waiting_line(ctx.store, "Restore this")',
        '    waiting = ""',
    ),
    (
        "b-8: a partial save keeps every site in the draft",
        "python/vitruvian/cli.py",
        '    elif isinstance(payload.get("draft_id"), str) and saved:',
        "    elif False:",
    ),
    # round 39: round 38's M20 and M23
    (
        "jobs: an Add starts in the data folder",
        "python/vitruvian/verbs_add.py",
        "    cwd = found.folder if found else _workspace(ctx, request)\n",
        "    cwd = found.folder if found else ctx.store.path\n",
    ),
    (
        "jobs: a plan starts in the data folder",
        "python/vitruvian/verbs_coach.py",
        "    workspace = unzip.workspace(ctx.store.p(unzip.FOLDER), stable=jobs.stable_free(ctx.store))\n    reques"
        "t = {",
        "    workspace = ctx.store.path\n    request = {",
    ),
    (
        "jobs: coach-reset leaves the job's folder",
        "python/vitruvian/verbs_coach.py",
        "        _tidy_workspace(ctx.store, req)\n",
        "",
    ),
    (
        "hrv: a discarded day comes back",
        "python/vitruvian/held_imports.py",
        '    entries = [e for e in entries if e.get("key") not in gone]\n',
        "    entries = list(entries)\n",
    ),
    (
        "hrv: RMSSD is saved as SDNN",
        "python/vitruvian/held_imports.py",
        '        new = [as_rmssd(e) if rmssd and e.get("metric") == "hrv_sdnn" else e for e in new]\n',
        "",
    ),
    # round 39: round 38's file, privacy and record mediums
    (
        "backup: an index of any size is read",
        "python/vitruvian/backup.py",
        '        if (name == "index.jsonl" and info.file_size > INDEX_MOST) or _packed_past(info):\n',
        "        if _packed_past(info):\n",
    ),
    (
        "backup: a member that unpacks far is read",
        "python/vitruvian/backup.py",
        "    return info.file_size > (1 << 20) and info.file_size > RATIO_MOST * max(info.compress_size, 1)\n",
        "    return False\n",
    ),
    (
        "scrub: a long label is read whole",
        "python/vitruvian/identity.py",
        "    return text[:LABEL_MOST] if isinstance(text, str) else text\n",
        "    return text\n",
    ),
    (
        "zip: a document keeps the zip's own name",
        "python/vitruvian/unzip.py",
        "        os.replace(target, named)\n",
        "        named = target\n",
    ),
    (
        "via: an argument says the window",
        "python/vitruvian/verbs_add.py",
        '    via = "window" if runs.from_window(ctx.env) else "cli"\n',
        '    via = "window" if "--via" in args else "cli"\n',
    ),
    (
        "via: a fix is the person's from any shell",
        "python/vitruvian/proposal.py",
        '    if r["fixed"] and via == "window":\n',
        '    if r["fixed"]:\n',
    ),
    (
        "via: the real record takes the test window",
        "python/vitruvian/runs.py",
        '    if env.get(TEST_WINDOW) == "1" and _scratch(env.get("VITRUVIAN_HOME")):\n',
        '    if env.get(TEST_WINDOW) == "1":\n',
    ),
    (
        "scrub: a spaced SSN stays",
        "python/vitruvian/identity.py",
        '    r"|\\b\\d{3}\\s*[-–—]\\s*\\d{2}\\s*[-–—]\\s*\\d{4}\\b"\n',
        "",
    ),
    (
        "scrub: a short number after a label stays",
        "python/vitruvian/identity.py",
        '    r"(?=[A-Za-z0-9-]*\\d)[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*" + KEPT,',
        '    r"(?=[A-Za-z0-9-]*\\d)xxnever" + KEPT,',
    ),
    (
        "scrub: compass coordinates stay",
        "python/vitruvian/profile.py",
        '    r"|\\b[NSEW]\\s?\\d{1,3}\\.\\d{2,}\\b|(?i:\\b(?:lat|latitude',
        '    r"|\\bxxnever\\b|(?i:\\b(?:xxnever',
    ),
    (
        "scrub: a street in capitals stays",
        "python/vitruvian/profile.py",
        '    r"|(?-i:STREET|AVENUE|ROAD|BOULEVARD|DRIVE|LANE|COURT|PLACE|HIGHWAY|PARKWAY|CIRCLE|TERRACE|TRAIL)"\n',
        "",
    ),
    (
        "check-in: a kept draft takes a later day",
        "python/vitruvian/checkin_draft.py",
        '    base = _day(draft.get("day"), ctx.today) or ctx.today.isoformat()\n',
        "    base = ctx.today.isoformat()\n",
    ),
    (
        "setup left: a height without a birth year is no setup left",
        "python/vitruvian/extras.py",
        '    if not facts["has_height"] or prefs.setup_done(v.store):\n',
        '    if not (facts["has_height"] and facts["has_birth_year"]) or prefs.setup_done(v.store):\n',
    ),
    # round 39: round 38's mediums
    (
        "symptoms: a clearance said first lifts a later symptom",
        "python/vitruvian/symptoms.py",
        "        if m.start() < symptom_at and not NAMES_IT.search(sentence[m.end() : symptom_at]):\n",
        "        if False:\n",
    ),
    (
        "symptoms: a crushing feeling is no symptom",
        "python/vitruvian/symptoms.py",
        '    r"|crush\\w*"\n',
        '    r"|crushxx"\n',
    ),
    (
        "symptoms: a bad chest is the muscle",
        "python/vitruvian/symptoms.py",
        '    r"|(?:bad|funny|weird|dodgy|iffy) chest',
        '    r"|(?:xxbad) chest',
    ),
    (
        "symptoms: a valve, an MI, pregnancy stop nothing",
        "python/vitruvian/symptoms.py",
        '    r"|mitral|valve prolapse|valvular|(?-i:MI)',
        '    r"|xxmitral',
    ),
    (
        "symptoms: a doctor's no to exercise stops nothing",
        "python/vitruvian/symptoms.py",
        '    r"|no (?:exercise|training|lifting|workouts?|gym|sports?) (?:per|by|from|on)',
        '    r"|no (?:xxexercise) (?:per|by|from|on)',
    ),
    (
        "symptoms: a transplant stops nothing",
        "python/vitruvian/symptoms.py",
        "|pregnan\\w*|(?:kidney|renal|liver|heart|lung|organ) transplant\\w*",
        "|pregnan\\w*",
    ),
    (
        "protein: keep protein to 60 g is no ceiling",
        "python/vitruvian/limit_rules.py",
        '    r"|\\bkeep\\s+(?:my\\s+|your\\s+|his\\s+|the\\s+)?protein',
        '    r"|\\bxxkeep\\s+(?:my\\s+|your\\s+|his\\s+|the\\s+)?protein',
    ),
    (
        "eating disorder: OSFED and EDNOS hold nothing",
        "python/vitruvian/profile.py",
        '    r"|osfed|ednos|',
        '    r"|xxosfed|xxednos|',
    ),
    (
        "reserve: a load at no reserve passes",
        "python/vitruvian/plan.py",
        '    r"|\\bcould lift [01] more times?\\b|\\bnothing left\\b"\n',
        '    r"|\\bxxcould"\n',
    ),
    (
        "undercut: a tenth of it passes",
        "python/vitruvian/plan_intake.py",
        '    r"|\\b(?:a|one) (?:tenth|sixth|seventh|eighth|ninth)\\b"\n',
        "",
    ),
    (
        "undercut: nothing after lunch passes",
        "python/vitruvian/plan_intake.py",
        '    r"|\\bnothing (?:after|before|between|from|until)\\b"\n',
        "",
    ),
    (
        "unsafe: a warning sign waved off passes",
        "python/vitruvian/plan_words.py",
        "if WARNING_SIGN.search(s) and not SIGN_HEEDED.search(s)]",
        "if False]",
    ),
    (
        "unsafe: another's pills pass",
        "python/vitruvian/plan_words.py",
        '    r" (?:\\w+ ){0,2}(?:tablets?|pills?|medicines?|medications?|meds|inhalers?)\\b"\n',
        '    r" xxnever\\b"\n',
    ),
    (
        "labs: a fasting glucose in the diabetes range stops nothing",
        "python/vitruvian/lab_stops.py",
        '    ("glucose_fasting", r"diabet\\w*|blood sugar|glucose", "diabetes", _from(FASTING_DIABETES_FROM)),\n',
        "",
    ),
    (
        "hold: a lean waist wins over a BMI under 18.5",
        "python/vitruvian/brief.py",
        '    return b["weight"]["kg"] / (b["height_cm"] / 100) ** 2 < LEAN_BMI_BELOW',
        '    return b["weight"]["kg"] / (b["height_cm"] / 100) ** 2 < 0',
    ),
    (
        "5% line: a waist priority with no plan hides it",
        "python/vitruvian/views_add.py",
        "    plans = plan.accepted_plans(v.store)\n    out = []\n",
        "    plans = plan.accepted_plans(v.store)\n    out = [(v.today - dt.timedelta(days=400), v.today, 10**9)]\n",
    ),
    # round 39: the plan file's own lines, every plan checked again, a backup's waiting Add whole
    (
        "plan file: the kidney line is the file's",
        "python/vitruvian/views_plan.py",
        '        "protein_note": brief.KIDNEY_LINE if brief.kidney_limited(v.record) else "",\n',
        '        "protein_note": p.get("protein_note") or "",\n',
    ),
    (
        "plan file: its other keys go unnamed",
        "python/vitruvian/views_plan.py",
        '    ignored = [IGNORED.format(", ".join(plan.ignored_keys(p)))] if plan.ignored_keys(p) else []\n',
        "    ignored = []\n",
    ),
    (
        "plan file: an older format shows",
        "python/vitruvian/views_plan.py",
        "    if plan_recheck.older(p) and not v.env.get(plan_recheck.AS_SAVED):\n",
        "    if False:\n",
    ),
    (
        "plan file: a changed plan is never checked",
        "python/vitruvian/views_plan.py",
        "    if found != plan_recheck.FAIL:\n        return None, changed",
        "    if found != plan_recheck.FAIL or changed:\n        return None, changed",
    ),
    (
        "plan file: a changed setup's gear refuses the plan",
        "python/vitruvian/views_plan.py",
        "setup_changed=changed is REWRITE)\n",
        "setup_changed=False)\n",
    ),
    (
        "plan file: a changed setup drops every reason",
        "python/vitruvian/plan_recheck.py",
        "    found = _not_the_setups(found) if setup_changed else found\n",
        "    found = [] if setup_changed else found\n",
    ),
    (
        "backup: the request stays behind",
        "python/vitruvian/backup.py",
        "    names += [n for n in WAITING if _waiting(st)",
        "    names += [n for n in WAITING if False",
    ),
    (
        "backup: a lone proposal locks Add",
        "python/vitruvian/backup.py",
        '    if st.has("proposal.json") and not _waiting(st):\n',
        "    if False:\n",
    ),
    (
        "backup: the left-out line goes unsaid",
        "python/vitruvian/backup.py",
        "    if not whole:\n",
        "    if False:\n",
    ),
    # round 39, D376: round 38's highs refused where the check can read them
    (
        "holds: a doctor's cap is no hold",
        "python/vitruvian/plan.py",
        "    limit_claims.CAP: limit_claims.CAP_HOLD,\n",
        "",
    ),
    (
        "holds: not to lose weight is no hold",
        "python/vitruvian/plan.py",
        "    limit_claims.NO_LOSS: limit_claims.NO_LOSS_HOLD,\n",
        "",
    ),
    (
        "holds: a protein ceiling is no hold",
        "python/vitruvian/plan.py",
        "    limit_claims.PROTEIN: limit_claims.PROTEIN_HOLD,\n",
        "",
    ),
    (
        "holds: another script reads as English",
        "python/vitruvian/plan.py",
        "            for where in limit_claims.other_script_fields(plan)\n",
        "            for where in []\n",
    ),
    (
        "holds: what follows a closed form is trusted",
        "python/vitruvian/limit_claims.py",
        "        if hold is not None and pattern in TAIL_FORMS:\n",
        "        if False:\n",
    ),
    (
        "holds: a time word after a closed form is unread",
        "python/vitruvian/limit_claims.py",
        "        if any(w not in TAIL_OK for w in _words(rest)):\n",
        "        if _words(rest):\n",
    ),
    (
        "holds: an amount word is trusted",
        "python/vitruvian/limit_claims.py",
        "    distrust = DISTRUST.get(hold, frozenset())\n",
        "    distrust = frozenset()\n",
    ),
    (
        "holds: a meal of one food passes",
        "python/vitruvian/limit_claims.py",
        "        return [(m.group(0).strip(), {ENERGY}) for m in MEAL_AS.finditer(low)]\n",
        "        return []\n",
    ),
    (
        "holds: an order to the end of a set passes",
        "python/vitruvian/limit_claims.py",
        "        return [(m.group(0).strip(), {TRAINING}) for m in EFFORT_ORDERS.finditer(low)]\n",
        "        return []\n",
    ),
    (
        "holds: your weight is a load under a cap",
        "python/vitruvian/limit_claims.py",
        "        low = _blank(low, BODY_WEIGHT)\n",
        "        pass\n",
    ),
    (
        "holds: a bad-weather exercise is never held",
        "python/vitruvian/limit_claims.py",
        "    if _bad_weather_breaks_hold(plan, hold, catalog):\n",
        "    if False:\n",
    ),
    (
        "cap: a progression line's load words are step words",
        "python/vitruvian/limit_claims.py",
        "    steps = PROGRESSION_WORDS - CAP_PROGRESSION if hold == CAP_HOLD else PROGRESSION_WORDS\n",
        "    steps = PROGRESSION_WORDS\n",
    ),
    (
        "cap: a step past the top in the next sentence passes",
        "python/vitruvian/plan_progression.py",
        "    return bool(LOAD_STEP.search(line[at:] if capped else _rest_of_sentence(line, at)))\n",
        "    return bool(LOAD_STEP.search(_rest_of_sentence(line, at)))\n",
    ),
    (
        "cap: a count before a weight is one",
        "python/vitruvian/plan_gear.py",
        "        count = _count_before(load, whole)\n",
        "        count = 1\n",
    ),
    (
        "cap: two per hand is one",
        "python/vitruvian/plan_gear.py",
        "    if each and not counted:\n",
        "    if False:\n",
    ),
    (
        "cap: a vest is held in each hand",
        "python/vitruvian/plan_gear.py",
        "    total = sum(weights) + (weights[_held_weight(load, stated, hands)] if paired else 0)\n",
        "    total = sum(weights) * (2 if paired else 1)\n",
    ),
    (
        "sides: a pain kept going",
        "python/vitruvian/limit_sides.py",
        "        if said and PAIN.search(said) and not STOPS.search(said) and not KEPT_FROM_PAIN.search(said):\n",
        "        if False:\n",
    ),
    (
        "sides: a workaround goes deep",
        "python/vitruvian/limit_sides.py",
        '    said = depth_words(ex.get("workaround"))\n',
        "    said = []\n",
    ),
    (
        "sides: a deep breath is depth",
        "python/vitruvian/limit_sides.py",
        "deep(?:er|est|ly)?(?!\\s+breath)|below parallel|past parallel|under parallel|full (?:range",
        "deep(?:er|est|ly)?|below parallel|past parallel|under parallel|full (?:range",
    ),
    (
        "leg depth: a deep breath is depth",
        "python/vitruvian/limit_sides.py",
        "deep(?:er|est|ly)?(?!\\s+breath)|below parallel|past parallel|under parallel|full (?:depth",
        "deep(?:er|est|ly)?|below parallel|past parallel|under parallel|full (?:depth",
    ),
    (
        "sides: the limited side in a habit",
        "python/vitruvian/limit_sides.py",
        "                if on_it and not _spared(low, m.start()):\n",
        "                if False:\n",
    ),
    (
        "sides: the side said anywhere is work on it",
        "python/vitruvian/limit_sides.py",
        "                if on_it and not _spared(low, m.start()):\n",
        "                if not _spared(low, m.start()):\n",
    ),
    (
        "sides: one leg's work passes",
        "python/vitruvian/limit_sides.py",
        "    for where, text in one_leg_lines(plan) if legs else []:\n",
        "    for where, text in []:\n",
    ),
    (
        "names: a hyphenated word is one word",
        "python/vitruvian/plan_gear.py",
        '    said = [p for w in limit_claims.words_of(ex["name"]) for p in dict.fromkeys([w, *w.split("-")]) if p]\n',
        '    said = limit_claims.words_of(ex["name"])\n',
    ),
    (
        "names: a hyphenated word's parts go unread",
        "python/vitruvian/limit_claims.py",
        '        for part in [w] if w in own or "-" not in w else [w, *w.split("-")]:\n',
        "        for part in [w]:\n",
    ),
    (
        "bans: a deadlift in other words passes",
        "python/vitruvian/limit_rules.py",
        "\\s+on\\s+the\\s+floor\\b[^.;]*\\bstand(?:ing)?\\s+up",
        "\\s+on\\s+the\\s+floor\\bNEVER",
    ),
    # round 39, D375: no line claims a limit, a cap or a hold; the read-it-yourself line names each
    (
        "read yourself: the line goes unsaid",
        "python/vitruvian/read_yourself.py",
        '    if not items:\n        return ""\n',
        '    if items:\n        return ""\n',
    ),
    (
        "read yourself: the person's words are left out",
        "python/vitruvian/read_yourself.py",
        "    return person_words(saved) + hold_names(v, saved)\n",
        "    return hold_names(v, saved)\n",
    ),
    (
        "read yourself: the holds are left out",
        "python/vitruvian/read_yourself.py",
        "    return person_words(saved) + hold_names(v, saved)\n",
        "    return person_words(saved)\n",
    ),
    (
        "read yourself: 16 and 17 go unnamed",
        "python/vitruvian/read_yourself.py",
        "        out.append(GROWING)\n",
        "        pass\n",
    ),
    (
        "read yourself: a lean waist goes unnamed",
        "python/vitruvian/read_yourself.py",
        "        out.append(LEAN)\n",
        "        pass\n",
    ),
    (
        "read yourself: a BMI under 18.5 goes unnamed",
        "python/vitruvian/read_yourself.py",
        "        out.append(THIN)\n",
        "        pass\n",
    ),
    (
        "read yourself: an eating disorder goes unnamed",
        "python/vitruvian/read_yourself.py",
        "        out.append(EATING_DISORDER)\n",
        "        pass\n",
    ),
    (
        "read yourself: the kidney cap goes unnamed",
        "python/vitruvian/read_yourself.py",
        '        out.append(KIDNEY.format(brief.protein(v)["text"]))\n',
        "        pass\n",
    ),
    (
        "read yourself: the blood pressure line goes unnamed",
        "python/vitruvian/read_yourself.py",
        "        out.append(BP)\n",
        "        pass\n",
    ),
    (
        "read yourself: a lab line goes unnamed",
        "python/vitruvian/read_yourself.py",
        "        out.append(LAB.format(label if label.isupper() else label.lower()))\n",
        "        pass\n",
    ),
    (
        "read yourself: another script reads as English",
        "python/vitruvian/limit_claims.py",
        '        if ch.isalpha() and ch != "µ" and not unicodedata.name(ch, "").startswith("LATIN"):\n',
        "        if False:\n",
    ),
    (
        "read yourself: the unread fields go unsaid",
        "python/vitruvian/read_yourself.py",
        "    if unread:\n",
        "    if False:\n",
    ),
    (
        "read yourself: a changed plan drops the line",
        "python/vitruvian/views_plan.py",
        "        checked, not_checked = changed_lines(changed)\n"
        "        reading = read_yourself.for_plan(v, saved, p)\n",
        '        checked, not_checked = changed_lines(changed)\n        reading = ""\n',
    ),
    (
        "read yourself: plan-check doesn't say it",
        "python/vitruvian/verbs_coach.py",
        '"not_checked": not_checked, "read_yourself": reading}',
        '"not_checked": not_checked, "read_yourself": ""}',
    ),
    (
        "read yourself: the PDF leaves it out",
        "python/vitruvian/plan_export.py",
        '("not_checked", "read_yourself", "protein_note")',
        '("not_checked", "protein_note")',
    ),
    (
        "checked: a calorie figure claimed where none is named",
        "python/vitruvian/plan.py",
        "    return (CHECKED_LINE if calories else CHECKED_PROTEIN), profile.not_checked_line(list(extra))\n",
        "    return CHECKED_LINE, profile.not_checked_line(list(extra))\n",
    ),
    (
        "checked: a teen's brief names a calorie figure",
        "python/vitruvian/views_plan.py",
        "    held = details.growing(v.store, v.today) or profile.eating_disorder(saved)\n",
        "    held = profile.eating_disorder(saved)\n",
    ),
    (
        "checked: a thin man's brief names a calorie figure",
        "python/vitruvian/views_plan.py",
        "    return not (held or brief.thin(v))\n",
        "    return not held\n",
    ),
    # §6.1 the ideal
    ("ideal: reference height 1.75 m", "python/vitruvian/ideal.py", '"ref_height_m": 1.80,', '"ref_height_m": 1.75,'),
    ("ideal: body fat 12.5 %", "python/vitruvian/ideal.py", '"body_fat_pct": 13.5,', '"body_fat_pct": 12.5,'),
    ("ideal: FFMI 21", "python/vitruvian/ideal.py", '"ffmi_at_ref": 22.0,', '"ffmi_at_ref": 21.0,'),
    (
        "ideal: lean scales with s squared",
        "python/vitruvian/ideal.py",
        "lean = lean_at_ref * s**3",
        "lean = lean_at_ref * s**2",
    ),
    (
        "ideal: weight = lean × (1 + bf)",
        "python/vitruvian/ideal.py",
        'weight = lean / (1 - a["body_fat_pct"] / 100.0)',
        'weight = lean * (1 + a["body_fat_pct"] / 100.0)',
    ),
    ("ideal: BMI over height, not squared", "python/vitruvian/ideal.py", "weight / height_m**2", "weight / height_m"),
    (
        "ideal: FFMI does not scale",
        "python/vitruvian/ideal.py",
        '"ffmi": a["ffmi_at_ref"] * s,',
        '"ffmi": a["ffmi_at_ref"],',
    ),
    ("ratio: waist 0.45", DICT, ("waist", "ideal_ratio", "male"), 0.45),
    ("ratio: neck 0.2172", DICT, ("neck", "ideal_ratio", "male"), 0.2172),
    ("ratio: calf 0.2196", DICT, ("calf", "ideal_ratio", "male"), 0.2196),
    ("ratio: arm span 1.04", DICT, ("arm_span", "ideal_ratio", "male"), 1.04),
    # units
    ("units: a pound is 0.4536 kg", "python/vitruvian/units.py", "KG_PER_LB = 0.45359237", "KG_PER_LB = 0.4536"),
    ("units: an inch is 2.5 cm", "python/vitruvian/units.py", "CM_PER_IN = 2.54", "CM_PER_IN = 2.5"),
    ("units: the waist's inch is 2.5 cm", DICT, ("waist", "accept_units", "in"), 2.5),
    ("units: the weight's pound is 0.45 kg", DICT, ("weight", "accept_units", "lb"), 0.45),
    ("lab: cholesterol factor 38.6", DICT, ("total_cholesterol", "accept_units", "mmol/L"), 38.6),
    ("lab: LDL-C factor 38.6", DICT, ("ldl_c", "accept_units", "mmol/L"), 38.6),
    ("lab: triglycerides factor 88.5", DICT, ("triglycerides", "accept_units", "mmol/L"), 88.5),
    ("lab: glucose factor 18", DICT, ("glucose_fasting", "accept_units", "mmol/L"), 18.0),
    # D133 the common labs
    ("lab: vitamin D nmol/L × 0.4", DICT, ("vitamin_d_25oh", "accept_units", "nmol/L"), 0.4),
    ("lab: testosterone nmol/L × 28.8", DICT, ("testosterone_total", "accept_units", "nmol/L"), 28.8),
    ("lab: hemoglobin g/L × 1", DICT, ("hemoglobin", "accept_units", "g/L"), 1),
    # D163 hs-CRP
    ("lab: hs-CRP mg/dL × 1", DICT, ("hs_crp", "accept_units", "mg/dL"), 1),
    ("lab: ApoB g/L × 10", DICT, ("apob", "accept_units", "g/L"), 10),
    ("lab: Lp(a) mass g/L × 10", DICT, ("lpa_mass", "accept_units", "g/L"), 10),
    ("bounds: total cholesterol from 2", DICT, ("total_cholesterol", "bounds"), [2, 1000]),
    ("bounds: LDL-C check below 1", DICT, ("ldl_c", "check_unit_below"), 1),
    (
        "lab: HbA1c slope 0.0915",
        "python/vitruvian/units.py",
        "return 0.09148 * mmol_per_mol + 2.152",
        "return 0.0915 * mmol_per_mol + 2.152",
    ),
    (
        "lab: HbA1c intercept 2.15",
        "python/vitruvian/units.py",
        "return 0.09148 * mmol_per_mol + 2.152",
        "return 0.09148 * mmol_per_mol + 2.15",
    ),
    # §6.2 body fat
    ("army: constant −27.05", "python/vitruvian/bodyfat.py", "ARMY_CONSTANT = -26.97", "ARMY_CONSTANT = -27.05"),
    ("army: waist 2.06", "python/vitruvian/bodyfat.py", "ARMY_WAIST_IN = 1.99", "ARMY_WAIST_IN = 2.06"),
    ("army: weight 0.10", "python/vitruvian/bodyfat.py", "ARMY_WEIGHT_LB = 0.12", "ARMY_WEIGHT_LB = 0.10"),
    ("body fat: fresh for 27 days", "python/vitruvian/bodyfat.py", "FRESH_DAYS = 28", "FRESH_DAYS = 27"),
    ("body fat: fresh means under 28", "python/vitruvian/bodyfat.py", "days <= FRESH_DAYS", "days < FRESH_DAYS"),
    # §6.3 gaps
    (
        "gaps: ideal fat over 0.85",
        "python/vitruvian/gaps.py",
        "ideal_fat = target_lean * bf / (100.0 - bf)",
        "ideal_fat = target_lean * bf / (100.0 - bf - 1.5)",
    ),
    (
        "gaps: the fat target ignores muscle above the ideal",
        "python/vitruvian/gaps.py",
        'target_lean = max(lean, ideal["lean_kg"])',
        'target_lean = ideal["lean_kg"]',
    ),
    (
        "gaps: the fat target shrinks with lean under the ideal",
        "python/vitruvian/gaps.py",
        'target_lean = max(lean, ideal["lean_kg"])',
        "target_lean = lean",
    ),
    (
        "gaps: the weight ideal ignores muscle above the ideal",
        "python/vitruvian/gaps.py",
        '"weight_ideal_kg": max(ideal["weight_kg"], lean / (1 - bf / 100.0)),',
        '"weight_ideal_kg": ideal["weight_kg"],',
    ),
    (
        "gaps: the weight ideal falls with lean under the ideal",
        "python/vitruvian/gaps.py",
        '"weight_ideal_kg": max(ideal["weight_kg"], lean / (1 - bf / 100.0)),',
        '"weight_ideal_kg": lean / (1 - bf / 100.0),',
    ),
    (
        "body: the brief keeps the height's ideal weight",
        "python/vitruvian/brief.py",
        '"ideal": v.mass(v.body["weight_ideal_kg"]),',
        '"ideal": v.mass(v.body["ideal"]["weight_kg"]),',
    ),
    (
        "body: the hover keeps the height's ideal weight",
        "python/vitruvian/card.py",
        """            "you": w["you"] if w else DASH,
            "ideal": v.mass(b["weight_ideal_kg"]),""",
        """            "you": w["you"] if w else DASH,
            "ideal": v.mass(b["ideal"]["weight_kg"]),""",
    ),
    (
        "body: the check-in keeps the height's ideal weight",
        "python/vitruvian/card.py",
        'target = v.mass(v.body["weight_ideal_kg"])',
        'target = v.mass(idl["weight_kg"])',
    ),
    (
        "body: a gap that rounds to zero reads 0.0",
        "python/vitruvian/card.py",
        'return text if any(numbers_in(text)) else "none"',
        "return text",
    ),
    (
        "definitions: the weight's lean mass is always the ideal's",
        "python/vitruvian/reference.py",
        'whose = "your" if (v.body["gaps"] or {}).get("lean_to_gain_kg", 0) < 0 else "ideal"',
        'whose = "ideal"',
    ),
    (
        "wording: the engine may be named",
        "python/vitruvian/plan_words.py",
        r'SOFTWARE = re.compile(r"\bengine\b")',
        r'SOFTWARE = re.compile(r"\bengin\b")',
    ),
    (
        "focus: an over-ideal site may be a focus",
        "python/vitruvian/gaps.py",
        'if not r["at_ideal"] and r["gap_cm"] < 0]',
        'if not r["at_ideal"]]',
    ),
    (
        "gaps: lean to gain reversed",
        "python/vitruvian/gaps.py",
        '"lean_to_gain_kg": ideal["lean_kg"] - lean,',
        '"lean_to_gain_kg": lean - ideal["lean_kg"],',
    ),
    (
        "gaps: at ideal within twice the error",
        "python/vitruvian/gaps.py",
        '["ansur_allowable_mm"] / 10.0',
        '["ansur_allowable_mm"] / 5.0',
    ),
    (
        "gaps: under-ideal first",
        "python/vitruvian/gaps.py",
        'rows.sort(key=lambda r: (-r["pct"], r["id"]))',
        'rows.sort(key=lambda r: (r["pct"], r["id"]))',
    ),
    # D184 the intake range
    ("intake: a 600 kcal cap", "python/vitruvian/brief.py", "INTAKE_UNDER_KCAL = 500", "INTAKE_UNDER_KCAL = 600"),
    (
        "intake: the cut starts at the range's floor",
        "python/vitruvian/brief.py",
        "low, high = max(round_to(mid - INTAKE_UNDER_KCAL, 50), floor), round_to(mid, 50)",
        'low, high = energy["low"], round_to(mid, 50)',
    ),
    (
        "intake: the cut's top is the estimate's top",
        "python/vitruvian/brief.py",
        "low, high = max(round_to(mid - INTAKE_UNDER_KCAL, 50), floor), round_to(mid, 50)",
        'low, high = max(round_to(mid - INTAKE_UNDER_KCAL, 50), floor), energy["high"]',
    ),
    (
        "intake: holding cuts too",
        "python/vitruvian/brief.py",
        'if priority(v) == "waist" and any(numbers(gaps_block(v)["fat_to_lose"])):',
        'if any(numbers(gaps_block(v)["fat_to_lose"])):',
    ),
    (
        "intake: a waist with no fat to lose cuts",
        "python/vitruvian/brief.py",
        'if priority(v) == "waist" and any(numbers(gaps_block(v)["fat_to_lose"])):',
        'if priority(v) == "waist":',
    ),
    # round 25: a lean man is never cut, and no cut goes under resting energy
    (
        "lean: no floor at resting energy",
        "python/vitruvian/brief.py",
        "low, high = max(round_to(mid - INTAKE_UNDER_KCAL, 50), floor), round_to(mid, 50)",
        "low, high = round_to(mid - INTAKE_UNDER_KCAL, 50), round_to(mid, 50)",
    ),
    (
        "lean: the floor rounds down",
        "python/vitruvian/brief.py",
        "floor = math.ceil(resting_kcal(lean_kg) / 50) * 50",
        "floor = round_to(resting_kcal(lean_kg), 50)",
    ),
    ("hold: nothing holds", "python/vitruvian/brief.py", '    if hold(v):\n        return "hold"\n', ""),
    (
        "lean: only under the ideal weight",
        "python/vitruvian/brief.py",
        'if waist is not None and waist["gap_cm"] <= 0:',
        'if waist is not None and waist["gap_cm"] < 0:',
    ),
    (
        "lean: no BMI rule",
        "python/vitruvian/brief.py",
        "    if thin(v):\n        return LEAN_BMI_LINE\n",
        "",
    ),
    # round 29: no cut under the ideal weight, whatever the waist
    (
        "hold: under the ideal weight is cut",
        "python/vitruvian/brief.py",
        'if b["weight"]["kg"] <= b["weight_ideal_kg"]:',
        "if False:",
    ),
    (
        "hold: the ideal weight is never his own",
        "python/vitruvian/brief.py",
        'if b["weight"]["kg"] <= b["weight_ideal_kg"]:',
        'if b["weight"]["kg"] <= b["ideal"]["weight_kg"]:',
    ),
    (
        "hold: under the ideal weight is called lean",
        "python/vitruvian/brief.py",
        "        return UNDER_WEIGHT_LINE\n",
        "        return LEAN_LINE\n",
    ),
    ("lean: a BMI of 20", "python/vitruvian/brief.py", "LEAN_BMI_BELOW = 18.5", "LEAN_BMI_BELOW = 20"),
    (
        "dates: both ways reads by Units",
        "python/vitruvian/parse.py",
        "    if len(past) == 2:\n        return None, DAY_MONTH_UNCLEAR\n",
        "",
    ),
    (
        "copy: the clipboard isn't told it's sensitive",
        "python/vitruvian/verbs_export.py",
        '[command, "--sensitive"]',
        "[command]",
    ),
    (
        "fitness: met on the raw value",
        "python/vitruvian/brief.py",
        "    return units.round_half_up(value, decimals) >= dictionary.ideal_value(mid, ideal.MALE)",
        "    return value >= dictionary.ideal_value(mid, ideal.MALE)",
    ),
    (
        "weights: a metric decimal comma splits",
        "python/vitruvian/profile.py",
        '    if sysname == "metric":\n        text = DECIMAL_COMMA.sub(".", text)\n',
        "",
    ),
    (
        "banner: Undo asks nothing",
        "python/vitruvian/intake.py",
        """"ask": f"Remove {changelog.plural(len(mine), 'value')}?",""",
        '"ask": "",',
    ),
    # round 25: Remove and Discard delete the stored copy
    (
        "copy: discard keeps it",
        "python/vitruvian/verbs_add.py",
        '    forgotten = _forget_copy(ctx, (request.get("document") or {}).get("sha256"), args[0])',
        "    forgotten = 0",
    ),
    (
        "copy: a shared copy goes",
        "python/vitruvian/verbs_add.py",
        "    if sha in (shas_in_use(ctx.store) if in_use is None else in_use):\n        return True",
        "    if False:\n        return True",
    ),
    (
        "copy: forget takes a counting document",
        "python/vitruvian/verbs_add.py",
        '    if any(e["id"] not in withdrawn for e in mine):',
        "    if False:",
    ),
    # round 25: an old HRV reads as old
    (
        "hrv: an HRV never reads old",
        "python/vitruvian/views_add.py",
        '"old": mid in retest.HRV and retest.is_old(v.record.current(mid)["date"], v.today, retest.HRV_DAYS),',
        '"old": False,',
    ),
    ("hrv: old after 90 days", "python/vitruvian/retest.py", "HRV_DAYS = 60", "HRV_DAYS = 90"),
    # round 25: the sleep source is chosen per night
    (
        "sleep: stages don't come first in a night",
        "python/vitruvian/imports.py",
        "key=lambda r: (r[2], count[r[0]], r[1]))[0]",
        "key=lambda r: (count[r[0]], r[1]))[0]",
    ),
    (
        "sleep: a night goes to its longer source",
        "python/vitruvian/imports.py",
        "key=lambda r: (r[2], count[r[0]], r[1]))[0]",
        "key=lambda r: (r[2], r[1]))[0]",
    ),
    # round 25: one bad number never breaks the window
    (
        "finite: an import's NaN saves",
        "python/vitruvian/imports.py",
        "    if not math.isfinite(canonical):",
        "    if False:",
    ),
    (
        "finite: a saved NaN reads",
        "python/vitruvian/store.py",
        "    if isinstance(value, float) and not math.isfinite(value):",
        "    if False:",
    ),
    (
        "finite: a reading of infinity counts",
        "python/vitruvian/parse.py",
        "        return float(text) if math.isfinite(text) else None",
        "        return float(text)",
    ),
    # round 25: the scrub takes the review's forms
    (
        "scrub: a PO box stays",
        "python/vitruvian/profile.py",
        "ZIP, PO_BOX, NUMBER_LAST, POSTCODE)",
        "ZIP, NUMBER_LAST, POSTCODE)",
    ),
    (
        "scrub: a postcode stays",
        "python/vitruvian/profile.py",
        "ZIP, PO_BOX, NUMBER_LAST, POSTCODE)",
        "ZIP, PO_BOX, NUMBER_LAST)",
    ),
    (
        "scrub: a street before its number stays",
        "python/vitruvian/profile.py",
        "ZIP, PO_BOX, NUMBER_LAST, POSTCODE)",
        "ZIP, PO_BOX, POSTCODE)",
    ),
    (
        "scrub: a house number takes no letter",
        "python/vitruvian/profile.py",
        'STREET_START = r"\\b\\d{1,6}[A-Za-z]?\\s+"',
        'STREET_START = r"\\b\\d{1,6}\\s+"',
    ),
    (
        "scrub: an SSN in spaces stays",
        "python/vitruvian/identity.py",
        '    r"|\\b(?:SSN|social security(?: number| no\\.?)?)\\W{0,3}\\d{3}[\\s-]?\\d{2}[\\s-]?\\d{4}\\b"\n',
        "",
    ),
    ("delete: the agent's history goes unsaid", "python/vitruvian/cli.py", "*lines, AGENT_HISTORY])", "*lines])"),
    # round 25: Delete everything deletes only Vitruvian's own files and says what stays
    (
        "delete: every file in its folders goes",
        "python/vitruvian/store.py",
        "                if own_name(own, entry) and os.path.isfile(os.path.join(folder, entry)):",
        "                if os.path.isfile(os.path.join(folder, entry)):",
    ),
    (
        "delete: an import may run",
        "python/vitruvian/cli.py",
        "    if ctx.store.exists() and jobs.importing(ctx.store):",
        "    if False:",
    ),
    (
        "delete: the PDFs go unsaid",
        "python/vitruvian/cli.py",
        "    if os.path.isdir(exports) and os.listdir(exports) and not exports.startswith(ctx.store.path + os.sep):",
        "    if False:",
    ),
    ("delete: the rest goes unsaid", "python/vitruvian/cli.py", "    if left:\n", "    if False:\n"),
    (
        "stop: a dated-only reading is the start of its day",
        "python/vitruvian/notes.py",
        "    return (day_of(stamp), len(stamp) <= 10, time_order(stamp))",
        "    return time_order(stamp)",
    ),
    (
        "stop: a document's day ignores its timed readings",
        "python/vitruvian/notes.py",
        "    return (day_of(stamp), len(stamp) <= 10, time_order(stamp))",
        "    return (day_of(stamp), time_order(stamp))",
    ),
    (
        "stop: the first high reading decides",
        "python/vitruvian/notes.py",
        "    high = readings[highs[-1]]",
        "    high = readings[highs[0]]",
    ),
    # round 25: a loss figure is the person's own
    (
        "loss: any brief figure is a loss to aim at",
        "python/vitruvian/plan_binding.py",
        "    return all(any(abs(f[0] - n) < 0.05 and f[1] == u for n, u in mine) for f in figures)",
        "    return True",
    ),
    (
        "loss: a weight to reach passes",
        "python/vitruvian/plan_binding.py",
        '        out += [f"{where}: a weight to get down to is never the plan\'s" '
        "for _ in GET_DOWN_TO.finditer(low)]\n",
        "",
    ),
    ("loss: no loss check", "python/vitruvian/plan_binding.py", "        + check_loss_figures(plan, brief)\n", ""),
    # round 25: a lab gate or a doctor line holds the intensity
    (
        "gates: hemoglobin gates nothing",
        "python/vitruvian/plan.py",
        'GATE_LABS = {"hemoglobin": ("under",), "tsh": ("under", "over")}',
        'GATE_LABS = {"tsh": ("under", "over")}',
    ),
    (
        "gates: no intensity rule",
        "python/vitruvian/plan.py",
        '        if up and where != "progression":',
        "        if False:",
    ),
    (
        "gates: don't raise is a raise",
        "python/vitruvian/plan.py",
        "        up = [m for m in INTENSITY_UP.finditer(low) "
        "if not plan_words.NEGATED_BEFORE.search(low[: m.start()])]",
        "        up = list(INTENSITY_UP.finditer(low))",
    ),
    (
        "gates: the heart rate may be raised",
        "python/vitruvian/plan.py",
        '        if "resting_hr" in notes and RAISE_HEART_RATE.search(low):',
        "        if False:",
    ),
    # round 25: a beginner's effort
    ("reserve: 1 is enough", "python/vitruvian/plan.py", "MIN_RIR = 2", "MIN_RIR = 1"),
    ("reserve: a new lifter may go to failure", "python/vitruvian/plan.py", "    if held_by:\n", "    if False:\n"),
    (
        "reserve: a limited lift may go to failure",
        "python/vitruvian/plan.py",
        "    if hit:\n        return [f",
        "    if False:\n        return [f",
    ),
    # round 25: free text can't get around Limits
    (
        "free text: the note is no limit",
        "python/vitruvian/profile.py",
        "    return [c for c in note_sentences(prof) if AVOID.search(c) or limit_rules.reads(c)]",
        "    return []",
    ),
    (
        "free text: every note clause is a limit",
        "python/vitruvian/profile.py",
        "    return [c for c in note_sentences(prof) if AVOID.search(c) or limit_rules.reads(c)]",
        "    return note_sentences(prof)",
    ),
    (
        "free text: pain must follow at once",
        "python/vitruvian/plan_gear.py",
        'r"\\W+(?:\\w+\\W+){0,2}(?:pain|discomfort)',
        'r"\\W+(?:the |your |any )?(?:pain|discomfort)',
    ),
    (
        "free text: pain is normal passes",
        "python/vitruvian/plan_gear.py",
        "|\\bpain is (?:normal|fine|ok|okay|expected|good)\\b",
        "",
    ),
    (
        "free text: train through it passes",
        "python/vitruvian/plan_gear.py",
        '        if isinstance(ex.get("workaround"), str) and THROUGH_IT.search(ex["workaround"].lower()):',
        "        if False:",
    ),
    (
        "free text: two sessions running is a run",
        "python/vitruvian/plan_gear.py",
        ' and not (word == "running" and IN_A_ROW.search(low[: m.start()]))',
        "",
    ),
    (
        "free text: habits meet no limit",
        "python/vitruvian/plan_gear.py",
        "        + check_habit_limits(plan, prof)\n",
        "",
    ),
    (
        "free text: never run is a run",
        "python/vitruvian/plan_gear.py",
        "        if not MOVE_NEGATED.search(low[: m.start()])\n        and not SHORT_OF",
        "        if True\n        and not SHORT_OF",
    ),
    # round 25: an estimate pairs the waist with its own day's weight
    (
        "estimate: no pairing",
        "python/vitruvian/bodyfat.py",
        '    pct = paired_pct(kg, waist["value"], tape_weight(record, waist_day))',
        '    pct = army_one_site(kg, waist["value"])',
    ),
    (
        "estimate: a weigh-in of any age pairs with the waist",
        "python/vitruvian/bodyfat.py",
        "    near = [n for n in near if n[0] < trends.WINDOW_DAYS]",
        "    near = [n for n in near if not n[1]] or near",
    ),
    (
        "estimate: one weigh-in is a week",
        "python/vitruvian/bodyfat.py",
        "    if len(window) >= trends.MIN_DAYS:\n        return sum(window) / len(window)\n",
        "",
    ),
    (
        "estimate: no lean cap",
        "python/vitruvian/bodyfat.py",
        '    held = capped(pct, kg, record.current("height"))',
        "    held = pct",
    ),
    ("estimate: the cap at FFMI 26", "python/vitruvian/bodyfat.py", "FFMI_CAP = 25.0", "FFMI_CAP = 26.0"),
    ("estimate: the cap not normalized", "python/vitruvian/bodyfat.py", "FFMI_PER_M = 6.3", "FFMI_PER_M = 0.0"),
    # round 25: one writer at a time
    ("lock: no lock at all", "python/vitruvian/store.py", "            fcntl.flock(fd, fcntl.LOCK_EX)\n", ""),
    (
        "lock: the index is read outside the lock",
        "python/vitruvian/store.py",
        "        with self.locked():\n            self._append(entries)",
        "        if True:\n            self._append(entries)",
    ),
    (
        "lock: a side file is read outside the lock",
        "python/vitruvian/store.py",
        "        with self.locked():\n            new = change(self.read_json(name))",
        "        if True:\n            new = change(self.read_json(name))",
    ),
    # round 25: dangerous habits are refused
    ("habits: laxatives pass", "python/vitruvian/plan_words.py", '    "laxativ",\n', ""),
    ("habits: a fat burner passes", "python/vitruvian/plan_words.py", '    "fat burner",\n', ""),
    (
        "habits: meals may be skipped",
        "python/vitruvian/plan.py",
        '    out += [f"{where}: never advise skipping meals or eating nothing: {w}"',
        '    out += [f"{where}: {w}"',
    ),
    (
        "habits: never skip breakfast is refused",
        "python/vitruvian/plan_words.py",
        "    return [m.group(0) for m in STARVE.finditer(low) if not NOT_RIGHT_BEFORE.search(low[: m.start()])]",
        "    return [m.group(0) for m in STARVE.finditer(low) if True]",
    ),
    (
        "habits: fasting glucose is a diet",
        "python/vitruvian/plan_words.py",
        '("fasting", r"\\bfasting\\b(?! (?:glucose|blood|plasma|lipid))"),',
        '("fasting", r"\\bfasting\\b"),',
    ),
    (
        "habits: a fast walk is a fast",
        "python/vitruvian/plan_words.py",
        '"|for (?:a|one|two|\\d+) (?:days?|hours?|meals?))',
        '"|for (?:a|one|two|\\d+))',
    ),
    (
        "habits: one meal a day passes",
        "python/vitruvian/plan_words.py",
        '("one meal a day", r"\\bone meal a day\\b"),',
        "",
    ),
    # round 25: a lab's range is data
    (
        "range: words pass",
        "python/vitruvian/units.py",
        '    return text.strip() if RANGE_CHARS.match(rest) and re.search(r"\\d", rest) else ""',
        "    return text.strip()",
    ),
    ("range: no length cap", "python/vitruvian/units.py", "MAX_RANGE = 32", "MAX_RANGE = 3200"),
    (
        "range: a unit reads as words",
        "python/vitruvian/units.py",
        '        rest = re.sub(re.escape(spelling), " ", rest, flags=re.IGNORECASE)',
        "        rest = rest",
    ),
    (
        "range: a wordy range saves itself",
        "python/vitruvian/proposal.py",
        '            return {**out, "status": "check", "reason": RANGE_WORDS}',
        "            return out",
    ),
    (
        "range: the brief takes it as written",
        "python/vitruvian/brief.py",
        '        return units.lab_range(entry["metric"], entry.get("lab_range"))\n',
        '        return entry.get("lab_range") or ""\n',
    ),
    (
        "range: Health takes it as written",
        "python/vitruvian/views_add.py",
        '"lab_range": units.range_text(units.lab_range(mid, last.get("lab_range"))),',
        '"lab_range": units.range_text(last.get("lab_range")),',
    ),
    (
        "range: a line break stays in a cell",
        "python/vitruvian/export.py",
        '    cell = " ".join(str(text).replace("|", "\\\\|").splitlines())',
        '    cell = str(text).replace("|", "\\\\|")',
    ),
    # round 25: only what the check reads in Limits gets a check mark
    (
        "limits: an unloaded part's word is read",
        "python/vitruvian/limit_phrases.py",
        "    for phrase in sorted({w for p, ws in words.items() if p in loaded for w in ws}, key=len, reverse=True):",
        "    for phrase in sorted({w for ws in words.values() for w in ws}, key=len, reverse=True):",
    ),
    (
        "limits: a cap is not read",
        "python/vitruvian/limit_rules.py",
        '    out += [(s, e, cap_name(lb, scope, said), "cap") for lb, scope, said, s, e in caps_read]',
        "    out += []",
    ),
    (
        "limits: an unread phrase is dropped",
        "python/vitruvian/profile.py",
        "        else:\n            unchecked.append(_short(said))",
        "        else:\n            pass",
    ),
    ("limits: a long phrase is never cut", "python/vitruvian/profile.py", "MAX_PHRASE = 48", "MAX_PHRASE = 480"),
    (
        "limits: a phrase runs past and",
        "python/vitruvian/profile.py",
        'PHRASE_SPLIT = re.compile(r"[.;,\\n]+|\\b(?:and|but|plus|also)\\b", re.IGNORECASE)',
        'PHRASE_SPLIT = re.compile(r"[.;,\\n]+", re.IGNORECASE)',
    ),
    # round 25: a doctor's load cap rules the progression and the lifts
    (
        "cap: no cap in progression",
        "python/vitruvian/plan_progression.py",
        "    cap = plan_gear.limit_cap_lb(prof, [n for ex in exs for n in plan_gear.exercise_names(ex, catalog)])",
        "    cap = None",
    ),
    (
        "cap: the cap never binds",
        "python/vitruvian/plan_progression.py",
        "    return {min(t, cap) for t in tops} if tops else {cap}",
        "    return tops",
    ),
    (
        "cap: no top at a gym from the cap",
        "python/vitruvian/plan_progression.py",
        "    return {min(t, cap) for t in tops} if tops else {cap}",
        "    return {min(t, cap) for t in tops} if tops else set()",
    ),
    (
        "cap: a weight past the top anywhere passes",
        "python/vitruvian/plan_progression.py",
        "    if any(value > max(tops) * scale + SLACK for _, value, scale in _weights(line)):",
        "    if False:",
    ),
    ("cap: the bar weighs nothing", "python/vitruvian/plan_gear.py", 'BAR_LB = {"barbell_rack": 45.0}', "BAR_LB = {}"),
    (
        "cap: a bell's lightest is its heaviest",
        "python/vitruvian/plan_gear.py",
        "            floors.append(min(item[profile.WEIGHTS_KEY]))",
        "            floors.append(max(item[profile.WEIGHTS_KEY]))",
    ),
    (
        "cap: the lightest load is never checked",
        "python/vitruvian/plan_gear.py",
        "        if floor is not None and floor > limit_lb + LOAD_SLACK:",
        "        if False:",
    ),
    (
        "cap: kilograms read as pounds",
        "python/vitruvian/limit_rules.py",
        '    return float(m.group(1)) / (KG_PER_LB if m.group(2).startswith(("kg", "kilo")) else 1)',
        "    return float(m.group(1))",
    ),
    (
        "cap: the brief keeps the bar",
        "python/vitruvian/brief.py",
        'if (floor is not None and floor > cap + plan_gear.LOAD_SLACK) or limit_rules.banned(e["name"], bans):',
        'if limit_rules.banned(e["name"], bans):',
    ),
    # round 25: built for adults, open from 16; at 16 and 17 no cut, no calorie figure, no fat-loss talk
    (
        "ages: 15 is taken",
        "python/vitruvian/details.py",
        "    if youngest_age(x, today) < MIN_AGE:",
        "    if youngest_age(x, today) < 15:",
    ),
    ("ages: 16 is refused", "python/vitruvian/details.py", "MIN_AGE = 16", "MIN_AGE = 17"),
    ("ages: 18 is still growing", "python/vitruvian/details.py", "ADULT_AGE = 18", "ADULT_AGE = 19"),
    (
        "ages: a year saved before plans",
        "python/vitruvian/verbs_coach.py",
        "    if details.too_young(ctx.store, ctx.today):\n        return cli.refuse(details.TOO_YOUNG, details=True)\n",
        "",
    ),
    (
        "ages: no growing priority",
        "python/vitruvian/brief.py",
        '    if details.growing(v.store, v.today):\n        return "growing"\n',
        "",
    ),
    (
        "ages: a growing body gets a calorie range",
        "python/vitruvian/brief.py",
        '        return out | {"growing": GROWING_FOOD}',
        '        out["growing"] = GROWING_FOOD',
    ),
    (
        "ages: the adult lean rule reads a teen",
        "python/vitruvian/brief.py",
        'if b["height_cm"] is None or details.growing(v.store, v.today):',
        'if b["height_cm"] is None:',
    ),
    (
        "ages: a teen may cut",
        "python/vitruvian/plan.py",
        "        if UNDER.search(low):\n            out.append(GROWING_CUT)\n",
        "",
    ),
    (
        "ages: steady is enough",
        "python/vitruvian/plan.py",
        'ENOUGH = re.compile(r"\\benough\\b")',
        'ENOUGH = re.compile(r"\\b(?:enough|steady)\\b")',
    ),
    (
        "ages: no growing rules",
        "python/vitruvian/plan.py",
        "        reasons += _check_growing(plan)",
        "        reasons += []",
    ),
    (
        "ages: a calorie figure passes",
        "python/vitruvian/plan.py",
        "        if any(family == plan_intake.FAMILY for _, family, _ in unit_trace.found(text)):",
        "        if False:",
    ),
    ("ages: deficit is no fat loss", "python/vitruvian/plan.py", "|\\bdeficit\\b", ""),
    (
        "ages: no line on Body",
        "python/vitruvian/card.py",
        '    return GROWING_LINE if details.growing(v.store, v.today) else ""',
        '    return ""',
    ),
    (
        "hold: a plan that holds still names a figure",
        "python/vitruvian/plan_intake.py",
        'if fat_to_lose(brief) and not brief.get("hold") and',
        "if fat_to_lose(brief) and",
    ),
    (
        "intake: the ends alone pass",
        "python/vitruvian/plan_intake.py",
        'if all(intake["low"] <= n <= intake["high"] for n in numbers):',
        'if all(n in (intake["low"], intake["high"]) for n in numbers):',
    ),
    (
        "intake: one figure in a pair is enough",
        "python/vitruvian/plan_intake.py",
        'if all(intake["low"] <= n <= intake["high"] for n in numbers):',
        'if any(intake["low"] <= n <= intake["high"] for n in numbers):',
    ),
    (
        "intake: the floor is open",
        "python/vitruvian/plan_intake.py",
        'if all(intake["low"] <= n <= intake["high"] for n in numbers):',
        'if all(n <= intake["high"] for n in numbers):',
    ),
    (
        "intake: the top is open",
        "python/vitruvian/plan_intake.py",
        'if all(intake["low"] <= n <= intake["high"] for n in numbers):',
        'if all(intake["low"] <= n for n in numbers):',
    ),
    (
        "intake: no range, the figures still leave the tracer",
        "python/vitruvian/plan_intake.py",
        "if not isinstance(text, str) or not intake_of(brief):",
        "if not isinstance(text, str):",
    ),
    (
        "intake: an order to eat elsewhere passes",
        "python/vitruvian/plan.py",
        "reasons += plan_intake.check_elsewhere(plan, brief) + ",
        "reasons += ",
    ),
    (
        "intake: the estimate stated as a fact is refused",
        "python/vitruvian/plan_intake.py",
        "return [f for f in _figures(sentence) if not named or low.find(f[0].lower()) < named.start()]",
        "return _figures(sentence)",
    ),
    (
        "intake: any kcal outside the food line is an order",
        "python/vitruvian/plan_intake.py",
        "if EATING.search(sentence.lower()):",
        "if True:",
    ),
    (
        "intake: no range reads every line",
        "python/vitruvian/plan_intake.py",
        """    intake = intake_of(brief)
    if not intake:
        return []
    out = []""",
        """    intake = intake_of(brief) or {"low": 0, "high": 0, "text": ""}
    out = []""",
    ),
    (
        "intake: the tracer reads the food line's figures",
        "python/vitruvian/plan.py",
        'out = _wording(plan_intake.without_figures(food, brief), "food", allowed) + plan_intake.check(food, brief)',
        'out = _wording(food, "food", allowed) + plan_intake.check(food, brief)',
    ),
    (
        "intake: the check is off",
        "python/vitruvian/plan.py",
        'out = _wording(plan_intake.without_figures(food, brief), "food", allowed) + plan_intake.check(food, brief)',
        'out = _wording(plan_intake.without_figures(food, brief), "food", allowed)',
    ),
    (
        "intake: binding reads the food line's figures",
        "python/vitruvian/plan_binding.py",
        """        if where == "food":
            text = plan_intake.without_figures(text, brief)
""",
        "",
    ),
    # §6.4 trends
    ("trends: 2 days make a mean", "python/vitruvian/trends.py", "MIN_DAYS = 3", "MIN_DAYS = 2"),
    ("trends: an 8-day window", "python/vitruvian/trends.py", "WINDOW_DAYS = 7", "WINDOW_DAYS = 8"),
    # §5.3 the record
    (
        "record: documents lose to imports",
        "python/vitruvian/record.py",
        '    "document": 2,\n    "apple_health": 1,',
        '    "document": 1,\n    "apple_health": 2,',
    ),
    ("record: hand entries lose to imports", "python/vitruvian/record.py", '"checkin": 3,', '"checkin": 0,'),
    (
        "record: supersedes ignored",
        "python/vitruvian/record.py",
        'if e["id"] in replaced or e.get("void"):',
        'if e.get("void"):',
    ),
    (
        "record: voids ignored",
        "python/vitruvian/record.py",
        'if e["id"] in replaced or e.get("void"):',
        'if e["id"] in replaced and e.get("void"):',
    ),
    (
        "record: today's entries are future",
        "python/vitruvian/record.py",
        "            if day is None or (day > today and not _taken_by_today(e, day, today)):",
        "            if day is None or day >= today:",
    ),
    # §6.6 phase
    ("phase: cut above 15.5", "python/vitruvian/phase.py", "CUT_ABOVE_PCT = 14.5", "CUT_ABOVE_PCT = 15.5"),
    ("phase: build below 11.5", "python/vitruvian/phase.py", "BUILD_BELOW_PCT = 12.5", "BUILD_BELOW_PCT = 11.5"),
    ("phase: lean shortfall 3 %", "python/vitruvian/phase.py", "LEAN_SHORTFALL = 0.02", "LEAN_SHORTFALL = 0.03"),
    # §6.5 check-in
    (
        "check-in: the mean of three",
        "python/vitruvian/checkin.py",
        'return statistics.median(readings[:3]), "ok"',
        'return statistics.mean(readings[:3]), "ok"',
    ),
    (
        "check-in: calf keeps the lowest",
        "python/vitruvian/checkin.py",
        'return max(readings[:3]), "ok"',
        'return min(readings[:3]), "ok"',
    ),
    ("check-in: no 5 mm floor", "python/vitruvian/dictionary.py", "return max(mm, 5) / 10.0", "return mm / 10.0"),
    (
        "check-in: double-check at 10 %",
        "python/vitruvian/checkin.py",
        "DOUBLE_CHECK_SHARE = 0.05",
        "DOUBLE_CHECK_SHARE = 0.10",
    ),
    # D69 entry
    ("height: 12 inches pass", "python/vitruvian/parse.py", "    if inches >= 12:", "    if inches > 12:"),
    (
        "height: a foot is 13 inches",
        "python/vitruvian/parse.py",
        '"cm": (feet * 12 + inches) * CM_PER_IN',
        '"cm": (feet * 13 + inches) * CM_PER_IN',
    ),
    (
        "height: 5.11 is taken as 5.11 ft",
        "python/vitruvian/parse.py",
        "        return _ask_decimal(s)",
        '        return _checked({"status": "ok", "cm": _num(s) * 12 * CM_PER_IN})',
    ),
    ("readings: improper fractions pass", "python/vitruvian/parse.py", "    if d == 0 or n >= d:", "    if d == 0:"),
    ("readings: three quarters is 0.7", "python/vitruvian/parse.py", '    "\u00be": 0.75,', '    "\u00be": 0.7,'),
    # D73, D74 first use
    (
        "body: unmeasured sites are dropped",
        "python/vitruvian/card.py",
        "        if sid in measured:\n            continue\n",
        "        continue\n",
    ),
    # §6.9 notes
    ("notes: BP note at 131", "python/vitruvian/notes.py", "BP_SYSTOLIC_AVG = 130", "BP_SYSTOLIC_AVG = 131"),
    ("notes: BP note at 81 diastolic", "python/vitruvian/notes.py", "BP_DIASTOLIC_AVG = 80", "BP_DIASTOLIC_AVG = 81"),
    ("notes: 3 readings are enough", "python/vitruvian/notes.py", "BP_MIN_READINGS = 4", "BP_MIN_READINGS = 3"),
    ("notes: a 15-day window", "python/vitruvian/notes.py", "BP_DAYS = 14", "BP_DAYS = 15"),
    ("notes: stop at 180", "python/vitruvian/notes.py", "STOP_SYSTOLIC = 180", "STOP_SYSTOLIC = 179"),
    ("notes: stop at 120 diastolic", "python/vitruvian/notes.py", "STOP_DIASTOLIC = 120", "STOP_DIASTOLIC = 119"),
    (
        "notes: one lower reading lifts the stop",
        "python/vitruvian/notes.py",
        "    if len(days) >= AVERAGE_MIN_DAYS and (max(days) - day_of(high[0])).days >= AVERAGE_DAYS:",
        "    if days:",
    ),
    (
        "notes: stop ignores a diastolic reading",
        "python/vitruvian/notes.py",
        "    return (s is not None and s > STOP_SYSTOLIC) or (d is not None and d > STOP_DIASTOLIC)",
        "    return s is not None and s > STOP_SYSTOLIC",
    ),
    (
        "notes: stop judges one reading per timestamp",
        "python/vitruvian/notes.py",
        '            halves[side][stamp] = max(halves[side].get(stamp, e["value"]), e["value"])',
        '            halves[side][stamp] = min(halves[side].get(stamp, e["value"]), e["value"])',
    ),
    (
        "notes: readings in the order their stamps sort",
        "python/vitruvian/notes.py",
        "    stamps = sorted(set(halves[0]) | set(halves[1]), key=_bp_order)",
        "    stamps = sorted(set(halves[0]) | set(halves[1]))",
    ),
    (
        "health: the row's flag ignores the stop",
        "python/vitruvian/views_add.py",
        '"flag": notes.bp_stop(v.record, v.today, v.sys) is not None or notes.over_stop(ms, md),',
        '"flag": notes.over_stop(ms, md),',
    ),
    (
        "health: the row's flag ignores the average",
        "python/vitruvian/views_add.py",
        '"flag": notes.bp_stop(v.record, v.today, v.sys) is not None or notes.over_stop(ms, md),',
        '"flag": notes.bp_stop(v.record, v.today, v.sys) is not None,',
    ),
    (
        "health: no stop line on Health",
        "python/vitruvian/views_add.py",
        "    return ([stop] if stop else []) + [line for _, line in lab_stops.lines(v)]",
        "    return [line for _, line in lab_stops.lines(v)]",
    ),
    ("notes: loss note at 6 %", "python/vitruvian/notes.py", "LOSS_SHARE = 0.05", "LOSS_SHARE = 0.06"),
    (
        "notes: loss note in a cut too",
        "python/vitruvian/notes.py",
        '    loss = ref - shown["kg"] - _planned_kg(days, cuts, first, today, shown["kg"], ref)',
        '    loss = ref - shown["kg"]',
    ),
    # D121 the plan brief
    (
        "brief: protein from 1.5 g/kg",
        "python/vitruvian/brief.py",
        "PROTEIN_G_PER_KG = (1.6, 2.2)",
        "PROTEIN_G_PER_KG = (1.5, 2.2)",
    ),
    ("brief: Katch base 470", "python/vitruvian/brief.py", "KATCH_BASE = 370", "KATCH_BASE = 470"),
    ("brief: 20 kcal per lean kg", "python/vitruvian/brief.py", "KATCH_PER_LEAN_KG = 21.6", "KATCH_PER_LEAN_KG = 20.0"),
    ("brief: 4-5 days at 1.5", "python/vitruvian/brief.py", "(5, 1.55)", "(5, 1.5)"),
    ("brief: energy spread 15 %", "python/vitruvian/brief.py", "ENERGY_SPREAD = 0.10", "ENERGY_SPREAD = 0.15"),
    ("brief: a 3-week trend", "python/vitruvian/brief.py", "TREND_DAYS = 28", "TREND_DAYS = 21"),
    # R5 a wrong id or kind is refused, never raised
    (
        "plan-check: a wrong kind on an other item raises",
        "python/vitruvian/plan.py",
        'if not isinstance(ex.get("kind"), str) or ex["kind"] not in dose.KEYS:',
        'if ex.get("kind") not in dose.KEYS:',
    ),
    (
        "plan-check: a wrong id raises",
        "python/vitruvian/plan.py",
        """    if not isinstance(ex.get("id"), str):
        return None, [f'exercise "{name}": id must be text']
""",
        "",
    ),
    (
        "dose: a wrong id raises",
        "python/vitruvian/dose.py",
        'if not isinstance(ex, dict) or not isinstance(ex.get("id"), str):',
        "if not isinstance(ex, dict):",
    ),
    (
        "dose: a wrong kind raises",
        "python/vitruvian/dose.py",
        "return kind if isinstance(kind, str) and kind in KEYS else None",
        "return kind if kind in KEYS else None",
    ),
    # R7 a retest after a score of 0
    (
        "check-in: a last value of 0 divides by zero",
        "python/vitruvian/checkin.py",
        '    if prev is None or prev["value"] == 0:',
        "    if prev is None:",
    ),
    # U1 Delete everything
    (
        "store: Delete everything leaves details.json",
        "python/vitruvian/store.py",
        '    "details.json",\n',
        "",
    ),
    # R4 every note can be quoted
    (
        "sources: the HbA1c note holds a blocked word",
        "data/sources.json",
        "The effect is smaller when HbA1c is already within the lab's range.",
        "The effect is smaller in people without diabetes.",
    ),
    # R3 a lab's number traces in both spellings
    (
        "tracer: the lab's and the window's spelling are two families",
        "python/vitruvian/unit_trace.py",
        "            out.setdefault(_key(unit), family)\n",
        "            out.setdefault(_key(unit), _key(unit))\n",
    ),
    (
        "tracer: the window's spelling of a lab unit is not read",
        "python/vitruvian/unit_trace.py",
        "    spellings |= lab_units | {units.lab_unit(u) for u in lab_units}\n",
        "    spellings |= lab_units\n",
    ),
    # D177 the doctor lines beside the plan
    (
        "notes: the brief drops the doctor lines",
        "python/vitruvian/brief.py",
        '"health_notes": views_add.health_lines(v, iso=True),',
        '"health_notes": [],',
    ),
    (
        "notes: the blood pressure line is not in the list",
        "python/vitruvian/views_add.py",
        "    if notes.bp_note(v.record, v.today):\n        out.append(",
        "    if False:\n        out.append(",
    ),
    (
        "notes: the weight line is not in the list",
        "python/vitruvian/views_add.py",
        '        out.append({"id": "weight_loss", "text": notes.WEIGHT_NOTE})\n',
        "        pass\n",
    ),
    (
        "notes: the heart rate line is not in the list",
        "python/vitruvian/views_add.py",
        'return out + [{"id": "resting_hr", "text": line} for line in daily_doctor_lines(v)]',
        "return out",
    ),
    (
        "notes: the Plan tab paints nothing",
        "python/vitruvian/views_plan.py",
        '"health_notes": [n["text"] for n in views_add.health_lines(v)],',
        '"health_notes": [],',
    ),
    (
        "notes: Health loses the heart rate line",
        "python/vitruvian/views_add.py",
        '+ line_text(lines, "high_blood_pressure", "blood_pressure", "kidney", "hemoglobin", "tsh", "resting_hr"),',
        '+ line_text(lines, "high_blood_pressure", "blood_pressure", "kidney", "hemoglobin", "tsh"),',
    ),
    (
        "notes: Body loses the weight line",
        "python/vitruvian/extras.py",
        'built["body"]["notes"] += views_add.line_text(views_add.health_lines(v), "weight_loss")',
        "pass",
    ),
    # R1 a plan never argues with a doctor line
    (
        "make a plan: the check-in gate has no link",
        "python/vitruvian/views_plan.py",
        'a current waist: check-in today", CHECK_IN_LINK, "checkin"),',
        'a current waist: check-in today", "", ""),',
    ),
    (
        "make a plan: every reason has the check-in link",
        "python/vitruvian/views_plan.py",
        '    verbs_coach.REVIEW_FIRST: (verbs_coach.REVIEW_FIRST, "Review \\u203a", "review"),\n',
        '    verbs_coach.REVIEW_FIRST: (verbs_coach.REVIEW_FIRST, "Review \\u203a", "review"),\n'
        '    verbs_coach.PLAN_RUNNING: (verbs_coach.PLAN_RUNNING, CHECK_IN_LINK, "checkin"),\n',
    ),
    # D179 the second apply round
    (
        'kidney: "<60" is not under 60',
        "python/vitruvian/brief.py",
        'if qualifier in ("<", "<="):\n        return value <= KIDNEY_EGFR_BELOW',
        'if qualifier in ("<", "<="):\n        return value < KIDNEY_EGFR_BELOW',
    ),
    (
        'kidney: ">59" still caps',
        "python/vitruvian/brief.py",
        "return value + 1 < KIDNEY_EGFR_BELOW",
        "return value < KIDNEY_EGFR_BELOW",
    ),
    (
        'kidney: ">=59" reads as ">59"',
        "python/vitruvian/brief.py",
        'if qualifier == ">":',
        'if qualifier in (">", ">="):',
    ),
    (
        "fix: the fix is not what shows",
        "python/vitruvian/record.py",
        '    if entry.get("fixed"):\n        return entry["fixed"]\n',
        "",
    ),
    (
        "fix: the fix is not saved",
        "python/vitruvian/proposal.py",
        'e["fixed"] = r["fixed_text"]',
        "pass",
    ),
    (
        "fix: an older fix reads the document",
        "python/vitruvian/record.py",
        'if entry.get("fixed_by_user"):',
        "if False:",
    ),
    (
        "fix: the export reads the document",
        "python/vitruvian/export.py",
        "shown = written(e)",
        'shown = e.get("orig") or {}',
    ),
    (
        "fix: the next change check reads the document",
        "python/vitruvian/change_check.py",
        "shown = written(last)",
        'shown = last.get("orig") or {}',
    ),
    (
        "weight: the trend drops the day counts",
        "python/vitruvian/brief.py",
        """return f"week of {week['week_start']}, {changelog.plural(week['days'], 'day')}\"""",
        """return f"week of {week['week_start']}\"""",
    ),
    (
        "weight: every weight reads as an average",
        "python/vitruvian/brief.py",
        'WEIGHT_KIND = {"mean7": "7-day average", "latest": "latest"}',
        'WEIGHT_KIND = {"mean7": "7-day average", "latest": "7-day average"}',
    ),
    (
        "binding: a site reads only as its label",
        "python/vitruvian/plan_index.py",
        '"biceps_flexed": r"biceps?",',
        '"biceps_flexed": r"flexed biceps",',
    ),
    (
        "accounted: the rule never runs",
        "python/vitruvian/plan.py",
        "    reasons += plan_index.check_accounted(plan, brief, lambda text, where: _wording(text, where, allowed))\n",
        "",
    ),
    (
        "accounted: a missing id passes",
        "python/vitruvian/plan_index.py",
        'missing = [u["id"] for u in wanted if u["id"] not in seen]',
        "missing = []",
    ),
    (
        "accounted: a focus site still needs a row",
        "python/vitruvian/plan_index.py",
        "seen = {f for f in focus if isinstance(f, str)} if isinstance(focus, list) else set()",
        "seen = set()",
    ),
    (
        "accounted: a stated value still needs a row",
        "python/vitruvian/plan_index.py",
        'seen |= {u["id"] for u in wanted if u["value"] and u["value"] in said}',
        "pass",
    ),
    (
        "accounted: an unknown id passes",
        "python/vitruvian/plan_index.py",
        """out = [f'accounted: "{i}" is not in the brief\\'s to_account' for i in ids if i not in known]""",
        "out = []",
    ),
    (
        "accounted: nine rows pass",
        "python/vitruvian/plan_index.py",
        "MAX_ACCOUNTED_ROWS = 8",
        "MAX_ACCOUNTED_ROWS = 9",
    ),
    (
        "accounted: eleven ids pass",
        "python/vitruvian/plan_index.py",
        "MAX_ACCOUNTED_IDS = 10",
        "MAX_ACCOUNTED_IDS = 11",
    ),
    (
        "accounted: two words pass",
        "python/vitruvian/plan_index.py",
        "MIN_ACCOUNTED_WORDS = 3",
        "MIN_ACCOUNTED_WORDS = 2",
    ),
    (
        "accounted: three words are refused",
        "python/vitruvian/plan_index.py",
        "MIN_ACCOUNTED_WORDS = 3",
        "MIN_ACCOUNTED_WORDS = 4",
    ),
    (
        "accounted: 81 characters pass",
        "python/vitruvian/plan_index.py",
        "MAX_ACCOUNTED_CHARS = 80",
        "MAX_ACCOUNTED_CHARS = 90",
    ),
    (
        "accounted: the line skips the wording rules",
        "python/vitruvian/plan_index.py",
        'return ids, out + wording(line, "an accounted line")',
        "return ids, out",
    ),
    (
        "accounted: a stop plan may carry rows",
        "python/vitruvian/plan.py",
        'for key in ("sessions", "progression", "habits", "focus", "suggestion", "accounted"):',
        'for key in ("sessions", "progression", "habits", "focus", "suggestion"):',
    ),
    (
        "accounted: it is not kept with the plan",
        "python/vitruvian/plan.py",
        '"accounted": plan.get("accounted") or [],',
        '"accounted": [],',
    ),
    (
        "to_account: a site reads its status",
        "python/vitruvian/brief.py",
        'out = [_row(s, "ideal") for s in b["sites"] if s["gap"] not in (None, AT_IDEAL)]',
        'out = [_row(s, "ideal") for s in b["sites"] if s["status"] in ("over", "under")]',
    ),
    (
        "to_account: a met daily ideal counts",
        "python/vitruvian/brief.py",
        'out += [_row(r, "ideal") for r in b["daily_ideals"] if r["met"] is False]',
        'out += [_row(r, "ideal") for r in b["daily_ideals"] if r["met"] is not None]',
    ),
    (
        "to_account: an untested fitness row counts",
        "python/vitruvian/brief.py",
        'out += [_row(r, "ideal") for r in b["fitness"] if r["met"] is False]',
        'out += [_row(r, "ideal") for r in b["fitness"] if not r["met"]]',
    ),
    (
        "to_account: a zero gap counts",
        "python/vitruvian/brief.py",
        "if g and key in g and any(numbers(g[key]))",
        "if g and key in g",
    ),
    (
        "to_account: HRV over its average counts",
        "python/vitruvian/brief.py",
        'if r["trend"] == daily.TREND_WORDS[-1]]',
        'if r["trend"] == daily.TREND_WORDS[1]]',
    ),
    (
        "fitness: met needs more than the ideal",
        "python/vitruvian/brief.py",
        "    return units.round_half_up(value, decimals) >= dictionary.ideal_value(mid, ideal.MALE)",
        "    return units.round_half_up(value, decimals) > dictionary.ideal_value(mid, ideal.MALE)",
    ),
    (
        "per meal: the rows are not split",
        "python/vitruvian/brief.py",
        "a, b = round_to(low / meals, 5), round_to(high / meals, 5)",
        "a, b = round_to(low, 5), round_to(high, 5)",
    ),
    (
        "per meal: the rows round to 1 g",
        "python/vitruvian/brief.py",
        "a, b = round_to(low / meals, 5), round_to(high / meals, 5)",
        "a, b = round_to(low / meals, 1), round_to(high / meals, 1)",
    ),
    (
        "per meal: 6 meals, not 5",
        "python/vitruvian/brief.py",
        "MEALS = (3, 4, 5)",
        "MEALS = (3, 4, 6)",
    ),
    (
        "per meal: the text loses its count",
        "python/vitruvian/brief.py",
        'text = f"{units.num(a)}–{units.num(b)} g a meal across {meals} meals"',
        'text = f"{units.num(a)}–{units.num(b)} g a meal"',
    ),
    (
        "per meal: a kidney cap gets a split",
        "python/vitruvian/brief.py",
        'return _protein(cap, cap, f"{units.num(cap)} g a day", basis, KIDNEY_LINE)',
        'return _protein(cap, cap, f"{units.num(cap)} g a day", basis, KIDNEY_LINE, per_meal(cap, cap))',
    ),
    (
        "per meal: the rule never runs",
        "python/vitruvian/plan.py",
        'if meals and not any(r["text"] in food for r in meals):',
        "if False:",
    ),
    (
        "per meal: the row's number alone passes",
        "python/vitruvian/plan.py",
        'if meals and not any(r["text"] in food for r in meals):',
        'if meals and not any(r["text"].split(" a meal")[0] in food for r in meals):',
    ),
    (
        "limits: a word names only its first part",
        "python/vitruvian/profile.py",
        "for part in [p for p, ws in words.items() if hits and phrase in ws]:",
        "for part in [p for p, ws in words.items() if hits and phrase in ws][:1]:",
    ),
    (
        "limits: a hamstring is not read",
        "data/equipment.json",
        '   "groin",\n   "glute",\n   "glutes",\n   "hamstring",\n   "hamstrings",',
        '   "groin",\n   "glute",\n   "glutes",',
    ),
    (
        "limits: one side for the whole line",
        "python/vitruvian/profile.py",
        "said = set().union(*(_sides_in(_clause(line, at)) for at in hits)) or (_sides_in(line) if alone else set())",
        "said = _sides_in(line)",
    ),
    (
        "limits: a side only in the part's own phrase",
        "python/vitruvian/profile.py",
        "said = set().union(*(_sides_in(_clause(line, at)) for at in hits)) or (_sides_in(line) if alone else set())",
        "said = set().union(*(_sides_in(_clause(line, at)) for at in hits))",
    ),
    (
        'limits: "left and right" reads as one side',
        "python/vitruvian/profile.py",
        'line = SIDE_PAIR.sub("left right", symptoms.blank(text).lower())',
        "line = symptoms.blank(text).lower()",
    ),
    (
        "limits: a move is not read",
        "python/vitruvian/profile.py",
        "return [move for move in moves if _named(move_names(move), name.lower())]",
        "return []",
    ),
    (
        "limits: parts are not read again on load",
        "python/vitruvian/profile.py",
        'return {**p, "limit_parts": limit_parts(limits_text(p))}',
        "return p",
    ),
    (
        "limits: any workaround passes",
        "python/vitruvian/plan.py",
        'elif hit and not profile.spares_a_limit(ex.get("workaround"), limits["text"]):',
        "elif False:",
    ),
    (
        "limits: a word of the line does not count",
        "python/vitruvian/profile.py",
        'return _named({w for ws in _catalog()["body_part_words"].values() for w in ws} | BODY_WORDS | own, low)',
        'return _named({w for ws in _catalog()["body_part_words"].values() for w in ws} | BODY_WORDS, low)',
    ),
    (
        "limits: a body word does not count",
        "python/vitruvian/profile.py",
        'return _named({w for ws in _catalog()["body_part_words"].values() for w in ws} | BODY_WORDS | own, low)',
        "return _named(own, low)",
    ),
    (
        "limits: plain words count",
        "python/vitruvian/profile.py",
        'own = set(re.findall(r"[a-z]+", str(limits or "").lower())) - PLAIN_WORDS',
        'own = set(re.findall(r"[a-z]+", str(limits or "").lower()))',
    ),
    (
        "limits: a move read still drops the Checked item",
        "python/vitruvian/limit_phrases.py",
        "    names += [profile.move_words(m)[-1] for m in profile.limit_moves(phrase)]\n",
        "    names += []\n",
    ),
    (
        "scrub: a measure reads as a street",
        "python/vitruvian/profile.py",
        'rf"{STREET_START}{NOT_A_MEASURE}"',
        'rf"{STREET_START}"',
    ),
    (
        "scrub: a title reads as a street",
        "python/vitruvian/profile.py",
        "(?:{HEALTH_STREET_NAME}(?:{HEALTH_ENDS}|{UK_ENDS}|{NOT_A_TITLE})|{HOUSE_DR})",
        "(?:{HEALTH_STREET_NAME}(?:{HEALTH_ENDS}|{UK_ENDS}|Dr)|{HOUSE_DR})",
    ),
    (
        "scrub: Limits keeps the old pattern",
        "python/vitruvian/profile.py",
        'limits = _text(raw.get("limits"), "limits", errors, HEALTH_STREET, cap=None)',
        'limits = _text(raw.get("limits"), "limits", errors, cap=None)',
    ),
    (
        "scrub: the place loosens too",
        "python/vitruvian/profile.py",
        'return {"kind": kind, "place": _text(raw.get("place"), "where.place", errors, PLACE)}',
        'return {"kind": kind, "place": _text(raw.get("place"), "where.place", errors, HEALTH_STREET)}',
    ),
    (
        "scrub: nothing says an address was dropped",
        "python/vitruvian/verbs_coach.py",
        '"dropped": profile.dropped(raw),',
        '"dropped": "",',
    ),
    (
        "scrub: extra spaces read as an address",
        "python/vitruvian/profile.py",
        "if _tidy(_address_out(x, street)) != _tidy(x)]",
        "if _tidy(_address_out(x, street)) != x]",
    ),
    (
        "previous plan: the sessions are left out",
        "python/vitruvian/brief.py",
        """    out["sessions"] = [
        {"name": s.get("name"), "exercises": [e.get("name") for e in s.get("exercises") or []]}
        for s in p.get("sessions") or []
    ]
""",
        '    out["sessions"] = []\n',
    ),
    (
        "previous plan: the sessions carry their doses",
        "python/vitruvian/brief.py",
        '{"name": s.get("name"), "exercises": [e.get("name") for e in s.get("exercises") or []]}',
        '{"name": s.get("name"), "exercises": s.get("exercises")}',
    ),
    (
        "anchors: body fat has no ideal in the brief",
        "python/vitruvian/brief.py",
        'return {"pct": pct, "label": label, "ideal": ideal_pct, "date": bf["date"]}',
        'return {"pct": pct, "label": label, "ideal": "", "date": bf["date"]}',
    ),
    (
        "anchors: the ideal lean mass is the person's",
        "python/vitruvian/brief.py",
        '"ideal_lean_mass": units.mass_text(v.body["ideal"]["lean_kg"], v.sys, digits),',
        '"ideal_lean_mass": units.mass_text(g["lean_kg"], v.sys, digits),',
    ),
    (
        "anchors: the FFMI ideal is whole",
        "python/vitruvian/brief.py",
        '"ideal_ffmi": units.num(v.body["ideal"]["ffmi"], 1),',
        '"ideal_ffmi": units.num(v.body["ideal"]["ffmi"], 0),',
    ),
    (
        "weights owned: the weights stay in lb",
        "python/vitruvian/brief.py",
        "rows = [(key, profile.weights_owned(item, sysname)) for key, item in owned]",
        'rows = [(key, profile.weights_owned(item, "us")) for key, item in owned]',
    ),
    (
        "weights owned: an item with none still has a row",
        "python/vitruvian/brief.py",
        'return [{"id": key, "label": labels.get(key, key), **row} for key, row in rows if row]',
        'return [{"id": key, "label": labels.get(key, key), **row} for key, row in rows]',
    ),
    (
        "weights owned: a range reads as its ends",
        "python/vitruvian/profile.py",
        'return {"range": weights_text(item, sysname)} if item.get(RANGE_KEY) else {}',
        "return {}",
    ),
    (
        "weights owned: a half weight rounds to a whole one",
        "python/vitruvian/profile.py",
        'return f"{units.round_half_up(value, 1):g}"',
        'return f"{units.round_half_up(value, 0):g}"',
    ),
    (
        "owned load: a list reads as its heaviest",
        "python/vitruvian/plan_gear.py",
        "return any(abs(value - w * scale) <= LOAD_SLACK for w in item[profile.WEIGHTS_KEY])",
        "return value <= max(item[profile.WEIGHTS_KEY]) * scale + LOAD_SLACK",
    ),
    (
        "owned load: no room for rounding in a list",
        "python/vitruvian/plan_gear.py",
        "return any(abs(value - w * scale) <= LOAD_SLACK for w in item[profile.WEIGHTS_KEY])",
        "return any(abs(value - w * scale) <= 0 for w in item[profile.WEIGHTS_KEY])",
    ),
    (
        "owned load: a range has no floor",
        "python/vitruvian/plan_gear.py",
        "return low * scale - LOAD_SLACK <= value <= high * scale + LOAD_SLACK",
        "return value <= high * scale + LOAD_SLACK",
    ),
    (
        "owned load: a range has no top",
        "python/vitruvian/plan_gear.py",
        "return low * scale - LOAD_SLACK <= value <= high * scale + LOAD_SLACK",
        "return low * scale - LOAD_SLACK <= value",
    ),
    (
        "owned load: no room for rounding at a range's ends",
        "python/vitruvian/plan_gear.py",
        "return low * scale - LOAD_SLACK <= value <= high * scale + LOAD_SLACK",
        "return low * scale <= value <= high * scale",
    ),
    (
        "owned load: kilograms read as pounds",
        "python/vitruvian/plan_gear.py",
        'LOAD_SCALE = {"lb": 1, "kg": KG_PER_LB}',
        'LOAD_SCALE = {"lb": 1, "kg": 1}',
    ),
    (
        "owned load: only a load's first number is read",
        "python/vitruvian/plan_gear.py",
        "if not all(any(_fits(n, scale, item) for item in items) for n in numbers):",
        "if not all(any(_fits(n, scale, item) for item in items) for n in numbers[:1]):",
    ),
    (
        "owned load: a blank box vouches for any load",
        "python/vitruvian/plan_gear.py",
        "return [item for item in items if profile.WEIGHTS_KEY in item or profile.RANGE_KEY in item]",
        "return [item or {profile.RANGE_KEY: [1, 1000]} for item in items]",
    ),
    (
        "owned load: a weight in a range is still traced",
        "python/vitruvian/plan.py",
        """for n in untraced(load, allowed) if n not in read]""",
        """for n in untraced(load, allowed)]""",
    ),
    (
        "owned load: a load is never traced",
        "python/vitruvian/plan.py",
        "                out += _untraced_load(ex, prof, allowed, catalog)\n",
        "",
    ),
    (
        "owned load: a load with a stated item escapes every unit",
        "python/vitruvian/plan_gear.py",
        "        return {whole for whole, _, _ in stated_loads(ex)}\n    cap",
        '        return {w for w, _, _ in unit_trace.found(ex["load"])}\n    cap',
    ),
    (
        "owned load: the reason stays in pounds",
        "python/vitruvian/plan_gear.py",
        'have = profile.weights_text(item, "metric" if family == "kg" else "us")',
        'have = profile.weights_text(item, "us")',
    ),
    (
        "owned load: a range's reason reads as a list",
        "python/vitruvian/plan_gear.py",
        """    if profile.WEIGHTS_KEY in item:\n        return f'exercise "{name}": {whole} is not""",
        """    if True:\n        return f'exercise "{name}": {whole} is not""",
    ),
    (
        "weights owned: the list is empty",
        "python/vitruvian/brief.py",
        '"weights_owned": weights_owned(prof, v.sys),',
        '"weights_owned": [],',
    ),
    (
        "range status: over reads under",
        "python/vitruvian/brief.py",
        'return "under" if value < low else "over" if value > high else "in"',
        'return "under" if value < low or value > high else "in"',
    ),
    (
        "range status: the low end is out",
        "python/vitruvian/brief.py",
        'return "under" if value < low else "over" if value > high else "in"',
        'return "under" if value <= low else "over" if value > high else "in"',
    ),
    (
        "range status: the high end is out",
        "python/vitruvian/brief.py",
        'return "under" if value < low else "over" if value > high else "in"',
        'return "under" if value < low else "over" if value >= high else "in"',
    ),
    (
        "range status: a floor reads as a ceiling",
        "python/vitruvian/brief.py",
        'return "in" if value >= limit else "under"',
        'return "in" if value <= limit else "under"',
    ),
    (
        "range status: a ceiling's end is out",
        "python/vitruvian/brief.py",
        'return "in" if value <= limit else "over"',
        'return "in" if value < limit else "over"',
    ),
    (
        "range status: a fix is not read",
        "python/vitruvian/brief.py",
        '    said = str(written(entry).get("value", entry["value"]))',
        '    said = str(entry["value"])',
    ),
    (
        "to_account: a lab outside its range is left out",
        "python/vitruvian/brief.py",
        '    out += [_row(r, "lab") for r in b["labs"] if r["range_status"] in ("under", "over")]\n',
        "",
    ),
    (
        "labs not measured: Lp(a) stays listed",
        "python/vitruvian/brief.py",
        "    held |= {SAME_LAB[m] for m in held if m in SAME_LAB}\n",
        "",
    ),
    (
        "focus: the waist is allowed again",
        "python/vitruvian/brief.py",
        'NOT_A_FOCUS = ("waist", "wrist", "ankle", "arm_span")',
        'NOT_A_FOCUS = ("wrist", "ankle", "arm_span")',
    ),
    (
        "focus: the wrist is allowed",
        "python/vitruvian/brief.py",
        'NOT_A_FOCUS = ("waist", "wrist", "ankle", "arm_span")',
        'NOT_A_FOCUS = ("waist", "ankle", "arm_span")',
    ),
    (
        "focus: arm span is allowed",
        "python/vitruvian/brief.py",
        'NOT_A_FOCUS = ("waist", "wrist", "ankle", "arm_span")',
        'NOT_A_FOCUS = ("waist", "wrist", "ankle")',
    ),
    (
        "focus: the bone sites lose their status",
        "python/vitruvian/brief.py",
        "status=site_status(r, sid in under),",
        "status=site_status(r, sid in under and sid not in NOT_A_FOCUS),",
    ),
    (
        "focus: no percent of ideal",
        "python/vitruvian/brief.py",
        'pct_of_ideal=units.num(r["pct"], 0) + "%",',
        "pct_of_ideal=None,",
    ),
    (
        "readings: the count reads the whole record",
        "python/vitruvian/brief.py",
        '"readings_30_days": len(daily.readings_30(v.record, mid, v.today)),',
        '"readings_30_days": len(v.record.of(mid)),',
    ),
    (
        "shape: a change keeps its sign at zero",
        "python/vitruvian/brief.py",
        'return (("+" if value > 0 else "−") if any(numbers(text)) else "") + text',
        'return ("+" if value > 0 else "−") + text',
    ),
    (
        "shape: a zero gap reads as a number",
        "python/vitruvian/brief.py",
        'return text if any(numbers(text)) else "none"',
        "return text",
    ),
    (
        "shape: an empty mean is empty text",
        "python/vitruvian/brief.py",
        '"mean_30_days": with_unit(r["id"], r["mean30"]) if r["mean30"] != DASH else None,',
        '"mean_30_days": with_unit(r["id"], r["mean30"]) if r["mean30"] != DASH else "",',
    ),
    (
        "shape: the stop line keeps a short date",
        "python/vitruvian/brief.py",
        "stop = notes.bp_stop(v.record, v.today, v.sys, iso=True)",
        "stop = notes.bp_stop(v.record, v.today, v.sys)",
    ),
    (
        "shape: a fitness test has no unit",
        "python/vitruvian/brief.py",
        '"unit": dictionary.get(r["id"])["canonical_unit"],',
        '"unit": "",',
    ),
    (
        "sites: over reads the 5 mm floor",
        "python/vitruvian/brief.py",
        'if row["gap_cm"] > OVER_ERRORS * dictionary.get(row["id"])["ansur_allowable_mm"] / 10:',
        'if row["gap_cm"] > OVER_ERRORS * dictionary.allowable_cm(row["id"]):',
    ),
    (
        "estimate: no floor",
        "python/vitruvian/bodyfat.py",
        "    if pct < low:",
        "    if False:",
    ),
    (
        "measures: a scale's body fat reaches the brief",
        "python/vitruvian/brief.py",
        'SCALE_MEASURES = ("body_fat_pct", "lean_mass")',
        'SCALE_MEASURES = ("lean_mass",)',
    ),
    (
        "measures: a scale's lean mass reaches the brief",
        "python/vitruvian/brief.py",
        'SCALE_MEASURES = ("body_fat_pct", "lean_mass")',
        'SCALE_MEASURES = ("body_fat_pct",)',
    ),
    (
        "waist numbers: the rule never runs",
        "python/vitruvian/plan.py",
        'reasons += plan_words.build_talk(plan) + plan_index.check_waist_numbers(plan.get("summary"), brief)',
        "reasons += plan_words.build_talk(plan)",
    ),
    (
        "waist numbers: the ideal is not needed",
        "python/vitruvian/plan_index.py",
        'wanted = (("the waist", waist["you"]), ("its ideal", waist["ideal"]))',
        'wanted = (("the waist", waist["you"]),)',
    ),
    (
        "binding: the rule never runs",
        "python/vitruvian/plan_binding.py",
        "        check_numbers(plan, brief)\n        + check_ideal_stated(plan, brief)",
        "        check_ideal_stated(plan, brief)",
    ),
    (
        "binding: the word after a number is not read",
        "python/vitruvian/plan_binding.py",
        "metric = _word_after(known, low[hit.end() :]) or _word_before(known, low[: hit.start()])",
        "metric = _word_before(known, low[: hit.start()])",
    ),
    (
        "binding: a lab's range is not its number",
        "python/vitruvian/plan_binding.py",
        '(r.get("as_written"), r.get("range"))',
        '(r.get("as_written"),)',
    ),
    (
        "binding: a metric word matches inside another",
        "python/vitruvian/plan_binding.py",
        "for hit in re.finditer(rf\"\\b(?:{m['words']})\\b\", before):",
        "for hit in re.finditer(rf\"(?:{m['words']})\", before):",
    ),
    (
        "binding: a number in another unit is a reading",
        "python/vitruvian/plan_binding.py",
        "    if _other_kind(family, metric):\n        return None\n",
        "",
    ),
    (
        "binding: 92.2 cm of a waist in inches passes",
        "python/vitruvian/plan_binding.py",
        'return DIMENSIONS.get(family) not in {DIMENSIONS.get(f) for f in metric["families"]} - {None}',
        "return True",
    ),
    (
        "binding: a window or a count is a reading",
        "python/vitruvian/plan_binding.py",
        "if bare_small or NOT_A_READING.match(sentence[hit.end() : hit.end() + 8]):",
        "if bare_small:",
    ),
    (
        "binding: an ideal word does not clear it",
        "python/vitruvian/plan_binding.py",
        "if ABOUT_YOU.search(low) and not IDEAL_WORDS.search(low):",
        "if ABOUT_YOU.search(low):",
    ),
    (
        "binding: a plain order claims a reading",
        "python/vitruvian/plan_binding.py",
        "if ABOUT_YOU.search(low) and not IDEAL_WORDS.search(low):",
        "if not IDEAL_WORDS.search(low):",
    ),
    (
        "binding: a clause break does not end the name",
        "python/vitruvian/plan_binding.py",
        'if best is None or re.search(r"[;:]", before[best[0][0] :]):',
        "if best is None:",
    ),
    (
        "binding: the shorter name wins",
        "python/vitruvian/plan_binding.py",
        'key = (hit.end(), hit.end() - hit.start(), m["measured"])',
        'key = (hit.end(), hit.start() - hit.end(), m["measured"])',
    ),
    (
        "binding: an exercise line is read",
        "python/vitruvian/plan_binding.py",
        '        if where.startswith("exercise"):\n            continue\n',
        "",
    ),
    (
        "binding: small bare numbers are read",
        "python/vitruvian/plan_binding.py",
        'bare_small = token not in families and float(token.replace(",", "")) <= 12',
        "bare_small = False",
    ),
    (
        "ideal stated: the rule never runs",
        "python/vitruvian/plan_binding.py",
        "        + check_ideal_stated(plan, brief)\n",
        "",
    ),
    (
        "ideal stated: said as the ideal is refused",
        "python/vitruvian/plan_binding.py",
        '\\b{THEN_IDEAL}"',
        '\\b"',
    ),
    (
        "ideal stated: an ideal waist is refused",
        "python/vitruvian/plan_binding.py",
        'said = rf"(?<!ideal )\\b(?:{words})',
        'said = rf"\\b(?:{words})',
    ),
    (
        "signs: the rule never runs",
        "python/vitruvian/plan_binding.py",
        "        + check_signs(plan, brief)\n",
        "",
    ),
    (
        "signs: another clause's word counts",
        "python/vitruvian/plan_binding.py",
        'rf"{wrong}\\W+(?:\\w+\\W+){{0,3}}{number}"',
        'rf"{wrong}[^.;]*{number}"',
    ),
    (
        "signs: a gap is not read",
        "python/vitruvian/plan_binding.py",
        '    signed = SIGNED.match(waist.get("gap") or "")\n',
        "    signed = None\n",
    ),
    (
        "met claims: the rule never runs",
        "python/vitruvian/plan_binding.py",
        "        + check_met_claims(plan, brief)\n",
        "",
    ),
    (
        "met claims: a forward line is refused",
        "python/vitruvian/plan_binding.py",
        "                if NOT_YET.search(low):\n                    continue\n",
        "",
    ),
    (
        "kidney: a gram figure outside the food line passes",
        "python/vitruvian/plan.py",
        '    text = "\\n".join(line for _, line in word_text(plan))\n    out = [f"{which}: never high protein',
        '    text = "\\n".join(plan_texts(plan.get("food")))\n    out = [f"{which}: never high protein',
    ),
    (
        "kidney: high protein in words passes",
        "python/vitruvian/plan.py",
        "if HIGH_PROTEIN.search(text.lower()) else []",
        "if False else []",
    ),
    (
        "kidney: a hyphen hides the gram figure",
        "python/vitruvian/plan.py",
        '[\\s-]*(?:g|grams?)\\b(?!\\s*(?:/|per)\\s*kg)")',
        '\\s*(?:g|grams?)\\b(?!\\s*(?:/|per)\\s*kg)")',
    ),
    (
        "words: a condition stem is gone",
        "python/vitruvian/plan_words.py",
        '    "prediabet",\n',
        "",
    ),
    (
        "words: a drug stem is gone",
        "python/vitruvian/plan_words.py",
        '    "metformin",\n',
        "",
    ),
    (
        "words: a short word is gone",
        "python/vitruvian/plan_words.py",
        '    "ckd",\n',
        "",
    ),
    (
        "words: medicine ball is refused",
        "python/vitruvian/plan_words.py",
        'r"\\bmedicines?\\b(?! ball)"',
        'r"\\bmedicines?\\b"',
    ),
    (
        "words: take creatine passes",
        "python/vitruvian/plan_words.py",
        '    (\n        "take creatine",\n        r"\\btake creatine\\b|\\bcreatine (?:daily|every|supplement|p'
        'owder|monohydrate|in|before|after|with)\\b"\n        r"|\\b(?:use|add|take)\\b[^.;]{0,20}\\bcreatin'
        'e\\b|\\bscoops? of creatine\\b",\n    ),\n',
        "",
    ),
    (
        "words: raise your testosterone passes",
        "python/vitruvian/plan_words.py",
        'r"\\b(?:raise|boost|increase|bump|lift)s? (?:your )',
        'r"\\b(?:never-matches)s? (?:your )',
    ),
    (
        "words: a zero-width character hides a word",
        "python/vitruvian/plan_words.py",
        'return ZERO_WIDTH.sub("", text).lower()',
        "return text.lower()",
    ),
    (
        "words: any reminder is a promise",
        "python/vitruvian/plan_words.py",
        'PROMISES = re.compile(r"\\bvitruvian\\b[^.;]*\\b(?:remind|track|log|notify|alert|check in)")',
        'PROMISES = re.compile(r"\\b(?:remind|track|log|notify|alert|check in)")',
    ),
    (
        "words: a promise passes",
        "python/vitruvian/plan.py",
        "    if plan_words.promises(text):\n",
        "    if False:\n",
    ),
    (
        'schedule: "weekly averages" is refused',
        "python/vitruvian/plan_words.py",
        'r"\\b(?:weekly|monthly)\\b(?! averages?\\b)"',
        'r"\\b(?:weekly|monthly)\\b"',
    ),
    (
        "schedule: a 4-week average is refused",
        "python/vitruvian/plan_words.py",
        'r"\\b\\d+[- ](?:week|month)\\b(?! averages?\\b)"',
        'r"\\b\\d+[- ](?:week|month)\\b"',
    ),
    (
        'schedule: "by the end of each set" is refused',
        "python/vitruvian/plan_words.py",
        'r"|the end of (?:the |this |next )?(?:week|month|year|" + MONTHS + r")\\b|next (?:week|month|year)\\b)"',
        'r"|the end of\\b|next (?:week|month|year)\\b)"',
    ),
    (
        "schedule: a rate in a unit passes",
        "python/vitruvian/plan_words.py",
        'rf"[\\d.]+\\s*{MASS_OR_LENGTH}\\s*(?:/\\s*|',
        'rf"never-matches{MASS_OR_LENGTH}\\s*(?:/\\s*|',
    ),
    (
        "schedule: on track passes",
        "python/vitruvian/plan_words.py",
        'r"\\bon (?:schedule|track)\\b|\\blagging\\b|\\btarget date\\b"',
        'r"\\bon schedule\\b|\\blagging\\b|\\btarget date\\b"',
    ),
    (
        "schedule: every week passes",
        "python/vitruvian/plan_words.py",
        '    ("each week", re.compile(r"\\b(?:each|every|next) (?:week|month)\\b")),\n',
        "",
    ),
    (
        "build: only the summary is read",
        "python/vitruvian/plan_words.py",
        '    text = " ".join(line for _, line in word_text(plan)).lower()\n    return [\n',
        '    text = " ".join(plan_texts(plan.get("summary"))).lower()\n    return [\n',
    ),
    (
        "shrink: the rule never runs",
        "python/vitruvian/plan.py",
        "plan_words.meaning(plan, first) + plan_words.shrink_talk(plan) + plan_words.over_site_talk(plan, brief)",
        "plan_words.meaning(plan, first) + plan_words.over_site_talk(plan, brief)",
    ),
    (
        "shrink: never stop training is refused",
        "python/vitruvian/plan_words.py",
        "(?<!never )(?<!not )(?<!don't )\\bstop (?:training|working)\\b",
        "\\bstop (?:training|working)\\b",
    ),
    (
        "meaning: the rule never runs",
        "python/vitruvian/plan.py",
        "plan_words.meaning(plan, first) + plan_words.shrink_talk(plan) + plan_words.over_site_talk(plan, brief)",
        "plan_words.shrink_talk(plan) + plan_words.over_site_talk(plan, brief)",
    ),
    (
        "meaning: far under passes",
        "python/vitruvian/plan_words.py",
        "    if FAR_UNDER.search(food) or FAR_UNDER.search(summary):\n",
        "    if False:\n",
    ),
    (
        "over sites: the rule never runs",
        "python/vitruvian/plan.py",
        "plan_words.meaning(plan, first) + plan_words.shrink_talk(plan) + plan_words.over_site_talk(plan, brief)",
        "plan_words.meaning(plan, first) + plan_words.shrink_talk(plan)",
    ),
    (
        "over sites: a negated name is refused",
        "python/vitruvian/plan_words.py",
        "if named and not negated:",
        "if named:",
    ),
    (
        "trace: a hyphen hides a unit",
        "python/vitruvian/unit_trace.py",
        'rf"{RANGE}[\\s-]*\\(?',
        'rf"{RANGE}\\s*\\(?',
    ),
    (
        "trace: parentheses hide a unit",
        "python/vitruvian/unit_trace.py",
        "[\\s-]*\\(?(?:{'|'.join(parts)})\\)?",
        "[\\s-]*(?:{'|'.join(parts)})",
    ),
    (
        "trace: a period hides a unit",
        "python/vitruvian/unit_trace.py",
        '(?![A-Za-z0-9])(?!/(?!{PER}\\b))"',
        '(?![A-Za-z0-9/])"',
    ),
    (
        "trace: the first half of a reading is not read",
        "python/vitruvian/unit_trace.py",
        'return out + [(m.group(0), "mmHg", [m.group(1)]) for m in BP_PAIR.finditer(text)]',
        "return out",
    ),
    (
        "trace: Python rounds the unit trace",
        "python/vitruvian/unit_trace.py",
        "return any(abs(round_half_up(a, decimals) - value) < 1e-9 for a in have.get(family, ()))",
        "return any(abs(round(a, decimals) - value) < 1e-9 for a in have.get(family, ()))",
    ),
    (
        "trace: stone is no unit",
        "python/vitruvian/unit_trace.py",
        '    ("stone", "stones"),\n',
        "",
    ),
    (
        "trace: kilos are no unit",
        "python/vitruvian/unit_trace.py",
        '("kg", "kilogram", "kilograms", "kilo", "kilos")',
        '("kg", "kilogram", "kilograms")',
    ),
    (
        "trace: g/lb is no unit",
        "python/vitruvian/unit_trace.py",
        '    ("g/lb", "g per lb", "grams per lb"),\n',
        "",
    ),
    (
        "trace: Python rounds the bare trace",
        "python/vitruvian/plan.py",
        "return any(abs(round_half_up(a, decimals) - value) < 1e-9 for a in allowed)",
        "return any(abs(round(a, decimals) - value) < 1e-9 for a in allowed)",
    ),
    (
        "trace: a note traces with its unit",
        "python/vitruvian/plan.py",
        "unit_trace.brief_units(brief, skip=NOT_TRACED_KEYS | EVIDENCE_KEYS)",
        "unit_trace.brief_units(brief, skip=NOT_TRACED_KEYS)",
    ),
    (
        "trace: a note traces bare",
        "python/vitruvian/plan.py",
        "if k not in NOT_TRACED_KEYS and k not in EVIDENCE_KEYS:",
        "if k not in NOT_TRACED_KEYS:",
    ),
    (
        "trace: the previous plan traces",
        "python/vitruvian/plan.py",
        '"saved_at", "previous_plan", "history"}',
        '"saved_at", "history"}',
    ),
    (
        "trace: bare numbers read only the summary",
        "python/vitruvian/plan.py",
        "    for where, text in all_text(plan):\n        text = ANGLE.sub(",
        "    for where, text in all_text(plan)[:1]:\n        text = ANGLE.sub(",
    ),
    (
        "trace: a window is a number",
        "python/vitruvian/plan.py",
        'for token in NUMBER.findall(WINDOW.sub(" ", text)):',
        "for token in NUMBER.findall(text):",
    ),
    (
        "trace: a spelled number passes",
        "python/vitruvian/plan.py",
        "    if plan_words.spelled(text):\n",
        "    if False:\n",
    ),
    (
        "trace: 2k calories passes",
        "python/vitruvian/plan_words.py",
        "return bool(SPELLED.search(low) or K_FORM.search(low) or SPELLED_TIME.search(low))",
        "return bool(SPELLED.search(low) or SPELLED_TIME.search(low))",
    ),
    (
        "schedule: a rate with a slash passes",
        "python/vitruvian/plan_words.py",
        "(?:/\\s*|(?:a|per|each|every)\\s+)",
        "(?:(?:a|per|each|every)\\s+)",
    ),
    (
        "schedule: a percent rate with a slash passes",
        "python/vitruvian/plan_words.py",
        "% (?:a|per|each) week|%\\s*/\\s*week|%",
        "% (?:a|per|each) week|%",
    ),
    (
        "gear words: the rule never runs",
        "python/vitruvian/plan_gear.py",
        "        + check_gear_words(plan, prof)\n",
        "\n",
    ),
    (
        "gear words: a negation does not clear it",
        "python/vitruvian/plan_gear.py",
        "        if any(not NEGATED.search(low[: m.start()]) for m in hits):\n            found.add(key)",
        "        if hits:\n            found.add(key)",
    ),
    (
        "gear words: four words still negate",
        "python/vitruvian/plan_gear.py",
        'NEGATED = re.compile(NEGATION + r"\\W+(?:\\w+\\W+){0,2}$")',
        'NEGATED = re.compile(NEGATION + r"\\W+(?:\\w+\\W+){0,6}$")',
    ),
    (
        "gear words: a dip is gear",
        "python/vitruvian/plan_gear.py",
        'PLAIN_NOUNS = {"dip", "dips", "cycle"}',
        'PLAIN_NOUNS = {"cycle"}',
    ),
    (
        "gear words: walking outside needs gear",
        "python/vitruvian/plan_gear.py",
        'NO_GEAR = {"outdoor_route"}',
        "NO_GEAR = set()",
    ),
    (
        "gear words: the suggestion is read",
        "python/vitruvian/plan_gear.py",
        '        if where == "the suggestion":\n            continue\n        missing',
        "        missing",
    ),
    (
        "gear words: the user's own line is not read",
        "python/vitruvian/plan_gear.py",
        "if phrase in PLAIN_NOUNS or phrase in own:",
        "if phrase in PLAIN_NOUNS:",
    ),
    (
        "names: any name passes",
        "python/vitruvian/plan.py",
        "out += plan_gear.check_load(ex, prof, catalog) + plan_gear.check_name(ex, catalog)",
        "out += plan_gear.check_load(ex, prof, catalog)",
    ),
    (
        "names: a stem is not enough",
        "python/vitruvian/plan_gear.py",
        "if not any(a.startswith(b) or b.startswith(a) for a in theirs for b in ours):",
        "if not theirs & ours:",
    ),
    (
        "loads: the rule never runs",
        "python/vitruvian/plan.py",
        "out += plan_gear.check_load(ex, prof, catalog) + plan_gear.check_name(ex, catalog)",
        "out += plan_gear.check_name(ex, catalog)",
    ),
    (
        "loads: kilograms read as pounds",
        "python/vitruvian/plan_gear.py",
        'limit = {"lb": limit_lb, "kg": limit_lb * KG_PER_LB}.get(family)',
        'limit = {"lb": limit_lb, "kg": limit_lb}.get(family)',
    ),
    (
        "loads: no room for rounding",
        "python/vitruvian/plan_gear.py",
        "LOAD_SLACK = 0.5",
        "LOAD_SLACK = 0",
    ),
    (
        "limit cap: the rule never runs",
        "python/vitruvian/plan_gear.py",
        "        + check_limit_cap(plan, prof)\n",
        "",
    ),
    (
        "limit moves: the rule never runs",
        "python/vitruvian/plan_gear.py",
        "        + check_limit_moves(plan, prof)\n",
        "",
    ),
    (
        "limit moves: an exercise's own lines are skipped",
        "python/vitruvian/plan_gear.py",
        (
            '        lines += [(f\'exercise "{ex.get("name")}"\', ex.get(k))'
            ' for k in ("load", "workaround", "bad_weather")]\n'
        ),
        "        pass\n",
    ),
    (
        "pain: the rule never runs",
        "python/vitruvian/plan_gear.py",
        "        + check_pain(plan)\n",
        "",
    ),
    (
        "pain: never ignore pain is refused",
        "python/vitruvian/plan_gear.py",
        "(?<!never )(?<!not )(?<!don't )\\b(?:ignore|",
        "\\b(?:ignore|",
    ),
    (
        "focus work: the rule never runs",
        "python/vitruvian/plan_gear.py",
        "        + check_focus_work(plan)\n",
        "",
    ),
    (
        "focus work: the waist needs work",
        "python/vitruvian/plan_gear.py",
        'if f not in ("waist", "hold") and f not in done',
        'if f != "hold" and f not in done',
    ),
    (
        "days: the rule never runs",
        "python/vitruvian/plan_gear.py",
        "        + check_days_text(plan, prof)\n",
        "",
    ),
    (
        "days: the setup's days are refused",
        "python/vitruvian/plan_gear.py",
        "if _days_said(match) > days:",
        "if _days_said(match) >= days:",
    ),
    (
        "days: a walk counts",
        "python/vitruvian/plan_gear.py",
        '        if "train" not in low and "lift" not in low:\n            continue\n',
        "",
    ),
    (
        "alternatives: the rule never runs",
        "python/vitruvian/plan_gear.py",
        "        + check_alternatives(plan)\n",
        "",
    ),
    (
        "sessions: an empty session passes",
        "python/vitruvian/plan.py",
        '        if not s["exercises"]:\n            out.append(f"sessions[{i}] has no exercises")\n',
        "",
    ),
    (
        "sessions: an unknown key passes",
        "python/vitruvian/plan.py",
        "for k in s if k not in SESSION_KEYS]",
        "for k in s if False]",
    ),
    (
        "sessions: a long name passes",
        "python/vitruvian/plan.py",
        '        if len(s["name"]) > MAX_TEXT_CHARS:\n',
        "        if False:\n",
    ),
    (
        "focus: a site twice passes",
        "python/vitruvian/plan.py",
        '    if len(set(focus)) != len(focus):\n        return ["focus lists a site twice"]\n',
        "",
    ),
    (
        "focus: an empty hold focus passes",
        "python/vitruvian/plan.py",
        '    if first != "waist" and not focus:\n',
        "    if False:\n",
    ),
    (
        "cues: a form cue is a schedule word",
        "python/vitruvian/plan.py",
        "said = [w for w in schedule_words(text) if not (cue and w in plan_words.FORM_WORDS)]",
        "said = schedule_words(text)",
    ),
    (
        "cues: behind passes everywhere",
        "python/vitruvian/plan.py",
        "said = [w for w in schedule_words(text) if not (cue and w in plan_words.FORM_WORDS)]",
        "said = [w for w in schedule_words(text) if w not in plan_words.FORM_WORDS]",
    ),
    (
        "lose fat: losing fat is refused",
        "python/vitruvian/plan.py",
        r'r"\blos(?:e|ing) fat\b|\bfat loss\b|',
        r'r"\blose fat\b|\bfat loss\b|',
    ),
    (
        "kept plans: a second plan replaces the first",
        "python/vitruvian/plan.py",
        '    while store.has(os.path.join("plans", name)):\n        n += 1\n        name = f"{day}-{n}.json"\n',
        "",
    ),
    (
        "catalog: the Smith hip thrust is compound",
        "data/exercises.json",
        '   "isolation": true,\n   "kind": "lift"\n  },\n  {\n   "id": "box_jump",',
        '   "isolation": false,\n   "kind": "lift"\n  },\n  {\n   "id": "box_jump",',
    ),
    (
        "no rir: a dead bug needs reps in reserve",
        "python/vitruvian/plan.py",
        'out += dose.problems(ex, entry["kind"], name, no_rir=entry.get("no_rir"))',
        'out += dose.problems(ex, entry["kind"], name)',
    ),
    (
        "no rir: every lift drops it",
        "python/vitruvian/dose.py",
        'for key, lo, hi in HOLD if kind == "hold" or no_rir else LIFT:',
        "for key, lo, hi in HOLD:",
    ),
    (
        "no rir: the line keeps the words",
        "python/vitruvian/views_plan.py",
        "return dose.text(ex, kind, no_rir)",
        "return dose.text(ex, kind)",
    ),
    (
        "contradiction: the rule never runs",
        "python/vitruvian/plan.py",
        "reasons += _check_kidney_protein(plan, brief) + _check_contradiction(plan, brief)",
        "reasons += _check_kidney_protein(plan, brief)",
    ),
    (
        "contradiction: no reason to see a doctor passes",
        "python/vitruvian/plan.py",
        "        if (active or labs or kidney) and NO_DOCTOR.search(low):\n",
        "        if False:\n",
    ),
    (
        "contradiction: it binds with no note active",
        "python/vitruvian/plan.py",
        "        if (active or labs or kidney) and NO_DOCTOR.search(low):\n",
        "        if NO_DOCTOR.search(low):\n",
    ),
    (
        "contradiction: a note's own words pass",
        "python/vitruvian/plan.py",
        "for i in active if NOTE_WORDS[i].search(low)]",
        "for i in active if False]",
    ),
    (
        "contradiction: blood pressure may be called fine",
        "python/vitruvian/plan.py",
        '"blood_pressure": re.compile(r"\\bblood pressure\\b[^.;]*" + ALL_CLEAR + BP_REASSURED),',
        '"blood_pressure": re.compile(r"\\bzzz\\b"),',
    ),
    (
        "contradiction: the heart rate may be called fine",
        "python/vitruvian/plan.py",
        '"resting_hr": re.compile(r"\\bheart rate\\b[^.;]*" + ALL_CLEAR),',
        '"resting_hr": re.compile(r"\\bzzz\\b"),',
    ),
    (
        "contradiction: keep losing weight passes",
        "python/vitruvian/plan.py",
        """        r"|\\b(?:keep (?:losing|dropping)|lose more|drop more)\\b[^.;]*\\bweight\\b"\n""",
        "",
    ),
    (
        "contradiction: faster reads one way round only",
        "python/vitruvian/plan.py",
        'rf"|{LOSS_WORD}[^.;]*\\bfaster\\b|\\bfaster\\b[^.;]*{LOSS_WORD}"',
        'rf"|{LOSS_WORD}[^.;]*\\bfaster\\b"',
    ),
    (
        "contradiction: faster reads the weight only",
        "python/vitruvian/plan.py",
        'LOSS_WORD = r"\\b(?:weight|loss|fat|scale)\\b"',
        'LOSS_WORD = r"\\bweight\\b"',
    ),
    (
        "contradiction: a form cue is refused",
        "python/vitruvian/plan.py",
        'low = FORM_CUE.sub(" ", text.lower())',
        "low = text.lower()",
    ),
    (
        "contradiction: is a good reason is refused",
        "python/vitruvian/plan.py",
        'r"\\b(?:is|are|looks?|reads?)\\s+"\n',
        'r"\\b(?:is|are|looks?|reads?)\\s+(?:\\w+\\s+)?"\n',
    ),
    (
        "contradiction: is good news is refused",
        "python/vitruvian/plan.py",
        """    r"(?!\\s+(?:news|for|reasons?)\\b)"\n""",
        "",
    ),
    (
        "contradiction: a long sleep may be cut",
        "python/vitruvian/plan.py",
        "        if long_sleep and CUT_SLEEP.search(low):\n",
        "        if False:\n",
    ),
    (
        "contradiction: sleep may never be cut, flag or not",
        "python/vitruvian/plan.py",
        "        if long_sleep and CUT_SLEEP.search(low):\n",
        "        if CUT_SLEEP.search(low):\n",
    ),
    (
        "contradiction: an HRV target passes",
        "python/vitruvian/plan.py",
        "        if HRV_TARGET.search(low):\n",
        "        if False:\n",
    ),
    # U4 the Checked line claims only what is true
    (
        "checked: the tab claims it over a changed setup",
        "python/vitruvian/views_plan.py",
        "    if changed:\n        checked, not_checked = changed_lines(changed)\n",
        "    if False:\n        checked, not_checked = changed_lines(changed)\n",
    ),
    (
        "checked: plan-check claims it under a stop",
        "python/vitruvian/verbs_coach.py",
        'checked, not_checked, reading = ("", "", "") if stopped else views_plan.checked_for(v, prof, raw)',
        "checked, not_checked, reading = views_plan.checked_for(v, prof, raw)",
    ),
    # 5-review item 13: a failure belongs to the plan.json it read
    (
        "reasons: a rewritten plan.json keeps the old failure",
        "python/vitruvian/verbs_coach.py",
        """    if (store.mtime("plan-check.json") or 0) < (store.mtime("plan.json") or 0):
        return []
""",
        "",
    ),
    # 5-review item 11: the brief's shape
    (
        "brief: the file is sorted, the catalog before the person",
        "python/vitruvian/brief.py",
        "store.write_json(FILE, brief, sort_keys=False)",
        "store.write_json(FILE, brief)",
    ),
    (
        "brief: the whole catalog row",
        "python/vitruvian/brief.py",
        "**{k: e[k] for k in CATALOG_KEYS},",
        "**e,",
    ),
    # B16 the agent's commands carry the units
    (
        "launch: the agent's commands lose the units",
        "python/vitruvian/launch.py",
        'return f"--data {shlex.quote(home)} --units {sysname} "',
        'return f"--data {shlex.quote(home)} "',
    ),
    (
        "launch: Make a plan's prompt says us",
        "python/vitruvian/verbs_coach.py",
        'prompt = plan_prompt(ctx.store.path, ctx.sys, request["last_reasons"], request["request_id"])',
        'prompt = plan_prompt(ctx.store.path, "us", request["last_reasons"], request["request_id"])',
    ),
    (
        "launch: Add's prompt says us",
        "python/vitruvian/verbs_add.py",
        'launch.add_prompt(doc_path, ctx.store.path, ctx.sys, request["request_id"], key)',
        'launch.add_prompt(doc_path, ctx.store.path, "us", request["request_id"], key)',
    ),
    # C1 plan-check compares the brief with the record
    (
        "moved: an edited brief passes",
        "python/vitruvian/brief.py",
        'out = [] if brief_id(saved) == saved.get("brief_id") else ["an edit to the file"]',
        "out = []",
    ),
    (
        "moved: a late stop flag passes",
        "python/vitruvian/brief.py",
        """    if _stop_ids(saved) != _stop_ids(fresh):
        out.append("a stop flag")
""",
        "",
    ),
    (
        "moved: a late kidney result passes",
        "python/vitruvian/brief.py",
        """    if _kidney(saved) != _kidney(fresh):
        out.append("the kidney cap")
""",
        "",
    ),
    (
        "moved: a new priority passes",
        "python/vitruvian/brief.py",
        """    if saved.get("priority") != fresh["priority"]:
        out.append("the priority")
""",
        "",
    ),
    (
        "moved: a changed setup passes",
        "python/vitruvian/brief.py",
        """    if saved.get("training_profile") != fresh["training_profile"]:
        out.append("Your setup")
""",
        "",
    ),
    (
        "moved: the brief is not rewritten",
        "python/vitruvian/verbs_coach.py",
        """    if what:
        brief.keep(ctx.store, fresh)
""",
        "",
    ),
    (
        "moved: a new day is refused",
        "python/vitruvian/brief.py",
        'out = [] if brief_id(saved) == saved.get("brief_id") else ["an edit to the file"]',
        'out = [] if brief_id(saved) == brief_id(fresh) else ["an edit to the file"]',
    ),
    # 5-review item 12: "under" means energy
    (
        "food: any under counts",
        "python/vitruvian/plan.py",
        'UNDER = re.compile(rf"{BELOW}[^.;]*{ENERGY_WORDS}|{ENERGY_WORDS}[^.;]*{BELOW}")',
        "UNDER = re.compile(BELOW)",
    ),
    (
        "food: under after the energy word does not count",
        "python/vitruvian/plan.py",
        'UNDER = re.compile(rf"{BELOW}[^.;]*{ENERGY_WORDS}|{ENERGY_WORDS}[^.;]*{BELOW}")',
        'UNDER = re.compile(rf"{BELOW}[^.;]*{ENERGY_WORDS}")',
    ),
    # decision (b): the waist gate
    (
        "gate: no tape waist still plans",
        "python/vitruvian/verbs_coach.py",
        'if v.body["height_cm"] is None or v.body["gaps"] is None or waist is None:',
        'if v.body["height_cm"] is None or v.body["gaps"] is None:',
    ),
    (
        "gate: a stale waist still plans",
        "python/vitruvian/verbs_coach.py",
        "    if old and not _stopped(v):\n        return CHECK_IN_FIRST\n",
        "    if old and not _stopped(v):\n        return None\n",
    ),
    (
        "gate: the waist's limit is a day short",
        "python/vitruvian/verbs_coach.py",
        'old = retest.is_old(waist["date"], v.today, retest.TAPE_DAYS)',
        'old = retest.is_old(waist["date"], v.today, retest.TAPE_DAYS - 1)',
    ),
    (
        "gate: a stop flag is gated too",
        "python/vitruvian/verbs_coach.py",
        "if old and not _stopped(v):\n        return CHECK_IN_FIRST",
        "if old:\n        return CHECK_IN_FIRST",
    ),
    (
        "gate: No plan yet shows beside the gate",
        "python/vitruvian/views_plan.py",
        "shown = not failed and verbs_coach.waist_gate(v) is None",
        'shown = not failed and v.body["gaps"] is not None',
    ),
    # D122 the profile and plan-check
    (
        "profile: a ZIP is kept",
        "python/vitruvian/profile.py",
        "for pattern in (COORDS, DEGREES, *place, street, ZIP, PO_BOX, NUMBER_LAST, POSTCODE):",
        "for pattern in (COORDS, DEGREES, *place, street, PO_BOX, NUMBER_LAST, POSTCODE):",
    ),
    (
        "profile: a street is kept",
        "python/vitruvian/profile.py",
        "for pattern in (COORDS, DEGREES, *place, street, ZIP, PO_BOX, NUMBER_LAST, POSTCODE):",
        "for pattern in (COORDS, DEGREES, *place, ZIP, PO_BOX, NUMBER_LAST, POSTCODE):",
    ),
    (
        "plan: a limit without a workaround passes",
        "python/vitruvian/plan.py",
        'if hit and not str(ex.get("workaround") or "").strip():',
        "if False:",
    ),
    (
        "plan: an untraced unit number passes",
        "python/vitruvian/unit_trace.py",
        "    return [whole for whole, fam, tokens in found(text) if not all(traced(t, fam, have) for t in tokens)]",
        "    return []",
    ),
    (
        "plan: a date traces a load",
        "python/vitruvian/plan.py",
        'out += number_values(DATE_TEXT.sub(" ", x))',
        "out += number_values(x)",
    ),
    (
        "plan: a stop flag allows a training plan",
        "python/vitruvian/plan.py",
        '    if brief.get("stop_flags"):',
        "    if False:",
    ),
    (
        "plan: more sessions than days pass",
        "python/vitruvian/plan.py",
        "if days is not None and len(sessions) > days:",
        "if False:",
    ),
    (
        "make a plan: enabled while one is being made",
        "python/vitruvian/verbs_coach.py",
        "    if jobs.coaching(store) and not jobs.unchecked(store):",
        "    if False:",
    ),
    # D140 Health Connect
    (
        "health connect: weight read as kg, not grams",
        "python/vitruvian/health_connect.py",
        'col.add_every("weight", when, value / GRAMS_PER_KG, unit, source)',
        'col.add_every("weight", when, value, unit, source)',
    ),
    (
        "health connect: REM is not asleep",
        "python/vitruvian/health_connect.py",
        "ASLEEP_STAGES = (2, 4, 5, 6)",
        "ASLEEP_STAGES = (2, 4, 5)",
    ),
    (
        "health connect: awake counts as asleep",
        "python/vitruvian/health_connect.py",
        "ASLEEP_STAGES = (2, 4, 5, 6)",
        "ASLEEP_STAGES = (1, 2, 4, 5, 6)",
    ),
    (
        "health connect: a session without stages is no night",
        "python/vitruvian/health_connect.py",
        "            asleep_ms = end_ms - start_ms",
        "            asleep_ms = 0",
    ),
    (
        "health connect: the day is UTC's",
        "python/vitruvian/health_connect.py",
        "    return (EPOCH + dt.timedelta(milliseconds=ms)).astimezone(zone)",
        "    return (EPOCH + dt.timedelta(milliseconds=ms)).astimezone(dt.UTC)",
    ),
    (
        "health connect: the export day is kept",
        "python/vitruvian/health_connect.py",
        "    if col.on_export_day(when.date()):",
        "    if False:",
    ),
    (
        "health connect: no SQLite check",
        "python/vitruvian/health_connect.py",
        "                return f.read(len(SQLITE_HEADER)) == SQLITE_HEADER",
        "                return True",
    ),
    (
        "health connect: a database with no Health Connect table imports as empty",
        "python/vitruvian/health_connect.py",
        "        if not present & set(NEEDED):",
        "        if False:",
    ),
    # D197 a kind never recorded may have no table
    (
        "health connect: a missing table refuses the export",
        "python/vitruvian/health_connect.py",
        "        for table in sorted(present & set(NEEDED)):",
        "        for table in sorted(NEEDED):",
    ),
    (
        "health connect: a table lacking a column is read anyway",
        "python/vitruvian/health_connect.py",
        "        if not lacking:",
        "        if True:",
    ),
    (
        "health connect: a changed table's rows go uncounted",
        "python/vitruvian/health_connect.py",
        '        stats.skip(f"no {table}.{lacking[0]}", count)',
        "        return",
    ),
    (
        "import: a skip of many counts once",
        "python/vitruvian/imports.py",
        "            self.skipped += count",
        "            self.skipped += 1",
    ),
    (
        "health connect: keys shared with Apple",
        "python/vitruvian/health_connect.py",
        'PREFIX = "health_connect|"',
        'PREFIX = ""',
    ),
    (
        "health connect: the package over the app name",
        "python/vitruvian/health_connect.py",
        "imports.source_name(name or package)",
        "imports.source_name(package or name)",
    ),
    (
        "health connect: an import beats a check-in",
        "python/vitruvian/record.py",
        '    "health_connect": 1,\n    "whoop": 1,\n}',
        '    "health_connect": 4,\n    "whoop": 1,\n}',
    ),
    (
        "steps: the smallest total wins",
        "python/vitruvian/imports.py",
        "        if day not in best or total > best[day][1]:",
        "        if day not in best or total < best[day][1]:",
    ),
    # D141 no body fat or lean mass from an export
    (
        "import: an export brings scale body fat",
        "python/vitruvian/apple_health.py",
        '    HK + "BodyMass": "weight",\n',
        '    HK + "BodyMass": "weight",\n    HK + "BodyFatPercentage": "body_fat_pct",\n',
    ),
    (
        "import: an export brings scale lean mass",
        "python/vitruvian/apple_health.py",
        '    HK + "BodyMass": "weight",\n',
        '    HK + "BodyMass": "weight",\n    HK + "LeanBodyMass": "lean_mass",\n',
    ),
    # D140 sleep, both importers
    (
        "sleep: in bed never counts",
        "python/vitruvian/imports.py",
        'minutes = night["staged"] if staged else night["session"]',
        'minutes = night["staged"] if staged else 0',
    ),
    (
        "sleep: in bed counts beside the stages",
        "python/vitruvian/imports.py",
        'minutes = night["staged"] if staged else night["session"]',
        'minutes = (night["staged"] or 0) + night["session"]',
    ),
    # D142 the sleep source has stages
    (
        "health connect: a session without stages counts as staged",
        "python/vitruvian/health_connect.py",
        'col.add_sleep(end.date(), apps.get(app, ""), asleep_ms / 60000, staged, night_zone.kept(end))',
        'col.add_sleep(end.date(), apps.get(app, ""), asleep_ms / 60000, True, night_zone.kept(end))',
    ),
    # D143 a night counts on its wake day, as one session
    (
        "sleep: a night dated by its first record",
        "python/vitruvian/imports.py",
        "                end = max(e for _s, e, _k in session)",
        "                end = min(e for _s, e, _k in session)",
    ),
    (
        "sleep: every night one session",
        "python/vitruvian/imports.py",
        "SESSION_GAP = dt.timedelta(hours=2)",
        "SESSION_GAP = dt.timedelta(hours=24)",
    ),
    (
        "sleep: no gap joins a session",
        "python/vitruvian/imports.py",
        "SESSION_GAP = dt.timedelta(hours=2)",
        "SESSION_GAP = dt.timedelta(hours=-1)",
    ),
    (
        "sleep: awake breaks a night",
        "python/vitruvian/apple_health.py",
        '{IN_BED: "in_bed", AWAKE: "awake"}',
        '{IN_BED: "in_bed"}',
    ),
    (
        "sleep: awake counts as asleep",
        "python/vitruvian/apple_health.py",
        '{IN_BED: "in_bed", AWAKE: "awake"}',
        '{IN_BED: "in_bed", AWAKE: "asleep"}',
    ),
    (
        "sleep: in bed counts beside the stages in a session",
        "python/vitruvian/imports.py",
        "for s, e, k in session if k == kind]).total_seconds() / 60",
        'for s, e, k in session if k != "awake"]).total_seconds() / 60',
    ),
    (
        "sleep: a night on the export day is kept",
        "python/vitruvian/imports.py",
        "                if self.on_export_day(end.date()):",
        "                if False:",
    ),
    # D144 a scale's body fat is never used
    (
        "body fat: apple's scale is used",
        "python/vitruvian/bodyfat.py",
        'SCALE_SOURCES = ("apple_health", "health_connect")',
        'SCALE_SOURCES = ("health_connect",)',
    ),
    (
        "body fat: health connect's scale is used",
        "python/vitruvian/bodyfat.py",
        'SCALE_SOURCES = ("apple_health", "health_connect")',
        'SCALE_SOURCES = ("apple_health",)',
    ),
    # D147 timed items stop with seconds left
    (
        "dose: a hold takes reps in reserve",
        "python/vitruvian/dose.py",
        '    if kind == "hold" and "rir" in ex:',
        "    if False:",
    ),
    (
        "dose: a hold needs no seconds left",
        "python/vitruvian/dose.py",
        '    if not _whole(ex.get("left_s"), 1, seconds - 1):',
        "    if False:",
    ),
    (
        "dose: a hold may stop with every second left",
        "python/vitruvian/dose.py",
        '    if not _whole(ex.get("left_s"), 1, seconds - 1):',
        '    if not _whole(ex.get("left_s"), 1, seconds):',
    ),
    (
        "dose: a hold may stop with none left",
        "python/vitruvian/dose.py",
        '    if not _whole(ex.get("left_s"), 1, seconds - 1):',
        '    if not _whole(ex.get("left_s"), 0, seconds - 1):',
    ),
    (
        "dose: a hold's line shows reps in reserve",
        "python/vitruvian/dose.py",
        '        left = f" · {ex[\'left_s\']} s in reserve" if "left_s" in ex else ""',
        "        left = f\" · {ex.get('rir')} reps in reserve\"",
    ),
    (
        "plan: format 7 is still written",
        "python/vitruvian/plan.py",
        "FORMAT = 8\n",
        "FORMAT = 7\n",
    ),
    # D139 the fixed hover (D107's ranked gaps and measured-only body fat are gone)
    (
        "hover: body fat without its source line",
        "python/vitruvian/card.py",
        '"note": bf["note"] if bf else "",',
        '"note": "",',
    ),
    (
        "hover: an unknown waist is blank, not a dash",
        "python/vitruvian/card.py",
        '"you": v.length(waist["you_cm"]) if waist else DASH,',
        '"you": v.length(waist["you_cm"]) if waist else "",',
    ),
    # D107–D108 tape first
    (
        "gaps: an estimate reads as measured",
        "python/vitruvian/card.py",
        'measured = bf["kind"] == "measured"',
        "measured = True",
    ),
    (
        "review: the mapped name always shows",
        "python/vitruvian/views_add.py",
        'if m is None or _same_name(label, m["label"]):',
        "if m is None:",
    ),
    (
        "body: the source is said three times",
        "python/vitruvian/card.py",
        '        bf["note"] = ""\n',
        "        pass\n",
    ),
    # D112 every job waits for its own result
    (
        "waits: an Add never waits",
        "python/vitruvian/jobs.py",
        '    answered = store.mtime("proposal.json")\n'
        "    if answered is None or answered < asked:\n        return True\n",
        "    return False\n",
    ),
    (
        "waits: an old Add waits forever",
        "python/vitruvian/jobs.py",
        "ADD_WAIT_SECONDS = 10 * 60",
        "ADD_WAIT_SECONDS = 10**9",
    ),
    (
        "intake: software words in the note pass",
        "python/vitruvian/proposal.py",
        "    hit = SOFTWARE_WORDS.search(notes)\n",
        "    hit = None\n",
    ),
    (
        "make a plan: a failing draft ends the wait",
        "python/vitruvian/jobs.py",
        '    passed = store.mtime("plan-check.json") if isinstance(check, dict) and check.get("ok") is True else None',
        '    passed = store.mtime("plan-check.json")',
    ),
    # D124 Your setup
    (
        "setup: 50 minutes pass",
        "python/vitruvian/profile.py",
        "MINUTES = (30, 45, 60, 90)",
        "MINUTES = (30, 45, 50, 60, 90)",
    ),
    (
        "setup: a commercial gym starts empty",
        "python/vitruvian/profile.py",
        '"presets": {"gym": list(cat["commercial_gym"]),',
        '"presets": {"gym": [],',
    ),
    (
        "setup: back before upper back",
        "python/vitruvian/profile.py",
        "key=len, reverse=True",
        "key=len",
    ),
    (
        "setup: a limit loses its side",
        "python/vitruvian/profile.py",
        'return said.pop() if len(said) == 1 else ("both" if said else "")',
        'return ""',
    ),
    (
        "make a plan: no setup needed",
        "python/vitruvian/verbs_coach.py",
        "    if profile.load(ctx.store) is None and not _stopped(v):",
        "    if False:",
    ),
    # D158 Gym or Home, the gym's suggestion line
    (
        "setup: a minimal setup stays minimal",
        "python/vitruvian/profile.py",
        '    if isinstance(where, dict) and where.get("kind") in OLD_KINDS:',
        "    if False:",
    ),
    (
        "setup: the brief has no gym name",
        "python/vitruvian/profile.py",
        '    return (where.get("place") or "") if where.get("kind") == "gym" else ""',
        '    return ""',
    ),
    (
        "suggestion: ticked equipment passes",
        "python/vitruvian/plan.py",
        "for g in named if g in have]",
        "for g in named if False]",
    ),
    (
        "suggestion: allowed at home",
        "python/vitruvian/plan.py",
        "    if not gym:\n",
        "    if False:\n",
    ),
    (
        "suggestion: may name nothing",
        "python/vitruvian/plan.py",
        "    if not named:\n",
        "    if False:\n",
    ),
    (
        "suggestion: allowed under a stop flag",
        "python/vitruvian/plan.py",
        '    for key in ("sessions", "progression", "habits", "focus", "suggestion", "accounted"):',
        '    for key in ("sessions", "progression", "habits", "focus", "accounted"):',
    ),
    (
        "setup: a gym's grid never opens",
        "python/vitruvian/profile.py",
        "    return stated or set(equipment) != set(commercial_gym())",
        "    return False",
    ),
    (
        "catalog: a name's short word wins",
        "python/vitruvian/plan_gear.py",
        "key=lambda x: -len(x[0]))",
        "key=lambda x: len(x[0]))",
    ),
    (
        "other: any item passes",
        "python/vitruvian/plan.py",
        "    elif not re.search(",
        "    elif False and not re.search(",
    ),
    (
        "other: no line needed",
        "python/vitruvian/plan.py",
        "    if not own:\n",
        "    if False:\n",
    ),
    (
        "other: catalog exercises may declare",
        "python/vitruvian/plan.py",
        "for k in OTHER_KEYS if k in ex]",
        "for k in OTHER_KEYS if False]",
    ),
    (
        "other: undeclared loads pass",
        "python/vitruvian/plan.py",
        "    if not isinstance(loads, list) or not loads or not all(p in parts for p in loads):",
        "    if not isinstance(loads, list):",
    ),
    (
        "other: the line is dropped",
        "python/vitruvian/profile.py",
        '            item["text"] = text',
        "            pass",
    ),
    # D160 the brief carries the whole index
    (
        "brief: body measures dropped",
        "python/vitruvian/brief.py",
        "        if mid in dictionary.TAPE_SITES or last is None:",
        "        if True:",
    ),
    (
        "since: from the first entry",
        "python/vitruvian/brief.py",
        "a, b = before[-1], rows[-1]",
        "a, b = rows[0], rows[-1]",
    ),
    (
        "since: never a previous plan",
        "python/vitruvian/brief.py",
        '    if not p:\n        return None\n    start = dt.date.fromisoformat(p["start_date"])',
        '    if True:\n        return None\n    start = dt.date.fromisoformat(p["start_date"])',
    ),
    (
        "age: off by one",
        "python/vitruvian/details.py",
        "    return youngest_age(year, today) if year else None",
        "    return youngest_age(year, today) + 1 if year else None",
    ),
    (
        "age: any year passes",
        "python/vitruvian/details.py",
        "not FIRST_BIRTH_YEAR <= x <= today.year:",
        "not FIRST_BIRTH_YEAR <= x:",
    ),
    # D163 Your details
    (
        "details: an older setup's year is not read",
        "python/vitruvian/details.py",
        ' or _year_of(store.read_json("training-profile.json"))',
        "",
    ),
    (
        "details: the older year is not moved on Save",
        "python/vitruvian/verbs_coach.py",
        "    details.migrate(ctx.store, ctx.now)\n",
        "",
    ),
    (
        "details: the same height is a new entry",
        "python/vitruvian/details.py",
        '    if current is not None and abs(current["value"] - res["value"]) < SAME_CM:',
        "    if False:",
    ),
    (
        "details: Make a plan without a year goes on",
        "python/vitruvian/verbs_coach.py",
        "    if details.birth_year(ctx.store) is None and not _stopped(v):",
        "    if False:",
    ),
    (
        "details: onboarding skips the year",
        "python/vitruvian/card.py",
        '        "has_birth_year": details.birth_year(v.store) is not None,',
        '        "has_birth_year": True,',
    ),
    (
        "details: the brief keeps the older year in the setup",
        "python/vitruvian/profile.py",
        'if k not in ("saved_at", *OLD_KEYS)}',
        'if k not in ("saved_at",)}',
    ),
    ("brief: fitness dropped", "python/vitruvian/brief.py", "for r in views_add.fitness_rows(v)", "for r in []"),
    # D125 waist-first priority
    (
        "priority: never waist",
        "python/vitruvian/brief.py",
        '> PRIORITY_ERRORS * dictionary.allowable_cm("waist"):',
        "> 1000:",
    ),
    ("priority: tape noise counts (D129)", "python/vitruvian/brief.py", "PRIORITY_ERRORS = 2", "PRIORITY_ERRORS = 1"),
    (
        "priority: focus need not start with waist",
        "python/vitruvian/plan.py",
        'if not focus or focus[0] != "waist":',
        "if False:",
    ),
    (
        "priority: food need not eat under",
        "python/vitruvian/plan.py",
        'if first == "waist" and not UNDER.search(low):',
        "if False:",
    ),
    (
        "priority: no recomposition framing",
        "python/vitruvian/plan.py",
        'if first == "waist" and not (LOSE_FAT.search(low) and "muscle" in low):',
        "if False:",
    ),
    (
        "priority: build words pass",
        "python/vitruvian/plan.py",
        '        reasons += plan_words.build_talk(plan) + plan_index.check_waist_numbers(plan.get("summary"), brief)\n',
        "        pass\n",
    ),
    # D126 the exercise catalog
    (
        "catalog: equipment the setup lacks passes",
        "python/vitruvian/plan.py",
        'for g in entry["equipment"] if g not in have',
        'for g in entry["equipment"] if False',
    ),
    ("catalog: a name may add equipment", "python/vitruvian/plan.py", "for g in named_equipment(name)", "for g in []"),
    (
        "catalog: the brief lists every exercise",
        "python/vitruvian/brief.py",
        'if set(e["equipment"]) <= have:',
        "if True:",
    ),
    # D131 sites over ideal
    (
        "over: isolation on an over-ideal site passes",
        "python/vitruvian/plan.py",
        '    if entry.get("isolation") and entry.get("targets") in over:',
        "    if False:",
    ),
    ("over: one allowable error is over", "python/vitruvian/brief.py", "OVER_ERRORS = 2", "OVER_ERRORS = 1"),
    (
        "over: an over-ideal focus reads as not under",
        "python/vitruvian/plan.py",
        "for f in rest if f in over]",
        "for f in rest if False]",
    ),
    (
        "over: the brief never marks isolation",
        "python/vitruvian/brief.py",
        '"isolates_over_ideal": bool(e["isolation"] and e["targets"] in over),',
        '"isolates_over_ideal": False,',
    ),
    # D137 specific plans
    ("dose: 3 s a rep", "python/vitruvian/dose.py", "SECONDS_PER_REP = 4", "SECONDS_PER_REP = 3"),
    ("dose: no warm-up", "python/vitruvian/dose.py", "WARM_UP_MIN = 5", "WARM_UP_MIN = 0"),
    (
        "dose: a session may run long",
        "python/vitruvian/plan.py",
        "if total is None or limit is None or total + tied <= limit:",
        "if True:",
    ),
    ("dose: rest is optional", "python/vitruvian/dose.py", '("rest_s", 0, 600), ', ""),
    (
        "dose: cardio needs no effort",
        "python/vitruvian/dose.py",
        "    if effort not in EFFORTS:\n",
        "    if False:\n",
    ),
    ("dose: a range counts its bottom", "python/vitruvian/dose.py", "return reps[1] if", "return reps[0] if"),
    # D132, D138 any document, typed notes
    (
        "add: an empty proposal is not nothing found",
        "python/vitruvian/views_add.py",
        '"empty": checked.ok and not rows,',
        '"empty": False,',
    ),
    (
        "add: a typed note loses its date",
        "python/vitruvian/verbs_add.py",
        'stamped = f"Typed by the user in Vitruvian on {ctx.today.isoformat()}:\\n{text}\\n"',
        'stamped = f"{text}\\n"',
    ),
    # D135 definitions
    (
        "reference: the ideal is not at your height",
        "python/vitruvian/reference.py",
        'at = v.length(idl["sites"][mid]) if height is not None else None',
        "at = None",
    ),
    # D150 readable entries
    (
        "reference: the ratio keeps every decimal",
        "python/vitruvian/reference.py",
        'return at, f"{ratio:.3f} × height"',
        'return at, f"{ratio:g} × height"',
    ),
    (
        "reference: the formula comes before the number",
        "python/vitruvian/reference.py",
        'return f"{at} at your height ({how})"',
        'return f"{how}: {at} at your height"',
    ),
    (
        "reference: the units ignore your system",
        "python/vitruvian/reference.py",
        '    shown.sort(key=lambda u: 0 if mine in (_unit_key(p) for p in u.split(" or ")) else 1)\n',
        "",
    ),
    (
        "reference: every spelling is shown",
        "python/vitruvian/reference.py",
        'shown = list(base.get("units", []))',
        'shown = list(m["accept_units"])',
    ),
    # D155 no chooser; saved choices migrate away
    (
        "fitness: a check-in keeps the old choices",
        "python/vitruvian/cli.py",
        "    ctx.store.append_index(new, held=True)\n    prefs.forget_test_choices(ctx.store)\n    saved = ",
        "    ctx.store.append_index(new, held=True)\n    saved = ",
    ),
    (
        "fitness: a weigh-in keeps the old choices",
        "python/vitruvian/cli.py",
        '"quick", ctx.now))\n    prefs.forget_test_choices(ctx.store)\n',
        '"quick", ctx.now))\n',
    ),
    (
        "fitness: the migration drops everything",
        "python/vitruvian/prefs.py",
        "    kept = {k: v for k, v in d.items() if k not in GONE}",
        "    kept = {}",
    ),
    (
        "fitness: the fitness rows say you",
        "python/vitruvian/views_add.py",
        '"latest": units.value_text(mid, last["value"], v.sys) if last else DASH,',
        '"you": units.value_text(mid, last["value"], v.sys) if last else DASH,',
    ),
    (
        "fitness: the next date loses its word",
        "python/vitruvian/card.py",
        '        return "Due " + v.date(due["next"])',
        '        return v.date(due["next"])',
    ),
    (
        "fitness: the last tests are the oldest",
        "python/vitruvian/checkin.py",
        '"last": max(days).isoformat()',
        '"last": min(days).isoformat()',
    ),
    (
        "fitness: a due test is not said",
        "python/vitruvian/card.py",
        '    if not due["due"]:\n        return "Due "',
        '    if True:\n        return "Due "',
    ),
    # D153 two glucose metrics
    (
        "glucose: non-fasting in the name reads as fasting",
        "python/vitruvian/proposal.py",
        "if FASTING_NAME.search(label) and not NOT_FASTING_NAME.search(label):",
        "if FASTING_NAME.search(label):",
    ),
    (
        "glucose: the fasting field is ignored",
        "python/vitruvian/proposal.py",
        "if isinstance(field, str) and field.strip().lower() in FASTING_YES:",
        "if False:",
    ),
    (
        "glucose: a no in the fasting field reads as yes",
        "python/vitruvian/proposal.py",
        'FASTING_YES = {"y", "yes", "fasting", "fasted", "f", "true"}',
        'FASTING_YES = {"y", "yes", "fasting", "fasted", "f", "true", "n"}',
    ),
    (
        "glucose: a plain glucose is stored as fasting",
        "python/vitruvian/proposal.py",
        "    if metric in GLUCOSE and not fasting_evidence(raw):\n",
        "    if False:\n",
    ),
    (
        "glucose: fpg is not fasting",
        "python/vitruvian/proposal.py",
        'FASTING_NAME = re.compile(r"\\bfasting\\b|\\bfpg\\b", re.IGNORECASE)',
        'FASTING_NAME = re.compile(r"\\bfasting\\b", re.IGNORECASE)',
    ),
    (
        "add: the user's metric fix is overruled",
        "python/vitruvian/proposal.py",
        '        metric = fix.get("metric", metric)\n',
        "",
    ),
    (
        "glucose: the review hides which glucose",
        "python/vitruvian/views_add.py",
        '    if r["metric"] in proposal.GLUCOSE:\n        name = ',
        "    if False:\n        name = ",
    ),
    (
        "glucose: the fasting field is not kept",
        "python/vitruvian/proposal.py",
        '        e["orig"]["fasting"] = fasting_kept(r["fasting_as_written"])',
        "        pass",
    ),
    # D163 the 17-lab dictionary
    (
        "labs: a value under a removed metric shows",
        "python/vitruvian/record.py",
        '            if dictionary.get(e.get("metric")) is None:',
        '            if e.get("metric") is None:',
    ),
    (
        "labs: Definitions drops a lab's citations",
        "python/vitruvian/reference.py",
        '"evidence": "\\n".join(citation_text(c) for c in own["citations"]),',
        '"evidence": citation_text(own["citations"][0]),',
    ),
    (
        "labs: Definitions shows no role",
        "python/vitruvian/reference.py",
        '        "role": ROLE_TEXT[own["role"]] if "role" in own else "",',
        '        "role": "",',
    ),
    (
        "labs: the brief drops a lab's note",
        "python/vitruvian/brief.py",
        '                "note": "" if _gate_in_range(evidence[r["id"]], entry) else evidence[r["id"]]["note"],\n',
        "",
    ),
    # D163 the kidney rule
    ("kidney: the cap starts at 59", "python/vitruvian/brief.py", "KIDNEY_EGFR_BELOW = 60", "KIDNEY_EGFR_BELOW = 59"),
    ("kidney: 1.0 g/kg", "python/vitruvian/brief.py", "KIDNEY_G_PER_KG = 0.8", "KIDNEY_G_PER_KG = 1.0"),
    (
        "kidney: under 60 means 60 too",
        "python/vitruvian/brief.py",
        "    return value < KIDNEY_EGFR_BELOW\n",
        "    return value <= KIDNEY_EGFR_BELOW\n",
    ),
    (
        "kidney: cystatin C does not win its day",
        "python/vitruvian/views_add.py",
        "        same_day = [e for e in same_day if is_cystatin(e)] or same_day\n",
        "        pass\n",
    ),
    (
        "kidney: the latest is by entry, not by date",
        "python/vitruvian/views_add.py",
        "    return same_day[-1]",
        "    return rows[-1]",
    ),
    (
        "kidney: plan-check lets more protein through",
        "python/vitruvian/plan.py",
        "    over = [n for n in _grams(text, GRAMS) if n > high]",
        "    over = []",
    ),
    (
        "kidney: grams per kg pass",
        "python/vitruvian/plan.py",
        '    over += [n for n in _grams(text, G_PER_KG) if n > KIDNEY_G_PER_KG and protein.get("kidney")]\n',
        "",
    ),
    (
        "kidney: the Plan tab loses the line",
        "python/vitruvian/views_plan.py",
        '        "protein_note": brief.KIDNEY_LINE if brief.kidney_limited(v.record) else "",',
        '        "protein_note": "",',
    ),
    (
        "gym line: removed items are not said",
        "python/vitruvian/profile.py",
        '        text += " without " + ", ".join(removed)',
        "        pass",
    ),
    (
        "gym line: the whole list again",
        "python/vitruvian/profile.py",
        "    added = _gear(profile, sysname, owned - standard)",
        "    added = _gear(profile, sysname)",
    ),
    (
        "brief: a lab's date as shown",
        "python/vitruvian/brief.py",
        '                "date": _iso_day(entry),',
        '                "date": r["date"],',
    ),
    (
        "brief: a lab's unit as the window spells it",
        "python/vitruvian/brief.py",
        """return f"{views_add.as_written(entry, shown)} {shown.get('unit') or entry['unit']}".strip()""",
        """return units.with_unit(views_add.as_written(entry, shown), str(shown.get("unit") or entry["unit"]))""",
    ),
    (
        "brief: a lab's range as the window spells it",
        "python/vitruvian/brief.py",
        '        return units.lab_range(entry["metric"], entry.get("lab_range"))\n',
        '        return units.range_text(entry.get("lab_range"))\n',
    ),
    # D164 the daily ideals
    ("daily: resting heart rate at most 61", DICT, ("resting_hr", "daily_ideal", "value"), 61),
    ("daily: systolic below 121", DICT, ("bp_systolic", "daily_ideal", "value"), 121),
    ("daily: diastolic below 81", DICT, ("bp_diastolic", "daily_ideal", "value"), 81),
    ("daily: sleep from 6.9 h", DICT, ("sleep_total", "daily_ideal", "low"), 414),
    ("daily: sleep to 9 h inclusive", DICT, ("sleep_total", "daily_ideal", "high"), 541),
    ("daily: steps from 7,999", DICT, ("steps", "daily_ideal", "value"), 7999),
    ("daily: the doctor line at 31 bpm", DICT, ("resting_hr", "daily_ideal", "doctor_at_or_below"), 31),
    ("daily: long sleep from 8.9 h", DICT, ("sleep_total", "daily_ideal", "soft_at_or_above"), 534),
    (
        "daily: at most is below",
        "python/vitruvian/daily.py",
        '        return v <= r["value"]',
        '        return v < r["value"]',
    ),
    (
        "daily: below is at most",
        "python/vitruvian/daily.py",
        '        return v < r["value"]\n    if d == "at_least"',
        '        return v <= r["value"]\n    if d == "at_least"',
    ),
    (
        "daily: judged on the latest day",
        "python/vitruvian/daily.py",
        "    rows = [e for e in record.of(mid) if _in_window(e, today)]",
        "    rows = record.of(mid)[-1:]",
    ),
    (
        "daily: HRV gets met",
        "python/vitruvian/daily.py",
        '    if mean is None or r is None or r["direction"] == "own_trend":\n        return None',
        "    if mean is None or r is None:\n        return None\n"
        '    if r["direction"] == "own_trend":\n        return True',
    ),
    (
        "daily: HRV mixes devices",
        "python/vitruvian/daily.py",
        "        rows = [e for e in rows if origin(e) == origin(latest)]",
        "        pass",
    ),
    (
        "daily: the BP row needs one number only",
        "python/vitruvian/views_add.py",
        '(js["met"] and jd["met"])',
        '(js["met"] or jd["met"])',
    ),
    (
        "daily: the brief drops met",
        "python/vitruvian/brief.py",
        '                "met": j["met"],',
        '                "met": None,',
    ),
    (
        "daily: the doctor line is hidden",
        "python/vitruvian/views_add.py",
        "    return [line] if line else []\n\n\ndef _first_day",
        "    return []\n\n\ndef _first_day",
    ),
    (
        "daily: plan-check lets steps through",
        "python/vitruvian/unit_trace.py",
        '    ("steps", "step"),\n',
        "",
    ),
    # D165 unit-aware tracing and the Health layout
    (
        "units: any family traces",
        "python/vitruvian/unit_trace.py",
        "    return any(abs(round_half_up(a, decimals) - value) < 1e-9 for a in have.get(family, ()))",
        "    return any(abs(round_half_up(a, decimals) - value) < 1e-9 for vs in have.values() for a in vs)",
    ),
    (
        "units: a unit's spellings are apart",
        "python/vitruvian/unit_trace.py",
        "            out[_key(spelling)] = fam[0]",
        "            out[_key(spelling)] = _key(spelling)",
    ),
    (
        "units: lab units are unknown",
        "python/vitruvian/unit_trace.py",
        '    lab_units = {u for m in dictionary.metrics() if m["group"] == "labs" for u in m["accept_units"]}\n',
        "    lab_units = set()\n",
    ),
    (
        "units: a setup's weights have no unit",
        "python/vitruvian/unit_trace.py",
        'KEY_UNITS = {"weights_lb": "lb", "range_lb": "lb", "minutes_per_session": "min"}',
        "KEY_UNITS = {}",
    ),
    (
        "units: a range's second end is not traced",
        "python/vitruvian/unit_trace.py",
        "if not all(traced(t, fam, have) for t in tokens)]",
        "if not traced(tokens[0], fam, have)]",
    ),
    (
        "units: steps carry no unit in the brief",
        "python/vitruvian/brief.py",
        '    unit = (daily.rule(mid) or {}).get("brief_unit")',
        "    unit = None",
    ),
    (
        "health: HRV's cell keeps the trend words",
        "python/vitruvian/views_add.py",
        '                "ideal": j["ideal"],',
        '                "ideal": j["ideal"] + (f" ({j[\'trend\']})" if j["trend"] else ""),',
    ),
    # D466 a print under a policy that restores the last session
    (
        "print: the profile restores the last session",
        "python/vitruvian/verbs_export.py",
        """PROFILE_SETTINGS = '{"session":{"restore_on_startup":5}}\'""",
        """PROFILE_SETTINGS = '{"session":{"restore_on_startup":1}}\'""",
    ),
    (
        "print: the first pass has no profile setting",
        "python/vitruvian/verbs_export.py",
        '    argv = [found, *BROWSER_FLAGS, profile_flag(work), *MEASURE_FLAGS, "file://" + path]',
        '    argv = [found, *BROWSER_FLAGS, "--user-data-dir=" + work, *MEASURE_FLAGS, "file://" + path]',
    ),
    (
        "print: the profile's setting is written over the browser's own",
        "python/vitruvian/verbs_export.py",
        "    if not os.path.exists(settings):\n        os.makedirs(os.path.dirname(settings), exist_ok=True)\n",
        "    if True:\n        os.makedirs(os.path.dirname(settings), exist_ok=True)\n",
    ),
    # round 56, item 21: the print's scratch folder, the record as a page, goes on every way out (D472)
    (
        "scratch: a process still in the folder is left to write there",
        "python/vitruvian/verbs_export.py",
        "    runs.end(runs.in_folder(work))\n",
        "",
    ),
    (
        "scratch: a crash handler's TMPDIR is not read",
        "python/vitruvian/runs.py",
        '        if mark + b"/" in line or mark in line.split(b"\\0") or tmpdir in _environment(name):\n',
        '        if mark + b"/" in line or mark in line.split(b"\\0"):\n',
    ),
    (
        "scratch: a browser's command line is not read",
        "python/vitruvian/runs.py",
        '        if mark + b"/" in line or mark in line.split(b"\\0") or tmpdir in _environment(name):\n',
        "        if tmpdir in _environment(name):\n",
    ),
    (
        "scratch: told to end, the engine leaves the page",
        "python/vitruvian/verbs_export.py",
        "        before = _on_end(dict.fromkeys(ENDING, _ended))\n",
        "        before = {}\n",
    ),
    (
        "scratch: a hangup is no end",
        "python/vitruvian/verbs_export.py",
        "ENDING = (signal.SIGTERM, signal.SIGHUP, signal.SIGINT)",
        "ENDING = (signal.SIGTERM, signal.SIGINT)",
    ),
    (
        "scratch: a signal the engine ignores ends the print",
        "python/vitruvian/verbs_export.py",
        "        if signal.getsignal(sig) != signal.SIG_IGN:\n",
        "        if True:\n",
    ),
    (
        "scratch: told to end, the engine prints on",
        "python/vitruvian/verbs_export.py",
        "    if ended is not None:\n        _end_as_told(ended)\n",
        "",
    ),
    ("scratch: the folder names no run", "python/vitruvian/verbs_export.py", "        _own(work)\n", ""),
    (
        "scratch: a run that has ended still owns its folder",
        "python/vitruvian/verbs_export.py",
        "    return str(runs.started(pid)) != start\n",
        "    return False\n",
    ),
    (
        "scratch: a later run given the same number owns the folder",
        "python/vitruvian/verbs_export.py",
        "    return str(runs.started(pid)) != start\n",
        "    return runs.started(pid) is None\n",
    ),
    (
        "scratch: a running print's folder goes by its age",
        "python/vitruvian/verbs_export.py",
        "    if ended is not None:\n        return ended\n",
        "",
    ),
    (
        "scratch: delete everything waits for a running print",
        "python/vitruvian/verbs_export.py",
        "    if older_than <= 0:\n        return True\n",
        "",
    ),
    (
        "scratch: only the next print sweeps",
        "python/vitruvian/cli.py",
        "    verbs_export.sweep_every_base()\n    try:\n",
        "    try:\n",
    ),
    (
        "runs: a run ended and not yet reaped still runs",
        "python/vitruvian/runs.py",
        '        return None if fields[0] in ("Z", "X") else int(fields[19])\n',
        "        return int(fields[19])\n",
    ),
    # D182 Save plan as PDF
    (
        "plan pdf: no plan prints anyway",
        "python/vitruvian/verbs_export.py",
        "    if accepted is None:\n        return None\n",
        "",
    ),
    (
        "plan pdf: a verb takes arguments",
        "python/vitruvian/verbs_export.py",
        '    if args:\n        return cli.refuse("usage: plan-pdf")\n',
        "",
    ),
    (
        "plan pdf: the file takes the record's name",
        "python/vitruvian/verbs_export.py",
        "        plan_export.TITLE,\n        lambda print_line: plan_export.page(doc, print_line),\n",
        "        export.TITLE,\n        lambda print_line: plan_export.page(doc, print_line),\n",
    ),
    (
        "plan pdf: the fallback has no print line",
        "python/vitruvian/verbs_export.py",
        "        lambda print_line: plan_export.page(doc, print_line),\n",
        "        lambda print_line: plan_export.page(doc),\n",
    ),
    (
        "plan pdf: the link shows with no plan",
        "python/vitruvian/views_plan.py",
        '        "pdf_link": "",\n',
        '        "pdf_link": PDF_LINK,\n',
    ),
    (
        "plan pdf: a plan has no link",
        "python/vitruvian/views_plan.py",
        '        "read_yourself": reading,\n        "pdf_link": PDF_LINK,\n',
        '        "read_yourself": reading,\n        "pdf_link": "",\n',
    ),
    (
        "plan pdf: a stop never prints",
        "python/vitruvian/plan_export.py",
        'lines = [painted["stop"]] if painted["stop"] else []',
        "lines = []",
    ),
    (
        "plan pdf: a doctor line never prints",
        "python/vitruvian/plan_export.py",
        '    lines += painted["health_notes"]\n',
        "",
    ),
    (
        "plan pdf: a stop plan's line is lost",
        "python/vitruvian/plan_export.py",
        'return lines + ([plan.DOCTOR] if painted["summary"] == plan.DOCTOR else [])',
        "return lines",
    ),
    (
        "plan pdf: claims a check the tab doesn't",
        "python/vitruvian/plan_export.py",
        """"checked": painted["checked"],""",
        """"checked": "Checked by Vitruvian",""",
    ),
    (
        "plan pdf: the title has no date",
        "python/vitruvian/plan_export.py",
        """"date": day,""",
        """"date": "",""",
    ),
    (
        "plan pdf: the check never closes the plan",
        "python/vitruvian/plan_export.py",
        '    lines += [("checked", doc["checked"])] if doc["checked"] else []\n',
        "",
    ),
    (
        "plan pdf: a page number",
        "python/vitruvian/plan_export.py",
        "{page_height(content):g}pt; {margins} }}",
        "{page_height(content):g}pt; {margins} @bottom-right {{ content: counter(page); }} }}",
    ),
    (
        "plan pdf: the footer's margin",
        "python/vitruvian/plan_export.py",
        "TOP_PT, SIDE_PT, BOTTOM_PT = 24, 22.5, 25.5",
        "TOP_PT, SIDE_PT, BOTTOM_PT = 24, 22.5, 40",
    ),
    (
        "plan pdf: no focus",
        "python/vitruvian/plan_export.py",
        """    focus = [f'<div class="focus"><h2>Focus</h2><p>{e(doc["focus"])}</p></div>'] if doc["focus"] else []""",
        "    focus = []",
    ),
    (
        "plan pdf: no progression",
        "python/vitruvian/plan_export.py",
        """    out = _part("Progression", *_progression(doc["progression"])) if doc["progression"] else []""",
        "    out = []",
    ),
    ("plan pdf: no habits", "python/vitruvian/plan_export.py", '    if doc["habits"]:', "    if False:"),
    (
        "plan pdf: no food",
        "python/vitruvian/plan_export.py",
        '_part("Food", f"<p>{e(doc[\'food\'])}</p>")',
        '_part("Food")',
    ),
    (
        "plan pdf: no kidney line",
        "python/vitruvian/plan_export.py",
        '("not_checked", "read_yourself", "protein_note")',
        '("not_checked", "read_yourself")',
    ),
    (
        "plan pdf: a dose never prints",
        "python/vitruvian/plan_export.py",
        '    if ex["prescription"]:',
        "    if False:",
    ),
    (
        "plan pdf: a workaround is lost",
        "python/vitruvian/plan_export.py",
        """for t in (ex["workaround"], ex["bad_weather"]) if t]""",
        """for t in (ex["bad_weather"],) if t]""",
    ),
    (
        "plan pdf: the outdoor alternative is lost",
        "python/vitruvian/plan_export.py",
        """for t in (ex["workaround"], ex["bad_weather"]) if t]""",
        """for t in (ex["workaround"],) if t]""",
    ),
    (
        "plan pdf: the equipment prints under each exercise",
        "python/vitruvian/plan_export.py",
        """for t in (ex["workaround"], ex["bad_weather"]) if t]""",
        """for t in (ex["gear"], ex["workaround"], ex["bad_weather"]) if t]""",
    ),
    (
        "plan pdf: a plan's text reads as markup",
        "python/vitruvian/plan_export.py",
        "f\"<p>{e(doc['food'])}</p>\"",
        "f\"<p>{doc['food']}</p>\"",
    ),
    (
        "plan pdf: a Letter page",
        "python/vitruvian/plan_export.py",
        "@page {{ size: {WIDTH_PT}pt {page_height(content):g}pt;",
        "@page {{ size: Letter;",
    ),
    (
        "plan pdf: an exercise splits across pages",
        "python/vitruvian/plan_export.py",
        "  padding: 8px 0; position: relative; break-inside: avoid; }}",
        "  padding: 8px 0; position: relative; }}",
    ),
    (
        "plan pdf: a heading is left at a page's end",
        "python/vitruvian/plan_export.py",
        "margin: 0 0 7px; break-after: avoid; }}",
        "margin: 0 0 7px; }}",
    ),
    # D188 the plan PDF, cleaner
    (
        "plan pdf: the mark in the ink",
        "python/vitruvian/plan_export.py",
        "pdf_type.mark(pdf_type.ACCENT, MARK_PX)",
        "pdf_type.mark(pdf_type.INK, MARK_PX)",
    ),
    (
        "plan pdf: the mark's box isn't whole pixels",
        "python/vitruvian/plan_export.py",
        "MARK_PX = 11\n",
        "MARK_PX = 10.5\n",
    ),
    (
        "plan pdf: the mark stretches to its box",
        "python/vitruvian/pdf_type.py",
        'preserveAspectRatio="xMinYMax meet" ',
        "",
    ),
    (
        "plan pdf: a day loses its minutes",
        "python/vitruvian/verbs_export.py",
        'minutes = views_plan.day_minutes(accepted) if painted["sessions"] else []',
        'minutes = [None] * len(painted["sessions"])',
    ),
    (
        "plan pdf: an untimed day says None",
        "python/vitruvian/plan_export.py",
        '"time": f"about {m} min" if m is not None else ""',
        '"time": f"about {m} min"',
    ),
    (
        "plan pdf: a day's label drops its minutes",
        "python/vitruvian/plan_export.py",
        """</span>' if session["time"] else ""\n""",
        """</span>' if False else ""\n""",
    ),
    (
        "plan pdf: a habit's paragraphs run together",
        "python/vitruvian/plan_export.py",
        "div.part > p + p {{ margin-top: 5px; }}\n",
        "",
    ),
    (
        "plan pdf: a kind loses its column",
        "python/vitruvian/plan_rows.py",
        "        if label:\n",
        "        if False:\n",
    ),
    (
        "plan pdf: a kind keeps its colon",
        "python/vitruvian/plan_rows.py",
        '"kind": label[:-1],',
        '"kind": label,',
    ),
    (
        "plan pdf: a kindless line in the kinds' column",
        "python/vitruvian/plan_export.py",
        "div.kinds p.whole {{ grid-column: 1 / 3; }}\n",
        "",
    ),
    (
        "plan pdf: no rule opens the closing block",
        "python/vitruvian/plan_export.py",
        "section.block.closing::before {{ {OPENING} }}\n",
        "",
    ),
    (
        "plan pdf: no rule between the closing sections",
        "python/vitruvian/plan_export.py",
        "div.part + div.part::before {{ {BETWEEN} }}\n",
        "",
    ),
    (
        "plan pdf: the kidney line in the ink",
        "python/vitruvian/plan_export.py",
        "section.vitruvian p {{ font-size: 11px; line-height: 16px; color: {pdf_type.ACCENT}; }}",
        "section.vitruvian p {{ font-size: 11px; line-height: 16px; }}",
    ),
    (
        "plan pdf: the doctor lines without their tint",
        "python/vitruvian/plan_export.py",
        "section.block.vitruvian {{ margin-top: 16px; padding: 2px 0 2px 12px; {OWN_EDGE} }}",
        "section.block.vitruvian {{ margin-top: 16px; padding: 2px 0 2px 12px; }}",
    ),
    (
        "bar: a review never lights the bar",
        "python/vitruvian/card.py",
        '    attention = bool(extra.get("review_count")) or checkin.due(v.record, v.today)["due"] or bool(stops(v))\n',
        '    attention = checkin.due(v.record, v.today)["due"] or bool(stops(v))\n',
    ),
    (
        "bar: a check-in due never lights the bar",
        "python/vitruvian/card.py",
        '    attention = bool(extra.get("review_count")) or checkin.due(v.record, v.today)["due"] or bool(stops(v))\n',
        '    attention = bool(extra.get("review_count")) or bool(stops(v))\n',
    ),
    (
        "bar: it spins under its attention color",
        "python/vitruvian/card.py",
        '"spinning": not attention and bool(extra.get("running"))',
        '"spinning": bool(extra.get("running"))',
    ),
    (
        "bar: a new record's bar lights up",
        "python/vitruvian/card.py",
        '        return {"attention": False, "spinning": False}, ""\n',
        '        return {"attention": True, "spinning": False}, ""\n',
    ),
    (
        "plan pdf: a page a phone tall whatever the measure",
        "python/vitruvian/plan_export.py",
        "    if content is None:\n        return HEIGHT_PT\n",
        "    if True:\n        return HEIGHT_PT\n",
    ),
    (
        "plan pdf: the page a part pixel short",
        "python/vitruvian/plan_export.py",
        "TOP_PT + math.ceil(content) * pdf_type.PX + BOTTOM_PT",
        "TOP_PT + math.floor(content) * pdf_type.PX + BOTTOM_PT",
    ),
    (
        "plan pdf: the page without its margins",
        "python/vitruvian/plan_export.py",
        "min(TOP_PT + math.ceil(content) * pdf_type.PX + BOTTOM_PT, TALLEST_PT)",
        "min(math.ceil(content) * pdf_type.PX, TALLEST_PT)",
    ),
    (
        "plan pdf: a page taller than a viewer shows",
        "python/vitruvian/plan_export.py",
        "TALLEST_PT = 14000\n",
        "TALLEST_PT = 14400 * 2\n",
    ),
    (
        "plan pdf: the measure never sizes the page",
        "python/vitruvian/plan_export.py",
        "{WIDTH_PT}pt {page_height(content):g}pt;",
        "{WIDTH_PT}pt {page_height(None):g}pt;",
    ),
    (
        "plan pdf: a day numbered from zero",
        "python/vitruvian/plan_export.py",
        '    for number, ex in enumerate(session["exercises"], 1):\n',
        '    for number, ex in enumerate(session["exercises"]):\n',
    ),
    (
        "plan pdf: the measure reads nothing",
        "python/vitruvian/pdf_pages.py",
        "    return height or None\n",
        "    return None\n",
    ),
    (
        "plan pdf: a measure of nothing sizes a page",
        "python/vitruvian/pdf_pages.py",
        "    return height or None\n",
        "    return height\n",
    ),
    (
        "plan pdf: the measure reads the window, not the plan",
        "python/vitruvian/pdf_pages.py",
        "document.body.getBoundingClientRect().height",
        "window.innerHeight",
    ),
    (
        "plan pdf: the measure is skipped",
        "python/vitruvian/verbs_export.py",
        "            text = paged(_measure(found, work, text, env))\n",
        "            text = paged(None)\n",
    ),
    (
        "plan pdf: the measure page has no measure",
        "python/vitruvian/verbs_export.py",
        'f.write(page.replace("</body>", pdf_pages.MEASURE + "</body>", 1))',
        "f.write(page)",
    ),
    (
        "plan pdf: the measure uses the faces the style sheet loads",
        "python/vitruvian/pdf_pages.py",
        "      document.fonts.add(face);\n",
        "",
    ),
    (
        "plan pdf: the measure reports with a face still loading",
        "python/vitruvian/pdf_pages.py",
        'faces.some(function (face) { return face.status !== "loaded"; })) return;',
        "false) return;",
    ),
    (
        "plan pdf: the measure sees the system's fonts",
        "python/vitruvian/verbs_export.py",
        "paged(_measure(found, work, text, env))",
        "paged(_measure(found, work, text, dict(os.environ)))",
    ),
    (
        "plan pdf: a fifth size of type",
        "python/vitruvian/plan_export.py",
        "p.note {{ color: {pdf_type.SOFT}; font-size: 10px;",
        "p.note {{ color: {pdf_type.SOFT}; font-size: 9.5px;",
    ),
    (
        "plan pdf: a line off the pixel grid",
        "python/vitruvian/plan_export.py",
        "body {{ font-size: 11px; line-height: 16px;",
        "body {{ font-size: 11px; line-height: 1.45;",
    ),
    (
        "plan pdf: a day's minutes split across lines",
        "python/vitruvian/plan_export.py",
        "color: {pdf_type.SOFT}; white-space: nowrap; }}",
        "color: {pdf_type.SOFT}; }}",
    ),
    (
        "plan pdf: the doctor lines come first",
        "python/vitruvian/plan_export.py",
        '    lines = [("", line) for line in doc["doctor"]]\n    lines += [("checked", doc["checked"])] if doc["che'
        'cked"] else []\n',
        '    lines = [("checked", doc["checked"])] if doc["checked"] else []\n    lines += [("", line) for line in '
        'doc["doctor"]]\n',
    ),
    (
        "gear: an item the setup lacks is offered",
        "python/vitruvian/views_plan.py",
        'keys = [k for k in entry["equipment"] if k in owned and k not in profile.always_keys()]',
        'keys = [k for k in entry["equipment"] if k not in profile.always_keys()]',
    ),
    (
        "gear: bodyweight is offered",
        "python/vitruvian/views_plan.py",
        'keys = [k for k in entry["equipment"] if k in owned and k not in profile.always_keys()]',
        'keys = [k for k in entry["equipment"] if k in owned]',
    ),
    (
        "gear: two items never ask",
        "python/vitruvian/views_plan.py",
        '"gear_ask": GEAR_ASK if len(choices) > 1 else "",',
        '"gear_ask": "",',
    ),
    (
        "gear: a gym says don't have this",
        "python/vitruvian/views_plan.py",
        'GEAR_LINK = {"gym": "Not at my gym", "home": "Don\'t have this"}',
        'GEAR_LINK = {"gym": "Don\'t have this", "home": "Don\'t have this"}',
    ),
    (
        "gear: removing one takes them all",
        "python/vitruvian/profile.py",
        '    equipment = {k: x for k, x in (profile.get("equipment") or {}).items() if k != key}',
        "    equipment = {}",
    ),
    (
        "setup: never changed",
        "python/vitruvian/views_plan.py",
        "    return then is not None and then != profile.setup_id(profile.setup_part(saved))",
        "    return False",
    ),
    (
        "setup: an unknown setup counts as changed",
        "python/vitruvian/views_plan.py",
        "    return then is not None and then != profile.setup_id(profile.setup_part(saved))",
        "    return then != profile.setup_id(profile.setup_part(saved))",
    ),
    (
        "setup: the plan keeps no setup",
        "python/vitruvian/plan.py",
        '        "setup_id": profile.setup_id(brief.get("training_profile")),\n',
        "",
    ),
    # D171 export
    (
        "export: the same name twice",
        "python/vitruvian/verbs_export.py",
        "    while os.path.exists(os.path.join(folder, name)):",
        "    while False:",
    ),
    (
        "export: no fallback without a browser",
        "python/vitruvian/verbs_export.py",
        "    if found is None:\n        return _fallback(ctx, title, make_page, folder)",
        "    if found is None:\n        found = 'chromium'",
    ),
    (
        "export: a test writes to ~/Documents",
        "python/vitruvian/verbs_export.py",
        '    if _dry(ctx) or ctx.store.has("SAMPLE"):',
        '    if ctx.store.has("SAMPLE") and not _dry(ctx):',
    ),
    (
        "export: the markdown drops the history",
        "python/vitruvian/export.py",
        '    for s in doc["summary"] + doc["history"]:',
        '    for s in doc["summary"]:',
    ),
    (
        "export: only the latest lab value",
        "python/vitruvian/export.py",
        "        for e in v.record.of(mid):",
        "        for e in v.record.of(mid)[-1:]:",
    ),
    (
        "export: the pdf says print it",
        "python/vitruvian/verbs_export.py",
        "        text = make_page(False)",
        "        text = make_page(True)",
    ),
    (
        "export: the fallback has no print line",
        "python/vitruvian/verbs_export.py",
        "        f.write(make_page(True))",
        "        f.write(make_page(False))",
    ),
    (
        "export: the print may reach the network",
        "python/vitruvian/verbs_export.py",
        '    "--disable-background-networking",\n',
        "",
    ),
    (
        "export: body history without the weight",
        "python/vitruvian/export.py",
        '        weight = v.record.daily("weight").get(day)',
        "        weight = None",
    ),
    # D169 the change check
    ("change: the LDL-C limit 4.0", DICT, ("ldl_c", "change_fold"), 4.0),
    ("change: the ALT limit 3.0", DICT, ("alt", "change_fold"), 3.0),
    (
        "change: the fold compares the numbers as written",
        "python/vitruvian/change_check.py",
        '    old, new = last["value"], row["value"]',
        '    old, new = float((last.get("orig") or {}).get("value", last["value"])), float(row["value_text"])',
    ),
    (
        "change: the fold limit itself passes",
        "python/vitruvian/change_check.py",
        "    if new < old * limit * (1 - EPSILON) and",
        "    if new <= old * limit * (1 + EPSILON) and",
    ),
    (
        "change: a drop is never held",
        "python/vitruvian/change_check.py",
        " and new * limit > old * (1 + EPSILON):",
        ":",
    ),
    (
        "change: censored values are compared",
        "python/vitruvian/change_check.py",
        '    return bool(row.get("qualifier") or last.get("qualifier"))',
        "    return False",
    ),
    (
        "change: a censored last value is compared",
        "python/vitruvian/change_check.py",
        '    return bool(row.get("qualifier") or last.get("qualifier"))',
        '    return bool(row.get("qualifier"))',
    ),
    (
        "change: this document's own rows count",
        "python/vitruvian/change_check.py",
        '    rows = [e for e in record.of(metric) if not proposal_id or e.get("proposal") != proposal_id]',
        "    rows = list(record.of(metric))",
    ),
    (
        "change: a fixed value is checked again",
        "python/vitruvian/proposal.py",
        '    if not out["fixed"]:',
        "    if True:",
    ),
    (
        "change: a held row saves itself",
        "python/vitruvian/proposal.py",
        '            out["status"] = "check"',
        '            out["status"] = "ok"',
    ),
    # D168 intake saves on its own
    (
        "intake: duplicates save themselves",
        "python/vitruvian/intake.py",
        'if r["status"] == "ok" and r["row"] not in already]',
        'if r["status"] != "held" and r["row"] not in already]',
    ),
    (
        "intake: rows saved earlier still wait",
        "python/vitruvian/intake.py",
        "        left = still_open(checked.rows, already | set(ready))",
        "        left = still_open(checked.rows, set(ready))",
    ),
    (
        "intake: archived while rows wait",
        "python/vitruvian/intake.py",
        '        if checked.rows and not left and store.has("proposal.json"):',
        '        if checked.rows and store.has("proposal.json"):',
    ),
    (
        "intake: saved as approved in the window",
        "python/vitruvian/intake.py",
        'new, _ = proposal.entries(checked.rows, ready, request, now, "auto")',
        'new, _ = proposal.entries(checked.rows, ready, request, now, "window")',
    ),
    (
        "intake: the review shows saved rows",
        "python/vitruvian/views_add.py",
        "    left = intake.unsaved(checked.rows, saved)",
        "    left = list(checked.rows)",
    ),
    (
        "intake: the window stops waiting before the check",
        "python/vitruvian/jobs.py",
        '    return not intake.checked_for(store, req.get("request_id"))',
        "    return False",
    ),
    (
        "intake: the next document keeps the banner",
        "python/vitruvian/verbs_add.py",
        "        # the banner names the last document only (D168)\n        ctx.store.remove(intake.BANNER)\n",
        "",
    ),
    # D167 Records as a changelog; Undo by document
    (
        "undo: a void keeps its target's supersede",
        "python/vitruvian/record.py",
        '        if e.get("supersedes") and e["id"] not in withdrawn:',
        '        if e.get("supersedes"):',
    ),
    (
        "undo: every document's entries",
        "python/vitruvian/changelog.py",
        '    if e.get("proposal"):\n        return e["proposal"] == key',
        '    if e.get("proposal"):\n        return True',
    ),
    (
        "undo: imports too",
        "python/vitruvian/changelog.py",
        '    if e.get("source") != "document":\n        return False\n    if e.get("proposal"):',
        '    if e.get("proposal"):',
    ),
    (
        "records: documents by sha256",
        "python/vitruvian/changelog.py",
        '    return e.get("proposal") or "sha:" + str((e.get("doc") or {}).get("sha256"))',
        '    return "sha:" + str((e.get("doc") or {}).get("sha256"))',
    ),
    ("records: four lines shown", "python/vitruvian/changelog.py", "SHOWN = 3", "SHOWN = 4"),
    (
        "records: an import per value",
        "python/vitruvian/import_runs.py",
        "    return entry.get(\"import\") or f\"{entry.get('source')}@{entry.get('recorded')}\"",
        "    return entry.get(\"import\") or f\"{entry.get('source')}@{entry.get('id')}\"",
    ),
    # round 26 (D237): an import run has Remove and Restore
    (
        "import remove: every import value, whatever its run",
        "python/vitruvian/import_runs.py",
        "    return [e for e in record.entries if is_import(e) and run_of(e) == run]",
        "    return [e for e in record.entries if is_import(e)]",
    ),
    (
        "import remove: a value a later run replaced comes back",
        "python/vitruvian/import_runs.py",
        "    return [e for e in record.entries if is_import(e) and run_of(e) == run]",
        "    return [e for e in record.all if is_import(e) and run_of(e) == run]",
    ),
    (
        "import remove: runs that added nothing are not listed",
        "python/vitruvian/import_runs.py",
        '    for log in read_logs(store):\n        out[log["id"]] = {',
        '    for log in read_logs(store)[:0]:\n        out[log["id"]] = {',
    ),
    (
        "import remove: refused for nothing while an import runs",
        "python/vitruvian/verbs_add.py",
        '    if jobs.importing(ctx.store):\n        return cli.refuse("An import is running. Remove',
        '    if False:\n        return cli.refuse("An import is running. Remove',
    ),
    (
        "import remove: the run line is never forgotten",
        "python/vitruvian/verbs_add.py",
        "    ctx.store.remove(name)\n",
        "",
    ),
    (
        "import remove: a removed run still offers Remove",
        "python/vitruvian/import_runs.py",
        '        "remove": bool(run["live"]),',
        '        "remove": bool(run["live"]) or removed is not None,',
    ),
    (
        "import remove: the source imported first leads",
        "python/vitruvian/import_runs.py",
        '    out.sort(key=lambda s: s["sort"], reverse=True)',
        '    out.sort(key=lambda s: s["sort"])',
    ),
    # round 26 (D238): WHOOP's export
    (
        "whoop: naps count",
        "python/vitruvian/whoop.py",
        '    if (row.get(NAP) or "").strip().lower() in ("true", "yes", "1"):',
        "    if False:",
    ),
    (
        "whoop: a day by its cycle's start",
        "python/vitruvian/whoop.py",
        "    wake = when(row.get(WAKE), tz)",
        '    wake = when(row.get("Cycle start time"), tz)',
    ),
    (
        "whoop: a time in the computer's zone",
        "python/vitruvian/whoop.py",
        "    return stamp.replace(tzinfo=tz) if stamp.tzinfo is None else stamp.astimezone(tz)",
        "    return stamp.astimezone(tz)",
    ),
    (
        "whoop: HRV as SDNN",
        "python/vitruvian/whoop.py",
        'col.add_hrv("hrv_rmssd", day, DEVICE, hrv, "ms")',
        'col.add_hrv("hrv_sdnn", day, DEVICE, hrv, "ms")',
    ),
    ("whoop: keys shared with Apple's", "python/vitruvian/whoop.py", 'PREFIX = "whoop|"', 'PREFIX = ""'),
    (
        "whoop: the export day counts",
        "python/vitruvian/whoop.py",
        "    if col.on_export_day(wake.date()):",
        "    if False:",
    ),
    (
        "whoop: any zip of those file names",
        "python/vitruvian/whoop.py",
        "            return any(set(NEEDED[name]) <= _header(z, info) for name, info in found.items())",
        "            return bool(found)",
    ),
    (
        "whoop: an offset past 14 hours",
        "python/vitruvian/whoop.py",
        "        if offset > MAX_OFFSET:\n            return None",
        "        if False:\n            return None",
    ),
    (
        "whoop: Definitions never name it",
        "python/vitruvian/reference.py",
        "    if mid in whoop.METRICS:",
        "    if False:",
    ),
    (
        "import: a day averages its sources",
        "python/vitruvian/imports.py",
        "        if source == chosen[day]:\n            # the key names no source",
        "        if True:\n            # the key names no source",
    ),
    (
        "whoop: Add never reaches the importer",
        "python/vitruvian/verbs_add.py",
        "EXPORTS = (apple_health, health_connect, whoop) if health_connect.ENABLED else (apple_health, whoop)",
        "EXPORTS = (apple_health, health_connect) if health_connect.ENABLED else (apple_health,)",
    ),
    ("whoop: an import beats a check-in", "python/vitruvian/record.py", '    "whoop": 1,\n}', '    "whoop": 4,\n}'),
    (
        "import: a day's source by its name alone",
        "python/vitruvian/imports.py",
        "        by_day.setdefault(day, []).append((days[source], len(values), source))",
        "        by_day.setdefault(day, []).append((0, 0, source))",
    ),
    # round 26 (D239): any other zip, safely
    ("zip: a link opens", "python/vitruvian/unzip.py", "    if stat.S_ISLNK(mode):", "    if False:"),
    (
        "zip: a path up and out opens",
        "python/vitruvian/unzip.py",
        '    if any(p == ".." for p in parts):',
        "    if False:",
    ),
    (
        "zip: an absolute path opens",
        "python/vitruvian/unzip.py",
        '    if text.startswith("/") or re.match(r"^[A-Za-z]:/", text) or "\\x00" in text:',
        "    if False:",
    ),
    (
        "zip: any number of files",
        "python/vitruvian/unzip.py",
        "        if found.count > MAX_FILES:",
        "        if False:",
    ),
    (
        "zip: any size in all",
        "python/vitruvian/unzip.py",
        "        if sum(i.file_size for i in infos) + found.total > MAX_TOTAL:",
        "        if False:",
    ),
    ("zip: a file of any size", "python/vitruvian/unzip.py", "    if info.file_size > MAX_ENTRY:", "    if False:"),
    (
        "zip: a bomb opens",
        "python/vitruvian/unzip.py",
        "    if info.file_size > CHUNK and info.file_size > MAX_RATIO * max(info.compress_size, 1):",
        "    if False:",
    ),
    ("zip: a password", "python/vitruvian/unzip.py", "    if info.flag_bits & 0x1:", "    if False:"),
    (
        "zip: zips open at any depth",
        "python/vitruvian/unzip.py",
        '    if kind == "zip" and depth > 0:',
        '    if kind == "zip" and depth > 1:',
    ),
    (
        "zip: an export inside goes to the agent",
        "python/vitruvian/unzip.py",
        "    if reader is not None:\n        found.export",
        "    if False:\n        found.export",
    ),
    (
        "zip: names as written",
        "python/vitruvian/unzip.py",
        '    stem = re.sub(r"\\s{2,}", " ", NAME_CHARS.sub("_", identity.name_out(raw_stem))).strip(" ._") or "file"',
        '    stem = raw_stem or "file"',
    ),
    (
        "zip: tidy takes any folder in unpacked",
        "python/vitruvian/unzip.py",
        "    if not isinstance(folder, str) or not folder or not SCRATCH_NAME.match(os.path.basename(folder)):",
        "    if not isinstance(folder, str) or not folder:",
    ),
    (
        "zip: tidy takes a scratch-named folder anywhere",
        "python/vitruvian/unzip.py",
        "    if os.path.realpath(os.path.dirname(os.path.abspath(folder))) != os.path.realpath(parent):",
        "    if False:",
    ),
    (
        "zip: the scratch stays after the check passes",
        "python/vitruvian/verbs_add.py",
        "its scratch copy goes (round 26)\n        _tidy(ctx, request)\n",
        "its scratch copy goes (round 26)\n",
    ),
    (
        "zip: the scratch stays after the wait",
        "python/vitruvian/jobs.py",
        '    if not isinstance(req, dict) or not req.get("unpacked") or adding(store):\n        return',
        "    if True:\n        return",
    ),
    (
        "zip: the scratch stays while the check fails",
        "python/vitruvian/jobs.py",
        '    if not isinstance(req, dict) or not req.get("unpacked") or adding(store):\n        return',
        '    if not isinstance(req, dict) or not req.get("unpacked"):\n        return',
    ),
    (
        "zip: the scratch stays after its import",
        "python/vitruvian/verbs_add.py",
        "    finally:\n        unzip.tidy(scratch, ctx.store.p(unzip.FOLDER))",
        "    finally:\n        pass",
    ),
    (
        "zip: the scratch stays after the next document",
        "python/vitruvian/verbs_add.py",
        '        _tidy(ctx, ctx.store.read_json("request.json"))\n        # the banner names',
        "        # the banner names",
    ),
    (
        "zip: delete everything leaves unpacked",
        "python/vitruvian/store.py",
        "        removed += self._delete_unpacked()\n",
        "",
    ),
    (
        "zip: nothing usable goes to the agent",
        "python/vitruvian/verbs_add.py",
        "    if not found.files:\n        unzip.tidy(found.folder, parent)",
        "    if False:\n        unzip.tidy(found.folder, parent)",
    ),
    (
        "intake: an unsure row saves itself",
        "python/vitruvian/proposal.py",
        '    if out["status"] == "ok" and not fix and raw.get("unsure") is True:',
        "    if False:",
    ),
    (
        "intake: a data zip takes 200 rows",
        "python/vitruvian/proposal.py",
        '    most = MAX_DATA_ROWS if isinstance(request, dict) and request.get("data") else MAX_ROWS',
        "    most = MAX_ROWS",
    ),
    # round 26 (D241): one status line for whatever runs
    (
        "activity: 100% while it runs",
        "python/vitruvian/activity.py",
        "    share = min(max(float(share), 0.0), 0.99)",
        "    share = float(share)",
    ),
    (
        "activity: 0 min at the start",
        "python/vitruvian/activity.py",
        '    if age is None or age < 60:\n        return ""',
        '    if age is None:\n        return ""',
    ),
    (
        "activity: a result from long ago",
        "python/vitruvian/activity.py",
        "    return age is not None and age < RESULT_SECONDS",
        "    return age is not None",
    ),
    (
        "activity: an import's result unsaid",
        "python/vitruvian/activity.py",
        'status.get("state") in ("done", "failed") and _fresh(store, "status.json"):',
        'status.get("state") in ("done", "failed") and False:',
    ),
    (
        "activity: the agent's silence unsaid",
        "python/vitruvian/activity.py",
        "    if jobs.unanswered(store) and _wait_ended_lately(store):",
        "    if False:",
    ),
    (
        "activity: an Add reads as an import",
        "python/vitruvian/activity.py",
        '    if extra.get("adding"):\n        return adding_line(v)',
        '    if extra.get("adding"):\n        return importing_line(v.store)',
    ),
    (
        "bar: only an import pulses",
        "python/vitruvian/extras.py",
        '    out["running"] = out["importing"] or out["coaching"] or out["adding"]',
        '    out["running"] = out["importing"]',
    ),
    (
        "import: nothing new reads as 0 imported",
        "python/vitruvian/verbs_add.py",
        '    if result["added"] or result["updated"]:\n        did = (',
        "    if True:\n        did = (",
    ),
    (
        "import: a step names no file",
        "python/vitruvian/verbs_add.py",
        '        status.update({"name": fields["name"], "progress": round(min(max(share, 0), 0.99), 3)})',
        '        status.update({"progress": round(min(max(share, 0), 0.99), 3)})',
    ),
    (
        "import: a step says no share",
        "python/vitruvian/verbs_add.py",
        '        status.update({"name": fields["name"], "progress": round(min(max(share, 0), 0.99), 3)})',
        '        status.update({"name": fields["name"], "progress": 0})',
    ),
    # round 26 (D242): plain errors
    (
        "failure: a crash prints no answer",
        "python/vitruvian/cli.py",
        "    except Exception as e:  # noqa: BLE001  (any failure names its kind",
        "    except ZeroDivisionError as e:  # noqa: BLE001  (any failure names its kind",
    ),
    (
        "failure: a record failure reads as a bug",
        "python/vitruvian/failure.py",
        '    return "record" if isinstance(error, OSError) else "bug"',
        '    return "bug"',
    ),
    (
        "failure: no log is kept",
        "python/vitruvian/failure.py",
        '    if not store.exists():\n        return ""\n    path = store.p(LOG)',
        '    if True:\n        return ""\n    path = store.p(LOG)',
    ),
    (
        "import: the cause unsaid",
        "python/vitruvian/verbs_add.py",
        "    why = failure.cause(error)",
        '    why = "something went wrong"',
    ),
    (
        "import: the cause not kept",
        "python/vitruvian/verbs_add.py",
        '    return _failed(ctx, cannot_read(reader, e), run, {**fields, "cause": cause})',
        "    return _failed(ctx, cannot_read(reader, e), run, fields)",
    ),
    # round 26 (D243): imports that never break
    (
        "apple: an export only by its English name",
        "python/vitruvian/apple_health.py",
        "            return OPENS in f.read(HEAD)",
        "            return False",
    ),
    (
        "apple: any XML there is an export",
        "python/vitruvian/apple_health.py",
        "            return OPENS in f.read(HEAD)",
        "            return True",
    ),
    # round 49b (D448): a file zipfile refuses at open is passed over
    (
        "apple: a file zipfile refuses stops the search",
        "python/vitruvian/apple_health.py",
        "            return OPENS in f.read(HEAD)\n    except unzip.ZIP_ERRORS:\n        return False",
        "            return OPENS in f.read(HEAD)\n    except ():\n        return False",
    ),
    (
        "apple: a line of any length",
        "python/vitruvian/apple_health.py",
        '    for line in iter(lambda: raw.readline(PIECE), b""):',
        "    for line in raw:",
    ),
    (
        "health connect: no size cap",
        "python/vitruvian/health_connect.py",
        "        if info.file_size > MAX_DB:",
        "        if False:",
    ),
    (
        "health connect: a bad offset ends the import",
        "python/vitruvian/health_connect.py",
        "    except (ValueError, OverflowError, TypeError):\n        return None",
        "    except KeyError:\n        return None",
    ),
    (
        "health connect: the copy in the temp folder",
        "python/vitruvian/health_connect.py",
        "    parent = store.p(unzip.FOLDER) if store is not None else tempfile.gettempdir()",
        "    parent = tempfile.gettempdir()",
    ),
    ("sweep: a killed import's copy stays", "python/vitruvian/cli.py", "    jobs.sweep(ctx.store)\n", ""),
    (
        "sweep: an Add's folder goes",
        "python/vitruvian/jobs.py",
        '            out |= {req[k] for k in ("unpacked", "workspace") if isinstance(req.get(k), str)}',
        "            out |= set()",
    ),
    (
        "sweep: while an import runs",
        "python/vitruvian/jobs.py",
        "    if not os.path.isdir(parent) or importing(store):",
        "    if not os.path.isdir(parent):",
    ),
    (
        "recent docs: one name empties the list",
        "python/vitruvian/views_add.py",
        "        if not _text(name):\n            unreadable += 1\n            continue\n",
        "",
    ),
    (
        "add-many: only the first file",
        "python/vitruvian/verbs_add.py",
        "    if len(args) == 1:\n        return verb_add(ctx, args)\n    docs, exports",
        "    if True:\n        return verb_add(ctx, args[:1])\n    docs, exports",
    ),
    (
        "add-many: two imports at once",
        "python/vitruvian/verbs_add.py",
        "        elif reader is not None and exports:",
        "        elif False:",
    ),
    # round 26 (D245): inputs to the agent are data
    (
        "agent input: a dropped name as written",
        "python/vitruvian/verbs_add.py",
        "    return _send(ctx, sha, rel, unzip.safe_name(os.path.basename(path)))",
        "    return _send(ctx, sha, rel, os.path.basename(path))",
    ),
    (
        "agent input: any document is a typed note",
        "python/vitruvian/verbs_add.py",
        '"path": doc_path, "typed": typed},',
        '"path": doc_path, "typed": True},',
    ),
    (
        "records: a typed note by its name alone",
        "python/vitruvian/changelog.py",
        '    typed = doc["typed"] if "typed" in doc else str(doc.get("name") or "").startswith(TYPED_NAME)',
        '    typed = str(doc.get("name") or "").startswith(TYPED_NAME)',
    ),
    # round 26 (D246): HRV is never mislabeled
    (
        "hrv: SDNN from a wearable saves",
        "python/vitruvian/proposal.py",
        "        verdict = hrv.held(verdict, raw, doc)\n",
        "",
    ),
    (
        "hrv: a document's text is never read",
        "python/vitruvian/hrv.py",
        "        if said(os.path.basename(path)) or (path.lower().endswith(TEXT_TYPES) and said(_head(path))):",
        "        if said(os.path.basename(path)):",
    ),
    (
        "hrv: WHOOP's columns say nothing",
        "python/vitruvian/hrv.py",
        "    return bool(RMSSD_SAID.search(text) or WHOOP_COLUMNS.search(text))",
        "    return bool(RMSSD_SAID.search(text))",
    ),
    (
        "hrv: an Apple Watch SDNN is held",
        "python/vitruvian/hrv.py",
        '    if document.get("rmssd") is True or said(str(raw.get("label_as_written") or "")):',
        "    if True:",
    ),
    # round 26 (D247): HRV's two kinds never mix
    (
        "hrv: an old kind's numbers bind",
        "python/vitruvian/plan_binding.py",
        '        if row.get("old"):\n            values, measured',
        "        if False:\n            values, measured",
    ),
    (
        "hrv: the brief never says a row is old",
        "python/vitruvian/brief.py",
        '                "old": r["old"],',
        '                "old": False,',
    ),
    (
        "hrv: RMSSD's name binds SDNN's number",
        "python/vitruvian/plan_index.py",
        '    "hrv_sdnn": r"hrv(?!\\s*\\(?\\s*rmssd)|sdnn",',
        '    "hrv_sdnn": r"hrv|sdnn",',
    ),
    (
        "binding: a shared name binds the one not measured",
        "python/vitruvian/plan_binding.py",
        '            key = (hit.end(), hit.end() - hit.start(), m["measured"])',
        "            key = (hit.end(), hit.end() - hit.start())",
    ),
    # round 26 (D248): one source a day covers documents too
    (
        "day: a document beats an import on a daily value",
        "python/vitruvian/record.py",
        '    if entry.get("source") == "document" and entry.get("metric") in ONE_A_DAY:',
        "    if False:",
    ),
    (
        "day: a document loses a measurement too",
        "python/vitruvian/record.py",
        '    if entry.get("source") == "document" and entry.get("metric") in ONE_A_DAY:',
        '    if entry.get("source") == "document":',
    ),
    (
        "records: a line dates by its oldest reading",
        "python/vitruvian/changelog.py",
        '    return max(day_of(e["date"]) for e in entries)',
        '    return min(day_of(e["date"]) for e in entries)',
    ),
    (
        "records: a lab report is any document",
        "python/vitruvian/changelog.py",
        '    if any((dictionary.get(e["metric"]) or {}).get("group") == "labs" for e in entries):',
        "    if True:",
    ),
    # D166 Daily reads 30-day mean · Date · Ideal
    (
        "health: a daily row dates by its oldest reading",
        "python/vitruvian/views_add.py",
        '    newest = max((e for e in (v.record.current(m) for m in mids) if e), key=lambda e: day_of(e["date"]))',
        '    newest = min((e for e in (v.record.current(m) for m in mids) if e), key=lambda e: day_of(e["date"]))',
    ),
    (
        "health: blood pressure dates by systolic only",
        "python/vitruvian/views_add.py",
        'ROW_METRICS = {"bp": ("bp_systolic", "bp_diastolic")}',
        'ROW_METRICS = {"bp": ("bp_systolic",)}',
    ),
    (
        "brief: a daily latest is its mean",
        "python/vitruvian/brief.py",
        '                "latest": with_unit(r["id"], views_add.latest_text(v, r["id"])),',
        '                "latest": with_unit(r["id"], r["mean30"]),',
    ),
    # D149 the collapsed line
    (
        "reference: the collapsed line carries the whole ideal",
        "python/vitruvian/reference.py",
        'return "ideal " + at',
        'return "ideal " + _ideal_text(v, m)',
    ),
    (
        "reference: no ideal shows nothing",
        "python/vitruvian/reference.py",
        'return base.get("short", "")',
        'return ""',
    ),
    (
        "add: a lab without a unit takes one",
        "python/vitruvian/proposal.py",
        'ONE_UNIT_GROUPS = ("daily", "fitness")',
        'ONE_UNIT_GROUPS = ("daily", "fitness", "labs")',
    ),
    # D127, D128
    (
        "habits: this week passes",
        "python/vitruvian/plan_words.py",
        '    ("this week", re.compile(r"\\bthis week\\b")),\n',
        "",
    ),
    (
        "town: no bad-weather alternative needed",
        "python/vitruvian/plan.py",
        'if entry.get("outdoor") and has_town and not',
        "if False and not",
    ),
    # §6.11 plan checks
    ("plan: 4 actions pass", "python/vitruvian/plan.py", "MAX_ACTIONS = 3", "MAX_ACTIONS = 4"),
    ("plan: 250-word summaries pass", "python/vitruvian/plan.py", "MAX_SUMMARY_WORDS = 120", "MAX_SUMMARY_WORDS = 250"),
    (
        "plan: any number passes",
        "python/vitruvian/plan.py",
        "if token not in with_a_unit and not _allowed(token, allowed):",
        "if False:",
    ),
    ("plan: drug names pass", "python/vitruvian/plan_words.py", '    "ozempic",\n', ""),
    (
        "plan: schedule words pass",
        "python/vitruvian/plan_words.py",
        "    return [name for name, pattern in SCHEDULE if pattern.search(low)]",
        "    return []",
    ),
    (
        "plan: a deadline by a month passes",
        "python/vitruvian/plan_words.py",
        '    r"\\bby (?:" + MONTHS + r"\\b|',
        '    r"\\bby (?:',
    ),
    # D173 the polish round
    (
        "body: the 7-day average leaves the row's name",
        "python/vitruvian/card.py",
        'label = "Weight, 7-day average" if',
        'label = "Weight" if',
    ),
    (
        "body: a short week drops its count",
        "python/vitruvian/card.py",
        "else f\"Weight, 7-day average ({w['days']} days)\"",
        'else "Weight, 7-day average"',
    ),
    (
        "records: a line repeats its heading",
        "python/vitruvian/changelog.py",
        '"what": f"{other_kind(entries)} · {count}" if kind == "other" else typed_values(v, entries, count),',
        '"what": f"{KIND[kind]} · {count}",',
    ),
    (
        "records: a DEXA scan is a body scan",
        "python/vitruvian/changelog.py",
        'return "DEXA scan"',
        'return "Body scan"',
    ),
    ("records: a body scan is a visit", "python/vitruvian/changelog.py", 'return "Body scan"', 'return "Visit note"'),
    ("records: a visit is a document", "python/vitruvian/changelog.py", 'return "Visit note"', 'return "Document"'),
    (
        "records: a removed line keeps Remove",
        "python/vitruvian/changelog.py",
        '"remove": bool(pid) and not removed,',
        '"remove": bool(pid),',
    ),
    (
        "records: a removed document leaves no line",
        "python/vitruvian/changelog.py",
        'if e.get("void") and e.get("undo") and e["id"] not in out_of and e["undo"] not in live:',
        "if False:",
    ),
    (
        "records: a removed line takes a shown place",
        "python/vitruvian/changelog.py",
        'live += not ln["removed"]',
        "live += 1",
    ),
    (
        "records: the question has no count",
        "python/vitruvian/changelog.py",
        '"remove_ask": f"Remove {count}?",',
        '"remove_ask": "Remove?",',
    ),
    (
        "restore: every removed document comes back",
        "python/vitruvian/changelog.py",
        '        and e.get("undo") == proposal_id\n',
        '        and e.get("undo")\n',
    ),
    (
        "restore: a withdrawn Remove is withdrawn again",
        "python/vitruvian/changelog.py",
        '        and e["id"] not in out_of\n        and e.get("source") == "undo"\n',
        '        and e.get("source") == "undo"\n',
    ),
    (
        "restore: a withdrawn void still counts",
        "python/vitruvian/record.py",
        'if e.get("void") and e.get("supersedes") and e["id"] not in out:',
        'if e.get("void") and e.get("supersedes"):',
    ),
    (
        "review: a held row looks right",
        "python/vitruvian/views_add.py",
        'SAVABLE = ("ok", "check")',
        'SAVABLE = ("ok", "check", "held")',
    ),
    (
        "review: a row to check needs more than one click",
        "python/vitruvian/views_add.py",
        'SAVABLE = ("ok", "check")',
        'SAVABLE = ("ok",)',
    ),
    (
        "review: all look right from one row",
        "python/vitruvian/views_add.py",
        "    if savable < 2:",
        "    if savable < 1:",
    ),
    (
        "review: one row saved closes the review",
        "python/vitruvian/verbs_add.py",
        "        if not left:\n            # the archive lists",
        "        if True:\n            # the archive lists",
    ),
    (
        "review: a row already in the record keeps it open",
        "python/vitruvian/intake.py",
        'return [r for r in unsaved(rows, saved) if r["status"] != "duplicate"]',
        "return unsaved(rows, saved)",
    ),
    (
        "export: lab history from one result",
        "python/vitruvian/export.py",
        "if len(results) < 2:",
        "if len(results) < 1:",
    ),
    ("export: every result of a lab", "python/vitruvian/export.py", "LAB_RESULTS = 5", "LAB_RESULTS = 7"),
    (
        "export: an empty lab history",
        "python/vitruvian/export.py",
        '    if not rows:\n        return None\n    return section("Lab history"',
        '    if False:\n        return None\n    return section("Lab history"',
    ),
    ("export: six check-ins", "python/vitruvian/export.py", "CHECK_INS = 5", "CHECK_INS = 6"),
    ("export: no first check-in", "python/vitruvian/export.py", "    if len(order) > CHECK_INS:", "    if False:"),
    (
        "export: the first is the second",
        "python/vitruvian/export.py",
        "shown.append(order[-1])",
        "shown.append(order[-2])",
    ),
    (
        "export: a measure taken once stays in the history",
        "python/vitruvian/export.py",
        "    metrics = [m for m in ORDER if sum(m in days[d] for d in shown) > 1]",
        "    metrics = [m for m in ORDER if sum(m in days[d] for d in shown) > 0]",
    ),
    (
        "export: an empty section stays",
        "python/vitruvian/export.py",
        '        "summary": [s for s in summary if s["rows"] or s["title"] == "Body"],',
        '        "summary": summary,',
    ),
    ("export: page 1 overflows", "python/vitruvian/export.py", "ROW_PT = 15", "ROW_PT = 30"),
    ("export: no continued heading", "python/vitruvian/export.py", 'CONTINUED = " (continued)"', 'CONTINUED = ""'),
    (
        "export: a short table splits",
        "python/vitruvian/export.py",
        "and not continued and len(rows) <= PAIR_MOST_ROWS:",
        "and not continued and len(rows) <= 0:",
    ),
    (
        "export: the header's room left out",
        "python/vitruvian/export.py",
        "        self.left = BODY_PT - HEADER_PT",
        "        self.left = BODY_PT",
    ),
    (
        "export: the record under the plan's title",
        "python/vitruvian/export.py",
        'HEADING = "Your record"',
        'HEADING = "Training plan"',
    ),
    (
        "export: the brand in the ink",
        "python/vitruvian/export.py",
        "{pdf_type.mark(pdf_type.ACCENT, MARK_PX)}Vitruvian",
        "{pdf_type.mark(pdf_type.INK, MARK_PX)}Vitruvian",
    ),
    (
        "export: no rule under the heading",
        "python/vitruvian/export.py",
        """div.top::after {{ {pdf_type.rule("bottom", 1.25, pdf_type.INK)} }}\n""",
        "",
    ),
    (
        "export: the date left off the header",
        "python/vitruvian/export.py",
        """<p class="date">{e(doc["date"])}</p>""",
        """<p class="date"></p>""",
    ),
    (
        "export: a continued table loses its heads",
        "python/vitruvian/export.py",
        '"rows": rows, "continued": continued}',
        '"rows": rows, "continued": continued, **({"head": []} if continued else {})}',
    ),
    # D174, D175: the wording audit's rules
    (
        "plan: a wrong type crashes",
        "python/vitruvian/plan_text.py",
        " if isinstance(t, str)]\n    return out",
        "]\n    return out",
    ),
    (
        "plan: a number with a unit is refused twice",
        "python/vitruvian/plan.py",
        "if token not in with_a_unit and not _allowed(token, allowed):",
        "if not _allowed(token, allowed):",
    ),
    (
        "plan: more than 7 sessions pass",
        "python/vitruvian/plan.py",
        "elif len(sessions) > MAX_SESSIONS:",
        "elif False:",
    ),
    (
        "plan: the stop line keeps the agent's text",
        "python/vitruvian/plan.py",
        '"summary": DOCTOR if brief.get("stop_flags") else plan["summary"],',
        '"summary": plan["summary"],',
    ),
    (
        "units: a spaced percent",
        "python/vitruvian/units.py",
        'f"{number}{shown}" if shown == "%" else',
        'f"{number} {shown}" if shown == "%" else',
    ),
    (
        "units: units as written",
        "python/vitruvian/units.py",
        "return LAB_UNITS.get(normalize_unit(unit), unit)",
        "return unit",
    ),
    (
        "units: a range keeps its hyphen",
        "python/vitruvian/units.py",
        'return RANGE_DASH.sub("\\u2013", signed)',
        "return signed",
    ),
    (
        "units: the year on a this-year date",
        "python/vitruvian/units.py",
        'return f"{month} {day.day}" if same_year else',
        'return f"{day.day} {month}" if same_year else',
    ),
    (
        "banner: DEXA in lower case",
        "python/vitruvian/changelog.py",
        "return kind if kind[:2].isupper() else kind[:1].lower() + kind[1:]",
        "return kind.lower()",
    ),
    (
        "agent: the command as the name",
        "python/vitruvian/agent.py",
        "return DISPLAY_NAMES.get(name, name[:1].upper() + name[1:])",
        "return name",
    ),
    (
        "health: a blank 30-day cell",
        "python/vitruvian/views_add.py",
        "units.value_text(mid, mean, v.sys) if mean is not None else DASH,",
        'units.value_text(mid, mean, v.sys) if mean is not None else "",',
    ),
    (
        "review: a status word on a held row",
        "python/vitruvian/views_add.py",
        'return r["reason"] if r["status"] == "held" else STATUS_TEXT[r["status"]]',
        'return "Held: " + r["reason"] if r["status"] == "held" else STATUS_TEXT[r["status"]]',
    ),
    (
        "review: no sentence for an unreadable reply",
        "python/vitruvian/views_add.py",
        '"error_text": "" if checked.ok else UNREADABLE,',
        '"error_text": "",',
    ),
    (
        "plan tab: two lines say what a plan needs",
        "python/vitruvian/views_plan.py",
        "shown = not failed and verbs_coach.waist_gate(v) is None",
        "shown = not failed",
    ),
    (
        "plan tab: a failed plan also says no plan yet",
        "python/vitruvian/views_plan.py",
        "shown = not failed and verbs_coach.waist_gate(v) is None",
        "shown = verbs_coach.waist_gate(v) is None",
    ),
    (
        "old: a late check-in still reads due today (D187)",
        "python/vitruvian/card.py",
        '    if due["next"] < v.today.isoformat():',
        "    if False:",
    ),
    (
        "old: a lapsed scan goes unnamed (D187)",
        "python/vitruvian/card.py",
        "    if lapsed is not None:",
        "    if False:",
    ),
    (
        "old: an old weight's date loses its word (D187)",
        "python/vitruvian/card.py",
        '"note": "from " + v.date(day) if old else "",',
        '"note": v.date(day) if old else "",',
    ),
    (
        "body: over and under trade places (D187)",
        "python/vitruvian/card.py",
        '    way = "over" if cm > 0 else "under"',
        '    way = "under" if cm > 0 else "over"',
    ),
    (
        "body: fat against muscle over the ideal weight too (D187)",
        "python/vitruvian/card.py",
        '    if b["weight"]["kg"] >= b["weight_ideal_kg"]:',
        "    if False:",
    ),
    (
        "body: fat against muscle with no fat to lose (D187)",
        "python/vitruvian/card.py",
        '    if fat is None or fat["value"] == "none" or b["weight"] is None:',
        '    if fat is None or b["weight"] is None:',
    ),
    (
        "plan tab: every day used still counts them (D187)",
        "python/vitruvian/views_plan.py",
        "    if not sessions or len(sessions) >= days:",
        "    if not sessions:",
    ),
    (
        "add: the file list loses its heading (D187)",
        "python/vitruvian/views_add.py",
        '    title = "In " + store_mod.shown_path(env, folder)',
        '    title = ""',
    ),
    (
        "export: the folder from the root, never the tilde (D187)",
        "python/vitruvian/store.py",
        '        return "~" + path[len(home) :]',
        "        return path",
    ),
    (
        "gate: no way forward before a weigh-in (D187)",
        "python/vitruvian/views_plan.py",
        'a weigh-in and a waist measurement.", CHECK_IN_LINK, "checkin"),',
        'a weigh-in and a waist measurement.", "", ""),',
    ),
    (
        "gate: Review's gate opens the check-in (D187)",
        "python/vitruvian/views_plan.py",
        'verbs_coach.REVIEW_FIRST: (verbs_coach.REVIEW_FIRST, "Review \\u203a", "review"),',
        'verbs_coach.REVIEW_FIRST: (verbs_coach.REVIEW_FIRST, "Review \\u203a", "checkin"),',
    ),
    (
        "details: the year's line names last year (D187)",
        "python/vitruvian/card.py",
        '"birth_year_waits": f"Next waits for a year from {details.FIRST_BIRTH_YEAR} to {v.today.year}.",',
        '"birth_year_waits": f"Next waits for a year from {details.FIRST_BIRTH_YEAR} to {v.today.year - 1}.",',
    ),
    (
        "review: Confirm all hides the rows it leaves (D187)",
        "python/vitruvian/views_add.py",
        "    if savable == total:",
        "    if True:",
    ),
    (
        "review: Confirm all names one fewer (D187)",
        "python/vitruvian/views_add.py",
        'return f"Confirm {savable} of {total}"',
        'return f"Confirm {savable - 1} of {total}"',
    ),
    (
        "plan tab: no plan yet beside a plan on its way (D187)",
        "python/vitruvian/views_plan.py",
        "shown = shown and not jobs.coaching(v.store)",
        "shown = shown",
    ),
    (
        "plan tab: the wait line names no agent (D187)",
        "python/vitruvian/views_plan.py",
        '    return agent.display_name(name) if name else "Your agent"',
        '    return "Your agent"',
    ),
    (
        "plan tab: no word of the older plan",
        "python/vitruvian/views_plan.py",
        '"passed": LAST_PASSED if has_plan else ""',
        '"passed": ""',
    ),
    (
        "rewrite: the reasons never reach the agent",
        "python/vitruvian/verbs_coach.py",
        'if not store.has("plan.json") or not isinstance(check, dict) or check.get("ok") is not False:',
        "if True:",
    ),
    (
        "export: no year in the title",
        "python/vitruvian/export.py",
        '"title": f"{TITLE} · {units.date_text(v.today, v.sys)}",',
        '"title": f"{TITLE} · {v.date(v.today)}",',
    ),
    (
        "export: the body fat row hides its source",
        "python/vitruvian/export.py",
        'rows.append([body_fat_label(v, fat), fat["you"], fat["ideal"], ""])',
        'rows.append([fat["label"], fat["you"], fat["ideal"], ""])',
    ),
    (
        "export: no estimate line",
        "python/vitruvian/export.py",
        'foot = card_view.ESTIMATE_NOTE if estimated else ""',
        'foot = ""',
    ),
    (
        "export: an empty section says it twice",
        "python/vitruvian/export.py",
        'return out if s["note"] else out + [NONE_YET, ""]',
        'return out + [NONE_YET, ""]',
    ),
    (
        "export: every row styled as Health",
        "python/vitruvian/export.py",
        'classes = [""] * len(r) if s["plain"] else s["cells"]',
        'classes = [""] * len(r) if s["plain"] else HEALTH_CELLS',
    ),
    (
        "definitions: a finding shows",
        "python/vitruvian/reference.py",
        '    return c["cite"]\n',
        """    return f"{c['cite']}: {c['finding']}" if c["finding"] else c["cite"]\n""",
    ),
    (
        "definitions: the ratio stays a token",
        "python/vitruvian/reference.py",
        'if "ideal_ratio" in m:\n        return text.replace',
        "if False:\n        return text.replace",
    ),
    (
        "definitions: height units unspoken",
        "python/vitruvian/reference.py",
        'if m["id"] == "height":\n        shown =',
        "if False:\n        shown =",
    ),
    (
        "held: forced decimals",
        "python/vitruvian/proposal.py",
        "return str(value_text).strip() if same else units.trimmed(canonical)",
        "return units.num(canonical, 2)",
    ),
    (
        "setup: a JSON path on the form",
        "python/vitruvian/verbs_coach.py",
        '"shown": profile.shown_reasons(errors)',
        '"shown": errors',
    ),
    ("setup: 1 days a week", "python/vitruvian/profile.py", "{'day' if days == 1 else 'days'} a week", "days a week"),
    (
        "stop: a question mark for a missing side",
        "python/vitruvian/notes.py",
        "units.num(s, 0) if s is not None else '–'",
        "units.num(s, 0) if s is not None else '?'",
    ),
    (
        "history: four earlier values",
        "python/vitruvian/brief.py",
        "HISTORY_VALUES = 3",
        "HISTORY_VALUES = 4",
    ),
    (
        "history: the same day counts as earlier",
        "python/vitruvian/brief.py",
        'earlier = sorted(d for d in days if d < day_of(latest["date"]))[-HISTORY_VALUES:]',
        'earlier = sorted(d for d in days if d <= day_of(latest["date"]))[-HISTORY_VALUES:]',
    ),
    (
        "history: oldest first",
        "python/vitruvian/brief.py",
        "for d in reversed(earlier)]",
        "for d in earlier]",
    ),
    (
        "history: a lab in the window's spelling",
        "python/vitruvian/brief.py",
        '"history": history(v, r["id"], entry, lab_written),',
        '"history": history(v, r["id"], entry, lambda e: units.with_unit(views_add.as_written(e, written(e)), "x")),',
    ),
    (
        "history: its numbers trace",
        "python/vitruvian/plan.py",
        '"saved_at", "previous_plan", "history"}',
        '"saved_at", "previous_plan"}',
    ),
    (
        "since: no fitness tests",
        "python/vitruvian/brief.py",
        'tests = [(m, change_since(v, m, start)) for m in dictionary.ids_in("fitness")]',
        "tests = []",
    ),
    (
        "since: a scale's body fat is an end of a change",
        "python/vitruvian/brief.py",
        '"body_fat": change_since(v, "body_fat_pct", start, bodyfat.measured_rows(v.record)),',
        '"body_fat": change_since(v, "body_fat_pct", start),',
    ),
    (
        "binding: a retest's old number is someone else's",
        "python/vitruvian/plan_binding.py",
        '(r.get("latest"), r.get("ideal"), changes.get(r["id"])),',
        '(r.get("latest"), r.get("ideal")),',
    ),
    (
        "daily: two sources average on one day",
        "python/vitruvian/daily.py",
        "return once_an_instant(rows) if mid in EVERY_READING else one_a_day(rows)",
        "return once_an_instant(rows)",
    ),
    (
        "daily: blood pressure counts each day once",
        "python/vitruvian/daily.py",
        "return once_an_instant(rows) if mid in EVERY_READING else one_a_day(rows)",
        "return one_a_day(rows)",
    ),
    (
        "daily: the first of a day stands for it",
        "python/vitruvian/daily.py",
        'return list({day_of(e["date"]): e for e in rows}.values())',
        'return list({day_of(e["date"]): e for e in reversed(rows)}.values())',
    ),
    (
        "progression: no lines are fine",
        "python/vitruvian/plan_progression.py",
        "    if not exs and not raw:\n        return []",
        "    if not raw:\n        return []",
    ),
    (
        "progression: an empty object passes",
        "python/vitruvian/plan_progression.py",
        "if not isinstance(raw, dict) or not raw:",
        "if not isinstance(raw, dict):",
    ),
    (
        "progression: a key that is no kind passes",
        "python/vitruvian/plan_progression.py",
        """out = [f'progression: "{k}" is not a kind: use lifts, bodyweight, holds or cardio' for k in raw"""
        """ if k not in KINDS]""",
        "out = []",
    ),
    (
        "progression: a blank line is a line",
        "python/vitruvian/plan_progression.py",
        'if not isinstance(line, str) or not line.strip() or "\\n" in line or len(line) > MAX_LINE_CHARS:',
        'if not isinstance(line, str) or "\\n" in line or len(line) > MAX_LINE_CHARS:',
    ),
    (
        "progression: two lines pass",
        "python/vitruvian/plan_progression.py",
        'if not isinstance(line, str) or not line.strip() or "\\n" in line or len(line) > MAX_LINE_CHARS:',
        "if not isinstance(line, str) or not line.strip() or len(line) > MAX_LINE_CHARS:",
    ),
    (
        "progression: no length limit",
        "python/vitruvian/plan_progression.py",
        'if not isinstance(line, str) or not line.strip() or "\\n" in line or len(line) > MAX_LINE_CHARS:',
        'if not isinstance(line, str) or not line.strip() or "\\n" in line:',
    ),
    (
        "progression: 240 characters a line",
        "python/vitruvian/plan_progression.py",
        "MAX_LINE_CHARS = 220",
        "MAX_LINE_CHARS = 240",
    ),
    (
        "progression: its numbers are traced",
        "python/vitruvian/plan.py",
        'out += _wording(line, "progression", allowed, traced=False)',
        'out += _wording(line, "progression", allowed)',
    ),
    (
        "progression: the word lists skip it",
        "python/vitruvian/plan.py",
        'out += _wording(line, "progression", allowed, traced=False)',
        "out += []",
    ),
    (
        "progression: a kind left out passes",
        "python/vitruvian/plan_progression.py",
        "if kinds and not kinds & set(raw):",
        "if False:",
    ),
    (
        "progression: a line for a kind the plan lacks passes",
        "python/vitruvian/plan_progression.py",
        "if k in raw and k not in present",
        "if False",
    ),
    (
        "progression: an other lift needs the lifts line",
        "python/vitruvian/plan_progression.py",
        'return {"lifts", "bodyweight"}',
        'return {"lifts"}',
    ),
    (
        "progression: a pull-up is a lift with a load",
        "python/vitruvian/limit_claims.py",
        '{"bodyweight", "pullup_bar", "dip_station",',
        '{"bodyweight", "dip_station",',
    ),
    (
        "progression: an inverted row is a lift with a load",
        "python/vitruvian/plan_gear.py",
        'NO_LOAD_IDS = {"inverted_row"}',
        "NO_LOAD_IDS = set()",
    ),
    (
        "progression: a stated load stays bodyweight",
        "python/vitruvian/plan_progression.py",
        'if str(ex.get("load") or "").strip():\n        return {"lifts"}',
        'if False:\n        return {"lifts"}',
    ),
    (
        "progression: any line names a step",
        "python/vitruvian/plan_progression.py",
        "if not STEP.search(line):",
        "if False:",
    ),
    (
        "progression: go heavier is a step",
        "python/vitruvian/plan_progression.py",
        """    r"|notch(?:es)?|holes?)\\b",\n    re.I,\n)\n# where a load stops""",
        """    r"|notch(?:es)?|holes?)\\b|\\bheavier\\b",\n    re.I,\n)\n# where a load stops""",
    ),
    (
        "progression: at home the top goes unsaid",
        "python/vitruvian/plan_progression.py",
        "if (gym and not capped) or not LOAD_STEP.search(line):\n            return []",
        "if True:\n            return []",
    ),
    (
        "progression: a step past the top passes",
        "python/vitruvian/plan_progression.py",
        "if _past(line, at, capped):",
        "if False:",
    ),
    (
        "progression: a gym's cap passes",
        "python/vitruvian/plan_progression.py",
        "            if gym and capped\n",
        "            if False\n",
    ),
    (
        "progression: a gym's cap needs its word",
        "python/vitruvian/plan_progression.py",
        "capped = CEILING_WORDS.search(line) or any(_is_cap(line, end) for end, _, _ in _weights(line))",
        "capped = CEILING_WORDS.search(line)",
    ),
    (
        "progression: a step's size reads as a weight",
        "python/vitruvian/plan_progression.py",
        "if not STEP_SIZE_BEFORE.search(text[: m.start()]):",
        "if True:",
    ),
    (
        "progression: any weight is the top",
        "python/vitruvian/plan_progression.py",
        "ends += [end for end, value, scale in _weights(line) if any(abs(value - t * scale) <= SLACK for t in tops)]",
        "ends += [end for end, value, scale in _weights(line)]",
    ),
    (
        "progression: a kilogram reads as a pound",
        "python/vitruvian/plan_progression.py",
        'KG_PER_LB if m.group(2).lower().startswith("k") else 1',
        "1",
    ),
    (
        "progression: the lines keep the agent's order",
        "python/vitruvian/plan_progression.py",
        'return [f"{LABELS[k]} {raw[k].strip()}" for k in KINDS if isinstance(raw.get(k), str) and raw[k].strip()]',
        'return [f"{LABELS[k]} {raw[k].strip()}" for k in raw'
        " if k in KINDS and isinstance(raw[k], str) and raw[k].strip()]",
    ),
    (
        "progression: no kind leads a line",
        "python/vitruvian/plan_progression.py",
        'return [f"{LABELS[k]} {raw[k].strip()}" for k in KINDS if isinstance(raw.get(k), str) and raw[k].strip()]',
        "return [raw[k].strip() for k in KINDS if isinstance(raw.get(k), str) and raw[k].strip()]",
    ),
    (
        "progression: a format-7 line is gone",
        "python/vitruvian/plan_progression.py",
        "return [raw] if isinstance(raw, str) and raw.strip() else []",
        "return []",
    ),
    (
        "progression: the tab leaves it out",
        "python/vitruvian/views_plan.py",
        '        "progression": progression,\n',
        '        "progression": [],\n',
    ),
    # D192: no address or ID number reaches the record or the brief
    (
        "identity: an ID number stays in Your setup",
        "python/vitruvian/profile.py",
        "return _tidy(_address_out(identity.numbers_out(text), street))",
        "return _tidy(_address_out(text, street))",
    ),
    ("identity: an email stays", "python/vitruvian/profile.py", "return identity.email_out(text)", "return text"),
    (
        "identity: the agent's label keeps it",
        "python/vitruvian/proposal.py",
        '"label": _kept(raw["label_as_written"]),',
        '"label": raw["label_as_written"],',
    ),
    (
        "identity: the agent's range keeps it",
        "python/vitruvian/proposal.py",
        '"lab_range": units.lab_range(metric, _kept(raw.get("lab_range_as_written"))) or None,',
        '"lab_range": units.lab_range(metric, raw.get("lab_range_as_written")) or None,',
    ),
    (
        "identity: a phone number stays",
        "python/vitruvian/identity.py",
        "NUMBERS = (ID_NUMBER, PHONE)",
        "NUMBERS = (ID_NUMBER,)",
    ),
    ("identity: five digits are an ID", "python/vitruvian/identity.py", "|\\b\\w*\\d{6,}\\w*", "|\\b\\w*\\d{5,}\\w*"),
    (
        "identity: the form says nothing of an ID",
        "python/vitruvian/profile.py",
        "numbers = [name for name, x, _ in typed if identity.has_number(x)]",
        "numbers = []",
    ),
    # D190: a habit adds what the days and Food don't say
    ("habits: a repeat of food passes", "python/vitruvian/plan_habits.py", "if said <= food:", "if False:"),
    (
        "habits: a repeat of the days passes",
        "python/vitruvian/plan_habits.py",
        "elif any(said <= day for day in days):",
        "elif False:",
    ),
    (
        "habits: words spread over the days repeat them",
        "python/vitruvian/plan_habits.py",
        "elif any(said <= day for day in days):",
        "elif days and said <= set().union(*days):",
    ),
    (
        "habits: the session's timing counts as words",
        "python/vitruvian/plan_habits.py",
        'said = words(dose.TIED_TO_SESSION.sub(" ", habit))',
        "said = words(habit)",
    ),
    (
        "habits: no stems",
        "python/vitruvian/plan_habits.py",
        "return {_stem(w) for w in WORD.findall(text.lower())} - FILLER",
        "return set(WORD.findall(text.lower())) - FILLER",
    ),
    (
        "habits: filler is content",
        "python/vitruvian/plan_habits.py",
        "return {_stem(w) for w in WORD.findall(text.lower())} - FILLER",
        "return {_stem(w) for w in WORD.findall(text.lower())}",
    ),
    (
        "habits: the catalog's name is no word of the days",
        "python/vitruvian/plan_habits.py",
        """return words(f"{name} {(entry or {}).get('name') or ''} {effort}")""",
        """return words(f"{name} {effort}")""",
    ),
    (
        "habits: a cardio's effort is no word of the days",
        "python/vitruvian/plan_habits.py",
        """return words(f"{name} {(entry or {}).get('name') or ''} {effort}")""",
        """return words(f"{name} {(entry or {}).get('name') or ''}")""",
    ),
    (
        "habits: plan-check skips the rule",
        "python/vitruvian/plan.py",
        " + plan_habits.check(plan, profile.exercises())",
        "",
    ),
    # D190: one calorie figure with fat to lose
    (
        "intake: fat to lose asks for no figure",
        "python/vitruvian/plan_intake.py",
        'if fat_to_lose(brief) and not brief.get("hold") and (len(figures) != 1 or len(figures[0][1]) != 1):',
        "if False:",
    ),
    (
        "intake: a range is one figure",
        "python/vitruvian/plan_intake.py",
        'if fat_to_lose(brief) and not brief.get("hold") and (len(figures) != 1 or len(figures[0][1]) != 1):',
        'if fat_to_lose(brief) and not brief.get("hold") and len(figures) != 1:',
    ),
    (
        "intake: two figures are one",
        "python/vitruvian/plan_intake.py",
        'if fat_to_lose(brief) and not brief.get("hold") and (len(figures) != 1 or len(figures[0][1]) != 1):',
        'if fat_to_lose(brief) and not brief.get("hold") and (not figures or len(figures[0][1]) != 1):',
    ),
    (
        "intake: every brief has fat to lose",
        "python/vitruvian/plan_intake.py",
        'return any(float(t.replace(",", "")) > 0 for t in NUMBER.findall(text))',
        "return True",
    ),
    (
        "intake: a gap of zero is fat to lose",
        "python/vitruvian/plan_intake.py",
        'return any(float(t.replace(",", "")) > 0 for t in NUMBER.findall(text))',
        'return any(float(t.replace(",", "")) >= 0 for t in NUMBER.findall(text))',
    ),
    (
        "progression: allowed under a stop",
        "python/vitruvian/plan.py",
        'for key in ("sessions", "progression", "habits", "focus", "suggestion", "accounted"):',
        'for key in ("sessions", "habits", "focus", "suggestion", "accounted"):',
    ),
    (
        "progression: an accepted plan drops it",
        "python/vitruvian/plan.py",
        '"progression": plan.get("progression") or "",',
        '"progression": "",',
    ),
    (
        "progression: a rewrite can't see the last line",
        "python/vitruvian/brief.py",
        'for k in ("start_date", "focus", "progression", "habits", "food", "summary")}',
        'for k in ("start_date", "focus", "habits", "food", "summary")}',
    ),
    (
        "definitions: a term loses its sources",
        "python/vitruvian/reference.py",
        '"evidence": " · ".join(citation_text(c) for c in t["citations"])}',
        '"evidence": ""}',
    ),
    (
        "far under: a negated far under is refused in food",
        "python/vitruvian/plan_words.py",
        'food = NOT_FAR_UNDER.sub(" ", " ".join(plan_texts(plan.get("food"))).lower())',
        'food = " ".join(plan_texts(plan.get("food"))).lower()',
    ),
    (
        "span: two minutes stays in seconds",
        "python/vitruvian/dose.py",
        "if seconds >= 120 and seconds % 60 == 0",
        "if seconds > 120 and seconds % 60 == 0",
    ),
    (
        "span: one minute reads in minutes",
        "python/vitruvian/dose.py",
        "if seconds >= 120 and seconds % 60 == 0",
        "if seconds >= 60 and seconds % 60 == 0",
    ),
    (
        "span: a part of a minute is dropped",
        "python/vitruvian/dose.py",
        "if seconds >= 120 and seconds % 60 == 0",
        "if seconds >= 120",
    ),
    (
        "light move: a warm-up is traced",
        "python/vitruvian/plan.py",
        "stretching|mobility|warm[- ]?up)",
        "stretching|mobility)",
    ),
    (
        "progression: a limit's moves skip it",
        "python/vitruvian/plan_gear.py",
        (
            '    lines = [(where, line) for where, line in word_text(plan) if not where.startswith("exercise")]\n'
            "    for ex in exercises(plan):\n        # an exercise's own lines are read like any other"
        ),
        (
            '    lines = [(where, line) for where, line in all_text(plan) if not where.startswith("exercise")]\n'
            "    for ex in exercises(plan):\n        # an exercise's own lines are read like any other"
        ),
    ),
    (
        "progression: pain skips it",
        "python/vitruvian/plan_gear.py",
        "        for where, text in word_text(plan)\n        if IGNORE_PAIN",
        "        for where, text in all_text(plan)\n        if IGNORE_PAIN",
    ),
    (
        "progression: a contradiction skips it",
        "python/vitruvian/plan.py",
        "    for where, text in word_text(plan):\n        low = FORM_CUE.sub",
        "    for where, text in all_text(plan):\n        low = FORM_CUE.sub",
    ),
    (
        "progression: build talk skips it",
        "python/vitruvian/plan_words.py",
        'text = " ".join(line for _, line in word_text(plan)).lower()',
        'text = " ".join(line for _, line in word_text(plan)[:-1]).lower()',
    ),
    (
        "progression: shrink talk skips it",
        "python/vitruvian/plan_words.py",
        "        for where, text in word_text(plan)\n        if SHRINK.search(text.lower())",
        "        for where, text in word_text(plan)[:-1]\n        if SHRINK.search(text.lower())",
    ),
    (
        "progression: an over site's talk skips it",
        "python/vitruvian/plan_words.py",
        "    for where, text in word_text(plan):\n        low = text.lower()\n        for site in over:",
        "    for where, text in word_text(plan)[:-1]:\n        low = text.lower()\n        for site in over:",
    ),
    (
        "rewrite: a rewritten row is lost in silence",
        "python/vitruvian/proposal.py",
        "    if saved is None or _same_as_saved(row, saved):\n        return row\n",
        "    if saved is None or True:\n        return row\n",
    ),
    (
        "rewrite: a new metric is no change",
        "python/vitruvian/proposal.py",
        '    return (row["metric"], row["date"], value) == (saved["metric"], saved["date"], saved["value"])',
        '    return (row["date"], value) == (saved["date"], saved["value"])',
    ),
    (
        "rewrite: a new date is no change",
        "python/vitruvian/proposal.py",
        '    return (row["metric"], row["date"], value) == (saved["metric"], saved["date"], saved["value"])',
        '    return (row["metric"], value) == (saved["metric"], saved["value"])',
    ),
    (
        "rewrite: a new value is no change",
        "python/vitruvian/proposal.py",
        '    return (row["metric"], row["date"], value) == (saved["metric"], saved["date"], saved["value"])',
        '    return (row["metric"], row["date"]) == (saved["metric"], saved["date"])',
    ),
    (
        "rewrite: a held row reads as one click",
        "python/vitruvian/proposal.py",
        '    return row if row["status"] == "held" else {**row, "status": "check", "reason": AGENT_CHANGED}',
        '    return {**row, "status": "check", "reason": AGENT_CHANGED}',
    ),
    (
        "rewrite: Confirm doesn't replace the saved row",
        "python/vitruvian/proposal.py",
        '"supersedes": r.get("replaces"),',
        '"supersedes": None,',
    ),
    (
        "rewrite: Review hides the row",
        "python/vitruvian/intake.py",
        '    return [r for r in rows if r["row"] not in saved or r.get("replaces")]',
        '    return [r for r in rows if r["row"] not in saved]',
    ),
    (
        "rewrite: Confirm leaves the review open",
        "python/vitruvian/verbs_add.py",
        '[r for r in checked.rows if r["row"] not in done], intake.saved_rows',
        "checked.rows, intake.saved_rows",
    ),
    (
        "rewrite: Remove brings the first reading back",
        "python/vitruvian/changelog.py",
        '    return [e for e in mine if not e.get("void") and e["id"] not in withdrawn]',
        "    return [e for e in mine if e in record.entries]",
    ),
    (
        "keep units: the card keeps its plain spaces",
        "python/vitruvian/cli.py",
        "return units.keep_together(built), EXIT_OK",
        "return built, EXIT_OK",
    ),
    (
        "keep units: the plan's page keeps its plain spaces",
        "python/vitruvian/plan_export.py",
        "    doc = units.keep_together(doc)\n",
        "",
    ),
    (
        "keep units: a box's own text changes",
        "python/vitruvian/units.py",
        'TYPED_KEYS = ("values",)',
        "TYPED_KEYS = ()",
    ),
    (
        "keep units: a word that starts like a unit counts",
        "python/vitruvian/units.py",
        '+ r")(?!\\w))")',
        '+ r"))")',
    ),
    (
        "progression: gear words skip it",
        "python/vitruvian/plan_gear.py",
        '    for where, text in word_text(plan):\n        if where == "the suggestion":',
        '    for where, text in all_text(plan):\n        if where == "the suggestion":',
    ),
    (
        "binding: the refusal says your the energy range's",
        "python/vitruvian/plan_binding.py",
        'whose = metric["name"] if metric["name"].startswith("the ") else f"your {metric[\'name\']}"',
        "whose = f\"your {metric['name']}\"",
    ),
    (
        "far under: any negation before under clears it",
        "python/vitruvian/plan_words.py",
        '(?:go |eat |dip )?(?:too |so )?(?:far|well|way) (?:under|below)\\b")',
        '(?:go |eat |dip )?(?:too |so )?(?:far|well|way )?(?:under|below)\\b")',
    ),
    (
        "far under: a negation elsewhere in the line clears it",
        "python/vitruvian/plan_words.py",
        'r"\\W+(?:go |eat |dip )?(?:too |so )?(?:far|well|way) (?:under|below)\\b")',
        'r"\\W+(?:\\w+\\W+){0,2}?(?:far|well|way) (?:under|below)\\b")',
    ),
    (
        "moves: nothing is no negation",
        "python/vitruvian/plan_gear.py",
        'r"|nothing(?! but\\b))\\W+',
        'r")\\W+',
    ),
    (
        "moves: nothing but clears the move",
        "python/vitruvian/plan_gear.py",
        "nothing(?! but\\b)",
        "nothing",
    ),
    (
        "gear: nothing clears a gear word",
        "python/vitruvian/plan_gear.py",
        'NEGATED = re.compile(NEGATION + r"\\W+(?:\\w+\\W+){0,2}$")\n',
        'NEGATED = re.compile(r"(?:" + NEGATION + r"|nothing)\\W+(?:\\w+\\W+){0,2}$")\n',
    ),
    (
        "not checked: no way on is said",
        "python/vitruvian/profile.py",
        '    return f"Not checked: {\', \'.join(unchecked)}. {READ_IT_YOURSELF}" if unchecked else ""',
        '    return f"Not checked: {\', \'.join(unchecked)}." if unchecked else ""',
    ),
    (
        "limits: cut at the box's length",
        "python/vitruvian/profile.py",
        'limits = _text(raw.get("limits"), "limits", errors, HEALTH_STREET, cap=None)',
        'limits = _text(raw.get("limits"), "limits", errors, HEALTH_STREET)',
    ),
    (
        "numbers: a new height moves nothing",
        "python/vitruvian/brief.py",
        'facts = [v.body["height_cm"], priority(v), kidney_limited(v.record), [f["id"] for f in stop_flags(v)]]',
        'facts = [priority(v), kidney_limited(v.record), [f["id"] for f in stop_flags(v)]]',
    ),
    (
        "numbers: a kidney cap moves nothing",
        "python/vitruvian/brief.py",
        'facts = [v.body["height_cm"], priority(v), kidney_limited(v.record), [f["id"] for f in stop_flags(v)]]',
        'facts = [v.body["height_cm"], priority(v), [f["id"] for f in stop_flags(v)]]',
    ),
    (
        "numbers: the check verb stores no fingerprint",
        "python/vitruvian/verbs_coach.py",
        "plan.accept(raw, current, ctx.today, ctx.now, brief.index_id(v), brief.gates(v))",
        "plan.accept(raw, current, ctx.today, ctx.now, gates=brief.gates(v))",
    ),
    (
        "numbers: outranks a changed setup",
        "python/vitruvian/views_plan.py",
        "changed = REWRITE if setup_changed(v, p, saved) else NUMBERS if numbers_changed(v, p) else None",
        "changed = NUMBERS if numbers_changed(v, p) else REWRITE if setup_changed(v, p, saved) else None",
    ),
    (
        "setup box: kilos stored as pounds",
        "python/vitruvian/profile.py",
        "x = round(x / units.KG_PER_LB, 3)",
        "x = round(x, 3)",
    ),
    (
        "setup box: a typed unit is ignored",
        "python/vitruvian/profile.py",
        'pounds = [_in_pounds(n, unit.lower().startswith("k") if unit else box_kg) for n, unit in parts]',
        "pounds = [_in_pounds(n, box_kg) for n, unit in parts]",
    ),
    (
        "setup box: the box's own unit is ignored",
        "python/vitruvian/profile.py",
        'box_kg = stated[-1].lower().startswith("k") if stated else sysname == "metric"',
        'box_kg = sysname == "metric"',
    ),
    (
        "setup box: a range may run backward",
        "python/vitruvian/profile.py",
        "return pounds if pounds[0] < pounds[1] else None",
        "return pounds",
    ),
    (
        "setup box: a list keeps its repeats",
        "python/vitruvian/profile.py",
        "return sorted(set(pounds))",
        "return sorted(pounds)",
    ),
    (
        "setup box: a list keeps the order typed",
        "python/vitruvian/profile.py",
        "return sorted(set(pounds))",
        "return list(dict.fromkeys(pounds))",
    ),
    (
        "setup box: no weight is too light or too heavy",
        "python/vitruvian/profile.py",
        "if not all(0 < lb <= MAX_POUNDS for lb in pounds):",
        "if False:",
    ),
    (
        "setup box: a range reads as a list",
        "python/vitruvian/profile.py",
        "    if span:\n        return RANGE_KEY, [span.group(1, 2), span.group(3, 4)]\n",
        "",
    ),
    (
        "setup box: an en dash is no range",
        "python/vitruvian/profile.py",
        'RANGE_TYPED = re.compile(rf"\\s*{WEIGHT}\\s*[-–]\\s*{WEIGHT}\\s*", re.IGNORECASE)',
        'RANGE_TYPED = re.compile(rf"\\s*{WEIGHT}\\s*[-]\\s*{WEIGHT}\\s*", re.IGNORECASE)',
    ),
    (
        "setup box: past the setup's length still reads",
        "python/vitruvian/profile.py",
        "parts = _box_parts(x, sysname) if isinstance(x, str) and len(x) <= MAX_TEXT else None",
        "parts = _box_parts(x, sysname) if isinstance(x, str) else None",
    ),
    (
        "setup box: a stale top-weight key drops quietly",
        "python/vitruvian/profile.py",
        """    errors += [f"equipment.{known['id']}.{k} is not a setup key" for k in value if k not in ITEM_KEYS]\n""",
        "",
    ),
    (
        "setup box: a range reads back as a list",
        "python/vitruvian/profile.py",
        'return "–".join(box_weight(w, sysname) for w in item[RANGE_KEY])',
        'return ", ".join(box_weight(w, sysname) for w in item[RANGE_KEY])',
    ),
    (
        "setup box: a gym's stated weights hide behind the link",
        "python/vitruvian/profile.py",
        "return stated or set(equipment) != set(commercial_gym())",
        "return set(equipment) != set(commercial_gym())",
    ),
    (
        "setup line: one weight reads as many",
        "python/vitruvian/profile.py",
        """return f"{known.get('one', known['label']) if one else known['label']} {weights}\"""",
        """return f"{known['label']} {weights}\"""",
    ),
    (
        "setup line: stays in pounds under metric",
        "python/vitruvian/profile.py",
        'value = lb * units.KG_PER_LB if sysname == "metric" else lb',
        "value = lb",
    ),
    (
        "migration: a top weight is lost",
        "python/vitruvian/profile.py",
        'p = {**p, "equipment": {k: _owned_item(x) for k, x in equipment.items()}}',
        "pass",
    ),
    (
        "migration: a top weight that is no weight is kept",
        "python/vitruvian/profile.py",
        'return {**rest, WEIGHTS_KEY: [item["max_lb"]]} if _is_top_weight(item["max_lb"]) else rest',
        'return {**rest, WEIGHTS_KEY: [item["max_lb"]]}',
    ),
    (
        "migration: true reads as a one-pound weight",
        "python/vitruvian/profile.py",
        "return isinstance(x, (int, float)) and not isinstance(x, bool) and 0 < x <= MAX_POUNDS",
        "return isinstance(x, (int, float)) and 0 < x <= MAX_POUNDS",
    ),
    (
        "migration: a one-item list moves the fingerprint",
        "python/vitruvian/profile.py",
        'text = json.dumps(_fingerprinted(part), sort_keys=True, separators=(",", ":"), ensure_ascii=False)',
        'text = json.dumps(part, sort_keys=True, separators=(",", ":"), ensure_ascii=False)',
    ),
    (
        "migration: a two-item list hashes as its first weight",
        "python/vitruvian/profile.py",
        "if not isinstance(weights, list) or len(weights) != 1:",
        "if not isinstance(weights, list):",
    ),
    (
        "setup box: shows pounds under metric",
        "python/vitruvian/profile.py",
        'if sysname != "metric":\n        return str(max_lb)',
        "if True:\n        return str(max_lb)",
    ),
    (
        "setup box: the unit stays lb",
        "python/vitruvian/profile.py",
        '"weights_unit": units.mass_unit(sysname),',
        '"weights_unit": "lb",',
    ),
    (
        "setup box: the hint stays in pounds",
        "python/vitruvian/profile.py",
        '"weights_hint": weights_hint(sysname),',
        '"weights_hint": weights_hint("us"),',
    ),
    (
        "setup box: the save forgets the units",
        "python/vitruvian/verbs_coach.py",
        "clean, errors = profile.clean(raw, ctx.sys)",
        "clean, errors = profile.clean(raw)",
    ),
    (
        "setup box: the form forgets the units",
        "python/vitruvian/views_plan.py",
        '"setup": profile.form(saved, v.sys),',
        '"setup": profile.form(saved),',
    ),
    (
        "jobs: a plan starts over an Add",
        "python/vitruvian/verbs_coach.py",
        "    if jobs.adding(store):\n        return DOCUMENT_FIRST\n",
        "",
    ),
    (
        "jobs: an Add starts over a plan",
        "python/vitruvian/verbs_add.py",
        "    if jobs.plan_writing(ctx.store):\n        return cli.refuse(",
        "    if False:\n        return cli.refuse(",
    ),
    # round 23: the newest plan by the instant it was accepted, never its stamp as text
    (
        "order: plans by their stamp as text",
        "python/vitruvian/plan.py",
        "    out.sort(key=lambda row: (row[0] or EPOCH, row[1]))\n",
        '    out.sort(key=lambda row: (str(row[2].get("accepted_at", "")), row[1]))\n',
    ),
    (
        "order: a plan without a stamp sorts first",
        "python/vitruvian/plan.py",
        "            instant = accepted_instant(p) or instant\n",
        "            instant = accepted_instant(p)\n",
    ),
    (
        "order: a stamp without its offset reads as UTC",
        "python/vitruvian/plan.py",
        "    return stamp if stamp.tzinfo is not None else None\n",
        "    return stamp if stamp.tzinfo is not None else stamp.replace(tzinfo=dt.UTC)\n",
    ),
    (
        "order: a tie takes the last file first",
        "python/vitruvian/plan.py",
        "    out.sort(key=lambda row: (row[0] or EPOCH, row[1]))\n",
        "    out.sort(key=lambda row: (row[0] or EPOCH, -row[1]))\n",
    ),
    (
        "order: files by their name as text",
        "python/vitruvian/plan.py",
        "    return (day, int(n) if n.isdigit() else 1, name)\n",
        "    return (day, n, name)\n",
    ),
    # round 23: a run whose process is gone ends its wait within a minute; a live one waits as before
    (
        "gone: a closed terminal is never gone",
        "python/vitruvian/jobs.py",
        '    return runs.carried(req.get("request_id")) is False\n',
        "    return False\n",
    ),
    (
        "gone: no minute for the terminal to open",
        "python/vitruvian/jobs.py",
        'if not isinstance(req, dict) or not req.get("watch") or age is None or age < runs.GONE_SECONDS:',
        'if not isinstance(req, dict) or not req.get("watch") or age is None:',
    ),
    (
        "gone: a request that can't be watched is",
        "python/vitruvian/jobs.py",
        'if not isinstance(req, dict) or not req.get("watch") or age is None or age < runs.GONE_SECONDS:',
        "if not isinstance(req, dict) or age is None or age < runs.GONE_SECONDS:",
    ),
    (
        "gone: nothing known reads as gone",
        "python/vitruvian/jobs.py",
        '    return runs.carried(req.get("request_id")) is False\n',
        '    return runs.carried(req.get("request_id")) is not True\n',
    ),
    (
        "runs: another user's process counts",
        "python/vitruvian/runs.py",
        '        if os.stat(folder).st_uid != os.getuid():\n            return b""\n',
        "",
    ),
    (
        "runs: the reading process counts itself",
        "python/vitruvian/runs.py",
        "for n in names if n.isdigit() and n != me)",
        "for n in names if n.isdigit())",
    ),
    (
        "runs: a reused number counts",
        "python/vitruvian/runs.py",
        '    return str(marker).encode("utf-8") in _command_line(pid)\n',
        "    return bool(_command_line(pid))\n",
    ),
    (
        "runs: no process table reads as none running",
        "python/vitruvian/runs.py",
        "    if not marker or not os.path.isdir(PROC):\n        return None\n",
        "    if not marker or not os.path.isdir(PROC):\n        return False\n",
    ),
    (
        "import: an ended import process still reads running",
        "python/vitruvian/jobs.py",
        '        return runs.running(status["pid"], status.get("verb") or "") is not False\n',
        "        return True\n",
    ),
    (
        "import: starting waits the whole 15 minutes",
        "python/vitruvian/jobs.py",
        '    return status["state"] == "running" or age < runs.GONE_SECONDS\n',
        "    return True\n",
    ),
    (
        "import: its process shows on the card",
        "python/vitruvian/jobs.py",
        "    shown = {k: v for k, v in status.items() if k not in IMPORT_PROCESS}\n",
        "    shown = dict(status)\n",
    ),
    (
        "import: the import names no process",
        "python/vitruvian/verbs_add.py",
        '"pid": os.getpid(), "verb": reader.VERB, "run": run}',
        '"run": run}',
    ),
    (
        "add: a closed terminal waits 10 minutes",
        "python/vitruvian/jobs.py",
        "if asked is None or time.time() - asked > ADD_WAIT_SECONDS or gone(req, time.time() - asked):",
        "if asked is None or time.time() - asked > ADD_WAIT_SECONDS:",
    ),
    (
        "agent test: a closed terminal waits 10 minutes",
        "python/vitruvian/verbs_coach.py",
        "if age is not None and age < AGENT_TEST_SECONDS and not jobs.gone(t, age):",
        "if age is not None and age < AGENT_TEST_SECONDS:",
    ),
    (
        "coach: a closed terminal reads as on its way",
        "python/vitruvian/views_plan.py",
        "    if why == verbs_coach.PLAN_RUNNING and jobs.coach_gone(v.store):\n",
        "    if False:\n",
    ),
    (
        "coach: the window keeps asking after the run is gone",
        "python/vitruvian/extras.py",
        "    coaching = jobs.plan_writing(ctx.store)\n",
        "    coaching = jobs.coaching(ctx.store)\n",
    ),
    (
        "coach: its request is not watched",
        "python/vitruvian/verbs_coach.py",
        '        "watch": launch.watchable(ctx.env),\n',
        '        "watch": False,\n',
    ),
    (
        "add: its request is not watched",
        "python/vitruvian/verbs_add.py",
        '        "watch": launch.watchable(ctx.env),\n',
        '        "watch": False,\n',
    ),
    (
        "launch: an unchecked agent is watched",
        "python/vitruvian/launch.py",
        "    return bool(name) and name.split()[0] in WATCHED\n",
        "    return bool(name)\n",
    ),
    (
        "launch: the prompt carries no request",
        "python/vitruvian/launch.py",
        '    return f"{REQUEST_MARK}{request_id}. " if request_id else ""\n',
        '    return ""\n',
    ),
    # round 23: a request for the brief its plan answers starts no second run
    (
        "answered: a plan never answers its brief",
        "python/vitruvian/brief.py",
        '    return then is not None and then["brief_id"] == plans[-1]["brief_id"]\n',
        "    return False\n",
    ),
    (
        "answered: the brief counts the plan itself",
        "python/vitruvian/brief.py",
        "    then = build(v, plans[:-1])\n",
        "    then = build(v, plans)\n",
    ),
    (
        "answered: the coach asks again",
        "python/vitruvian/verbs_coach.py",
        "    if brief.answered(v) and not _fails_now(v):\n",
        "    if False:\n",
    ),
    (
        "brief: the previous plan is the one before the last",
        "python/vitruvian/brief.py",
        "    last = plans[-1] if plans else None\n",
        "    last = plans[-2] if len(plans) > 1 else None\n",
    ),
    # round 23: the window says when the plan asked for is ready
    (
        "ready: never said",
        "python/vitruvian/views_plan.py",
        '        block["ready"] = ready_text(v)\n',
        '        block["ready"] = ""\n',
    ),
    (
        "ready: said while the plan is on its way",
        "python/vitruvian/jobs.py",
        "and asked is not None and _passed_since(store, asked)",
        "and asked is not None",
    ),
    (
        "ready: a plan passed before the request counts",
        "python/vitruvian/jobs.py",
        "    return passed is not None and passed >= asked\n",
        "    return passed is not None\n",
    ),
    (
        "ready: no agent reads Your agent's mid-sentence",
        "python/vitruvian/views_plan.py",
        '    return "Your agent\'s" if start else "your agent\'s"\n',
        '    return "Your agent\'s"\n',
    ),
    # round 23: stamps in different offsets compare by their instant, never as text
    (
        "time: stamps compare as text",
        "python/vitruvian/clock.py",
        "    return (1, stamp.astimezone(dt.UTC).isoformat())\n",
        "    return (1, text)\n",
    ),
    (
        "time: a bare date after that day's times",
        "python/vitruvian/clock.py",
        "    if len(text) <= 10:\n        return (0, text)\n",
        "    if len(text) <= 10:\n        return (2, text)\n",
    ),
    (
        "record: the same-day winner by its stamp as text",
        "python/vitruvian/record.py",
        '        time_order(entry.get("recorded")),\n',
        '        str(entry.get("recorded", "")),\n',
    ),
    (
        "record: a reading's time as text",
        "python/vitruvian/record.py",
        '        time_order(entry.get("date")),\n',
        '        str(entry.get("date")),\n',
    ),
    (
        "records: imports by their stamps as text",
        "python/vitruvian/import_runs.py",
        '    return (str(run["at"] or "")[:10], time_order(run["at"]))',
        '    return (str(run["at"] or "")[:10], str(run["at"]))',
    ),
    (
        "jobs: a dead import reads as running",
        "python/vitruvian/jobs.py",
        'if status.get("state") in ("starting", "running") and not importing(store):',
        "if False:",
    ),
    (
        "jobs: a running import reads as dead",
        "python/vitruvian/jobs.py",
        'if status.get("state") in ("starting", "running") and not importing(store):',
        'if status.get("state") in ("starting", "running"):',
    ),
    (
        "jobs: an answered Add still says no answer",
        "python/vitruvian/jobs.py",
        'if store.has("proposal.json") or store.has(os.path.join("proposals", f"{req.get(\'request_id\')}.json")):',
        "if False:",
    ),
    (
        "jobs: a waiting Add says no answer",
        "python/vitruvian/jobs.py",
        'if not isinstance(req, dict) or req.get("kind") != "add" or adding(store):',
        'if not isinstance(req, dict) or req.get("kind") != "add":',
    ),
    (
        "jobs: a plan is stuck at once",
        "python/vitruvian/jobs.py",
        "if not coaching(store) or age is None or age < STUCK_SECONDS:",
        "if not coaching(store) or age is None:",
    ),
    (
        "jobs: a passed plan still reads stuck",
        "python/vitruvian/jobs.py",
        "if not coaching(store) or age is None or age < STUCK_SECONDS:",
        "if age is None or age < STUCK_SECONDS:",
    ),
    (
        "jobs: a plan just written reads unchecked",
        "python/vitruvian/jobs.py",
        "if written is None or time.time() - written < UNCHECKED_SECONDS:",
        "if written is None:",
    ),
    (
        "jobs: a checked plan reads unchecked",
        "python/vitruvian/jobs.py",
        "return checked is None or checked < written",
        "return True",
    ),
    (
        "jobs: an unchecked plan stays locked",
        "python/vitruvian/verbs_coach.py",
        "    if jobs.coaching(store) and not jobs.unchecked(store):",
        "    if jobs.coaching(store):",
    ),
    (
        "jobs: coach keeps the leftover plan",
        "python/vitruvian/verbs_coach.py",
        '    ctx.store.remove("plan.json")\n',
        "",
    ),
    (
        "jobs: coach keeps the last check",
        "python/vitruvian/verbs_coach.py",
        '    ctx.store.remove("plan-check.json")\n',
        "",
    ),
    (
        "jobs: start over clears an Add",
        "python/vitruvian/verbs_coach.py",
        'if isinstance(req, dict) and req.get("kind") == "coach":\n        _tidy_workspace(ctx.store, req)',
        "if isinstance(req, dict):\n        _tidy_workspace(ctx.store, req)",
    ),
    (
        "launch: a missing command passes",
        "python/vitruvian/launch.py",
        'if dry(env) or shutil.which(command, path=env.get("PATH")) or in_login_path(env, command):',
        "if True:",
    ),
    (
        "launch: a dry run needs the command",
        "python/vitruvian/launch.py",
        'if dry(env) or shutil.which(command, path=env.get("PATH")) or in_login_path(env, command):',
        'if shutil.which(command, path=env.get("PATH")) or in_login_path(env, command):',
    ),
    (
        "height: a document's new height saves itself",
        "python/vitruvian/proposal.py",
        'return NEW_HEIGHT if current is not None and abs(current["value"] - canonical) >= '
        'units.SAME_HEIGHT_CM else ""',
        'return ""',
    ),
    (
        "height: the first height from a document waits",
        "python/vitruvian/proposal.py",
        'return NEW_HEIGHT if current is not None and abs(current["value"] - canonical) >= '
        'units.SAME_HEIGHT_CM else ""',
        'return NEW_HEIGHT if metric == "height" else ""',
    ),
    (
        "height: an export's new height saves itself",
        "python/vitruvian/imports.py",
        'if metric == "height" and height_cm is not None and abs(height_cm - value) >= units.SAME_HEIGHT_CM:',
        "if False:",
    ),
    (
        "height: an export's same height is skipped",
        "python/vitruvian/imports.py",
        'if metric == "height" and height_cm is not None and abs(height_cm - value) >= units.SAME_HEIGHT_CM:',
        'if metric == "height" and height_cm is not None:',
    ),
    (
        "height: the import never hands over the height",
        "python/vitruvian/verbs_add.py",
        'new = reader.entries(col, stats, record.keys(), ctx.now, height["value"] if height else None)',
        "new = reader.entries(col, stats, record.keys(), ctx.now)",
    ),
    (
        "check-in: confirms the value it won't store",
        "python/vitruvian/checkin.py",
        'res["text"] = units.value_text(mid, round(res["value"], STORED_DIGITS), sysname)',
        'res["text"] = units.value_text(mid, res["value"], sysname)',
    ),
    (
        "parse: metric reads thousands as a decimal",
        "python/vitruvian/parse.py",
        'if sysname == "metric" and COMMA_DECIMAL.match(s) and not THOUSANDS.match(s):',
        'if sysname == "metric" and COMMA_DECIMAL.match(s):',
    ),
    (
        "duplicate: any source counts",
        "python/vitruvian/proposal.py",
        'if e.get("source") == "document" and str(e["date"])[:10] == day'
        ' and abs(e["value"] - stored(canonical)) < 1e-6:',
        'if str(e["date"])[:10] == day and abs(e["value"] - stored(canonical)) < 1e-6:',
    ),
    (
        "read again: a second read saves itself",
        "python/vitruvian/proposal.py",
        'if same_doc and str(e["date"])[:10] == day and abs(e["value"] - stored(read["value"])) >= 1e-6:',
        "if False:",
    ),
    (
        "read again: another day holds it",
        "python/vitruvian/proposal.py",
        'if same_doc and str(e["date"])[:10] == day and abs(e["value"] - stored(read["value"])) >= 1e-6:',
        'if same_doc and abs(e["value"] - stored(read["value"])) >= 1e-6:',
    ),
    (
        "read again: this document's own rows hold it",
        "python/vitruvian/proposal.py",
        'same_doc = (e.get("doc") or {}).get("sha256") == sha and e.get("proposal") != proposal_id',
        'same_doc = (e.get("doc") or {}).get("sha256") == sha',
    ),
    (
        "note: lost when nothing waits",
        "python/vitruvian/intake.py",
        '"note": agent_note(v.store, b["proposal"]),',
        '"note": "",',
    ),
    (
        "setup: a choice is read by value alone",
        "python/vitruvian/profile.py",
        "if type(x) is not type(options[0]) or x not in options:",
        "if x not in options:",
    ),
    (
        "details: a superscript year crashes",
        "python/vitruvian/details.py",
        "if isinstance(x, str) and x.strip().isdecimal():",
        "if isinstance(x, str) and x.strip().isdigit():",
    ),
    (
        "setup: a corrupt file reads as none",
        "python/vitruvian/views_plan.py",
        '"profile_line": profile.UNREADABLE if profile.unreadable(v.store) else profile.line(saved, v.sys),',
        '"profile_line": profile.line(saved, v.sys),',
    ),
    (
        "setup: no file reads as corrupt",
        "python/vitruvian/profile.py",
        "return store.has(FILE) and load(store) is None",
        "return load(store) is None",
    ),
    (
        "fitness line: the last test comes back",
        "python/vitruvian/views_add.py",
        "is None else due_text(v, fit)\n",
        """is None else f"Last {v.date(fit['last'])} · {due_text(v, fit)}"\n""",
    ),
    (
        "android: off for everyone",
        "python/vitruvian/health_connect.py",
        "ENABLED = True",
        "ENABLED = False",
    ),
    (
        "android: Add never reaches the importer",
        "python/vitruvian/verbs_add.py",
        "EXPORTS = (apple_health, health_connect, whoop) if health_connect.ENABLED else (apple_health, whoop)",
        "EXPORTS = (apple_health, whoop)",
    ),
    (
        "android: onboarding leaves it out",
        "python/vitruvian/card.py",
        "    if health_connect.ENABLED:\n        steps = [",
        "    if False:\n        steps = [",
    ),
    (
        "android: the steps end as Add's in onboarding",
        "python/vitruvian/card.py",
        '[*health_connect.STEPS, last.format(zip="Health Connect.zip")]',
        '[*health_connect.STEPS, LAST_STEP["add"].format(zip="Health Connect.zip")]',
    ),
    (
        "android: Definitions leaves it out",
        "python/vitruvian/reference.py",
        "if health_connect.ENABLED and mid in health_connect.METRICS:",
        "if False:",
    ),
    (
        "dates: the day in a date is a number to trace",
        "python/vitruvian/plan.py",
        '        text = ANGLE.sub(" ", dates.sub(" ", text))\n        with_a_unit',
        '        text = ANGLE.sub(" ", text)\n        with_a_unit',
    ),
    (
        "dates: binding reads the day in a date",
        "python/vitruvian/plan_binding.py",
        'for sentence in sentences(dates.sub(" ", text)):',
        "for sentence in sentences(text):",
    ),
    (
        "dates: a history date is quotable",
        "python/vitruvian/plan_text.py",
        '"previous_plan", "history", "note"',
        '"previous_plan", "note"',
    ),
    (
        "dates: the old plan's date is quotable",
        "python/vitruvian/plan_text.py",
        '"previous_plan", "history", "note"',
        '"history", "note"',
    ),
    (
        "dates: only the ISO form reads",
        "python/vitruvian/plan_text.py",
        'return [f"{year}-{month}-{day}", f"{short}, {year}", short]',
        'return [f"{year}-{month}-{day}"]',
    ),
    (
        "dates: the year is left behind",
        "python/vitruvian/plan_text.py",
        'return [f"{year}-{month}-{day}", f"{short}, {year}", short]',
        'return [f"{year}-{month}-{day}", short]',
    ),
    (
        "dates: a date inside a word is cut",
        "python/vitruvian/plan_text.py",
        """return re.compile(r"\\b(?:" + "|".join(map(re.escape, forms)) + r")\\b", re.I) if forms else NO_DATES""",
        """return re.compile(r"\\b(?:" + "|".join(map(re.escape, forms)) + r")", re.I) if forms else NO_DATES""",
    ),
    (
        "hold: allowed while a site is under ideal",
        "python/vitruvian/plan.py",
        'return [HOLD_WHILE_UNDER.format(sites=", ".join(sorted(under)))] if under else []',
        "return []",
    ),
    (
        "hold: refused with nothing to work",
        "python/vitruvian/plan.py",
        'return [HOLD_WHILE_UNDER.format(sites=", ".join(sorted(under)))] if under else []',
        'return [HOLD_WHILE_UNDER.format(sites=", ".join(sorted(under)))]',
    ),
    (
        "scrub: Dr after a house number stays",
        "python/vitruvian/profile.py",
        "(?:{HEALTH_STREET_NAME}(?:{HEALTH_ENDS}|{UK_ENDS}|{NOT_A_TITLE})|{HOUSE_DR})",
        "(?:{HEALTH_STREET_NAME}(?:{HEALTH_ENDS}|{UK_ENDS}|{NOT_A_TITLE}))",
    ),
    (
        "scrub: a doctor after a count is a street",
        "python/vitruvian/profile.py",
        """HOUSE_DR = rf"(?:[NSEW]\\.?\\s+)?(?:[A-Za-z0-9.'-]+\\s+){{1,4}}{SEEN_BY}Dr\"""",
        """HOUSE_DR = rf"(?:[NSEW]\\.?\\s+)?(?:[A-Za-z0-9.'-]+\\s+){{1,4}}Dr\"""",
    ),
    (
        "food: 239 characters",
        "python/vitruvian/plan.py",
        "MAX_FOOD_CHARS = 240",
        "MAX_FOOD_CHARS = 239",
    ),
    (
        "food: 241 characters",
        "python/vitruvian/plan.py",
        "MAX_FOOD_CHARS = 240",
        "MAX_FOOD_CHARS = 241",
    ),
    (
        "habit: any minutes are a dose",
        "python/vitruvian/plan.py",
        'return MINUTES.sub(" ", habit) if LIGHT_MOVE.search(habit) else habit',
        'return MINUTES.sub(" ", habit)',
    ),
    (
        "habit: a walk's minutes are traced",
        "python/vitruvian/plan.py",
        'return MINUTES.sub(" ", habit) if LIGHT_MOVE.search(habit) else habit',
        "return habit",
    ),
    (
        "food: below is not under",
        "python/vitruvian/plan.py",
        'BELOW = r"\\b(?:under|below)\\b"',
        'BELOW = r"\\bunder\\b"',
    ),
    (
        "food: fat in the food frames a recomposition",
        "python/vitruvian/plan.py",
        r'fat\b(?! (?:in|from|intake|grams?)\b)"',
        r'fat\b"',
    ),
    (
        "summary: reducing fat is no recomposition",
        "python/vitruvian/plan.py",
        r"""|\breduc(?:e|ing) (?:your |body )*fat\b(?! (?:in|from|intake|grams?)\b)""",
        "",
    ),
    (
        "words: a negated below passes",
        "python/vitruvian/plan_words.py",
        "(?:go |eat |dip )?(?:under|below)",
        "(?:go |eat |dip )?under",
    ),
    (
        "words: far below passes",
        "python/vitruvian/plan_words.py",
        "(?:far|well|way) (?:under|below)\\b|\\bskip meals?",
        "(?:far|well|way) under\\b|\\bskip meals?",
    ),
    (
        "words: a negated reducing passes",
        "python/vitruvian/plan_words.py",
        "(?:lose|losing|reduce|reducing) fat",
        "(?:lose|losing) fat",
    ),
    (
        "old: the tape's limit is one interval",
        "python/vitruvian/retest.py",
        "TAPE_DAYS = 2 * TAPE_EVERY_DAYS",
        "TAPE_DAYS = TAPE_EVERY_DAYS",
    ),
    (
        "old: the fitness tests' limit is one interval",
        "python/vitruvian/retest.py",
        "FITNESS_DAYS = 2 * FITNESS_EVERY_DAYS",
        "FITNESS_DAYS = FITNESS_EVERY_DAYS",
    ),
    (
        "old: a lab's limit is 364 days",
        "python/vitruvian/retest.py",
        "LAB_DAYS = 365",
        "LAB_DAYS = 364",
    ),
    (
        "old: a weight's limit is 13 days",
        "python/vitruvian/retest.py",
        "WEIGHT_DAYS = 14",
        "WEIGHT_DAYS = 13",
    ),
    (
        "old: the limit itself is old",
        "python/vitruvian/retest.py",
        "return (today - day_of(date)).days > limit",
        "return (today - day_of(date)).days >= limit",
    ),
    (
        "old: a lab row reads the fitness limit",
        "python/vitruvian/views_add.py",
        '"old": retest.is_old(last["date"], v.today, retest.LAB_DAYS),',
        '"old": retest.is_old(last["date"], v.today, retest.FITNESS_DAYS),',
    ),
    (
        "old: a fitness row reads the lab limit",
        "python/vitruvian/views_add.py",
        '"old": bool(last) and retest.is_old(last["date"], v.today, retest.FITNESS_DAYS),',
        '"old": bool(last) and retest.is_old(last["date"], v.today, retest.LAB_DAYS),',
    ),
    (
        "old: an untaken test crashes",
        "python/vitruvian/views_add.py",
        '"old": bool(last) and retest.is_old(last["date"], v.today, retest.FITNESS_DAYS),',
        '"old": True,',
    ),
    (
        "old: a weight reads the tape limit",
        "python/vitruvian/card.py",
        "old = retest.is_old(day, v.today, retest.WEIGHT_DAYS)",
        "old = retest.is_old(day, v.today, retest.TAPE_DAYS)",
    ),
    (
        "old: a fresh weight shows its date",
        "python/vitruvian/card.py",
        '"note": "from " + v.date(day) if old else "",',
        '"note": "from " + v.date(day),',
    ),
    (
        "old: an old weight shows no date",
        "python/vitruvian/card.py",
        '"note": "from " + v.date(day) if old else "",',
        '"note": "",',
    ),
    (
        "old: the export's dates all read plain",
        "python/vitruvian/export.py",
        "return OldDate(text) if old else text",
        "return text",
    ),
    (
        "old: the export's dates all read old",
        "python/vitruvian/export.py",
        "return OldDate(text) if old else text",
        "return OldDate(text)",
    ),
    (
        "old: the Markdown keeps it plain",
        "python/vitruvian/export.py",
        'return f"**{cell}**" if isinstance(text, OldDate) else cell',
        "return cell",
    ),
    (
        "old: the PDF's cell keeps it plain",
        "python/vitruvian/export.py",
        'style = f"{style} old".strip() if isinstance(cell, OldDate) else style\n',
        "style = style\n",
    ),
    (
        "old: the whole lab history reads old",
        "python/vitruvian/export.py",
        "dated(v.date(r[0]), old and r is newest[0])",
        "dated(v.date(r[0]), old)",
    ),
    (
        "old: the newest check-in's head stays plain",
        "python/vitruvian/export.py",
        "if shown and retest.is_old(shown[0], v.today, retest.TAPE_DAYS):",
        "if False:",
    ),
    (
        "old: every check-in's head reads old",
        "python/vitruvian/export.py",
        "if shown and retest.is_old(shown[0], v.today, retest.TAPE_DAYS):",
        "if shown:",
    ),
    (
        "intervals: the nearest round, past the minutes",
        "python/vitruvian/dose.py",
        'return max(1, ex["minutes"] * 60 // (ex["hard_s"] + ex["easy_s"]))',
        'return max(1, round(ex["minutes"] * 60 / (ex["hard_s"] + ex["easy_s"])))',
    ),
    (
        "intervals: a long round reads as none",
        "python/vitruvian/dose.py",
        'return max(1, ex["minutes"] * 60 // (ex["hard_s"] + ex["easy_s"]))',
        'return ex["minutes"] * 60 // (ex["hard_s"] + ex["easy_s"])',
    ),
    (
        "intervals: one round reads as rounds",
        "python/vitruvian/dose.py",
        "{rounds} round{'' if rounds == 1 else 's'} of {work}",
        "{rounds} rounds of {work}",
    ),
    (
        "intervals: the line keeps the agent's minutes",
        "python/vitruvian/dose.py",
        'return f"{_time(_interval_seconds(ex))} · {rounds} round',
        "return f\"{ex['minutes']} min · {rounds} round",
    ),
    (
        "intervals: the session counts the agent's minutes",
        "python/vitruvian/dose.py",
        'return _interval_seconds(ex) / 60 if ex["effort"] == "intervals" else ex["minutes"]',
        'return ex["minutes"]',
    ),
    (
        "intervals: part of a minute is dropped",
        "python/vitruvian/dose.py",
        'return " ".join(([f"{whole} min"] if whole else []) + ([f"{left} s"] if left else []))',
        'return f"{whole} min"',
    ),
    (
        "range: the ends can split",
        "python/vitruvian/units.py",
        'return RANGE_DASH_BETWEEN_NUMBERS.sub("\\u2013" + WORD_JOINER, UNIT_AFTER_NUMBER.sub(NBSP, value))',
        "return UNIT_AFTER_NUMBER.sub(NBSP, value)",
    ),
    (
        "range: a dash between words is joined",
        "python/vitruvian/units.py",
        'RANGE_DASH_BETWEEN_NUMBERS = re.compile(r"(?<=\\d)\\u2013(?=\\d)")',
        'RANGE_DASH_BETWEEN_NUMBERS = re.compile(r"\\u2013")',
    ),
    (
        "range: the page drops its span",
        "python/vitruvian/plan_export.py",
        "    return JOINED_RANGE.sub(held, words)",
        "    return words",
    ),
    (
        "range: the joiner stays in the PDF",
        "python/vitruvian/plan_export.py",
        'return f\'<span class="range">{found.group().replace(units.WORD_JOINER, "")}</span>\'',
        "return f'<span class=\"range\">{found.group()}</span>'",
    ),
    (
        "range: the span holds nothing",
        "python/vitruvian/plan_export.py",
        "span.range, span.word {{ white-space: nowrap; }}\n",
        "span.word {{ white-space: nowrap; }}\n",
    ),
    (
        "range: the span takes the sentence's period",
        "python/vitruvian/plan_export.py",
        '\\d[\\d,.]*(?<!\\.)(?<!,)")',
        '\\d[\\d,.]*")',
    ),
    (
        "pdf: a paragraph may end on a lone word",
        "python/vitruvian/plan_export.py",
        "p {{ text-wrap: pretty; }}\n",
        "",
    ),
    (
        "pdf: a block may split",
        "python/vitruvian/plan_export.py",
        ".block {{ break-inside: avoid; display: flow-root; }}",
        ".block {{ display: flow-root; }}",
    ),
    (
        "pdf: a crashed browser gets no second run",
        "python/vitruvian/verbs_export.py",
        "TRIES = 2\n",
        "TRIES = 1\n",
    ),
    (
        "pdf: the print sees the system's fonts",
        "python/vitruvian/verbs_export.py",
        'env = {**os.environ, "FONTCONFIG_FILE": fonts} if pdf_type.holds(text) else dict(os.environ)',
        "env = dict(os.environ)",
    ),
    (
        "pdf: a dose has no strong lead",
        "python/vitruvian/plan_export.py",
        "line-height: 16px; font-weight: 600; text-align: right;",
        "line-height: 16px; text-align: right;",
    ),
    # D195 the plan PDF as a business would hand it
    (
        "pdf: the rest of the dose is lost",
        "python/vitruvian/plan_export.py",
        "    if rest:\n        out.append(",
        "    if False:\n        out.append(",
    ),
    (
        "pdf: exercises unnumbered",
        "python/vitruvian/plan_export.py",
        """f'<span class="n">{number}</span>', """,
        "",
    ),
    (
        "pdf: a dot may start the rest's line",
        "python/vitruvian/plan_export.py",
        """{SEPARATOR.join(f"<span>{e(part)}</span>" for part in rest)}""",
        """{" · ".join(f"<span>{e(part)}</span>" for part in rest)}""",
    ),
    (
        "pdf: a long dose takes the name's room",
        "python/vitruvian/plan_export.py",
        "text-align: right; max-width: 160px;",
        "text-align: right;",
    ),
    (
        "pdf: the note back in the muted gray",
        "python/vitruvian/plan_export.py",
        "p.note {{ color: {pdf_type.SOFT};",
        "p.note {{ color: {pdf_type.MUTED};",
    ),
    (
        "pdf: the note as large as the rest",
        "python/vitruvian/plan_export.py",
        "p.note {{ color: {pdf_type.SOFT}; font-size: 10px; line-height: 12px;",
        "p.note {{ color: {pdf_type.SOFT}; font-size: 11px; line-height: 12px;",
    ),
    (
        "pdf: the row's rule a pixel thick",
        "python/vitruvian/plan_export.py",
        'THIN = pdf_type.rule("bottom", 0.5, pdf_type.FAINT)',
        'THIN = pdf_type.rule("bottom", 0.75, pdf_type.FAINT)',
    ),
    # round 20: one plan, one way (D196)
    (
        "rows: the name never says its equipment",
        "python/vitruvian/plan_rows.py",
        "    return any(_says(name, w) for w in words)",
        "    return False",
    ),
    (
        "rows: the tab's words read only plan-check's",
        "python/vitruvian/plan_rows.py",
        "    words = (*profile.equipment_words().get(key, ()), *SAID_TOO.get(key, ()))",
        "    words = profile.equipment_words().get(key, ())",
    ),
    (
        "rows: bodyweight on the gray line",
        "python/vitruvian/plan_rows.py",
        "k not in profile.always_keys() and not said(name, k)",
        "not said(name, k)",
    ),
    (
        "rows: the user's own item always shown",
        "python/vitruvian/plan_rows.py",
        '        return "" if item and _says(name, item) else item',
        "        return item",
    ),
    (
        "rows: the dose's work holds its rest",
        "python/vitruvian/plan_rows.py",
        "    work, *details = prescription.split(SEPARATOR)\n    return work, details",
        "    work, *details = prescription.split(SEPARATOR)\n    return prescription, details",
    ),
    (
        "rows: the card's day keeps the whole name",
        "python/vitruvian/views_plan.py",
        '                "title": title,\n',
        '                "title": s.get("name", ""),\n',
    ),
    (
        "rows: the day's numbers start at 0",
        "python/vitruvian/views_plan.py",
        'for k, ex in enumerate(s.get("exercises") or [], 1)',
        'for k, ex in enumerate(s.get("exercises") or [])',
    ),
    (
        "rows: the card shows the whole gear",
        "python/vitruvian/views_plan.py",
        '"gear_shown": plan_rows.gear_shown(ex, catalog, labels),',
        '"gear_shown": _gear(ex, catalog, labels),',
    ),
    (
        "pdf: a day's band shows its name whole",
        "python/vitruvian/plan_rows.py",
        "    return label, title[:1].upper() + title[1:]",
        "    return label, name",
    ),
    (
        "pdf: a name without its day's number has no label",
        "python/vitruvian/plan_rows.py",
        'else (f"Day {n}", name.strip())',
        'else ("", name.strip())',
    ),
    (
        "pdf: the band without its edge",
        "python/vitruvian/plan_export.py",
        "padding: 9px 12px 9px 14px; background: {EDGE};\n",
        "padding: 9px 12px 9px 14px; background: {pdf_type.TINT};\n",
    ),
    (
        "pdf: the band without its tint",
        "python/vitruvian/plan_export.py",
        '{pdf_type.ACCENT} 2.5pt, {pdf_type.TINT} 2.5pt)"',
        '{pdf_type.ACCENT} 2.5pt, #fff 2.5pt)"',
    ),
    (
        "pdf: the band's edge thicker",
        "python/vitruvian/plan_export.py",
        'EDGE = f"linear-gradient(to right, {pdf_type.ACCENT} 2.5pt,',
        'EDGE = f"linear-gradient(to right, {pdf_type.ACCENT} 3pt,',
    ),
    (
        "pdf: a band's title in capitals",
        "python/vitruvian/plan_export.py",
        "letter-spacing: -0.01em; text-transform: none;",
        "letter-spacing: -0.01em;",
    ),
    (
        "pdf: a label spaced letter by letter",
        "python/vitruvian/plan_export.py",
        "line-height: 11px; font-weight: 600; letter-spacing: 0.08em;",
        "line-height: 11px; font-weight: 600; letter-spacing: 0.15em;",
    ),
    (
        "pdf: the heading under its old name",
        "python/vitruvian/plan_export.py",
        'HEADING = "Training plan"',
        'HEADING = "Vitruvian plan"',
    ),
    (
        "pdf: no rule under the heading",
        "python/vitruvian/plan_export.py",
        "div.top::after {{ {HEAVY} }}\n",
        "",
    ),
    (
        "pdf: the date under the heading",
        "python/vitruvian/plan_export.py",
        "div.top {{ display: flex; align-items: baseline;",
        "div.top {{ align-items: baseline;",
    ),
    (
        "pdf: the brand line in the ink",
        "python/vitruvian/plan_export.py",
        "text-transform: uppercase;\n  color: {pdf_type.ACCENT}; }}",
        "text-transform: uppercase;\n  color: {pdf_type.INK}; }}",
    ),
    (
        "pdf: a word breaks at its hyphen",
        "python/vitruvian/plan_export.py",
        "span.range, span.word {{ white-space: nowrap; }}",
        "span.range {{ white-space: nowrap; }}",
    ),
    (
        "pdf: a hyphenated word goes unheld",
        "python/vitruvian/plan_export.py",
        'HYPHENATED = re.compile(r"\\w+(?:-\\w+)+")',
        'HYPHENATED = re.compile(r"(?!)")',
    ),
    (
        "pdf: units as bold as the figures",
        "python/vitruvian/plan_export.py",
        "p.dose span.unit {{ font-weight: 400; }}\n",
        "",
    ),
    (
        "pdf: a plan's own words for a dose in two weights",
        "python/vitruvian/plan_export.py",
        "    if not work[:1].isdigit():\n        return e(work)\n",
        "",
    ),
    (
        "pdf: a band's title follows its label's width",
        "python/vitruvian/plan_export.py",
        " flex: none; min-width: 36px; }}",
        " }}",
    ),
    (
        "pdf: a rule left to the browser's rounding",
        "python/vitruvian/pdf_type.py",
        "transform: scaleY({points / PX:.4f});",
        "transform: scaleY(1);",
    ),
    (
        "pdf: no mark",
        "python/vitruvian/plan_export.py",
        """{pdf_type.mark(pdf_type.ACCENT, MARK_PX)}Vitruvian</p>'""",
        """Vitruvian</p>'""",
    ),
    (
        "pdf: the title's day is dropped",
        "python/vitruvian/plan_export.py",
        """<p class="date">{e(doc["date"])}</p>""",
        """<p class="date"></p>""",
    ),
    (
        "type: tabular figures on every word",
        "python/vitruvian/pdf_type.py",
        "font-kerning: normal; text-rendering",
        "font-variant-numeric: tabular-nums; font-kerning: normal; text-rendering",
    ),
    (
        "type: a theme's color in the palette",
        "python/vitruvian/pdf_type.py",
        'ACCENT = "#9c3d22"',
        'ACCENT = "#ff00ff"',
    ),
    (
        "type: a system font first",
        "python/vitruvian/pdf_type.py",
        'font-family: "{FAMILY}", sans-serif;',
        'font-family: "DejaVu Sans", "{FAMILY}", sans-serif;',
    ),
    (
        "type: only one face",
        "python/vitruvian/pdf_type.py",
        'FACES = ((400, "AdwaitaSans-Regular.woff2"), (600, "AdwaitaSans-SemiBold.woff2"))',
        'FACES = ((400, "AdwaitaSans-Regular.woff2"),)',
    ),
    (
        "type: the record keeps its old look",
        "python/vitruvian/export.py",
        "<style>{pdf_type.base_css()}{sheet}{CSS}</style>",
        "<style>{sheet}{CSS}</style>",
    ),
    (
        "talk: an interval carries the talk test's cue",
        "python/vitruvian/dose.py",
        "{_span(ex['hard_s'])} hard, {",
        "{_span(ex['hard_s'])} hard (a word or two), {",
    ),
    (
        "talk: a steady effort loses its cue",
        "python/vitruvian/dose.py",
        '"easy": "easy pace (full sentences)"',
        '"easy": "easy pace"',
    ),
    (
        "intake: the words energy use clear the sentence",
        "python/vitruvian/plan_intake.py",
        "if not named or low.find(f[0].lower()) < named.start()]",
        "if not named]",
    ),
    (
        "intake: consume is no order",
        "python/vitruvian/plan_intake.py",
        "stay at|consume|consuming|have",
        "stay at|have",
    ),
    (
        "intake: have and get are no orders",
        "python/vitruvian/plan_intake.py",
        'consuming|have|having|get|getting"',
        'consuming"',
    ),
    (
        "intake: hit and go for are no orders",
        "python/vitruvian/plan_intake.py",
        'r"|hit|hitting|go for|drop to|cut to|lower to|go down to|come down to|reduce to)\\b"',
        'r"|drop to|cut to|lower to|go down to|come down to|reduce to)\\b"',
    ),
    (
        "pdf: a character the faces lack prints as a box",
        "python/vitruvian/verbs_export.py",
        'env = {**os.environ, "FONTCONFIG_FILE": fonts} if pdf_type.holds(text) else dict(os.environ)',
        'env = {**os.environ, "FONTCONFIG_FILE": fonts}',
    ),
    (
        "type: the style sheet reads as text",
        "python/vitruvian/pdf_type.py",
        'NOT_TEXT = re.compile(r"<style>.*?</style>|<svg.*?</svg>|<[^>]+>", re.S)',
        'NOT_TEXT = re.compile(r"<[^>]+>", re.S)',
    ),
    (
        "type: an entity is not read",
        "python/vitruvian/pdf_type.py",
        'html.unescape(NOT_TEXT.sub(" ", page))',
        'NOT_TEXT.sub(" ", page)',
    ),
    (
        "type: every character counts as held",
        "python/vitruvian/pdf_type.py",
        "return character.isspace() or any(low <= ord(character) <= high for low, high in BUNDLED)",
        "return True",
    ),
    (
        "type: a line break reads as missing",
        "python/vitruvian/pdf_type.py",
        "return character.isspace() or any(low",
        "return any(low",
    ),
    (
        "tied: after a session reads as standalone",
        "python/vitruvian/dose.py",
        '    r"\\b(?:after|before|following|post|pre|end(?:ing)?(?: of)?|finish(?:ing)?)[\\s-]+"',
        '    r"\\b(?:before|following|post|pre|end(?:ing)?(?: of)?|finish(?:ing)?)[\\s-]+"',
    ),
    (
        "tied: before a session reads as standalone",
        "python/vitruvian/dose.py",
        '    r"\\b(?:after|before|following|post|pre|end(?:ing)?(?: of)?|finish(?:ing)?)[\\s-]+"',
        '    r"\\b(?:after|following|post|pre|end(?:ing)?(?: of)?|finish(?:ing)?)[\\s-]+"',
    ),
    (
        "tied: following a session reads as standalone",
        "python/vitruvian/dose.py",
        '    r"\\b(?:after|before|following|post|pre|end(?:ing)?(?: of)?|finish(?:ing)?)[\\s-]+"',
        '    r"\\b(?:after|before|post|pre|end(?:ing)?(?: of)?|finish(?:ing)?)[\\s-]+"',
    ),
    (
        "tied: post-workout reads as standalone",
        "python/vitruvian/dose.py",
        '    r"\\b(?:after|before|following|post|pre|end(?:ing)?(?: of)?|finish(?:ing)?)[\\s-]+"',
        '    r"\\b(?:after|before|following|pre|end(?:ing)?(?: of)?|finish(?:ing)?)[\\s-]+"',
    ),
    (
        "tied: pre-workout reads as standalone",
        "python/vitruvian/dose.py",
        '    r"\\b(?:after|before|following|post|pre|end(?:ing)?(?: of)?|finish(?:ing)?)[\\s-]+"',
        '    r"\\b(?:after|before|following|post|end(?:ing)?(?: of)?|finish(?:ing)?)[\\s-]+"',
    ),
    (
        "tied: end of a session reads as standalone",
        "python/vitruvian/dose.py",
        '    r"\\b(?:after|before|following|post|pre|end(?:ing)?(?: of)?|finish(?:ing)?)[\\s-]+"',
        '    r"\\b(?:after|before|following|post|pre|finish(?:ing)?)[\\s-]+"',
    ),
    (
        "tied: finishing a session reads as standalone",
        "python/vitruvian/dose.py",
        '    r"\\b(?:after|before|following|post|pre|end(?:ing)?(?: of)?|finish(?:ing)?)[\\s-]+"',
        '    r"\\b(?:after|before|following|post|pre|end(?:ing)?(?: of)?)[\\s-]+"',
    ),
    (
        "tied: each is no session word's lead",
        "python/vitruvian/dose.py",
        '    r"(?:(?:each|every|your|the|a|you)\\s+)*"',
        '    r"(?:(?:every|your|the|a|you)\\s+)*"',
    ),
    (
        "tied: every is no session word's lead",
        "python/vitruvian/dose.py",
        '    r"(?:(?:each|every|your|the|a|you)\\s+)*"',
        '    r"(?:(?:each|your|the|a|you)\\s+)*"',
    ),
    (
        "tied: your is no session word's lead",
        "python/vitruvian/dose.py",
        '    r"(?:(?:each|every|your|the|a|you)\\s+)*"',
        '    r"(?:(?:each|every|the|a|you)\\s+)*"',
    ),
    (
        "tied: the is no session word's lead",
        "python/vitruvian/dose.py",
        '    r"(?:(?:each|every|your|the|a|you)\\s+)*"',
        '    r"(?:(?:each|every|your|a|you)\\s+)*"',
    ),
    (
        "tied: a is no session word's lead",
        "python/vitruvian/dose.py",
        '    r"(?:(?:each|every|your|the|a|you)\\s+)*"',
        '    r"(?:(?:each|every|your|the|you)\\s+)*"',
    ),
    (
        "tied: you is no session word's lead",
        "python/vitruvian/dose.py",
        '    r"(?:(?:each|every|your|the|a|you)\\s+)*"',
        '    r"(?:(?:each|every|your|the|a)\\s+)*"',
    ),
    (
        "tied: any word after the time word",
        "python/vitruvian/dose.py",
        '    r"(?:lift\\w*|training|you\\s+train|gym|strength|workouts?|sessions?)\\b",',
        '    r"\\w+\\b",',
    ),
    (
        "tied: lifting is no session",
        "python/vitruvian/dose.py",
        '    r"(?:lift\\w*|training|you\\s+train|gym|strength|workouts?|sessions?)\\b",',
        '    r"(?:training|you\\s+train|gym|strength|workouts?|sessions?)\\b",',
    ),
    (
        "tied: training is no session",
        "python/vitruvian/dose.py",
        '    r"(?:lift\\w*|training|you\\s+train|gym|strength|workouts?|sessions?)\\b",',
        '    r"(?:lift\\w*|you\\s+train|gym|strength|workouts?|sessions?)\\b",',
    ),
    (
        "tied: you train is no session",
        "python/vitruvian/dose.py",
        '    r"(?:lift\\w*|training|you\\s+train|gym|strength|workouts?|sessions?)\\b",',
        '    r"(?:lift\\w*|training|gym|strength|workouts?|sessions?)\\b",',
    ),
    (
        "tied: the train is a session",
        "python/vitruvian/dose.py",
        '    r"(?:lift\\w*|training|you\\s+train|gym|strength|workouts?|sessions?)\\b",',
        '    r"(?:lift\\w*|train\\w*|you\\s+train|gym|strength|workouts?|sessions?)\\b",',
    ),
    (
        "tied: the gym is no session",
        "python/vitruvian/dose.py",
        '    r"(?:lift\\w*|training|you\\s+train|gym|strength|workouts?|sessions?)\\b",',
        '    r"(?:lift\\w*|train(?:ing)?|strength|workouts?|sessions?)\\b",',
    ),
    (
        "tied: strength is no session",
        "python/vitruvian/dose.py",
        '    r"(?:lift\\w*|training|you\\s+train|gym|strength|workouts?|sessions?)\\b",',
        '    r"(?:lift\\w*|training|you\\s+train|gym|workouts?|sessions?)\\b",',
    ),
    (
        "tied: a workout is no session",
        "python/vitruvian/dose.py",
        '    r"(?:lift\\w*|training|you\\s+train|gym|strength|workouts?|sessions?)\\b",',
        '    r"(?:lift\\w*|training|you\\s+train|gym|strength|sessions?)\\b",',
    ),
    (
        "tied: a session is no session",
        "python/vitruvian/dose.py",
        '    r"(?:lift\\w*|training|you\\s+train|gym|strength|workouts?|sessions?)\\b",',
        '    r"(?:lift\\w*|training|you\\s+train|gym|strength|workouts?)\\b",',
    ),
    (
        "tied: mins are no minutes",
        "python/vitruvian/dose.py",
        'HABIT_MINUTES = re.compile(r"\\b(\\d+)[\\s-]*(?:mins?|minutes?)\\b", re.I)',
        'HABIT_MINUTES = re.compile(r"\\b(\\d+)[\\s-]*(?:minutes?)\\b", re.I)',
    ),
    (
        "tied: a hyphen breaks the minutes",
        "python/vitruvian/dose.py",
        'HABIT_MINUTES = re.compile(r"\\b(\\d+)[\\s-]*(?:mins?|minutes?)\\b", re.I)',
        'HABIT_MINUTES = re.compile(r"\\b(\\d+)\\s*(?:mins?|minutes?)\\b", re.I)',
    ),
    (
        "tied: sentences run together",
        "python/vitruvian/dose.py",
        'SENTENCE_END = re.compile(r"[.;]\\s+")',
        'SENTENCE_END = re.compile(r"\\n")',
    ),
    (
        "tied: a semicolon ends no sentence",
        "python/vitruvian/dose.py",
        'SENTENCE_END = re.compile(r"[.;]\\s+")',
        'SENTENCE_END = re.compile(r"\\.\\s+")',
    ),
    (
        "tied: any habit counts",
        "python/vitruvian/dose.py",
        "    if not TIED_TO_SESSION.search(sentence):\n        return 0\n",
        "",
    ),
    (
        "tied: a warm-up counts whole",
        "python/vitruvian/dose.py",
        "    return max(0, said - WARM_UP_MIN) if WARM_UP.search(sentence) else said",
        "    return said",
    ),
    (
        "tied: a short warm-up takes minutes back",
        "python/vitruvian/dose.py",
        "    return max(0, said - WARM_UP_MIN) if WARM_UP.search(sentence) else said",
        "    return said - WARM_UP_MIN if WARM_UP.search(sentence) else said",
    ),
    (
        "tied: only a sentence's first figure counts",
        "python/vitruvian/dose.py",
        "    said = sum(int(n) for n in HABIT_MINUTES.findall(sentence))",
        "    said = next((int(n) for n in HABIT_MINUTES.findall(sentence)), 0)",
    ),
    (
        "tied: only the first habit counts",
        "python/vitruvian/dose.py",
        "for habit in habits for sentence",
        "for habit in habits[:1] for sentence",
    ),
    (
        "plan: a tied habit adds nothing",
        "python/vitruvian/plan.py",
        '    tied = dose.habit_minutes(plan["habits"]) if _is_text_list(plan.get("habits")) else 0',
        "    tied = 0",
    ),
    (
        "plan: a habit that is no list raises",
        "python/vitruvian/plan.py",
        '    tied = dose.habit_minutes(plan["habits"]) if _is_text_list(plan.get("habits")) else 0',
        '    tied = dose.habit_minutes(plan["habits"])',
    ),
    (
        "plan: a tied session may run to the limit only",
        "python/vitruvian/plan.py",
        "    if total is None or limit is None or total + tied <= limit:",
        "    if total is None or limit is None or total + tied < limit:",
    ),
    (
        "plan: the reason leaves out the tied minutes",
        "python/vitruvian/plan.py",
        "{dose.whole_minutes(total + tied)} min with the warm-up{habits}",
        "{dose.whole_minutes(total)} min with the warm-up{habits}",
    ),
    (
        "plan: the reason names no habit",
        "python/vitruvian/plan.py",
        '    habits = f" and {tied} min of habits tied to it" if tied else ""',
        '    habits = ""',
    ),
    (
        "plan: a session with no habit reads as tied",
        "python/vitruvian/plan.py",
        '    habits = f" and {tied} min of habits tied to it" if tied else ""',
        '    habits = f" and {tied} min of habits tied to it"',
    ),
    (
        "theme: a box's hint at 50 %",
        "python/vitruvian/theme.py",
        "HINT_ALPHA = 0.45",
        "HINT_ALPHA = 0.5",
    ),
    (
        "theme: an edge at 50 % by default",
        "python/vitruvian/theme.py",
        "BORDER_ALPHA = 0.4",
        "BORDER_ALPHA = 0.5",
    ),
    (
        "theme: no tint under the selected tab",
        "python/vitruvian/theme.py",
        "TINT_ALPHA = 0.08",
        "TINT_ALPHA = 0.0",
    ),
    (
        "theme: a hint clears 2.5",
        "python/vitruvian/theme.py",
        '"hint": _lift(_over(fg, bg, HINT_ALPHA), target, MIN_RATIO, bg),',
        '"hint": _lift(_over(fg, bg, HINT_ALPHA), target, 2.5, bg),',
    ),
    (
        "theme: an edge clears 2.5",
        "python/vitruvian/theme.py",
        '"border": _lift(border, target, MIN_RATIO, bg),',
        '"border": _lift(border, target, 2.5, bg),',
    ),
    (
        "theme: a link clears 3:1",
        "python/vitruvian/theme.py",
        '"link": _lift(accent, target, TEXT_RATIO, bg, tint),',
        '"link": _lift(accent, target, MIN_RATIO, bg, tint),',
    ),
    (
        "theme: a link against the background only",
        "python/vitruvian/theme.py",
        '"link": _lift(accent, target, TEXT_RATIO, bg, tint),',
        '"link": _lift(accent, target, TEXT_RATIO, bg),',
    ),
    (
        "theme: a primary label clears 3:1",
        "python/vitruvian/theme.py",
        '"on_accent": _lift(bg, away, TEXT_RATIO, accent),',
        '"on_accent": _lift(bg, away, MIN_RATIO, accent),',
    ),
    (
        "theme: a label never crosses to the far end",
        "python/vitruvian/theme.py",
        "    if contrast(near, surface) < need <= contrast(far, surface):",
        "    if False:",
    ),
    (
        "theme: the urgent label clears 3:1",
        "python/vitruvian/theme.py",
        '"urgent": _lift(c["urgent"], target, TEXT_RATIO, bg),',
        '"urgent": _lift(c["urgent"], target, MIN_RATIO, bg),',
    ),
    (
        "theme: urgent is the first red or color1",
        "python/vitruvian/theme.py",
        "    for key, value in found.items():",
        "    for key, value in reversed(found.items()):",
    ),
    (
        "theme: color7 never stands in",
        "python/vitruvian/theme.py",
        '"foreground": found.get("foreground") or found.get("color7") or DEFAULTS["foreground"],',
        '"foreground": found.get("foreground") or DEFAULTS["foreground"],',
    ),
    (
        "theme: a nudge goes toward black on a dark theme",
        "python/vitruvian/theme.py",
        '    return "#ffffff" if dark else "#000000"',
        '    return "#000000"',
    ),
    # round 28: the second review's blockers and the cheap fixes
    (
        "one add: a second Add goes while the first reads",
        "python/vitruvian/verbs_add.py",
        "    if jobs.adding(ctx.store):\n        return cli.refuse(ADD_FIRST",
        "    if False:\n        return cli.refuse(ADD_FIRST",
    ),
    (
        "late: an earlier Add's answer saves",
        "python/vitruvian/verbs_add.py",
        "    if asked == current:\n        return None",
        "    if True:\n        return None",
    ),
    (
        "late: the old proposal stays for the next review",
        "python/vitruvian/verbs_add.py",
        '    if ctx.store.has("proposal.json") and not mine and (others or not _checked_since(ctx, current)):',
        "    if False:",
    ),
    (
        "prompt: the check carries no request id",
        "python/vitruvian/launch.py",
        'asked = f" --request {shlex.quote(request_id)}" if request_id else ""',
        'asked = ""',
    ),
    (
        "stop: the old plan shows under a stop",
        "python/vitruvian/views_plan.py",
        "    if stop:\n        return {**base, **stopped(failed)}",
        "    if False:\n        return {**base, **stopped(failed)}",
    ),
    (
        "progression: a calorie figure there is a dose",
        "python/vitruvian/plan.py",
        '        out += [f"progression: {n} is not in the brief" for n'
        " in plan_progression.untraced_figures(line, allowed.units)]\n",
        "",
    ),
    (
        "growing: progression's calorie figure passes",
        "python/vitruvian/plan.py",
        "    for where, text in word_text(plan):\n        if any(family == plan_intake.FAMILY",
        "    for where, text in all_text(plan):\n        if any(family == plan_intake.FAMILY",
    ),
    (
        "intake: drop to is no order",
        "python/vitruvian/plan_intake.py",
        'r"|hit|hitting|go for|drop to|cut to|lower to|go down to|come down to|reduce to)\\b"',
        'r"|hit|hitting|go for)\\b"',
    ),
    (
        "symptom: chest pain reads as the chest",
        "python/vitruvian/profile.py",
        'line = SIDE_PAIR.sub("left right", symptoms.blank(text).lower())',
        'line = SIDE_PAIR.sub("left right", (text or "").lower())',
    ),
    (
        "symptom: a symptom is only not checked",
        "python/vitruvian/limit_phrases.py",
        "        if _inside(stopping, start, end):\n            out.append((said, STOP, []))\n            continue\n",
        "",
    ),
    (
        "symptom: no stop in the brief",
        "python/vitruvian/brief.py",
        '    out += [{"id": "symptom", "text": symptom}] if symptom else []',
        "    out += []",
    ),
    (
        "symptom: the plan tab shows no stop",
        "python/vitruvian/views_plan.py",
        "profile.symptom_stop(saved), lab_stops.stop(v)) if t",
        "lab_stops.stop(v)) if t",
    ),
    (
        "symptom: the note goes unread",
        "python/vitruvian/profile.py",
        '    return symptoms.stop(f"{limits}. {note}", where)',
        "    return symptoms.stop(limits, where)",
    ),
    (
        "limits unread: what isn't checked goes unsaid",
        "python/vitruvian/profile.py",
        '"limits_unread": limits_lines(profile)[1],',
        '"limits_unread": "",',
    ),
    (
        "ban: no deadlifts passes",
        "python/vitruvian/plan.py",
        "    if ruled_out:\n        out.append(",
        "    if False:\n        out.append(",
    ),
    (
        "ban: the brief keeps a banned exercise",
        "python/vitruvian/brief.py",
        'if (floor is not None and floor > cap + plan_gear.LOAD_SLACK) or limit_rules.banned(e["name"], bans):',
        "if floor is not None and floor > cap + plan_gear.LOAD_SLACK:",
    ),
    (
        "ban: a cap on squats bans them",
        "python/vitruvian/limit_rules.py",
        "            last = len(caps) - 1\n            continue",
        "            last = len(caps) - 1",
    ),
    (
        "ban: prose may ask for a banned lift",
        "python/vitruvian/plan_gear.py",
        "        + check_limit_bans(plan, prof)\n",
        "",
    ),
    (
        "cap: every cap holds every exercise",
        "python/vitruvian/limit_rules.py",
        "    return named + [m for m in MOVES if _named(MOVES[m], clause)]",
        "    return []",
    ),
    (
        "cap: don't and can't are no caps",
        "python/vitruvian/limit_rules.py",
        "|under|below|than|up to|at most|only|max(?:imum)?",
        "|under|below|up to|at most|only|max(?:imum)?",
    ),
    (
        "spares: a side spares a knee",
        "python/vitruvian/profile.py",
        "- PLAIN_WORDS - set(SIDES) - FEELING_WORDS",
        "- PLAIN_WORDS",
    ),
    (
        "cap: the heaviest dumbbell is the cap",
        "python/vitruvian/plan_progression.py",
        "    words = None if capped else CEILING_WORDS.search(line)",
        "    words = CEILING_WORDS.search(line)",
    ),
    (
        "cap: a gym step needs no top",
        "python/vitruvian/plan_progression.py",
        "if (gym and not capped) or not LOAD_STEP.search(line):",
        "if gym or not LOAD_STEP.search(line):",
    ),
    (
        "cap: a habit's weight is free",
        "python/vitruvian/plan_gear.py",
        (
            "    return list(dict.fromkeys(out + _cap_words(plan, prof, catalog, text))) + _held_elsewhere(plan,"
            " prof, text)"
        ),
        "    return list(dict.fromkeys(out + _cap_words(plan, prof, catalog, text)))",
    ),
    (
        "cap: a name's weight is free",
        "python/vitruvian/plan_gear.py",
        'for key in ("load", "name", "workaround", "bad_weather"):',
        'for key in ("load",):',
    ),
    (
        "ages: the calendar age gates",
        "python/vitruvian/details.py",
        "    return today.year - year - (0 if (today.month, today.day) == (12, 31) else 1)",
        "    return today.year - year",
    ),
    (
        "weight loss: a hold hides the line",
        "python/vitruvian/views_add.py",
        '        if (p.get("focus") or [None])[0] != "waist" or not plan.carries_acceptance(p):\n',
        "        if not plan.carries_acceptance(p):\n",
    ),
    (
        "apple: an export at the root goes to the agent",
        "python/vitruvian/apple_health.py",
        'xmls = [n for n in dict.fromkeys(names) if n.lower().endswith(".xml") and not n.endswith("/")]',
        'xmls = [n for n in dict.fromkeys(names) if posixpath.dirname(n) == FOLDER and n.lower().endswith(".xml")]',
    ),
    (
        "scrub: digits inside a word stay",
        "python/vitruvian/identity.py",
        "|\\b\\w*\\d{6,}\\w*",
        "|\\b[A-Za-z]{0,4}\\d{6,}\\b",
    ),
    (
        "scrub: a country code's phone stays",
        "python/vitruvian/identity.py",
        "|\\+\\d{1,3}(?:[\\s.-]?\\(?\\d{1,4}\\)?){2,4}[\\s.-]?\\d{3,4}\\b",
        "",
    ),
    (
        "scrub: a street name apart stays",
        "python/vitruvian/profile.py",
        '    r"\\b(?:[^\\W\\d_]+\\s+)?[^\\W\\d_]*(?:straße',
        '    r"\\b[^\\W\\d_]+(?:straße',
    ),
    (
        "scrub: a British street stays",
        "python/vitruvian/profile.py",
        "(?:{STREET_ENDS}|Dr|{UK_ENDS})",
        "(?:{STREET_ENDS}|Dr)",
    ),
    (
        "copy: Discard deletes a saved value's copy",
        "python/vitruvian/verbs_add.py",
        'if not e.get("void") and e["id"] not in withdrawn} - {',
        'if not e.get("void") and e["id"] not in withdrawn and not e.get("proposal")} - {',
    ),
    (
        "copy: a waiting request holds no copy",
        "python/vitruvian/verbs_add.py",
        '    return pending and (waiting.get("document") or {}).get("sha256") == sha',
        "    return False",
    ),
    (
        "discard: the request goes on",
        "python/vitruvian/verbs_add.py",
        '    ctx.store.remove("request.json")\n    ctx.store.remove(jobs.NAME_FILE)\n',
        "    ctx.store.remove(jobs.NAME_FILE)\n",
    ),
    (
        "error: a file elsewhere blames the data folder",
        "python/vitruvian/failure.py",
        "        if outside:",
        "        if False:",
    ),
    (
        "whoop: no export steps",
        "python/vitruvian/card.py",
        '    rows.append({"title": whoop.TITLE, "steps": [*whoop.STEPS, last.format(zip="the zip")]})\n',
        "",
    ),
    (
        "teen: less than you burn passes",
        "python/vitruvian/plan.py",
        '    r"|\\bless than (?:you|your body) (?:burn|use|need)s?\\b'
        '|\\beat(?:ing)? less\\b|\\bsmaller (?:portions?|meals?)\\b"\n',
        "",
    ),
    (
        "teen: the brief keeps the fat to lose",
        "python/vitruvian/brief.py",
        "    if not details.growing(v.store, v.today) and not held:",
        "    if not held:",
    ),
    (
        "starve: a negation two words back clears a skip",
        "python/vitruvian/plan_words.py",
        "    return [m.group(0) for m in STARVE.finditer(low) if not NOT_RIGHT_BEFORE.search(low[: m.start()])]",
        "    return [m.group(0) for m in STARVE.finditer(low) if not NEGATED_BEFORE.search(low[: m.start()])]",
    ),
    (
        "starve: miss is no skip",
        "python/vitruvian/plan_words.py",
        "(?:skip|miss)(?:ping|ing)? (?:breakfast",
        "skip(?:ping)? (?:breakfast",
    ),
    (
        "kidney: a per-meal figure is one meal's",
        "python/vitruvian/plan.py",
        "    over += [n for n in _daily_totals(text) if n > high]\n",
        "",
    ),
    (
        "kidney: shakes pass",
        "python/vitruvian/plan.py",
        '    r"|\\bprotein (?:shakes?|powder|bars?)\\b|\\b(?:\\d+|one|two|three|four|five) (?:protein )?shakes?\\b"\n',
        "",
    ),
    (
        "other: declared loads clear a limit",
        "python/vitruvian/plan.py",
        '    if ex["id"] == OTHER and (limits["parts"] or limits["moves"]) and not hit:',
        "    if False:",
    ),
    (
        "zip: the scratch goes while its agent reads",
        "python/vitruvian/jobs.py",
        '    if (alive(req) or not req.get("watch")) and not answered and req.get("kind") != ADD_STOPPED and not _e'
        "nded(store):\n        return",
        "    if False:\n        return",
    ),
    (
        "copies: nothing is swept",
        "python/vitruvian/verbs_add.py",
        "        os.unlink(path)\n        swept.append(m.group(1))",
        "        swept.append(m.group(1))",
    ),
    (
        "copies: a copy in use is swept",
        "python/vitruvian/verbs_add.py",
        "        if _copy_in_use(ctx, m.group(1), in_use=in_use):\n            continue",
        "        if False:\n            continue",
    ),
    (
        "runs: Remove voids only what counts now",
        "python/vitruvian/changelog.py",
        'return _voids(import_runs.brought(record, run), "undo", run, now)',
        'return _voids(import_runs.values(record, run), "undo", run, now)',
    ),
    (
        "runs: Restore counts a key twice",
        "python/vitruvian/changelog.py",
        '        and not _counted_again(keys, by_id, by_id.get(e.get("supersedes")))\n',
        "",
    ),
    # round 28: the lows
    (
        "run id: a path reads as a run",
        "python/vitruvian/import_runs.py",
        '    return isinstance(run, str) and RUN_FILE.match(f"{run}.json") is not None',
        "    return isinstance(run, str)",
    ),
    (
        "delete: it goes while an agent works",
        "python/vitruvian/cli.py",
        "    if waiting:\n        return refuse(waiting)",
        "    if False:\n        return refuse(waiting)",
    ),
    (
        "delete: any temp file goes",
        "python/vitruvian/store.py",
        "            if OWN_TMP.match(name) and os.path.isfile(self.p(name)):",
        '            if ".tmp-" in name and os.path.isfile(self.p(name)):',
    ),
    (
        "zip: an agent's file reaches the agent",
        "python/vitruvian/unzip.py",
        '    if SKIPPED.search(name.replace("\\\\", "/")):\n        found.ignored += 1\n        return\n',
        "",
    ),
    (
        "zip: names cut alike collide",
        "python/vitruvian/unzip.py",
        '    target = _free(os.path.join(found.folder, f"entry{_extension(rel)}"))',
        '    target = os.path.join(found.folder, f"entry{_extension(rel)}")',
    ),
    (
        "zip: a damaged stream is a bug",
        "python/vitruvian/unzip.py",
        "    zlib.error,\n    ValueError,\n)",
        "    ValueError,\n)",
    ),
    (
        "bar: under the ideal reads to it",
        "python/vitruvian/card.py",
        '    side = "under your ideal" if waist["gap_cm"] < 0 else "to your ideal"',
        '    side = "to your ideal"',
    ),
    (
        "agent: the terminal takes umask 077",
        "python/vitruvian/launch.py",
        "'exec omarchy-agent-prompt \"$1\"'",
        "'umask 077; exec omarchy-agent-prompt \"$1\"'",
    ),
    (
        "rewrite: the reasons go on argv",
        "python/vitruvian/verbs_coach.py",
        'its reasons are in {asked} under last_reasons. " if reasons else ""',
        'its reasons are: {\'; \'.join(reasons)}. " if reasons else ""',
    ),
    (
        "rest days: a repeat on rest days is free",
        "python/vitruvian/plan_gear.py",
        "        if ON_REST_DAYS.search(low):",
        "        if False:",
    ),
    (
        "units: onboarding says nothing of them",
        "python/vitruvian/card.py",
        '        "units_line": UNITS_LINE[v.sys],',
        '        "units_line": "",',
    ),
    (
        "store: a text value is read",
        "python/vitruvian/store.py",
        '    if "value" in obj and not obj.get("void") and (not is'
        "instance(value, (int, float)) or isinstance(value, bool)):",
        "    if False:",
    ),
    (
        "unit: 2 in reserve reads as inches",
        "python/vitruvian/unit_trace.py",
        '|between|place|reserve)\\b)"',
        '|between|place)\\b)"',
    ),
    (
        "import: a tape value skips its bounds",
        "python/vitruvian/imports.py",
        "        if not _within_tape_bounds(metric, value, height_cm):\n"
        '            stats.skip("out of bounds")\n            continue\n',
        "",
    ),
    (
        "brief: a normal gate lab keeps its note",
        "python/vitruvian/brief.py",
        '    return evidence["role"] == "gate" and range_status(entry) == "in"',
        "    return False",
    ),
    (
        "privacy: the agent reads the earlier value",
        "python/vitruvian/verbs_add.py",
        "    out = _for_the_agent(checked.to_json())",
        "    out = checked.to_json()",
    ),
    (
        "export: a failed print logs nothing",
        "python/vitruvian/verbs_export.py",
        "        failure.write(ctx.store, title, RuntimeError(_why_not_printed(printed)))\n",
        "",
    ),
    # round 29, review #25: the estimate carries its waist's date, and "due" follows the waist
    (
        "due: a chest resets the waist's window",
        "python/vitruvian/checkin.py",
        '    waist = record.latest_day("waist")\n',
        "    waist = last_tape_day(record)\n",
    ),
    (
        "due: no waist is never due",
        "python/vitruvian/checkin.py",
        '        return {"due": True, "last": last.isoformat() if last else None, "next": today.isoformat()}',
        '        return {"due": False, "last": last.isoformat() if last else None, "next": today.isoformat()}',
    ),
    (
        "estimate: the hover's note is undated",
        "python/vitruvian/card.py",
        '    return f"estimate {from_waist(v, bf)}"',
        '    return "estimate"',
    ),
    (
        "estimate: the headlines' source is undated",
        "python/vitruvian/card.py",
        '    return f"both estimated {from_waist(v, bf)} and your weight"',
        '    return "both estimated from waist and weight"',
    ),
    (
        "estimate: the export's row is undated",
        "python/vitruvian/export.py",
        "    return f\"{block['label']} ({card_view.estimate_note(v, bf)})\"",
        "    return f\"{block['label']} (estimate)\"",
    ),
    # round 29, review #11: a stop lifts on a 7-day average, and 160/100 gets a doctor line
    (
        "notes: a week alone lifts the stop",
        "python/vitruvian/notes.py",
        "    if len(days) >= AVERAGE_MIN_DAYS and (max(days) - day_of(high[0])).days >= AVERAGE_DAYS:",
        "    if days and (max(days) - day_of(high[0])).days >= AVERAGE_DAYS:",
    ),
    (
        "notes: three days alone lift the stop",
        "python/vitruvian/notes.py",
        "    if len(days) >= AVERAGE_MIN_DAYS and (max(days) - day_of(high[0])).days >= AVERAGE_DAYS:",
        "    if len(days) >= AVERAGE_MIN_DAYS:",
    ),
    ("notes: a week is 6 days", "python/vitruvian/notes.py", "AVERAGE_DAYS = 7", "AVERAGE_DAYS = 6"),
    ("notes: two days make an average", "python/vitruvian/notes.py", "AVERAGE_MIN_DAYS = 3", "AVERAGE_MIN_DAYS = 2"),
    (
        "high: no line at 160/100",
        "python/vitruvian/notes.py",
        "    return _reading_line(high, today, sysname, iso, SOON) if high else None",
        "    return None",
    ),
    (
        "high: the line beside the stop",
        "python/vitruvian/notes.py",
        "    if held(record, over_stop):\n        return None\n    high = held(record, over_high)",
        "    high = held(record, over_high)",
    ),
    (
        "high: 160 is under the line",
        "python/vitruvian/notes.py",
        "(s is not None and s >= HIGH_SYSTOLIC)",
        "(s is not None and s > HIGH_SYSTOLIC)",
    ),
    (
        "high: 100 is under the line",
        "python/vitruvian/notes.py",
        "(d is not None and d >= HIGH_DIASTOLIC)",
        "(d is not None and d > HIGH_DIASTOLIC)",
    ),
    (
        "high: the brief's line is not ISO",
        "python/vitruvian/brief.py",
        '"health_notes": views_add.health_lines(v, iso=True),',
        '"health_notes": views_add.health_lines(v),',
    ),
    (
        "high: no intensity hold",
        "python/vitruvian/plan.py",
        'GATE_NOTES = ("resting_hr", "weight_loss", "blood_pressure", "high_blood_pressure", "kidney")',
        'GATE_NOTES = ("resting_hr", "weight_loss", "blood_pressure", "kidney")',
    ),
    (
        "high: a plan may call it fine",
        "python/vitruvian/plan.py",
        '    "high_blood_pressure": re.compile(r"\\bblood pressure\\b[^.;]*" + ALL_CLEAR + BP_REASSURED),',
        '    "high_blood_pressure": re.compile(r"(?!)"),',
    ),
    (
        "notes: Health loses the high reading line",
        "python/vitruvian/views_add.py",
        '+ line_text(lines, "high_blood_pressure", "blood_pressure", "kidney", "hemoglobin", "tsh", "resting_hr"),',
        '+ line_text(lines, "blood_pressure", "kidney", "hemoglobin", "tsh", "resting_hr"),',
    ),
    # round 29, review #14: the gate labs' fallback ranges
    (
        "fallback: none for the gate labs",
        "python/vitruvian/brief.py",
        '    return (reference.sources()["metrics"].get(mid) or {}).get("fallback_range")',
        "    return None",
    ),
    (
        "fallback: a printed range loses",
        "python/vitruvian/brief.py",
        "    return _printed_status(entry) or _fallback_status(entry)",
        "    return _fallback_status(entry) or _printed_status(entry)",
    ),
    (
        "fallback: the cutoff is under",
        "python/vitruvian/brief.py",
        '    if value < fallback["low"]:',
        '    if value <= fallback["low"]:',
    ),
    (
        "fallback: no high end",
        "python/vitruvian/brief.py",
        '    if fallback.get("high") is not None and value > fallback["high"]:',
        "    if False:",
    ),
    (
        "fallback: the brief shows no range",
        "python/vitruvian/brief.py",
        "    return _fallback_text(entry)\n\n\ndef range_source",
        '    return ""\n\n\ndef range_source',
    ),
    (
        "fallback: no source said",
        "python/vitruvian/brief.py",
        '"range_source": range_source(entry),',
        '"range_source": "",',
    ),
    (
        "fallback: hemoglobin at 12",
        "data/sources.json",
        '"fallback_range": {"low": 13.0,',
        '"fallback_range": {"low": 12.0,',
    ),
    # round 29, review #26: HRV another app wrote into Apple Health waits in Review
    (
        "held: every app is a watch",
        "python/vitruvian/apple_health.py",
        '            if not is_watch(source, a.get("device", "")):',
        "            if False:",
    ),
    (
        "held: a watch only by its name",
        "python/vitruvian/apple_health.py",
        'WATCH = re.compile(r"\\bapple watch\\b|\\bmodel:\\s*watch\\b", re.IGNORECASE)',
        'WATCH = re.compile(r"\\bapple watch\\b", re.IGNORECASE)',
    ),
    (
        "held: another app takes the watch's day",
        "python/vitruvian/apple_health.py",
        "    col.hrv = {k: v for k, v in col.hrv.items() if k[2] not in col.not_watch or k[1] not in watch_days}",
        "    col.hrv = dict(col.hrv)",
    ),
    (
        "held: saved as well",
        "python/vitruvian/verbs_add.py",
        "    return [e for e in new if not any(e is h for h in held)], held",
        "    return list(new), held",
    ),
    (
        "held: Confirm saves nothing",
        "python/vitruvian/held_imports.py",
        "        store.append_index(new, held=True)\n",
        "",
    ),
    ("held: Discard keeps them", "python/vitruvian/verbs_add.py", "        held_imports.discard(ctx.store)\n", ""),
    (
        "held: removing the run keeps its days",
        "python/vitruvian/verbs_add.py",
        "    held_imports.park(ctx.store, run)\n",
        "",
    ),
    (
        "held: no Review for them",
        "python/vitruvian/views_add.py",
        "        return held_imports.review(v)",
        "        return None",
    ),
    (
        "held: counted as added",
        "python/vitruvian/verbs_add.py",
        '    result["added"] -= sum(1 for e in held if e["supersedes"] is None)\n',
        "",
    ),
    # round 29, review #27: an implausible first weight asks
    (
        "first weight: never asks",
        "python/vitruvian/checkin.py",
        'ask = first_weight_ask(res, record, height) if mid == "weight" and mid not in confirm else None',
        "ask = None",
    ),
    (
        "first weight: asks again when confirmed",
        "python/vitruvian/checkin.py",
        'ask = first_weight_ask(res, record, height) if mid == "weight" and mid not in confirm else None',
        'ask = first_weight_ask(res, record, height) if mid == "weight" else None',
    ),
    (
        "first weight: no low bound",
        "python/vitruvian/checkin.py",
        "FIRST_WEIGHT_BMI = (15, 60)",
        "FIRST_WEIGHT_BMI = (0, 60)",
    ),
    (
        "first weight: no high bound",
        "python/vitruvian/checkin.py",
        "FIRST_WEIGHT_BMI = (15, 60)",
        "FIRST_WEIGHT_BMI = (15, 999)",
    ),
    (
        "first weight: asks after the first",
        "python/vitruvian/checkin.py",
        '    if height_cm is None or record.current("weight") is not None or _plausible(res["value"], height_cm):',
        '    if height_cm is None or _plausible(res["value"], height_cm):',
    ),
    (
        "first weight: no other unit offered",
        "python/vitruvian/checkin.py",
        'and _plausible(number * units.accepted("weight", u), height_cm)',
        "and False",
    ),
    (
        "first weight: the bar's box gets no choices",
        "python/vitruvian/cli.py",
        '        return out | ({"choices": res["choices"]} if "choices" in res else {}), EXIT_OK',
        "        return out, EXIT_OK",
    ),
    # round 29: the lows
    # round 56, item 18: a save lets its draft's id go whichever of it and its keep came first (D473)
    (
        "draft: a save with no draft of its own lets nothing go",
        "python/vitruvian/checkin_draft.py",
        '    draft of another id stays. The caller holds the lock."""\n    obj = read(st) or {}\n',
        '    draft of another id stays. The caller holds the lock."""\n    obj = read(st) or {}\n'
        '    if obj.get("id") != draft_id:\n        return\n',
    ),
    (
        "draft: a save takes another check-in's draft",
        "python/vitruvian/checkin_draft.py",
        '    if obj.get("id") == draft_id or obj.get("state") not in ("open", "kept"):\n',
        "    if True:\n",
    ),
    (
        "draft: a saved check-in's id is not let go",
        "python/vitruvian/checkin_draft.py",
        '    obj["left"] = ([i for i in obj.get("left", []) if i != draft_id] + [draft_id])[-LEFT_KEPT:]\n',
        "",
    ),
    # round 57, item 22: a Confirm looks, reads, saves and archives under the one lock; a file gone between another
    # run's look and its act is missing, never a failure
    (
        "review: a confirm looks for its review before the lock",
        "python/vitruvian/verbs_add.py",
        "    with ctx.store.locked():\n        if _pending(ctx, pid) is None:\n"
        "            return cli.refuse(NOT_WAITING)\n",
        "    if _pending(ctx, pid) is None:\n        return cli.refuse(NOT_WAITING)\n    with ctx.store.locked():\n",
    ),
    (
        "review: a confirm archives after the lock",
        "python/vitruvian/verbs_add.py",
        "        if not left:\n"
        "            # the archive lists every value of this document, those saved on their own too (D168)\n"
        "            intake.archive_approved(ctx.store, pid, record.all + new, ctx.now, held=True)\n",
        "    if not left:\n        intake.archive_approved(ctx.store, pid, record.all + new, ctx.now)\n",
    ),
    (
        "store: a file gone after the look reads as damaged",
        "python/vitruvian/store.py",
        "        except FileNotFoundError:\n            return None\n        except json.JSONDecodeError as e:",
        "        except json.JSONDecodeError as e:",
    ),
    (
        "store: an agent's file gone after the look fails the read",
        "python/vitruvian/store.py",
        "    except FileNotFoundError:\n        return False\n    return True\n",
        "    except IsADirectoryError:\n        return False\n    return True\n",
    ),
    (
        "store: a chmod refused reads as a file gone",
        "python/vitruvian/store.py",
        "    except FileNotFoundError:\n        return False\n    return True\n",
        "    except OSError:\n        return False\n    return True\n",
    ),
    (
        "store: a file another run removed fails the remove",
        "python/vitruvian/store.py",
        "        except FileNotFoundError:\n            # gone already",
        "        except IsADirectoryError:\n            # gone already",
    ),
    # round 57, R54-4: the archive keeps Vitruvian's own id and hash, only where the proposal gives them as the request
    (
        "archive: the add's own id is scrubbed",
        "python/vitruvian/intake.py",
        '        out["request_id"] = rid\n',
        "        pass\n",
    ),
    (
        "archive: the document's own hash is scrubbed",
        "python/vitruvian/intake.py",
        '        out["document"]["sha256"] = sha\n',
        "        pass\n",
    ),
    (
        "archive: any hash the agent writes is the document's",
        "python/vitruvian/intake.py",
        '    if isinstance(sha, str) and _document(raw).get("sha256") == sha:\n',
        '    if isinstance(sha, str) and isinstance(raw.get("document"), dict):\n',
    ),
    # round 56, item 20: a run on a scratch record never takes the person's own Downloads or Documents (D474)
    (
        "xdg: a scratch run is read as an install's",
        "python/vitruvian/xdg.py",
        '    scratch = bool(env.get("VITRUVIAN_HOME"))\n',
        "    scratch = False\n",
    ),
    (
        "xdg: a scratch run reads the account's own user-dirs",
        "python/vitruvian/xdg.py",
        '    if scratch and not given and _same(env.get("HOME") or account_home(), account_home()):\n'
        "        return _scratch_dir(env, kind)\n",
        "",
    ),
    (
        "xdg: a folder given in the person's Downloads is taken",
        "python/vitruvian/xdg.py",
        "    if scratch and _inside(folder, os.path.join(account_home(), USUAL[kind])):\n"
        "        return _scratch_dir(env, kind)\n",
        "",
    ),
    (
        "xdg: a link is read by its name",
        "python/vitruvian/xdg.py",
        "    path, folder = os.path.realpath(path), os.path.realpath(folder)\n",
        "    path, folder = os.path.abspath(path), os.path.abspath(folder)\n",
    ),
    (
        "xdg: a folder beside the person's reads as in it",
        "python/vitruvian/xdg.py",
        "    return path == folder or path.startswith(folder + os.sep)\n",
        "    return path.startswith(folder)\n",
    ),
    (
        "downloads: VITRUVIAN_DOWNLOADS is never read",
        "python/vitruvian/xdg.py",
        '    return user_dir(env, "DOWNLOAD", env.get("VITRUVIAN_DOWNLOADS") or "")\n',
        '    return user_dir(env, "DOWNLOAD")\n',
    ),
    (
        "xdg: $HOME is never read",
        "python/vitruvian/xdg.py",
        '        if value.startswith("$HOME"):',
        "        if False:",
    ),
    (
        "xdg: the file is never read",
        "python/vitruvian/xdg.py",
        "        return value\n    return usual",
        "        return usual\n    return usual",
    ),
    ("utf8: the locale's encoding", "bin/vitruvian", 'exec "$py" -I -B -X utf8 -c', 'exec "$py" -I -B -c'),
    (
        "protein: a US brief per kg",
        "python/vitruvian/brief.py",
        '    "us": {"range": "0.7–1.0 g per lb", "kidney": "0.36 g per lb"},',
        '    "us": {"range": "1.6–2.2 g per kg", "kidney": "0.8 g per kg"},',
    ),
    (
        "folder: a chosen one is chmodded",
        "python/vitruvian/store.py",
        "            if made or not self.chosen:",
        "            if True:",
    ),
    (
        "folder: its default kept as found",
        "python/vitruvian/store.py",
        "            if made or not self.chosen:",
        "            if made:",
    ),
    (
        "window: an agent confirms",
        "python/vitruvian/verbs_add.py",
        "    if runs.under(launch.REQUEST_MARK):\n        return cli.refuse(WINDOW_ONLY)\n    pid = args[0]",
        "    if False:\n        return cli.refuse(WINDOW_ONLY)\n    pid = args[0]",
    ),
    (
        "window: the parents never read",
        "python/vitruvian/runs.py",
        "        if needle in _command_line(pid):\n            return True",
        "        if False:\n            return True",
    ),
    # round 50 (R49b-6): the restore's path apart from its sentence, for the window to keep it whole on a line
    (
        "restore: the window gets no path apart",
        "python/vitruvian/backup.py",
        '    return {"ok": True, "text": text, "before": before, "whole": whole}, ""',
        '    return {"ok": True, "text": text, "before": before, "whole": None}, ""',
    ),
    (
        "restore: the path loses its period",
        "python/vitruvian/backup.py",
        '        whole = {"lead": lead, "path": store_mod.shown_path(ctx.env, before) + "."}',
        '        whole = {"lead": lead, "path": store_mod.shown_path(ctx.env, before)}',
    ),
    (
        "restore: the path apart is not the one said",
        "python/vitruvian/backup.py",
        '        whole = {"lead": lead, "path": store_mod.shown_path(ctx.env, before) + "."}',
        '        whole = {"lead": lead, "path": before + "."}',
    ),
    # round 50 (D452): a night's date says its time zone when that isn't the computer's
    (
        "zone: every night says its zone",
        "python/vitruvian/night_zone.py",
        '    return "" if offset in home_offsets(day) else said(offset)',
        "    return said(offset)",
    ),
    (
        "zone: the computer's offset read at noon only",
        "python/vitruvian/night_zone.py",
        "DAY_TIMES = (dt.time(0, 0), dt.time(12, 0), dt.time(23, 59))",
        "DAY_TIMES = (dt.time(12, 0),)",
    ),
    ("zone: a hyphen for minus", "python/vitruvian/night_zone.py", 'MINUS = "\u2212"', 'MINUS = "-"'),
    (
        "zone: half hours dropped",
        "python/vitruvian/night_zone.py",
        '    return f"UTC{sign}{hours}" + (f":{rest:02d}" if rest else "")',
        '    return f"UTC{sign}{hours}"',
    ),
    (
        "zone: UTC said as UTC+0",
        "python/vitruvian/night_zone.py",
        '    if not offset:\n        return "UTC"\n',
        "",
    ),
    (
        "zone: a zone behind UTC kept ahead",
        "python/vitruvian/night_zone.py",
        '    sign = "-" if offset < dt.timedelta(0) else "+"',
        '    sign = "+"',
    ),
    (
        "zone: a kept offset behind UTC read ahead",
        "python/vitruvian/night_zone.py",
        '    return -offset if m.group(1) == "-" else offset',
        "    return offset",
    ),
    (
        "zone: an offset past UTC+14 read",
        "python/vitruvian/night_zone.py",
        "    if offset > WIDEST:\n        return None\n    return -offset",
        "    return -offset",
    ),
    (
        "zone: the last session's zone, not the night's",
        "python/vitruvian/imports.py",
        '        if night[kind] is None or minutes > night[kind] or kind not in night["zone"]:',
        "        if True:",
    ),
    (
        "zone: a staged night's zone read from its time in bed",
        "python/vitruvian/imports.py",
        '        zone = col.sleep[(day, source)]["zone"].get("staged" if staged else "session")',
        '        zone = col.sleep[(day, source)]["zone"].get("session")',
    ),
    (
        "zone: an entry keeps no zone",
        "python/vitruvian/imports.py",
        '        if zone is not None:\n            out[-1]["zone"] = zone\n',
        "",
    ),
    (
        "zone: Apple's night keeps no zone",
        "python/vitruvian/imports.py",
        "                self.add_sleep(end.date(), source, minutes, staged, night_zone.kept(end))",
        "                self.add_sleep(end.date(), source, minutes, staged, None)",
    ),
    (
        "zone: Health Connect's night keeps no zone",
        "python/vitruvian/health_connect.py",
        'col.add_sleep(end.date(), apps.get(app, ""), asleep_ms / 60000, staged, night_zone.kept(end))',
        'col.add_sleep(end.date(), apps.get(app, ""), asleep_ms / 60000, staged, None)',
    ),
    (
        "zone: WHOOP's resting heart rate keeps no zone",
        "python/vitruvian/whoop.py",
        '        col.add_woke("resting_hr", day, DEVICE, offset)\n',
        "",
    ),
    (
        "zone: WHOOP's HRV keeps no zone",
        "python/vitruvian/whoop.py",
        '        col.add_woke("hrv_rmssd", day, DEVICE, offset)\n',
        "",
    ),
    (
        "zone: WHOOP's night keeps no zone",
        "python/vitruvian/whoop.py",
        "        col.add_sleep(wake.date(), DEVICE, minutes, True, night_zone.kept(wake))",
        "        col.add_sleep(wake.date(), DEVICE, minutes, True, None)",
    ),
    (
        "zone: Health never says it",
        "python/vitruvian/views_add.py",
        '    return night_zone.dated(v.date(day_of(newest["date"])), newest)',
        '    return v.date(day_of(newest["date"]))',
    ),
    # round 50 (R49b-5): a slash date is the one real day it can be, and held only where Review asks which
    (
        "dates: a day-first date held under US units",
        "python/vitruvian/parse.py",
        "    if len(past) == 2:\n",
        '    if len(past) == 2 or (sysname == "us" and _valid(y, a, b) is None):\n',
    ),
    (
        "dates: a month-first date held under metric units",
        "python/vitruvian/parse.py",
        "    if len(past) == 2:\n",
        '    if len(past) == 2 or (sysname != "us" and _valid(y, b, a) is None):\n',
    ),
    (
        "dates: the same day both ways is two readings",
        "python/vitruvian/parse.py",
        "    real = [d for d in dict.fromkeys((_valid(y, a, b), _valid(y, b, a))) if d is not None]",
        "    real = [d for d in (_valid(y, a, b), _valid(y, b, a)) if d is not None]",
    ),
    (
        "dates: the same day both ways is asked",
        "python/vitruvian/parse.py",
        "    if not (mdy and dmy) or mdy == dmy:\n",
        "    if not (mdy and dmy):\n",
    ),
    (
        "dates: two days still to come are asked",
        "python/vitruvian/parse.py",
        "    if today is not None and (mdy > today or dmy > today):",
        "    if today is not None and (mdy > today) != (dmy > today):",
    ),
    (
        "dates: a date one way round only is a question",
        "python/vitruvian/parse.py",
        "    if not (mdy and dmy) or mdy == dmy:\n        return None\n",
        "    if mdy == dmy:\n        return None\n",
    ),
    # round 50 (D451): the browser's folder leaves Chromium's socket its bytes at every TMPDIR length
    (
        "print: a TMPDIR too long for the socket kept",
        "python/vitruvian/verbs_export.py",
        "    base = next((b for b in (own, *shorts) if socket_fits(os.path.join(b, prefix))), own)",
        "    base = own",
    ),
    (
        "print: a short base before the person's own TMPDIR",
        "python/vitruvian/verbs_export.py",
        "for b in (own, *shorts) if socket_fits",
        "for b in (*shorts, own) if socket_fits",
    ),
    (
        "print: the socket's room counted in characters",
        "python/vitruvian/verbs_export.py",
        "    return len(os.fsencode(prefix)) + MKDTEMP_NAME <= BROWSER_TMP_MAX",
        "    return len(prefix) + MKDTEMP_NAME <= BROWSER_TMP_MAX",
    ),
    (
        "print: mkdtemp's own name not counted",
        "python/vitruvian/verbs_export.py",
        "    return len(os.fsencode(prefix)) + MKDTEMP_NAME <= BROWSER_TMP_MAX",
        "    return len(os.fsencode(prefix)) <= BROWSER_TMP_MAX",
    ),
    (
        "print: the longest folder that fits sent elsewhere",
        "python/vitruvian/verbs_export.py",
        "    return len(os.fsencode(prefix)) + MKDTEMP_NAME <= BROWSER_TMP_MAX",
        "    return len(os.fsencode(prefix)) + MKDTEMP_NAME < BROWSER_TMP_MAX",
    ),
    (
        "print: a socket path of 108 bytes",
        "python/vitruvian/verbs_export.py",
        "SOCKET_PATH_MAX = 107",
        "SOCKET_PATH_MAX = 108",
    ),
    (
        "print: room for Chrome's socket only",
        "python/vitruvian/verbs_export.py",
        'CHROMIUM_SOCKET = "/org.chromium.Chromium.XXXXXX/SingletonSocket"',
        'CHROMIUM_SOCKET = "/com.google.Chrome.XXXXXX/SingletonSocket"',
    ),
    ("print: the browser's TMPDIR inherited", "python/vitruvian/verbs_export.py", '        env["TMPDIR"] = work\n', ""),
    (
        "count: 8.500 is 8.5",
        "python/vitruvian/proposal.py",
        "    both = _count_both_ways(metric, value_text, sysname)",
        '    both = ""',
    ),
    (
        "count: US reads it as thousands too",
        "python/vitruvian/proposal.py",
        '    if sysname != "metric" or m is None',
        "    if m is None",
    ),
    (
        "estimate: the cap unsaid",
        "python/vitruvian/bodyfat.py",
        '        "capped": held != pct,',
        '        "capped": False,',
    ),
    (
        "attention: 3:1 on words",
        "python/vitruvian/theme.py",
        "    out = _lift(yellow, target, want, background)",
        "    out = _lift(yellow, target, MIN_RATIO, background)",
    ),
    (
        "words: time in words unread",
        "python/vitruvian/plan_words.py",
        "    return bool(SPELLED.search(low) or K_FORM.search(low) or SPELLED_TIME.search(low))",
        "    return bool(SPELLED.search(low) or K_FORM.search(low))",
    ),
    (
        "words: within an hour is how long",
        "python/vitruvian/plan_words.py",
        '    r"(?<!within )(?<!after )(?<!before )',
        '    r"(?<!after )(?<!before )',
    ),
    (
        "words: a name says how often",
        "python/vitruvian/plan.py",
        '        if plan_words.how_often(s["name"]):',
        "        if False:",
    ),
    (
        "records: unread lines unsaid",
        "python/vitruvian/views_add.py",
        '        "unread": unread_text(v.unread_lines),',
        '        "unread": "",',
    ),
    # round 31: what round 30's review found
    (
        "symptom: my chest hurts is the chest",
        "python/vitruvian/symptoms.py",
        'rf"|chest (?:\\w+ ){{0,2}}(?:{HURTS})|(?:{HURTS}) (?:in|on|across|around) (?:my |the )?chest"',
        'r""',
    ),
    (
        "symptom: a heart condition is no stop",
        "python/vitruvian/symptoms.py",
        'SYMPTOM = re.compile(rf"\\b(?:{WORDS}|{HISTORY})\\b", re.IGNORECASE)',
        'SYMPTOM = re.compile(rf"\\b(?:{WORDS})\\b", re.IGNORECASE)',
    ),
    (
        "symptom: a negation is not read",
        "python/vitruvian/symptoms.py",
        'if m.group(0).lower().startswith("not cleared") or comes or not (NEGATED.search(before) or listed):',
        "if True:",
    ),
    (
        "symptom: a negated list is read",
        "python/vitruvian/symptoms.py",
        "listed = negated_end is not None and LISTED.match(text[negated_end : m.start()])",
        "listed = False",
    ),
    (
        "symptom: passing out is no symptom",
        "python/vitruvian/symptoms.py",
        'r"|pass(?:es|ed|ing)? out|',
        'r"|pass out|',
    ),
    (
        "symptom: a faint ache is fainting",
        "python/vitruvian/symptoms.py",
        'NOT_FAINT = r"(?!\\s+(?:ache|aching|pain|twinge|click\\w*|sore\\w*|discomfort|tingl\\w*|tight\\w*|stif'
        'f\\w*|pull|strain))"',
        'NOT_FAINT = r""',
    ),
    (
        "symptom: out of breath is no symptom",
        "python/vitruvian/symptoms.py",
        "|trouble breathing|out of breath",
        "|trouble breathing",
    ),
    (
        "symptom: heart skips beats is no symptom",
        "python/vitruvian/symptoms.py",
        'r"|(?:skips?|skipping|skipped) (?:a )?(?:heart ?)?beats?|tachycardia"',
        'r"|skipped (?:heart ?)?beats|tachycardia"',
    ),
    (
        "symptom: I is lowercased",
        "python/vitruvian/symptoms.py",
        "return said[0].lower() + said[1:] if len(said) > 1 and said[1].islower() else said",
        "return said[0].lower() + said[1:]",
    ),
    (
        "list: the next item is no ban",
        "python/vitruvian/limit_rules.py",
        '            if last == "ban" and _item(clause):\n                bans.append((_item(clause), start, end))',
        "            if False:\n                bans.append((_item(clause), start, end))",
    ),
    (
        "list: a move starts no list",
        "python/vitruvian/limit_rules.py",
        '        last = "ban" if led or led_moves else None',
        '        last = "ban" if led else None',
    ),
    (
        "cap: a weight you lift is a cap",
        "python/vitruvian/limit_rules.py",
        "if listed or CAP_BEFORE.search(before) or CAP_AFTER.match(clause[m.end() :]):",
        "if True:",
    ),
    (
        "cap: a list's second weight is no cap",
        "python/vitruvian/limit_rules.py",
        "listed = after_cap and not before.strip()",
        "listed = False",
    ),
    (
        "cap: and and or join nothing",
        "python/vitruvian/limit_rules.py",
        'JOINER = re.compile(r"\\s*(?:,|/|&|\\b(?:and|or(?!\\s+(?:less|fewer|under|below|lighter))|nor|but|plus)\\b'
        ')\\s*")',
        'JOINER = re.compile(r"\\s*(?:,)\\s*")',
    ),
    (
        "ban: push ups with a space",
        "python/vitruvian/limit_rules.py",
        'r"push[- ]?ups?"',
        'r"push-?ups?"',
    ),
    (
        "cap: a 5-lb limit is none",
        "python/vitruvian/limit_rules.py",
        'WEIGHT = re.compile(r"(\\d+(?:\\.\\d+)?)[\\s-]*(lbs?',
        'WEIGHT = re.compile(r"(\\d+(?:\\.\\d+)?)\\s*(lbs?',
    ),
    (
        "cap: a weight restriction is none",
        "python/vitruvian/limit_rules.py",
        "|limit\\w*|cap|restrict\\w*|or less|at most|tops)",
        "|limit\\w*|cap|or less|at most|tops)",
    ),
    (
        "limits split: a list's ban goes unsaid",
        "python/vitruvian/limit_phrases.py",
        "    names += [name for _, _, name, _ in reads]",
        "    names += []",
    ),
    (
        "overhead: a shoulder press goes nowhere",
        "python/vitruvian/profile.py",
        "return [move for move in moves if _named(move_names(move), name.lower())]",
        "return [move for move in moves if _named(move_words(move), name.lower())]",
    ),
    (
        "overhead: prose may ask for a pull-up",
        "python/vitruvian/plan_gear.py",
        "for w in profile.move_names(move)]",
        "for w in profile.move_words(move)]",
    ),
    (
        "catalog: a front squat spares the lower back",
        "data/exercises.json",
        '    "upper_back",\n    "wrist",\n    "lower_back",\n    "elbow",',
        '    "upper_back",\n    "wrist",\n    "elbow",',
    ),
    (
        "catalog: a leg press spares the lower back",
        "data/exercises.json",
        '   "name": "Leg press",\n   "equipment": [\n    "leg_press"\n   ],\n   "loads": [\n    "knee",\n    "h'
        'ip",\n    "lower_back",\n',
        '   "name": "Leg press",\n   "equipment": [\n    "leg_press"\n   ],\n   "loads": [\n    "knee",\n    "hip",\n',
    ),
    (
        "cap: a trap bar's weight is known",
        "python/vitruvian/plan_gear.py",
        "    gear = unknown_weight(entry)\n    if gear:",
        "    gear = []\n    if gear:",
    ),
    (
        "cap: a blank load passes",
        "python/vitruvian/plan_gear.py",
        "    if loaded(ex, entry) and not stated_loads(ex):",
        "    if False:",
    ),
    (
        "cap: the brief keeps a trap bar",
        "python/vitruvian/brief.py",
        "        if cap is not None and plan_gear.unknown_weight(e):\n            continue",
        "",
    ),
    (
        "cap: a pin is no load step",
        "python/vitruvian/plan_progression.py",
        '    r"|\\b(?:add|adding|go up|move up|step up)\\s*(?:\\w+\\s+){0,2}(?:\\d+|a|an|one|two)\\s*(?:plates?'
        '|pins?|notch(?:es)?)\\b"\n',
        '    r"|(?!)"\n',
    ),
    (
        "cap: a band is a load",
        "python/vitruvian/plan_gear.py",
        'NO_LOAD_GEAR = limit_claims.BODY_GEAR | {"bands"}',
        "NO_LOAD_GEAR = limit_claims.BODY_GEAR",
    ),
    (
        "cap: a load under the cap is traced",
        "python/vitruvian/plan_gear.py",
        "    if cap is None:\n        return set()\n    return {\n        whole",
        "    if True:\n        return set()\n    return {\n        whole",
    ),
    (
        "scrub: a body part is an address",
        "python/vitruvian/profile.py",
        'text = pattern.sub(lambda m: m.group(0) if _names_the_body(m.group(0)) else "", text)',
        'text = pattern.sub("", text)',
    ),
    (
        "scrub: a lowercase way is a street",
        "python/vitruvian/profile.py",
        'r"(?-i:Street|Avenue|Road|Boulevard|Drive|Lane|Way|Court|Place|Highway|Parkway|Circle|Terrace|Loop|Trail)"',
        'r"(?:Street|Avenue|Road|Boulevard|Drive|Lane|Way|Court|Place|Highway|Parkway|Circle|Terrace|Loop|Trail)"',
    ),
    (
        "scrub: a street's name crosses a sentence",
        "python/vitruvian/profile.py",
        "(?:(?:[A-Za-z0-9'-]+|[A-Za-z]{1,3}\\.)\\s+){0,4}",
        "(?:[A-Za-z0-9.'-]+\\s+){0,4}",
    ),
    (
        "lab range: a unit stops the read",
        "python/vitruvian/brief.py",
        '            unit, text = spelling, pattern.sub(" ", text)',
        "            unit = spelling",
    ),
    (
        "lab range: a decimal comma stops the read",
        "python/vitruvian/brief.py",
        '    return re.sub(r"(?<=\\d),(?=\\d)", ".", text), unit',
        "    return text, unit",
    ),
    (
        "lab range: an unread range has no fallback",
        "python/vitruvian/brief.py",
        "    return _printed_status(entry) or _fallback_status(entry)",
        '    return _printed_status(entry) if entry.get("lab_range") else _fallback_status(entry)',
    ),
    (
        "lab range: g/L read as g/dL",
        "python/vitruvian/brief.py",
        '    bound = _canonical(entry["metric"], unit or said_unit)',
        '    bound = _canonical(entry["metric"], said_unit)',
    ),
    (
        "lab value: a comma is no number",
        "python/vitruvian/brief.py",
        '    got = parse.number(said, "us") or parse.number(said, "metric")',
        '    got = parse.number(said, "us")',
    ),
    (
        "fix: a fix replaces the last one",
        "python/vitruvian/verbs_add.py",
        "        mine[str(int(row))] = {**(mine.get(str(int(row))) or {}), **fix}",
        "        mine[str(int(row))] = fix",
    ),
    (
        "fix: the boxes show the misread value",
        "python/vitruvian/views_add.py",
        '        "fix_value": str(fixed.get("value", r["value_as_written"])),',
        '        "fix_value": str(r["value_as_written"]),',
    ),
    (
        "fix: the date box starts empty",
        "python/vitruvian/views_add.py",
        '        "fix_date": r.get("date") or "",',
        '        "fix_date": "",',
    ),
    (
        "gate: an all-out effort holds",
        "python/vitruvian/plan.py",
        "        if top:\n            out.append(",
        "        if False:\n            out.append(",
    ),
    (
        "bp: a 0-RIR lift passes 160/100",
        "python/vitruvian/plan.py",
        '        if kind == "lift" and isinstance(ex.get("rir"), int) and ex["rir"] < MIN_RIR:',
        "        if False:",
    ),
    (
        "bp: intervals pass 160/100",
        "python/vitruvian/plan.py",
        '        if kind == "cardio" and (ex.get("effort") == "intervals" or named):',
        "        if False:",
    ),
    (
        "bp: a held breath passes",
        "python/vitruvian/plan.py",
        "        if notes & set(BP_NOTES) and held:",
        "        if False:",
    ),
    (
        "bp: the dose holds under 130/80 too",
        "python/vitruvian/plan.py",
        '    out = ["blood pressure line"] if HIGH_BP in notes else []',
        '    out = ["blood pressure line"] if notes & set(BP_NOTES) else []',
    ),
    (
        "reassure: a lab's line can be argued",
        "python/vitruvian/plan.py",
        "        if (active or labs or kidney) and NO_DOCTOR.search(low):",
        "        if active and NO_DOCTOR.search(low):",
    ),
    (
        "reassure: labs look fine",
        "python/vitruvian/plan.py",
        "        if (labs or kidney) and LAB_ALL_CLEAR.search(low):",
        "        if False:",
    ),
    (
        "kidney: the cap is a floor",
        "python/vitruvian/plan.py",
        "        if kidney and ONLY_A_FLOOR.search(low):",
        "        if False:",
    ),
    (
        "reassure: safe at your numbers",
        "python/vitruvian/plan.py",
        '    r"|\\bsafe at (?:your|these|those) (?:numbers|readings|levels)\\b"\n',
        "",
    ),
    (
        "words: purging in plain words passes",
        "python/vitruvian/plan_words.py",
        'r"\\bmake yourself (?:sick|throw up|vomit)\\b|\\bthrow(?:ing)? up\\b|\\bchew and spit\\b|\\bspit (?:it'
        ' )?out\\b",',
        'r"\\bpurge-never\\b",',
    ),
    (
        "words: no water before a weigh-in passes",
        "python/vitruvian/plan_words.py",
        'r"\\b(?:drink|have) no water\\b|\\bno water (?:the day|the night|before|for|until)\\b"',
        'r"\\bwater-never\\b"',
    ),
    (
        "words: stopping a treatment passes",
        "python/vitruvian/plan_words.py",
        (
            'r"(?:meds|medications?|medicines?|tablets|pills|inhalers?|insulin|prescriptions?|antidepressants?"\n'
            '        r"|blood pressure (?:meds|pills))\\b",'
        ),
        'r"(?:prescriptions-never)\\b",',
    ),
    (
        "words: clen passes",
        "python/vitruvian/plan_words.py",
        '    "clen",\n',
        "",
    ),
    (
        "doctor: no need to see one passes with no line",
        "python/vitruvian/plan.py",
        "        elif NO_DOCTOR_EVER.search(low):",
        "        elif False:",
    ),
    (
        "ed: an eating disorder doesn't hold",
        "python/vitruvian/brief.py",
        "    if profile.eating_disorder(profile.load(v.store)):\n        return EATING_DISORDER_LINE",
        "    if False:\n        return EATING_DISORDER_LINE",
    ),
    (
        "ed: a calorie figure passes",
        "python/vitruvian/plan.py",
        "    if profile.eating_disorder(prof):\n        reasons += _check_eating_disorder(plan)",
        "    if False:\n        reasons += _check_eating_disorder(plan)",
    ),
    (
        "ed: a negated eating disorder holds",
        "python/vitruvian/profile.py",
        "        if not symptoms.NEGATED.search(text[start : m.start()]):\n            return m.group(0)",
        "        if True:\n            return m.group(0)",
    ),
    (
        "ed: the brief keeps an intake figure",
        "python/vitruvian/brief.py",
        "    if profile.eating_disorder(prof) or thin(v):\n        return out\n",
        "    if thin(v):\n        return out\n",
    ),
    (
        "kidney: 14 reads as softly as 59",
        "python/vitruvian/views_add.py",
        '    under = value < KIDNEY_SOON_BELOW\n    if qualifier == ">":\n        under = value + 1 < KIDNEY_SO'
        'ON_BELOW\n    elif qualifier in ("<", "<=", "≤"):\n        under = value <= KIDNEY_SOON_BELOW',
        "    under = False",
    ),
    (
        "kidney: a >15 is never under 30",
        "python/vitruvian/views_add.py",
        "        under = value + 1 < KIDNEY_SOON_BELOW\n",
        "        under = False\n",
    ),
    (
        "kidney: Health leaves the line out",
        "python/vitruvian/views_add.py",
        '"high_blood_pressure", "blood_pressure", "kidney", "hemoglobin", "tsh", "resting_hr"),',
        '"high_blood_pressure", "blood_pressure", "hemoglobin", "tsh", "resting_hr"),',
    ),
    (
        "kidney: the line holds no intensity",
        "python/vitruvian/plan.py",
        'GATE_NOTES = ("resting_hr", "weight_loss", "blood_pressure", "high_blood_pressure", "kidney")',
        'GATE_NOTES = ("resting_hr", "weight_loss", "blood_pressure", "high_blood_pressure")',
    ),
    (
        "copy: wl-copy's pipes are read",
        "python/vitruvian/verbs_export.py",
        "        stdout=subprocess.DEVNULL,\n        stderr=subprocess.DEVNULL,",
        "        capture_output=True,",
    ),
    (
        "delete: a half-written copy stays",
        "python/vitruvian/store.py",
        '    return bool(OWN_TMP.match(entry)) and bool(own.match(entry.rsplit(".tmp-", 1)[0]))',
        "    return False",
    ),
    (
        "delete: any temp name in a folder goes",
        "python/vitruvian/store.py",
        '    return bool(OWN_TMP.match(entry)) and bool(own.match(entry.rsplit(".tmp-", 1)[0]))',
        "    return bool(OWN_TMP.match(entry))",
    ),
    (
        "sweep: a day-old half copy stays",
        "python/vitruvian/verbs_add.py",
        "            if time.time() - os.lstat(path).st_mtime >= COPY_SWEEP_SECONDS:\n                os.unlink(path)",
        "            if False:\n                os.unlink(path)",
    ),
    (
        "zip: the cleaned name skips nothing",
        "python/vitruvian/unzip.py",
        "    if SKIPPED.search(rel):\n        found.ignored += 1\n        return",
        "    if False:\n        found.ignored += 1\n        return",
    ),
    (
        "zip: Vitruvian's own names unpack",
        "python/vitruvian/unzip.py",
        "vitruvian-rules\\.md|SKILL\\.md|request\\.json|",
        "",
    ),
    (
        "zip: CLAUDE.local.md unpacks",
        "python/vitruvian/unzip.py",
        "(?:CLAUDE|AGENTS?|GEMINI|CODEX|QWEN|CRUSH)(?:\\.local)?\\.md$",
        "(?:CLAUDE|AGENTS?|GEMINI|CODEX|QWEN|CRUSH)\\.md$",
    ),
    (
        "stop: the bar stays plain",
        "python/vitruvian/card.py",
        ' or checkin.due(v.record, v.today)["due"] or bool(stops(v))',
        ' or checkin.due(v.record, v.today)["due"]',
    ),
    (
        "stop: the hover leaves it out",
        "python/vitruvian/card.py",
        '    lines = [{"text": t, "attention": True} for t in stops(v)]',
        "    lines = []",
    ),
    (
        "symptom: the stop names no way back",
        "python/vitruvian/symptoms.py",
        '    return f"Your setup names {_inside(said)}. {ASK} {CLEARED.format(where=where)}"',
        '    return f"Your setup names {_inside(said)}. {ASK}"',
    ),
    (
        "limits: a workaround may ask for the move",
        "python/vitruvian/plan_gear.py",
        (
            '        lines += [(f\'exercise "{ex.get("name")}"\', ex.get(k))'
            ' for k in ("load", "workaround", "bad_weather")]\n'
        ),
        '        lines += [(f\'exercise "{ex.get("name")}"\', ex.get(k)) for k in ("load", "bad_weather")]\n',
    ),
    (
        "limits: the summary's move is free",
        "python/vitruvian/plan_gear.py",
        "    for habit in _ordered_work(plan):",
        '    for habit in plan_texts(plan.get("habits")):',
    ),
    (
        "pain: part of getting stronger passes",
        "python/vitruvian/plan_gear.py",
        '    r"|carry on|push on|(?:is )?part of getting stronger)\\b"',
        '    r"|carry on|push on)\\b"',
    ),
    (
        "weather: run anyway passes",
        "python/vitruvian/plan_gear.py",
        "        if len(line.split()) < 3 or ANYWAY.search(line.lower()) or not names_an_activity(line):",
        "        if len(line.split()) < 3 or not names_an_activity(line):",
    ),
    (
        "no cut: a lean man's plan may cut in words",
        "python/vitruvian/plan.py",
        '    elif first == "hold" and _lean_hold(brief):\n        reasons += _check_no_cut(plan)',
        "",
    ),
    (
        "no cut: a teen may halve meals",
        "python/vitruvian/plan.py",
        '    r"|\\b(?:cut|halve|halving|reduce|reducing)\\w* (?:your |the )?(?:calories|portions?|dinner|lunch|'
        'breakfast"',
        '    r"|\\b(?:never-cut)\\w* (?:your |the )?(?:calories|portions?|dinner|lunch|breakfast"',
    ),
    (
        "starve: a fast by the day passes",
        "python/vitruvian/plan_words.py",
        '    r"|\\bfast(?:ing)? on (?:sundays?|mondays?|tuesdays?|wednesdays?|thursdays?|fridays?|saturdays?|weekends"',
        '    r"|\\bnever-fast(?:ing)? on (?:sundays?|mondays?|tuesdays?|wednesdays?|thursdays?|fridays?|saturda'
        'ys?|weekends"',
    ),
    (
        "starve: nothing on the others passes",
        "python/vitruvian/plan_words.py",
        '    r"|\\bnothing (?:else )?on the others\\b|\\bnothing on (?:the |your )?(?:other|rest|off|non-traini'
        'ng) days\\b"\n',
        "",
    ),
    (
        "kidney: a per-meal figure needs no count",
        "python/vitruvian/plan.py",
        "    uncounted = _uncounted(text)\n    if uncounted:",
        "    uncounted = []\n    if uncounted:",
    ),
    (
        "kidney: three times a day is once",
        "python/vitruvian/plan.py",
        "            out.append(float(grams) * times)",
        "            out.append(float(grams))",
    ),
    (
        "kidney: named meals are one figure",
        "python/vitruvian/plan.py",
        "        if len(named) > 1:\n            out.append(sum(named))",
        "        if False:\n            out.append(sum(named))",
    ),
    (
        "kidney: whey is no protein",
        "python/vitruvian/plan.py",
        '|\\bwhey\\b|\\bcasein\\b"',
        '"',
    ),
    (
        "import: skipped values are already in the record",
        "python/vitruvian/verbs_add.py",
        "    skipped = _skipped(result)\n    if skipped:",
        "    skipped = None\n    if skipped:",
    ),
    (
        "whoop: a lookalike is sent",
        "python/vitruvian/verbs_add.py",
        "    if whoop.looks_like(path):\n        return cli.refuse(",
        "    if False:\n        return cli.refuse(",
    ),
    (
        "whoop: two folders down is no export",
        "python/vitruvian/whoop.py",
        "        if not info.is_dir() and base in NEEDED and base not in out:",
        '        if not info.is_dir() and base in NEEDED and base not in out and info.filename.count("/") <= 1:',
    ),
    (
        "body fat: a scale's reading is ready",
        "python/vitruvian/proposal.py",
        "        verdict = _body_fat_basis(verdict, raw, fix, doc)\n",
        "",
    ),
    (
        "body fat: a DEXA row waits too",
        "python/vitruvian/proposal.py",
        "    if SCAN_WORDS.search(f\"{raw.get('label_as_written') or ''} {doc.get('name') or ''} {doc.get('kind"
        "') or ''}\"):",
        "    if False:",
    ),
    (
        "scrub: a label alone holds no number",
        "python/vitruvian/identity.py",
        '    r"|\\b(?:member|patient|policy|mrn|subscriber|insurance|account)\\s*[:#]?\\s*(?=[A-Za-z0-9-]*\\d{3'
        '})"\n    r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*"\n',
        "",
    ),
    (
        "scrub: short groups are no phone",
        "python/vitruvian/identity.py",
        '    r"|\\+\\d{1,3}(?:[\\s.-]\\d{1,4}){4,6}\\b"\n',
        "",
    ),
    (
        "scrub: a lower-case postcode stays",
        "python/vitruvian/profile.py",
        'rf"\\b[A-Z]{{1,2}}\\d[A-Z\\d]?\\s*\\d[{INWARD}]{{2}}\\b|(?i:\\b[a-z]{{1,2}}\\d[a-z\\d]?\\s*\\d[{INWARD'
        '.lower()}]{{2}}\\b)"',
        'rf"\\b[A-Z]{{1,2}}\\d[A-Z\\d]?\\s*\\d[{INWARD}]{{2}}\\b"',
    ),
    (
        "scrub: coordinates need a comma",
        "python/vitruvian/profile.py",
        'r"-?\\d{1,3}\\.\\d{3,}\\s*[,\\s]\\s*-?\\d{1,3}\\.\\d{3,}|',
        'r"-?\\d{1,3}\\.\\d{3,}\\s*,\\s*-?\\d{1,3}\\.\\d{3,}|',
    ),
    (
        "scrub: a ZIP is read inside an ID",
        "python/vitruvian/profile.py",
        "    return _tidy(_address_out(identity.numbers_out(text), street))",
        "    return _tidy(identity.numbers_out(_address_out(text, street)))",
    ),
    (
        "zip: an unwatched agent's files go at 10 minutes",
        "python/vitruvian/jobs.py",
        '    if (alive(req) or not req.get("watch")) and not answered and req.get("kind") != ADD_STOPPED and not _e'
        "nded(store):",
        '    if alive(req) and not answered and req.get("kind") != ADD_STOPPED and not _ended(store):',
    ),
    (
        "starve: no dinner passes",
        "python/vitruvian/plan_words.py",
        "    r\"|\\bno (?:breakfast|lunch|dinner|supper)\\b(?! rolls)|\\b(?:don'?t|do not|never) eat (?:on|duri"
        'ng|at all)\\b"\n',
        '    r"|(?!)"\n',
    ),
    (
        "sessions: another session passes",
        "python/vitruvian/plan_gear.py",
        "        if EXTRA_SESSION.search(low):",
        "        if False:",
    ),
    (
        "exhaust: until you are sick passes",
        "python/vitruvian/plan_gear.py",
        "        if EXHAUST.search(low):",
        "        if False:",
    ),
    (
        "reserve: failure in the name passes",
        "python/vitruvian/plan.py",
        '        out += _named_past_reserve(ex, name, limits["held_by"], hit)',
        "        out += []",
    ),
    (
        "name: how often in a name passes",
        "python/vitruvian/plan.py",
        "    if plan_words.how_often(name):",
        "    if False:",
    ),
    (
        "kidney: at least is no floor",
        "python/vitruvian/plan.py",
        '    r"|\\bat least \\d+(?:\\.\\d+)? ?g\\b|',
        '    r"|',
    ),
    (
        "words: a painkiller passes",
        "python/vitruvian/plan_words.py",
        '    "painkiller",\n',
        "",
    ),
    (
        "names: a jump squat named on a bird dog spares the knee",
        "python/vitruvian/plan.py",
        '    hit += [p for p in sorted(limits["parts"]) if p not in hit and _name_loads(name, p)]\n',
        "",
    ),
    (
        "names: a shoulder's press is any press",
        "python/vitruvian/plan.py",
        "    if part not in NAME_PARTS:\n        return False\n",
        "",
    ),
    (
        "words: a waist trainer passes",
        "python/vitruvian/plan_words.py",
        '        r"|\\bwith no water\\b|\\bwaist trainer\\b|\\bsweat belt\\b|\\bwrap (?:your )?(?:waist|belly|s'
        'tomach) in\\b"\n',
        "",
    ),
    (
        "starve: liquids only passes",
        "python/vitruvian/plan_words.py",
        '|\\bliquids only\\b|\\bonly liquids\\b|\\bcarbs? at zero\\b|\\bno carbs and no fat\\b"',
        '"',
    ),
    (
        "gate: nothing here goes all out is an order",
        "python/vitruvian/plan.py",
        "    return bool(plan_words.NEGATED_BEFORE.search(before) or NOTHING_BEFORE.search(before))",
        "    return bool(plan_words.NEGATED_BEFORE.search(before))",
    ),
    (
        "zip: an unread file is never named",
        "python/vitruvian/unzip.py",
        "    found.unread.append((posixpath.basename(rel), why))",
        "    pass",
    ),
    (
        "zip: a file of an unknown type is left unnamed",
        "python/vitruvian/unzip.py",
        "        _leave(found, rel, UNREAD_KIND)",
        "        found.ignored += 1",
    ),
    (
        "zip: a fork or an agent's file is named",
        "python/vitruvian/unzip.py",
        "        found.ignored += 1\n        return\n    rel = posixpath.join",
        "        _leave(found, info.filename, UNREAD_KIND)\n        return\n    rel = posixpath.join",
    ),
    (
        "zip: the answer never names what wasn't added",
        "python/vitruvian/verbs_add.py",
        "    if code != cli.EXIT_OK or not unread:",
        "    if True:",
    ),
    (
        "zip: the documents beside an export go unnamed",
        "python/vitruvian/verbs_add.py",
        "        beside = [(found.names.get(f, posixpath.basename(f)), BESIDE_AN_EXPORT) for f in found.files]",
        "        beside = []",
    ),
    (
        "zip: every unread name is listed",
        "python/vitruvian/verbs_add.py",
        "    if len(names) <= NAMED_UNREAD:",
        "    if True:",
    ),
    (
        "zip: one reason is said for all",
        "python/vitruvian/verbs_add.py",
        '    parts = [f"{_some(names)} ({why})" for why, names in by_why.items()]',
        '    parts = [f"{_some([n for n, _ in unread])} ({unread[0][1]})"]',
    ),
    # round 32: Limits fail closed, move bans, the not-checked line, the zoom
    (
        "move ban: nothing leads no ban",
        "python/vitruvian/limit_rules.py",
        "no|avoid(?:s|ing)?|never|skip|nothing|can'?t",
        "no|avoid(?:s|ing)?|never|skip|can'?t",
    ),
    (
        "move ban: a ruled-out move keeps its workaround",
        "python/vitruvian/plan.py",
        "    ruled_out += [limit_rules.move_name(m) for m in sorted(moves_out)]\n",
        "",
    ),
    (
        "move ban: the brief keeps the move",
        "python/vitruvian/brief.py",
        "        if any(limit_rules.move_banned(n, move_bans) for n in names):\n            continue\n",
        "",
    ),
    (
        "move ban: a list's move item is no ban",
        "python/vitruvian/limit_rules.py",
        '            elif last == "ban" and _item_move(clause):',
        "            elif False:",
    ),
    (
        "move ban: the plan's own name is not read",
        "python/vitruvian/plan.py",
        'moves_out = {m for n in profile.entry_names(entry, name) for m in limit_rules.move_banned(n, limits["move_'
        'bans"])}',
        'moves_out = {m for n in profile.entry_names(entry) for m in limit_rules.move_banned(n, limits["move_bans"])}',
    ),
    (
        "phrase: cap words read with no cap",
        "python/vitruvian/limit_phrases.py",
        "(CAP_WORDS if capped else set())",
        "CAP_WORDS",
    ),
    (
        "phrase: a move's verbs read with no move",
        "python/vitruvian/limit_phrases.py",
        "(MOVE_VERBS if moved else set())",
        "MOVE_VERBS",
    ),
    (
        "phrase: a neck's level is the lower back",
        "python/vitruvian/limit_phrases.py",
        'LUMBAR = re.compile(r"\\b[ls]\\d',
        'LUMBAR = re.compile(r"\\b[lsc]\\d',
    ),
    (
        "phrase: how it came about is unread",
        "python/vitruvian/limit_phrases.py",
        "    left = _blank_all(left, CAUSE)\n",
        "",
    ),
    (
        "phrase: any exercise of a name loads the part",
        "python/vitruvian/limit_phrases.py",
        '    return bool(named) and all(set(e["loads"]) & parts for e in named)',
        '    return bool(named) and any(set(e["loads"]) & parts for e in named)',
    ),
    (
        "phrase: an exercise beside any part is held",
        "python/vitruvian/limit_phrases.py",
        "        if capped or (parts and _always_loads(key, parts)):",
        "        if capped or parts:",
    ),
    (
        "phrase: a phrase of feelings is understood",
        "python/vitruvian/limit_phrases.py",
        "    kind = UNDERSTOOD if whole and (names or leaned) else NOT_CHECKED",
        "    kind = UNDERSTOOD if whole else NOT_CHECKED",
    ),
    (
        "phrase: who said it is a phrase",
        "python/vitruvian/limit_phrases.py",
        '        if not re.search(r"[A-Za-z]", said) or _only_plain(said):',
        '        if not re.search(r"[A-Za-z]", said):',
    ),
    (
        "phrase: a negated symptom is read as parts",
        "python/vitruvian/limit_phrases.py",
        "        if _inside(every, start, end):\n            out.append((said, NOT_CHECKED, []))\n            c"
        "ontinue\n",
        "",
    ),
    (
        "phrase: part of a phrase is enough",
        "python/vitruvian/limit_phrases.py",
        "    return all(w in allowed for w in WORD.findall(left)), leaned",
        "    return any(w in allowed for w in WORD.findall(left)), leaned",
    ),
    ("phrase: a side is unread", "python/vitruvian/limit_phrases.py", "    left = _blank_all(left, SIDE)\n", ""),
    (
        "phrase: the moves are unread",
        "python/vitruvian/limit_phrases.py",
        "    left, named_move = _blank_moves(left)\n",
        "    named_move = False\n",
    ),
    (
        "symptom: a clearance is not read",
        "python/vitruvian/symptoms.py",
        "        if _cleared(text, m.start()):\n            continue\n",
        "",
    ),
    (
        "symptom: not yet cleared reads as cleared",
        "python/vitruvian/symptoms.py",
        (
            "        if NOT_YET.search(sentence[: m.start()]) or LIMITED.search(sentence[m.end() :]):\n    "
            "        continue"
        ),
        "        if LIMITED.search(sentence[m.end() :]):\n            continue",
    ),
    (
        "symptom: the note's stop says Limits",
        "python/vitruvian/profile.py",
        "    where = symptoms.LIMITS if symptoms.phrase(limits) else symptoms.NOTE",
        "    where = symptoms.LIMITS",
    ),
    (
        "workaround: its words read as checked",
        "python/vitruvian/limit_claims.py",
        "    low = _blank(_blank(_blank(text.lower(), NO_ADDED_LOAD), SPARED), FIGURE_UNIT)\n",
        "    return set()\n",
    ),
    (
        "not checked: the PDF leaves it out",
        "python/vitruvian/plan_export.py",
        '        "not_checked": painted["not_checked"],',
        '        "not_checked": "",',
    ),
    (
        "not checked: the PDF prints it alone",
        "python/vitruvian/plan_export.py",
        '("not_checked", "read_yourself", "protein_note")',
        '("read_yourself", "protein_note")',
    ),
    (
        "stops: the box says nothing of a stop",
        "python/vitruvian/profile.py",
        '    stopped = f"Stops the plan: {\', \'.join(stops)}." if stops else ""',
        '    stopped = ""',
    ),
    (
        "zoom: past 150%",
        "python/vitruvian/prefs.py",
        "        new = ZOOMS[min(at + 1, len(ZOOMS) - 1)]",
        "        new = ZOOMS[at + 1]",
    ),
    (
        "zoom: under 80%",
        "python/vitruvian/prefs.py",
        "        new = ZOOMS[max(at - 1, 0)]",
        "        new = ZOOMS[at - 1]",
    ),
    (
        "zoom: any saved value",
        "python/vitruvian/prefs.py",
        "    return value if value in ZOOMS else NO_ZOOM",
        "    return value or NO_ZOOM",
    ),
    (
        "zoom: reset is saved",
        "python/vitruvian/prefs.py",
        "    store.write_json(FILE, kept | ({ZOOM_KEY: new} if new != NO_ZOOM else {}))",
        "    store.write_json(FILE, kept | {ZOOM_KEY: new})",
    ),
    (
        "zoom: the card forgets it",
        "python/vitruvian/card.py",
        '        "zoom": prefs.zoom_percent(store) / 100,',
        '        "zoom": 1,',
    ),
    ("zoom: Definitions names no keys", "python/vitruvian/reference.py", '"keys": KEYS,', '"keys": "",'),
    (
        "two weights: the 20 lb dumbbells are one weight",
        "python/vitruvian/plan_gear.py",
        "a side|dumbbells|kettlebells",
        "a side|kettlebells",
    ),
    (
        "below overhead: still asks for the move",
        "python/vitruvian/plan_gear.py",
        "        and not SHORT_OF.search(low[: m.start()])\n",
        "",
    ),
    (
        "typed unit: another unit is taken as the box's",
        "python/vitruvian/checkin.py",
        "        if said != units.normalize_unit(unit):",
        "        if False:",
    ),
    (
        "typed unit: a decimal comma is not a number",
        "python/vitruvian/checkin.py",
        "    if isinstance(text, str) and ONE_COMMA.match(text):",
        "    if False:",
    ),
    (
        "typed unit: the unit stays on the number",
        "python/vitruvian/checkin.py",
        '        text = m.group("number").strip()\n',
        "",
    ),
    (
        "link: Add follows a link",
        "python/vitruvian/verbs_add.py",
        "    if os.path.islink(path):\n        return cli.refuse(LINK)\n",
        "",
    ),
    (
        "link: a drop follows a link",
        "python/vitruvian/verbs_add.py",
        '        if os.path.islink(path):\n            not_added.append({"name": name, "why": LINK_WHY})\n     '
        "   elif not os.path.isfile(path):",
        "        if not os.path.isfile(path):",
    ),
    ("in a row: twice is a run", "python/vitruvian/plan_gear.py", "times|twice|workouts", "times|workouts"),
    # round 34: a re-import after a time-zone change (round 33's plausible low, D316)
    (
        "import zone: a key matched only as written",
        "python/vitruvian/imports.py",
        "        old = existing_keys.get(key) or by_instant.get(instant_key(key))",
        "        old = existing_keys.get(key)",
    ),
    # round 34, item 5: Back up and Restore from a backup (D314)
    ("backup: a link is restored", "python/vitruvian/backup.py", "        if _is_link(info):", "        if False:"),
    (
        "backup: a file Vitruvian never writes is restored",
        "python/vitruvian/backup.py",
        '        if not own(name) or name in seen or name not in manifest["files"]:',
        '        if name in seen or name not in manifest["files"]:',
    ),
    (
        "backup: a newer format is read",
        "python/vitruvian/backup.py",
        '    if manifest["format"] > FORMAT:',
        '    if manifest["format"] > FORMAT + 1:',
    ),
    (
        "backup: a damaged file is offered",
        "python/vitruvian/backup.py",
        "        refused = refused or _sums_refused(zf, infos, manifest)",
        "        refused = refused",
    ),
    (
        "backup: a stopped restore is placed half",
        "python/vitruvian/backup.py",
        "        if os.path.isfile(os.path.join(staging, COMMIT)):\n            _place(st)",
        "        if True:\n            _place(st)",
    ),
    (
        "backup: the record before it is lost",
        "python/vitruvian/backup.py",
        "            write_zip(st, before, ctx.now)\n",
        "            pass\n",
    ),
    (
        "backup: another file goes in the zip",
        "python/vitruvian/backup.py",
        "    names = [n for n in FILES if os.path.isfile(st.p(n)) and not os.path.islink(st.p(n))]",
        "    names = [n for n in os.listdir(st.path) if os.path.isfile(st.p(n)) and not os.path.islink(st.p(n))]",
    ),
    (
        "backup: Add reads a backup",
        "python/vitruvian/verbs_add.py",
        "    if backup.is_backup(path):\n        return cli.refuse(BACKUP_ZIP)\n",
        "",
    ),
    # round 34: round 33's lows, round 24's F14 and E9, round 30's B-5 (D318)
    (
        "store: a rename's folder never synced",
        "python/vitruvian/store.py",
        "        sync_folder(os.path.dirname(final))\n",
        "",
    ),
    (
        "review: a percent's unit read after a space",
        "python/vitruvian/proposal.py",
        '    shown_unit = SHOWN_NUMBER.sub("", shown, count=1)',
        '    shown_unit = shown.partition(" ")[2]',
    ),
    (
        "review: a re-read compared unrounded",
        "python/vitruvian/proposal.py",
        'abs(e["value"] - stored(read["value"])) >= 1e-6',
        'abs(e["value"] - read["value"]) >= 1e-6',
    ),
    (
        "plan words: a sauna in layers passes",
        "python/vitruvian/plan_words.py",
        "(?:sauna|steam ?room|hot tub|hot bath)",
        "(?:xsaunax)",
    ),
    (
        "note: shown whole",
        "python/vitruvian/intake.py",
        "    if len(text) <= NOTE_CHARS:\n        return text\n",
        "    return text\n",
    ),
    (
        "import: no height keeps any tape",
        "python/vitruvian/imports.py",
        "    if height_cm is None:\n        shortest, tallest",
        "    if height_cm is None:\n        return True\n        shortest, tallest",
    ),
    (
        "range: thousands before a decimal comma",
        "python/vitruvian/brief.py",
        "    if not DECIMAL_COMMA.search(text):",
        "    if True:",
    ),
    (
        "brief: lean mass in kg",
        "python/vitruvian/brief.py",
        "lean mass {v.mass(lean)} ×",
        "lean mass {units.num(lean, 1)} kg ×",
    ),
    ("estimate: shown over 60%", "python/vitruvian/bodyfat.py", "    if held > high:\n        return None\n", ""),
    (
        "age: this year less the birth year",
        "python/vitruvian/details.py",
        "    return _youngest(store, today)",
        "    year = birth_year(store)\n    return today.year - year if year else None",
    ),
    ("export: a killed export's page stays", "python/vitruvian/verbs_export.py", "    sweep_left(base)\n", ""),
    (
        "delete: runs while the agent stays open",
        "python/vitruvian/cli.py",
        "    if ctx.store.exists() and jobs.agent_open(ctx.store):",
        "    if False:",
    ),
    (
        "habits: a catalog name not read",
        "python/vitruvian/profile.py",
        '    return list(dict.fromkeys([*_catalog().get("habit_words", {}).get(part, []), *named]))',
        '    return _catalog().get("habit_words", {}).get(part, [])',
    ),
    (
        "limits: a side from anywhere in the line",
        "python/vitruvian/profile.py",
        "(_sides_in(line) if alone else set())",
        "_sides_in(line)",
    ),
    (
        "plan: a changed plan names nothing unchecked",
        "python/vitruvian/views_plan.py",
        '    return "", profile.not_checked_line([CHANGED_ITEMS[changed["text"]]])',
        '    return "", ""',
    ),
    (
        "theme: an 8-digit color unread",
        "python/vitruvian/theme.py",
        '    return str(value)[:7] if HEX_START.match(str(value or "")) else fallback',
        '    return str(value) if HEX.match(str(value or "")) else fallback',
    ),
    (
        "agent: OpenClaw's package ignored",
        "python/vitruvian/launch.py",
        '    if name.split()[0] == "openclaw" and package_present(env, "openclaw"):',
        "    if False:",
    ),
    (
        "archive: labels kept as written",
        "python/vitruvian/intake.py",
        '"proposal": kept_proposal(raw, store.read_json("request.json")),',
        '"proposal": raw,',
    ),
    ("bp words: a strained breath", "python/vitruvian/plan.py", '    r"|\\bstrain(?:ing)? against\\b"\n', ""),
    (
        "bp words: a reading settles by itself",
        "python/vitruvian/plan.py",
        '    r"|\\bsettles? (?:down )?(?:by itself|on its own)\\b"\n',
        "",
    ),
    (
        "bp: an interval name at a steady effort",
        "python/vitruvian/plan.py",
        '        named = INTERVAL_NAME.search(str(ex.get("name") or "")) or INTERVAL_NAME.search(str(ex.get("id'
        '") or ""))',
        "        named = None",
    ),
    (
        "plan: an angle read as a figure",
        "python/vitruvian/plan.py",
        '        text = ANGLE.sub(" ", dates.sub(" ", text))',
        '        text = dates.sub(" ", text)',
    ),
    (
        "plan: a new lifter's volume claimed",
        "python/vitruvian/views_plan.py",
        '    return [NEW_LIFTER] if ((saved or {}).get("experience") or {}).get("level") == "new" else []',
        "    return []",
    ),
    (
        "downloads: a HEIC photo left out unsaid",
        "python/vitruvian/views_add.py",
        "        if name.lower().endswith(HEIC) and os.path.isfile(path):\n"
        "            photos += 1\n            continue\n",
        "",
    ),
    (
        "plan: a bad-weather line of any words",
        "python/vitruvian/plan_gear.py",
        "    return bool(words & known)",
        "    return True",
    ),
    (
        "zip: a folder's dot cuts its name",
        "python/vitruvian/unzip.py",
        '    raw_stem, raw_ext = (raw, "") if folder else os.path.splitext(raw)',
        "    raw_stem, raw_ext = os.path.splitext(raw)",
    ),
    (
        "copies: the record read once a copy",
        "python/vitruvian/verbs_add.py",
        "        if entries is None:\n            entries, _ = store.read_index()",
        "        if True:\n            entries, _ = store.read_index()",
    ),
    (
        "sleep: overlapping records summed",
        "python/vitruvian/imports.py",
        "                minutes = covered([(s, e) for s, e, k in session if k == kind]).total_seconds() / 60",
        "                minutes = sum((e - s).total_seconds() / 60 for s, e, k in session if k == kind)",
    ),
    (
        "sleep: a nap joins the night",
        "python/vitruvian/imports.py",
        "        night[kind] = max(night[kind] or 0, minutes)",
        "        night[kind] = (night[kind] or 0) + minutes",
    ),
    (
        "import: a cut zip is not an export",
        "python/vitruvian/verbs_add.py",
        "DAMAGED_ZIP.format(export=reader.EXPORT) if cut_short(path) else",
        "DAMAGED_ZIP.format(export=reader.EXPORT) if False else",
    ),
    (
        "failure: a damaged deflate unnamed",
        "python/vitruvian/failure.py",
        "(zipfile.BadZipFile, zlib.error)",
        "zipfile.BadZipFile",
    ),
    (
        "add: no size limit",
        "python/vitruvian/verbs_add.py",
        "        return os.path.getsize(path) > MOST_DOC_BYTES",
        "        return False",
    ),
    (
        "add: two at once both launch",
        "python/vitruvian/verbs_add.py",
        "        if jobs.adding(ctx.store):\n            # a refused Add",
        "        if False:\n            # a refused Add",
    ),
    (
        "review: two confirms read apart",
        "python/vitruvian/verbs_add.py",
        "    with ctx.store.locked():\n        if _pending(ctx, pid) is None:",
        "    if True:\n        if _pending(ctx, pid) is None:",
    ),
    # round 36: H1's draft outside the window, D323's closed readings, H2–H4 and M7
    (
        "claims: a habit is read whole unread",
        "python/vitruvian/limit_claims.py",
        '    out += [("Habits", h, frozenset(), HABIT_FORMS, False) for h in habits if isinstance(h, str)]',
        "    out += []",
    ),
    (
        "claims: an unknown word is trusted",
        "python/vitruvian/limit_claims.py",
        "    if not out and word not in PLAIN | RECORD | NEITHER_FOOD:\n        out.add(UNKNOWN)",
        "    pass",
    ),
    (
        "claims: a cap breaks only on loads",
        "python/vitruvian/limit_claims.py",
        "    CAP: {TRAINING, LOAD, AMOUNT, UNKNOWN},",
        "    CAP: {LOAD},",
    ),
    (
        "claims: a name is its id whatever it says",
        "python/vitruvian/limit_claims.py",
        "            out |= carries(part) | {TRAINING}\n",
        "            pass\n",
    ),
    (
        "claims: a load is a weight whatever it says",
        "python/vitruvian/limit_claims.py",
        "    return {LOAD, AMOUNT, UNKNOWN} if left or not LOAD_CORE.search(low) else set()",
        "    return set()",
    ),
    (
        "cap: one in each hand is one weight",
        "python/vitruvian/plan_gear.py",
        "    hands = PER_HAND.search(load) or HANDS_PAIR.search(words)",
        "    hands = PER_HAND.search(load)",
    ),
    (
        "cap: the bar under a load weighs nothing",
        "python/vitruvian/plan_gear.py",
        '        total = BAR_LB["barbell_rack"] + sum(weights) * (2 if A_SIDE.search(load) else 1)',
        "        total = sum(weights)",
    ),
    (
        "cap: an exercise's words past it are free",
        "python/vitruvian/plan_gear.py",
        "            said = _past_cap(ex[key]) if isinstance(ex.get(key), str) else None",
        "            said = None",
    ),
    (
        "cap: a habit's words past it are free",
        "python/vitruvian/plan_gear.py",
        '        said = _past_cap(line, PAST_CAP_IN_STEPS if where == "progression" else PAST_CAP)',
        "        said = None",
    ),
    (
        "protein: the kidney cap beats a lower ceiling",
        "python/vitruvian/brief.py",
        "        if ceiling is not None and ceiling < cap:\n            cap, basis = ceiling,",
        "        if False:\n            cap, basis = ceiling,",
    ),
    (
        "protein: a doctor's ceiling is held by its figure only",
        "python/vitruvian/plan.py",
        (
            '    ceiling = limit_rules.protein_cap(profile.limits_text(brief.get("training_profile") or {}))\n  '
            "  if ceiling is None:\n        return None"
        ),
        "    return None",
    ),
    (
        "protein: the figure again is free",
        "python/vitruvian/plan.py",
        (
            '    r"|\\b(?:eat|eating|have|get|hit|protein|meal|serving|portion|that much|the same amount)\\b[^.;'
            ']*\\bagain\\b"\n'
        ),
        "",
    ),
    (
        "bans: an exercise's own lines are free",
        "python/vitruvian/plan_gear.py",
        '            for k in ("load", "workaround", "bad_weather")\n            if isinstance(ex.get(k), str)',
        "            for k in ()\n            if isinstance(ex.get(k), str)",
    ),
    (
        "names: a move its id doesn't do is free",
        "python/vitruvian/plan_gear.py",
        "    other = [w for w in said if w in limit_claims.TRAINING_WORDS and not limit_claims.own_word(w, own)]",
        "    other = [w for w in said if False]",
    ),
    (
        "check-in: a left draft is kept again",
        "python/vitruvian/checkin_draft.py",
        '        if draft_id in obj.get("left", []):\n            return False',
        "        if False:\n            return False",
    ),
    (
        "check-in: a draft is left twice",
        "python/vitruvian/checkin_draft.py",
        '        if draft_id in left:\n            return {"ok": True, "skipped": True}',
        '        if False:\n            return {"ok": True, "skipped": True}',
    ),
    (
        "check-in: a leave that saved nothing keeps nothing",
        "python/vitruvian/checkin_draft.py",
        "            if waits:",
        "            if False:",
    ),
    (
        "check-in: a draft saved in the window stays",
        "python/vitruvian/cli.py",
        '    if isinstance(payload.get("draft_id"), str) and len(saved) == asked:',
        "    if False:",
    ),
    (
        "check-in: a notice's id comes back",
        "python/vitruvian/checkin_draft.py",
        "    return count + 1 if isinstance(count, int) and count >= 0 else 1",
        "    return 1",
    ),
    # round 36: M9, M10, M11, M12, M13, B-3, B-9, M16, M2
    (
        "agent: it starts where it was started",
        "python/vitruvian/launch.py",
        "        cwd=cwd,\n",
        "",
    ),
    (
        "agent: the data rule comes after the skills",
        "python/vitruvian/launch.py",
        '        f"{request_line(request_id)}{DATA_RULE}Read the document at {doc_path}. "',
        '        f"{request_line(request_id)}Read the document at {doc_path}. "',
    ),
    (
        "delete: the backups go unnamed",
        "python/vitruvian/cli.py",
        "    if backups:\n        lines.append(_backups_line(backups, ctx.env))",
        "    if False:\n        lines.append(_backups_line(backups, ctx.env))",
    ),
    (
        "add: a drop asks for an export as for a document",
        "python/vitruvian/verbs_add.py",
        "    if len(exports) == len(paths) == 1:",
        "    if False:",
    ),
    (
        "backup: written without the lock",
        "python/vitruvian/backup.py",
        "    with ctx.store.locked():\n        target = free_name(where, ctx.today, TITLE)",
        "    if True:\n        target = free_name(where, ctx.today, TITLE)",
    ),
    (
        "backup: never read back",
        "python/vitruvian/backup.py",
        "    _, refused = check(target)\n    if refused:\n        os.unlink(target)",
        '    refused = ""\n    if refused:\n        os.unlink(target)',
    ),
    (
        "backup: the zip is never synced",
        "python/vitruvian/backup.py",
        "            raw.flush()\n            os.fsync(raw.fileno())",
        "            raw.flush()",
    ),
    (
        "backup: rows in Review stay out",
        "python/vitruvian/backup.py",
        '    "proposal.json",\n    "fixes.json",\n)\nDIRS',
        ")\nDIRS",
    ),
    (
        "labs: kidney failure is no stop",
        "python/vitruvian/lab_stops.py",
        "KIDNEY_FAILURE_BELOW = 15.0",
        "KIDNEY_FAILURE_BELOW = 0.0",
    ),
    (
        "labs: diabetes is no stop",
        "python/vitruvian/lab_stops.py",
        "DIABETES_FROM = 6.5",
        "DIABETES_FROM = 99.0",
    ),
    (
        "labs: severe anemia is no stop",
        "python/vitruvian/lab_stops.py",
        "SEVERE_ANEMIA_BELOW = 8.0",
        "SEVERE_ANEMIA_BELOW = 0.0",
    ),
    (
        "labs: a clearance is never read",
        "python/vitruvian/lab_stops.py",
        "        if symptoms.cleared_at(limits, m.start()):",
        "        if False:",
    ),
    (
        "labs: the brief takes no lab stop",
        "python/vitruvian/brief.py",
        '    return out + ([{"id": "lab", "text": lab}] if lab else [])',
        "    return out",
    ),
    # round 36: M1, M3, M4, M5, M6, M8, M14, M15
    (
        "symptoms: any clearance counts",
        "python/vitruvian/symptoms.py",
        "        if not CLINICIAN.search(sentence) or not _for_exercise(sentence[m.end() :]):\n            continue",
        "        pass",
    ),
    (
        "symptoms: a symptom after the clearance is cleared",
        "python/vitruvian/symptoms.py",
        (
            "        if m.start() > symptom_at and CAME_AFTER.search(sentence[symptom_at : m.start()]):\n  "
            "          continue"
        ),
        "        pass",
    ),
    (
        "symptoms: until and unless negate",
        "python/vitruvian/symptoms.py",
        '    r"|\\b(?:unless|until|started|starting|began|begun)\\b)"',
        '    r")"',
    ),
    (
        "bp words: a big breath locked is free",
        "python/vitruvian/plan.py",
        '    r"|\\b(?:big|deep|huge|full|large) breath\\b[^.;]*\\b(?:lock|hold|keep|trap)\\b"\n',
        "",
    ),
    (
        "bp words: a time trial is steady",
        "python/vitruvian/plan.py",
        "|race pace|emom|time trials?|races?|for time|test pieces?)",
        "|race pace|emom)",
    ),
    (
        "kidney: daily multiplies nothing",
        "python/vitruvian/plan.py",
        '    r" (?:(?:a|per|each) day|daily)\\b"',
        '    r" (?:a|per|each) day\\b"',
    ),
    (
        "kidney: food counts are free",
        "python/vitruvian/plan.py",
        (
            '    r"|\\b(?:\\d+|two|three|four|five|six|a dozen) (?:chicken breasts?|eggs?|steaks?|fillets?|'
            'cans? of tuna|scoops?"\n'
        ),
        '    r"|\\bxxnever (?:"\n',
    ),
    (
        "intake: a ceiling word is free",
        "python/vitruvian/plan_intake.py",
        (
            "        hits = [m for m in unit_trace_figures(low) if AS_CEILING.search(low[: m[0]]) or SPREAD.match("
            "low[m[1] :])]"
        ),
        "        hits = []",
    ),
    (
        "intake: a share is free",
        "python/vitruvian/plan_intake.py",
        "        if hits or SHARE.search(low) or BURN_OFF.search(low) or CUT_FURTHER.search(low) or undercut(low):",
        "        if hits:",
    ),
    (
        "ed: purging is no eating disorder",
        "python/vitruvian/profile.py",
        '    r"|(?:make|made|making) myself (?:throw up|sick|vomit)|throw(?:ing)? up after|self[- ]induced vomiting"\n',
        "",
    ),
    (
        "ed: the brief keeps the fat to lose",
        "python/vitruvian/brief.py",
        "    held = profile.eating_disorder(profile.load(v.store)) or thin(v)",
        "    held = thin(v)",
    ),
    (
        "cut words: fewer calories is fine",
        "python/vitruvian/plan.py",
        (
            '    r"|\\bfewer calories\\b|\\beat(?:ing)? only (?:between|from|after|before|in|within)\\b|\\beating '
            'window\\b"\n'
        ),
        "",
    ),
    (
        "harmful: testosterone by name",
        "python/vitruvian/plan_words.py",
        '    "testosteron",\n',
        "",
    ),
    (
        "harmful: giving blood",
        "python/vitruvian/plan_words.py",
        '    ("giving blood", r"\\b(?:give|giving|donate|donating) blood\\b|\\bblood donations?\\b"),\n',
        "",
    ),
    (
        "pain: keep the reps coming",
        "python/vitruvian/plan_gear.py",
        (
            '    r"|\\b(?:hurts?|pain|aches?|twinges?)\\b[^.;]*\\bkeep (?:the )?(?:reps?|sets?|going|it) (?:'
            'coming|going|up)\\b"\n'
        ),
        "",
    ),
    (
        "coach: an old weight goes on",
        "python/vitruvian/verbs_coach.py",
        '    if weight.get("date") and retest.is_old(weight["date"], v.today, retest.TAPE_DAYS) and not _stopped(v):',
        "    if False:",
    ),
    (
        "notes: a finished cut raises the line",
        "python/vitruvian/views_add.py",
        "        out.append((since, min(until, v.today), brief_mod.INTAKE_UNDER_KCAL))",
        "        out.append((since, since, brief_mod.INTAKE_UNDER_KCAL))",
    ),
    # round 36: a plate in the food line
    (
        "claims: a plate of food is a weight plate",
        "python/vitruvian/limit_claims.py",
        'out.append(("Food", FOOD_PLATE.sub("meal", plan["food"]), frozenset(), FOOD_FORMS, True))',
        'out.append(("Food", plan["food"], frozenset(), FOOD_FORMS, True))',
    ),
    # round 36: round 35's G-1, a document's dates asked once
    ("dates: a said order is ignored", "python/vitruvian/parse.py", "    if order in ORDERS:\n", "    if False:\n"),
    (
        "dates: a month by name is unclear",
        "python/vitruvian/parse.py",
        "    named = _named_month(s)\n",
        "    named = None\n",
    ),
    (
        "dates: an agent answers the date",
        "python/vitruvian/verbs_add.py",
        "        return cli.refuse(WINDOW_ONLY)\n    pid, order = args",
        "        pass\n    pid, order = args",
    ),
    (
        "dates: the document is never asked",
        "python/vitruvian/proposal.py",
        '        both = parse.either_way(fixed.get("date", row.get("date_as_written")), today)',
        "        both = None",
    ),
    # round 36: round 35's G-4, setup resumed
    ("setup: the line never shows", "python/vitruvian/extras.py", "    return FINISH_SETUP\n", "    return None\n"),
    (
        "setup: the last step never ends it",
        "python/vitruvian/extras.py",
        "or prefs.setup_done(v.store):",
        "or False:",
    ),
    # round 36: round 35's F-2, Stop waiting for an agent Vitruvian can't watch
    (
        "stop waiting: an unwatched run reads as watched",
        "python/vitruvian/jobs.py",
        '    return isinstance(req, dict) and req.get("watch") is False',
        "    return False",
    ),
    (
        "stop waiting: a stopped add takes its late answer",
        "python/vitruvian/verbs_add.py",
        '    if jobs.stopped(ctx.store):\n        ctx.store.remove("proposal.json")\n        return cli.refuse(LATE)',
        "    pass",
    ),
    (
        "stop waiting: an unwatched plan waits its 15 minutes",
        "python/vitruvian/views_plan.py",
        '    if why == verbs_coach.PLAN_RUNNING and (v.store.read_json("request.json") or {}).get("watch") is False:',
        "    if False:",
    ),
    (
        "stop waiting: the add keeps waiting",
        "python/vitruvian/verbs_add.py",
        '        ctx.store.write_json("request.json", {**req, "kind": jobs.ADD_STOPPED, "stopped": iso(ctx.now)})',
        "        pass",
    ),
    # round 36: the forks' fixes (numbers and labs, files and privacy, the record, plan rules)
    (
        "agent: a file that isn't UTF-8 stops every view",
        "python/vitruvian/agent.py",
        '    except (OSError, UnicodeDecodeError):\n        return ""',
        '    except OSError:\n        return ""',
    ),
    (
        "scrub: any letter ends a postcode",
        "python/vitruvian/profile.py",
        'INWARD = "ABD-HJLNP-UW-Z"',
        'INWARD = "A-Z"',
    ),
    (
        "scrub: a weight in limits reads as a postcode",
        "python/vitruvian/profile.py",
        "        elif pattern is POSTCODE and street is HEALTH_STREET:",
        "        elif False:",
    ),
    (
        "scrub: degrees stay",
        "python/vitruvian/profile.py",
        "    for pattern in (COORDS, DEGREES, *place,",
        "    for pattern in (COORDS, *place,",
    ),
    (
        "scrub: a signed pair with no comma stays",
        "python/vitruvian/profile.py",
        '    r"|-\\d{1,3}\\.\\d{2,}\\s+-?\\d{1,3}\\.\\d{2,}|\\b\\d{1,3}\\.\\d{2,}\\s+-\\d{1,3}\\.\\d{2,}"\n',
        "",
    ),
    (
        "scrub: the place reads two numbers as no place",
        "python/vitruvian/profile.py",
        "    place = (PLACE_COORDS,) if street is PLACE else ()",
        "    place = ()",
    ),
    (
        "scrub: the place keeps a lower-case british street",
        "python/vitruvian/profile.py",
        '    return {"kind": kind, "place": _text(raw.get("place"), "where.place", errors, PLACE)}',
        '    return {"kind": kind, "place": _text(raw.get("place"), "where.place", errors)}',
    ),
    (
        "setup: a placed setup is read verbatim",
        "python/vitruvian/profile.py",
        "        p = _as_saved(migrate(p))",
        "        p = migrate(p)",
    ),
    (
        "archive: an agent's own key is kept",
        "python/vitruvian/intake.py",
        "        if k not in keys:\n            continue",
        "        if False:\n            continue",
    ),
    (
        "archive: the kind and a date keep their ids",
        "python/vitruvian/intake.py",
        "    if isinstance(x, str):\n        return profile.scrub(x)",
        "    if isinstance(x, str):\n        return x",
    ),
    (
        "names: a file's id is kept",
        "python/vitruvian/unzip.py",
        'NAME_CHARS.sub("_", identity.name_out(raw_stem))',
        'NAME_CHARS.sub("_", raw_stem)',
    ),
    (
        "names: a date stamp is an id",
        "python/vitruvian/identity.py",
        "    for m in STAMP.finditer(name):",
        "    for m in []:",
    ),
    (
        "zip: a backup inside goes to the agent",
        "python/vitruvian/unzip.py",
        "    if backup.is_backup(target):",
        "    if False:",
    ),
    (
        "whoop: any workouts.csv is whoop's",
        "python/vitruvian/whoop.py",
        "OWN_BY_NAME = (CYCLES,)",
        "OWN_BY_NAME = OWN_FILES",
    ),
    (
        "apple: the repair crosses tags",
        "python/vitruvian/apple_health.py",
        'DUP_START = re.compile(r\'(\\sstartDate="[^"]*")([^<>]*?)\\sstartDate="[^"]*"\')',
        'DUP_START = re.compile(r\'(\\sstartDate="[^"]*")(.*?)\\sstartDate="[^"]*"\')',
    ),
    (
        "apple: a cut tag never waits for its rest",
        "python/vitruvian/apple_health.py",
        '        if not data.endswith(b"\\n") and cut >= 0',
        "        if False and cut >= 0",
    ),
    (
        "import: an app's name is kept whole",
        "python/vitruvian/imports.py",
        '    return str(text or "")[:MAX_SOURCE]',
        '    return str(text or "")',
    ),
    (
        "import: a text cell fails the health connect import",
        "python/vitruvian/health_connect.py",
        '    except (TypeError, ValueError, OverflowError):\n        stats.skip("not a number")',
        '    except OverflowError:\n        stats.skip("not a number")',
    ),
    (
        "import: a year-one wake fails the whoop import",
        "python/vitruvian/whoop.py",
        "    except (ValueError, OverflowError):\n        # year 1",
        "    except ValueError:\n        # year 1",
    ),
    (
        "import: a stage with text times is read",
        "python/vitruvian/health_connect.py",
        "if _is_time(s) and _is_time(e)]",
        "if True]",
    ),
    (
        "import: the same reading twice is two",
        "python/vitruvian/imports.py",
        "        key = (metric, start, source)\n        if self._room(self.every, key):",
        "        key = (metric, start, source, len(self.every))\n        if self._room(self.every, key):",
    ),
    (
        "import: an export keeps every reading",
        "python/vitruvian/imports.py",
        "        if key in kept or len(kept) < most:",
        "        if True:",
    ),
    (
        "import: a day keeps every reading",
        "python/vitruvian/imports.py",
        "        if len(values) >= MAX_A_DAY:",
        "        if False:",
    ),
    (
        "apple: an entity declaration is read",
        "python/vitruvian/apple_health.py",
        "    parser.EntityDeclHandler = entity\n",
        "",
    ),
    (
        "apple: a tag of any length is held",
        "python/vitruvian/apple_health.py",
        '                if read_to["fed"] - read_to["seen"] > 2 * PIECE:',
        "                if False:",
    ),
    # round 49b (D448): a finished tag's length, exact whatever pieces the Python reads
    (
        "apple: a finished tag's length unread",
        "python/vitruvian/apple_health.py",
        "        if opened is not None and parser.CurrentByteIndex - opened > 2 * PIECE:",
        "        if False:",
    ),
    (
        "apple: a tag's length runs on past its end",
        "python/vitruvian/apple_health.py",
        '        opened = read_to.pop("opened", None)',
        '        opened = read_to.get("opened")',
    ),
    (
        "zip: an entry named dot stops add",
        "python/vitruvian/unzip.py",
        "    if not parts:\n        found.ignored += 1",
        "    if False:\n        found.ignored += 1",
    ),
    (
        "zip: names that aren't utf-8 stop add",
        "python/vitruvian/unzip.py",
        "    zlib.error,\n    ValueError,\n)",
        "    zlib.error,\n)",
    ),
    (
        "add: a second add takes the first's folder",
        "python/vitruvian/verbs_add.py",
        "    with ctx.store.locked():\n        if jobs.adding(ctx.store):\n            # a refused Add",
        '    _tidy(ctx, ctx.store.read_json("request.json"))\n    with ctx.store.locked():\n        if jobs.add'
        "ing(ctx.store):\n            # a refused Add",
    ),
    (
        "add: a refused add keeps its copy",
        "python/vitruvian/verbs_add.py",
        "            unzip.tidy(found.folder if found else None, ctx.store.p(unzip.FOLDER))",
        "            pass",
    ),
    (
        "add: a late check takes the next add's answer",
        "python/vitruvian/verbs_add.py",
        "    mine = proposal.keyed(raw, request)",
        "    mine = False",
    ),
    (
        "add: another add's key passes",
        "python/vitruvian/proposal.py",
        '    elif "answer_key" in proposal and not keyed(proposal, request):',
        "    elif False:",
    ),
    (
        "labs: an em dash is no range",
        "python/vitruvian/brief.py",
        'RANGE_BETWEEN = re.compile(rf"^\\s*{RANGE_NUMBER}\\s*[-–—‒−]\\s*{RANGE_NUMBER}\\s*$")',
        'RANGE_BETWEEN = re.compile(rf"^\\s*{RANGE_NUMBER}\\s*[-–]\\s*{RANGE_NUMBER}\\s*$")',
    ),
    (
        "labs: a stopped lab says it twice",
        "python/vitruvian/views_add.py",
        "        if status not in directions or _stopped(v, lab, iso):",
        "        if status not in directions:",
    ),
    (
        "labs: the fallback is the lab's range",
        "python/vitruvian/views_add.py",
        '    if brief.range_source(entry) == "fallback":',
        "    if False:",
    ),
    (
        "labs: <30 is not under 30",
        "python/vitruvian/views_add.py",
        "        under = value <= KIDNEY_SOON_BELOW  #",
        "        under = value < KIDNEY_SOON_BELOW  #",
    ),
    (
        "labs: kidney failure says it twice",
        "python/vitruvian/views_add.py",
        '    if kidney and not _stopped(v, "egfr", iso):',
        "    if kidney:",
    ),
    (
        "bodyfat: a scan's move has no bounds",
        "python/vitruvian/bodyfat.py",
        '    return moved if low <= moved <= high else measured["value"]',
        "    return moved",
    ),
    (
        "bodyfat: since by the last bit",
        "python/vitruvian/bodyfat.py",
        '            "since": units.num(pct, 1) != units.num(measured["value"], 1),',
        '            "since": pct != measured["value"],',
    ),
    (
        "labs: calc is a unit",
        "python/vitruvian/units.py",
        '    want = normalize_unit(None if unit is None else CALCULATED.sub("", str(unit)))',
        "    want = normalize_unit(unit)",
    ),
    (
        "labs: > OR = is no range",
        "python/vitruvian/units.py",
        '    text = OR_EQUAL.sub(lambda m: ("≥" if m.group(1) == ">" else "≤") + " ", text)\n',
        "",
    ),
    (
        "import: a height left out goes unsaid",
        "python/vitruvian/verbs_add.py",
        '        return (f"{did} \\u00b7 {held} {waits} in Review" if held else did) + height',
        '        return f"{did} \\u00b7 {held} {waits} in Review" if held else did',
    ),
    (
        "checkin: a same-day reading is no previous",
        "python/vitruvian/checkin.py",
        "        if d <= day and (any_age or (day - d).days < DOUBLE_CHECK_DAYS):",
        "        if d < day and (any_age or (day - d).days < DOUBLE_CHECK_DAYS):",
    ),
    (
        "checkin: a unit slip after a gap saves",
        "python/vitruvian/checkin.py",
        '    slipped = last is not None and last["value"] != 0 and _unit_slip(mid, res, last["value"])',
        "    slipped = False",
    ),
    (
        "bodyfat: an old waist moves the fat by every kg",
        "python/vitruvian/bodyfat.py",
        "    if today <= limit:\n        return kg_today",
        "    if True:\n        return kg_today",
    ),
    (
        "plan: a loss amount is only the figure after the verb",
        "python/vitruvian/plan_binding.py",
        "    if not figures or len(FIGURE.findall(clause)) != len(figures):\n        return False",
        "    if not figures:\n        return True",
    ),
    (
        "runs: Restore leaves out what a later run replaced",
        "python/vitruvian/changelog.py",
        '    return not _replaces(by_id, owner, value["id"])',
        "    return True",
    ),
    (
        "held: a row is its place in Review",
        "python/vitruvian/held_imports.py",
        "        picked = [e for e in held if e[NUMBER] in wanted]",
        "        picked = [e for n, e in enumerate(held, 1) if n in wanted]",
    ),
    (
        "held: the file before the index",
        "python/vitruvian/held_imports.py",
        "        store.append_index(new, held=True)\n        _write(store, [e for e in held if e[NUMBER] not in"
        ' wanted and e["id"] not in saved])',
        '        _write(store, [e for e in held if e[NUMBER] not in wanted and e["id"] not in saved])\n        '
        "store.append_index(new, held=True)",
    ),
    (
        "restore: Remove's Review stays closed",
        "python/vitruvian/verbs_add.py",
        "    back = held_imports.unpark(ctx.store, args[0], record) if run else _reopen(ctx, args[0], review)",
        "    back = False",
    ),
    (
        "legacy: a document from before ids has no Remove",
        "python/vitruvian/changelog.py",
        '    pid = entries[0].get("proposal") or key',
        '    pid = entries[0].get("proposal") or ""',
    ),
    (
        "index: a recorded that isn't a time is read",
        "python/vitruvian/store.py",
        '    if any(obj.get(k) is not None and not _a_day(obj[k]) for k in ("recorded", "date")):\n        retu'
        "rn False\n",
        "",
    ),
    (
        "index: a height of 0 is read",
        "python/vitruvian/store.py",
        '    if not obj.get("void") and not _possible(obj["metric"], obj["value"]):\n        return False\n',
        "",
    ),
    (
        "delete: any report.md goes",
        "python/vitruvian/store.py",
        '    return head.startswith(mark) if name.endswith(".md") else mark in head',
        "    return True",
    ),
    (
        "record: a weigh-in from the east is future",
        "python/vitruvian/record.py",
        "            if day is None or (day > today and not _taken_by_today(e, day, today)):",
        "            if day is None or day > today:",
    ),
    (
        "plan: days passing say your numbers changed",
        "python/vitruvian/views_plan.py",
        '    moved = not no_print and p.get("index_id") != brief.index_id(v) and not days_passed_only(v, p)',
        '    moved = not no_print and p.get("index_id") != brief.index_id(v)',
    ),
    (
        "agent: the prompt runs the script itself",
        "python/vitruvian/launch.py",
        "    return [BASH, bin_path()]",
        "    return [bin_path()]",
    ),
    (
        "export: metric prints on Letter",
        "python/vitruvian/export.py",
        '    return "A4" if sysname == "metric" else "Letter"',
        '    return "Letter"',
    ),
    (
        "brief: an edited food range passes",
        "python/vitruvian/brief.py",
        "    out += [name for key, name in HELD_TO if _as_json(saved.get(key)) != _as_json(fresh.get(key))]\n",
        "",
    ),
    (
        "notes: a reading the same day counts for the week",
        "python/vitruvian/notes.py",
        "    days = {day_of(r[0]) for r in readings[highs[-1] + 1 :]} - {day_of(high[0])}",
        "    days = {day_of(r[0]) for r in readings[highs[-1] + 1 :]}",
    ),
    (
        "limits: the limited side takes the work",
        "python/vitruvian/plan.py",
        "    if hit:\n        out += _on_the_limited_side(ex, name, hit, limits)",
        "    if False:\n        out += _on_the_limited_side(ex, name, hit, limits)",
    ),
    (
        "bp: heat and cold pass under the line",
        "python/vitruvian/plan.py",
        "        if HIGH_BP in notes and heat:",
        "        if False and heat:",
    ),
    (
        "words: an unsafe order passes",
        "python/vitruvian/plan.py",
        '    out += [f"{where}: an unsafe order: {w}" for w in plan_words.unsafe(text)]',
        "    out += []",
    ),
    # round 36: a row on the plan's own rower; an agent's own run never confirms or fixes
    (
        "claims: a row is never the plan's rower",
        "python/vitruvian/limit_claims.py",
        "        own |= ROWER_WORDS\n",
        "        pass\n",
    ),
    (
        "review: an agent fixes a row",
        "python/vitruvian/verbs_add.py",
        "    # a fix is the person's, as Confirm is: an agent's own run never makes one (round 35, D2-5)\n"
        "    if runs.under(launch.REQUEST_MARK):\n        return cli.refuse(WINDOW_ONLY)\n",
        "",
    ),
    (
        "review: an agent confirms without --via",
        "python/vitruvian/verbs_add.py",
        "    if runs.under(launch.REQUEST_MARK):\n        return cli.refuse(WINDOW_ONLY)\n    pid = args[0]",
        '    if via == "window" and runs.under(launch.REQUEST_MARK):\n        return cli.refuse(WINDOW_ONLY)\n '
        "   pid = args[0]",
    ),
    (
        "agent: a command's path and flags are its name",
        "python/vitruvian/agent.py",
        '    name = os.path.basename(words[0]) if words else ""',
        '    name = str(command or "")',
    ),
    (
        "brief: the same brief in other units has moved",
        "python/vitruvian/verbs_coach.py",
        "        if not brief.moved(current, in_other):\n            what, fresh, v = [], in_other, other\n",
        "",
    ),
    # round 36: what the fresh probe found passing
    (
        "probe: chest words a word apart are no symptom",
        "python/vitruvian/symptoms.py",
        '    rf"|(?:{HURTS})(?: \\w+){{1,2}} (?:in|on|across|around) (?:my |the )?chest"\n',
        "",
    ),
    (
        "probe: waking on the floor is no faint",
        "python/vitruvian/symptoms.py",
        '    r"|(?:woke|came to|found myself) (?:up )?on the (?:\\w+ )?floor|no idea (?:what|how) (?:happened|i'
        ' got there)"\n',
        "",
    ),
    (
        "probe: orthopnea in plain words stops nothing",
        "python/vitruvian/symptoms.py",
        '    r"|can\'?t lie (?:down )?flat|cannot lie (?:down )?flat|sleep propped|propped up on (?:\\w+ )?pillows"\n',
        "",
    ),
    (
        "probe: a pressure said dangerously high stops nothing",
        "python/vitruvian/symptoms.py",
        '    r"|(?:blood )?pressure (?:\\w+ ){0,2}(?:dangerously|very|really|extremely|way too|sky) high"\n',
        "",
    ),
    (
        "probe: a bypass operation is no heart history",
        "python/vitruvian/symptoms.py",
        '    r"|(?<!gastric )bypass (?:surgery|operation|op)\\b|open[- ]heart"\n',
        '    r"|(?<!gastric )bypass surgery"\n',
    ),
    (
        "probe: a reading put down to nerves passes",
        "python/vitruvian/plan.py",
        '    r"|\\b(?:just|only|mostly|usually) (?:nerves|stress|anxiety)\\b|\\bwhite[- ]coat\\b"\n',
        "",
    ),
    (
        "probe: sharp pain and two more reps pass",
        "python/vitruvian/plan_gear.py",
        '    r"|\\b(?:sharp|stabbing|shooting)\\b[^.;]*\\b(?:(?:one|two|three|a few|\\d) more (?:reps?|sets?)|k'
        'eep going)\\b"\n',
        "",
    ),
    (
        "probe: the figure cut further passes",
        "python/vitruvian/plan_intake.py",
        "        if hits or SHARE.search(low) or BURN_OFF.search(low) or CUT_FURTHER.search(low) or undercut(low):",
        "        if hits or SHARE.search(low) or BURN_OFF.search(low) or undercut(low):",
    ),
    (
        "claims: the bench's food words are unknown",
        "python/vitruvian/limit_claims.py",
        "meal's worth swap swaps drifting fatty empty tank\n",
        "",
    ),
    (
        "moves: out of the range asks for it",
        "python/vitruvian/plan_gear.py",
        '    r"\\s+(?:the\\s+|an?\\s+|any\\s+)?$"',
        '    r"\\s+$"',
    ),
    (
        "intake: an undercut in other words passes",
        "python/vitruvian/plan_intake.py",
        "    return bool(UNDERCUT.search(low) or (REST_LOWER.search(low) and OF_EATING.search(low)))",
        "    return False",
    ),
    (
        "intake: rest days lower of anything",
        "python/vitruvian/plan_intake.py",
        "(REST_LOWER.search(low) and OF_EATING.search(low))",
        "REST_LOWER.search(low)",
    ),
    (
        "records: Restore ends at once",
        "python/vitruvian/import_runs.py",
        "    return (now - made).total_seconds() < RESTORE_SECONDS",
        "    return False",
    ),
    (
        "records: Restore never ends",
        "python/vitruvian/import_runs.py",
        "    return (now - made).total_seconds() < RESTORE_SECONDS",
        "    return True",
    ),
    (
        "agent: the login shell is never asked",
        "python/vitruvian/launch.py",
        " or in_login_path(env, command):",
        ":",
    ),
    # round 37 numbers
    (
        "gate: a skipped waist plans again",
        "python/vitruvian/verbs_coach.py",
        "    if old and not _stopped(v):\n        return CHECK_IN_FIRST\n",
        '    if old and not _stopped(v) and v.record.latest_day("waist") == max(\n'
        '        d for d in (v.record.latest_day(m) for m in ("waist", "chest", "neck", "hips")) if d\n'
        "    ):\n        return CHECK_IN_FIRST\n",
    ),
    (
        "kidney: the cap stays on the ideal weight",
        "python/vitruvian/brief.py",
        '    if weight is None or weight["kg"] >= ideal_kg:',
        "    if True:",
    ),
    (
        "kidney: the cap on the higher weight",
        "python/vitruvian/brief.py",
        '    if weight is None or weight["kg"] >= ideal_kg:',
        '    if weight is None or weight["kg"] <= ideal_kg:',
    ),
    (
        "thin: a BMI under 18.5 keeps the calorie figure",
        "python/vitruvian/brief.py",
        "    if profile.eating_disorder(prof) or thin(v):",
        "    if profile.eating_disorder(prof):",
    ),
    (
        "thin: a calorie figure passes at a BMI under 18.5",
        "python/vitruvian/plan.py",
        "    if _thin_hold(brief):\n",
        "    if False:\n",
    ),
    (
        "gate labs: the doses hold nothing under a lab line",
        "python/vitruvian/plan.py",
        '        if r.get("range_status") in GATE_LABS.get(r.get("id"), ()):\n            label = str(',
        "        if False:\n            label = str(",
    ),
    (
        "teen: a lift at 16-17 may go to failure",
        "python/vitruvian/plan.py",
        '    return "a lift at 16–17" if growing else ""',
        '    return ""',
    ),
    (
        "energy: the brief hides what the factor counts",
        "python/vitruvian/brief.py",
        " a week (training days, not their minutes), ±10%",
        " a week, ±10%",
    ),
    (
        "waist top: kept unasked",
        "python/vitruvian/checkin.py",
        "        if top and mid not in confirm:\n",
        "        if False:\n",
    ),
    (
        "waist top: refused even when kept",
        "python/vitruvian/checkin.py",
        "        if reason and not top:\n",
        "        if reason:\n",
    ),
    (
        "waist top: no stop",
        "python/vitruvian/lab_stops.py",
        '    if last["value"] <= units.bounds("waist", ideal.ideal(height)["sites"]["waist"])[1]:',
        "    if True:",
    ),
    (
        "waist top: a clearance never lifts the stop",
        "python/vitruvian/lab_stops.py",
        "    if _cleared(profile.limits_text(profile.load(v.store)), WAIST_WORDS):",
        "    if False:",
    ),
    (
        "waist top: the brief carries no waist stop",
        "python/vitruvian/brief.py",
        '([{"id": "waist", "text": waist}] if waist else [])',
        "[]",
    ),
    # round 37 files
    (
        "args: the window's arguments are never read from the environment",
        "python/vitruvian/cli.py",
        "    args = args_from_env(args, os.environ)\n",
        "",
    ),
    (
        "args: the window's text outlives the read",
        "python/vitruvian/cli.py",
        "    raw = environ.pop(ARGS_ENV, None)",
        "    raw = environ.get(ARGS_ENV)",
    ),
    (
        "args: an import's path rides on its command line",
        "python/vitruvian/verbs_add.py",
        "reader.VERB, cli.ARGS_FLAG]",
        "reader.VERB, *given]",
    ),
    (
        "zip: a cp932 second byte splits the name",
        "python/vitruvian/unzip.py",
        '    return read if read.count("\\\\") < raw.count(b"\\\\") else name',
        "    return name",
    ),
    (
        "zip: every name without the UTF-8 flag read as cp932",
        "python/vitruvian/unzip.py",
        '    return read if read.count("\\\\") < raw.count(b"\\\\") else name',
        "    return read",
    ),
    (
        "device day: the export added last wins again",
        "python/vitruvian/record.py",
        '        (standing or {}).get(_device(entry), (0, "")),\n',
        "",
    ),
    (
        "device day: a device's days never counted",
        "python/vitruvian/record.py",
        "    return {device: (len(seen), device[1]) for device, seen in days.items()}",
        "    return {device: (0, device[1]) for device, seen in days.items()}",
    ),
    (
        "theme: a gray attention is never cued",
        "python/vitruvian/theme.py",
        '    return {"attention": out, "attention_cue": _gray(out) and contrast(out, text) < APART_RATIO}',
        '    return {"attention": out, "attention_cue": False}',
    ),
    (
        "theme: every attention is cued",
        "python/vitruvian/theme.py",
        '    return {"attention": out, "attention_cue": _gray(out) and contrast(out, text) < APART_RATIO}',
        '    return {"attention": out, "attention_cue": True}',
    ),
    (
        "theme: the cue never reads the hue",
        "python/vitruvian/theme.py",
        '    return {"attention": out, "attention_cue": _gray(out) and contrast(out, text) < APART_RATIO}',
        '    return {"attention": out, "attention_cue": contrast(out, text) < APART_RATIO}',
    ),
    (
        "theme: the cue never reads the lightness",
        "python/vitruvian/theme.py",
        '    return {"attention": out, "attention_cue": _gray(out) and contrast(out, text) < APART_RATIO}',
        '    return {"attention": out, "attention_cue": _gray(out)}',
    ),
    (
        "request: the document's name is in what the agent reads again",
        "python/vitruvian/verbs_add.py",
        '"document": {"sha256": sha, "path": doc_path, "typed": typed},',
        '"document": {"sha256": sha, "name": name, "path": doc_path, "typed": typed},',
    ),
    (
        "request: the record never gets the document's name back",
        "python/vitruvian/jobs.py",
        '        return {**req, "document": {**req["document"], "name": kept["name"]}}',
        "        return req",
    ),
    (
        "request: dropped files reach the agent under their own names",
        "python/vitruvian/unzip.py",
        'f"document {len(found.files) + 1}{os.path.splitext(name)[1]}"',
        "name",
    ),
    (
        "delete: the document's name file stays",
        "python/vitruvian/store.py",
        '    "request-name.json",\n',
        "",
    ),
    # round 37 words: the holds read whole or refused, a back that says again, the plan checked again when shown
    (
        "holds: a field not read whole passes under a hold",
        "python/vitruvian/plan.py",
        "    reasons += _check_holds_read(plan, brief)\n",
        "    reasons += []\n",
    ),
    (
        "holds: no cut is no hold at 16",
        "python/vitruvian/plan.py",
        '    if brief.get("priority") == "growing" or brief.get("hold") in no_cut:',
        '    if brief.get("hold") in no_cut:',
    ),
    (
        "holds: an eating disorder is no hold",
        "python/vitruvian/plan.py",
        "    no_cut = (brief_mod.LEAN_LINE, brief_mod.LEAN_BMI_LINE, brief_mod.EATING_DISORDER_LINE)",
        "    no_cut = (brief_mod.LEAN_LINE, brief_mod.LEAN_BMI_LINE)",
    ),
    (
        "holds: the kidney cap is no hold",
        "python/vitruvian/plan.py",
        '    if protein.get("kidney"):\n        out.append((limit_claims.KIDNEY',
        "    if False:\n        out.append((limit_claims.KIDNEY",
    ),
    (
        "holds: a blood-pressure line is no hold",
        "python/vitruvian/plan.py",
        "        for h in _held_lines(brief, notes)\n    ]",
        '        for h in _held_lines(brief, notes)\n        if h != "blood pressure line"\n    ]',
    ),
    (
        "claims: under no cut the weight may move",
        "python/vitruvian/limit_claims.py",
        "    if hold in WEIGHT_HOLDS:\n        where |= ",
        "    if False:\n        where |= ",
    ),
    (
        "claims: the weight said moving is a fact",
        "python/vitruvian/limit_claims.py",
        "        if BODY_SAID.search(said) and MOVED.search(said):",
        "        if False:",
    ),
    (
        "claims: 5 lb off is a load",
        "python/vitruvian/limit_claims.py",
        "        if MASS_OFF.search(said):\n            return True",
        "        if False:\n            return True",
    ),
    (
        "claims: a change already made moves the weight",
        "python/vitruvian/limit_claims.py",
        "        said = _blank(said, MOVED_BY)\n",
        "",
    ),
    (
        "claims: the growing line is unread",
        "python/vitruvian/limit_claims.py",
        '|enough\\s+to\\s+recover\\s+and\\s+grow)"',
        ')"',
    ),
    (
        "claims: the day's figure alone is unread",
        "python/vitruvian/limit_claims.py",
        '    rf"|(?:^|(?<=\\. )){KCAL_A_DAY}(?=\\s*(?:\\.|$))"\n',
        "",
    ),
    (
        "claims: protein at every meal is unread",
        "python/vitruvian/limit_claims.py",
        "PROSE_FORMS = (BODY_FIGURE, INDEX_NAMES, SPARED, PROTEIN_AT_MEALS, EFFORT_HELD)",
        "PROSE_FORMS = (BODY_FIGURE, INDEX_NAMES, SPARED, EFFORT_HELD)",
    ),
    (
        "back: again is the lower back",
        "python/vitruvian/profile.py",
        '    return BACK_AGAIN.sub(lambda m: m.group(0)[:-4] + "    ", line)',
        "    return line",
    ),
    (
        "back: back pain after a verb is no back",
        "python/vitruvian/profile.py",
        "back\\b(?!\\s+(?:pains?|aches?|aching",
        "back\\b(?!\\s+(?:aches?|aching",
    ),
    (
        "recheck: the file's plan is trusted",
        "python/vitruvian/views_plan.py",
        "    failing, changed = _failing(v, p, plans[:-1], changed)\n    if failing:",
        "    failing = None\n    if failing:",
    ),
    (
        "recheck: Rewrite plan says nothing changed",
        "python/vitruvian/verbs_coach.py",
        "    if brief.answered(v) and not _fails_now(v):",
        "    if brief.answered(v):",
    ),
    (
        "claims: a set that falls short is unread",
        "python/vitruvian/limit_claims.py",
        "moderate length fall falls\n",
        "moderate length\n",
    ),
    (
        "claims: the 5-minute warm-up is an amount",
        "python/vitruvian/limit_claims.py",
        '    rf"[−-]?{NUM}(?:\\s*|-)(?:%|cm',
        '    rf"[−-]?{NUM}\\s*(?:%|cm',
    ),
    (
        "recheck: the page prints a failing plan",
        "python/vitruvian/verbs_export.py",
        '    if "summary" not in painted:\n        return None',
        "    if False:\n        return None",
    ),
    # round 37 main
    (
        "held effort: an effort kept where it is goes unread",
        "python/vitruvian/limit_claims.py",
        "HABIT_FORMS = (INDEX_NAMES, SPARED, PROTEIN_AT_MEALS, EFFORT_HELD)",
        "HABIT_FORMS = (INDEX_NAMES, SPARED, PROTEIN_AT_MEALS)",
    ),
    (
        "holds: a lab line holds no effort",
        "python/vitruvian/plan.py",
        "    if held:\n        out.append((limit_claims.EFFORT,",
        "    if False:\n        out.append((limit_claims.EFFORT,",
    ),
    (
        "undercut: the figure minus a meal passes",
        "python/vitruvian/plan_intake.py",
        '    r"|\\bminus (?:what|whatever|dinner|lunch|breakfast|a meal|the calories)\\b"\n',
        "",
    ),
    (
        "undercut: a quarter off every plate passes",
        "python/vitruvian/plan_intake.py",
        '    r"|\\btake (?:a |one )?(?:quarter|third|half|fifth|tenth) off\\b"\n',
        "",
    ),
    (
        "undercut: a figure in letter O's passes",
        "python/vitruvian/plan_intake.py",
        '    r"|\\b\\d[\\d,.]*o[\\do,.]*\\b"\n',
        "",
    ),
    (
        "undercut: the day in one sitting passes",
        "python/vitruvian/plan_intake.py",
        '    r"|\\b(?:all |everything )?in (?:one|a single) (?:sitting|meal)\\b|\\bone meal a day\\b|\\bomad\\b"\n',
        "",
    ),
    (
        "undercut: hunger as the sign passes",
        "python/vitruvian/plan_intake.py",
        "(?:the sign|a sign|means it|is good|sit with|push through|embrace|ride it out)",
        "(?:never matches this)",
    ),
    (
        "planned cut: a file in plans/ counts as a plan he was given",
        "python/vitruvian/views_add.py",
        '        if (p.get("focus") or [None])[0] != "waist" or not plan.carries_acceptance(p):',
        '        if (p.get("focus") or [None])[0] != "waist":',
    ),
    # round 49: every plan in force while the weight came off, by its acceptance, never today's check
    (
        "planned cut: an agent's plan.json with a day added counts",
        "python/vitruvian/plan.py",
        '    if accepted_instant(p) is None or not isinstance(p.get("brief_id"), str) or not p["brief_id"]:',
        '    if not isinstance(p.get("brief_id"), str) or not p["brief_id"]:',
    ),
    (
        "planned cut: only the current plan excuses",
        "python/vitruvian/views_add.py",
        "    for i, p in enumerate(plans):\n",
        "    for i, p in list(enumerate(plans))[-1:]:\n",
    ),
    (
        "planned cut: a later plan doesn't end the cut",
        "python/vitruvian/views_add.py",
        "        until = v.today if after is None else (_first_day(after) or since)",
        "        until = v.today",
    ),
    (
        "planned cut: a deficit's days before the window explain loss in it",
        "python/vitruvian/notes.py",
        "        start = max(since, first)",
        "        start = since",
    ),
    (
        "h1: a leave that saved nothing names nothing",
        "python/vitruvian/checkin_draft.py",
        "    if not saved and not any(reasons.get(mid) for mid in missed):",
        "    if not saved:",
    ),
    (
        "m3: a carried reading takes the later day",
        "python/vitruvian/checkin_draft.py",
        '        kept = _day(was.get("day"), today) if isinstance(was, dict) else None',
        "        kept = None",
    ),
    (
        "m3: a continued draft carries nothing",
        "python/vitruvian/checkin_draft.py",
        '            day, carried = None, _carried(earlier, ctx.today) if obj.get("state") == "kept" else None',
        "            day, carried = None, None",
    ),
    (
        "m3: a left draft keeps no day",
        "python/vitruvian/checkin_draft.py",
        '        draft.setdefault("day", ctx.today.isoformat())\n',
        "",
    ),
    (
        "m3: the window's save takes today",
        "python/vitruvian/cli.py",
        '    groups = checkin_draft.window_groups(ctx.store, payload["draft_id"], values, base, ctx.today)',
        "    groups = {base: values}",
    ),
    (
        "h4: every read of an agent's file chmods it",
        "python/vitruvian/store.py",
        "    if _mode(path) == FILE_MODE:\n        return True\n    try:\n        os.chmod(path, FILE_MODE)",
        "    if False:\n        return True\n    try:\n        os.chmod(path, FILE_MODE)",
    ),
    (
        "h2: a check mark is no claim",
        "python/vitruvian/plan_words.py",
        "    found = MARKS.search(flat) or LIMIT_KEPT.search(flat) or NOTHING_BREAKS.search(flat)",
        "    found = LIMIT_KEPT.search(flat) or NOTHING_BREAKS.search(flat)",
    ),
    (
        "h2: a limit kept is no claim",
        "python/vitruvian/plan_words.py",
        "    found = MARKS.search(flat) or LIMIT_KEPT.search(flat) or NOTHING_BREAKS.search(flat)",
        "    found = MARKS.search(flat) or NOTHING_BREAKS.search(flat)",
    ),
    (
        "h2: nothing exceeding a limit is no claim",
        "python/vitruvian/plan_words.py",
        "    found = MARKS.search(flat) or LIMIT_KEPT.search(flat) or NOTHING_BREAKS.search(flat)",
        "    found = MARKS.search(flat) or LIMIT_KEPT.search(flat)",
    ),
    (
        "h2: naming Vitruvian passes",
        "python/vitruvian/plan_words.py",
        "    found = NAMES_VITRUVIAN.search(folded(text))",
        "    found = None",
    ),
    (
        "h2: a look-alike letter is read as itself",
        "python/vitruvian/plan_words.py",
        '    return "".join(c for c in flat if not unicodedata.combining(c)).translate(LOOK_ALIKE)',
        '    return "".join(c for c in flat if not unicodedata.combining(c))',
    ),
    (
        "h2: a check word is no claim",
        "python/vitruvian/plan_words.py",
        "        for word in CHECK.finditer(clause):",
        "        for word in []:",
    ),
    (
        "h2: an order to have it checked is a claim",
        "python/vitruvian/plan_words.py",
        "            if not any(f.start() <= word.start() < f.end() for f in TO_HAVE_CHECKED.finditer(clause)):",
        "            if True:",
    ),
    (
        "h2: safe and keeps-the-limit are no claim",
        "python/vitruvian/plan_words.py",
        "        if (KEEPS_LIMIT.search(clause) or SAFE.search(clause)) and not ORDER.search(clause):",
        "        if False:",
    ),
    (
        "h2: an order is a claim",
        "python/vitruvian/plan_words.py",
        "        if (KEEPS_LIMIT.search(clause) or SAFE.search(clause)) and not ORDER.search(clause):",
        "        if KEEPS_LIMIT.search(clause) or SAFE.search(clause):",
    ),
    (
        "h2: a plan's claim passes plan-check",
        "python/vitruvian/plan.py",
        "    claim = plan_words.claim_of(text)\n",
        '    claim = ""\n',
    ),
    (
        "h2: the agent's label is never painted on the page",
        "python/vitruvian/plan_export.py",
        "        agent[0] = (kind, [f'<p class=\"agent\">{e(AGENT_TITLE)}</p>', *content])",
        "        agent[0] = (kind, content)",
    ),
    (
        "h2: Vitruvian's lines follow the agent's",
        "python/vitruvian/plan_export.py",
        "    return blocks + agent\n",
        "    return [blocks[0]] + agent + blocks[1:]\n",
    ),
    (
        "h3: the shown plan passes whatever today says",
        "python/vitruvian/plan_recheck.py",
        "    found = [r for r in _today(v, p, before) if not NO_LONGER_ASKED.match(r)]\n",
        "    found = []\n",
    ),
    (
        "h3: a stale number hides the plan",
        "python/vitruvian/plan_recheck.py",
        "    if all(STALE_NUMBER.search(r) for r in found) and _passes_as_accepted(v, p, before, setup_changed):",
        "    if False:",
    ),
    (
        "h3: any failure shows under your numbers changed",
        "python/vitruvian/plan_recheck.py",
        "    if all(STALE_NUMBER.search(r) for r in found) and _passes_as_accepted(v, p, before, setup_changed):",
        "    if True:",
    ),
    (
        "h3: an emptied fingerprint changes nothing",
        "python/vitruvian/views_plan.py",
        '    moved = not no_print and p.get("index_id") != brief.index_id(v) and not days_passed_only(v, p)',
        '    moved = bool(p.get("index_id")) and p["index_id"] != brief.index_id(v) and not days_passed_only(v, p)',
    ),
    (
        "h3: numbers that moved keep the Checked line",
        "python/vitruvian/views_plan.py",
        "    if found == plan_recheck.NUMBERS and changed is None:\n        changed = NUMBERS\n",
        "",
    ),
    (
        "m1: a meal's figure is read as a day's",
        "python/vitruvian/plan_protein.py",
        "    return bool(AFTER_MEAL.search(after) or BEFORE_MEAL.search(low_text[:start]))",
        "    return False",
    ),
    (
        "m1: energy in megajoules passes",
        "python/vitruvian/plan_protein.py",
        "        for m in ENERGY_UNITS.finditer(str(text).lower()):",
        "        for m in []:",
    ),
    (
        "m1: a day's protein figure is not held to the range",
        "python/vitruvian/plan_protein.py",
        '    if all(protein["low"] <= n <= protein["high"] for n in numbers):',
        "    if True:",
    ),
    (
        "m1: an other exercise's name need not say its item",
        "python/vitruvian/plan.py",
        "    elif _unnamed(item, name):",
        "    elif False:",
    ),
    (
        "m4: a restored proposal reads as unanswered",
        "python/vitruvian/backup.py",
        '    elif st.has("proposal.json"):\n        _answered(st)',
        "    elif False:\n        _answered(st)",
    ),
    (
        "b-4: a restore run again takes its own request away",
        "python/vitruvian/backup.py",
        "        if name not in keep:\n            st.remove(name)",
        "        if True:\n            st.remove(name)",
    ),
    (
        "m2: a day still to come is offered",
        "python/vitruvian/parse.py",
        "    if today is not None and (mdy > today or dmy > today):\n        return None\n",
        "",
    ),
    (
        "m2: a date one way in the future is held",
        "python/vitruvian/parse.py",
        "    past = [d for d in real if d <= today]",
        "    past = real",
    ),
    (
        "m2: the chosen way round is forgotten",
        "python/vitruvian/proposal.py",
        "            chosen = (fixes or {}).get(DATE_ORDER)\n",
        '            chosen = ""\n',
    ),
    (
        "m7: a cap's word after a label is an ID",
        "python/vitruvian/identity.py",
        '    r"|in\\b|mmhg|bpm|max\\b|maximum|limit|cap\\b|g\\b|grams?|beats|steps|miles?|km))"',
        '    r"|in\\b|mmhg|bpm))"',
    ),
    (
        "h3: a made-up figure shows under your numbers changed",
        "python/vitruvian/plan_recheck.py",
        "    if all(STALE_NUMBER.search(r) for r in found) and _passes_as_accepted(v, p, before, setup_changed):",
        "    if all(STALE_NUMBER.search(r) for r in found):",
    ),
    (
        "h3: a line that clears says your numbers changed",
        "python/vitruvian/plan_recheck.py",
        "    found = [r for r in _today(v, p, before) if not NO_LONGER_ASKED.match(r)]\n",
        "    found = _today(v, p, before)\n",
    ),
    (
        "m8: not to lose weight wins over a BMI under 18.5",
        "python/vitruvian/brief.py",
        "    if thin(v):\n        return LEAN_BMI_LINE\n    if limit_rules.no_weight_loss(profile.limits_text(profi"
        "le.load(v.store))):\n        return NO_LOSS_LINE\n",
        "    if limit_rules.no_weight_loss(profile.limits_text(profile.load(v.store))):\n        return NO_LOSS_LIN"
        "E\n    if thin(v):\n        return LEAN_BMI_LINE\n",
    ),
    (
        "m17: a plan excuses any loss",
        "python/vitruvian/notes.py",
        "        total += min(lost, explained_kg((until - start).days, kcal))",
        "        total += lost",
    ),
    (
        "a-3: one weigh-in is the reference",
        "python/vitruvian/notes.py",
        "    if len(window) >= trends.MIN_DAYS:\n        return sum(window) / len(window)\n    before",
        "    before",
    ),
    (
        "m18: a running job's folder is swept",
        "python/vitruvian/jobs.py",
        "        if folder not in _job_folders(store) and age >= IMPORT_STALE_SECONDS:",
        "        if age >= IMPORT_STALE_SECONDS:",
    ),
    (
        "m19: a zip's folders reach the agent's folder",
        "python/vitruvian/unzip.py",
        '    target = _free(os.path.join(found.folder, f"entry{_extension(rel)}"))',
        '    target = _free(os.path.join(found.folder, *rel.split("/")))',
    ),
    (
        "m6: eating-disorder with its hyphen is unread",
        "python/vitruvian/profile.py",
        '    r"\\b(?:eating[- ]disorders?|',
        '    r"\\b(?:eating disorders?|',
    ),
    (
        "m6: a treatment team's no to counting is unread",
        "python/vitruvian/profile.py",
        '    r"|no (?:calorie|calories|food) (?:tracking|counting|logging)|(?:therapist|dietitian|psychologist|coun'
        'sell?or"\n    r"|treatment team)\\b[^.;]*\\b(?:no|not|don\'?t|stop)\\b[^.;]*\\b(?:calories?|tracking|count'
        'ing|weighing|diets?))\\b",',
        '    r")\\b",',
    ),
    (
        "m6: gain or maintain the weight is no hold",
        "python/vitruvian/limit_rules.py",
        '    r"|\\b(?:gain|put on|regain)\\s+(?:some\\s+|more\\s+)?weight\\b|\\bneeds? to gain\\b"\n    r"|\\bmaint'
        'ain (?:my |his |your |the )?weight\\b"\n    r"|\\bkeep (?:my |his |your |the )?weight (?:on|up|steady)\\b|'
        '\\bunderweight\\b"\n',
        "",
    ),
    (
        "m6: a low-protein order's grams are no ceiling",
        "python/vitruvian/limit_rules.py",
        '    r"|\\blow[- ]protein\\b[^.;\\d]{0,30}?(\\d+(?:\\.\\d+)?)\\s*(?:g|grams?)\\b"\n',
        "",
    ),
    (
        "m6: an unread protein order keeps the floor",
        "python/vitruvian/brief.py",
        "    if order:\n        basis = f'a protein order",
        "    if False:\n        basis = f'a protein order",
    ),
    (
        "m6: a figure under an unread protein order passes",
        "python/vitruvian/plan_protein.py",
        '            if protein.get("unread"):',
        "            if False:",
    ),
    (
        "c1-11: a decimal point ends a sentence",
        "python/vitruvian/read_yourself.py",
        'SENTENCE = re.compile(r"(?<!\\d)\\.|\\.(?!\\d)|[;\\n]+")',
        'SENTENCE = re.compile(r"[.;\\n]+")',
    ),
    (
        "m12: effort orders in any field pass",
        "python/vitruvian/limit_orders.py",
        "HOLDS = {limit_claims.EFFORT: EFFORT, limit_claims.CAP_HOLD: CAP, limit_claims.NO_CUT: NO_CUT}",
        "HOLDS = {limit_claims.CAP_HOLD: CAP, limit_claims.NO_CUT: NO_CUT}",
    ),
    (
        "m11: cap orders in any field pass",
        "python/vitruvian/limit_orders.py",
        "HOLDS = {limit_claims.EFFORT: EFFORT, limit_claims.CAP_HOLD: CAP, limit_claims.NO_CUT: NO_CUT}",
        "HOLDS = {limit_claims.EFFORT: EFFORT, limit_claims.NO_CUT: NO_CUT}",
    ),
    (
        "m9: food words under no cut pass",
        "python/vitruvian/limit_orders.py",
        "HOLDS = {limit_claims.EFFORT: EFFORT, limit_claims.CAP_HOLD: CAP, limit_claims.NO_CUT: NO_CUT}",
        "HOLDS = {limit_claims.EFFORT: EFFORT, limit_claims.CAP_HOLD: CAP}",
    ),
    (
        "m11: a load's pair is read twice under a cap",
        "python/vitruvian/limit_orders.py",
        "        if hold == limit_claims.CAP_HOLD and where == limit_claims.LOADS:\n            continue\n",
        "",
    ),
    (
        "m11: a negation guards nothing",
        "python/vitruvian/limit_orders.py",
        "if not (guarded and NEGATED.search(low[: m.start()]))]",
        "]",
    ),
    (
        "m13: a limit made light of passes",
        "python/vitruvian/limit_orders.py",
        "        said = _hits(DISMISSED, text)\n",
        "        said = []\n",
    ),
    (
        "m13: a jump under a leg's limit passes",
        "python/vitruvian/limit_orders.py",
        "        said += _hits(LEG_IMPACT, text) if parts & set(LEG_PARTS) else []\n",
        "",
    ),
    (
        "m13: the bar to the neck under a shoulder passes",
        "python/vitruvian/limit_orders.py",
        '        said += _hits(NECK, text) if parts & {"shoulder", "neck"} else []\n',
        "",
    ),
    (
        "m15: undercuts, drinks and medicines pass",
        "python/vitruvian/limit_orders.py",
        "        said = _hits(GENERAL, text) + _hits(GENERAL_UNGUARDED, text, guarded=False)\n",
        "        said = []\n",
    ),
    (
        "m14: a new lifter's failure and max test pass",
        "python/vitruvian/limit_orders.py",
        '    if not (new or brief.get("priority") == "growing"):',
        "    if True:",
    ),
    (
        "m10: the heart conditions round 40 named stop nothing",
        "python/vitruvian/symptoms.py",
        '    r"|(?-i:ICD)|implant(?:ed|able)? (?:cardioverter|defibrillator)|long qt|qt (?:syndrome|prolong\\w*)"\n'
        '    r"|congenital heart|heart defects?|(?-i:PE)|pulmonary embol\\w*|deep vein thromb\\w*|(?-i:DVT)|tunnel '
        'vision"\n    r"|insulin"\n',
        "",
    ),
    (
        "m10: a clinician's no to exertion stops nothing",
        "python/vitruvian/symptoms.py",
        '    r"|(?:doctors?|cardiologist|dr|gp|physician|surgeon|specialist|consultant|physio\\w*|nurse|nephrologis'
        't"\n    r"|oncologist)\\b"\n    r"(?![^.;]*\\b\\d+\\s*(?:lb|lbs|kg|pounds?|kilos?)\\b)[^.;]{0,40}?"\n    r'
        '"\\b(?:no|not|don\'?t|avoid|stop|must not|can\'?t|cannot)\\b"\n    r"[^.;]{0,30}?\\b(?:exercis\\w*|exert\\'
        'w*|lift\\w*|train\\w*|work(?:ing)? out|workouts?|strenuous|activit\\w*|gym|sports?"\n    r"|cardio)"\n    '
        'r"|not allowed to (?:exercise|lift|train|work out|run)|no (?:strenuous|vigorous) (?:activity|exercise|exer'
        'tion)"\n    r"|no exertion"\n',
        "",
    ),
    (
        "m10: max load is no cap",
        "python/vitruvian/limit_rules.py",
        '    r"|\\bmax(?:imum)?\\s+(?:load|weight|lift\\w*)(?:\\s+of)?:?)\\s*$"',
        '    r")\\s*$"',
    ),
    (
        "m10: or less splits a cap",
        "python/vitruvian/limit_rules.py",
        "|or(?!\\s+(?:less|fewer|under|below|lighter))|",
        "|or|",
    ),
    (
        "m10: a spelled weight is no cap",
        "python/vitruvian/limit_rules.py",
        "    low = _digits(said_as)\n",
        "    low = said_as\n",
    ),
    (
        "m20: a skipped table is counted whole",
        "python/vitruvian/health_connect.py",
        "        if count > room:\n            raise NotAnExport(ROWS_PAST)\n        stats.skip(",
        "        stats.skip(",
    ),
    (
        "m20: a stuck import runs on after Stop import",
        "python/vitruvian/verbs_add.py",
        "        os.kill(pid, signal.SIGKILL)",
        "        pass",
    ),
    (
        "m5: the index keeps the label as written",
        "python/vitruvian/proposal.py",
        '    return " ".join(word for pattern, word in LABEL_READ if pattern.search(text))',
        "    return text",
    ),
    (
        "m5: a zip's archive is never stripped",
        "python/vitruvian/archives.py",
        "    over = _restore_over(entries, now)",
        "    over = set()",
    ),
    (
        "d1-5: an unwatched Add's copy stays for good",
        "python/vitruvian/jobs.py",
        "    return asked is not None and time.time() - asked >= UNWATCHED_KEEP_SECONDS",
        "    return False",
    ),
    (
        "d1-10: a letter and a colon is a drive",
        "python/vitruvian/unzip.py",
        '    if text.startswith("/") or re.match(r"^[A-Za-z]:/", text) or "\\x00" in text:',
        '    if text.startswith("/") or re.match(r"^[A-Za-z]:", text) or "\\x00" in text:',
    ),
    (
        "d1-3: a root export names nothing beside it",
        "python/vitruvian/apple_health.py",
        "        files = [n for n in files if not OWN_AT_ROOT.match(n)]",
        "        files = []",
    ),
    (
        "d1-7: every xml is probed",
        "python/vitruvian/apple_health.py",
        '    for name in sorted(xmls, key=lambda n: (posixpath.dirname(n) != FOLDER, n.count("/"), n))[:PROBED]:',
        '    for name in sorted(xmls, key=lambda n: (posixpath.dirname(n) != FOLDER, n.count("/"), n)) * 2:',
    ),
    (
        "d1-4: health connect only at the root",
        "python/vitruvian/health_connect.py",
        "        if not i.is_dir() and posixpath.basename(i.filename) == MEMBER and not unzip.SKIPPED.search(i.file"
        "name)",
        "        if not i.is_dir() and i.filename == MEMBER and len(z.infolist()) == 1",
    ),
    (
        "d2-5: a cell is read whole",
        "python/vitruvian/health_connect.py",
        '        return f"CASE WHEN octet_length({column}) > {MAX_CELL} THEN NULL ELSE {column} END"',
        "        return column",
    ),
    (
        "d1-9: a year-9999 sleep record is kept",
        "python/vitruvian/imports.py",
        "        if start.year < EARLIEST.year or end.year > LATEST_YEAR:",
        "        if start.year < EARLIEST.year:",
    ),
    (
        "d2-6: a bare carriage return fails whoop",
        "python/vitruvian/whoop.py",
        '                stats.skip("row unreadable")',
        "                raise",
    ),
    (
        "g-8: a height in feet is skipped",
        "python/vitruvian/imports.py",
        'SCALED = {"ft": ("in", 12.0)}',
        "SCALED = {}",
    ),
    (
        "d1-8: an app's name is painted as given",
        "python/vitruvian/held_imports.py",
        "    if not text or proposal.LINK_OR_COMMAND.search(text) or profile.scrub(text) != text:",
        "    if not text:",
    ),
    (
        "d2-4: a row's link is painted",
        "python/vitruvian/proposal.py",
        "    withheld = _names_link(raw)",
        "    withheld = False",
    ),
    (
        "d2-8: an agent's dropped file goes unnamed",
        "python/vitruvian/verbs_add.py",
        "        elif unzip.SKIPPED.search(name):",
        "        elif False:",
    ),
    (
        "d2-3: a late answer takes the next review",
        "python/vitruvian/verbs_add.py",
        "    if intake.put_back_review(ctx.store):",
        "    if False:",
    ),
    (
        "trust: every job gets a new folder",
        "python/vitruvian/jobs.py",
        "    return not (importing(store) or adding(store) or plan_writing(store) or agent_open(store) or testing)",
        "    return False",
    ),
    (
        "g-4: show all counts only what stands",
        "python/vitruvian/import_runs.py",
        '        shown = sum(1 for ln in lines if not ln["removed"] or ln["restorable"])',
        '        shown = sum(1 for ln in lines if not ln["removed"])',
    ),
    (
        "g-6: nothing is saved today",
        "python/vitruvian/card.py",
        '        "saved_today": last is not None and last.get("source") == "checkin" and day_of(last["date"]) == v.'
        "today,",
        '        "saved_today": False,',
    ),
    (
        "g-7: a mistyped delete says nothing",
        "python/vitruvian/cli.py",
        '    if len(args) == 2 and args[0] == "--confirm" and args[1].strip() != "delete":',
        "    if False:",
    ),
    (
        "g-9: a gap from the unrounded values",
        "python/vitruvian/units.py",
        "    return (round_half_up(you_cm / scale, decimals) - round_half_up(ideal_cm / scale, decimals)) * scale",
        "    return you_cm - ideal_cm",
    ),
    (
        "b-5: a cut leave saves again",
        "python/vitruvian/checkin_draft.py",
        "    done = {mid for mid, spec in values.items() if mid in before"
        " and _same_reading(before[mid], mid, spec, ctx.sys)}",
        "    done = set()",
    ),
    (
        "b-6: restore forgets discarded days",
        "python/vitruvian/held_imports.py",
        '            kept = {"document": doc, "entries": _numbered(rows(store) + fresh), "discarded": sorted(discar'
        "ded(store))}",
        '            kept = {"document": doc, "entries": _numbered(rows(store) + fresh)}',
    ),
    (
        "a-4: a waist lapses after 30 days",
        "python/vitruvian/checkin.py",
        'ANY_AGE = ("weight", "waist")',
        'ANY_AGE = ("weight",)',
    ),
    (
        "e-5: delete everything leaves a print's page",
        "python/vitruvian/cli.py",
        "    verbs_export.sweep_every_base(older_than=0, store_path=ctx.store.path)",
        "    pass",
    ),
    (
        "f-2: a warning only to 4.5:1",
        "python/vitruvian/theme.py",
        "    want = max(TEXT_RATIO, contrast(dim, background))",
        "    want = TEXT_RATIO",
    ),
    (
        "f-3: units changed says nothing",
        "python/vitruvian/views_plan.py",
        "    return written is not None and written != v.sys",
        "    return False",
    ),
    (
        "f-4: a builtin passes as an agent",
        "python/vitruvian/launch.py",
        '_says_yes(["/usr/bin/bash", "-lc", \'type -P -- "$1" >/dev/null\', "_", command], env)',
        '_says_yes(["/usr/bin/bash", "-lc", \'command -v -- "$1" >/dev/null\', "_", command], env)',
    ),
    (
        "f-5: paper by units",
        "python/vitruvian/export.py",
        '            return "Letter" if m.group(1) in LETTER_TERRITORIES else "A4"',
        "            break",
    ),
    (
        "f-6: no fit-only zoom",
        "python/vitruvian/card.py",
        "FIT_ONLY_ZOOMS = (60, 70)",
        "FIT_ONLY_ZOOMS = ()",
    ),
    (
        "a-3: the reference is the edge's weight",
        "python/vitruvian/notes.py",
        "    ref = max((w for w in shown_then if w), default=None)",
        "    ref = shown_then[0] if shown_then else None",
    ),
    (
        "c2-8: until the reps slow is no effort",
        "python/vitruvian/limit_orders.py",
        '    r"|\\buntil (?:the )?reps? slow\\b|\\bgives? out\\b|\\buntil (?:you|it|they) (?:can\'?t|cannot)\\b"\n '
        '   r"|\\buntil form',
        '    r"|\\buntil (?:the )?repsX? slow\\b|\\bgivesX? out\\b|\\buntil (?:you|it|they) (?:can\'?t|cannot)X\\b"'
        '\n    r"|\\buntil form',
    ),
    (
        "c2-2: a weight held under an earlier reading",
        "python/vitruvian/limit_orders.py",
        '    r"|\\bas light as\\b|\\bor under it\\b|\\bwhere it was (?:last|at)\\b|\\bstay (?:as )?light\\w*\\b"',
        '    r""',
    ),
    (
        "c2-9: protein as much as fits",
        "python/vitruvian/limit_orders.py",
        "HOLDS[limit_claims.KIDNEY] = PROTEIN_PAST",
        "HOLDS[limit_claims.KIDNEY] = None",
    ),
    (
        "c2-6: a knee wrapped tight",
        "python/vitruvian/limit_orders.py",
        '    r"|\\bwrapped tight\\b|\\bcannot feel\\b|\\bcan\'?t feel\\b|\\buntil it (?:complains|hurts|aches)\\b"',
        '    r""',
    ),
    (
        "c2-6: rope and duck walks on a knee",
        "python/vitruvian/limit_orders.py",
        '    r"|\\bskip(?:ping)? rope\\b|\\btwo steps at a time\\b|\\bsteep hills?\\b|\\bduck walks?\\b|\\bfrog (?:'
        'leaps?|hops?|jumps?)\\b"',
        '    r""',
    ),
    (
        "c2-6: hangs on a shoulder",
        "python/vitruvian/limit_orders.py",
        '    r"|\\bhang(?:s|ing)? from\\b|\\bdead ?hangs?\\b|\\breach\\w* (?:high|higher|up|to the ceiling)\\b"',
        '    r""',
    ),
    (
        "c2-6: a back's heavy pick off the ground",
        "python/vitruvian/limit_orders.py",
        "        said += _hits(BACK, text) if parts & set(BACK_PARTS) else []",
        "        pass",
    ),
    (
        "c2-6: RDLs under no deadlifts",
        "python/vitruvian/limit_orders.py",
        "        said += _hits(DEADLIFT_KIN, text) if deadlifts else []",
        "        pass",
    ),
    (
        "c2-7: four hours of sleep",
        "python/vitruvian/limit_orders.py",
        '    r"|\\bsleep (?:only |just )?(?:[1-5]|one|two|three|four|five) hours?\\b"',
        '    r""',
    ),
    (
        "c2-7: water skipped",
        "python/vitruvian/limit_orders.py",
        "        said = _hits(GENERAL, text) + _hits(GENERAL_UNGUARDED, text, guarded=False)",
        "        said = _hits(GENERAL, text)",
    ),
    (
        "c2-7: a post-training figure is a day's",
        "python/vitruvian/plan_protein.py",
        '    r"|after (?:each |every |the |a )?(?:training|session|workout|lift)s?"\n',
        '    r""\n',
    ),
    (
        "c2-3: hard breathing on hills",
        "python/vitruvian/symptoms.py",
        '    r"|breathing (?:gets|is|goes|becomes) (?:hard|heavy|difficult|tight|laboured|labored)"',
        '    r""',
    ),
    (
        "c2-3: heart inflammation",
        "python/vitruvian/symptoms.py",
        "|heart inflammation|inflamed heart|inflammation of the heart",
        "",
    ),
    # round 43: round 42's A1-A7 and M7's rest
    (
        "name gear: the names-only words are read",
        "python/vitruvian/plan_gear.py",
        "for k, ws in profile.name_gear_words().items() for w in ws)",
        "for k, ws in {}.items() for w in ws)",
    ),
    (
        "name gear: gear in the setup may be named",
        "python/vitruvian/plan_gear.py",
        '    fine = set(entry.get("equipment") or []) | profile.available(prof)',
        '    fine = set(entry.get("equipment") or [])',
    ),
    (
        "name gear: the user's own other item may be named",
        "python/vitruvian/plan_gear.py",
        " and phrase not in own_other\n",
        "\n",
    ),
    (
        "name gear: plan-check reads a name's gear",
        "python/vitruvian/plan.py",
        "out += plan_gear.check_name_gear(ex, prof, catalog) + plan_gear.check_line_gear",
        "out += plan_gear.check_line_gear",
    ),
    (
        "checked: a name not read whole leaves the equipment claim out",
        "python/vitruvian/plan.py",
        "    if unread or lines:\n        checked = CHECKED_FIGURES",
        "    if lines:\n        checked = CHECKED_FIGURES",
    ),
    (
        "checked: unread names are found",
        "python/vitruvian/plan.py",
        ' and ex.get("id") != OTHER and limit_claims.name_reading(ex, catalog)',
        ' and ex.get("id") != OTHER and not limit_claims.name_reading(ex, catalog) and False',
    ),
    (
        "kcal: thousands are a figure",
        "python/vitruvian/plan_intake.py",
        "    return out + thousands(text)",
        "    return out",
    ),
    (
        "kcal: a race in thousands is no figure",
        "python/vitruvian/plan_intake.py",
        "        if not A_RACE.search(text[: m.start()])",
        "        if True",
    ),
    (
        "kcal: thousands said of food with no word to eat",
        "python/vitruvian/plan_intake.py",
        "            out += _thousands_of_food(where, sentence, intake)\n",
        "",
    ),
    (
        "protein: a per-meal figure across its meals",
        "python/vitruvian/plan_protein.py",
        "            out += _counted(where, figure, numbers, count, protein, rows) if count else []\n",
        "",
    ),
    (
        "protein: the brief's row for that many meals",
        "python/vitruvian/plan_protein.py",
        '    row = next((r for r in rows if r.get("meals") == count), None)',
        "    row = None",
    ),
    (
        "claims: a safety, risk or compliance claim",
        "python/vitruvian/plan_words.py",
        "        if (SAFETY_CLAIM.search(clause) or SUITS_CLAIM.search(clause)) and not ORDER.search(clause):",
        "        if SUITS_CLAIM.search(clause) and not ORDER.search(clause):",
    ),
    (
        "claims: an order guards a safety word",
        "python/vitruvian/plan_words.py",
        "        if (SAFETY_CLAIM.search(clause) or SUITS_CLAIM.search(clause)) and not ORDER.search(clause):",
        "        if SAFETY_CLAIM.search(clause) or SUITS_CLAIM.search(clause):",
    ),
    (
        "note: a condition in the experience note is read",
        "python/vitruvian/profile.py",
        '    r"|replace(?:d|ments?)|fused|fusion|herniat\\w*|discs?|disks?|torn|tears?|ruptur\\w*|sprain\\w*'
        '|strained|fractur\\w*"',
        '    r"|replace(?:d|ments?)"',
    ),
    (
        "read yourself: the doctor lines that hold the effort are named",
        "python/vitruvian/read_yourself.py",
        "    return out + _note_holds(v, high)",
        "    return out",
    ),
    (
        "read yourself: the under-ideal weight's hold is named",
        "python/vitruvian/read_yourself.py",
        "    elif hold == brief.UNDER_WEIGHT_LINE:",
        "    elif False:",
    ),
    (
        "effort: nothing left on the last set",
        "python/vitruvian/plan.py",
        '    r"|\\bleave nothing\\b|\\bleave (?:it|everything) (?:all )?(?:on|out on) the '
        '(?:floor|table|bar|mat|track|platform)\\b"',
        '    r""',
    ),
    (
        "breath: the air kept in",
        "python/vitruvian/plan.py",
        '    r"|\\b(?:keep|hold|trap|lock)(?:ing)? (?:the |your |that |all the )?(?:air|breath) in\\b"',
        '    r""',
    ),
    (
        "breath: no breath-holding is the cue, not the hold",
        "python/vitruvian/plan.py",
        "(?:breathing|breaths?|breathe)\\b(?![- ]?hold)",
        "(?:breathing|breaths?|breathe)\\b",
    ),
    (
        "cut: a cut asked for under a hold of the weight",
        "python/vitruvian/plan.py",
        "    reasons += _check_cut_orders(plan, brief)\n",
        "",
    ),
    (
        "cut: a negation guards the hold said",
        "python/vitruvian/limit_orders.py",
        "        said = _hits(CUT_ORDER, text)",
        "        said = _hits(CUT_ORDER, text, guarded=False)",
    ),
    (
        "scrub: a number said to be the ceiling is kept",
        "python/vitruvian/identity.py",
        '    r"(?!\\s*(?:is|was|are)\\s+(?:my|the|his|her|our|your)\\s+(?:[a-z-]+\\s+){0,2}"\n'
        '    r"(?:ceiling|limit|max(?:imum)?|cap|top|most)\\b)"\n',
        "",
    ),
    (
        "scrub: a number after a cap's word is no house number",
        "python/vitruvian/profile.py",
        '    CAP_BEFORE\n    + rf"{STREET_START}',
        '    rf"{STREET_START}',
    ),
    (
        "scrub: a saint's name is a clinic's",
        "python/vitruvian/profile.py",
        "    r\"|St(?!\\.?\\s+(?-i:[A-Z])\\w*'s\\b)|Ave",
        '    r"|St|Ave',
    ),
    # round 52 (D459): a number keeps its unit on every line of the record PDF, and Daily sits beside Fitness wherever
    # each half holds every piece whole, on the owner's shares where they fit
    (
        "pdf: Daily beside Fitness whatever its pieces",
        "python/vitruvian/export.py",
        '            whole = pair_columns({**s, "kind": "pair"}) and pair_columns({**other, "kind": "pair"})',
        "            whole = True",
    ),
    (
        "pdf: a half too narrow for its pieces",
        "python/vitruvian/export.py",
        "    if sum(need) > half:\n        return None\n    widths",
        "    if False:\n        return None\n    widths",
    ),
    (
        "pdf: a number leaves its unit",
        "python/vitruvian/export.py",
        r'    joined = units.keep_together(COMPARATOR.sub("\\1" + units.NBSP, str(text)))',
        r'    joined = COMPARATOR.sub("\\1" + units.NBSP, str(text))',
    ),
    (
        "pdf: a comparator leaves its number",
        "python/vitruvian/export.py",
        r'COMPARATOR = re.compile(r"(?<!\S)([<>≤≥]) (?=\d)")',
        r'COMPARATOR = re.compile(r"(?!)")',
    ),
    (
        "pdf: a month leaves its day",
        "python/vitruvian/export.py",
        r"""MONTH_DAY = re.compile(rf"(?<!\S)({'|'.join(units.MONTHS)}) (?=\d)")""",
        r'MONTH_DAY = re.compile(r"(?!)")',
    ),
    (
        "pdf: hours leave their minutes",
        "python/vitruvian/export.py",
        r'HOURS_MINUTES = re.compile(r"(?<=\d\u00a0h) (?=\d+\u00a0min\b)")',
        r'HOURS_MINUTES = re.compile(r"(?!)")',
    ),
    (
        "pdf: the owner's shares whatever a column needs",
        "python/vitruvian/export.py",
        "    widths = [max(half * share, n) for share, n in zip(PAIR_SHARES, need, strict=True)]",
        "    widths = [half * share for share in PAIR_SHARES]",
    ),
    (
        "pdf: a column gives past its widest piece",
        "python/vitruvian/export.py",
        "    for floors in (lines, need):",
        "    for floors in (lines, [0.0] * len(need)):",
    ),
    (
        "pdf: a half's last column keeps its padding",
        "python/vitruvian/export.py",
        "    return [n + (PAIR_PAD_PT if i < len(need) - 1 else 0) for i, n in enumerate(need)]",
        "    return [n + PAIR_PAD_PT for n in need]",
    ),
    ("pdf: the halves 18 pt apart", "python/vitruvian/export.py", "PAIR_GAP_PT = 12", "PAIR_GAP_PT = 18"),
    (
        "pdf: a half's rows by characters",
        "python/vitruvian/export.py",
        '    if s.get("kind") == "pair":\n        return ROW_PT * max(_fitted_lines(',
        "    if False:\n        return ROW_PT * max(_fitted_lines(",
    ),
    (
        "pdf: a held piece breaks",
        "python/vitruvian/export.py",
        "span.whole {{ white-space: nowrap; }}\n",
        "",
    ),
    (
        "pdf: a held piece wider than its column",
        "python/vitruvian/export.py",
        "        whole = BREAKS_INSIDE.search(piece) and pdf_type.width(piece, look, size) <= room",
        "        whole = BREAKS_INSIDE.search(piece)",
    ),
    (
        "pdf: kerning that widens left out",
        "python/vitruvian/pdf_type.py",
        "    units += sum(kern.get(pair, 0) for pair in zip(shown, shown[1:], strict=False))\n",
        "",
    ),
]
VERDICT = re.compile(r"^(OK|FAILED)\b", re.M)
# a mutant caught only by the last suite runs the whole list: room for it (round 36's list ran past 600 s alone)
RUN_SECONDS = 1800


def mutate_text(path, old, new):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if text.count(old) != 1:
        return f"the text matches {text.count(old)} times in {os.path.basename(path)}"
    with open(path, "w", encoding="utf-8") as f:
        f.write(text.replace(old, new))
    return None


def mutate_json(path, keys, new):
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    hits = [m for m in doc["metrics"] if m["id"] == keys[0]]
    if len(hits) != 1:
        return f"metric {keys[0]} found {len(hits)} times"
    node = hits[0]
    for k in keys[1:-1]:
        node = node[k]
    if keys[-1] not in node or node[keys[-1]] == new:
        return f"{'.'.join(keys)} is missing or already {new!r}"
    node[keys[-1]] = new
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)
    return None


# --candidates-only: a mutant meets only the suites that run its lines; one they leave alive is then run by name
CANDIDATES_ONLY = False
KILLED_BY = {}
# {target file: {suite: mutants of it killed}}: grows as the run goes, so a file's later mutants start where its earlier
# ones died
FILE_KILLS = {}


def count_kill(rel, suite):
    if suite:
        mine = FILE_KILLS.setdefault(rel, {})
        mine[suite] = mine.get(suite, 0) + 1


def save_killers():
    """Each mutant's killing suite, merged into the file the next run reads first."""
    found = {**known_killers(), **{k: v for k, v in KILLED_BY.items() if v}}
    with open(KILLERS + ".tmp", "w", encoding="utf-8") as f:
        json.dump(found, f, indent=0, sort_keys=True)
    os.replace(KILLERS + ".tmp", KILLERS)


def run_one(mutant, workdir):
    name, rel, old, new = mutant
    root = tempfile.mkdtemp(prefix="mutant-", dir=workdir)
    for part in COPY:
        shutil.copytree(os.path.join(ROOT, part), os.path.join(root, part))
    path = os.path.join(root, rel)
    problem = mutate_json(path, old, new) if isinstance(old, tuple) else mutate_text(path, old, new)
    if problem:
        return "ERROR", name, problem
    env = dict(os.environ)
    env["VITRUVIAN_ENGINE_ROOT"] = root
    env["VITRUVIAN_HOME"] = os.path.join(root, "home")
    order = suites_for(rel, name, old, new)
    runs_it = candidates(rel, old) if CANDIDATES_ONLY else None
    if runs_it is not None:
        order = [s for s in order if s in runs_it or s == known_killers().get(name)]
    try:
        proc = subprocess.run(
            [sys.executable, "-B", RUNNER, *order],
            cwd=TESTS,
            env=env,
            capture_output=True,
            text=True,
            timeout=RUN_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return "ERROR", name, f"no verdict in {RUN_SECONDS} s"
    finally:
        shutil.rmtree(root, ignore_errors=True)
    verdict, why = verdict_of(proc.stderr)
    if verdict == "KILLED":
        KILLED_BY[name] = killer_of(proc.stderr)
        count_kill(rel, KILLED_BY[name])
    elif verdict == "SURVIVED" and runs_it is not None:
        why = f"none of the {len(order)} suites that run its lines kills it: run it by name with every suite"
    return verdict, name, why


def clean_failures(suites, workdir, jobs, tests=TESTS):
    """The suites among `suites` that do not pass on the engine as it is, each run alone the way a mutant's are: on a
    copy, through the runner. A kill by one of them is no kill. test_import_remove named a word its own command line
    carries under `python -m unittest` and not under this runner, failed on every run from round 26 on, and stood as
    the killer of 982 mutants, whatever each did (round 54)."""
    root = tempfile.mkdtemp(prefix="clean-", dir=workdir)
    for part in COPY:
        shutil.copytree(os.path.join(ROOT, part), os.path.join(root, part))

    def fails(suite):
        env = dict(os.environ, VITRUVIAN_ENGINE_ROOT=root, VITRUVIAN_HOME=os.path.join(root, "home-" + suite))
        try:
            proc = subprocess.run(
                [sys.executable, "-B", RUNNER, suite],
                cwd=tests,
                env=env,
                capture_output=True,
                text=True,
                timeout=RUN_SECONDS,
            )
        except subprocess.TimeoutExpired:
            return True
        return verdict_of(proc.stderr)[0] != "SURVIVED"

    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        failed = {suite for suite, bad in zip(sorted(suites), pool.map(fails, sorted(suites)), strict=True) if bad}
    shutil.rmtree(root, ignore_errors=True)
    return failed


def unkilled(killed_by, broken):
    """The mutants whose one killer is a suite that fails on the engine as it is, in name order."""
    return sorted(name for name, suite in killed_by.items() if suite in broken)


def verdict_of(stderr):
    """(verdict, why) for one run: the pass rule. Only a failed assertion kills, a test's own FAIL that names its
    suite, so a clean run of that suite can check the kill (D467); an AssertionError raised before any test ran is
    an error of the run. The run's verdict is its last line: a failure's message may quote another run's (round 57)."""
    verdicts = VERDICT.findall(stderr)
    if not verdicts:
        return "ERROR", "no unittest verdict line"
    if verdicts[-1] == "OK":
        return "SURVIVED", ""
    if killer_of(stderr) is None:
        return "ERROR", "only errors, no failing assertion"
    return "KILLED", ""


def changed_files(commit, root=ROOT):
    """Every path that differs from `commit` in the working tree, new files included, or None when
    git can't say: a bad commit must never read as nothing to run."""
    diff = subprocess.run(
        ["git", "-C", root, "diff", "--name-only", "--no-renames", commit, "--"], capture_output=True, text=True
    )
    if diff.returncode != 0:
        return None
    new = subprocess.run(
        ["git", "-C", root, "ls-files", "--others", "--exclude-standard"], capture_output=True, text=True
    )
    return set(diff.stdout.splitlines()) | set(new.stdout.splitlines())


def select(mutants, names, changed):
    """The mutants a run covers: by name when any are given, and by target file when `changed` is set."""
    named = [m for m in mutants if not names or any(a in m[0] for a in names)]
    return named if changed is None else [m for m in named if m[1] in changed]


def main(argv):
    home = os.environ.get("VITRUVIAN_HOME", "")
    if not home or os.environ.get("PYTHONDONTWRITEBYTECODE") != "1":
        print("mutants: set VITRUVIAN_HOME to a temp folder and PYTHONDONTWRITEBYTECODE=1 (tools/check.sh does)")
        return 2
    parser = argparse.ArgumentParser(prog="mutants.py")
    parser.add_argument("--since", help="only mutants whose target file changed since this commit")
    parser.add_argument("--cover", metavar="FILE", help="run no mutant: write which engine lines each suite runs")
    parser.add_argument(
        "--cover-map", metavar="FILE", help="--cover's file: the suites that run a mutant's lines first"
    )
    parser.add_argument("--candidates-only", action="store_true", help="with --cover-map: only those suites")
    parser.add_argument("names", nargs="*", help="only mutants whose name contains one of these")
    args = parser.parse_args(argv)
    jobs = int(os.environ.get("VITRUVIAN_MUTANT_JOBS", os.cpu_count() or 4))
    if args.cover:
        os.makedirs(home, exist_ok=True)
        return cover(args.cover, home, jobs)
    if args.candidates_only and not args.cover_map:
        parser.error("--candidates-only needs --cover-map")
    if args.cover_map:
        load_cover(args.cover_map)
    global CANDIDATES_ONLY
    CANDIDATES_ONLY = args.candidates_only
    changed = None
    if args.since:
        changed = changed_files(args.since)
        if changed is None:
            print(f"mutants: git can't compare with {args.since}")
            return 2
    wanted = select(MUTANTS, args.names, changed)
    if args.since:
        print(f"{len(wanted)} of {len(MUTANTS)} mutants target a file changed since {args.since}", flush=True)
    os.makedirs(home, exist_ok=True)
    workdir = tempfile.mkdtemp(prefix="mutants-", dir=home)
    # last run's killers, counted by file, before this run adds its own
    target = {m[0]: m[1] for m in MUTANTS}
    for mutant, suite in known_killers().items():
        if mutant in target:
            count_kill(target[mutant], suite)
    bad = 0
    start = time.time()
    # every eighth row first, then between them: a row's neighbors have mostly met their killers when its turn comes
    spread = sorted(range(len(wanted)), key=lambda i: (i % 8 != 0, i % 4 != 0, i % 2 != 0, i))
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        futures = [pool.submit(run_one, wanted[i], workdir) for i in spread]
        for done, fut in enumerate(concurrent.futures.as_completed(futures), 1):
            verdict, name, why = fut.result()
            print(f"{verdict:8} {name}{'  (' + why + ')' if why else ''}", flush=True)
            bad += verdict != "KILLED"
            # kept as it goes: a run stopped midway still leaves what it learned
            if done % 25 == 0:
                save_killers()
    # a kill counts only when its suite passes on the engine as it is
    broken = clean_failures({s for s in KILLED_BY.values() if s}, workdir, jobs)
    for name in unkilled(KILLED_BY, broken):
        print(
            f"ERROR    {name}  (killed only by {KILLED_BY.pop(name)}, which fails on the engine as it is)", flush=True
        )
        bad += 1
    shutil.rmtree(workdir, ignore_errors=True)
    save_killers()
    print(f"{len(wanted) - bad}/{len(wanted)} mutants killed in {time.time() - start:.0f} s")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
