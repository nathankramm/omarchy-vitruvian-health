"""D187: the seamless audit's journeys, through the real window with real clicks and keys.

Offscreen, through tools/journey-bench.sh, on the standard sample unless a test says otherwise."""

import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

import helpers
import scenarios
from test_run_gone import StandIn

SHELL = os.path.join(os.environ.get("OMARCHY_PATH", "/usr/share/omarchy"), "shell")
BENCH = os.path.join(helpers.REPO, "tools", "journey-bench.sh")
HAS_SHELL = bool(shutil.which("quickshell")) and os.path.isdir(os.path.join(SHELL, "Commons"))
NEEDS = "needs quickshell and the omarchy shell (tools/journey-bench.sh)"

# the check-in's first two sites, entered with real keys: a weight, then two waist readings
TWO_SITES = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.type("199.8"); rig.enter(); },
        800,
        function () { rig.type("36.3"); rig.key(Qt.Key_Right); rig.type("36.4"); rig.enter(); },
        800,
        function () { rig.say("on", rig.ci().site.id); },
"""


def sample(*flags):
    out = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
    tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
    subprocess.run([sys.executable, "-B", tool, out, *flags], check=True, capture_output=True)
    return out


def journey(data, view, steps, width=1100, env=None, height=None):
    """Runs one journey; {key: value}, the last value of a key repeated wins, `opened` lists the stand-ins' calls."""
    folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    path = os.path.join(folder, "journey.js")
    with open(path, "w", encoding="utf-8") as f:
        f.write(steps)
    full = dict(os.environ)
    full.update(env or {})
    done = subprocess.run(
        [BENCH, data, view, path, str(width), *([str(height)] if height else [])],
        capture_output=True,
        text=True,
        env=full,
    )
    # what the bench said goes with its failure: "did not finish" alone named no cause (round 52)
    if done.returncode != 0:
        raise AssertionError(f"journey-bench exited {done.returncode}: {done.stderr.strip()[-1500:]}")
    out = done.stdout
    m = {"opened": []}
    for line in out.splitlines():
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        if k == "opened":
            m["opened"].append(v)
        else:
            m[k] = v
    return m


@unittest.skipUnless(HAS_SHELL, NEEDS)
class CheckInNeverVanishesTest(unittest.TestCase):
    """Item 1: a check-in in progress keeps its entries through every way out, as Esc does."""

    @classmethod
    def setUpClass(cls):
        cls.data = sample()

    def test_a_tab_saves_what_was_entered(self):
        m = journey(self.data, "checkin", TWO_SITES + 'function () { rig.click("Health", true); }, 1500,')
        self.assertEqual(m["on"], "neck")
        self.assertEqual(m["saved_count"], "2")
        self.assertIn("saved_weight", m)
        self.assertIn("saved_waist", m)

    def test_the_save_says_so_in_the_window(self):
        steps = """
        function () { rig.click("Records", true); }, 1500,
        function () { rig.say("notice", panel.notice); },
        """
        m = journey(self.data, "checkin", TWO_SITES + steps)
        self.assertEqual(m["notice"], "Your check-in so far is saved.")

    def test_add_a_document_saves_what_was_entered(self):
        m = journey(self.data, "checkin", TWO_SITES + 'function () { rig.click("Add a document", true); }, 1500,')
        self.assertEqual(m["saved_count"], "2")

    def test_closing_the_window_saves_what_was_entered(self):
        steps = """
        function () { rig.hide(); }, 1500,
        function () { rig.show(); }, 1500,
        function () { rig.say("view", panel.view); rig.say("notice", panel.notice); },
        """
        m = journey(self.data, "checkin", TWO_SITES + steps)
        self.assertEqual(m["saved_count"], "2")
        self.assertEqual(m["view"], "body")
        self.assertEqual(m["notice"], "Your check-in so far is saved.")

    def test_definitions_and_back_return_to_the_same_site_with_its_entries(self):
        steps = """
        function () { rig.type("16"); rig.click("Definitions ›", true); }, 1000,
        function () { rig.say("in", panel.view); rig.click("‹ Back", true); }, 1000,
        function () {
            rig.say("back", rig.ci().site.id);
            rig.say("typed", rig.ci().field(0).text);
            rig.say("done", Object.keys(rig.ci().done).sort().join(","));
            rig.esc();
        }, 1500,
        """
        m = journey(self.data, "checkin", TWO_SITES + steps)
        self.assertEqual(m["in"], "reference")
        self.assertEqual(m["back"], "neck")
        self.assertEqual(m["typed"], "16")
        self.assertEqual(m["done"], "waist,weight")
        # Esc saves the neck typed but not entered too (round 28, review #24)
        self.assertEqual(m["saved_count"], "3")

    def test_definitions_then_a_tab_saves_what_was_entered(self):
        steps = """
        function () { rig.click("Definitions ›", true); }, 1000,
        function () { rig.click("Body", true); }, 1500,
        """
        m = journey(self.data, "checkin", TWO_SITES + steps)
        self.assertEqual(m["saved_count"], "2")

    def test_nothing_entered_saves_nothing_and_says_nothing(self):
        steps = """
        { until: function () { return rig.ci() !== null; } },
        function () { rig.click("Health", true); }, 1500,
        function () { rig.say("notice", "[" + panel.notice + "]"); },
        """
        m = journey(self.data, "checkin", steps)
        self.assertEqual(m["saved_count"], "0")
        self.assertEqual(m["notice"], "[]")

    def test_the_button_says_what_it_does(self):
        steps = """
        { until: function () { return rig.ci() !== null; } },
        function () { rig.say("button", rig.byName("checkin-save").text); },
        """
        m = journey(self.data, "checkin", steps)
        self.assertEqual(m["button"], "Next")


