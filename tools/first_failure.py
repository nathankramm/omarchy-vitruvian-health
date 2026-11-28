#!/usr/bin/env python3
"""unittest for tools/mutants.py: stops at the first failed assertion, and only there.

unittest's own -f also stops at a test that crashes, and a crash alone never counts as a kill: the
mutant would read ERROR when an assertion further on would have killed it. So an error runs on, and
the verdict stays what a whole run gives. Run it from the tests folder with the suites to run.
"""

import os
import sys
import unittest


class StopAtFailure(unittest.TextTestResult):
    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.stop()

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None and issubclass(err[0], test.failureException):
            self.stop()

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self.stop()


if __name__ == "__main__":
    # as `python3 -m unittest` would: the suites are found from the current folder, not this one
    sys.path[0] = os.getcwd()
    runner = unittest.TextTestRunner(resultclass=StopAtFailure)
    unittest.main(module=None, argv=["first_failure", *sys.argv[1:]], testRunner=runner)
