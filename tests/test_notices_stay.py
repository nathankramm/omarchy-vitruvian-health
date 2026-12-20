"""Every notice stays until the person closes it with ×, acts on it, or a newer one takes its place (round 78, item 103,
D587): the owner's refused file was said, then went before it was read. The window's notices are one look
(qml/VNotice.qml), no timer in the window takes one down, and the card's own (an import's result, a quiet job's line,
the "Added" banner) stay until the person's ×."""

import datetime as dt
import json
import os
import re
import sys
import time
import unittest

import helpers
import scenarios
import test_seamless

QML = os.path.join(helpers.REPO, "qml")
WEEK = 7 * 24 * 60 * 60
# every timer the window keeps, and why none is a notice's: a hover, the engine's polls, a zoom step, a layout pass;
# and the agent question's, which a notice saying so replaces
TIMERS = {
    ("BarWidget.qml", "focusWeight"): "the hover card's focus",
    ("BarWidget.qml", "openTimer"): "the hover card opening",
    ("BarWidget.qml", "closeTimer"): "the hover card closing",
    ("Engine.qml", "themeSettle"): "a theme change settling",
    ("Engine.qml", "settle"): "a file change settling",
    ("Engine.qml", "debounce"): "the card's refresh",
    ("Engine.qml", "latest"): "the card's refresh",
    ("Engine.qml", "interval: 30 * 60 * 1000"): "the card's half-hourly refresh",
    ("Engine.qml", "interval: root.slowEvery"): "the card's slow refresh",
    ("Engine.qml", "firstMinute"): "the first minute's refresh",
    ("Panel.qml", "agentConfirmWait"): "the agent question's words hold so long; a notice says it closed",
    ("Panel.qml", "agentPoll"): "the card's refresh while Omarchy's agents panel is open",
    ("Panel.qml", "zoomStep"): "one zoom step",
    ("Plan.qml", "dayStager"): "the Plan tab's days laid out one at a time",
}
# what a timer that takes a notice down touches
TAKES_DOWN = re.compile(r"\bresult\b|notice\s*=\s*\"\"|asking\s*=|restoring\s*=|visible\s*=|-dismiss|notice-close")


def qml_files():
    for folder in (QML, os.path.join(QML, "views")):
        for name in sorted(os.listdir(folder)):
            if name.endswith(".qml"):
                with open(os.path.join(folder, name), encoding="utf-8") as f:
                    yield name, f.read()


def blocks(text, kind):
    """Each `kind { … }` block, whole, by its braces."""
    for m in re.finditer(r"(?<![\w.])" + kind + r" \{", text):
        depth, i = 0, m.end() - 1
        while True:
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            i += 1
            if depth == 0:
                break
        yield text[m.start() : i]


def timer_name(block):
    """Its id, else its interval: its own lines only, never a handler's."""
    lines = [line for line in block.split("\n")[1:] if line.strip() and line.strip() != "}"]
    indent = min(len(line) - len(line.lstrip()) for line in lines)
    own = [line.strip() for line in lines if len(line) - len(line.lstrip()) == indent]
    named = [line[len("id: ") :] for line in own if line.startswith("id: ")]
    return named[0] if named else next(line for line in own if line.startswith("interval: "))


def card(home):
    out, code = helpers.run(home, "card")
    assert code == 0, out
    return out


