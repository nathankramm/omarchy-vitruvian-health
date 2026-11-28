"""Round 42, B1: a property of the check-in, driven through the real window with real keys and clicks. Random sequences
of typing, editing, Enter, a unit button, Previous, Up, Down, Tab, the side list, Definitions and Back, Esc partway
(a partial save when a reopened reading waits) and corrections from the side list after it (round 44, F5), then a way
out (Esc, a tab, a close, the compositor's close: the panel is unloaded, as Omarchy's shell does), on the sample.
Two things hold for every sequence:

1. every saved reading the change check would have questioned was answered by the person in exactly that form: the
   same site, the readings as typed and the unit, the box not typed in since the answer;
2. every reading the check-in held at the way out is the one the record holds last for its site, or it waits for
   Start check-in in exactly that form and the window says so (round 44, F5: a correction after a partial save was
   dropped under "saved", the record holding the reading it corrected).

The oracle reads only what was painted and what was saved: a question is a message the person saw, an answer is the
Enter or the button they pressed on it, and whether a saved reading needed one is asked of the engine with no answer
given. VITRUVIAN_PROPERTY_RUNS sets how many sequences (12 by default); VITRUVIAN_PROPERTY_SEED the first seed."""

import concurrent.futures
import json
import os
import random
import shutil
import subprocess
import tempfile
import unittest

import helpers
from test_seamless import BENCH, HAS_SHELL, NEEDS, sample

TODAY = "2026-11-26"
# against the sample's last readings (199.8 lb, 36.3 in, 16.5 in): fine, questioned, asked which unit, a third
VALUES = {
    "weight": [["199"], ["150"], ["185"], ["158"], ["91"], ["91"], ["205"]],
    "waist": [["36.3", "36.4"], ["40", "40"], ["92", "92"], ["34", "38"]],
    "neck": [["16.5", "16.5"], ["19", "19"]],
}
# what a person does, in short runs: a reading entered and its question answered, a look back, an edit, a unit chosen
MOTIFS = (
    [[("type",), ("enter",), ("enter",)]] * 4
    + [[("previous",)]] * 2
    + [[("up",)], [("jump",)], [("down",)], [("tab",)], [("definitions",)]]
    + [[("type",)]] * 3
    + [[("unit",)]] * 2
    # a look back then Esc: the partial save; a site of the side list typed again: a correction (round 44, F5)
    + [[("previous",), ("esc",)], [("jump",), ("esc",)], [("jump",), ("type",), ("enter",)]]
    # the whole of round 44's F5: a reading kept, reopened, Esc saving the rest, a saved site typed again
    + [
        [
            ("type",),
            ("enter",),
            ("enter",),
            ("type",),
            ("enter",),
            ("previous",),
            ("esc",),
            ("jump",),
            ("type",),
            ("enter",),
        ]
    ]
    * 2
)
LEAVES = ["esc", "tab", "close", "unload"]
KEEP = "Press Enter to keep it."

STATE = """
        function () {
            rig.memo.st = function () {
                var c = rig.ci();
                if (!c) return { view: panel ? panel.view : "", site: "" };
                return {
                    view: panel.view, site: c.site ? c.site.id : "", readings: c.readings(),
                    unit: c.site ? c.unitOf(c.site) : "", message: c.message,
                    choices: c.choices.map(function (x) { return x.label; }), done: c.done, notice: panel.notice
                };
            };
            rig.memo.box = function (i) { var c = rig.ci(); if (c && c.field(i)) c.field(i).take(); };
            rig.memo.fill = function (i, text) {
                var c = rig.ci();
                if (!c || !c.field(i) || i >= c.boxes) return;
                c.field(i).take();
                rig.key(Qt.Key_A, Qt.ControlModifier);
                rig.type(text);
            };
        },
"""


