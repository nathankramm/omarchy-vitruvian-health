"""A new plan always shows, and nobody waits on a closed terminal (round 23): the owner's morning of 2026-11-11, end to
end through the real window, with a stand-in for the agent (tests/standin_agent.py) the bench starts where a click
would have opened Claude.

The sample is made at 08:05 and the setup changed; Rewrite plan; the stand-in's plan passes at 08:13:45 and shows at
once, with "Your plan is ready" and no "Your setup changed"; Make a plan again starts nothing; the agent, replied to,
rewrites twice more that morning, once stamped in another UTC offset, and each plan shows at once. Another morning
crosses the fall-back change. A terminal closed with no plan back offers its way out, as a button, within a minute."""

import json
import os
import signal
import unittest

import helpers
from test_layout import RULES
from test_sample_stamps import make
from test_seamless import HAS_SHELL, NEEDS, journey

STANDIN = "tests/standin_agent.py"
READY = "Your plan is ready. You can close Claude's window."
HABITS = (
    "Spend the 5-minute warm-up on easy rowing.",
    "Spend the 5-minute warm-up on band pull-aparts.",
    "Spend the 5-minute warm-up on easy rowing and arm circles.",
)


def changed_setup(day, made):
    """The sample made at `made`, then Your setup changed (5 days a week), as the owner's was."""
    import sys

    sys.path.insert(0, os.path.join(helpers.REPO, "tools"))
    import sample_fixture

    data = make(now=made, today=day)
    out, code = helpers.run(data, "profile-save", json.dumps({**sample_fixture.PROFILE, "days_per_week": 5}), today=day)
    assert code == 0, out
    return data


def agent(*argv):
    """Journey steps that start the stand-in on the window's own record once the window has settled: an agent starts
    only once Make a plan's verb has launched it, after it cleared the last plan-check.json. Started as soon as "is
    writing your plan" showed, on a busy machine the verb cleared the stand-in's own check (round 52)."""
    args = ", ".join(json.dumps(a) for a in argv)
    run = f'rig.spawn(["python3", "-I", "-B", rig.repo + "/{STANDIN}", rig.data(), {args}]);'
    settled = "{ until: function () { return rig.settled(); }, quiet: 2 },"
    return f"{settled} function () {{ rig.memo.t0 = Date.now(); {run} }},"


def shown(name, text, tries=150):
    """Waits for `text`, then says how long after the stand-in started it was painted."""
    return f"""
        {{ wait: {json.dumps(text)}, tries: {tries} }},
        function () {{ rig.say("{name}_ms", Date.now() - rig.memo.t0); rig.say("{name}", rig.texts()); }},"""


def stop_standins(data):
    """The stand-ins outlive the bench's window: end any still running on this record."""
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                line = f.read()
        except OSError:
            continue
        if b"standin_agent.py" in line and os.path.basename(data).encode() in line:
            try:
                os.kill(int(pid), signal.SIGTERM)
            except OSError:
                pass


@unittest.skipUnless(HAS_SHELL, NEEDS)
class MorningTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.day = "2026-11-11"
        data = changed_setup(cls.day, f"{cls.day}T08:05:00-06:00")
        steps = (
            """
        { wait: "Your setup changed" },
        function () { rig.say("before", rig.texts()); rig.click("Rewrite plan", false); },
        { until: function () { var g = rig.byName("agent-confirm-go"); return g !== null && rig.shownChain(g); } },
        function () { rig.clickItem(rig.byName("agent-confirm-go")); },
        { wait: "is writing your plan" },"""
            + agent("plan", f"{cls.day}T08:13:45-06:00", HABITS[0])
            + shown("first", HABITS[0])
            + """
        25000,
        function () {
            rig.say("ready_stays", rig.byText("Your plan is ready", false) !== null);
            var x = rig.closeOf("plan-result") || rig.closeOf("plan-result-below");
            if (x === null) { rig.say("miss", "the ready line's ×"); return; }
            rig.clickItem(x);
        },
        { gone: "Your plan is ready", tries: 100 },
        function () { rig.say("ready_closed", rig.byText("Your plan is ready", false) === null); },
        function () { rig.clickItem(rig.byText("Make a plan", true)); }, 1500,
        function () { rig.say("again", rig.texts()); },"""
            + agent("plan", f"{cls.day}T09:20:00-05:00", HABITS[1])
            + shown("second", HABITS[1])
            + agent("plan", f"{cls.day}T08:25:00-06:00", HABITS[2])
            + shown("third", HABITS[2])
        )
        try:
            cls.m = journey(data, "plan", steps, env={"VITRUVIAN_TODAY": cls.day})
        finally:
            stop_standins(data)
        cls.data = data

    def test_before_the_tab_says_the_setup_changed(self):
        self.assertIn("Your setup changed", self.m["before"])

    def test_the_new_plan_shows_at_once_with_one_line(self):
        self.assertNotIn("miss", self.m, self.m.get("miss"))
        self.assertIn(HABITS[0], self.m["first"])
        self.assertIn(READY, self.m["first"])
        self.assertNotIn("Your setup changed", self.m["first"])
        self.assertNotIn("Rewrite plan", self.m["first"])
        # the stand-in's start, its plan-check and the window's next card
        self.assertLess(int(self.m["first_ms"]), 6000)

    def test_the_line_stays_until_its_x(self):
        # round 78 (item 103): no timer takes it down, as round 23's 20 seconds did; its × does
        self.assertEqual(self.m.get("ready_stays"), "true", self.m)
        self.assertEqual(self.m.get("ready_closed"), "true", self.m)

    def test_asking_again_starts_nothing(self):
        self.assertIn("Nothing has changed since your plan was written.", self.m["again"])
        self.assertNotIn("is writing your plan", self.m["again"])

    def test_a_second_and_a_third_plan_that_morning_show_at_once(self):
        self.assertIn(HABITS[1], self.m["second"])
        self.assertLess(int(self.m["second_ms"]), 6000)
        # 08:25 at -06:00 is after 09:20 at -05:00, though it sorts before it as text
        self.assertIn(HABITS[2], self.m["third"])
        self.assertNotIn(HABITS[1], self.m["third"])
        self.assertLess(int(self.m["third_ms"]), 6000)
        names = sorted(os.listdir(os.path.join(self.data, "plans")))
        self.assertEqual(names, ["2026-11-11.json"], "the bench works on a copy")


