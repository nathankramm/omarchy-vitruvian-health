"""Export to workout app in the real window (round 80): the button opens the chooser in the accent box, its rows in
their order, Tab reaches each and Enter picks it; the app's panel opens in its place with ‹ Workout apps to come back,
where the app just picked says "Last used"; Esc and × close it and the keyboard goes back to the button. HeavySet's
panel: Copy plan with a real click, for a plan past one code a code a day with ‹ and ›, and the shortcut's own code in
its place the first time, never two codes at once (round 80b); a code on the screen counts the plan as sent, once, and
the last step names the exercises to turn Timed Exercise on for (round 80h). Nothing leaves this computer: the clipboard
is wl-copy's stand-in. Every value is synthetic."""

import datetime as dt
import unittest

import helpers
import test_seamless
from test_heavyset_verbs import NO_SHORTCUT, SETUP, SHORTCUT, clipboard, code_steps, day_steps, read

OPEN = """
    function () {
        rig.memo.lastOf = function (app) {
            var row = rig.byName("workout-app-row-" + app), hit = false;
            rig.each(row, function (it) {
                if (it.objectName === "workout-app-last" && rig.shownChain(it))
                    hit = true;
            });
            return hit;
        };
        // the deepest named item on the keyboard's chain: the one that has it
        rig.memo.focused = function () {
            var hit = "";
            rig.each(rig.top(), function (it) {
                if (it.activeFocus === true && it.objectName && rig.shownChain(it))
                    hit = it.objectName;
            });
            return hit;
        };
        // each app's button, top to bottom: the chooser's order as painted
        rig.memo.names = function () {
            var o = [];
            rig.each(rig.top(), function (it) {
                if (String(it.objectName).indexOf("workout-app-row-") === 0 && rig.shownChain(it))
                    o.push({ y: it.mapToItem(rig.win.contentItem, 0, 0).y, t: it.button.text });
            });
            o.sort(function (a, b) { return a.y - b.y; });
            return o.map(function (e) { return e.t; }).join(",");
        };
        rig.memo.shown = function (n) { var it = rig.byName(n); return it !== null && rig.shownChain(it); };
        // every code painted in the window now, by name
        rig.memo.codes = function () {
            var o = [];
            rig.each(rig.top(), function (it) {
                if (it.modules !== undefined && it.cell > 0 && rig.shownChain(it))
                    o.push(it.objectName);
            });
            return o.join(",");
        };
        // of the steps painted: how many, the room above the first under the top's fade, the room under the last above
        // the bottom's fade and the footer, and how many touch the code
        rig.memo.stepsPlace = function () {
            var view = rig.scroller(), code = rig.byName("heavyset-code"), steps = rig.allNamed("heavyset-step");
            var c = code.mapToItem(view, 0, 0), top = 1e6, bottom = -1e6, over = 0;
            steps.forEach(function (t) {
                var at = t.mapToItem(view, 0, 0);
                top = Math.min(top, at.y);
                bottom = Math.max(bottom, at.y + t.height);
                if (at.x < c.x + code.width && at.x + t.width > c.x
                        && at.y < c.y + code.height && at.y + t.height > c.y)
                    over++;
            });
            var below = view.height - view.endPadding - bottom;
            return [steps.length, Math.round(top - 24), Math.round(below), over].join(",");
        };
    },
    { until: function () { return rig.memo.shown("plan-export"); }, timeout: 60000 },
    function () {
        rig.say("button", rig.byName("plan-export").text);
        rig.say("old_button", rig.byName("plan-liftosaur") !== null);
        rig.clickItem(rig.byName("plan-export"));
    },
    { until: function () { return rig.memo.shown("workout-apps"); }, timeout: 30000 },
    600,
"""

