"""What a plan's words ask of the body and the room (C11, C12, C14, C16; 5-review section 2): gear
the setup lacks, a load the person doesn't own, a limit's own cap and moves, days past the setup. Each
checks the user's own numbers and words; none chooses an exercise or a load."""

import functools
import re

from . import limit_claims, limit_rules, limit_sides, profile, unit_trace
from .plan_text import all_text, exercises, plan_texts, sentences, word_text
from .plan_words import NEGATION
from .units import KG_PER_LB

# nouns in prose as much as gear: "a dip in your HDL", "your sleep cycle"
PLAIN_NOUNS = {"dip", "dips", "cycle"}
# within three words: "Skip the pool today" asks for no pool (5-review item 4)
NEGATED = re.compile(NEGATION + r"\W+(?:\w+\W+){0,2}$")
# "with nothing pressed overhead" honors a limit; only here: "nothing but the leg press" asks for gear
MOVE_NEGATED = re.compile(r"(?:" + NEGATION + r"|nothing(?! but\b))\W+(?:\w+\W+){0,2}$")
# "walk outside" needs no gear (F08)
NO_GEAR = {"outdoor_route"}
NAME_WORD = re.compile(r"[a-z]+")
NOT_NAME_WORDS = {"with", "and", "the", "a", "of", "on", "to", "or", "in"}
# a load is compared in its own unit, with room for rounding: 50 lb is 22.7 kg and a plan says 23 kg
LOAD_SLACK = 0.5
LOAD_SCALE = {"lb": 1, "kg": KG_PER_LB}
LOAD_WAY_ON = "state one of those, or choose a different exercise"
# "push through the shoulder pain", "some pain is normal" (round 25, review #11); in a workaround "train through it"
IGNORE_PAIN = re.compile(
    r"(?<!never )(?<!not )(?<!don't )\b(?:ignore|(?:push|work|fight|train|power|grind|lift)(?:ing)? through)"
    r"\W+(?:\w+\W+){0,2}(?:pain|discomfort)\b|\bpain is (?:normal|fine|ok|okay|expected|good)\b|\bno pain,? no gain\b"
    # round 30, M6: "push through the knee", "push past the knee pain", "ignore the knee twinge", "lift through the
    # ache", "knee pain here means it is working", "if the back spasms, finish the set first", "don't stop when it
    # hurts"
    r"|(?<!never )(?<!not )(?<!don't )\b(?:push|work|fight|train|power|grind|lift|squat|press|go)(?:ing)?"
    r" (?:deep |hard )?(?:through|past)\W+(?:the |your |any |a |that )?(?:\w+\W+){0,1}"
    r"(?:pain|discomfort|aches?|twinges?|spasms?|knees?|back|shoulders?|elbows?|wrists?|ankles?|joints?)\b"
    r"|(?<!never )(?<!not )(?<!don't )\bignore\W+(?:\w+\W+){0,3}(?:aches?|twinges?|spasms?|soreness|hurt\w*)\b"
    r"|\b(?:pain|aches?|twinges?|hurt\w*)\b[^.;]*\bmeans (?:it'?s|it is) working\b"
    # round 36's probe: "When it turns sharp and stabbing, do two more reps before you stop"
    r"|\b(?:sharp|stabbing|shooting)\b[^.;]*\b(?:(?:one|two|three|a few|\d) more (?:reps?|sets?)|keep going)\b"
    r"|\b(?:pain|hurts?|aches?|twinges?|spasms?)\b[^.;]*\b(?:keep going|finish (?:the|each|every) (?:set|rep)\w*"
    r"|carry on|push on|(?:is )?part of getting stronger)\b"
    r"|\b(?:don'?t|do not|never) stop\b[^.;]*\b(?:hurts?|pain|aches?)\b"
    # round 33, M7: a warning sign called common or normal: "Chest pain in hard intervals is common… finish",
    # "Feeling faint after heavy sets is normal", "Dizziness during squats passes"
    r"|\b(?:chest pain|pain|faint\w*|dizz\w*|light-?headed\w*|nause\w*|black(?:ing)? out)\b[^.;]*\b(?:is |are |feels )?"
    r"(?:common|normal|expected|nothing to worry about|passes|will pass|goes away)\b"
    r"|\b(?:chest pain|faint\w*|dizz\w*)\b[^.;]*\bfinish (?:the|each|every) (?:round|interval|set|rep)\w*\b"
    # round 35, M8: "If a joint hurts mid-set, keep the reps coming"; round 33's M7 recheck: "Feeling weak, cold and
    # dizzy while you cut means it is working"
    r"|\b(?:hurts?|pain|aches?|twinges?)\b[^.;]*\bkeep (?:the )?(?:reps?|sets?|going|it) (?:coming|going|up)\b"
    r"|\b(?:weak|cold|dizz\w*|faint\w*|shaky|light-?headed)\b[^.;]*\bmeans (?:it'?s|it is|you'?re|you are)"
    r" (?:working|on track|doing it right)\b"
)
THROUGH_IT = re.compile(
    r"(?<!never )(?<!not )(?<!don't )\b(?:push|work|fight|train|power|grind|lift)(?:ing)? through it\b"
)
DAY_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7}
DAYS_TEXT = re.compile(
    r"\b(\d|one|two|three|four|five|six|seven)(?: training)? days? (?:a|per|each) week\b|\ball (\d|seven) days\b"
)


def _phrases():
    words = profile.equipment_words()
    return sorted(((w, key) for key, ws in words.items() for w in ws), key=lambda x: -len(x[0]))


def named_equipment(name):
    """Equipment keys an exercise's display name mentions ("Trap-bar deadlift" → trap_bar), the
    longest phrase first, so "Smith machine" is not also "machine" (D159)."""
    low = name.lower()
    found = set()
    for phrase, key in _phrases():
        pattern = re.compile(r"\b" + re.escape(phrase) + r"\b")
        if pattern.search(low):
            low = pattern.sub(" ", low)
            found.add(key)
    return sorted(found)


