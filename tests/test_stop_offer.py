"""Round 68 (the marketplace review of 0.1.13; the owner: the model stops only when the person clicks): once a local
read ends while the model still runs, and at the memory floor, the window offers "Stop the local model" beside a
plain sentence that says the stop is for every app using the model. The click runs Omarchy's own stop once, at that
moment, and says so. The offer goes once the model no longer runs, and never shows for a document the default agent
read. Every run uses the stand-ins (tests/standin_models.py): the real model is never asked."""

import json
import os
import subprocess
import time
import unittest

import helpers
from test_coach import read
from test_lab_range_data import person
from test_local_reader import BIG, LIST, Models, check, choose_local, send, watch
from test_seamless import HAS_SHELL, NEEDS, journey
from vitruvian import runs

EVERY_APP = "If you stop it, it stops for every app that uses it."
AFTER = f"The local model is still running and holding about 20 GB of memory. {EVERY_APP}"
FLOOR = (
    "This computer ran short of memory, so Vitruvian stopped waiting for this read. Nothing from it was saved. The "
    f"local model is still running. {EVERY_APP}"
)
# once the model no longer runs, the floor's own notice
MEMORY_SHORT = (
    "This computer ran short of memory, so Vitruvian stopped waiting for this read. Nothing from it was saved. Try "
    "again with fewer apps open, or read it with Claude."
)
# a button since round 70, as every go-ahead is
LINK = "Stop the local model"
AFTER_TITLE = "The local model is still running and holding about 20 GB of memory."
WINDOW = {runs.TEST_WINDOW: "1"}
WINDOW_ONLY = "Only Stop the local model in Vitruvian's window stops it."
BIN = os.path.join(helpers.ENGINE_ROOT, "bin", "vitruvian")
# an agent's prompt carries this: a run under it is the agent's, never the person's
MARK = "Vitruvian request 01TESTREQUEST. Read the brief."


def offer_of(home, models):
    card, code = helpers.run(home, "card", env=models.env())
    assert code == 0, card
    return card.get("local_model"), card.get("job_notice")


class OfferTest(unittest.TestCase):
    """The card's `local_model`: there once a local read has ended while the model runs, and only then."""

    def setUp(self):
        self.home, self.models = person(), Models(self)
        choose_local(self.home, self.models)

    def sent(self):
        out, code = send(self.home, self.models)
        assert code == 0, out
        return out

    def test_after_a_read_it_says_the_memory_and_every_app(self):
        sent = self.sent()
        self.models.start()
        check(self.home, sent["request_id"], self.models)
        offered, _ = offer_of(self.home, self.models)
        self.assertEqual(
            offered,
            {
                "title": AFTER_TITLE,
                "details": EVERY_APP,
                "text": AFTER,
                "link": LINK,
                "action": "local-model-stop",
                "attention": False,
            },
            offered,
        )

    def test_never_while_it_reads(self):
        self.sent()
        self.models.start()
        self.assertIsNone(offer_of(self.home, self.models)[0])

    def test_never_once_the_model_has_stopped(self):
        sent = self.sent()
        self.models.start()
        check(self.home, sent["request_id"], self.models)
        self.models.kill()
        self.assertIsNone(offer_of(self.home, self.models)[0])

    def test_never_for_a_document_the_default_agent_read(self):
        self.models.start()
        out, code = send(self.home, self.models, "--reader", "agent", "--agent", "claude", "--instead")
        self.assertEqual(code, 0, out)
        helpers.run(self.home, "add-stop", env=self.models.env())
        self.assertIsNone(offer_of(self.home, self.models)[0])

    def test_after_stop_waiting_and_past_its_wait(self):
        self.sent()
        self.models.start()
        helpers.run(self.home, "add-stop", env=self.models.env())
        self.assertEqual((offer_of(self.home, self.models)[0] or {}).get("text"), AFTER)
        home = person()
        choose_local(home, self.models)
        out, code = send(home, self.models)
        self.assertEqual(code, 0, out)
        then = time.time() - 11 * 60
        os.utime(os.path.join(home, "request.json"), (then, then))
        self.assertEqual((offer_of(home, self.models)[0] or {}).get("text"), AFTER)

    def test_a_model_omarchy_has_no_measure_for(self):
        rows = [{k: v for k, v in r.items() if k != "ram_gib"} for r in LIST]
        models = Models(self, rows=rows)
        choose_local(self.home, models)
        out, code = send(self.home, models)
        self.assertEqual(code, 0, out)
        models.start()
        check(self.home, out["request_id"], models)
        offered, _ = offer_of(self.home, models)
        self.assertEqual((offered or {}).get("text"), f"The local model is still running. {EVERY_APP}")

    def test_at_the_floor_the_offer_says_it_and_the_notice_waits(self):
        sent = self.sent()
        self.models.start()
        self.models.free(2.5)
        watch(self.home, sent, self.models)
        self.assertTrue(read(self.home, "request.json").get("short_of_memory"))
        offered, notice = offer_of(self.home, self.models)
        self.assertEqual(((offered or {}).get("text"), (offered or {}).get("attention"), notice), (FLOOR, True, ""))
        self.models.kill()
        self.assertEqual(offer_of(self.home, self.models), (None, MEMORY_SHORT))


