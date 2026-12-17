"""Every question that needs the person to choose catches the eye (round 70, item 62, a screenshot of 0.1.15's
Ask question on Body): a box in the theme's accent under the header, its first words in bold, its choices real
buttons, the go-ahead in the accent; the header button that opened it shows as selected; Enter takes the go-ahead and
Esc cancels while it is open, and neither fires anything when no question is. Offscreen, real clicks and keys, every
launch dry."""

import os
import tempfile
import unittest

from test_agent_confirm_window import ASK, GONE, SAY, briefed, kept
from test_lab_range_data import person
from test_local_reader import Models, check, choose_local, send
from test_seamless import HAS_SHELL, NEEDS, journey, sample, without_plans

LOOK = """
        function () {
            var c = rig.byName("agent-confirm");
            var tab = rig.byText("Body", true).parent;
            var title = rig.byName("prompt-title");
            var go = rig.byName("agent-confirm-go"), no = rig.byName("agent-confirm-cancel");
            var same = String(c.border.color) === String(tab.border.color);
            rig.say("same_accent", tab.selected && same && c.border.width >= 2);
            // the width of the content under it: the view's measure, within the window
            rig.say("content_wide", Math.abs(c.width - Math.min(rig.view().measure, c.parent.width)) < 1);
            rig.say("title", title.text);
            rig.say("bold", title.font.bold);
            rig.say("go", go.text + "|" + go.selected + "|" + (go.color !== undefined));
            rig.say("cancel", no.text + "|" + no.selected);
            rig.say("header_selected", rig.byText("Ask your agent", true).parent.selected);
        },
"""
AFTER = 'function () { rig.say("header_after", rig.byText("Ask your agent", true).parent.selected); },'
# every verb that would act on a question's go-ahead or its cancel, counted after the keys
NOTHING = """
        function () {
            var n = 0;
            var acting = ["ask", "ask-confirm", "coach", "coach-confirm", "add", "add-many", "add-text", "add-ask"];
            acting.concat(["local-model-stop"]).forEach(function (v) { n += rig.verbs(v); });
            rig.say("acted", n);
            rig.say("view", panel.view);
            rig.say("notice", "[" + panel.notice + "]");
            var c = rig.byName("agent-confirm");
            rig.say("asked", c !== null && rig.shownChain(c));
        },
"""
# the question goes at once on its key: never by its own minute running out
SHOWN_GO = '{ until: function () { var g = rig.byName("agent-confirm-go"); return g !== null && rig.shownChain(g); } },'
GONE_SOON = GONE.replace("} },", "}, timeout: 5000 },")
KEYS = (
    "function () { rig.enter(); }, 600, function () { rig.esc(); }, 600, function () { rig.key(Qt.Key_Enter); }, 1500,"
)


def a_pdf():
    path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "lab report.pdf")
    with open(path, "wb") as f:
        f.write(b"%PDF-1.4\n% a synthetic lab report\n")
    return path


