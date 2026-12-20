"""Round 64, item 4b: tools/every-view.sh, every view offscreen for three synthetic people at the usual size and at
760 px, through tools/ipc-bench.sh, and Add's memory warning through tools/journey-bench.sh. Read, never run here (a
whole run takes minutes; tests/test_live_kit.py runs the bench it calls): its people, its widths, its stand-ins for the
local model, and where it writes. And tools/sample_fixture.py --near, its near-ideal person, --days, round 70's
person whose Ask changed his training days, round 72's returning person and round 73's drop questions and
legacy record, dark and light. All synthetic."""

import os
import re
import subprocess
import sys
import tempfile
import unittest

import helpers

TOOL = os.path.join(helpers.REPO, "tools", "every-view.sh")


def script():
    with open(TOOL, encoding="utf-8") as f:
        return "\n".join(line for line in f.read().splitlines() if not line.lstrip().startswith("#"))


class EveryViewTest(unittest.TestCase):
    def test_three_people_at_both_widths_and_one_light(self):
        text = script()
        self.assertIn("for width in 1100 760; do", text)
        for person in ("first-run -", 'mid-journey "$work/mid-journey"', 'near-ideal "$work/near-ideal"'):
            with self.subTest(person):
                self.assertIn(f"  one {person} " + '"$width"', text)
        self.assertIn('one mid-journey-light "$work/mid-journey" 1100', text)
        self.assertIn('sample_fixture.py "$work/mid-journey" --audit', text)
        self.assertIn('sample_fixture.py "$work/near-ideal" --near', text)

    def test_the_local_model_is_a_stand_in_short_of_memory(self):
        text = script()
        self.assertIn("tests/standin_models.py", text)
        self.assertIn("export VITRUVIAN_MODELS_BIN=$work/models/bin", text)
        self.assertIn("MemAvailable:   %d kB\\n' $((12 * 1024 * 1024))", text)
        self.assertIn('"ram_gib": 19.2', text)
        self.assertNotIn("omarchy models start", text)

    def test_every_journey_picture_lays_the_windows_color_under_it(self):
        """A grab leaves out the window's color: round 64's first add-memory.png was pale on a viewer's white. Every
        journey's picture goes through the one helper that lays it first (round 70)."""
        text = script()
        self.assertIn("rig.memo.backdrop.color = rig.win.color;", text)
        self.assertIn("rig.shot(path);", text)
        self.assertLess(text.find("rig.memo.backdrop.color = rig.win.color;"), text.find("rig.shot(path);"))
        self.assertEqual(re.findall(r'rig\.shot\("', text), [])
        self.assertIn('{ cat "$work/shot.js" "$work/pin.js"; sed "s|@DIR@|$dir|g" "$steps"; }', text)

    def test_ask_days_dark_and_light_at_both_widths(self):
        """Round 70: the change Ask's agent made, Ask's and Rewrite plan's questions and Undo, in both themes."""
        text = script()
        self.assertIn('sample_fixture.py "$work/ask-days" --days', text)
        self.assertIn('  one ask-days "$work/ask-days" "$width"', text)
        self.assertIn('  one ask-days-light "$work/ask-days" "$width"', text)
        self.assertEqual(text.count('journeyed ask-days "$work/ask-days" plan "$work/prompts.js"'), 1)
        self.assertEqual(text.count('journeyed ask-days-light "$work/ask-days" plan "$work/prompts.js"'), 1)
        for shot in ("setup-change", "ask-question", "plan-current", "plan-question", "after-undo", "setup-after-undo"):
            with self.subTest(shot):
                self.assertIn(f'rig.memo.shot("@DIR@/{shot}.png")', text)
                self.assertIn(f"{shot}.png", text.split('prompt_shots="', 1)[-1].split('"', 1)[0])
        with open(os.path.join(helpers.REPO, "tools", "journey-bench.sh"), encoding="utf-8") as f:
            self.assertIn('cp "tests/fixtures/theme-$theme/colors.toml"', f.read())

    def test_health_auto_export_dark_and_light_at_both_widths(self):
        """Round 77: a made-up Health Auto Export file listed in a new record's Add, then the record once it is
        imported: Add's Added, Records, Health and Body, in both themes; and Make a plan's question when nothing has
        changed, in the ask-days journey."""
        text = script()
        self.assertIn('python3 -B tools/hae_fixture.py "$work/hae-new/downloads/health-data.json"', text)
        self.assertIn(
            'bin/vitruvian import-health-auto-export \\\n  "$work/hae-added/downloads/health-data.json"', text
        )
        for person in ("hae-new", "hae-added"):
            for theme in ("", "-light"):
                with self.subTest(person=person, theme=theme):
                    run = f'  one {person}{theme} "$work/{person}" "$width" "$out/{person}{theme}-$width"'
                    self.assertEqual(text.count(run), 1)
        self.assertIn('panel.agentConfirm.job === "current"', text)

    def test_keep_dark_and_light_at_both_widths(self):
        """Round 71: Keep ends the line the agent's change left, with a real click, in both themes."""
        text = script()
        self.assertIn('rig.clickItem(rig.byName("setup-change-cancel"));', text)
        self.assertIn('rig.memo.shot("@DIR@/after-keep.png")', text)
        self.assertEqual(text.count('journeyed ask-days "$work/ask-days" plan "$work/keep.js"'), 1)
        self.assertEqual(text.count('journeyed ask-days-light "$work/ask-days" plan "$work/keep.js"'), 1)

    def test_the_returning_person_dark_and_light_at_both_widths(self):
        """Round 72: back 45 days on, Daily's newest data is old, the export he imported says Added, a picture whose
        name says nothing of health waits behind Show all files, his document's notice was checked 8 days ago, and
        onboarding's agent step has one go-ahead before Test it and one after, in both themes."""
        text = script()
        self.assertIn('sample_fixture.py "$work/returning" --audit --today "$(date -d \'45 days ago\' +%F)"', text)
        self.assertIn('"name": "export.zip", "size": os.path.getsize(export)', text)
        self.assertIn("checked = now - dt.timedelta(days=8)", text)
        self.assertIn('banner["at"] = checked.isoformat(timespec="seconds")', text)
        self.assertIn('("status.json", None, now - dt.timedelta(days=45)),', text)
        self.assertIn("os.utime(path, (when.timestamp(), when.timestamp()))", text)
        for name in ("Lab results.png", "IMG_2041.png", "records-export.png"):
            with self.subTest(name):
                self.assertIn(f'>"$work/returning/downloads/{name}"', text)
        self.assertIn('  returning returning "$width" "$out/returning-$width"', text)
        self.assertIn('  returning returning-light "$width" "$out/returning-light-$width"', text)
        self.assertIn('rm -f "$work/returning/downloads/sample-scan-0"{1,2,3,4,5,6,7,8}.pdf', text)
        self.assertIn('rig.clickItem(rig.byName("add-show-all"));', text)
        self.assertIn('rig.clickItem(rig.byName("onboarding-test-agent"));', text)
        for shot in ("add-list", "add-all", "onboarding-before-test", "onboarding-testing", "onboarding-after-test"):
            with self.subTest(shot):
                self.assertIn(f'rig.memo.shot("@DIR@/{shot}.png")', text)
                # painted by its journey, and named among the pictures its journey is counted by
                self.assertEqual(text.count(f"{shot}.png"), 2)

    def test_the_drop_questions_and_the_legacy_record_dark_and_light_at_both_widths(self):
        """Round 73: a drop's question for each reader, the line in its place after the reader is switched each way
        while it is open, and Add's list on the record earlier versions left, with Vitruvian's own files behind Show
        all files, in both themes."""
        text = script()
        for person in ("near-ideal", "near-ideal-light"):
            with self.subTest(person):
                self.assertEqual(text.count(f'journeyed {person} "$work/near-ideal" add "$work/drops.js"'), 1)
        for person in ("legacy", "legacy-light"):
            with self.subTest(person):
                self.assertEqual(text.count(f'journeyed {person} "$work/legacy" add "$work/legacy.js"'), 1)
        for reader in ("local", "agent"):
            with self.subTest(reader):
                self.assertIn(f'rig.clickItem(rig.byName("reader-{reader}"));', text)
        # three, the one whose agent is gone (round 74), the local model's three (round 75), and Add's two (round 78)
        self.assertEqual(text.count("panel.dropped(["), 9)
        for shot in ("drop-local", "drop-withdrawn", "drop-agent", "drop-withdrawn-local", "drop-import"):
            with self.subTest(shot):
                self.assertIn(f'rig.memo.shot("@DIR@/{shot}.png")', text)
                self.assertIn(f"{shot}.png", text.split('drop_shots="', 1)[-1].split('"', 1)[0])
        for shot in ("legacy-list", "legacy-all"):
            with self.subTest(shot):
                self.assertIn(f'rig.memo.shot("@DIR@/{shot}.png")', text)
                self.assertEqual(text.count(f"{shot}.png"), 3)
        shapes = ('old_run("export.zip"', 'read("_ ".join(names)', 'read("lipids.pdf_ panel.pdf"', 'read("a1c.pdf"')
        for shape in shapes:
            with self.subTest(shape):
                self.assertIn(shape, text)
        self.assertIn('path("vitruvian-health.png")', text)

    def test_an_agent_that_is_gone_dark_and_light_at_both_widths(self):
        """Round 74: with his agent not installed, what a drop's answer and Make a plan say, in both themes; the agents
        are looked up in an empty folder, never on this computer."""
        text = script()
        self.assertIn('mkdir -p "$work/no-agents"', text)
        for person in ("near-ideal", "near-ideal-light"):
            with self.subTest(person):
                run = f'VITRUVIAN_AGENT_BIN=$work/no-agents journeyed {person} "$work/near-ideal" add "$work/gone.js"'
                self.assertEqual(text.count(run), 1)
        for shot in ("gone-add", "gone-plan"):
            with self.subTest(shot):
                self.assertIn(f'rig.memo.shot("@DIR@/{shot}.png")', text)
                self.assertEqual(text.count(f"{shot}.png"), 3)

    def test_copy_for_liftosaur_dark_and_light_at_both_widths(self):
        """Round 76: the panel with a real click, Copy link and the program's text, near-ideal's in both themes, and
        mid-journey's, whose link is too long for a code; round 78: Copy program text."""
        text = script()
        for person in ("near-ideal", "near-ideal-light"):
            with self.subTest(person):
                run = f'journeyed {person} "$work/near-ideal" plan "$work/liftosaur-short.js"'
                self.assertEqual(text.count(run), 1)
        self.assertEqual(text.count('journeyed mid-journey "$work/mid-journey" plan "$work/liftosaur-long.js"'), 1)
        for shot in ("%NAME%", "%NAME%-copied", "%NAME%-copied-text", "%NAME%-text"):
            with self.subTest(shot):
                self.assertIn(f'rig.memo.shot("@DIR@/{shot}.png")', text)
        self.assertIn('rig.clickItem(rig.byName("plan-liftosaur"))', text)
        self.assertIn('rig.clickItem(rig.byName("liftosaur-copy"))', text)
        self.assertIn('rig.clickItem(rig.byName("liftosaur-copy-text"))', text)

    def test_adds_page_records_imports_and_a_summary_dark_and_light_at_both_widths(self):
        """Round 78: Add's drop area, dragged over, three files asked about at once, Choose files… with no picker and
        an export added; Records' import lines with Show all open, and every page after a Summary and a refused file."""
        text = script()
        for person in ("hae-drop", "hae-drop-light"):
            with self.subTest(person):
                self.assertEqual(text.count(f'journeyed {person} "$work/hae-drop" add "$work/add78.js"'), 1)
        for person in ("hae-summary", "hae-summary-light"):
            with self.subTest(person):
                self.assertEqual(text.count(f'one {person} "$work/hae-summary"'), 1)
                run = f'journeyed {person} "$work/hae-summary" records "$work/records78.js"'
                self.assertEqual(text.count(run), 1)
        for shot in ("add-empty", "add-dragging", "add-several", "notice-no-picker", "notice-importing"):
            with self.subTest(shot):
                self.assertIn(f'rig.memo.shot("@DIR@/{shot}.png")', text)
        self.assertIn('rig.memo.shot("@DIR@/records-imports.png")', text)
        self.assertIn("drag.Drag.active = true;", text)
        self.assertIn('rig.clickItem(rig.byName("add-choose"))', text)
        self.assertIn("--summary --version1 >/dev/null", text)

    def test_the_local_models_questions_here_and_paired_dark_and_light_at_both_widths(self):
        """Round 75: every question about the local model, on this computer and on a paired one, and the line and the
        question asked again once it changed, in both themes. The pin is a scratch file; nothing asks either model."""
        text = script()
        for person, out in (("near-ideal", "near-ideal-$width"), ("near-ideal-light", "near-ideal-light-$width")):
            with self.subTest(person):
                self.assertEqual(text.count(f'  locally {person} "$width" "$out/{out}"'), 1)
        self.assertIn("VITRUVIAN_AGENT_FILE=$work/agent-local VITRUVIAN_LOCAL_MODEL_FILE=$work/pin journeyed", text)
        self.assertIn('VITRUVIAN_LOCAL_MODEL_FILE=$work/pin journeyed "$person" "$work/near-ideal" add', text)
        self.assertIn("printf 'local\\n' >\"$work/agent-local\"", text)
        for pin in ('rig.memo.pin("qwen3-30b-a3b")', 'rig.memo.pin("den/qwen3-30b-a3b")'):
            self.assertIn(pin, text)
        shots = (
            "ask-local-here",
            "ask-again",
            "ask-local-paired",
            "plan-local-here",
            "plan-local-paired",
            "drop-default-paired",
            "drop-default-here",
            "onboarding-local-here",
            "onboarding-local-paired",
            "add-local-paired",
            "drop-local-paired",
            "drop-again",
        )
        for shot in shots:
            with self.subTest(shot):
                self.assertIn(f'rig.memo.shot("@DIR@/{shot}.png")', text)
                self.assertEqual(text.count(f"{shot}.png"), 2)

    def test_the_engine_paints_the_shells_theme(self):
        """Round 71: a caller's VITRUVIAN_THEME_DIR gave the engine the dark theme under the light shell, so the light
        pictures painted the dark theme's accent and attention. Each run names the engine's theme as the shell's."""
        runs = re.findall(r"^\s*BENCH_ENV=\((.*)\)$", script(), re.MULTILINE)
        self.assertEqual(len(runs), 2, runs)
        for run in runs:
            with self.subTest(run=run):
                theme = re.search(r"\bTHEME=(dark|light)\b", run)
                self.assertIsNotNone(theme, run)
                self.assertIn(f'VITRUVIAN_THEME_DIR="$PWD/tests/fixtures/theme-{theme.group(1)}"', run)

    def test_it_writes_only_its_out_folder_and_its_scratch(self):
        text = script()
        for target in re.findall(r"(?<![<2&-])>\s*(\S+)", text):
            with self.subTest(target):
                self.assertRegex(target, r'^"\$(work|out|dir)/|^/dev/null$|^&[12];?$')
        self.assertIn("trap 'rm -rf \"$work\"' EXIT", text)
        self.assertNotIn("sample-mode", text)
        self.assertNotIn(".local/share", text)


