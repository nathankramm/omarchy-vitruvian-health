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
FUNCTIONS = {"open", "close", "hover", "dropdown", "menu", "closeMenu", "status", *PAGES}
STATUS_KEYS = {"plugin", "schema", "card", "card_runs", "error", "sample", "hover", "dropdown"}
STATUS_KEYS |= {"menu", "rect", "screen"}
PANEL = os.path.join(helpers.REPO, "qml", "Panel.qml")
KIT = os.path.join(helpers.REPO, "tools", "live_shots.sh")
PLACE = os.path.join(helpers.REPO, "tools", "live_place.py")


def handler(path=BAR):
    with open(path, encoding="utf-8") as f:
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

    def test_the_window_says_only_what_it_shows(self):
        """Round 65, K4: the window's own handler, status alone: the page shown and whether it is painted."""
        block = handler(PANEL)
        self.assertIn(f'target: "{TARGET}.window"', block)
        self.assertEqual(set(functions(block)), {"status"})
        self.assertNotRegex(block, r"\.run\(|startJob|Process|command|save|write|card\.")


# the kit stays in the dev repo (tools/release-leave-out.txt): the public tree runs the rest
@unittest.skipUnless(os.path.isfile(KIT), "tools/live_shots.sh is the dev repo's")
class KitTest(unittest.TestCase):
    """Round 65: what tools/live_shots.sh does, read from it (it is the person's to run, never a test's)."""

    @classmethod
    def setUpClass(cls):
        with open(KIT, encoding="utf-8") as f:
            cls.kit = f.read()

    def test_the_menu_closes_by_its_own_call_never_a_key_to_the_desktop(self):
        self.assertNotIn("sendshortcut", self.kit)
        self.assertNotIn("Escape,", self.kit)
        self.assertIn('omarchy-shell "$W" closeMenu', self.kit)
        self.assertIn('until_status "$W" menu false', self.kit)

    def test_it_works_on_an_empty_workspace_and_goes_back(self):
        self.assertIn("place free-workspace", self.kit)
        self.assertIn('hyprctl dispatch workspace "$back"', self.kit)
        self.assertIn("trap finish EXIT", self.kit)

    def test_every_picture_is_cropped(self):
        grabs = re.findall(r"^\s*(?:if [^;]*; then )?(grim [^\n]*)", self.kit, re.M)
        self.assertTrue(grabs)
        self.assertTrue(all(g.startswith('grim -g "$box"') for g in grabs), grabs)

    def test_the_window_floats_at_a_fixed_size_and_is_put_back(self):
        for part in ("setfloating", "resizewindowpixel", "movewindowpixel", "settiled"):
            self.assertIn(part, self.kit)

    def test_a_page_waits_for_its_own_painted_never_a_clock(self):
        self.assertIn('until_status "$WIN" painted true', self.kit)
        self.assertNotRegex(self.kit, r"sleep 1\.2")


def place(*args, given):
    done = subprocess.run(
        ["/usr/bin/python3", "-I", "-B", PLACE, *args], input=json.dumps(given), capture_output=True, text=True
    )
    return done.returncode, done.stdout.strip()


class PlaceTest(unittest.TestCase):
    """tools/live_place.py on Hyprland's JSON, every value synthetic."""

    MONITORS = [
        {"name": "DP-1", "x": 0, "y": 0, "width": 2560, "height": 1440, "scale": 1, "focused": False},
        {"name": "eDP-1", "x": 2560, "y": 0, "width": 2560, "height": 1600, "scale": 2, "focused": True},
    ]

    def test_the_lowest_workspace_with_no_window(self):
        spaces = [{"id": 1, "windows": 3}, {"id": 2, "windows": 1}, {"id": 3, "windows": 0}, {"id": 4, "windows": 2}]
        self.assertEqual(place("free-workspace", given=spaces), (0, "3"))

    def test_none_free_is_refused(self):
        self.assertEqual(place("free-workspace", given=[{"id": n, "windows": 1} for n in range(1, 11)])[0], 1)

    def test_a_workspace_without_an_id_is_passed_over(self):
        """Hyprland lists special and scratch workspaces without "id" (round 72, the owner's run: a KeyError, then
        "every workspace is busy"), or with an id outside 1 to 10 (special ones are negative)."""
        spaces = [
            {"name": "special:scratch", "windows": 2},
            {"id": -98, "name": "special:magic", "windows": 1},
            {"id": None, "windows": 1},
            {"id": 1, "windows": 3},
            {"id": 11, "windows": 1},
            {"id": 3, "windows": 1},
        ]
        self.assertEqual(place("free-workspace", given=spaces), (0, "2"))

    def test_the_vitruvian_window_alone(self):
        clients = [
            {"title": "notes", "class": "kitty", "address": "0x1", "floating": False, "at": [0, 0], "size": [9, 9]},
            {
                "title": "Vitruvian",
                "class": "org.quickshell",
                "address": "0x2",
                "floating": False,
                "at": [2730, 100],
                "size": [1100, 760],
            },
        ]
        self.assertEqual(place("window", given=clients), (0, "0x2 0 2730,100 1100x760"))

    def test_a_popup_on_its_screen(self):
        status = {"rect": [1000, 34, 452, 213], "screen": "eDP-1"}
        self.assertEqual(place("popup", json.dumps(status), given=self.MONITORS), (0, "3560,34 452x213"))

    def test_the_menu_is_its_whole_screen(self):
        status = {"rect": [], "screen": "eDP-1"}
        self.assertEqual(place("popup", json.dumps(status), given=self.MONITORS), (0, "2560,0 1280x800"))

    def test_the_window_centered_on_its_screen(self):
        self.assertEqual(place("center", "1100", "760", "eDP-1", given=self.MONITORS), (0, "2650 20"))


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

    def test_the_menu_is_closed_before_the_next_page(self):
        """Round 65, K1: the menu's own call closes it, its picker ends with nothing chosen, and status says so."""
        self.assertEqual((self.step("menu")["menu"], self.step("closeMenu")["menu"]), ("true", "false"))
        self.assertEqual(self.said("menu_hidden"), ["1"])
        after = [s for n, s in self.steps[[n for n, _ in self.steps].index("closeMenu") :]]
        self.assertTrue(all(s["menu"] == "false" for s in after))

    def test_a_popup_says_its_rectangle(self):
        """Round 65, K2: the hover card and the dropdown each give their place and size; nothing else does."""
        for name in ("hover", "dropdown"):
            with self.subTest(name):
                rect = [int(n) for n in self.step(name)["rect"].split(",")]
                self.assertEqual(len(rect), 4)
                self.assertTrue(rect[2] > 0 and rect[3] > 0, rect)
        self.assertEqual(self.step("body")["rect"], "")

    def test_every_page_waits_for_its_own_painted(self):
        """Round 65, K4: asked for, a page is not yet painted; its picture waits until the window says it is."""
        for name in PAGES:
            with self.subTest(name):
                self.assertEqual((self.step(name)["painted_at_call"], self.step(name)["painted"]), ("false", "true"))

    def test_the_window_logs_no_warning(self):
        self.assertEqual(self.said("warning"), [])
        self.assertEqual(self.said("done"), ["1"])


if __name__ == "__main__":
    unittest.main()
