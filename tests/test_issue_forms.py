"""The issue forms (round 49): every issue starts from a form, and the first thing each form says is that the issue is
public, so no one pastes their own health data; it points to sample data instead. Read as text: the stdlib has no
YAML reader."""

import os
import re
import subprocess
import sys
import tempfile
import unittest

import helpers

FORMS = os.path.join(helpers.REPO, ".github", "ISSUE_TEMPLATE")
WARNING = (
    "**This issue is public.** Anyone can read it, and it stays online. Never paste your health values, an export, a "
    "lab report or other document, anything from your record, or a screenshot of your own data."
)
SAMPLE_LINK = "https://github.com/nathankramm/omarchy-vitruvian-health#sample-data"


def read(name):
    with open(os.path.join(FORMS, name), encoding="utf-8") as f:
        return f.read()


def first_body_item(text):
    """The first item under body: its type and, for markdown, its value's lines."""
    body = text.split("\nbody:\n", 1)[1]
    items = re.split(r"\n  - type: ", "\n" + body)[1:]
    kind, _, rest = items[0].partition("\n")
    value = rest.split("value: |\n", 1)[1] if "value: |" in rest else ""
    return kind.strip(), [line.strip() for line in value.split("\n") if line.strip()]


def labels(text):
    return re.findall(r"^      label: (.+)$", text, re.M)


class IssueFormsTest(unittest.TestCase):
    def test_no_blank_issue(self):
        self.assertRegex(read("config.yml"), r"(?m)^blank_issues_enabled: false$")

    def test_each_form_opens_with_the_warning(self):
        for name in ("bug_report.yml", "feature_request.yml"):
            with self.subTest(name):
                text = read(name)
                self.assertRegex(text, r"(?m)^description: .*Issues are public, so leave out your own data\.$")
                kind, lines = first_body_item(text)
                self.assertEqual(kind, "markdown")
                self.assertEqual(lines[0], WARNING)
                self.assertIn(SAMPLE_LINK, lines[1])

    def test_the_bug_form_asks_what_a_fix_needs(self):
        text = read("bug_report.yml")
        self.assertEqual(
            labels(text),
            ["Omarchy version", "Vitruvian version", "Agent", "What happened", "What you expected", "Steps"],
        )
        self.assertEqual(text.count("required: true"), 6)

    def test_the_link_and_the_version_command_lead_somewhere(self):
        with open(os.path.join(helpers.REPO, "README.md"), encoding="utf-8") as f:
            self.assertRegex(f.read(), r"(?m)^### Sample data$")
        # the form's `grep '"version"' …/manifest.json` finds the version's own line
        with open(os.path.join(helpers.REPO, "manifest.json"), encoding="utf-8") as f:
            self.assertEqual(len([line for line in f if '"version"' in line]), 1)


class SampleDataTest(unittest.TestCase):
    def test_a_sample_holds_an_export_and_documents_to_add(self):
        """Round 51, a stranger's first install: a sample record holds a made-up export and documents to add, the one
        way to try an import without your own. Add lists no folder since round 79 (item 111): they are dropped or
        chosen, from the sample's own downloads/."""
        sample = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
        subprocess.run(
            [sys.executable, "-B", os.path.join(helpers.REPO, "tools", "sample_fixture.py"), sample],
            check=True,
            capture_output=True,
            env={**os.environ, "VITRUVIAN_TODAY": "2026-10-30"},
        )
        names = sorted(os.listdir(os.path.join(sample, "downloads")))
        self.assertEqual(names, ["export.zip", "sample-lab-report.pdf", "sample-visit-summary.pdf"])


if __name__ == "__main__":
    unittest.main()