class NearIdealTest(unittest.TestCase):
    def test_his_waist_is_close_and_every_site_but_two_at_its_ideal(self):
        out = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "near")
        tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
        # made for the day the suite's card reads
        subprocess.run(
            [sys.executable, "-B", tool, out, "--near", "--today", "2026-10-30"], check=True, capture_output=True
        )
        card, _ = helpers.run(out, "card")
        self.assertEqual(card["quick"]["status"], "Waist: 0.7 in to your ideal")
        rows = {r["label"]: r for r in card["quick"]["rows"]}
        self.assertEqual(rows["Waist"]["you"], "33.6 in")
        # his weight near steady: no weight loss line, and a little fat to lose (round 64's first shots read "none")
        self.assertEqual([n for n in card["body"]["notes"] if "down more than 5%" in n], [])
        fat = next(h for h in card["body"]["headline"] if h["id"] == "fat")
        self.assertNotEqual(fat["value"], "none")


class AskDaysTest(unittest.TestCase):
    def test_monday_to_thursday_and_the_change_waits(self):
        out = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "days")
        tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
        made = subprocess.run(
            [sys.executable, "-B", tool, out, "--days", "--today", "2026-10-30"], capture_output=True, text=True
        )
        self.assertEqual(made.returncode, 0, made.stdout + made.stderr)
        card, _ = helpers.run(out, "card")
        self.assertEqual(
            (card["setup_change"] or {}).get("text"),
            "Your agent changed Your setup: 4 days a week, Monday to Thursday.",
        )
        names = [s["name"] for s in card["plan"]["sessions"]]
        self.assertEqual([n.split(":")[0] for n in names], ["Monday", "Tuesday", "Wednesday", "Thursday"])


if __name__ == "__main__":
    unittest.main()
