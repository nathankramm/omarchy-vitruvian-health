"""How much of each exercise (D137): sets, reps, rest and reps in reserve for a lift; seconds, rest
and the seconds left at the stop for a hold (D147); minutes and effort for cardio. The checks, the
session's estimated time and the line the Plan tab shows."""

import math
import re

SECONDS_PER_REP = 4
WARM_UP_MIN = 5
# (key, lowest, highest): whole numbers in these ranges
LIFT = (("sets", 1, 10), ("rest_s", 0, 600), ("rir", 0, 5))
# a hold's effort is the seconds left at the stop, never reps in reserve (D147); format 4 had rir
HOLD = LIFT[:2]
TIMED_RIR = "a timed item states its effort as left_s (N s in reserve), never rir"
REPS = (1, 50)
HOLD_SECONDS = (5, 300)
MINUTES = (1, 120)
INTERVAL = (("hard_s", 5, 600), ("easy_s", 5, 900))
EFFORTS = ("easy", "moderate", "intervals")
# the talk test, on steady efforts only: it may not suit hard intervals (Reed & Pipe 2014, D185)
TALK = {"easy": "easy pace (full sentences)", "moderate": "moderate pace (a few words at a time)"}
KEYS = {
    "lift": {"sets", "reps", "rest_s", "rir"},
    "hold": {"sets", "seconds", "rest_s", "left_s"},
    "cardio": {"minutes", "effort", "hard_s", "easy_s"},
}
ALL_KEYS = set().union(*KEYS.values())
FORMAT_4_HOLD = {"sets", "seconds", "rest_s", "rir"}
# a habit tied to a session, by the session's own word right after the time word, so "after dinner on
# training days" and "after meals to lift your steps" stay a walk at another time (D186)
TIED_TO_SESSION = re.compile(
    r"\b(?:after|before|following|post|pre|end(?:ing)?(?: of)?|finish(?:ing)?)[\s-]+"
    r"(?:(?:each|every|your|the|a|you)\s+)*"
    r"(?:lift\w*|training|you\s+train|gym|strength|workouts?|sessions?)\b",
    re.I,
)
HABIT_MINUTES = re.compile(r"\b(\d+)[\s-]*(?:mins?|minutes?)\b", re.I)
WARM_UP = re.compile(r"\bwarm(?:ing)?[- ]?ups?\b", re.I)
SENTENCE_END = re.compile(r"[.;]\s+")


def _whole(x, lo, hi):
    return isinstance(x, int) and not isinstance(x, bool) and lo <= x <= hi


def reps_top(reps):
    """The most reps a set asks for: 8, or the top of [6, 8]."""
    return reps[1] if isinstance(reps, list) else reps


def _reps_ok(reps):
    if isinstance(reps, list):
        return len(reps) == 2 and all(_whole(r, *REPS) for r in reps) and reps[0] < reps[1]
    return _whole(reps, *REPS)


def problems(ex, kind, name, fmt=5, no_rir=False):
    """What the exercise's dose is missing or gets wrong (empty when it is complete); `fmt` 4 is
    an accepted older plan, whose holds kept reps in reserve. `no_rir`: reps in reserve mean nothing
    on a catalog row like a dead bug, so it needs none (C20)."""
    if kind == "hold" and fmt == 4:
        return _format_4_hold(ex, name)
    if kind == "hold" and "rir" in ex:
        return [f'exercise "{name}": {TIMED_RIR}']
    out = [f'exercise "{name}": {k} is not part of a {kind}' for k in sorted(ALL_KEYS - KEYS[kind]) if k in ex]
    if kind == "cardio":
        return out + _cardio(ex, name)
    for key, lo, hi in HOLD if kind == "hold" or no_rir else LIFT:
        if not _whole(ex.get(key), lo, hi):
            out.append(f'exercise "{name}" needs {key}: a whole number from {lo} to {hi}')
    if kind == "hold":
        return out + _hold(ex, name)
    if not _reps_ok(ex.get("reps")):
        out.append(f'exercise "{name}" needs reps: a whole number from 1 to 50, or a range like [6, 8]')
    return out


def _hold(ex, name):
    seconds = ex.get("seconds")
    if not _whole(seconds, *HOLD_SECONDS):
        return [f'exercise "{name}" needs seconds: a whole number from {HOLD_SECONDS[0]} to {HOLD_SECONDS[1]}']
    if not _whole(ex.get("left_s"), 1, seconds - 1):
        return [f'exercise "{name}" needs left_s (N s in reserve): a whole number from 1 to {seconds - 1}']
    return []


def _format_4_hold(ex, name):
    """An accepted format-4 hold: shown and timed, its reps in reserve never shown (D147)."""
    out = [f'exercise "{name}": {k} is not part of a hold' for k in sorted(set(ex) & ALL_KEYS - FORMAT_4_HOLD)]
    for key, lo, hi in LIFT:
        if not _whole(ex.get(key), lo, hi):
            out.append(f'exercise "{name}" needs {key}: a whole number from {lo} to {hi}')
    if not _whole(ex.get("seconds"), *HOLD_SECONDS):
        out.append(f'exercise "{name}" needs seconds')
    return out


