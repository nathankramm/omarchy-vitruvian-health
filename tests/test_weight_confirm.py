"""The bar's Log weight asks again for a second number (round 30, M19). After "Press Enter again to save" for 82, typing
108.5 saved it with no question, since the box stayed armed whatever it held. The confirmation now holds only for the
number it was about; the check-in already checks a site entered again."""

import unittest

import helpers


class ConfirmTest(unittest.TestCase):
    def test_only_the_number_asked_about_is_confirmed(self):
        with open(f"{helpers.REPO}/qml/BarDropdown.qml", encoding="utf-8") as f:
            text = f.read()
        self.assertIn("root.confirming && weightBox.text.trim() === root.confirmingText", text)
        at = text.index('result.status === "confirm"')
        self.assertIn("root.confirmingText = value;", text[at : text.index("}", at)])

    def test_the_engine_asks_without_confirm(self):
        home = helpers.new_home()
        out, code = helpers.run(home, "log-weight", "180.8", "lb")
        self.assertEqual(code, 0, out)
        out, _ = helpers.run(home, "log-weight", "108.5", "lb", today="2026-10-31")
        self.assertEqual(out.get("status"), "confirm", out)


if __name__ == "__main__":
    unittest.main()