def write(home, name, value, age=0):
    path = os.path.join(home, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(value, f)
    if age:
        then = time.time() - age
        os.utime(path, (then, then))


def home_with_height():
    home = helpers.new_home()
    helpers.write_index(home, scenarios.height_only())
    return home


class WindowTimersTest(unittest.TestCase):
    def test_every_timer_is_known_and_none_takes_a_notice_down(self):
        found = {}
        for name, text in qml_files():
            for block in blocks(text, "Timer"):
                found[(name, timer_name(block))] = block
        self.assertEqual(sorted(found), sorted(TIMERS))
        for key, block in found.items():
            triggered = block[block.find("onTriggered") :] if "onTriggered" in block else ""
            if key == ("Panel.qml", "agentConfirmWait"):
                self.assertRegex(triggered, r'root\.notice = "[^"]+"')
                continue
            with self.subTest(timer=key):
                self.assertIsNone(TAKES_DOWN.search(triggered), triggered)

    def test_the_timers_that_took_notices_down_are_gone(self):
        """The plan's ready line (20 s), the activity line's result (20 s), Records' Remove question (5 s)."""
        every = "\n".join(text for _name, text in qml_files())
        for gone in ("readyLine", "resultTimer", "askTimer"):
            with self.subTest(timer=gone):
                self.assertNotIn(f"id: {gone}", every)


class OneLookTest(unittest.TestCase):
    def files(self):
        return dict(qml_files())

    def test_every_notice_is_a_vnotice(self):
        files = self.files()
        self.assertRegex(files["VResult.qml"], r"\nVNotice \{")
        owners = {
            "Panel.qml": ["notice"],
            "VActivity.qml": ["activity-result"],
            "Records.qml": ["records-job-notice", "records-banner"],
            "AddPicker.qml": ["add-job-notice"],
        }
        for name, ids in owners.items():
            notices = list(blocks(files[name], "VNotice"))
            for object_name in ids:
                with self.subTest(notice=object_name):
                    self.assertTrue(any(f'objectName: "{object_name}"' in b for b in notices), name)

    def test_nothing_paints_a_notice_as_plain_text(self):
        """The card's job notice and banner, and the header's notice, only through a notice."""
        for name, text in qml_files():
            for block in [*blocks(text, "VText"), *blocks(text, "VLinkedLine")]:
                with self.subTest(file=name):
                    self.assertNotIn("job_notice", block)
                    self.assertNotIn("intake.text", block)
                    self.assertNotIn("root.notice", block)

    def test_every_notice_closes(self):
        files = self.files()
        notice = files.get("VNotice.qml", "")
        self.assertIn('objectName: "notice-close"', notice)
        self.assertIn('text: "×"', notice)
        self.assertIn("border.color: Commons.Color.accent", notice)
        self.assertIn("font.bold: true", notice)
        self.assertNotRegex(notice, r'"#[0-9a-fA-F]{3,8}"')
        for name, text in files.items():
            with self.subTest(file=name):
                self.assertNotIn("closable: false", text)


class CardTest(unittest.TestCase):
    def test_an_imports_result_stays_a_week_on_until_closed(self):
        home = home_with_height()
        write(home, "status.json", {"state": "done", "message": "Imported 90 new values"}, age=WEEK + 3600)
        line = card(home)["activity"]
        self.assertEqual(line["text"], "Imported 90 new values")
        self.assertRegex(line.get("id", ""), r"^status\.json@\d+$")
        out, code = helpers.run(home, "notice-close", line.get("id", ""), check=False)
        self.assertEqual(code, 0, out)
        self.assertEqual(card(home)["activity"]["text"], "")

    def test_the_next_import_is_a_new_notice(self):
        home = home_with_height()
        write(home, "status.json", {"state": "done", "message": "Imported 90 new values"}, age=3600)
        helpers.run(home, "notice-close", card(home)["activity"].get("id", "x"), check=False)
        write(home, "status.json", {"state": "done", "message": "Imported 3 new values"})
        self.assertEqual(card(home)["activity"]["text"], "Imported 3 new values")

    def test_a_refused_file_is_closed_once_wherever_it_is_said(self):
        """The activity line and Records' job notice say one refusal: one × closes both."""
        home = home_with_height()
        write(home, "status.json", {"state": "failed", "message": "This file is not an Apple Health export."})
        c = card(home)
        self.assertEqual((c["activity"]["text"], c["job_notice"]), ("This file is not an Apple Health export.",) * 2)
        self.assertEqual((c["activity"].get("good"), c.get("job_notice_id")), (False, c["activity"].get("id")))
        helpers.run(home, "notice-close", c["activity"].get("id", "x"), check=False)
        c = card(home)
        self.assertEqual((c["activity"]["text"], c["job_notice"], c.get("job_notice_id")), ("", "", ""))

    def test_an_agent_that_didnt_answer_is_said_a_week_on(self):
        home = home_with_height()
        out, code = helpers.run(home, "add-text", "BP 128/82 this morning")
        self.assertEqual(code, 0, out)
        then = time.time() - WEEK - 3600
        os.utime(os.path.join(home, "request.json"), (then, then))
        c = card(home)
        self.assertTrue(c["job_notice"].startswith("Your agent didn't answer about "), c["job_notice"])
        helpers.run(home, "notice-close", c.get("job_notice_id", "x"), check=False)
        self.assertEqual(card(home)["job_notice"], "")

    def test_the_newest_result_is_the_one_said(self):
        """An import's result, then an agent that didn't answer: the later is said, and the earlier waits behind it."""
        home = home_with_height()
        write(home, "status.json", {"state": "done", "message": "Imported 90 new values"}, age=2 * 24 * 3600)
        out, code = helpers.run(home, "add-text", "BP 128/82 this morning")
        self.assertEqual(code, 0, out)
        then = time.time() - 12 * 3600
        os.utime(os.path.join(home, "request.json"), (then, then))
        line = card(home)["activity"]
        self.assertTrue(line["text"].startswith("Your agent didn't answer about "), line)
        helpers.run(home, "notice-close", line.get("id") or "x", check=False)
        self.assertEqual(card(home)["activity"]["text"], "Imported 90 new values")

    def test_the_added_banner_stays_a_week_on(self):
        data = test_seamless.sample("--today", "2026-10-30")
        at = {"proposal": "01SAMPLEPROPOSAL0000000000", "at": "2026-10-01T09:00:00-05:00"}
        write(data, "intake.json", at, age=WEEK + 3600)
        out, _ = helpers.run(data, "card", today="2026-10-30")
        self.assertIsNotNone(out["intake"])
        self.assertTrue(out["intake"]["text"].startswith("Added "), out["intake"])

    def test_close_takes_only_a_notices_id(self):
        home = home_with_height()
        for bad in ("../index.jsonl@1", "status.json", "index.jsonl", "status.json@x"):
            with self.subTest(id=bad):
                out, code = helpers.run(home, "notice-close", bad, check=False)
                self.assertNotEqual(code, 0, out)
        self.assertFalse(os.path.exists(os.path.join(home, "notices.json")))

    def test_it_keeps_the_last_twenty(self):
        home = home_with_height()
        for n in range(25):
            helpers.run(home, "notice-close", f"status.json@{n}")
        with open(os.path.join(home, "notices.json"), encoding="utf-8") as f:
            kept = json.load(f)["closed"]
        self.assertEqual(kept, [f"status.json@{n}" for n in range(5, 25)])

    def test_only_the_person_closes_one(self):
        from vitruvian import agent_writes

        self.assertIn("notice-close", agent_writes.PERSON)


@unittest.skipUnless(test_seamless.HAS_SHELL, test_seamless.NEEDS)
class WindowTest(unittest.TestCase):
    """In the real window: the header's notice, a result beside its control and an import's result are all there
    21 seconds on, past the 20 that took one down before, and × closes each, only it."""

    @classmethod
    def setUpClass(cls):
        home = home_with_height()
        write(home, "status.json", {"state": "done", "message": "Imported 90 new values"})
        steps = """
        { wait: "Imported 90 new values" },
        function () {
            panel.notice = "Saved. Your check-in is in your record.";
            panel.noticeGood = true;
            panel.report("body", "checkin", "Vitruvian could not save that. Try again.", false);
        },
        { wait: "Saved. Your check-in is in your record." },
        { ms: 21000 },
        function () {
            rig.say("header", rig.byText("Saved. Your check-in is in your record.") !== null);
            rig.say("result", rig.byText("Vitruvian could not save that. Try again.") !== null);
            rig.say("import", rig.byText("Imported 90 new values") !== null);
            var title = rig.find(function (it) { return it.objectName === "notice-title" && it.text === "Saved."; });
            rig.say("bold", title !== null && title.font.bold && rig.shownChain(title));
        },
        function () { rig.clickItem(rig.closeOf("notice")); },
        { gone: "Saved. Your check-in is in your record.", timeout: 20000 },
        function () {
            rig.say("header_closed", rig.byText("Saved. Your check-in is in your record.") === null);
            rig.say("others_stay", rig.byText("Imported 90 new values") !== null);
        },
        function () { rig.clickItem(rig.closeOf("checkin-result")); },
        { gone: "Vitruvian could not save that.", timeout: 20000 },
        function () { rig.clickItem(rig.closeOf("activity-result")); },
        { gone: "Imported 90 new values", timeout: 30000 },
        function () {
            rig.say("result_closed", rig.byText("Vitruvian could not save that.") === null);
            rig.say("import_closed", rig.byText("Imported 90 new values") === null);
            rig.say("import_card", JSON.stringify(panel.card.activity.text));
        },
        """
        cls.m = test_seamless.journey(home, "body", steps)

    def test_each_is_there_past_twenty_seconds(self):
        self.assertNotIn("miss", self.m)
        self.assertEqual([self.m.get(k) for k in ("header", "result", "import")], ["true"] * 3)

    def test_its_first_sentence_is_bold(self):
        self.assertEqual(self.m.get("bold"), "true")

    def test_x_closes_each_and_only_it(self):
        self.assertEqual([self.m.get(k) for k in ("header_closed", "others_stay")], ["true", "true"])
        self.assertEqual([self.m.get(k) for k in ("result_closed", "import_closed")], ["true", "true"])

    def test_the_imports_close_reached_the_engine(self):
        """The card itself no longer says it: the window's × ran notice-close."""
        self.assertEqual(self.m.get("import_card"), '""')


# an export dropped and added: the window's "Importing your … export." gives way to the import's own result when the
# job ends. Under a test the import never starts (launch is dry), so it ends as stopped: the same end a finished
# import takes, its words the card's
IMPORT_ENDS = """
    function () {
        rig.memo.importing = function () {
            return rig.find(function (it) {
                return typeof it.text === "string" && it.text.indexOf("Importing your") === 0 && rig.shownChain(it);
            });
        };
    },
    { wait: "Drop files here", timeout: 60000 },
    function () { panel.dropped([%s]); },
    { until: function () { var b = rig.byName("drop-ask-go"); return b !== null && rig.shownChain(b); },
      timeout: 30000 },
    function () { rig.clickItem(rig.byName("drop-ask-go")); },
    { until: function () { return rig.memo.importing() !== null; }, timeout: 30000 },
    function () { rig.say("started", rig.memo.importing() !== null); },
    { until: function () { return panel.card.job_notice !== "" && panel.card.waiting.import === false; },
      timeout: 60000 },
    { until: function () { return rig.memo.importing() === null; }, timeout: 10000 },
    function () {
        rig.say("importing", rig.memo.importing() !== null);
        rig.say("result", panel.card.job_notice);
        rig.say("result_shown", rig.byText(panel.card.job_notice) !== null);
    },
"""


@unittest.skipUnless(test_seamless.HAS_SHELL, test_seamless.NEEDS)
class ImportEndsTest(unittest.TestCase):
    """Round 78's own every-view pictures: with no timer, "Importing your Health Auto Export export." stayed on Records
    after the import ended, and hid its result, which Records paints only where the window says nothing there."""

    @classmethod
    def setUpClass(cls):
        home = home_with_height()
        sys.path.insert(0, os.path.join(helpers.REPO, "tools"))
        import hae_fixture

        path = os.path.join(os.path.dirname(home), "HealthAutoExport-2026-11-01-2026-11-30.json")
        hae_fixture.summary_month(dt.date(2026, 12, 1)).write(path, dt.datetime(2026, 12, 1, 9))
        steps = IMPORT_ENDS % json.dumps(path)
        cls.m = test_seamless.journey(home, "add", steps)

    def test_importing_gives_way_to_the_imports_result(self):
        self.assertEqual(self.m.get("started"), "true", self.m)
        self.assertEqual(self.m.get("importing"), "false", self.m)
        self.assertNotEqual(self.m.get("result", ""), "", self.m)
        self.assertEqual(self.m.get("result_shown"), "true", self.m)


if __name__ == "__main__":
    unittest.main()
