"""R5: no plan.json, however wrong, makes plan-check raise. Every field of a valid plan takes every
wrong value; the check must answer with reasons, never an exception."""

import copy
import json
import os
import unittest

import helpers
from test_coach import HOME_GYM, exercise, one_day, profile_save, ready_home, valid_plan
from vitruvian import plan

WRONG = (
    None,
    True,
    False,
    0,
    1,
    -1,
    1.5,
    1e308,
    float("inf"),
    float("nan"),
    "",
    "x",
    "a" * 300,
    [],
    [1],
    ["a"],
    [[]],
    [{}],
    {},
    {"a": 1},
    {"name": "x"},
    [None],
    [True],
)


def paths(value, at=()):
    yield at
    if isinstance(value, dict):
        for k, v in value.items():
            yield from paths(v, (*at, k))
    elif isinstance(value, list):
        for i, v in enumerate(value[:2]):
            yield from paths(v, (*at, i))


def with_value(doc, path, value):
    out = copy.deepcopy(doc)
    node = out
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    return out


def full_plan(b):
    """Every kind of exercise, so every branch of the dose and gear checks is walked."""
    lift = exercise(load="the 50 lb dumbbells")
    hold = {
        "id": "plank",
        "name": "Plank",
        "sets": 3,
        "seconds": 30,
        "rest_s": 60,
        "left_s": 10,
        "workaround": "the left shoulder stays low",
    }
    walk = {"id": "rower_steady", "name": "Row", "minutes": 20, "effort": "easy"}
    own = {
        "id": "other",
        "item": "landmine",
        "kind": "lift",
        "loads": ["shoulder"],
        "name": "Landmine press",
        "sets": 3,
        "reps": [8, 10],
        "rest_s": 90,
        "rir": 2,
        "workaround": "the left shoulder stays low",
        "bad_weather": "",
    }
    return valid_plan(b, sessions=one_day(lift, hold, walk, own), suggestion="")


class WrongTypesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, _ = ready_home()
        setup = json.loads(json.dumps(HOME_GYM))
        setup["equipment"].update({"other": {"text": "landmine"}, "rower": True})
        assert profile_save(cls.home, setup)[1] == 0
        helpers.run(cls.home, "plan-brief")
        with open(os.path.join(cls.home, "plan-brief.json"), encoding="utf-8") as f:
            cls.brief = json.load(f)

    def test_the_valid_plan_has_only_the_reasons_it_should(self):
        self.assertEqual(plan.check(full_plan(self.brief), self.brief), [])

    def test_every_field_set_to_every_wrong_value_never_raises(self):
        doc = full_plan(self.brief)
        for path in paths(doc):
            if not path:
                continue
            for value in WRONG:
                with self.subTest(path=path, value=repr(value)[:30]):
                    self.assertIsInstance(plan.check(with_value(doc, path, value), self.brief), list)


if __name__ == "__main__":
    unittest.main()
