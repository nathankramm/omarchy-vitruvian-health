"""Ask your agent's change of the training days in the real window (round 70): one prompt under the header on every
tab, "Your agent changed Your setup: 4 days a week, Monday to Thursday." with Undo and Keep as buttons; Undo puts the
days back and says so, Keep takes the line away, and no key answers it. It stays once the plan for the new days passes,
and across closing the window, until the person answers it (round 71). Offscreen, real clicks."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import helpers
from test_plan_shows import agent, stop_standins
from test_seamless import HAS_SHELL, NEEDS, journey, sample

TITLE = "Your agent changed Your setup:"
DETAILS = "4 days a week, Monday to Thursday."
SHOWN = f'{{ wait: "{TITLE}" }},'


def changed(data):
    """A copy of the sample whose Your setup an Ask changed from 3 days a week to Monday to Thursday."""
    out = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
    shutil.copytree(data, out)
    path = os.path.join(out, "training-profile.json")
    with open(path, encoding="utf-8") as f:
        setup = json.load(f)
    setup.update({"days_per_week": 4, "weekdays": ["mon", "tue", "wed", "thu"]})
    with open(path, "w", encoding="utf-8") as f:
        json.dump(setup, f)
    note = {
        "format": 1,
        "request_id": "01ASKSETDAYSWINDOW00000000",
        "at": "2026-12-13T09:00:00-06:00",
        "before": {"days_per_week": 3, "weekdays": []},
        "after": {"days_per_week": 4, "weekdays": ["mon", "tue", "wed", "thu"]},
    }
    with open(os.path.join(out, "setup-change.json"), "w", encoding="utf-8") as f:
        json.dump(note, f)
    return out


def seen(tag):
    return f"""
        function () {{
            var p = rig.byName("setup-change");
            rig.say("{tag}", p !== null && p.visible);
            var go = rig.byName("setup-change-go"), keep = rig.byName("setup-change-cancel");
            var said = function (b) {{ return b !== null && b.visible ? b.text : ""; }};
            rig.say("{tag}_buttons", said(go) + "|" + said(keep));
            rig.say("{tag}_title", p !== null ? (rig.byText("{TITLE}", true) !== null) : false);
            rig.say("{tag}_details", p !== null ? (rig.byText("{DETAILS}", true) !== null) : false);
        }},
"""


TAB = 'function () {{ rig.click("{tab}", true); }}, 800,'


@unittest.skipUnless(HAS_SHELL, NEEDS)
class LineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = changed(sample())

    def test_on_every_tab(self):
        steps = SHOWN + seen("body")
        for tab in ("Health", "Plan", "Records"):
            steps += TAB.format(tab=tab) + seen(tab.lower())
        m = journey(self.data, "body", steps)
        self.assertNotIn("miss", m)
        for tab in ("body", "health", "plan", "records"):
            with self.subTest(tab=tab):
                self.assertEqual(m[tab], "true", m)
                self.assertEqual(m[f"{tab}_buttons"], "Undo|Keep", m)
                self.assertEqual((m[f"{tab}_title"], m[f"{tab}_details"]), ("true", "true"), m)

    def test_undo_says_the_days_are_back(self):
        steps = (
            SHOWN
            + 'function () { rig.clickItem(rig.byName("setup-change-go")); },'
            + '{ wait: "Your setup is back to 3 days a week." },'
            + '{ gone: "'
            + TITLE
            + '" },'
            + seen("after")
        )
        m = journey(changed(sample()), "plan", steps)
        self.assertNotIn("miss", m)
        self.assertEqual(m["after"], "false", m)

    def test_keep_takes_it_away(self):
        keep = 'function () { rig.clickItem(rig.byName("setup-change-cancel")); },'
        steps = SHOWN + keep + '{ gone: "' + TITLE + '" },'
        m = journey(changed(sample()), "plan", steps + seen("after"))
        self.assertNotIn("miss", m)
        self.assertEqual(m["after"], "false", m)

    def test_undo_ends_nothing_has_changed(self):
        """The plan's "Nothing has changed since your plan was written." holds only until Your setup changes: an Undo
        takes it away, its question with it since round 77, and the Plan tab says the setup changed (the round's own
        shots)."""
        current = "Nothing has changed since your plan was written."
        steps = (
            SHOWN
            + 'function () { rig.clickItem(rig.byName("plan-make")); },'
            + '{ wait: "'
            + current
            + '" },'
            + 'function () { rig.clickItem(rig.byName("setup-change-go")); },'
            + '{ wait: "Your setup is back to 3 days a week." },'
            + "1500,"
            + 'function () { var r = rig.byText("'
            + current
            + '", true); rig.say("current", r !== null && rig.shownChain(r)); },'
            + 'function () { rig.say("changed", rig.byText("Your setup changed", true) !== null); },'
        )
        try:
            data = sample("--days")
        except subprocess.CalledProcessError as e:
            self.fail(f"no Monday-to-Thursday sample: {e.stdout!r}")
        m = journey(data, "plan", steps)
        self.assertNotIn("miss", m)
        self.assertEqual((m["current"], m["changed"]), ("false", "true"), m)

    def test_no_key_answers_it(self):
        steps = SHOWN + "function () { rig.enter(); }, 600, function () { rig.esc(); }, 600," + seen("after")
        m = journey(changed(sample()), "body", steps)
        self.assertNotIn("miss", m)
        self.assertEqual(m["after"], "true", m)


OPENED = "Claude is open in a terminal with your record. Ask it anything there."
MISSED = "Do the days in order. If you miss one, do it at your next chance and keep going."
UNDONE = "Your setup is back to 3 days a week. Your plan still has 4 days."


def three_days_planned():
    """The owner's case (round 71, item 64): the sample on 3 days a week, no days named, its plan written for them."""
    sys.path.insert(0, os.path.join(helpers.REPO, "tools"))
    import sample_fixture

    data = sample()
    out, code = helpers.run(data, "profile-save", json.dumps({**sample_fixture.PROFILE, "days_per_week": 3}))
    assert code == 0, out
    helpers.run(data, "plan-brief")
    with open(os.path.join(data, "plan-brief.json"), encoding="utf-8") as f:
        brief = json.load(f)
    plan = sample_fixture.missed_day(brief, sample_fixture.plan_body(brief))
    plan["accounted"] = sample_fixture.accounted_rows(brief, plan)
    with open(os.path.join(data, "plan.json"), "w", encoding="utf-8") as f:
        json.dump(plan, f)
    out, code = helpers.run(data, "plan-check", check=False)
    assert code == 0, out
    return data


