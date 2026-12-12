"""The trends Ask your agent quotes (D525), computed here, never by the agent (the Iron Rule): the weekly weight pace
over 4 and 12 weeks, each tape site's change since its first and its last-but-one reading against its own measuring
error, each lab's change between its last two results, and how many check-ins the plan has seen."""

import datetime as dt

from . import ask_history, checkin, dictionary, plan, trends, units

PACE_WEEKS = (4, 12)


def signed(text_of, value):
    """ "+0.8 lb", "−1.2 in": a change that rounds to zero has no sign."""
    text = text_of(abs(value))
    if not any(ch.isdigit() and ch != "0" for ch in text):
        return text
    return ("+" if value > 0 else "−") + text


# ---- the weight -----------------------------------------------------------------------------------------------


def weight_weeks(record):
    """{week start: (average kg, days)} of every calendar week with a weigh-in, as the weekly weight is (§6.4)."""
    buckets = {}
    for day, kg in trends.daily_weights(record).items():
        buckets.setdefault(trends.week_start(day), []).append(kg)
    return {ws: (sum(v) / len(v), len(v)) for ws, v in buckets.items()}


def weight_change_kg(v, earlier_kg, latest_kg):
    """A weight change in kg as its two shown averages subtract, as a gap is (round 40, G-9): 207.7 lb to 200.4 lb is
    7.3 lb, never the 7.2 the unrounded averages give."""
    per = units.KG_PER_LB if v.sys == "us" else 1.0
    earlier, latest = (units.round_half_up(kg / per, 1) for kg in (earlier_kg, latest_kg))
    return (latest - earlier) * per


def _percent(x):
    return f"{units.num(x, 1)}%"


def _week(v, start, mean_days):
    mean, n = mean_days
    return {"week_of": start.isoformat(), "average": v.mass(mean), "days": n}


def weight_pace(v, weeks):
    """The latest week's average weight against the week `weeks` weeks before it, and that change a week: the same
    weekly averages the plan brief's 4-week change reads (brief.weight_weeks). None without a weigh-in."""
    by_week = weight_weeks(v.record)
    if not by_week:
        return None
    last = max(by_week)
    then = last - dt.timedelta(weeks=weeks)
    out = {"weeks": weeks, "latest": _week(v, last, by_week[last])}
    if then not in by_week:
        return {**out, "earlier": None, "why": f"No weigh-in in the week of {then.isoformat()}."}
    earlier = by_week[then][0]
    change = weight_change_kg(v, earlier, by_week[last][0])
    return {
        **out,
        "earlier": _week(v, then, by_week[then]),
        "change": signed(v.mass, change),
        "per_week": signed(v.mass, change / weeks) + " a week",
        "per_week_share": signed(_percent, change / earlier / weeks * 100) + " of body weight a week",
    }


# ---- the tape -------------------------------------------------------------------------------------------------


def _reading(v, day, entry):
    return {"date": day.isoformat(), "value": v.length(entry["value"])}


def tape_change(v, site, earlier, latest):
    """A site's change as its two shown readings subtract, and whether it is more than the site's own measuring error,
    the ANSUR II allowable error a check-in holds two readings to (§6.5): within it, the change can be the tape."""
    cm = units.shown_gap_cm(latest["value"], earlier["value"], v.sys)
    return {"change": signed(v.length, cm), "beyond_measuring_error": abs(cm) > dictionary.allowable_cm(site) + 1e-9}


def site_trend(v, site):
    """A tape site's first, last-but-one and latest readings, and its change since each; None before a reading."""
    days = ask_history.days(v, site)
    if not days:
        return None
    first, latest = days[0], days[-1]
    out = {
        "id": site,
        "label": dictionary.get(site)["label"],
        "readings": len(days),
        "measuring_error": checkin.allowable_text(site, v.sys),
        "first": _reading(v, *first),
        "last_but_one": None,
        "latest": _reading(v, *latest),
        "since_first": None,
        "since_last_but_one": None,
    }
    if len(days) < 2:
        return out
    before = days[-2]
    out["last_but_one"] = _reading(v, *before)
    out["since_first"] = tape_change(v, site, first[1], latest[1])
    out["since_last_but_one"] = tape_change(v, site, before[1], latest[1])
    return out


