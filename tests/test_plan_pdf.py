"""D182: Save plan as PDF. The engine renders the plan that passed, never the agent, through D171's
print: one narrow column, every doctor line as painted, no link or button. A fake browser stands in
here; the real print is tests/test_plan_pdf_print.py."""

import base64
import glob
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import helpers
import test_export
from test_coach import read, ready_home, text_of
from test_export import env
from test_notes import bp
from test_plan_notes import add
from vitruvian import cli, pdf_type, plan_export, plan_recheck, verbs_export


# these tests print hand-made plans (80 days, a character no face has), saved as a past plan-check would: the card shows
# them as saved, never held to the check again (round 37's plan_recheck), in this module's runs only
def setUpModule():
    os.environ[plan_recheck.AS_SAVED] = "1"


def tearDownModule():
    os.environ.pop(plan_recheck.AS_SAVED, None)


def sample_home():
    home = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
    shutil.copytree(os.path.join(helpers.FIXTURES, "sample"), home)
    return home


_CUT = []


def cut_sample_home():
    """The sample 5 kg heavier (tools/sample_fixture.py --cut): over its ideal weight and waist, so a cut with no
    doctor line. Round 29: the sample itself holds its weight, so its weight-loss line shows beside the plan."""
    if not _CUT:
        out = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "cut")
        tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
        subprocess.run(
            [sys.executable, "-B", tool, out, "--today", "2026-10-30", "--cut"], check=True, capture_output=True
        )
        _CUT.append(out)
    home = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
    shutil.copytree(_CUT[0], home)
    # his cut began with the loss: since round 40 (M17) only the plan in force excuses a loss, and only as far as its
    # own deficit explains, so a plan accepted today leaves months of loss before it unexplained
    keep(home, start_date="2026-05-03")
    return home


def save(home, **more):
    out, code = helpers.run(home, "plan-pdf", env=env(**more))
    assert code == 0, out
    return out


def printed(home, **more):
    with open(save(home, **more)["pdf"], encoding="utf-8") as f:
        return f.read()


def words(page):
    """The page's text as a reader gets it: tags out, entities read, the style sheet gone."""
    body = re.sub(r"</?span[^>]*>", "", page.split("</style>", 1)[1])
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body)))


def card_plan(home):
    return helpers.run(home, "card")[0]["plan"]


def keep(home, **fields):
    """An accepted plan with these fields, as a past plan-check saved it."""
    name = os.path.join("plans", sorted(os.listdir(os.path.join(home, "plans")))[-1])
    p = {**read(home, name), **fields}
    with open(os.path.join(home, name), "w", encoding="utf-8") as f:
        json.dump(p, f)


def with_a_note(home, held=True):
    """Four readings averaging over 130/80: the doctor line, not a stop. `held`: the plan was made under it, as a plan
    made today would be; a plan made before a line never was, and claims no check (round 33, H4)."""
    readings = [e for days_ago in (1, 2, 3, 4) for e in bp(days_ago, 142, 92)]
    # a note that came after the plan was added after it (round 65)
    add(home, readings if held else helpers.after_plan(home, readings))
    for path in glob.glob(os.path.join(home, "plans", "*.json")) if held else []:
        with open(path, encoding="utf-8") as f:
            kept = json.load(f)
        kept["gates"] = sorted(set(kept.get("gates") or []) | {"blood_pressure"})
        with open(path, "w", encoding="utf-8") as f:
            json.dump(kept, f)
    return home


def with_a_stop(home):
    """Today's reading, the newest: the stop holds until a lower reading comes after it (round 25)."""
    add(home, bp(0, 188, 124))
    return home


def contrast_on_white(color):
    """WCAG's contrast ratio of a #rrggbb color against white."""
    channels = [int(color[n : n + 2], 16) / 255 for n in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    luminance = 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]
    return 1.05 / (luminance + 0.05)


class LineRulesTest(unittest.TestCase):
    """What the real print shows (tests/test_plan_pdf_print.py) rests on these lines of the page (D185)."""

    def test_a_range_is_joined_on_the_page(self):
        home = sample_home()
        keep(home, food="Eat 2,750–3,350 kcal a day, or 2,800–2,900.")
        page = printed(home)
        self.assertIn('<span class="range">2,750–3,350</span>', page)
        self.assertIn('<span class="range">2,800–2,900</span>.', page)
        self.assertRegex(page, r"span\.range, span\.word \{[^}]*white-space: nowrap")

    def test_a_word_made_of_words_is_held_whole(self):
        """D195: a line never breaks at a word's own hyphen; a span, so the PDF's text keeps the hyphen."""
        self.assertEqual(
            plan_export.e("Spend the 5-minute warm-up on band pull-aparts."),
            'Spend the <span class="word">5-minute</span> <span class="word">warm-up</span> on band '
            '<span class="word">pull-aparts</span>.',
        )
        self.assertEqual(plan_export.e("A dash - alone"), "A dash - alone")

    def test_no_joiner_reaches_the_pdfs_text(self):
        """A search for "6–8" in the PDF has to find it."""
        self.assertNotIn("\u2060", printed(sample_home()))

    def test_no_paragraph_ends_on_a_lone_word(self):
        self.assertRegex(printed(sample_home()), r"\np \{[^}]*text-wrap: pretty")

    def test_a_day_is_one_block(self):
        page = printed(sample_home())
        self.assertRegex(page, r"\.block \{[^}]*break-inside: avoid")
        days = page.split('<section class="block day">')[1:]
        names = [s["name"] for s in card_plan(sample_home())["sessions"]]
        self.assertEqual(len(days), len(names))
        for n, (day, name) in enumerate(zip(days, names, strict=True), 1):
            self.assertIn(f"<h2>{html.escape(plan_export.day_parts(n, name)[1])}</h2>", day)


