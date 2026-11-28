"""Round 35, G-2 (= R27-B6a): Remove's Restore vanished for good on leaving Records, and the window never said so: the
natural next click, Health, ran `forget`, deleted the stored copy and took the line away. Restore now stays a day after
the Remove, on any tab and across a closed window (as long as the stored copy is kept); then the line goes. Every
value is synthetic."""

import unittest

import helpers
import scenarios
import test_apple_health as ah
import test_seamless
from test_add import LIPIDS, start_add, write_proposal
from test_import_remove import hr


def removed_lines(card):
    out = []
    for g in card["records"]["groups"]:
        lines = g.get("lines", []) + g.get("more", [])
        lines += [ln for s in g.get("sources", []) for ln in s.get("runs", [])]
        out += [ln for ln in lines if ln.get("removed")]
    return out


class EngineTest(unittest.TestCase):
    def test_a_document_keeps_restore_for_a_day(self):
        home, rid = start_add()
        write_proposal(home, rid, LIPIDS)
        helpers.run(home, "proposal-check")
        helpers.run(home, "undo", rid)
        [line] = removed_lines(helpers.run(home, "card", today="2026-10-30")[0])
        self.assertTrue(line["restorable"], line)
        [line] = removed_lines(helpers.run(home, "card", today="2026-10-31")[0])
        self.assertFalse(line["restorable"], line)

    def test_an_import_run_too(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        helpers.run(home, "import-apple-health", ah.make_zip([hr(20, 60), hr(21, 60)]))
        card = helpers.run(home, "card")[0]
        run = next(ln for g in card["records"]["groups"] for s in g.get("sources", []) for ln in s["runs"])
        helpers.run(home, "undo", run["proposal"])
        [line] = removed_lines(helpers.run(home, "card")[0])
        self.assertTrue(line["restorable"], line)


STEPS = """
        { wait: "Lab reports" },
        function () { rig.clickItem(rig.allNamed("records-remove")[0]); },
        function () { rig.click("Yes", true); },
        { wait: "Removed" },
        function () { panel.go("health"); }, 1500,
        function () { rig.closeWindow(); }, 1500,
        function () { rig.show(); }, 2500,
        function () { panel.go("records"); }, 2000,
        function () { rig.say("back", rig.texts()); rig.click("Restore", true); },
        { gone: "Removed" },
        function () { rig.say("restored", rig.texts()); },
"""


@unittest.skipUnless(test_seamless.HAS_SHELL, test_seamless.NEEDS)
class WindowTest(unittest.TestCase):
    def test_restore_is_there_after_a_tab_and_a_closed_window(self):
        home, rid = start_add()
        write_proposal(home, rid, LIPIDS)
        helpers.run(home, "proposal-check")
        m = test_seamless.journey(home, "records", STEPS)
        self.assertNotIn("miss", m)
        self.assertIn("Removed", m.get("back", ""), m)
        self.assertNotIn("Removed", m.get("restored", "Removed"), m)


if __name__ == "__main__":
    unittest.main()