# the chooser by keyboard: its words, the keyboard on the first row, Tab to HeavySet, Enter, Copy plan, back (the
# keyboard on HeavySet, used last), Esc
KEYS = (
    OPEN
    + """
    function () {
        rig.say("title", rig.byName("workout-apps-title").text);
        rig.say("lead", rig.byName("workout-apps-lead").text);
        rig.say("names", rig.memo.names());
        rig.say("quiet", rig.allNamed("workout-app-quiet").map(function (t) { return t.text; }).join(","));
        rig.say("note", rig.byName("workout-apps-note").text);
        rig.say("last_first", rig.memo.lastOf("liftosaur") + "," + rig.memo.lastOf("heavyset"));
        rig.say("focus_open", rig.memo.focused());
        rig.tab();
    },
    300,
    function () { rig.say("focus_tab1", rig.memo.focused()); rig.enter(); },
    { until: function () { return rig.memo.shown("heavyset-panel"); }, timeout: 30000 },
    600,
    function () {
        rig.say("chooser_after_pick", rig.memo.shown("workout-apps"));
        rig.say("heavyset_title", rig.byName("heavyset-title").text);
        rig.say("heavyset_back", rig.byName("heavyset-back").text);
        rig.say("codes_nav", rig.memo.shown("heavyset-next"));
        rig.say("sent", rig.verbs("plan-heavyset-sent"));
        rig.say("steps", rig.allNamed("heavyset-step").map(function (t) { return t.text; }).join(" / "));
        rig.say("steps_place", rig.memo.stepsPlace());
        rig.say("no_shortcut", rig.memo.shown("heavyset-no-shortcut") ? rig.byName("heavyset-no-shortcut").text : "");
        rig.say("setup_link", rig.memo.shown("heavyset-setup") ? rig.byName("heavyset-setup").text : "");
        rig.clickItem(rig.byName("heavyset-copy"));
    },
    { wait: "Copied the plan.", timeout: 30000 },
    function () {
        rig.say("said", rig.byText("Copied the plan.") !== null);
        // down to the routines' text, then back: the chooser comes back above the view's top
        var s = rig.scroller();
        s.contentY = Math.min(s.maxY, rig.byName("heavyset-text").mapToItem(s.contentItem, 0, 0).y);
    },
    600,
    function () { rig.clickItem(rig.byName("heavyset-back")); },
    { until: function () { return rig.memo.shown("workout-apps"); }, timeout: 30000 },
    600,
    function () {
        rig.say("last_back", rig.memo.lastOf("liftosaur") + "," + rig.memo.lastOf("heavyset"));
        rig.say("focus_back", rig.memo.focused());
        var box = rig.byName("workout-apps"), view = rig.scroller();
        rig.say("back_top", box.mapToItem(view, 0, 0).y);
        rig.say("names_back", rig.memo.names());
        rig.esc();
    },
    600,
    function () {
        rig.say("closed_by_esc", !rig.memo.shown("workout-apps") && !rig.memo.shown("heavyset-panel"));
        rig.say("focus_after_esc", rig.memo.focused());
    },
"""
)

# a plan past one code: a code a day with ‹ and ›; then Liftosaur by a click, its way back, and × closes
CLICKS = (
    OPEN
    + """
    function () { rig.clickItem(rig.byName("workout-app-heavyset")); },
    { until: function () { return rig.memo.shown("heavyset-panel"); }, timeout: 30000 },
    600,
    function () {
        var nav = rig.byName("heavyset-next"), view = rig.scroller();
        rig.say("nav_room", view.height - view.endPadding - (nav.mapToItem(view, 0, 0).y + nav.height));
        rig.say("day1", rig.byName("heavyset-day").text);
        rig.say("steps", rig.allNamed("heavyset-step").map(function (t) { return t.text; }).join(" / "));
        rig.say("steps_place", rig.memo.stepsPlace());
        rig.clickItem(rig.byName("heavyset-next"));
    },
    300,
    function () { rig.say("day2", rig.byName("heavyset-day").text); rig.clickItem(rig.byName("heavyset-next")); },
    300,
    function () { rig.say("day3", rig.byName("heavyset-day").text); rig.clickItem(rig.byName("heavyset-previous")); },
    300,
    function () {
        rig.say("day4", rig.byName("heavyset-day").text);
        rig.say("previous_name", rig.byName("heavyset-previous").Accessible.name);
        rig.say("codes_plan", rig.memo.codes());
    },
    function () { if (rig.byName("heavyset-setup") !== null) rig.clickItem(rig.byName("heavyset-setup")); },
    600,
    function () {
        var url = rig.byName("heavyset-setup-url"), back = rig.byName("heavyset-setup-back"), view = rig.scroller();
        rig.say("codes_setup", rig.memo.codes());
        rig.say("setup_words", ["line", "url", "allow", "privacy", "back"].map(function (n) {
            return rig.memo.shown("heavyset-setup-" + n) ? rig.byName("heavyset-setup-" + n).text : "";
        }).join(" / "));
        rig.say("setup_only", !rig.memo.shown("heavyset-step") && !rig.memo.shown("heavyset-text"));
        rig.say("setup_top", back !== null ? back.mapToItem(view, 0, 0).y : -1);
        if (url !== null) {
            url.selectAll();
            rig.say("setup_selected", url.selectByMouse && url.readOnly ? url.selectedText : "");
        }
        rig.say("setup_clicked_focus", rig.memo.focused());
        if (back !== null)
            rig.clickItem(back);
    },
    600,
    // the same by keys: the keyboard goes on to the link of the view that opened
    function () {
        var link = rig.byName("heavyset-setup");
        rig.say("codes_again", rig.memo.codes());
        rig.say("day_again", rig.memo.shown("heavyset-day") ? rig.byName("heavyset-day").text : "");
        if (link !== null) {
            link.forceActiveFocus();
            rig.enter();
        }
    },
    600,
    function () {
        rig.say("setup_focus", rig.memo.focused() + " " + rig.memo.codes());
        rig.enter();
    },
    600,
    function () {
        rig.say("setup_focus_back", rig.memo.focused() + " " + rig.memo.codes());
        rig.clickItem(rig.byName("heavyset-back"));
    },
    { until: function () { return rig.memo.shown("workout-apps"); }, timeout: 30000 },
    600,
    function () { rig.clickItem(rig.byName("workout-app-liftosaur")); },
    { until: function () { return rig.memo.shown("liftosaur-panel"); }, timeout: 30000 },
    600,
    function () {
        rig.say("liftosaur_back", rig.byName("liftosaur-back").text);
        rig.say("liftosaur_title", rig.byName("liftosaur-title").text);
        rig.clickItem(rig.byName("liftosaur-back"));
    },
    { until: function () { return rig.memo.shown("workout-apps"); }, timeout: 30000 },
    600,
    function () {
        rig.say("last_after_liftosaur", rig.memo.lastOf("liftosaur") + "," + rig.memo.lastOf("heavyset"));
        rig.say("sent", rig.verbs("plan-heavyset-sent"));
        rig.clickItem(rig.byName("workout-apps-close"));
    },
    600,
    function () { rig.say("closed_by_x", !rig.memo.shown("workout-apps")); },
"""
)