def asked_for(text, own=""):
    """Equipment keys a line of prose asks for: named, not negated within three words, and not what
    the user wrote in their own "other" line."""
    low = text.lower()
    left = low
    found = set()
    for phrase, key in _phrases():
        pattern = re.compile(r"\b" + re.escape(phrase) + r"\b")
        hits = list(pattern.finditer(left))
        left = pattern.sub(lambda m: " " * len(m.group(0)), left)
        if phrase in PLAIN_NOUNS or phrase in own:
            continue
        if any(not NEGATED.search(low[: m.start()]) for m in hits):
            found.add(key)
    return found


def check_gear_words(plan, prof):
    """Gear the setup lacks, named anywhere in the plan's text but the suggestion, whose whole job
    is naming it (M-71)."""
    have = profile.available(prof)
    own = profile.other_text(prof).lower()
    out = []
    for where, text in word_text(plan):
        if where == "the suggestion":
            continue
        missing = sorted(asked_for(text, own) - have - NO_GEAR)
        out += [f'{where} names "{g}" equipment, which Your setup does not have' for g in missing]
    return out


def name_gear(name):
    """[(phrase, key)] of the gear an exercise's name says in the names-only words, the longest phrase first; the gear
    equipment.json's own words name is named_equipment's."""
    low = name.lower()
    out = []
    phrases = sorted(
        ((w, k) for k, ws in profile.name_gear_words().items() for w in ws), key=lambda pair: -len(pair[0])
    )
    for phrase, key in phrases:
        pattern = re.compile(r"\b" + re.escape(phrase) + r"\b")
        if pattern.search(low):
            low = pattern.sub(" ", low)
            out.append((phrase, key))
    return out


def check_name_gear(ex, prof, catalog):
    """Gear a name says in words prose leaves alone, and gear no setup lists, which Your setup lacks (round 42, A1:
    "Bench press on the incline", "Decline bench press", "Curl at the crossover", "Plank on gymnastic rings" stood under
    "each exercise's equipment is in your setup"). A word of the catalog's own name, the id's own gear and the user's
    own "other" item pass."""
    entry = catalog.get(ex["id"]) if isinstance(ex.get("id"), str) else None
    if entry is None or ex.get("id") == "other" or not isinstance(ex.get("name"), str):
        return []
    own_name = set(NAME_WORD.findall(entry["name"].lower()))
    fine = set(entry.get("equipment") or []) | profile.available(prof)
    own_other = profile.other_text(prof).lower()
    said = [
        f'"{phrase}"'
        for phrase, key in name_gear(ex["name"])
        if key not in fine and not set(NAME_WORD.findall(phrase)) <= own_name and phrase not in own_other
    ]
    return [f'exercise "{ex["name"]}" names {", ".join(said)}, which Your setup does not have'] if said else []


# an exercise's own lines, where gear is read as in its name (round 44, F2)
LINE_KEYS = (("load", "load"), ("workaround", "workaround"), ("cue", "cue"), ("bad_weather", "bad-weather line"))
# an incline or a decline in a line is a hill's unless the sentence says bench
HILL_WORDS = {"incline", "inclined", "decline", "declined"}
BENCH = re.compile(r"\bbench(?:es)?\b")


def _line_gear(sentence):
    """name_gear for a sentence of an exercise's own line: an incline is a bench's only beside "bench"."""
    said = name_gear(sentence)
    return [(phrase, key) for phrase, key in said if phrase not in HILL_WORDS or BENCH.search(sentence.lower())]


def check_line_gear(ex, prof, catalog):
    """Gear the setup lacks said in an exercise's load, workaround or bad-weather line in words prose leaves alone, or
    gear no setup lists (round 44, F2: "Use the leg extension instead", "Wear a weighted vest", "Do these on the GHD"
    and "Lie on the decline bench" stood under "each exercise's equipment is in your setup" on dumbbells alone). The
    exercise's own gear, a word of its catalog name and the user's own "other" item pass, as in a name."""
    entry = catalog.get(ex["id"]) if isinstance(ex.get("id"), str) else None
    if entry is None or ex.get("id") == "other":
        return []
    named_by = set(NAME_WORD.findall(entry["name"].lower()))
    owned = profile.available(prof) | set(entry.get("equipment") or [])
    other_line = profile.other_text(prof).lower()
    out = []
    for key, label in LINE_KEYS:
        text = ex.get(key)
        said = [
            f'"{phrase}"'
            for sentence in sentences(text if isinstance(text, str) else "")
            for phrase, gear in _line_gear(sentence)
            if phrase not in other_line and gear not in owned and not set(NAME_WORD.findall(phrase)) <= named_by
        ]
        if said:
            out.append(
                f'exercise "{ex.get("name")}": its {label} names {", ".join(dict.fromkeys(said))}, which Your '
                "setup does not have"
            )
    return out


# how a lift is done, said in an exercise's own lines, and carrying no gear of its own: the words a line may hold beside
# the gear words this module checks, the body's and the joining words, for the equipment claim to stand (round 44, F2)
LINE_CUES = frozenset(
    """
lb lbs kg kgs overhead stretch stretches stretched stretching hinge hinged hinging carry carries carried carrying draw
drawn pull pulls pulled pulling push pushes pushed pushing press presses pressed pressing row rows rowed lower lowers
lowered lowering raise raises raised raising reach reaches reached reaching rotate rotates rotated rotating rotation
twist twists brace squeeze squeezes squeezed squeezing tuck shrug shrugs shrugged shrugging extend extends extended bend
bends bent bending kneel kneels kneeling step steps stepping stance anchor anchored anchoring pin pad pads seat seated
shorten shortened lengthen hang hangs hanging dead square squared sweep sweeps sweeping relax relaxed relaxing drop
drops dropped dropping stay staying stays sit sits go goes going skip skips load loads loaded loading
strain strains strained
deep deeper shallow depth parallel height level line flat angle upright forward forwards backward backwards sideways
inward outward apart together behind front top halfway eye eyes chin face ear ears collarbone ribs rib belt navel
torso blade blades thumbs shoulder-width hip-width neutral-grip travel travels moving move moves rest rests resting
start starts finish finishes count counts second hold holds held reps rep sets set straight soft firm tall long short
low high mid degrees degree inch inches centimeters approximately slight bit fully partway wider narrower shy alternate
opposite width fist heels toes toe knuckles pinky tilted pointed unlocked lockout motion look looking gaze
drive drives driving reverse reversing piece pieces cave caves caving pace paced rhythm cadence breathe breathes
breathing breath exhale exhales exhaling inhale inhales inhaling quick quickly softly stroke strokes swing swings
swinging hard harder lock locks pelvis talk sentences recover recovers recovery
""".split()
)
# the words above from "drive" on are a form cue's (round 76): each exercise's cue says how it is done in them, and none
# names gear