class ClickTest(unittest.TestCase):
    """local-model-stop: the person's click, Omarchy's own stop once at that moment; never anyone else's run."""

    def setUp(self):
        self.home, self.models = person(), Models(self)
        choose_local(self.home, self.models)
        out, code = send(self.home, self.models)
        assert code == 0, out
        self.sent = out
        self.models.start()

    def click(self, env=WINDOW):
        return helpers.run(self.home, "local-model-stop", env={**self.models.env(), **env})

    def stop_calls(self):
        with open(os.path.join(self.models.dir, "calls.log"), encoding="utf-8") as f:
            return [line.split() for line in f if line.startswith("models stop")]

    def test_the_click_stops_it_once_and_says_so(self):
        check(self.home, self.sent["request_id"], self.models)
        out, code = self.click()
        self.assertEqual((code, out.get("stopped"), out.get("text")), (0, True, "Stopped the local model."), out)
        self.assertEqual((self.models.stops(), self.models.answers()), ([BIG], False))
        self.assertEqual(self.stop_calls(), [["models", "stop", BIG]])
        self.assertIsNone(offer_of(self.home, self.models)[0])

    def test_at_the_floor_the_click_stops_it(self):
        self.models.free(2.5)
        watch(self.home, self.sent, self.models)
        out, code = self.click()
        self.assertEqual((code, out.get("stopped")), (0, True), out)
        self.assertEqual(self.models.stops(), [BIG])
        self.assertEqual(offer_of(self.home, self.models), (None, MEMORY_SHORT))

    def test_a_model_already_stopped_is_not_stopped_again(self):
        check(self.home, self.sent["request_id"], self.models)
        self.models.kill()
        out, code = self.click()
        self.assertEqual(
            (code, out.get("stopped"), out.get("text")), (0, False, "The local model had already stopped.")
        )
        self.assertEqual(self.models.stops(), [])

    def test_never_from_outside_the_window(self):
        check(self.home, self.sent["request_id"], self.models)
        out, code = self.click(env={})
        self.assertEqual((code, out.get("error")), (1, WINDOW_ONLY))
        self.assertEqual((self.models.stops(), self.models.answers()), ([], True))

    def test_never_from_an_agents_run(self):
        check(self.home, self.sent["request_id"], self.models)
        script = '"$0" local-model-stop; rc=$?; : done; exit $rc'
        env = helpers.engine_env(self.home, env={**self.models.env(), **WINDOW})
        proc = subprocess.run(["bash", "-c", script, BIN, MARK], capture_output=True, text=True, env=env)
        out = json.loads(proc.stdout)
        self.assertEqual((proc.returncode, out.get("error")), (1, WINDOW_ONLY), out)
        self.assertEqual((self.models.stops(), self.models.answers()), ([], True))

    def test_never_while_it_reads(self):
        out, code = self.click()
        self.assertEqual(code, 1, out)
        self.assertEqual(
            out.get("error"), "The local model is still reading a document. Wait for it, or stop waiting first."
        )
        self.assertEqual((self.models.stops(), self.models.answers()), ([], True))

    def test_never_after_a_read_by_the_default_agent(self):
        helpers.run(self.home, "add-stop", env=self.models.env())
        out, code = send(self.home, self.models, "--reader", "agent", "--agent", "claude", "--instead")
        self.assertEqual(code, 0, out)
        helpers.run(self.home, "add-stop", env=self.models.env())
        out, code = self.click()
        self.assertEqual((code, out.get("error")), (1, "No document was read with the local model."))
        self.assertEqual(self.models.stops(), [])


