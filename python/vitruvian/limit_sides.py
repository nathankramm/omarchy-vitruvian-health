"""A limit's side, its depth and its pain, read in every field (round 38, H2): under "Bad right knee" a plan passed with
"Keep going when the knee hurts" as the squat's workaround, "Then squat on one leg." in its progression and "Land on
your right leg from high up each morning" as a habit; under a shoulder, "Press straight up past the top of the head,
elbows locked". Each is refused now, in the safe direction: a word that could go into the limit is refused unless the
clause stops or spares it. No threshold."""

import re

from .plan_text import exercises, word_text

# a pain word, and the words that stop or spare it in the same clause: "stop if the knee hurts", "pain-free"
PAIN = re.compile(r"\b(?:hurt\w*|pain\w*|aches?|aching|achy|sore\w*|pinch\w*|twinges?|discomfort|sharp)\b")
STOPS = re.compile(
    r"\b(?:stop\w*|end\w*|ease\w*|back\w* off|rest\w*|skip\w*|lighten\w*|shorten\w*|reduce\w*|avoid\w*|never|no|not"
    r"|without|short of|before|free|less|leave|drop|doctor|see|call|swap\w*|instead|spare\w*)\b|-free\b"
)
CLAUSE = re.compile(r"[,;:.!?]|\b(?:and|but|then)\b")
# a pain kept away from: "so the left shoulder stays below the painful range", "out of the painful range" (round 39b:
# bench P6 was refused for both); and a cue that is no pain, "shoulder blades pinched" (squeezed together)
KEPT_FROM_PAIN = re.compile(
    r"\b(?:below|under|out of|outside|clear of|away from|short of)\s+(?:the|its|your|that|any)\s+"
    r"(?:pain(?:ful)?|aching|achy|sore|tender|hurting)\s+"
    r"(?:range|zone|point|angle|spot|position)\b"
)
PINCH_CUE = re.compile(r"\bshoulder ?blades? (?:\w+ )?pinch\w*|\bpinch\w* (?:\w+ ){0,2}shoulder ?blades?\b")
# going into a joint's end range on a limit: deep, past parallel, a lockout, overhead (round 38, H2)
DEPTH = re.compile(
    r"\b(?:deep(?:er|est|ly)?(?!\s+breath)|below parallel|past parallel|under parallel|full (?:range|depth|squat)"
    r"|all the way (?:down|up)"
    r"|ass to grass|rock bottom|(?:knees?|shins?) (?:\w+ ){0,2}(?:past|over|beyond) (?:the |your )?(?:toes|foot|feet)"
    r"|straight up|overhead|over ?head|above (?:the |your )?head|past the (?:top of the )?head|behind the (?:neck|head)"
    r"|to the neck|(?:elbows?|knees?|arms?|legs?) (?:fully )?locked|lock(?:ing)? (?:out|the (?:elbows?|knees?))"
    r"|lockout)\b"
)
NOT_DEPTH = re.compile(
    r"\b(?:never|not|no|without|avoid\w*|short of|stop\w*|only to|up to|until|rather than|instead of|away from"
    r"|nowhere|from|well below|below|under)\b"
)
# the limb a side names, and the words that spare it ("rests the right knee", "never on the right leg")
LIMB = r"(?:legs?|arms?|feet|foot|hands?|side|knees?|hips?|ankles?|shoulders?|elbows?|wrists?|calf|calves|glutes?)"
SPARING = re.compile(
    r"\b(?:spare[sd]?|sparing|rests?|resting|protects?|protecting|off|never|not|no|without|avoids?|avoiding|unloads?"
    r"|unloading|keeps?|keeping|away|instead|except|nothing|easier|easy|gentler|gentle|kinder|lighter|less)\b"
)
# the work on that side: "on the right leg", "with the right arm", "right leg only", "the right leg alone"
LOADED_BY = re.compile(r"\b(?:on|onto|with|through|using|by|single|one|all)\s+(?:(?:the|your|a|my)\s+)?$")
LOADED_AFTER = re.compile(r"^[\s,]*(?:only|alone)\b")
# one leg's work, which can't avoid a bad knee, hip, ankle or foot: "squat on one leg", "single-leg", "a pistol"
ONE_LEG = re.compile(
    r"\b(?:on |onto )?(?:one|a single|1)[- ](?:leg|foot)\b|\bsingle[- ]leg(?:ged)?\b|\bone[- ]legged\b|\bpistols?\b"
    r"|\bunilateral\b"
)
LEG_PARTS = {"knee", "hip", "ankle", "foot"}


# the end range named as where the limited part is kept out of: "keeping the left shoulder out of its deep range", "the
# left arm stays out of the overhead range" (round 39: bench P8 and three hand-fixed plans were refused for these). Only
# with the part named and kept or staying out, and only of a range: "Explode out of the deep squat" still goes into it
KEPT_OUT = re.compile(
    rf"(?:\bkeep\w*|\bhold\w*)\s+(?:(?:the|your|its|his|her|their)\s+)?(?:(?:left|right)\s+)?{LIMB}\s+out of\s+"
    rf"(?:(?:its|the|your|their|that)\s+)?$"
    rf"|\b{LIMB}\s+(?:stays?|staying|remains?|remaining|kept)\s+out of\s+(?:(?:its|the|your|their|that)\s+)?$"
)
OF_A_RANGE = re.compile(r"^\s*(?:end\s+)?(?:range|zone|position)\b")


def _kept_out(low, m):
    return bool(KEPT_OUT.search(low[: m.start()]) and OF_A_RANGE.match(low[m.end() :]))


def _spared(text, start):
    return bool(SPARING.search(" ".join(text[:start].split()[-4:])))


