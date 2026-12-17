"""The Health view's tables use the Body table's widths, and the hand tests are chosen from one link (D82)."""

import os
import re
import shutil
import unittest

import helpers
from test_seamless import HAS_SHELL, NEEDS, journey, sample


def view(name):
    with open(os.path.join(helpers.REPO, "qml", "views", name), encoding="utf-8") as f:
        return f.read()


class HealthViewTest(unittest.TestCase):
    def test_same_column_widths_as_body(self):
        body, health = view("Body.qml"), view("Health.qml")
        col = re.search(r"readonly property real col: (.+)", body).group(1)
        self.assertIn(f"readonly property real col: {col}", health)
        # zoomed with the window (round 32)
        tape = re.search(r"width: (Zoom\.px\(parent, Style\.space\(\d+\)\))\n\s+text: tapeRow", body)
        self.assertIn("Style.space(200)", tape.group(0))
        self.assertIn("readonly property real labelWidth: Zoom.px(parent, Style.space(200))", health)
        self.assertNotIn("Style.space(240)", health)

    def test_every_table_has_the_same_columns_in_the_same_order(self):
        """D155, D165: three columns in the same places in Daily, Fitness and Labs: the bold value,
        its dim context, the comparison. Daily: 30-day average · Date · Ideal (D166)."""
        health = view("Health.qml")
        head = health.split("component TableHead: Row {", 1)[1].split("\n    }\n", 1)[0]
        self.assertEqual(re.findall(r"text: head\.(\w+)", head), ["value", "context", "comparison"])
        self.assertIn('property string value: "Latest"', head)
        self.assertIn('property string context: "Date"', head)
        heads = re.findall(r"TableHead \{([^}]*)\}", health)
        self.assertEqual(
            [re.findall(r'(\w+): "([^"]+)"', h) for h in heads],
            [
                [("value", "30-day average"), ("comparison", "Ideal")],
                [("comparison", "Ideal")],
                [("comparison", "Lab's range")],
            ],
        )
        # no table keeps a header of its own
        for old in ('text: "You"', 'text: "Value"'):
            self.assertNotIn(old, health)
        # each table's cells follow its header: the value, the date, the comparison
        for row, fields in (
            # D166: Daily's mean first, then its newest reading's date, no latest value
            ("daily", ["mean30", "date", "ideal"]),
            ("fit", ["latest", "date", "ideal"]),
            ("lab", ["text", "date", "lab_range"]),
        ):
            cells = re.findall(rf"text: {row}\.modelData\.(\w+)", health)
            self.assertEqual([c for c in cells if c not in ("label", "unit")], fields, row)

    def test_bold_value_then_dim_context(self):
        """D165, D166: in every table the first cell is bold and the second, the date, dim."""
        health = view("Health.qml")
        for row, value, context in (("daily", "mean30", "date"), ("fit", "latest", "date"), ("lab", "text", "date")):
            block = health.split(f"text: {row}.modelData.{value}", 1)[1]
            self.assertTrue(block.lstrip().startswith("font.bold: true") or "font.bold: true" in block[:80], row)
            after = block.split(f"text: {row}.modelData.{context}", 1)[1]
            self.assertTrue("dim: true" in after[:60] or f"old: {row}.modelData.old" in after[:60], row)
        self.assertNotIn("daily.modelData.latest", health)

    def test_a_date_past_its_limit_takes_the_attention_color_and_stays_dim_until_then(self):
        """D185: DateCell is dim like any date, and only its `old` paints it."""
        cell = view("Health.qml").split("component DateCell: Cell {", 1)[1].split("}", 1)[0]
        self.assertIn("dim: !old", cell)
        self.assertIn("color: old && root.card ? root.card.theme.attention : Commons.Color.foreground", cell)

    def test_the_button_comes_first_then_its_status(self):
        """The owner's call: "I believe that will read cleaner"."""
        row = view("Health.qml").split('objectName: "fitness-status"', 1)[1]
        self.assertLess(row.index('objectName: "start-fitness"'), row.index("root.health.fitness_status.text"))
        row = view("Body.qml").split("// one button and one line under the table", 1)[1]
        self.assertLess(row.index('objectName: "start-checkin"'), row.index("root.body.tape_status.text"))

    def test_three_sections(self):
        """D163: Daily, Fitness and Labs; no Other results in the view or the engine."""
        health = view("Health.qml")
        self.assertEqual(re.findall(r'Heading \{\n\s+text: "([^"]+)"', health), ["Daily", "Fitness", "Labs"])
        self.assertNotIn("Other results", health)
        self.assertNotIn("health.other", health)

    def test_no_chooser_anywhere(self):
        """D155: no "Choose your tests", no skip verb, no "I don't do this one"."""
        for folder in ("qml", "python"):
            for root, _, files in os.walk(os.path.join(helpers.REPO, folder)):
                for name in files:
                    if not name.endswith((".qml", ".py")):
                        continue
                    with open(os.path.join(root, name), encoding="utf-8") as f:
                        text = f.read()
                    for gone in (
                        "Choose your tests",
                        "fitness-skip",
                        "fitness_choices",
                        "skip_label",
                        "don\\u2019t do this one",
                        "don’t do this one",
                    ):
                        self.assertNotIn(gone, text, name)

    def test_the_fitness_button_opens_the_fitness_check_in(self):
        health = view("Health.qml")
        self.assertIn("text: root.health ? root.health.fitness_status.button", health)
        self.assertIn('onClicked: root.host.goAfterClick("fitness")', health)

    def test_a_button_that_opens_a_view_with_the_keyboard_waits_for_its_click(self):
        """D156: a view's own button never switches straight to a view that takes the keyboard on
        open (the check-in, onboarding): the first key would be lost."""
        views = os.path.join(helpers.REPO, "qml", "views")
        for name in sorted(os.listdir(views)):
            text = view(name)
            for target in ("checkin", "fitness", "onboarding"):
                self.assertNotRegex(text, rf'on(Clicked|Tapped): root\.host\.go\("{target}"\)', name)
        panel = view("../Panel.qml")
        self.assertRegex(
            panel, r"function goAfterClick\(name\) \{\s+Qt\.callLater\(function \(\) \{\s+root\.go\(name\);"
        )
        for name, target in (("Body.qml", "checkin"), ("Onboarding.qml", "checkin"), ("Health.qml", "fitness")):
            self.assertIn(f'onClicked: root.host.goAfterClick("{target}")', view(name), name)


