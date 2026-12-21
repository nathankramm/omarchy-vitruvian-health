"""Round 18, the perfect-aesthetics audit: the layout rules, measured on the real window offscreen.

Every view in three data states (a brand-new record, the sample, the maximal audit sample) at 760 and 1440 px,
through tools/journey-bench.sh and its rig.layout() (tools/journey-layout.js): nothing empty takes space, links side
by side read as separate and match, the accent marks only what clicks and a " · " line breaks only between its
pieces (round 20), a paragraph stops at about 90 characters and a section wraps at one width, a control sits on its
line's baseline, repeated rows line up, boxes sit evenly apart, nothing is cut at the edge, a separator never starts
a line, a path breaks only after a "/" and is elided only in its middle (round 46b), and a page's title outranks its
sections. Then feedback: every result sits beside the control that caused it, and the page above it doesn't move."""

import concurrent.futures
import os
import subprocess
import sys
import tempfile
import unittest

import helpers
from test_add import row
from test_held_inline import read
from test_only_flagged import ROWS
from test_seamless import BENCH, HAS_SHELL, NEEDS, sample

RULES = ("empty", "links", "long", "widths", "baseline", "clip", "dot", "columns", "gaps", "accent", "pieces", "path")
# round 20: the Plan tab as its PDF sets the plan, measured where a plan shows
PLAN_TAGS = ("plan", "plan_ask", "plan_hover")
# the pages with a title of their own: one heading outranks the rest
TITLED = ("setup", "details", "add", "reference")


def empty_record():
    """A brand-new person once onboarding's two required steps are done: a height and a birth year."""
    home = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "new")
    os.makedirs(home)
    helpers.run(home, "checkin-save", '{"source":"onboarding","values":{"height":{"feet":"6","inches":"2"}}}')
    helpers.run(home, "details-save", '{"birth_year":"1985"}')
    return home


def visit(views):
    """A journey through `views`, each measured once it has loaded: (tag, view, steps after it opens)."""
    out = []
    for tag, view, then in views:
        out.append(f'function () {{ panel.go("{view}"); }}, 1800,')
        out.append(then)
        out.append(f'function () {{ rig.layout("{tag}"); }},')
    return "\n".join(out)


FIRST_REMOVE = 'function () { var b = rig.allNamed("records-remove"); if (b.length) rig.clickItem(b[0]); }, 700,'
FIRST_GEAR = 'function () { var l = rig.allNamed("gear-link"); if (l.length) rig.clickItem(l[0]); }, 700,'
# a value that waits, its correction open under its document's Records line (round 64)
FIRST_FIX = 'function () { rig.clickItem(rig.byName("held-value")); }, 700,'
A_THIRD = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.type("199.8"); rig.enter(); }, 900,
        function () { rig.type("36.3"); rig.key(Qt.Key_Right); rig.type("38.4"); rig.enter(); }, 1200,
"""
OPEN_ENTRY = 'function () { panel.openReference("waist"); }, 1200,'

# the pointer on a row with no gray line, or the first row: "Don't have this" shows on its name's line
BARE_ROW = """
        function () {
            var rows = rig.allNamed("plan-exercise"), pick = null;
            rows.forEach(function (r) {
                var link = false, gray = false;
                rig.each(r, function (it) {
                    if (it.objectName === "gear-link" && it.visible) link = true;
                    if (it.objectName === "gear-line" && it.visible) gray = true;
                });
                if (pick === null && link && !gray) pick = r;
            });
            if (pick === null) pick = rows[0];
            rig.bring(pick);
            var at = pick.mapToItem(rig.win.contentItem, 20, 6);
            ev.mouseMove(rig.win.contentItem, at.x, at.y, -1, Qt.NoButton, Qt.NoModifier);
        }, 700,
"""

ADD_REFUSED = """
        function () {
            var said = "An import is already running. Add this one when it finishes.";
            panel.report("add", "drop", said, false);
        }, 600,
