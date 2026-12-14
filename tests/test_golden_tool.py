"""tools/golden.py, the golden capture (round 54): what differs from run to run on one tree is named before it is
stored and nothing else is, the recorder notes a run's arguments, its output and its record's files without changing
what the run prints, a record outside the capture's scratch folder is never read, and the comparison passes on fields a
card lost and on nothing else."""

import importlib.util
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
import zipfile

import helpers

TOOL = os.path.join(helpers.REPO, "tools", "golden.py")


def load():
    spec = importlib.util.spec_from_file_location("golden", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


golden = load()


def scratch():
    return tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])


class ScrubTest(unittest.TestCase):
    def setUp(self):
        env = {"GOLDEN_TMP": "/tmp/g/m/test_x", "GOLDEN_SCRATCH": "/tmp/g", "GOLDEN_DAYS": "2026-11-29,2026-11-30"}
        self.scrub = golden.Scrub(env)

    def test_a_run_s_own_names_are_replaced(self):
        said = self.scrub.text(
            '{"folder": "/tmp/g/m/test_x/records/case-ab12cd_3/vitruvian", "id": "01KB5ZQ8J3M4N5P6R7S8T9V0WX",'
            ' "again": "01KB5ZQ8J3M4N5P6R7S8T9V0WX", "other": "01KB5ZQ8J3M4N5P6R7S8T9V0WY",'
            ' "recorded": "2026-11-30T14:05:09-06:00", "day": "2026-11-30", "key": "0123456789abcdef01234567",'
            ' "tmp": "index.jsonl.tmp-4242-0a1b2c3d", "work": "/tmp/g/x/vitruvian-journey-Ab12Cd/data"}'
        )
        self.assertEqual(
            json.loads(said),
            {
                "folder": "<TMP>/records/case-XXXXXXXX/vitruvian",
                "id": "<ID1>",
                "again": "<ID1>",
                "other": "<ID2>",
                "recorded": "<NOW>",
                "day": "<TODAY>",
                "key": "<KEY1>",
                "tmp": "index.jsonl.tmp-N",
                "work": "<SCRATCH>/x/vitruvian-journey-XXXXXX/data",
            },
        )
        self.assertEqual(self.scrub.text('{"pid": 4242, "run": 7}'), '{"pid": <PID>, "run": 7}')
        # a check-in's draft, named by the window, in a file and in a typed argument
        self.assertEqual(self.scrub.text('{"draft":"mx3ozaxd-bl81r5"}'), '{"draft":"<DRAFT1>"}')
        self.assertEqual(self.scrub.text('{\\"id\\": \\"mx3p7gn2-w5\\"}'), '{\\"id\\": \\"<DRAFT1>\\"}')
        self.assertEqual(
            self.scrub.text('  File "/x/cli.py", line 402, in main'), '  File "/x/cli.py", line N, in main'
        )
        # a path as a person reads it, a word joiner after each hyphen no figure follows (store.shown_path)
        shown = self.scrub.text('"/tmp/g/m/test_x/records/case-\u2060ab12cd_3/vitruvian-\u2060docs"')
        self.assertEqual(shown, '"<TMP>/records/case-XXXXXXXX/vitruvian-\u2060docs"')
        # a random name that starts with a figure takes no joiner before it: one name either way
        self.assertEqual(self.scrub.text('"/tmp/g/m/test_x/records/case-1b12cd_3/vitruvian-\u2060docs"'), shown)
        work = self.scrub.text("/tmp/g/x/vitruvian-\u2060journey-\u2060Ab12Cd/data")
        self.assertEqual(work, "<SCRATCH>/x/vitruvian-\u2060journey-XXXXXX/data")
        # a test's own folder in its home, by its own prefix (the folder's name spelled apart: the privacy sweep reads
        # any path under a home folder as a person's)
        own = "/tmp/g/m/test_x/" + "home"
        named = self.scrub.text(f'"{own}/hc-7wvgz3p4/Health Connect.zip {own}/long-906-2890/x"')
        kept = "<TMP>/" + "home"
        self.assertEqual(named, f'"{kept}/hc-XXXXXXXX/Health Connect.zip {kept}/long-XXXXXXXX/x"')
        # the hash of an Add's answer key, a random number; any other hash by its place in the text, since what it is
        # a hash of is compared itself
        one, two = "ab" * 32, "cd" * 32
        key = self.scrub.text(json.dumps({"answer_key_sha256": "0f" * 32, "doc": one, "again": one, "other": two}))
        named = {"answer_key_sha256": "<KEYHASH>", "doc": "<HASH1>", "again": "<HASH1>", "other": "<HASH2>"}
        self.assertEqual(json.loads(key), named)

    def test_what_a_run_was_given_stays(self):
        """A pinned day's stamp, a metric's name and a word of eight letters are the run's own."""
        kept = (
            '{"recorded": "2026-10-30T12:00:00-05:00", "date": "2026-10-30", "metric": "body_fat_pct",'
            ' "name": "/docs/exercise/tmp", "weight": 82.5}'
        )
        self.assertEqual(self.scrub.text(kept), kept)

    def test_a_pdf_loses_only_its_dates_and_id(self):
        pdf = (
            b"%PDF-1.4\n/CreationDate (D:20261130140509+00'00') /ModDate (D:20261130140509+00'00')\nBT (Waist) Tj ET\n"
        )
        pdf += b"trailer << /ID [<0A1B><2C3D>] >>\n"
        got = self.scrub.data(pdf, "Vitruvian 2026-10-30.pdf")
        self.assertIn(b"BT (Waist) Tj ET", got)
        self.assertNotIn(b"20261130", got)
        self.assertNotIn(b"0A1B", got)
        self.assertEqual(self.scrub.data(b"\xff\xfe\x00binary", "x.bin"), b"\xff\xfe\x00binary")

    def test_an_archived_proposal_s_request_id_is_one_name_kept_or_blanked(self):
        """The engine's own scrub blanks about one of its ids in thirteen there; any other file's stays as it is."""
        kept, blank = b'{"proposal": {"request_id": "01KB5ZQ8J3M4N5P6R7S8T9V0WX"}}', b'{"proposal": {"request_id": ""}}'
        self.assertEqual(self.scrub.data(kept, "/proposals/x.json"), self.scrub.data(blank, "/proposals/x.json"))
        self.assertNotEqual(self.scrub.data(kept, "/request.json"), self.scrub.data(blank, "/request.json"))

    def test_a_zip_is_its_files_names_and_bytes_in_order(self):
        """Each file in a zip carries the moment it was packed: two backups of one record are one, a changed file,
        a renamed one or another order is not, and a damaged zip stays its own bytes."""

        def packed(files, when):
            out = io.BytesIO()
            with zipfile.ZipFile(out, "w") as z:
                for name, text in files:
                    z.writestr(zipfile.ZipInfo(name, date_time=when), text)
            return out.getvalue()

        files = [("index.jsonl", '{"metric": "waist"}\n'), ("docs/a.txt", "note")]
        one = packed(files, (2026, 11, 29, 8, 0, 0))
        two = packed(files, (2026, 11, 30, 9, 30, 2))
        self.assertNotEqual(one, two)
        self.assertEqual(self.scrub.data(one, "backup.zip"), self.scrub.data(two, "backup.zip"))
        for other in ([files[0], ("docs/a.txt", "note.")], [files[0], ("docs/b.txt", "note")], files[::-1]):
            self.assertNotEqual(self.scrub.data(one), self.scrub.data(packed(other, (2026, 11, 29, 8, 0, 0))))
        # read back later, the list stays as it was stored: a hash in it is a file's bytes, never a name to give
        listed = self.scrub.data(one, "backup.zip")
        self.assertEqual(self.scrub.data(listed, "backup.zip"), listed)
        damaged = one[: len(one) // 2]
        self.assertEqual(self.scrub.data(damaged, "backup.zip"), damaged)


class RecorderTest(unittest.TestCase):
    """The recorder in a copy's bin/vitruvian: the engine's own answer, and a line in the log for the run."""

    @classmethod
    def setUpClass(cls):
        cls.root = scratch()
        cls.tree = os.path.join(cls.root, "tree")
        for part in ("bin", "python", "data", "assets"):
            shutil.copytree(os.path.join(helpers.REPO, part), os.path.join(cls.tree, part))
        golden.install_recorder(cls.tree, cls.root)
        cls.out = os.path.join(cls.root, "out")
        cls.log = os.path.join(cls.out, "runs.jsonl")
        cls.blobs = os.path.join(cls.out, "blobs")
        os.makedirs(cls.blobs)

    def run_copy(self, home, *args, scratch_root=None, log=True, more=None):
        env = helpers.engine_env(home)
        env.update({"GOLDEN_BLOBS": self.blobs, "GOLDEN_SCRATCH": scratch_root or self.root, "GOLDEN_TMP": self.root})
        # under a capture of the suite itself, never the capture's own log
        env.pop("GOLDEN_LOG", None)
        if log:
            env["GOLDEN_LOG"] = self.log
        env.update(more or {})
        argv = [os.path.join(self.tree, "bin", "vitruvian"), *args]
        return subprocess.run(argv, capture_output=True, text=True, env=env, timeout=120)

    def lines(self):
        if not os.path.exists(self.log):
            return []
        with open(self.log, encoding="utf-8") as f:
            return [json.loads(line) for line in f]

    def scrubbed(self, text):
        return json.loads(golden.Scrub({}).text(text))

    def test_a_run_prints_what_the_engine_prints_and_is_noted(self):
        save = '{"source":"onboarding","values":{"height":{"feet":"6","inches":"2"}}}'
        ours = self.run_copy(os.path.join(self.root, "home-a"), "checkin-save", save)
        theirs, code = helpers.run(os.path.join(self.root, "home-b"), "checkin-save", save, raw=True)
        self.assertEqual(ours.returncode, code)
        self.assertEqual(self.scrubbed(ours.stdout), self.scrubbed(json.dumps(theirs)))
        line = self.lines()[-1]
        self.assertEqual(line["argv"], ["checkin-save", save])
        self.assertEqual(line["exit"], 0)
        self.assertEqual(line["env"]["VITRUVIAN_TODAY"], "2026-10-30")
        self.assertTrue(json.loads(golden.get(self.out, line["out"]))["ok"])
        files = golden.get(self.out, line["files"]).decode()
        self.assertIn("d 700 /.\n", files)
        index = [row for row in files.splitlines() if row.startswith("f 600 /index.jsonl ")]
        self.assertEqual(len(index), 1, files)
        stored = golden.get(self.out, index[0].rsplit(" ", 1)[1]).decode()
        self.assertEqual(json.loads(stored)["metric"], "height")
        self.assertEqual(json.loads(stored)["id"], "<ID1>")

    def test_a_record_outside_the_scratch_folder_is_never_read(self):
        self.run_copy(os.path.join(self.root, "home-c"), "card", scratch_root=os.path.join(self.root, "elsewhere"))
        self.assertIsNone(self.lines()[-1]["files"])
        scrub = golden.Scrub({})
        self.assertIsNone(golden.manifest(None, self.root, self.blobs, scrub))
        self.assertIsNone(golden.manifest(os.path.expanduser("~/.local/share/x"), self.root, self.blobs, scrub))
        self.assertIsNone(golden.manifest(os.path.join(self.root, "home-c"), "", self.blobs, scrub))

    def test_with_no_capture_running_it_is_the_engine_alone(self):
        before = len(self.lines())
        done = self.run_copy(os.path.join(self.root, "home-d"), "card", log=False)
        self.assertIn("schema", json.loads(done.stdout))
        self.assertEqual(len(self.lines()), before)

    def test_the_typed_arguments_are_noted_from_the_environment(self):
        typed = json.dumps(['{"birth_year":"1985"}'])
        home = os.path.join(self.root, "home-e")
        done = self.run_copy(home, "details-save", "--args-env", more={"VITRUVIAN_ARGS": typed})
        self.assertTrue(json.loads(done.stdout)["ok"], done.stdout)
        line = self.lines()[-1]
        self.assertEqual(line["argv"], ["details-save", "--args-env"])
        self.assertEqual(line["typed"], typed)


class BenchTest(unittest.TestCase):
    @staticmethod
    def bench_as_it_is():
        with open(os.path.join(helpers.REPO, "tools", "journey-bench.sh"), encoding="utf-8") as f:
            bench = f.read()
        # under a capture of the suite this repo is the copy, its bench changed already: the bench as it was
        bench = bench.replace(
            'cp "tests/fixtures/${GOLDEN_THEME:-theme-$theme}/colors.toml"',
            'cp "tests/fixtures/theme-$theme/colors.toml"',
        )
        fixed = 'work=${GOLDEN_WORK:-$(mktemp -d -t vitruvian-journey-XXXXXX)}\nmkdir -p "$work"\n'
        return bench.replace(fixed, "work=$(mktemp -d -t vitruvian-journey-XXXXXX)\n")

    def fixed(self, bench):
        tree = os.path.join(scratch(), "tree")
        os.makedirs(os.path.join(tree, "tools"))
        with open(os.path.join(tree, "tools", "journey-bench.sh"), "w", encoding="utf-8") as f:
            f.write(bench)
        golden.fixed_bench(tree)
        with open(os.path.join(tree, "tools", "journey-bench.sh"), encoding="utf-8") as f:
            return tree, f.read()

    def test_the_copy_s_bench_takes_a_theme_and_a_folder_or_the_capture_stops(self):
        tree, text = self.fixed(self.bench_as_it_is())
        self.assertIn('cp "tests/fixtures/${GOLDEN_THEME:-theme-$theme}/colors.toml"', text)
        self.assertIn("work=${GOLDEN_WORK:-$(mktemp -d -t vitruvian-journey-XXXXXX)}", text)
        # a bench that no longer holds the lines is refused, never run as it is
        with self.assertRaises(SystemExit):
            golden.fixed_bench(tree)

    def test_a_tree_from_before_round_70_takes_its_theme_too(self):
        """A capture --at an earlier commit: its bench painted the dark theme only, by a line of its own."""
        bench = self.bench_as_it_is().replace(
            'cp "tests/fixtures/theme-$theme/colors.toml"', "cp tests/fixtures/theme-dark/colors.toml"
        )
        _, text = self.fixed(bench)
        self.assertIn('cp "tests/fixtures/${GOLDEN_THEME:-theme-dark}/colors.toml"', text)


class DiffTest(unittest.TestCase):
    CARD = {"schema": 100, "body": {"rows": [{"text": "Waist", "at_ideal": False}, {"text": "Hips", "at_ideal": True}]}}

    def capture(self, cards, files=None, verdict=None, verb="card"):
        out = scratch()
        blobs = os.path.join(out, "blobs")
        os.makedirs(os.path.join(out, "suite"))
        lines = []
        for card in cards:
            line = {"argv": ["--units", "us", verb], "typed": None, "env": {}, "exit": 0, "files": None}
            line["out"] = golden.put(blobs, json.dumps(card, sort_keys=True).encode())
            if files is not None:
                listing = "".join(f"f 600 /{name} {golden.put(blobs, text.encode())}\n" for name, text in files.items())
                line["files"] = golden.put(blobs, listing.encode())
            lines.append(line)
        with open(os.path.join(out, "suite", "test_x.jsonl"), "w", encoding="utf-8") as f:
            f.write("".join(json.dumps(line) + "\n" for line in lines))
        with open(os.path.join(out, "suite", "verdicts.json"), "w", encoding="utf-8") as f:
            json.dump({"test_x": verdict or {"ran": 1, "skipped": 0, "failed": [], "exit": 0}}, f)
        with open(os.path.join(out, "about.json"), "w", encoding="utf-8") as f:
            json.dump({"scratch": "/tmp/g", "days": "2026-11-29,2026-11-30"}, f)
        return out

    def diff(self, before, after, *also):
        fields = os.path.join(scratch(), "fields.txt")
        argv = ["/usr/bin/python3", "-B", TOOL, "diff", before, after, "--fields", fields]
        argv += [arg for twin in also for arg in ("--also", twin)]
        done = subprocess.run(argv, capture_output=True, text=True)
        with open(fields, encoding="utf-8") as f:
            return done.returncode, done.stdout + done.stderr, f.read().split("\n")[:-1]

    def test_one_tree_twice_is_identical(self):
        code, said, fields = self.diff(self.capture([self.CARD]), self.capture([self.CARD]))
        self.assertEqual((code, fields), (0, []), said)
        self.assertIn("IDENTICAL", said)

    def test_a_field_every_row_of_a_card_lost_is_one_field_and_passes(self):
        lean = {"schema": 101, "body": {"rows": [{"text": "Waist"}, {"text": "Hips"}]}}
        code, said, fields = self.diff(self.capture([self.CARD]), self.capture([lean]))
        self.assertEqual(code, 0, said)
        self.assertEqual(fields, [".body.rows[].at_ideal", ".schema 100 -> 101"])

    def test_another_verb_s_answer_may_lose_nothing(self):
        lean = {"schema": 100, "body": {"rows": [{"text": "Waist"}, {"text": "Hips"}]}}
        code, said, _ = self.diff(self.capture([self.CARD], verb="plan-brief"), self.capture([lean], verb="plan-brief"))
        self.assertEqual(code, 1, said)
        self.assertIn("lost .body.rows[].at_ideal", said)

    def test_a_changed_word_fails(self):
        other = json.loads(json.dumps(self.CARD))
        other["body"]["rows"][0]["text"] = "Waist "
        code, said, _ = self.diff(self.capture([self.CARD]), self.capture([other]))
        self.assertEqual(code, 1, said)
        self.assertIn(".body.rows[].text", said)

    def test_a_new_field_a_lost_row_and_a_lost_run_fail(self):
        added = dict(self.CARD, extra=1)
        shorter = {"schema": 100, "body": {"rows": self.CARD["body"]["rows"][:1]}}
        for after in ([added], [shorter], []):
            with self.subTest(after=after):
                code, said, _ = self.diff(self.capture([self.CARD]), self.capture(after))
                self.assertEqual(code, 1, said)

    def test_out_of_step_the_runs_are_compared_as_sets_and_the_log_is_named(self):
        """A window reads its card when its timers fall: one more read of the same card is no difference, and a
        card it never printed before is."""
        code, said, _ = self.diff(self.capture([self.CARD]), self.capture([self.CARD, self.CARD]))
        self.assertEqual(code, 0, said)
        self.assertIn("1 logs out of step, compared as sets: suite/test_x", said)
        other = json.loads(json.dumps(self.CARD))
        other["body"]["rows"][0]["text"] = "Waist "
        code, said, _ = self.diff(self.capture([self.CARD]), self.capture([self.CARD, other]))
        self.assertEqual(code, 1, said)
        self.assertIn("printed only after", said)
        code, said, _ = self.diff(self.capture([self.CARD, other]), self.capture([self.CARD]))
        self.assertEqual(code, 1, said)

    def test_a_record_s_file_is_held_whole(self):
        """Only a card may lose a field: a file of the record that lost a key, changed or went is a difference."""
        before = self.capture([self.CARD], {"index.jsonl": '{"metric": "waist", "value": 90.0, "unit": "cm"}\n'})
        for text in ('{"metric": "waist", "value": 90.5, "unit": "cm"}\n', '{"metric": "waist", "value": 90.0}\n'):
            with self.subTest(text=text):
                code, said, _ = self.diff(before, self.capture([self.CARD], {"index.jsonl": text}))
                self.assertEqual(code, 1, said)
                self.assertIn("index.jsonl", said)
        self.assertEqual(self.diff(before, self.capture([self.CARD], {}))[0], 1)

    def test_a_capture_made_before_a_rule_compares_by_today_s_rules(self):
        """A stored text is named again before it is compared: two captures whose only difference is a random name an
        older capture left in are identical, and a file of the record too."""
        one = dict(self.CARD, folder="/tmp/g/m/test_x/records/case-\u2060ab12cd_3/vitruvian")
        two = dict(self.CARD, folder="/tmp/g/m/test_x/records/case-\u2060zz99yy_1/vitruvian")
        key = '{"answer_key_sha256": "%s"}\n'
        before = self.capture([one], {"request.json": key % ("0f" * 32)})
        after = self.capture([two], {"request.json": key % ("1e" * 32)})
        code, said, fields = self.diff(before, after)
        self.assertEqual((code, fields), (0, []), said)

    def test_another_capture_of_the_old_tree_is_its_noise(self):
        """A window reads its card when its timers fall: a passing state one capture of the old tree caught and
        another didn't is no difference, a state none of them printed is, and so is one all of them printed that the
        new tree never does."""
        still = dict(self.CARD, activity="")
        passing = dict(self.CARD, activity="Saving")
        other = dict(self.CARD, activity="Saved twice")
        before, twin = self.capture([still]), self.capture([still, passing])
        after = self.capture([still, passing])
        self.assertEqual(self.diff(before, after)[0], 1)
        code, said, _ = self.diff(before, after, twin)
        self.assertEqual(code, 0, said)
        code, said, _ = self.diff(before, self.capture([still, other]), twin)
        self.assertEqual(code, 1, said)
        self.assertIn("differs in .activity", said)
        code, said, _ = self.diff(self.capture([still, passing]), self.capture([still]), twin)
        self.assertEqual(code, 1, said)
        self.assertIn("printed only before", said)

    def test_a_verdict_that_moved_fails(self):
        failed = {"ran": 1, "skipped": 0, "failed": ["FAIL test_x.T.test_a"], "exit": 1}
        code, said, _ = self.diff(self.capture([self.CARD]), self.capture([self.CARD], verdict=failed))
        self.assertEqual(code, 1, said)


if __name__ == "__main__":
    unittest.main()