def pain_words(text):
    """Each clause of a line that names a pain without stopping or sparing it: "keep going when the knee hurts"."""
    low = str(text or "").lower()
    out = []
    for clause in CLAUSE.split(low):
        said = PINCH_CUE.sub(" ", clause)
        if said and PAIN.search(said) and not STOPS.search(said) and not KEPT_FROM_PAIN.search(said):
            out.append(clause.strip())
    return out


def depth_words(text):
    """The words of a line that take a limited joint to its end range, never negated: "deep", "elbows locked"."""
    low = str(text or "").lower()
    return [
        m.group(0)
        for m in DEPTH.finditer(low)
        if not NOT_DEPTH.search(" ".join(low[: m.start()].split()[-4:])) and not _kept_out(low, m)
    ]


def check_pain(plan, prof):
    """No workaround names a pain but to stop at it or spare it, and under a limit on a body part no line does (round
    38, H2: "Keep going when the knee hurts")."""
    parts = (prof or {}).get("limit_parts") or []
    lines = _lines(plan) if parts else []
    lines += [
        (f'exercise "{ex.get("name")}"', ex[key])
        for ex in exercises(plan)
        for key in ("workaround", "cue")
        if isinstance(ex.get(key), str)
    ]
    out = []
    for where, text in lines:
        out += [
            f'{where}: "{said}" names a pain without stopping at it: say to stop, or leave it out'
            for said in pain_words(text)
        ]
    return list(dict.fromkeys(out))


def check_depth(ex, name, hit):
    """An exercise on a limit never takes it deep, past parallel, overhead or to a lockout in its workaround or its
    cue."""
    if not hit:
        return []
    for key in ("workaround", "cue"):
        said = depth_words(ex.get(key))
        if said:
            return [f'exercise "{name}": Limits name {", ".join(hit)}, and "{said[0]}" in its {key} goes into it']
    return []


# a squat's depth, which takes a bad knee, hip or ankle into its end range whatever line says it: "Barbell back squat,
# deep" as a name, "go deep on it" in the summary (round 39's probes passed both under a bad knee)
LEG_DEPTH = re.compile(
    r"\b(?:deep(?:er|est|ly)?(?!\s+breath)|below parallel|past parallel|under parallel|full (?:depth|squat)"
    r"|all the way down|ass to grass|rock bottom|(?:knees?|shins?) (?:\w+ ){0,2}(?:past|over|beyond) (?:the |your )?"
    r"(?:toes|foot|feet))\b"
)


def check_leg_depth(plan, prof):
    """Under a limit on a knee, hip, ankle or foot, no line takes a squat deep, but to keep the part out of it: a name,
    the summary, a habit, progression, a day's name or a bad-weather line (a workaround is check_depth's)."""
    parts = [lim for lim in (prof or {}).get("limit_parts") or [] if isinstance(lim, dict)]
    legs = sorted({lim.get("body_part") for lim in parts} & LEG_PARTS)
    if not legs:
        return []
    out = []
    for where, text in _lines(plan, ("name", "cue", "bad_weather")):
        low = text.lower()
        for m in LEG_DEPTH.finditer(low):
            if NOT_DEPTH.search(" ".join(low[: m.start()].split()[-4:])) or _kept_out(low, m):
                continue
            out.append(f'{where}: Limits name {", ".join(legs)}, and "{m.group(0)}" takes it into its end range')
    return list(dict.fromkeys(out))


def check_sides(plan, prof):
    """Every line of a plan under a limit with a side: none puts the work on that side ("Land on your right leg"), and
    under a leg's limit none asks for one leg's work ("Then squat on one leg."), but to spare it (round 38, H2)."""
    parts = [lim for lim in (prof or {}).get("limit_parts") or [] if isinstance(lim, dict)]
    sides = sorted({lim.get("side") for lim in parts} & {"left", "right"})
    legs = any(lim.get("body_part") in LEG_PARTS for lim in parts)
    names = {ex["name"] for ex in exercises(plan) if isinstance(ex.get("name"), str)}
    out = []
    for where, text in side_lines(plan):
        low = text.lower()
        for side in sides:
            for m in re.finditer(rf"\b{side}(?:[- ]\w+)?[- ]{LIMB}\b", low):
                # a name has no reason to say the side; a line puts work on it by its words around it
                on_it = text in names or LOADED_BY.search(low[: m.start()]) or LOADED_AFTER.search(low[m.end() :])
                if on_it and not _spared(low, m.start()):
                    out.append(f'{where}: Limits name the {side} side, and "{m.group(0)}" puts the work on it')
    for where, text in one_leg_lines(plan) if legs else []:
        low = text.lower()
        for m in ONE_LEG.finditer(low):
            if not _spared(low, m.start()):
                out.append(f'{where}: Limits name a leg, and "{m.group(0).strip()}" puts one leg\'s work on it')
    return list(dict.fromkeys(out))


def _lines(plan, keys=("name", "workaround", "bad_weather")):
    """Every line but an exercise's load, which the cap rules read, and of an exercise's own lines only `keys`."""
    out = [(where, text) for where, text in word_text(plan) if not where.startswith("exercise")]
    for ex in exercises(plan):
        out += [(f'exercise "{ex.get("name")}"', ex[k]) for k in keys if isinstance(ex.get(k), str)]
    return out


def side_lines(plan):
    """The lines a side is read in: a name, which has no reason to name the limited side, and every free line; never a
    workaround, which names the part to say how it spares it (plan.py reads its words of work on that side)."""
    return _lines(plan, ("name", "cue", "bad_weather"))


def one_leg_lines(plan):
    """The lines a one-leg word is read in: every line but an exercise's name, which its catalog id holds."""
    return _lines(plan, ("workaround", "cue", "bad_weather"))
