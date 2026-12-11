"""Round 64, item 4a: the bar's screenshot aids, an IpcHandler named for the plugin, called as tools/live_shots.sh calls
them. Every page has its function and opens as a click opens it; the menu reaches only Omarchy's picker and chooses
nothing; close leaves nothing open; status says what is open, never a value of the record; and no call changes the
record (Check-in, opened and closed, notes its draft's id as left, as a person's open and close does). Offscreen,
through tools/ipc-bench.sh, on the standard sample: never the person's own shell. Every value is synthetic."""

import json
import os
import re
import subprocess
import tempfile
import unittest
import zlib

import helpers
from test_seamless import HAS_SHELL, NEEDS, sample

BAR = os.path.join(helpers.REPO, "qml", "BarWidget.qml")
BENCH = os.path.join(helpers.REPO, "tools", "ipc-bench.sh")
TARGET = "io.github.nathankramm.vitruvian"
# each page's function, the view it asks the window for, and the view the window shows
PAGES = {
    "body": ("body", "body"),
    "health": ("health", "health"),
    "plan": ("plan", "plan"),
    "setup": ("setup", "plan"),
    "records": ("records", "records"),
    "add": ("add", "add"),
    "definitions": ("reference", "reference"),
    "checkin": ("checkin", "checkin"),
    "details": ("details", "details"),
    "onboarding": ("onboarding", "onboarding"),
}
FUNCTIONS = {"open", "close", "hover", "dropdown", "menu", "status", *PAGES}
STATUS_KEYS = {"plugin", "schema", "card", "card_runs", "error", "sample", "hover", "dropdown"}


def handler():
    with open(BAR, encoding="utf-8") as f:
        text = f.read()
    start = text.index("    IpcHandler {")
    return text[start : text.index("\n    }\n", start)]


def functions(block):
    """{name: body} of every function the handler holds."""
    return dict(re.findall(r"\n        function (\w+)\(\)(?:: \w+)? \{\n(.*?)\n        \}", block, re.S))


