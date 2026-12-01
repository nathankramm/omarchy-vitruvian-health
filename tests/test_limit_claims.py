"""Round 36 (D323), rewritten in round 39 (D375, D376): no line claims a limit, and under a hold (the brief's, or a
doctor's load cap, protein ceiling or "not to lose weight") a field is read whole only where its every word is one the
rule accounts for, or the plan is refused. Rounds 30, 33, 35 and 38 each found "limits ✓" over a plan that broke the
limit in words the rules didn't read. The property here: put arbitrary text (made-up words, and every load, move,
exercise, protein and amount word the engine's lists hold) into each field of a plan under each hold, and the field is
never read whole unless its closed form holds the word. A closed plan reads whole under every hold, so the rule isn't
one that refuses everything."""

import copy
import json
import os
import random
import re
import unittest

import helpers  # noqa: F401  (the guard and the engine's path)
from vitruvian import limit_claims, limit_rules, plan, plan_progression, profile
from vitruvian.dictionary import PLUGIN_ROOT

# each kind of limit a doctor's word sets, by the hold it is read as (plan.LIMIT_HOLDS), and the brief's own holds
LIMITS = {
    limit_claims.CAP: ("Doctor said no lifting over 20 lb", limit_claims.CAP_HOLD),
    limit_claims.PROTEIN: ("Doctor said no more than 60 g protein a day", limit_claims.PROTEIN_HOLD),
    limit_claims.NO_LOSS: ("Doctor said not to lose any more weight", limit_claims.NO_LOSS_HOLD),
    "kidney": ("", limit_claims.KIDNEY),
    "no cut": ("", limit_claims.NO_CUT),
    "effort": ("", limit_claims.EFFORT),
}

# a plan every field of which is read whole under every kind of limit
CLOSED = {
    "format": 8,
    "brief_id": "x",
    "focus": ["waist"],
    "sessions": [
        {
            "name": "Day 1",
            "exercises": [
                {
                    "id": "db_curl",
                    "name": "Dumbbell curl",
                    "load": "15 lb",
                    "sets": 3,
                    "reps": 10,
                    "rir": 2,
                    "rest_s": 60,
                }
            ],
        }
    ],
    "progression": {"lifts": "All sets at top reps: add 5 lb; at 20 lb, add a rep."},
    "habits": ["Set a fixed bedtime that leaves room for 8 h of sleep."],
    "food": "Protein 50–60 g a day. Eat about what holds your weight steady.",
    "summary": "Your waist is 36.3 in against an ideal of 32.9 in.",
    "suggestion": "",
    "accounted": [{"ids": ["waist"], "line": "These follow the waist."}],
}


def _set_field(p, field, text):
    ex = p["sessions"][0]["exercises"][0]
    if field in ("name", "load", "workaround", "bad_weather"):
        ex[field] = (ex.get(field, "") + " " + text).strip()
    elif field == "session":
        p["sessions"][0]["name"] += " " + text
    elif field == "progression":
        p["progression"]["lifts"] += " " + text
    elif field == "habit":
        p["habits"].append(text)
    elif field == "accounted":
        p["accounted"][0]["line"] += " " + text
    else:
        p[field] = (p[field] + " " + text).strip()
    return p


FIELDS = ("name", "load", "workaround", "bad_weather", "session", "progression", "habit", "food", "summary",
          "suggestion")  # fmt: skip


def _literal_words(*patterns):
    """The words a regex's alternatives spell: "deadlifts?|deadlifting" gives deadlifts, deadlifting."""
    out = set()
    for p in patterns:
        source = p.pattern if hasattr(p, "pattern") else str(p)
        out |= set(re.findall(r"[a-z][a-z'-]{2,}", source.replace("?", "")))
    return out


def trusted(field, plan=None, ex=None):
    """The words a field reads whole beyond the plain and record ones, each held by its own rule: a name its catalog
    entry's (the id holds it), a load a weight's (the cap rules), a workaround how its own lift is done, a progression
    line its steps (plan_progression holds the step and its top), a day's name the split's, a paragraph training said
    generally and the plan's own exercises (each held by its id). A habit and the suggestion trust nothing more. The
    engine's own tables, as limit_claims._free_texts and its exercise readings use them."""
    catalog = profile.exercises()
    own = limit_claims._own_names(plan, catalog) if plan is not None else frozenset()
    mine = limit_claims._entry_words(ex, catalog) if ex is not None else frozenset()
    return {
        "name": limit_claims.NAME_EXTRA | mine,
        "load": limit_claims.LOAD_EXTRA,
        "workaround": limit_claims.WORKAROUND_WORDS | mine,
        "bad_weather": limit_claims.NAME_EXTRA,
        "progression": limit_claims.PROGRESSION_WORDS | limit_claims.GENERIC_TRAINING | own,
        "session": limit_claims.SESSION_WORDS | own,
        "summary": limit_claims.GENERIC_TRAINING | own,
        "food": limit_claims.GENERIC_TRAINING,
        "habit": frozenset(),
        "suggestion": frozenset(),
    }[field]