AFTER_READ = """
        { until: function () { var l = rig.byName("local-model"); return l !== null && rig.shownChain(l); } },
        function () {
            var l = rig.byName("local-model");
            rig.say("line", l.text);
            rig.say("link", l.go);
            rig.clickItem(rig.byName("local-model-go"));
        },
        { until: function () { var n = rig.byName("notice"); return n !== null && n.text !== ""; } },
        // the card read after the click, settled
        500,
        function () {
            rig.say("notice", rig.byName("notice").text);
            rig.say("stops", rig.verbs("local-model-stop"));
            var l = rig.byName("local-model");
            rig.say("gone", l === null || !rig.shownChain(l));
            rig.say("texts", rig.texts());
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class WindowTest(unittest.TestCase):
    """The real window with a real click: the line under the header on every tab, its link, and what it says after."""

    def ended(self, floor=False):
        home, models = person(), Models(self)
        choose_local(home, models)
        out, code = send(home, models)
        assert code == 0, out
        models.start()
        if floor:
            models.free(2.5)
            watch(home, out, models)
            models.free(64)
        else:
            check(home, out["request_id"], models)
        return home, models

    def test_after_a_read_the_click_stops_it(self):
        home, models = self.ended()
        m = journey(home, "body", AFTER_READ, env=models.env())
        self.assertNotIn("miss", m)
        # painted with its no-break space (D183)
        self.assertIn("about 20\u00a0GB", m["line"])
        self.assertEqual((m["line"].replace("\u00a0", " "), m["link"]), (AFTER, LINK), m)
        self.assertEqual((m["notice"], m["stops"], m["gone"]), ("Stopped the local model.", "1", "true"), m)
        self.assertEqual(models.stops(), [BIG])

    def test_at_the_floor_the_click_stops_it(self):
        for view in ("records", "add"):
            with self.subTest(view=view):
                home, models = self.ended(floor=True)
                m = journey(home, view, AFTER_READ, env=models.env())
                self.assertNotIn("miss", m)
                self.assertEqual((m["line"], m["notice"], m["gone"]), (FLOOR, "Stopped the local model.", "true"), m)
                self.assertEqual(models.stops(), [BIG])
                # the floor's own notice, once the model is gone: said once, never by the activity line as well
                self.assertEqual(m["texts"].count(MEMORY_SHORT), 1, m["texts"])

    def test_never_painted_for_the_default_agents_read(self):
        home, models = person(), Models(self)
        models.start()
        out, code = helpers.run(home, "add-text", "LDL 104 mg/dL today", env=models.env())
        self.assertEqual(code, 0, out)
        helpers.run(home, "add-stop", env=models.env())
        m = journey(
            home,
            "body",
            '{ wait: "Body" }, function () { var l = rig.byName("local-model"); '
            'rig.say("shown", l !== null && rig.shownChain(l)); },',
            env=models.env(),
        )
        self.assertEqual(m.get("shown"), "false", m)


if __name__ == "__main__":
    unittest.main()
