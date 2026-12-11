"""Round 63, item B: the weight loss line and its effort hold showed for a cut the person chose, with fat to lose, at a
pace the sources hold safe, so the plan was held back for a loss that was the plan's own aim. The line now shows for a
loss of more than 5% in 6 months only with no fat to lose (the waist or body fat at or under its ideal) or at a pace
faster than about 1% of body weight a week over the last 4 weeks (Garthe et al. 2011; Aragon et al. 2017). Body,
Health and the plan's brief read one list, so they agree. Every value is synthetic."""

import datetime as dt
import os
import unittest

import helpers
import scenarios
from scenarios import d
from test_coach import read, run_coach
from vitruvian import card, notes, read_yourself, store

# 6'2": the waist's ideal is 0.445 × 188 cm = 83.7 cm
WAIST_OVER = 96.0
WAIST_AT = 82.0


def slow_cut(start_kg=100.0, end_kg=93.0, days=180):
    """A weigh-in a week from 100 kg to 93 kg over 26 weeks: 7% in 6 months, about 0.27% a week."""
    weeks = days // 7
    return {days - 7 * w: round(start_kg - (start_kg - end_kg) * w / weeks, 1) for w in range(weeks + 1)}


def fast_cut():
    """100 kg for five months, then 94.5 kg 4 weeks on: 5.5% in 4 weeks, about 1.4% a week."""
    out = {n: 100.0 for n in range(180, 27, -7)}
    out.update({21: 98.6, 14: 97.2, 7: 95.8, 2: 94.6, 1: 94.5, 0: 94.5})
    return out


def home_of(weights, waist, body_fat=None):
    home = helpers.new_home()
    entries = scenarios.height_only() + scenarios.weights(weights) + [helpers.entry("waist", waist, d(2))]
    if body_fat is not None:
        entries.append(helpers.entry("body_fat_pct", body_fat, d(3), "document"))
    helpers.write_index(home, entries)
    return home


def shown(home):
    """(Body's doctor lines, the plan brief's ids, whether the plan's read-it-yourself line holds the effort)."""
    c, _ = helpers.run(home, "card")
    _, b = run_coach(home)
    v = card.View(store.Store(home), dict(os.environ), "us", scenarios.TODAY, dt.datetime.now(dt.UTC))
    holds = read_yourself.hold_names(v, read(home, "training-profile.json"))
    return c["body"]["notes"], [n["id"] for n in b["health_notes"]], read_yourself.NOTE_HOLDS["weight_loss"] in holds


class LossPaceTest(unittest.TestCase):
    def test_a_cut_at_a_safe_pace_with_fat_to_lose_shows_nothing(self):
        body, brief_ids, held = shown(home_of(slow_cut(), WAIST_OVER))
        self.assertNotIn(notes.WEIGHT_NOTE, body)
        self.assertNotIn("weight_loss", brief_ids)
        self.assertFalse(held)

    def test_the_same_loss_at_or_under_the_ideal_shows_the_line_and_the_hold(self):
        for waist, body_fat in ((WAIST_AT, None), (WAIST_OVER, 10.0)):
            with self.subTest(waist=waist, body_fat=body_fat):
                body, brief_ids, held = shown(home_of(slow_cut(), waist, body_fat))
                self.assertIn(notes.WEIGHT_NOTE, body)
                self.assertIn("weight_loss", brief_ids)
                self.assertTrue(held)

    def test_a_waist_at_its_ideal_is_no_fat_to_lose_whatever_the_body_fat(self):
        """Either one at or under its ideal is enough: a scan's 20% with the waist at its ideal still shows both."""
        body, brief_ids, held = shown(home_of(slow_cut(), WAIST_AT, 20.0))
        self.assertIn(notes.WEIGHT_NOTE, body)
        self.assertIn("weight_loss", brief_ids)
        self.assertTrue(held)

    def test_with_no_waist_and_no_body_fat_the_line_shows(self):
        """Nothing says there is fat to lose, so the loss is read as no cut: the safe direction."""
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only() + scenarios.weights(slow_cut()))
        c, _ = helpers.run(home, "card")
        self.assertIn(notes.WEIGHT_NOTE, c["body"]["notes"])

    def test_a_fast_pace_shows_both_with_fat_to_lose(self):
        body, brief_ids, held = shown(home_of(fast_cut(), WAIST_OVER))
        self.assertIn(notes.WEIGHT_NOTE, body)
        self.assertIn("weight_loss", brief_ids)
        self.assertTrue(held)


