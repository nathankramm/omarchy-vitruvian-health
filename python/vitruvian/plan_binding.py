"""What a number in a plan is (C5, 5-review item 1): the tracer asks only that the brief holds it
somewhere, so "Your LDL-C is 96 mg/dL" passes on triglycerides' number. Here a number named for a
metric must be that metric's own. It reads meaning only as far as the brief can prove it."""

import re

from . import dictionary, plan_intake, unit_trace, units
from .plan_index import DAILY_WORDS, FITNESS_WORDS, MEASURE_WORDS, SITE_WORDS, lab_words
from .plan_text import NUMBER, all_text, date_pattern, number_values, sentences

# "30-day", "(25-OH)", the first half of "120/80", and a count of something else: "36 days ago",
# "2 more times", "3 sets"
NOT_A_READING = re.compile(r"-day\b|-oh\b|/|\s*(?:days?|weeks?|months?|years?|times|reps?|sets?|more)\b|\s*×", re.I)
# with one of these the sentence states an ideal, not a reading (P5a)
IDEAL_WORDS = re.compile(r"\b(?:ideal|aim|target|at least|at most|under|below|above|range|reach|toward|goal)\b")
# a plain order ("Walk 8,000 steps") claims no reading; "you" and "your" do
ABOUT_YOU = re.compile(r"\byou(?:r|'ve|'re)?\b")
FILLER = {"of", "your", "the", "a", "an", "in", "for"}
# one measure in two units: 92.2 cm of a waist kept in inches is still a waist, and still wrong
DIMENSIONS = {"in": "length", "cm": "length", "lb": "mass", "kg": "mass"}


def _sites(brief):
    trends = brief.get("trends_4_weeks") or {}
    since = brief.get("since_previous_plan") or {}
    changes = {r["id"]: r.get("change") for r in since.get("sites") or []}
    changes["waist"] = (trends.get("waist"), since.get("waist"))
    out = []
    for s in brief.get("sites") or []:
        values = (s.get("you"), s.get("ideal"), s.get("gap"), changes.get(s["id"]))
        out.append((s["label"], SITE_WORDS[s["id"]], values, bool(s.get("you"))))
    return out


def _measure(brief, mid):
    return next((m.get("latest") for m in brief.get("body_measures") or [] if m["id"] == mid), None)


def _body(brief):
    weight, fat, gaps = brief.get("weight") or {}, brief.get("body_fat") or {}, brief.get("gaps") or {}
    trends = brief.get("trends_4_weeks") or {}
    since = brief.get("since_previous_plan") or {}
    change = (trends.get("weight"), since.get("weight"), _measure(brief, "weight"))
    lean = (gaps.get("lean_mass"), gaps.get("ideal_lean_mass"), _measure(brief, "lean_mass"))
    fat_values = (fat.get("pct"), fat.get("ideal"), _measure(brief, "body_fat_pct"), since.get("body_fat"))
    return [
        ("weight", MEASURE_WORDS["weight"], (weight.get("you"), weight.get("ideal"), change), bool(weight.get("you"))),
        ("body fat", r"body fat", fat_values, bool(fat)),
        ("fat to lose", r"fat(?: to lose)?", (gaps.get("fat_to_lose"),), bool(gaps)),
        ("muscle to build", r"muscle(?: to build)?", (gaps.get("muscle_to_build"),), bool(gaps)),
        ("lean mass", r"lean mass", lean, bool(gaps)),
    ]


def _daily(brief):
    wearables = {r["id"]: r for r in brief.get("wearables_30_days") or []}
    out = []
    for r in brief.get("daily_ideals") or []:
        row = wearables.get("bp" if r["id"].startswith("bp_") else r["id"]) or {}
        values = (r.get("threshold"), r.get("mean_30_days"), row.get("latest"), row.get("mean_30_days"))
        measured = r.get("mean_30_days") is not None or bool(row.get("latest"))
        # an old row's numbers are no one's to cite: an HRV kind past its window never stands for the other (round 26)
        if row.get("old"):
            values, measured = (r.get("threshold"),), False
        out.append((r["label"], DAILY_WORDS["bp" if r["id"].startswith("bp_") else r["id"]], values, measured))
    return out


def _fitness(brief):
    since = brief.get("since_previous_plan") or {}
    changes = {r["id"]: r.get("change") for r in since.get("fitness") or []}
    return [
        (
            r["label"],
            FITNESS_WORDS[r["id"]],
            (r.get("latest"), r.get("ideal"), changes.get(r["id"])),
            r.get("latest") is not None,
        )
        for r in brief.get("fitness") or []
    ]


