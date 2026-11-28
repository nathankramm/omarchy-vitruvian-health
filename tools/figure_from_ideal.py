#!/usr/bin/env python3
"""Draw the ideal man as Leonardo's two poses, from data/figure_ratios.json and the dictionary (stdlib, deterministic).

Every edge is a monotone cubic through landmark widths, so each extreme sits on a landmark and the outline never
overshoots the data. Units are x height (y up from the soles) until the SVG is written."""

import argparse
import json
import math
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RATIOS = os.path.join(REPO, "data", "figure_ratios.json")
DICTIONARY = os.path.join(REPO, "data", "dictionary.json")
UNITS = 1000  # SVG units per height
KAPPA = 0.5522847498  # cubic quarter-ellipse


def load(ratios_path=RATIOS, dictionary_path=DICTIONARY):
    with open(ratios_path, encoding="utf-8") as f:
        spec = json.load(f)
    with open(dictionary_path, encoding="utf-8") as f:
        metrics = {m["id"]: m for m in json.load(f)["metrics"]}
    r = {**spec["heights"], **spec["widths"], **spec["lengths"], **spec["placement"]["values"]}
    for site in spec["limb_widths"]["sites"]:
        r["w_" + site] = metrics[site]["ideal_ratio"]["male"] / math.pi
    r["legs_rise"] = spec["raised_pose"]["legs_rise"]
    r["fingertip_height"] = spec["raised_pose"]["fingertip_height"]
    return r


def layout(r):
    """Every derived position the drawing uses, from the ratios and the placement rules."""
    g = dict(r)
    g["chin"] = 1 - r["head_length"]
    g["y_neck"] = (g["chin"] + r["cervicale"]) / 2
    g["y_thigh"] = r["crotch"] - r["thigh_below_crotch"]
    g["y_lower_thigh"] = r["knee_mid_patella"] + r["thigh_above_knee_frac"] * (r["crotch"] - r["knee_mid_patella"])
    g["y_calf"] = r["knee_mid_patella"] - r["calf_frac"] * (r["knee_mid_patella"] - r["ankle"])
    g["y_ankle_w"] = r["ankle_width_factor"] * r["ankle"]
    g["leg_axis"] = r["w_thigh_upper"] / 2
    g["x_acromion"] = r["biacromial"] / 2
    g["arm_length"] = r["span"] / 2 - g["x_acromion"]
    g["arm_axis"] = r["acromion"] - r["w_biceps_flexed"] / 2
    g["y_armpit"] = r["acromion"] - r["w_biceps_flexed"]
    g["u_wrist"] = g["arm_length"] - r["hand_length"]
    forearm_only = r["forearm_hand"] - r["hand_length"]
    g["u_elbow"] = g["u_wrist"] * r["shoulder_elbow"] / (r["shoulder_elbow"] + forearm_only)
    g["u_biceps"] = g["u_elbow"] / 2
    g["u_hand"] = g["u_wrist"] + r["hand_breadth_frac"] * r["hand_length"]
    g["heel_x"] = g["leg_axis"] - r["w_ankle"] / 2
    g["toe_x"] = g["heel_x"] + r["foot_length"]
    g["radius"] = r["waist_navel"]
    return g


# --- curves: a segment is a cubic (p0, p1, p2, p3), each p an (x, y) pair


def monotone(knots):
    """Fritsch-Carlson monotone cubic through (axial, offset) knots: no overshoot, extremes on the knots."""
    n = len(knots)
    d = [(knots[k + 1][1] - knots[k][1]) / (knots[k + 1][0] - knots[k][0]) for k in range(n - 1)]
    m = [d[0]] + [0.0 if d[k - 1] * d[k] <= 0 else (d[k - 1] + d[k]) / 2 for k in range(1, n - 1)] + [d[-1]]
    for k in range(n - 1):
        if d[k] == 0:
            m[k] = m[k + 1] = 0.0
            continue
        a, b = m[k] / d[k], m[k + 1] / d[k]
        if a * a + b * b > 9:
            t = 3 / math.hypot(a, b)
            m[k], m[k + 1] = t * a * d[k], t * b * d[k]
    segs = []
    for k in range(n - 1):
        (a0, o0), (a1, o1) = knots[k], knots[k + 1]
        h = a1 - a0
        segs.append(((a0, o0), (a0 + h / 3, o0 + m[k] * h / 3), (a1 - h / 3, o1 - m[k + 1] * h / 3), (a1, o1)))
    return segs


