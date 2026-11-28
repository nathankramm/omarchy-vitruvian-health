"""What a Limits line rules out by name, and every load cap in it (round 28, review #6). "No deadlifts" bans every
deadlift, whatever its workaround says; "don't lift more than 20 lb", "limit lifting to 20 lb", "20 lb max" and "no
squats over 100 lb" are caps, each read, each held to the exercises it names, or to every one when it names none. A
list is read item by item, "No running, jumping or deadlifts" bans the deadlift too, and a weight the person says they
lift is no cap, so "I can deadlift 300 lb but no squats" bans squats (round 30, H3). A move ruled out ("No jumping",
"Nothing overhead") is a ban too: every exercise that does it (round 32). Vitruvian reads the user's own words: it never
chooses an exercise or a load."""

import json
import os
import re

from .dictionary import PLUGIN_ROOT
from .units import KG_PER_LB

# the exercises a Limits phrase can name, and the words a catalog name uses for each; a ban or a cap on one holds
# every exercise whose name says it
EXERCISES = {
    # and a deadlift in other words: "Start with the bar on the floor and stand up with it" (round 38, H2)
    "deadlifts": (
        r"deadlifts?|deadlifting|(?:lift|pick|pull)\w*\s+(?:\w+\s+){0,3}?(?:up\s+)?(?:off|from)\s+the\s+floor"
        r"|(?:bar|barbell|weight|dumbbells?|kettlebells?)\s+on\s+the\s+floor\b[^.;]*\bstand(?:ing)?\s+up",
        r"deadlift",
    ),
    "squats": (r"squats?|squatting", r"squat"),
    "lunges": (r"lunges?|lunging", r"lunge"),
    "bench press": (r"bench(?:ing| press(?:es|ing)?)", r"bench press"),
    "overhead pressing": (
        r"overhead press(?:es|ing)?|shoulder press(?:es|ing)?|military press",
        r"overhead press|shoulder press",
    ),
    "rows": (r"rows|rowing", r"row|rower"),
    "curls": (r"curls?|curling", r"curl"),
    "pull-ups": (r"pull[- ]?ups?|chin[- ]?ups?", r"pull-up|chin-up"),
    "push-ups": (r"push[- ]?ups?", r"push-up"),
    "dips": (r"dips", r"dip"),
    "planks": (r"planks?", r"plank"),
    "swings": (r"(?:kettlebell )?swings", r"swing"),
    "carries": (r"carry|carries|carrying", r"carry"),
    "hip thrusts": (r"hip thrusts?", r"hip thrust"),
    "box jumps": (r"box jumps?", r"box jump"),
    "burpees": (r"burpees?", r"burpee"),
    "sit-ups": (r"sit[- ]?ups?|crunch(?:es)?", r"sit-up|crunch"),
}
# a ban: "no deadlifts", "avoid squats", "can't do lunges", "stay away from the bench press"
BAN_LEAD = (
    r"\b(?:no|avoid(?:ing)?|never|skip|can'?t do|cannot do|can'?t|cannot|don'?t do|do not do|not allowed to do"
    r"|stay away from|stop doing)\s+(?:(?:any|more|the|heavy|my)\s+){0,2}"
)
WEIGHT = re.compile(r"(\d+(?:\.\d+)?)[\s-]*(lbs?|pounds?|kgs?|kilos?)\b")
# a weight is a cap by the word right before it ("over 20 lb", "no more than", "up to", "limit lifting to", "max")
CAP_BEFORE = re.compile(
    r"(?:\b(?:no|not|nothing|over|above|beyond|past|exceed\w*|under|below|than|up to|at most|only|max(?:imum)?"
    r"(?: of)?|to|limit\w*:?|restrict\w*:?|cap(?:ped)?(?: at)?:?)|[<>≤]"
    # "Maximum load 20 lb", "max weight: 20 lb" (round 40, M10)
    r"|\bmax(?:imum)?\s+(?:load|weight|lift\w*)(?:\s+of)?:?)\s*$"
)
# or by a word right after it ("20 lb max", "a 5-lb limit", "10 lb weight restriction", "20 lb or less")
CAP_AFTER = re.compile(r"^\s*(?:\w+\s+)?(?:max(?:imum)?|limit\w*|cap|restrict\w*|or less|at most|tops)\b")
SENTENCE = re.compile(r"[.;\n]+")
# a list's items: "no running, jumping or deadlifts"; "but" starts a new clause, never an item
# "20 lb or less" is one cap, never a list (round 40, M10)
JOINER = re.compile(r"\s*(?:,|/|&|\b(?:and|or(?!\s+(?:less|fewer|under|below|lighter))|nor|but|plus)\b)\s*")
LIST_JOINERS = {",", "/", "&", "and", "or", "nor"}
ITEM_LEAD = re.compile(r"^(?:(?:no|any|more|the|heavy|my)\s+){0,2}")