# each button's words and the words beside it: how far their first lines sit apart
BESIDE = """
        {{ until: function () {{ return rig.byName("{button}") !== null; }} }},
        600,
        function () {{
            var button = rig.byName("{button}"), status = button.parent.children[1];
            rig.say("status", rig.plainOf(status.children[0].text));
            rig.say("apart", (rig.baselineOf(status) - rig.baselineOf(button)).toFixed(1));
        }},
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class StatusLineTest(unittest.TestCase):
    def test_the_status_is_level_with_its_button(self):
        """Round 74, its pictures of every view: "Due Feb 15, 2027" sat 4 px above "Start fitness tests"."""
        data = sample()
        for name, button, says in (("body", "start-checkin", "Last check-in"), ("health", "start-fitness", "Due")):
            for width in (1100, 760):
                with self.subTest(view=name, width=width):
                    m = journey(data, name, BESIDE.format(button=button), width=width)
                    self.assertNotIn("miss", m, m.get("miss"))
                    self.assertIn(says, m["status"])
                    self.assertLessEqual(abs(float(m["apart"])), 0.5, m)


if __name__ == "__main__":
    unittest.main()


SHELL = os.path.join(os.environ.get("OMARCHY_PATH", "/usr/share/omarchy"), "shell")


def health_bench(width):
    import subprocess
    import sys
    import tempfile

    sample = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
    tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
    subprocess.run([sys.executable, "-B", tool, sample, "--overflow"], check=True, capture_output=True)
    bench = os.path.join(helpers.REPO, "tools", "health-bench.sh")
    out = subprocess.run([bench, sample, str(width)], check=True, capture_output=True, text=True).stdout
    lines = out.splitlines()
    m = dict(line.split("=", 1) for line in lines if "=" in line and not line.startswith("wrapped="))
    m["wrapped"] = [line.split("=", 1)[1] for line in lines if line.startswith("wrapped=")]
    return m


@unittest.skipUnless(
    shutil.which("quickshell") and os.path.isdir(os.path.join(SHELL, "Commons")),
    "needs quickshell and the omarchy shell (tools/health-bench.sh)",
)
class NoWrapTest(unittest.TestCase):
    """D165: no Health row wraps at 760 px (Panel's minimumSize width), with every lab, the longest
    daily texts ("< 120/80 mmHg", "Your own trend") and every fitness test in the overflow sample."""

    def test_nothing_wraps_at_760(self):
        m = health_bench(760)
        self.assertEqual(m["width"], "760")
        self.assertEqual(m["heads"], "3")
        # 5 daily rows, 4 fitness tests, the 17 labs
        self.assertEqual(m["rows"], "26")
        self.assertEqual((m["most_lines"], m["wrapped"]), ("1", []))

    def test_the_bench_sees_a_wrap(self):
        """The instrument: at 300 px the long cells wrap and the bench reports them."""
        m = health_bench(300)
        self.assertIn("< 120/80\u00a0mmHg", m["wrapped"])
        self.assertEqual(m["most_lines"], "2")
