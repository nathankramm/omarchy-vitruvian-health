"""Engine-wide rules: stdlib only, no network, no bytecode, the card's shape."""

import ast
import os
import sys
import unittest

import helpers
import scenarios

PY = os.path.join(helpers.REPO, "python", "vitruvian")
NETWORK = {"socket", "ssl", "http", "urllib", "ftplib", "smtplib", "telnetlib", "xmlrpc", "asyncio", "requests"}


def imported_modules():
    out = {}
    for name in sorted(os.listdir(PY)):
        if not name.endswith(".py"):
            continue
        with open(os.path.join(PY, name), encoding="utf-8") as f:
            tree = ast.parse(f.read())
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    out.setdefault(a.name.split(".")[0], []).append(name)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                out.setdefault(node.module.split(".")[0], []).append(name)
    return out


class EngineRulesTest(unittest.TestCase):
    def test_no_network_modules(self):
        """§10: the engine makes no network calls."""
        hits = {m: f for m, f in imported_modules().items() if m in NETWORK}
        self.assertEqual(hits, {})

    def test_positive_control_the_scan_sees_imports(self):
        mods = imported_modules()
        self.assertIn("json", mods)
        self.assertIn("os", mods)

    def test_stdlib_only(self):
        stdlib = set(sys.stdlib_module_names)
        foreign = {m: f for m, f in imported_modules().items() if m not in stdlib}
        self.assertEqual(foreign, {})

    def test_no_bytecode_after_engine_runs(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        helpers.run(home, "card")
        found = [r for r, d, f in os.walk(os.path.join(helpers.REPO, "python")) if "__pycache__" in d]
        self.assertEqual(found, [])


class CardShapeTest(unittest.TestCase):
    def test_top_level_keys(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        card, _ = helpers.run(home, "card")
        for key in ("schema", "bar", "quick", "body", "checkin", "onboarding", "theme", "start_view", "units"):
            self.assertIn(key, card)
        self.assertEqual(card["schema"], 128)
        self.assertEqual(card["start_view"], "body")

    def test_onboarding_without_height(self):
        card, _ = helpers.run(helpers.new_home(), "card")
        self.assertEqual(card["start_view"], "onboarding")
        self.assertEqual((card["bar"]["attention"], card["bar"]["spinning"]), (False, False))
        self.assertEqual(card["quick"]["status"], "")
        self.assertIsNone(card["body"])
        self.assertTrue(card["onboarding"]["agent_line"].startswith("Yours is Claude, your Omarchy default."))

    def test_onboarding_offers_both_exports(self):
        """D146, D198: Apple Health export.zip and Android Health Connect.zip in the same step."""
        exports = helpers.run(helpers.new_home(), "card")[0]["onboarding"]["exports"]
        self.assertNotIn("apple_steps", helpers.run(helpers.new_home(), "card")[0]["onboarding"])
        self.assertEqual(
            [e["title"] for e in exports],
            [
                "iPhone: Apple Health export (export.zip)",
                "iPhone: Health Auto Export (JSON)",
                "Android: Health Connect export (Health Connect.zip)",
                "WHOOP: data export (the zip WHOOP emails you)",
            ],
        )
        self.assertTrue(exports[0]["steps"][-1].startswith("Drop export.zip"))
        self.assertTrue(exports[2]["steps"][-1].startswith("Drop Health Connect.zip"))
        self.assertEqual(exports[0]["steps"][-1], "Drop export.zip on this window, or Add the file below.")
        with open(os.path.join(helpers.REPO, "qml", "views", "Onboarding.qml"), encoding="utf-8") as f:
            qml = f.read()
        step = qml.split('visible: root.step === "exports"')[1].split("VButton {")[0]
        self.assertIn("root.facts.exports", step)
        self.assertNotIn("body fat", step.lower())  # D141: no export brings body fat
        self.assertIn('root.step = "exports"', qml)

    def test_the_apple_steps_are_nathans_with_one_difference(self):
        """2026-11-09: one source; each view's last step names its own way in: Choose files… above on Add a document,
        the button below on onboarding. No folder is listed (round 79, item 111)."""
        card = helpers.run(helpers.new_home(), "card")[0]["onboarding"]
        add, onboarding = card["add_exports"][0]["steps"], card["exports"][0]["steps"]
        self.assertEqual(
            add,
            [
                "On the iPhone: Health → your picture → Export All Health Data → Export.",
                "Send export.zip to this computer. LocalSend works best, since the file stays on your home network "
                "(here: Super + Ctrl + S → Receive). A cloud drive or a USB drive also works; the file is often too "
                "large for email.",
                "Drop export.zip on this window, or choose it with Choose files… above.",
            ],
        )
        self.assertEqual(onboarding[:2], add[:2])
        self.assertNotEqual(onboarding[2], add[2])
        with open(os.path.join(helpers.REPO, "qml", "views", "Onboarding.qml"), encoding="utf-8") as f:
            qml = f.read()
        self.assertIn('text: "Add the file"', qml)
        self.assertNotIn("Downloads", qml)

    def test_no_agent_set(self):
        card, _ = helpers.run(helpers.new_home(), "card", env={"VITRUVIAN_AGENT_FILE": "/nonexistent"})
        self.assertFalse(card["onboarding"]["agent_set"])

    def test_metric_card(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        card, _ = helpers.run(home, "--units", "metric", "card")
        self.assertEqual(card["units"], "metric")
        self.assertEqual(card["quick"]["status"], "Waist: 7.8 cm to your ideal")
        self.assertEqual(card["quick"]["header"], {"you": "You", "ideal": "Ideal at 188 cm"})

    def test_tall_says_ffmi_once(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.tall())
        card, _ = helpers.run(home, "card")
        self.assertIn("above 25", card["body"]["ffmi_note"])

    def test_unknown_verb(self):
        out, code = helpers.run(helpers.new_home(), "frobnicate", check=False)
        self.assertEqual(code, 2)


class IconOnlyBarTest(unittest.TestCase):
    """D59: the bar is the figure alone; the state text leads the hover card."""

    def card(self, entries, **kw):
        home = helpers.new_home()
        if entries:
            helpers.write_index(home, entries)
        return helpers.run(home, "card", **kw)[0]

    def test_the_bar_carries_no_text(self):
        for entries in ([], scenarios.height_only(), scenarios.mockup(), scenarios.at_ideal()):
            card = self.card(entries)
            self.assertEqual(set(card["bar"]), {"attention", "spinning"})

    def test_states(self):
        card = self.card(scenarios.mockup())
        self.assertEqual((card["bar"]["attention"], card["bar"]["spinning"]), (False, False))
        self.assertEqual(card["quick"]["status"], "Waist: 3.1 in to your ideal")
        card = self.card(scenarios.height_only())
        self.assertTrue(card["bar"]["attention"])
        self.assertEqual(card["quick"]["status"], "Measure your waist to start")
        card = self.card(scenarios.one_checkin(), today=scenarios.d(-21))
        self.assertTrue(card["bar"]["attention"])
        self.assertTrue(card["quick"]["status"].startswith("Waist: "))
        # D187: due Nov 12, eight days before this day
        self.assertIn({"text": "Check-in overdue since Nov 12", "attention": True}, card["quick"]["lines"])
        card = self.card(scenarios.at_ideal())
        self.assertEqual((card["bar"]["attention"], card["bar"]["spinning"]), (False, False))
        self.assertEqual(card["quick"]["status"], "Waist: at your ideal")
        card = self.card([])
        self.assertEqual((card["bar"]["attention"], card["bar"]["spinning"]), (False, False))
        self.assertEqual(card["quick"]["status"], "")

    def test_the_hover_has_no_fat_or_muscle_rows(self):
        """D107 replaces D62: the hover is the tape and the scale; the gaps live in the window."""
        for entries in (scenarios.mockup(), scenarios.at_ideal(), scenarios.build()):
            labels = [r["label"] for r in self.card(entries)["quick"]["rows"]]
            self.assertNotIn("Fat to lose", labels)
            self.assertNotIn("Muscle to build", labels)
            self.assertNotIn("Lean to gain", labels)

    def test_importing_turns_the_circle(self):
        import json
        import os

        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        with open(os.path.join(home, "status.json"), "w") as f:
            json.dump({"state": "running", "progress": 0.3}, f)
        card = helpers.run(home, "card")[0]
        self.assertEqual((card["bar"]["spinning"], card["bar"]["attention"]), (True, False))
        self.assertEqual(card["quick"]["status"], "Waist: 3.1 in to your ideal")
        self.assertIn({"text": "Importing…", "attention": False}, card["quick"]["lines"])
        # a check-in due lights the bar, and a lit bar doesn't spin
        helpers.write_index(home, scenarios.height_only())
        card = helpers.run(home, "card")[0]
        self.assertEqual((card["bar"]["spinning"], card["bar"]["attention"]), (False, True))


class ThemeVerbTest(unittest.TestCase):
    """D68: the window's attention color does not depend on the card."""

    @unittest.skipIf(helpers.AS_ROOT, helpers.PAST_MODES)
    def test_theme_answers_when_the_card_fails(self):
        import os

        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        index = os.path.join(home, "index.jsonl")
        os.chmod(index, 0o000)
        try:
            with self.assertRaises(AssertionError, msg="positive control: the card really fails here"):
                helpers.run(home, "card")
            out, code = helpers.run(home, "theme")
        finally:
            os.chmod(index, 0o600)
        self.assertEqual(code, 0)
        self.assertEqual(out["attention"], helpers.run(home, "card")[0]["theme"]["attention"])

    def test_theme_names_what_to_watch(self):
        import os

        out, _ = helpers.run(helpers.new_home(), "theme")
        theme_dir = os.path.join(helpers.FIXTURES, "theme-dark")
        self.assertEqual(out["watch"]["colors"], os.path.join(theme_dir, "colors.toml"))
        # outside the theme folder, which a theme switch replaces (D77)
        self.assertEqual(out["watch"]["generation"], os.path.join(helpers.FIXTURES, "theme.generation"))

    def test_theme_creates_nothing(self):
        import os

        home = helpers.new_home()
        out, _ = helpers.run(home, "theme")
        self.assertTrue(out["ok"])
        self.assertFalse(os.path.exists(home))


if __name__ == "__main__":
    unittest.main()