def js_action(action, arg):
    """One step's JavaScript: the action as a person does it, the keyboard in the entry box first."""
    if action == "enter":
        return "function () { rig.memo.box(0); rig.enter(); }, 1500,"
    if action == "unit":
        return (
            "function () { var b = rig.allNamed("
            + json.dumps(arg)
            + "); if (b.length > 0) rig.clickItem(b[0]); }, 1500,"
        )
    if action == "previous":
        return 'function () { var b = rig.byName("checkin-previous"); if (b && b.enabled) rig.clickItem(b); }, 800,'
    if action in ("up", "down"):
        key = "Qt.Key_Up" if action == "up" else "Qt.Key_Down"
        return f"function () {{ rig.memo.box(0); rig.key({key}); }}, 1500,"
    if action == "tab":
        return "function () { rig.memo.box(0); rig.tab(); }, 1500,"
    if action == "jump":
        return (
            "function () { var b = rig.byName("
            + json.dumps("site-" + arg)
            + "); if (b && b.enabled) rig.clickItem(b); }, 800,"
        )
    if action == "esc":
        return "function () { rig.memo.box(0); rig.esc(); }, 2500,"
    if action == "definitions":
        # only from an open check-in: an Esc partway that saved everything closed it (round 45)
        return (
            'function () { rig.memo.defs = rig.ci() !== null; if (rig.memo.defs) rig.click("Definitions ›", true); },'
            ' 1200, function () { if (rig.memo.defs) rig.click("‹ Back", true); }, 1500,'
            "{ until: function () { return !rig.memo.defs || (rig.ci() !== null && rig.ci().site !== null); },"
            " tries: 30 },"
        )
    raise ValueError(action)


def js_leave(how):
    first = {
        "esc": "function () { rig.memo.box(0); rig.esc(); }, 2500,",
        "tab": 'function () { rig.click("Health", true); }, 2500,',
        "close": "function () { rig.hide(); }, 2500,",
        "unload": "function () { rig.closeWindow(); }, 2500,",
    }[how]
    # Esc that stays in the check-in (a reading not saved, named) is then closed, as a person would leave it; a
    # closed window is opened again to read what it says
    return (
        first
        + 'function () { if (panel && panel.view === "checkin" && rig.ci()) rig.hide(); }, 2500,'
        + "function () { if (!rig.panelOpen) rig.show(); }, 2500,"
        + "{ until: function () { return panel !== null && panel.card !== null; }, tries: 40 }, 3000,"
        + 'function () { rig.say("end", JSON.stringify({ notice: panel.notice, view: panel.view })); },'
    )


def sequence(seed):
    """[(action, arg)…], leave: a random check-in over the first three sites."""
    rng = random.Random(seed)
    steps = []
    for _ in range(rng.randint(3, 7)):
        for (action,) in rng.choice(MOTIFS):
            # a typed value is the open site's own, chosen when the step runs
            arg = None
            if action == "unit":
                arg = rng.choice(["checkin-unit-lb", "checkin-unit-kg", "checkin-unit-in", "checkin-unit-cm"])
            elif action == "jump":
                arg = rng.choice(list(VALUES))
            steps.append((action, arg, rng.random()))
    return steps, rng.choice(LEAVES)


def journey_js(steps, leave):
    out = ["{ until: function () { return rig.ci() !== null && rig.ci().site !== null; } },", STATE]
    out.append('function () { rig.say("s0", JSON.stringify(rig.memo.st())); },')
    for i, (action, arg, pick) in enumerate(steps, start=1):
        if action == "type":
            # the values of whichever site is open when the step runs
            pools = json.dumps(VALUES)
            out.append(
                "function () { var p = " + pools + "; var c = rig.ci(); var s = c && c.site ? c.site.id : '';"
                " var vs = p[s] || [['1']]; var v = vs[Math.floor(" + repr(pick) + " * vs.length)];"
                ' rig.say("typed' + str(i) + '", JSON.stringify(v));'
                " for (var k = 0; k < v.length; k++) rig.memo.fill(k, v[k]);"
                " if (c && c.needThird) rig.memo.fill(2, v[0]); }, 300,"
            )
        else:
            out.append(js_action(action, arg))
        out.append(f'function () {{ rig.say("s{i}", JSON.stringify(rig.memo.st())); }},')
    out.append(js_leave(leave))
    return "\n".join(out)


