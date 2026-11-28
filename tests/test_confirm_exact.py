"""Round 42, B1 (R38-B-6 and R24-B11 again): a check-in's confirmation belonged to the site, not the reading. 185 kept,
reopened and changed to 158 was saved unasked on Esc; "91 kg" chosen, then shown as "91 lb" after Definitions and Back,
was saved as 41.3 kg; a unit button clicked after the box was edited saved the edited number. A confirmation is now one
exact reading: its site, its readings as typed, its unit and its day, and the engine applies it to nothing else. Every
record is synthetic."""

import json
import os
import unittest

import helpers

TODAY = "2026-11-26"
SITES = [{"id": "weight", "label": "Weight"}, {"id": "waist", "label": "Waist"}]
KG91 = {"readings": ["91"], "unit": "kg"}
LB91 = {"readings": ["91"], "unit": "lb"}


def answer(site, reading, day=TODAY):
    return {"site": site, "reading": reading, "day": day}


class ConfirmExactTest(unittest.TestCase):
    def setUp(self):
        # last weight 90.6 kg (199.8 lb): "91" in lb reads as the last weight in kg, so the check asks which it is
        self.home = helpers.new_home()
        helpers.write_index(
            self.home,
            [
                helpers.entry("height", 180, "2026-11-01"),
                helpers.entry("weight", 90.6, "2026-11-25", unit="kg"),
                helpers.entry("waist", 92, "2026-11-25"),
            ],
        )

    def dry(self, values, confirm):
        out, code = helpers.run(
            self.home, "checkin-save", json.dumps({"dry_run": True, "values": values, "confirm": confirm}), today=TODAY
        )
        self.assertEqual(code, 0, out)
        return out["results"]

    def added(self):
        with open(os.path.join(self.home, "index.jsonl"), encoding="utf-8") as f:
            return [json.loads(line) for line in f][3:]

    def test_an_answer_for_kg_confirms_no_reading_in_lb(self):
        res = self.dry({"weight": LB91}, [answer("weight", KG91)])
        self.assertEqual(res["weight"]["status"], "ask", res)

    def test_an_answer_for_the_reading_confirms_it(self):
        # "91 lb" chosen: the person said so, for exactly this reading
        res = self.dry({"weight": LB91}, [answer("weight", LB91)])
        self.assertEqual(res["weight"]["status"], "ok", res)

    def test_an_answer_for_another_number_confirms_nothing(self):
        # 185 kept, then changed to 158: the answer was about 185
        res = self.dry(
            {"weight": {"readings": ["158"], "unit": "lb"}}, [answer("weight", {"readings": ["185"], "unit": "lb"})]
        )
        self.assertEqual(res["weight"]["status"], "confirm", res)

    def test_a_bare_site_confirms_nothing(self):
        res = self.dry({"weight": LB91}, ["weight"])
        self.assertEqual(res["weight"]["status"], "ask", res)

    def test_an_answer_from_another_day_confirms_nothing(self):
        res = self.dry({"weight": LB91}, [answer("weight", LB91, day="2026-11-20")])
        self.assertEqual(res["weight"]["status"], "ask", res)

    def test_each_unit_button_names_the_readings_it_answers(self):
        res = self.dry({"weight": LB91}, [])
        self.assertEqual([c.get("readings") for c in res["weight"].get("choices", [])], [["91"], ["91"]])

    def test_a_leave_never_saves_the_box_under_the_answer_for_another_reading(self):
        # the review's engine-only reproduction: 91 kg answered, the box then read 91 lb
        draft = {
            "values": {"weight": KG91},
            "pending": {"weight": LB91},
            "confirm": [answer("weight", KG91)],
            "sites": SITES,
            "index": 0,
            "skipped": {},
            "returnTo": -1,
            "needThird": False,
            "typed": ["91"],
        }
        out, code = helpers.run(
            self.home, "checkin-draft", "leave", json.dumps({"id": "w1", "draft": draft}), today=TODAY
        )
        self.assertEqual(code, 0, out)
        self.assertEqual(out["saved"], [])
        self.assertEqual(self.added(), [])
        self.assertIn("Weight waits for you.", out["notice"]["text"])
        card, _ = helpers.run(self.home, "card", today=TODAY)
        self.assertEqual(card["checkin_draft"]["state"], "kept")

    def test_a_kept_draft_with_bare_sites_saves_nothing_unasked(self):
        # a draft an older window kept, its answers by site only: each reading is asked again
        draft = {"values": {"weight": LB91}, "pending": {}, "confirm": ["weight"], "sites": SITES, "index": 1}
        out, _ = helpers.run(self.home, "checkin-draft", "leave", json.dumps({"id": "w2", "draft": draft}), today=TODAY)
        self.assertEqual(out["saved"], [])
        self.assertEqual(self.added(), [])

    def test_log_weight_confirms_the_number_it_was_given(self):
        out, _ = helpers.run(self.home, "log-weight", "91", "lb", today=TODAY)
        self.assertEqual(out["status"], "ask", out)
        self.assertEqual(out["choices"][1], {"label": "91 kg", "unit": "kg", "readings": ["91"]})
        out, _ = helpers.run(self.home, "log-weight", "91", "kg", "--confirm", today=TODAY)
        self.assertTrue(out["ok"], out)
        self.assertAlmostEqual(self.added()[0]["value"], 91.0, places=3)


if __name__ == "__main__":
    unittest.main()
