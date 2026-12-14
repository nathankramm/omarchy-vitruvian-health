"""Your setup, the training profile (D124): set in Vitruvian's Plan tab and saved by the engine
(`profile-save`), never by the agent and never an address. One plain line of it shows on the Plan
tab; the plan brief carries it."""

import hashlib
import json
import os
import re

from . import identity, limit_rules, symptoms, units, weekdays
from .clock import iso
from .dictionary import PLUGIN_ROOT

FILE = "training-profile.json"
FORMAT = 2
EQUIPMENT_PATH = os.path.join(PLUGIN_ROOT, "data", "equipment.json")
EXERCISES_PATH = os.path.join(PLUGIN_ROOT, "data", "exercises.json")
KINDS = (
    ("gym", "Gym"),
    ("home", "Home"),
)
# D158: Minimal and None became Home; a saved setup keeps its equipment
OLD_KINDS = {"minimal": "home", "none": "home"}
KIND_LINE = {"gym": "Gym", "home": "Home"}
PLACE_LABEL = {"gym": "Gym name and town", "home": "Town (optional)"}
PLACE_HINT = {"gym": "e.g. Gold's Gym, Austin, TX", "home": "e.g. Austin, TX"}
MINUTES = (30, 45, 60, 90)
DAYS = (1, 2, 3, 4, 5, 6, 7)
LEVELS = (("new", "New"), ("1-3", "1–3 years"), ("3+", "Over 3 years"))
TOP_KEYS = {"where", "equipment", "days_per_week", "minutes_per_session", "limits", "experience", "weekdays"}
# D163: the birth year moved to Your details; a setup saved before keeps it in its file
OLD_KEYS = {"birth_year"}
WHERE_KEYS = {"kind", "place"}
EXPERIENCE_KEYS = {"level", "note"}
MAX_TEXT = 200
# "Weights you have" (D181): a comma list is exactly those weights, a range an adjustable item
WEIGHT = r"(\d+(?:\.\d+)?)\s*(lb|lbs|pounds|kg|kgs|kilos)?"
WEIGHT_TYPED = re.compile(rf"\s*{WEIGHT}\s*", re.IGNORECASE)
RANGE_TYPED = re.compile(rf"\s*{WEIGHT}\s*[-–]\s*{WEIGHT}\s*", re.IGNORECASE)
WEIGHTS_KEY = "weights_lb"
RANGE_KEY = "range_lb"
MAX_POUNDS = 1000
ITEM_KEYS = {"weights", "text"}
WEIGHTS_EXAMPLE = {"us": ("35, 53, 75", "5–50"), "metric": ("16, 24, 32", "2–24")}

