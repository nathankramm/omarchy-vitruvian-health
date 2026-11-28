"""Round 37, R24-E8: what the window hands a verb (Your setup's limits and note, a check-in's readings, a file's path)
rode on the engine's command line, which any user on the machine can read in /proc. The command line now names the
verb alone; its arguments ride in VITRUVIAN_ARGS, in the run's environment, which only its owner can read. The engine
side here; the window's side through the real window, offscreen, with /proc watched while it runs."""

import json
import os
import threading
import time
import unittest

import helpers
from test_seamless import HAS_SHELL, NEEDS, TWO_SITES, journey, sample
from vitruvian import cli

SETUP = {
    "where": {"kind": "home", "place": ""},
    "equipment": {"barbell_rack": True, "bench_flat": True, "dumbbells": {"weights": "5–50"}},
    "days_per_week": 3,
    "minutes_per_session": 45,
    "limits": "zqxlimit left shoulder",
    "experience": {"level": "3+", "note": "zqxnote"},
}


def run_env(home, verb, given, env=None):
    """bin/vitruvian VERB --args-env, its arguments in VITRUVIAN_ARGS."""
    return helpers.run(home, verb, "--args-env", env={"VITRUVIAN_ARGS": json.dumps(given), **(env or {})})


class EngineTest(unittest.TestCase):
    def test_a_verb_reads_its_arguments_from_the_environment(self):
        home = helpers.new_home()
        out, code = run_env(home, "profile-save", [json.dumps(SETUP)])
        self.assertEqual(code, 0, out)
        card, _ = helpers.run(home, "card")
        self.assertIn("zqxlimit", json.dumps(card["plan"]["setup"]))

    def test_the_same_as_on_the_command_line(self):
        a, b = helpers.new_home(), helpers.new_home()
        helpers.run(a, "profile-save", json.dumps(SETUP))
        run_env(b, "profile-save", [json.dumps(SETUP)])
        self.assertEqual(helpers.run(a, "card")[0]["plan"]["setup"], helpers.run(b, "card")[0]["plan"]["setup"])

    def test_anything_but_a_list_of_strings_is_refused(self):
        home = helpers.new_home()
        for bad in ("not json", "{}", "[1, 2]", '"text"'):
            out, code = helpers.run(home, "profile-save", "--args-env", env={"VITRUVIAN_ARGS": bad}, check=False)
            self.assertEqual(code, 2, bad)
            self.assertFalse(out["ok"])
        out, code = helpers.run(home, "profile-save", "--args-env", check=False)
        self.assertEqual(code, 2)

    def test_the_variable_leaves_the_environment_once_read(self):
        """Nothing the verb starts (an agent, an import, a browser) inherits the window's text."""
        env = {cli.ARGS_ENV: json.dumps(["a note"]), "OTHER": "1"}
        self.assertEqual(cli.args_from_env(["profile-save", cli.ARGS_FLAG], env), ["profile-save", "a note"])
        self.assertEqual(env, {"OTHER": "1"})

    def test_an_import_it_starts_gets_its_path_the_same_way(self):
        import test_apple_health as ah

        home = helpers.new_home()
        z = ah.make_zip([ah.rec(ah.HK + "BodyMass", "95", "2026-10-28 07:00:00 -0500", unit="kg")])
        out, _ = run_env(home, "add", [z])
        self.assertEqual(out["command"][-2:], ["import-apple-health", "--args-env"])
        self.assertNotIn(z, out["command"])
        self.assertEqual(json.loads(out["environment"]["VITRUVIAN_ARGS"]), [z])


def engine_lines(found, stop, needles):
    """Every engine command line of this user's that holds a needle, read over and over until `stop` is set."""
    me = os.getuid()
    while not stop.is_set():
        for pid in os.listdir("/proc"):
            if not pid.isdigit():
                continue
            try:
                if os.stat(f"/proc/{pid}").st_uid != me:
                    continue
                with open(f"/proc/{pid}/cmdline", "rb") as f:
                    args = f.read().decode("utf-8", "replace").split("\0")
            except OSError:
                continue
            # the window's own engine, run from the bench's copy of the plugin: never another suite's engine
            engine = any(a.endswith("/cfg/plugin/bin/vitruvian") or a.endswith("/cfg/plugin/python") for a in args)
            if engine and any(n in a for a in args for n in needles):
                found.add(" ".join(args))
        time.sleep(0.002)


def watched(data, view, steps, needles):
    """The journey's output and every engine command line seen holding a needle while it ran."""
    found, stop = set(), threading.Event()
    t = threading.Thread(target=engine_lines, args=(found, stop, needles), daemon=True)
    t.start()
    try:
        m = journey(data, view, steps)
    finally:
        stop.set()
        t.join()
    return m, found


@unittest.skipUnless(HAS_SHELL, NEEDS)
class WindowTest(unittest.TestCase):
    def test_your_setup_never_rides_on_a_command_line(self):
        steps = """
        { wait: "Plan" },
        function () { panel.saveSetup(THE_SETUP, function () {}); }, 3000,
        function () { rig.say("setup", JSON.stringify(panel.card.plan.setup)); },
        """.replace("THE_SETUP", json.dumps(SETUP))
        m, found = watched(sample(), "plan", steps, ("zqxlimit", "zqxnote"))
        self.assertIn("zqxlimit", m["setup"])
        self.assertEqual(found, set())

    def test_a_check_in_never_rides_on_a_command_line(self):
        # readings no other suite types, so a journey running beside this one is never taken for it
        steps = TWO_SITES.replace("199.8", "198.7").replace("36.3", "36.1").replace("36.4", "36.2")
        steps += "function () { rig.hide(); }, 2500,"
        m, found = watched(sample(), "checkin", steps, ("198.7", "36.1"))
        self.assertEqual(int(m["saved_count"]), 2)
        self.assertEqual(found, set())


if __name__ == "__main__":
    unittest.main()
