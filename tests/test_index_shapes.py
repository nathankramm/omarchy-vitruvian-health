"""One index line of the wrong shape is skipped, never a stop for every view (round 30, B-5). A well-formed JSON line
with no value, a list where a metric, a source or a supersedes goes, a document as text, or an undo as an object made
every tab say "Vitruvian's engine hit a problem it didn't expect" and blocked most saves. Such a line is now skipped
and counted, as a torn one is: every view reads the rest, and a save still works. Every value is synthetic."""

import json
import os
import unittest

import helpers
import scenarios

SHAPES = {
    "no value": {"id": "X1", "metric": "weight", "date": "2026-10-29", "source": "checkin"},
    "a list for supersedes": {"id": "X2", "metric": "weight", "value": 80, "date": "2026-10-29", "supersedes": ["a"]},
    "a list for the metric": {"id": "X3", "metric": ["weight"], "value": 80, "date": "2026-10-29"},
    "a list for the source": {"id": "X4", "metric": "weight", "value": 80, "date": "2026-10-29", "source": ["x"]},
    "a document as text": {"id": "X5", "metric": "ldl_c", "value": 100, "date": "2026-10-29", "doc": "lab.pdf"},
    "an undo as an object": {"id": "X6", "metric": "weight", "date": "2026-10-29", "void": True, "undo": {"a": 1}},
    # round 35's recheck: an import's `recorded` that isn't a time, and a height of 0
    "a recorded that isn't a time": {
        "id": "X7",
        "metric": "resting_hr",
        "value": 60,
        "date": "2026-10-29",
        "source": "apple_health",
        "key": "k",
        "recorded": "yesterday",
    },
    "a recorded as a number": {
        "id": "X8",
        "metric": "resting_hr",
        "value": 60,
        "date": "2026-10-29",
        "source": "apple_health",
        "key": "k2",
        "recorded": 5,
    },
    "a height of 0": {"id": "X9", "metric": "height", "value": 0, "date": "2026-10-29", "source": "details"},
    "a date that isn't one": {"id": "X10", "metric": "weight", "value": 80, "date": "soon", "source": "checkin"},
}


class ShapeTest(unittest.TestCase):
    def test_each_shape_is_skipped_and_counted(self):
        for name, line in SHAPES.items():
            with self.subTest(shape=name):
                home = helpers.new_home()
                helpers.write_index(home, scenarios.mockup())
                good, _ = helpers.run(home, "card")
                with open(os.path.join(home, "index.jsonl"), "a", encoding="utf-8") as f:
                    f.write(json.dumps(line) + "\n")
                card, code = helpers.run(home, "card")
                self.assertEqual(code, 0, card)
                self.assertEqual(card["body"], good["body"])
                self.assertIn("1 line", card["records"]["unread"])
                for verb in (("plan-brief",), ("export-copy",)):
                    self.assertEqual(helpers.run(home, *verb)[1], 0, verb)
                saved, code = helpers.run(home, "log-weight", '{"value": "199.8"}')
                self.assertEqual(code, 0, saved)


if __name__ == "__main__":
    unittest.main()
