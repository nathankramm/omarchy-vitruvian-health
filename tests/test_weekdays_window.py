"""Which days in the real window (round 70): Your setup shows a quiet "Which days ›" until the days are set, then a chip
a day and Clear; the person sets and clears them, and the Plan tab's setup line says them. Offscreen, real clicks."""

import json
import os
import shutil
import tempfile
import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

FORM = '{ wait: "Where you train" },'
SAY = """
        function () {
            rig.say("link", rig.byText("Which days ›", true) !== null);
            rig.say("chips", rig.byName("weekdays") !== null);
            var on = [];
            ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].forEach(function (d) {
                var t = rig.byText(d, true);
                if (t !== null && t.parent.selected) on.push(d);
            });
            rig.say("on", on.join(","));
            rig.say("clear", rig.byText("Clear", true) !== null);
        },
"""
LINE = 'function () { rig.say("line", rig.texts()); },'


def with_days(data, days):
    """A copy of the sample whose Your setup names `days`."""
    out = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
    shutil.copytree(data, out)
    path = os.path.join(out, "training-profile.json")
    with open(path, encoding="utf-8") as f:
        setup = json.load(f)
    setup["weekdays"] = days
    with open(path, "w", encoding="utf-8") as f:
        json.dump(setup, f)
    return out


@unittest.skipUnless(HAS_SHELL, NEEDS)
class WhichDaysTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = sample()

    def test_never_asked_for_until_opened(self):
        m = journey(self.data, "setup", FORM + SAY)
        self.assertNotIn("miss", m)
        self.assertEqual((m["link"], m["chips"], m["on"], m["clear"]), ("true", "false", "", "false"), m)

    def test_the_person_sets_them(self):
        picks = "".join(f'function () {{ rig.click("{d}", true); }}, 300,' for d in ("Thu", "Mon", "Tue", "Wed"))
        steps = (
            FORM
            + 'function () { rig.click("Which days ›", true); }, 400,'
            + picks
            + SAY
            + 'function () { rig.click("Save", true); }, { wait: "Monday to Thursday" },'
            + LINE
        )
        m = journey(self.data, "setup", steps)
        self.assertNotIn("miss", m)
        self.assertEqual((m["chips"], m["on"], m["clear"]), ("true", "Mon,Tue,Wed,Thu", "true"), m)
        self.assertIn("4 days a week, Monday to Thursday", m["line"])

    def test_once_set_they_show_and_clear(self):
        data = with_days(self.data, ["mon", "tue", "wed", "thu"])
        steps = (
            FORM
            + SAY
            + 'function () { rig.click("Clear", true); }, 400,'
            + SAY.replace('"on"', '"on_after"').replace('"chips"', '"chips_after"')
            + 'function () { rig.click("Save", true); }, { gone: "Where you train" }, 1500,'
            + LINE
        )
        m = journey(data, "setup", steps)
        self.assertNotIn("miss", m)
        self.assertEqual((m["link"], m["on"]), ("false", "Mon,Tue,Wed,Thu"), m)
        self.assertEqual((m["chips_after"], m["on_after"]), ("true", ""), m)
        self.assertIn("4 days a week", m["line"])
        self.assertNotIn("Monday", m["line"])


if __name__ == "__main__":
    unittest.main()