def line(p, q):
    return (
        p,
        (p[0] + (q[0] - p[0]) / 3, p[1] + (q[1] - p[1]) / 3),
        (q[0] - (q[0] - p[0]) / 3, q[1] - (q[1] - p[1]) / 3),
        q,
    )


def bridge(p, tp, q, tq):
    """A cubic from p leaving along tp to q arriving along tq."""
    d = math.dist(p, q) / 3
    np_, nq = math.hypot(*tp), math.hypot(*tq)
    return (p, (p[0] + tp[0] / np_ * d, p[1] + tp[1] / np_ * d), (q[0] - tq[0] / nq * d, q[1] - tq[1] / nq * d), q)


def mapped(segs, f):
    return [tuple(f(p) for p in s) for s in segs]


def along_y(segs):
    """(y, x) knots back to (x, y)."""
    return mapped(segs, lambda p: (p[1], p[0]))


def rotate(segs, pivot, angle):
    c, s = math.cos(angle), math.sin(angle)
    px, py = pivot

    def f(p):
        dx, dy = p[0] - px, p[1] - py
        return (px + c * dx - s * dy, py + s * dx + c * dy)

    return mapped(segs, f)


def reverse(segs):
    return [tuple(reversed(s)) for s in reversed(segs)]


def mirror(segs):
    return reverse(mapped(segs, lambda p: (-p[0], p[1])))


def tangent_out(seg):
    return (seg[1][0] - seg[0][0], seg[1][1] - seg[0][1])


def tangent_in(seg):
    return (seg[3][0] - seg[2][0], seg[3][1] - seg[2][1])


# --- the body, right half (x > 0); the left half is its mirror


def head(g):
    a, cy = g["head_breadth"] / 2, 1 - g["head_length"] / 2
    pts = [(0, 1), (a, cy), (0, g["chin"]), (-a, cy), (0, 1)]
    segs = []
    for k in range(4):
        p, q = pts[k], pts[k + 1]
        if k % 2 == 0:
            c1, c2 = (p[0] + (q[0] - p[0]) * KAPPA, p[1]), (q[0], q[1] + (p[1] - q[1]) * KAPPA)
        else:
            c1, c2 = (p[0], p[1] + (q[1] - p[1]) * KAPPA), (q[0] + (p[0] - q[0]) * KAPPA, q[1])
        segs.append((p, c1, c2, q))
    return segs


def neck(g):
    x = g["w_neck"] / 2
    a, b, cy = g["head_breadth"] / 2, g["head_length"] / 2, 1 - g["head_length"] / 2
    y_join = cy - b * math.sqrt(1 - (x / a) ** 2)
    return along_y(monotone([(y_join, x), (g["y_neck"], x), (g["cervicale"], x)]))


def trapezius(g, end):
    x0, y0 = g["w_neck"] / 2, g["cervicale"]
    dx, dy = end[0] - x0, y0 - end[1]
    return [((x0, y0), (x0 + 0.4 * dx, y0 - 0.1 * dy), (end[0] - 0.3 * dx, end[1] + 0.35 * dy), end)]


def arm_pivot(g):
    return (g["x_acromion"], g["arm_axis"])


def arm_edges(g):
    """The level arm as (top, bottom) in (u, v) about the pivot: u along the arm, v up."""
    half = {
        0.0: g["w_biceps_flexed"] / 2,
        g["u_biceps"]: g["w_biceps_flexed"] / 2,
        g["u_elbow"]: g["w_forearm_flexed"] / 2,
        g["u_wrist"]: g["w_wrist"] / 2,
        g["u_hand"]: g["hand_breadth"] / 2,
        g["arm_length"]: 0.0,
    }
    knots = sorted(half.items())
    top = monotone(knots)
    bottom = reverse(mapped(top, lambda p: (p[0], -p[1])))
    return top, bottom


def arm(g, angle):
    """The right arm from its top edge at the shoulder to its underside at u = 0, rotated up by angle."""
    top, bottom = arm_edges(g)
    pivot = arm_pivot(g)
    shift = mapped(top + bottom, lambda p: (pivot[0] + p[0], pivot[1] + p[1]))
    return rotate(shift, pivot, angle)


