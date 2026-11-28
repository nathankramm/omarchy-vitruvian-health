"""Sleep across devices (round 25, the owner's first day of real use): the sleep source is chosen per night, stages
first, then D29's rule (the source with the most nights, then more asleep minutes, then by name), so a switch from
one device to another just works and a night is never counted twice. Before, one source won the whole export (D142)
and every night of the other was dropped: an export with Oura to May 23 and WHOOP from May 30 kept no WHOOP night."""

import datetime as dt
import unittest

import helpers
import scenarios
from test_apple_health import make_zip, run_import, sleep
from vitruvian import store

START = dt.date(2026, 10, 1)


def night(day, hours, source):
    """A staged night ending on `day`, asleep `hours`."""
    end = dt.datetime.combine(day, dt.time(6, 0))
    begin = end - dt.timedelta(hours=hours)
    fmt = "%Y-%m-%d %H:%M:%S -0500"
    return sleep("AsleepCore", begin.strftime(fmt), end.strftime(fmt), source=source)


def nights(home):
    rows = [e for e in store.Store(home).read_index()[0] if e["metric"] == "sleep_total"]
    return {e["date"][:10]: (e["value"], e.get("source_name") or (e.get("orig") or {}).get("source")) for e in rows}


class DeviceSwitchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ring = [night(START + dt.timedelta(days=n), 7.0, "Oura") for n in range(5)]
        band = [night(START + dt.timedelta(days=n), 6.0, "WHOOP") for n in range(4, 8)]
        cls.home = helpers.new_home()
        helpers.write_index(cls.home, scenarios.height_only())
        out, code = run_import(cls.home, make_zip(ring + band))
        assert code == 0, out
        cls.got = nights(cls.home)

    def test_every_night_of_both_devices_counts(self):
        days = sorted(self.got)
        self.assertEqual(days, [(START + dt.timedelta(days=n)).isoformat() for n in range(8)])

    def test_a_night_on_both_counts_once(self):
        both = (START + dt.timedelta(days=4)).isoformat()
        rows = [
            e for e in store.Store(self.home).read_index()[0] if e["metric"] == "sleep_total" and e["date"][:10] == both
        ]
        self.assertEqual(len(rows), 1)

    def test_the_shared_night_goes_to_the_source_with_more_nights(self):
        both = (START + dt.timedelta(days=4)).isoformat()
        self.assertAlmostEqual(self.got[both][0], 7 * 60, places=3)

    def test_the_band_nights_after_the_switch_are_its_own(self):
        later = (START + dt.timedelta(days=6)).isoformat()
        self.assertAlmostEqual(self.got[later][0], 6 * 60, places=3)


class StagesFirstTest(unittest.TestCase):
    def test_a_night_with_stages_beats_time_in_bed_that_night(self):
        day = START + dt.timedelta(days=2)
        end = dt.datetime.combine(day, dt.time(6, 0))
        fmt = "%Y-%m-%d %H:%M:%S -0500"
        in_bed = sleep("InBed", (end - dt.timedelta(hours=9)).strftime(fmt), end.strftime(fmt), source="Phone")
        staged = night(day, 6.5, "Watch")
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out, code = run_import(home, make_zip([in_bed, staged]))
        self.assertEqual(code, 0, out)
        self.assertAlmostEqual(nights(home)[day.isoformat()][0], 6.5 * 60, places=3)


if __name__ == "__main__":
    unittest.main()
