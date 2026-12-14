"""D175, the wording round's behavior fixes in the window, and D176, its accessibility names.

Each rule reads the QML text, as the repo's other view rules do; the check-in's keyboard and a
refused save also run for real, offscreen, through tools/checkin-bench.sh."""

import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

import helpers

SHELL = os.path.join(os.environ.get("OMARCHY_PATH", "/usr/share/omarchy"), "shell")
QML = os.path.join(helpers.REPO, "qml")


def view(*parts):
    with open(os.path.join(QML, *parts), encoding="utf-8") as f:
        return f.read()


def between(text, start, end):
    return text.split(start, 1)[1].split(end, 1)[0]


class BehaviorTest(unittest.TestCase):
    def test_failed_checkin_stays_on_the_view(self):
        """E3: only a save that wrote something leaves; `saved` is a list, and [] is truthy in JS."""
        qml = view("views", "CheckIn.qml")
        finish = between(qml, "function finish() {", "Component.onCompleted")
        self.assertRegex(
            finish,
            r"const saved = result && result\.saved \? result\.saved : \[\];[^}]*"
            r"if \(saved\.length > 0 && left\.length === 0\) \{\s+root\.done = \(\{\}\);"
            r"(?:\s+//[^\n]*\n\s+root\.resetBoxes\(\);)?"
            # a reading the engine answered and didn't save is named in place (round 42, B1), never "try again"
            r"\s+root\.host\.go\(back\);[^}]*\} else if \(left\.length > 0 && result && result\.results\) \{"
            r"\s+(?://[^\n]*\n\s+)?root\.notSaved\(left\);"
            r"\s+\} else \{\s+root\.saveFailed\(\);",
        )
        failed = between(qml, "function saveFailed() {", "function finish()")
        # above the check-in's buttons, where the save was asked for (round 18)
        self.assertIn('root.message = "The check-in was not saved. Try again.";', failed)
        self.assertNotIn("host.go", failed)
        # past the last site the boxes are hidden: back to it, with what was typed
        self.assertIn("root.fillBoxes(root.site.id);", failed)

    def test_delete_failure_stays_on_records(self):
        """E4; the success line comes after go(), which clears the notice."""
        delete = between(view("views", "Records.qml"), "function deleteAll() {", "Column {")
        refused = between(delete, "if (!result || !result.ok) {", "}")
        # beside the Delete button (round 18)
        self.assertIn('"Nothing was deleted. Try again."', refused)
        self.assertIn("result.error", refused)
        self.assertIn("return;", refused)
        self.assertNotIn("onboarding", refused)
        # round 25: the engine says what was deleted and what stays, on the view the window goes to
        self.assertLess(
            delete.index('root.host.go("onboarding");'), delete.index('root.host.report("onboarding", "deleted"')
        )

    def test_every_button_has_its_own_key(self):
        """E10 (D175), narrowed in round 25: Tab stays skip (D152, D157), and each button has its key (‹ Previous ↑,
        Next Enter, Skip Tab, Save what's done Esc), so F6 is gone; a button the keyboard reaches still presses."""
        checkin, field, button = view("views", "CheckIn.qml"), view("VField.qml"), view("VButton.qml")
        self.assertIn("onSkipped: root.skip()", checkin)
        for source in (checkin, field, button):
            self.assertNotIn("Key_F6", source)
        for key in ("Return", "Enter", "Space"):
            self.assertIn(f"Keys.on{key}Pressed: root.clicked()", button)
        # each dot kept with the key before it, so no line starts with one (round 18)
        self.assertIn("Tab\\u00a0=\\u00a0skip\\u00a0· Esc", checkin)

    def test_engine_never_paints_stderr(self):
        """E11: stderr and exit codes reach the log, never the painted refusal."""
        qml = view("Engine.qml")
        rejection = between(qml, "function rejection(exitCode, parsed) {", "function refusalFacts")
        # each failure names its kind and where its log is; a restart only for an update (round 26, review #20)
        for painted in (
            "Vitruvian's engine stopped before it answered. The details are in the shell's log (quickshell log -p "
            "/usr/share/omarchy/shell).",
            "Vitruvian's engine gave no answer. The details are in the shell's log (quickshell log -p "
            "/usr/share/omarchy/shell).",
            r"Vitruvian was updated. Run \"omarchy restart shell\" to finish.",
        ):
            self.assertIn(f'return "{painted}";', rejection)
        self.assertNotIn(" + ", rejection)
        self.assertIn("root.rejection(exitCode, parsed);", qml)
        self.assertIn("console.warn(", qml)
        self.assertIn("root.refusalFacts(exitCode, parsed, cardErr.text)", qml)
        # where the log is, by its command, but never what stderr said (round 26, review #20)
        self.assertNotIn("cardErr", rejection)
        self.assertNotIn("stderr", rejection)

    def test_the_values_that_wait_paint_error_text_not_errors(self):
        """E12: one sentence from the engine; its format errors are never shown, not even in Details. On Records since
        round 64."""
        qml = view("HeldValues.qml")
        self.assertIn("text: root.held ? root.held.error_text", qml)
        self.assertNotIn("root.held.errors", qml)
        self.assertNotIn("has a problem", qml)
        self.assertNotIn("Details", qml)

    def test_setup_form_prefers_shown(self):
        """E13: `shown` names each field by its label; `reasons` keeps the JSON paths."""
        save = between(view("Panel.qml"), "function saveSetup(setup, done) {", "function saveDetails")
        self.assertIn("result && result.shown ? result.shown", save)
        self.assertNotIn("result.reasons", save)

    def test_plan_paints_failed_block_not_reasons(self):
        """B6: failed.text, failed.link and failed.passed; never plan.reasons."""
        qml = view("views", "Plan.qml")
        self.assertNotIn("reasons", qml.replace("its reasons go to the agent", ""))
        block = between(qml, 'objectName: "plan-failed"', 'objectName: "plan-body"')
        for field in ("text", "link", "passed"):
            self.assertIn(f"failedBlock.failed.{field}", block)
        self.assertIn("root.host.attention", block)
        self.assertIn('onClicked: root.host.coach(false, "", true)', block)

    def test_plan_text_hides_when_empty(self):
        """E16: plan.text can be "" while coach.reason says what a plan needs; only one shows."""
        block = re.search(r"VText \{\n(?:(?!VText \{).)*?root\.plan\.text : \"\"", view("views", "Plan.qml"), re.S)
        self.assertIsNotNone(block)
        self.assertIn('visible: text !== ""', block.group(0))


