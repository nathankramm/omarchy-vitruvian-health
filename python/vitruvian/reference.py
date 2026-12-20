"""Definitions (D135): one read-only row per metric, built from data/dictionary.json and
data/sources.json, never hand-kept."""

import json
import os

from . import apple_health, daily, dictionary, health_auto_export, health_connect, ideal, units, whoop
from .dictionary import PLUGIN_ROOT

SOURCES_PATH = os.path.join(PLUGIN_ROOT, "data", "sources.json")
# a lab's evidence (D163) and a daily metric's (D164): its role (labs) or direction (daily) and every
# citation, without its finding (D174); the note for the plan stays in the brief. "" elsewhere
LAB_FIELDS = ("role", "direction", "evidence")
ROLE_TEXT = {
    "outcome": "Outcome: a plan can move it.",
    "gate": "Gate: it changes what a plan may do.",
    "context": "Context: measured once; a plan adapts to it.",
}
PLAIN = str.maketrans({"µ": "u", "³": "^3", "⁹": "^9", "²": "2"})
# a display unit that is a format, not a spelling: heights show as 6′2″ (D175)
SPOKEN_UNITS = {"ft_in": "ft and in"}
# D149: every row also collapses to one line, "Name · ideal X ›"
TITLE = "Definitions"
TERMS_TITLE = "Terms"
INTRO = (
    "Each entry says what a number is, why Vitruvian tracks it, where its ideal comes from, how to "
    "measure it and how it reaches Vitruvian. The README has the full evidence."
)
# the window's zoom keys, in one line (round 32); prefs.ZOOMS holds the steps
KEYS = (
    "Ctrl + and Ctrl − zoom this window from 80% to 150%, as far as its width shows whole; Ctrl 0 sets it back to 100%."
)
# the Plan tab's rows, in one line (round 36: "Don't have this" shows only over its row or with Tab on it)
ROWS = "On the Plan tab, point at an exercise, or Tab to it, for Don't have this: it takes that gear out of Your setup."
# Apple Health types read into each metric besides EVERY's (apple_health.py)
APPLE_ALSO = ("height", "resting_hr", "hrv_sdnn", "hrv_rmssd", "steps", "sleep_total")
# Health Auto Export's Summary keeps a day's blood pressure as the average of its readings (round 78): Definitions says
# so where it says how blood pressure is measured
DAY_AVERAGE = (
    "Health Auto Export's Summary, its default, holds the day's average instead of each reading: Vitruvian keeps that "
    "average as one reading that day."
)
DAY_AVERAGE_METRICS = frozenset({"bp_systolic", "bp_diastolic"})
GROUP_TITLES = (("body", "Body"), ("fitness", "Fitness"), ("daily", "Daily"), ("labs", "Labs"))


def sources():
    with open(SOURCES_PATH, encoding="utf-8") as f:
        return json.load(f)


def _ideal_parts(v, m):
    """The ideal's value at the user's height (None without one or without an ideal) and how it
    is set (None for a fixed ideal): "16.1 in" and "0.217 × height" (D150)."""
    mid = m["id"]
    height = v.body["height_cm"]
    idl = v.body["ideal"]
    if "ideal_ratio" in m:
        ratio = dictionary.ideal_ratio(mid, ideal.MALE)
        at = v.length(idl["sites"][mid]) if height is not None else None
        return at, f"{ratio:.3f} × height"
    if mid == "weight":
        at = v.mass(v.body["weight_ideal_kg"]) if height is not None else None
        whose = "your" if (v.body["gaps"] or {}).get("lean_to_gain_kg", 0) < 0 else "ideal"
        return at, f"{whose} lean mass ÷ {1 - ideal.anchor()['body_fat_pct'] / 100:.3f}"
    if mid == "lean_mass":
        at = v.mass(idl["lean_kg"]) if height is not None else None
        a = ideal.anchor()
        return at, f"FFMI {units.num(a['ffmi_at_ref'], 0)} at {a['ref_height_m']:.2f} m"
    if mid == "body_fat_pct":
        return f"{units.num(ideal.anchor()['body_fat_pct'], 1)}%", None
    if "ideal" in m:
        return units.value_text(mid, dictionary.ideal_value(mid, ideal.MALE), v.sys), None
    if "daily_ideal" in m:
        return daily.ideal_text(mid), None
    return None, None


def _ideal_text(v, m):
    """The ideal, number first: "16.1 in at your height (0.217 × height)" (D150)."""
    at, how = _ideal_parts(v, m)
    if "daily_ideal" in m:
        return f"{at}, judged on your 30-day average" if at != daily.OWN_TREND else daily.TREND_IDEAL
    if at is not None and how is not None:
        return f"{at} at your height ({how})"
    if at is not None:
        return at
    if how is not None:
        return how[0].upper() + how[1:]
    return None


def _short_ideal(v, m, base):
    """The ideal in a few words, for the collapsed line (D149)."""
    at, how = _ideal_parts(v, m)
    if at == daily.OWN_TREND:
        return "your own trend"
    if at is not None:
        return "ideal " + at
    if how is not None and "ideal_ratio" in m:
        return "ideal " + how
    if how is not None:
        return "ideal set by your height"
    return base.get("short", "")


