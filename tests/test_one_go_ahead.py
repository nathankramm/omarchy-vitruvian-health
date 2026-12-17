"""Onboarding's agent step has one go-ahead (round 72, D553): it showed Test it filled and Next with the accent ring,
two buttons that both read as the way on. Before the agent is tested Test it is the go-ahead and Next is plain, with
the keyboard on neither (Enter there must not start an agent, round 35 G-7); once it passed, Next is filled and has the
keyboard, and "Tested ✓" is plain; with no agent set, Choose an agent is."""

import json
import os
import tempfile
import unittest

from standin_launcher import Launcher
from test_seamless import HAS_SHELL, NEEDS, journey, sample

# each button by its name, or on a tree from before the names by its label: the test reads the same buttons on both
BUTTONS = (
    ("onboarding-test-agent", ["Test it", "Testing\u2026", "Testing Claude\u2026", "Tested \u2713"]),
    ("onboarding-choose-agent", ["Choose an agent"]),
    ("onboarding-agent-next", ["Next"]),
)
SAY = """
        function () {
            var shown = [];
            NAMES.forEach(function (pair) {
                var b = rig.byName(pair[0]) || rig.find(function (it) {
                    return it.primary !== undefined && pair[1].indexOf(it.text) >= 0 && rig.shownChain(it);
                });
                if (b === null || !b.visible) return;
                var marked = b.primary || b.activeFocus || b.selected;
                shown.push(pair[0] + "=" + (marked ? "go" : "plain") + (b.activeFocus ? "+keys" : ""));
            });
            rig.say("KEY", shown.join(" "));
        },
""".replace("NAMES", json.dumps(BUTTONS))


def said(key):
    return SAY.replace("KEY", key)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class AgentStepTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # the stand-in agent's answer, written as the test's prompt asks, into the window's own copy of the folder
        answer = """rig.run(["bash", "-c", "printf '%s' '{\\"ok\\": true}' > " + rig.data() + "/agent-test.json"]);"""
        steps = (
            """
        2000,
        function () { panel.onboardingStep = "agent"; }, 1500,
"""
            + said("before")
            + """
        function () { rig.click("Test it", true); }, 1500,
        function () { ANSWER }, 6000,
""".replace("ANSWER", answer)
            + said("after")
        )
        cls.m = journey(sample(), "onboarding", steps)

    def test_before_the_test_only_test_it_is_the_go_ahead(self):
        self.assertEqual(
            self.m["before"],
            "onboarding-test-agent=go onboarding-choose-agent=plain onboarding-agent-next=plain",
            self.m,
        )

    def test_once_it_passed_only_next_is_and_it_has_the_keys(self):
        self.assertEqual(
            self.m["after"],
            "onboarding-test-agent=plain onboarding-choose-agent=plain onboarding-agent-next=go+keys",
            self.m,
        )


@unittest.skipUnless(HAS_SHELL, NEEDS)
class NoAgentTest(unittest.TestCase):
    def test_with_no_agent_choose_an_agent_is_the_go_ahead(self):
        none = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "agent")
        steps = """
        2000,
        function () { panel.onboardingStep = "agent"; }, 1500,
""" + said("none")
        m = journey(sample(), "onboarding", steps, env={"VITRUVIAN_AGENT_FILE": none})
        self.assertEqual(m["none"], "onboarding-choose-agent=go onboarding-agent-next=plain", m)


TEST_IT = """
        2000,
        function () { panel.onboardingStep = "agent"; }, 1500,
        function () { rig.clickItem(rig.byName("onboarding-test-agent")); },
        { until: function () { return rig.byName("onboarding-test-agent").text !== "Test it"; } },
        function () { rig.say("testing", rig.byName("onboarding-test-agent").text); rig.run(["/bin/sh", "-c", %s]); },
        { until: function () { return panel.card.onboarding.agent_line.indexOf("Yours is Codex,") === 0; } }, 300,
        function () { rig.say("later", rig.byName("onboarding-test-agent").text); },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class WaitingTest(unittest.TestCase):
    def test_test_it_names_the_agent_it_opened(self):
        """The button while it waits: the agent the click opened, then too once another is the default."""
        launcher = Launcher()
        change = json.dumps(f"echo codex >'{launcher.dir}/default'")
        m = journey(sample(), "onboarding", TEST_IT % change, env=launcher.env())
        self.assertNotIn("miss", m)
        self.assertEqual((m["testing"], m["later"]), ("Testing Claude\u2026", "Testing Claude\u2026"), m)


if __name__ == "__main__":
    unittest.main()
