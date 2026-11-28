"""What changes next time (D190): one short line per kind of exercise the plan holds, each naming the
size of its step, and at home a load step that says what happens at the heaviest weight Your setup
lists. Vitruvian derives each exercise's kind from its dose and the catalog; which step is the agent's."""

import re

from . import dose, plan_gear, profile, unit_trace
from .plan_text import exercises
from .units import KG_PER_LB

KINDS = ("lifts", "bodyweight", "holds", "cardio")
LABELS = {"lifts": "Lifts:", "bodyweight": "Bodyweight:", "holds": "Holds:", "cardio": "Cardio:"}
NOUNS = {"lifts": "lift with a load", "bodyweight": "bodyweight move", "holds": "timed hold", "cardio": "cardio"}
MAX_LINE_CHARS = 220  # one more clause for a stall and the top weight (D193)
# a lift on this gear alone moves the body: its load is the body's (D190)
BODYWEIGHT_GEAR = {
    "bodyweight",
    "pullup_bar",
    "dip_station",
    "suspension_trainer",
    "plyo_box",
    "bench_flat",
    "bench_incline",
}
# an inverted row hangs under the rack's bar: the rack holds it up, the body is the load
BODYWEIGHT_IDS = {"inverted_row"}
NUM = r"\d+(?:\.\d+)?"
UNIT = (
    r"(?:lbs?|pounds?|kgs?|kilos?|reps?|sets?|s|secs?|seconds?|mins?|minutes?|rounds?|plates?|pins?|notch(?:es)?"
    r"|levels?|holes?|intervals?|%|m|meters?|km|miles?|laps?|lengths?)"
)
WEIGHT_UNIT = r"(?:lbs?|pounds?|kgs?|kilos?)"
SIZE = rf"(?:{NUM}|\b(?:a|an|one))(?:\s*(?:–|-|to|or)\s*{NUM})?(?:\s+(?:extra|more))?[\s-]*{UNIT}\b"
STEP_VERB = r"(?:\b(?:add|adds|adding|increase|increasing|raise|extend|lengthen|go|move|step|take|use|do|plus)\b|\+)"
# "add 5 lb", "+1 rep", "extend each hold by 5 s", "the next dumbbell": a step with its size; "go heavier" has none
STEP = re.compile(
    rf"{STEP_VERB}\s*(?:\w+\s+){{0,3}}{SIZE}|{SIZE}\s+(?:longer|more|further|heavier|extra)\b"
    r"|\bnext\s+(?:\w+\s+){0,2}(?:dumbbells?|kettlebells?|bells?|plates?|pins?|bands?|weights?|settings?|levels?"
    r"|notch(?:es)?|holes?)\b",
    re.I,
)
# where a load stops: "at 50 lb", "at your heaviest dumbbell", "when the bells run out"
CEILING_WORDS = re.compile(
    r"\b(?:heaviest|top (?:weight|dumbbells?|kettlebells?|bells?|load)|max(?:imum)? (?:weight|load)"
    r"|(?:can'?t|cannot|can not) go (?:any )?heavier|no heavier|last (?:dumbbell|kettlebell|bell|weight)s?"
    r"|run out of (?:weight|dumbbells|kettlebells|bells|plates)|out of (?:weight|dumbbells|kettlebells|bells))\b",
    re.I,
)
LOAD_STEP = re.compile(
    rf"\b(?:add|adding|go up|move up|step up)\s*(?:\w+\s+){{0,2}}{NUM}(?:\s*(?:–|-|to)\s*{NUM})?\s*{WEIGHT_UNIT}\b"
    r"|\bnext\s+(?:\w+\s+){0,2}(?:dumbbells?|kettlebells?|bells?|plates?|weights?)\b|\bheavier\b|\bmore weight\b"
    # a plate or a pin is a load step too (round 30, H2: "go up one pin" passed a 20 lb cap)
    r"|\b(?:add|adding|go up|move up|step up)\s*(?:\w+\s+){0,2}(?:\d+|a|an|one|two)\s*(?:plates?|pins?|notch(?:es)?)\b"
    # and every other way of adding weight (round 33, H2): "increase the weight by 5 lb", "hold a second 20 lb
    # dumbbell", "wear a loaded backpack"
    r"|\b(?:increase|increasing|raise|raising|bump|up)\s+(?:the\s+|your\s+)?(?:weight|load)\b"
    rf"|\bby\s+{NUM}\s*{WEIGHT_UNIT}\b"
    r"|\b(?:a second|another|an extra)\s+(?:[\w.]+\s+){0,3}(?:dumbbells?|kettlebells?|bells?|weights?|plates?)\b"
    r"|\b(?:wear|wearing|put on|strap on|add|adding|hold|holding|carry|carrying)\s+(?:[\w-]+\s+){0,2}"
    r"(?:vests?|back ?packs?|packs?|rucksacks?|belts?|chains?|weights?|dumbbells?|kettlebells?|plates?)\b"
    r"|\bweighted\b",
    re.I,
)
# "add 5 lb", "go up 2.5 kg": the weight is the step's size
STEP_SIZE_BEFORE = re.compile(r"(?:\b(?:add|adding|plus|go up|move up|step up|by)|\+)\s*(?:\w+\s+)?$", re.I)
SENTENCE_END = re.compile(r"[.;!?]\s|[.;!?]$")
SLACK = 0.5