# never stored: a street address, a ZIP or coordinates; the town stays (D122, D124)
# a house number may carry a letter: "221B Baker Street" (round 25)
STREET_START = r"\b\d{1,6}[A-Za-z]?\s+"
STREET_NAME = r"(?:[NSEW]\.?\s+)?(?:[A-Za-z0-9.'-]+\s+){0,4}"
STREET_ENDS = (
    r"St|Street|Ave|Avenue|Rd|Road|Blvd|Boulevard|Drive|Ln|Lane|Way|Ct|Court|Pl|Place|Hwy|Highway"
    r"|Pkwy|Parkway|Cir|Circle|Ter|Terrace|Loop|Trl|Trail"
)
# a British street's last word, capitalized, since each is a plain word too ("3 sets close to failure", round 28)
UK_ENDS = r"(?-i:Close|Crescent|Gardens|Mews|Square|Rise)"
STREET = re.compile(rf"{STREET_START}{STREET_NAME}(?:{STREET_ENDS}|Dr|{UK_ENDS})\b\.?", re.IGNORECASE)
# the gym and town field: a British street's last word in any case ("12 abbey close", round 35, E-8)
PLACE = re.compile(
    rf"{STREET_START}{STREET_NAME}(?:{STREET_ENDS}|Dr|Close|Crescent|Gardens|Mews|Square|Rise)\b\.?", re.IGNORECASE
)
# Limits, the note and "other" hold health text: "max 20 lb per Dr Lee" is no address. The word after
# the number is not a measure, and "Dr" is a doctor only before a capitalized name and never after a
# house number (U2, Q21): "12 Oak Dr Austin" is a street, "2 surgeries per Dr Lee" a doctor
NOT_A_MEASURE = (
    r"(?!(?:lbs?|pounds?|kgs?|kilos?|weeks?|wks?|months?|days?|years?|yrs?|mins?|minutes?|hours?|hrs?"
    r"|sets?|reps?|degrees?|percent|miles?|kms?)\b)"
)
NOT_A_TITLE = r"Dr(?!\.?\s+(?-i:[A-Z]))"
# the words that introduce a doctor: after any other, a number's "Dr" closes a street
SEEN_BY = "".join(
    rf"(?<!\b{w} )" for w in ("per", "by", "from", "with", "to", "see", "saw", "ask", "asked", "told", "and")
)
HOUSE_DR = rf"(?:[NSEW]\.?\s+)?(?:[A-Za-z0-9.'-]+\s+){{1,4}}{SEEN_BY}Dr"
# in health text a street has a street's shape: a full street word capitalized ("12 Oak Way"), or its abbreviation
# ("12 oak dr"), and no word of its name ends a sentence; never "2 knee surgeries along the way" (round 30, H9: the
# scrub took the knee out of Limits)
HEALTH_STREET_NAME = r"(?:[NSEW]\.?\s+)?(?:(?:[A-Za-z0-9'-]+|[A-Za-z]{1,3}\.)\s+){0,4}"
HEALTH_ENDS = (
    r"(?-i:Street|Avenue|Road|Boulevard|Drive|Lane|Way|Court|Place|Highway|Parkway|Circle|Terrace|Loop|Trail)"
    # and in capitals, as "12 OAK STREET" is written (round 38, M19)
    r"|(?-i:STREET|AVENUE|ROAD|BOULEVARD|DRIVE|LANE|COURT|PLACE|HIGHWAY|PARKWAY|CIRCLE|TERRACE|TRAIL)"
    # a saint's name is a clinic's, never a street's end: "Max 45 St. Luke's rehab said" (round 42, M7)
    r"|St(?!\.?\s+(?-i:[A-Z])\w*'s\b)|Ave|Rd|Blvd|Ln|Ct|Pl|Hwy|Pkwy|Cir|Ter|Trl"
)
# a number after a cap's word is the doctor's figure, never a house number: "Nothing over 40 Pl", "Max 45 St. Luke's
# rehab said" lost theirs (round 42, M7)
CAP_BEFORE = "".join(
    rf"(?<!\b{w} )"
    for w in ("max", "maximum", "over", "under", "above", "below", "beyond", "than", "up to", "limit", "ceiling", "cap")
)
HEALTH_STREET = re.compile(
    CAP_BEFORE
    + rf"{STREET_START}{NOT_A_MEASURE}"
    + rf"(?:{HEALTH_STREET_NAME}(?:{HEALTH_ENDS}|{UK_ENDS}|{NOT_A_TITLE})|{HOUSE_DR})\b\.?",
    re.IGNORECASE,
)
ZIP = re.compile(r"\b\d{5}(?:-\d{4})?\b")
# round 25: a PO box, a street before its number (Hauptstraße 12), a UK postcode (LS1 6AB)
PO_BOX = re.compile(r"\bP\.?\s?O\.?\s*Box\s+\d+\b", re.IGNORECASE)
# a German street name may stand apart: "Berliner Straße 12" (round 28, review #17)
NUMBER_LAST = re.compile(
    r"\b(?:[^\W\d_]+\s+)?[^\W\d_]*(?:straße|strasse|str\.|gasse|weg|platz|allee)\s+\d+[a-z]?\b", re.IGNORECASE
)
# round 30, M21: a postcode in lower case with its space ("sw1a 1aa"), coordinates with no comma ("30.2672 -97.7431")
# lower case with no space too: "sw1a1aa" (round 33, M14). An inward code's letters are never C, I, K, M, O or V
# (Royal Mail's format), so "L4 5kg" is a vertebra and a weight (round 35, C1-12)
INWARD = "ABD-HJLNP-UW-Z"
POSTCODE = re.compile(
    rf"\b[A-Z]{{1,2}}\d[A-Z\d]?\s*\d[{INWARD}]{{2}}\b|(?i:\b[a-z]{{1,2}}\d[a-z\d]?\s*\d[{INWARD.lower()}]{{2}}\b)"
)
# in health text a number and its unit is a weight, not a postcode's inward part: "Fused T12 5lb limit"
INWARD_WEIGHT = re.compile(r"\d\s*(?:lb|st)$", re.IGNORECASE)
# and coordinates to two places with their comma: "30.27, -97.74" (round 33, M14), or with a minus and no comma:
# "30.27 -97.74" (round 35, E-8); "30.27 -> 28.50" is a change, not a place
COORDS = re.compile(
    r"-?\d{1,3}\.\d{3,}\s*[,\s]\s*-?\d{1,3}\.\d{3,}|-?\d{1,3}\.\d{2,}\s*,\s*-?\d{1,3}\.\d{2,}"
    r"|-\d{1,3}\.\d{2,}\s+-?\d{1,3}\.\d{2,}|\b\d{1,3}\.\d{2,}\s+-\d{1,3}\.\d{2,}"
    # round 38, M19: a compass letter before each ("N30.2672 W97.7431"), or a label ("lat 30.2672 lng -97.7431")
    r"|\b[NSEW]\s?\d{1,3}\.\d{2,}\b|(?i:\b(?:lat|latitude|lng|lon|long|longitude)\.?\s*[:=]?\s*-?\d{1,3}\.\d{2,})"
)
# degrees with minutes or a compass letter: "30°16'02"N 97°44'35"W", "30.27°N" (round 35, E-8); a range of motion
# ("bends to 90°") has neither
DEGREES = re.compile(
    r"\b\d{1,3}(?:\.\d+)?\s*°\s*(?:\d{1,2}(?:\.\d+)?\s*['′’]\s*(?:\d{1,2}(?:\.\d+)?\s*(?:[\"″”]|'')\s*)?[NSEW]?"
    r"|[NSEW]\b)"
)
# the gym and town field holds no health text, so there two numbers to two places are coordinates however they're
# spaced ("30.27 97.74"), and a British street's last word is one in lower case ("12 abbey close") (round 35, E-8)
PLACE_COORDS = re.compile(r"-?\b\d{1,3}\.\d{2,}\s+-?\d{1,3}\.\d{2,}\b")
# what the check doesn't hold a plan to, said wherever a ✓ would show (round 32: Limits fail closed)
READ_IT_YOURSELF = "Read your plan against this yourself."
# a Limits phrase the rules don't read: the plan's read-it-yourself line names it with the rest (D375)
CANT_READ = "Vitruvian can't read:"
# an experience note's own limits: "Avoid running and squats: bad knees" (round 25, review #11); and a condition, an
# operation, a clinician's order or a medicine, read as Limits are or named for the person to read the plan against
# (round 42, A3: "No heavy lifting per my surgeon. Knee replacement in 2022. Fused L4-L5." passed a barbell plan)
AVOID = re.compile(
    r"\b(?:avoid\w*|can'?t|cannot|hurts?|injur\w*|pain\w*|bad|sore|surger\w*|surgeons?|surgical|doctors?|operat(?:ion|ed)"
    r"|replace(?:d|ments?)|fused|fusion|herniat\w*|discs?|disks?|torn|tears?|ruptur\w*|sprain\w*|strained|fractur\w*"
    r"|broken|arthrit\w*|osteo\w*|tendin\w*|tendon\w*|bursitis|sciatica|stenosis|scoliosis|rehab\w*|physio\w*"
    r"|therapists?|chiropract\w*|orthop(?:a)?edic\w*|kidneys?|renal|dialysis|thinners?|anticoagul\w*|warfarin|heart"
    r"|cardiac|cardiologists?|diagnos\w*|chronic|acl|mcl|pcl|lcl|meniscus|menisci|rotator|labr(?:um|al)|hernias?"
    r"|slipped|prolapse\w*|pregnan\w*|postpartum|diabet\w*|insulin|asthma\w*|epilep\w*|seizures?|hypertens\w*"
    r"|blood\s+pressure|medicat\w*|meds|restrict\w*|limits?|limited|limitations?|careful|flare\w*|aches?|aching"
    # round 44, F1: an injury said in words of its own ("Weak lower back", "Two shoulder dislocations", "Knee
    # reconstruction", "My knee gives out sometimes", "Hip scope last year", "Tennis elbow on the right")
    r"|operations|dislocat\w*|sublux\w*|impinge\w*|reconstruct\w*|repair\w*|scoped?|arthroscop\w*|unstable"
    r"|instability|weak|weakness|strains?|tweak\w*|(?:give|gives|gave|giving|goes|went)\s+out|frozen|trick|pins"
    r"|screws|rods?|\w{3,}itis|\w{3,}osis|\w{3,}esis|dysplasia|bulg\w*|recover\w*|whiplash|concussions?"
    r"|(?:tennis|golfer'?s)\s+elbow|spasm\w*|pops|popping|clicks|clicking|pulled\s+(?:my|a|the)|tumou?rs?|cancer)\b",
    re.IGNORECASE,
)
NOTE_SPLIT = re.compile(r"[.;\n]+")
# a Limits phrase ends at a mark or a joining word; each is read on its own (round 25, review #5)
PHRASE_SPLIT = re.compile(r"[.;,\n]+|\b(?:and|but|plus|also)\b", re.IGNORECASE)
PHRASE_LEAD = re.compile(r"^(?:a|an|the|my|some)\s+", re.IGNORECASE)
PHRASE_TRIM = " -–:()"
MAX_PHRASE = 48
UNREADABLE = "Your saved setup couldn't be read."
SIDES = ("left", "right")
SIDE_PAIR = re.compile(r"\b(?:left and right|right and left)\b")
CLAUSE_ENDS = (",", ";", ".", " and ")
# how a limit feels or came about: no word of a workaround that spares it (round 28, review #6)
FEELING_WORDS = {
    "bad", "sore", "hurt", "hurts", "weak", "tight", "stiff", "torn", "tear", "injured", "injury", "pain", "painful",
    "achy", "aches", "old", "recent", "surgery", "after", "because", "since", "when", "doctor", "said", "don", "t",
    "can",
}  # fmt: skip
# a workaround may spare a limb by its plain name: "the left arm stays low" for a left shoulder (C13)
BODY_WORDS = {"arm", "arms", "leg", "legs", "joint", "joints"}
# words of a Limits line that say nothing of what a workaround spares
PLAIN_WORDS = {
    "a", "an", "and", "any", "at", "but", "by", "for", "from", "in", "is", "it", "my", "no", "not", "of", "on", "or",
    "per", "the", "to", "with",
}  # fmt: skip


