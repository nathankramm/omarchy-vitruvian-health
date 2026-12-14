"""The ask brief (D525): everything Vitruvian knows of the person, for Ask your agent. The whole record with its full
history, the trends the engine computes, the plan and its check, Your setup, the ideals and gaps, Body, Health and
Definitions as the window shows them. The agent quotes it and computes nothing of its own (the Iron Rule)."""

import datetime as dt
import json

from . import ask_history, ask_trends, brief, card, dictionary, profile, reference, trends, views_add, views_plan

# format 2 (round 70): Your setup and the stops in plain words, no stored value or code
FORMAT = 2
FILE = "ask-brief.json"
# a daily metric's days whole for the 30 days Health averages them over, from that week's Monday, and a row a week
# before: years of a wearable's days would make the brief too long to read whole, and `ask-values` gives any day back
WHOLE_DAYS = 30
# a line the writer keeps whole: a row of the record, a short object
WIDTH = 160
READ_ME = [
    "Vitruvian's own summary of the user's record, built by its engine. Quote its numbers as written; never compute,"
    " convert or round one of your own. For anything it doesn't hold, run the read-only commands in your prompt.",
    "Sections, in order: person, health_notes and stop_flags (what Vitruvian tells the user to see a doctor about),"
    ' trends (computed by Vitruvian), body and health (each tab as the window shows it, dates like "Dec 11" in this'
    " year), ideals (each ideal and gap), plan (the current plan as shown, with Vitruvian's check), setup (Your setup"
    " in words, Limits in the user's own), record (every value Vitruvian counts, one a day per metric, with its date"
    " and where it came from) and definitions (what each number is and where its ideal comes from).",
    "Speak to the user in plain words: never a field's name, a code or a section's name from this file.",
    "Every other date is YYYY-MM-DD. A tape site's change says whether it is more than that site's measuring error:"
    " within it, the change can be the tape itself.",
]
# the plan brief's parts that say what each ideal is and where the person stands; the exercise catalog stays there
IDEAL_KEYS = ("priority", "hold", "sites", "weight", "body_fat", "gaps", "nutrition", "fitness", "daily_ideals")
LAB_KEYS = ("labs", "labs_not_measured")
# the Plan tab's parts a person reads; its buttons, links and the setup form stay in the window
PLAN_KEYS = (
    "state",
    "text",
    "summary",
    "focus",
    "days_line",
    "food_lines",
    "protein_note",
    "habits",
    "progression_rows",
    "suggestion",
    "checked",
    "not_checked",
    "read_yourself",
    "setup_changed",
    "stop",
    "failed",
)
EXERCISE_KEYS = ("name", "prescription", "gear", "workaround", "bad_weather")
# a Definitions row's words; its collapsed line is the window's
DEFINITION_KEYS = ("id", "what", "why", "ideal", "source", "measure", "units", "comes_from", "role", "direction")


# ---- the record ------------------------------------------------------------------------------------------------


def whole_since(today):
    """The first day a daily metric's values are whole: the Monday of the week 30 days back holds."""
    return trends.week_start(today - dt.timedelta(days=WHOLE_DAYS - 1))


def metric_history(v, metric, kinds):
    """One metric's every value, a row a day; a daily metric's days before its last 30 or so as a row a week."""
    m = dictionary.get(metric)
    days = ask_history.days(v, metric)
    out = {"id": metric, "label": m["label"], "group": m["group"], "count": len(days)}
    if m["group"] == "daily":
        whole_from = whole_since(v.today)
        older = ask_history.weeks(v, metric, end=whole_from - dt.timedelta(days=1))
        if older:
            out["weekly_before"] = whole_from.isoformat()
            out["weekly_columns"] = ask_history.WEEK_COLUMNS
            out["weekly"] = [ask_history.week_row(v, metric, w) for w in older]
        days = [(d, e) for d, e in days if d >= whole_from]
    out["columns"] = ask_history.columns(metric)
    out["values"] = [ask_history.row(v, metric, d, e, kinds) for d, e in days]
    return out


def record(v):
    kinds = ask_history.document_kinds(v.record)
    held = [m["id"] for m in dictionary.metrics() if v.record.of(m["id"])]
    return {
        "note": "Each metric's values, one a day: the one Vitruvian counts that day. A daily metric's days before"
        f" {whole_since(v.today).isoformat()} are a row a week (`weekly`); `ask-values` gives any day back.",
        "metrics": [metric_history(v, mid, kinds) for mid in held],
    }


# ---- the window's own views ------------------------------------------------------------------------------------