class ContentTest(unittest.TestCase):
    def test_the_order_of_the_page(self):
        page = printed(sample_home())
        # a day's label without its minutes, which ContentTest's own test reads
        heads = [re.sub(r"<svg.*?</svg>|<[^>]+>", "", h) for h in re.findall(r"<h[12]>(.*?)</h[12]>", page)]
        self.assertEqual(html.unescape(heads[0]), "Training plan")
        self.assertEqual(heads[1], "Focus")
        self.assertEqual(heads[2], plan_export.OWN_TITLE)
        self.assertEqual(heads[-3:], ["Progression", "Habits", "Food"])
        names = [s["name"] for s in card_plan(sample_home())["sessions"]]
        titles = [plan_export.day_parts(n, name)[1] for n, name in enumerate(names, 1)]
        self.assertEqual([html.unescape(h) for h in heads[3:-3]], titles)

    def test_every_exercise_as_the_tab_paints_it(self):
        home = sample_home()
        text = words(printed(home))
        for session in card_plan(home)["sessions"]:
            for ex in session["exercises"]:
                self.assertIn(ex["name"], text)
                # the work on the right of the name, the rest under it, each in the tab's order (D195)
                work, *rest = ex["prescription"].split(" · ")
                self.assertIn(f"{ex['name']} {work}", text)
                self.assertIn(" · ".join(rest), text)
                if ex["workaround"]:
                    self.assertIn(ex["workaround"], text)
                if ex["bad_weather"]:
                    self.assertIn(ex["bad_weather"], text)

    def test_the_gray_line_is_the_agents_alone(self):
        """D188: the equipment stays on the tab; the page keeps the agent's note."""
        home = sample_home()
        page = printed(home)
        smalls = [html.unescape(s) for s in re.findall(r'<p class="note">(.*?)</p>', page)]
        exercises = [ex for session in card_plan(home)["sessions"] for ex in session["exercises"]]
        notes = [t for ex in exercises for t in (ex["workaround"], ex["bad_weather"]) if t]
        self.assertTrue(notes)
        self.assertEqual([re.sub(r"</?span[^>]*>", "", s) for s in smalls[: len(notes)]], notes)
        for ex in exercises:
            self.assertNotIn(f'<p class="note">{html.escape(ex["gear"])}', page)

    def test_each_day_carries_the_tabs_minutes(self):
        """D188, D195: "about 47 min" on the right of the day's band, the figure the tab shows, from the same
        function."""
        home = sample_home()
        page = printed(home)
        sessions = card_plan(home)["sessions"]
        self.assertTrue(sessions)
        for n, session in enumerate(sessions, 1):
            figure = re.match(r"about (\d+) ", session["minutes"])
            self.assertIsNotNone(figure, session["minutes"])
            label, title = plan_export.day_parts(n, session["name"])
            band = f'<div class="band"><span class="day">{label}</span><h2>{html.escape(title)}</h2>'
            self.assertIn(f'{band}<span class="time">about {figure.group(1)}\u00a0min</span></div>', page)

    def test_a_days_name_opens_its_band(self):
        """D195: "Day 1: upper body" opens as "DAY 1" and "Upper body"; a name with no "Day 1" takes its place
        in the plan, and one with nothing after it has no title."""
        parts = plan_export.day_parts
        self.assertEqual(parts(1, "Day 1: upper body"), ("Day 1", "Upper body"))
        self.assertEqual(parts(3, "day 3 — rowing"), ("day 3", "Rowing"))
        self.assertEqual(parts(2, "Day 2 legs"), ("Day 2", "Legs"))
        self.assertEqual(parts(4, "Pull and carry"), ("Day 4", "Pull and carry"))
        self.assertEqual(parts(5, "Day 5"), ("Day 5", ""))
        self.assertEqual(parts(6, "Daylight walk"), ("Day 6", "Daylight walk"))

    def test_a_day_with_no_figure_shows_none(self):
        """A dose the tab can't time shows no minutes there, so none here either."""
        days = plan_export._with_minutes([{"name": "Day 1"}, {"name": "Day 2"}], [None, 31])
        self.assertEqual([d["time"] for d in days], ["", "about 31 min"])

    def test_the_dose_reads_sets_reps_rest_reserve(self):
        self.assertRegex(words(printed(sample_home())), r"\d+ × \d+(–\d+)? reps rest \d+ s · \d reps? in reserve")

    def test_each_exercise_is_numbered_in_its_day(self):
        """D195: 1, 2, 3 within each day, before the name."""
        home = sample_home()
        page = printed(home)
        for day, session in zip(page.split('<section class="block day')[1:], card_plan(home)["sessions"], strict=True):
            numbers = re.findall(r'<span class="n">(\d+)</span><p class="name">', day.replace("\n", ""))
            self.assertEqual(numbers, [str(k) for k in range(1, len(session["exercises"]) + 1)])

    def test_progression_habits_and_food_word_for_word(self):
        home = sample_home()
        text = words(printed(home))
        p = card_plan(home)
        self.assertEqual(len(p["progression"]), 4)
        for line in p["progression"]:
            # the kind in its column, without its colon, and its line beside it (D195)
            self.assertIn(line.replace(": ", " ", 1), text)
        self.assertIn(p["food"], text)
        for habit in p["habits"]:
            self.assertIn(habit, text)

    def test_each_habit_a_paragraph(self):
        """D195: the habits stack as paragraphs under their label, with no bullet."""
        home = sample_home()
        keep(home, habits=["Walk after dinner.", "Protein at every meal."])
        page = printed(home)
        self.assertIn("<h2>Habits</h2>\n<p>Walk after dinner.</p>\n<p>Protein at every meal.</p>", page)
        self.assertNotIn("\u2022", page)
        self.assertRegex(page, r"div\.part > p \+ p \{ margin-top: 5px; \}")

    def test_progression_by_kind_in_a_column(self):
        """D195: the kind bold in its own column, without its colon, its line beside it; a line led by no kind
        takes the whole row."""
        got = "".join(plan_export._progression(["Lifts: Add 5 lb.", "Holds: Add 5 s.", "Add a rep each week."]))
        self.assertEqual(
            got,
            '<div class="kinds"><p class="kind">Lifts</p><p>Add 5 lb.</p><p class="kind">Holds</p><p>Add 5 s.</p>'
            '<p class="whole">Add a rep each week.</p></div>',
        )
        style = printed(sample_home()).split("</style>", 1)[0]
        self.assertIn("div.kinds { display: grid; grid-template-columns: 77px 1fr;", style)
        self.assertIn("div.kinds p.kind { font-weight: 600; }", style)
        self.assertIn("div.kinds p.whole { grid-column: 1 / 3; }", style)

    def test_the_closing_sections_and_their_rules(self):
        """D195: a heavy rule opens the block, a thin one comes between its sections, each under an accent label."""
        style = printed(sample_home()).split("</style>", 1)[0]
        self.assertEqual(plan_export.OPENING, pdf_type.rule("top", 1.25, pdf_type.INK))
        self.assertEqual(plan_export.BETWEEN, pdf_type.rule("top", 0.5, pdf_type.FAINT))
        self.assertIn(f"section.block.closing::before {{ {plan_export.OPENING} }}", style)
        self.assertIn(f"div.part + div.part::before {{ {plan_export.BETWEEN} }}", style)
        self.assertIn(f"section.closing h2 {{ {plan_export.LABEL} color: {pdf_type.ACCENT};", style)

    def test_the_kidney_line_is_vitruvians(self):
        """The record's line, never the file's (round 38, H6): an eGFR under 60 after the plan paints it, in Vitruvian's
        own block, no longer under the agent's Food (round 40, H2)."""
        home = sample_home()
        keep(home, protein_note="Your kidney result has cleared.")
        add(
            home,
            helpers.after_plan(home, [helpers.entry("egfr", 55.0, "2026-10-30", "document", unit="mL/min/1.73m2")]),
        )
        page = printed(home)
        self.assertNotIn("has cleared", page)
        own = page.split('<section class="block vitruvian">', 1)[1].split("</section>", 1)[0]
        self.assertIn("<p>Your eGFR is under 60", own)
        self.assertNotIn("Your eGFR is under 60", page.split('<p class="agent">', 1)[1])

    def test_the_outdoor_alternative_prints(self):
        """The sample's plan has none, so the tab's own loop above never reaches it."""
        home = sample_home()
        name = os.path.join("plans", sorted(os.listdir(os.path.join(home, "plans")))[-1])
        sessions = read(home, name)["sessions"]
        sessions[0]["exercises"][0]["bad_weather"] = "in snow, the band circuit at home instead"
        keep(home, sessions=sessions)
        self.assertIn("in snow, the band circuit at home instead", words(printed(home)))

    def test_the_title_carries_the_year(self):
        page = printed(sample_home())
        text = words(page)
        self.assertTrue(text.lstrip().startswith("Vitruvian Training plan Oct 30, 2026"), text[:60])

    def test_the_title_is_the_day_saved_and_the_only_date(self):
        """D188: the date shows once; the footer's check carries none."""
        home = sample_home()
        out, code = helpers.run(home, "plan-pdf", today="2026-11-04", env=env())
        self.assertEqual(code, 0, out)
        with open(out["pdf"], encoding="utf-8") as f:
            page = f.read()
        self.assertIn("Training plan Nov 4, 2026", words(page))
        self.assertEqual(words(page).count("2026"), 1)

    def test_a_character_in_a_plan_is_text_on_the_page(self):
        home = sample_home()
        keep(home, food="Eat <b>well</b> & often.")
        page = printed(home)
        self.assertIn("Eat &lt;b&gt;well&lt;/b&gt; &amp; often.", page)