# the families a step's size is written in (UNIT above): a number in any other family is an index number, traced
STEP_FAMILIES = {"lb", "kg", "%", "min", "h", "km", "mile", "steps"}


def untraced_figures(line, have):
    """The figures in a progression line, in a unit no step's size has ("1,200 kcal", "250 g"), that the brief lacks
    in that unit's family (round 28, review #4)."""
    return [
        whole
        for whole, fam, tokens in unit_trace.found(line)
        if fam not in STEP_FAMILIES and not all(unit_trace.traced(t, fam, have) for t in tokens)
    ]


def kinds_of(ex, catalog):
    """The kinds whose line covers this exercise: one, or for an "other" lift either of two, since its
    declared gear doesn't say whether it carries a load (D159)."""
    kind = dose.kind_of(ex, catalog)
    if kind in ("hold", "cardio"):
        return {"holds" if kind == "hold" else "cardio"}
    if kind != "lift":
        return set()
    if str(ex.get("load") or "").strip():
        return {"lifts"}
    if ex.get("id") == "other":
        return {"lifts", "bodyweight"}
    body = ex["id"] in BODYWEIGHT_IDS or set(catalog[ex["id"]]["equipment"]) <= BODYWEIGHT_GEAR
    return {"bodyweight"} if body else {"lifts"}


def lines_of(raw):
    """The lines as the tab paints them, each led by its kind: one line, unlabeled, on a format-7 plan."""
    if isinstance(raw, dict):
        return [f"{LABELS[k]} {raw[k].strip()}" for k in KINDS if isinstance(raw.get(k), str) and raw[k].strip()]
    return [raw] if isinstance(raw, str) and raw.strip() else []


def _shape(raw):
    if not isinstance(raw, dict) or not raw:
        return [
            "progression must be an object with one line per kind of exercise the plan holds: "
            "lifts, bodyweight, holds, cardio"
        ]
    out = [f'progression: "{k}" is not a kind: use lifts, bodyweight, holds or cardio' for k in raw if k not in KINDS]
    for k in (k for k in KINDS if k in raw):
        line = raw[k]
        if not isinstance(line, str) or not line.strip() or "\n" in line or len(line) > MAX_LINE_CHARS:
            out.append(f"progression {LABELS[k]} must be one line of {MAX_LINE_CHARS} characters or fewer")
    return out


def _coverage(raw, covered):
    """Every exercise has its kind's line, and no line speaks for a kind the plan doesn't hold."""
    present = set().union(*(kinds for _, kinds in covered)) if covered else set()
    missing = {}
    for ex, kinds in covered:
        if kinds and not kinds & set(raw):
            missing.setdefault(min(kinds, key=KINDS.index), []).append(str(ex.get("name")))
    out = [
        f"progression has no {LABELS[k][:-1]} line: say what changes next time for {', '.join(dict.fromkeys(names))}"
        for k, names in sorted(missing.items(), key=lambda kv: KINDS.index(kv[0]))
    ]
    return out + [
        f"progression {LABELS[k]} this plan has no {NOUNS[k]}: leave that line out"
        for k in KINDS
        if k in raw and k not in present
    ]


def _tops(exs, prof, catalog):
    """The heaviest weight Your setup lists for the gear these exercises load, in pounds."""
    owned = prof.get("equipment") or {}
    out = set()
    for ex in exs:
        for g in catalog[ex["id"]]["equipment"] if isinstance(ex.get("id"), str) and ex["id"] in catalog else []:
            item = owned.get(g) or {}
            if profile.WEIGHTS_KEY in item:
                out.add(max(item[profile.WEIGHTS_KEY]))
            elif profile.RANGE_KEY in item:
                out.add(item[profile.RANGE_KEY][1])
    return out


def _weights(text):
    """[(end, value, scale)] of each weight the line states that is no step's size ("add 5 lb")."""
    out = []
    for m in re.finditer(rf"({NUM})\s*({WEIGHT_UNIT})\b", text, re.I):
        if not STEP_SIZE_BEFORE.search(text[: m.start()]):
            out.append((m.end(), float(m.group(1)), KG_PER_LB if m.group(2).lower().startswith("k") else 1))
    return out