"""

VIEWS = [
    ("body", "body", ""),
    ("health", "health", ""),
    ("plan", "plan", ""),
    ("plan_ask", "plan", FIRST_GEAR),
    ("plan_hover", "plan", BARE_ROW),
    ("setup", "setup", 'function () { var l = rig.byName("edit-equipment"); if (l) rig.clickItem(l); }, 500,'),
    ("details", "details", ""),
    ("add", "add", 'function () { rig.clickItem(rig.byName("add-export-steps")); }, 600,'),
    # round 25: a file's refusal beside its Add was cut at the right edge; since round 79 (no list) a drop's, under the
    # drop area
    ("add_refused", "add", ADD_REFUSED),
    ("records", "records", ""),
    ("records_ask", "records", FIRST_REMOVE),
    ("reference", "reference", ""),
    ("reference_open", "body", OPEN_ENTRY),
    ("checkin", "checkin", A_THIRD),
]
HELD = [("records_fix", "records", FIRST_FIX)]


def counts(m, tag):
    return {rule: int(m.get(f"layout_{tag}_{rule}", "-1")) for rule in RULES}


def issues(m, tag):
    return [v for k, v in m.items() if k == "issues" for v in v if v.startswith(tag + " ")]


def measured(data, steps, width, height=760, scale="1"):
    """journey() keeps only a key's last value: the issues are gathered here, every one."""
    folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    path = os.path.join(folder, "journey.js")
    with open(path, "w", encoding="utf-8") as f:
        f.write(steps)
    env = dict(os.environ, QT_SCALE_FACTOR=scale)
    argv = [BENCH, data, "body", path, str(width), str(height)]
    out = subprocess.run(argv, check=True, capture_output=True, text=True, env=env)
    m = {"issues": [], "loops": []}
    for line in out.stdout.splitlines():
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        if k == "layout_issue":
            m["issues"].append(v)
        elif k == "qml_loop":
            m["loops"].append(v)
        else:
            m[k] = v
    return m