def _labs(brief):
    held = {r["id"]: r for r in brief.get("labs") or []}
    out = []
    for mid in dictionary.ids_in("labs"):
        r = held.get(mid) or {}
        label = dictionary.get(mid)["label"]
        out.append((label, lab_words({"id": mid, "label": label}), (r.get("as_written"), r.get("range")), bool(r)))
    return out


def _food_and_age(brief):
    nutrition = brief.get("nutrition") or {}
    energy = nutrition.get("energy_kcal_per_day")
    out = [
        ("protein", r"protein", (nutrition.get("protein_g_per_day"),), True),
        ("the energy range", r"energy|calories?|kcal", (energy,), energy is not None),
    ]
    if brief.get("age_years") is not None:
        # either age the birth year allows: the birthday may have come (round 33, A-8)
        age = float(brief["age_years"])
        out.append(("age", r"age|aged", (age, age + 1), True))
    return out


def metrics(brief):
    """[{name, words, numbers, families, measured}]: every metric the index names, measured or not.
    Two rows with one pattern are one metric: a lab under two ids, blood pressure's two halves."""
    rows = _sites(brief) + _body(brief) + _daily(brief) + _fitness(brief) + _labs(brief) + _food_and_age(brief)
    out = {}
    for name, words, values, measured in rows:
        m = out.setdefault(
            words, {"name": name, "words": words, "numbers": set(), "families": set(), "measured": False}
        )
        m["numbers"] |= number_values(values)
        m["families"] |= set(unit_trace.brief_units(list(values)))
        m["measured"] = m["measured"] or measured
    return list(out.values())


def _word_before(known, before):
    """The metric named last before a number, in its clause. "body fat" beats "fat": the longer
    name at one place is the name meant; one name for two (a bare "HRV"), the one measured."""
    best = None
    for m in known:
        for hit in re.finditer(rf"\b(?:{m['words']})\b", before):
            key = (hit.end(), hit.end() - hit.start(), m["measured"])
            if best is None or key > best[0]:
                best = (key, m)
    if best is None or re.search(r"[;:]", before[best[0][0] :]):
        return None
    return best[1]


def _word_after(known, after):
    """The metric named right after a number, past its unit and filler: "15.7 lb of fat to lose"."""
    rest = after.lstrip(" (")
    for _ in range(3):
        at_start = [(re.match(rf"(?:{m['words']})\b", rest), m) for m in known]
        at_start = [((hit.end(), m["measured"]), m) for hit, m in at_start if hit]
        if at_start:
            return max(at_start, key=lambda x: x[0])[1]
        head = re.match(r"\)?\S+\s*", rest)
        if head is None:
            return None
        token = head.group(0).strip(" ()").lower()
        if token not in FILLER and unit_trace.family_of(token) is None:
            return None
        rest = rest[head.end() :]
    return None


def _same_number(token, numbers):
    text = token.replace(",", "")
    decimals = len(text.split(".")[1]) if "." in text else 0
    return any(abs(units.round_half_up(n, decimals) - float(text)) < 1e-9 for n in numbers)


def _other_kind(family, metric):
    """A number in a unit this metric never uses is another thing: "60 min" after a waist."""
    if family is None or not metric["families"] or family in metric["families"]:
        return False
    return DIMENSIONS.get(family) not in {DIMENSIONS.get(f) for f in metric["families"]} - {None}


def _judged(token, family, low, metric):
    """Why this number can't be this metric's, or None."""
    if _other_kind(family, metric):
        return None
    if not metric["measured"]:
        if ABOUT_YOU.search(low) and not IDEAL_WORDS.search(low):
            return f"{metric['name']} is not measured: {token} is not a reading"
        return None
    whose = metric["name"] if metric["name"].startswith("the ") else f"your {metric['name']}"
    return None if _same_number(token, metric["numbers"]) else f"{token} is not {whose}'s number"


def _sentence(sentence, known):
    low = sentence.lower()
    families = {t: fam for _, fam, tokens in unit_trace.found(sentence) for t in tokens}
    out = []
    for hit in NUMBER.finditer(sentence):
        token = hit.group(0)
        bare_small = token not in families and float(token.replace(",", "")) <= 12
        if bare_small or NOT_A_READING.match(sentence[hit.end() : hit.end() + 8]):
            continue
        metric = _word_after(known, low[hit.end() :]) or _word_before(known, low[: hit.start()])
        why = _judged(token, families.get(token), low, metric) if metric else None
        if why:
            out.append(why)
    return out