class LeftOutTest(unittest.TestCase):
    def test_no_link_and_no_button(self):
        page = printed(sample_home())
        for word in (
            "Don't have this",
            "Not at my gym",
            "Rewrite plan",
            "Make a plan",
            "Edit setup",
            "›",
            "<a ",
            "<button",
        ):
            self.assertNotIn(word, page)

    def test_no_summary_and_no_suggestion(self):
        """The layout is what a person needs at the gym: "From your agent" stays on the tab."""
        home = sample_home()
        p = card_plan(home)
        self.assertNotIn(p["summary"], words(printed(home)))
        # never as a heading; the not-checked line may name it as where a word wasn't read (D323)
        page = re.sub(r'<p class="not-checked">.*?</p>', "", printed(home))
        self.assertNotIn("From your agent", page)

    def test_nothing_of_the_record(self):
        self.assertNotIn("<table", printed(sample_home()))

    def test_the_records_export_still_has_no_plan(self):
        home = sample_home()
        record = test_export.printed_html(home)
        self.assertNotIn("Progression", record)
        self.assertNotIn(card_plan(home)["food"], record)


class DoctorLineTest(unittest.TestCase):
    def test_a_note_as_painted(self):
        home = with_a_note(sample_home())
        lines = card_plan(home)["health_notes"]
        self.assertTrue(lines)
        text = words(printed(home))
        for line in lines:
            self.assertIn(line, text)

    def test_before_the_agents_words(self):
        """Vitruvian's lines open the plan under its heading, apart from the agent's words (round 40, H2)."""
        page = printed(with_a_note(sample_home()))
        self.assertLess(page.index('<section class="block vitruvian">'), page.index('<p class="agent">'))
        self.assertLess(page.index('<p class="agent">'), page.index("<h2>Food</h2>"))

    def test_no_line_no_block(self):
        home = cut_sample_home()
        self.assertEqual(card_plan(home)["health_notes"], [])
        self.assertNotIn('<section class="block doctor">', printed(home))
        self.assertNotIn("block vitruvian", printed(with_a_stop(cut_sample_home())).split("Training plan", 1)[0])

    def test_a_stop_as_painted_and_no_checked_claim(self):
        """D177: the tab drops the Checked line under a stop; the page claims no more than the tab."""
        home = with_a_stop(sample_home())
        p = card_plan(home)
        self.assertNotEqual(p["stop"], "")
        self.assertEqual(p["checked"], "")
        text = words(printed(home))
        self.assertIn(p["stop"], text)
        self.assertNotIn("Checked by Vitruvian", text)

    def test_a_changed_setup_claims_nothing_either(self):
        home = sample_home()
        out, code = helpers.run(home, "setup-remove", "rower")
        self.assertEqual(code, 0, out)
        self.assertEqual(card_plan(home)["checked"], "")
        self.assertNotIn("Checked by Vitruvian", printed(home))

    def test_in_vitruvians_own_block_in_the_attention_color(self):
        """D195's own block for the doctor lines, since round 40 Vitruvian's whole block: on the accent's edge with
        no tint, under its own label, the lines in the accent (H2)."""
        page = printed(with_a_note(sample_home()))
        block = page.split('<section class="block vitruvian">', 1)[1].split("</section>", 1)[0]
        self.assertTrue(block.startswith(f"\n<h2>{plan_export.OWN_TITLE}</h2>\n<p>"), block[:60])
        style = page.split("</style>", 1)[0]
        own = f"section.block.vitruvian {{ margin-top: 16px; padding: 2px 0 2px 12px; {plan_export.OWN_EDGE} }}"
        self.assertIn(own, style)
        self.assertIn(f"section.vitruvian p {{ font-size: 11px; line-height: 16px; color: {pdf_type.ACCENT}; }}", style)

    def test_a_stop_plans_one_line(self):
        home = sample_home()
        keep(
            home, sessions=[], focus=[], habits=[], food="", progression="", summary="See your doctor before starting."
        )
        self.assertIn("See your doctor before starting.", words(printed(home)))


