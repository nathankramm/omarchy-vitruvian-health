"""Definitions (D135): one row per metric, every field filled, built from the dictionary
and data/sources.json, never hand-kept."""

import json
import os
import unittest

import helpers
import scenarios


def card_of(entries, *flags):
    home = helpers.new_home()
    helpers.write_index(home, entries)
    card, _ = helpers.run(home, *flags, "card")
    return card


class ReferenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.card = card_of(scenarios.mockup())
        cls.rows = {r["id"]: r for g in cls.card["reference"]["groups"] for r in g["rows"]}

    def test_one_row_per_metric_with_every_field(self):
        from vitruvian import dictionary

        self.assertEqual(set(self.rows), {m["id"] for m in dictionary.metrics()})
        for mid, r in self.rows.items():
            for field in ("what", "why", "ideal", "source", "measure", "units", "comes_from"):
                self.assertTrue(str(r.get(field) or "").strip(), f"{mid} lacks {field}")

    def test_a_metric_missing_from_the_sources_fails(self):
        """A metric without its own sources entry has no `what`: the field test would fail."""
        import types

        from vitruvian import dictionary, reference

        src = reference.sources()
        del src["metrics"]["pushups"]
        v = types.SimpleNamespace(body={"height_cm": None, "ideal": None}, sys="us")
        self.assertEqual(reference.row(v, dictionary.get("pushups"), src)["what"], "")

    def test_the_ideals_are_computed(self):
        self.assertEqual(self.rows["waist"]["ideal"], "32.9 in at your height (0.445 × height)")
        self.assertEqual(self.rows["neck"]["ideal"], "16.1 in at your height (0.217 × height)")
        self.assertEqual(self.rows["weight"]["ideal"], "206.9 lb at your height (ideal lean mass ÷ 0.865)")
        self.assertEqual(self.rows["lean_mass"]["ideal"], "178.9 lb at your height (FFMI 22 at 1.80 m)")
        self.assertEqual(self.rows["body_fat_pct"]["ideal"], "13.5%")
        self.assertEqual(self.rows["vo2max"]["ideal"], "55 mL/kg/min")
        self.assertIn("lab's range", self.rows["ldl_c"]["ideal"])

    def test_measure_and_routes_come_from_the_dictionary(self):
        from vitruvian import dictionary

        self.assertEqual(self.rows["waist"]["measure"], dictionary.get("waist")["checkin"]["instruction"])
        self.assertEqual(self.rows["ldl_c"]["comes_from"], "Add a document, a typed note")
        self.assertIn("Log weight", self.rows["weight"]["comes_from"])
        self.assertIn("Apple Health", self.rows["steps"]["comes_from"])
        self.assertIn("Health Connect", self.rows["steps"]["comes_from"])
        # D140, D141: Health Connect has no waist; neither export brings body fat
        self.assertNotIn("Health Connect", self.rows["waist"]["comes_from"])
        self.assertNotIn("Apple Health", self.rows["body_fat_pct"]["comes_from"])

    def test_units_are_few_and_accepted(self):
        """D150: at most three units, each one the parser takes; spelling variants stay unshown."""
        from vitruvian import dictionary, reference

        for mid, r in self.rows.items():
            shown = [u for part in r["units"].split(", ") for u in part.split(" or ")]
            self.assertLessEqual(len(shown), 3, mid)
            for u in shown:
                if u != reference.SPOKEN_UNITS["ft_in"]:  # a format, typed in the height boxes
                    self.assertIn(reference.plain_unit(u), dictionary.get(mid)["accept_units"], f"{mid} {u}")
        self.assertEqual(self.rows["waist"]["units"], "in, cm")
        self.assertEqual(self.rows["weight"]["units"], "lb, kg")
        self.assertEqual(self.rows["ldl_c"]["units"], "mg/dL, mmol/L")
        self.assertEqual(self.rows["hs_crp"]["units"], "mg/L, mg/dL")

    def test_metric_units_come_first_in_metric(self):
        card = card_of(scenarios.mockup(), "--units", "metric")
        rows = {r["id"]: r for g in card["reference"]["groups"] for r in g["rows"]}
        self.assertEqual(rows["waist"]["units"], "cm, in")
        self.assertEqual(rows["ldl_c"]["units"], "mmol/L, mg/dL")
        self.assertEqual(rows["hemoglobin"]["units"], "g/L, g/dL")
        self.assertEqual(rows["ferritin"]["units"], "µg/L, ng/mL")

    def test_the_ideal_starts_with_its_number(self):
        """D150: with a height, the value first and how it is set after."""
        for mid, r in self.rows.items():
            if r["line"].split(" · ", 1)[1].startswith("ideal "):
                # a daily ideal starts with its sign ("≤ 60 bpm", D164)
                self.assertRegex(r["ideal"], r"^(?:[≤<≥] )?[0-9]", mid)

    def test_every_entry_stands_alone(self):
        """D150: no entry points at another ("see systolic", "same position", "as above")."""
        for mid, r in self.rows.items():
            for field in ("what", "why", "ideal", "source", "measure"):
                text = r[field].lower()
                for word in ("see ", "same position", "as above", "as before", "the previous"):
                    self.assertNotIn(word, text.replace("see your doctor", ""), f"{mid} {field}")

    def test_the_link_and_no_hedges(self):
        ref = self.card["reference"]
        self.assertEqual(ref["link"], "Definitions ›")
        with open(os.path.join(helpers.REPO, "qml", "Panel.qml"), encoding="utf-8") as f:
            panel = f.read()
        self.assertIn("root.card.reference.link", panel)
        self.assertIn('"reference": "Reference"', panel)
        self.assertNotIn("weak evidence", json.dumps(ref))

    def test_no_height_still_explains(self):
        rows = {r["id"]: r for g in card_of([])["reference"]["groups"] for r in g["rows"]}
        self.assertEqual(rows["waist"]["ideal"], "0.445 × height")
        self.assertEqual(rows["weight"]["ideal"], "Ideal lean mass ÷ 0.865")
        self.assertEqual(rows["waist"]["line"], "Waist · ideal 0.445 × height ›")
        self.assertEqual(rows["weight"]["line"], "Weight · ideal set by your height ›")

    def test_every_metric_is_one_line(self):
        """D149: "Name · ideal X ›" collapsed, the same line ending ⌄ when open."""
        from vitruvian import dictionary

        for mid, r in self.rows.items():
            m = dictionary.get(mid)
            self.assertTrue(r["line"].startswith(m.get("reference_label", m["label"]) + " · "), mid)
            self.assertTrue(r["line"].endswith(" ›"), mid)
            self.assertEqual(r["line_open"], r["line"][:-1] + "⌄", mid)
            self.assertLess(len(r["line"]), 60, mid)
        self.assertEqual(self.rows["waist"]["line"], "Waist · ideal 32.9 in ›")
        self.assertEqual(self.rows["weight"]["line"], "Weight · ideal 206.9 lb ›")
        self.assertEqual(self.rows["body_fat_pct"]["line"], "Body fat · ideal 13.5% ›")
        self.assertEqual(self.rows["vo2max"]["line"], "VO₂ max · ideal 55 mL/kg/min ›")
        # D164: the daily metrics have ideals; HRV is its own trend
        self.assertEqual(self.rows["resting_hr"]["line"], "Resting heart rate · ideal ≤ 60 bpm ›")
        self.assertEqual(self.rows["hrv_sdnn"]["line"], "HRV (SDNN) · your own trend ›")
        self.assertEqual(self.rows["height"]["line"], "Height · no ideal ›")
        self.assertEqual(self.rows["ldl_c"]["line"], "LDL-C · lab's range ›")

    def test_a_metric_name_opens_its_entry(self):
        """D149: every metric name in Body and Health is a MetricName with its id."""
        views = os.path.join(helpers.REPO, "qml", "views")
        for name, rows in (("Body.qml", ("tapeRow", "measured")), ("Health.qml", ("daily", "fit", "lab"))):
            with open(os.path.join(views, name), encoding="utf-8") as f:
                text = f.read()
            for row in rows:
                self.assertIn(f"MetricName {{\n{' ' * 24}width:", text, name)
                self.assertRegex(text, rf"metric: {row}\.modelData\.(id|metric)\n", f"{name} {row}")
        with open(os.path.join(helpers.REPO, "qml", "MetricName.qml"), encoding="utf-8") as f:
            self.assertIn("root.host.openReference(root.metric)", f.read())