class AccessibleNamesTest(unittest.TestCase):
    """D176 (audit C11): a screen reader hears a word, not a symbol or nothing."""

    def test_the_shared_controls_name_themselves_without_the_arrow(self):
        button = view("VButton.qml")
        self.assertIn("Accessible.role: Accessible.Button", button)
        self.assertIn(
            'Accessible.name: root.accessibleName !== "" ? root.accessibleName : root.text.replace(/^‹ | ›$/g, "")',
            button,
        )
        # ✓ and ✗ say what they do (round 64)
        held = view("HeldValues.qml")
        self.assertIn('accessibleName: "Keep"', held)
        self.assertIn('accessibleName: "Drop"', held)
        link = view("VLink.qml")
        self.assertIn("Accessible.role: root.enabled ? Accessible.Link : Accessible.StaticText", link)
        self.assertIn('Accessible.name: root.text.replace(/ [›⌄]$/, "")', link)
        field = view("VField.qml")
        self.assertIn('Accessible.name: root.label !== "" ? root.label : root.placeholder', field)

    def test_every_click_target_is_a_link_or_a_button(self):
        for path in glob.glob(os.path.join(QML, "*.qml")) + glob.glob(os.path.join(QML, "views", "*.qml")):
            if os.path.basename(path) not in ("VLink.qml", "VButton.qml"):
                with open(path, encoding="utf-8") as f:
                    self.assertNotIn("MouseArea {", f.read(), path)

    def test_the_named_controls(self):
        for parts, named in (
            (("MetricName.qml",), "VLink {"),
            (("BarDropdown.qml",), "component Link: VLink {"),
            (
                ("BarWidget.qml",),
                'Accessible.name: root.statusLine !== "" ? "Vitruvian, " + root.statusLine : "Vitruvian"',
            ),
            (("views", "Records.qml"), 'objectName: "records-remove"'),
            (("views", "Records.qml"), 'label: "Type delete to confirm"'),
            (("views", "Plan.qml"), "component Link: VLink {"),
            (("views", "Onboarding.qml"), 'label: "Height, inches"'),
            (("views", "Details.qml"), 'label: "Height, inches"'),
            (("views", "SetupForm.qml"), "label: weightsBox.modelData.weights_label"),
        ):
            self.assertIn(named, view(*parts), parts)

    def test_the_check_in_says_its_markers_and_boxes_in_words(self):
        qml = view("views", "CheckIn.qml")
        for state in ("current", "done", "skipped"):
            self.assertIn(f'", {state}"', qml)
        # the unit a first weight's question chose, else the site's (round 29)
        self.assertIn('root.site.label + " reading " + (slot.index + 1) + ", " + root.unitOf(root.site)', qml)

    def test_every_lone_dot_is_ignored(self):
        found = 0
        for path in glob.glob(os.path.join(QML, "*.qml")) + glob.glob(os.path.join(QML, "views", "*.qml")):
            with open(path, encoding="utf-8") as f:
                qml = f.read()
            self.assertNotIn('text: "Removed ·"', qml)
            for dot in re.finditer(r'text: "·"', qml):
                found += 1
                self.assertIn("Accessible.ignored: true", qml[dot.start() : qml.index("}", dot.start())], path)
        # Records' two went with its words: Yes, No and Restore are buttons now (D187). Round 18: the gate's and
        # the setup line's are VLinkedLine's one; the gear choices took two, Add's links one, the result line one,
        # and Body's and Health's status lines one each. Round 20: the one before "Don't have this" went with its
        # place at the end of the equipment line, and a line of pieces took one (VPieces). Round 69: VLinkedLine's
        # second link (Cancel after Ask ›) took one, and round 70 took it back: every question's choices are buttons
        self.assertEqual(found, 8)