# a first run from an empty record: height, birth year, then the first check-in offer
TO_FIRST_CHECKIN = """
        { wait: "Enter your height" },
        function () { rig.say("tabs_height", rig.tabs()); rig.type("6"); rig.tab(); rig.type("2"); rig.enter(); }, 800,
        function () { rig.enter(); },
        { wait: "Your birth year" },
        function () {
            rig.say("tabs_year", rig.tabs());
            rig.say("add_year", rig.byText("Add a document", true) !== null);
        },
        function () { rig.type("1985"); rig.enter(); },
        { wait: "Your first check-in" },
        function () { rig.say("tabs_offer", rig.tabs()); },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class OnboardingStaysOnRailsTest(unittest.TestCase):
    """Item 2: the first check-in returns to the next step, and the tabs wait for the end."""

    @classmethod
    def setUpClass(cls):
        steps = """
        function () { rig.click("Start check-in", true); },
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.say("tabs_checkin", rig.tabs()); rig.type("199.8"); rig.enter(); }, 800,
        function () { rig.esc(); }, 1500,
        function () { rig.say("after", panel.view); },
        { wait: "Your agent" },
        function () { rig.say("tabs_agent", rig.tabs()); rig.click("Next", true); },
        { wait: "Health data" },
        function () { rig.click("Skip for now", true); }, 1200,
        function () { rig.say("end", panel.view); rig.say("tabs_end", rig.tabs()); },
        """
        cls.m = journey("-", "", TO_FIRST_CHECKIN + steps)

    def test_no_tabs_while_onboarding(self):
        for step in ("tabs_height", "tabs_year", "tabs_offer", "tabs_checkin", "tabs_agent"):
            self.assertEqual(self.m[step], "", step)
        self.assertEqual(self.m["add_year"], "false")

    def test_the_first_check_in_returns_to_the_agent_step(self):
        self.assertEqual(self.m["after"], "onboarding")
        self.assertNotIn("miss", self.m)
        self.assertEqual(self.m["saved_weight"], str(round(199.8 * 0.45359237, 4)))

    def test_the_tabs_come_when_onboarding_ends(self):
        self.assertEqual(self.m["end"], "body")
        self.assertEqual(self.m["tabs_end"], "Body,Health,Plan,Records")


def without_plans(data):
    """The sample with no accepted plan: Make a plan's first run."""
    out = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
    shutil.copytree(data, out)
    shutil.rmtree(os.path.join(out, "plans"))
    return out


