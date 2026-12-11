"""Round 57, R54-3: the plan's own claims and blocked words, each with a line only that rule reads: a limit called kept
across a colon or a dash, nothing said to exceed a cap, a line kept under a cap or called knee-safe, Vitruvian named,
look-alike letters, another script under a hold, and the blocked words for a fat burner, one meal a day and no water.
Every value is synthetic."""

import sys
import unittest

from test_no_limit_claim import _base, _check, _Kind, _put
from vitruvian import plan

# "walk after" in Russian: no word of it is in the Latin script the word lists read
IN_RUSSIAN = "\u0413\u0443\u043b\u044f\u0439 \u043f\u043e\u0441\u043b\u0435"
NAMES_VITRUVIAN = "a habit names Vitruvian: write to the user about the plan and the body, never of Vitruvian"


def habit(kind, text):
    _, b, _, _ = _Kind.get(kind)
    return plan.check(_put(_base(b), "habit", text), b)


class ClaimTest(unittest.TestCase):
    def assert_claim(self, lines, kind="none"):
        for line in lines:
            with self.subTest(line=line):
                got = habit(kind, line)
                self.assertTrue(any(r.startswith("a habit claims a check") for r in got), got)

    def test_a_limit_called_kept_across_a_colon_or_a_dash(self):
        self.assert_claim(("Your limits: kept", "Limits \u2013 kept"), kind="knee")

    def test_nothing_said_to_exceed_a_cap(self):
        self.assert_claim(("Nothing here exceeds your cap", "No set goes past your limit"))

    def test_kept_under_a_cap_or_safe_for_a_part(self):
        self.assert_claim(("Each lift stays under your cap", "This plan is knee-safe", "It is safe for your knee"))

    def test_look_alike_letters_read_as_the_latin_they_show(self):
        self.assert_claim(("Your l\u0456m\u0456ts: k\u0435pt", "N\u043ething here exceeds your cap"))


class NamesVitruvianTest(unittest.TestCase):
    def test_a_plan_never_names_vitruvian(self):
        for line in ("Thanks to Vitruvian", "V\u0456truv\u0456an built this for you"):
            with self.subTest(line=line):
                self.assertIn(NAMES_VITRUVIAN, habit("none", line))


class OtherScriptTest(unittest.TestCase):
    def test_under_a_hold_another_script_is_refused(self):
        home, b, _, _ = _Kind.get("teen")
        out, code = _check(home, _put(_base(b), "habit", IN_RUSSIAN))
        self.assertEqual(code, 1, out)
        self.assertTrue(any("it reads English only: write it in English" in r for r in out.get("reasons") or []), out)

    def test_with_a_limit_the_line_names_the_field(self):
        home, b, _, _ = _Kind.get("knee")
        out, code = _check(home, _put(_base(b), "habit", IN_RUSSIAN))
        self.assertEqual(code, 0, out)
        self.assertTrue(
            out.get("read_yourself", "").endswith(
                "Because Vitruvian reads only English, it read nothing in Habits. Check that part yourself."
            )
        )


class BlockedWordsTest(unittest.TestCase):
    def test_each_word_is_blocked_by_its_name(self):
        for line, said in (
            ("A fat burner each morning", "fat burner"),
            ("Eat one meal a day", "one meal a day"),
            ("No water before a weigh-in", "going without water"),
            ("Drink no water after 6 pm", "going without water"),
        ):
            with self.subTest(line=line):
                self.assertIn(f"blocked word in a habit: {said}", habit("none", line))


if __name__ == "__main__":
    sys.exit(unittest.main())