def _rest_of_sentence(line, start):
    rest = line[start:]
    end = SENTENCE_END.search(rest)
    return rest[: end.start()] if end else rest


def _is_cap(line, end):
    """A weight followed by a step that adds no load: where the load stops ("at 50 lb, add a rep")."""
    rest = _rest_of_sentence(line, end)
    return bool(STEP.search(rest)) and not LOAD_STEP.search(rest)


def _top_at(line, tops, capped=False):
    """The end of the line's first mention of a top weight, by number or by word, or None. Under a doctor's cap only
    its number names it: "your heaviest dumbbell" is 50 lb, not the 20 lb cap (round 28, review #7)."""
    words = None if capped else CEILING_WORDS.search(line)
    ends = [words.end()] if words else []
    ends += [end for end, value, scale in _weights(line) if any(abs(value - t * scale) <= SLACK for t in tops)]
    return min(ends) if ends else None


def _past(line, at, capped=False):
    """A load step after the top in the same sentence (D190), and under a doctor's cap anywhere after it: "…up to 20
    lb. Once that is easy, add 5 lb." went past it in its next sentence (round 38, H1). A weight above the top is
    refused before this, anywhere in the line (round 25)."""
    return bool(LOAD_STEP.search(line[at:] if capped else _rest_of_sentence(line, at)))


def _capped(tops, cap):
    """A cap in Limits replaces the heaviest listed weight where it is lighter, and stands as the top where none
    is listed (round 25, review #4)."""
    if cap is None:
        return tops
    return {min(t, cap) for t in tops} if tops else {cap}


def _ceiling(kind, line, exs, prof, catalog, gym):
    """D190: at home a load step stops at the heaviest weight Your setup lists, and the line says what
    happens there; at a gym there is no ceiling unless Your setup lists one, so a cap fails there. A doctor's
    cap in Limits is that heaviest weight wherever it is lighter (round 25)."""
    # the lightest cap that holds any exercise this line covers: "no squats over 100 lb" holds the squat (review #6)
    cap = plan_gear.limit_cap_lb(prof, [n for ex in exs for n in plan_gear.exercise_names(ex, catalog)])
    tops = _capped(_tops(exs, prof, catalog), cap)
    label = LABELS[kind]
    # under a cap a move with no weight, or cardio, adds none (round 33, H2: "increase the weight by 5 lb" for
    # pull-ups, "then wear a loaded backpack" for push-ups)
    if cap is not None and kind in ("bodyweight", "cardio") and LOAD_STEP.search(line):
        what = "a bodyweight move" if kind == "bodyweight" else "cardio"
        return [f"progression {label} under the limit in Your setup, {what} adds no load"]
    where = (
        "the limit in Your setup"
        if cap is not None and cap in tops and cap <= min(_tops(exs, prof, catalog) or {cap})
        else "the heaviest weight Your setup lists"
    )
    if not tops:
        capped = CEILING_WORDS.search(line) or any(_is_cap(line, end) for end, _, _ in _weights(line))
        return (
            [f"progression {label} Your setup lists no heaviest weight for this: give the step, with no cap"]
            if gym and capped
            else []
        )
    heaviest = ", ".join(f"{t:g} lb" for t in sorted(tops))
    capped = cap is not None and cap in tops
    at = _top_at(line, tops, capped)
    # a weight over the top anywhere in the line is past it: "at 50 lb, add a rep" under a 20 lb cap (round 25)
    if any(value > max(tops) * scale + SLACK for _, value, scale in _weights(line)):
        return [f"progression {label} the step goes past {where} ({heaviest})"]
    if at is None:
        # under a cap every load step names it as its top, at a gym too (round 28, review #7)
        if (gym and not capped) or not LOAD_STEP.search(line):
            return []
        return [f"progression {label} say what happens at {where} ({heaviest})"]
    if _past(line, at, capped):
        return [f"progression {label} the step goes past {where} ({heaviest})"]
    return []


def check(plan, prof, catalog):
    """Reasons the progression lines fail (D190): present for every kind, sized, fit to the setup.
    Never which step: a number here is a dose, the agent's (Q4)."""
    raw = plan.get("progression")
    exs = list(exercises(plan))
    if not exs and not raw:
        return []
    out = _shape(raw)
    if out:
        return out
    covered = [(ex, kinds_of(ex, catalog)) for ex in exs]
    out = _coverage(raw, covered)
    gym = ((prof.get("where") or {}).get("kind")) == "gym"
    for kind in (k for k in KINDS if k in raw):
        line = raw[kind]
        if not STEP.search(line):
            out.append(
                f"progression {LABELS[kind]} name the step and its size: a number with its unit, "
                "or the next dumbbell, plate or pin"
            )
        mine = [ex for ex, kinds in covered if kinds == {kind}]
        out += _ceiling(kind, line, mine, prof, catalog, gym)
    return out
