"""Round 35, D1-3 and D2-3 (R30-D1-10): a second Add started while a large zip was still being hashed passed the "no
Add waiting" check, then took away the scratch folder of the request the first had just written, before the lock
refused it; the first's agent was launched on a folder that no longer existed, and the refused Add's own copy (up to
1 GB) stayed. And two Adds of one export started together both started an import, saving every value twice. The last
job's scratch copy now goes only under the lock and only when its job has ended, a refused Add takes its own copy
away, and an import starts under the lock. Every file is synthetic."""

import concurrent.futures
import datetime as dt
import os
import tempfile
import types
import unittest
import zipfile

import helpers
import scenarios
from test_health_connect import at, hcf, write
from vitruvian import launch, store, unzip, verbs_add


def _ctx(home):
    now = dt.datetime(2026, 10, 30, 9, 0, tzinfo=dt.timezone(dt.timedelta(hours=-5)))
    env = dict(os.environ, VITRUVIAN_HOME=home, VITRUVIAN_DRY_LAUNCH="1")
    claude = launch.Snapshot("claude")
    return types.SimpleNamespace(
        store=store.Store(home), env=env, today=now.date(), now=now, sys="us", agent=claude.line, opens=claude
    )


def _zip(name, text):
    path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), name)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("labs.txt", text)
    return path


class HashingTest(unittest.TestCase):
    def test_the_second_never_takes_the_firsts_folder(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out, code = helpers.run(home, "add", _zip("big.zip", "LDL 104 mg/dL"))
        self.assertEqual(code, 0, out)
        first = store.Store(home).read_json("request.json")["unpacked"]
        self.assertTrue(os.path.isdir(first))
        # the second Add, its own "no Add waiting" check passed before the first wrote its request
        ctx = _ctx(home)
        found = unzip.unpack(_zip("more.zip", "HDL 52 mg/dL"), verbs_add.EXPORTS, ctx.store.p(unzip.FOLDER))
        got, code = verbs_add._send(ctx, "0" * 64, None, "more.zip", found)
        self.assertEqual(code, 1, got)
        self.assertTrue(os.path.isdir(first), "the first Add's folder was taken")
        self.assertFalse(os.path.exists(found.folder), "the refused Add's copy stayed")


class ImportTogetherTest(unittest.TestCase):
    def test_one_import_starts(self):
        e = hcf.Export()
        e.weight(at(28, 7), 95000.0, e.app("com.example.scale", "Scale App"))
        export = write(e)
        for attempt in range(6):
            with self.subTest(attempt=attempt):
                home = helpers.new_home()
                helpers.write_index(home, scenarios.height_only())
                with concurrent.futures.ThreadPoolExecutor(2) as pool:
                    got = list(pool.map(lambda h: helpers.run(h, "add", export, check=False), [home, home]))
                self.assertEqual(sorted(code for _, code in got), [0, 1], got)


if __name__ == "__main__":
    unittest.main()
