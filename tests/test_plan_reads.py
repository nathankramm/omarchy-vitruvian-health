"""Round 36, the owner's Plan tab notes (2026-11-16: "it kind of gets all mixed together when you read it"; "and all
say don't have this rather only coming up when hovering"): section headings are small labels like "DAY 1", so a day's
title is the largest text; a faint rule parts the days; habits are short bullets; Food is two lines, protein then
energy; "Don't have this" shows only over its row or with Tab on it, and Definitions says so once. Offscreen, on the
sample."""

import unittest

import helpers  # noqa: F401  (the guard and the engine's path)
from test_seamless import HAS_SHELL, NEEDS, journey, sample
from vitruvian import reference, views_plan


class EngineTest(unittest.TestCase):
    def test_food_in_two_lines(self):
        food = "Protein 150–205 g a day, 40–50 g a meal across 4 meals. Eat about what holds your weight steady."
        self.assertEqual(
            views_plan.food_lines(food),
            ["Protein 150–205 g a day, 40–50 g a meal across 4 meals.", "Eat about what holds your weight steady."],
        )
        self.assertEqual(
            views_plan.food_lines("Eat about what holds your weight steady."),
            ["Eat about what holds your weight steady."],
        )

    def test_definitions_say_rows_offer_it(self):
        self.assertIn("Don't have this", reference.ROWS)


STEPS = """
        function () { panel.go("plan"); }, 3500,
        function () {
            var v = rig.view();
            var labels = 0, small = true, title = rig.byName("plan-day-title");
            var names = ["Progression", "Habits", "Food", "Summary", "Written by your agent"];
            rig.each(rig.win.contentItem, function (it) {
                if (names.indexOf(it.text) < 0 || !rig.shownChain(it)) return;
                labels += 1;
                var caps = it.font.capitalization === Font.AllUppercase;
                if (!(caps && it.font.pixelSize < title.font.pixelSize)) small = false;
            });
            rig.say("labels", labels);
            rig.say("small", small);
            rig.say("bullets", rig.allNamed("plan-habit-bullet").length);
            rig.say("food_lines", panel.card.plan.food_lines.length);
            var shown = 0;
            rig.allNamed("gear-link").forEach(function (l) { if (l.opacity > 0) shown += 1; });
            rig.say("links_shown", shown);
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class TabTest(unittest.TestCase):
    def test_it_reads_cleanly(self):
        m = journey(sample(), "plan", STEPS, width=1280)
        self.assertGreaterEqual(int(m["labels"]), 4)
        self.assertEqual(m["small"], "true")
        self.assertGreater(int(m["bullets"]), 0)
        self.assertEqual(m["food_lines"], "2")
        self.assertEqual(m["links_shown"], "0")


if __name__ == "__main__":
    unittest.main()