def plan_shown(v):
    """The plan as the Plan tab shows it, with Vitruvian's check and how many check-ins it has seen; None without
    one."""
    shown = views_plan.plan_view(v, views_plan.coach_block(v))
    if shown.get("state") == "none":
        return None
    out = {k: shown[k] for k in PLAN_KEYS if k in shown}
    out["sessions"] = [
        {
            "name": s.get("name"),
            "minutes": s.get("minutes"),
            "exercises": [{k: e.get(k) for k in EXERCISE_KEYS} for e in s.get("exercises") or []],
        }
        for s in shown.get("sessions") or []
    ]
    return out


def setup(v):
    """Your setup as the person says it: each part in words, never a stored value or code ("3+", "home") the agent
    would repeat (round 70, the owner's Ask session)."""
    saved = profile.load(v.store)
    if not saved:
        return None
    read, unread = profile.limits_lines(saved)
    experience = saved.get("experience") or {}
    return {
        "line": profile.line(saved, v.sys),
        "where_and_equipment": profile.where_line(saved, v.sys),
        "days": profile.days_text(saved),
        "minutes": f"{saved['minutes_per_session']} minutes a session",
        "experience": profile.EXPERIENCE_WORDS.get(experience.get("level"), ""),
        "experience_note": str(experience.get("note") or ""),
        "limits": str(saved.get("limits") or ""),
        "limits_read": read,
        "limits_unread": unread,
    }


# how a daily ideal reads against its number, in words (round 70)
DIRECTION_WORDS = {
    "at_least": "at least",
    "at_most": "at most",
    "below": "below",
    "own_trend": "against your own usual",
    "range": "within a range",
}


def plain_ideals(ideals):
    """The plan brief's ideals with each daily ideal's direction in words."""
    daily = [
        {**row, "direction": DIRECTION_WORDS.get(row.get("direction"), row.get("direction"))}
        if isinstance(row, dict)
        else row
        for row in ideals.get("daily_ideals") or []
    ]
    return {**ideals, "daily_ideals": daily}


def definitions(v):
    shown = reference.view(v)
    groups = [
        {"title": g["title"], "note": g["note"], "rows": [_definition(r) for r in g["rows"]]} for g in shown["groups"]
    ]
    return {"groups": groups, "terms": shown["terms"]["rows"]}


def _definition(row):
    out = {k: row[k] for k in DEFINITION_KEYS if row.get(k)}
    if row.get("evidence"):
        out["evidence"] = row["evidence"].split("\n")
    return out


def build(v):
    """The brief as a dict; None without a height, as the plan brief."""
    plan_brief = brief.build(v)
    if plan_brief is None:
        return None
    out = {
        "format": FORMAT,
        "read_me": READ_ME,
        "today": v.today.isoformat(),
        "units": v.sys,
        "person": {"height": plan_brief["height"], "age_years": plan_brief["age_years"]},
        "health_notes": [n["text"] for n in views_add.health_lines(v)],
        # what Vitruvian tells the person to see a doctor about before a plan, each in its own words
        "stop_flags": [f["text"] for f in plan_brief["stop_flags"]],
        "trends": ask_trends.build(v),
        "body": card.body_view(v),
        "health": views_add.health_view(v),
        "ideals": plain_ideals({k: plan_brief[k] for k in IDEAL_KEYS} | {k: plan_brief[k] for k in LAB_KEYS}),
        "plan": plan_shown(v),
        "setup": setup(v),
        "record": record(v),
        "definitions": definitions(v),
    }
    return out


# ---- the file --------------------------------------------------------------------------------------------------


def _one_line(value):
    return json.dumps(value, ensure_ascii=False, separators=(", ", ": "))


def _flat(value):
    """A scalar, or a list or object of scalars: what reads on one line when it is short."""
    if isinstance(value, dict):
        return not any(isinstance(x, (dict, list)) for x in value.values())
    if isinstance(value, list):
        return not any(isinstance(x, (dict, list)) for x in value)
    return True


def dumps(value, depth=0):
    """JSON an agent reads top to bottom: an object a key a line, and each row of the record on one line of its own."""
    if _flat(value) and len(_one_line(value)) <= WIDTH:
        return _one_line(value)
    if not isinstance(value, (dict, list)):
        return _one_line(value)
    pad, inner = " " * depth, " " * (depth + 1)
    if isinstance(value, dict):
        lines = [f"{inner}{_one_line(k)}: {dumps(x, depth + 1)}" for k, x in value.items()]
        return "{\n" + ",\n".join(lines) + "\n" + pad + "}"
    lines = [inner + dumps(x, depth + 1) for x in value]
    return "[\n" + ",\n".join(lines) + "\n" + pad + "]"


def write(v):
    """Writes ask-brief.json; the brief, or None without a height."""
    built = build(v)
    if built is not None:
        v.store.write_bytes(FILE, (dumps(built) + "\n").encode("utf-8"))
    return built