@unittest.skipUnless(HAS_SHELL, NEEDS)
class LookTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = sample()

    def test_a_box_in_the_accent_with_buttons_at_both_widths(self):
        for width in (1100, 760):
            with self.subTest(width=width):
                steps = "2000," + ASK + LOOK + 'function () { rig.clickItem(rig.byName("agent-confirm-cancel")); },'
                m = journey(self.data, "body", steps + GONE + AFTER, width=width)
                self.assertNotIn("miss", m)
                self.assertEqual((m["same_accent"], m["content_wide"]), ("true", "true"), m)
                self.assertEqual((m["title"], m["bold"]), ("Ask Claude?", "true"), m)
                self.assertEqual((m["go"], m["cancel"]), ("Ask|true|true", "Cancel|false"), m)
                self.assertEqual((m["header_selected"], m["header_after"]), ("true", "false"), m)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class KeysTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = sample()

    def test_enter_asks(self):
        keep = kept()
        steps = "2000," + ASK + "function () { rig.enter(); }," + GONE_SOON + "1500," + SAY
        m = journey(self.data, "health", steps, env={"KEEP_WORK": keep})
        self.assertNotIn("miss", m)
        self.assertEqual(m["asked"], "1", m)
        self.assertTrue(briefed(keep))

    def test_esc_cancels(self):
        keep = kept()
        steps = "2000," + ASK + "function () { rig.esc(); }," + GONE_SOON + "1500," + SAY
        m = journey(self.data, "body", steps, env={"KEEP_WORK": keep})
        self.assertNotIn("miss", m)
        self.assertEqual((m["asked"], m["text"], m["notice"]), ("0", "", "[]"), m)
        self.assertFalse(briefed(keep))

    def test_with_no_question_open_the_keys_act_on_nothing(self):
        for view in ("body", "health", "plan", "records", "add"):
            with self.subTest(view=view):
                m = journey(self.data, view, "2500," + KEYS + NOTHING)
                self.assertEqual((m["acted"], m["view"], m["notice"], m["asked"]), ("0", view, "[]", "false"), m)

    def test_a_drop_takes_enter_and_esc(self):
        for key, waiting in (("rig.enter()", "true"), ("rig.esc()", "false")):
            with self.subTest(key=key):
                steps = (
                    f'2000, function () {{ panel.dropped(["{a_pdf()}"]); }},'
                    '{ until: function () { var g = rig.byName("drop-ask-go");'
                    " return g !== null && rig.shownChain(g); }, timeout: 15000 },"
                    f"function () {{ {key}; }}, 2500,"
                    'function () { rig.say("waiting", panel.card.waiting.add); var d = rig.byName("drop-ask");'
                    ' rig.say("open", d !== null && rig.shownChain(d)); },'
                )
                m = journey(self.data, "body", steps)
                self.assertNotIn("miss", m)
                self.assertEqual((m["waiting"], m["open"]), (waiting, "false"), m)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class MakeAPlanTest(unittest.TestCase):
    def test_its_button_shows_selected_and_enter_makes_the_plan(self):
        steps = (
            '{ wait: "Make a plan" }, function () { rig.clickItem(rig.byName("plan-make")); },'
            + SHOWN_GO
            + 'function () { rig.say("selected", rig.byName("plan-make").selected); rig.enter(); },'
            '{ wait: "is writing your plan" },'
            'function () { rig.say("plans", rig.verbs("coach")); rig.say("after", rig.byName("plan-make").selected); },'
        )
        m = journey(without_plans(sample()), "plan", steps)
        self.assertNotIn("miss", m)
        self.assertEqual((m["selected"], m["plans"], m["after"]), ("true", "1", "false"), m)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class LocalModelTest(unittest.TestCase):
    """The local model's offer is a prompt with its button, and waits for that button: Enter never stops the model."""

    def test_a_box_with_its_button_and_no_key_stops_it(self):
        home, models = person(), Models(self)
        choose_local(home, models)
        out, code = send(home, models)
        self.assertEqual(code, 0, out)
        models.start()
        check(home, out["request_id"], models)
        steps = (
            '{ until: function () { var l = rig.byName("local-model"); return l !== null && rig.shownChain(l); } },'
            'function () { var l = rig.byName("local-model"), g = rig.byName("local-model-go");'
            ' rig.say("title", rig.byName("prompt-title").text); rig.say("go", g.text + "|" + g.selected);'
            ' rig.say("accent", l.border.width >= 2); },' + KEYS + NOTHING
        )
        m = journey(home, "body", steps, env=models.env())
        self.assertNotIn("miss", m)
        title = "The local model (Qwen3 30B) is still running on this computer and holding about 20 GB of memory."
        self.assertEqual(m["title"], title, m)
        self.assertEqual((m["go"], m["accent"], m["acted"]), ("Stop the local model|true", "true", "0"), m)
        self.assertEqual(models.stops(), [])


if __name__ == "__main__":
    unittest.main()