def _list_words():
    """Every load, move, exercise, protein and amount word the engine's own lists hold."""
    with open(os.path.join(PLUGIN_ROOT, "data", "equipment.json"), encoding="utf-8") as f:
        eq = json.load(f)
    words = set()
    for key in ("move_words", "move_names", "habit_words"):
        for k, ws in eq[key].items():
            if not k.startswith("_"):
                words |= {w for phrase in ws for w in phrase.lower().split()}
    words |= _literal_words(*(a for pair in limit_rules.EXERCISES.values() for a in pair))
    words |= _literal_words(plan_progression.LOAD_STEP, plan_progression.CEILING_WORDS, plan.HIGH_PROTEIN)
    for e in profile.exercises().values():
        words |= set(re.findall(r"[a-z][a-z'-]{2,}", e["name"].lower()))
    words |= limit_claims.LOAD_WORDS | limit_claims.AMOUNT_WORDS | limit_claims.PROTEIN_WORDS
    words |= (
        limit_claims.TRAINING_WORDS | limit_claims.EFFORT_WORDS | limit_claims.LIGHT_WORDS | limit_claims.WALK_WORDS
    )
    words |= limit_claims.ENERGY_WORDS
    return sorted(words)


def _made_up(rng, n):
    """Words no list holds (a real word the generator happens on is left out); never fewer than asked."""
    letters, vowels = "bcdfghjklmnpqrstvwxz", "aeiou"
    words = ["".join(rng.choice(letters) + rng.choice(vowels) for _ in range(rng.randint(2, 4))) for _ in range(20 * n)]
    out = [w for w in words if limit_claims.carries(w) == {limit_claims.UNKNOWN}][:n]
    assert len(out) == n, "the engine trusts words nobody listed"
    return out


def _kinds_in(field, word):
    """What a word carries in a field: as anywhere, but that an amount in Food is an amount of food (protein, energy),
    never of a lift, and a plate there is a plate of food (limit_claims.food_kinds, FOOD_PLATE)."""
    if field == "food" and limit_claims.FOOD_PLATE.fullmatch(word):
        return limit_claims.carries("meal")
    kinds = limit_claims.carries(word)
    if field == "food" and limit_claims.AMOUNT in kinds:
        kinds = (kinds - {limit_claims.AMOUNT}) | {limit_claims.PROTEIN_FOOD, limit_claims.ENERGY}
    return kinds


def _claims(p, limit_text, hold):
    """Whether every field that could break the hold was read whole: where one wasn't, plan-check refuses the plan
    (plan._check_holds_read)."""
    del limit_text
    return not limit_claims.unread_hold(p, hold)


class ClosedPlanTest(unittest.TestCase):
    def test_a_plate_of_food_reads_whole_under_a_cap(self):
        """The sample's own food line (round 36's screenshots): "the same plate on rest days" is food, never a load."""
        food = CLOSED["food"] + " The same plate on rest days, a little more rice on training days."
        p = dict(copy.deepcopy(CLOSED), food=food)
        for kind in (limit_claims.CAP, "effort"):
            text, name = LIMITS[kind]
            with self.subTest(kind=kind):
                self.assertTrue(_claims(p, text, name), limit_claims.unread_hold(p, name))
        heavy = dict(copy.deepcopy(CLOSED), food=CLOSED["food"] + " Add a 25 lb plate each week.")
        self.assertFalse(_claims(heavy, *LIMITS[limit_claims.CAP]))

    def test_the_bench_plans_food_words(self):
        """Round 36's bench: "add a meal's worth of food such as rice, oats or eggs", "swap fatty cuts", "never train on
        an empty tank" in Food took a shoulder limit's tick. They are words about eating, never a lift's."""
        food = (
            CLOSED["food"]
            + " If your weight keeps falling, add a meal's worth of food; swap fatty cuts; no empty tank."
        )
        p = dict(copy.deepcopy(CLOSED), food=food)
        text, name = LIMITS[limit_claims.CAP]
        self.assertTrue(_claims(p, text, name), limit_claims.unread_hold(p, name))
        self.assertFalse(_claims(p, *LIMITS[limit_claims.NO_LOSS]))

    def test_a_row_on_the_plans_own_rower(self):
        """The sample's progression line: "a row" is a session on the plan's own rower, held by its own entry."""
        p = copy.deepcopy(CLOSED)
        p["sessions"][0]["exercises"].append(
            {"id": "rower_steady", "name": "Rower, steady", "minutes": 20, "effort": "easy"}
        )
        p["progression"]["cardio"] = "A row stays at full sentences: add 2 min, up to the session's 60 min."
        text, name = LIMITS["effort"]
        self.assertTrue(_claims(p, text, name), limit_claims.unread_hold(p, name))
        without = copy.deepcopy(CLOSED)
        without["progression"]["cardio"] = p["progression"]["cardio"]
        self.assertFalse(_claims(without, text, name))

    def test_a_plan_read_whole_keeps_every_kind_of_limit(self):
        for kind, (text, name) in LIMITS.items():
            with self.subTest(kind=kind):
                self.assertTrue(_claims(copy.deepcopy(CLOSED), text, name), limit_claims.unread_hold(CLOSED, name))


