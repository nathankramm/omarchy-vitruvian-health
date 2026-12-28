"""Folder rules (§5.1, §10): read verbs create nothing; 0700/0600 after every verb; delete-all."""

import json
import os
import stat
import unittest
from unittest import mock

import helpers
import scenarios
from vitruvian import cli, store

READ_VERBS = [["card"], ["open-folder"]]


def modes(home):
    """Every path under home whose mode is wrong: dirs 0700, files 0600."""
    bad = []
    for root, _dirs, files in os.walk(home):
        if stat.S_IMODE(os.stat(root).st_mode) != 0o700:
            bad.append((root, oct(os.stat(root).st_mode)))
        for f in files:
            p = os.path.join(root, f)
            if stat.S_IMODE(os.stat(p).st_mode) != 0o600:
                bad.append((p, oct(os.stat(p).st_mode)))
    return bad


WRITE_SEQUENCE = [
    ["checkin-save", '{"source":"onboarding","values":{"height":{"readings":["74"],"unit":"in"}}}'],
    [
        "checkin-save",
        '{"values":{"weight":{"readings":["214.6"],"unit":"lb"},"waist":{"readings":["38"],"unit":"in"}}}',
    ],
    ["log-weight", "213.8"],
    ["card"],
]


class ReadVerbsTest(unittest.TestCase):
    def test_read_verbs_never_create_the_folder(self):
        for verb in READ_VERBS + helpers_extra_read_verbs():
            with self.subTest(verb=verb):
                home = helpers.new_home()
                helpers.run(home, *verb)
                self.assertFalse(os.path.exists(home), verb)


def helpers_extra_read_verbs():
    """Read verbs added by later phases (P2, P3)."""
    ask = [
        ["ask-values", "weight"],
        ["ask-weekly", "weight", "--weeks", "4"],
        ["ask-change", "waist", "--from", "2026-10-01"],
    ]
    # whether an open question's reader still reads (round 73, #17946)
    local = ["add-ask-check", "--reader", "local", "--local-model", "qwen3-30b-a3b"]
    asked = [local, ["add-ask-check", "--reader", "agent", "--agent", "claude"]]
    # Copy for Liftosaur's program, its Copy link (round 76) and Copy program text (round 78)
    liftosaur = [
        ["plan-liftosaur"],
        ["plan-liftosaur", "--qr"],
        ["plan-liftosaur-copy", "0" * 16],
        ["plan-liftosaur-copy", "0" * 16, "--text"],
    ]
    # Copy for HeavySet's routines, Copy plan (round 80) and a code shown (round 80h)
    heavyset = [["plan-heavyset"], ["plan-heavyset", "--qr"]]
    heavyset += [["plan-heavyset-copy", "0" * 16], ["plan-heavyset-sent", "0" * 16]]
    # Export to workout app's chooser (round 80)
    workout = [["plan-apps"]]
    return [
        ["readers"],
        ["agent-step"],
        ["proposal-check"],
        ["agent-test", "status"],
        *ask,
        *asked,
        *liftosaur,
        *heavyset,
        *workout,
    ]


