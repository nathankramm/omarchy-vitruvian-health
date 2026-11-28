"""HRV is never mislabeled (round 26, item 8b, D246; the owner's real use, 2026-11-11): WHOOP's "Heart rate
variability (ms)" is RMSSD, and an hrv_sdnn row from a document that says RMSSD or names a wearable that reports it
waits in Review. Synthetic only."""

import os
import tempfile
import unittest

import helpers
import scenarios
import test_add

# a summary a person made of WHOOP's numbers: WHOOP's own files never go to the agent since round 33 (M13), so the
# document here names the wearable without being one of its files
WHOOP_CSV = (
    "Date,Recovery score %,Resting heart rate (bpm),Heart rate variability (ms),Day Strain\n2026-10-28,61,56,48,9.4\n"
)


def add_csv(home, name="whoop-summary.csv", text=WHOOP_CSV):
    path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    out, code = helpers.run(home, "add", path)
    assert code == 0, out
    return out["request_id"]


def hrv_row(metric):
    return test_add.row(1, metric, "Heart rate variability (ms)", "48", "ms", date="2026-10-28")


class MislabelTest(unittest.TestCase):
    """The owner's own case (2026-11-11): WHOOP's physiological_cycles.csv through Add, its HRV filed as hrv_sdnn."""

    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.mockup())

    def check(self, rid, metric):
        test_add.write_proposal(self.home, rid, [hrv_row(metric)])
        out, _ = helpers.run(self.home, "proposal-check", check=False)
        return out

    def test_sdnn_from_a_whoop_csv_waits_in_review(self):
        out = self.check(add_csv(self.home), "hrv_sdnn")
        self.assertEqual((out.get("saved"), out.get("waiting")), (0, 1), out)
        (row,) = out["rows"]
        self.assertEqual(row["status"], "check")
        self.assertEqual(
            row["reason"], "WHOOP, Oura, Garmin and Polar report HRV as RMSSD, not SDNN: check which this is."
        )

    def test_rmssd_from_it_saves(self):
        out = self.check(add_csv(self.home), "hrv_rmssd")
        self.assertEqual(out.get("saved"), 1, out)

    def test_a_name_that_says_so_is_enough(self):
        rid = add_csv(self.home, "oura_export.csv", "date,hrv\n2026-10-28,48\n")
        self.assertEqual(self.check(rid, "hrv_sdnn")["rows"][0]["status"], "check")

    def test_an_apple_watch_sdnn_still_saves(self):
        rid = add_csv(self.home, "watch.csv", "date,HRV SDNN (ms)\n2026-10-28,48\n")
        self.assertEqual(self.check(rid, "hrv_sdnn").get("saved"), 1)

    def test_the_skill_says_which_is_which(self):
        with open(
            os.path.join(helpers.REPO, "agents", "skills", "vitruvian-intake", "SKILL.md"), encoding="utf-8"
        ) as f:
            text = " ".join(f.read().split())
        self.assertIn("HRV from WHOOP, Oura, Garmin, Polar and similar wearables is RMSSD (`hrv_rmssd`)", text)
        self.assertIn("only Apple Health's HRV is SDNN (`hrv_sdnn`)", text)


if __name__ == "__main__":
    unittest.main()