@unittest.skipUnless(HAS_SHELL, NEEDS)
class AgentExplainedTest(unittest.TestCase):
    """Item 3: the agent in one plain sentence where it first appears; one line while a plan is made."""

    @classmethod
    def setUpClass(cls):
        cls.data = sample()

    def test_the_agent_step_says_what_an_agent_is(self):
        steps = """
        function () { rig.click("Skip for now", true); },
        { wait: "Your agent" },
        function () { rig.say("agent", rig.texts()); },
        """
        m = journey(
            "-",
            "",
            TO_FIRST_CHECKIN.replace('rig.say("tabs_year"', 'rig.say("year", rig.texts()); rig.say("tabs_year"')
            + steps,
        )
        self.assertNotIn("agent", m["year"].lower())
        self.assertIn(
            "Your agent is an AI assistant, such as Claude or Codex, that Vitruvian opens in a terminal window to "
            "read your documents and write your plans.",
            m["agent"],
        )

    def test_a_plan_on_its_way_is_one_line_pointing_at_the_terminal(self):
        steps = """
        { wait: "Make a plan" },
        function () { rig.click("Make a plan", true); },
        { until: function () { var g = rig.byName("agent-confirm-go"); return g !== null && rig.shownChain(g); } },
        function () { rig.clickItem(rig.byName("agent-confirm-go")); }, 1500,
        function () { rig.say("notice", "[" + panel.notice + "]"); rig.say("plan", rig.texts()); },
        """
        m = journey(without_plans(self.data), "plan", steps)
        self.assertEqual(m["notice"], "[]")
        self.assertEqual(m["plan"].count("terminal"), 1, m["plan"])
        self.assertIn("Claude is writing your plan in a terminal window", m["plan"])
        self.assertNotIn("No plan yet", m["plan"])

    def test_a_quiet_plan_offers_to_stop_waiting(self):
        data = without_plans(self.data)
        out, code = helpers.run(data, "coach", today=datetime.date.today().isoformat())
        self.assertEqual(code, 0, out)
        then = time.time() - 20 * 60
        os.utime(os.path.join(data, "request.json"), (then, then))
        # alive but slow: a closed terminal says so within a minute (round 23, test_run_gone)
        with open(os.path.join(data, "request.json"), encoding="utf-8") as f:
            StandIn(self, json.load(f)["request_id"])
        steps = """
        { wait: "Stop waiting for this plan" },
        function () { rig.say("before", rig.texts()); rig.click("Stop waiting for this plan", true); }, 1500,
        function () { rig.say("after", rig.texts()); },
        """
        m = journey(data, "plan", steps)
        self.assertIn("Claude started your plan 20 minutes ago in a terminal window", m["before"])
        self.assertNotIn("Start over", m["before"])
        self.assertNotIn("Stop waiting", m["after"])
        self.assertNotIn("terminal", m["after"])


@unittest.skipUnless(HAS_SHELL, NEEDS)
class HeldFixCancelsTest(unittest.TestCase):
    """Item 4, on the Records line since round 64 (D497): a correction has a Cancel, Esc closes it, and one that reads
    right is kept with no second confirm. Review's Discard and its question are gone: ✗ is one value, and Remove asks
    for the whole document."""

    @classmethod
    def setUpClass(cls):
        cls.data = sample("--review")
        fix = """
        { until: function () { return rig.byName("held-value") !== null; } },
        function () { rig.clickItem(rig.byName("held-value")); }, 600,
        function () {
            rig.say("cancel", rig.byName("fix-cancel") !== null);
            rig.clickItem(rig.byName("fix-cancel"));
        }, 600,
        function () {
            rig.say("cancel_closes", rig.byName("fix-form") === null);
            rig.clickItem(rig.byName("held-value"));
        }, 600,
        function () { rig.byName("fix-value").take(); rig.esc(); }, 600,
        function () {
            rig.say("esc_closes", rig.byName("fix-form") === null);
            rig.say("view_esc", panel.view);
            rig.clickItem(rig.byName("held-value"));
        }, 600,
        function () {
            rig.byName("fix-unit").take();
            rig.key(Qt.Key_A, Qt.ControlModifier);
            rig.type("mmol/L");
            rig.clickItem(rig.byName("fix-confirm"));
        }, 2000,
        function () { rig.say("rows", rig.view().held.rows.length); rig.say("view", panel.view); },
        """
        cls.fix = journey(cls.data, "records", fix)

    def test_a_correction_has_a_cancel_and_esc_closes_it(self):
        self.assertEqual(self.fix["cancel"], "true")
        self.assertEqual(self.fix["cancel_closes"], "true")
        self.assertEqual(self.fix["esc_closes"], "true")
        self.assertEqual(self.fix["view_esc"], "records")

    def test_a_correction_is_kept_with_no_second_confirm(self):
        self.assertEqual(self.fix["rows"], "1")
        self.assertEqual(self.fix["saved_count"], "1")
        self.assertIn("saved_ldl_c", self.fix)
        self.assertEqual(self.fix["view"], "records")