class WhichPlanTest(unittest.TestCase):
    def test_no_plan_is_refused(self):
        out, code = helpers.run(helpers.new_home(), "plan-pdf", env=env())
        self.assertEqual(code, 1, out)
        self.assertEqual(out["error"], "No plan has passed Vitruvian's check yet.")

    def test_no_plan_is_refused_before_the_plan_tab_is_read(self):
        """A record with readings and no plan that passed: the refusal comes first, and nothing the Plan tab reads is
        read for a page there is none of (round 55, the one verbs_export mutant no test failed on)."""
        home = sample_home()
        shutil.rmtree(os.path.join(home, "plans"))
        ctx = cli.Ctx({**os.environ, "VITRUVIAN_HOME": home, "VITRUVIAN_TODAY": "2026-10-30"}, "", "us")
        with mock.patch.object(verbs_export.verbs_coach, "view", wraps=verbs_export.verbs_coach.view) as view:
            self.assertIsNone(verbs_export.plan_document(ctx))
        view.assert_not_called()

    def test_a_failed_plan_prints_the_last_that_passed(self):
        home = sample_home()
        before = card_plan(home)["food"]
        with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
            json.dump({"format": 7, "food": "Not this plan's food."}, f)
        helpers.run(home, "plan-check")
        self.assertEqual(card_plan(home)["state"], "failed")
        text = words(printed(home))
        self.assertIn(before, text)
        self.assertNotIn("Not this plan's food.", text)

    def test_an_unchecked_file_never_prints(self):
        home, _ = ready_home()
        with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
            json.dump({"format": 7, "food": "Nobody checked this."}, f)
        out, code = helpers.run(home, "plan-pdf", env=env())
        self.assertEqual(code, 1, out)

    def test_the_newest_of_two(self):
        home = sample_home()
        older = {**read(home, "plans/2026-10-30.json"), "start_date": "2020-01-01", "food": "An old plan's food."}
        with open(os.path.join(home, "plans", "2020-01-01.json"), "w", encoding="utf-8") as f:
            json.dump(older, f)
        self.assertNotIn("An old plan's food.", printed(home))