@unittest.skipUnless(
    shutil.which("quickshell") and os.path.isdir(os.path.join(SHELL, "Commons")),
    "needs quickshell and the omarchy shell (tools/checkin-bench.sh)",
)
class CheckInBenchTest(unittest.TestCase):
    """The same rules with real keys, on the standard sample."""

    @classmethod
    def setUpClass(cls):
        cls.sample = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
        tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
        subprocess.run([sys.executable, "-B", tool, cls.sample], check=True, capture_output=True)

    def bench(self, scenario):
        tool = os.path.join(helpers.REPO, "tools", "checkin-bench.sh")
        out = subprocess.run([tool, self.sample, scenario], check=True, capture_output=True, text=True).stdout
        return dict(line.split("=", 1) for line in out.splitlines() if "=" in line)

    def test_a_refused_save_loses_nothing_and_a_retry_saves_it_all(self):
        m = self.bench("failed")
        notice = "The check-in was not saved. Try again."
        self.assertEqual(
            (m["esc_view"], m["esc_notice"], m["esc_site"], m["esc_text"]), ("checkin", notice, "one_leg_stand", "8")
        )
        self.assertEqual(
            (m["last_view"], m["last_notice"], m["last_site"], m["last_text"]), ("checkin", notice, "sit_to_stand", "9")
        )
        self.assertEqual(
            (m["retry_view"], m["retry_notice"], m["saved_count"]), ("health", "[Your fitness tests are saved.]", "3")
        )


if __name__ == "__main__":
    unittest.main()
