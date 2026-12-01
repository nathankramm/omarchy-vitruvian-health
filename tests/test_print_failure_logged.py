"""A failed print says why in engine.log (round 28, review F5): the window says "The browser did not print the PDF.",
and the log now keeps what the browser said and its exit. A stand-in browser that fails, never a real one."""

import os
import stat
import tempfile
import unittest

import helpers
from test_export import env
from test_plan_pdf import sample_home


class PrintFailureTest(unittest.TestCase):
    def test_the_browsers_words_go_to_the_log(self):
        folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        browser = os.path.join(folder, "broken-browser")
        with open(browser, "w", encoding="utf-8") as f:
            f.write("#!/bin/sh\necho 'cannot open the display' >&2\nexit 1\n")
        os.chmod(browser, stat.S_IRWXU)
        home = sample_home()
        out, code = helpers.run(home, "plan-pdf", env=env(VITRUVIAN_BROWSERS=browser), check=False)
        self.assertEqual((code, out.get("error")), (1, "The browser did not print the PDF."), out)
        kept = os.path.join(home, "engine.log")
        self.assertTrue(os.path.exists(kept), "the failed print logged nothing")
        with open(kept, encoding="utf-8") as f:
            log = f.read()
        self.assertIn("printed no PDF", log)
        self.assertIn("cannot open the display", log)


if __name__ == "__main__":
    unittest.main()
