"""Vitruvian's own files are never health files (round 73, the owner's Add list): Save PDF's report reads as a lab
report, so it was listed among the person's health files. A name Vitruvian writes, or one its tools leave
("vitruvian-"), waits behind Show all files, where it can still be added. Every file is synthetic."""

import datetime as dt
import os
import tempfile
import unittest

import helpers
import scenarios
from test_health_files import LAB, folder, pdf, photo
from vitruvian import backup, export, health_files, plan_export, verbs_export

OWN = (
    "Vitruvian 2026-10-29.pdf",
    "Vitruvian 2026-10-29 2.pdf",
    "Vitruvian plan 2026-10-29.pdf",
    "vitruvian-labs.pdf",
    "Vitruvian-health.png",
)
# a person's own name, and a copy a browser named: only the names Vitruvian writes are its own
LISTED = ("lipids.pdf", "Vitruvian notes.pdf", "lab-vitruvian.pdf", "Vitruvian 2026-10-29 (1).pdf")


def listed(downloads):
    home = helpers.new_home()
    helpers.write_index(home, scenarios.height_only())
    out, code = helpers.run(home, "recent-docs", env={"VITRUVIAN_DOWNLOADS": downloads})
    assert code == 0, out
    return [d["name"] for d in out["docs"]], [d["name"] for d in out["others"]]


class OwnFilesTest(unittest.TestCase):
    def test_own_files_wait_behind_show_all_and_the_rest_are_listed(self):
        files = [(n, photo if n.endswith(".png") else pdf(LAB), at) for at, n in enumerate(OWN + LISTED)]
        docs, others = listed(folder(*files))
        self.assertEqual(docs, list(LISTED))
        self.assertEqual(sorted(others), sorted(OWN))

    def test_a_backup_and_the_one_before_a_restore(self):
        names = ("Vitruvian backup 2026-10-29.zip", "Vitruvian backup before restore 2026-10-29 3.zip")
        own = getattr(health_files, "vitruvians_own", lambda name: False)
        self.assertEqual([own(n) for n in names], [True, True])


class TheNamesAreVitruviansTest(unittest.TestCase):
    """The names are the ones Save PDF, Save plan as PDF, Copy for your agent and Back up write."""

    def test_every_title_is_one_vitruvian_writes(self):
        written = {export.TITLE, plan_export.TITLE, backup.TITLE, backup.BEFORE}
        self.assertEqual(set(getattr(health_files, "OWN_TITLES", ())), written)

    def test_each_name_written_is_own(self):
        where = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        day = dt.date(2026, 10, 29)
        writers = (
            lambda: verbs_export.free_name(where, day, "pdf"),
            lambda: verbs_export.free_name(where, day, "pdf", plan_export.TITLE),
            lambda: verbs_export.free_name(where, day, "html"),
            lambda: backup.free_name(where, day, backup.TITLE),
            lambda: backup.free_name(where, day, backup.BEFORE),
        )
        names = []
        # each name, then the same day's next
        for write in writers * 2:
            path = write()
            open(path, "w").close()
            names.append(os.path.basename(path))
        self.assertIn("Vitruvian backup 2026-10-29 2.zip", names)
        own = getattr(health_files, "vitruvians_own", lambda name: False)
        self.assertEqual([n for n in names if not own(n)], [])


if __name__ == "__main__":
    unittest.main()
