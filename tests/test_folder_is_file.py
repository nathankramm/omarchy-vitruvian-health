"""A Data folder that is a file says so (round 30, F-7). Pointed at a file, Vitruvian read no folder there and showed
an empty record and onboarding, as if the record were gone. The card now answers with what it is, and the window
shows that line, as it shows any failure the engine names. Every file is synthetic."""

import os
import unittest

import helpers
import scenarios


class FileTest(unittest.TestCase):
    def test_the_card_says_it_is_a_file(self):
        parent = os.path.dirname(helpers.new_home())
        os.makedirs(parent, exist_ok=True)
        path = os.path.join(parent, "vitruvian")
        with open(path, "w", encoding="utf-8") as f:
            f.write("not a folder\\n")
        card, code = helpers.run(path, "card")
        self.assertEqual(code, 1, card)
        self.assertIn("is a file, not a folder", card["error"])
        self.assertTrue(card["failure"])


@unittest.skipIf(helpers.AS_ROOT, helpers.PAST_MODES)
class UnreadableTest(unittest.TestCase):
    """Round 38, F-5: a folder Vitruvian can't open opened first-run setup, as if the record were gone."""

    def _home(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        return home

    def _says_so(self, home):
        card, code = helpers.run(home, "card")
        self.assertEqual(code, 1, card)
        self.assertIn("can't open its data folder", card["error"])
        self.assertTrue(card["failure"])
        self.assertNotIn("start_view", card)

    def test_a_folder_that_cant_be_opened_says_so(self):
        home = self._home()
        os.chmod(home, 0)
        self.addCleanup(os.chmod, home, 0o700)
        self._says_so(home)

    def test_a_folder_given_back_reads_again(self):
        home = self._home()
        os.chmod(home, 0)
        self.addCleanup(os.chmod, home, 0o700)
        self._says_so(home)
        os.chmod(home, 0o700)
        card, code = helpers.run(home, "card")
        self.assertEqual(code, 0, card)


if __name__ == "__main__":
    unittest.main()
