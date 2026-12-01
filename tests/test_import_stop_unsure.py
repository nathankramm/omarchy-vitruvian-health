"""Round 54 (R54-3): Stop import signals only the import's own process, told by its number and its verb on its command
line (round 38, D2-8). Where the process table can't be read, that can't be told, and nothing is signaled. No test
ran there, so the second look could go: a number in status.json would have been signaled on Vitruvian's word alone.
Every process here is the test's own."""

import os
import sys
import unittest
from unittest import mock

import helpers
import scenarios
from test_import_stop import _stand_in, _write_status
from vitruvian import cli, runs, verbs_add


class UnsureTest(unittest.TestCase):
    def test_where_the_process_table_cant_be_read_nothing_is_signaled(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        proc = _stand_in("import-apple-health")
        self.addCleanup(proc.wait)
        self.addCleanup(proc.kill)
        _write_status(home, {"state": "running", "pid": proc.pid, "verb": "import-apple-health"})
        ctx = cli.Ctx({**os.environ, "VITRUVIAN_HOME": home, "VITRUVIAN_TODAY": "2026-10-30"}, "", "us")
        with mock.patch.object(runs, "PROC", os.path.join(home, "no-process-table")):
            out, code = verbs_add.verb_import_stop(ctx, [])
        self.assertEqual((code, out), (0, {"ok": True, "stopped": False}))
        self.assertIsNone(proc.poll(), "a process was signaled that could not be told to be the import's")


if __name__ == "__main__":
    sys.exit(unittest.main())
