"""plan-brief.json in one read (round 72, item 66): written as an agent reads it, a key a line and each row of a list on
its own line, under one_read's ceiling. Over it, the earlier values in each lab's and fitness test's history go first,
the oldest first, never a latest value; the brief then says what it left out and how to read it."""

import datetime as dt
import json

from . import launch, one_read

# an object or a list this short is one line; a row of a list, as long as this
WIDTH = 160
ROW_WIDTH = 1000
# the parts whose rows carry a `history` of earlier values: what the ceiling leaves out first
WITH_HISTORY = ("labs", "fitness")
# measured with an id of the length brief_id gives, which the brief gains once fitted
ID_SHAPE = "0" * 64


def _one_line(value):
    return json.dumps(value, ensure_ascii=False, separators=(", ", ": "))


def dumps(value, depth=0, row=False):
    """JSON a key a line: an object or a list on one line when short, a row of a list on its own line."""
    one = _one_line(value)
    if not isinstance(value, (dict, list)) or len(one) <= (ROW_WIDTH if row else WIDTH):
        return one
    pad, inner = " " * depth, " " * (depth + 1)
    if isinstance(value, dict):
        lines = [f"{inner}{_one_line(k)}: {dumps(x, depth + 1)}" for k, x in value.items()]
        return "{\n" + ",\n".join(lines) + "\n" + pad + "}"
    lines = [inner + dumps(x, depth + 1, row=True) for x in value]
    return "[\n" + ",\n".join(lines) + "\n" + pad + "]"


def text(brief):
    return dumps(brief) + "\n"


def _fits(brief):
    return one_read.fits(text({**brief, "brief_id": ID_SHAPE}))


def _rows(brief):
    return [r for part in WITH_HISTORY for r in brief.get(part) or [] if isinstance(r, dict)]


def history_days(brief):
    """Every day an earlier value is from, oldest first."""
    return sorted({h["date"] for r in _rows(brief) for h in r.get("history") or []})


def left_out_text(home, sysname, since):
    """What the brief left out, and the read-only command that prints it, in plain words."""
    command = f"{launch.engine_command()} {launch.engine_flags(home, sysname)}"
    return [
        f"To fit one read, the values before {since} are left out of each lab's and fitness test's history."
        " A plan needs none of them.",
        f"They are in the record: `{command}ask-values METRIC --from YYYY-MM-DD --to YYYY-MM-DD` prints them, with"
        " METRIC the lab's or the test's id.",
    ]


def without_before(brief, since, home, sysname):
    """The brief with each history's values before `since` left out, and left_out saying so."""
    out = dict(brief)
    for part in WITH_HISTORY:
        if isinstance(brief.get(part), list):
            out[part] = [_kept(r, since) for r in brief[part]]
    out["left_out"] = left_out_text(home, sysname, since)
    return out


def _kept(row, since):
    if not isinstance(row, dict) or not row.get("history"):
        return row
    return {**row, "history": [h for h in row["history"] if h["date"] >= since]}


def fitted(brief, home, sysname):
    """The brief under the ceiling: as built where it fits, else with the fewest of the oldest earlier values left out
    that bring it there. Every latest value, the plan before and everything else stay."""
    days = history_days(brief)
    if _fits(brief) or not days:
        return brief
    # kept from days[i]: the smallest i that fits leaves out the fewest; i == len(days) keeps none
    low, high = 1, len(days)
    while low < high:
        mid = (low + high) // 2
        if _fits(without_before(brief, _kept_from(days, mid), home, sysname)):
            high = mid
        else:
            low = mid + 1
    return without_before(brief, _kept_from(days, low), home, sysname)


def _kept_from(days, i):
    return days[i] if i < len(days) else (dt.date.fromisoformat(days[-1]) + dt.timedelta(days=1)).isoformat()
