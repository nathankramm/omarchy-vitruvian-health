"""Round 64, item 4b: tools/every-view.sh, every view offscreen for three synthetic people at the usual size and at
760 px, through tools/ipc-bench.sh, and Add's memory warning through tools/journey-bench.sh. Read, never run here (a
whole run takes minutes; tests/test_live_kit.py runs the bench it calls): its people, its widths, its stand-ins for the
local model, and where it writes. And tools/sample_fixture.py --near, its near-ideal person. All synthetic."""

import os
import re
import subprocess
import sys
import tempfile
import unittest

import helpers

TOOL = os.path.join(helpers.REPO, "tools", "every-view.sh")


def script():
    with open(TOOL, encoding="utf-8") as f:
        return "\n".join(line for line in f.read().splitlines() if not line.lstrip().startswith("#"))


class EveryViewTest(unittest.TestCase):
    def test_three_people_at_both_widths_and_one_light(self):
        text = script()
        self.assertIn("for width in 1100 760; do", text)
        for person in ("first-run -", 'mid-journey "$work/mid-journey"', 'near-ideal "$work/near-ideal"'):
            with self.subTest(person):
                self.assertIn(f"  one {person} " + '"$width"', text)
        self.assertIn('one mid-journey-light "$work/mid-journey" 1100', text)
        self.assertIn('sample_fixture.py "$work/mid-journey" --audit', text)
        self.assertIn('sample_fixture.py "$work/near-ideal" --near', text)

    def test_the_local_model_is_a_stand_in_short_of_memory(self):
        text = script()
        self.assertIn("tests/standin_models.py", text)
        self.assertIn("export VITRUVIAN_MODELS_BIN=$work/models/bin", text)
        self.assertIn("MemAvailable:   %d kB\\n' $((12 * 1024 * 1024))", text)
        self.assertIn('"ram_gib": 19.2', text)
        self.assertNotIn("omarchy models start", text)

    def test_the_memory_picture_lays_the_windows_color_under_it(self):
        """A grab leaves out the window's color: round 64's first add-memory.png was pale on a viewer's white."""
        text = script()
        under = text.index('anchors.fill: parent }", top, "backdrop").color = rig.win.color')
        self.assertLess(under, text.index('rig.shot("@SHOT@")'))

    def test_it_writes_only_its_out_folder_and_its_scratch(self):
        text = script()
        for target in re.findall(r"(?<![<2&-])>\s*(\S+)", text):
            with self.subTest(target):
                self.assertRegex(target, r'^"\$(work|out|dir)/|^/dev/null$|^&[12];?$')
        self.assertIn("trap 'rm -rf \"$work\"' EXIT", text)
        self.assertNotIn("sample-mode", text)
        self.assertNotIn(".local/share", text)


class NearIdealTest(unittest.TestCase):
    def test_his_waist_is_close_and_every_site_but_two_at_its_ideal(self):
        out = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "near")
        tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
        # made for the day the suite's card reads
        subprocess.run(
            [sys.executable, "-B", tool, out, "--near", "--today", "2026-10-30"], check=True, capture_output=True
        )
        card, _ = helpers.run(out, "card")
        self.assertEqual(card["quick"]["status"], "Waist: 0.7 in to your ideal")
        rows = {r["label"]: r for r in card["quick"]["rows"]}
        self.assertEqual(rows["Waist"]["you"], "33.6 in")
        # his weight near steady: no weight loss line, and a little fat to lose (round 64's first shots read "none")
        self.assertEqual([n for n in card["body"]["notes"] if "down more than 5%" in n], [])
        fat = next(h for h in card["body"]["headline"] if h["id"] == "fat")
        self.assertNotEqual(fat["value"], "none")


if __name__ == "__main__":
    unittest.main()
