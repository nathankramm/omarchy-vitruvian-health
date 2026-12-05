"""Round 57, R54-3: round 38's B-4 made certain, read without a crash. Two proposal-checks of the record as it was
before either saved: the second finds the proposal archived by the first and leaves that archive whole. The test before
indexed the archive, so a second archive with no proposal in it made it crash, never fail. Every value is synthetic."""

import datetime as dt
import json
import os
import unittest

from test_add import LIPIDS, start_add, write_proposal
from vitruvian import intake, jobs, proposal
from vitruvian.record import Record
from vitruvian.store import Store


class SecondCheckTest(unittest.TestCase):
    def test_the_first_archive_stays_whole(self):
        home, rid = start_add()
        write_proposal(home, rid, LIPIDS[:4])
        st = Store(home)
        today = dt.date(2026, 10, 30)
        now = dt.datetime(2026, 10, 30, 9, 0, tzinfo=dt.UTC)
        record = Record(st.read_index()[0], today)
        request = jobs.read_request(st)
        raw = st.read_json("proposal.json", agent_written=True)
        first = proposal.check(raw, request, {}, record, "us", today)
        second = proposal.check(raw, request, {}, record, "us", today)
        intake.autosave(st, first, request, now)
        intake.autosave(st, second, request, now)
        with open(os.path.join(home, "proposals", f"{rid}.json"), encoding="utf-8") as f:
            kept = json.load(f).get("proposal")
        self.assertIsInstance(kept, dict, "a later check wrote the archive again with no proposal in it")
        self.assertEqual(len(kept.get("rows") or []), 4)


if __name__ == "__main__":
    unittest.main()
