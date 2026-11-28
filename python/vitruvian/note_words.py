"""The experience note read whole (round 44, F1). Rounds 33, 42 and 44 each found a condition in the note that no list
held ("Weak lower back", "Glaucoma", "On beta blockers"), so the note is read the other way round: a sentence that
names no body part and whose every word is training's, a sport's, a time's or a preference's holds nothing; any other
is named on the read-it-yourself line in the person's words. A word nobody listed can only add to the line."""

import functools
import re

from . import limit_claims, profile

# what a note says of training, sport, time and taste; the joining words are limit_claims.PLAIN's
NOTE_WORDS = frozenset(
    """
enjoy like love prefer favorite fun fan hate dislike rather want keen interested happy fine okay ok mostly
mainly usually often sometimes always rarely occasionally regularly new beginner novice intermediate advanced
experienced experience year month week day decade lifelong former formerly ex use used start began begin beginning
again return break ago last first second third once twice thrice school high college university club team varsity
competitive competition compete recreational casual hobby amateur pro professional trainer personal program
routine plan split schedule consistent consistently inconsistent train lift lifter workout work exercise gym
home garage session class set rep max pr prs rm rpe rir amrap emom hiit wod heavy light weight strength strong power
powerlifting powerlifter bodybuilding bodybuilder weightlifting weightlifter olympic oly crossfit calisthenics cardio
conditioning endurance mobility flexibility stretching stretch yoga pilates spin run ran runner jog jogger walk walker
hike hiker cycle cyclist bike ride swim swam swimmer row rower climb climber boulder bouldering surf ski snowboard
skate sport play player basketball soccer football tennis golf baseball softball hockey volleyball rugby lacrosse
wrestle wrestler wrestling boxing boxer kickboxing martial art arts karate judo bjj jiu jitsu mma muay thai fencing
dance ballet track field sprint sprinter marathon half triathlon triathlete race ultra ironman ruck pickleball squash
badminton racquetball paddle kayak hunt hunting morning evening night early late lunch weekend weekday monday tuesday
wednesday thursday friday saturday sunday daily weekly winter summer spring fall autumn season off-season job shift
commute busy free lot lots bit little more less most least several plenty hard easy long short quick fast slow steady
big small good better best great fit fitness shape active healthy keep stay go went gone do doing make made try miss
skip focus build gain grow tone bulk cut lose muscle size end hold carry minute hour lb lbs kg kgs pound kilo mile km
k min mins sec secs x one two three four five six seven eight nine ten twenty thirty forty fifty hundred dozen
machine free-weight time times week's days years months
""".split()
)
WORD = re.compile(r"[a-z]+(?:'[a-z]+)*(?:-[a-z]+(?:'[a-z]+)*)*")
# how a listed word is said: "rowing", "lifted", "plays", "trainers", "carries", "running"
SUFFIXES = ("ing", "ers", "er", "ed", "es", "s", "d", "ly")


@functools.cache
def _known():
    """NOTE_WORDS, the joining words and every word of the catalog's exercises, gear and moves."""
    words = set(NOTE_WORDS) | set(limit_claims.PLAIN)
    said = [e.get("name") or "" for e in profile.exercises().values()]
    said += list(profile.equipment_labels().values())
    said += [w for ws in profile.equipment_words().values() for w in ws]
    said += [w for ws in profile.name_gear_words().values() for w in ws]
    said += [w for ws in profile.move_words_all().values() for w in ws]
    for text in said:
        for w in WORD.findall(text.lower()):
            words |= {w, *w.split("-")}
    return frozenset(words)


def _listed(word, known):
    if word in known:
        return True
    if word.endswith("ies") and word[:-3] + "y" in known:
        return True
    for suffix in SUFFIXES:
        stem = word[: -len(suffix)]
        if not word.endswith(suffix) or len(stem) < 2:
            continue
        # "liked" is "like", "running" is "run"
        if stem in known or stem + "e" in known or (len(stem) > 2 and stem[-1] == stem[-2] and stem[:-1] in known):
            return True
    return False


def read_whole(sentence):
    """A sentence that names no body part, every word of it listed: it holds nothing and is never named."""
    if profile.limit_parts(sentence):
        return False
    known = _known()
    for word in WORD.findall(sentence.lower().replace("’", "'")):
        word = word[:-2] if word.endswith("'s") else word
        if _listed(word, known) or ("-" in word and all(_listed(p, known) for p in word.split("-") if p)):
            continue
        return False
    return True


def named(prof):
    """Each sentence of the experience note the line names that Limits' reading didn't take, as written: one that
    names a body part, or holds a word Vitruvian doesn't read as training or a preference."""
    held = set(profile.note_limits(prof))
    out = []
    for sentence in profile.note_sentences(prof):
        if sentence not in held and not read_whole(sentence):
            out.append(sentence)
    return out
