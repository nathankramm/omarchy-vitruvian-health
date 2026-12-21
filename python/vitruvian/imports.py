"""What a health export brings, aggregated the same way for every importer (§6.12, D36)."""

import datetime as dt
import math

from . import device_words, dictionary, ideal, night_zone, units
from .clock import iso
from .store import new_id

# a sleep record starting within this of a session's end so far joins the session (D143)
SESSION_GAP = dt.timedelta(hours=2)


HEIGHT_DIFFERS = "a height that differs from yours"
# a date before 1900 or after today is a damaged or crafted file: kept, year 1 emptied every view (round 33, M12)
DATE_OUT_OF_RANGE = "a date out of range"
EARLIEST = dt.date(1900, 1, 1)
# a sleep record later than this year is out of range before its day is read: no date arithmetic overflows on it
LATEST_YEAR = 9000
# an app's name as the record keeps it, in each value's key and source: one of 200,000 letters added 80 MB to the
# index no Remove can shrink (round 35, D1-8, D2-2); a file's name is kept to as many (unzip.MAX_NAME)
MAX_SOURCE = 80
# the sources whose kind an export says, the first this many: any past them is shown by what its name says
MAX_KINDS = 1000


def source_name(text):
    return str(text or "")[:MAX_SOURCE]


def _date_in_range(date, now):
    try:
        day = dt.date.fromisoformat(str(date)[:10])
    except ValueError:
        return False
    return EARLIEST <= day <= now.date() + dt.timedelta(days=1)


class Stats:
    def __init__(self):
        self.added = 0
        self.updated = 0
        self.unchanged = 0
        self.skipped = 0
        self.reasons = {}
        # every day the file holds a value read on, new or already in the record: Records' "From … to …" (round 78)
        self.days = set()

    def skip(self, why, count=1):
        if count:
            self.skipped += count
            self.reasons[why] = self.reasons.get(why, 0) + count

    def day_span(self):
        """{first, last, count} of the days read, for the run's own line; None with none."""
        if not self.days:
            return None
        return {"first": min(self.days), "last": max(self.days), "count": len(self.days)}

    def to_json(self):
        return {
            "added": self.added,
            "updated": self.updated,
            "unchanged": self.unchanged,
            "skipped": self.skipped,
            "reasons": self.reasons,
        }


# what one export may hold while it is read: a crafted one of 3,000,000 identical rows took 6.5 GB and wrote 1 GB into
# the index no Remove can shrink (round 33, D2-1; round 35, R27-D7). A real export holds far fewer: a decade of daily
# weigh-ins is 3,650 readings, of a watch's nights about 110,000 sleep records. Past these, a reading is counted, not
# kept; the same reading twice is one.
MAX_READINGS = 100_000
MAX_A_DAY = 1_000
MAX_SLEEP_RECORDS = 1_000_000
TOO_MANY = "too many readings"


def entry_day(info):
    """A zip entry's time: the phone's local time when the export was made; None for one no clock set."""
    try:
        made = dt.date(*info.date_time[:3])
    except ValueError:
        return None
    return made if made.year >= 2000 else None


