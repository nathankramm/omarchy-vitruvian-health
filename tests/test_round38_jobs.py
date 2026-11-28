"""Round 38's M20 and M23 (38-review.md). M20: every agent job ran in the data folder, beside the whole record; each
starts now in an empty folder of its own, which its end takes away. M23: HRV another app wrote into Apple Health waited
with only Confirm (saved as SDNN) or Discard, and a Discard came back at the next import; it can be saved as the RMSSD
it is now, and a Discard is remembered by its day's key. Every value is synthetic."""

import os
import unittest

import helpers
import scenarios
from test_coach import run_coach
from test_hrv_held import DAYS, ah, card, other, the_reviews_case
from vitruvian import held_imports, store


def rmssd_values(home):
    got, _ = store.Store(home).read_index()
    return sorted(e["date"][:10] for e in got if e["metric"] == "hrv_rmssd" and not e.get("void"))


class WorkspaceTest(unittest.TestCase):
    def test_m20_a_plan_starts_in_an_empty_folder_of_its_own(self):
        from test_coach import coach_home

        home = coach_home()
        out, _ = run_coach(home)
        self.assertTrue(out["cwd"].startswith(os.path.join(home, "unpacked") + os.sep), out)
        self.assertEqual(os.listdir(out["cwd"]), [])

    def test_m20_the_last_jobs_folder_goes_with_the_next(self):
        from test_coach import coach_home

        home = coach_home()
        first, _ = run_coach(home)
        with open(os.path.join(first["cwd"], "left.md"), "w", encoding="utf-8") as f:
            f.write("the first job's file")
        helpers.run(home, "coach-reset")
        second, _ = run_coach(home)
        # one job folder for every job, so an agent that asks to trust a folder asks once (round 40's open question):
        # what the last job left there goes with the next
        self.assertEqual(first["cwd"], second["cwd"])
        self.assertEqual(os.listdir(second["cwd"]), [])

    def test_m20_an_agent_test_starts_in_its_own_folder(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out, code = helpers.run(home, "agent-test")
        self.assertEqual(code, 0, out)
        self.assertNotEqual(out["cwd"], home)
        self.assertEqual(os.listdir(out["cwd"]), [])


class HrvTest(unittest.TestCase):
    def test_m23_a_held_day_can_be_saved_as_rmssd(self):
        home, _ = the_reviews_case()
        rows = card(home)["review"]["rows"]
        self.assertEqual({r["rmssd"] for r in rows}, {held_imports.RMSSD})
        out, code = helpers.run(home, "approve", held_imports.ID, "1", "--rmssd")
        self.assertEqual(code, 0, out)
        self.assertEqual(len(rmssd_values(home)), 1)

    def test_m23_a_discard_is_remembered_at_the_next_import(self):
        home, _ = the_reviews_case()
        out, code = helpers.run(home, "discard", held_imports.ID)
        self.assertEqual(code, 0, out)
        self.assertIsNone(card(home)["review"])
        again, code = ah.run_import(home, ah.make_zip([other(DAYS[0], 70), other(DAYS[1], 71), other(DAYS[2], 72)]))
        self.assertEqual(code, 0, again)
        self.assertIsNone(card(home)["review"], again)


class LowsTest(unittest.TestCase):
    """Round 38's lows fixed with these: C1-F16 (plan-check holds coach's gates), C1-F15 (a held lifter's prose)."""

    def test_e3_a_scrubbed_name_keeps_its_extension(self):
        from vitruvian import unzip

        self.assertEqual(unzip.safe_name("Quest_Results_123456789.pdf"), "file.pdf")
        self.assertEqual(unzip.safe_name("labs jane.doe@example.com.pdf"), "labs.pdf")

    def test_c1_f16_no_birth_year_no_plan(self):
        from test_coach import HOME_GYM, coach_home, profile_save, read, valid_plan

        home = coach_home()
        profile_save(home, HOME_GYM, birth_year=None)
        helpers.run(home, "plan-brief")
        b = read(home, "plan-brief.json")
        with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
            import json

            json.dump(valid_plan(b), f)
        out, code = helpers.run(home, "plan-check", check=False)
        self.assertEqual(code, 1, out)
        self.assertIn("birth year", out.get("error", ""))

    def test_c1_f15_a_new_lifters_summary_orders_no_failure(self):
        from test_coach import HOME_GYM, coach_home, save_profile, valid_plan
        from vitruvian import plan

        b = save_profile(coach_home(), experience={"level": "new", "note": ""})
        p = valid_plan(b)
        p["summary"] += " Take every set to failure."
        self.assertTrue(any("reps in reserve, in its words too" in r for r in plan.check(p, b)))
        del HOME_GYM


if __name__ == "__main__":
    unittest.main()