class Measured:
    """One journey per data state and width, every view measured; each test reads its rule."""

    data = None
    views = VIEWS
    width = 760
    m = None
    # D200: the plan's form at this width, one line per exercise or stacked; None with no plan
    plan_form = None

    @classmethod
    def setUpClass(cls):
        cls.m = measured(cls.make(), visit(cls.views), cls.width)

    def rule(self, rule, tags=None):
        for tag, _, _ in self.views:
            if tags is not None and tag not in tags:
                continue
            with self.subTest(view=tag):
                found = [i for i in self.m["issues"] if i.startswith(f"{tag} {rule}:")]
                self.assertEqual(int(self.m.get(f"layout_{tag}_{rule}", "-1")), 0, found[:6])

    def test_nothing_empty_takes_space(self):
        self.rule("empty")

    def test_no_binding_loop(self):
        # round 34b: a measure that fed what it was measured for froze the owner's shell; every view, every width
        self.assertEqual(self.m["loops"], [])

    def test_links_side_by_side_read_as_separate_and_match(self):
        self.rule("links")

    def test_a_paragraph_stops_at_about_90_characters(self):
        self.rule("long")

    def test_a_section_wraps_at_one_width(self):
        self.rule("widths")

    def test_a_control_sits_on_its_lines_baseline(self):
        self.rule("baseline")

    def test_nothing_is_cut_at_the_edge(self):
        self.rule("clip")

    def test_a_separator_never_starts_a_line(self):
        self.rule("dot")

    def test_repeated_rows_line_up(self):
        self.rule("columns")

    def test_boxes_side_by_side_sit_evenly_apart(self):
        self.rule("gaps")

    def test_the_accent_marks_only_what_clicks(self):
        """Round 20: the accent is this window's link color, so nothing else takes it."""
        self.assertNotIn("layout_error", self.m, "the bench's theme has no accent of its own")
        self.rule("accent")

    def test_a_line_breaks_only_between_its_pieces(self):
        """Round 20: "4 days a week" never splits as "4 days / a week", and a citation never splits either. The dot
        between two pieces shows only while they share a line, so none hangs at a line's end (after the critique)."""
        self.rule("pieces")

    def test_the_plan_has_no_bullet(self):
        """Exercises are numbered and habits are paragraphs, as on the plan's PDF (D195)."""
        self.rule("bullet", PLAN_TAGS)

    def test_each_day_opens_with_its_bands_words(self):
        """The words the plan's PDF opens the day with: "DAY 1", then "Upper body"."""
        self.rule("band", PLAN_TAGS)

    def test_each_exercise_is_numbered_in_its_day(self):
        self.rule("number", PLAN_TAGS)

    def test_the_dose_is_the_rows_strongest_text_in_one_column_through_the_plan(self):
        self.rule("dose", PLAN_TAGS)

    def test_no_gray_line_only_repeats_the_name(self):
        """No line that only repeats the name: "dumbbells" under Dumbbell curl, "rower" under Easy row."""
        self.rule("gray", PLAN_TAGS)

    def test_the_type_steps_down_from_the_dose(self):
        """D200: rest and reserve a step under the dose and soft, the note a step under them, never under the
        smallest type, in both forms."""
        self.rule("note", PLAN_TAGS)

    def test_one_line_rows_align_never_wrap_and_are_all_or_nothing(self):
        """D200: where every row fits, rest and reserve stand on the name's line in one column through the plan
        and no row wraps; where one doesn't, no row is on one line."""
        self.rule("oneline", PLAN_TAGS)

    def test_the_plan_takes_the_form_its_width_allows(self):
        """D200 in the layout the tab chose (round 34): its days' columns hold every row on one line or none, and only
        D's narrower columns of days may take two lines a row where one wouldn't fit."""
        if self.plan_form is None:
            self.skipTest("no plan")
        for tag in PLAN_TAGS:
            with self.subTest(view=tag):
                form = self.m.get(f"layout_{tag}_form")
                if self.m.get(f"layout_{tag}_chosen") == "D":
                    self.assertIn(form, ("oneline", "stacked"))
                else:
                    self.assertEqual(form, self.plan_form)

    def test_dont_have_this_stands_on_the_names_line(self):
        """On every row, with or without a gray line; tools/gear-bench.sh walks them all with Tab."""
        self.rule("link", PLAN_TAGS)

    def test_progressions_kinds_bold_in_a_column(self):
        """As the PDF sets them: "Lifts" bold without its colon, its line beside it, every line at one x."""
        self.rule("kinds", PLAN_TAGS)

    def test_a_page_title_outranks_its_sections(self):
        for tag, view, _ in self.views:
            if view not in TITLED:
                continue
            with self.subTest(view=tag):
                found = [i for i in self.m["issues"] if i.startswith(f"{tag} heading:")]
                self.assertNotEqual(self.m.get(f"layout_{tag}_title", ""), "", found)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class NewRecordNarrowTest(Measured, unittest.TestCase):
    views = VIEWS[:3] + VIEWS[5:9] + VIEWS[10:12]
    make = staticmethod(empty_record)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class NewRecordWideTest(NewRecordNarrowTest):
    width = 1440


@unittest.skipUnless(HAS_SHELL, NEEDS)
class SampleNarrowTest(Measured, unittest.TestCase):
    views = VIEWS + HELD
    make = staticmethod(lambda: sample("--review"))
    # the sample's rows fit even at 760 px; the audit sample's longest don't
    plan_form = "oneline"


@unittest.skipUnless(HAS_SHELL, NEEDS)
class SampleWideTest(SampleNarrowTest):
    width = 1440


@unittest.skipUnless(HAS_SHELL, NEEDS)
class AuditNarrowTest(Measured, unittest.TestCase):
    views = VIEWS + HELD
    make = staticmethod(lambda: sample("--audit"))
    plan_form = "stacked"


@unittest.skipUnless(HAS_SHELL, NEEDS)
class AuditWideTest(AuditNarrowTest):
    width = 1440
    plan_form = "oneline"


@unittest.skipUnless(HAS_SHELL, NEEDS)
class TileWidthTest(unittest.TestCase):
    """Round 40, F-6: under 504 px (630 px held at 80%) Body's % column and Review's Fix and Confirm ran past the edge;
    a narrow window holds a smaller step now, one a person never sets. Round 64: the values that wait, on Records."""

    def test_nothing_is_cut_in_a_narrow_tile(self):
        views = [("body", "body", ""), ("records", "records", "")]
        for width in (440, 500):
            with self.subTest(width=width):
                m = measured(sample("--audit"), visit(views), width)
                for tag in ("body", "records"):
                    found = [i for i in m["issues"] if i.startswith(f"{tag} clip:")]
                    self.assertEqual(int(m.get(f"layout_{tag}_clip", "-1")), 0, found[:6])
                # round 46b: the data folder's path, longer than the line here, is never broken inside a name
                found = [i for i in m["issues"] if i.startswith("records path:")]
                self.assertEqual(int(m.get("layout_records_path", "-1")), 0, found[:6])