def _catalog():
    with open(EQUIPMENT_PATH, encoding="utf-8") as f:
        return json.load(f)


def exercises():
    """The exercise catalog (D126), by id."""
    with open(EXERCISES_PATH, encoding="utf-8") as f:
        return {e["id"]: e for e in json.load(f)["exercises"]}


def equipment_words():
    return _catalog()["equipment_words"]


def name_gear_words():
    """Gear words read in an exercise's name only, by key; a key that is no equipment id is gear no setup lists."""
    return {k: v for k, v in _catalog()["name_gear_words"].items() if not k.startswith("_")}


def town(profile):
    """The setup's town line, if any (a gym's line carries its town) (D128)."""
    return ((profile or {}).get("where") or {}).get("place") or ""


def gym(profile):
    """A gym's name-and-town line, for the plan skill's optional lookup (D158); "" at home."""
    where = (profile or {}).get("where") or {}
    return (where.get("place") or "") if where.get("kind") == "gym" else ""


def equipment_labels():
    return {e["id"]: e["label"] for e in _catalog()["equipment"]}


def body_part_words():
    """{part: [the words Limits names it by]}."""
    return _catalog()["body_part_words"]


def body_parts():
    return list(_catalog()["body_parts"])


def commercial_gym():
    return list(_catalog()["commercial_gym"])


def _tidy(text):
    text = re.sub(r"\s*,\s*(,\s*)+", ", ", text)
    text = re.sub(r"\s{2,}", " ", text)
    return text.strip(" ,")


def _names_the_body(said):
    """A match that names a body part or a symptom is health text, never an address (round 30, H9)."""
    low = said.lower()
    words = {w for ws in _catalog()["body_part_words"].values() for w in ws}
    return _named(words, low) or bool(symptoms.found(said))


def _address_out(text, street):
    place = (PLACE_COORDS,) if street is PLACE else ()
    for pattern in (COORDS, DEGREES, *place, street, ZIP, PO_BOX, NUMBER_LAST, POSTCODE):
        if pattern is HEALTH_STREET:
            text = pattern.sub(lambda m: m.group(0) if _names_the_body(m.group(0)) else "", text)
        elif pattern is POSTCODE and street is HEALTH_STREET:
            text = pattern.sub(lambda m: m.group(0) if INWARD_WEIGHT.search(m.group(0)) else "", text)
        else:
            text = pattern.sub("", text)
    return identity.email_out(text)


def scrub(text, street=STREET):
    """Drops a street address, a ZIP, coordinates, an email address and an ID or phone number; keeps the
    rest (the gym's name, the town) (D122, D192)."""
    # numbers first: a ZIP read inside "member ID ABC-12345-XY" left "ABC--XY" (round 30, M21)
    return _tidy(_address_out(identity.numbers_out(text), street))


def _clause(line, at):
    """The phrase around a word: "left shoulder and right knee" is two."""
    start = max(line.rfind(end, 0, at) for end in CLAUSE_ENDS)
    stops = [i for i in (line.find(end, at) for end in CLAUSE_ENDS) if i >= 0]
    return line[max(start, 0) : min(stops, default=len(line))]


def _sides_in(text):
    return {s for s in SIDES if re.search(r"\b" + s + r"\b", text)}


def _side(line, hits, alone=True):
    """The side in the phrase that names the part, else the line's own when it names this part alone: with another
    part named, a side elsewhere is that part's (round 33, G-6: "Bad right knee. … Lower back gets tight" gave the
    lower back a right side the person never wrote). No side holds both, the safe reading."""
    said = set().union(*(_sides_in(_clause(line, at)) for at in hits)) or (_sides_in(line) if alone else set())
    return said.pop() if len(said) == 1 else ("both" if said else "")


# "back" said of a pain that returned, or of a person returning, is no body part: "it is back when I run", "the ache
# came back", "I'm back to training" (round 33, C1-4 extras); "came back surgery" or "back pain" still name the back
BACK_AGAIN = re.compile(
    r"\b(?:is|are|am|was|were|'s|'m|'re|be|been|being|came|come|comes|coming|went|go|goes|going|gone|get|gets|got"
    r"|getting|bounced|bounces|flared|flares|crept|creeps|creeping)\s+back\b(?!\s+(?:pains?|aches?|aching|spasms?"
    r"|injur\w*|problems?|issues?|surger\w*|muscles?|tight\w*|stiff\w*|strain\w*|sprain\w*|discs?|disks?|hurts?"
    r"|hurting|fusion|brace))"
)


def _back_again(line):
    """The line with each "back" that says again, not the body part, blanked."""
    return BACK_AGAIN.sub(lambda m: m.group(0)[:-4] + "    ", line)


