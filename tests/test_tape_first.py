"""Lead with what everyone can measure (2026-10-31, D107–D109): the tape-led status line,
the You / Ideal hover, gaps labeled measured or estimated, and the cut as a recomposition."""

import json
import os
import unittest

import helpers
import scenarios
from helpers import entry
from scenarios import H74, INCH, LB, d


def card_of(entries, *args):
    home = helpers.new_home()
    if entries:
        helpers.write_index(home, entries)
    return helpers.run(home, *args, "card")[0]


def estimate_cut():
    """6'2", 214.6 lb, waist 38 in, no measured body fat: the tape estimate."""
    return scenarios.height_only() + [entry("weight", 214.6 * LB, d(0)), entry("waist", 38.0 * INCH, d(2))]


def build_with_tape():
    """A build: every site at 97 % of ideal, the shoulders at 93 %, measured 2 days ago."""
    tape = [e for e in scenarios.full_tape(H74, 0.97, 2) if e["metric"] != "shoulders"]
    shoulders = [e for e in scenarios.full_tape(H74, 0.93, 2) if e["metric"] == "shoulders"]
    return scenarios.build() + tape + shoulders


class StatusLineTest(unittest.TestCase):
    def test_a_cut_leads_with_the_waist(self):
        card = card_of(scenarios.mockup())
        self.assertEqual((card["bar"]["attention"], card["body"]["needs"]), (False, ""))
        self.assertEqual(card["quick"]["status"], "Waist: 3.1 in to your ideal")
        self.assertEqual(card["dropdown"]["status"], "Waist: 3.1 in to your ideal")

    def test_a_build_leads_with_the_waist_too(self):
        """D119 replaces D107's build line: the status is always the waist."""
        card = card_of(build_with_tape())
        self.assertEqual((card["bar"]["attention"], card["body"]["needs"]), (False, ""))
        self.assertTrue(card["quick"]["status"].startswith("Waist: "), card["quick"]["status"])

    def test_at_ideal(self):
        self.assertEqual(card_of(scenarios.at_ideal())["quick"]["status"], "Waist: at your ideal")

    def test_no_waist_yet(self):
        card = card_of(scenarios.build())
        self.assertEqual(card["quick"]["status"], "Measure your waist to start")

    def test_a_waist_and_no_weight(self):
        entries = scenarios.height_only() + [entry("waist", 36.0 * INCH, d(2))]
        card = card_of(entries)
        self.assertEqual(card["quick"]["status"], "Waist: 3.1 in to your ideal")
        self.assertEqual(card["bar"]["attention"], False)
        self.assertNotEqual(card["body"]["needs"], "")

    def test_a_waist_at_ideal_in_a_cut_says_so(self):
        from oracle_vitruvian import ideal

        waist = ideal(H74)["sites"]["waist"]
        entries = scenarios.height_only() + [
            entry("weight", 214.6 * LB, d(0)),
            entry("body_fat_pct", 19.0, d(10), "document"),
            entry("waist", waist, d(2)),
        ]
        self.assertEqual(card_of(entries)["quick"]["status"], "Waist: at your ideal")

    def test_metric(self):
        self.assertEqual(
            card_of(scenarios.mockup(), "--units", "metric")["quick"]["status"], "Waist: 7.8 cm to your ideal"
        )


class ScaleBodyFatTest(unittest.TestCase):
    """D144: body fat or lean mass from a scale import stays in the record, but the hover, the
    gaps and the brief use only the tape estimate or a measured scan report."""

    SCALE = [
        entry("body_fat_pct", 15.0, d(1), "apple_health", key="body_fat_pct|a"),
        entry("body_fat_pct", 14.0, d(0), "health_connect", key="health_connect|body_fat_pct|b"),
        entry("lean_mass", 82.0, d(1), "apple_health", key="lean_mass|a"),
    ]

    def test_the_card_is_as_if_the_scale_were_not_there(self):
        with_scale, without = card_of(estimate_cut() + self.SCALE), card_of(estimate_cut())
        self.assertEqual(with_scale["body"], without["body"])
        self.assertEqual(with_scale["quick"], without["quick"])
        self.assertTrue(with_scale["body"]["headline_source"].startswith("both estimated"), with_scale["body"])
        self.assertRegex(with_scale["quick"]["rows"][2]["note"], r"^estimate from your waist on \w{3} \d+$")

    def test_a_scan_is_used_and_a_later_scale_does_not_hide_it(self):
        scan = entry("body_fat_pct", 21.0, d(5), "document", doc={"sha256": "0" * 64, "name": "dexa.pdf"})
        card = card_of(estimate_cut() + [scan] + self.SCALE)
        self.assertEqual(card["body"]["body_fat"]["you"], "21.0%")
        self.assertTrue(card["body"]["headline_source"].startswith("both from your"), card["body"])

    def test_the_brief_and_the_record(self):
        import test_coach

        briefs = []
        for entries in (estimate_cut() + self.SCALE, estimate_cut()):
            home = helpers.new_home()
            helpers.write_index(home, entries)
            b = test_coach.save_profile(home)
            briefs.append({k: b.get(k) for k in ("body_fat", "gaps")})
            if len(briefs) == 1:
                from vitruvian import store

                kept, _ = store.Store(home).read_index()
                self.assertEqual(sum(e["source"] in ("apple_health", "health_connect") for e in kept), 3)
        self.assertEqual(briefs[0], briefs[1])
        self.assertIn("estimate", briefs[0]["body_fat"]["label"])