# D201: a full-screen window, the monitor less Omarchy's 26 px bar, in logical pixels, and the system's scale
SIZES = [
    ("1280x800", 1280, 774, "1"),
    ("1504x1002", 1504, 976, "1"),
    ("1920x1080", 1920, 1054, "1"),
    ("1920x1200", 1920, 1174, "1"),
    ("2560x1440", 2560, 1414, "1"),
    ("1920x1200 at 125%", 1536, 934, "1.25"),
    ("1920x1200 at 150%", 1280, 774, "1.5"),
    ("1920x1200 at 200%", 960, 574, "2"),
]
FULL_VIEWS = ("body", "health", "plan", "records")
PLAN_RULES = ("bullet", "band", "number", "dose", "gray", "note", "link", "kinds", "oneline")


def full_screen(views):
    """Each view measured once loaded, with its height in screens: its content over the view's own height."""
    out = []
    for view in views:
        out.append(f'function () {{ panel.go("{view}"); }}, 2000,')
        out.append(f'function () {{ rig.layout("{view}"); var s = rig.view();')
        out.append(f'rig.say("{view}_screens", ((s.contentHeight + s.bottomMargin) / s.height).toFixed(2)); }},')
        if view == "plan":
            # two columns: the right one sits beside the days (round 26)
            out.append('function () { var r = rig.byName("plan-right"); rig.say("plan_two", r !== null && r.x > 0); },')
    return "\n".join(out)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class SizeMatrixTest(unittest.TestCase):
    """D201: every monitor is a different size. At each full-screen size and system scale the layout rules hold on
    Body, Health, Plan and Records, and the plan takes the form its width allows."""

    @classmethod
    def setUpClass(cls):
        records = {"sample": sample(), "audit": sample("--audit")}
        runs = [(r, size) for r in records for size in SIZES]

        def one(run):
            record, (name, width, height, scale) = run
            return run, measured(records[record], full_screen(FULL_VIEWS), width, height, scale)

        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            cls.m = {(record, size[0]): m for (record, size), m in pool.map(one, runs)}

    def test_no_binding_loop_at_any_size(self):
        for (record, size), m in self.m.items():
            with self.subTest(record=record, size=size):
                self.assertEqual(m["loops"], [])

    def test_the_layout_rules_hold_at_every_size(self):
        for (record, size), m in self.m.items():
            for view in FULL_VIEWS:
                rules = RULES + (PLAN_RULES if view == "plan" else ())
                with self.subTest(record=record, size=size, view=view):
                    found = [i for i in m["issues"] if i.startswith(view + " ")]
                    got = {rule: int(m.get(f"layout_{view}_{rule}", "-1")) for rule in rules}
                    self.assertEqual({k: v for k, v in got.items() if v}, {}, found[:6])

    def test_a_three_day_plan_fits_the_owners_full_screen(self):
        """Round 26, the owner's laptop (1920 × 1200 at 150%, the window 1280 × 774): the sample's 3-day plan in two
        columns needed no scrolling; in one it took 1.76 screens. Since round 43 the read-it-yourself line names the
        sample's two holds as well (D431, D433), two lines more in the reading column: 30 px past one screen, 1.12
        with the scroll's end padding."""
        for size in ("1920x1200 at 150%", "1280x800"):
            with self.subTest(size=size):
                m = self.m[("sample", size)]
                self.assertEqual(m.get("plan_two"), "true")
                self.assertLessEqual(float(m["plan_screens"]), 1.15)

    def test_two_columns_only_where_every_row_stays_on_one_line(self):
        """The days beside the reading column wherever every row keeps its line beside the gutter and 50 characters
        (D352): the audit sample's longest rows from 1280 up; at 960 neither sample's rows leave 50 characters, so
        one column there."""
        two = {
            size: self.m[("audit", size)].get("plan_two")
            for size in ("1280x800", "1504x1002", "1920x1080", "2560x1440")
        }
        self.assertEqual(two, {"1280x800": "true", "1504x1002": "true", "1920x1080": "true", "2560x1440": "true"})
        for record in ("sample", "audit"):
            self.assertEqual(self.m[(record, "1920x1200 at 200%")].get("layout_plan_twocolumns"), "false")

    def test_the_plan_takes_the_form_its_width_allows(self):
        """D200: one line per exercise wherever every row fits its column, and from 960 px up even the audit sample's
        longest rows do, beside the reading column or in one; they stack at 760 (AuditNarrowTest)."""
        for (record, size), m in self.m.items():
            with self.subTest(record=record, size=size):
                self.assertEqual(m.get("layout_plan_form"), "oneline")