class Collector:
    """Gathers what to import while an export is read; aggregates at the end."""

    def __init__(self):
        self.export_day = None
        self.every = {}  # (metric, stamp, source) → (metric, stamp, value, unit, source)
        self.height = None  # (stamp, value, unit, source)
        self.resting = {}  # (day, source) → [values]
        self.hrv = {}  # (metric, day, source) → [values]
        self.steps = {}  # (day, source) → total
        self.sleep = {}  # (day, source) → {"staged": minutes, "session": minutes, "zone": {kind: offset}}
        self.woke = {}  # (metric, day, source) → the offset of the wake that dated a night's value (WHOOP's cycles)
        self.sleep_records = {}  # source → [(start, end, kind)]: Apple's records, until close_sleep
        self.kinds = {}  # source → its kind as the export says it (device_words): the name stays inside this import
        self.sleep_count = 0
        self.too_many = 0
        self.out_of_range = 0

    def _room(self, kept, key, most=MAX_READINGS):
        """A new key fits while `kept` holds fewer than `most`; one already kept always does."""
        if key in kept or len(kept) < most:
            return True
        self.too_many += 1
        return False

    def _listed(self, kept, key, reading):
        if not self._room(kept, key):
            return
        values = kept.setdefault(key, [])
        if len(values) >= MAX_A_DAY:
            self.too_many += 1
            return
        values.append(reading)

    def kind_of(self, source, kind):
        """A source's kind as its export says it: a phone's or a watch's over an app's or a device's."""
        if not source or (source not in self.kinds and len(self.kinds) >= MAX_KINDS):
            return
        if self.kinds.get(source) in (None, device_words.APP, device_words.DEVICE):
            self.kinds[source] = kind

    def on_export_day(self, day):
        """The export's own day is partial: it is skipped."""
        return self.export_day is not None and day >= self.export_day

    def add_every(self, metric, start, value, unit, source):
        key = (metric, start, source)
        if self._room(self.every, key):
            self.every[key] = (metric, start, value, unit, source)

    def add_height(self, start, value, unit, source):
        if self.height is None or start >= self.height[0]:
            self.height = (start, value, unit, source)

    def add_resting(self, day, source, value, unit):
        self._listed(self.resting, (day, source), (value, unit))

    def add_hrv(self, metric, day, source, value, unit):
        self._listed(self.hrv, (metric, day, source), (value, unit))

    def add_steps(self, day, source, count):
        key = (day, source)
        if self._room(self.steps, key):
            self.steps[key] = self.steps.get(key, 0) + count

    def add_sleep(self, day, source, minutes, staged=True, zone=None):
        """`staged`: asleep-stage minutes; otherwise a whole session (Apple's in bed), which
        counts only for a night with no stages (D140). A day's sleep is its longest session: a nap ending the same
        day no longer joins the night, as WHOOP's naps are left out (round 33, A-5). `zone`: the offset its wake was
        dated in, kept for the session that counts (D452)."""
        if not self._room(self.sleep, (day, source)):
            return
        night = self.sleep.setdefault((day, source), {"staged": None, "session": 0, "zone": {}})
        kind = "staged" if staged else "session"
        if night[kind] is None or minutes > night[kind] or kind not in night["zone"]:
            night["zone"][kind] = zone
        night[kind] = max(night[kind] or 0, minutes)

    def add_woke(self, metric, day, source, zone):
        """The offset of the wake a night's value is dated by (WHOOP dates a cycle's values by its sleep's wake)."""
        if zone is not None:
            self.woke[(metric, day, source)] = zone

    def add_sleep_record(self, source, start, end, kind):
        """One sleep record: kind "asleep" (a stage), "in_bed" or "awake"; dated later, by its
        session (D143)."""
        if self.sleep_count >= MAX_SLEEP_RECORDS:
            self.too_many += 1
            return
        # a damaged or crafted date: one at the end of year 9999 overflowed the session's gap and failed the whole
        # import, left "running" (round 40, D1-9)
        if start.year < EARLIEST.year or end.year > LATEST_YEAR:
            self.out_of_range += 1
            return
        self.sleep_count += 1
        self.sleep_records.setdefault(source, []).append((start, end, kind))

    def close_sleep(self, stats):
        """Each source's records as sessions; a session counts on the day its last record ends,
        its asleep stages summed, else its time in bed (D143, D140)."""
        records, self.sleep_records = self.sleep_records, {}
        for source, rows in sorted(records.items()):
            for session in sessions(rows):
                end = max(e for _s, e, _k in session)
                if self.on_export_day(end.date()):
                    stats.skip("export day")
                    continue
                staged = any(k == "asleep" for _s, _e, k in session)
                kind = "asleep" if staged else "in_bed"
                minutes = covered([(s, e) for s, e, k in session if k == kind]).total_seconds() / 60
                self.add_sleep(end.date(), source, minutes, staged, night_zone.kept(end))