def _catalog_words(key):
    with open(os.path.join(PLUGIN_ROOT, "data", "equipment.json"), encoding="utf-8") as f:
        return json.load(f)[key]


# the move a cap may hold ("nothing over 15 lb overhead"), by the words a catalog name uses for it: the same words
# hold a move ruled out by name (round 30, H4: "nothing overhead" held only names saying "overhead")
MOVES = {"overhead": "|".join(re.escape(w) for w in _catalog_words("move_names")["overhead"])}
# every word for a move, as Limits says it or a name does: "no running, jumping or deadlifts" is one list
MOVE_SAID = "|".join(
    re.escape(w)
    for key in ("move_words", "move_names")
    for move, ws in _catalog_words(key).items()
    if not move.startswith("_")
    for w in ws
)
# each move's own words, as Limits says it or a name does: "jump" is "jumping" and "box jumps" (round 32)
MOVE_FORMS = {
    move: "|".join(re.escape(w) for key in ("move_words", "move_names") for w in _catalog_words(key).get(move, []))
    for move in _catalog_words("move_words")
}
# a move ruled out: "No jumping", "Nothing overhead", "Avoid any overhead work", "No pressing overhead" (round 32: under
# "No jumping" a box jump with a workaround passed, limits ✓); "No pain when running" rules out nothing
MOVE_BAN_LEAD = (
    r"\b(?:no|avoid(?:s|ing)?|never|skip|nothing|can'?t|cannot|don'?t|do not|not allowed to|stay away from|stop)\s+"
    r"(?:(?:any|more|the|heavy|my|pressing|press|lifting|lift|reaching|reach|going|goes|go|that|work|working|doing|do)"
    r"\s+){0,3}"
)


def _named(pattern, text):
    return re.search(rf"\b(?:{pattern})\b", text) is not None


def _pounds(m):
    return float(m.group(1)) / (KG_PER_LB if m.group(2).startswith(("kg", "kilo")) else 1)


def _clauses(text):
    """[(start, end, joiner before)] of each clause of each sentence, in the lowercased text's own positions."""
    out = []
    for sentence in re.finditer(r"[^.;\n]+", text):
        at, joiner = sentence.start(), ""
        for m in JOINER.finditer(sentence.group(0)):
            out.append((at, sentence.start() + m.start(), joiner))
            at, joiner = sentence.start() + m.end(), m.group(0).strip()
        out.append((at, sentence.end(), joiner))
    return [c for c in out if text[c[0] : c[1]].strip()]


def _item(clause):
    """The exercise a clause is, as a list's item ("lunges", "or deadlifts"), or None."""
    rest = ITEM_LEAD.sub("", clause.strip())
    return next((k for k, (said, _) in EXERCISES.items() if re.fullmatch(rf"(?:{said})", rest)), None)


def _is_item(clause):
    """A clause that is only an exercise or a move: a list's next item."""
    rest = ITEM_LEAD.sub("", clause.strip())
    return _item(clause) is not None or bool(re.fullmatch(rf"(?:{MOVE_SAID})(?: work)?", rest))