# D163, from the lab evidence review of 2026-11-02: each kept lab's role
ROLES = {
    "total_cholesterol": "outcome",
    "ldl_c": "outcome",
    "hdl_c": "outcome",
    "non_hdl_c": "outcome",
    "triglycerides": "outcome",
    "apob": "outcome",
    "lpa_mass": "context",
    "lpa_molar": "context",
    "hs_crp": "outcome",
    "glucose_fasting": "outcome",
    "hba1c": "outcome",
    "alt": "outcome",
    "testosterone_total": "outcome",
    "tsh": "gate",
    "ferritin": "gate",
    "hemoglobin": "gate",
    "egfr": "gate",
    "vitamin_d_25oh": "gate",
}


class NotesCanBeQuotedTest(unittest.TestCase):
    def test_every_note_can_be_quoted(self):
        """R4: a note the skill says to follow must pass plan-check's word lists as written."""
        from vitruvian import plan, reference

        for mid, entry in reference.sources()["metrics"].items():
            note = entry.get("note") or ""
            with self.subTest(metric=mid, note=note):
                self.assertEqual(plan.blocked_words(note), [])
                self.assertEqual(plan.schedule_words(note), [])


class LabEvidenceTest(unittest.TestCase):
    """D163: every kept lab has its role, at least two citations (one from 2016 or later) and its
    note in data/sources.json, and Definitions shows them."""

    @classmethod
    def setUpClass(cls):
        from vitruvian import reference

        cls.src = reference.sources()["metrics"]
        cls.rows = {r["id"]: r for g in card_of(scenarios.mockup())["reference"]["groups"] for r in g["rows"]}

    def test_the_roles(self):
        from vitruvian import dictionary

        self.assertEqual(set(dictionary.ids_in("labs")), set(ROLES))
        self.assertEqual({mid: self.src[mid]["role"] for mid in ROLES}, ROLES)

    def test_two_citations_one_current(self):
        for mid in ROLES:
            cites = self.src[mid]["citations"]
            with self.subTest(lab=mid):
                self.assertGreaterEqual(len(cites), 2)
                self.assertTrue(any(c["year"] >= 2016 for c in cites), cites)
                for c in cites:
                    self.assertRegex(c["cite"], r"PMID \d{7,8}$")
                    self.assertEqual(c["cite"].rsplit(" ", 1)[1], c["pmid"])
                    self.assertIn(str(c["year"]), c["cite"])
                    self.assertTrue(c["finding"].strip())

    def test_the_current_sources_are_there(self):
        """The file's "Current sources" table: the third source of six labs."""
        current = {
            "total_cholesterol": "37226630",
            "hdl_c": "39331324",
            "glucose_fasting": "39242178",
            "hba1c": "38916824",
            "testosterone_total": "37345263",
            "hemoglobin": "37824583",
        }
        for mid, pmid in current.items():
            self.assertIn(pmid, [c["pmid"] for c in self.src[mid]["citations"]], mid)
        self.assertIn("38916824", [c["pmid"] for c in self.src["hba1c"]["citations"]])
        self.assertIn("39242178", [c["pmid"] for c in self.src["hba1c"]["citations"]])

    def test_the_notes(self):
        self.assertIn("prefer eGFR-cystatin C", self.src["egfr"]["note"])
        self.assertIn("Never promise training will raise it", self.src["testosterone_total"]["note"])
        self.assertEqual(self.src["triglycerides"]["note"], "")

    def test_definitions_shows_them(self):
        from vitruvian import reference

        egfr = self.rows["egfr"]
        self.assertEqual(egfr["role"], "Gate: it changes what a plan may do.")
        self.assertEqual(len(egfr["evidence"].split("\n")), 3)
        self.assertTrue(egfr["evidence"].startswith("KDIGO 2024 CKD guideline, Kidney Int 2024;105(4S):S117–S314."))
        self.assertNotIn("for_the_plan", egfr)
        self.assertEqual(self.rows["lpa_mass"]["role"], "Context: measured once; a plan adapts to it.")
        self.assertEqual(self.rows["ldl_c"]["role"], "Outcome: a plan can move it.")
        for field in reference.LAB_FIELDS:
            self.assertEqual(self.rows["waist"][field], "", field)
        with open(os.path.join(helpers.REPO, "qml", "views", "Reference.qml"), encoding="utf-8") as f:
            qml = f.read()
        for field in reference.LAB_FIELDS:
            self.assertIn(f"metric.modelData.{field}", qml)
        self.assertIn('visible: field.modelData.text !== ""', qml)


if __name__ == "__main__":
    unittest.main()