if __name__ == "__main__":
    sys.exit(unittest.main())


# where a named item sits: its top and its first baseline, in the window
WHERE = """
        function () {
            ["plan-pdf", "plan-result", "plan-result-below", "export-pdf", "export-result", "start-checkin",
             "checkin-result", "add-send", "add-typed-result", "records-result", "notice", "plan-actions"
            ].forEach(function (n) {
                var it = rig.byName(n);
                if (!it) return;
                rig.say(TAG + n.replace(/-/g, "_") + "_y", Math.round(it.mapToItem(rig.win.contentItem, 0, 0).y));
                var first = it.text !== undefined ? it : it.children[0];
                rig.say(TAG + n.replace(/-/g, "_") + "_base", rig.baselineOf(first));
                rig.say(TAG + n.replace(/-/g, "_") + "_x", Math.round(it.mapToItem(rig.win.contentItem, 0, 0).x));
            });
            var r = rig.byName("plan-result") || rig.byName("plan-result-below") || rig.byName("export-result")
                || rig.byName("checkin-result")
                || rig.byName("add-typed-result") || rig.byName("records-result");
            rig.say(TAG + "result", r ? rig.plainOf(r.text) + (r.link ? " · " + r.link : "") : "");
            rig.say(TAG + "notice", "[" + panel.notice + "]");
        },
"""


def where(tag):
    return WHERE.replace("TAG + ", f'"{tag}_" + ')


def base(m, tag, name):
    return float(m[f"{tag}_{name}_base"])


