"""Round 30, D1-11: once the first Add's wait had ended, its agent's late `proposal-check` took away proposal.json even
when the second Add's agent had just written it, so the second's check failed with "no proposal.json" and its
document was never saved. A late answer may carry the next Add's id (the skill copies it from request.json), so the id
can't say whose a proposal is. Each Add now gives its agent an answer key in its prompt only, never in a file:
proposal.json carries it, the waiting Add's own answer stays through a late check, and an answer with another Add's
key is refused. Every document is synthetic."""

import json
import os
import re
import time
import unittest

import helpers
import scenarios
from test_add import LAB, LIPIDS, check, row, write_proposal


def _add(home):
    out, code = helpers.run(home, "add", LAB)
    assert code == 0, out
    prompt = " ".join(out["command"])
    key = re.search(r"\"answer_key\": \"([0-9a-f]+)\"", prompt).group(1)
    return out["request_id"], key


def _age(home, seconds):
    path = os.path.join(home, "request.json")
    then = time.time() - seconds
    os.utime(path, (then, then))


class LateCheckTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())

    def test_the_key_is_in_the_prompt_never_in_the_request(self):
        rid, key = _add(self.home)
        with open(os.path.join(self.home, "request.json"), encoding="utf-8") as f:
            self.assertNotIn(key, f.read())

    def test_a_late_check_leaves_the_next_adds_own_answer(self):
        first, _ = _add(self.home)
        _age(self.home, 11 * 60)
        second, key = _add(self.home)
        write_proposal(self.home, second, LIPIDS, answer_key=key)
        out, code = helpers.run(self.home, "proposal-check", "--request", first, check=False)
        self.assertNotEqual(code, 0, out)
        self.assertTrue(os.path.exists(os.path.join(self.home, "proposal.json")))
        out, code = helpers.run(self.home, "proposal-check", "--request", second)
        self.assertEqual(code, 0, out)

    def test_a_late_answer_with_its_own_key_is_refused_and_taken_away(self):
        first, first_key = _add(self.home)
        _age(self.home, 11 * 60)
        second, _ = _add(self.home)
        # the late agent copied the next Add's id from request.json, its own key from its prompt
        write_proposal(self.home, second, LIPIDS, answer_key=first_key)
        out, code = check(self.home)
        self.assertNotEqual(code, 0, out)
        self.assertIn("answer_key", json.dumps(out))
        helpers.run(self.home, "proposal-check", "--request", first, check=False)
        self.assertFalse(os.path.exists(os.path.join(self.home, "proposal.json")))

    def test_a_late_answer_never_takes_the_next_review(self):
        """Round 40, D2-3: the next Add's Review, a row saved and one waiting, was overwritten by the earlier Add's late
        answer: the waiting row went without a word, and Add waited again for an answer that had come."""
        first, first_key = _add(self.home)
        _age(self.home, 11 * 60)
        second, key = _add(self.home)
        rows = [LIPIDS[1], row(3, "hdl_c", "HDL CHOLESTEROL", "52", "")]
        write_proposal(self.home, second, rows, answer_key=key)
        out, code = helpers.run(self.home, "proposal-check", "--request", second)
        self.assertEqual((code, out["saved"], out["waiting"]), (0, 1, 1), out)
        for late in ("card", "check"):
            with self.subTest(late=late):
                write_proposal(self.home, first, LIPIDS, answer_key=first_key)
                if late == "check":
                    out, code = helpers.run(self.home, "proposal-check", "--request", first, check=False)
                    self.assertNotEqual(code, 0, out)
                card, _ = helpers.run(self.home, "card")
                self.assertEqual((card["review"] or {}).get("id"), second, card["review"])
                self.assertEqual([r["row"] for r in card["review"]["rows"]], [3])
                self.assertFalse(card["waiting"]["add"], card["waiting"])

    def test_the_review_copy_goes_with_the_review(self):
        rid, key = _add(self.home)
        write_proposal(self.home, rid, [LIPIDS[1], row(3, "hdl_c", "HDL CHOLESTEROL", "52", "")], answer_key=key)
        helpers.run(self.home, "proposal-check", "--request", rid)
        stamp = os.path.join(self.home, "proposal-check.json")
        with open(stamp, encoding="utf-8") as f:
            self.assertIn("review", json.load(f))
        helpers.run(self.home, "discard", rid)
        with open(stamp, encoding="utf-8") as f:
            self.assertNotIn("review", json.load(f))

    def test_the_archive_keeps_no_key(self):
        rid, key = _add(self.home)
        write_proposal(self.home, rid, LIPIDS, answer_key=key)
        out, code = helpers.run(self.home, "proposal-check", "--request", rid)
        self.assertEqual(code, 0, out)
        with open(os.path.join(self.home, "proposals", f"{rid}.json"), encoding="utf-8") as f:
            self.assertNotIn(key, f.read())


if __name__ == "__main__":
    unittest.main()
