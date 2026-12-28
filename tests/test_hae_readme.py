"""Round 77, item 6: the README says what Health Auto Export is, that exporting needs its Basic tier after the first
seven days (its own pricing page), the exact settings in the app's words (its Manual Export page), that Vitruvian
reads only what it reads from Apple Health's export, and that the full export still works. No link to the app at all,
so no affiliate link either. Round 78: Summary, Quick Export's default, recommended; Detailed only through Advanced."""

import re
import unittest

import helpers
from vitruvian import health_auto_export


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

    def test_the_license_its_maker_gave_is_said_beside_the_price(self):
        """Round 80i, item 155: in the paragraph that names the price, one sentence, and no thanks in it."""
        first = self.text.split(" 1. In Health Auto Export:", 1)[0]
        self.assertIn(
            "Vitruvian needs nothing from Premium. HealthyApps gave Vitruvian's developer a free license for testing "
            "the import; Vitruvian has no other tie to HealthyApps and gets nothing from a purchase.",
            first,
        )

    def test_the_settings_in_the_apps_words(self):
        """Round 78 (items 101, 105a): Quick Export as it opens, Summary, is the way; Detailed only through Advanced."""
        for words in (
            "**Export** › **Manual Export**. Quick Export, as it opens, is the one to use: JSON, Version 2, "
            "**Summary**.",
            "Summary, the default, is the one we recommend",
            "You need it only for several blood pressure readings a day, and then only through **Advanced**: **Export "
            "Format**: JSON. **Export Version**: Version 2. Turn **Summarize Data** off.",
            "pick a **Date Range**, then **Export**.",
        ):
            self.assertIn(words, self.text)

    def test_detailed_from_quick_export_leaves_out_sleep_for_now(self):
        """Item 107: the owner's week of Detailed was 123 MB, with no sleep in it. Round 80i, item 155: a bug, its maker
        says, that an update will fix; the README and the export's own steps say so, and use Summary for sleep."""
        self.assertIn(
            "Quick Export's Detailed currently leaves out sleep, a bug HealthyApps has confirmed and plans to fix, "
            "so Summary is the one to use for sleep. Detailed can also be very large:",
            self.text,
        )
        self.assertIn(
            "Quick Export's Detailed can be too big to read, and it currently leaves out sleep, a bug HealthyApps has "
            "confirmed and plans to fix: use Summary for sleep.",
            " ".join(health_auto_export.STEPS),
        )
        self.assertNotIn("Detailed leaves out sleep", flat(readme()) + " ".join(health_auto_export.STEPS))
        self.assertIn(
            '"This file is too big to read. In Health Auto Export, choose Summary (the default) and export again."',
            self.text,
        )

    def test_a_summary_is_read_as_each_days_figure_and_said_so(self):
        """Item 105: no claim that a Summary matches Apple's own export; where a day can differ, said."""
        self.assertIn("blood pressure the day's average, which Definitions says", self.text)
        self.assertIn("on the day the night ended, as Apple Health's own nights are", self.text)
        self.assertIn("A day can differ a little from Apple Health's own export, which keeps every reading", self.text)
        self.assertNotIn("identical", flat(readme()))

    def test_only_what_apple_healths_export_brings(self):
        self.assertIn(
            "Vitruvian reads from either file only the values it reads from Apple Health's own export", self.text
        )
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

    def test_add_a_document_drop_and_choose(self):
        """Round 78, item 106: the drop area, Omarchy's picker and what it can't do, one question. Round 79, item 111:
        no folder listed, and no export's steps name a list."""
        text = flat(section(readme(), "How Add a document works"))
        self.assertIn("Add a document opens on a place to drop files, with **Choose files…** inside it.", text)
        self.assertIn("opens Omarchy's own file picker", text)
        self.assertIn("so it may not open on your Downloads folder", text)
        self.assertIn("nothing happens before **Add**", text)
        self.assertIn(
            "Add a document lists no folder and never looks through your Downloads: what you drop or choose is all it "
            "sees.",
            text,
        )
        self.assertNotIn("Recent in", readme())
        self.assertNotIn("Show all files", readme())
        self.assertNotIn("from the list in", readme())

    def test_a_devices_own_name_is_never_said(self):
        """Round 79, item 112: a device is said by its kind."""
        leaves = flat(section(readme(), "What leaves your computer"))
        self.assertIn("A device's own name often carries yours (\"Jane's iPhone\"). Vitruvian never keeps,", leaves)
        self.assertIn(
            '"On days WHOOP and your Apple Watch both report resting heart rate, WHOOP\'s reading is used."',
            flat(section(readme(), "Health Connect export")),
        )

    def test_the_daily_definitions_say_a_summarys_blood_pressure(self):
        self.assertIn(
            "A blood pressure from Health Auto Export's Summary, its default, is the day's average of that day's "
            "readings, kept as one reading that day.",
            flat(section(readme(), "Daily")),
        )


if __name__ == "__main__":
    unittest.main()
