"""Onboarding names its units and where to change them (round 28, review #27). Every file is synthetic."""

import os
import tempfile
import unittest
import zipfile

import helpers
import scenarios

PDF = b"%PDF-1.4\n% a synthetic lab report\n"


def folder():
    return tempfile.mkdtemp(prefix="lows-", dir=os.environ["VITRUVIAN_HOME"])


def home():
    h = helpers.new_home()
    helpers.write_index(h, scenarios.mockup())
    return h


def zipped(members, method=zipfile.ZIP_DEFLATED):
    path = os.path.join(folder(), "labs.zip")
    with zipfile.ZipFile(path, "w", method) as z:
        for name, data in members.items():
            z.writestr(name, data)
    return path


class UnitsLineTest(unittest.TestCase):
    """Review #27, its second half: onboarding says which units it uses and where to change them."""

    def test_it_names_the_units_and_the_setting(self):
        for units, words in (("us", "Units: US (feet, inches, pounds)"), ("metric", "Units: metric (centimeters")):
            with self.subTest(units=units):
                line = helpers.run(helpers.new_home(), "--units", units, "card")[0]["onboarding"]["units_line"]
                self.assertTrue(line.startswith(words), line)
                self.assertIn("bar widget's settings", line)

    def test_onboarding_paints_it(self):
        with open(os.path.join(helpers.REPO, "qml", "views", "Onboarding.qml"), encoding="utf-8") as f:
            self.assertIn("root.facts.units_line", f.read())


if __name__ == "__main__":
    unittest.main()