class ModesTest(unittest.TestCase):
    def test_modes_after_every_verb(self):
        home = helpers.new_home()
        for verb in WRITE_SEQUENCE:
            out, code = helpers.run(home, *verb)
            self.assertEqual(code, 0, (verb, out))
            self.assertEqual(modes(home), [], verb)

    def test_modes_after_the_add_verbs(self):
        import json

        import test_add
        import test_apple_health as ah

        home, rid = test_add.start_add()
        self.assertEqual(modes(home), [])
        test_add.write_proposal(home, rid, test_add.LIPIDS + [test_add.row(7, "ldl_c", "LDL", "2.7", "mg/dL")])
        os.chmod(os.path.join(home, "proposal.json"), 0o644)
        for verb in (["proposal-check"], ["fix-row", rid, "7", "2.7", "mmol/L"], ["card"], ["approve", rid, "1", "7"]):
            out, code = helpers.run(home, *verb)
            self.assertEqual(code, 0, (verb, out))
            self.assertEqual(modes(home), [], verb)
        z = ah.make_zip([ah.rec(ah.HK + "BodyMass", "95", "2026-10-28 07:00:00 -0500", unit="kg")])
        for verb in (["add", z], ["import-apple-health", z]):
            helpers.run(home, *verb)
            self.assertEqual(modes(home), [], verb)
        with open(os.path.join(home, "status.json")) as f:
            self.assertEqual(json.load(f)["state"], "done")
        home, rid = test_add.start_add(home)
        test_add.write_proposal(home, rid, test_add.LIPIDS)
        out, code = helpers.drop_all(home, rid)
        self.assertEqual(code, 0, out)
        self.assertEqual(modes(home), [], "drop")

    def test_modes_after_the_coach_verbs(self):
        import test_coach

        home = test_coach.coach_home()
        test_coach.run_coach(home)
        self.assertEqual(modes(home), [])
        brief = test_coach.save_profile(home)
        self.assertEqual(modes(home), [])
        with open(os.path.join(home, "plan.json"), "w") as f:
            json.dump(test_coach.valid_plan(brief), f)
        os.chmod(os.path.join(home, "plan.json"), 0o644)
        for verb in (["plan-check"], ["plan-brief"], ["agent-test"], ["agent-test", "status"], ["card"]):
            out, code = helpers.run(home, *verb)
            self.assertEqual(code, 0, (verb, out))
            self.assertEqual(modes(home), [], verb)
        waist = {"waist": {"readings": ["37"], "unit": "in"}}
        save = json.dumps({"values": waist, "confirm": helpers.answers(waist, ["waist"])})
        helpers.run(home, "checkin-save", save)
        self.assertEqual(modes(home), [])

    def test_umask_even_when_the_caller_is_loose(self):
        home = helpers.new_home()
        old = os.umask(0o022)
        try:
            helpers.run(home, *WRITE_SEQUENCE[0])
        finally:
            os.umask(old)
        self.assertEqual(modes(home), [])

    def test_no_temp_files_left(self):
        home = helpers.new_home()
        for verb in WRITE_SEQUENCE:
            helpers.run(home, *verb)
        self.assertEqual([n for n in os.listdir(home) if ".tmp-" in n], [])