def limit_parts(text):
    """The body parts the limits line names, longest phrase first ("upper back" before "back"), each
    with its side. A word may name two parts ("hamstring": hip and knee); it only ever asks for a
    workaround. A plan's exercise that loads one needs one (D122, C13)."""
    # a symptom is never a body part: "chest pain" is not the chest (round 28, review #5)
    line = SIDE_PAIR.sub("left right", symptoms.blank(text).lower())
    line = _back_again(line.replace("\u2019", "'"))
    words = _catalog()["body_part_words"]
    left = line
    found = {}
    for phrase in sorted({w for ws in words.values() for w in ws}, key=len, reverse=True):
        pattern = re.compile(r"\b" + re.escape(phrase) + r"\b")
        hits = [m.start() for m in pattern.finditer(left)]
        left = pattern.sub(lambda m: " " * len(m.group(0)), left)
        for part in [p for p, ws in words.items() if hits and phrase in ws]:
            found.setdefault(part, []).extend(hits)
    order = body_parts()
    alone = len(found) == 1
    return [{"body_part": p, "side": _side(line, found[p], alone)} for p in sorted(found, key=order.index)]


def _named(words, text):
    return any(re.search(r"\b" + re.escape(w) + r"\b", text) for w in words)


def limit_moves(text):
    """The moves a limits line rules out by name: "No jumping." (M-21)."""
    low = symptoms.blank(text).lower()
    return [move for move, words in _catalog()["move_words"].items() if _named(words, low)]


def move_words(move):
    return _catalog()["move_words"][move]


def move_words_all():
    """{move: [the words Limits rules it out by]}."""
    return {k: v for k, v in _catalog()["move_words"].items() if not k.startswith("_")}


def move_names(move):
    """What a name or a line says for a move: a shoulder press and a pull-up go overhead (round 30, H4)."""
    return _catalog()["move_names"][move]


def moves_in(name, moves):
    """Those of `moves` an exercise's name does: "Box jump" is a jump, "Dumbbell shoulder press" goes overhead."""
    return [move for move in moves if _named(move_names(move), name.lower())]


def entry_names(entry, name=None):
    """The names a ban, a ruled-out move or a cap reads a catalog exercise by: the catalog's, the plan's own, and
    each move the catalog says it does, as its own word (round 33, H3: battle rope slams, a ski erg and a swim go
    overhead, whatever their names say)."""
    said = [(entry or {}).get("name"), name, *((entry or {}).get("moves") or [])]
    return list(dict.fromkeys(n for n in said if isinstance(n, str)))


def limit_hits(loads, names, parts, moves):
    """What an exercise does that Your setup's limits name: the body parts it loads, then the moves
    its names do. plan-check and the brief read this one list."""
    return [p for p in loads if p in parts] + [m for m in moves if any(moves_in(n, [m]) for n in names)]


def spares_a_limit(workaround, limits):
    """A workaround says what it spares: a body word, or a word of the Limits line ("overhead" for a
    shoulder). It proves the line is about the body, never that it is right (Q42, 5-review)."""
    low = str(workaround or "").lower()
    # a side, or how it feels, says nothing it spares: "go right to full depth" for a bad right knee (review #6)
    own = set(re.findall(r"[a-z]+", str(limits or "").lower())) - PLAIN_WORDS - set(SIDES) - FEELING_WORDS
    return _named({w for ws in _catalog()["body_part_words"].values() for w in ws} | BODY_WORDS | own, low)


def _text(x, where, errors, street=STREET, cap=MAX_TEXT):
    if x is None:
        return ""
    if not isinstance(x, str):
        errors.append(f"{where} must be text")
        return ""
    return scrub(x.strip()[:cap], street)


# in metric a comma between two digits is the decimal mark: "2,5, 5, 7,5, 10" is 2.5, 5, 7.5 and 10 (review F3)
DECIMAL_COMMA = re.compile(r"(?<=\d),(?=\d)")


def _box_parts(text, sysname="us"):
    """(the stored key, [(number, unit)]) as the box reads, or None when it is neither form."""
    if sysname == "metric":
        text = DECIMAL_COMMA.sub(".", text)
    span = RANGE_TYPED.fullmatch(text)
    if span:
        return RANGE_KEY, [span.group(1, 2), span.group(3, 4)]
    typed = [WEIGHT_TYPED.fullmatch(part) for part in text.split(",") if part.strip()]
    if not typed or not all(typed):
        return None
    return WEIGHTS_KEY, [m.group(1, 2) for m in typed]


def _in_pounds(number, in_kg):
    x = float(number)
    if in_kg:
        x = round(x / units.KG_PER_LB, 3)
    return int(x) if x == int(x) else x


def _weights_from(key, parts, sysname):
    """The box's numbers in pounds, or None. A number takes its own unit, then the box's last unit
    ("35, 53 lb"), then the user's: the stored key stays pounds (U7)."""
    stated = [unit for _, unit in parts if unit]
    box_kg = stated[-1].lower().startswith("k") if stated else sysname == "metric"
    pounds = [_in_pounds(n, unit.lower().startswith("k") if unit else box_kg) for n, unit in parts]
    if not all(0 < lb <= MAX_POUNDS for lb in pounds):
        return None
    if key == RANGE_KEY:
        return pounds if pounds[0] < pounds[1] else None
    return sorted(set(pounds))


def _weights(x, where, errors, sysname="us"):
    """ "Weights you have" as typed, as its stored key: {} when blank (D181)."""
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        x = str(x)
    if x is None or (isinstance(x, str) and not x.strip()):
        return {}
    parts = _box_parts(x, sysname) if isinstance(x, str) and len(x) <= MAX_TEXT else None
    weights = _weights_from(*parts, sysname) if parts else None
    if weights is None:
        some, span = WEIGHTS_EXAMPLE["metric" if sysname == "metric" else "us"]
        name = "kilograms" if sysname == "metric" else "pounds"
        errors.append(f"{where} must be a list like {some} or a range like {span}, in {name}")
        return {}
    return {parts[0]: weights}


def box_weight(max_lb, sysname):
    """A saved weight as its box shows it: the user's units, as they typed it."""
    if sysname != "metric":
        return str(max_lb)
    return f"{units.round_half_up(max_lb * units.KG_PER_LB, 1):g}"


def weight_number(lb, sysname):
    """A weight in the user's units, to one decimal: 16, 22.5."""
    value = lb * units.KG_PER_LB if sysname == "metric" else lb
    return f"{units.round_half_up(value, 1):g}"


def _where(raw, errors):
    if not isinstance(raw, dict):
        errors.append("where must be an object")
        return None
    errors += [f"where.{k} is not a setup key" for k in raw if k not in WHERE_KEYS]
    kind = _choice(raw.get("kind"), [k for k, _ in KINDS], "where.kind", errors)
    return {"kind": kind, "place": _text(raw.get("place"), "where.place", errors, PLACE)}


