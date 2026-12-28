"""Copy for HeavySet's verbs (round 80): plan-heavyset says the shown plan's training days as HeavySet routines, the
words of its panel and, with --qr, the codes to scan; plan-heavyset-copy puts that text on the clipboard; and
plan-heavyset-sent notes that the window showed a code, so a plan's folder counts the plans sent that day and no other
(round 80h). They read the plan the Plan tab shows, and nothing leaves this computer."""

import hashlib
import json

from . import cli, heavyset, prefs, profile, qr, units, verbs_export, verbs_liftosaur

TITLE = "Copy for HeavySet"
LEAD = "Your plan's training days, exactly as HeavySet will read them:"
# the route the owner walked end to end on an iPhone (2026-12-21, round 80b; each screen on 2026-12-23, round 80e): the
# shortcut Send to HeavySet scans the code, takes its text, copies it and opens HeavySet, where the person taps the
# paste button, iOS's Allow Paste while that setting is Ask, Import, then Choose for the folder. HeavySet did nothing
# with the clipboard by itself, so no line here says it does. It puts the folder a code names inside the folder picked
# there, and never joins two of the same name (the owner's iPhone, 2026-12-23): so every paste is from the top of
# Routines, and a later day's code names no folder, the person opening the plan's own. {code} is "the code", or the
# first day's when there is one a day; {folder} the plan's own, "Vitruvian Plan of …"
STEPS = (
    "1. On your iPhone, run Send to HeavySet and point it at {code}. HeavySet opens.",
    "2. At the top of Routines, tap the paste button (the middle one, between Edit and +).",
    "3. Tap Allow Paste. To skip this next time: Settings › Apps › HeavySet › Paste from Other Apps › Allow.",
    "4. Tap Import, then Choose.",
)
NEXT_DAYS = (
    "5. For each next day, › shows its code: repeat steps 1\u00a0to\u00a04, but on the folder screen open {folder}, "
    "then Choose."
)
WHERE = "Your plan is in {folder}."
# the step after the import's own, for a plan with timed work: an import adds a new exercise as one of reps, its seconds
# kept but hidden, and no text turns this on (the owner's iPhone, 2026-12-27). Once on, it stays on: a later plan's line
# finds the exercise by its name and shows its seconds untouched (item 157, the owner's iPhone, 2026-12-28), so only an
# exercise new to that HeavySet needs it. No line carries a word for timed work before HeavySet's help page documents
# one, and then this step goes (D612)
TIMED = (
    "{number}. Once for {names} new to your HeavySet: in Exercises, the fourth tab, open it and turn on "
    "Timed\u00a0Exercise, which stays on for later plans. Until you do, its line shows Reps with no number; its "
    "seconds came in with the sets and any rest, and show once it's on."
)
NO_SHORTCUT = (
    "No shortcut? Point the Camera at the code, tap the code button at the bottom right, then Copy; open HeavySet and, "
    "at the top of Routines, tap paste."
)
ANOTHER_WAY = (
    "Or Copy plan, send the text to your iPhone another way, copy it there, open HeavySet and, at the top of Routines, "
    "tap paste."
)
# the shortcut's page, the owner's own share of it on iCloud: the one place the engine and the window take it from
SHORTCUT_URL = "https://www.icloud.com/shortcuts/3de5ea5eb3b54f48a4934bb369b6e75c"
SETUP = {
    "link": "First time? Add the shortcut ›",
    "line": "Scan with your iPhone's Camera and tap Add Shortcut.",
    "url": SHORTCUT_URL,
    "allow": "If iOS asks each time, set Settings › Apps › HeavySet › Paste from Other Apps to Allow.",
    "privacy": "This code opens Apple's page for the shortcut; it holds nothing of yours.",
    "back": "‹ Back",
}
# HeavySet's developer, in writing (2026-12-21): routines written by hand, and so generated ones, are locked for anyone
# who hasn't bought the upgrade
UPGRADE = "Importing needs HeavySet's upgrade: without it, imported routines stay locked."
PRIVACY = "Vitruvian sends nothing itself: the code holds the text, not a link."
KEPT = "Your progression and habits stay in Vitruvian; HeavySet gets the training days."
TOO_LONG = "This plan is too long for a code to scan: use Copy plan and send the text to your iPhone another way."
COPY = "Copy plan"
COPIED = "Copied the plan."
CLOSE = "Close"
PREVIOUS = "‹"
NEXT = "›"
PREVIOUS_NAME = "Previous day"
NEXT_NAME = "Next day"
NO_PLAN = "There's no plan to copy: Copy for HeavySet sends the plan the Plan tab shows."
CHANGED = "Your plan changed since this opened, so nothing was copied. Open Copy for HeavySet again."
NOT_SHOWN = "Your plan changed since this opened, so this one isn't counted as sent."
# the whole plan in one code while it fits a version 20 code (97 modules a side, 858 bytes): at the panel's 3 px a
# module it is under 320 px with its quiet zone, a code a phone reads off a screen at arm's length. A longer plan gets a
# code a day, each as large as its day needs
ONE_CODE_VERSION = 20
DAY_LABEL = "Day {} of {}"


def fingerprint(text):
    """What the window's Copy plan names, so it copies the plan it showed and none other."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def plan_mark(p):
    """One accepted plan told from every other, a rewrite of it too."""
    return fingerprint(json.dumps(p, sort_keys=True))


def plan_folder(store, p):
    """The plan's own folder in HeavySet: its day, and its place among that day's plans sent there, or the next place
    until it is. A rewrite never sent counts for nothing: an agent's own rewrites made one plan "Vitruvian Plan 20 of
    Dec 27 2026" (round 80h)."""
    sent, mark = prefs.heavyset_sent(store, p["start_date"]), plan_mark(p)
    return heavyset.folder(p["start_date"], (sent.index(mark) if mark in sent else len(sent)) + 1)


