"""The README's Reading documents on this computer (round 68, the marketplace review of 0.1.13): Vitruvian never
stops the local model by itself; the window offers Stop the local model, which stops it only at the person's click, for
every app that uses it."""

import unittest

from test_ask_readme import flat, readme, section


class LocalModelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = flat(section(readme(), "### Reading documents on this computer"))

    def test_never_by_itself(self):
        self.assertIn("Vitruvian never stops the local model by itself.", self.text)

    def test_the_button_stops_it_only_at_the_click_for_every_app(self):
        self.assertIn("offers **Stop the local model**.", self.text)
        click = "It stops the model only when you click it, at that moment, and for every app that uses the model"
        self.assertIn(click, self.text)

    def test_what_the_window_says(self):
        self.assertIn("The local model is still running and holding about 20 GB of memory.", self.text)
        self.assertIn(
            "This computer ran short of memory, so Vitruvian stopped waiting for this read. Nothing from it was saved.",
            self.text,
        )

    def test_no_stop_of_its_own_is_described(self):
        for old in ("stops the model if it started it", "only ever stops", "The local model was stopped", "left it on"):
            self.assertNotIn(old, self.text)


if __name__ == "__main__":
    unittest.main()