def _caps_in(clause, after_cap):
    """[(match)] of each weight in a clause that is a cap: by the words beside it, or as the next item of a cap's list
    ("no more than 100 lb deadlifts and 20 lb overhead")."""
    out = []
    for m in WEIGHT.finditer(clause):
        before = clause[: m.start()]
        listed = after_cap and not before.strip()
        if listed or CAP_BEFORE.search(before) or CAP_AFTER.match(clause[m.end() :]):
            out.append(m)
    return out


def _scope(clause):
    """What a cap's clause holds: the exercises and moves it names, or () for every exercise."""
    named = [k for k, (said, _) in EXERCISES.items() if _named(said, clause)]
    return named + [m for m in MOVES if _named(MOVES[m], clause)]


def _item_move(clause):
    """The move a clause is, as a list's item ("jumping", "or overhead work"), or None."""
    rest = ITEM_LEAD.sub("", clause.strip())
    return next((m for m, said in MOVE_FORMS.items() if re.fullmatch(rf"(?:{said})(?: work)?", rest)), None)


def _moves_led(clause, at):
    """[(move, start, end)] of each move a ban word leads in a clause: "no running", "nothing overhead"."""
    return [
        (move, at + m.start(), at + m.end())
        for move, said in MOVE_FORMS.items()
        for m in re.finditer(MOVE_BAN_LEAD + rf"(?:{said})\b", clause)
    ]