# Ask your agent asked and opened; its stand-in changes the days to 4 and writes the plan for them, which passes
ASKED_AND_PLANNED = (
    """
        { wait: "Ask your agent" },
        function () { rig.click("Ask your agent", true); },
        { until: function () { var c = rig.byName("agent-confirm"); return c !== null && rig.shownChain(c); } },
        function () { rig.clickItem(rig.byName("agent-confirm-go")); },
        { wait: "OPENED" },""".replace("OPENED", OPENED)
    + agent("ask-days", "4")
    + f"""
        {{ wait: "{TITLE}" }},
        {{ wait: "{MISSED}" }},
        2000,
        function () {{ rig.say("plan_days", rig.byText("Day 4", false) !== null); }},
"""
)


# a click on the link of the line under the header, never the Plan tab's own Rewrite plan
REWRITE = """
        function () {
            var hit = null;
            rig.each(rig.byName("notice"), function (it) {
                if (!hit && it.text === "Rewrite plan ›" && it.clicked !== undefined) hit = it;
            });
            if (hit === null) rig.say("miss", "no Rewrite plan on the line"); else rig.clickItem(hit);
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class AfterThePlanTest(unittest.TestCase):
    """The owner's Ask session (round 71, item 64): the plan for the new days passed and the line went with it, before
    they saw it."""

    def journey(self, steps):
        data = three_days_planned()
        try:
            return journey(data, "plan", ASKED_AND_PLANNED + steps)
        finally:
            stop_standins(data)

    def test_it_stays_past_the_plan_and_a_closed_window_then_undo(self):
        steps = (
            seen("planned")
            + 'function () { rig.click("Body", true); }, 800,'
            + seen("body")
            + "function () { rig.hide(); }, 1500, function () { rig.show(); },"
            + SHOWN
            + seen("reopened")
            + 'function () { rig.clickItem(rig.byName("setup-change-go")); },'
            + f'{{ wait: "{UNDONE}" }},'
            + '{ gone: "'
            + TITLE
            + '" },'
            + seen("undone")
            + 'function () { rig.say("rewrite_link", rig.byName("notice").link); },'
            + REWRITE
            + '{ until: function () { var c = rig.byName("agent-confirm"); return c !== null && rig.shownChain(c); } },'
            + 'function () { rig.say("asks", panel.agentConfirm !== null ? panel.agentConfirm.job : ""); },'
            + 'function () { rig.say("tab", rig.byText("Your setup changed", false) !== null); },'
        )
        m = self.journey(steps)
        self.assertNotIn("miss", m)
        self.assertEqual(m["plan_days"], "true", m)
        for tag in ("planned", "body", "reopened"):
            with self.subTest(tag=tag):
                self.assertEqual(m[tag], "true", m)
                self.assertEqual(m[f"{tag}_buttons"], "Undo|Keep", m)
        self.assertEqual(m["undone"], "false", m)
        self.assertEqual((m["rewrite_link"], m["tab"]), ("Rewrite plan ›", "true"), m)
        # its link is Make a plan's on the Plan tab, which asks first as ever
        self.assertEqual(m["asks"], "coach", m)

    def test_keep_ends_it_and_keeps_the_plan(self):
        keep = 'function () { rig.clickItem(rig.byName("setup-change-cancel")); },'
        steps = (
            seen("planned")
            + keep
            + '{ gone: "'
            + TITLE
            + '" },'
            + seen("kept")
            + 'function () { rig.say("still", rig.byText("Day 4", false) !== null); },'
            + 'function () { rig.say("changed", rig.byText("Your setup changed", false) !== null); },'
        )
        m = self.journey(steps)
        self.assertNotIn("miss", m)
        self.assertEqual((m["planned"], m["kept"]), ("true", "false"), m)
        self.assertEqual((m["still"], m["changed"]), ("true", "false"), m)


if __name__ == "__main__":
    unittest.main()