def waits(name):
    """A journey step's text: the named "waits for" line, or none when it is not painted."""
    return f'(rig.byName("{name}") ? rig.byName("{name}").text : "none")'


@unittest.skipUnless(HAS_SHELL, NEEDS)
class DimControlsSayWhyTest(unittest.TestCase):
    """Item 7: every dim control says what it waits for; every gate carries its way forward."""

    @classmethod
    def setUpClass(cls):
        cls.data = sample()
        cls.year = datetime.date.today().year

    def test_next_on_the_birth_year_says_what_it_waits_for(self):
        steps = f"""
        {{ wait: "Enter your height" }},
        function () {{ rig.type("6"); rig.tab(); rig.type("2"); rig.enter(); }}, 800,
        function () {{ rig.enter(); }},
        {{ wait: "Your birth year" }},
        function () {{ rig.say("empty", {waits("year-waits")}); rig.type("1985"); }}, 400,
        function () {{ rig.say("typed", {waits("year-waits")}); }},
        """
        m = journey("-", "", steps)
        self.assertEqual(m["empty"], f"Next waits for a year from 1900 to {self.year}.")
        self.assertEqual(m["typed"], "none")

    def test_save_in_your_details_says_what_it_waits_for(self):
        steps = f"""
        {{ wait: "Your details" }},
        function () {{
            rig.byName("details-year").take();
            rig.key(Qt.Key_A, Qt.ControlModifier);
            rig.type("1850");
        }},
        400,
        function () {{ rig.say("bad", {waits("year-waits")}); }},
        """
        m = journey(self.data, "details", steps)
        self.assertEqual(m["bad"], f"Save waits for a year from 1900 to {self.year}.")

    def test_save_in_your_setup_names_the_picks_it_waits_for(self):
        data = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
        shutil.copytree(self.data, data)
        os.remove(os.path.join(data, "training-profile.json"))
        steps = f"""
        {{ wait: "Make a plan" }},
        function () {{ rig.click("Make a plan", true); }},
        {{ wait: "Your setup" }},
        function () {{ rig.say("blank", {waits("setup-waits")}); rig.click("Home", true); }}, 400,
        function () {{ rig.say("home", {waits("setup-waits")}); }},
        """
        m = journey(data, "plan", steps)
        self.assertEqual(
            m["blank"], "Save waits for: Where you train · Days per week · Minutes per session · Experience"
        )
        self.assertEqual(m["home"], "Save waits for: Days per week · Minutes per session · Experience")

    def test_the_plan_tab_before_a_weigh_in_starts_a_check_in(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        steps = """
        { wait: "Start check-in ›" },
        function () { rig.say("gate", rig.texts()); rig.click("Start check-in ›", true); }, 1200,
        function () { rig.say("view", panel.view); },
        """
        m = journey(home, "plan", steps)
        self.assertIn("Make a plan waits for a weigh-in and a waist measurement.", m["gate"])
        self.assertEqual(m["view"], "checkin")


# where ‹ Back is painted in the window, and how far Definitions has scrolled
WHERE_BACK = """
        function () {
            var b = rig.byText("‹ Back", true);
            rig.say("view", panel.view);
            rig.say("back_y", b ? Math.round(b.mapToItem(rig.win.contentItem, 0, 0).y) : -9999);
            rig.say("scrolled", Math.round(rig.view().contentY));
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class DefinitionsBackStaysTest(unittest.TestCase):
    """Item 6: ‹ Back stays fixed above the list, and Esc does the same as ‹ Back."""

    @classmethod
    def setUpClass(cls):
        cls.data = sample()

    def test_a_metric_low_on_the_list_keeps_back_in_view_and_esc_returns(self):
        steps = (
            """
        { wait: "Labs" },
        function () { rig.click("Vitamin D (25-OH)", true); }, 1200,
        """
            + WHERE_BACK
            + """
        function () { rig.esc(); }, 1000,
        function () { rig.say("after_esc", panel.view); },
        """
        )
        m = journey(self.data, "health", steps)
        self.assertEqual(m["view"], "reference")
        self.assertGreater(int(m["scrolled"]), 200)
        self.assertGreater(int(m["back_y"]), 40)
        self.assertLess(int(m["back_y"]), 200)
        self.assertEqual(m["after_esc"], "health")

    def test_what_vitruvian_reads_keeps_back_in_view(self):
        steps = (
            """
        { wait: "What Vitruvian reads" },
        function () { rig.click("What Vitruvian reads ›", true); }, 1200,
        """
            + WHERE_BACK
            + """
        function () { rig.click("‹ Back", true); }, 1000,
        function () { rig.say("after_back", panel.view); },
        """
        )
        m = journey(self.data, "add", steps)
        self.assertGreater(int(m["back_y"]), 40)
        self.assertLess(int(m["back_y"]), 200)
        self.assertEqual(m["after_back"], "add")


# the notice: its text, whether it rests in the attention color, then a click on it
# what a control did, painted beside it (round 18): its words, its color, and a click on its way on
RESULT = """
        function () {
            var r = rig.byName("RESULT");
            rig.say("notice", panel.notice);
            rig.say("result", rig.plainOf(r.children[0].text) + (r.link !== "" ? " · " + r.link : ""));
            rig.say("attention", String(r.children[0].color) === String(panel.attention));
            if (r.link !== "") rig.clickItem(rig.within(r, "result-link")[0]);
        }, 800,
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class GoodNewsIsNotAWarningTest(unittest.TestCase):
    """Item 10: Saved, Copied and Imported use the normal color; Saved opens its folder. Round 18: each beside
    the button that did it, "Saved · Open folder ›", never in the notice line."""

    @classmethod
    def setUpClass(cls):
        cls.data = sample()
        browser = {"VITRUVIAN_BROWSERS": os.path.join(helpers.FIXTURES, "fake-browser")}
        steps = """
        { wait: "Save PDF" },
        function () { rig.click("Save PDF", true); },
        { until: function () { return panel.result !== null && panel.result.text === "Saved"; } },
        """
        cls.saved = journey(cls.data, "records", steps + RESULT.replace("RESULT", "export-result"), env=browser)
        steps = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.type("199.8"); rig.enter(); }, 800,
        function () { rig.esc(); }, 1500,
        """
        cls.checkin = journey(cls.data, "checkin", steps + RESULT.replace("RESULT", "checkin-result"))

    def test_saved_says_so_beside_its_button(self):
        self.assertEqual(self.saved["result"], "Saved · Open folder ›")
        self.assertEqual(self.saved["notice"], "")

    def test_saved_is_not_in_the_attention_color(self):
        self.assertEqual(self.saved["attention"], "false")

    def test_a_click_opens_the_folder(self):
        self.assertTrue(any(o.startswith("xdg-open ") and o.endswith("/exports") for o in self.saved["opened"]))

    def test_a_saved_check_in_is_good_news(self):
        self.assertEqual(self.checkin["result"], "Your check-in is saved.")
        self.assertEqual(self.checkin["attention"], "false")


def outline(name):
    """A journey step's text: the named control's outline at rest, -1 when it has none (plain text)."""
    return (
        f'(rig.byName("{name}") && rig.byName("{name}").border !== undefined ? rig.byName("{name}").border.width : -1)'
    )


@unittest.skipUnless(HAS_SHELL, NEEDS)
class ActionsLookLikeActionsTest(unittest.TestCase):
    """Item 5: Copy for your agent, Save PDF, Remove and Save plan as PDF share the outlined look at rest."""

    @classmethod
    def setUpClass(cls):
        cls.data = sample()
        steps = f"""
        {{ wait: "Save PDF" }},
        function () {{
            rig.say("copy", {outline("export-copy")});
            rig.say("pdf", {outline("export-pdf")});
            rig.say("remove", {outline("records-remove")});
        }},
        """
        cls.records = journey(cls.data, "records", steps)
        steps = f"""
        {{ wait: "Focus:" }},
        function () {{
            var b = rig.byName("plan-pdf");
            rig.say("plan_pdf", {outline("plan-pdf")});
            // the focus is a line of the setup since round 37 (D352): "Focus:" opens it
            var focus = rig.byText("Focus:", true);
            rig.say("above_focus", b !== null && b.mapToItem(null, 0, 0).y < focus.mapToItem(null, 0, 0).y);
        }},
        """
        cls.plan = journey(cls.data, "plan", steps)

    def test_the_record_actions_are_outlined_at_rest(self):
        for key in ("copy", "pdf", "remove"):
            self.assertGreaterEqual(int(self.records[key]), 1, key)

    def test_save_plan_as_pdf_is_outlined_and_found_at_the_top(self):
        self.assertGreaterEqual(int(self.plan["plan_pdf"]), 1)
        self.assertEqual(self.plan["above_focus"], "true")


@unittest.skipUnless(HAS_SHELL, NEEDS)
class HealthConnectEndToEndTest(unittest.TestCase):
    """D198: a Health Connect.zip picked in Add a document with a real click imports as Apple's export.zip does, and
    its values show on Health. The bench launches no job, so the journey runs the one the engine handed back."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, os.path.join(helpers.REPO, "tools"))
        import health_connect_fixture as hcf

        downloads = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        path = os.path.join(downloads, "Health Connect.zip")
        hcf.main([path, "--today", datetime.date.today().isoformat()])
        home = helpers.new_home()
        helpers.run(home, "details-save", json.dumps({"birth_year": "1990", "height": {"text": "188 cm"}}))
        steps = """
        { wait: "Health Connect.zip" },
        function () {
            var row = null;
            rig.allNamed("add-file").forEach(function (r) {
                rig.each(r, function (it) { if (it.text === "Health Connect.zip") row = r; });
            });
            var add = null;
            rig.each(row, function (it) { if (!add && it.text === "Add" && it.clicked !== undefined) add = it; });
            rig.clickItem(add);
        },
        // a row's Add asks first, as a drop does (round 38, M18)
        { wait: "Import Health Connect.zip?", tries: 100 },
        function () { rig.click("Import", true); },
        { wait: "Importing your Health Connect export", tries: 100 },
        function () {
            var bin = Qt.resolvedUrl("plugin/bin/vitruvian").toString().replace("file://", "");
            var home = Quickshell.env("VITRUVIAN_HOME");
            Quickshell.execDetached([bin, "--data", home, "import-health-connect", Quickshell.env("HC_ZIP")]);
        },
        { wait: "Imported", tries: 300 },
        function () { rig.say("records", rig.texts()); },
        function () { rig.click("Health", true); },
        { wait: "Resting heart rate", tries: 100 },
        function () { rig.say("health", rig.texts()); },
        """
        cls.m = journey(home, "add", steps, env={"VITRUVIAN_DOWNLOADS": downloads, "HC_ZIP": path})

    def test_the_click_starts_the_import_and_records_names_it(self):
        self.assertNotIn("miss", self.m)
        self.assertIn("Imported 172 new values", self.m["records"])
        self.assertIn("Health Connect", self.m["records"])

    def test_health_shows_the_values(self):
        # the sample's own 29 days in the window, worked by hand: 57.48 bpm, 455 min asleep a night, the watch's steps
        for words in (
            "Resting heart rate | 57 bpm",
            "Sleep | 7 h 35 min",
            "Steps | 8,693",
            "Blood pressure | 126/79 mmHg",
            "VO₂ max | 45 mL/kg/min",
        ):
            self.assertIn(words, self.m["health"])

    def test_the_record_holds_them(self):
        self.assertEqual(self.m["saved_count"], "172")