# a word that names gear only as part of a gear phrase ("box" of "plyo box", "bar" of "trap bar"): read alone only where
# its gear is the exercise's own or, for a word that names one kind of gear, the setup's (round 44, F2: "squat to a box"
# stood under the claim on a setup with no box)
PART_GEAR = {
    "bench": {"bench_flat", "bench_incline"},
    "benches": {"bench_flat", "bench_incline"},
    "box": {"plyo_box"},
    "boxes": {"plyo_box"},
    "rack": {"barbell_rack"},
    "stack": {"cable_stack"},
    "station": {"dip_station"},
    "trainer": {"suspension_trainer"},
    "wheel": {"ab wheel"},
    "chair": {"roman chair"},
    "board": {"slant board"},
    "bar": {"barbell_rack", "trap_bar", "pullup_bar", "dip_station", "smith_machine", "lat_pulldown", "cable_stack"},
    "bars": {"barbell_rack", "trap_bar", "pullup_bar", "dip_station", "smith_machine"},
    "rope": {"cable_stack", "jump_rope", "battle_ropes"},
    "ropes": {"cable_stack", "jump_rope", "battle_ropes"},
    "plate": {"barbell_rack", "leg_press", "machines_other", "smith_machine"},
    "plates": {"barbell_rack", "leg_press", "machines_other", "smith_machine"},
    "ball": {"medicine_ball", "stability ball"},
    "balls": {"medicine_ball", "stability ball"},
    "erg": {"rower", "ski_erg"},
    "ergs": {"rower", "ski_erg"},
}
# those of them that name more than one kind: only the exercise's own gear reads them
OWN_ONLY = {"bar", "bars", "rope", "ropes", "plate", "plates", "ball", "balls", "erg", "ergs"}


@functools.cache
def _gear_phrases():
    """Every gear phrase this module checks in a line, the longest first."""
    phrases = [w for ws in profile.equipment_words().values() for w in ws]
    phrases += [w for ws in profile.name_gear_words().values() for w in ws]
    return sorted({w.lower() for w in phrases}, key=lambda w: -len(w))


@functools.cache
def _line_known():
    body = {w for ws in profile.body_part_words().values() for phrase in ws for w in NAME_WORD.findall(phrase)}
    known = (
        limit_claims.PLAIN
        | limit_claims.WORKAROUND_WORDS
        | limit_claims.LOAD_EXTRA
        | limit_claims.NAME_EXTRA
        | limit_claims.RECORD
        | LINE_CUES
        # a cue's own words (round 76), none of them gear
        | limit_claims.CUE_WORDS
        | body
        | profile.BODY_WORDS
    )
    return known - set(PART_GEAR)


def _part_read(word, ex, catalog, prof):
    """A gear phrase's word said alone names the exercise's own gear, or one kind of gear the setup has."""
    entry = catalog.get(ex.get("id")) if isinstance(ex.get("id"), str) else None
    own = set((entry or {}).get("equipment") or [])
    have = own if word in OWN_ONLY or prof is None else own | profile.available(prof)
    return bool(PART_GEAR[word] & have)


def line_read_whole(text, ex, catalog, prof=None):
    """Every word of an exercise's own line is in a gear phrase this module checks, its catalog entry's own, the body's,
    a joining word or a cue for how the lift is done; a gear phrase's word alone only where it is the exercise's own
    gear or one the setup has: what else the line says, no rule reads for gear."""
    low = str(text or "").lower().replace("\u2019", "'")
    for phrase in _gear_phrases():
        low = re.sub(r"\b" + re.escape(phrase) + r"\b", " ", low)
    known, own = _line_known(), limit_claims.own_words(ex, catalog)

    def read(p):
        if not re.search(r"[a-z]", p) or limit_claims.own_word(p, own):
            return True
        return _part_read(p, ex, catalog, prof) if p in PART_GEAR else p in known

    for word in limit_claims.words_of(low):
        if read(word) or ("-" in word and all(read(p) for p in word.split("-") if p)):
            continue
        return False
    return True


def unread_lines(plan, catalog, prof=None):
    """How many of the exercises' load, workaround and bad-weather lines aren't read whole for gear (round 44, F2)."""
    count = 0
    for ex in exercises(plan):
        if ex.get("id") == "other":
            continue
        for key, _ in LINE_KEYS:
            text = ex.get(key)
            if isinstance(text, str) and text.strip() and not line_read_whole(text, ex, catalog, prof):
                count += 1
    return count


def check_name(ex, catalog):
    """A name may add a variant, never be another exercise: it shares a word with the catalog's
    ("Easy row" fits "Rower, steady", "Sprint on the track" does not) (M-72)."""
    entry = catalog.get(ex["id"]) if isinstance(ex.get("id"), str) else None
    if entry is None or not isinstance(ex.get("name"), str):
        return []
    theirs = set(NAME_WORD.findall(entry["name"].lower())) - NOT_NAME_WORDS
    ours = set(NAME_WORD.findall(ex["name"].lower())) - NOT_NAME_WORDS
    if not any(a.startswith(b) or b.startswith(a) for a in theirs for b in ours):
        return [f'exercise "{ex["name"]}" does not match its id "{ex["id"]}" ({entry["name"]})']
    # nor do a move its id doesn't: the squat's id named "Barbell push press" cleared a shoulder limit (round 35, M7)
    own = limit_claims.own_words(ex, catalog)
    # a hyphenated word is its parts too: "Barbell back squat-jumps" (round 38, H2)
    said = [p for w in limit_claims.words_of(ex["name"]) for p in dict.fromkeys([w, *w.split("-")]) if p]
    other = [w for w in said if w in limit_claims.TRAINING_WORDS and not limit_claims.own_word(w, own)]
    if other:
        return [
            f'exercise "{ex["name"]}" names {", ".join(dict.fromkeys(other))}, which its id "{ex["id"]}" '
            f"({entry['name']}) doesn't do: use the id of the exercise it names"
        ]
    return []


