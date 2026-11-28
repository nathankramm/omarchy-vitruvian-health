"""Round 40, H4: every card read re-chmodded agent-test.json, so the window's watch read the card again, about once a
second. A file Vitruvian reads is changed only when its mode is wrong now: after the first read sets each agent-written
file to 0600, a card read changes no file at all, with every state file there (the agent test, a plan, rows in Review,
a backup). Every record is synthetic."""

import json
import os
import shutil
import time
import unittest

import helpers
from test_seamless import sample

STATE = ("agent-test.json", "proposal.json", "request.json", "request-name.json", "proposal-check.json")


def every_state_file():
    """The sample with a passed agent test, its plan, rows waiting in Review and a backup, as an agent's umask leaves
    what it writes (0644), the Add long answered."""
    data = sample("--review")
    with open(os.path.join(data, "agent-test.json"), "w", encoding="utf-8") as f:
        json.dump({"ok": True}, f)
    plain = sample()
    out, code = helpers.run(plain, "backup", env={"VITRUVIAN_HOME": plain})
    assert code == 0 and out.get("ok"), out
    os.makedirs(os.path.join(data, "exports"), exist_ok=True)
    for name in os.listdir(os.path.join(plain, "exports")):
        shutil.copy2(os.path.join(plain, "exports", name), os.path.join(data, "exports", name))
    agent_wrote = [os.path.join(data, n) for n in ("agent-test.json", "proposal.json")]
    agent_wrote += [os.path.join(data, "plans", n) for n in os.listdir(os.path.join(data, "plans"))]
    for path in agent_wrote:
        os.chmod(path, 0o644)
    # the Add asked 20 minutes ago: nothing waits on it any more
    old = time.time() - 20 * 60
    for name in STATE:
        if os.path.exists(os.path.join(data, name)):
            os.utime(os.path.join(data, name), (old, old))
    return data


def stats(data):
    out = {}
    for top, _, files in os.walk(data):
        for name in files:
            st = os.stat(os.path.join(top, name))
            out[os.path.relpath(os.path.join(top, name), data)] = (st.st_mode, st.st_mtime_ns, st.st_ctime_ns)
    return out


class ReadTouchesNothingTest(unittest.TestCase):
    def test_a_card_read_changes_no_file_once_modes_are_right(self):
        data = every_state_file()
        self.assertTrue(os.path.exists(os.path.join(data, "agent-test.json")))
        card, code = helpers.run(data, "card", env={"VITRUVIAN_HOME": data})
        self.assertEqual(code, 0, card)
        self.assertEqual(card["waiting"], {"add": False, "agent_test": False, "coach": False, "import": False})
        # the first read set each agent-written file's mode; the next reads change nothing at all
        before = stats(data)
        self.assertEqual(os.stat(os.path.join(data, "agent-test.json")).st_mode & 0o777, 0o600)
        for _ in range(3):
            helpers.run(data, "card", env={"VITRUVIAN_HOME": data})
        self.assertEqual(stats(data), before)


if __name__ == "__main__":
    unittest.main()