def _routes(m):
    """How a value reaches the record."""
    mid = m["id"]
    out = []
    if mid == "weight":
        out.append("Log weight")
    if "checkin" in m:
        out.append("the check-in")
    if mid in set(apple_health.EVERY.values()) | set(APPLE_ALSO):
        out.append("Apple Health export")
    if mid in health_auto_export.METRICS:
        out.append("Health Auto Export")
    if health_connect.ENABLED and mid in health_connect.METRICS:
        out.append("Health Connect export")
    if mid in whoop.METRICS:
        out.append("WHOOP export")
    out.append("Add a document")
    if "checkin" not in m and mid != "weight":
        out.append("a typed note")
    return out


def plain_unit(shown):
    """A shown unit in the dictionary's spelling: "10³/µL" is "10^3/uL"."""
    return shown.translate(PLAIN)


def _unit_key(shown):
    return units.normalize_unit(plain_unit(shown))


def _units(v, m, base):
    """The units shown (D150): the canonical one and at most two common others, from
    data/sources.json, the user's own display unit first. The parser still takes every spelling."""
    shown = list(base.get("units", []))
    mine = _unit_key(SPOKEN_UNITS.get(m["display"][v.sys]["unit"], m["display"][v.sys]["unit"]))
    if m["id"] == "height":
        shown = [SPOKEN_UNITS["ft_in"] if u == "in" else u for u in shown]
    shown.sort(key=lambda u: 0 if mine in (_unit_key(p) for p in u.split(" or ")) else 1)
    return ", ".join(shown)


def citation_text(c):
    """ "Dattilo AM et al. Am J Clin Nutr 1992;56:320–8. PMID 1386186": authors, journal, year and
    PMID only; a finding can name a condition, so the README keeps it (D174)."""
    return c["cite"]


def direction_text(m):
    """A daily ideal's direction in words (D164), from the dictionary's rule."""
    r = m.get("daily_ideal")
    if not r:
        return ""
    if r["direction"] == "range":
        return (
            f"A range: {units.num(r['low'] / 60)} h or more and under {units.num(r['high'] / 60)} h is at your ideal."
        )
    return DIRECTION_TEXT[r["direction"]]


DIRECTION_TEXT = {
    "at_most": "At most: any value at or under it is at your ideal.",
    "below": "Below: any value under it is at your ideal.",
    "at_least": "At least: any value at or over it is at your ideal, with no upper limit.",
    "own_trend": "Your own trend: compared only with your own 30-day average from the same device.",
}


def lab_evidence(own, m=None):
    """A lab's role, or a daily metric's direction, with its citations and note for Definitions
    (D163, D164); every field "" for any other metric."""
    if "citations" not in own:
        return dict.fromkeys(LAB_FIELDS, "")
    return {
        "role": ROLE_TEXT[own["role"]] if "role" in own else "",
        "direction": direction_text(m or {}),
        "evidence": "\n".join(citation_text(c) for c in own["citations"]),
    }


def _source(m, base):
    """A derived site's source names its own ratio (D174)."""
    text = base.get("source", "")
    if "ideal_ratio" in m:
        return text.replace("{ratio}", f"{dictionary.ideal_ratio(m['id'], ideal.MALE):.3f}")
    return text


def _measure(m, base):
    """How it is measured: the check-in's own instruction, or the sources' line, and for blood pressure what a summary
    keeps."""
    text = (m.get("checkin") or {}).get("instruction") or base.get("measure", "")
    if m["id"] in DAY_AVERAGE_METRICS:
        return f"{text} {DAY_AVERAGE}"
    return text


def row(v, m, src):
    """One metric's row: every field filled, or a KeyError the test reports."""
    own = src["metrics"].get(m["id"], {})
    base = {**src["groups"].get(m["group"], {}), **own}
    computed = _ideal_text(v, m)
    # two rows share the name Lp(a): Definitions tells them apart by unit (D174)
    label = m.get("reference_label", m["label"])
    line = f"{label} · {_short_ideal(v, m, base)}"
    return {
        "id": m["id"],
        "line": line + " ›",
        "line_open": line + " ⌄",
        "what": base.get("what", ""),
        "why": base.get("why", ""),
        "ideal": computed if computed is not None else base.get("ideal", ""),
        "source": _source(m, base),
        "measure": _measure(m, base),
        "units": _units(v, m, base),
        "comes_from": ", ".join(_routes(m)),
        **lab_evidence(own, m),
    }


def terms(v, src):
    """A word a plan uses that no metric defines: its line and its sources (Q49, E8). A definition
    and no instruction: how to progress is the agent's line in the plan. Then Rewrite plan: when the Plan tab asks for
    one, each size from the engine in the person's units (round 65)."""
    from . import plan_flags  # it reads the brief, which reads this module: imported here, not at the top

    rows = [{"text": t["text"], "evidence": " · ".join(citation_text(c) for c in t["citations"])} for t in src["terms"]]
    rewrite = " · ".join(citation_text(c) for c in src["rewrite"]["citations"])
    return {"title": TERMS_TITLE, "rows": rows + [{"text": plan_flags.definition(v), "evidence": rewrite}]}


def view(v):
    src = sources()
    groups = []
    for gid, title in GROUP_TITLES:
        rows = [row(v, m, src) for m in dictionary.metrics() if m["group"] == gid]
        # the body group's shared note on the ANSUR II ratios, shown once (D174)
        groups.append({"id": gid, "title": title, "note": src["groups"].get(gid, {}).get("note", ""), "rows": rows})
    out = {"title": TITLE, "intro": INTRO, "keys": KEYS, "rows": ROWS, "link": TITLE + " ›", "groups": groups}
    return out | {"terms": terms(v, src)}