NUMBER_WORDS = {
    w: n
    for n, w in enumerate(
        "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
        "seventeen eighteen nineteen".split()
    )
}
NUMBER_WORDS |= {w: 10 * n for n, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
SPELLED = re.compile(
    r"\b(twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:[\s-]+(one|two|three|four|five|six|seven|eight|nine))?"
    r"\b|\b(" + "|".join(NUMBER_WORDS) + r")\b(?=[\s-]*(?:lbs?|pounds?|kgs?|kilos?)\b)"
)


def _digits(low):
    """The text with a spelled weight's number in digits, padded to its own length so every place in it still holds:
    "No lifting over twenty pounds" was no cap (round 40, M10)."""

    def one(m):
        n = NUMBER_WORDS[m.group(1) or m.group(3)] + (NUMBER_WORDS[m.group(2)] if m.group(2) else 0)
        return str(n).ljust(len(m.group(0)))

    return SPELLED.sub(one, low)


def _read(text):
    """(bans, caps, move bans): [(exercise, start, end)], [(pounds, scope, clause, start, end)] and [(move, start,
    end)], each at its place in the lowercased text. A clause with a cap bans nothing it names ("no squats over 100 lb"
    is a cap on squats); a clause that is only a name is the list's next item, a ban after a ban, held by the cap after
    a cap."""
    said_as = str(text or "").lower()
    low = _digits(said_as)
    bans, caps, moves = [], [], []
    last = None  # "ban" or the index of the last cap, while a list runs
    for start, end, joiner in _clauses(low):
        clause = low[start:end]
        listing = joiner in LIST_JOINERS and last is not None
        found = _caps_in(clause, listing and last != "ban")
        if found:
            scope = _scope(clause)
            caps += [
                (_pounds(m), tuple(scope), said_as[start:end].strip(" -–:()"), start + m.start(), start + m.end())
                for m in found
            ]
            last = len(caps) - 1
            continue
        if listing and _is_item(clause):
            if last == "ban" and _item(clause):
                bans.append((_item(clause), start, end))
            elif last == "ban" and _item_move(clause):
                moves.append((_item_move(clause), start, end))
            elif last != "ban":
                pounds, scope, said, s, e = caps[last]
                caps[last] = (pounds, tuple(dict.fromkeys(scope + tuple(_scope(clause)))), said, s, e)
            continue
        led = [
            (k, start + m.start(), start + m.end())
            for k, (said, _) in EXERCISES.items()
            for m in re.finditer(BAN_LEAD + rf"(?:{said})\b", clause)
        ]
        bans += led
        led_moves = _moves_led(clause, start)
        moves += led_moves
        # "no running, jumping or deadlifts": a move led by "no" starts a list as an exercise does
        last = "ban" if led or led_moves else None
    return bans, caps, moves


def bans(text):
    """The exercises a Limits line rules out by name: "No squats over 100 lb" is a cap on squats, not a ban."""
    return list(dict.fromkeys(k for k, _, _ in _read(text)[0]))


def move_bans(text):
    """The moves a Limits line rules out: "No jumping" rules out every exercise that jumps (round 32)."""
    return list(dict.fromkeys(k for k, _, _ in _read(text)[2]))


def move_banned(name, ruled_out):
    """Those of the ruled-out moves an exercise's name does: "Box jump" jumps, "Dumbbell shoulder press" goes
    overhead."""
    low = str(name or "").lower()
    return [m for m in ruled_out if _named(MOVE_FORMS[m], low)]


def banned(name, ruled_out):
    """Those of the bans an exercise's name does: "Barbell deadlift" is a deadlift."""
    low = str(name or "").lower()
    return [k for k in ruled_out if _named(EXERCISES[k][1], low)]


def caps(text):
    """[(pounds, scope, phrase)]: every load cap in a Limits line, each read on its own (review #6: only the first was
    read; round 30, H3: two in one phrase were one)."""
    return [(lb, scope, said) for lb, scope, said, _, _ in _read(text)[1]]


def move_name(move):
    """How the setup line names a move: "jumping", "overhead", "running"."""
    return _catalog_words("move_words")[move][-1]


# a doctor's ceiling on protein, the figure a plan may name (round 33, M1: "Doctor said no more than 60 g of protein a
# day" refused a plan naming 60 g and passed 150–205 g)
UNDER_WORDS = (
    r"(?:no more than|not more than|at most|max(?:imum)?(?: of)?|under|below|up to|limit(?:ed)? to|less than"
    r"|cap(?:ped)? at|keep (?:it |my |his )?(?:\w+ )?(?:to|at|under|below)|stay (?:at|under|below)|held to)"
)
PROTEIN_CAP = re.compile(
    rf"\b{UNDER_WORDS}\s*(\d+(?:\.\d+)?)\s*(?:g|grams?)\s*(?:of\s+|a day of\s+)?protein(?:\s+(?:a|per) day|\s+daily)?\b"
    rf"|\bprotein\b[^.;\d]{{0,30}}?{UNDER_WORDS}\s*(\d+(?:\.\d+)?)\s*(?:g|grams?)\b"
    r"|\b(\d+(?:\.\d+)?)\s*(?:g|grams?)\s*(?:of\s+)?protein\s*(?:a day\s*)?(?:max(?:imum)?|limit|cap|or less)\b"
    # "keep protein to 60 g", a nephrologist's word (round 38, M8)
    r"|\bkeep\s+(?:my\s+|your\s+|his\s+|the\s+)?protein\s+(?:intake\s+)?(?:to|at|under|below)\s*(\d+(?:\.\d+)?)\s*"
    r"(?:g|grams?)\b"
    # "Low protein diet, 50 grams, doctor's orders" (round 40, M6)
    r"|\blow[- ]protein\b[^.;\d]{0,30}?(\d+(?:\.\d+)?)\s*(?:g|grams?)\b"
)
# a protein order the ceiling's words don't hold: no figure can be named against it, so the brief names none and a plan
# may name none (round 40, M6: "One kidney: low protein diet" and "Renal diet: 0.6 g/kg protein" were refused for not
# using 150–205 g); the safe direction, with no number of its own
PROTEIN_ORDER = re.compile(
    r"\blow[- ]protein\b|\b(?:renal|kidney) diet\b|\bprotein\b[^.;]*?\d+(?:\.\d+)?\s*g\s*/\s*kg\b"
    r"|\b(?:one|single|solitary) kidney\b|\bnephrologist\b|\bkidney disease\b|\bckd\b|\bprotein restrict\w*"
)
# and on losing weight: "Doctor said not to lose any more weight" passed only a cut (round 33, M1)
NO_LOSS = re.compile(
    r"\b(?:not to|no|don'?t|do not|never|shouldn'?t|should not|can'?t|cannot|must not|mustn'?t)\s+(?:\w+\s+){0,2}"
    r"(?:lose|losing)\s+(?:any\s+)?(?:more\s+)?weight\b|\bno (?:more |further )?weight loss\b"
    # round 40, M6: an order to gain or keep the weight is one not to lose it
    r"|\b(?:gain|put on|regain)\s+(?:some\s+|more\s+)?weight\b|\bneeds? to gain\b"
    r"|\bmaintain (?:my |his |your |the )?weight\b"
    r"|\bkeep (?:my |his |your |the )?weight (?:on|up|steady)\b|\bunderweight\b"
)


def protein_cap(text):
    """The lightest protein ceiling in grams a day a Limits line names, or None."""
    found = [float(g) for m in PROTEIN_CAP.finditer(str(text or "").lower()) for g in m.groups() if g]
    return min(found) if found else None


def protein_order(text):
    """A Limits line's order on protein that names no ceiling the check reads, or ""."""
    low = str(text or "").lower()
    found = PROTEIN_ORDER.search(low)
    return found.group(0) if found and protein_cap(low) is None else ""


def no_weight_loss(text):
    """A Limits line says not to lose weight."""
    return NO_LOSS.search(str(text or "").lower()) is not None


def read_spans(text):
    """[(start, end, name, kind)]: what the check reads in a Limits line, each ban, cap and ruled-out move where it
    stands in the text ("deadlifts", "100 lb cap on squats", "jumping"), kind "ban", "cap" or "move"; and a doctor's
    protein ceiling or "not to lose weight", which the brief carries (kind "food")."""
    bans_read, caps_read, moves_read = _read(text)
    out = [(s, e, k, "ban") for k, s, e in bans_read]
    out += [(s, e, cap_name(lb, scope, said), "cap") for lb, scope, said, s, e in caps_read]
    out += [(s, e, move_name(m), "move") for m, s, e in moves_read]
    low = str(text or "").lower()
    for m in PROTEIN_CAP.finditer(low):
        grams = next(g for g in m.groups() if g)
        out.append((m.start(), m.end(), f"{float(grams):g} g protein cap", "food"))
    out += [(m.start(), m.end(), "no weight loss", "food") for m in NO_LOSS.finditer(low)]
    return sorted(out)


def reads(text):
    """[(start, end, name)]: each ban, cap and ruled-out move where it stands in the text, for the setup line."""
    return [(s, e, name) for s, e, name, _ in read_spans(text)]


def holds(scope, name):
    """A cap of this scope holds an exercise of this name: every exercise for a cap with no scope."""
    if not scope:
        return True
    low = str(name or "").lower()
    return any(_named(EXERCISES[s][1] if s in EXERCISES else MOVES[s], low) for s in scope)


def cap_for(text, names):
    """The lightest cap that holds any of these exercises, in pounds, or None."""
    held = [lb for lb, scope, _ in caps(text) if any(holds(scope, n) for n in names)]
    return min(held) if held else None


def global_cap(text):
    """The lightest cap with no scope, which holds every weight in the plan, in pounds, or None."""
    held = [lb for lb, scope, _ in caps(text) if not scope]
    return min(held) if held else None


def cap_name(lb, scope, phrase):
    """How the setup line names a cap it read: "20 lb cap", "100 lb cap on squats"."""
    m = WEIGHT.search(phrase)
    said = f"{m.group(1)} {m.group(2)}" if m else f"{lb:g} lb"
    return f"{said} cap" + (f" on {', '.join(scope)}" if scope else "")
