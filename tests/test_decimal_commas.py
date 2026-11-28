"""Metric decimal commas read whole (round 25, review F3): in metric, "2,5, 5, 7,5, 10" is 2.5, 5, 7.5 and 10 kg, never
2, 5, 7 and 10. A comma before a space still separates the weights, and US units are unchanged."""

import json
import unittest

import helpers
from test_coach import HOME_GYM, read
from vitruvian import units


def saved(weights, system):
    home = helpers.new_home()
    setup = dict(HOME_GYM, equipment={"dumbbells": {"weights": weights}})
    out, code = helpers.run(home, "--units", system, "profile-save", json.dumps(setup))
    return (read(home, "training-profile.json")["equipment"]["dumbbells"] if code == 0 else None), out


class DecimalCommaTest(unittest.TestCase):
    def test_metric_reads_the_decimal_comma(self):
        got, out = saved("2,5, 5, 7,5, 10", "metric")
        kg = [round(lb * units.KG_PER_LB, 2) for lb in got["weights_lb"]]
        self.assertEqual(kg, [2.5, 5.0, 7.5, 10.0], out)

    def test_metric_list_with_spaces_stays_a_list(self):
        got, _ = saved("16, 24, 32", "metric")
        self.assertEqual(len(got["weights_lb"]), 3)

    def test_us_is_unchanged(self):
        got, _ = saved("35, 53, 75", "us")
        self.assertEqual(got["weights_lb"], [35, 53, 75])


if __name__ == "__main__":
    unittest.main()