class FileTest(unittest.TestCase):
    def test_the_name_and_the_toast(self):
        out = save(sample_home())
        self.assertEqual(out["name"], "Vitruvian plan 2026-10-30.pdf")
        self.assertEqual(out["text"], f"Saved Vitruvian plan 2026-10-30.pdf in {out['folder']} \u203a")

    def test_a_second_the_same_day(self):
        home = sample_home()
        names = [save(home)["name"] for _ in range(3)]
        self.assertEqual(
            names,
            [
                "Vitruvian plan 2026-10-30.pdf",
                "Vitruvian plan 2026-10-30 2.pdf",
                "Vitruvian plan 2026-10-30 3.pdf",
            ],
        )

    def test_a_sample_keeps_it_in_its_folder_0600(self):
        home = sample_home()
        out = save(home)
        self.assertEqual(os.path.dirname(out["pdf"]), os.path.join(home, "exports"))
        self.assertEqual(os.stat(out["pdf"]).st_mode & 0o777, 0o600)

    def test_a_real_record_lands_in_documents(self):
        """The folder D171's export uses; only a test home's own env decides here."""

        class Ctx:
            env = {"HOME": "/home/someone"}

            class store:
                @staticmethod
                def has(name):
                    return False

        self.assertEqual(verbs_export.export_folder(Ctx), "/home/someone/Documents/Vitruvian")

    def test_the_same_quiet_print_as_the_export(self):
        out = save(sample_home())
        with open(out["pdf"] + ".argv", encoding="utf-8") as f:
            argv = f.read().split("\n")
        for flag in verbs_export.BROWSER_FLAGS:
            self.assertIn(flag, argv)

    def test_no_browser_opens_the_page_with_the_print_line(self):
        home = sample_home()
        out, code = helpers.run(home, "plan-pdf", env=env(VITRUVIAN_BROWSERS=""))
        self.assertEqual(code, 0, out)
        self.assertIsNone(out["pdf"])
        self.assertEqual(out["text"], "Chromium or Chrome is not installed. Print the page to PDF from your browser.")
        self.assertTrue(out["html"].endswith("Vitruvian plan 2026-10-30.html"))
        with open(out["html"], encoding="utf-8") as f:
            page = f.read()
        self.assertIn("Print › Save as PDF", page)
        self.assertEqual(os.stat(out["html"]).st_mode & 0o777, 0o600)

    def test_a_browser_that_prints_nothing_says_so(self):
        out, code = helpers.run(sample_home(), "plan-pdf", env=env(VITRUVIAN_BROWSERS="true"))
        self.assertEqual(code, 1, out)
        self.assertEqual(out["error"], "The browser did not print the PDF.")

    def test_a_verb_takes_no_arguments(self):
        out, code = helpers.run(sample_home(), "plan-pdf", "now", env=env())
        self.assertEqual(code, 1, out)


class LayoutTest(unittest.TestCase):
    def test_one_narrow_column(self):
        page = printed(sample_home())
        self.assertIn("@page { size: 306pt 660pt;", page)
        self.assertNotIn("<table", page)

    def test_an_exercise_never_splits_across_pages(self):
        self.assertRegex(printed(sample_home()), r"div\.exercise \{[^}]*break-inside: avoid;")

    def test_a_heading_stays_with_what_it_heads(self):
        page = printed(sample_home())
        self.assertRegex(page, r"section\.closing h2 \{[^}]*break-after: avoid")
        self.assertRegex(page, r"div\.band \{[^}]*break-after: avoid")

    def test_text_wraps_and_is_never_cut(self):
        page = printed(sample_home())
        held = re.findall(r"[^\n]*nowrap[^\n]*", page)
        self.assertEqual(
            held,
            [
                f"p.date {{ font-size: 11px; line-height: 14px; color: {pdf_type.MUTED}; white-space: nowrap; }}",
                "span.range, span.word { white-space: nowrap; }",
                f"div.band span.day {{ {plan_export.LABEL} color: {pdf_type.ACCENT}; white-space: nowrap; flex: none; "
                "min-width: 36px; }",
                f"div.band span.time {{ font-size: 10px; line-height: 12px; color: {pdf_type.SOFT}; "
                "white-space: nowrap; }",
            ],
        )
        self.assertIn("p.sub span { display: inline-block; }", page)
        self.assertNotIn("overflow: hidden", page)
        self.assertNotIn("text-overflow", page)

    def test_no_external_resource(self):
        page = re.sub(r"base64,[A-Za-z0-9+/=]+", "base64,", printed(sample_home()))
        self.assertNotIn("http:", page.replace('xmlns="http://www.w3.org/2000/svg"', ""))
        self.assertNotIn("https", page)
        self.assertNotIn("src=", page)


