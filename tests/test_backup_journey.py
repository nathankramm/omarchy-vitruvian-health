"""Back up and Restore from a backup in Records, with real clicks and keys (round 34, item 5): Back up says where the
zip went in one line beside it and opens nothing; Restore from a backup lists what it found and what each holds; Restore
asks in place, Esc and No take the question back, Yes restores and says where the record before it went. The view
keeps the layout rules (D194). Offscreen, through tools/journey-bench.sh, on the standard sample."""

import unittest

from test_layout import RULES
from test_seamless import HAS_SHELL, NEEDS, journey, sample

STEPS = """
    { wait: "Your data" },
    function () { rig.clickItem(rig.byName("backup")); }, 1500,
    function () {
        rig.say("saved", rig.byName("backup-result").children[0].text);
        rig.clickItem(rig.byName("find-backups"));
    }, 1500,
    function () {
        rig.say("found", rig.allNamed("backup-found").length);
        var one = rig.byName("backup-found");
        rig.say("held", one ? one.children[1].text : "none");
        rig.layout("records_found");
        rig.clickItem(rig.byName("backup-restore"));
    }, 1200,
    function () {
        rig.say("asked", rig.byName("backup-ask") ? rig.byName("backup-ask").text : "none");
        rig.esc();
    }, 600,
    function () {
        rig.say("esc_closes", rig.byName("backup-ask") === null);
        rig.clickItem(rig.byName("backup-restore"));
    }, 1200,
    function () { rig.clickItem(rig.byName("backup-no")); }, 600,
    function () {
        rig.say("no_closes", rig.byName("backup-ask") === null);
        rig.clickItem(rig.byName("backup-restore"));
    }, 1200,
    function () { rig.clickItem(rig.byName("backup-yes")); }, 2500,
    function () {
        rig.say("restored", rig.byName("backup-result").children[0].text);
        rig.say("view", panel.view);
        rig.layout("records_restored");
    },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class BackupJourneyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = journey(sample(), "records", STEPS)

    def test_back_up_says_where_and_opens_nothing(self):
        self.assertRegex(
            self.m["saved"], r"^Saved as .*/exports/Vitruvian backup \d{4}-\d{2}-\d{2}\.zip\. Anyone with this file"
        )
        self.assertEqual(self.m["opened"], [])

    def test_restore_lists_what_each_holds(self):
        self.assertEqual(self.m["found"], "1")
        self.assertRegex(self.m["held"], r"^Made \w{3} \d+: [\d,]+ values from .+, 1 plan and 0 documents\.$")

    def test_it_asks_in_place_and_esc_and_no_take_it_back(self):
        asked = "Replace your record with this backup? Your record now is saved first, beside it."
        self.assertEqual(self.m["asked"], asked)
        self.assertEqual(self.m["esc_closes"], "true")
        self.assertEqual(self.m["no_closes"], "true")

    def test_yes_restores_and_says_where_the_record_before_went(self):
        said = r"^Restored the backup made \w{3} \d+\. Your record before it is saved as "
        self.assertRegex(self.m["restored"], said)
        self.assertEqual(self.m["view"], "records")
        self.assertEqual(self.m.get("saved_count"), "0")

    def test_the_layout_rules_hold(self):
        for tag in ("records_found", "records_restored"):
            for rule in RULES:
                with self.subTest(tag=tag, rule=rule):
                    self.assertEqual(self.m.get(f"layout_{tag}_{rule}"), "0")


if __name__ == "__main__":
    unittest.main()