def _equipment(raw, errors, sysname="us"):
    if not isinstance(raw, dict):
        errors.append("equipment must be an object of equipment keys")
        return {}
    known = {e["id"]: e for e in _catalog()["equipment"]}
    out = {}
    for key in [k for k in known if k in raw]:
        value = raw[key]
        if value is False or value is None:
            continue
        out[key] = _item(known[key], value, errors, sysname)
    errors += [f'equipment "{k}" is not a key in data/equipment.json' for k in raw if k not in known]
    return out


def _item(known, value, errors, sysname="us"):
    """One ticked item: the weights you have (dumbbells, kettlebells) or its line ("other", D159)."""
    item = {}
    if not isinstance(value, dict):
        return item
    # a key dropped here would read as no weights, and its caller would never know
    errors += [f"equipment.{known['id']}.{k} is not a setup key" for k in value if k not in ITEM_KEYS]
    if known.get("weights"):
        item |= _weights(value.get("weights"), f"equipment.{known['id']}.weights", errors, sysname)
    if known.get("text"):
        text = _text(value.get("text"), f"equipment.{known['id']}.text", errors, HEALTH_STREET)
        if text:
            item["text"] = text
    return item


def other_text(profile):
    """What the user wrote for "other" ("GHD, landmine"), "" when unticked or blank (D159)."""
    return ((profile or {}).get("equipment") or {}).get("other", {}).get("text", "")


def _choice(x, options, where, errors):
    # the type first: to `in`, True is 1 and 4.0 is 4, and "True days" reached the tab (M-117)
    if type(x) is not type(options[0]) or x not in options:
        errors.append(f"{where} must be one of {', '.join(str(o) for o in options)}")
        return None
    return x


def _experience(raw, errors):
    raw = raw or {}
    if not isinstance(raw, dict):
        errors.append("experience must be an object")
        return {"level": None, "note": ""}
    errors += [f"experience.{k} is not a setup key" for k in raw if k not in EXPERIENCE_KEYS]
    return {
        "level": _choice(raw.get("level"), [k for k, _ in LEVELS], "experience.level", errors),
        "note": _text(raw.get("note"), "experience.note", errors, HEALTH_STREET),
    }


def clean(raw, sysname="us"):
    """(profile, errors): the setup with its fixed keys, or the reasons it was refused."""
    if not isinstance(raw, dict):
        return None, ["the setup must be a JSON object"]
    errors = [f"{k} is not a setup key" for k in raw if k not in TOP_KEYS]
    # never cut: a body part past the box's 200 characters would leave limit_parts unseen (M-23)
    limits = _text(raw.get("limits"), "limits", errors, HEALTH_STREET, cap=None)
    profile = {
        "format": FORMAT,
        "where": _where(raw.get("where"), errors),
        "equipment": _equipment(raw.get("equipment", {}), errors, sysname),
        "days_per_week": _choice(raw.get("days_per_week"), DAYS, "days_per_week", errors),
        "minutes_per_session": _choice(raw.get("minutes_per_session"), MINUTES, "minutes_per_session", errors),
        "limits": limits,
        "experience": _experience(raw.get("experience"), errors),
    }
    # which days, only once set: none stored keeps the setup exactly as it was (round 70)
    days, wrong = weekdays.check(raw.get("weekdays"), profile["days_per_week"])
    errors += wrong
    if days:
        profile["weekdays"] = days
    profile["limit_parts"] = limit_parts(limits_text(profile))
    return (None, errors) if errors else (profile, [])


def _free_text(raw):
    """(the form's name, what was typed, the pattern it is scrubbed with) for each text field."""
    where = raw.get("where") if isinstance(raw.get("where"), dict) else {}
    experience = raw.get("experience") if isinstance(raw.get("experience"), dict) else {}
    equipment = raw.get("equipment") if isinstance(raw.get("equipment"), dict) else {}
    other = equipment.get("other") if isinstance(equipment.get("other"), dict) else {}
    return (
        (FIELD_LABELS["limits"], raw.get("limits"), HEALTH_STREET),
        (FIELD_LABELS["experience.note"], experience.get("note"), HEALTH_STREET),
        (FIELD_LABELS["equipment.other.text"], other.get("text"), HEALTH_STREET),
        (FIELD_LABELS["where.place"], where.get("place"), PLACE),
    )


def dropped(raw):
    """What the form says when a scrub took an address or an ID number out of a field, else "" (U2, D192)."""
    typed = [(name, x.strip(), street) for name, x, street in _free_text(raw) if isinstance(x, str)]
    places = [name for name, x, street in typed if _tidy(_address_out(x, street)) != _tidy(x)]
    numbers = [name for name, x, _ in typed if identity.has_number(x)]
    out = [f"An address was left out of {' and '.join(places)}."] if places else []
    return " ".join(out + ([f"An ID number was left out of {' and '.join(numbers)}."] if numbers else []))


