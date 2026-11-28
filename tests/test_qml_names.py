"""No local QML type may share a name with an omarchy-shell qs.Ui / qs.Commons type.

With `import qs.Ui`, the shell's type wins over a file beside it (found live
2026-10-30: qs.Ui's Dropdown replaced ours and the widget failed to load). The
lint stubs cannot see this, so this test reads the installed shell."""

import os
import unittest

import helpers

SHELL = os.path.join(os.environ.get("OMARCHY_PATH", "/usr/share/omarchy"), "shell")
# the entry points: BarWidget.qml's root IS qs.Ui's BarWidget; Panel.qml is loaded by path
ENTRY_POINTS = {"BarWidget", "Panel"}


def names(folder):
    return {n[:-4] for n in os.listdir(folder) if n.endswith(".qml")}


@unittest.skipUnless(os.path.isdir(os.path.join(SHELL, "Ui")), "needs the installed omarchy shell")
class QmlNamesTest(unittest.TestCase):
    def test_no_clash_with_the_shell(self):
        shell = names(os.path.join(SHELL, "Ui")) | names(os.path.join(SHELL, "Commons"))
        ours = names(os.path.join(helpers.REPO, "qml")) | names(os.path.join(helpers.REPO, "qml", "views"))
        self.assertEqual(sorted((ours - ENTRY_POINTS) & shell), [])

    def test_positive_control_the_shell_has_a_dropdown(self):
        self.assertIn("Dropdown", names(os.path.join(SHELL, "Ui")))


if __name__ == "__main__":
    unittest.main()
