"""The sample never stamps anything after the moment it is made (round 23).

Live, 2026-11-11: the sample stamped its plan 19:00 that evening, so the plan the owner made at 08:13 was older than
the sample's, and the Plan tab kept showing the sample's plan."""

import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest

import helpers
from test_coach import MISSED_DAY

TOOL = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?([+-]\d{2}:\d{2}|Z)?$")
# 06:30 in Chicago: before the sample's story has its weigh-in (08:00 at -05:00), its plan or its review
EARLY = "2026-11-11T06:30:00-06:00"


def make(*flags, now=EARLY, today="2026-11-11"):
    out = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
    env = {k: v for k, v in os.environ.items() if k not in ("VITRUVIAN_TODAY", "VITRUVIAN_NOW")}
    env.update({"VITRUVIAN_NOW": now, "TZ": "America/Chicago"})
    subprocess.run(
        [sys.executable, "-B", TOOL, out, "--today", today, *flags], check=True, capture_output=True, env=env
    )
    return out


def stamps(value, where=""):
    """(where, text) for every date-and-time string in a JSON value."""
    if isinstance(value, dict):
        for k, v in value.items():
            yield from stamps(v, f"{where}.{k}")
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from stamps(v, f"{where}[{i}]")
    elif isinstance(value, str) and STAMP.match(value):
        yield where, value


def every_stamp(folder):
    for root, _, files in os.walk(folder):
        for name in files:
            path = os.path.join(root, name)
            rel = os.path.relpath(path, folder)
            if name.endswith(".jsonl"):
                with open(path, encoding="utf-8") as f:
                    for n, line in enumerate(f, 1):
                        yield from stamps(json.loads(line), f"{rel}:{n}")
            elif name.endswith(".json"):
                with open(path, encoding="utf-8") as f:
                    yield from stamps(json.load(f), rel)


def instant(text):
    stamp = dt.datetime.fromisoformat(text)
    return stamp if stamp.tzinfo else stamp.astimezone()


class NeverAfterTest(unittest.TestCase):
    def assert_none_after(self, folder, made):
        found = list(every_stamp(folder))
        self.assertGreater(len(found), 100)
        late = [(where, text) for where, text in found if instant(text) > made]
        self.assertEqual(late, [])
        now = time.time() + 1
        for root, _, files in os.walk(folder):
            for name in files:
                self.assertLessEqual(os.path.getmtime(os.path.join(root, name)), now, name)

    def test_made_early_in_the_morning(self):
        made = dt.datetime.fromisoformat(EARLY)
        for flags in ((), ("--review",), ("--overflow",), ("--estimate",), ("--audit",)):
            with self.subTest(flags=flags):
                self.assert_none_after(make(*flags), made)

    def test_the_plan_is_dated_by_the_moment_it_is_made(self):
        folder = make()
        (name,) = os.listdir(os.path.join(folder, "plans"))
        with open(os.path.join(folder, "plans", name), encoding="utf-8") as f:
            accepted = json.load(f)["accepted_at"]
        self.assertLessEqual(instant(accepted), dt.datetime.fromisoformat(EARLY))

    def test_made_later_in_the_day_keeps_its_story(self):
        """Made after its story's times, the bytes are those of any other run that day."""
        a, b = make(now="2026-11-11T15:00:00-06:00"), make(now="2026-11-11T16:30:00-06:00")
        with open(os.path.join(a, "index.jsonl"), "rb") as fa, open(os.path.join(b, "index.jsonl"), "rb") as fb:
            self.assertEqual(fa.read(), fb.read())
        self.assert_none_after(a, dt.datetime.fromisoformat("2026-11-11T15:00:00-06:00"))


class PlanAfterTheSampleTest(unittest.TestCase):
    """The owner's morning: the sample made at 08:05, a plan accepted at 08:13:45 the same day shows."""

    def test_a_plan_made_after_the_sample_is_the_current_one(self):
        folder = make(now="2026-11-11T08:05:00-06:00")
        (name,) = os.listdir(os.path.join(folder, "plans"))
        with open(os.path.join(folder, "plans", name), encoding="utf-8") as f:
            sample = json.load(f)
        resent = {k: v for k, v in sample.items() if k in ("format", "brief_id", "focus", "sessions", "progression")}
        resent.update({k: sample[k] for k in ("habits", "food", "summary", "accounted")})
        # with no days named, the missed day's line beside it (round 71)
        resent["habits"] = ["Spend the 5-minute warm-up on easy rowing.", MISSED_DAY]
        with open(os.path.join(folder, "plan.json"), "w", encoding="utf-8") as f:
            json.dump(resent, f)
        env = {"VITRUVIAN_NOW": "2026-11-11T08:13:45-06:00"}
        out, code = helpers.run(folder, "plan-check", today="2026-11-11", env=env)
        self.assertEqual(code, 0, out)
        card, _ = helpers.run(folder, "card", today="2026-11-11")
        self.assertEqual(card["plan"]["habits"], ["Spend the 5-minute warm-up on easy rowing.", MISSED_DAY])


if __name__ == "__main__":
    unittest.main()
