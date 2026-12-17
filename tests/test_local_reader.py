"""Round 64, item 3: a document can be read by Omarchy's local model on this computer, chosen under Add a document
beside the default agent. Offered only with Pi and an installed model; Make a plan always uses the default agent. A
read short of memory is warned about, with both numbers, and never refused. Omarchy's launcher starts the model
when it isn't running; Vitruvian never stops it on its own (round 68): at the floor it stops waiting for the read and
says why, and a server that goes away is said at once (R62-8). Every run here uses stand-ins
(tests/standin_models.py): a stand-in OpenAI-compatible server and a stand-in `omarchy models`, in scratch. The real
model is never asked."""

import ast
import json
import os
import shutil
import subprocess
import tempfile
import time
import unittest

import helpers
from standin_launcher import opens
from test_coach import read
from test_lab_range_data import person
from test_plan_never_waits import home_of
from test_plan_never_waits import person as planned
from test_seamless import HAS_SHELL, NEEDS, journey

STANDIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "standin_models.py")
PYTHON = "/usr/bin/python3"
BIG, SMALL = "qwen3-30b-a3b", "gemma3-4b"
LIST = [
    {"id": BIG, "kind": "text", "name": "Qwen3 30B", "installed": True, "active": False, "best": True, "ram_gib": 19.2},
    {
        "id": SMALL,
        "kind": "text",
        "name": "Gemma 3 4B",
        "installed": True,
        "active": False,
        "best": False,
        "ram_gib": 5.1,
    },
    {"id": "flux-schnell", "kind": "image", "name": "FLUX.1", "installed": True, "active": False, "best": True},
    {"id": "llama-70b", "kind": "text", "name": "Llama 70B", "installed": False, "active": False, "best": False},
]
NOTE = (
    "The local model keeps your documents on this computer. It needs a lot of free memory (about 20 GB for Qwen3 30B); "
    "on a computer with less, reading can slow it down or freeze it."
)
SHORT = (
    "This computer has 9 GB of memory free. Reading with the local model needs about 23 GB: 20 GB for Qwen3 30B and "
    "3 GB for everything else. It can slow this computer down or freeze it."
)
FLOOR = (
    "This computer has 2 GB of memory free, under the 3 GB it needs for everything besides the local model (Qwen3 "
    "30B). Reading now can slow this computer down or freeze it."
)
# round 68: at the floor the read ends and the model is left running, whoever started it
MEMORY_SHORT = (
    "This computer ran short of memory, so Vitruvian stopped waiting for this read. Nothing from it was saved. Try "
    "again with fewer apps open, or read it with Claude."
)
GONE = (
    "The local model stopped before it finished reading your typed note. Nothing from it was saved. Try again, or "
    "read it with Claude."
)
# the engine's calls of localmodel.stop, by module: the person's click alone (round 68)
CALLERS = ["local_offer.py"]


