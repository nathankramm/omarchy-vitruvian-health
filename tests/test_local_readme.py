"""The README's Reading documents with the local model (round 68, the marketplace review of 0.1.13): Vitruvian never
stops the local model by itself; the window offers Stop the local model, which stops it only at the person's click, for
every app that uses it. And it says where a local read goes: nowhere from a model on this computer, and to the paired
computer that runs it over the network (round 75, the marketplace review of 0.1.20)."""

import unittest

from test_ask_readme import flat, readme, section

HEADING = "### Reading documents with the local model"


class LocalModelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = readme()
        # a README before round 75 names the section otherwise: each test fails on its sentence, and none raises
        cls.text = flat(section(text, HEADING)) if HEADING + "\n" in text else ""

    def test_never_by_itself(self):
        self.assertIn("Vitruvian never stops the local model by itself.", self.text)

    def test_the_button_stops_it_only_at_the_click_for_every_app(self):
        self.assertIn("offers **Stop the local model**.", self.text)
        click = "It stops the model only when you click it, at that moment, and for every app that uses the model"
        self.assertIn(click, self.text)

    def test_what_the_window_says(self):
        still = "The local model (Qwen3 30B) is still running on this computer and holding about 20 GB of memory."
        self.assertIn(still, self.text)
        self.assertIn(
            "This computer ran short of memory, so Vitruvian stopped waiting for this read. Nothing from it was saved.",
            self.text,
        )

    def test_where_a_read_goes(self):
        self.assertIn("Read with a local model on this computer, a document never leaves it.", self.text)
        self.assertIn("Local model (Qwen3 30B) on den", self.text)
        self.assertIn(
            "Each document then goes to that computer over your network, and nothing goes to a provider.", self.text
        )
        changes = "if either changes before you answer, nothing is sent and Vitruvian asks again"
        self.assertIn(changes, self.text)

    def test_what_leaves_your_computer_names_the_paired_one(self):
        leaves = flat(section(readme(), "### What leaves your computer"))
        self.assertIn("or, when the local model runs on another of your computers, to that computer.", leaves)
        self.assertIn("A local model on a paired computer gets it over your network.", leaves)
        self.assertIn("Ask the local model (Qwen3 30B) on this computer?", leaves)

    def test_the_readmes_words_are_the_windows(self):
        """Each name the README quotes is what the engine says for it."""
        whole = flat(readme())
        quoted = {
            ("label", "qwen3-30b-a3b"): "Local model (Qwen3 30B) on this computer",
            ("label", "den/qwen3-30b-a3b"): "Local model (Qwen3 30B) on den",
            ("full", "qwen3-30b-a3b"): "the local model (Qwen3 30B) on this computer",
        }
        for words in quoted.values():
            self.assertIn(words, whole)
        still = "The local model (Qwen3 30B) is still running on this computer and holding about 20 GB of memory."
        self.assertIn(still, whole)
        # after the README, so a README without them fails here rather than at an import
        from vitruvian import local_offer, local_words

        for (how, model), words in quoted.items():
            self.assertEqual(getattr(local_words, how)(model, "Qwen3 30B"), words)
        said = local_offer.AFTER.format(model="The local model (Qwen3 30B)", gb=20)
        self.assertEqual(said.replace("\u00a0", " "), still)

    def test_no_stop_of_its_own_is_described(self):
        for old in ("stops the model if it started it", "only ever stops", "The local model was stopped", "left it on"):
            self.assertNotIn(old, self.text)


if __name__ == "__main__":
    unittest.main()