class HoverTest(unittest.TestCase):
    """D139: the hover is fixed. The waist line, then always Weight, Waist, Body fat (with its
    source line), then the next check-in. No ranked or changing site rows; the table is on Body."""

    ROWS = ["Weight", "Waist", "Body fat"]

    def test_weight_waist_body_fat_then_the_check_in(self):
        card = card_of(build_with_tape())
        q = card["quick"]
        self.assertNotIn("title", q)
        self.assertEqual(q["header"], {"you": "You", "ideal": "Ideal at 6′2″"})
        self.assertEqual([r["label"] for r in q["rows"]], self.ROWS)
        # D517: the weight says it is the 7-day average, as Body's row does
        self.assertEqual(
            [r["note"] for r in q["rows"]], ["7-day average (3 days)", "", "DEXA scan, Oct 27, and your weight since"]
        )
        self.assertEqual(q["lines"], [{"text": "Check-in due Nov 11", "attention": False}])
        self.assertEqual(q["footer"], "Click for actions · right-click for the menu")

    def test_a_far_site_never_joins_the_hover(self):
        """The shoulders at 93 % and the neck 12 % over stay on Body; the hover rows do not change."""
        from oracle_vitruvian import ideal

        sites = ideal(H74)["sites"]
        for entries in (
            build_with_tape(),
            scenarios.mockup() + [entry("neck", sites["neck"] + 2 * INCH, d(2))],
            scenarios.at_ideal(),
        ):
            self.assertEqual([r["label"] for r in card_of(entries)["quick"]["rows"]], self.ROWS)

    def test_the_rows_read_the_record(self):
        q = card_of(scenarios.mockup())["quick"]
        rows = {r["label"]: (r["you"], r["note"]) for r in q["rows"]}
        self.assertEqual(rows["Weight"], ("214.6 lb", ""))
        self.assertEqual(rows["Waist"], ("36.0 in", ""))
        self.assertEqual(rows["Body fat"], ("19.0%", "Measured, Oct 20"))

    def test_an_estimated_body_fat_says_estimate(self):
        q = card_of(estimate_cut())["quick"]
        bf = q["rows"][2]
        self.assertEqual(bf["label"], "Body fat")
        self.assertRegex(bf["note"], r"^estimate from your waist on \w{3} \d+$")

    def test_an_old_measurement_falls_to_the_estimate(self):
        bf = card_of(scenarios.dexa(29))["quick"]["rows"][2]
        self.assertEqual(bf["label"], "Body fat")
        self.assertRegex(bf["note"], r"^estimate from your waist on \w{3} \d+$")

    def test_nothing_measured_yet_is_a_dash(self):
        q = card_of(scenarios.height_only())["quick"]
        self.assertEqual([(r["label"], r["you"], r["note"]) for r in q["rows"]], [(n, "—", "") for n in self.ROWS])
        self.assertTrue(all(r["ideal"] != "—" for r in q["rows"]), "the ideal is known from the height alone")

    def test_no_height(self):
        q = card_of([])["quick"]
        self.assertEqual((q["header"], q["rows"]), (None, []))
        self.assertEqual(q["lines"], [{"text": "Enter your height to see your ideal.", "attention": False}])