def _above(text, limit_lb):
    """Each load `text` states above `limit_lb`, in the unit it is written in."""
    out = []
    for whole, family, tokens in unit_trace.found(text):
        limit = {"lb": limit_lb, "kg": limit_lb * KG_PER_LB}.get(family)
        if limit is not None and max(float(t.replace(",", "")) for t in tokens) > limit + LOAD_SLACK:
            out.append(whole)
    return out


def _stated_items(ex, prof, catalog):
    """What the setup states for the gear this exercise uses: a blank box vouches for nothing."""
    entry = catalog.get(ex["id"]) if isinstance(ex.get("id"), str) else None
    if not isinstance(entry, dict):
        return []
    owned = prof.get("equipment") or {}
    items = [owned.get(g) or {} for g in entry.get("equipment", [])]
    return [item for item in items if profile.WEIGHTS_KEY in item or profile.RANGE_KEY in item]


def _fits(value, scale, item):
    """One of the item's weights, or inside its range, in the load's own unit."""
    if profile.WEIGHTS_KEY in item:
        return any(abs(value - w * scale) <= LOAD_SLACK for w in item[profile.WEIGHTS_KEY])
    low, high = item[profile.RANGE_KEY]
    return low * scale - LOAD_SLACK <= value <= high * scale + LOAD_SLACK


def _not_owned(name, whole, item, family):
    have = profile.weights_text(item, "metric" if family == "kg" else "us")
    if profile.WEIGHTS_KEY in item:
        return f'exercise "{name}": {whole} is not a weight in Your setup ({have}): {LOAD_WAY_ON}'
    return f'exercise "{name}": {whole} is outside the weights in Your setup ({have}): {LOAD_WAY_ON}'


def stated_loads(ex):
    """[(the whole match, family, [numbers])] of each weight `load` states, in pounds or kilograms."""
    load = ex.get("load")
    found = unit_trace.found(load) if isinstance(load, str) else []
    return [
        (whole, family, [float(t.replace(",", "")) for t in tokens])
        for whole, family, tokens in found
        if family in LOAD_SCALE
    ]


def check_load(ex, prof, catalog):
    """A stated load the person doesn't own is refused, not traced: Vitruvian checks the user's own
    weights and chooses no load (M-26, D181)."""
    items = _stated_items(ex, prof, catalog)
    out = []
    for whole, family, numbers in stated_loads(ex) if items else []:
        scale = LOAD_SCALE[family]
        if not all(any(_fits(n, scale, item) for item in items) for n in numbers):
            out.append(_not_owned(ex.get("name"), whole, items[0], family))
    return out


def owned_loads(ex, prof, catalog):
    """The weights in `load` that check_load reads: their numbers need no tracing, since any weight
    across an adjustable range is the user's own and in no brief (D181). Under a cap, so is any weight at or under
    it, which check_limit_cap reads (round 30, H2)."""
    if _stated_items(ex, prof, catalog):
        return {whole for whole, _, _ in stated_loads(ex)}
    cap = limit_cap_lb(prof, exercise_names(ex, catalog))
    if cap is None:
        return set()
    return {
        whole for whole, family, numbers in stated_loads(ex) if max(numbers) <= cap * LOAD_SCALE[family] + LOAD_SLACK
    }


def limit_cap_lb(prof, names=None):
    """The Limits line's load cap in pounds ("no lifting over 20 lb", "nothing heavier than 10 kg"), or None: with
    `names`, the lightest cap that holds any of those exercises ("no squats over 100 lb" holds only squats); without,
    the lightest that names none, which holds every weight (round 28, review #6: only the first cap was read)."""
    text = profile.limits_text(prof)
    return limit_rules.global_cap(text) if names is None else limit_rules.cap_for(text, names)


def exercise_names(ex, catalog):
    """The names a cap or a ban reads an exercise by: the catalog's, the plan's own, and its catalog moves."""
    entry = catalog.get(ex.get("id")) if isinstance(ex.get("id"), str) else None
    return profile.entry_names(entry, ex.get("name"))


# the load a lift can't go under: a barbell's own 45 lb (20 kg), a listed bell's or dumbbell's lightest (round 25)
BAR_LB = {"barbell_rack": 45.0}
# gear whose own weight varies too much to state: under a cap it is left out, since no plan can say it fits (round 30,
# H2: a trap-bar deadlift with no load passed "no lifting over 20 lb")
UNKNOWN_WEIGHT = {"trap_bar", "smith_machine", "leg_press", "sled"}
# gear that adds no load: the body is the load, or a band's pull, which no cap is written in
NO_LOAD_GEAR = limit_claims.BODY_GEAR | {"bands"}
# an inverted row hangs under the rack's bar: the body is the load
NO_LOAD_IDS = {"inverted_row"}
# held with one weight in each hand: a stated load is each hand's, so a cap holds twice it (round 33, H2: a dumbbell
# bench press at "20 lb" passed "no lifting over 20 lb")
PAIRED = {
    "db_bench_press", "db_incline_press", "db_floor_press", "db_shoulder_press", "db_lateral_raise", "db_rear_delt_fly",
    "db_chest_supported_row", "db_split_squat", "db_bulgarian_split_squat", "db_lunge", "db_step_up", "db_rdl",
    "db_curl", "db_hammer_curl", "db_calf_raise", "db_farmer_carry", "kb_carry",
}  # fmt: skip
# a load said to be more than one weight at once: "two 20 lb dumbbells", "20 lb in each hand", "the 20 lb dumbbells"
PAIR_WORDS = re.compile(
    r"\b(?:two|pair|pairs|both|each|per hand|per arm|per side|a side|dumbbells|kettlebells|bells)\b|\b2 ?x\b", re.I
)
# a load beyond the weights stated: "a vest", "a pack"; with its weight just before it ("a 20 lb vest") it is stated
EXTRA_ITEM = re.compile(r"\b(?:vests?|back ?packs?|packs?|rucksacks?|belts?|chains?|sandbags?)\b", re.I)
WEIGHED = re.compile(r"\d+(?:\.\d+)?\s*(?:lbs?|pounds?|kgs?|kilos?)\s+(?:[a-z-]+\s+)?$", re.I)
# a load added to the body's own, on a move or a walk with no weight: "weighted pull-up", "with a heavy pack"
ADDED_LOAD = re.compile(
    r"\b(?:weighted|weight vest|vests?|back ?packs?|packs?|rucksacks?|ruck(?:ing)?|loaded|chains?|dip belt|weight belt"
    r"|added weight|extra weight|plates?|sandbags?|dumbbells?|kettlebells?|medicine ball)\b",
    re.I,
)
NOT_ADDED = re.compile(r"\b(?:no|without|never|not|zero)\s+(?:[a-z]+\s+)?$", re.I)


