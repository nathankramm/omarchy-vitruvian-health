"""An agent's text the window shows says dates the app's way (round 72, D551): "Sep 7", "Sep 7, 2025" when not this
year, never 2025-09-07. plan-check refuses an ISO date in any line of a plan and proposal-check one in a document's
notes; a data field keeps its own form."""

import json
import os
import re
import unittest

import helpers
from test_add import LIPIDS, row, start_add, write_proposal
from test_coach import check, ready_home, valid_plan
from test_weekdays import card_plan

ISO = re.compile(r"\d{4}-\d{2}-\d{2}")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def a_brief_day(brief):
    """A day the brief holds: the plan may name it, a date and not a number to trace."""
    return ISO.search(json.dumps(brief["sites"])).group(0)


def said(iso):
    """The day as the window says it in the brief's year, written here, not read from the code under test."""
    year, month, day = (int(p) for p in iso.split("-"))
    return f"{MONTHS[month - 1]} {day}"


class PlanTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, cls.brief = ready_home()
        cls.day = a_brief_day(cls.brief)

    def reasons(self, **over):
        out, code = check(self.home, valid_plan(self.brief, **over))
        return out, code

    def test_an_iso_date_in_the_summary_is_refused(self):
        plan = valid_plan(self.brief)
        out, code = self.reasons(summary=plan["summary"] + f" Your waist on {self.day} is where this starts.")
        self.assertEqual(code, 1, out)
        self.assertIn(f"the date {self.day} in the summary", " ".join(out["reasons"]))

    def test_the_same_day_said_the_window_s_way_passes(self):
        plan = valid_plan(self.brief)
        out, code = self.reasons(summary=plan["summary"] + f" Your waist on {said(self.day)} is where this starts.")
        self.assertEqual(code, 0, out)

    def test_a_habit_and_a_progression_line_are_lines_too(self):
        out, code = self.reasons(habits=["Walk after dinner", f"Pack lunch the night before, as on {self.day}"])
        self.assertEqual(code, 1, out)
        self.assertIn(f"the date {self.day} in a habit", " ".join(out["reasons"]))
        plan = valid_plan(self.brief)
        kind = next(iter(plan["progression"]))
        line = plan["progression"][kind] + f" Start on {self.day}."
        out, code = self.reasons(progression={**plan["progression"], kind: line})
        self.assertEqual(code, 1, out)
        self.assertIn(f"the date {self.day} in progression", " ".join(out["reasons"]))

    def test_the_refusal_says_how_to_write_it(self):
        plan = valid_plan(self.brief)
        out, _ = self.reasons(summary=plan["summary"] + f" Your waist on {self.day} is where this starts.")
        about = [r for r in out.get("reasons", []) if self.day in r]
        self.assertTrue(about, out)
        self.assertIn(f'"{said(self.day)}"', about[0])


class AlreadyAcceptedTest(unittest.TestCase):
    """A plan accepted before round 72 may say a brief's day as 2026-10-07 (D180 let it): it keeps showing, as it was
    accepted, and only its next rewrite says the window's way."""

    def test_it_still_shows(self):
        home, b = ready_home()
        out, code = check(home, valid_plan(b))
        self.assertEqual(code, 0, out)
        folder = os.path.join(home, "plans")
        (name,) = os.listdir(folder)
        path = os.path.join(folder, name)
        with open(path, encoding="utf-8") as f:
            accepted = json.load(f)
        day = a_brief_day(b)
        accepted["summary"] += f" Your waist on {day} is where this starts."
        with open(path, "w", encoding="utf-8") as f:
            json.dump(accepted, f)
        shown = card_plan(home)
        self.assertEqual(shown.get("state"), "active", shown.get("failed"))
        self.assertIsNone(shown.get("failed"))
        self.assertIn(day, json.dumps(shown))


class NotesTest(unittest.TestCase):
    def test_an_iso_date_in_notes_is_refused(self):
        home, rid = start_add()
        write_proposal(home, rid, LIPIDS, notes="Lipid panel from 2026-10-14; homocysteine is kept as written.")
        out, code = helpers.run(home, "proposal-check")
        self.assertEqual(code, 1, out)
        self.assertTrue(any("the date 2026-10-14 in notes" in e for e in out["errors"]), out)

    def test_the_window_s_way_passes(self):
        home, rid = start_add()
        write_proposal(home, rid, LIPIDS, notes="Lipid panel from Oct 14; homocysteine is kept as written.")
        out, code = helpers.run(home, "proposal-check")
        self.assertEqual(code, 0, out)

    def test_a_row_s_date_as_written_keeps_its_form(self):
        home, rid = start_add()
        write_proposal(home, rid, [row(1, "ldl_c", "LDL-CHOLESTEROL", "104", "mg/dL", date="2026-10-14")])
        out, code = helpers.run(home, "proposal-check")
        self.assertEqual(code, 0, out)
        self.assertEqual(out["saved"], 1, out)


class SkillsTest(unittest.TestCase):
    def test_each_skill_an_agent_writes_shown_text_by_says_so(self):
        for parts in (
            ("vitruvian-rules.md",),
            ("vitruvian-intake", "SKILL.md"),
            ("vitruvian-coach", "SKILL.md"),
        ):
            path = os.path.join(helpers.REPO, "agents", "skills", *parts)
            with self.subTest(skill=parts[0]), open(path, encoding="utf-8") as f:
                text = " ".join(f.read().split())
            self.assertIn('"Sep 7, 2025" when it is not this year, never', text)


if __name__ == "__main__":
    unittest.main()