def leg_knots(g):
    ax = g["leg_axis"]
    outer = [
        (g["y_thigh"], ax + g["w_thigh_upper"] / 2),
        (g["y_lower_thigh"], ax + g["w_thigh_above_knee"] / 2),
        (g["y_calf"], ax + g["w_calf"] / 2),
        (g["y_ankle_w"], ax + g["w_ankle"] / 2),
    ]
    inner = [(y, 2 * ax - x) for y, x in reversed(outer)]
    return outer, inner


def foot(g):
    """Turned out as in Leonardo: outer ankle, instep, toe, sole, heel, inner ankle."""
    ax, t = g["leg_axis"], g["toe_height"]
    a = (ax + g["w_ankle"] / 2, g["y_ankle_w"])
    toe_top = (g["toe_x"] - t / 2, t)
    tip = (g["toe_x"], t / 2)
    toe_bottom = (g["toe_x"] - t / 2, 0.0)
    heel_bottom = (g["heel_x"] + t, 0.0)
    heel_back = (g["heel_x"], t)
    inner = (g["heel_x"], g["y_ankle_w"])
    k = KAPPA * t / 2
    instep = (a, (a[0], g["ankle"]), (a[0] + 0.5 * (toe_top[0] - a[0]), t + 0.35 * (g["ankle"] - t)), toe_top)
    return [
        instep,
        (toe_top, (toe_top[0] + k, t), (tip[0], tip[1] + k), tip),
        (tip, (tip[0], tip[1] - k), (toe_bottom[0] + k, 0.0), toe_bottom),
        line(toe_bottom, heel_bottom),
        (heel_bottom, (heel_bottom[0] - KAPPA * t, 0.0), (heel_back[0], heel_back[1] - KAPPA * t), heel_back),
        line(heel_back, inner),
    ]


def leg(g):
    """Outer edge from the thigh down, the foot, the inner edge up to the top of the thigh."""
    outer, inner = leg_knots(g)
    return along_y(monotone(outer)) + foot(g) + along_y(monotone(inner))


def torso_and_outer_leg(g):
    outer, _ = leg_knots(g)
    torso = [
        (g["y_armpit"], g["chest_breadth"] / 2),
        (g["chest"], g["chest_breadth"] / 2),
        (g["waist_navel"], g["waist_breadth"] / 2),
        (g["buttock"], g["hip_breadth"] / 2),
    ]
    return along_y(monotone(torso + outer))


def level_right_half(g):
    top_bottom = arm(g, 0.0)
    shoulder = top_bottom[0][0]
    under = top_bottom[-1][3]
    armpit = (g["chest_breadth"] / 2, g["y_armpit"])
    _, inner = leg_knots(g)
    crotch_line = line((0.0, g["y_thigh"]), (0.0, g["crotch"]))
    return (
        neck(g)
        + trapezius(g, shoulder)
        + top_bottom
        + [line(under, armpit)]
        + torso_and_outer_leg(g)
        + foot(g)
        + along_y(monotone(inner))
        + [crotch_line]
    )


def raised_angles(g):
    """Leonardo's rule: fingertips to the top of the head; legs apart until the soles rise 1/14."""
    phi = math.asin((g["fingertip_height"] - g["arm_axis"]) / g["arm_length"])
    pivot = (g["leg_axis"], g["trochanter"])
    lo, hi = 0.0, math.pi / 3
    for _ in range(60):
        mid = (lo + hi) / 2
        if lowest(rotate(leg(g), pivot, mid)) < g["legs_rise"]:
            lo = mid
        else:
            hi = mid
    return phi, (lo + hi) / 2


def raised_right(g):
    """The raised pose's arm and leg (the torso is the level pose's)."""
    phi, theta = raised_angles(g)
    limb = arm(g, phi)
    armpit = (g["chest_breadth"] / 2, g["y_armpit"])
    under = limb[-1][3]
    arm_path = trapezius(g, limb[0][0]) + limb + [bridge(under, tangent_in(limb[-1]), armpit, (0.0, -1.0))]
    pivot = (g["leg_axis"], g["trochanter"])
    spread = rotate(leg(g), pivot, theta)
    # The spread thigh starts above the hip point, so the raised outline leaves the torso at the waist.
    waist = (g["waist_breadth"] / 2, g["waist_navel"])
    crotch = (0.0, g["crotch"])
    leg_path = (
        [bridge(waist, (0.0, -1.0), spread[0][0], tangent_out(spread[0]))]
        + spread
        + [bridge(spread[-1][3], tangent_in(spread[-1]), crotch, (-1.0, 0.0))]
    )
    return arm_path, leg_path