class PaceTest(unittest.TestCase):
    def record(self, weights):
        entries = scenarios.height_only() + scenarios.weights(weights)
        return card.Record(entries, scenarios.TODAY)

    def test_the_pace_is_about_one_percent_a_week_over_four_weeks(self):
        for lost, fast in ((3.9, False), (4.2, True)):
            with self.subTest(lost=lost):
                weights = {28: 100.0, 27: 100.0, 26: 100.0, 2: 100.0 - lost, 1: 100.0 - lost, 0: 100.0 - lost}
                self.assertEqual(notes.fast_pace(self.record(weights), scenarios.TODAY), fast)

    def test_with_no_weigh_in_near_four_weeks_back_the_nearest_measures_it(self):
        """A fast loss is never left unmeasured (round 63): 10 kg since a weigh-in 7 weeks back is about 1.4% a week,
        10 kg since one 60 days back about 1.2%; 4 kg since one 60 days back is about 0.5%."""
        for weights, fast in (
            ({50: 100.0, 2: 90.0, 1: 90.0, 0: 90.0}, True),
            ({60: 100.0, 1: 90.0, 0: 90.0}, True),
            ({60: 100.0, 1: 96.0, 0: 96.0}, False),
        ):
            with self.subTest(weights=weights):
                self.assertEqual(notes.fast_pace(self.record(weights), scenarios.TODAY), fast)

    def test_the_weigh_in_nearest_four_weeks_back_measures_it(self):
        """An older weigh-in never slows the pace the last 4 weeks show."""
        weights = {150: 100.5, 28: 100.0, 27: 100.0, 26: 100.0, 2: 95.8, 1: 95.8, 0: 95.8}
        self.assertTrue(notes.fast_pace(self.record(weights), scenarios.TODAY))

    def test_a_pace_is_measured_over_a_week_or_more(self):
        """A weigh-in 6 days back measures no pace; one 7 days back does: 2 kg in that week is 2% a week."""
        for back, fast in ((6, False), (7, True)):
            with self.subTest(back=back):
                weights = {back: 100.0, 0: 98.0}
                self.assertEqual(notes.fast_pace(self.record(weights), scenarios.TODAY), fast)

    def test_a_gain_is_no_pace(self):
        weights = {28: 90.0, 0: 95.0}
        self.assertFalse(notes.fast_pace(self.record(weights), scenarios.TODAY))


class SourcesTest(unittest.TestCase):
    """The pace is a new threshold: two peer-reviewed sources, one from 2016 or later, in Definitions' Weight entry
    and the README, and the line's rule said where Weight says why it is tracked."""

    def test_weight_cites_both_and_says_the_rule(self):
        from vitruvian import reference

        own = reference.sources()["metrics"]["weight"]
        self.assertEqual([c["pmid"] for c in own["citations"]], ["21558571", "28630601"])
        self.assertTrue(any(c["year"] >= 2016 for c in own["citations"]))
        self.assertIn("more than about 1% of your body weight a week", own["why"])
        with open(os.path.join(helpers.REPO, "README.md"), encoding="utf-8") as f:
            readme = f.read()
        garthe = "Garthe et al., *Int J Sport Nutr Exerc Metab* 2011;21:97"
        for needle in (garthe, "Aragon et al.", "*JISSN* 2017;14:16"):
            self.assertIn(needle, readme)

    def test_definitions_paints_them_under_weight(self):
        c, _ = helpers.run(home_of(slow_cut(), WAIST_OVER), "card")
        row = next(r for g in c["reference"]["groups"] for r in g["rows"] if r["id"] == "weight")
        self.assertIn("PMID 21558571", row["evidence"])
        self.assertIn("PMID 28630601", row["evidence"])


if __name__ == "__main__":
    unittest.main()
