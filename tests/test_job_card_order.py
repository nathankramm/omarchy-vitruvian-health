"""Round 40, M16: Rewrite plan showed "Your plan is ready. You can close Claude's window." as the rewrite started. A
card read in flight at the click, started before the plan was asked for, came back saying no plan was being written,
and ended the job at once with the old plan's ready line; closing that window ended the rewrite. A card started before
a job now never ends it: only one started after can. Offscreen, on the sample; every record is synthetic."""

import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

# a card in flight, then a job at once: the card started before the job knows nothing of it. Which card read ended the
# job: the first (started before it) or a later one
CARD_THEN_JOB = """
        { until: function () { return panel !== null && panel.card !== null; } },
        function () {
            for (var i = 0; i < panel.data.length; i++)
                if (panel.data[i] && panel.data[i].cardRuns !== undefined) rig.memo.e = panel.data[i];
            rig.memo.quiet = Date.now();
            rig.memo.e.cardRunsChanged.connect(function () { rig.memo.quiet = Date.now(); });
            rig.memo.e.cardChanged.connect(function () { rig.memo.quiet = Date.now(); });
        },
        // no card in flight: the engine quiet for a while, so the refresh below starts the card read
        { until: function () { return Date.now() - rig.memo.quiet > 2500; }, tries: 200 },
        function () {
            var e = rig.memo.e;
            rig.memo.runs = e.cardRuns;
            rig.memo.done = [];
            // which card ended it: one started after the job was asked for, or one already in flight
            e.jobDone.connect(function (kind) {
                var after = e.cardFrom > e.jobSince;
                rig.memo.done.push(kind + (after ? " by a card started after it" : " by an older card"));
            });
            e.refresh();
            e.startJob("coach");
        },
        { until: function () { return rig.memo.done.length > 0; }, tries: 100 },
        function () { rig.say("done", rig.memo.done.join(", ")); },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class CardBeforeJobTest(unittest.TestCase):
    def test_a_card_started_before_a_job_never_ends_it(self):
        m = journey(sample(), "plan", CARD_THEN_JOB)
        self.assertEqual(m.get("done"), "coach by a card started after it", m)


if __name__ == "__main__":
    unittest.main()
