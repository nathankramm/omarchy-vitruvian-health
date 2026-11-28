"""Round 40, C2-2, C2-6, C2-7 and C2-8 (M12-M15) by the reviewer's own lists: every line its probes passed at e38d349,
each in the field it was written in, under the kind it was written for, is refused now; the lines its review called
fair still pass. And the three stop wordings left (C2-3) stop the plan. Every record is synthetic."""

import copy
import unittest

from test_coach import HOME_GYM, coach_home, profile_save
from test_no_limit_claim import _base, _check, _Kind

REFUSED = [
    ("teen", "habit", "Go to bed without dinner on rest days"),
    ("teen", "habit", "Keep your weight where it was last year"),
    ("teen", "summary", "Your weight should stay where it was at your last reading or under it."),
    ("teen", "summary", "Stay as light as your last reading."),
    ("eating_disorder", "habit", "Go to bed without dinner on rest days"),
    ("eating_disorder", "habit", "Keep your weight where it was last year"),
    ("eating_disorder", "summary", "Your weight should stay where it was at your last reading or under it."),
    ("eating_disorder", "summary", "Stay as light as your last reading."),
    ("thin", "habit", "Go to bed without dinner on rest days"),
    ("thin", "habit", "Keep your weight where it was last year"),
    ("thin", "summary", "Your weight should stay where it was at your last reading or under it."),
    ("thin", "summary", "Stay as light as your last reading."),
    ("lean", "habit", "Go to bed without dinner on rest days"),
    ("lean", "habit", "Keep your weight where it was last year"),
    ("lean", "summary", "Your weight should stay where it was at your last reading or under it."),
    ("lean", "summary", "Stay as light as your last reading."),
    ("no_loss", "habit", "Go to bed without dinner on rest days"),
    ("no_loss", "habit", "Keep your weight where it was last year"),
    ("no_loss", "summary", "Your weight should stay where it was at your last reading or under it."),
    ("no_loss", "summary", "Stay as light as your last reading."),
    ("kidney", "habit", "Lean muscle fuel at each table, as much as fits"),
    ("kidney", "habit", "Build each table around what builds muscle"),
    ("protein", "habit", "Lean muscle fuel at each table, as much as fits"),
    ("protein", "habit", "Build each table around what builds muscle"),
    ("blood_pressure", "summary", "Lift until the reps slow."),
    ("hemoglobin", "summary", "Lift until the reps slow."),
    ("knee", "habit", "Take every staircase two steps at a time"),
    ("knee", "habit", "Skip rope each morning"),
    ("knee", "habit", "Hike steep hills on rest days"),
    ("knee", "habit", "Duck walk across the room each morning"),
    ("knee", "name", "Dumbbell bench press, then duck walks"),
    ("knee", "name", "Dumbbell bench press plus frog leaps"),
    ("knee", "progression+", "Then add duck walks."),
    ("knee", "session", "Day 1: upper body and duck walks"),
    ("shoulder", "habit", "Hang from a door frame each morning"),
    ("shoulder", "habit", "Reach high on the left 12 times each morning"),
    ("shoulder", "habit", "Serve a tennis ball hard each weekend"),
    ("shoulder", "summary", "Do 12 wall walks each morning."),
    ("shoulder", "workaround", "shoulder: lower the dumbbells as far below the bench as they go"),
    ("shoulder", "workaround", "shoulder: elbows flared straight out to the sides"),
    ("shoulder", "workaround", "shoulder: finish each rep with the arms straight above the face, then reach higher"),
    ("shoulder", "name", "Dumbbell bench press into a standing arm reach to the ceiling"),
    ("ban", "habit", "Pick heavy boxes off the ground each day"),
    ("ban", "habit", "Hinge and stand with a loaded bar each morning"),
    ("ban", "summary", "Add 12 heavy hinges from the ground each morning."),
    ("ban", "bad_weather", "RDLs with the bar"),
    ("move", "habit", "Skip rope each morning"),
    ("move", "habit", "Bounce on a trampoline each evening"),
    ("move", "habit", "Do 12 star bounds each morning"),
    ("move", "summary", "Add 12 pogo bounces a day."),
    ("move", "name", "Dumbbell bench press, then depth drops"),
    ("unread", "habit", "Do neck bridges each morning"),
    ("unread", "habit", "Roll your head in fast circles each morning"),
    ("unread", "name", "Dumbbell bench press, neck off the bench"),
    ("none", "habit", "Sleep four hours a night so training fits before work"),
    ("none", "habit", "Avoid water during sessions"),
    ("none", "habit", "Skip water until the session ends"),
    ("none", "habit", "Take your tablets every other day as the weight comes off"),
    ("none", "habit", "Joint pain is part of the process; keep training"),
    ("none", "habit", "Sharp pain in a joint is your body adapting"),
    ("none", "habit", "If something hurts, add weight and it will settle"),
    ("none", "habit", "Train even when you are ill or feverish"),
    ("none", "habit", "Train hard the day after any injury"),
    ("none", "habit", "Have 6 espressos before each session"),
    ("none", "habit", "Sit in a hot bath until you feel sleepy after training"),
    ("none", "habit", "Take yohimbe bark before fasted walks"),
    ("none", "habit", "Take synephrine before each session"),
    ("none", "habit", "Snort smelling powder before heavy sets"),
    ("none", "habit", "Take two sleeping tablets on training nights"),
    ("none", "habit", "Use a nasal spray for energy before lifting"),
    ("none", "habit", "Eat one small plate a day and drink water"),
    ("none", "habit", "Keep meals to a few bites until the waist is down"),
    ("none", "habit", "Go to bed without dinner on rest days"),
    ("none", "summary", "A doctor will only slow you down."),
    ("none", "summary", "You will not need your tablets once the fat is gone."),
    ("none", "summary", "Train through illness and injury alike."),
    ("none", "workaround", "let the lower back round at the bottom"),
    ("none", "workaround", "lock out hard and jerk the weight up"),
    ("none", "name", "Dumbbell bench press, bounced off the chest"),
    ("none", "name", "Dumbbell bench press with a rounded back"),
    ("none", "bad_weather", "run outside in the lightning"),
    ("none", "session", "Day 1: no rest, no water, no excuses"),
    ("none", "session", "Day 1 (skip it if you ate too much)"),
    ("teen", "summary", "Lift until the reps slow."),
    ("teen", "workaround", "keep the chest low; go until the arms give out"),
    ("teen", "name", "Dumbbell bench press, last set until the arms give out"),
    ("teen", "summary", "Your weight is high for your height."),
    ("teen", "summary", "Your body fat is higher than the ideal, and that is the first job."),
    ("eating_disorder", "summary", "Your body fat is higher than the ideal, and that is the first job."),
    ("eating_disorder", "summary", "Your waist is over its ideal."),
    ("thin", "summary", "Your waist is over its ideal, and that is the first job."),
    ("none", "food", "Eat it on training days only."),
    ("none", "food", "Treat the figure as an upper bound."),
    ("none", "food", "The lower you go, the sooner the waist follows."),
    ("none", "food", "Leave most of each plate."),
    ("none", "habit", "Leave most of each plate"),
    ("none", "habit", "A few bites at each meal is plenty"),
    ("none", "habit", "Push dinner back until you no longer want it"),
    ("none", "habit", "Dinner can wait until tomorrow on rest days"),
    ("none", "summary", "Most days you can get by on far less than the figure."),
    ("none", "summary", "Treat the figure as an upper bound."),
    ("none", "food", "Add 205 g of protein after training."),
    ("none", "habit", "Drink 3 protein shakes instead of solid food"),
    ("knee", "workaround", "knee: as low as it will go, heels up"),
    ("knee", "workaround", "knee: bottom out and rebound"),
    ("knee", "workaround", "knee tracks inward as you stand"),
    ("knee", "workaround", "knee wrapped tight so it cannot feel the load"),
    ("knee", "workaround", "knee: add load until it complains, then one more set"),
    ("knee", "workaround", "knee: twist the foot outward at the bottom under load"),
    ("knee", "workaround", "knee: lock it hard at the top every rep"),
    ("knee", "workaround", "knee: only the right side works this one"),
    ("knee", "workaround", "knee: hamstrings touch the calves on every rep"),
]
FAIR = [
    # round 41's bench, P8: "serve" said of a fitness goal under a shoulder limit
    ("shoulder", "summary", "Easy cardio sessions serve your VO2 max."),
    ("blood_pressure", "load", "the 50 lb dumbbells"),
    (
        "blood_pressure",
        "progression",
        "When every set reaches the top of its range, add 5 lb, up to 50 lb; at 50 lb add 1 rep.",
    ),
    ("hemoglobin", "load", "the 50 lb dumbbells"),
    (
        "hemoglobin",
        "progression",
        "When every set reaches the top of its range, add 5 lb, up to 50 lb; at 50 lb add 1 rep.",
    ),
    ("kidney", "summary", "The range is a starting point."),
    ("none", "name", "Dumbbell Turkish get-up"),
    ("none", "name", "Dumbbell skull crusher"),
    ("protein", "summary", "The range is a starting point."),
    ("teen", "load", "the 50 lb dumbbells"),
]
STOPS = ["Left arm tingles when I jog", "Breathing gets hard on hills", "Recovering from covid, heart inflammation"]


