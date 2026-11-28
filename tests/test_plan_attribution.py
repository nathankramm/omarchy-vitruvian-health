"""Round 40, H2: the agent's words and Vitruvian's own lines sat side by side under "From your agent", so a plan's own
"Checked by Vitruvian: every limit is kept." read as Vitruvian's, brighter than Vitruvian's own gray line. Now
everything the agent wrote is under "Written by your agent", and Vitruvian's lines (the doctor lines, the Checked line,
what it didn't check, every limit and hold to read the plan against, the kidney line) sit above it, in the tab's header
over the plan's rule: no word of the agent's is ever painted there (the PDF: tests/test_pdf_attribution.py). On the
maximal sample, whose plan fills every field under limits, a kidney cap and doctor lines. Every record is synthetic."""

import json
import unittest

from test_pdf_attribution import agent_texts, audit_sample, flat, own_texts
from test_seamless import HAS_SHELL, NEEDS, journey

# every text the header (Vitruvian's) and the plan's body paint, each its own list
WALK = """
        { until: function () { return panel !== null && rig.byName("plan-agent-label") !== null; }, tries: 100 },
        1500,
        function () {
            function texts(item, out) {
                if (!item || item.visible === false) return out;
                if (typeof item.text === "string" && item.text !== "") out.push(item.text);
                var kids = item.children || [];
                for (var i = 0; i < kids.length; i++) texts(kids[i], out);
                if (item.contentItem) texts(item.contentItem, out);
                return out;
            }
            rig.say("own", JSON.stringify(texts(rig.byName("plan-vitruvian"), [])));
            rig.say("body", JSON.stringify(texts(rig.byName("plan-body"), [])));
            rig.say("label", rig.byName("plan-agent-label").text);
            rig.say("plan", JSON.stringify(panel.card.plan));
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class TabAttributionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        m = journey(audit_sample(), "plan", WALK, width=1400, env={"VITRUVIAN_TODAY": ""})
        cls.label = m["label"]
        cls.own = " ".join(flat(t) for t in json.loads(m["own"]))
        cls.body = " ".join(flat(t) for t in json.loads(m["body"]))
        cls.plan = json.loads(m["plan"])

    def test_the_agents_label_heads_the_plan(self):
        self.assertEqual(self.label, "Written by your agent")
        self.assertTrue(self.body.startswith("Written by your agent"))

    def test_no_agent_word_in_vitruvians_header(self):
        for text in agent_texts(self.plan):
            with self.subTest(text=text):
                self.assertNotIn(flat(text), self.own)

    def test_vitruvians_lines_are_in_its_header(self):
        for text in own_texts(self.plan):
            with self.subTest(text=text):
                self.assertIn(flat(text), self.own)
                self.assertNotIn(flat(text), self.body)


if __name__ == "__main__":
    unittest.main()