def _cardio(ex, name):
    out = []
    if not _whole(ex.get("minutes"), *MINUTES):
        out.append(f'exercise "{name}" needs minutes: a whole number from {MINUTES[0]} to {MINUTES[1]}')
    effort = ex.get("effort")
    if effort not in EFFORTS:
        return out + [f'exercise "{name}" needs effort: easy or moderate (the talk test), or intervals']
    for key, lo, hi in INTERVAL:
        if effort == "intervals" and not _whole(ex.get(key), lo, hi):
            out.append(f'exercise "{name}" needs {key}: a whole number of seconds from {lo} to {hi}')
        if effort != "intervals" and key in ex:
            out.append(f'exercise "{name}": {key} is for intervals only')
    return out


def _rounds(ex):
    """The whole rounds that fit the agent's minutes, at least one: the one rule a line's rounds and its
    time both come from, so they always add up (D185). Never more than fit, so a session stays inside its
    minutes, where the nearest whole round could pass them."""
    return max(1, ex["minutes"] * 60 // (ex["hard_s"] + ex["easy_s"]))


def _interval_seconds(ex):
    return _rounds(ex) * (ex["hard_s"] + ex["easy_s"])


def minutes(ex, kind):
    """The exercise's estimated minutes: sets × (reps × 4 s + rest), sets × (seconds + rest), the
    cardio minutes, or the time an interval's whole rounds take."""
    if kind == "cardio":
        return _interval_seconds(ex) / 60 if ex["effort"] == "intervals" else ex["minutes"]
    work = ex["seconds"] if kind == "hold" else reps_top(ex["reps"]) * SECONDS_PER_REP
    return ex["sets"] * (work + ex["rest_s"]) / 60


def kind_of(ex, catalog):
    """The exercise's kind: the catalog's, or its own for an "other" item (D159); None if unknown."""
    if not isinstance(ex, dict) or not isinstance(ex.get("id"), str):
        return None
    if ex["id"] == "other":
        kind = ex.get("kind")
        return kind if isinstance(kind, str) and kind in KEYS else None
    entry = catalog.get(ex["id"])
    return entry["kind"] if entry else None


def session_minutes(exercises, catalog, fmt=5):
    """The session's estimated minutes with the warm-up, or None when a dose is incomplete."""
    total = WARM_UP_MIN
    for ex in exercises:
        kind = kind_of(ex, catalog)
        if kind is None or problems(ex, kind, ex.get("name", ""), fmt, (catalog.get(ex["id"]) or {}).get("no_rir")):
            return None
        total += minutes(ex, kind)
    return total


def _tied_minutes(sentence):
    """A warm-up's first 5 minutes are already in the session's estimate."""
    if not TIED_TO_SESSION.search(sentence):
        return 0
    said = sum(int(n) for n in HABIT_MINUTES.findall(sentence))
    return max(0, said - WARM_UP_MIN) if WARM_UP.search(sentence) else said


def habit_minutes(habits):
    """The minutes habits add to every session, the session's words before or after them (D186)."""
    return sum(_tied_minutes(sentence) for habit in habits for sentence in SENTENCE_END.split(habit))


def whole_minutes(total):
    return math.ceil(total - 1e-9)


def _reps_text(reps):
    return f"{reps[0]}–{reps[1]}" if isinstance(reps, list) else str(reps)


def _span(seconds):
    """Whole minutes from two up: "240 s hard" asks the reader to divide."""
    return f"{seconds // 60} min" if seconds >= 120 and seconds % 60 == 0 else f"{seconds} s"


def _time(seconds):
    """ "12 min", "8 min 20 s" or "40 s": exact, so a line's time is its rounds times its round."""
    whole, left = divmod(seconds, 60)
    return " ".join(([f"{whole} min"] if whole else []) + ([f"{left} s"] if left else []))


def text(ex, kind, no_rir=False):
    """The Plan tab's line: "4 × 6–8 reps · rest 120 s · 2 reps in reserve", or for a hold
    "3 × 30 s · rest 60 s · 10 s in reserve" (D147, D180; a format-4 hold states no effort)."""
    if kind == "cardio":
        if ex["effort"] == "intervals":
            work = f"{_span(ex['hard_s'])} hard, {_span(ex['easy_s'])} easy"
            rounds = _rounds(ex)
            return f"{_time(_interval_seconds(ex))} · {rounds} round{'' if rounds == 1 else 's'} of {work}"
        return f"{ex['minutes']} min · {TALK[ex['effort']]}"
    load = f" · {ex['load']}" if str(ex.get("load") or "").strip() else ""
    if kind == "hold":
        left = f" · {ex['left_s']} s in reserve" if "left_s" in ex else ""
        return f"{ex['sets']} × {ex['seconds']} s{load} · rest {ex['rest_s']} s{left}"
    work = f"{_reps_text(ex['reps'])} reps"
    if no_rir:
        return f"{ex['sets']} × {work}{load} · rest {ex['rest_s']} s"
    reserve = "1 rep" if ex["rir"] == 1 else f"{ex['rir']} reps"
    return f"{ex['sets']} × {work}{load} · rest {ex['rest_s']} s · {reserve} in reserve"
