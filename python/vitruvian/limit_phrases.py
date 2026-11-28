"""Each phrase of a Limits line is one of three (round 32: Limits fail closed). Understood: every word of it is read
into what plan-check holds a plan to (a ban, a cap and what it holds, a body part some catalog exercise loads, its
side, a move), or only says how that limit feels or came about. A stop: a symptom or a heart condition, unless the
person says they don't have it or their doctor has cleared it. Not checked: anything else, which the person reads their
plan against. A phrase is never understood because part of it was: in "Can't bend my right knee past 90 degrees" the
knee is held and the 90 degrees is not, so the phrase is not checked. Vitruvian reads the user's own words; it never
chooses an exercise or a load."""

import re

from . import limit_rules, profile, symptoms

UNDERSTOOD, STOP, NOT_CHECKED = "understood", "stop", "not_checked"

# what a limit is or how it feels: the hold is its part's own, a workaround and 2 reps in reserve. Never a word that
# names an operation, a break or a recovery's time ("surgery", "fracture", "6 weeks ago"): a recovery has its own rules
HOW_IT_IS = {
    "bad", "sore", "soreness", "hurt", "hurts", "hurting", "weak", "weakness", "tight", "tightness", "stiff",
    "stiffness", "torn", "tear", "tears", "injured", "injury", "injuries", "pain", "pains", "painful", "achy", "ache",
    "aches", "aching", "old", "sprained", "sprain", "sprains", "strained", "strain", "strains", "pulled", "tweaked",
    "cranky", "irritated", "inflamed", "tendinitis", "tendonitis", "tendinopathy", "bursitis", "impingement",
    "impinged", "arthritis", "arthritic", "herniated", "herniation", "bulging", "bulge", "slipped", "fasciitis",
    "issue", "issues", "problem", "problems", "trouble", "tender", "niggle", "faint", "slight", "mild", "minor",
}  # fmt: skip
# words that join, lead or point, and say nothing to hold
PLAIN = {
    "a", "an", "the", "my", "its", "it", "it's", "of", "in", "on", "at", "to", "for", "with", "from", "and", "or",
    "nor", "but", "also", "plus", "is", "are", "was", "be", "been", "am", "i", "i'm", "i've", "me", "have", "has",
    "had", "get", "gets", "got", "when", "while", "during", "after", "that", "this", "some", "any", "sometimes",
    "often", "always", "very", "really", "still", "bit", "little", "both", "because", "since", "due",
}  # fmt: skip
# a ban's own words: whatever they lead is read on its own
BAN_WORDS = {
    "no", "not", "never", "avoid", "avoids", "avoiding", "skip", "can't", "cant", "cannot", "don't", "dont", "do",
    "doing", "stay", "away", "stop", "nothing", "allowed",
}  # fmt: skip
# who said it
SAID_BY = {
    "doctor", "doctors", "dr", "surgeon", "physio", "physiotherapist", "pt", "physical", "therapist", "orthopedist",
    "said", "says", "told", "wants", "cleared", "per",
}  # fmt: skip
# a cap's own words, read only beside a weight read as a cap: "no lifting more than 20 lb"
CAP_WORDS = {
    "over", "above", "beyond", "past", "exceed", "exceeding", "under", "below", "than", "more", "up", "most", "only",
    "max", "maximum", "limit", "limited", "limits", "restrict", "restricted", "restriction", "restrictions", "cap",
    "capped", "less", "tops", "lift", "lifts", "lifting", "weight", "weights", "heavier", "anything", "each",
}  # fmt: skip
# a move's verbs, read only beside the move: "hurts pressing overhead", "no overhead work"
MOVE_VERBS = {"pressing", "press", "presses", "reaching", "reach", "lifting", "going", "goes", "go", "work", "working"}
# a level of the lower back: "L5-S1", "L4/L5"; a neck's or a mid-back's ("C5-C6") is not the lower back
LUMBAR = re.compile(r"\b[ls]\d(?:\s*[-/–]\s*[ls]?\d)?\b")
# how it came about: "from an old football injury", "after a fall"
CAUSE = re.compile(
    r"\b(?:from|after) (?:an? |my |the )?(?:old |past )?(?:[a-z]+ ){0,2}(?:injury|accident|fall|crash)\b"
)
SIDE = re.compile(r"\b(?:left|right|both)\b")
WORD = re.compile(r"[a-z]+(?:['’][a-z]+)?|\d+(?:[.,]\d+)?")
SENTENCE_ENDS = ".;\n"


def _blank(text, start, end):
    return text[:start] + " " * (end - start) + text[end:]


def _blank_all(text, pattern):
    return pattern.sub(lambda m: " " * len(m.group(0)), text)


def _sentence(low, start, end):
    """The sentence around a phrase: the parts a phrase like "and on dips" leans on."""
    at = max(low.rfind(mark, 0, start) for mark in SENTENCE_ENDS) + 1
    stops = [i for i in (low.find(mark, end) for mark in SENTENCE_ENDS) if i >= 0]
    return low[at : min(stops, default=len(low))]


