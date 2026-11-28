"""Weight shown (7-day mean) and weekly means (§6.4)."""

import datetime as dt

WINDOW_DAYS = 7
MIN_DAYS = 3


def daily_weights(record):
    return {day: e["value"] for day, e in record.daily("weight").items()}


def weight_shown(record, today):
    """The mean of the days in the last 7 calendar days that have a weight, when
    at least 3 do (D11); otherwise the latest weight. None without any weight."""
    days = daily_weights(record)
    if not days:
        return None
    window = [v for d, v in days.items() if 0 <= (today - d).days < WINDOW_DAYS]
    if len(window) >= MIN_DAYS:
        return {"kg": sum(window) / len(window), "kind": "mean7", "days": len(window)}
    last = max(days)
    return {"kg": days[last], "kind": "latest", "days": 1, "date": last.isoformat()}


def week_start(day):
    return day - dt.timedelta(days=day.weekday())


def weekly_means(record, today, weeks=12):
    """[{week_start, mean_kg, days}] per ISO week, oldest first, for the last `weeks` weeks."""
    first = week_start(today) - dt.timedelta(weeks=weeks - 1)
    buckets = {}
    for day, kg in daily_weights(record).items():
        if day < first or day > today:
            continue
        buckets.setdefault(week_start(day), []).append(kg)
    return [
        {"week_start": ws.isoformat(), "mean_kg": sum(v) / len(v), "days": len(v)} for ws, v in sorted(buckets.items())
    ]