def sites(v):
    return [t for t in (site_trend(v, s) for s in dictionary.TAPE_SITES) if t is not None]


# ---- labs -----------------------------------------------------------------------------------------------------


def _result(v, metric, day, entry):
    return {
        "date": day.isoformat(),
        "as_written": ask_history.lab_text(entry),
        "value": units.value_text(metric, entry["value"], v.sys),
    }


def lab_change(v, metric):
    """A lab's last two results and the change between them in Vitruvian's units for it; None with fewer than two."""
    days = ask_history.days(v, metric)
    if len(days) < 2:
        return None
    (d1, e1), (d2, e2) = days[-2], days[-1]
    return {
        "id": metric,
        "label": dictionary.get(metric)["label"],
        "earlier": _result(v, metric, d1, e1),
        "latest": _result(v, metric, d2, e2),
        "change": shown_change(metric, v.sys, e1, e2),
    }


def shown_change(metric, sysname, earlier, latest):
    """Any metric's change as its two shown values subtract, in Vitruvian's unit for it (round 40, G-9): a height as a
    length, a night's sleep in hours and minutes, a count as a number."""
    shown = dictionary.get(metric)["display"][sysname]
    unit, decimals = shown["unit"], shown["decimals"]
    if unit == "ft_in":
        cm = units.shown_gap_cm(latest["value"], earlier["value"], sysname)
        return signed(lambda x: units.length_text(x, sysname), cm)
    if unit in WHOLE_UNITS:
        a, b = (units.round_half_up(e["value"], 0) for e in (earlier, latest))
        return signed(WHOLE_UNITS[unit], b - a)
    a, b = (units.round_half_up(units.from_canonical(metric, e["value"], unit), decimals) for e in (earlier, latest))
    return signed(lambda x: units.with_unit(units.num(x, decimals), unit), b - a)


# the units shown whole, without a unit beside a count: their canonical value is what shows
WHOLE_UNITS = {"h_min": units.hours_minutes, "count": units.num, "score": units.num}


def change(v, metric, earlier, latest):
    """{"change": …}, and for a tape site whether it is more than the site's measuring error."""
    if metric in dictionary.TAPE_SITES:
        return tape_change(v, metric, earlier, latest)
    return {"change": shown_change(metric, v.sys, earlier, latest)}


def labs(v):
    return [c for c in (lab_change(v, m) for m in dictionary.ids_in("labs")) if c is not None]


# ---- the plan -------------------------------------------------------------------------------------------------


def check_ins_since(v, p):
    """The check-ins saved after the plan was accepted, one a day: a plan's age as the person measures it."""
    after = plan.accepted_instant(p)
    start = dt.date.fromisoformat(p["start_date"])
    days = set()
    for e in v.record.entries:
        if e.get("source") not in checkin.CHECKIN_SOURCES:
            continue
        if _after(e, after, start):
            days.add(ask_history.entry_day(e))
    return len(days)


def _after(entry, instant, start):
    """Saved after the plan: by the instant it was recorded when both have one, else by its day."""
    try:
        recorded = dt.datetime.fromisoformat(str(entry.get("recorded") or ""))
    except ValueError:
        recorded = None
    if instant is not None and recorded is not None and recorded.tzinfo is not None:
        return recorded > instant
    return ask_history.entry_day(entry) > start


def plan_age(v):
    plans = plan.accepted_plans(v.store)
    if not plans:
        return None
    p = plans[-1]
    return {"start_date": p["start_date"], "check_ins_since": check_ins_since(v, p)}


def build(v):
    return {
        "weight_pace": [p for p in (weight_pace(v, w) for w in PACE_WEEKS) if p is not None],
        "tape": sites(v),
        "labs": labs(v),
        "plan_age": plan_age(v),
    }
