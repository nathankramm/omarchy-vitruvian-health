"""Round 35, D1-7 (R27-D7): one bad row ended a whole Health Connect or WHOOP import with "something Vitruvian didn't
expect": text or a blob in a weight, steps or blood-pressure cell, a sleep session whose start is text, a sleep stage
with a text time, or a WHOOP wake time in year 1 in a zone behind UTC. The importers' own rule is "one bad row is
skipped, never the whole export": each such row is now skipped and counted, and the rest imports. Every export is
synthetic."""

import datetime as dt
import unittest
import zipfile

import helpers
import scenarios
import test_health_connect as thc
from test_whoop import wf, write
from vitruvian import whoop


class HealthConnectRowsTest(unittest.TestCase):
    def test_each_bad_cell_is_one_skipped_row(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        e = thc.hcf.Export()
        fit = e.app("com.google.android.apps.fitness", "Fit")
        bad_weight = e.weight(thc.at(20, 7), 95000.0, fit)
        e.weight(thc.at(21, 7), 95300.0, fit)
        e.weight(thc.at(22, 7), 95400.0, fit)
        e.blood_pressure(thc.at(21, 8), 128.0, 82.0, fit)
        e.blood_pressure(thc.at(22, 8), 126.0, 80.0, fit)
        e.steps(thc.at(21, 9), thc.at(21, 10), 4000, fit)
        e.steps(thc.at(22, 9), thc.at(22, 10), 5000, fit)
        e.sleep(thc.at(20, 23), thc.at(21, 7), fit)
        e.sleep(thc.at(21, 23), thc.at(22, 7), fit, stages=[(thc.at(21, 23), thc.at(22, 7), 4)])
        e.sleep(thc.at(22, 23), thc.at(23, 7), fit, stages=[(thc.at(22, 23), thc.at(23, 7), 4)])
        sql = (
            f"UPDATE weight_record_table SET weight = 'heavy' WHERE row_id = {bad_weight + 1}",
            "UPDATE weight_record_table SET weight = X'00ff' WHERE weight = 95300.0",
            "UPDATE blood_pressure_record_table SET systolic = 'high' WHERE systolic = 128.0",
            "UPDATE steps_record_table SET count = X'0102' WHERE count = 4000",
            "UPDATE sleep_session_record_table SET start_time = 'late' WHERE row_id = (SELECT MIN(row_id) FROM "
            "sleep_session_record_table)",
            "UPDATE sleep_stages_table SET stage_start_time = 'soon' WHERE parent_key = (SELECT MAX(parent_key) "
            "FROM sleep_stages_table)",
        )
        out, code = thc.run_import(home, thc.write(e, sql=sql))
        self.assertEqual(code, 0, out)
        self.assertEqual(len(thc.entries(home, "weight")), 1, out)
        self.assertEqual([x["value"] for x in thc.entries(home, "bp_systolic")], [126.0])
        self.assertEqual([x["value"] for x in thc.entries(home, "steps")], [5000.0])
        self.assertGreaterEqual(len(thc.entries(home, "sleep_total")), 1, out)
        self.assertGreaterEqual(out["skipped"], 5, out)


class WhoopRowsTest(unittest.TestCase):
    def test_a_year_one_wake_is_one_skipped_row(self):
        self.assertIsNone(whoop.when("0001-01-01T00:00:00+00:00", dt.timezone(dt.timedelta(hours=-5))))

    def test_the_rest_of_the_export_imports(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        export = wf.month(dt.date(2026, 10, 30))
        path = write(export)
        with zipfile.ZipFile(path) as z:
            files = {n: z.read(n) for n in z.namelist()}
        name = next(n for n in files if n.endswith("physiological_cycles.csv"))
        head, first, rest = files[name].split(b"\n", 2)
        cells = first.split(b",")
        header = head.split(b",")
        cells[header.index(whoop.WAKE.encode())] = b"0001-01-01T00:00:00+00:00"
        files[name] = b"\n".join([head, b",".join(cells), rest])
        with zipfile.ZipFile(path, "w") as z:
            for n, data in files.items():
                z.writestr(n, data)
        out, code = helpers.run(home, "import-whoop", path, check=False)
        self.assertEqual(code, 0, out)
        self.assertGreater(out["added"], 0, out)


if __name__ == "__main__":
    unittest.main()
