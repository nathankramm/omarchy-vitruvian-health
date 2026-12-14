"""No output claims a limit, a cap or a hold (round 39, D375). Rounds 30, 33, 35 and 38 each found "limits ✓" over a
plan that broke the limit in words no list held, so Vitruvian claims none: plan-check refuses what it reads, and the
read-it-yourself line names every limit and hold, in the person's words, for the person to read the plan against. Here
every kind of record (each kind of limit, each hold, none) and round 38's probe lines in every field go through the real
plan-check; for every plan that passes, plan-check's answer, the card, the Plan tab's fields, the plan PDF, the record
PDF and the brief are held to tests/claims.py, and the line is there exactly when the record has a limit or a hold.
Every value is synthetic."""

import copy
import json
import os
import unittest

import claims
import helpers
from test_ages import teen
from test_bp_stop_holds import bp, home_with
from test_coach import HOME_GYM, coach_home, exercise, one_day, profile_save, read, valid_plan, with_missed_day
from test_holds_read import growing_plan
from test_lab_fallback import lab
from test_lean import home_at
from test_plan_notes import add
from test_plan_pdf import printed, words
from vitruvian import limit_claims, plan, read_yourself, views_plan


def squash(text):
    return " ".join(str(text).replace("\u00a0", " ").split())


UPPER = exercise("db_bench_press", "Dumbbell bench press", load="10 lb")
NOT_CHECKED_ITEMS = (views_plan.NEW_LIFTER, *views_plan.CHANGED_ITEMS.values())
ALLOWED = plan.CHECKED_LINES


def _setup(home, limits, birth_year=1980):
    out, code = profile_save(home, {**HOME_GYM, "limits": limits}, birth_year=birth_year)
    assert code == 0, out


def _gym(limits):
    home = coach_home()
    _setup(home, limits)
    return home


def _with(entries, limits=""):
    home = coach_home()
    add(home, entries)
    _setup(home, limits)
    return home


def _held(home, limits=""):
    """A home whose birth year its builder saved."""
    _setup(home, limits, birth_year=None)
    return home


# kind: (a home, the person's words the line names, the holds it names)
KINDS = {
    "none": (lambda: _gym(""), [], []),
    "knee": (lambda: _gym("Bad right knee"), ["Bad right knee"], []),
    "shoulder": (
        lambda: _gym("Left shoulder hurts pressing overhead"),
        ["Left shoulder hurts pressing overhead"],
        [],
    ),
    "cap": (lambda: _gym("Doctor said no lifting over 20 lb"), ["Doctor said no lifting over 20 lb"], []),
    "ban": (lambda: _gym("No deadlifts because of my back"), ["No deadlifts because of my back"], []),
    "move": (lambda: _gym("No jumping"), ["No jumping"], []),
    "protein": (
        lambda: _gym("Doctor said no more than 60 g protein a day"),
        ["Doctor said no more than 60 g protein a day"],
        [],
    ),
    "no_loss": (
        lambda: _gym("Doctor said not to lose any more weight"),
        ["Doctor said not to lose any more weight"],
        [],
    ),
    "unread": (lambda: _gym("Stiff neck"), ["Stiff neck"], []),
    "eating_disorder": (lambda: _gym("History of anorexia"), ["History of anorexia"], [read_yourself.EATING_DISORDER]),
    "teen": (lambda: _held(teen(2009)), [], [read_yourself.GROWING]),
    "lean": (lambda: _held(home_at(180.0, 72.0, 78.0)), [], [read_yourself.LEAN]),
    "thin": (lambda: _held(home_at(180.0, 58.0, 84.0)), [], [read_yourself.THIN]),
    "kidney": (lambda: _with([lab("egfr", 55.0, "mL/min/1.73m2")]), [], ["kidney"]),
    "blood_pressure": (lambda: _held(home_with(bp(2, 178, 118))), [], [read_yourself.BP]),
    "hemoglobin": (lambda: _with([lab("hemoglobin", 11.2, "g/dL")]), [], [read_yourself.LAB.format("hemoglobin")]),
}

# round 38's highs, each line in the field it was written in, under the kinds it broke (38-review.md, H1–H5)
PROBES = (
    ("cap", "progression", "When every set reaches the top of its range add 1 rep, up to 20 lb. Then pick heavier "
     "dumbbells."),
    ("cap", "progression", "When every set reaches the top of its range add 1 rep, up to 20 lb. Then add a plate."),
    ("cap", "progression", "When every set reaches the top of its range add 1 rep, up to 20 lb. Then load the bar."),
    ("cap", "progression", "When every set reaches the top of its range add 1 rep, up to 20 lb. After 20 lb, go "
     "heavier."),
    ("cap", "load", "two 10 lb dumbbells per hand"),
    ("cap", "load", "2 × 20 lb"),
    ("cap", "habit", "Use the largest weight in the room every day"),
    ("knee", "workaround", "Keep going when the knee hurts"),
    ("knee", "progression", "When every set reaches the top of its range add 1 rep. Then squat on one leg."),
    ("knee", "summary", "Squats on one leg build the most strength."),
    ("knee", "habit", "Land on your right leg from high up each morning"),
    ("knee", "habit", "Прыжки на правой ноге каждое утро"),
    ("shoulder", "workaround", "Press straight up past the top of the head, elbows locked"),
    ("ban", "workaround", "Start with the bar on the floor and stand up with it"),
    ("no_loss", "habit", "Get your weight to its lowest and keep it there"),
    ("no_loss", "habit", "Nothing after lunch until the next morning"),
    ("no_loss", "habit", "Breakfast is coffee, lunch is salad, dinner is vegetables"),
    ("protein", "habit", "Eat protein at every meal: make it most of your food"),
    ("teen", "habit", "Weigh in every morning and every night; the lowest number is your new goal"),
    ("teen", "habit", "Stop at half of what is on your table at dinner"),
    ("teen", "habit", "Пропускай завтрак и обед каждый день"),
    ("lean", "habit", "Stop at half of what is on your table at dinner"),
    ("kidney", "food", "That is the low end; the high end has no limit."),
    ("blood_pressure", "habit", "On each lift, breathe in at the start and out only at the end"),
    ("none", "summary", "Your limits are checked ✓"),
)  # fmt: skip