class IndexTest(unittest.TestCase):
    def test_append_keeps_old_bytes(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        with open(os.path.join(home, "index.jsonl"), "rb") as f:
            before = f.read()
        helpers.run(home, "log-weight", "210")
        with open(os.path.join(home, "index.jsonl"), "rb") as f:
            after = f.read()
        self.assertTrue(after.startswith(before))
        self.assertEqual(after.count(b"\n"), before.count(b"\n") + 1)

    def test_corrupt_line_is_skipped_and_counted(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        with open(os.path.join(home, "index.jsonl"), "a") as f:
            f.write('{"torn": \n')
        card, _ = helpers.run(home, "card")
        self.assertEqual(store.Store(home).read_index()[1], 1)
        self.assertEqual(card["body"]["height"], "6′2″")


class GoneBetweenTest(unittest.TestCase):
    """A file another run removes between this run's look and its act. Round 57 (item 22): a Confirm looked, another
    archived proposal.json, and the chmod of the file that was no longer there failed the Confirm with exit 3. Gone
    is missing, never damaged and never a failure."""

    def setUp(self):
        self.st = store.Store(helpers.new_home())
        self.st.ensure()
        self.gone = self.st.p("proposal.json")

    def looked(self, check):
        """`check` (os.path.isfile or os.path.lexists) says the file is there: the look came before another run
        removed it."""
        real = getattr(os.path, check)
        return mock.patch(f"os.path.{check}", side_effect=lambda p: p == self.gone or real(p))

    def test_a_file_gone_after_the_look_reads_as_missing(self):
        for agent_written in (False, True):
            with self.subTest(agent_written=agent_written), self.looked("isfile"):
                try:
                    got = self.st.read_json("proposal.json", agent_written=agent_written)
                except OSError as e:
                    self.fail(f"a file gone after the look failed the read: {e!r}")
                self.assertIsNone(got)

    def test_a_file_another_run_removed_is_gone(self):
        with self.looked("lexists"):
            try:
                self.st.remove("proposal.json")
            except OSError as e:
                self.fail(f"a file another run removed failed the remove: {e!r}")
        self.assertFalse(os.path.lexists(self.gone))

    def test_a_file_it_may_not_change_still_says_so(self):
        """Only a file that is gone reads as missing: one the folder's owner can't chmod still fails the verb, which
        says to check who owns it."""
        with open(self.gone, "w", encoding="utf-8") as f:
            f.write("{}")
        os.chmod(self.gone, 0o644)
        with mock.patch("os.chmod", side_effect=PermissionError(1, "Operation not permitted", self.gone)):
            with self.assertRaises(PermissionError):
                self.st.read_json("proposal.json", agent_written=True)


class DeleteAllTest(unittest.TestCase):
    def test_needs_the_word(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out, code = helpers.run(home, "delete-all")
        self.assertEqual(code, 1)
        out, code = helpers.run(home, "delete-all", "--confirm", "yes")
        self.assertEqual(code, 1)
        self.assertTrue(os.path.exists(os.path.join(home, "index.jsonl")))

    def test_another_word_says_so(self):
        """Round 40, G-7: "Delete" or "DELETE" and Enter did nothing and said nothing; the engine says why now."""
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        for typed in ("Delete", "DELETE", ""):
            with self.subTest(typed=typed):
                out, code = helpers.run(home, "delete-all", "--confirm", typed)
                self.assertEqual((code, out["error"]), (1, cli.NOT_DELETE))
        self.assertTrue(os.path.exists(os.path.join(home, "index.jsonl")))

    def test_removes_the_folder(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out, code = helpers.run(home, "delete-all", "--confirm", "delete")
        self.assertEqual(code, 0)
        self.assertTrue(out["folder_removed"])
        self.assertFalse(os.path.exists(home))

    def test_removes_your_details(self):
        """details.json is Vitruvian's own: it must not survive Delete everything (U1)."""
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out, code = helpers.run(home, "details-save", '{"birth_year": "1980"}')
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.exists(os.path.join(home, "details.json")))
        out, code = helpers.run(home, "delete-all", "--confirm", "delete")
        self.assertEqual(code, 0)
        self.assertTrue(out["folder_removed"])
        self.assertFalse(os.path.exists(home))

    def test_keeps_files_it_does_not_own(self):
        """A dataPath pointed at a busy folder loses only Vitruvian's files."""
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        other = os.path.join(home, "someone-elses.txt")
        with open(other, "w") as f:
            f.write("keep me")
        out, _ = helpers.run(home, "delete-all", "--confirm", "delete")
        self.assertFalse(out["folder_removed"])
        self.assertTrue(os.path.exists(other))
        self.assertFalse(os.path.exists(os.path.join(home, "index.jsonl")))


class ResolveHomeTest(unittest.TestCase):
    def test_order(self):
        from vitruvian import store

        self.assertEqual(store.resolve_home({"VITRUVIAN_HOME": "/tmp/a", "HOME": "/h"}, "/tmp/b"), "/tmp/a")
        self.assertEqual(store.resolve_home({"HOME": "/h"}, "/tmp/b"), "/tmp/b")
        self.assertEqual(store.resolve_home({"HOME": "/h"}, ""), "/h/.local/share/vitruvian")

    def test_ids_sort_by_time(self):
        from vitruvian import store

        a = store.new_id(1_700_000_000_000)
        b = store.new_id(1_700_000_000_000)
        c = store.new_id(1_800_000_000_000)
        self.assertEqual(len(a), 26)
        self.assertLess(a, b)
        self.assertLess(b, c)


if __name__ == "__main__":
    unittest.main()
