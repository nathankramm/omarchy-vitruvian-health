"""Ask your agent's read-only verbs (D526): a metric's values, weekly averages and change between two dates, from the
record, in the person's units, written nowhere."""

import os
import unittest

import helpers
from scenarios import d
from test_ask_brief import person


def ask(home, *args, env=None):
    out, code = helpers.run(home, *args, env=env, check=False)
    return out, code


def files(home):
    """Every file under home and when it last changed."""
    out = {}
    for root, _dirs, names in os.walk(home):
        for name in names:
            path = os.path.join(root, name)
            out[path] = os.stat(path).st_mtime_ns
    return out


SLEEP = [
    helpers.entry("sleep_total", 450.4, d(9), "apple_health", unit="min", key="sleep|9"),
    helpers.entry("sleep_total", 400.6, d(2), "apple_health", unit="min", key="sleep|2"),
]
STEPS = [
    helpers.entry("steps", 9400, d(9), "apple_health", unit="count", key="steps|9"),
    helpers.entry("steps", 11250, d(2), "apple_health", unit="count", key="steps|2"),
]


class ValuesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = helpers.new_home()
        helpers.write_index(cls.home, person() + SLEEP + STEPS)

    def test_every_day_between_two_dates(self):
        out, code = ask(self.home, "ask-values", "weight", "--from", d(28), "--to", d(1))
        self.assertEqual(code, 0, out)
        self.assertEqual(out["values"], [[d(28), "205.0 lb", "Weigh-in"], [d(1), "199.3 lb", "Weigh-in"]])
        self.assertEqual((out["from"], out["to"], out["count"]), (d(28), d(1), 2))

    def test_every_day_of_a_wearable(self):
        out, _ = ask(self.home, "ask-values", "resting_hr")
        self.assertEqual(out["count"], 120)
        self.assertEqual(out["values"][0], [d(119), "62 bpm", "Apple Health"])
        self.assertEqual((out["from"], out["to"]), (None, "2026-10-30"))

    def test_a_lab_with_its_range(self):
        out, _ = ask(self.home, "ask-values", "ldl_c", "--from", d(250))
        self.assertEqual(out["columns"], ["date", "value", "from", "the lab's range"])
        self.assertEqual(
            out["values"], [[d(200), "130 mg/dL", "Lab report", "0–99"], [d(20), "112 mg/dL", "Lab report", "0–99"]]
        )


class WeeklyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = helpers.new_home()
        helpers.write_index(cls.home, person())

    def test_n_weeks_from_this_monday(self):
        out, code = ask(self.home, "ask-weekly", "resting_hr", "--weeks", "2")
        self.assertEqual(code, 0, out)
        self.assertEqual((out["from"], out["to"]), ("2026-10-19", "2026-10-30"))
        self.assertEqual(
            out["weeks"],
            [["2026-10-19", "61 bpm", "60 bpm", "62 bpm", 7], ["2026-10-26", "61 bpm", "60 bpm", "62 bpm", 5]],
        )

    def test_between_two_dates(self):
        out, _ = ask(self.home, "ask-weekly", "weight", "--from", d(90), "--to", d(20))
        self.assertEqual(
            out["weeks"],
            [
                ["2026-08-03", "209.4 lb", "209.4 lb", "209.4 lb", 1],
                ["2026-09-28", "205.0 lb", "205.0 lb", "205.0 lb", 1],
            ],
        )

    def test_weeks_and_a_start_refused(self):
        for args in (["--weeks", "0"], ["--weeks", "521"], ["--weeks", "two"], ["--weeks", "4", "--from", d(9)]):
            with self.subTest(args=args):
                out, code = ask(self.home, "ask-weekly", "weight", *args)
                self.assertEqual(
                    (code, out.get("error")), (1, "Give --weeks as a whole number from 1 to 520, without --from.")
                )


class ChangeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = helpers.new_home()
        taller = helpers.entry("height", 188.5, d(1), "details")
        helpers.write_index(cls.home, person() + SLEEP + STEPS + [taller])

    def change(self, *args, env=None):
        out, code = ask(self.home, "ask-change", *args, env=env)
        self.assertEqual(code, 0, out)
        return out

    def test_a_site_beyond_its_error(self):
        out = self.change("waist", "--from", d(45))
        self.assertEqual(out["earlier"], {"date": d(60), "value": "39.4 in"})
        self.assertEqual(out["latest"], {"date": d(2), "value": "38.0 in"})
        self.assertEqual((out.get("change"), out.get("beyond_measuring_error")), ("−1.4 in", True))
        self.assertEqual(out["measuring_error"], "0.47 in")

    def test_a_site_within_its_error(self):
        out = self.change("waist", "--from", d(30), "--to", d(1))
        self.assertEqual((out.get("change"), out.get("beyond_measuring_error")), ("−0.2 in", False))

    def test_up_to_a_date(self):
        out = self.change("waist", "--from", d(59), "--to", d(10))
        self.assertEqual(out["latest"], {"date": d(30), "value": "38.2 in"})
        self.assertEqual(out.get("change"), "−1.2 in")

    def test_weight_by_shown_values(self):
        out = self.change("weight", "--from", d(28))
        self.assertEqual(out.get("change"), "−6.6 lb")
        self.assertNotIn("beyond_measuring_error", out)

    def test_a_lab_in_metric_units(self):
        out = self.change("ldl_c", "--from", d(200), env={"LANG": "en_GB.UTF-8"})
        self.assertEqual(out.get("change"), "−0.46 mmol/L")

    def test_sleep_and_steps(self):
        self.assertEqual(self.change("sleep_total", "--from", d(9))["change"], "−49 min")
        self.assertEqual(self.change("steps", "--from", d(9))["change"], "+1,850")

    def test_a_height_as_a_length(self):
        out = self.change("height", "--from", d(5))
        self.assertEqual((out["earlier"]["value"], out["latest"]["value"]), ("6′2″", "6′2.2″"))
        self.assertEqual(out.get("change"), "+0.2 in")

    def test_nothing_before_the_start(self):
        out = self.change("ldl_c", "--from", d(500))
        self.assertIsNone(out["earlier"])
        self.assertEqual(out.get("why"), f"No value on or before {d(500)}. The first is from {d(400)}.")

    def test_nothing_after_the_start(self):
        out = self.change("waist", "--from", d(2))
        self.assertEqual(out["earlier"], out["latest"])
        self.assertEqual(out.get("why"), f"No value after {d(2)} up to 2026-10-30.")
        self.assertNotIn("change", out)

    def test_needs_a_start(self):
        out, code = ask(self.home, "ask-change", "waist")
        self.assertEqual((code, out.get("error")), (1, "usage: ask-change METRIC --from YYYY-MM-DD [--to YYYY-MM-DD]"))


class RefusedTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, person())

    def test_no_such_metric(self):
        for verb in ("ask-values", "ask-weekly", "ask-change"):
            with self.subTest(verb=verb):
                out, code = ask(self.home, verb, "belly", "--from", d(9))
                self.assertEqual(
                    (code, out.get("error")), (1, "No metric belly. Each metric's id is in ask-brief.json's record.")
                )

    def test_dates(self):
        bad = "Give dates as YYYY-MM-DD, the first no later than the second."
        for args in (["--from", "10/14/2026"], ["--to", "soon"], ["--from", d(1), "--to", d(9)]):
            with self.subTest(args=args):
                out, code = ask(self.home, "ask-values", "weight", *args)
                self.assertEqual((code, out.get("error")), (1, bad))

    def test_flags(self):
        for args in (
            [],
            ["--from", d(9)],
            ["weight", "--since", d(9)],
            ["weight", "--from"],
            ["weight", "--from", d(9), "--from", d(8)],
        ):
            with self.subTest(args=args):
                out, code = ask(self.home, "ask-values", *args)
                self.assertEqual(code, 1, out)
                self.assertTrue(out.get("error").startswith("usage: ask-values"), out)


class ReadOnlyTest(unittest.TestCase):
    """They read the record and write nothing: no file, no folder, no change to one."""

    CALLS = (
        ["ask-values", "weight"],
        ["ask-weekly", "resting_hr", "--weeks", "8"],
        ["ask-change", "waist", "--from", d(45)],
    )

    def test_nothing_written(self):
        home = helpers.new_home()
        helpers.write_index(home, person())
        before = files(home)
        for args in self.CALLS:
            with self.subTest(args=args):
                out, code = ask(home, *args)
                self.assertEqual(code, 0, out)
                self.assertEqual(files(home), before)

    def test_no_folder_made(self):
        for args in self.CALLS:
            with self.subTest(args=args):
                home = helpers.new_home()
                out, code = ask(home, *args)
                self.assertEqual(code, 0, out)
                self.assertFalse(os.path.exists(home))


if __name__ == "__main__":
    unittest.main()
