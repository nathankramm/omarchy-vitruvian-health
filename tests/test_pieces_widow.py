"""Round 64, item 5: the Plan tab's setup line ("Home: … · 4 days a week · 60 min · left shoulder") put "left shoulder"
alone on a line of its own at widths from 756 px. A line of pieces now never leaves its last piece alone after a line of
two or more: the piece before it starts the last line too. Swept across widths, offscreen, through
tools/journey-bench.sh: no widow, every piece inside the line, and no dot painted at a line's end."""

import json
import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

WIDTHS = range(300, 900, 4)


def sweep(name):
    steps = ['{ wait: "Make a plan" },']
    for w in WIDTHS:
        steps.append(f'function () {{ rig.byName("{name}").width = {w}; }}, {{ ms: 60 }},')
        steps.append(
            """function () {
            var f = rig.byName("NAME"), lines = {}, dots = 0, out = 0;
            for (var i = 0; i < f.children.length; i++) {
                var c = f.children[i];
                if (c.modelData === undefined || !c.visible) continue;
                var y = Math.round(c.y);
                (lines[y] = lines[y] || []).push(c.modelData);
                if (c.x + c.children[0].width > f.width - f.leftPadding - f.rightPadding + 1) out += 1;
                var dot = c.children[1], next = f.children[i + 1];
                var shown = dot.visible && dot.opacity > 0;
                if (shown && (!next || next.modelData === undefined || Math.round(next.y) !== y)) dots += 1;
            }
            var ys = Object.keys(lines).map(Number).sort(function (a, b) { return a - b; });
            var rows = ys.map(function (y) { return lines[y]; });
            rig.say("at_WIDTH", JSON.stringify({ lines: rows, out: out, dots: dots }));
        },""".replace("NAME", name).replace("WIDTH", str(w))
        )
    return "\n".join(steps)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class SetupLineWidowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        m = journey(sample(), "plan", sweep("setup-line"))
        cls.miss = m.get("miss")
        cls.at = {int(k[3:]): json.loads(v) for k, v in m.items() if k.startswith("at_")}

    def test_every_width_was_measured(self):
        self.assertIsNone(self.miss)
        self.assertEqual(sorted(self.at), list(WIDTHS))

    def test_the_last_piece_never_stands_alone_after_two_or_more(self):
        for w, got in self.at.items():
            lines = got["lines"]
            with self.subTest(width=w, lines=lines):
                self.assertFalse(len(lines) >= 2 and len(lines[-1]) == 1 and len(lines[-2]) >= 2)

    def test_the_widths_that_widowed_it_keep_left_shoulder_with_60_min(self):
        for w in range(756, 788, 4):
            with self.subTest(width=w):
                self.assertEqual(self.at[w]["lines"][-1], ["60\u00a0min", "left shoulder"])

    def test_every_piece_inside_the_line_and_no_dot_at_a_lines_end(self):
        for w, got in self.at.items():
            with self.subTest(width=w):
                self.assertEqual((got["out"], got["dots"]), (0, 0), got["lines"])


if __name__ == "__main__":
    unittest.main()