class Models:
    """The stand-ins in a scratch folder: `omarchy`, `systemctl` and `pi` in bin/, list.json, and the server once
    started. systemd is there as on any computer, though Vitruvian asks it nothing since round 68."""

    def __init__(self, test, rows=LIST, pi=True):
        self.dir = tempfile.mkdtemp()
        test.addCleanup(self.close)
        self.bin = os.path.join(self.dir, "bin")
        os.mkdir(self.bin)
        self._script("omarchy", f'#!/bin/sh\nexec {PYTHON} -I {STANDIN} omarchy "$@"\n')
        self._script("systemctl", f'#!/bin/sh\nexec {PYTHON} -I {STANDIN} systemctl "$@"\n')
        if pi:
            self._script("pi", "#!/bin/sh\nexit 0\n")
        with open(os.path.join(self.dir, "list.json"), "w", encoding="utf-8") as f:
            json.dump(rows, f)
        self.meminfo = os.path.join(self.dir, "meminfo")
        self.free(64)
        self.server = None
        self.earlier = []

    def _script(self, name, text):
        path = os.path.join(self.bin, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        os.chmod(path, 0o755)

    def free(self, gib):
        with open(self.meminfo, "w", encoding="ascii") as f:
            f.write(f"MemTotal:       67108864 kB\nMemAvailable:   {int(gib * 1024 * 1024)} kB\n")

    def last(self, recipe):
        """The model Omarchy started last, which a default of "local" opens with none pinned."""
        with open(os.path.join(self.dir, "last"), "w", encoding="utf-8") as f:
            f.write(recipe + "\n")

    def env(self, **more):
        return {
            "VITRUVIAN_MODELS_BIN": self.bin,
            "STANDIN_MODELS": self.dir,
            "VITRUVIAN_MEMINFO": self.meminfo,
            "VITRUVIAN_WATCH_SECONDS": "0.1",
            **more,
        }

    def start(self):
        """The model's server comes up, as omarchy-agent's warm-up brings it: up once its port file names it."""
        self.server = subprocess.Popen(
            [PYTHON, "-I", STANDIN, "serve"],
            env={**os.environ, "STANDIN_MODELS": self.dir},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        deadline = time.time() + 20
        while self.served()[:1] != [str(self.server.pid)]:
            if time.time() > deadline or self.server.poll() is not None:
                raise AssertionError("the stand-in server never came up")
            time.sleep(0.05)

    def served(self):
        """[pid, invocation id] of the server the port file names, or []."""
        try:
            with open(os.path.join(self.dir, "port"), encoding="utf-8") as f:
                return f.read().split()[1:]
        except OSError:
            return []

    def replace(self):
        """Someone else starts the model again: a new server takes its port file before the old one ends, so no look
        ever sees it down between them."""
        old = self.server
        self.start()
        self.earlier.append(old)
        if old.poll() is None:
            old.terminate()
            old.wait(timeout=10)

    def kill(self):
        if self.server is not None and self.server.poll() is None:
            self.server.terminate()
            self.server.wait(timeout=10)

    def close(self):
        for old in self.earlier:
            if old.poll() is None:
                old.kill()
                old.wait(timeout=10)
        self.kill()
        shutil.rmtree(self.dir, ignore_errors=True)

    def stops(self):
        path = os.path.join(self.dir, "stopped.log")
        if not os.path.exists(path):
            return []
        with open(path, encoding="utf-8") as f:
            return f.read().split()

    def answers(self):
        return self.server is not None and self.server.poll() is None


def readers(home, models, **more):
    out, code = helpers.run(home, "readers", env=models.env(**more))
    assert code == 0, out
    return out["offer"]


def choose_local(home, models):
    out, code = helpers.run(home, "reader-set", "local", env=models.env())
    assert code == 0, out


def send(home, models, *flags):
    return helpers.run(home, "add-text", "LDL 104 mg/dL today", *flags, env=models.env())


class OfferedTest(unittest.TestCase):
    """Read documents with: the default agent and the local model, only where both can read."""

    def test_a_figure_and_its_gb_share_a_line(self):
        """Round 64's shots: the warning broke "about 23" from "GB" at a line's end (D183)."""
        from vitruvian import reader

        for name in ("NOTE", "SHORT", "SHORT_FLOOR"):
            with self.subTest(name):
                self.assertRegex(getattr(reader, name), r"\}\u00a0GB")
                self.assertNotRegex(getattr(reader, name), r"\} GB")

    def test_offered_with_pi_and_an_installed_model(self):
        models = Models(self)
        offer = readers(person(), models)
        self.assertEqual(offer["title"], "Read documents with:")
        self.assertEqual(
            offer["choices"],
            [{"id": "agent", "label": "Claude"}, {"id": "local", "label": "Local model (Qwen3 30B) on this computer"}],
        )
        self.assertEqual((offer["chosen"], offer["note"]), ("agent", NOTE))

    def test_what_stays_here_is_the_local_models_claim_whichever_is_chosen(self):
        """D521: round 65's shots showed "Your documents stay on this computer." under Claude, chosen."""
        from vitruvian import reader

        for name in ("NOTE", "NOTE_UNSIZED"):
            with self.subTest(name):
                note = getattr(reader, name)
                self.assertTrue(note.startswith("The local model keeps your documents on this computer."))
                self.assertNotIn("Your documents stay", note)

    def test_never_without_pi(self):
        self.assertIsNone(readers(person(), Models(self, pi=False)))

    def test_never_without_an_installed_text_model(self):
        rows = [r for r in LIST if r["kind"] != "text" or not r["installed"]]
        self.assertIsNone(readers(person(), Models(self, rows=rows)))

    def test_a_test_never_asks_the_real_omarchy(self):
        out, code = helpers.run(person(), "readers")
        self.assertEqual((code, out["offer"]), (0, None), out)

    def test_never_when_the_default_agent_is_the_local_model(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        named = os.path.join(folder, "agent")
        with open(named, "w", encoding="utf-8") as f:
            f.write("local\n")
        self.assertIsNone(readers(person(), Models(self), VITRUVIAN_AGENT_FILE=named))

    def test_the_pinned_model_first(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        pinned = os.path.join(folder, "local-model")
        with open(pinned, "w", encoding="utf-8") as f:
            f.write(SMALL + "\n")
        offer = readers(person(), Models(self), VITRUVIAN_LOCAL_MODEL_FILE=pinned)
        self.assertIn("(about 6 GB for Gemma 3 4B)", offer["note"])

    def test_the_choice_is_kept(self):
        home, models = person(), Models(self)
        choose_local(home, models)
        self.assertEqual(readers(home, models)["chosen"], "local")
        helpers.run(home, "reader-set", "agent", env=models.env())
        self.assertEqual(readers(home, models)["chosen"], "agent")
        out, code = helpers.run(home, "reader-set", "elsewhere", env=models.env())
        self.assertNotEqual(code, 0, out)


class SendTest(unittest.TestCase):
    """A local read starts the local model's own command; short of memory it warns, and never refuses."""

    def setUp(self):
        self.home, self.models = person(), Models(self)
        choose_local(self.home, self.models)

    def test_a_local_read_launches_the_local_model(self):
        out, code = send(self.home, self.models)
        self.assertEqual(code, 0, out)
        self.assertEqual(out["command"][:-1], opens("local", BIG))
        req = read(self.home, "request.json")
        # its peak memory, as Omarchy measured it, for the offer to stop it once the read ends (round 68)
        self.assertEqual(req["local"], {"recipe": BIG, "name": "Qwen3 30B", "ram_gib": 19.2})
        self.assertIn("watcher", out, out)
        self.assertEqual(out["watcher"]["command"][-3:], ["local-watch", req["request_id"], BIG])

    def test_a_running_model_is_named_the_same(self):
        self.models.start()
        out, code = send(self.home, self.models)
        self.assertEqual(code, 0, out)
        self.assertEqual(
            read(self.home, "request.json")["local"], {"recipe": BIG, "name": "Qwen3 30B", "ram_gib": 19.2}
        )

    def test_short_of_memory_it_warns_with_both_numbers_and_sends_nothing(self):
        self.models.free(9.4)
        out, code = send(self.home, self.models)
        self.assertEqual((code, out["ok"]), (1, False), out)
        # its first sentence apart, in bold, as every question the window asks (round 70)
        title, details = SHORT.split(". ", 1)
        self.assertEqual(
            out.get("memory_ask"),
            {
                "title": title + ".",
                "details": details,
                "text": SHORT,
                "anyway": "Read anyway",
                "other": "Read with Claude",
                # each answer's flags, the reader it names (round 73, #17946)
                "anyway_how": ["--reader", "local", "--local-model", BIG, "--anyway"],
                "other_how": ["--reader", "agent", "--agent", "claude", "--instead"],
                "changed": "You changed the reader, so nothing was read. Add it again.",
            },
        )
        self.assertFalse(os.path.exists(os.path.join(self.home, "request.json")))

    def test_past_the_models_peak_but_short_of_the_floor_it_warns(self):
        """21 GB free covers the model's 19.2 GB, not the 3 GB everything else needs beside it."""
        self.models.free(21.0)
        out, code = send(self.home, self.models)
        self.assertEqual(code, 1, out)
        self.assertIn(
            "This computer has 21 GB of memory free. Reading with the local model needs about 23 GB",
            (out.get("memory_ask") or {}).get("text", ""),
        )

    def test_a_running_model_needs_only_the_floor(self):
        self.models.start()
        self.models.free(9.4)
        self.assertEqual(send(self.home, self.models)[1], 0)
        home = person()
        choose_local(home, self.models)
        self.models.free(2.5)
        out, code = send(home, self.models)
        self.assertEqual((code, (out.get("memory_ask") or {}).get("text")), (1, FLOOR), out)

    def test_read_anyway(self):
        self.models.free(9.4)
        out, code = send(self.home, self.models, "--anyway")
        self.assertEqual(code, 0, out)
        self.assertEqual(out["command"][:-1], opens("local", BIG))

    def test_read_with_the_default_agent(self):
        self.models.free(9.4)
        out, code = send(self.home, self.models, "--reader", "agent", "--agent", "claude", "--instead")
        self.assertEqual(code, 0, out)
        self.assertEqual(out["command"][:-1], opens("claude"))
        self.assertNotIn("local", read(self.home, "request.json"))

    def test_a_file_goes_the_same_way(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        path = os.path.join(folder, "synthetic-lipids.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write("LDL 104 mg/dL\n")
        out, code = helpers.run(self.home, "add", path, env=self.models.env())
        self.assertEqual(code, 0, out)
        self.assertEqual(out["command"][:-1], opens("local", BIG))

    def test_a_model_gone_since_is_refused_and_nothing_is_sent(self):
        gone = Models(self, rows=[r for r in LIST if r["kind"] != "text"])
        out, code = send(self.home, gone)
        self.assertEqual(code, 1, out)
        self.assertIn("The local model isn't set up any more, so nothing was sent.", out["error"])
        self.assertFalse(os.path.exists(os.path.join(self.home, "request.json")))

    def test_the_question_before_sending_says_where_it_goes(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        path = os.path.join(folder, "synthetic-lipids.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write("LDL 104 mg/dL\n")
        out, code = helpers.run(self.home, "add-ask", path, env=self.models.env())
        self.assertEqual(code, 0, out)
        said = (
            "Read synthetic-lipids.txt with the local model (Qwen3 30B) on this computer? It reads all of it here, and "
            "nothing leaves this computer."
        )
        self.assertEqual((out["text"], out["button"]), (said, "Read with Qwen3 30B on this computer"))

    def test_the_status_line_names_the_local_model(self):
        self.assertEqual(send(self.home, self.models)[1], 0)
        card = helpers.run(self.home, "card", env=self.models.env())[0]
        self.assertEqual(card["activity"]["text"], "Waiting for the local model's answer about your typed note")
        self.assertEqual(card["activity"]["link"], "Stop waiting ›")

    def test_make_a_plan_always_uses_the_default_agent(self):
        home = home_of(planned(0, 0))
        choose_local(home, self.models)
        out, code = helpers.run(home, "coach", env=self.models.env())
        self.assertEqual((code, out["kind"]), (0, "coach"), out)
        self.assertEqual(out["command"][:-1], opens("claude"))


def check(home, rid, models, rows=True):
    """The agent's answer, checked: one row that passes, or with `rows` False an answer that found nothing."""
    proposal = {
        "format": 1,
        "request_id": rid,
        "document": {"sha256": read(home, "request.json")["document"]["sha256"], "kind": "lab report"},
        "rows": [
            {
                "row": 1,
                "page": 1,
                "metric": "ldl_c",
                "label_as_written": "LDL",
                "value_as_written": "104",
                "unit_as_written": "mg/dL",
                "date_as_written": "2026-10-29",
                "lab_range_as_written": None,
            }
        ]
        if rows
        else [],
        "notes": "",
    }
    with open(os.path.join(home, "proposal.json"), "w", encoding="utf-8") as f:
        json.dump(proposal, f)
    out, code = helpers.run(home, "proposal-check", env=models.env())
    assert code == 0, out


def watcher_verb(sent):
    """The watcher's verb and its arguments, exactly as the read started it beside itself."""
    command = sent["watcher"]["command"]
    return command[command.index("local-watch") :]


def watch(home, sent, models):
    """The watcher the read started, run to its end: a watcher that never ends fails, never hangs."""
    try:
        out, code = helpers.run(home, *watcher_verb(sent), env=models.env(), timeout=30)
    except subprocess.TimeoutExpired:
        raise AssertionError("local-watch never ended") from None
    assert code == 0, out


class WatchTest(unittest.TestCase):
    """local-watch, beside the read: the floor and a server that goes. Round 68 (the marketplace review of 0.1.13):
    whatever ends a read, Vitruvian never stops the model on its own, whoever started it."""

    def setUp(self):
        self.home, self.models = person(), Models(self)
        choose_local(self.home, self.models)

    def sent(self):
        out, code = send(self.home, self.models)
        assert code == 0, out
        return out

    def notice(self):
        return helpers.run(self.home, "card", env=self.models.env())[0]["job_notice"]

    def left_running(self):
        self.assertEqual((self.models.stops(), self.models.answers()), ([], True))
        # no server is claimed as the read's own: systemd's id for one is never asked
        self.assertFalse(os.path.exists(os.path.join(self.models.dir, "systemctl.log")))

    def test_the_watcher_takes_the_read_and_its_model_only(self):
        sent = self.sent()
        self.assertEqual(watcher_verb(sent), ["local-watch", sent["request_id"], BIG])

    def test_after_the_check_the_model_it_brought_up_is_left_running(self):
        sent = self.sent()
        self.models.start()
        check(self.home, sent["request_id"], self.models)
        watch(self.home, sent, self.models)
        self.left_running()

    def test_an_answer_that_found_nothing_leaves_it_running(self):
        sent = self.sent()
        self.models.start()
        check(self.home, sent["request_id"], self.models, rows=False)
        watch(self.home, sent, self.models)
        self.left_running()

    def test_a_model_that_was_running_is_left_running(self):
        self.models.start()
        sent = self.sent()
        check(self.home, sent["request_id"], self.models)
        watch(self.home, sent, self.models)
        self.left_running()

    def test_at_the_floor_the_read_ends_and_the_model_is_left_running(self):
        sent = self.sent()
        self.models.start()
        self.models.free(2.5)
        watch(self.home, sent, self.models)
        self.left_running()
        self.assertEqual(read(self.home, "request.json")["kind"], "add-stopped")
        # while the model runs, the offer to stop it says the floor (test_stop_offer); once it is gone, the notice
        self.models.kill()
        self.assertEqual(self.notice(), MEMORY_SHORT)
        card = helpers.run(self.home, "card", env=self.models.env())[0]
        self.assertEqual((card["activity"]["text"], card["activity"]["running"]), (MEMORY_SHORT, False))

    def test_at_the_floor_a_model_that_was_running_is_left_running(self):
        self.models.start()
        sent = self.sent()
        self.models.free(2.5)
        watch(self.home, sent, self.models)
        self.left_running()
        self.models.kill()
        self.assertEqual(self.notice(), MEMORY_SHORT)

    def test_stop_waiting_leaves_the_model_it_brought_up_running(self):
        sent = self.sent()
        self.models.start()
        out, code = helpers.run(self.home, "add-stop", env=self.models.env())
        self.assertEqual((code, out["stopped"]), (0, True), out)
        self.left_running()
        watch(self.home, sent, self.models)
        self.left_running()

    def test_stop_waiting_leaves_a_model_that_was_running(self):
        self.models.start()
        sent = self.sent()
        out, code = helpers.run(self.home, "add-stop", env=self.models.env())
        self.assertEqual((code, out["stopped"]), (0, True), out)
        watch(self.home, sent, self.models)
        self.left_running()

    def test_past_its_wait_the_watcher_ends_and_the_model_is_left_running(self):
        sent = self.sent()
        self.models.start()
        then = time.time() - 11 * 60
        os.utime(os.path.join(self.home, "request.json"), (then, then))
        watch(self.home, sent, self.models)
        self.left_running()

    def test_another_add_in_its_place_leaves_it_running(self):
        sent = self.sent()
        self.models.start()
        helpers.run(self.home, "add-stop", env={**self.models.env(), "VITRUVIAN_MODELS_BIN": ""})
        out, code = send(self.home, self.models, "--reader", "agent", "--agent", "claude", "--instead")
        self.assertEqual(code, 0, out)
        watch(self.home, sent, self.models)
        self.left_running()

    def test_another_local_add_in_its_place_leaves_it_running(self):
        sent = self.sent()
        self.models.start()
        helpers.run(self.home, "add-stop", env={**self.models.env(), "VITRUVIAN_MODELS_BIN": ""})
        out, code = send(self.home, self.models)
        self.assertEqual(code, 0, out)
        watch(self.home, sent, self.models)
        self.left_running()

    def test_a_model_that_was_running_and_failed_is_never_stopped(self):
        self.models.start()
        sent = self.sent()
        with open(os.path.join(self.models.dir, "failed"), "w", encoding="utf-8"):
            pass
        watch(self.home, sent, self.models)
        self.assertEqual((self.notice(), self.models.stops()), (GONE, []))

    def test_a_server_that_goes_away_is_said_at_once(self):
        sent = self.sent()
        self.models.start()
        env = helpers.engine_env(self.home, env=self.models.env())
        bin_path = os.path.join(helpers.ENGINE_ROOT, "bin", "vitruvian")
        answered = os.path.join(self.models.dir, "answered.log")
        asked = self.seen_up(answered)
        watcher = subprocess.Popen([bin_path, *watcher_verb(sent)], env=env, stdout=subprocess.DEVNULL)
        self.addCleanup(lambda: watcher.poll() is None and watcher.kill())
        deadline = time.time() + 30
        # its own first look has seen the model up, never the one the send made
        while self.seen_up(answered) <= asked:
            self.assertLess(time.time(), deadline, "the watcher never saw the model up")
            time.sleep(0.05)
        self.models.kill()
        try:
            self.assertEqual(watcher.wait(timeout=30), 0)
        except subprocess.TimeoutExpired:
            self.fail("the watcher never ended once the model was gone")
        self.assertEqual(self.notice(), GONE)
        self.assertEqual(self.models.stops(), [])

    @staticmethod
    def seen_up(path):
        if not os.path.exists(path):
            return 0
        with open(path, encoding="utf-8") as f:
            return sum(1 for line in f if line.split() == ["active"])

    def test_a_server_that_failed_to_start_is_said(self):
        sent = self.sent()
        with open(os.path.join(self.models.dir, "failed"), "w", encoding="utf-8"):
            pass
        watch(self.home, sent, self.models)
        self.assertEqual((self.notice(), self.models.stops()), (GONE, []))


class StartedAgainTest(unittest.TestCase):
    """The review's case (#17946, at 7c053b2): the model started again during the read, by someone else, so a new
    server takes the old one's place. No read can prove a server is its own, so none is ever stopped."""

    def setUp(self):
        self.home, self.models = person(), Models(self)
        choose_local(self.home, self.models)
        out, code = send(self.home, self.models)
        assert code == 0, out
        self.sent = out
        self.models.start()
        self.models.replace()

    def test_at_the_floor_it_is_left_running(self):
        self.models.free(2.5)
        watch(self.home, self.sent, self.models)
        self.assertEqual((self.models.stops(), self.models.answers()), ([], True))

    def test_after_the_check_it_is_left_running(self):
        check(self.home, self.sent["request_id"], self.models)
        watch(self.home, self.sent, self.models)
        self.assertEqual((self.models.stops(), self.models.answers()), ([], True))

    def test_stop_waiting_leaves_it_running(self):
        out, code = helpers.run(self.home, "add-stop", env=self.models.env())
        self.assertEqual((code, out["stopped"]), (0, True), out)
        watch(self.home, self.sent, self.models)
        self.assertEqual((self.models.stops(), self.models.answers()), ([], True))


class NoStopTest(unittest.TestCase):
    """The engine's only way to end the model is localmodel.stop, Omarchy's own `omarchy models stop`, and nothing in
    the engine calls it on its own (round 68)."""

    ENGINE = os.path.join(helpers.ENGINE_ROOT, "python", "vitruvian")

    def sources(self):
        for name in sorted(os.listdir(self.ENGINE)):
            if name.endswith(".py"):
                with open(os.path.join(self.ENGINE, name), encoding="utf-8") as f:
                    yield name, f.read()

    def test_only_localmodel_stop_runs_omarchys_stop(self):
        found = [name for name, text in self.sources() if '"models", "stop"' in text]
        self.assertEqual(found, ["localmodel.py"])

    def test_nothing_calls_it(self):
        callers = []
        for name, text in self.sources():
            for node in ast.walk(ast.parse(text)):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "stop":
                    if isinstance(node.func.value, ast.Name) and node.func.value.id == "localmodel":
                        callers.append(name)
        self.assertEqual(callers, CALLERS)


WINDOW = """
        { wait: "Read documents with:" },
        function () {
            rig.say("privacy", rig.byName("add-privacy") ? rig.byName("add-privacy").text : "");
            rig.say("note", rig.byName("readers-note").text);
            rig.say("agent_first", rig.byName("reader-agent").selected);
            rig.clickItem(rig.byName("reader-local"));
        },
        { until: function () { return rig.byName("reader-local").selected === true; } },
        function () {
            rig.say("send_button", rig.byName("add-send").text);
            var add = null;
            rig.each(rig.byName("add-file"), function (it) {
                if (!add && it.text === "Add" && it.clicked !== undefined) add = it;
            });
            rig.clickItem(add);
        },
        { until: function () { var b = rig.byName("drop-ask-go"); return b !== null && rig.shownChain(b); } },
        function () {
            rig.say("ask_button", rig.byName("drop-ask-go").text);
            rig.clickItem(rig.byName("drop-ask-go"));
        },
        { until: function () { var b = rig.byName("memory-ask-cancel"); return b !== null && rig.shownChain(b); } },
        function () {
            rig.say("warning", rig.texts().indexOf("Reading with the local model needs about 23 GB") >= 0);
            rig.say("anyway", rig.byName("memory-ask-go").text);
            rig.say("other", rig.byName("memory-ask-cancel").text);
            rig.clickItem(rig.byName("memory-ask-cancel"));
        },
        { until: function () { return panel.view === "records"; } },
        function () { rig.say("adds", rig.verbs("add")); rig.say("sent", rig.texts().indexOf("Sent to Claude") >= 0); },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class WindowTest(unittest.TestCase):
    """The real window with real clicks: the choice, the question before sending, and the warning's way on."""

    def test_choose_the_local_model_then_read_with_the_default_agent(self):
        models = Models(self)
        models.free(9.4)
        downloads = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, downloads)
        # a lab report the list names by its own text (D512)
        helpers.write_pdf(os.path.join(downloads, "synthetic-lipids.pdf"))
        m = journey(person(), "add", WINDOW, env={**models.env(), "VITRUVIAN_DOWNLOADS": downloads})
        self.assertNotIn("miss", m)
        self.assertTrue(
            m["privacy"].endswith(
                "add only the part with the results, or read it with the local model on this computer."
            ),
            m["privacy"],
        )
        # painted with its no-break spaces (D183)
        self.assertEqual((m["note"].replace("\u00a0", " "), m["agent_first"]), (NOTE, "true"))
        self.assertIn("about 20\u00a0GB", m["note"])
        self.assertEqual(
            (m["send_button"], m["ask_button"]),
            ("Read with Qwen3 30B on this computer", "Read with Qwen3 30B on this computer"),
        )
        self.assertEqual((m["warning"], m["anyway"], m["other"]), ("true", "Read anyway", "Read with Claude"))
        # the first Add warned and sent nothing; the second went to the default agent
        self.assertEqual((m["adds"], m["sent"]), ("2", "true"))

    def test_with_no_local_model_the_way_to_share_less_is_a_default_agent(self):
        m = journey(
            person(),
            "add",
            '{ until: function () { var p = rig.byName("add-privacy"); return p !== null && p.text !== ""; } }, '
            "function () { "
            'var p = rig.byName("add-privacy"); rig.say("privacy", p ? p.text : ""); '
            'rig.say("readers", rig.byName("readers")); },',
        )
        self.assertTrue(m["privacy"].endswith("or set a default agent that runs a local model."), m["privacy"])
        self.assertEqual(m["readers"], "null")


if __name__ == "__main__":
    unittest.main()