@unittest.skipUnless(HAS_SHELL, NEEDS)
class ImportLinesNameTheirExportTest(unittest.TestCase):
    """An import's line in Records names its export ("Apple Health"), as a document's names its file: an import
    has no proposal, and its name stayed hidden while nothing was being asked."""

    @classmethod
    def setUpClass(cls):
        steps = """
        { wait: "Imports" },
        function () {
            var lines = rig.allNamed("records-line").concat(rig.allNamed("records-source")).map(function (row) {
                var o = [];
                rig.each(row, function (it) {
                    if (typeof it.text === "string" && it.text && rig.shownChain(it)) o.push(it.text);
                });
                return o.join(" · ");
            });
            rig.say("lines", lines.join(" / "));
        },
        """
        cls.records = journey(sample(), "records", steps)

    def test_an_import_line_names_its_export(self):
        imports = [line for line in self.records["lines"].split(" / ") if "import" in line]
        self.assertTrue(imports, self.records["lines"])
        for line in imports:
            self.assertIn("Apple Health", line)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class BodySaysWhichWayTest(unittest.TestCase):
    """Item 8: the Gap column says over or under; a weight under its ideal says the gap is fat against muscle."""

    @classmethod
    def setUpClass(cls):
        steps = """
        { wait: "Fat to lose" },
        function () { rig.say("body", rig.texts()); },
        """
        cls.m = journey(sample(), "body", steps)

    def test_the_gap_column_says_over_and_under(self):
        self.assertRegex(self.m["body"], r"\| \d+\.\d in over \|")
        self.assertRegex(self.m["body"], r"\| \d+\.\d in under \|")
        self.assertNotRegex(self.m["body"], r"\| [+\u2212]\d")

    def test_the_line_under_the_headlines(self):
        self.assertIn("Your weight is under its ideal, so the gap is fat against muscle, not weight.", self.m["body"])


