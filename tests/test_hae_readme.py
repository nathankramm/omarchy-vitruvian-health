"""Round 77, item 6: the README says what Health Auto Export is, that exporting needs its Basic tier after the first
seven days (its own pricing page), the exact settings in the app's words (its Manual Export page), that Vitruvian
reads only what it reads from Apple Health's export, and that the full export still works. No link to the app at all,
so no affiliate link either."""

import re
import unittest

import helpers


def readme():
    with open(f"{helpers.REPO}/README.md", encoding="utf-8") as f:
        return f.read()


def section(text, heading):
    """The section under the heading, "" with none: a README without it fails each assertion rather than raising."""
    start = text.find(f"### {heading}\n")
    if start < 0:
        return ""
    end = text.find("\n### ", start + 1)
    return text[start : end if end >= 0 else len(text)]


def flat(text):
    return " ".join(text.split())


class SectionTest(unittest.TestCase):
    def setUp(self):
        self.text = flat(section(readme(), "Health Auto Export"))

    def test_what_it_is_and_what_it_costs(self):
        self.assertIn("Health Auto Export is a separate iPhone app, by HealthyApps", self.text)
        self.assertIn("Exporting needs its Basic tier, a one-time purchase ($2.99 in the US App Store)", self.text)
        self.assertIn("once its first seven days are over", self.text)

    def test_the_settings_in_the_apps_words(self):
        for words in (
            "**Export** › **Manual Export**, then **Advanced**",
            "**Export Format**: JSON. **Export Version**: Version 2. Turn **Summarize Data** off.",
            "**Select Health Metrics**: Resting Heart Rate, Heart Rate Variability (SDNN), Step Count, Sleep Analysis, "
            "Blood Pressure, Weight & Body Mass, Waist Circumference, Height and VO2 Max.",
            "Pick a **Date Range**, then **Export**.",
        ):
            self.assertIn(words, self.text)

    def test_only_what_apple_healths_export_brings(self):
        self.assertIn("Vitruvian reads from it only what it reads from Apple Health's own export", self.text)
        self.assertIn("is passed over unread; of a workout, only its field names are read", self.text)
        self.assertIn("None of it is kept.", self.text)
        self.assertIn(
            "so is a Version 1 file with workouts in it; without workouts the two versions are the same", self.text
        )
        self.assertIn("The full Apple Health export works as before.", self.text)

    def test_no_link(self):
        self.assertIsNone(re.search(r"https?://|www\.", self.text))


class ElsewhereTest(unittest.TestCase):
    def test_what_it_does_and_what_leaves(self):
        text = flat(readme())
        self.assertIn("Your Apple Health, Health Auto Export, Health Connect and WHOOP exports, your lab reports", text)
        leaves = flat(section(readme(), "What leaves your computer"))
        self.assertIn(
            "Your Apple Health export (`export.zip`), Health Auto Export file (JSON), Health Connect export "
            "(`Health Connect.zip`) or WHOOP export never goes to your agent; Vitruvian reads it itself.",
            leaves,
        )
        self.assertIn("as is a Health Auto Export file you save to iCloud Drive or another cloud service.", leaves)

    def test_add_a_document(self):
        text = flat(section(readme(), "How Add a document works"))
        self.assertIn("Add an Apple Health, Health Auto Export, Health Connect or WHOOP export", text)
        self.assertIn("Apple Health, Health Auto Export, Health Connect and WHOOP exports, PDFs", text)


if __name__ == "__main__":
    unittest.main()
