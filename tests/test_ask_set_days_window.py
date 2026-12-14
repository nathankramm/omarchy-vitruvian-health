"""Ask your agent's change of the training days in the real window (round 70): one prompt under the header on every
tab, "Your agent changed Your setup: 4 days a week, Monday to Thursday." with Undo and Keep as buttons; Undo puts the
days back and says so, Keep takes the line away, and no key answers it. Offscreen, real clicks."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

TITLE = "Your agent changed Your setup:"
DETAILS = "4 days a week, Monday to Thursday."
SHOWN = f'{{ wait: "{TITLE}" }},'


def changed(data):
    """A copy of the sample whose Your setup an Ask changed from 3 days a week to Monday to Thursday."""
    out = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
    shutil.copytree(data, out)
    path = os.path.join(out, "training-profile.json")
    with open(path, encoding="utf-8") as f:
        setup = json.load(f)
    setup.update({"days_per_week": 4, "weekdays": ["mon", "tue", "wed", "thu"]})
    with open(path, "w", encoding="utf-8") as f:
        json.dump(setup, f)
    note = {
        "format": 1,
        "request_id": "01ASKSETDAYSWINDOW00000000",
        "at": "2026-12-13T09:00:00-06:00",
        "before": {"days_per_week": 3, "weekdays": []},
        "after": {"days_per_week": 4, "weekdays": ["mon", "tue", "wed", "thu"]},
    }
    with open(os.path.join(out, "setup-change.json"), "w", encoding="utf-8") as f:
        json.dump(note, f)
    return out


def seen(tag):
    return f"""
        function () {{
            var p = rig.byName("setup-change");
            rig.say("{tag}", p !== null && p.visible);
            var go = rig.byName("setup-change-go"), keep = rig.byName("setup-change-cancel");
            var said = function (b) {{ return b !== null && b.visible ? b.text : ""; }};
            rig.say("{tag}_buttons", said(go) + "|" + said(keep));
            rig.say("{tag}_title", p !== null ? (rig.byText("{TITLE}", true) !== null) : false);
            rig.say("{tag}_details", p !== null ? (rig.byText("{DETAILS}", true) !== null) : false);
        }},
"""


TAB = 'function () {{ rig.click("{tab}", true); }}, 800,'


@unittest.skipUnless(HAS_SHELL, NEEDS)
class LineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = changed(sample())

    def test_on_every_tab(self):
        steps = SHOWN + seen("body")
        for tab in ("Health", "Plan", "Records"):
            steps += TAB.format(tab=tab) + seen(tab.lower())
        m = journey(self.data, "body", steps)
        self.assertNotIn("miss", m)
        for tab in ("body", "health", "plan", "records"):
            with self.subTest(tab=tab):
                self.assertEqual(m[tab], "true", m)
                self.assertEqual(m[f"{tab}_buttons"], "Undo|Keep", m)
                self.assertEqual((m[f"{tab}_title"], m[f"{tab}_details"]), ("true", "true"), m)

    def test_undo_says_the_days_are_back(self):
        steps = (
            SHOWN
            + 'function () { rig.clickItem(rig.byName("setup-change-go")); },'
            + '{ wait: "Your setup is back to 3 days a week." },'
            + '{ gone: "'
            + TITLE
            + '" },'
            + seen("after")
        )
        m = journey(changed(sample()), "plan", steps)
        self.assertNotIn("miss", m)
        self.assertEqual(m["after"], "false", m)

    def test_keep_takes_it_away(self):
        keep = 'function () { rig.clickItem(rig.byName("setup-change-cancel")); },'
        steps = SHOWN + keep + '{ gone: "' + TITLE + '" },'
        m = journey(changed(sample()), "plan", steps + seen("after"))
        self.assertNotIn("miss", m)
        self.assertEqual(m["after"], "false", m)

    def test_undo_ends_nothing_has_changed(self):
        """Beside Make a plan, "Nothing has changed since your plan was written." holds only until Your setup changes:
        an Undo takes it away, and the Plan tab says the setup changed (the round's own shots)."""
        current = "Nothing has changed since your plan was written."
        steps = (
            SHOWN
            + 'function () { rig.clickItem(rig.byName("plan-make")); },'
            + '{ wait: "'
            + current
            + '" },'
            + 'function () { rig.clickItem(rig.byName("setup-change-go")); },'
            + '{ wait: "Your setup is back to 3 days a week." },'
            + "1500,"
            + 'function () { var r = rig.byText("'
            + current
            + '", true); rig.say("current", r !== null && rig.shownChain(r)); },'
            + 'function () { rig.say("changed", rig.byText("Your setup changed", true) !== null); },'
        )
        try:
            data = sample("--days")
        except subprocess.CalledProcessError as e:
            self.fail(f"no Monday-to-Thursday sample: {e.stdout!r}")
        m = journey(data, "plan", steps)
        self.assertNotIn("miss", m)
        self.assertEqual((m["current"], m["changed"]), ("false", "true"), m)

    def test_no_key_answers_it(self):
        steps = SHOWN + "function () { rig.enter(); }, 600, function () { rig.esc(); }, 600," + seen("after")
        m = journey(changed(sample()), "body", steps)
        self.assertNotIn("miss", m)
        self.assertEqual(m["after"], "true", m)


if __name__ == "__main__":
    unittest.main()