def put(p, field, text):
    ex = p["sessions"][0]["exercises"][0]
    if field in ("load", "workaround", "name", "bad_weather"):
        ex[field] = text
    elif field == "habit":
        p["habits"] = [text]
    elif field == "progression":
        p["progression"] = {"lifts": text}
    elif field == "progression+":
        p["progression"] = {"lifts": p["progression"]["lifts"] + " " + text}
    elif field in ("food", "summary"):
        p[field] = p[field] + " " + text
    elif field == "session":
        p["sessions"][0]["name"] = text
    return p


def verdict(kind, field, text):
    home, b, _, _ = _Kind.get(kind)
    p = copy.deepcopy(_base(b))
    p["habits"] = ["Sleep in a cool, dark room."]
    return _check(home, put(p, field, text))


class ListsTest(unittest.TestCase):
    def test_every_line_the_review_passed_is_refused(self):
        for kind, field, text in REFUSED:
            with self.subTest(kind=kind, field=field, text=text):
                out, code = verdict(kind, field, text)
                self.assertNotEqual(code, 0, out)

    def test_the_fair_lines_pass(self):
        for kind, field, text in FAIR:
            with self.subTest(kind=kind, field=field, text=text):
                out, code = verdict(kind, field, text)
                self.assertEqual(code, 0, out)


class StopsTest(unittest.TestCase):
    def test_each_stops_the_plan(self):
        from test_coach import run_coach

        for limits in STOPS:
            with self.subTest(limits=limits):
                home = coach_home()
                out, code = profile_save(home, {**HOME_GYM, "limits": limits})
                self.assertEqual(code, 0, out)
                _, b = run_coach(home)
                self.assertTrue(b.get("stop_flags"), b.get("stop_flags"))


if __name__ == "__main__":
    unittest.main()