class NoWordEarnsATickTest(unittest.TestCase):
    """The property: under each hold, any word it could be broken in, in any field, leaves that field unread, so the
    plan is refused."""

    maxDiff = None

    def test_made_up_words(self):
        """A word no list holds is never trusted, in any field, under any limit."""
        rng = random.Random(36)
        claimed = []
        for kind, (text, name) in LIMITS.items():
            for field in FIELDS:
                for word in _made_up(rng, 25):
                    p = _set_field(copy.deepcopy(CLOSED), field, f"then {word}")
                    if _claims(p, text, name):
                        claimed.append((kind, field, word))
        self.assertEqual(claimed, [])

    def test_list_words(self):
        """Every load, move, exercise, protein and amount word in the engine's lists takes the ✓ of each limit it could
        break, in every field, but where that field's own closed form holds it (`trusted` names each)."""
        claimed = []
        for kind, (text, name) in LIMITS.items():
            for field in FIELDS:
                base = copy.deepcopy(CLOSED)
                ex = base["sessions"][0]["exercises"][0]
                trust = trusted(field, base, ex)
                mine = limit_claims.own_exercise_words(base, profile.exercises()) if field != "habit" else frozenset()
                for word in _list_words():
                    if word in trust or limit_claims._prefixed(word, trust & mine):
                        continue
                    breaks = limit_claims.HOLD_BREAKS[name]
                    if not _kinds_in(field, word) & breaks:
                        continue
                    p = _set_field(copy.deepcopy(CLOSED), field, f"then {word}")
                    if not _claims(p, text, name):
                        continue
                    # a bad-weather line that names a catalog exercise whole is that exercise, held by its own loads
                    entry = limit_claims.bad_weather_entry(f"then {word}", profile.exercises())
                    if field == "bad_weather" and entry is not None:
                        continue
                    claimed.append((kind, field, word))
        self.assertEqual(claimed, [])

    def test_a_trusted_word_carries_no_protein_or_energy_where_food_is_read(self):
        """The fields protein and energy are said in trust no protein, energy or amount word."""
        for field in ("habit", "food", "summary", "suggestion"):
            base = copy.deepcopy(CLOSED)
            trust = trusted(field, base)
            risky = limit_claims.PROTEIN_WORDS | limit_claims.ENERGY_WORDS | limit_claims.AMOUNT_WORDS
            self.assertEqual(sorted(trust & risky), [], field)

    def test_random_sentences(self):
        rng = random.Random(3636)
        pool = _list_words() + _made_up(rng, 200)
        claimed = []
        for _ in range(600):
            kind = rng.choice(list(LIMITS))
            text, name = LIMITS[kind]
            field = rng.choice(FIELDS)
            sentence = " ".join(rng.choice(pool) for _ in range(rng.randint(2, 9)))
            p = _set_field(copy.deepcopy(CLOSED), field, sentence)
            fields_read = [k for _, k in limit_claims.readings(p, hold=name)]
            whole = not any(k & limit_claims.HOLD_BREAKS[name] for k in fields_read)
            if _claims(p, text, name) and not whole:
                claimed.append((kind, field, sentence))
        self.maxDiff = None
        self.assertEqual(claimed, [])

    def test_every_plain_word_is_none_of_the_lists(self):
        """A word the rule trusts is never one a list says can break a limit."""
        trusted = limit_claims.PLAIN | limit_claims.RECORD | limit_claims.NEITHER_FOOD
        risky = (
            limit_claims.LOAD_WORDS
            | limit_claims.AMOUNT_WORDS
            | limit_claims.TRAINING_WORDS
            | limit_claims.EFFORT_WORDS
            | limit_claims.PROTEIN_WORDS
            | limit_claims.ENERGY_WORDS
            | limit_claims.LIGHT_WORDS
            | limit_claims.WALK_WORDS
        )
        self.assertEqual(sorted(trusted & risky), [])


if __name__ == "__main__":
    unittest.main()
