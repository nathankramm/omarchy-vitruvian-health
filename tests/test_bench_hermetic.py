"""Every offscreen window a bench starts leaves the desktop's Qt platform theme out (round 72): Omarchy now sets
QT_QPA_PLATFORMTHEME=qtengine, whose engine, in a bench's scratch home, finds no config and logs two warnings, so
test_live_kit's "the window logs no warning" failed on every tree. A bench's window is offscreen and themed from the
fixtures; it needs nothing of the desktop's."""

import glob
import os
import re
import unittest

import helpers

LAUNCH = re.compile(r"^env -u WAYLAND_DISPLAY\b.*$", re.MULTILINE)


class HermeticTest(unittest.TestCase):
    def test_every_bench_launch_unsets_the_platform_theme(self):
        launches = 0
        for path in sorted(glob.glob(os.path.join(helpers.REPO, "tools", "*.sh"))):
            with open(path, encoding="utf-8") as f:
                for line in LAUNCH.findall(f.read()):
                    launches += 1
                    with self.subTest(bench=os.path.basename(path)):
                        self.assertIn("-u QT_QPA_PLATFORMTHEME", line)
        self.assertGreaterEqual(launches, 13)


if __name__ == "__main__":
    unittest.main()