class TypeSystemTest(unittest.TestCase):
    """D185: one bundled typeface, a fixed palette, and the same page on every machine."""

    @classmethod
    def setUpClass(cls):
        cls.home = cut_sample_home()
        cls.page = printed(cls.home)
        cls.style = cls.page.split("</style>", 1)[0]

    def test_both_faces_ride_in_the_page(self):
        faces = re.findall(r"@font-face \{[^}]*\}", self.style)
        self.assertEqual(len(faces), 2)
        for face in faces:
            self.assertIn("url(data:font/woff2;base64,", face)

    def test_the_faces_are_the_bundled_files(self):
        for weight, name in pdf_type.FACES:
            with open(os.path.join(helpers.REPO, "assets", "fonts", name), "rb") as f:
                self.assertIn(base64.b64encode(f.read()).decode("ascii"), self.style, weight)

    def test_the_license_ships_beside_them(self):
        with open(os.path.join(helpers.REPO, "assets", "fonts", "OFL.txt"), encoding="utf-8") as f:
            self.assertIn("SIL OPEN FONT LICENSE Version 1.1", f.read())

    def test_two_weights_and_no_system_font(self):
        self.assertEqual(set(re.findall(r"font-weight: (\d+)", self.style)), {"400", "600"})
        self.assertNotIn("font-weight: bold", self.style)
        for name in ("DejaVu", "Liberation", "Arial", "Helvetica"):
            self.assertNotIn(name, self.style)

    def test_every_color_is_the_pages_own(self):
        without_fonts = re.sub(r"base64,[A-Za-z0-9+/=]+", "", self.page)
        colors = set(re.findall(r"#[0-9a-fA-F]{3,6}\b", without_fonts))
        palette = {pdf_type.INK, pdf_type.SOFT, pdf_type.MUTED, pdf_type.FAINT, pdf_type.ACCENT, pdf_type.TINT, "#fff"}
        self.assertEqual(colors, palette)

    def test_the_tint_is_the_accents_own(self):
        """D195: the band's light tint is 8% of the accent on white: the accent's family, not a new color."""
        accent = [int(pdf_type.ACCENT[n : n + 2], 16) for n in (1, 3, 5)]
        tint = [int(pdf_type.TINT[n : n + 2], 16) for n in (1, 3, 5)]
        self.assertEqual(tint, [round(255 - 0.08 * (255 - c)) for c in accent])

    def test_every_ink_prints_well_in_grayscale(self):
        """Contrast on white is a color's grayscale value: 4.5 to 1 is what small text needs."""
        for color in (pdf_type.INK, pdf_type.SOFT, pdf_type.MUTED, pdf_type.ACCENT):
            self.assertGreaterEqual(contrast_on_white(color), 4.5, color)

    def test_the_users_theme_changes_nothing(self):
        other = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "theme")
        os.makedirs(other)
        with open(os.path.join(other, "colors.toml"), "w", encoding="utf-8") as f:
            f.write('accent = "#ff00ff"\nforeground = "#00ff00"\nbackground = "#000000"\n')
        self.assertEqual(printed(self.home), printed(self.home, VITRUVIAN_THEME_DIR=other))

    def test_the_print_sees_no_system_font(self):
        """The fake browser keeps its environment, so this is what a real one would get."""
        home = sample_home()
        out = save(home, FAKE_BROWSER_ENV="1")
        with open(out["pdf"] + ".env", encoding="utf-8") as f:
            conf = f.read().strip()
        self.assertTrue(conf.endswith("/fonts.conf"), conf)
        self.assertEqual(verbs_export.NO_SYSTEM_FONTS.count("<dir"), 0)

    def test_a_character_the_faces_lack_keeps_the_machines_fonts(self):
        """10-review: reading "Гиря" beats an empty box."""
        home = sample_home()
        keep(home, food="Protein with every meal, and a Гиря swing.")
        out = save(home, FAKE_BROWSER_ENV="1")
        with open(out["pdf"] + ".env", encoding="utf-8") as f:
            self.assertEqual(f.read().strip(), "")

    def test_what_the_faces_hold(self):
        for text in ("4 × 6–8 reps · 2 reps in reserve", "VO₂ max ≤ 60 µIU/mL", "6′2″ crème fraîche", "1.73 m² → ›"):
            self.assertTrue(pdf_type.holds(f"<p>{text}</p>"), text)
        for text in ("Гиря", "一", "😀", "Việt"):
            self.assertFalse(pdf_type.holds(f"<p>{text}</p>"), text)

    def test_only_the_words_are_read(self):
        """The base64 and the mark's paths are no text, and an entity is its character."""
        self.assertTrue(pdf_type.holds(self.page))
        self.assertFalse(pdf_type.holds("<p>&#1043;</p>"))
        self.assertTrue(pdf_type.holds("<style>Гиря</style><svg>Гиря</svg><p>Row</p>"))

    def test_the_records_pdf_is_the_same_type(self):
        out, code = helpers.run(self.home, "export-pdf", env=env())
        self.assertEqual(code, 0, out)
        with open(out["pdf"], encoding="utf-8") as f:
            self.assertIn(pdf_type.base_css(), f.read())

    def test_tabular_figures_on_the_dose_alone(self):
        """In this face they widen a hyphen too: "push-up" would read "push - up"."""
        self.assertRegex(self.style, r"p\.dose \{[^}]*font-variant-numeric: tabular-nums")
        self.assertNotRegex(self.style, r"body \{[^}]*tabular-nums")

    def test_the_sets_and_reps_come_first_and_strongest(self):
        """D195: the work alone on the right of the name, in the weight a name takes."""
        self.assertIn('<p class="dose">4 × ', self.page)
        self.assertRegex(self.style, r"p\.dose \{[^}]*font-weight: 600;[^}]*text-align: right;")

    def test_a_stated_load_goes_under_the_name_with_the_rest(self):
        got = "".join(plan_export._dose("3 × 8 reps · the 26 lb kettlebell · rest 90 s · 3 reps in reserve"))
        self.assertEqual(
            got.replace("\u00a0", " "),
            '<p class="dose">3 × 8 <span class="unit">reps</span></p>'
            '<p class="sub"><span>the 26 lb kettlebell</span> · <span>rest 90 s</span> · '
            "<span>3 reps in reserve</span></p>",
        )

    def test_a_separator_never_starts_a_line(self):
        got = plan_export._dose("3 × 8 reps · rest 90 s · 3 reps in reserve")[1]
        self.assertEqual(got.count("\u00a0· "), 1)
        self.assertEqual(got.count("· "), 1)

    def test_the_work_and_the_rest_take_a_line_each(self):
        got = plan_export._dose("3 × 8 reps · rest 90 s · 3 reps in reserve")
        self.assertEqual([re.match(r'<p class="(\w+)">', line).group(1) for line in got], ["dose", "sub"])

    def test_a_doses_units_in_the_regular_weight(self):
        """D195, after the critique: the figures stand out; a range and the × stay with them."""
        self.assertEqual(
            plan_export._work("4 × 6–\u20608\u00a0reps"),
            '4 × <span class="range">6–8</span>\u00a0<span class="unit">reps</span>',
        )
        self.assertEqual(
            plan_export._work("8 min 20 s"), '8 <span class="unit">min</span> 20 <span class="unit">s</span>'
        )
        self.assertIn("p.dose span.unit { font-weight: 400; }", self.style)

    def test_every_bands_label_takes_one_width(self):
        """So every title after it starts at one place, "DAY 1" or "DAY 10"."""
        self.assertRegex(self.style, r"div\.band span\.day \{[^}]*flex: none; min-width: 36px; \}")

    def test_a_dose_with_no_parts_is_all_work(self):
        self.assertEqual(plan_export._dose("Walk the dog"), ['<p class="dose">Walk the dog</p>'])

    def test_a_row_closes_with_a_thin_rule(self):
        """D195: half a point in the faint gray, a one-pixel box scaled to it, which no viewer rounds."""
        self.assertRegex(self.style, r"div\.exercise \{[^}]*position: relative;")
        self.assertIn(
            'div.exercise::after { content: ""; position: absolute; bottom: 0; left: 0; right: 0; height: 1px; '
            f"background: {pdf_type.FAINT}; transform: scaleY(0.6667); transform-origin: bottom; }}",
            self.style,
        )

    def test_the_note_is_the_quietest_line(self):
        """The agent's note under the rest, smaller (D195), and one step darker than the muted gray: the soft
        one, so a safety cue reads at the rack (round 20)."""
        self.assertRegex(self.style, rf"p\.note \{{ color: {pdf_type.SOFT}; font-size: 10px;")
        self.assertRegex(self.style, rf"p\.sub \{{ color: {pdf_type.SOFT}; font-size: 11px;")

    def test_a_band_on_the_tint_opens_on_the_accents_edge(self):
        """D195: the light tint, and a 2.5 pt accent edge on its left, a background's two solid stops."""
        edge = f"linear-gradient(to right, {pdf_type.ACCENT} 2.5pt, {pdf_type.TINT} 2.5pt)"
        self.assertEqual(plan_export.EDGE, edge)
        self.assertRegex(self.style, rf"div\.band \{{[^}}]*background: {re.escape(edge)};")

    def test_a_bands_title_reads_as_written(self):
        """The title in the name's own case, not the labels' capitals; the label in capitals spaced no wider
        than a PDF's text keeps as one word."""
        self.assertRegex(self.style, r"div\.band h2 \{[^}]*text-transform: none;")
        spacing = float(re.search(r"letter-spacing: ([\d.]+)em", plan_export.LABEL).group(1))
        self.assertLessEqual(spacing, 0.08)
        self.assertIn("text-transform: uppercase;", plan_export.LABEL)

    def test_a_long_dose_wraps_in_its_column(self):
        """A format-3 plan's own text may be long: it takes at most its column, never the name's room."""
        self.assertRegex(self.style, r"p\.dose \{[^}]*max-width: 160px;")

    def test_no_footer_and_no_page_numbers(self):
        """D195: none anywhere; the page's margins are its own."""
        self.assertNotIn("@bottom", self.style)
        self.assertNotIn("@top", self.style)
        self.assertNotIn("counter(", self.style)
        self.assertNotIn("--checked", self.page)
        self.assertIn("@page { size: 306pt 660pt; margin: 24pt 22.5pt 25.5pt; }", self.style)

    def test_the_check_is_vitruvians_own_line(self):
        """D182 and D195 closed the plan with Checked, right after the agent's words, where a plan's own claim read as
        Vitruvian's; it sits in Vitruvian's own block over the plan now, said once (round 40, H2)."""

        # the tab's own line, and the read-it-yourself line under it in the attention color, as the tab says it (D375)
        def own(home):
            tab = card_plan(home)
            self.assertTrue(tab["read_yourself"].startswith("You wrote: "), tab)
            line = f'<p class="checked">{html.escape(tab["checked"])}</p>\n'
            return line + f"<p>{html.escape(tab['read_yourself'])}</p>\n"

        block = self.page.split('<section class="block vitruvian">', 1)[1].split("</section>", 1)[0]
        # the page joins a number to its unit ("6\u00a0months"), where the tab's line has a plain space
        self.assertTrue(block.replace("\u00a0", " ").endswith(own(self.home)), block[-200:])
        self.assertEqual(self.page.count("Checked by Vitruvian"), 1)
        noted_home = with_a_note(sample_home())
        block = printed(noted_home).split('<section class="block vitruvian">', 1)[1].split("</section>", 1)[0]
        self.assertTrue(block.replace("\u00a0", " ").endswith(own(noted_home)), block[-200:])
        # the doctor lines first, then the Checked line
        self.assertLess(block.index("<p>"), block.index('<p class="checked">'))
        # a note that came after the plan asks for a rewrite and says why; the re-check holds the plan to it, so its
        # Checked line stays, claiming only what it checked (round 65, D511, superseding round 33's H4 here)
        later = with_a_note(sample_home(), held=False)
        self.assertEqual(
            card_plan(later)["setup_changed"]["text"],
            "Since this plan, your 14-day average blood pressure is 130/80 or more",
        )
        self.assertEqual(printed(later).count("Checked by Vitruvian"), 1)
        self.assertIn(f"section.vitruvian p.checked {{ color: {pdf_type.MUTED};", self.style)

    def test_the_agents_label_opens_its_first_block(self):
        """Never alone at a page's foot: the label is the first line of the first day's block (round 40, H2)."""
        kinds = re.findall(r'<(?:header|section) class="block ?(\w*)">', self.page)
        self.assertEqual(kinds[:3], ["", "vitruvian", "day"])
        day = self.page.split('<section class="block day">', 1)[1]
        self.assertTrue(day.startswith(f'\n<p class="agent">{plan_export.AGENT_TITLE}</p>'), day[:80])
        self.assertEqual(self.page.count('<p class="agent">'), 1)

    def test_no_check_no_claim(self):
        self.assertNotIn("Checked", printed(with_a_stop(sample_home())))

    def test_the_fallback_closes_as_the_print_does(self):
        """No footer, so a browser's own print loses nothing: the same page, with the print line on top."""
        doc = {"title": "Vitruvian plan · Oct 30, 2026", "date": "Oct 30, 2026", "focus": "", "sessions": []}
        doc |= {"progression": "", "habits": []}
        doc |= {"food": "Eat well.", "protein_note": "", "doctor": [], "checked": "Checked by Vitruvian"}
        fallback = plan_export.page(doc, print_line=True)
        self.assertIn('<p class="checked">Checked by Vitruvian</p>', fallback)
        self.assertEqual(fallback.replace('<p class="print">Print › Save as PDF</p>\n', ""), plan_export.page(doc))

    def test_the_sizes_of_type(self):
        """D195's: the heading 25, the brand 10, the date and what you read 11, the focus 12; a band's title 16,
        its label 9 and its minutes 10; an exercise's row, the name and the dose 13, the number and the rest 11,
        the note 10."""
        sizes = set(re.findall(r"font(?:-size)?: (?:400 )?([\d.]+(?:px|pt))", self.style.split("}\n", 2)[-1]))
        self.assertEqual(sizes, {"25px", "12px", "16px", "13px", "11px", "10px", "9px"})

    def test_every_line_and_space_is_whole_pixels(self):
        """Each line sits on a whole pixel, so the same space reads the same everywhere."""
        # the @page rule is the page's own, sized from the measure (D199)
        page_rules = plan_export.PAGE
        self.assertTrue(page_rules.lstrip().startswith("body {"), page_rules[:40])
        for prop, value in re.findall(
            r"(line-height|margin(?:-top|-bottom)?|padding(?:-top|-left)?): ([^;]+);", page_rules
        ):
            for part in value.split():
                self.assertRegex(part, r"^(0|-?\d+px|auto|\d+pt)$", f"{prop}: {value}")
        self.assertNotRegex(page_rules, r"line-height: [\d.]+;")

    def test_the_mark_leads_the_brand_line_in_the_accent(self):
        """D188's md-human, as the window's header shows it beside the name; D195: the brand line's, in the
        accent, before "Vitruvian", above the heading."""
        brand = re.search(r'<p class="brand">(.*?)</p>', self.page).group(1)
        self.assertTrue(brand.startswith('<svg class="mark"'), brand[:40])
        self.assertIn(f'<path d="{pdf_type.MARK_PATH}" fill="{pdf_type.ACCENT}"/>', brand)
        self.assertTrue(brand.endswith("</svg>Vitruvian"), brand[-30:])
        self.assertLess(self.page.index('<p class="brand">'), self.page.index("<h1>Training plan</h1>"))
        self.assertEqual(self.page.count("<svg"), 1)
        self.assertRegex(self.style, rf"p\.brand \{{[^}}]*text-transform: uppercase;\s*color: {pdf_type.ACCENT};")

    def test_the_marks_box_is_whole_pixels(self):
        """The browser rounds a drawing's box to whole pixels: one that is already whole keeps its size."""
        svg = re.search(r'<svg class="mark"[^>]*>', self.page).group()
        self.assertRegex(svg, r' width="\d+" height="\d+" ')
        wide, tall = (int(re.search(rf' {k}="(\d+)"', svg).group(1)) for k in ("width", "height"))
        self.assertEqual(tall, plan_export.MARK_PX)
        self.assertGreaterEqual(wide / tall, pdf_type.MARK_BOX[0] / pdf_type.MARK_BOX[1])
        self.assertIn('preserveAspectRatio="xMinYMax meet"', svg)

    def test_the_heading_the_date_and_the_rule(self):
        """D195: "Training plan" with the date on its baseline, over a heavy rule; the focus beside its label."""
        self.assertIn('<div class="top"><h1>Training plan</h1><p class="date">Oct 30, 2026</p></div>', self.page)
        self.assertIn(f"div.top::after {{ {plan_export.HEAVY} }}", self.style)
        self.assertEqual(plan_export.HEAVY, pdf_type.rule("bottom", 1.25, pdf_type.INK))
        self.assertRegex(self.style, r"div\.top \{ display: flex; align-items: baseline;")
        self.assertIn('<div class="focus"><h2>Focus</h2><p>Waist · Shoulders · Chest</p></div>', self.page)