@unittest.skipUnless(HAS_SHELL, NEEDS)
class FeedbackBesideItsControlTest(unittest.TestCase):
    """Rule 1: what a control did sits beside it, on its line, and the page above doesn't move; the notice
    line under the header keeps only what the header and the window caused."""

    @classmethod
    def setUpClass(cls):
        cls.data = sample()
        cls.review = sample("--review")

    def beside(self, m, control, result):
        self.assertEqual(m["after_notice"], "[]")
        self.assertAlmostEqual(base(m, "after", control), base(m, "after", result), delta=0.5)
        self.assertGreater(int(m[f"after_{result}_x"]), int(m[f"after_{control}_x"]))

    def test_save_plan_as_pdf_says_saved_beside_its_button(self):
        steps = where("before") + 'function () { rig.clickItem(rig.byName("plan-pdf")); }, 2500,' + where("after")
        env = {"VITRUVIAN_BROWSERS": os.path.join(helpers.FIXTURES, "fake-browser")}
        m = measured_env(self.data, "plan", steps, env)
        self.assertEqual(m["after_result"], "Saved · Open folder ›")
        self.beside(m, "plan_pdf", "plan_result")
        self.assertEqual(m["before_plan_actions_y"], m["after_plan_actions_y"])

    def test_the_record_s_pdf_and_copy_say_so_beside_their_buttons(self):
        steps = where("before") + 'function () { rig.clickItem(rig.byName("export-pdf")); }, 2500,' + where("after")
        env = {"VITRUVIAN_BROWSERS": os.path.join(helpers.FIXTURES, "fake-browser")}
        m = measured_env(self.data, "records", steps, env)
        self.assertEqual(m["after_result"], "Saved · Open folder ›")
        self.beside(m, "export_pdf", "export_result")
        self.assertEqual(m["before_export_pdf_y"], m["after_export_pdf_y"])

    def test_make_a_plan_with_no_agent_says_why_beside_it(self):
        home = sample()
        steps = 'function () { rig.click("Make a plan", true); }, 2500,' + where("after")
        m = measured_env(home, "plan", steps, {"VITRUVIAN_AGENT_FILE": "/nonexistent"})
        self.assertIn("Choose an agent ›", m["after_result"])
        # round 76: beside four buttons at 760 px it has no room, so it takes its own line under them (round 64)
        self.assertNotIn("after_plan_result_base", m)
        self.assertEqual(m["after_notice"], "[]")
        self.assertGreater(int(m["after_plan_result_below_y"]), int(m["after_plan_actions_y"]))
        self.assertEqual(m["after_plan_result_below_x"], m["after_plan_actions_x"])

    def test_send_to_your_agent_with_no_agent_says_why_beside_it(self):
        steps = """
        function () { rig.clickItem(rig.byName("add-send").parent.children[0]); rig.type("BP 128/82"); }, 400,
        function () { rig.clickItem(rig.byName("add-send")); }, 2500,
        """ + where("after")
        m = measured_env(sample(), "add", steps, {"VITRUVIAN_AGENT_FILE": "/nonexistent"})
        self.assertEqual(m["after_notice"], "[]")
        self.assertIn("Choose an agent ›", m["after_result"])

    def test_a_saved_check_in_says_so_beside_start_check_in(self):
        steps = (
            'function () { panel.go("body"); }, 1500,'
            + where("before")
            + """
        function () { rig.clickItem(rig.byName("start-checkin")); }, 1500,
        function () { rig.type("199.8"); rig.enter(); }, 900,
        function () { rig.esc(); }, 2500,
        """
            + where("after")
        )
        m = measured_env(sample(), "body", steps, {})
        self.assertEqual(m["after_result"], "Your check-in is saved.")
        self.beside(m, "start_checkin", "checkin_result")
        self.assertEqual(m["before_start_checkin_y"], m["after_start_checkin_y"])

    def test_keep_all_says_what_it_saved_on_its_line(self):
        """The saved count was set before the move to Records, which cleared it: it never showed. Round 64: Keep all
        on the document's own line says it there."""
        rows = ROWS[:1] + [
            row(2, "hdl_c", "HDL CHOLESTEROL", "52", "mg/dL", unsure=True),
            row(3, "triglycerides", "TRIGLYCERIDES", "88", "mg/dL", unsure=True),
        ]
        home, _ = read(rows)
        steps = (
            'function () { rig.clickItem(rig.byName("records-keep-all")); }, 2500,'
            + where("after")
            + 'function () { rig.say("after_texts", rig.texts()); },'
        )
        m = measured_env(home, "records", steps, {})
        self.assertEqual(m["after_notice"], "[]")
        # beside the document's own line, where Keep all was (round 64)
        self.assertIn("Saved 2 values to your record.", m["after_texts"].split(" | "))


def measured_env(data, view, steps, env):
    folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    path = os.path.join(folder, "journey.js")
    with open(path, "w", encoding="utf-8") as f:
        f.write(steps)
    full = dict(os.environ, **env)
    out = subprocess.run([BENCH, data, view, path, "760"], check=True, capture_output=True, text=True, env=full)
    m = {}
    for line in out.stdout.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            m[k] = v
    return m


class HoverRuleTest(unittest.TestCase):
    def test_the_hovers_rule_never_sits_above_nothing(self):
        """Round 18: with no status and no table (a brand-new record) the hover began with its rule."""
        with open(os.path.join(helpers.REPO, "qml", "QuickView.qml"), encoding="utf-8") as f:
            qml = f.read()
        rule = qml.split("height: 1", 1)[1].split("}", 1)[0]
        self.assertIn('(root.status !== "" || root.hasTable)', rule)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class HeaderTakesNoEmptyRowTest(unittest.TestCase):
    def test_onboarding_at_760_has_no_empty_actions_row(self):
        """Round 18: at half width the header kept the actions' row for an Add a document onboarding hides,
        about 46 px of nothing above every step (the second critique, item 16)."""
        steps = """
        { wait: "Enter your height" }, 400,
        function () { rig.say("view_top", Math.round(rig.view().mapToItem(rig.win.contentItem, 0, 0).y)); },
        """
        home = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "new")
        os.makedirs(home)
        m = measured_env(home, "", steps, {})
        self.assertLess(int(m["view_top"]), 80, m)