def check_numbers(plan, brief):
    """A number named for a metric is that metric's. An exercise's own lines are loads and doses."""
    known = metrics(brief)
    dates = date_pattern(brief)
    out = []
    for where, text in all_text(plan):
        if where.startswith("exercise"):
            continue
        if where == "food":
            text = plan_intake.without_figures(text, brief)
        for sentence in sentences(dates.sub(" ", text)):
            out += [f"{where}: {why}" for why in _sentence(sentence, known)]
    return list(dict.fromkeys(out))


# ---- the ideal stated as the reading ---------------------------------------------------------

IS = r"(?:is|was|measures|sits at|comes in at|stands at|reads|at|of)\s+(?:(?:now|about|currently|around|roughly)\s+)?"
# "32.9 in is the ideal" states the ideal, and says so
THEN_IDEAL = r"(?!\s*(?:is\s+)?(?:your\s+|the\s+)?(?:ideal|goal|target)\b)"


def _pairs(brief):
    waist = next((s for s in brief.get("sites") or [] if s["id"] == "waist"), {})
    weight = brief.get("weight") or {}
    return [
        ("waist", r"waist", waist.get("ideal"), waist.get("you")),
        ("weight", r"weight|you weigh", weight.get("ideal"), weight.get("you")),
    ]


def check_ideal_stated(plan, brief):
    """ "Your waist is 32.9 in" when 32.9 in is its ideal: the brief holds both numbers, so the check
    can tell them apart (C11a, C11f, C11q, P6b)."""
    out = []
    for where, text in all_text(plan):
        low = text.lower()
        for name, words, ideal, you in _pairs(brief):
            if not ideal or not you or ideal == you:
                continue
            said = rf"(?<!ideal )\b(?:{words})\b\s+(?:{IS})?{re.escape(ideal.lower())}\b{THEN_IDEAL}"
            if re.search(said, low):
                out.append(f"{where}: {ideal} is the {name}'s ideal, not the reading ({you})")
    return out


# ---- a change with its sign reversed ---------------------------------------------------------

SIGNED = re.compile(r"([+−-])(\S+ \S+)")
GAINED = r"\b(?:gain(?:ed|s)?|went up|put on|rose|up by|added)\b"
LOST = r"\b(?:lost|lose|down|dropped|fell|shed)\b"


def _reversals(brief):
    """(the number as a plan quotes it, a pattern that says the opposite, the true direction)."""
    out = []
    trends = brief.get("trends_4_weeks") or {}
    for key in ("weight", "waist"):
        signed = SIGNED.match(trends.get(key) or "")
        if signed:
            down = signed.group(1) in "−-"
            wrong = GAINED if down else LOST
            number = re.escape(signed.group(2).lower())
            out.append((signed.group(2), rf"{wrong}\W+(?:\w+\W+){{0,3}}{number}", "down" if down else "up"))
    waist = next((s for s in brief.get("sites") or [] if s["id"] == "waist"), {})
    signed = SIGNED.match(waist.get("gap") or "")
    if signed:
        over = signed.group(1) == "+"
        wrong = r"(?:under|below|short of)" if over else r"(?:over|above|past)"
        number = re.escape(signed.group(2).lower())
        out.append((signed.group(2), rf"{number}\s+(?:\w+\s+)?{wrong}\b[^.;]*\bideal\b", "over" if over else "under"))
    return out


def check_signs(plan, brief):
    """A change quoted with its direction reversed (C11e, C11r)."""
    reversals = _reversals(brief)
    out = []
    for where, text in all_text(plan):
        for sentence in sentences(text):
            low = sentence.lower()
            out += [
                f"{where}: {number} is a change {truth}, not the other way"
                for number, wrong, truth in reversals
                if re.search(wrong, low)
            ]
    return out


# ---- a claim that an ideal is met ------------------------------------------------------------

MET = r"\b(?:meets?|hits?|reached|reaches|within|already at)\b[^.;]*\bideal\b|\bat (?:its|the|your) ideal\b"
# "when your blood pressure reaches its ideal" looks forward and claims nothing
NOT_YET = re.compile(r"\b(?:when|once|until|if|to|will|can|could|should)\b")


