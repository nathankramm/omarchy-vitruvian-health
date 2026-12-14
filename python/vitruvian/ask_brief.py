"""The ask brief (D525): what Vitruvian knows of the person, for Ask your agent, in one file any agent reads in one go
(round 71). Each metric's latest and last few values, the trends the engine computes, the plan and its check, Your
setup, the ideals and gaps, and Body and Health as the window shows them; what it leaves out, and the exact command
for each, in its own words. Definitions go in a file beside it. The agent quotes it and computes nothing of its own
(the Iron Rule)."""

import datetime as dt
import json

from . import (
    ask_history,
    ask_trends,
    brief,
    card,
    dictionary,
    launch,
    profile,
    reference,
    trends,
    views_add,
    views_plan,
)

# format 3 (round 71): the record as its latest and last few values, the rest behind the read-only verbs; Definitions
# in their own file; a list of alike rows as columns and rows. Format 2's plain words stay (round 70)
FORMAT = 3
FILE = "ask-brief.json"
DEFINITIONS_FILE = "ask-definitions.json"
# what one read takes whole (round 71, the owner's Ask session: "Read 3 files · 1 failed"): Pi, the agent Omarchy's
# local model runs in, reads at most 2000 lines or 50 KB of a file at once (pi-coding-agent 1.10.0, its read tool and
# docs/extensions.md); Claude Code reads up to 25,000 tokens at once (2.1.346, its Read tool), more than 50 KB of this
# file holds; and a ceiling of 25,000 words. A brief over it leaves out its oldest raw values first
CEILING_BYTES = 50 * 1024
CEILING_LINES = 2000
CEILING_WORDS = 25_000
# a metric with a value most days (a wearable's, the weight): its last 7 values, and its last 12 weeks a row a week
DENSE = ("weight",)
RECENT_DENSE_VALUES = 7
RECENT_WEEKS = 12
# any other metric (the tape, labs, fitness tests): its last 6 values, as many as the sample's check-ins
RECENT_VALUES = 6
# a line the writer keeps whole: a short object; a row of a table, up to ROW_WIDTH
WIDTH = 160
ROW_WIDTH = 1000
READ_ME = [
    "Vitruvian's own summary of the user's record, built by its engine. Quote its numbers as written; never compute,"
    " convert or round one of your own. For anything it doesn't hold, run the read-only commands left_out names.",
    "Sections, in order: person, health_notes and stop_flags (what Vitruvian tells the user to see a doctor about),"
    ' trends (computed by Vitruvian), body and health (each tab as the window shows it, dates like "Dec 11" in this'
    " year), ideals (each ideal Body and Health don't show, the gaps, nutrition), plan (the current plan as shown, with"
    " Vitruvian's check), setup (Your setup in words, Limits in the user's own), record (each metric's latest value"
    " and its last few, with its date and where it came from) and left_out (what this file leaves out, and the exact"
    " command for each).",
    "Speak to the user in plain words: never a field's name, a code or a section's name from this file.",
    "A list written as columns and rows gives each row's values in the columns' order.",
    "Every other date is YYYY-MM-DD. A tape site's change says whether it is more than that site's measuring error:"
    " within it, the change can be the tape itself.",
]
# the plan brief's parts that say what each ideal is and where the person stands, less what Body shows (each site, the
# weight) and the record holds (each result before the latest); the exercise catalog stays there
IDEAL_KEYS = ("priority", "hold", "body_fat", "gaps", "nutrition", "fitness", "daily_ideals")
LAB_KEYS = ("labs", "labs_not_measured")
# a fitness test's and a lab's results before the latest: the record's own
HISTORY = "history"
# a daily ideal's number, which its `ideal` says in words
THRESHOLD = "threshold"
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


def dense(metric):
    """A metric with a value most days: a wearable's, and the weight."""
    return metric in DENSE or dictionary.get(metric)["group"] == "daily"


def kept_days(metric, days):
    """A metric's values the brief may hold before its latest, oldest first: a dense metric's last days, any other's
    last values."""
    return (days[-RECENT_DENSE_VALUES:] if dense(metric) else days[-RECENT_VALUES:])[:-1]


def week_rows(v, metric, days, since=None):
    """A dense metric's last weeks, a row a week from its Monday, the whole weeks from `since` on: a week is never
    cut short under its Monday's name."""
    start = trends.week_start(days[-1][0]) - dt.timedelta(weeks=RECENT_WEEKS - 1)
    if since is not None:
        monday = trends.week_start(since)
        start = max(start, monday if monday == since else monday + dt.timedelta(weeks=1))
    return ask_history.weeks(v, metric, start=start)