def steps_in_view(case, m, count):
    """All of the panel's steps inside the view as it opened, none on the code."""
    seen, above, below, over = (int(n) for n in m.get("steps_place", "0,0,0,0").split(","))
    case.assertEqual((seen, over), (count, 0), m.get("steps_place"))
    case.assertGreaterEqual(min(above, below), 0, m.get("steps_place"))


def plan_folder(text):
    """The plan's folder by its name in HeavySet, from its first routine's line."""
    return text.split("\n")[1].removeprefix("/")


@unittest.skipUnless(test_seamless.HAS_SHELL, test_seamless.NEEDS)
class KeyboardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = test_seamless.sample("--near")
        cls.clip, env = clipboard()
        cls.m = test_seamless.journey(cls.data, "plan", KEYS, width=1100, env=env)
        cls.text = helpers.run(cls.data, "plan-heavyset", today=dt.date.today().isoformat(), check=False)[0].get("text")

    def test_one_button_opens_the_chooser(self):
        self.assertNotIn("miss", self.m)
        self.assertEqual((self.m.get("button"), self.m.get("old_button")), ("Export to workout app ›", "false"))
        self.assertEqual(self.m.get("title"), "Export your plan's training days to your workout app")
        self.assertEqual(self.m.get("lead"), "Pick the app you log your workouts in.")
        self.assertEqual(self.m.get("names"), "Liftosaur,HeavySet")
        self.assertEqual(self.m.get("quiet"), "Importing needs HeavySet's upgrade.")
        self.assertEqual(
            self.m.get("note"), "Your progression and habits stay in Vitruvian; the app gets the training days."
        )
        self.assertEqual(self.m.get("last_first"), "false,false")

    def test_the_keyboard_is_on_a_row_tab_moves_and_enter_picks(self):
        self.assertEqual(self.m.get("focus_open"), "workout-app-liftosaur")
        self.assertEqual(self.m.get("focus_tab1"), "workout-app-heavyset")
        self.assertEqual(
            (self.m.get("chooser_after_pick"), self.m.get("heavyset_title")), ("false", "Copy for HeavySet")
        )
        self.assertEqual(self.m.get("heavyset_back"), "‹ Workout apps")

    def test_the_sample_is_one_code_and_copy_plan_copies_it(self):
        self.assertEqual(self.m.get("codes_nav"), "false")
        steps = code_steps(plan_folder(self.text), "Rowing", "Plank", "Rowing Intervals")
        self.assertEqual(self.m.get("steps"), " / ".join(steps))
        self.assertEqual(self.m.get("said"), "true")
        self.assertEqual(read(self.clip), self.text)

    def test_every_step_is_on_screen_as_it_opens_beside_the_code(self):
        """Round 80e: the four steps and where the plan is, with nothing to scroll; round 80i: the switch the fifth."""
        steps_in_view(self, self.m, 6)

    def test_the_code_on_the_screen_counts_the_plan_as_sent(self):
        """Round 80h: once, as the panel opens."""
        self.assertEqual(self.m.get("sent"), "1")

    def test_the_first_time_and_the_camera_alone_are_said_under_the_steps(self):
        self.assertEqual((self.m.get("setup_link"), self.m.get("no_shortcut")), (SETUP["link"], NO_SHORTCUT))

    def test_back_marks_the_app_just_picked_and_the_keyboard_is_on_it(self):
        self.assertEqual((self.m.get("last_back"), self.m.get("names_back")), ("false,true", "Liftosaur,HeavySet"))
        self.assertEqual(self.m.get("focus_back"), "workout-app-heavyset")

    def test_back_shows_the_chooser_clear_of_the_top_fade(self):
        """Round 80's pictures: back from a panel, the chooser's top sat at the view's edge, its title dimmed under the
        24 px fade."""
        self.assertGreaterEqual(float(self.m.get("back_top", "-1")), 23.5, self.m)

    def test_esc_closes_and_the_button_has_the_keyboard(self):
        self.assertEqual((self.m.get("closed_by_esc"), self.m.get("focus_after_esc")), ("true", "plan-export"))


