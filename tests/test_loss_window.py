"""Round 35, A-3 (KNOWN, R30-A-5): the 5%-in-6-months line measured from a years-old weigh-in, so a man 100 kg three
years ago and 90 kg all this year read "down more than 5% in 6 months". The criterion is a loss over six to twelve
months (Gaddey and Holder 2021: "a 5% or greater loss of body weight in a six- to 12-month period"), so the reference
weigh-in is the latest one six to twelve months back, else the first within six. Every value is synthetic."""

import unittest

import helpers
import scenarios
from vitruvian import card, notes


def record_of(weights):
    entries = [helpers.entry("height", scenarios.H74, scenarios.d(2000), "onboarding")]
    entries += [helpers.entry("weight", kg, scenarios.d(n), "quick") for n, kg in weights]
    return card.Record(entries, scenarios.TODAY)


class WindowTest(unittest.TestCase):
    def test_a_years_old_weigh_in_is_no_reference(self):
        rec = record_of([(1100, 100.0)] + [(n, 90.0) for n in range(170, -1, -10)])
        self.assertFalse(notes.weight_loss_note(rec, scenarios.TODAY))

    def test_a_loss_within_the_window_still_raises_it(self):
        rec = record_of([(250, 100.0)] + [(n, 90.0) for n in range(170, -1, -10)])
        self.assertTrue(notes.weight_loss_note(rec, scenarios.TODAY))


class HighestInTheWindowTest(unittest.TestCase):
    """Round 40, A-3: the reference was one weigh-in at the six-month edge, so a loss after a gain was missed."""

    def test_a_loss_after_a_gain_raises_it(self):
        for pairs in ([(210, 92.0), (90, 100.0), (60, 97.0), (0, 92.5)], [(200, 95.0), (150, 100.0), (0, 94.4)]):
            with self.subTest(pairs=pairs):
                self.assertTrue(notes.weight_loss_note(record_of(pairs), scenarios.TODAY))

    def test_a_gain_alone_raises_nothing(self):
        self.assertFalse(notes.weight_loss_note(record_of([(150, 90.0), (0, 95.0)]), scenarios.TODAY))


if __name__ == "__main__":
    unittest.main()