class HandlerTest(unittest.TestCase):
    def test_its_target_is_the_plugins_id(self):
        with open(os.path.join(helpers.REPO, "manifest.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["id"], TARGET)
        self.assertIn(f'target: "{TARGET}"', handler())

    def test_every_page_has_its_function(self):
        self.assertEqual(set(functions(handler())), FUNCTIONS)

    def test_a_page_opens_as_its_tab_or_link_does(self):
        bodies = functions(handler())
        for name, (asked, _shown) in PAGES.items():
            with self.subTest(name):
                self.assertEqual(bodies[name].strip(), f'root.openWindow("{asked}");')

    def test_none_runs_a_verb_starts_a_job_or_writes(self):
        for name, body in functions(handler()).items():
            with self.subTest(name):
                self.assertNotRegex(body, r"\.run\(|startJob|Process|command|save|write")


def bench(data, keep, out):
    done = subprocess.run([BENCH, data, out], capture_output=True, text=True, env=dict(os.environ, KEEP_WORK=keep))
    if done.returncode != 0:
        raise AssertionError(f"ipc-bench exited {done.returncode}: {done.stderr.strip()[-1500:]}")
    return done.stdout.splitlines()


def steps(lines):
    """[(function, {view, shown, hover, dropdown, calls})] in the order called."""
    out = []
    for line in lines:
        if line.startswith("step="):
            name, *pairs = line[len("step=") :].split(" ")
            out.append((name, dict(p.split("=", 1) for p in pairs)))
    return out


@unittest.skipUnless(HAS_SHELL, NEEDS)
class OffscreenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = sample()
        scratch = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        cls.keep, cls.out = os.path.join(scratch, "work"), os.path.join(scratch, "shots")
        cls.lines = bench(cls.data, cls.keep, cls.out)
        cls.steps = steps(cls.lines)

    def said(self, key):
        return [line.split("=", 1)[1] for line in self.lines if line.startswith(key + "=")]

    def step(self, name):
        return next(s for n, s in self.steps if n == name)

    def test_every_page_opens_its_view_in_the_window(self):
        for name, (asked, shown) in PAGES.items():
            with self.subTest(name):
                got = self.step(name)
                self.assertEqual((got["view"], got["shown"], got["calls"]), (shown, "true", asked))
                self.assertEqual((got["hover"], got["dropdown"]), ("false", "false"))

    def test_hover_and_dropdown_open_alone(self):
        self.assertEqual(
            {k: self.step("hover")[k] for k in ("shown", "hover", "dropdown")},
            {"shown": "false", "hover": "true", "dropdown": "false"},
        )
        self.assertEqual(
            {k: self.step("dropdown")[k] for k in ("shown", "hover", "dropdown")},
            {"shown": "false", "hover": "false", "dropdown": "true"},
        )

    def test_close_leaves_nothing_open(self):
        closes = [s for n, s in self.steps if n == "close"]
        self.assertEqual(len(closes), 3)
        for got in closes:
            self.assertEqual(
                (got["shown"], got["hover"], got["dropdown"], got["view"]), ("false", "false", "false", "")
            )

    def test_the_menu_reaches_only_omarchys_picker_and_chooses_nothing(self):
        card, _ = helpers.run(self.data, "card")
        rows = [card["menu"]["title"]] + [i["label"] for i in card["menu"]["items"]]
        self.assertEqual(self.said("menu"), ["|".join(rows)])
        self.assertEqual(self.step("menu")["shown"], "false")
        self.assertEqual(self.said("opened"), [])

    def test_status_says_what_is_open_and_no_value(self):
        status = json.loads(self.said("status")[-1])
        self.assertEqual(set(status), STATUS_KEYS)
        self.assertEqual((status["plugin"], status["card"], status["error"]), (TARGET, True, False))
        self.assertEqual((status["hover"], status["dropdown"]), (False, False))
        self.assertGreaterEqual(status["card_runs"], 1)

    def test_no_call_changes_the_record_but_check_ins_own_note(self):
        changed = {line.split()[-1] for line in self.said("data") if line[:1] in "<>"}
        # the note, and the store's lock it is written under, empty
        self.assertLessEqual(changed, {"./checkin-draft.json", "./.lock"}, self.said("data"))
        self.assertEqual(os.path.getsize(os.path.join(self.keep + ".data", ".lock")) if "./.lock" in changed else 0, 0)
        if changed:
            with open(os.path.join(self.keep + ".data", "checkin-draft.json"), encoding="utf-8") as f:
                draft = json.load(f)
            self.assertEqual((draft["state"], draft["draft"]), ("left", None))
        with (
            open(os.path.join(self.data, "index.jsonl"), "rb") as a,
            open(os.path.join(self.keep + ".data", "index.jsonl"), "rb") as b,
        ):
            self.assertEqual(a.read(), b.read())

    def test_every_picture_is_saved_and_every_page_is_opaque(self):
        """A grab leaves out the window's own color behind its content: a page's picture came out transparent, its
        text pale on a viewer's white (round 64's first every-view run). Its corner is opaque, as on screen."""
        self.assertEqual(set(self.said("shot")), {"bar", "hover", "dropdown", "menu", *PAGES})
        for name in PAGES:
            with self.subTest(name):
                with open(os.path.join(self.out, name + ".png"), "rb") as f:
                    head = f.read(4096)
                kind = head[25]
                # a first row's first pixel is stored as itself whatever the row's filter: its alpha is the 4th byte
                first = zlib.decompressobj().decompress(head[head.index(b"IDAT") + 4 :], 5)
                self.assertTrue(kind == 2 or (kind == 6 and first[4] == 255), (kind, list(first)))

    def test_the_window_logs_no_warning(self):
        self.assertEqual(self.said("warning"), [])
        self.assertEqual(self.said("done"), ["1"])


if __name__ == "__main__":
    unittest.main()
