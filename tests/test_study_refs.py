"""Every study cited is the one that found it (round 70, the owner's Ask credited "frequency adds little to muscle
growth once weekly sets are equal" to Grgic et al., Sports Medicine 2018, a paper on strength). Each reference in the
README, Definitions' sources and the skills was checked against the paper; these were wrong, and the skills say to
cite only what the agent is sure of."""

import json
import os
import unittest

import helpers

# the words, from the repo: CI's copy of the engine holds only what runs (D450)
ROOT = helpers.REPO


def text_of(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return " ".join(f.read().split())


class FixedTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.readme = text_of("README.md")
        with open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8") as f:
            cls.sources = json.load(f)
        cls.sources_text = json.dumps(cls.sources, ensure_ascii=False)

    def test_potter_2022_tested_older_equations_in_marines(self):
        self.assertNotIn("lean, muscular men", self.readme)
        self.assertIn(
            "Older military tape equations read over for lean people and under for people with more fat (Potter 2022,"
            " PMID 35432005, in US Marines)",
            self.readme,
        )

    def test_relapse_is_ralphs_not_cooks(self):
        self.assertNotIn("Cook et al. 2016)", self.readme)
        self.assertIn("(Ralph et al., J Eat Disord 2022;10:121, PMID 35978344)", self.readme)

    def test_nunan_2010_is_a_review_of_norms(self):
        self.assertNotIn("no normative data", self.readme)
        self.assertNotIn("no normative data", self.sources_text)
        for metric in ("hrv_sdnn", "hrv_rmssd"):
            with self.subTest(metric=metric):
                nunan = next(c for c in self.sources["metrics"][metric]["citations"] if c["cite"].startswith("Nunan"))
                self.assertIn("normal short-term values in healthy adults", nunan["finding"])

    def test_barrios_2016_used_a_video(self):
        barrios = next(c for c in self.sources["rewrite"]["citations"] if c["cite"].startswith("Barrios"))
        self.assertEqual(barrios["cite"], "Barrios P et al. BMC Med Res Methodol 2016;16:49. PMID 27145829")
        self.assertIn("after a short online video", barrios["finding"])

    def test_jayedi_2020_is_a_meta_analysis_of_72_cohorts(self):
        self.assertNotIn("across 72 cohorts", self.readme)


class SkillTest(unittest.TestCase):
    def test_frequency_and_growth_is_schoenfelds_2019(self):
        ask = text_of("agents", "skills", "vitruvian-ask", "SKILL.md")
        self.assertIn("Schoenfeld BJ, Grgic J, Krieger J. J Sports Sci 2019;37:1286–95", ask)
        self.assertIn("DOI 10.1080/02640414.2018.1555906", ask)
        self.assertIn("is about strength, not muscle growth", ask)
        self.assertIn("Never cite it for muscle growth.", ask)

    def test_cite_only_what_it_is_sure_of(self):
        self.assertIn("**Cite only what you are sure of.**", text_of("agents", "skills", "vitruvian-ask", "SKILL.md"))
        self.assertIn("**Cite only what you are sure of.**", text_of("agents", "skills", "vitruvian-rules.md"))


if __name__ == "__main__":
    unittest.main()