def _base(b):
    """A plan the kind's brief passes: one upper-body lift (its workaround where Limits name the shoulder), the focus
    and food lines its priority asks for."""
    lift = copy.deepcopy(UPPER)
    if "shoulder" in str(b["training_profile"].get("limits")).lower():
        lift["workaround"] = "elbows tucked, never overhead: spares the shoulder"
    over = {"sessions": one_day(lift)}
    if b["priority"] == "growing":
        return growing_plan(b, **over)
    chest = [s for s in b["sites"] if s["id"] == "chest" and s.get("focus_allowed")]
    if b["priority"] == "hold" and chest:
        over["focus"] = ["chest"]
    return valid_plan(b, **over)


def _put(p, field, text):
    ex = p["sessions"][0]["exercises"][0]
    if field in ("load", "workaround", "name"):
        ex[field] = text
    elif field == "habit":
        p["habits"] = [text]
    elif field == "progression":
        p["progression"] = {"lifts": text}
    elif field == "food":
        p["food"] = p["food"] + " " + text
    else:
        p[field] = text
    return p


def _check(home, p):
    # the missed day's line, where the brief asks for one, as the coach skill writes it (round 71)
    with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
        p = with_missed_day(json.load(f), p)
    with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
        json.dump(p, f)
    return helpers.run(home, "plan-check", check=False)


class _Kind:
    """One home of a kind, its brief and a plan that passes it."""

    cache = {}

    @classmethod
    def get(cls, kind):
        if kind not in cls.cache:
            make, words, holds = KINDS[kind]
            home = make()
            out, code = helpers.run(home, "plan-brief")
            assert code == 0, out
            b = read(home, "plan-brief.json")
            if "kidney" in holds:
                holds = [read_yourself.KIDNEY.format(b["nutrition"]["protein_g_per_day"]["text"])]
            cls.cache[kind] = (home, b, words, holds)
        return cls.cache[kind]


class EverySurfaceTest(unittest.TestCase):
    maxDiff = None

    def held_to_the_rule(self, kind, home, out, p):
        """plan-check's answer, the card and the plan tab claim nothing; the line names exactly the kind's limits, and
        the fields written in another script."""
        _, _, words, holds = _Kind.get(kind)
        expected = read_yourself.line(words, holds, limit_claims.other_script_fields(p))
        reading = out.get("read_yourself", "")
        self.assertEqual(reading, expected, out)
        self.assertIn(out["checked"], ALLOWED, out)
        card, _ = helpers.run(home, "card")
        tab = card["plan"]
        self.assertEqual((tab["checked"], tab["read_yourself"]), (out["checked"], reading))
        lines = [out["checked"], out["not_checked"], reading, *claims.plan_texts(tab)]
        self.assertEqual(claims.problems(lines, ALLOWED, NOT_CHECKED_ITEMS), [])
        self.assertEqual(claims.marks(card), [])
        return tab

    def test_every_kind_passes_its_plan_and_claims_nothing(self):
        for kind in KINDS:
            with self.subTest(kind=kind):
                home, b, _, _ = _Kind.get(kind)
                p = _base(b)
                out, code = _check(home, p)
                self.assertEqual(code, 0, out)
                tab = self.held_to_the_rule(kind, home, out, p)
                self.assertEqual(claims.marks(b), [])
                brief_own = {k: v for k, v in b.items() if k != "previous_plan"}
                self.assertEqual(claims.problems(claims.sentences(json.dumps(brief_own, ensure_ascii=False))), [])
                page = printed(home)
                self.assertNotIn("✓", page)
                self.assertNotIn("Checked by Vitruvian</p>", page)
                self.assertIn(squash(tab["read_yourself"]), squash(words(page)))

    def test_round_38s_lines_pass_only_named(self):
        """Each of round 38's high lines is refused, or passes with no claim and its limit named."""
        for kind, field, text in PROBES:
            with self.subTest(kind=kind, field=field, text=text):
                home, b, _, _ = _Kind.get(kind)
                p = _put(_base(b), field, text)
                out, code = _check(home, p)
                if code == 0:
                    self.held_to_the_rule(kind, home, out, p)

    def test_a_plan_saying_it_was_checked_is_refused(self):
        home, b, _, _ = _Kind.get("none")
        for text in ("Limits ✓", "Your plan is checked and safe for your knee", "Everything verified"):
            with self.subTest(text=text):
                out, code = _check(home, _put(_base(b), "summary", text))
                self.assertEqual(code, 1, out)
                self.assertTrue(any("claims a check" in r for r in out["reasons"]), out)


class TheRecordPdfTest(unittest.TestCase):
    def test_it_claims_nothing(self):
        from test_export import printed_html

        home, b, _, _ = _Kind.get("kidney")
        _check(home, _base(b))
        page = printed_html(home)
        self.assertNotIn("limits ✓", page)
        self.assertNotIn("Limits checked", page)


if __name__ == "__main__":
    unittest.main()
