"""The engine figure, measured back from its SVG: every drawn ratio within 1 % of data/figure_ratios.json.

The measuring code is this file's own; it imports nothing from tools/figure_from_ideal.py."""

import json
import math
import os
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

import helpers

TOOL = os.path.join(helpers.REPO, "tools", "figure_from_ideal.py")
RATIOS = os.path.join(helpers.REPO, "data", "figure_ratios.json")
COMMITTED = os.path.join(helpers.REPO, "docs", "icon-options", "engine-figure", "figure.svg")
SVG = "{http://www.w3.org/2000/svg}"
TOLERANCE = 0.01


def run_tool(*args):
    return subprocess.run([sys.executable, "-I", "-B", TOOL, *args], check=True, capture_output=True, text=True).stdout


def expected():
    with open(RATIOS, encoding="utf-8") as f:
        spec = json.load(f)
    with open(os.path.join(helpers.REPO, "data", "dictionary.json"), encoding="utf-8") as f:
        metrics = {m["id"]: m for m in json.load(f)["metrics"]}
    e = {**spec["heights"], **spec["widths"], **spec["lengths"], **spec["placement"]["values"]}
    for site in spec["limb_widths"]["sites"]:
        e["w_" + site] = metrics[site]["ideal_ratio"]["male"] / math.pi
    e["legs_rise"] = spec["raised_pose"]["legs_rise"]
    e["fingertip_height"] = spec["raised_pose"]["fingertip_height"]
    return e


def segments(d):
    nums = [tuple(float(v) for v in pair.split(",")) for pair in d.replace("M", " ").replace("C", " ").split()]
    start, rest = nums[0], nums[1:]
    segs = []
    for k in range(0, len(rest), 3):
        segs.append((start, rest[k], rest[k + 1], rest[k + 2]))
        start = rest[k + 2]
    return segs


def flatten(segs, n=64):
    pts = []
    for p0, p1, p2, p3 in segs:
        for i in range(n + 1):
            t, u = i / n, 1 - i / n
            pts.append(
                tuple(
                    u**3 * a + 3 * u * u * t * b + 3 * u * t * t * c + t**3 * d
                    for a, b, c, d in zip(p0, p1, p2, p3, strict=True)
                )
            )
    return pts


def crossings(pts, level, axis):
    """Where the polyline crosses the line {axis} = level (axis 1: horizontal line, 0: vertical)."""
    other = 1 - axis
    out = []
    for p, q in zip(pts, pts[1:], strict=False):
        lo, hi = sorted((p[axis], q[axis]))
        if lo <= level < hi:
            t = (level - p[axis]) / (q[axis] - p[axis])
            out.append(p[other] + t * (q[other] - p[other]))
    return sorted(out)


def corners(segs, min_deg=10):
    """On-curve points where the outline turns by more than min_deg."""
    out = []
    for a, b in zip(segs, segs[1:], strict=False):
        t_in = (a[3][0] - a[2][0], a[3][1] - a[2][1])
        t_out = (b[1][0] - b[0][0], b[1][1] - b[0][1])
        if math.hypot(*t_in) == 0 or math.hypot(*t_out) == 0:
            continue
        cos = (t_in[0] * t_out[0] + t_in[1] * t_out[1]) / (math.hypot(*t_in) * math.hypot(*t_out))
        if math.degrees(math.acos(max(-1.0, min(1.0, cos)))) > min_deg:
            out.append(a[3])
    return out


class Drawing:
    """The SVG in height units: x from the midline, y up from the square's base."""

    def __init__(self, text):
        root = ET.fromstring(text)
        els = {el.get("id"): el for el in root.iter() if el.get("id")}
        sq = els["square"]
        self.side = float(sq.get("height"))
        self.x0 = float(sq.get("x")) + self.side / 2
        self.base = float(sq.get("y")) + self.side
        circle = els["circle"]
        self.circle = (self.y(float(circle.get("cy"))), float(circle.get("r")) / self.side)
        self.head = self.load(els["head"].get("d"))
        self.body = self.load(els["body"].get("d"))
        self.raised = [self.load(p.get("d")) for p in els["raised"].iter(SVG + "path")]

    def y(self, v):
        return (self.base - v) / self.side

    def load(self, d):
        return [tuple(((x - self.x0) / self.side, self.y(y)) for x, y in s) for s in segments(d)]


class FigureMeasureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.svg = run_tool()
        cls.d = Drawing(cls.svg)
        cls.e = expected()

    def measures(self, d):
        """{name: (drawn, expected)} for every ratio the level pose shows."""
        e = self.e
        body = flatten(d.body)
        head = flatten(d.head)
        right = [p for p in body if p[0] > 0]
        sole = min(p[1] for p in body)
        top = max(p[1] for p in head)

        def width_at(y):
            xs = crossings(body, y, 1)
            return xs[-1] - xs[0]

        def right_leg_at(y):
            xs = [x for x in crossings(body, y, 1) if x >= -1e-9]
            return xs[-1] - xs[-2]

        x_acromion = e["biacromial"] / 2
        arm_length = e["span"] / 2 - x_acromion
        u_wrist = arm_length - e["hand_length"]
        u_elbow = u_wrist * e["shoulder_elbow"] / (e["shoulder_elbow"] + e["forearm_hand"] - e["hand_length"])
        u_hand = u_wrist + e["hand_breadth_frac"] * e["hand_length"]
        arm = [p for p in body if p[1] > 0.6]

        def arm_at(u):
            ys = crossings(arm, x_acromion + u, 0)
            return ys[-1] - ys[0]

        steps = [u_elbow + (u_hand - u_elbow) * i / 400 for i in range(401)]
        u_narrow = min(steps, key=arm_at)
        shoulder = max((c for c in corners(d.body) if c[0] > e["w_neck"] / 2 + 0.001), key=lambda c: c[1])
        neck_base = max((c for c in corners(d.body) if 0 < c[0] <= e["w_neck"] / 2 + 0.001), key=lambda c: c[1])
        knee, crotch, ankle = e["knee_mid_patella"], e["crotch"], e["ankle"]
        chin = 1 - e["head_length"]
        foot = [p for p in right if p[1] < 0.02]
        return {
            "stature": (top - sole, 1.0),
            "head_breadth": (max(p[0] for p in head) - min(p[0] for p in head), e["head_breadth"]),
            "head_length": (top - min(p[1] for p in head), e["head_length"]),
            "neck": (width_at((chin + e["cervicale"]) / 2), e["w_neck"]),
            "cervicale": (neck_base[1], e["cervicale"]),
            "acromion": (shoulder[1], e["acromion"]),
            "biacromial": (2 * shoulder[0], e["biacromial"]),
            "chest_breadth": (width_at(e["chest"]), e["chest_breadth"]),
            "waist_breadth": (width_at(e["waist_navel"]), e["waist_breadth"]),
            "hip_breadth": (width_at(e["buttock"]), e["hip_breadth"]),
            "crotch": (max(p[1] for p in body if abs(p[0]) < 1e-6 and p[1] < 0.6), crotch),
            "thigh_upper": (right_leg_at(crotch - e["thigh_below_crotch"]), e["w_thigh_upper"]),
            "thigh_above_knee": (
                right_leg_at(knee + e["thigh_above_knee_frac"] * (crotch - knee)),
                e["w_thigh_above_knee"],
            ),
            "calf": (right_leg_at(knee - e["calf_frac"] * (knee - ankle)), e["w_calf"]),
            "ankle": (right_leg_at(e["ankle_width_factor"] * ankle), e["w_ankle"]),
            "foot_length": (max(p[0] for p in foot) - min(p[0] for p in foot), e["foot_length"]),
            "span": (max(p[0] for p in body) - min(p[0] for p in body), e["span"]),
            "biceps_flexed": (arm_at(u_elbow / 2), e["w_biceps_flexed"]),
            "forearm_flexed": (arm_at(u_elbow), e["w_forearm_flexed"]),
            "wrist": (arm_at(u_narrow), e["w_wrist"]),
            "hand_length": (arm_length - u_narrow, e["hand_length"]),
            "hand_breadth": (arm_at(u_hand), e["hand_breadth"]),
            "navel": (d.circle[0], e["waist_navel"]),
            "circle_radius": (d.circle[1], e["waist_navel"]),
        }

    def off(self, d):
        return {k: (got, want) for k, (got, want) in self.measures(d).items() if abs(got / want - 1) > TOLERANCE}

    def test_every_ratio_within_one_percent(self):
        self.assertEqual(self.off(self.d), {})

    def test_the_square_rests_on_the_soles(self):
        self.assertAlmostEqual(min(p[1] for p in flatten(self.d.body)), 0.0, delta=0.001)

    def test_raised_fingertips_reach_the_top_of_the_head(self):
        tip = max(p[1] for path in self.d.raised[:2] for p in flatten(path))
        self.assertAlmostEqual(tip, self.e["fingertip_height"], delta=TOLERANCE * self.e["fingertip_height"])

    def test_raised_soles_rise_one_fourteenth(self):
        sole = min(p[1] for path in self.d.raised[2:] for p in flatten(path))
        self.assertAlmostEqual(sole, self.e["legs_rise"], delta=TOLERANCE * self.e["legs_rise"])

    def test_deterministic(self):
        self.assertEqual(run_tool(), self.svg)

    @unittest.skipUnless(helpers.DEV_REPO, "the committed figure stays in the dev repo (docs/icon-options)")
    def test_equal_to_the_committed_svg(self):
        with open(COMMITTED, encoding="utf-8") as f:
            self.assertEqual(f.read(), self.svg)

    def test_positive_control_a_two_percent_stretch_is_caught(self):
        with open(RATIOS, encoding="utf-8") as f:
            spec = json.load(f)
        spec["widths"]["waist_breadth"] *= 1.02
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "ratios.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(spec, f)
            stretched = Drawing(run_tool("--ratios", path))
        self.assertEqual(list(self.off(stretched)), ["waist_breadth"])


if __name__ == "__main__":
    unittest.main()
