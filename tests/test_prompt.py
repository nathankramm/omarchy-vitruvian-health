"""Every question that needs the person to choose is one prompt (round 70, item 62): the engine gives its first
words apart (`title`, painted in bold) from its details, keeps the whole sentence, and names its go-ahead as a button
does ("Ask", "Make a plan", "Stop the local model"), with no "›"."""

import os
import tempfile
import unittest

import helpers
from test_agent_confirm import ANTHROPIC, a_home, plan_home
from test_lab_range_data import person
from test_local_reader import Models, check, choose_local, send, watch

ASK_DETAILS = (
    "It gets your whole record: your height and your measurements, wearable data and labs with their dates. "
    + ANTHROPIC
)


def confirm_of(home, verb):
    out, code = helpers.run(home, verb, check=False)
    assert code == 0, out
    return out["confirm"]


def a_pdf():
    path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "lab report.pdf")
    with open(path, "wb") as f:
        f.write(b"%PDF-1.4\n% a synthetic lab report\n")
    return path


class QuestionTest(unittest.TestCase):
    def test_ask(self):
        confirm = confirm_of(a_home(), "ask-confirm")
        self.assertEqual(
            (confirm.get("title"), confirm.get("details"), confirm.get("go")), ("Ask Claude?", ASK_DETAILS, "Ask")
        )
        self.assertEqual(confirm["text"], f"Ask Claude? {ASK_DETAILS}")

    def test_make_a_plan(self):
        confirm = confirm_of(plan_home(), "coach-confirm")
        self.assertEqual((confirm.get("title"), confirm.get("go")), ("Make a plan with Claude?", "Make a plan"))
        self.assertTrue(str(confirm.get("details")).startswith("It gets a summary of your record: "), confirm)
        self.assertEqual(confirm["text"], f"{confirm.get('title')} {confirm.get('details')}")

    def test_a_drop(self):
        out, code = helpers.run(a_home(), "add-ask", a_pdf())
        self.assertEqual(code, 0, out)
        self.assertEqual(out.get("title"), "Send lab report.pdf to Claude?")
        self.assertEqual(
            out.get("details"), f"Claude reads all of it, including your name and anything else on it. {ANTHROPIC}"
        )
        self.assertEqual(out["text"], f"{out.get('title')} {out.get('details')}")


class LocalModelTest(unittest.TestCase):
    def setUp(self):
        self.home, self.models = person(), Models(self)
        choose_local(self.home, self.models)

    def offered(self):
        card, code = helpers.run(self.home, "card", env=self.models.env())
        assert code == 0, card
        return card.get("local_model") or {}

    def test_the_offer_after_a_read(self):
        sent, code = send(self.home, self.models)
        self.assertEqual(code, 0, sent)
        self.models.start()
        check(self.home, sent["request_id"], self.models)
        offer = self.offered()
        self.assertEqual(
            (offer.get("title"), offer.get("details"), offer.get("link")),
            (
                "The local model (Qwen3 30B) is still running on this computer and holding about 20 GB of memory.",
                "If you stop it, it stops for every app that uses it.",
                "Stop the local model",
            ),
        )

    def test_the_offer_at_the_floor(self):
        sent, code = send(self.home, self.models)
        self.assertEqual(code, 0, sent)
        self.models.start()
        self.models.free(2.5)
        watch(self.home, sent, self.models)
        offer = self.offered()
        self.assertEqual(
            (offer.get("title"), offer.get("details")),
            (
                "This computer ran short of memory, so Vitruvian stopped waiting for this read.",
                "Nothing from it was saved. The local model (Qwen3 30B) is still running on this computer. If you "
                "stop it, it stops for every app that uses it.",
            ),
        )

    def test_the_memory_question(self):
        self.models.free(9.4)
        out, code = send(self.home, self.models)
        self.assertEqual(code, 1, out)
        ask = out.get("memory_ask") or {}
        self.assertTrue(str(ask.get("title")).startswith("This computer has "), ask)
        self.assertTrue(str(ask.get("title")).endswith("GB of memory free."), ask)
        self.assertTrue(str(ask.get("details")).startswith("Reading with the local model needs about "), ask)
        self.assertEqual(ask["text"], f"{ask.get('title')} {ask.get('details')}")


if __name__ == "__main__":
    unittest.main()