def covered(spans):
    """The time the spans cover, an overlap once: a whole-night "asleep" record beside its stages doubled the night
    (round 33, A-5: 960 minutes for an 8-hour night). Works for datetimes and for numbers alike."""
    total, end = None, None
    for start, stop in sorted(spans):
        if end is None or start > end:
            piece = stop - start
            end = stop
        elif stop > end:
            piece, end = stop - end, stop
        else:
            continue
        total = piece if total is None else total + piece
    return total if total is not None else dt.timedelta(0)


def sessions(rows):
    """Records chained in start order while each starts within SESSION_GAP of the session's end."""
    out = []
    for start, end, kind in sorted(rows):
        if out and start <= out[-1][1] + SESSION_GAP:
            out[-1][0].append((start, end, kind))
            out[-1][1] = max(out[-1][1], end)
        else:
            out.append([[(start, end, kind)], end])
    return [rows for rows, _end in out]


# ---- turning what was collected into entries ----------------------------------


# a unit an export writes that the dictionary has no word for, read as one it has: a US iPhone's height in feet (round
# 40, G-8: skipped without a word)
SCALED = {"ft": ("in", 12.0)}


def _canonical(metric, value, unit, stats, unit_map):
    ours = unit_map.get(unit, unit)
    if ours in SCALED:
        ours, factor = SCALED[ours]
        value = value * factor
    if ours is None or units.accepted(metric, ours) is None:
        stats.skip(f"unit {unit}")
        return None
    canonical = units.to_canonical(metric, value, ours)
    # NaN passes every comparison below: one in an export broke every card after it (round 25, review #19)
    if not math.isfinite(canonical):
        stats.skip("not a number")
        return None
    b = dictionary.get(metric)["bounds"]
    # tape bounds scale with a height the export may not carry; the window shows the value
    lo, hi = (0, float("inf")) if isinstance(b, dict) else (b[0], b[1])
    if canonical < lo or canonical > hi:
        stats.skip("out of bounds")
        return None
    return canonical


def candidates(col, stats, unit_map, prefix=""):
    """[(key, metric, date, canonical, orig_value, orig_unit, source_name)]; `prefix` keeps one
    importer's keys apart from another's."""
    col.close_sleep(stats)
    stats.skip(TOO_MANY, col.too_many)
    stats.skip(DATE_OUT_OF_RANGE, col.out_of_range)
    out = []
    rows = list(col.every.values())
    if col.height:
        rows.append(("height", *col.height))
    for metric, start, value, unit, source in rows:
        c = _canonical(metric, value, unit, stats, unit_map)
        if c is not None:
            ts = start.isoformat()
            out.append((f"{prefix}{metric}|{ts}|{source}", metric, ts, c, value, unit, source))
    chosen = one_source_a_day(col.resting)
    for (day, source), values in sorted(col.resting.items()):
        if source == chosen[day]:
            # the key names no source, as before a day took one (D36)
            out += _daily_mean("resting_hr", day, ("", source), values, stats, unit_map, prefix)
    for metric in sorted({m for m, _d, _s in col.hrv}):
        mine = {(d, s): vals for (m, d, s), vals in col.hrv.items() if m == metric}
        chosen = one_source_a_day(mine)
        for (day, source), values in sorted(mine.items()):
            if source == chosen[day]:
                out += _daily_mean(metric, day, (source, source), values, stats, unit_map, prefix)
    out += _steps(col.steps, stats, unit_map, prefix)
    out += _sleep(col.sleep, stats, unit_map, prefix)
    return out


def one_source_a_day(groups):
    """{day: source} from {(day, source): values}: a day takes one source, never the average of two, so a value that
    reached two apps is never counted twice (round 26, round 25's per-night rule for daily values). D29's rule: the
    source with the most days, then more readings that day, then by name."""
    days = {}
    for _day, source in groups:
        days[source] = days.get(source, 0) + 1
    by_day = {}
    for (day, source), values in groups.items():
        by_day.setdefault(day, []).append((days[source], len(values), source))
    return {day: max(rows)[2] for day, rows in by_day.items()}