LATEST_COLUMNS = ["id", "metric", "values counted", "first", "date", "value", "from", "the lab's range"]


def record(v, since=None):
    """Each metric's latest value in one table, with how many values Vitruvian counts and since when; then, by metric,
    the values before it the brief holds and a dense metric's weekly rows. `since` leaves out every row before it but
    a metric's latest, which always stays."""
    kinds = ask_history.document_kinds(v.record)
    latest, recent, weekly = [], {}, {}
    for mid in held(v):
        days = ask_history.days(v, mid)
        row = ask_history.row(v, mid, *days[-1], kinds)
        lab = row[3:] or [""]
        latest.append([mid, dictionary.get(mid)["label"], len(days), days[0][0].isoformat(), *row[:3], *lab])
        before = [ask_history.row(v, mid, d, e, kinds) for d, e in kept_days(mid, days) if since is None or d >= since]
        if before:
            recent[mid] = before
        weeks = [ask_history.week_row(v, mid, w) for w in week_rows(v, mid, days, since)] if dense(mid) else []
        if len(weeks) > 1:
            weekly[mid] = weeks
    return {
        "latest": {"columns": LATEST_COLUMNS, "rows": latest},
        "recent_columns": ask_history.columns("weight"),
        "recent_lab_columns": ask_history.columns("ldl_c"),
        "recent": recent,
        "weekly_columns": ask_history.WEEK_COLUMNS,
        "weekly": weekly,
    }


def held(v):
    return [m["id"] for m in dictionary.metrics() if v.record.of(m["id"])]


def raw_days(v):
    """Every date a row of the record's could be left out from, oldest first: each value the brief holds before its
    metric's latest, and each weekly row's Monday."""
    found = set()
    for mid in held(v):
        days = ask_history.days(v, mid)
        found.update(d for d, _ in kept_days(mid, days))
        if dense(mid):
            found.update(w["week_start"] for w in week_rows(v, mid, days))
    return sorted(found)


def commands(v):
    """The read-only verbs as the agent runs them: this folder and the window's units."""
    return f"{launch.engine_command()} {launch.engine_flags(v.store.path, v.sys)}"


def left_out(v, since):
    """What this file leaves out, and the exact command for each, in plain words."""
    fit = f" To fit one read, the values before {since.isoformat()} are left out too." if since else ""
    return [
        "Older values: record holds each metric's latest value and its last few (a wearable's metrics and the"
        f" weight their last {RECENT_DENSE_VALUES} values and their last {RECENT_WEEKS} weeks as weekly averages, any"
        f" other metric its last {RECENT_VALUES} values). The rest of the record is left out.{fit}",
        f"For them, run `{commands(v)}VERB`, with METRIC a metric's id in record, and quote what it prints:",
        "`ask-values METRIC --from YYYY-MM-DD --to YYYY-MM-DD`: every value a day, with where it came from.",
        "`ask-weekly METRIC --weeks N`, or `--from YYYY-MM-DD --to YYYY-MM-DD`: weekly averages over any span.",
        "`ask-change METRIC --from YYYY-MM-DD --to YYYY-MM-DD`: the change between two dates.",
        "What each number is, why it is tracked, how to measure it and where its ideal comes from: read"
        f" {v.store.p(DEFINITIONS_FILE)}.",
    ]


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
    """Definitions as the window shows them: what each number is, why it is tracked, how to measure it and where its
    ideal comes from, with the terms. Their own file, beside the brief (round 71)."""
    shown = reference.view(v)
    groups = [
        {"title": g["title"], "note": g["note"], "rows": [_definition(r) for r in g["rows"]]} for g in shown["groups"]
    ]
    return {
        "format": 1,
        "read_me": [
            "Vitruvian's Definitions, as its window shows them: what each number in the user's record is, why it is"
            " tracked, how to measure it and where its ideal comes from. Quote them as written, in plain words.",
        ],
        "groups": groups,
        "terms": shown["terms"]["rows"],
    }


def _definition(row):
    out = {k: row[k] for k in DEFINITION_KEYS if row.get(k)}
    if row.get("evidence"):
        out["evidence"] = row["evidence"].split("\n")
    return out


def ideals(plan_brief):
    """The plan brief's ideals Body and Health don't show, each daily ideal's direction in words, and each fitness
    test and lab at its latest only."""
    out = {k: plan_brief[k] for k in IDEAL_KEYS} | {k: plan_brief[k] for k in LAB_KEYS}
    for key in ("fitness", "labs"):
        out[key] = [{k: x for k, x in row.items() if k != HISTORY} for row in out[key] or []]
    out["daily_ideals"] = [{k: x for k, x in row.items() if k != THRESHOLD} for row in out["daily_ideals"] or []]
    return plain_ideals(out)


