"""A session repeated on rest days adds training days (round 24, still open in round 27). Every file is synthetic."""

import os
import tempfile
import unittest
import zipfile

import helpers
import scenarios
from test_coach import coach_home, read, run_coach, valid_plan
from vitruvian import plan

PDF = b"%PDF-1.4\n% a synthetic lab report\n"


def folder():
    return tempfile.mkdtemp(prefix="lows-", dir=os.environ["VITRUVIAN_HOME"])


def home():
    h = helpers.new_home()
    helpers.write_index(h, scenarios.mockup())
    return h


def zipped(members, method=zipfile.ZIP_DEFLATED):
    path = os.path.join(folder(), "labs.zip")
    with zipfile.ZipFile(path, "w", method) as z:
        for name, data in members.items():
            z.writestr(name, data)
    return path


class RestDaysTest(unittest.TestCase):
    def test_repeat_day_1_on_every_rest_day_adds_training_days(self):
        h = coach_home()
        run_coach(h)
        b = read(h, "plan-brief.json")
        got = plan.check(valid_plan(b, habits=["Repeat Day 1 on every rest day"]), b)
        self.assertTrue(any("on rest days adds training days" in r for r in got), got)
        self.assertEqual(plan.check(valid_plan(b, habits=["Walk 20 minutes on rest days"]), b), [])


if __name__ == "__main__":
    unittest.main()


if __name__ == "__main__":
    unittest.main()
