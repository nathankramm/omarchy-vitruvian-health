"""Health notes and the one safety stop (§6.9). FDA General Wellness wording only: no disease
names, no "abnormal". A doctor line always follows a one-line fact (D174)."""

import datetime as dt

from . import daily, trends, units
from .clock import day_of, time_order

SOFT_DOCTOR = "Consider checking with your doctor."
STOP = "Seek medical care now."
# a stop from a mistyped reading has a way back, said where the stop is (round 33, M17)
WRONG_READING = "If the reading is wrong, remove it in Records."
SOON = "See your doctor soon."
BP_DAYS = 14
BP_MIN_READINGS = 4
BP_SYSTOLIC_AVG = 130
BP_DIASTOLIC_AVG = 80
STOP_SYSTOLIC = 180
STOP_DIASTOLIC = 120
# grade 2 hypertension starts at 160 and/or 100 (2023 ESH Guidelines, Table 1; 2018 ESC/ESH, Table 3), which they ask
# to confirm within a few days or weeks: a reading there gets "See your doctor soon." (round 29, review #11)
HIGH_SYSTOLIC = 160
HIGH_DIASTOLIC = 100
# home readings are judged on an average over 7 days, never fewer than 3 (2023 ESH Guidelines section 4.7; Stergiou
# et al. 2021), never on one reading: a high reading holds its line until a week on, with readings on 3 days or more
AVERAGE_DAYS = 7
AVERAGE_MIN_DAYS = 3
LOSS_SHARE = 0.05
LOSS_DAYS = 182
# a safe pace for a cut: about 1% of body weight a week, over the last 4 weeks (Garthe et al. 2011; Aragon et al. 2017)
SAFE_SHARE_A_WEEK = 0.01
PACE_DAYS = 28
# a pace is measured over a week or more: the weigh-in nearest 4 weeks back of those this old
PACE_MIN_DAYS = 7
WEIGHT_NOTE = f"Your weight is down more than {LOSS_SHARE:.0%} in 6 months. {SOFT_DOCTOR}"
BP_NOTE = (
    f"Your {BP_DAYS}-day average blood pressure is {BP_SYSTOLIC_AVG}/{BP_DIASTOLIC_AVG} mmHg or more. {SOFT_DOCTOR}"
)


def _within(record, metric, today, days):
    return [e for e in record.of(metric) if 0 <= (today - day_of(e["date"])).days < days]


def bp_note(record, today):
    """Home blood pressure averaging 130/80 or more over 14 days, 4+ readings (D30), each reading once."""
    sys_ = [e["value"] for e in daily.once_an_instant(_within(record, "bp_systolic", today, BP_DAYS))]
    dia = [e["value"] for e in daily.once_an_instant(_within(record, "bp_diastolic", today, BP_DAYS))]
    high_sys = len(sys_) >= BP_MIN_READINGS and sum(sys_) / len(sys_) >= BP_SYSTOLIC_AVG
    high_dia = len(dia) >= BP_MIN_READINGS and sum(dia) / len(dia) >= BP_DIASTOLIC_AVG
    return high_sys or high_dia


def _readings(record):
    """Every blood-pressure reading as (stamp, systolic, diastolic), oldest first: each half paired by its stamp once,
    the higher where a stamp has two, and once per record (round 33, M20: six years of readings took 3.9 s a card,
    each pair found by reading every other)."""
    kept = getattr(record, "_bp_readings", None)
    if kept is not None:
        return kept
    halves = ({}, {})
    for side, metric in enumerate(("bp_systolic", "bp_diastolic")):
        for e in record.of(metric):
            stamp = str(e["date"])
            halves[side][stamp] = max(halves[side].get(stamp, e["value"]), e["value"])
    stamps = sorted(set(halves[0]) | set(halves[1]), key=_bp_order)
    record._bp_readings = [(stamp, halves[0].get(stamp), halves[1].get(stamp)) for stamp in stamps]
    return record._bp_readings


def _bp_order(stamp):
    """By the instant, but a reading dated with no time (a document's) counts as the end of its day (round 25)."""
    return (day_of(stamp), len(stamp) <= 10, time_order(stamp))


def held(record, over):
    """The newest reading `over` its line, while the readings since it don't yet make a 7-day average: a week on,
    with readings on at least 3 days, none of them over the line (one that is starts it again); None otherwise. One
    lower reading never lifts a line (round 29, review #11; it did since round 25)."""
    readings = _readings(record)
    highs = [i for i, r in enumerate(readings) if over(r[1], r[2])]
    if not highs:
        return None
    high = readings[highs[-1]]
    # the days after the reading's own: a lower one that evening is no day of the week (round 35, C1-14)
    days = {day_of(r[0]) for r in readings[highs[-1] + 1 :]} - {day_of(high[0])}
    if len(days) >= AVERAGE_MIN_DAYS and (max(days) - day_of(high[0])).days >= AVERAGE_DAYS:
        return None
    return high


