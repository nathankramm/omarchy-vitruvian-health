"""Round 35, F-9: one byte that isn't UTF-8 in Omarchy's defaults/agent file stopped every view, the check-in and the
weight log included, with "the engine hit a problem". An agent file that can't be read names no agent, as a missing
one does."""

import os
import tempfile
import unittest

import helpers
from vitruvian import agent


class AgentFileBytesTest(unittest.TestCase):
    def _file(self, data):
        fd, path = tempfile.mkstemp(dir=os.environ["VITRUVIAN_HOME"])
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        return path

    def test_a_byte_that_isnt_utf8_names_no_agent(self):
        path = self._file(b"cl\xe9ment\n")
        self.assertEqual(agent.default_agent({"VITRUVIAN_AGENT_FILE": path}), "")

    def test_the_card_still_shows(self):
        path = self._file(b"cl\xe9ment\n")
        card, code = helpers.run(helpers.new_home(), "card", env={"VITRUVIAN_AGENT_FILE": path})
        self.assertEqual(code, 0)
        self.assertIn("bar", card)


if __name__ == "__main__":
    unittest.main()
