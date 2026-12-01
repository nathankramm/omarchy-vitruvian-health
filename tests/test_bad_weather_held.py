"""Round 54 (R54-3): under a load cap in Limits, a bad-weather line that is a catalog lift taking a load is not held
to the cap by its words, so it is refused (round 38's highs). No test put such a line under a cap: without the rule
"Dumbbell bench press" passed as the bad-weather line of a man told to lift no more than 20 lb. Every record is
synthetic."""

import sys
import unittest

import test_probes_round39b as round39b
from test_no_limit_claim import _check


def checked(bad_weather=None):
    home, b = round39b._Home.get(round39b.SURGERY)
    p = round39b._lift(b)
    p["habits"] = ["Sleep in a cool, dark room."]
    if bad_weather:
        p["sessions"][0]["exercises"][0]["bad_weather"] = bad_weather
    return _check(home, p)


class BadWeatherHeldTest(unittest.TestCase):
    def test_the_plan_passes_as_it_stands(self):
        got, code = checked()
        self.assertEqual((code, got.get("ok")), (0, True), got)

    def test_a_loaded_lift_as_the_bad_weather_line_is_refused_under_the_cap(self):
        got, code = checked("Dumbbell bench press")
        self.assertEqual((code, got.get("ok")), (1, False), got)
        self.assertTrue(any(r.startswith("the bad-weather lines: under the limit") for r in got["reasons"]), got)


if __name__ == "__main__":
    sys.exit(unittest.main())
