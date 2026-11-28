"""A waist over twice its ideal for the height is kept when the person says so, and stops the plan with a doctor line
(round 24, A6). The check-in refused anything over 2.0 × the ideal (0.89 × height) as a typing slip, so a 5′4″ man with
a 58 in waist could record no waist and Make a plan said only that it needed one. No sourced bound says what a plan
should do there, so the safe direction: the reading asks, as a big change does ("Press Enter to keep it"), and once kept
the plan is only the doctor line until a waist under the line, or a clinician's clearance in Limits. Every value is
synthetic."""

import json
import unittest

import helpers
from helpers import entry
from test_coach import HOME_GYM, profile_save, read

TODAY = "2026-10-30"
HEIGHT = 162.6  # 5′4″: the ideal waist is 72.4 cm and twice it 144.7 cm
OVER = "147.3"  # 58 in
LINE = "is more than twice the ideal for your height. See your doctor before training."


def home():
    h = helpers.new_home()
    rows = [entry("height", HEIGHT, "2026-10-01", "onboarding")]
    rows += [entry("weight", 150.0, d, "quick") for d in ("2026-10-28", "2026-10-29", "2026-10-30")]
    helpers.write_index(h, rows)
    return h


def save(h, value, confirm=(), metric="waist"):
    values = {metric: {"readings": [value], "unit": "cm"}}
    payload = {"values": values, "confirm": helpers.answers(values, [c for c in confirm if c in values])}
    return helpers.run(h, "--units", "metric", "checkin-save", json.dumps(payload), today=TODAY, check=False)[0]


def waists(h):
    from vitruvian import store

    return [e["value"] for e in store.Store(h).read_index()[0] if e["metric"] == "waist"]


class KeptWhenSaidTest(unittest.TestCase):
    def test_it_asks_instead_of_refusing(self):
        h = home()
        out = save(h, OVER)
        res = out["results"]["waist"]
        self.assertEqual(res["status"], "confirm", out)
        self.assertIn("twice the ideal waist for your height", res["reason"])
        self.assertEqual(waists(h), [])

    def test_kept_once_confirmed(self):
        h = home()
        out = save(h, OVER, confirm=["waist"])
        self.assertEqual(out["results"]["waist"]["status"], "ok", out)
        self.assertEqual(waists(h), [147.3])

    def test_under_the_low_line_is_still_refused(self):
        out = save(home(), "30", confirm=["waist"])
        self.assertEqual(out["results"]["waist"]["status"], "refused", out)

    def test_another_site_over_its_line_is_still_refused(self):
        out = save(home(), "400", confirm=["chest"], metric="chest")
        self.assertEqual(out["results"]["chest"]["status"], "refused", out)


class StopTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = home()
        save(cls.home, OVER, confirm=["waist"])
        out, code = profile_save(cls.home, HOME_GYM)
        assert code == 0, out

    def test_the_brief_stops(self):
        out, code = helpers.run(self.home, "--units", "metric", "plan-brief", today=TODAY)
        self.assertEqual(code, 0, out)
        flags = read(self.home, "plan-brief.json")["stop_flags"]
        waist = [f for f in flags if f["id"] == "waist"]
        self.assertEqual(len(waist), 1, flags)
        self.assertIn(LINE, waist[0]["text"])

    def test_the_card_says_it(self):
        card = helpers.run(self.home, "--units", "metric", "card", today=TODAY)[0]
        self.assertIn(LINE, card["plan"]["stop"])

    def test_a_waist_under_the_line_lifts_it(self):
        h = home()
        save(h, OVER, confirm=["waist"])
        waist = {"waist": {"readings": ["140"], "unit": "cm"}}
        payload = {"values": waist, "confirm": helpers.answers(waist, ["waist"]), "date": "2026-10-30"}
        helpers.run(h, "--units", "metric", "checkin-save", json.dumps(payload), today="2026-11-02")
        card = helpers.run(h, "--units", "metric", "card", today="2026-11-02")[0]
        self.assertNotIn(LINE, card["plan"]["stop"])

    def test_a_clearance_lifts_it(self):
        h = home()
        save(h, OVER, confirm=["waist"])
        setup = dict(HOME_GYM, limits="Obesity, cleared by my doctor to train")
        out, code = profile_save(h, setup)
        self.assertEqual(code, 0, out)
        card = helpers.run(h, "--units", "metric", "card", today=TODAY)[0]
        self.assertNotIn(LINE, card["plan"]["stop"])


if __name__ == "__main__":
    unittest.main()