def run_bench(data, steps_js, keep):
    folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    path = os.path.join(folder, "journey.js")
    with open(path, "w", encoding="utf-8") as f:
        f.write(steps_js)
    env = dict(os.environ, VITRUVIAN_TODAY=TODAY, KEEP_WORK=keep, JOURNEY_TIMEOUT="150")
    out = subprocess.run([BENCH, data, "checkin", path], check=True, capture_output=True, text=True, env=env).stdout
    m = {}
    for line in out.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            m[k] = v
    return m


# the steps that run the check on what the boxes hold, so a question shown after one is about that reading
CHECKS = ("enter", "tab", "down", "unit")


def answers_of(steps, snaps):
    """[(site, readings, unit, step)]: each answer the person gave, as the oracle sees it on the screen. A question is
    about the reading checked when it showed; a message left on screen after the box changed still speaks of it."""
    out, question, units = [], None, None
    for i, (action, arg, _) in enumerate(steps, start=1):
        before, after = snaps.get(i - 1), snaps.get(i)
        if before is None or after is None:
            question = units = None
            continue
        if action == "enter" and question and KEEP in before.get("message", ""):
            site, readings, unit, _ = question
            if (before["site"], before["readings"], before["unit"]) == (site, readings, unit):
                out.append((site, readings, unit, i))
        if action == "unit" and before.get("choices") and units:
            unit = arg.rsplit("-", 1)[1]
            for label in before["choices"]:
                number, said = label.rsplit(" ", 1)
                if said == unit:
                    # the button's own number: the readings it was asked about when it shows their first
                    site, readings = units
                    out.append((site, readings if readings[:1] == [number] else [number], unit, i))
        if KEEP not in after.get("message", ""):
            question = None
        elif action in CHECKS:
            question = (after["site"], after["readings"], after["unit"], i)
        if not after.get("choices"):
            units = None
        elif action in CHECKS:
            units = (after["site"], after["readings"])
    return out


def typed_at(steps, snaps):
    """{site: [step, …]}: where the boxes were typed in."""
    out = {}
    for i, (action, _, _) in enumerate(steps, start=1):
        if action == "type" and snaps.get(i - 1):
            out.setdefault(snaps[i - 1]["site"], []).append(i)
    return out


def saved_before_typed(step, typed, escs):
    """An answer at `step` holds for the reading the record has when the box wasn't typed in since, or when an Esc
    between the answer and the next typing could have saved it (a partial save, round 44's F5 path)."""
    later = [t for t in typed if t > step]
    return not later or any(step < e < min(later) for e in escs)


def needs_answer(data, entry):
    """Whether the engine, asked with no answer, questions this saved reading on its day: on a fresh copy of the
    sample, as it was before the journey."""
    home = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    copy = os.path.join(home, "data")
    shutil.copytree(data, copy)
    reading = {"readings": entry["orig"]["readings"], "unit": entry["orig"]["unit"]}
    payload = {"dry_run": True, "values": {entry["metric"]: reading}}
    if entry["date"][:10] != TODAY:
        payload["date"] = entry["date"][:10]
    out, _ = helpers.run(copy, "checkin-save", json.dumps(payload), today=TODAY)
    shutil.rmtree(home)
    return out["results"][entry["metric"]]["status"] != "ok", reading


def labels_of(data):
    """{site: label}, as the window names each site, from the sample's card."""
    home = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    copy = os.path.join(home, "data")
    shutil.copytree(data, copy)
    card, _ = helpers.run(copy, "card", today=TODAY)
    shutil.rmtree(home)
    return {s["id"]: s["label"] for s in card["checkin"]["sites"]}