def over_stop(s, d):
    return (s is not None and s > STOP_SYSTOLIC) or (d is not None and d > STOP_DIASTOLIC)


def over_high(s, d):
    return (s is not None and s >= HIGH_SYSTOLIC) or (d is not None and d >= HIGH_DIASTOLIC)


def _reading_line(reading, today, sysname, iso, words):
    stamp, s, d = reading
    pair = f"{units.num(s, 0) if s is not None else '–'}/{units.num(d, 0) if d is not None else '–'} mmHg"
    when = day_of(stamp).isoformat() if iso else units.date_text(day_of(stamp), sysname, today)
    return f"Blood pressure {pair} on {when}. {words}"


def bp_stop(record, today, sysname, iso=False):
    """A reading above 180 systolic or 120 diastolic stops the plan, however old, until the readings since it make a
    7-day average (round 29; one lower reading lifted it since round 25, and it cleared itself after 7 days before):
    the text that disables Coach, with the reading; None otherwise. `iso`: every date in the brief is ISO (D163)."""
    high = held(record, over_stop)
    return _reading_line(high, today, sysname, iso, f"{STOP} {WRONG_READING}") if high else None


def bp_high_note(record, today, sysname, iso=False):
    """A reading at or over 160 systolic or 100 diastolic: "See your doctor soon.", held as the stop is, and never
    beside the stop itself, which says more (round 29, review #11: one 178/118 got nothing)."""
    if held(record, over_stop):
        return None
    high = held(record, over_high)
    return _reading_line(high, today, sysname, iso, SOON) if high else None


def _weight_on(days, day):
    """The weight on `day` as Vitruvian shows one: the mean of the 7 days to it when 3 have a weigh-in (D11), else the
    latest weigh-in on or before it (round 40, A-3: one old weigh-in was the whole reference)."""
    window = [v for d, v in days.items() if 0 <= (day - d).days < trends.WINDOW_DAYS]
    if len(window) >= trends.MIN_DAYS:
        return sum(window) / len(window)
    before = [d for d in days if d <= day]
    return days[max(before)] if before else None


def weight_loss_note(record, today, lean=True):
    """Weight down more than 5% in 6 months (§6.9; round 28, review #10), where it isn't a cut at a safe pace: with no
    fat to lose (`lean`: the waist or body fat at or under its ideal), or faster than a safe pace now (round 63: a cut
    with fat to lose, at a pace the sources hold safe, raised the line and held the plan's effort)."""
    share = loss_share(record, today)
    return share is not None and share > LOSS_SHARE and (lean or fast_pace(record, today))


def loss_share(record, today):
    """The share of the weight lost in 6 months, or None with no weight to measure it from."""
    shown = trends.weight_shown(record, today)
    days = trends.daily_weights(record)
    if shown is None or not days:
        return None
    cutoff = today - dt.timedelta(days=LOSS_DAYS)
    # a loss over six to twelve months (Bosch 2017, PMID 28388637): a weigh-in from years back is no reference
    # (round 35, A-3: 100 kg three years ago and 90 kg all year read "down more than 5% in 6 months")
    oldest = cutoff - dt.timedelta(days=LOSS_DAYS)
    older = [d for d in days if oldest <= d <= cutoff]
    # with nothing that old, the first weigh-in in the window
    within = [d for d in days if d > cutoff]
    if not older and not within:
        return None
    # the highest weight shown in the window, its edge included: a loss after a gain was measured from the lighter
    # weigh-in at the edge and missed (round 40, A-3: 100 kg three months ago to 92.5 kg today raised nothing)
    shown_then = [_weight_on(days, d) for d in ([max(older)] if older else []) + within]
    ref = max((w for w in shown_then if w), default=None)
    if not ref or ref <= 0:
        return None
    return (ref - shown["kg"]) / ref


def fast_pace(record, today):
    """Weight coming off faster than about 1% of body weight a week over the last 4 weeks, by the weights Vitruvian
    shows (the 7-day mean, D11): past the pace that kept lean mass in athletes losing weight (Garthe et al. 2011;
    Aragon et al. 2017). With no weigh-in near 4 weeks back it is measured from the nearest one a week old or
    more, so a fast loss is never left unmeasured (round 63: none that near read as no pace, and hid the line)."""
    shown = trends.weight_shown(record, today)
    days = trends.daily_weights(record)
    if shown is None or not days:
        return False
    start = today - dt.timedelta(days=PACE_DAYS)
    back = [d for d in days if (today - d).days >= PACE_MIN_DAYS]
    if not back:
        return False
    # the weigh-in nearest to 4 weeks back, the earlier of two as near
    day = min(back, key=lambda d: (abs((d - start).days), d))
    then = _weight_on(days, day)
    if not then or then <= 0:
        return False
    return (then - shown["kg"]) / then / ((today - day).days / 7) > SAFE_SHARE_A_WEEK