@unittest.skipUnless(HAS_SHELL, NEEDS)
class FallBackTest(unittest.TestCase):
    def test_across_the_daylight_saving_change(self):
        day = "2026-11-01"
        data = changed_setup(day, f"{day}T00:50:00-05:00")
        steps = (
            """
        { wait: "Your setup changed" },
        function () { rig.click("Rewrite plan", false); },
        { until: function () { var g = rig.byName("agent-confirm-go"); return g !== null && rig.shownChain(g); } },
        function () { rig.clickItem(rig.byName("agent-confirm-go")); },
        { wait: "is writing your plan" },"""
            + agent("plan", f"{day}T01:30:00-05:00", HABITS[0])
            + shown("daylight", HABITS[0])
            # 01:10 standard time is 40 minutes after 01:30 daylight time
            + agent("plan", f"{day}T01:10:00-06:00", HABITS[1])
            + shown("standard", HABITS[1])
        )
        try:
            m = journey(data, "plan", steps, env={"VITRUVIAN_TODAY": day})
        finally:
            stop_standins(data)
        self.assertNotIn("miss", m, m.get("miss"))
        self.assertIn(HABITS[1], m["standard"])
        self.assertNotIn(HABITS[0], m["standard"])


@unittest.skipUnless(HAS_SHELL, NEEDS)
class ClosedLateTest(unittest.TestCase):
    """A terminal closed while nothing else changes still ends the wait: the window checks every 30 seconds while the
    card says something waits, besides the files the job writes (round 37, R27-F13: there are no 2-second checks)."""

    def test_the_way_out_shows_with_no_quick_checks(self):
        day = "2026-11-11"
        data = changed_setup(day, f"{day}T08:05:00-06:00")
        steps = (
            """
        { wait: "Your setup changed" },
        function () { rig.click("Rewrite plan", false); },
        { until: function () { var g = rig.byName("agent-confirm-go"); return g !== null && rig.shownChain(g); } },
        function () { rig.clickItem(rig.byName("agent-confirm-go")); },
        { wait: "is writing your plan" },"""
            + agent("close", "3")
            + """
        { wait: "Stop waiting for this plan", tries: 1300 },
        function () { rig.say("late_ms", Date.now() - rig.memo.t0); },"""
        )
        try:
            m = journey(data, "plan", steps, env={"VITRUVIAN_TODAY": day})
        finally:
            stop_standins(data)
        self.assertNotIn("miss", m, m.get("miss"))
        # the request's minute, then at most one 30-second step
        self.assertLess(int(m["late_ms"]), 100000)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class ClosedTerminalTest(unittest.TestCase):
    def test_the_way_out_is_a_button_within_a_minute(self):
        day = "2026-11-11"
        data = changed_setup(day, f"{day}T08:05:00-06:00")
        steps = (
            """
        { wait: "Your setup changed" },
        function () { rig.click("Rewrite plan", false); },
        { until: function () { var g = rig.byName("agent-confirm-go"); return g !== null && rig.shownChain(g); } },
        function () { rig.clickItem(rig.byName("agent-confirm-go")); },
        { wait: "is writing your plan" },"""
            + agent("close", "3")
            + """
        { wait: "Stop waiting for this plan", tries: 1000 },
        function () { rig.layout("gone"); },
        function () {
            rig.say("gone_ms", Date.now() - rig.memo.t0);
            rig.say("gone", rig.texts());
            var b = rig.byName("stop-waiting");
            rig.say("button", b !== null && b.primary === false && b.border.width === 1);
            rig.say("label", b !== null ? b.text : "");
            rig.clickItem(b);
        }, 1500,
        function () {
            rig.say("after", rig.texts());
            rig.say("make", rig.byText("Make a plan", true).parent.enabled);
        },"""
        )
        try:
            m = journey(data, "plan", steps, env={"VITRUVIAN_TODAY": day})
        finally:
            stop_standins(data)
        self.assertNotIn("miss", m, m.get("miss"))
        self.assertIn("Claude's terminal window closed before your plan came back.", m["gone"])
        self.assertEqual((m["button"], m["label"]), ("true", "Stop waiting for this plan"))
        # a minute from the request, never 15
        self.assertLess(int(m["gone_ms"]), 90000)
        self.assertNotIn("Stop waiting", m["after"])
        self.assertEqual(m["make"], "true")
        # the layout rules of round 18 hold for the new button: its baseline, its place, nothing empty
        for rule in RULES:
            with self.subTest(rule=rule):
                self.assertEqual(m.get(f"layout_gone_{rule}"), "0")


if __name__ == "__main__":
    unittest.main()
