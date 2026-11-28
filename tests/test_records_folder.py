"""Records' "Your data" line and an import's line (round 46b, the README's records.png): the folder showed as
"/home/u/.local/share/" on one line and "vitruvian" on the next, and an import's line ran "Nov 27 Show all (2) ›"
with no separator. The folder is now said as a person reads it, from "~" under the home folder, and painted whole
(test_layout's path rule measures it at every width and zoom); Show all follows the line's own " · "."""

import os
import tempfile
import unittest

import helpers
from test_seamless import HAS_SHELL, NEEDS, journey, sample


def folder_shown(data, home):
    os.makedirs(data, exist_ok=True)
    return helpers.run(data, "card", env={"HOME": home})[0]["records"]["folder"]


class FolderAsReadTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        self.data = os.path.join(self.root, "you", ".local", "share", "vitruvian")

    def test_under_the_home_folder_it_starts_from_the_tilde(self):
        self.assertEqual(folder_shown(self.data, os.path.join(self.root, "you")), "~/.local/share/vitruvian")

    def test_a_home_folder_with_a_trailing_slash_reads_the_same(self):
        self.assertEqual(folder_shown(self.data, os.path.join(self.root, "you") + "/"), "~/.local/share/vitruvian")

    def test_anywhere_else_it_is_the_whole_path(self):
        self.assertEqual(folder_shown(self.data, os.path.join(self.root, "someone")), self.data)

    def test_a_home_folder_whose_name_starts_the_same_is_not_home(self):
        self.assertEqual(folder_shown(self.data, os.path.join(self.root, "yo")), self.data)

    def test_a_name_with_a_hyphen_stays_whole_on_its_line(self):
        """A word joiner after the hyphen: the line breaks only after a "/", never inside "my-records"."""
        data = os.path.join(self.root, "you", "my-records")
        os.makedirs(data)
        card = helpers.run(data, "card", env={"HOME": os.path.join(self.root, "you")}, raw=True)[0]
        self.assertEqual(card["records"]["folder"], "~/my-\u2060records")


# each line's painted texts, left to right, and whether they share one line
SOURCE_LINE = """
        { wait: "Imports" },
        function () {
            rig.allNamed("records-source").forEach(function (line, n) {
                var shown = [];
                rig.each(line, function (it) {
                    if (typeof it.text === "string" && it.text !== "" && rig.shownChain(it) && it.font !== undefined)
                        shown.push(it);
                });
                shown.sort(function (a, b) { return rig.xOf(a) - rig.xOf(b); });
                var y = shown.length ? shown[0].mapToItem(rig.win.contentItem, 0, 0).y : 0;
                rig.say("source_" + n, shown.map(function (it) { return rig.plainOf(it.text); }).join(" | "));
                rig.say("source_" + n + "_one_line", shown.every(function (it) {
                    return Math.abs(it.mapToItem(rig.win.contentItem, 0, 0).y - y) < 2;
                }));
            });
            var folder = rig.byName("records-folder");
            rig.say("folder_one_line", folder !== null && folder.lineCount === 1 && folder.wrapMode === Text.NoWrap);
            rig.say("folder_elide", folder !== null && folder.elide === Text.ElideMiddle);
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class PaintedTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = journey(sample(), "records", SOURCE_LINE)

    def test_show_all_follows_the_lines_own_separator(self):
        line = r"^Apple Health · last import \w{3} \d+ \| · \| Show all \(\d+\) ›$"
        self.assertRegex(self.m.get("source_0", ""), line)
        self.assertEqual(self.m.get("source_0_one_line"), "true")

    def test_the_folder_is_painted_on_one_line_and_elided_only_in_its_middle(self):
        self.assertEqual(self.m.get("folder_one_line"), "true")
        self.assertEqual(self.m.get("folder_elide"), "true")


if __name__ == "__main__":
    unittest.main()