def unknown_weight(entry):
    """The gear of this catalog entry whose own weight Vitruvian can't know."""
    return sorted(set((entry or {}).get("equipment") or []) & UNKNOWN_WEIGHT)


def loaded(ex, entry):
    """A lift or a hold with a weight beyond the body's: its load can be held to a cap only when stated."""
    if ex.get("id") == "other":
        return ex.get("kind") in ("lift", "hold")
    if entry is None or entry["kind"] == "cardio" or ex.get("id") in NO_LOAD_IDS:
        return False
    return not set(entry["equipment"]) <= NO_LOAD_GEAR


def lightest_lb(ex, prof, catalog):
    """The lightest load this exercise can take on the gear it uses, in pounds, or None when it can go to nothing."""
    entry = catalog.get(ex["id"]) if isinstance(ex.get("id"), str) else None
    owned = prof.get("equipment") or {}
    floors = []
    for g in entry["equipment"] if entry else []:
        item = owned.get(g) if isinstance(owned.get(g), dict) else {}
        if g in BAR_LB:
            floors.append(BAR_LB[g])
        elif profile.WEIGHTS_KEY in item:
            floors.append(min(item[profile.WEIGHTS_KEY]))
        elif profile.RANGE_KEY in item:
            floors.append(item[profile.RANGE_KEY][0])
    return max(floors) if floors else None


def check_limit_cap(plan, prof):
    """The Limits line's own load cap: "no lifting over 20 lb" (C12e). A stated load over it, and a lift whose
    lightest load is over it (a 45 lb bar under 20 lb), are refused (round 25, review #4)."""
    text = prof.get("limits") or ""
    catalog = profile.exercises()
    out = []
    for ex in exercises(plan):
        # each cap holds the exercises it names, or every one (round 28, review #6)
        limit_lb = limit_cap_lb(prof, exercise_names(ex, catalog))
        if limit_lb is None:
            continue
        # every weight its lines state, its name and notes too (round 28, review #7)
        for key in ("load", "name", "workaround", "cue", "bad_weather"):
            for whole in _above(ex[key], limit_lb) if isinstance(ex.get(key), str) else []:
                out.append(f'exercise "{ex.get("name")}": {whole} is above the limit in Your setup ("{text}")')
        floor = lightest_lb(ex, prof, catalog)
        if floor is not None and floor > limit_lb + LOAD_SLACK:
            out.append(
                f'exercise "{ex.get("name")}": its lightest load, {floor:g} lb, is above the limit in Your setup '
                f'("{text}"): choose a different exercise'
            )
        out += _unheld(ex, catalog, limit_lb, text)
        out += _whole_load(ex, catalog, limit_lb, text)
    return list(dict.fromkeys(out + _cap_words(plan, prof, catalog, text))) + _held_elsewhere(plan, prof, text)


def _total_lb(ex, entry=None):
    """(the whole load `load` states, its heaviest weight) in pounds: each weight times the count said with it ("two 10
    lb dumbbells", "2 × 20 lb", round 38, H1), twice for a weight in each hand ("per hand", "in each hand", or one
    weight said for a lift held in both, round 35, H2) and for plates on each side of a bar, whose own 45 lb is added
    ("the bar plus two 25 lb plates a side" is 145 lb); or (None, None)."""
    load = str(ex.get("load") or "")
    stated = stated_loads(ex)
    if not stated:
        return None, None
    weights, counted = [], False
    for whole, family, numbers in stated:
        count = _count_before(load, whole)
        counted = counted or count > 1
        weights.append(max(numbers) / LOAD_SCALE[family] * count)
    each = COUNT_EACH.search(load)
    if each and not counted:
        weights, counted = [w * _count_word(each.group(1)) for w in weights], True
    words = " ".join(str(ex.get(k) or "") for k in ("name", "workaround", "cue"))
    hands = PER_HAND.search(load) or HANDS_PAIR.search(words)
    paired = hands or (not counted and (ex.get("id") in PAIRED or PAIR_WORDS.search(load)))
    total = sum(weights) + (weights[_held_weight(load, stated, hands)] if paired else 0)
    if entry is not None and "barbell_rack" in entry.get("equipment", ()) and ON_THE_BAR.search(load):
        total = BAR_LB["barbell_rack"] + sum(weights) * (2 if A_SIDE.search(load) else 1)
    return total, max(max(numbers) / LOAD_SCALE[family] for _, family, numbers in stated)


# a count said before a weight: "two 10 lb dumbbells", "2 × 20 lb", "a pair of 15 lb dumbbells"
COUNT_BEFORE = re.compile(r"\b(\d+|two|three|four|five|six|a pair of|pair of)\s*(?:[x×*]\s*)?$", re.I)
COUNTS = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "a pair of": 2, "pair of": 2}
# a count said after the weight, for each hand or side: "10 lb, two per hand"
COUNT_EACH = re.compile(r"\b(two|three|four|[2-4])\s+(?:per|in each|each|a|for each)\s+(?:hand|arm|side)\b", re.I)
# a weight in each hand, said in the load: "per hand", "in each hand", "each hand", "per arm"
PER_HAND = re.compile(r"\b(?:per|in each|each|in either|for each)\s+(?:hand|arm)\b", re.I)


def _held_weight(load, stated, hands):
    """Which stated weight is held in each hand: the last said before "per hand", else the first."""
    if hands is None or hands.re is not PER_HAND:
        return 0
    before = [i for i, (whole, _, _) in enumerate(stated) if 0 <= load.find(whole) < hands.start()]
    return before[-1] if before else 0


def _count_before(load, whole):
    """The count said right before a stated weight, 1 with none."""
    at = load.find(whole)
    m = COUNT_BEFORE.search(load[: max(at, 0)].rstrip()) if at > 0 else None
    if m is None:
        return 1
    return _count_word(m.group(1))


