"""R62-5, decided by the owner (round 68): a value equal to its own printed range bound ("200" read from a range
"<200") is not held. It saves on its own like any value that passes every check, with its range kept beside it: a lab
prints a value at its bound, and holding it would catch true values."""

import unittest

from test_lab_range_data import person, propose, saved


class AtItsBoundTest(unittest.TestCase):
    def test_a_value_at_its_printed_bound_saves(self):
        for metric, label, value, unit, rng in (
            ("total_cholesterol", "Cholesterol, Total", "200", "mg/dL", "<200"),
            ("hdl_c", "HDL Cholesterol", "40", "mg/dL", ">40"),
            ("hba1c", "Hemoglobin A1c", "5.6", "%", "4.8-5.6"),
            ("ldl_c", "LDL-CHOLESTEROL", "99", "mg/dL", "0-99"),
        ):
            with self.subTest(metric=metric, value=value, rng=rng):
                home = person()
                out, code = propose(home, rng, label=label, value=value, unit=unit, metric=metric)
                self.assertEqual((code, out.get("saved"), out.get("waiting")), (0, 1, 0), out)
                rows = saved(home, metric)
                self.assertEqual(len(rows), 1, rows)
                self.assertEqual(rows[0].get("lab_range"), rng, rows[0])


if __name__ == "__main__":
    unittest.main()
