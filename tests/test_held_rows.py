"""Held import days are confirmed by their own number, the index first (round 30, B-1 and B-2; round 35, B-8). Confirm
rewrote held-import.json before the index write, so a stop between the two lost the day; and rows were picked by their
place in Review, so a fast second click on a row already saved saved the day that had moved up into it."""

import os
import unittest
from unittest import mock

import helpers
from test_hrv_held import card, hrv_values, the_reviews_case
from vitruvian import cli, held_imports, store, verbs_add


def ctx_for(home):
    return cli.Ctx({**os.environ, "VITRUVIAN_HOME": home, "VITRUVIAN_TODAY": "2026-10-30"}, "", "us")


class OwnNumberTest(unittest.TestCase):
    def setUp(self):
        self.home, _ = the_reviews_case()

    def test_a_second_click_on_a_saved_row_saves_nothing(self):
        first = card(self.home)["review"]["rows"]
        self.assertEqual([r["row"] for r in first], [1, 2, 3])
        out, code = helpers.run(self.home, "approve", held_imports.ID, "1", "--via", "window")
        self.assertEqual((code, out["approved"]), (0, 1), out)
        out, code = helpers.run(self.home, "approve", held_imports.ID, "1", "--via", "window", check=False)
        self.assertNotEqual(code, 0, out)
        self.assertEqual(len(hrv_values(self.home)), 26)
        # the days left keep their numbers
        self.assertEqual([r["row"] for r in card(self.home)["review"]["rows"]], [2, 3])

    def test_the_number_never_reaches_the_index(self):
        helpers.run(self.home, "approve", held_imports.ID, "2", "--via", "window")
        entries, _ = store.Store(self.home).read_index()
        self.assertFalse(any(held_imports.NUMBER in e for e in entries))


class WriteOrderTest(unittest.TestCase):
    def setUp(self):
        self.home, _ = the_reviews_case()

    def test_a_failed_index_write_loses_no_day(self):
        with mock.patch.object(store.Store, "_append", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                verbs_add._approve_held(ctx_for(self.home), ["1"])
        self.assertEqual(len(held_imports.rows(store.Store(self.home))), 3)
        self.assertEqual(len(hrv_values(self.home)), 25)

    def test_a_stop_after_the_index_write_saves_it_once(self):
        with mock.patch.object(held_imports, "_write", side_effect=OSError("stopped")):
            with self.assertRaises(OSError):
                verbs_add._approve_held(ctx_for(self.home), ["1"])
        self.assertEqual(len(hrv_values(self.home)), 26)
        # Review no longer offers the day the record holds, and Confirm on it saves nothing twice
        self.assertEqual([r["row"] for r in card(self.home)["review"]["rows"]], [2, 3])
        out, code = helpers.run(self.home, "approve", held_imports.ID, "1", "--via", "window", check=False)
        self.assertNotEqual(code, 0, out)
        self.assertEqual(len(hrv_values(self.home)), 26)


if __name__ == "__main__":
    unittest.main()