@unittest.skipUnless(HAS_SHELL, NEEDS)
class OldDataSaysSoTest(unittest.TestCase):
    """Item 9: six weeks on, Body says overdue, why the body fat is an estimate, and where the weight is from."""

    @classmethod
    def setUpClass(cls):
        later = (datetime.date.today() + datetime.timedelta(days=45)).isoformat()
        steps = """
        { wait: "Fat to lose" },
        function () { rig.say("body", rig.texts()); },
        """
        cls.m = journey(sample(), "body", steps, env={"VITRUVIAN_TODAY": later})

    def test_a_late_check_in_is_overdue(self):
        # a date in another year carries it ("Nov 17, 2026"): six weeks on can be across New Year
        self.assertRegex(self.m["body"], r"Last check-in \w{3} \d+(?:, \d{4})? · Overdue since \w{3} \d+")
        self.assertNotIn("Due today", self.m["body"])

    def test_the_lapsed_scan_is_named(self):
        self.assertRegex(
            self.m["body"],
            r"both estimated from your waist on \w{3} \d+(?:, \d{4})? and your weight; "
            r"your \w{3} \d+(?:, \d{4})? DEXA scan is over 28 days old",
        )

    def test_the_old_weight_says_from(self):
        self.assertRegex(self.m["body"], r"\| from \w{3} \d+(?:, \d{4})? \|")


