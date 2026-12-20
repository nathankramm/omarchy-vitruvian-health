"""One status line for whatever is running (round 26, item 4, D241): an import with the share it has read, an agent's
job counting up in minutes, then its result; the bar's figure pulses while anything runs. Synthetic only."""

import json
import os
import time
import unittest

import helpers
import scenarios
import test_apple_health as ah
import test_seamless


def card(home):
    return helpers.run(home, "card")[0]


def write(home, name, obj, age=0):
    path = os.path.join(home, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f)
    if age:
        then = time.time() - age
        os.utime(path, (then, then))


class ImportTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.mockup())

    def test_running_says_the_file_and_how_far(self):
        write(
            self.home,
            "status.json",
            {"state": "running", "message": "Importing", "name": "export.zip", "progress": 0.453},
        )
        c = card(self.home)
        self.assertEqual(
            c["activity"],
            {
                "kind": "import",
                "text": "Importing export.zip · 45%",
                "running": True,
                "progress": 0.45,
                "link": "Stop import ›",
                "action": "import-stop",
                "id": "",
                "good": True,
            },
        )
        self.assertTrue(c["bar"]["spinning"])

    def test_it_never_reads_100_percent_while_it_runs(self):
        write(self.home, "status.json", {"state": "running", "name": "export.zip", "progress": 1.0})
        self.assertEqual(card(self.home)["activity"]["text"], "Importing export.zip · 99%")

    def test_every_step_writes_the_file_and_its_share(self):
        """The job's own writes as it reads: each names the zip and how far it is (Apple: 2,000 lines a step)."""
        from vitruvian import apple_health, cli, verbs_add

        lines = [
            ah.rec(ah.HK + "StepCount", "10", f"2026-10-2{n % 8} 07:{n % 60:02d}:{n % 59:02d} -0500")
            for n in range(4500)
        ]
        path = ah.make_zip(lines)
        ctx = cli.Ctx({**os.environ, "VITRUVIAN_HOME": self.home, "VITRUVIAN_TODAY": "2026-10-30"}, "", "us")
        writes = []
        real = ctx.store.write_json

        def kept(name, obj, **kw):
            if name == "status.json":
                writes.append(obj)
            return real(name, obj, **kw)

        ctx.store.write_json = kept
        verbs_add._import(ctx, [path], apple_health)
        running = [w for w in writes if w["state"] == "running"]
        self.assertGreaterEqual(len(running), 3, writes)
        self.assertTrue(all(w["name"] == "export.zip" for w in running))
        shares = [w["progress"] for w in running]
        self.assertEqual(shares, sorted(shares))
        self.assertGreater(shares[-1], 0.5)

    def test_the_import_names_its_file(self):
        out, _ = helpers.run(self.home, "import-apple-health", ah.make_zip([]))
        with open(os.path.join(self.home, "status.json"), encoding="utf-8") as f:
            status = json.load(f)
        self.assertEqual((status["state"], status["name"]), ("done", "export.zip"))

    def test_then_what_it_did(self):
        write(self.home, "status.json", {"state": "done", "message": "Imported 312 new values", "name": "export.zip"})
        line = card(self.home)["activity"]
        self.assertRegex(line.pop("id"), r"^status\.json@\d+$")
        self.assertEqual(
            line,
            {
                "kind": "import",
                "text": "Imported 312 new values",
                "running": False,
                "progress": None,
                "link": "",
                "action": "",
                "good": True,
            },
        )

    def test_a_result_from_long_ago_stays_until_closed(self):
        """Round 78, item 103: it went after two minutes; now only × (tests/test_notices_stay.py) ends it."""
        write(self.home, "status.json", {"state": "done", "message": "Imported 312 new values"}, age=10 * 60)
        self.assertEqual(card(self.home)["activity"]["text"], "Imported 312 new values")

    def test_nothing_new_says_why(self):
        folder = os.path.dirname(ah.make_zip([]))
        z = ah.make_zip([ah.rec(ah.HK + "BodyMass", "95", "2026-10-28 07:00:00 -0500", unit="kg")])
        named = os.path.join(folder, "export (3).zip")
        os.replace(z, named)
        helpers.run(self.home, "import-apple-health", named)
        helpers.run(self.home, "import-apple-health", named)
        self.assertEqual(
            card(self.home)["activity"]["text"],
            "Nothing new: everything in export (3).zip was already in your record, and today is left out until it's "
            "over.",
        )


class AgentTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.mockup())

    def add(self):
        path = os.path.join(helpers.new_home() + "-docs", "lab-report.pdf")
        os.makedirs(os.path.dirname(path))
        with open(path, "wb") as f:
            f.write(b"%PDF-1.4\n")
        helpers.run(self.home, "add", path)

    def test_an_add_counts_up_in_minutes(self):
        self.add()
        c = card(self.home)
        self.assertEqual(c["activity"]["text"], "Claude is reading lab-report.pdf in a terminal window")
        self.assertTrue(c["activity"]["running"])
        self.assertTrue(c["bar"]["spinning"])
        # a run that can't be watched says it waits, never "is reading", with Stop waiting (round 35, F-2)
        req = os.path.join(self.home, "request.json")
        with open(req, encoding="utf-8") as f:
            unwatched = {**json.load(f), "watch": False}
        write(self.home, "request.json", unwatched, age=150)
        self.assertEqual(
            card(self.home)["activity"]["text"], "Waiting for Claude's answer about lab-report.pdf · 2 min"
        )

    def test_then_the_didnt_answer_notice(self):
        self.add()
        then = time.time() - 11 * 60
        os.utime(os.path.join(self.home, "request.json"), (then, then))
        line = card(self.home)["activity"]
        self.assertRegex(line.pop("id"), r"^request\.json@\d+$")
        self.assertEqual(
            line,
            {
                "kind": "add",
                "text": "Your agent didn't answer about lab-report.pdf. Add it again.",
                "running": False,
                "progress": None,
                "link": "",
                "action": "",
                "good": False,
            },
        )

    def test_a_plan_counts_up_and_the_bar_pulses(self):
        write(
            self.home, "request.json", {"format": 1, "kind": "coach", "request_id": "01TEST", "watch": False}, age=245
        )
        c = card(self.home)
        self.assertEqual(c["activity"]["text"], "Waiting for Claude's plan · 4 min")
        self.assertTrue(c["bar"]["spinning"])

    def test_nothing_runs(self):
        c = card(self.home)
        self.assertEqual(
            c["activity"],
            {
                "kind": "",
                "text": "",
                "running": False,
                "progress": None,
                "link": "",
                "action": "",
                "id": "",
                "good": True,
            },
        )
        self.assertFalse(c["bar"]["spinning"])


@unittest.skipUnless(test_seamless.HAS_SHELL, test_seamless.NEEDS)
class WindowTest(unittest.TestCase):
    """The window paints the line under the header on every tab, and the share as a bar under it."""

    @classmethod
    def setUpClass(cls):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        write(home, "status.json", {"state": "running", "message": "Importing", "name": "export.zip", "progress": 0.45})
        steps = """
        { wait: "Importing export.zip" },
        function () {
            var line = rig.byName("activity");
            var share = rig.byName("activity-share"), track = rig.byName("activity-track");
            rig.say("body", line !== null && line.visible);
            rig.say("share", share ? Math.round(100 * share.width / track.width) : -1);
        },
        function () { rig.click("Health", true); },
        { wait: "Fitness", tries: 30 },
        function () { rig.say("health", rig.byText("Importing export.zip · 45%") !== null); },
        function () { rig.click("Records", true); },
        { wait: "Your data" },
        function () {
            rig.say("records_own", rig.byName("records-activity") !== null);
            rig.say("records_header", rig.byName("activity") !== null);
        },
        """
        cls.m = test_seamless.journey(home, "body", steps)

    def test_every_tab_shows_it(self):
        self.assertNotIn("miss", self.m)
        self.assertEqual(self.m["body"], "true")
        self.assertEqual(self.m["health"], "true")

    def test_the_share_is_painted(self):
        self.assertEqual(self.m["share"], "45")

    def test_records_shows_it_where_the_import_started_once(self):
        self.assertEqual((self.m["records_own"], self.m["records_header"]), ("true", "false"))


class BarTest(unittest.TestCase):
    def test_the_figure_pulses_for_any_job(self):
        with open(os.path.join(helpers.REPO, "qml", "BarWidget.qml"), encoding="utf-8") as f:
            qml = f.read()
        self.assertIn("root.face.spinning", qml)
        self.assertNotIn("never for a plan", qml)


if __name__ == "__main__":
    unittest.main()