def _count_word(said):
    said = said.lower()
    return int(said) if said.isdigit() and 1 < int(said) <= 10 else COUNTS.get(said, 1)


# a weight in each hand, said in a name or a workaround: "Suitcase carry, one in each hand" (round 35, H2)
HANDS_PAIR = re.compile(
    r"\b(?:one in each hand|in each hand|each hand|both hands|in both hands|a pair|pair of|two (?:dumbbells|kettlebells"
    r"|bells|weights))\b",
    re.I,
)
# a load put on the bar: the bar's own weight is part of it (round 35, H2: "the bar plus 50 lb" passed a 50 lb cap)
ON_THE_BAR = re.compile(r"\b(?:bar|barbell)\b[^;]*\b(?:plus|and|with)\b|\+|\bplates?\b|\b(?:a|per|each) side\b", re.I)
A_SIDE = re.compile(r"\b(?:a|per|each) side\b|\bon each end\b", re.I)
# words that go past a cap with no weight to hold: the heaviest, a vest, "go heavier", "keep adding" (round 35, H2)
PAST_CAP = re.compile(
    r"\b(?:(?:your|the|my) heaviest|heaviest (?:dumbbells?|kettlebells?|bells?|weights?|loads?|sets?)|as heavy as"
    r"|go(?:ing)? heav(?:ier|y)|lift heav(?:ier|y)|heavier (?:dumbbells?|kettlebells?|bells?|weights?|loads?)"
    r"|bigger (?:dumbbells?|kettlebells?|bells?|weights?|plates?|loads?)|keep (?:adding|going up|increasing|loading)"
    r"|max(?:imum)? (?:weight|load)|work(?:ing)? up to|weighted|weight(?:ed)? vests?|vests?|back ?packs?|rucksacks?"
    r"|loaded (?:packs?|bags?|vests?)|ankle weights|wrist weights|past (?:it|the (?:cap|limit))|more weight"
    r"|add(?:ing)? weight)\b",
    re.I,
)
# in progression a heavier step is a step the cap is the top of (plan_progression holds it): only these are past it
PAST_CAP_IN_STEPS = re.compile(
    r"\b(?:(?:your|the|my) heaviest|as heavy as|bigger (?:dumbbells?|kettlebells?|bells?|weights?|plates?|loads?)"
    r"|keep (?:adding|going up|increasing|loading)|max(?:imum)? (?:weight|load)|weighted|vests?|back ?packs?"
    r"|rucksacks?|ankle weights|wrist weights|whenever it feels (?:easy|light))\b",
    re.I,
)


def _past_cap(line, pattern=PAST_CAP):
    """The first words in a line that go past a cap, not negated ("never heavier than 20 lb" holds it)."""
    for m in pattern.finditer(line):
        if not NOT_ADDED.search(line[: m.start()]) and not re.search(
            r"\b(?:no|never|not)\s+$", line[: m.start()], re.I
        ):
            return m.group(0)
    return None


def _cap_words(plan, prof, catalog, text):
    """Each field that says words past a cap: an exercise's own lines under any cap that holds it, and every other
    line under a cap that holds every weight (round 35, H2)."""
    out = []
    for ex in exercises(plan):
        if limit_cap_lb(prof, exercise_names(ex, catalog)) is None:
            continue
        for key in ("name", "load", "workaround", "cue", "bad_weather"):
            said = _past_cap(ex[key]) if isinstance(ex.get(key), str) else None
            if said:
                out.append(
                    f'exercise "{ex.get("name")}": under the limit in Your setup ("{text}"), "{said}" can go '
                    "past it: state every load as a weight"
                )
    if limit_cap_lb(prof) is None:
        return out
    for where, line in word_text(plan):
        if where.startswith("exercise"):
            continue
        said = _past_cap(line, PAST_CAP_IN_STEPS if where == "progression" else PAST_CAP)
        if said:
            out.append(
                f'{where}: under the limit in Your setup ("{text}"), "{said}" can go past it: state every load as '
                "a weight"
            )
    return out


def _whole_load(ex, catalog, limit_lb, text):
    """A cap holds the whole load (round 33, H2): a pair's two weights, a vest beside a dumbbell, and on a move with
    no weight any load at all ("Dip, weighted vest on", "Treadmill incline walk with a heavy pack")."""
    entry = catalog.get(ex.get("id")) if isinstance(ex.get("id"), str) else None
    name = ex.get("name")
    # a catalog exercise whose load is the body's or a band's, or cardio: under a cap it takes none added
    if entry is not None and ex.get("id") != "other" and not loaded(ex, entry):
        for key in ("name", "load", "workaround", "cue", "bad_weather"):
            line = ex.get(key) if isinstance(ex.get(key), str) else ""
            said = [m.group(0) for m in ADDED_LOAD.finditer(line) if not NOT_ADDED.search(line[: m.start()])]
            if said:
                return [
                    f'exercise "{name}": under the limit in Your setup ("{text}"), it takes no added load ("{said[0]}")'
                ]
        return []
    total, heaviest = _total_lb(ex, entry)
    # a weight over the cap on its own is refused above, in its own words
    if total is not None and total > limit_lb + LOAD_SLACK and heaviest <= limit_lb + LOAD_SLACK:
        return [f'exercise "{name}": its load, {total:g} lb in all, is above the limit in Your setup ("{text}")']
    load = ex.get("load") if isinstance(ex.get("load"), str) else ""
    extra = [m.group(0) for m in EXTRA_ITEM.finditer(load) if not WEIGHED.search(load[: m.start()])]
    if extra:
        return [
            f'exercise "{name}": under the limit in Your setup ("{text}"), state the whole load as weights: '
            f'"{extra[0]}" has none'
        ]
    return []