# a control's right edge against its view's, in window pixels: a border on the view's own edge is lost
RIGHT_EDGES = """
        function () {
            var v = rig.view();
            var c = rig.byName(CONTROL);
            rig.say("view_right", Math.round(v.mapToItem(null, v.width, 0).x));
            rig.say("control_right", c ? Math.round(c.mapToItem(null, c.width, 0).x) : 99999);
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class NarrowWindowTest(unittest.TestCase):
    """Also: at 760 px no button runs to the view's edge and loses its right border."""

    @classmethod
    def setUpClass(cls):
        cls.data = sample()

    def test_send_to_your_agent_keeps_its_border(self):
        steps = '{ wait: "Or type it" },' + RIGHT_EDGES.replace("CONTROL", '"add-send"')
        m = journey(self.data, "add", steps, width=760)
        self.assertLess(int(m["control_right"]), int(m["view_right"]))

    def test_the_check_ins_last_button_keeps_its_border(self):
        steps = "{ until: function () { return rig.ci() !== null && rig.ci().site !== null; } },"
        m = journey(self.data, "checkin", steps + RIGHT_EDGES.replace("CONTROL", '"checkin-stop"'), width=760)
        self.assertLess(int(m["control_right"]), int(m["view_right"]))


# the page title's size, and the largest bold text below it on the page
TITLE_SIZES = """
        function () {
            var title = rig.byText(TITLE, true);
            var most = 0;
            rig.each(rig.view(), function (it) {
                var bold = it.font !== undefined && it.font.bold && typeof it.text === "string";
                if (it !== title && bold && rig.shownChain(it))
                    most = Math.max(most, it.font.pixelSize);
            });
            rig.say("title", title.font.pixelSize);
            rig.say("sections", most);
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class PageTitlesTest(unittest.TestCase):
    """Also: a page title is never smaller than its own sections."""

    @classmethod
    def setUpClass(cls):
        cls.data = sample()

    def test_your_setup(self):
        steps = '{ wait: "Where you train" },' + TITLE_SIZES.replace("TITLE", '"Your setup"')
        m = journey(self.data, "setup", steps)
        self.assertGreaterEqual(int(m["title"]), int(m["sections"]))

    def test_your_details(self):
        steps = '{ wait: "Birth year" },' + TITLE_SIZES.replace("TITLE", '"Your details"')
        m = journey(self.data, "details", steps)
        self.assertGreaterEqual(int(m["title"]), int(m["sections"]))


@unittest.skipUnless(HAS_SHELL, NEEDS)
class EvenRowsTest(unittest.TestCase):
    """Also: a range's word joiner no longer makes its line 1 px taller, so Labs sits even."""

    @classmethod
    def setUpClass(cls):
        cls.data = sample()

    def test_a_line_with_a_range_is_as_tall_as_any_other(self):
        steps = """
        { wait: "Labs" },
        function () {
            var joined = {}, plain = {};
            rig.each(rig.view(), function (it) {
                if (typeof it.text !== "string" || !it.text || it.font === undefined) return;
                if (it.font.pixelSize !== 12) return;
                if (!rig.shownChain(it) || it.lineCount !== 1) return;
                var into = it.text.indexOf("\u2060") >= 0 ? joined : plain;
                into[it.height] = true;
            });
            rig.say("joined", Object.keys(joined).join(","));
            rig.say("plain", Object.keys(plain).join(","));
        },
        """
        m = journey(self.data, "health", steps)
        self.assertEqual(m["joined"], m["plain"])

    def test_a_chip_with_a_range_is_as_tall_as_its_neighbors(self):
        steps = """
        { wait: "Experience" },
        function () {
            var heights = {};
            rig.each(rig.view(), function (it) {
                var chip = it.selected !== undefined && it.compact !== undefined;
                if (chip && rig.shownChain(it)) heights[it.height] = true;
            });
            rig.say("chips", Object.keys(heights).join(","));
        },
        """
        m = journey(self.data, "setup", steps)
        self.assertEqual(m["chips"], "28")


