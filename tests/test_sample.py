"""The sample-data folders (§5.1 sample mode): reproducible, synthetic, and every view has content."""

import filecmp
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import helpers
from test_coach import MISSED_DAY

TOOL = os.path.join(helpers.REPO, "tools", "sample_fixture.py")


def regenerate(name, *flags):
    out = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), name)
    subprocess.run([sys.executable, "-B", TOOL, out, "--today", "2026-10-30", *flags], check=True, capture_output=True)
    return out


def same_tree(a, b):
    cmp = filecmp.dircmp(a, b)
    if cmp.left_only or cmp.right_only or cmp.diff_files or cmp.funny_files:
        return False
    _, mismatch, errors = filecmp.cmpfiles(a, b, cmp.common_files, shallow=False)
    return (
        not mismatch and not errors and all(same_tree(os.path.join(a, d), os.path.join(b, d)) for d in cmp.common_dirs)
    )


def copy(name):
    dst = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), name)
    shutil.copytree(os.path.join(helpers.FIXTURES, name), dst)
    return dst


class SampleTest(unittest.TestCase):
    def test_the_committed_folders_are_the_generator_output(self):
        self.assertTrue(same_tree(regenerate("sample"), os.path.join(helpers.FIXTURES, "sample")))
        self.assertTrue(
            same_tree(regenerate("sample-review", "--review"), os.path.join(helpers.FIXTURES, "sample-review"))
        )

    def test_every_view_has_content(self):
        card, _ = helpers.run(copy("sample"), "card")
        self.assertTrue(card["sample"])
        self.assertEqual((card["bar"]["attention"], card["bar"]["spinning"]), (False, False))
        self.assertEqual(card["start_view"], "body")
        self.assertEqual(len(card["body"]["tape"]), 13)
        self.assertEqual(card["plan"]["state"], "active")
        self.assertTrue(card["plan"]["sessions"] and card["plan"]["summary"] and card["plan"]["profile_line"])
        # D137: every exercise states its dose; every session its time against the setup's
        first = card["plan"]["sessions"][0]
        self.assertEqual(first["exercises"][0]["prescription"], "4 × 6–8 reps · rest 120 s · 2 reps in reserve")
        self.assertEqual(first["minutes"], "about 47 of your 60 min, warm-up included")
        for s in card["plan"]["sessions"]:
            self.assertTrue(all(ex["prescription"] for ex in s["exercises"]), s["name"])
        self.assertTrue(card["health"]["daily"] and card["health"]["labs"])
        # D133: vitamin D maps and shows under Labs; D163: no other results, no homocysteine
        self.assertIn("vitamin_d_25oh", [r["id"] for r in card["health"]["labs"]])
        self.assertNotIn("other", card["health"])
        self.assertNotIn("HOMOCYSTEINE", json.dumps(card))
        # documents; the sample's typed values are "Your entries" (round 33, M15)
        docs = [g for g in card["records"]["groups"] if g["id"] not in ("imports", "entries")]
        self.assertEqual(sum(len(g["lines"]) for g in docs), 2)
        self.assertTrue(any(g["id"] == "entries" for g in card["records"]["groups"]))
        self.assertTrue(card["coach"]["enabled"])

    def test_rich_enough_to_audit_every_screen(self):
        """D86: six tape check-ins, 30 days of daily data, one lab outside its printed range and one
        unmapped, fitness done with one test hidden, all dated relative to the day it is written."""
        folder = os.path.join(helpers.FIXTURES, "sample")
        with open(os.path.join(folder, "index.jsonl"), encoding="utf-8") as f:
            entries = [json.loads(line) for line in f]
        for site in ("waist", "neck", "hips", "arm_span"):
            self.assertEqual(len([e for e in entries if e["metric"] == site]), 6, site)
        for metric in ("resting_hr", "hrv_sdnn", "sleep_total", "steps", "bp_systolic", "bp_diastolic"):
            days = {e["date"][:10] for e in entries if e["metric"] == metric}
            self.assertEqual(len(days), 30, metric)
        # D163: the sample holds only dictionary metrics (its homocysteine is gone)
        self.assertEqual([e for e in entries if e["metric"] is None], [])
        card, _ = helpers.run(copy("sample"), "card")
        labs = {r["id"]: r for r in card["health"]["labs"]}
        self.assertEqual((labs["ldl_c"]["text"], labs["ldl_c"]["lab_range"]), ("112 mg/dL", "0–99"))
        self.assertEqual((labs["apob"]["text"], labs["apob"]["lab_range"]), ("86 mg/dL", "< 90"))
        fitness = {r["id"]: r["measured"] for r in card["health"]["fitness"]}
        # D155: every test shows; sit-to-stand has not been done yet
        self.assertEqual(fitness, {"vo2max": True, "pushups": True, "one_leg_stand": True, "sit_to_stand": False})

    def test_the_sample_plan_passes_the_wording_checks(self):
        """D106: the sample's coach talks about habits and the body, never a timeline."""
        from vitruvian import plan

        folder = os.path.join(helpers.FIXTURES, "sample", "plans")
        for name in sorted(os.listdir(folder)):
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                p = json.load(f)
            for text in [p["summary"], *p["habits"]]:
                self.assertEqual(plan.schedule_words(text) + plan.blocked_words(text), [], (name, text))
                self.assertFalse(plan.software_talk(text), (name, text))

    def test_the_sample_keeps_only_a_habit_that_serves_its_plan(self):
        """D193: none is better than filler, so the one-leg stand went and the warm-up's habit stays."""
        folder = os.path.join(helpers.FIXTURES, "sample", "plans")
        for name in sorted(os.listdir(folder)):
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                p = json.load(f)
            # and the missed day's line beside it: no days named (round 71)
        kept = ["Spend the 5-minute warm-up on easy rowing and band pull-aparts.", MISSED_DAY]
        self.assertEqual(p["habits"], kept, name)

    def test_the_sample_says_what_a_short_set_changes_once(self):
        """D193: once for the whole Progression, in its first line, never once per kind."""
        folder = os.path.join(helpers.FIXTURES, "sample", "plans")
        for name in sorted(os.listdir(folder)):
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                lines = json.load(f)["progression"]
            self.assertEqual(sum(line.count("short: repeat it") for line in lines.values()), 1, name)
            self.assertIn("Any set or hold short: repeat it", lines["lifts"], name)

    def test_the_review_variant(self):
        home = copy("sample-review")
        card, _ = helpers.run(home, "card")
        # the three that read right saved themselves at the agent's check; the two flagged wait (round 64)
        names = [r["name"] for r in card["held"]["rows"]]
        self.assertEqual(names, ["LDL-C", "HDL · HDL-C"])
        self.assertEqual((card["quick"]["status"], card["start_view"]), ("Waist: 3.4 in to your ideal", "records"))
        self.assertIn({"text": "2 values to check", "attention": True}, card["quick"]["lines"])
        # what waits to be checked lights the bar, the check-in not yet due (Nov 23)
        self.assertTrue(card["bar"]["attention"])
        self.assertEqual({r["status"] for r in card["held"]["rows"]}, {"held"})
        self.assertEqual(card["intake"]["text"], "Added 3 values from your Oct 27 lab report · 2 to check")

    def test_the_overflow_variant(self):
        """D136: every view taller than the window; the long plan still passes plan-check."""
        card, _ = helpers.run(regenerate("sample-overflow", "--overflow"), "card")
        # D163: every lab of the dictionary's 17 (Lp(a) has two ids; the sample has its molar one)
        self.assertEqual(len(card["health"]["labs"]), 17)
        docs = [
            ln
            for g in card["records"]["groups"]
            if g["id"] not in ("imports", "entries")
            for ln in g["lines"] + g["more"]
        ]
        # its 13 documents, and the one whose values wait on its own line (round 63), each flagged (round 64)
        self.assertEqual(len(docs), 14)
        self.assertEqual(sum(ln["waiting"] for ln in docs), 1)
        self.assertTrue(all(ln["remove"] for ln in docs))
        self.assertGreaterEqual(len(card["held"]["rows"]), 25)
        self.assertEqual(len(card["plan"]["sessions"]), 4)
        self.assertEqual(card["plan"]["state"], "active")

    def test_the_audit_variant(self):
        """Round 18: every surface at its fullest, and its plan still passes plan-check."""
        home = regenerate("sample-audit", "--audit")
        card, _ = helpers.run(home, "card")
        self.assertEqual(len(card["health"]["labs"]), 18)
        self.assertTrue(any(lab["old"] for lab in card["health"]["labs"]))
        self.assertTrue(any(fit["old"] for fit in card["health"]["fitness"]))
        self.assertEqual(len(card["health"]["fitness"]), 4)
        self.assertTrue(card["plan"]["profile_line"].startswith("Gym: "))
        self.assertEqual(len(card["plan"]["sessions"]), 6)
        self.assertGreaterEqual(max(len(s["exercises"]) for s in card["plan"]["sessions"]), 12)
        self.assertEqual(len(card["plan"]["progression"]), 4)
        self.assertTrue(all(len(line) >= 200 for line in card["plan"]["progression"]))
        self.assertNotEqual(card["plan"]["protein_note"], "")
        statuses = {r["status"] for r in card["held"]["rows"]}
        self.assertTrue({"held", "check"} <= statuses, statuses)
        with open(os.path.join(home, "plans", sorted(os.listdir(os.path.join(home, "plans")))[-1])) as f:
            self.assertEqual(json.load(f)["format"], 8)

    def test_the_estimate_variant(self):
        """No measured body fat: every gap is the tape estimate, and the hover's body fat says so (D139)."""
        card, _ = helpers.run(regenerate("sample-estimate", "--estimate"), "card")
        self.assertEqual((card["bar"]["attention"], card["bar"]["spinning"]), (False, False))
        # round 29: the estimate carries its waist's date
        self.assertRegex(
            card["body"]["headline_source"], r"^both estimated from your waist on \w{3} \d+ and your weight$"
        )
        self.assertEqual(card["body"]["body_fat"]["note"], "")
        for h in card["body"]["headline"]:
            self.assertTrue(h["value"].startswith("about "), h)
        bf = card["quick"]["rows"][2]
        self.assertEqual(bf["label"], "Body fat")
        self.assertRegex(bf["note"], r"^estimate from your waist on \w{3} \d+$")
        self.assertEqual(card["quick"]["status"], "Waist: 3.4 in to your ideal")

    def test_it_says_it_is_synthetic(self):
        with open(os.path.join(helpers.FIXTURES, "sample", "SAMPLE")) as f:
            self.assertIn("Not a real person", f.read())

    def test_refuses_the_real_folder(self):
        sys.path.insert(0, os.path.join(helpers.REPO, "tools"))
        import sample_fixture

        target = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "pretend-real")
        old = sample_fixture.REAL_DATA
        sample_fixture.REAL_DATA = target
        try:
            with self.assertRaises(SystemExit):
                sample_fixture.write(target, __import__("datetime").date(2026, 10, 30), False)
        finally:
            sample_fixture.REAL_DATA = old
        self.assertFalse(os.path.exists(target))

    def test_refuses_a_record_that_is_no_sample(self):
        """Round 49: the README's Sample data steps run this from an install, so a folder holding a record moved out
        of the default place is refused whole, as the real folder is; a sample folder is made again over itself."""
        moved = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "moved-record")
        os.makedirs(moved)
        with open(os.path.join(moved, "index.jsonl"), "w", encoding="utf-8") as f:
            f.write('{"id": "kept"}\n')
        run = subprocess.run([sys.executable, "-B", TOOL, moved], capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("not a sample", run.stderr)
        self.assertEqual(os.listdir(moved), ["index.jsonl"])
        with open(os.path.join(moved, "index.jsonl"), encoding="utf-8") as f:
            self.assertEqual(f.read(), '{"id": "kept"}\n')
        again = regenerate("sample")
        run = subprocess.run([sys.executable, "-B", TOOL, again, "--today", "2026-10-30"], capture_output=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertTrue(os.path.isfile(os.path.join(again, "SAMPLE")))


class AuditDayTest(unittest.TestCase):
    def test_the_lab_day_waits_for_the_same_reasons_on_any_day(self):
        """Round 74: the maximal sample's lab day was three days back, which reads both ways round only up to the 12th:
        from the 16th to the 3rd its rows waited with other reasons, and what the window tests measure changed."""
        waits = {}
        for today in ("2026-12-04", "2026-12-16", "2027-01-31", "2027-03-31"):
            out = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "audit")
            argv = [sys.executable, "-B", TOOL, out, "--audit", "--today", today]
            subprocess.run(argv, check=True, capture_output=True)
            card, code = helpers.run(out, "card", today=today)
            self.assertEqual(code, 0, card)
            # the large change's own line names its last value and day, which move with today
            waits[today] = [(r["name"], r["status"], r["status_text"][:12]) for r in card["held"]["rows"]]
        whys = {why for _, _, why in waits["2026-12-04"]}
        self.assertEqual(len(whys), 5, whys)  # no unit, outside the bounds, an unknown unit, a large change, the date
        for today, rows in waits.items():
            with self.subTest(today=today):
                self.assertEqual(rows, waits["2026-12-04"])


if __name__ == "__main__":
    unittest.main()


class SampleNeverReadsDownloadsTest(unittest.TestCase):
    """D66: in sample mode Add a document lists the sample's own downloads/, never ~/Downloads."""

    def fake_home(self):
        home = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        os.makedirs(os.path.join(home, "Downloads"))
        # a tax return, and a photo whose name says health: Add lists a folder only where it holds a health file
        for name in ("CANARY-real-tax-return.pdf", "CANARY-real-lab-results.jpg"):
            with open(os.path.join(home, "Downloads", name), "w") as f:
                f.write("not a real file")
        return home

    def names(self, folder, home, **env):
        env = {"HOME": home, "VITRUVIAN_DOWNLOADS": "", **env}
        out, _ = helpers.run(folder, "recent-docs", env=env)
        # every name the list shows, health files and the rest behind Show all files (D512)
        return out, [d["name"] for d in out["docs"] + out["others"]]

    def test_sample_mode_lists_only_the_sample(self):
        home = self.fake_home()
        out, names = self.names(copy("sample"), home)
        self.assertEqual(names, ["sample-visit-summary.pdf", "sample-lab-report.pdf", "export.zip"])
        self.assertTrue(out["folder"].endswith(os.path.join("sample", "downloads")))
        self.assertNotIn("CANARY-real-tax-return.pdf", names)
        self.assertNotIn("CANARY-real-lab-results.jpg", names)

    def test_sample_mode_ignores_vitruvian_downloads_too(self):
        out, names = self.names(copy("sample"), self.fake_home(), VITRUVIAN_DOWNLOADS=helpers.FIXTURES)
        self.assertNotIn("synthetic-lab-report.txt", names)

    def test_positive_control_a_real_folder_reads_downloads(self):
        out, names = self.names(helpers.new_home(), self.fake_home())
        self.assertEqual(sorted(names), ["CANARY-real-lab-results.jpg", "CANARY-real-tax-return.pdf"])

    def test_the_sample_export_is_an_apple_health_export(self):
        from vitruvian import apple_health

        self.assertTrue(apple_health.is_export(os.path.join(helpers.FIXTURES, "sample", "downloads", "export.zip")))
