"""plan-brief.json in one read (round 72, item 66), as the ask brief is (round 71): under 50 KB, 2,000 lines and 25,000
words for any agent Vitruvian opens. Written a key a line, each row of a list on its own line; over the ceiling, the
oldest earlier values of each lab and fitness test go first, never a latest value, and the brief says what it left out
and the read-only command that prints it. A plan written from a brief that left values out passes plan-check."""

import json
import os
import subprocess
import sys
import unittest

import helpers

CEILING = {"bytes": 50 * 1024, "lines": 2000, "words": 25_000}
PEOPLE = (
    (),
    ("--review",),
    ("--estimate",),
    ("--overflow",),
    ("--cut",),
    ("--near",),
    ("--days",),
    ("--audit",),
    ("--audit", "--years"),
)
TOOLS = os.path.join(helpers.REPO, "tools")


def size(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    return {"bytes": len(text.encode("utf-8")), "lines": text.count("\n"), "words": len(text.split())}


def sample(flags, folder="sample"):
    """A synthetic person from tools/sample_fixture.py with a plan accepted, and the brief its next plan is written
    from."""
    home = os.path.join(helpers.new_home(), folder)
    done = subprocess.run(
        [sys.executable, "-B", os.path.join(TOOLS, "sample_fixture.py"), home, *flags, "--today", "2026-10-30"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr[-800:]
    out, code = helpers.run(home, "plan-brief", check=False)
    assert code == 0, out
    return home


def brief_of(home):
    with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
        return json.load(f)


def plan_for(brief, flags):
    """The plan the sample tool writes for this person, now from the brief on file."""
    sys.path.insert(0, TOOLS)
    import audit_fixture
    import sample_fixture as tool

    if "--audit" in flags:
        return tool.missed_day(brief, audit_fixture.plan_body(brief, tool.accounted_rows, tool.calorie_figure))
    if "--overflow" in flags:
        return tool.overflow_plan(brief)
    return tool.sample_plan(brief, "--days" in flags)


def dates(values):
    """The days ask-values printed, from its columns."""
    at = (values.get("columns") or []).index("date")
    return [row[at] for row in values.get("values") or []]


def checked(home, plan):
    with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
        json.dump(plan, f)
    return helpers.run(home, "plan-check", check=False)[0]


class CeilingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.homes = {" ".join(flags) or "plain": (flags, sample(flags)) for flags in PEOPLE}

    def test_every_sample_person_fits_one_read(self):
        for who, (_, home) in self.homes.items():
            got = size(os.path.join(home, "plan-brief.json"))
            for k, most in CEILING.items():
                with self.subTest(who=who, measure=k):
                    self.assertLessEqual(got[k], most, got)

    def test_a_plan_from_each_brief_passes_plan_check(self):
        for who, (flags, home) in self.homes.items():
            with self.subTest(who=who):
                out = checked(home, plan_for(brief_of(home), flags))
                self.assertTrue(out.get("ok"), out.get("reasons"))

    def test_a_brief_that_fits_leaves_nothing_out(self):
        for who in ("plain", "--audit"):
            with self.subTest(who=who):
                self.assertNotIn("left_out", brief_of(self.homes[who][1]))

    def test_each_row_of_a_list_is_one_line(self):
        """The catalog and the labs: a row a line, so the lines stay far under Pi's 2,000."""
        with open(os.path.join(self.homes["--audit"][1], "plan-brief.json"), encoding="utf-8") as f:
            lines = {line.strip().rstrip(",") for line in f}
        brief = brief_of(self.homes["--audit"][1])
        for row in brief["exercises"] + brief["labs"]:
            with self.subTest(row=row["id"]):
                self.assertIn(json.dumps(row, ensure_ascii=False, separators=(", ", ": ")), lines)


class LeftOutTest(unittest.TestCase):
    """Three years of every kind of value: its brief leaves the oldest earlier values out, and says so."""

    @classmethod
    def setUpClass(cls):
        cls.home = sample(("--audit", "--years"), folder="brief-4321")
        cls.brief = brief_of(cls.home)

    def full_history(self):
        """Each row's earlier values as the record holds them, newest first: what the brief had before the ceiling."""
        out = {}
        for part in ("labs", "fitness"):
            for row in self.brief[part]:
                values, _ = helpers.run(self.home, "ask-values", row["id"], "--from", "2020-01-01", "--to", row["date"])
                days = sorted(set(dates(values)), reverse=True)
                out[row["id"]] = [d for d in days if d < row["date"]][:3]
        return out

    def since(self):
        said = " ".join(self.brief.get("left_out") or [])
        found = [w for w in said.split() if len(w) == 10 and w[4] == "-" and w[7] == "-"]
        self.assertTrue(found, said)
        return found[0]

    def test_it_says_what_it_left_out_and_how_to_read_it(self):
        said = " ".join(self.brief.get("left_out") or [])
        self.assertIn(f"To fit one read, the values before {self.since()} are left out", said)
        self.assertIn("ask-values METRIC --from YYYY-MM-DD --to YYYY-MM-DD", said)
        self.assertIn(f"--data {self.home} ", said)

    def test_only_the_oldest_go_and_the_fewest(self):
        since = self.since()
        full = self.full_history()
        kept_any = False
        for part in ("labs", "fitness"):
            for row in self.brief[part]:
                kept = [h["date"] for h in row["history"]]
                with self.subTest(row=row["id"]):
                    self.assertEqual(kept, [d for d in full[row["id"]] if d >= since])
                    self.assertTrue(all(d >= since for d in kept))
                kept_any = kept_any or bool(kept)
        self.assertTrue(kept_any, "every earlier value left out: more than the ceiling needed")

    def test_every_latest_value_stays(self):
        for part in ("labs", "fitness"):
            for row in self.brief[part]:
                with self.subTest(row=row["id"]):
                    self.assertTrue(row["date"])
                    self.assertTrue(row.get("as_written") or row.get("latest"))

    def test_its_command_prints_what_it_left_out(self):
        since = self.since()
        lab = self.brief["labs"][0]["id"]
        values, code = helpers.run(self.home, "ask-values", lab, "--from", "2020-01-01", "--to", since)
        self.assertEqual(code, 0, values)
        self.assertTrue([d for d in dates(values) if d < since])

    def test_a_number_only_its_words_hold_is_never_a_plan_s(self):
        """`left_out` names this folder: its digits are no number a plan may quote."""
        plan = plan_for(self.brief, ("--audit", "--years"))
        plan["habits"] = [*plan["habits"][:-1], "Do 4321 squats on rest days.", plan["habits"][-1]]
        out = checked(self.home, plan)
        self.assertFalse(out.get("ok"))
        self.assertTrue(any("4321" in r for r in out.get("reasons") or []), out.get("reasons"))


class SkillTest(unittest.TestCase):
    def test_the_coach_skill_says_left_out_needs_no_read(self):
        path = os.path.join(helpers.REPO, "agents", "skills", "vitruvian-coach", "SKILL.md")
        with open(path, encoding="utf-8") as f:
            text = " ".join(f.read().split())
        self.assertIn("`left_out`, only when the brief had to leave older values out of `history`", text)
        self.assertIn("A plan needs none of them", text)


if __name__ == "__main__":
    unittest.main()
