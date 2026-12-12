"""Ask your agent's read-only verbs (D526): a metric's values, its weekly averages and its change between two dates,
from the record in the person's units, for a question the ask brief doesn't answer. They never write."""

import datetime as dt

from . import ask_history, ask_trends, checkin, cli, dictionary, trends
from .card import View


def view(ctx):
    return View(ctx.store, ctx.env, ctx.sys, ctx.today, ctx.now)


# their words reach the agent only, in its terminal
NO_METRIC = "No metric {metric}. Each metric's id is in ask-brief.json's record."
BAD_DATE = "Give dates as YYYY-MM-DD, the first no later than the second."
BAD_WEEKS = "Give --weeks as a whole number from 1 to 520, without --from."
# ten years of weeks: a longer span is a typo
MAX_WEEKS = 520


def options(args, allowed):
    """(METRIC, {flag: value}) from `METRIC [--flag value]...`, or None for anything else."""
    if not args or args[0].startswith("--") or len(args) % 2 != 1:
        return None
    flags = dict(zip(args[1::2], args[2::2], strict=True))
    if any(flag not in allowed for flag in flags) or len(flags) != len(args) // 2:
        return None
    return args[0], flags


def span(flags, today):
    """(start, end) from --from and --to, the start open and the end today when not given; None for a date that
    isn't one, or a start after the end."""
    start = ask_history.parse_day(flags["--from"]) if "--from" in flags else None
    end = ask_history.parse_day(flags["--to"]) if "--to" in flags else today
    if ("--from" in flags and start is None) or end is None:
        return None
    if start is not None and start > end:
        return None
    return start, end


def weekly_span(flags, today):
    """(start, end): --weeks N is the week `end` falls in and the N − 1 before it; else --from and --to."""
    if "--weeks" not in flags:
        return span(flags, today)
    weeks = flags["--weeks"]
    if "--from" in flags or not weeks.isdigit() or not 1 <= int(weeks) <= MAX_WEEKS:
        return None
    dates = span(flags, today)
    if dates is None:
        return None
    end = dates[1]
    return trends.week_start(end) - dt.timedelta(weeks=int(weeks) - 1), end


def _head(metric, start, end):
    return {
        "ok": True,
        "metric": metric,
        "label": dictionary.get(metric)["label"],
        "from": start.isoformat() if start else None,
        "to": end.isoformat(),
    }


def _metric(args, allowed, usage):
    """(metric, flags) or a refusal."""
    parsed = options(args, allowed)
    if parsed is None:
        return None, cli.refuse(usage)
    if dictionary.get(parsed[0]) is None:
        return None, cli.refuse(NO_METRIC.format(metric=parsed[0]))
    return parsed, None


def verb_ask_values(ctx, args):
    """Every value Vitruvian counts for a metric, a row a day, between two dates."""
    parsed, refused = _metric(
        args, ("--from", "--to"), "usage: ask-values METRIC [--from YYYY-MM-DD] [--to YYYY-MM-DD]"
    )
    if refused:
        return refused
    metric, flags = parsed
    dates = span(flags, ctx.today)
    if dates is None:
        return cli.refuse(BAD_DATE)
    v = view(ctx)
    kinds = ask_history.document_kinds(v.record)
    rows = [ask_history.row(v, metric, d, e, kinds) for d, e in ask_history.days(v, metric, *dates)]
    out = _head(metric, *dates) | {"columns": ask_history.columns(metric), "values": rows, "count": len(rows)}
    return out, cli.EXIT_OK


def verb_ask_weekly(ctx, args):
    """A metric's average, lowest and highest a calendar week (Monday first), over N weeks or between two dates."""
    usage = "usage: ask-weekly METRIC [--weeks N | --from YYYY-MM-DD] [--to YYYY-MM-DD]"
    parsed, refused = _metric(args, ("--from", "--to", "--weeks"), usage)
    if refused:
        return refused
    metric, flags = parsed
    dates = weekly_span(flags, ctx.today)
    if dates is None:
        return cli.refuse(BAD_WEEKS if "--weeks" in flags else BAD_DATE)
    v = view(ctx)
    rows = [ask_history.week_row(v, metric, w) for w in ask_history.weeks(v, metric, *dates)]
    return _head(metric, *dates) | {"columns": ask_history.WEEK_COLUMNS, "weeks": rows}, cli.EXIT_OK


def _value(v, metric, day, entry):
    return {"date": day.isoformat(), "value": ask_history.value_text(v, metric, entry)}


def between(v, metric, start, end):
    """The value counted on `start` or the last day before it, against the one on `end` or the last day before it,
    and the change as the two shown values subtract."""
    days = ask_history.days(v, metric, end=end)
    before = [x for x in days if x[0] <= start]
    if not before:
        first = f" The first is from {days[0][0].isoformat()}." if days else ""
        return {"earlier": None, "latest": None, "why": f"No value on or before {start.isoformat()}.{first}"}
    earlier, latest = before[-1], days[-1]
    out = {"earlier": _value(v, metric, *earlier), "latest": _value(v, metric, *latest)}
    if latest[0] == earlier[0]:
        return out | {"why": f"No value after {earlier[0].isoformat()} up to {end.isoformat()}."}
    out |= ask_trends.change(v, metric, earlier[1], latest[1])
    if metric in dictionary.TAPE_SITES:
        out["measuring_error"] = checkin.allowable_text(metric, v.sys)
    return out


def verb_ask_change(ctx, args):
    """A metric's change between two dates; a tape site's against its measuring error."""
    usage = "usage: ask-change METRIC --from YYYY-MM-DD [--to YYYY-MM-DD]"
    parsed, refused = _metric(args, ("--from", "--to"), usage)
    if refused:
        return refused
    metric, flags = parsed
    if "--from" not in flags:
        return cli.refuse(usage)
    dates = span(flags, ctx.today)
    if dates is None:
        return cli.refuse(BAD_DATE)
    return _head(metric, *dates) | between(view(ctx), metric, *dates), cli.EXIT_OK


VERBS = {
    "ask-values": verb_ask_values,
    "ask-weekly": verb_ask_weekly,
    "ask-change": verb_ask_change,
}