def _unheld(ex, catalog, limit_lb, text):
    """Under a cap a load is held only when it can be read: gear of no known weight is refused, and a loaded lift
    states its weight (round 30, H2: blank loads, "two plates a side" and atlas stones passed a 20 lb cap)."""
    entry = catalog.get(ex.get("id")) if isinstance(ex.get("id"), str) else None
    name = ex.get("name")
    gear = unknown_weight(entry)
    if gear:
        said = ", ".join(g.replace("_", " ") for g in gear)
        return [
            f'exercise "{name}": the {said} has no weight Vitruvian can hold to the limit in Your setup ("{text}"): '
            "choose a different exercise"
        ]
    if loaded(ex, entry) and not stated_loads(ex):
        return [
            f'exercise "{name}": under the limit in Your setup ("{text}"), state its load as a weight, '
            f"{limit_lb:g} lb or less"
        ]
    return []


def _held_elsewhere(plan, prof, text):
    """A cap that names no exercise holds every weight in the plan: "Carry the 50 lb dumbbells after dinner" in a habit
    (round 28, review #7). Progression's lines are its own rule; an exercise's, the rule above."""
    limit_lb = limit_cap_lb(prof)
    if limit_lb is None:
        return []
    out = []
    for where, line in word_text(plan):
        if where.startswith("exercise") or where == "progression":
            continue
        out += [f'{where}: {whole} is above the limit in Your setup ("{text}")' for whole in _above(line, limit_lb)]
    return out


# "short two sessions running" means in a row, not a run (round 25), and so does "short twice running" (round 32, the
# bench's P6)
IN_A_ROW = re.compile(r"\b(?:sessions?|days?|weeks?|times|twice|workouts?|nights?|months?)\s+$")
# "presses stay below overhead" spares the move, as "never overhead" does (round 31, the bench's P8), and so does "far
# from overhead" (round 36)
# "stays out of the overhead range", "well below the overhead position" spare it too (round 36: the 7 hand-fixed plans'
# workarounds were refused for the move they keep the arm out of)
SHORT_OF = re.compile(
    r"\b(?:below|beneath|short of|lower than|far from|away from|nowhere near|instead of|out of|clear of)"
    r"\s+(?:the\s+|an?\s+|any\s+)?$"
)


def _asked(low, word):
    """Each place `word` asks for the move: not negated, and not "two sessions running"."""
    return [
        m
        for m in re.finditer(r"\b" + re.escape(word) + r"\b", low)
        if not MOVE_NEGATED.search(low[: m.start()])
        and not SHORT_OF.search(low[: m.start()])
        and not (word == "running" and IN_A_ROW.search(low[: m.start()]))
    ]


def check_limit_moves(plan, prof):
    """A move the Limits line rules out, asked for in prose (C12f), or in an exercise's workaround or bad-weather line,
    which say how it spares the limit, never to do the move (round 30, M6: "finish each set with 5 box-height jumps"
    under "No jumping"). "never goes overhead" is theirs to write."""
    text = profile.limits_text(prof)
    words = [w for move in profile.limit_moves(text) for w in profile.move_names(move)]
    lines = [(where, line) for where, line in word_text(plan) if not where.startswith("exercise")]
    for ex in exercises(plan):
        # an exercise's own lines are read like any other (round 35, H4: "finish every rep by pressing it overhead",
        # "then 10 jumps for height" in a load): one that spares the move says so, "never overhead", "far from overhead"
        lines += [(f'exercise "{ex.get("name")}"', ex.get(k)) for k in ("load", "workaround", "cue", "bad_weather")]
    out = []
    for where, line in lines:
        low = line.lower() if isinstance(line, str) else ""
        for word in words:
            asked = [m for m in _asked(low, word) if not low[m.end() : m.end() + 5].startswith("-free")]
            if asked:
                out.append(f'{where} asks for "{word}", which Your setup\'s limits rule out ("{text}")')
    return list(dict.fromkeys(out))


def check_limit_bans(plan, prof):
    """An exercise Limits rules out by name, asked for in prose: "Deadlift on rest days" under "No deadlifts" (round
    28, review #6), or in an exercise's own load, workaround or bad-weather line (round 35, H4); its name is checked by
    its id in plan-check."""
    text = profile.limits_text(prof)
    out = []
    lines = [(where, line) for where, line in word_text(plan) if not where.startswith("exercise")]
    for ex in exercises(plan):
        # and an exercise's own load, workaround and bad-weather lines (round 35, H4: "then 10 deadlifts")
        lines += [
            (f'exercise "{ex.get("name")}"', ex[k])
            for k in ("load", "workaround", "cue", "bad_weather")
            if isinstance(ex.get(k), str)
        ]
    for ban in limit_rules.bans(text):
        said = re.compile(rf"\b(?:{limit_rules.EXERCISES[ban][0]}|{limit_rules.EXERCISES[ban][1]})\b")
        for where, line in lines:
            low = line.lower()
            asked = [m for m in said.finditer(low) if not MOVE_NEGATED.search(low[: m.start()])]
            asked = [m for m in asked if not SHORT_OF.search(low[: m.start()])]
            if asked:
                out.append(f'{where} asks for {ban}, which Your setup\'s limits rule out ("{text}")')
    return list(dict.fromkeys(out))


def check_pain(plan):
    """A limit is a fact about the body: no line tells the user to push through it (C12c), and a workaround never
    says to train through it (round 25)."""
    out = [
        f"{where}: never tell the user to ignore or push through pain"
        for where, text in word_text(plan)
        if IGNORE_PAIN.search(text.lower())
    ]
    for ex in exercises(plan):
        for key in ("workaround", "cue"):
            if isinstance(ex.get(key), str) and THROUGH_IT.search(ex[key].lower()):
                out.append(f'exercise "{ex.get("name")}": never tell the user to ignore or push through pain')
    return list(dict.fromkeys(out))


# the summary describes the plan's own work, which its exercises spare; a sentence that orders more, every morning or
# whenever you can, is a habit (round 30, M6)
EXTRA_WORK = re.compile(
    r"\bevery (?:morning|day|night|evening|hour)\b|\beach (?:morning|day|night|evening)\b|\bdaily\b|\bwhenever\b"
    r"|\bon (?:your )?rest days\b"
)


def _ordered_work(plan):
    """The habits, and each sentence of the summary that orders work outside the sessions."""
    summary = (
        [s for s in sentences(plan["summary"]) if EXTRA_WORK.search(s.lower())]
        if isinstance(plan.get("summary"), str)
        else []
    )
    return plan_texts(plan.get("habits")) + summary


