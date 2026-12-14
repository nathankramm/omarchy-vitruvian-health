"""Ask's brief in plain words (round 70, the owner's Ask session: "Vitruvian has no doctor line on it", "Your experience
is 3+"): every coded value in words, and a stand-in Ask that quotes the brief as the skill says leaks no field, code or
rule's name. The skills' own words are test_plain_words'."""

import re
import unittest

import helpers
from test_ask_launch import read
from test_ask_set_days import three_days
from test_coach import HOME_GYM, coach_home, profile_save

# what reached a person, and its kin: a stored code, a field's name, a rule's or a section's name
LEAKS = re.compile(
    r"\b3\+|\b1-3\b(?! years)|\b[a-z]+_[a-z_]+\b|doctor line|stop flag|health note|\bthe brief\b|\bthe engine\b",
    re.IGNORECASE,
)


def leaks(text):
    return [m.group(0) for m in LEAKS.finditer(text)]


def values(x):
    """Every string a brief holds as a value, never its keys: those are the agent's, a person's are the values."""
    if isinstance(x, dict):
        return [s for v in x.values() for s in values(v)]
    if isinstance(x, list):
        return [s for v in x for s in values(v)]
    return [x] if isinstance(x, str) else []


def stand_in_answers(brief):
    """A literal Ask: each answer quotes the brief's own words for it, as the skill tells it to, and nothing else."""
    setup = brief.get("setup") or {}
    saved = setup.get("saved") or {}
    experience = setup.get("experience") or (saved.get("experience") or {}).get("level", "")
    days = setup.get("days") or f"{saved.get('days_per_week')} days a week"
    flags = [f if isinstance(f, str) else f.get("id", "") for f in brief.get("stop_flags") or []]
    daily = brief["ideals"]["daily_ideals"]
    # a table since round 71: its columns once, a row an ideal
    rows = [dict(zip(daily["columns"], r, strict=True)) for r in daily["rows"]] if isinstance(daily, dict) else daily
    resting = next(r for r in rows if r.get("id") == "resting_hr")
    return [
        f"How long have I trained? You've been {experience}.",
        f"How many days do I train? Your setup says {days}.",
        "Should I see a doctor about anything? "
        + (" ".join(flags) if flags else "Vitruvian doesn't tell you to see a doctor about anything now."),
        f"What should my resting heart rate be? Ideally {resting.get('direction')} {resting.get('ideal', '')}.",
    ]


class BriefTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        home, _ = three_days()
        cls.brief = read(home, "ask-brief.json")

    def test_setup_in_words(self):
        setup = self.brief["setup"]
        self.assertEqual(setup.get("experience"), "training for over 3 years")
        self.assertEqual(setup.get("days"), "3 days a week")
        self.assertEqual(setup.get("minutes"), "60 minutes a session")
        self.assertNotIn("saved", setup)
        self.assertEqual(leaks(" | ".join(values(setup))), [])

    def test_the_stops_as_their_words(self):
        home = coach_home()
        out, code = profile_save(home, {**HOME_GYM, "limits": "Chest pain when I run."})
        self.assertEqual(code, 0, out)
        out, code = helpers.run(home, "ask-brief")
        self.assertEqual(code, 0, out)
        stops = read(home, "ask-brief.json")["stop_flags"]
        self.assertEqual(len(stops), 1, stops)
        self.assertIsInstance(stops[0], str)
        self.assertIn("doctor", stops[0])

    def test_a_stand_in_ask_leaks_nothing(self):
        for answer in stand_in_answers(self.brief):
            with self.subTest(answer=answer):
                self.assertEqual(leaks(answer), [])


if __name__ == "__main__":
    unittest.main()
