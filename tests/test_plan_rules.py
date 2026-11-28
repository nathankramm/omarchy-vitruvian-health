"""The Plan tab's rules are one length per container, never per content (the owner, 2026-11-19 07:42, three screenshots
of his plan at 100% and zoomed in: each rule was as long as the text above it). The setup's rule spans the plan's whole
width; every day's rule, and the one before the sections in one column, spans its column up to the gutter. The same at
80%, 100% and 150%, in both layouts, for 1, 3 and 7 days. Offscreen through tools/journey-bench.sh, the plans
synthetic (tools/plan_shapes.py), read as saved."""

import concurrent.futures
import os
import subprocess
import sys
import tempfile
import unittest

import helpers
from test_seamless import HAS_SHELL, NEEDS, sample

BENCH = os.path.join(helpers.REPO, "tools", "journey-bench.sh")
TOOLS = os.path.join(helpers.REPO, "tools")
STEPS = """
4000,
function () {
    var v = rig.view(), body = rig.byName("plan-body");
    rig.say("two", v.twoColumns);
    rig.say("plan_w", Math.round(body.width));
    rig.say("left_w", Math.round(v.daysWidth));
    function at(it) { var p = it.mapToItem(body, 0, 0); return Math.round(p.x) + ":" + Math.round(it.width); }
    var s = rig.byName("plan-setup-rule");
    rig.say("setup", s ? at(s) : "none");
    rig.say("days", rig.allNamed("plan-day-rule").map(at).join(","));
    var r = rig.byName("plan-rest-rule");
    rig.say("rest", r ? at(r) : "none");
},
"""
# (label, width, height): two columns at full screen, one beside a terminal
SIZES = (("wide", 1920, 1054), ("half", 960, 1054))
ZOOMS = (80, 100, 150)
DAYS = (1, 3, 7)


def shaped(days, zoom, root):
    out = os.path.join(root, f"plan-{days}-{zoom}")
    tool = os.path.join(TOOLS, "plan_shapes.py")
    subprocess.run([sys.executable, "-I", "-B", tool, sample(), out, str(days), "4", "short", str(zoom)], check=True)
    return out


def measured(data, width, height):
    work = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    path = os.path.join(work, "journey.js")
    with open(path, "w", encoding="utf-8") as f:
        f.write(STEPS)
    env = dict(os.environ, VITRUVIAN_PLANS_AS_SAVED="1", JOURNEY_TIMEOUT="240")
    out = subprocess.run([BENCH, data, "plan", path, str(width), str(height)], capture_output=True, text=True, env=env)
    return dict(line.split("=", 1) for line in out.stdout.splitlines() if "=" in line)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class RulesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        homes = {(d, z): shaped(d, z, root) for d in DAYS for z in ZOOMS}
        runs = [(d, z, size) for d in DAYS for z in ZOOMS for size in SIZES]

        def one(run):
            d, z, (_, width, height) = run
            return run, measured(homes[(d, z)], width, height)

        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            cls.m = {(d, z, size[0]): m for (d, z, size), m in pool.map(one, runs)}

    def each(self):
        for key, m in sorted(self.m.items()):
            with self.subTest(days=key[0], zoom=key[1], size=key[2]):
                yield key, m

    def test_both_layouts_are_measured(self):
        layouts = {m.get("two") for m in self.m.values()}
        self.assertEqual(layouts, {"true", "false"})

    def test_the_setup_rule_spans_the_plan(self):
        for _, m in self.each():
            self.assertEqual(m["setup"], f"0:{m['plan_w']}", m)

    def test_every_day_rule_spans_its_column(self):
        for (days, _, _), m in self.each():
            rules = [r for r in m["days"].split(",") if r]
            self.assertEqual(len(rules), days - 1, m)
            self.assertEqual(set(rules) | {f"0:{m['left_w']}"}, {f"0:{m['left_w']}"}, m)

    def test_the_rule_before_the_sections_spans_the_column(self):
        for _, m in self.each():
            if m["two"] == "false":
                self.assertEqual(m["rest"], f"0:{m['left_w']}", m)
            else:
                self.assertEqual(m["rest"], "none", m)


if __name__ == "__main__":
    unittest.main()