@unittest.skipUnless(HAS_SHELL, NEEDS)
class AddListHeadingTest(unittest.TestCase):
    """Also: Add a document's file list has a heading naming its folder."""

    def test_the_list_has_a_heading_above_it(self):
        steps = """
        { wait: "Or type it" },
        function () {
            var title = rig.byName("add-list-title");
            var add = rig.byText("Add", true);
            rig.say("title", title ? title.text : "none");
            rig.say("above", title !== null && title.mapToItem(null, 0, 0).y < add.mapToItem(null, 0, 0).y);
        },
        """
        m = journey(sample(), "add", steps)
        self.assertRegex(m["title"], r"^In /.+/downloads$")
        self.assertEqual(m["above"], "true")


@unittest.skipUnless(HAS_SHELL, NEEDS)
class FewerDaysSaidTest(unittest.TestCase):
    """Also: the sample's 3-day plan under a 4-day setup says "3 of your 4 days" before Day 1, in one column (in two it
    sits atop the right one, beside Day 1, round 26; since round 31 the sample has two from 1080 px)."""

    def test_the_days_line_comes_before_the_first_day(self):
        steps = """
        { wait: "Focus" },
        function () { rig.say("plan", rig.texts()); },
        """
        plan = journey(sample(), "plan", steps, width=1000)["plan"]
        self.assertIn("3 of your 4 days", plan)
        self.assertLess(plan.index("3 of your 4 days"), plan.index("Day 1"))


# Copy for Liftosaur, clicked: where the panel's top and Copy link, under the code and the steps at 760 px, sit
# against the view
LIFTOSAUR_OPENED = """
        { until: function () { var b = rig.byName("plan-liftosaur"); return b !== null && rig.shownChain(b); } },
        function () { rig.clickItem(rig.byName("plan-liftosaur")); },
        { until: function () { var p = rig.byName("liftosaur-panel"); return p !== null && rig.shownChain(p); } },
        600,
        function () {
            var s = rig.scroller(), p = rig.byName("liftosaur-panel"), c = rig.byName("liftosaur-copy");
            rig.say("view_top", s.contentY);
            rig.say("view_bottom", s.contentY + s.height);
            rig.say("panel_top", p.mapToItem(s.contentItem, 0, 0).y);
            rig.say("copy_bottom", c.mapToItem(s.contentItem, 0, 0).y + c.height);
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class LiftosaurOpensInViewTest(unittest.TestCase):
    """Round 76: Copy for Liftosaur opens its panel in view at 760 px, under a plan's long header too: its code, steps
    and Copy link whole, or its title at the view's top when they are taller than the view."""

    def assertOpensInView(self, m):
        view_top, view_bottom = float(m["view_top"]), float(m["view_bottom"])
        panel_top, copy_bottom = float(m["panel_top"]), float(m["copy_bottom"])
        self.assertGreaterEqual(panel_top, view_top - 0.5)
        if copy_bottom > view_bottom + 0.5:
            self.assertAlmostEqual(panel_top, view_top, delta=0.5)

    def test_a_plan_too_long_for_a_code(self):
        self.assertOpensInView(journey(sample("--audit"), "plan", LIFTOSAUR_OPENED, width=760))

    def test_a_plan_with_a_code(self):
        self.assertOpensInView(journey(sample("--near"), "plan", LIFTOSAUR_OPENED, width=760))


if __name__ == "__main__":
    unittest.main()
