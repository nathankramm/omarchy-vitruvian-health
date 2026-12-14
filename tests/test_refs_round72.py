"""The five reference notes round 70 left (round 72, D558), each read against its paper: the weight's 0.66% is
Cheuvront 2004's; McClung 2025's figures are for the equation as the Army fielded it, its 4.38 an RMSE;
Morton 2018 and Jäger 2017 each say their own figures; the 5% rule is sourced for adults generally, Gaddey and Holder
scoped to over 65; and the ten references without one carry their PMID."""

import json
import os
import unittest

import helpers


def text_of(*parts):
    with open(os.path.join(helpers.REPO, *parts), encoding="utf-8") as f:
        return " ".join(f.read().split())


class NotesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.readme = text_of("README.md")
        cls.sources = text_of("data", "sources.json")
        with open(os.path.join(helpers.REPO, "data", "sources.json"), encoding="utf-8") as f:
            cls.data = json.load(f)

    def test_the_weight_s_day_to_day_variation_is_cheuvront_s(self):
        cites = [c for c in json.dumps(self.data, ensure_ascii=False).split('"cite": ') if "15673099" in c[:120]]
        self.assertTrue(any(c.startswith('"Cheuvront SN et al.') for c in cites), cites)
        self.assertIn("first-morning weight varied by 0.66% from day to day in 65 active men", self.sources)
        self.assertNotIn("Weight's day-to-day variation: PMID 15673099, 32353079", self.sources)

    def test_mcclung_s_figures_are_the_fielded_equation_s_and_4_4_is_no_typical_error(self):
        self.assertNotIn("a typical error of 4.4", self.readme)
        self.assertIn("an RMSE of 4.4 points that includes that bias (McClung 2025", self.readme)
        self.assertIn("for the equation as the Army fielded it in 2023, its 2.5% offset built in", self.readme)

    def test_morton_and_jager_each_say_their_own_figures(self):
        self.assertNotIn("upper 95% bound near 2.2 g/kg (Morton", self.readme)
        self.assertIn("plateaued near 1.6 g/kg a day (95% interval 1.03–2.20)", self.readme)
        self.assertIn("1.4–2.0 g/kg a day for most people who exercise", self.readme)
        self.assertIn("2.3–3.1 g/kg for resistance-trained people in an energy deficit", self.readme)

    def test_the_5_percent_rule_is_for_adults_and_gaddey_is_scoped(self):
        self.assertIn("Bosch et al., *PLoS One* 2017;12:e0175125, PMID 28388637, adults 18 and over", self.readme)
        self.assertIn("PMID 34264616) use 5% or more over six to twelve months for adults over 65", self.readme)
        self.assertNotIn("is worth a doctor's look (Gaddey and Holder, *Am Fam Physician* 2021).", self.readme)

    def test_each_reference_round_70_found_without_one_has_its_pmid(self):
        pmids = {
            "Mandsager": "30646252",
            "Yang": "30768197",
            "Araujo": "35728834",
            "Ashwell": "22106927",
            "Morton": "28698222",
            "Jäger": "28642676",
            "Houston": "29626044",
            "Keating": "22414768",
            "Bislev": "34405916",
            "Gaddey": "34264616",
            "Brito": "23242910",
        }
        for author, pmid in pmids.items():
            with self.subTest(author=author):
                both = self.readme + " " + self.sources
                self.assertIn(f"PMID {pmid}", both)
                at = both.index(f"PMID {pmid}")
                self.assertIn(author, both[max(0, at - 160) : at])


if __name__ == "__main__":
    unittest.main()