class HonestGapsTest(unittest.TestCase):
    def test_measured(self):
        card = card_of(scenarios.mockup())
        head = {h["label"]: h["value"] for h in card["body"]["headline"]}
        self.assertEqual(head, {"Fat to lose": "12.8 lb", "Muscle to build": "5.1 lb"})
        self.assertEqual(card["body"]["headline_source"], "both from your Oct 20 measurement")

    def test_estimated(self):
        card = card_of(estimate_cut())
        head = card["body"]["headline"]
        self.assertEqual([h["label"] for h in head], ["Fat to lose", "Muscle to build"])
        for h in head:
            self.assertRegex(h["value"], r"^(about \d+ lb|none)$")
        self.assertEqual(card["body"]["headline_source"], "both estimated from your waist on Oct 28 and your weight")

    def test_the_source_is_said_once(self):
        """D111: one line under both headlines; the Body table's body-fat row does not repeat it.
        The hover, which has no headlines, keeps its own."""
        card = card_of(scenarios.dexa(3))
        self.assertEqual(card["body"]["headline_source"], "both from your Oct 27 measurement and your weight since")
        self.assertEqual(card["body"]["body_fat"]["note"], "")
        shown = json.dumps(card["body"], ensure_ascii=False)
        self.assertEqual(shown.count("Oct 27"), 1, shown)
        self.assertEqual(card_of(scenarios.height_only())["body"]["headline_source"], "")

    def test_the_method_in_the_user_s_words(self):
        from vitruvian import bodyfat

        self.assertEqual(bodyfat.method({"source": "document", "doc": {"name": "dexa-oct.pdf"}}), "DEXA scan")
        self.assertEqual(bodyfat.method({"source": "document", "orig": {"label": "Total Body Fat (DXA)"}}), "DEXA scan")
        self.assertEqual(bodyfat.method({"source": "document", "doc": {"name": "inbody.pdf"}}), "Measured")
        self.assertEqual(bodyfat.method({"source": "checkin"}), "Measured")

    def test_lean_to_gain_is_gone_from_the_user_s_card(self):
        for entries in (scenarios.mockup(), estimate_cut(), build_with_tape()):
            card = card_of(entries)
            shown = json.dumps({k: card[k] for k in ("quick", "body", "dropdown", "plan")}, ensure_ascii=False)
            self.assertNotIn("Lean to gain", shown)
            self.assertNotIn("lean to gain", shown)

    def test_the_brief_says_which_it_is(self):
        """D108, D121: the plan brief says whether the gaps rest on a measurement or the tape."""
        for entries, label, basis in (
            (scenarios.mockup(), "measured: measurement, 2026-10-20", "measured body fat"),
            (
                estimate_cut(),
                "estimate from waist and weight, on average about 3 points under a DEXA scan",
                "the tape estimate, on average about 3 points under a DEXA scan",
            ),
        ):
            home = helpers.new_home()
            helpers.write_index(home, entries)
            helpers.run(home, "plan-brief")
            with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
                b = json.load(f)
            self.assertEqual((b["body_fat"]["label"], b["gaps"]["basis"]), (label, basis))
            self.assertIn("muscle_to_build", b["gaps"])


class RecompositionTest(unittest.TestCase):
    """D109: "cut" never reads as "just diet"."""

    def test_body_shows_facts_only(self):
        """D137 replaces D93 and D109 on Body: no phase and no coaching line; the plan owns direction."""
        for entries in (scenarios.mockup(), build_with_tape(), scenarios.at_ideal()):
            body = card_of(entries)["body"]
            self.assertNotIn("phase", body)
            text = json.dumps(body)
            for word in ("Cut", "Build muscle", "Hold what you have", "Strength training"):
                self.assertNotIn(word, text)

    def test_the_coach_skill_says_so(self):
        with open(os.path.join(helpers.REPO, "agents", "skills", "vitruvian-coach", "SKILL.md"), encoding="utf-8") as f:
            skill = f.read()
        self.assertIn("A cut is a recomposition.", skill)
        self.assertIn("strength training and protein are part\n  of every cut", skill)
        self.assertIn("No schedule.", skill)
        self.assertNotIn("When they are ahead", skill)


class WaistInstructionTest(unittest.TestCase):
    def test_d123_the_waist_reads_plainly(self):
        """D123: at the navel, standing relaxed, end of a normal breath out; morning, fasted, same tape;
        the optional second reading stays."""
        card = card_of(scenarios.mockup())
        waist = next(s for s in card["checkin"]["sites"] if s["id"] == "waist")
        self.assertEqual(
            waist["instruction"],
            "At the navel, standing relaxed, at the end of a normal breath out. "
            "In the morning, fasted; same tape each time.",
        )
        self.assertEqual(waist["boxes"], ["Reading 1", "Reading 2 (optional)"])


if __name__ == "__main__":
    unittest.main()