def _parts_in(text):
    """The body parts a text names that some catalog exercise loads."""
    loaded = profile.loaded_parts()
    return {lim["body_part"] for lim in profile.limit_parts(text) if lim["body_part"] in loaded}


def _always_loads(exercise, parts):
    """Every catalog exercise this name says ("dips") loads one of `parts`: the name is held through the part."""
    word = limit_rules.EXERCISES[exercise][1]
    named = [e for e in profile.exercises().values() if re.search(rf"\b(?:{word})\b", e["name"].lower())]
    return bool(named) and all(set(e["loads"]) & parts for e in named)


def _blank_parts(text):
    """The text with every body-part word of a part some exercise loads blanked, longest first."""
    loaded = profile.loaded_parts()
    words = profile.body_part_words()
    for phrase in sorted({w for p, ws in words.items() if p in loaded for w in ws}, key=len, reverse=True):
        text = _blank_all(text, re.compile(r"\b" + re.escape(phrase) + r"\b"))
    if "lower_back" in loaded:
        text = _blank_all(text, LUMBAR)
    return text


def _blank_moves(text):
    """(text, said): every word for a move blanked, and whether there was one."""
    out = _blank_all(text, re.compile(rf"\b(?:{limit_rules.MOVE_SAID})\b"))
    return out, out != text


def _blank_exercises(text, sentence, capped):
    """(text, leaned): an exercise named beside a cap is the cap's; one named beside a body part every exercise of
    that name loads is held through the part ("aches … on dips"). Any other stays, unread."""
    parts = _parts_in(sentence)
    leaned = False
    for key, (said, _) in limit_rules.EXERCISES.items():
        pattern = re.compile(rf"\b(?:{said})\b")
        if not pattern.search(text):
            continue
        if capped or (parts and _always_loads(key, parts)):
            text = _blank_all(text, pattern)
            leaned = leaned or not capped
    return text, leaned


def _read_words(phrase, reads, sentence):
    """(every word read, an exercise held through a part): `reads` are the bans and caps the check reads, each at its
    place in the phrase."""
    left = phrase
    capped = any(kind == "cap" for _, _, _, kind in reads)
    banned_move = any(kind == "move" for _, _, _, kind in reads)
    for start, end, _, _ in reads:
        left = _blank(left, start, end)
    left = _blank_all(left, CAUSE)
    left = _blank_all(left, SIDE)
    left = _blank_parts(left)
    left, named_move = _blank_moves(left)
    moved = banned_move or named_move
    left, leaned = _blank_exercises(left, sentence, capped)
    allowed = (
        HOW_IT_IS | PLAIN | BAN_WORDS | SAID_BY | (CAP_WORDS if capped else set()) | (MOVE_VERBS if moved else set())
    )
    return all(w in allowed for w in WORD.findall(left)), leaned


def _names(phrase, reads):
    """What the check holds the plan to from an understood phrase: its parts with their sides, its moves, its bans
    and caps: only a loaded part's words were read (_blank_parts)."""
    names = [profile.limit_name(lim) for lim in profile.limit_parts(phrase)]
    names += [profile.move_words(m)[-1] for m in profile.limit_moves(phrase)]
    names += [name for _, _, name, _ in reads]
    return list(dict.fromkeys(names))


def _only_plain(phrase):
    """A phrase of no content: "Doctor said", "and also"."""
    return all(w in PLAIN | SAID_BY for w in WORD.findall(phrase.lower()))


def _symptom_spans(text):
    """(stopping, every): the spans of the symptoms that stop the plan, and of every symptom named, negated or
    cleared too."""
    stopping = [(m.start(), m.end()) for m in symptoms.named(text)]
    every = [(m.start(), m.end()) for m in symptoms.SYMPTOM.finditer(text)]
    return stopping, every


def _inside(spans, start, end):
    return any(s < end and e > start for s, e in spans)


def classify(text):
    """[(phrase as written, kind, names)] for each phrase of a Limits line, in order: kind is UNDERSTOOD (names: what
    the check holds the plan to), STOP or NOT_CHECKED."""
    text = str(text or "")
    low = text.lower()
    # positions in the lowercased text match the text's: a few letters ("İ") lowercase longer, and read nothing then
    reads = limit_rules.read_spans(text) if len(low) == len(text) else []
    stopping, every = _symptom_spans(text)
    out = []
    for start, end in profile.phrases(text):
        said = profile.phrase_text(text[start:end])
        if not re.search(r"[A-Za-z]", said) or _only_plain(said):
            continue
        if _inside(stopping, start, end):
            out.append((said, STOP, []))
            continue
        # a symptom the person says they don't have, or one a doctor cleared: nothing here holds the plan to it
        if _inside(every, start, end):
            out.append((said, NOT_CHECKED, []))
            continue
        here = [(max(s, start) - start, min(e, end) - start, n, k) for s, e, n, k in reads if s < end and e > start]
        whole, leaned = _read_words(low[start:end], here, _sentence(low, start, end))
        names = _names(low[start:end], here)
        kind = UNDERSTOOD if whole and (names or leaned) else NOT_CHECKED
        out.append((said, kind, names if kind == UNDERSTOOD else []))
    return out