def verdict(data, seed, labels):
    """[problem, …] for one sequence: empty when both properties hold."""
    steps, leave = sequence(seed)
    keep = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "work")
    m = run_bench(data, journey_js(steps, leave), keep)
    snaps = {int(k[1:]): json.loads(v) for k, v in m.items() if k[:1] == "s" and k[1:].isdigit()}
    problems = [f"bench: {m[k]}" for k in m if k in ("miss", "qml_error", "qml_loop")]
    if "end" not in m:
        return problems + ["the journey did not reach its end"], steps, leave
    with open(os.path.join(data, "index.jsonl"), encoding="utf-8") as f:
        before = sum(1 for line in f if line.strip())
    with open(os.path.join(keep + ".data", "index.jsonl"), encoding="utf-8") as f:
        added = [json.loads(line) for line in f if line.strip()][before:]
    answers, typed = answers_of(steps, snaps), typed_at(steps, snaps)
    escs = [i for i, (action, _, _) in enumerate(steps, start=1) if action == "esc"]
    saved = {}
    for e in added:
        if e.get("void") or e.get("source") not in ("checkin", "onboarding"):
            continue
        # the record's last reading of each site, as typed
        saved[e["metric"]] = (e["orig"]["readings"], e["orig"]["unit"])
        asked, reading = needs_answer(data, e)
        if not asked:
            continue
        ok = any(
            (s, r, u) == (e["metric"], reading["readings"], reading["unit"])
            and saved_before_typed(step, typed.get(s, []), escs)
            for s, r, u, step in answers
        )
        if not ok:
            problems.append(f"saved {e['metric']} {reading} unanswered (answers {answers})")
    problems += unsaved_problems(snaps, len(steps), saved, keep, json.loads(m["end"]), labels)
    return problems, steps, leave


def unsaved_problems(snaps, last, saved, keep, end, labels):
    """Property 2: each reading held at the leave is the record's last for its site, or waits as it is, and the window
    says so."""
    final = snaps.get(last) or {}
    held = {site: (r.get("readings"), r.get("unit")) for site, r in (final.get("done") or {}).items()}
    if final.get("site") and final.get("readings"):
        held[final["site"]] = (final["readings"], final["unit"])
    path = os.path.join(keep + ".data", "checkin-draft.json")
    kept = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            obj = json.load(f)
        if obj.get("state") == "kept" and isinstance(obj.get("draft"), dict):
            kept = {**(obj["draft"].get("values") or {}), **(obj["draft"].get("pending") or {})}
    out = []
    for site, reading in sorted(held.items()):
        if saved.get(site) == reading:
            continue
        waits = kept.get(site)
        if waits is None:
            out.append(f"{site} held as {reading}, saved as {saved.get(site)} and not kept waiting")
        elif (waits.get("readings"), waits.get("unit")) != reading:
            out.append(f"{site} held as {reading}, kept waiting as {waits}")
        elif labels.get(site, site) not in end["notice"]:
            out.append(f"{site} waits, and the window doesn't say so: {end['notice']!r}")
    return out


@unittest.skipUnless(HAS_SHELL, NEEDS)
class CheckInPropertyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = sample("--today", TODAY)
        cls.labels = labels_of(cls.data)

    def test_every_saved_reading_was_answered_in_that_form_and_the_rest_wait(self):
        first = int(os.environ.get("VITRUVIAN_PROPERTY_SEED", "1"))
        runs = int(os.environ.get("VITRUVIAN_PROPERTY_RUNS", "12"))
        jobs = int(os.environ.get("VITRUVIAN_PROPERTY_JOBS", "3"))
        report = os.environ.get("VITRUVIAN_PROPERTY_REPORT")
        failed = []
        with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
            results = pool.map(lambda seed: (seed, verdict(self.data, seed, self.labels)), range(first, first + runs))
            for seed, (problems, steps, leave) in results:
                line = {"seed": seed, "leave": leave, "steps": [a for a, _, _ in steps], "problems": problems}
                if report:
                    with open(report, "a", encoding="utf-8") as f:
                        f.write(json.dumps(line) + "\n")
                if problems:
                    failed.append(line)
        self.assertEqual(failed, [])


if __name__ == "__main__":
    unittest.main()