def built(ctx):
    """(the plan, its routines, the folder's path, the whole text, what is left out) for the plan the tab shows, or
    None."""
    found = verbs_liftosaur.shown(ctx)
    if found is None:
        return None
    p, painted = found
    rows = heavyset.routines(p, painted, profile.exercises())
    path = plan_folder(ctx.store, p)
    return p, rows, path, heavyset.text(rows, path), heavyset.left_out(p, painted)


def codes(rows, path):
    """The texts the codes carry: the whole plan in one while it fits a version 20 code or has one routine, else a
    code a day, each labeled by its day in the plan ("Day 1 of 4"). Of those only the first names the folder: a second
    code that did would make a second one beside it."""
    whole = heavyset.text(rows, path)
    version = qr.version_for(whole.encode("utf-8"))
    if len(rows) == 1 or (version is not None and version <= ONE_CODE_VERSION):
        return [{"label": "", "text": whole}]
    return [
        {"label": DAY_LABEL.format(r["day"], len(rows)), "text": heavyset.routine_text(r, "" if n else path)}
        for n, r in enumerate(rows)
    ]


def steps(rows, carried, path):
    """The steps, every tap by name and numbered without a gap, then where the plan is: for one code, or for a code a
    day, the first one's day by name, as the panel opens on it. With timed work the last number is the switch to turn on
    for each timed exercise. The plan's folder is named as HeavySet lists it, never split across two lines, and no line
    starts with a path's ›."""
    folder = path.removeprefix("/").replace(" ", units.NBSP)
    code, taps = ("the code", [*STEPS]) if len(carried) < 2 else ("Day 1's code", [*STEPS, NEXT_DAYS])
    names = heavyset.timed_names(rows)
    if names:
        which = f"{names[0]}, if it's" if len(names) == 1 else f"each of {heavyset.listed(names)} that's"
        taps.append(TIMED.format(number=len(taps) + 1, names=which))
    return [step.format(code=code, folder=folder).replace(" ›", f"{units.NBSP}›") for step in (*taps, WHERE)]


def _code(entry):
    grid = qr.encode(entry["text"].encode("utf-8"))
    if grid is None:
        return None
    return {"label": entry["label"], "modules": len(grid) + 2 * qr.QUIET, "runs": qr.runs(grid)}


def drawn(carried):
    """(the codes the window paints, "") or, when a text won't fit a code, (no code, the reason)."""
    out = [_code(entry) for entry in carried]
    if None in out:
        return [], TOO_LONG
    return out, ""


def verb_plan_heavyset(ctx, args):
    if args not in ([], ["--qr"]):
        return cli.refuse("usage: plan-heavyset [--qr]")
    found = built(ctx)
    if found is None:
        return cli.refuse(NO_PLAN)
    _, rows, path, text, left = found
    carried = codes(rows, path)
    out = {
        "ok": True,
        "title": TITLE,
        "lead": LEAD,
        "text": text,
        "sha": fingerprint(text),
        "steps": steps(rows, carried, path),
        "no_shortcut": NO_SHORTCUT,
        "another_way": ANOTHER_WAY,
        "upgrade": UPGRADE,
        "privacy": PRIVACY,
        "left_out": left,
        "kept": KEPT,
        "copy": COPY,
        "close": CLOSE,
        "previous": PREVIOUS,
        "next": NEXT,
        "previous_name": PREVIOUS_NAME,
        "next_name": NEXT_NAME,
    }
    if args == ["--qr"]:
        out["codes"], out["too_long"] = drawn(carried)
        out["setup"] = SETUP | {"code": _code({"label": "", "text": SHORTCUT_URL})}
    return out, cli.EXIT_OK


def verb_plan_heavyset_copy(ctx, args):
    """plan-heavyset-copy SHA: the plan's text the window showed on the clipboard, only while the plan still builds
    that text; copied, the plan is sent."""
    if len(args) != 1:
        return cli.refuse("usage: plan-heavyset-copy SHA")
    found = built(ctx)
    if found is None:
        return cli.refuse(NO_PLAN)
    p, _, _, text, _ = found
    if fingerprint(text) != args[0]:
        return cli.refuse(CHANGED)
    out, code = verbs_export.clipboard(ctx, text, {"plan_text": text})
    if code != cli.EXIT_OK:
        return out, code
    prefs.add_heavyset_sent(ctx.store, p["start_date"], plan_mark(p))
    return out | {"said": COPIED}, code


def verb_plan_heavyset_sent(ctx, args):
    """plan-heavyset-sent SHA: the window showed a code of the text it names, so the plan is sent."""
    if len(args) != 1:
        return cli.refuse("usage: plan-heavyset-sent SHA")
    found = built(ctx)
    if found is None:
        return cli.refuse(NO_PLAN)
    p, _, _, text, _ = found
    if fingerprint(text) != args[0]:
        return cli.refuse(NOT_SHOWN)
    prefs.add_heavyset_sent(ctx.store, p["start_date"], plan_mark(p))
    return {"ok": True}, cli.EXIT_OK


VERBS = {
    "plan-heavyset": verb_plan_heavyset,
    "plan-heavyset-copy": verb_plan_heavyset_copy,
    "plan-heavyset-sent": verb_plan_heavyset_sent,
}
