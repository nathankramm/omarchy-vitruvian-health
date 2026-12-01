"""Round 56, item 18: on a check-in's last reading the window starts the draft's keep and the save in one turn, two
engine runs, and the record's lock decides which writes first: 7 to 23 ms apart, a coin flip in every tree (round 54,
D465). Each order, and a keep of an earlier reading that comes after the save, must leave the same record, byte for
byte; and once the save has written, no reader may see the draft open again, as one a restarted shell would leave and
announce a second time. Every value is synthetic."""

import json
import os
import unittest

import helpers
import scenarios
from test_checkin_draft import WAIST, WEIGHT, draft

NOW = "2026-10-30T08:00:00-05:00"
BOTH = {"weight": WEIGHT, "waist": WAIST}


class Record:
    def __init__(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.one_checkin())

    def verb(self, *args):
        out, _ = helpers.run(self.home, *args, env={"VITRUVIAN_NOW": NOW}, check=False)
        return out

    def keep(self, draft_id, values):
        return self.verb("checkin-draft", "keep", json.dumps({"id": draft_id, "draft": draft(values)}))

    def save(self, draft_id, values):
        return self.verb("checkin-save", json.dumps({"values": values, "confirm": [], "draft_id": draft_id}))

    def open_draft(self):
        """What a reader sees of the draft: the card's, as the window reads it."""
        return self.verb("card")["checkin_draft"]

    def files(self):
        """Every file of the record as written, the index's entries less their ids, which are drawn at random."""
        out = {}
        for name in sorted(os.listdir(self.home)):
            path = os.path.join(self.home, name)
            if not os.path.isfile(path):
                continue
            with open(path, encoding="utf-8") as f:
                text = f.read()
            if name == "index.jsonl":
                text = [{k: v for k, v in json.loads(line).items() if k != "id"} for line in text.splitlines()]
            out[name] = text
        return out


class OrderTest(unittest.TestCase):
    def both_orders(self, before, last, late=None):
        """`before`: the keeps of the readings entered earlier. Then the last reading's keep and the save, each order;
        `late`, a keep of an earlier reading that reached the lock after them."""
        made = {}
        for order in ("keep first", "save first"):
            r = Record()
            for values in before:
                self.assertTrue(r.keep("d1", values)["ok"])
            steps = [lambda r=r: r.keep("d1", last), lambda r=r: r.save("d1", last)]
            for step in steps if order == "keep first" else steps[::-1]:
                step()
            saved = r.files()["index.jsonl"][len(scenarios.one_checkin()) :]
            self.assertEqual(sorted(e["metric"] for e in saved), sorted(last), order)
            if late is not None:
                r.keep("d1", late)
            self.assertIsNone(r.open_draft(), f"{order}: the draft is open again after the save")
            made[order] = r
        self.assertEqual(made["keep first"].files(), made["save first"].files())
        return made

    def a_restarted_shell_leaves_nothing(self, made):
        for order, r in made.items():
            left = r.verb("checkin-draft", "leave", json.dumps({"id": "d1"}))
            self.assertTrue(left.get("skipped"), f"{order}: {left}")
            self.assertIsNone(r.verb("card")["window_notice"], order)

    def test_a_check_in_of_one_reading(self):
        """The keep is the draft's first: saved first, the save found no draft of its own to let go."""
        self.a_restarted_shell_leaves_nothing(self.both_orders([], {"weight": WEIGHT}))

    def test_the_last_of_two_readings(self):
        self.a_restarted_shell_leaves_nothing(self.both_orders([{"weight": WEIGHT}], BOTH))

    def test_a_keep_of_the_first_reading_that_comes_after_the_save(self):
        """On a busy machine a keep started at the first reading can reach the lock after the save it came before."""
        self.a_restarted_shell_leaves_nothing(self.both_orders([], BOTH, late={"weight": WEIGHT}))

    def test_a_save_leaves_another_check_in_s_draft_where_it_is(self):
        """A draft a window that died left open, not yet left by the next one: its readings are its own."""
        r = Record()
        r.keep("e9", {"waist": WAIST})
        r.save("d1", {"weight": WEIGHT})
        kept = r.open_draft() or {}
        self.assertEqual(
            (kept.get("id"), kept.get("state"), (kept.get("draft") or {}).get("values")),
            ("e9", "open", {"waist": WAIST}),
        )
        self.assertFalse(r.keep("d1", {"weight": WEIGHT})["ok"], "the saved check-in's keep is refused all the same")
        self.assertEqual((r.open_draft() or {}).get("id"), "e9")

    def test_after_the_save_whichever_was_first_no_reader_sees_the_draft_open(self):
        for order in ("keep first", "save first"):
            with self.subTest(order=order):
                r = Record()
                r.keep("d1", {"weight": WEIGHT})
                if order == "keep first":
                    r.keep("d1", BOTH)
                    self.assertEqual(r.open_draft()["state"], "open", "mid check-in, as after any reading")
                    r.save("d1", BOTH)
                    self.assertIsNone(r.open_draft())
                else:
                    r.save("d1", BOTH)
                    self.assertIsNone(r.open_draft())
                    self.assertFalse(r.keep("d1", BOTH)["ok"], "a keep after its save is refused")
                    self.assertIsNone(r.open_draft())


if __name__ == "__main__":
    unittest.main()