def flat(row):
    """A row's parts one level down as its own columns: "first" {date, value} as "first date" and "first value"."""
    out = {}
    for k, x in row.items():
        if isinstance(x, dict):
            out.update({f"{k} {sub}": y for sub, y in x.items()})
        else:
            out[k] = x
    return out


def flat_trends(found):
    """The trends with each row's parts as its own columns, so alike rows table."""
    return {
        k: [flat(r) if isinstance(r, dict) else r for r in x] if isinstance(x, list) else x for k, x in found.items()
    }


def tabled(value):
    """A list of two or more alike rows (the same keys, in order, each a plain value) as {columns, rows}: the keys
    once, not on every row. Anything else as it is, its parts tabled the same way."""
    if isinstance(value, dict):
        return {k: tabled(x) for k, x in value.items()}
    if not isinstance(value, list):
        return value
    items = [tabled(x) for x in value]
    if len(items) < 2 or not all(isinstance(x, dict) and _flat(x) for x in items):
        return items
    keys = list(items[0])
    if any(list(x) != keys for x in items):
        return items
    return {"columns": keys, "rows": [[x[k] for k in keys] for x in items]}


def base(v):
    """The brief but its record and what it leaves out; None without a height, as the plan brief."""
    plan_brief = brief.build(v)
    if plan_brief is None:
        return None
    shown = {
        "trends": flat_trends(ask_trends.build(v)),
        "body": card.body_view(v),
        "health": views_add.health_view(v),
        "ideals": ideals(plan_brief),
        "plan": plan_shown(v),
    }
    return {
        "format": FORMAT,
        "read_me": READ_ME,
        "today": v.today.isoformat(),
        "units": v.sys,
        "person": {"height": plan_brief["height"], "age_years": plan_brief["age_years"]},
        "health_notes": [n["text"] for n in views_add.health_lines(v)],
        # what Vitruvian tells the person to see a doctor about before a plan, each in its own words
        "stop_flags": [f["text"] for f in plan_brief["stop_flags"]],
        **tabled(shown),
        "setup": setup(v),
    }


def with_record(v, made, since=None):
    """The brief `made` with the record, its rows before `since` left out but each metric's latest, and what it
    leaves out."""
    return {**made, "record": record(v, since), "left_out": left_out(v, since)}


def build(v, since=None):
    """The brief as a dict; None without a height."""
    made = base(v)
    return None if made is None else with_record(v, made, since)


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
    """JSON an agent reads top to bottom: an object a key a line, and each row of a table or the record on one line of
    its own."""
    width = ROW_WIDTH if isinstance(value, list) else WIDTH
    if _flat(value) and len(_one_line(value)) <= width:
        return _one_line(value)
    if not isinstance(value, (dict, list)):
        return _one_line(value)
    pad, inner = " " * depth, " " * (depth + 1)
    if isinstance(value, dict):
        lines = [f"{inner}{_one_line(k)}: {dumps(x, depth + 1)}" for k, x in value.items()]
        return "{\n" + ",\n".join(lines) + "\n" + pad + "}"
    lines = [inner + dumps(x, depth + 1) for x in value]
    return "[\n" + ",\n".join(lines) + "\n" + pad + "]"


def text(value):
    return dumps(value) + "\n"


def fits(written):
    """The written file is one read for any agent: under the ceiling in bytes, lines and words."""
    data = written.encode("utf-8")
    return len(data) <= CEILING_BYTES and written.count("\n") <= CEILING_LINES and len(written.split()) <= CEILING_WORDS


def fitted(v):
    """The brief, under the ceiling when leaving out the record's older rows can bring it there: the oldest go first,
    never a metric's latest value, the plan or anything else; None without a height."""
    made = base(v)
    if made is None:
        return None
    built = with_record(v, made)
    if fits(text(built)):
        return built
    days = raw_days(v)
    # the earliest day to keep from that fits: the fewest rows left out
    low, high, best = 0, len(days), None
    while low < high:
        mid = (low + high) // 2
        since = days[mid] + dt.timedelta(days=1)
        if fits(text(with_record(v, made, since))):
            best, high = since, mid
        else:
            low = mid + 1
    if best is None and days:
        best = days[-1] + dt.timedelta(days=1)
    return with_record(v, made, best)


def write(v):
    """Writes ask-brief.json and the Definitions beside it; the brief, or None without a height."""
    built = fitted(v)
    if built is not None:
        v.store.write_bytes(FILE, text(built).encode("utf-8"))
        v.store.write_bytes(DEFINITIONS_FILE, text(definitions(v)).encode("utf-8"))
    return built
