"""Round 40's record lows: a leave cut between its two writes (a full disk, a kill) left its draft open, and the next
window's leave saved the check-in again, so Records listed every site twice (B-5); and Restore of a removed import run
rewrote the held days' file without the days the person had discarded, so they were asked about again (B-6). Every
value is synthetic."""

import json
import os
import unittest

import helpers
import scenarios
import test_apple_health as ah
from test_checkin_draft import WEIGHT, draft
from test_hrv_held import DAYS, other, watch
from vitruvian import checkin_draft, cli, held_imports, store


def weights(home):
    entries, _ = store.Store(home).read_index()
    return [e for e in entries if e["metric"] == "weight"]


class Cut(OSError):
    pass


class LeaveCutTest(unittest.TestCase):
    def test_a_leave_cut_before_its_second_write_saves_once(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.one_checkin())
        before = len(weights(home))
        out, code = helpers.run(
            home, "checkin-draft", "keep", json.dumps({"id": "k1", "draft": draft({"weight": WEIGHT})})
        )
        self.assertEqual(code, 0, out)
        env = dict(os.environ, VITRUVIAN_HOME=home, VITRUVIAN_TODAY="2026-10-30", TZ="America/Chicago")
        ctx = cli.Ctx(env, "", "us")
        real = ctx.store.write_json

        def full(name, obj):
            if name == checkin_draft.DRAFT:
                raise Cut(28, "No space left on device")
            return real(name, obj)

        ctx.store.write_json = full
        with self.assertRaises(Cut):
            checkin_draft.leave(ctx, "k1")
        self.assertEqual(len(weights(home)), before + 1)
        out, code = helpers.run(home, "checkin-draft", "leave", json.dumps({"id": "k1"}))
        self.assertEqual(code, 0, out)
        self.assertEqual(len(weights(home)), before + 1)
        self.assertEqual(out.get("saved"), ["weight"], out)


class RestoreKeepsDiscardedTest(unittest.TestCase):
    def test_restore_of_a_removed_run_keeps_what_was_discarded(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        first = [watch(day, 46) for day in DAYS[3:]] + [other(DAYS[0], 70)]
        out, code = ah.run_import(home, ah.make_zip(first))
        self.assertEqual(code, 0, out)
        out, code = helpers.run(home, "discard", held_imports.ID)
        self.assertEqual(code, 0, out)
        gone = held_imports.discarded(store.Store(home))
        self.assertTrue(gone)
        out, code = ah.run_import(home, ah.make_zip(first + [other(DAYS[1], 71)]))
        self.assertEqual(code, 0, out)
        run = store.Store(home).read_json("held-import.json")["entries"][0]["import"]
        self.assertEqual(helpers.run(home, "undo", run)[1], 0)
        self.assertEqual(helpers.run(home, "restore", run)[1], 0)
        self.assertEqual(held_imports.discarded(store.Store(home)), gone)


class WaistAnyAgeTest(unittest.TestCase):
    """Round 40, A-4: a waist far from the last one saved unasked once the last was over 30 days old."""

    def test_a_waist_31_days_on_is_asked(self):
        home = helpers.new_home()
        helpers.write_index(
            home,
            [
                helpers.entry("height", 180.0, scenarios.d(40), "onboarding", unit="cm"),
                helpers.entry("weight", 86.0, scenarios.d(31), "checkin", unit="kg"),
                helpers.entry("waist", 90.0, scenarios.d(31), "checkin", unit="cm"),
                helpers.entry("weight", 86.0, scenarios.d(0), "quick", unit="kg"),
            ],
        )
        payload = {"values": {"waist": {"readings": ["99", "99"], "unit": "cm"}}}
        out, _ = helpers.run(home, "checkin-save", json.dumps(payload), check=False)
        self.assertEqual(out["results"]["waist"]["status"], "confirm", out)
        entries, _ = store.Store(home).read_index()
        self.assertEqual(len([e for e in entries if e["metric"] == "waist"]), 1)


if __name__ == "__main__":
    unittest.main()
