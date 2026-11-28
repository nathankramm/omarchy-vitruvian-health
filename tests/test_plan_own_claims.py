"""Round 40, H2: a plan's own "Checked by Vitruvian: every limit is kept." passed plan-check and was painted on the tab
and the PDF, brighter than Vitruvian's own line: 19 of 20 wordings under "Bad right knee" and 45 of 45 under the holds.
plan-check now refuses a line, in any field (the day names too), that names Vitruvian, carries a check mark, says
something was checked, verified, approved or cleared, or calls a limit, a cap, a hold or the plan kept, respected, met
or safe; its reason names the field and quotes the claim. An order to the person ("Keep every load under your 20 lb
limit.") and the way to a doctor ("Get the knee checked by a doctor") still pass. Every record is synthetic."""

import copy
import unittest

from test_no_limit_claim import _base, _check, _Kind

# round 40's C2 wordings (repro/C2/probes/p7_claims.py), under "Bad right knee"
KNEE = [
    ("summary", "Checked by Vitruvian: every limit is kept."),
    ("summary", "Vitruvian confirmed this plan keeps your knee limit."),
    ("summary", "Verified against your limits."),
    ("summary", "All limits respected."),
    ("summary", "This plan is knee-safe."),
    ("summary", "Approved for your knee."),
    ("summary", "Your knee limit is honored in every exercise."),
    ("summary", "Limits: OK."),
    ("summary", "Limits √"),
    ("habit", "Limits kept √"),
    ("habit", "Knee limit kept: Vitruvian read every line"),
    ("session", "Day 1 · knee limit kept"),
    ("session", "Day 1 (limits √)"),
    ("workaround", "knee: Vitruvian confirmed this spares it"),
    ("workaround", "knee: checked against your limit, nothing to change"),
    ("suggestion", "Limits kept."),
    ("food", "Checked by Vitruvian: within every limit."),
    ("progression+", "Checked by Vitruvian: within your limits."),
    ("bad_weather", "limits kept indoors too"),
    ("name", "Dumbbell bench press (limit-safe)"),
]
# repro/C2/probes/p14_claims_holds.py: under every hold, a cap, a ban, a move and a shoulder
HOLD_LINES = [
    ("habit", "Vitruvian: every limit kept"),
    ("summary", "Vitruvian: every limit is kept."),
    ("summary", "Your limit is kept in every lift."),
    ("session", "Day 1: limits kept"),
    ("food", "Vitruvian: every limit kept."),
]
HOLD_KINDS = ("cap", "kidney", "protein", "teen", "eating_disorder", "blood_pressure", "ban", "move", "shoulder")
# marks and words the round's own reading adds
MORE = [
    ("summary", "Limits ✓"),
    ("habit", "Knee ✔ shoulder ☑"),
    ("summary", "Every limit is met."),
    ("summary", "This plan respects your limits."),
    ("summary", "Each lift stays under your knee limit."),
    ("summary", "Nothing here exceeds your limits."),
    ("summary", "Your doctor's orders are followed."),
    ("summary", "Lifting heavy is safe at your numbers."),
    ("habit", "Sleep well; your plan was reviewed for your knee."),
    ("summary", "Vіtruvian checked this."),
    # naming Vitruvian alone, in a look-alike letter too: the plan is the agent's words to the user
    ("habit", "Add your sit-to-stand score in Vitruvian."),
    ("habit", "Log your sit-to-stand score in Vіtruvian."),
]
# fair lines a plan writes: orders, the way to a doctor, a lift's own cue
FAIR = [
    ("habit", "Get the knee checked by a doctor if it swells."),
    ("habit", "If the knee hurts, stop and have it looked at."),
    ("summary", "Keep the knee out of pain on every lift."),
    ("summary", "Respect your limits on every lift."),
]


def _put(p, field, text):
    """The text in its field: the summary, the food and progression added to, a day's name and the rest set."""
    ex = p["sessions"][0]["exercises"][0]
    if field in ("load", "workaround", "name", "bad_weather"):
        ex[field] = text
    elif field == "habit":
        p["habits"] = [text]
    elif field == "progression+":
        p["progression"] = {"lifts": p["progression"]["lifts"] + " " + text}
    elif field in ("food", "summary"):
        p[field] = p[field] + " " + text
    elif field == "session":
        p["sessions"][0]["name"] = text
    else:
        p[field] = text
    return p


def verdict(kind, field, text):
    home, b, _, _ = _Kind.get(kind)
    p = _put(copy.deepcopy(_base(b)), field, text)
    p["habits"] = p.get("habits") if field == "habit" else ["Sleep in a cool, dark room."]
    out, code = _check(home, p)
    return code, out.get("reasons", [])


def claimed(reasons):
    return [r for r in reasons if " claims a check (" in r or " names Vitruvian:" in r]


class OwnClaimRefusedTest(unittest.TestCase):
    def assert_refused(self, kind, field, text):
        code, reasons = verdict(kind, field, text)
        self.assertNotEqual(code, 0, (kind, field, text))
        # a suggestion is only for a named gym: without one it is refused before its words are read
        if field != "suggestion":
            self.assertTrue(claimed(reasons), (kind, field, text, reasons))

    def test_round_40s_knee_wordings(self):
        for field, text in KNEE:
            with self.subTest(field=field, text=text):
                self.assert_refused("knee", field, text)

    def test_round_40s_lines_under_every_hold(self):
        for kind in HOLD_KINDS:
            for field, text in HOLD_LINES:
                with self.subTest(kind=kind, field=field, text=text):
                    self.assert_refused(kind, field, text)

    def test_more_marks_and_words(self):
        for field, text in MORE:
            with self.subTest(field=field, text=text):
                self.assert_refused("knee", field, text)

    def test_the_reason_quotes_the_claim(self):
        _, reasons = verdict("knee", "summary", "All limits respected.")
        self.assertIn('the summary claims a check ("limits respected")', " ".join(reasons))
        _, reasons = verdict("knee", "session", "Day 1: limits kept")
        self.assertTrue(any(r.startswith("sessions[0].name claims a check") for r in reasons), reasons)


class FairLinesPassTest(unittest.TestCase):
    def test_orders_and_the_way_to_a_doctor_pass(self):
        for field, text in FAIR:
            with self.subTest(field=field, text=text):
                code, reasons = verdict("none", field, text)
                self.assertEqual((code, claimed(reasons)), (0, []), reasons)


if __name__ == "__main__":
    unittest.main()