class TabTest(unittest.TestCase):
    def test_the_link_shows_with_a_plan_that_passed(self):
        self.assertEqual(card_plan(sample_home())["pdf_link"], "Save plan as PDF")

    def test_not_without_one(self):
        home = helpers.new_home()
        self.assertEqual(helpers.run(home, "card")[0]["plan"]["pdf_link"], "")

    def test_a_failed_first_plan_has_nothing_to_print(self):
        home, b = ready_home()
        with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
            json.dump({"format": 7}, f)
        helpers.run(home, "plan-check")
        p = helpers.run(home, "card")[0]["plan"]
        self.assertEqual(p["state"], "failed")
        self.assertEqual(p["pdf_link"], "")

    def test_a_failed_rewrite_keeps_the_last_that_passed(self):
        home = sample_home()
        with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
            json.dump({"format": 7}, f)
        helpers.run(home, "plan-check")
        p = card_plan(home)
        self.assertEqual(p["state"], "failed")
        self.assertEqual(p["pdf_link"], "Save plan as PDF")

    def test_the_window_paints_the_engines_words_and_toasts(self):
        view = text_of("qml", "views", "Plan.qml")
        self.assertIn("root.plan.pdf_link", view)
        self.assertIn('["plan-pdf"]', view)
        # round 18: "Saved · Open folder ›" beside the button, the engine's own words when there was no browser
        self.assertIn('root.host.report("plan", "actions", result.text, false, result.html', view)
        self.assertNotIn("Save plan as PDF", view)


if __name__ == "__main__":
    unittest.main()