def _daily_mean(metric, day, sources, values, stats, unit_map, prefix):
    """The day's mean from one source; `sources` is (the key's, the entry's source name)."""
    keyed, named = sources
    canon = [_canonical(metric, v, u, stats, unit_map) for v, u in values]
    canon = [c for c in canon if c is not None]
    if not canon:
        return []
    mean = sum(canon) / len(canon)
    return [(f"{prefix}{metric}|{day.isoformat()}|{keyed}", metric, day.isoformat(), mean, round(mean, 4), "", named)]


def _steps(steps, stats, unit_map, prefix):
    """Per day, the source with the largest total."""
    best = {}
    for (day, source), total in steps.items():
        if day not in best or total > best[day][1]:
            best[day] = (source, total)
    out = []
    for day, (source, total) in sorted(best.items()):
        c = _canonical("steps", total, "count", stats, unit_map)
        if c is not None:
            out.append((f"{prefix}steps|{day.isoformat()}", "steps", day.isoformat(), c, total, "count", source))
    return out


def night_minutes(sleep):
    """{(day, source): (minutes, staged)}: the asleep stages when the night has any, else the
    whole session (D140); a night with neither is not a night."""
    out = {}
    for key, night in sleep.items():
        staged = night["staged"] is not None
        minutes = night["staged"] if staged else night["session"]
        if minutes > 0:
            out[key] = (minutes, staged)
    return out


def night_sources(nights):
    """{day: source}: each night's own source, so a switch from one device to another just works and a night is never
    counted twice (round 25; D142 chose one source for the whole export). A night with stages first, then D29's rule:
    the source with the most nights, then more asleep minutes that night, then by name."""
    count = {}
    for _day, source in nights:
        count[source] = count.get(source, 0) + 1
    by_day = {}
    for (day, source), (minutes, staged) in sorted(nights.items()):
        by_day.setdefault(day, []).append((source, minutes, staged))
    return {day: max(rows, key=lambda r: (r[2], count[r[0]], r[1]))[0] for day, rows in by_day.items()}


def night_zones(col):
    """{(metric, day, source): offset}: the zone each night's value was dated in, for the night that counts (D452)."""
    out = {(m, day.isoformat(), source): zone for (m, day, source), zone in col.woke.items()}
    for (day, source), (_minutes, staged) in night_minutes(col.sleep).items():
        zone = col.sleep[(day, source)]["zone"].get("staged" if staged else "session")
        if zone is not None:
            out[("sleep_total", day.isoformat(), source)] = zone
    return out


def _sleep(sleep, stats, unit_map, prefix):
    """Per night (by end date), from that night's own source (night_sources)."""
    nights = night_minutes(sleep)
    chosen = night_sources(nights)
    out = []
    for (day, source), (minutes, _staged) in sorted(nights.items()):
        if source != chosen[day]:
            continue
        c = _canonical("sleep_total", minutes, "min", stats, unit_map)
        if c is not None:
            key = f"{prefix}sleep_total|{day.isoformat()}"
            out.append((key, "sleep_total", day.isoformat(), c, round(minutes, 1), "min", source))
    return out


def _within_tape_bounds(metric, value, height_cm):
    """A tape site's bounds scale with the ideal at the height: read here, where the height is known (round 28, review
    A6: an imported 34 cm waist blanked the body fat). With no height yet, the widest a height Vitruvian takes allows:
    the shortest's low to the tallest's high (round 33, D1-6: a 5,000 cm waist before any height showed "3,869%")."""
    if not isinstance(dictionary.get(metric)["bounds"], dict):
        return True
    if height_cm is None:
        shortest, tallest = dictionary.get("height")["bounds"]
        lo = units.bounds(metric, ideal.ideal(shortest)["sites"][metric])[0]
        hi = units.bounds(metric, ideal.ideal(tallest)["sites"][metric])[1]
    else:
        lo, hi = units.bounds(metric, ideal.ideal(height_cm)["sites"][metric])
    return lo <= value <= hi