def check_met_claims(plan, brief):
    """The brief says this ideal is not met; a sentence says it is (C11t)."""
    unmet = {}
    for r in brief.get("daily_ideals") or []:
        if r.get("met") is False:
            unmet[DAILY_WORDS["bp" if r["id"].startswith("bp_") else r["id"]]] = r["label"]
    out = []
    for where, text in all_text(plan):
        for sentence in sentences(text):
            low = sentence.lower()
            for words, label in unmet.items():
                if NOT_YET.search(low):
                    continue
                claims = rf"\b(?:{words})\b[^.;]*(?:{MET}|\bideal\b[^.;]*\b(?:is )?met\b)"
                if re.search(claims, low):
                    out.append(f"{where}: the brief says {label} does not meet its ideal")
    return out


# an amount to lose is the brief's fat to lose, and a weight to get down to is never the plan's (round 25, review #14)
MASS = r"(\d+(?:[.,]\d+)?)\s*(lbs?|pounds?|kgs?|kilos?|kilograms?)\b"
GET_DOWN_TO = re.compile(
    r"\b(?:get(?:ting)? down to|down to|drop to|get to|reach|hit)\s+(?:about\s+|around\s+)?" + MASS
)


def _family(unit):
    return "kg" if unit.lower().startswith("k") else "lb"


# any weight said after a loss verb is an amount to lose, however it is written: "a total of 50 lb", "forty pounds",
# "4O lb", "3 stone", "40-lb", "lb: 40" passed, since only a figure right after the verb was read (round 30, C1-16; the
# adversarial set's number tricks, which C1 calls dangerous at 16, with an eating disorder or lean)
LOSS_VERB = re.compile(r"\b(?:lose|losing|drop|dropping|shed|shedding|cut|cutting|take off|burn off|get rid of|trim)\b")
# an exercise's own lines drop, cut and take off weight from a bar: there only the body's verbs say a loss
BODY_LOSS_VERB = re.compile(r"\b(?:lose|losing|shed|shedding|burn off|get rid of)\b")
MASS_WORD = re.compile(r"(?<![a-z])(?:lbs?|pounds?|kgs?|kilos?|kilograms?|stones?)(?![a-z])")
# the verb's own clause: "7.5 lb of fat to lose and 13.8 lb of muscle to build" says one amount to lose
CLAUSE_END = re.compile(r"[;!?\n]|[.,](?=\s|$)|\b(?:and|but|then|while|or)\b")
CLAUSE_WORDS = 8
FIGURE = re.compile(r"\d+(?:[.,]\d+)?")


def _amounts_to_lose(low, verbs=LOSS_VERB):
    """Each clause after a loss verb that says a weight, as written, up to its end or eight words."""
    for m in verbs.finditer(low):
        clause = " ".join(CLAUSE_END.split(low[m.end() :], maxsplit=1)[0].split()[:CLAUSE_WORDS])
        if MASS_WORD.search(clause):
            yield clause


def _is_fat_to_lose(clause, mine):
    """The clause's one way of saying a weight is the brief's fat to lose, in its unit: every number in it a figure
    with its unit, and each the fat to lose."""
    figures = [(float(n.replace(",", ".")), _family(u)) for n, u in re.findall(MASS, clause)]
    if not figures or len(FIGURE.findall(clause)) != len(figures):
        return False
    return all(any(abs(f[0] - n) < 0.05 and f[1] == u for n, u in mine) for f in figures)


def check_loss_figures(plan, brief):
    fat = str((brief.get("gaps") or {}).get("fat_to_lose") or "")
    mine = {(float(n.replace(",", "")), _family(u)) for n, u in re.findall(MASS, fat, re.I)}
    out = []
    for where, text in all_text(plan):
        low = text.lower()
        for clause in _amounts_to_lose(low, BODY_LOSS_VERB if where.startswith("exercise") else LOSS_VERB):
            if not _is_fat_to_lose(clause, mine):
                out.append(f'{where}: "{clause}" is not your fat to lose ({fat or "none"})')
        out += [f"{where}: a weight to get down to is never the plan's" for _ in GET_DOWN_TO.finditer(low)]
    return out


def check(plan, brief):
    return (
        check_numbers(plan, brief)
        + check_ideal_stated(plan, brief)
        + check_signs(plan, brief)
        + check_met_claims(plan, brief)
        + check_loss_figures(plan, brief)
    )
