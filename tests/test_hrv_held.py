"""HRV from Apple Health is held in Review unless an Apple Watch wrote it (round 29, review #26). Apple Health files
every app's HRV as SDNN, and WHOOP, Oura, Garmin and Polar report RMSSD (D246), so a day another app wrote waits for
one click: Confirm saves it, Discard drops it. A day the watch wrote keeps the watch's value. Synthetic exports only."""

import datetime as dt
import unittest

import helpers
import scenarios
import test_apple_health as ah
import test_seamless
from vitruvian import hrv, store

HRV = ah.HK + "HeartRateVariabilitySDNN"
WATCH_DEVICE = (
    "&lt;&lt;HKDevice: 0x1&gt;, name:Apple Watch, manufacturer:Apple Inc., model:Watch, hardware:Watch6,1&gt;"
)
# the export's day is Oct 30 (test_apple_health.EXPORT_DAY): the days before it count
DAYS = [(dt.date(2026, 10, 29) - dt.timedelta(days=n)).isoformat() for n in range(28)]


def watch(day, value, source="Test’s Apple Watch", device=WATCH_DEVICE):
    line = ah.rec(HRV, str(value), f"{day} 03:00:00 -0500", unit="ms", source=source)
    return line.replace(" sourceVersion=", f' device="{device}" sourceVersion=') if device else line


def other(day, value, source="WHOOP"):
    return ah.rec(HRV, str(value), f"{day} 04:00:00 -0500", unit="ms", source=source)


def hrv_values(home):
    got, _ = store.Store(home).read_index()
    return sorted((e["date"][:10], e["value"]) for e in got if e["metric"] == "hrv_sdnn" and not e.get("void"))


def card(home):
    return helpers.run(home, "card")[0]


def imported(lines):
    home = helpers.new_home()
    helpers.write_index(home, scenarios.height_only())
    out, code = ah.run_import(home, ah.make_zip(lines))
    assert code == 0, out
    return home, out


def the_reviews_case():
    """25 watch days near 46 ms, then 3 days from WHOOP at 70–72 (review #26)."""
    lines = [watch(day, 46) for day in DAYS[3:]]
    lines += [other(DAYS[0], 70), other(DAYS[1], 71), other(DAYS[2], 72)]
    return imported(lines)


class HeldTest(unittest.TestCase):
    def setUp(self):
        self.home, self.out = the_reviews_case()

    def test_only_the_watch_days_are_saved(self):
        self.assertEqual(len(hrv_values(self.home)), 25)
        self.assertEqual({v for _, v in hrv_values(self.home)}, {46.0})

    def test_the_other_days_wait_in_records(self):
        review = card(self.home)["held"]
        self.assertEqual(len(review["rows"]), 3)
        self.assertEqual({r["status_text"] for r in review["rows"]}, {hrv.HELD})
        self.assertTrue(all(r["savable"] and not r["fixable"] for r in review["rows"]), review["rows"])
        self.assertEqual(review["keep_all"], "Keep all")
        self.assertIn("WHOOP", review["rows"][0]["name"])

    def test_the_average_is_the_watchs(self):
        row = next(r for r in card(self.home)["health"]["daily"] if r["id"] == "hrv_sdnn")
        self.assertEqual(row["mean30"], "46 ms")

    def test_the_import_says_so(self):
        self.assertEqual(self.out["held"], 3)
        self.assertEqual(self.out["added"], 25)
        status = store.Store(self.home).read_json("status.json")
        self.assertEqual(status["message"], "Imported 25 new values · 3 to check")

    def test_confirm_all_is_one_click(self):
        review = card(self.home)["held"]
        rows = [str(r["row"]) for r in review["rows"]]
        out, code = helpers.run(self.home, "approve", review["id"], *rows, "--via", "window")
        self.assertEqual(code, 0, out)
        self.assertEqual(len(hrv_values(self.home)), 28)
        self.assertIsNone(card(self.home)["held"])

    def test_drop_drops_them(self):
        review = card(self.home)["held"]
        out, code = helpers.drop_all(self.home, review["id"])
        self.assertEqual(code, 0, out)
        self.assertEqual(len(hrv_values(self.home)), 25)
        self.assertIsNone(card(self.home)["held"])

    def test_removing_the_import_drops_its_held_days(self):
        run = next(e["import"] for e in store.Store(self.home).read_index()[0] if e.get("import"))
        out, code = helpers.run(self.home, "undo", run)
        self.assertEqual(code, 0, out)
        self.assertIsNone(card(self.home)["held"])

    def test_delete_everything_takes_it(self):
        self.assertIn("held-import.json", store.KNOWN_FILES)


class WhichIsTheWatchTest(unittest.TestCase):
    def test_a_day_the_watch_wrote_keeps_the_watchs_value(self):
        home, _ = imported([watch(DAYS[0], 46), other(DAYS[0], 70), other(DAYS[1], 71), other(DAYS[2], 72)])
        self.assertEqual(hrv_values(home), [(DAYS[0], 46.0)])
        self.assertEqual(len(card(home)["held"]["rows"]), 2)

    def test_a_renamed_watch_is_known_by_its_device(self):
        home, _ = imported([watch(DAYS[0], 46, source="Running buddy")])
        self.assertEqual(hrv_values(home), [(DAYS[0], 46.0)])
        self.assertIsNone(card(home)["held"])

    def test_a_watch_by_its_name_alone(self):
        home, _ = imported([watch(DAYS[0], 46, device="")])
        self.assertEqual(hrv_values(home), [(DAYS[0], 46.0)])

    def test_an_oura_ring_is_held(self):
        home, _ = imported([other(DAYS[0], 60, source="Oura")])
        self.assertEqual(hrv_values(home), [])
        self.assertEqual(len(card(home)["held"]["rows"]), 1)


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(test_seamless.HAS_SHELL, test_seamless.NEEDS)
class TheWindowTest(unittest.TestCase):
    """Records in the real window: the held days show with D246's words under their source, and Keep all is one click
    (round 64)."""

    def test_keep_all(self):
        home, _ = the_reviews_case()
        steps = """
        1500,
        function () { rig.say("texts", rig.texts()); rig.clickItem(rig.byName("held-keep-all")); },
        2000,
        """
        m = test_seamless.journey(home, "records", steps)
        self.assertIn(hrv.HELD, m["texts"])
        self.assertIn("HRV from WHOOP", m["texts"])
        self.assertEqual(m["saved_count"], "3")