def _is_top_weight(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and 0 < x <= MAX_POUNDS


def _owned_item(item):
    """A top weight saved before D181 is the one weight the setup can vouch for: "kettlebells to 75
    lb" reads as one 75 lb bell, so no lighter weight is ever assumed."""
    if not isinstance(item, dict) or "max_lb" not in item:
        return item
    rest = {k: x for k, x in item.items() if k != "max_lb"}
    return {**rest, WEIGHTS_KEY: [item["max_lb"]]} if _is_top_weight(item["max_lb"]) else rest


def migrate(p):
    """A setup saved before D158: Minimal and None read as Home, equipment unchanged. Before D181: a
    top weight reads as a one-item list. Read each time; the file changes only on the next Save."""
    where = p.get("where")
    if isinstance(where, dict) and where.get("kind") in OLD_KINDS:
        p = {**p, "where": {**where, "kind": OLD_KINDS[where["kind"]]}}
    equipment = p.get("equipment")
    if isinstance(equipment, dict):
        p = {**p, "equipment": {k: _owned_item(x) for k, x in equipment.items()}}
    return p


def _as_saved(p):
    """A setup as the form saves it: its own keys, each text field scrubbed. One that came by Restore or was placed by
    hand reached the brief verbatim, a street and an SSN and keys of its own included (round 35, E-4)."""
    out = {k: x for k, x in p.items() if k in TOP_KEYS | OLD_KEYS | {"format", "saved_at"}}
    where, experience = out.get("where"), out.get("experience")
    if isinstance(where, dict):
        out["where"] = {k: x for k, x in where.items() if k in WHERE_KEYS}
        if isinstance(where.get("place"), str):
            out["where"]["place"] = scrub(where["place"], PLACE)
    if isinstance(experience, dict):
        out["experience"] = {k: x for k, x in experience.items() if k in EXPERIENCE_KEYS}
        if isinstance(experience.get("note"), str):
            out["experience"]["note"] = scrub(experience["note"], HEALTH_STREET)
    if isinstance(out.get("limits"), str):
        out["limits"] = scrub(out["limits"], HEALTH_STREET)
    if "weekdays" in out:
        held = weekdays.saved(out)
        out = {k: x for k, x in out.items() if k != "weekdays"} | ({"weekdays": held} if held else {})
    other = (out.get("equipment") or {}).get("other") if isinstance(out.get("equipment"), dict) else None
    if isinstance(other, dict) and isinstance(other.get("text"), str):
        out["equipment"] = {**out["equipment"], "other": {**other, "text": scrub(other["text"], HEALTH_STREET)}}
    return out


def load(store):
    p = store.read_json(FILE)
    if isinstance(p, dict) and "__error__" not in p and p.get("format") == FORMAT:
        p = _as_saved(migrate(p))
        # read again each time, so a word the map learns reaches a saved setup (M-31)
        return {**p, "limit_parts": limit_parts(limits_text(p))}
    return None


def unreadable(store):
    """A file is there and it reads as no setup: the person's Limits must not just look gone (M-119)."""
    return store.has(FILE) and load(store) is None


def save(store, profile, now):
    store.write_json(FILE, {**profile, "saved_at": iso(now)})


def setup_part(profile):
    """The setup as the brief carries it (`training_profile`), or None."""
    return {k: x for k, x in profile.items() if k not in ("saved_at", *OLD_KEYS)} if profile else None


def _as_top_weight(item):
    """The form a one-item list had before D181."""
    weights = item.get(WEIGHTS_KEY) if isinstance(item, dict) else None
    if not isinstance(weights, list) or len(weights) != 1:
        return item
    return {**{k: x for k, x in item.items() if k != WEIGHTS_KEY}, "max_lb": weights[0]}


def _fingerprinted(part):
    equipment = part.get("equipment") if isinstance(part, dict) else None
    if not isinstance(equipment, dict):
        return part
    return {**part, "equipment": {k: _as_top_weight(x) for k, x in equipment.items()}}


def setup_id(part):
    """A fingerprint of the setup part, to tell a plan's setup from today's (D172). A one-item list
    hashes as the top weight it was: the migration alone never says Your setup changed (D181)."""
    text = json.dumps(_fingerprinted(part), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def always_keys():
    """Equipment every setup has (bodyweight): never removed from one."""
    return {e["id"] for e in _catalog()["equipment"] if e.get("always")}


def without(profile, key):
    """The setup without one equipment key ("Not at my gym", D172)."""
    equipment = {k: x for k, x in (profile.get("equipment") or {}).items() if k != key}
    return {**{k: x for k, x in profile.items() if k != "saved_at"}, "equipment": equipment}


def available(profile):
    """The equipment keys the plan may use: the ticked ones, and bodyweight always."""
    keys = set((profile or {}).get("equipment") or {})
    return keys | {e["id"] for e in _catalog()["equipment"] if e.get("always")}


def weights_text(item, sysname):
    """ "35, 53, 75 lb", "5–50 lb", or "" with none stated, in the user's units (D181)."""
    if item.get(RANGE_KEY):
        numbers = "–".join(weight_number(w, sysname) for w in item[RANGE_KEY])
    elif item.get(WEIGHTS_KEY):
        numbers = ", ".join(weight_number(w, sysname) for w in item[WEIGHTS_KEY])
    else:
        return ""
    return f"{numbers} {units.mass_unit(sysname)}"


def weights_owned(item, sysname):
    """What an item has as the brief says it: never rounded to a weight the person lacks (D181)."""
    if item.get(WEIGHTS_KEY):
        return {"weights": [f"{weight_number(w, sysname)} {units.mass_unit(sysname)}" for w in item[WEIGHTS_KEY]]}
    return {"range": weights_text(item, sysname)} if item.get(RANGE_KEY) else {}


def _item_line(known, item, sysname):
    """ "kettlebell 75 lb", "kettlebells 35, 53, 75 lb", "dumbbells 5–50 lb"; "other" reads as what
    the user wrote for it (D159)."""
    weights = weights_text(item, sysname)
    if not weights:
        return item.get("text") or known["label"]
    one = len(item.get(WEIGHTS_KEY) or []) == 1
    return f"{known.get('one', known['label']) if one else known['label']} {weights}"


def _gear(profile, sysname, keys=None):
    known = {e["id"]: e for e in _catalog()["equipment"]}
    owned = profile.get("equipment") or {}
    return [_item_line(known[k], owned[k], sysname) for k in known if k in owned and (keys is None or k in keys)]


def gym_line(profile, sysname):
    """ "Gym: Gold's Gym, Austin, TX · standard equipment without rower, plus GHD": a gym
    lists only what its setup removed from the standard list or added to it (D163)."""
    place = ((profile.get("where") or {}).get("place")) or ""
    head = f"Gym: {place}" if place else "Gym"
    standard = set(commercial_gym())
    owned = set(profile.get("equipment") or {})
    labels = equipment_labels()
    text = "standard equipment"
    removed = [labels[k] for k in labels if k in standard - owned]
    added = _gear(profile, sysname, owned - standard)
    if removed:
        text += " without " + ", ".join(removed)
    if added:
        text += ", plus " + ", ".join(added)
    return f"{head} · {text}"


def line(profile, sysname):
    """ "Home: barbell, rack, dumbbells 5–50 lb, rower · 4 days a week · 60 min · left shoulder" """
    if not profile:
        return ""
    parts = [where_line(profile, sysname)]
    parts.append(days_text(profile))
    parts.append(f"{profile['minutes_per_session']} min")
    parts += [limit_name(lim) for lim in profile.get("limit_parts") or []]
    return " · ".join(parts)


def where_line(profile, sysname):
    """ "Home: barbell, rack, dumbbells 5–50 lb, rower", or the gym's own line."""
    kind = (profile.get("where") or {}).get("kind")
    if kind == "gym":
        return gym_line(profile, sysname)
    return f"{KIND_LINE.get(kind, '')}: {', '.join(_gear(profile, sysname)) or 'bodyweight'}"


# how long the person has trained, in words a person says (round 70: "Your experience is 3+" reached one)
EXPERIENCE_WORDS = {"new": "new to training", "1-3": "training for 1 to 3 years", "3+": "training for over 3 years"}


def days_text(profile):
    """ "4 days a week", and which days once set: "4 days a week, Monday to Thursday" (round 70)."""
    days = profile["days_per_week"]
    said = weekdays.said(weekdays.saved(profile))
    return f"{days} {'day' if days == 1 else 'days'} a week" + (f", {said}" if said else "")


def limit_name(lim):
    side = lim["side"] if lim["side"] in SIDES else ""
    return f"{side} {lim['body_part'].replace('_', ' ')}".strip()


def limits_text(prof):
    """What holds a plan to the body: the Limits line, then each clause of the experience note that says to avoid
    something or that something hurts, or that Limits would read as a ban, a cap or a ruled-out move ("No deadlifts.
    Never lift over 20 lb."). Free text can't get around Limits (round 25, review #11; round 33, M9)."""
    prof = prof or {}
    return ". ".join(t for t in [str(prof.get("limits") or "").strip().rstrip("."), *note_limits(prof)] if t)


def note_sentences(prof):
    """Each sentence of the experience note, as written."""
    note = str(((prof or {}).get("experience") or {}).get("note") or "")
    return [c.strip() for c in NOTE_SPLIT.split(note) if c.strip()]


def note_limits(prof):
    """The note's sentences Limits' reading takes: an avoid, a hurt, a condition, an injury, a ban, a cap or a move."""
    return [c for c in note_sentences(prof) if AVOID.search(c) or limit_rules.reads(c)]


def habit_words(part):
    """The words a habit asks for work on `part` with: the list's, and each catalog exercise's own name that loads it
    (round 33, C1-14: "Do burpees every morning" under a bad knee passed)."""
    # a name of two words or more: one word ("Dip") is a noun too, "a small dip is expected", and stays the lists'
    named = [
        e["name"].lower()
        for e in exercises().values()
        if part in e["loads"] and isinstance(e.get("name"), str) and " " in e["name"].strip()
    ]
    return list(dict.fromkeys([*_catalog().get("habit_words", {}).get(part, []), *named]))


def loaded_parts():
    """The body parts some catalog exercise loads: only these can hold a plan to a workaround."""
    return {p for e in exercises().values() for p in e["loads"]}


def _short(phrase):
    if len(phrase) <= MAX_PHRASE:
        return phrase
    return phrase[:MAX_PHRASE].rsplit(" ", 1)[0].rstrip(" ,") + "…"


def phrases(text):
    """[(start, end)] of each phrase of a Limits line: it ends at a mark or a joining word (round 25, review #5)."""
    out, at = [], 0
    for m in PHRASE_SPLIT.finditer(text):
        out.append((at, m.start()))
        at = m.end()
    return out + [(at, len(text))]


def phrase_text(raw):
    """A phrase as the lines quote it: "a stiff neck" is "stiff neck"."""
    return PHRASE_LEAD.sub("", raw.strip(PHRASE_TRIM)).strip(PHRASE_TRIM)


def _split(text):
    """(checked, not_checked, stops), from each phrase as limit_phrases reads it: what the check holds the plan to from
    the phrases of the Limits line it understands whole (a body part some catalog exercise loads, with its side; a
    move; a ban; a load cap), each phrase it doesn't, as written, and each that stops the plan, a symptom or a heart
    condition (round 32: a phrase is never ✓ because part of it was read; round 25, review #5: "limits ✓" once claimed
    the whole line)."""
    from . import limit_phrases

    checked, unchecked, stops = [], [], []
    for said, kind, names in limit_phrases.classify(text):
        if kind == limit_phrases.UNDERSTOOD:
            checked += [n for n in names if n not in checked]
        elif kind == limit_phrases.STOP:
            stops.append(_short(said))
        else:
            unchecked.append(_short(said))
    return checked, unchecked, stops


def _listed(items):
    """Items joined, then a period: none after a phrase cut on its "…" (round 64: "a little….")."""
    joined = ", ".join(items)
    return joined if joined.endswith("…") else joined + "."


def not_checked_line(unchecked):
    """ "Not checked: stiff neck. Read your plan against this yourself.", or "" when everything was checked."""
    return f"Not checked: {_listed(unchecked)} {READ_IT_YOURSELF}" if unchecked else ""


def limits_lines(profile):
    """(read, unread): what Your setup's Limits line holds a plan to, said under the box, and what stops the plan or
    isn't checked, which the box paints in the attention color, never dimmed (U3, round 25; round 28, review #5;
    round 32). "" for either there is none of."""
    text = str((profile or {}).get("limits") or "").strip()
    if not text:
        return "", ""
    checked, unchecked, stops = _split(text)
    # what the check reads in Limits, never a claim about a plan: no line claims a limit kept (D375)
    read = "Limits read: " + ", ".join(checked) if checked else ""
    stopped = f"Stops the plan: {_listed(stops)}" if stops else ""
    unread = f"{CANT_READ} {_listed(unchecked)}" if unchecked else ""
    return read, " ".join(t for t in (stopped, unread) if t)


# an eating disorder, or recovery from one: weight loss without the treatment team may bring a relapse (Ralph et al.
# 2022, the Australia and New Zealand clinical practice guideline), and exercise in treatment is planned with the team
# (Cook et al. 2016), so the plan holds the weight and names no calorie figure (round 30, M7)
EATING_DISORDER = re.compile(
    r"\b(?:eating[- ]disorders?|disordered eating|anorexi\w*|bulimi\w*|binge[- ]eating|binging|bingeing|arfid"
    r"|orthorexi\w*|ed recovery|recover(?:y|ing) from (?:an? )?(?:ed|eating disorder)s?"
    # round 33, M4: "Binge eater", "I purge sometimes", "Past ED, in recovery", "History of restricting food"
    r"|binge[- ]?eaters?|binges|purg(?:e|es|ed|ing)|(?-i:ED)|restrict(?:ing|ed)? (?:food|eating|calories|meals)"
    r"|starv(?:e|ed|ing) myself"
    # round 35, M6: "I make myself throw up", "Laxative abuse", "I binge and then starve"
    r"|(?:make|made|making) myself (?:throw up|sick|vomit)|throw(?:ing)? up after|self[- ]induced vomiting"
    r"|laxatives?|diuretics? to (?:lose|drop)|binge(?!-?watch)|starv(?:e|es|ed|ing)"
    # round 38, M9: "OSFED", "EDNOS", "History of undereating", "I used to restrict", "treated for an ed in 2020",
    # "Fear of gaining weight"
    r"|osfed|ednos|under-?eat\w*|used to restrict\w*|restrictive eating|(?:treated|treatment|therapy|history|"
    r"recovering|recovered|clinic) (?:for |of |from )?(?:an? |my )?ed\b|fear of (?:gaining|weight gain|getting fat)"
    r"|afraid of (?:gaining|getting fat|weight gain)"
    # round 40, M6: "eating-disorder recovery"; a treatment team's word against counting ("Therapist says no calorie
    # tracking"): no calorie figure, as for an eating disorder
    r"|no (?:calorie|calories|food) (?:tracking|counting|logging)|(?:therapist|dietitian|psychologist|counsell?or"
    r"|treatment team)\b[^.;]*\b(?:no|not|don'?t|stop)\b[^.;]*\b(?:calories?|tracking|counting|weighing|diets?))\b",
    re.IGNORECASE,
)


def eating_disorder(profile):
    """The phrase of Limits or the experience note that names an eating disorder, or "": never one it negates."""
    prof = profile or {}
    note = str((prof.get("experience") or {}).get("note") or "")
    text = f"{prof.get('limits') or ''}. {note}"
    for m in EATING_DISORDER.finditer(text):
        start = max(text.rfind(mark, 0, m.start()) for mark in ".;,\n:") + 1
        if not symptoms.NEGATED.search(text[start : m.start()]):
            return m.group(0)
    return ""


def symptom_stop(profile):
    """The stop's line when Limits or the experience note names a symptom, else None (round 28, review #5)."""
    prof = profile or {}
    note = str((prof.get("experience") or {}).get("note") or "")
    limits = str(prof.get("limits") or "")
    where = symptoms.LIMITS if symptoms.phrase(limits) else symptoms.NOTE
    return symptoms.stop(f"{limits}. {note}", where)


# a refusal's field as the form names it (D175); the CLI keeps the path
FIELD_LABELS = {
    "where.kind": "Where you train",
    "where.place": "Gym name or town",
    "days_per_week": "Days per week",
    "weekdays": "Which days",
    "minutes_per_session": "Minutes per session",
    "limits": "Limits",
    "experience.level": "Experience",
    "experience.note": "Experience note",
    "equipment.other.text": "Other equipment",
}


def field_label(field):
    """The form's name for a refusal's field; a dumbbell's or kettlebell's weights by their own name."""
    parts = field.split(".")
    if parts[0] == "equipment" and len(parts) == 3:
        item = next((e for e in _catalog()["equipment"] if e["id"] == parts[1]), {})
        return item.get("weights_name") or item.get("label") or parts[1]
    return FIELD_LABELS.get(field)


def shown_reasons(errors):
    """The refusals as the setup form paints them: never a JSON path (D175)."""
    out = []
    for reason in errors:
        field, _, rest = reason.partition(" ")
        label = field_label(field)
        out.append(f"{label} {rest}." if label else "Vitruvian could not save Your setup. Try again.")
    return list(dict.fromkeys(out))


def _box_value(item, sysname):
    if WEIGHTS_KEY in item:
        return ", ".join(box_weight(w, sysname) for w in item[WEIGHTS_KEY])
    if RANGE_KEY in item:
        return "–".join(box_weight(w, sysname) for w in item[RANGE_KEY])
    return str(item.get("text", ""))


def equipment_open(profile):
    """A saved gym setup whose equipment is not the standard list opens with its grid (D159), and so
    does one with stated weights: a list binds the plan, so its box never hides (D181)."""
    where = (profile or {}).get("where") or {}
    if where.get("kind") != "gym":
        return False
    equipment = (profile or {}).get("equipment") or {}
    stated = any(WEIGHTS_KEY in item or RANGE_KEY in item for item in equipment.values())
    return stated or set(equipment) != set(commercial_gym())


def weights_hint(sysname):
    some, span = WEIGHTS_EXAMPLE["metric" if sysname == "metric" else "us"]
    return f"e.g. {some}, or {span} if adjustable"


def form(profile, sysname="us"):
    """What the setup form paints (D124): the choices and the saved values, or empty defaults."""
    cat = _catalog()
    p = profile or {}
    where = p.get("where") or {}
    exp = p.get("experience") or {}
    return {
        # a saved setup Make a plan can use
        "ready": bool(profile),
        # the boxes stop here, so nothing typed is cut without a word (M-23)
        "max_text": MAX_TEXT,
        "limits_read": limits_lines(profile)[0],
        # what Limits doesn't check, in the attention color (round 28, review #5)
        "limits_unread": limits_lines(profile)[1],
        "kinds": [{"id": k, "label": label} for k, label in KINDS],
        "place_label": dict(PLACE_LABEL),
        "place_hint": dict(PLACE_HINT),
        "equipment": [
            {
                "id": e["id"],
                # a chip is a control, so its label starts with a capital as every button's does (round 18);
                # the setup line keeps the lower case it reads in
                "label": e["label"][:1].upper() + e["label"][1:],
                "weights": bool(e.get("weights")),
                "weights_label": e.get("weights_label", ""),
                "text": bool(e.get("text")),
                "text_hint": e.get("text_hint", ""),
            }
            for e in cat["equipment"]
            if not e.get("always")
        ],
        # a gym starts with the standard list ticked; home starts empty (bodyweight only)
        "presets": {"gym": list(cat["commercial_gym"]), "home": []},
        "days": [{"value": d, "label": str(d)} for d in DAYS],
        # which days: never asked for, shown once set or opened (round 70)
        "weekdays": [{"id": d, "label": weekdays.SHORT[d]} for d in weekdays.IDS],
        "minutes": [{"value": m, "label": f"{m} min"} for m in MINUTES],
        "levels": [{"id": k, "label": label} for k, label in LEVELS],
        "labels": {
            "title": "Your setup",
            "where": "Where you train",
            "equipment": "Equipment",
            "weights_unit": units.mass_unit(sysname),
            "weights_hint": weights_hint(sysname),
            "days": "Days per week",
            "weekdays": "Which days",
            "weekdays_open": "Which days ›",
            "weekdays_clear": "Clear",
            "minutes": "Minutes per session",
            "limits": "Limits (optional)",
            "limits_hint": "Body part and what hurts, and anything a doctor said to avoid",
            "experience": "Experience",
            "note_hint": "What you enjoy or avoid (optional)",
            "save": "Save",
            # a dim Save names the picks it waits for, by their headings (D187)
            "save_waits": "Save waits for:",
            "cancel": "Cancel",
            "edit": "Edit setup",
            "edit_equipment": "Edit gym equipment ›",
        },
        "values": {
            "kind": where.get("kind") or "",
            "place": where.get("place") or "",
            "equipment": {k: _box_value(v, sysname) for k, v in (p.get("equipment") or {}).items()},
            # a gym uses the standard list; its grid shows only once edited (D159)
            "equipment_open": equipment_open(profile),
            "days_per_week": p.get("days_per_week") or 0,
            "weekdays": weekdays.saved(profile),
            "minutes_per_session": p.get("minutes_per_session") or 0,
            "limits": p.get("limits") or "",
            "level": exp.get("level") or "",
            "note": exp.get("note") or "",
        },
    }