def sample(segs, n=48):
    pts = []
    for p0, p1, p2, p3 in segs:
        for i in range(n + 1):
            t = i / n
            u = 1 - t
            pts.append(
                (
                    u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1],
                )
            )
    return pts


def lowest(segs):
    return min(p[1] for p in sample(segs))


# --- SVG


def fmt(v):
    s = f"{v * UNITS:.1f}"
    return "0.0" if s == "-0.0" else s


def to_svg(g, p):
    return f"{fmt(p[0])},{fmt(2 * g['radius'] - p[1])}"


def path_d(g, segs):
    out = ["M" + to_svg(g, segs[0][0])]
    for s in segs:
        out.append("C" + " ".join(to_svg(g, p) for p in s[1:]))
    return " ".join(out)


def svg(g, color="currentColor", stroke=10.0, ghost_opacity=0.4, background=None):
    r = g["radius"]
    margin = stroke
    side = 2 * r * UNITS + 2 * margin
    half = level_right_half(g)
    body = half + mirror(half)
    arm_path, leg_path = raised_right(g)
    raised = [arm_path, mirror(arm_path), leg_path, mirror(leg_path)]
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="{-r * UNITS - margin:.1f} {-margin:.1f} {side:.1f} {side:.1f}">',
    ]
    if background:
        lines.append(
            f'<rect x="{-r * UNITS - margin:.1f}" y="{-margin:.1f}" width="{side:.1f}" '
            f'height="{side:.1f}" fill="{background}"/>'
        )
    lines += [
        f'<g fill="none" stroke="{color}" stroke-width="{stroke:.2f}" stroke-linejoin="round" stroke-linecap="round">',
        f'<rect id="square" x="{fmt(-0.5)}" y="{fmt(2 * r - 1)}" width="{fmt(1)}" height="{fmt(1)}"/>',
        f'<circle id="circle" cx="0.0" cy="{fmt(r)}" r="{fmt(r)}"/>',
        '<g id="level">',
        f'<path id="head" d="{path_d(g, head(g))}"/>',
        f'<path id="body" d="{path_d(g, body)}"/>',
        "</g>",
        f'<g id="raised" opacity="{ghost_opacity:g}">',
    ]
    lines += [f'<path d="{path_d(g, segs)}"/>' for segs in raised]
    lines += ["</g>", "</g>", "</svg>"]
    return "\n".join(lines) + "\n"


def report(g):
    phi, theta = raised_angles(g)
    tip = rotate([((g["x_acromion"] + g["arm_length"], g["arm_axis"]),) * 4], arm_pivot(g), phi)[0][0]
    _, leg_path = raised_right(g)
    sole = min(sample(leg_path), key=lambda p: p[1])
    r, cy = g["radius"], g["waist_navel"]
    return {
        "arm_raise_deg": round(math.degrees(phi), 2),
        "leg_spread_deg": round(math.degrees(theta), 2),
        "fingertip": [round(v, 4) for v in tip],
        "fingertip_to_circle": round(math.hypot(tip[0], tip[1] - cy) - r, 4),
        "lowest_sole": [round(v, 4) for v in sole],
        "lowest_sole_to_circle": round(math.hypot(sole[0], sole[1] - cy) - r, 4),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", help="write here instead of stdout")
    ap.add_argument("--color", default="currentColor")
    ap.add_argument("--background")
    ap.add_argument("--stroke", type=float, default=10.0, help="line weight in SVG units (1000 = height)")
    ap.add_argument("--ghost-opacity", type=float, default=0.4)
    ap.add_argument("--report", action="store_true", help="print the raised pose against the circle, as JSON")
    ap.add_argument("--ratios", default=RATIOS, help="another figure_ratios.json (the test's positive control)")
    a = ap.parse_args(argv)
    g = layout(load(a.ratios))
    if a.report:
        print(json.dumps(report(g), indent=1))
        return 0
    text = svg(g, a.color, a.stroke, a.ghost_opacity, a.background)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