def instant_key(key):
    """A key's reading by its instant: the same reading an export renders in another time zone after a move or a
    trip ("07:00 -05:00", then "08:00 -04:00") is the one already kept (round 33, the plausible low). A key's day,
    a daily mean's, stays as it is."""
    parts = key.split("|")
    if len(parts) != 3:
        return key
    try:
        stamp = dt.datetime.fromisoformat(parts[1])
    except ValueError:
        return key
    if stamp.tzinfo is None:
        return key
    try:
        parts[1] = stamp.astimezone(dt.UTC).isoformat()
    except (OverflowError, ValueError):
        return key
    return "|".join(parts)


def _device_at(parts):
    """Where a key's device starts: the part after its date, whatever its importer's prefix (Health Connect's holds a
    "|") and whatever the device (a summarized day's names several, joined by "|"); None for a key that names none."""
    for n, part in enumerate(parts[:-1]):
        try:
            dt.date.fromisoformat(part[:10])
        except ValueError:
            continue
        return n + 1 if any(parts[n + 1 :]) else None
    return None


def _with_device(key, as_kept):
    parts = str(key).split("|")
    at = _device_at(parts)
    if at is None:
        return str(key)
    return "|".join(parts[:at] + [as_kept("|".join(parts[at:]))])


def match_key(key):
    """A key as it is matched: its reading's instant, and its device by fingerprint, so a key an earlier version kept
    with the device's own name is the same reading as its token's (round 79, item 112)."""
    return instant_key(_with_device(key, device_words.identity))


def token_key(key):
    """A key with its device's token where an earlier version kept the device's own name."""
    return _with_device(key, device_words.token)


def tokened(key, source_name, token):
    """The key with the device's token where its name was: a resting heart rate's, a step's or a night's names none."""
    if source_name and key.endswith("|" + source_name):
        return key[: -len(source_name)] + token
    return key


def to_entries(cands, existing_keys, now, stats, source, height_cm=None, zones=None, kinds=None):
    """New entries for unseen keys; a changed value supersedes the old entry. An export's height never
    rewrites every ideal: one that differs is skipped and counted (M-10, Q18). A key is matched as written, then
    by its instant and device; the key kept is the one the export wrote, its device's name a token (device_words,
    round 79). `zones` (night_zones): a night's value keeps the offset it was dated in (D452). `kinds`: each device's
    kind as the export says it."""
    by_instant = {match_key(k): e for k, e in existing_keys.items()}
    out = []
    for raw_key, metric, date, canonical, orig_value, orig_unit, source_name in cands:
        if not _date_in_range(date, now):
            stats.skip(DATE_OUT_OF_RANGE)
            continue
        token = device_words.token(source_name, (kinds or {}).get(source_name))
        key = tokened(raw_key, source_name, token)
        old = existing_keys.get(key) or by_instant.get(match_key(key))
        value = round(canonical, 4)
        if metric == "height" and height_cm is not None and abs(height_cm - value) >= units.SAME_HEIGHT_CM:
            stats.skip(HEIGHT_DIFFERS)
            continue
        if not _within_tape_bounds(metric, value, height_cm):
            stats.skip("out of bounds")
            continue
        stats.days.add(date[:10])
        if old is not None and abs(old["value"] - value) < 1e-6:
            stats.unchanged += 1
            continue
        out.append(
            {
                "id": new_id(),
                "recorded": iso(now),
                "metric": metric,
                "value": value,
                "unit": dictionary.get(metric)["canonical_unit"],
                "date": date,
                "source": source,
                "key": key,
                "orig": {
                    "value": f"{orig_value:g}" if isinstance(orig_value, float) else str(orig_value),
                    "unit": orig_unit,
                },
                "source_name": token,
                "doc": None,
                "lab_range": None,
                "supersedes": old["id"] if old is not None else None,
            }
        )
        zone = (zones or {}).get((metric, date, source_name))
        if zone is not None:
            out[-1]["zone"] = zone
        if old is None:
            stats.added += 1
        else:
            stats.updated += 1
    return out