@unittest.skipUnless(test_seamless.HAS_SHELL, test_seamless.NEEDS)
class DayCodesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = test_seamless.sample("--overflow")
        cls.m = test_seamless.journey(cls.data, "plan", CLICKS, width=760, env=clipboard()[1])

    def test_a_code_a_day_with_previous_and_next(self):
        self.assertNotIn("miss", self.m)
        days = [self.m.get(k) for k in ("day1", "day2", "day3", "day4")]
        self.assertEqual(days, ["Day 1 of 4", "Day 2 of 4", "Day 3 of 4", "Day 2 of 4"])
        self.assertEqual(self.m.get("previous_name"), "Previous day")

    def test_the_steps_say_where_each_days_code_goes(self):
        """Round 80d: the first from the top of Routines, the next into the plan's folder, by its own name."""
        text = helpers.run(self.data, "plan-heavyset", today=dt.date.today().isoformat(), check=False)[0]["text"]
        steps = day_steps("Day 1", plan_folder(text), "Rowing", "Rowing Intervals")
        self.assertEqual(self.m.get("steps"), " / ".join(steps))
        # HeavySet's codes were on the screen once; Liftosaur's panel after them counts nothing (round 80h)
        self.assertEqual(self.m.get("sent"), "1")

    def test_every_step_is_on_screen_at_760_px_too(self):
        """Round 80e: the five steps and where the plan is, in the narrow window, with nothing to scroll; round 80i: the
        switch the sixth."""
        steps_in_view(self, self.m, 7)

    def test_the_shortcuts_code_takes_the_days_place_and_gives_it_back(self):
        """Round 80b: the shortcut scans the first code it sees, so one code is on the screen at any time."""
        self.assertEqual(
            self.m.get("setup_words"), " / ".join(SETUP[k] for k in ("line", "url", "allow", "privacy", "back"))
        )
        codes = [self.m.get(k) for k in ("codes_plan", "codes_setup", "codes_again")]
        self.assertEqual(codes, ["heavyset-code", "heavyset-setup-code", "heavyset-code"])
        self.assertEqual((self.m.get("setup_only"), self.m.get("day_again")), ("true", "Day 2 of 4"))
        self.assertEqual(self.m.get("setup_selected"), SHORTCUT)

    def test_the_first_time_view_opens_clear_of_the_fade_and_takes_the_keyboard(self):
        self.assertGreaterEqual(float(self.m.get("setup_top", "-1")), 23.5, self.m)
        self.assertEqual(self.m.get("setup_clicked_focus"), "heavyset-panel")
        self.assertEqual(self.m.get("setup_focus"), "heavyset-setup-back heavyset-setup-code")
        self.assertEqual(self.m.get("setup_focus_back"), "heavyset-setup heavyset-code")

    def test_the_days_arrows_open_clear_of_the_footer(self):
        """Round 80's pictures: a code a day opened with ‹ Day 1 of 6 › under the bottom's fade and footer."""
        self.assertGreaterEqual(float(self.m.get("nav_room", "-1")), -0.5, self.m)

    def test_liftosaur_is_one_click_and_comes_back(self):
        self.assertEqual(self.m.get("liftosaur_back"), "‹ Workout apps")
        self.assertEqual(self.m.get("liftosaur_title"), "Copy for Liftosaur")
        self.assertEqual(self.m.get("last_after_liftosaur"), "true,false")

    def test_x_closes(self):
        self.assertEqual(self.m.get("closed_by_x"), "true")


if __name__ == "__main__":
    unittest.main()
