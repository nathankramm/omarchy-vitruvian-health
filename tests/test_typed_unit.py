"""A weigh-in typed "199.8 lbs" or "199,8" was "not a number" (round 30, G-11; round 31's Skipped list): the box's
own unit typed after it, and a decimal comma no thousands could mean, are read; another unit is asked for in the
box's, never converted unasked."""

import json
import unittest

import helpers


def weigh_in(text, unit="lb"):
    home = helpers.new_home()
    helpers.run(home, "checkin-save", '{"source":"onboarding","values":{"height":{"feet":"6","inches":"0"}}}')
    payload = {"values": {"weight": {"readings": [text], "unit": unit}}}

    out, code = helpers.run(home, "checkin-save", json.dumps(payload))
    return out["results"]["weight"]


class TypedUnitTest(unittest.TestCase):
    def test_the_boxs_own_unit_and_a_decimal_comma_are_read(self):
        for text in ("199.8 lbs", "199.8 lb", "199.8lbs", "199,8", "199.8 pounds"):
            with self.subTest(text=text):
                self.assertEqual(weigh_in(text)["status"], "ok", text)

    def test_another_unit_is_asked_for_in_the_boxs(self):
        got = weigh_in("90.6 kg")
        self.assertEqual(got["status"], "refused")
        self.assertEqual(got["reason"], '"90.6 kg" is in kg, and this box takes lb: type it in lb.')

    def test_words_are_still_not_a_number(self):
        self.assertEqual(weigh_in("about 200")["reason"], '"about 200" is not a number.')


if __name__ == "__main__":
    unittest.main()
