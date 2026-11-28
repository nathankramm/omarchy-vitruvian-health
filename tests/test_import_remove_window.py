"""Records' Remove and Restore for an import run in the real window, with real clicks (round 26, item 0)."""

import unittest

import helpers
import scenarios
import test_apple_health as ah
import test_seamless
from test_import_remove import hr


@unittest.skipUnless(test_seamless.HAS_SHELL, test_seamless.NEEDS)
class RecordsWindowTest(unittest.TestCase):
    """The window, with real clicks: Show all opens the runs, Remove asks, Yes leaves "Removed · Restore", Restore."""

    @classmethod
    def setUpClass(cls):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        helpers.run(home, "import-apple-health", ah.make_zip([hr(20, 60), hr(21, 60)]))
        helpers.run(home, "import-apple-health", ah.make_zip([hr(21, 68), hr(22, 68)]))
        steps = """
        { wait: "last import" },
        function () { rig.say("closed", rig.allNamed("records-line").length); rig.click("Show all (2)"); },
        { until: function () { return rig.allNamed("records-remove").length >= 2; } },
        function () { rig.say("open", rig.texts()); rig.clickItem(rig.allNamed("records-remove")[0]); },
        function () { rig.click("Yes", true); },
        { wait: "Removed" },
        function () { rig.say("removed", rig.texts()); rig.click("Restore", true); },
        { gone: "Removed" },
        function () { rig.say("restored", rig.texts()); },
        """
        cls.m = test_seamless.journey(home, "records", steps)

    def test_show_all_lists_the_runs(self):
        self.assertNotIn("miss", self.m)
        # the import runs wait behind Show all; the two lines shown are the record's typed values (round 33, M15)
        self.assertEqual(self.m["closed"], "2")
        self.assertIn("Apple Health · last import Oct 30", self.m["open"])
        self.assertIn("Oct 30 | 2 values | export.zip | Remove", self.m["open"])

    def test_remove_then_restore(self):
        self.assertIn("Oct 30 | 2 values | export.zip | Removed | Restore", self.m["removed"])
        self.assertNotIn("Removed", self.m["restored"])


if __name__ == "__main__":
    unittest.main()
