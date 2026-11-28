"""Round 38, B-4: six proposal-check runs at once (an agent that retries, or checks in parallel) saved a 4-row report
as 16 values: each read the record before any had saved. The record is read and the rows saved under one lock now, as
Confirm does (round 30, B-8). Every record is synthetic."""

import concurrent.futures
import datetime as dt
import json
import os
import unittest

import helpers
from test_add import LIPIDS, start_add, write_proposal
from vitruvian import intake, jobs, proposal
from vitruvian.record import Record
from vitruvian.store import Store


class ChecksAtOnceTest(unittest.TestCase):
    def test_each_row_is_saved_once(self):
        home, rid = start_add()
        write_proposal(home, rid, LIPIDS[:4])
        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            outs = list(pool.map(lambda _: helpers.run(home, "proposal-check"), range(8)))
        self.assertEqual(sum(o.get("saved") or 0 for o, _ in outs), 4, outs)
        with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
            mine = [e for e in map(json.loads, f) if e.get("proposal") == rid]
        self.assertEqual(sorted(e["row"] for e in mine), [1, 2, 3, 4])
        with open(os.path.join(home, "proposals", f"{rid}.json"), encoding="utf-8") as f:
            archive = json.load(f)
        # the archive the first check wrote, never one a later check wrote with no proposal left to read
        self.assertEqual(len(archive["proposal"]["rows"]), 4)
        self.assertEqual(sorted(archive["entries"]), sorted(e["id"] for e in mine))

    def test_a_check_read_before_another_saved_saves_nothing_again(self):
        """The race made certain: two checks of the record as it was before either saved."""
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
        self.assertEqual(intake.autosave(st, first, request, now), (4, 0))
        self.assertEqual(intake.autosave(st, second, request, now), (0, 0))
        with open(os.path.join(home, "proposals", f"{rid}.json"), encoding="utf-8") as f:
            self.assertEqual(len(json.load(f)["proposal"]["rows"]), 4)
        self.assertEqual(len([e for e in st.read_index()[0] if e.get("proposal") == rid]), 4)


if __name__ == "__main__":
    unittest.main()
