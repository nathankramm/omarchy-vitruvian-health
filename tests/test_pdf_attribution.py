"""Round 40, H2, on the plan PDF: Vitruvian's own lines (the doctor lines, the Checked line, what it didn't check,
every limit and hold to read the plan against, the kidney line) open the page under "From Vitruvian", and everything the
agent wrote follows under "Written by your agent": no word of the agent's is in Vitruvian's block or above its label. On
the maximal sample, whose plan fills every field under limits, a kidney cap and doctor lines. Every record is
synthetic."""

import datetime
import html
import os
import re
import subprocess
import sys
import tempfile
import unittest

import helpers
from vitruvian import plan_export

TOOL = os.path.join(helpers.REPO, "tools", "sample_fixture.py")


def audit_sample():
    out = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "audit")
    subprocess.run([sys.executable, "-B", TOOL, out, "--audit"], check=True, capture_output=True)
    return out


def flat(text):
    """What a reader reads: no tags, no word joiners or non-breaking spaces, single spaces."""
    text = html.unescape(re.sub(r"<[^>]+>", " ", text)).replace("⁠", "").replace(" ", " ")
    return re.sub(r"\s+", " ", text).strip()


def agent_texts(plan):
    """Every line the agent wrote that the tab paints, long enough to be told apart."""
    out = [plan["summary"], plan["suggestion"], *plan["habits"], *plan["food_lines"]]
    out += [row["text"] for row in plan["progression_rows"]]
    for s in plan["sessions"]:
        out += [s["title"]]
        for ex in s["exercises"]:
            out += [ex["name"], ex["workaround"], ex["bad_weather"]]
    return [t for t in out if len(t) >= 12]


def own_texts(plan):
    """Vitruvian's own lines on the plan."""
    out = [plan["checked"], plan["not_checked"], plan["read_yourself"], plan["protein_note"], *plan["health_notes"]]
    return [t for t in out if t]


class PdfAttributionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = audit_sample()
        card, code = helpers.run(cls.data, "card", env={"VITRUVIAN_HOME": cls.data, "VITRUVIAN_TODAY": ""})
        assert code == 0, card
        cls.plan = card["plan"]
        minutes = [None] * len(cls.plan["sessions"])
        page = plan_export.page(plan_export.document(cls.plan, minutes, datetime.date.today(), "Linux"))
        body = page.split("<body>", 1)[1]
        cls.own = flat(re.search(r'<section class="block vitruvian">(.*?)</section>', body, re.S).group(1))
        head, cls.agent = body.split('<p class="agent">', 1)
        cls.above = flat(head)
        cls.agent = flat(cls.agent)

    def test_the_sample_has_every_kind_of_line(self):
        self.assertTrue(self.plan["read_yourself"] and self.plan["protein_note"] and self.plan["health_notes"])
        self.assertGreater(len(agent_texts(self.plan)), 20)

    def test_no_agent_word_above_its_label(self):
        for text in agent_texts(self.plan):
            with self.subTest(text=text):
                self.assertNotIn(flat(text), self.above)
                self.assertNotIn(flat(text), self.own)

    def test_vitruvians_lines_are_its_own_block(self):
        for text in own_texts(self.plan):
            with self.subTest(text=text):
                self.assertIn(flat(text), self.own)
                self.assertNotIn(flat(text), self.agent)
        self.assertTrue(self.own.startswith(plan_export.OWN_TITLE))
        self.assertTrue(self.agent.startswith(plan_export.AGENT_TITLE))


if __name__ == "__main__":
    unittest.main()