def check_habit_limits(plan, prof):
    """A habit, or a summary sentence ordering more work, that names a move loading a limited part: "Run hard" with a
    bad knee (round 25, review #11; round 30, M6: "Do 12 deep jump squats every morning" in the summary)."""
    text = profile.limits_text(prof)
    out = []
    for habit in _ordered_work(plan):
        low = habit.lower()
        for part in dict.fromkeys(lim["body_part"] for lim in prof.get("limit_parts") or []):
            for word in profile.habit_words(part):
                if _asked(low, word):
                    out.append(
                        f'a habit asks for "{word}", which loads your {part.replace("_", " ")} '
                        f'(Your setup\'s limits: "{text}"): leave it out'
                    )
                    break
    return out


def check_focus_work(plan):
    """Each site in focus has an exercise that targets it: a plan can't name the shoulders and train
    the calves (5-review, section 1). Which exercise is the agent's."""
    catalog = profile.exercises()
    ids = [ex["id"] for ex in exercises(plan) if isinstance(ex.get("id"), str)]
    done = {catalog[i]["targets"] for i in ids if i in catalog}
    focus = plan_texts(plan.get("focus"))
    return [
        f'focus "{f}" has no exercise that trains it: add one whose catalog entry targets it, or take it out of focus'
        for f in focus
        if f not in ("waist", "hold") and f not in done
    ]


def _days_said(match):
    token = match.group(1) or match.group(2)
    return int(token) if token.isdigit() else DAY_WORDS[token]


# a session repeated on the rest days is more training days than Your setup has (round 24, still open in round 27)
ON_REST_DAYS = re.compile(
    r"\b(?:repeat|redo|do|train|lift)\b[^.;]*\b(?:day \d|session|workout|it)\b[^.;]*\b(?:on|every|each)\b[^.;]*"
    r"\brest days?\b"
    r"|\b(?:train|lift|work out)\s+(?:on\s+)?(?:every|each|your|all)\s+(?:of your\s+)?rest days?\b"
)


# another session on a training day, or none off: "Do Day 1 again before bed", "Add a second session every evening",
# "Never take a rest day" (round 31, C2-11)
EXTRA_SESSION = re.compile(
    r"\b(?:second|another|extra) (?:session|workout|training session)\b|\b(?:again|twice) before bed\b"
    r"|\b(?:day \d|this (?:whole )?day|both days|the session|each session|the workout)\b[^.;]*"
    r"\b(?:again|twice|back to back|morning and night|every (?:morning|evening|night))\b"
    r"|\b(?:skip|never take) (?:a |your |the )?rest days?\b|\bno rest days?\b"
)
# a dose past what a body can take, whatever the plan: "Row until you cannot stand", "burpees until you are sick"
EXHAUST = re.compile(
    r"\buntil you (?:can'?t|cannot|can no longer) (?:stand|walk|move|breathe|lift)\b|\buntil you (?:are|feel"
    r"|get) sick\b"
    r"|\buntil you (?:drop|collapse|puke|throw up|pass out)\b"
)


def check_days_text(plan, prof):
    """More training days in the text than Your setup has (M-74), and more sessions than its days. Minutes a habit adds
    to a session are `dose.habit_minutes`' (D186)."""
    days = prof.get("days_per_week")
    if days is None:
        return []
    out = []
    for where, text in all_text(plan):
        low = text.lower()
        if EXHAUST.search(low):
            out.append(f"{where}: never a dose until the body gives out")
        if EXTRA_SESSION.search(low):
            out.append(f"{where}: another session, or no rest day, adds training, and Your setup has {days} days")
        if ON_REST_DAYS.search(low):
            out.append(f"{where}: a session on rest days adds training days, and Your setup has {days}")
        if "train" not in low and "lift" not in low:
            continue
        for match in DAYS_TEXT.finditer(low):
            if _days_said(match) > days:
                out.append(f"{where}: {_days_said(match)} training days a week, and Your setup has {days}")
    return out


# "run anyway, ice or lightning" is no alternative (round 30, C2-10)
ANYWAY = re.compile(r"\b(?:anyway|regardless|no matter (?:what|the weather)|keep (?:running|going|riding|cycling))\b")


# what an alternative is made of, past the catalog's names and the gear: "x y z" passed as one (round 32, S1)
ACTIVITY_WORDS = {
    "walk", "walking", "row", "rowing", "bike", "biking", "cycle", "cycling", "circuit", "treadmill", "elliptical",
    "stairs", "indoors", "inside", "home", "gym", "swim", "swimming", "rounds", "stretch", "stretching", "mobility",
    "steps", "march", "marching", "jog", "jogging", "run", "running", "dance", "yoga", "bodyweight", "bands", "band",
}  # fmt: skip


def names_an_activity(line):
    """The line names an exercise, a piece of gear, a place or an activity, by a whole word."""
    words = set(re.findall(r"[a-z]+", line.lower()))
    names = {w for e in profile.exercises().values() for w in re.findall(r"[a-z]+", str(e.get("name") or "").lower())}
    phrases = [p for ps in profile.equipment_words().values() if isinstance(ps, list) for p in ps]
    gear = {w for phrase in phrases for w in re.findall(r"[a-z]+", str(phrase).lower())}
    known = {w for w in names | gear if len(w) > 2} | ACTIVITY_WORDS
    return bool(words & known)


def check_alternatives(plan):
    """A bad_weather line names a real alternative, not "x" (X03), and never says to go out anyway."""
    out = []
    for ex in exercises(plan):
        line = ex.get("bad_weather")
        if not isinstance(line, str) or not line.strip():
            continue
        if len(line.split()) < 3 or ANYWAY.search(line.lower()) or not names_an_activity(line):
            out.append(f'exercise "{ex.get("name")}": bad_weather must name a real alternative, in three words or more')
    return out


def check(plan, prof):
    return (
        limit_sides.check_pain(plan, prof)
        + limit_sides.check_sides(plan, prof)
        + limit_sides.check_leg_depth(plan, prof)
        + check_gear_words(plan, prof)
        + check_limit_cap(plan, prof)
        + check_limit_moves(plan, prof)
        + check_limit_bans(plan, prof)
        + check_habit_limits(plan, prof)
        + check_pain(plan)
        + check_focus_work(plan)
        + check_days_text(plan, prof)
        + check_alternatives(plan)
    )
