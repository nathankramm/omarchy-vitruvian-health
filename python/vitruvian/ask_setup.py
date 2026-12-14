"""The one write Ask your agent may make (round 70): Your setup's days a week and which days, after the person's yes in
its chat, only from the run of the Ask the window opened and only while it runs. The window says so under its header
with Undo, which puts back exactly what was there."""

from . import cli, jobs, launch, profile, runs, weekdays
from .clock import iso

FILE = "setup-change.json"
FORMAT = 1
USAGE = "usage: ask-set-days DAYS [--weekdays mon,tue,…]"

# who may call it, said to whoever is refused
NOT_ASK = (
    "Only Ask your agent, opened from Vitruvian's window, can change your training days. You can change them in "
    "Your setup on the Plan tab."
)
PLAN_RUN = "Make a plan doesn't change Your setup. Ask your agent can change your training days after you say yes."
ENDED = "This Ask has ended, so it can't change Your setup. Open Ask your agent again from Vitruvian's window."
NO_SETUP = "Your setup isn't saved yet. Save it on the Plan tab first."
BAD_DAYS = "Days a week must be a whole number from 1 to 7."
SAME = "Your setup already trains {days}."
# the agent's next step, in the result it reads
SAVED = "Your setup now trains {days}. Run plan-brief, write the plan and run plan-check until it passes."

# the window's line and its answers
TITLE = "Your agent changed Your setup:"
UNDO = "Undo"
KEEP = "Keep"
UNDONE = "Your setup is back to {days}."
NOTHING = "There's no change to undo now."
WINDOW_ONLY = "Only you can answer this, in Vitruvian's window."


def caller(store):
    """Whose run this verb came from: "ask" (the open Ask's), "ended" (an earlier Ask's), "plan" (Make a plan's),
    "agent" (another agent run) or "" (none: a terminal, or the window)."""
    marked = runs.marked_id(launch.REQUEST_MARK)
    if not marked:
        return ""
    ask = store.read_json(jobs.ASK_FILE)
    ask = ask if isinstance(ask, dict) else {}
    if ask.get("request_id") == marked:
        return "ask"
    if marked in (ask.get("ended") or []):
        return "ended"
    req = store.read_json("request.json")
    if isinstance(req, dict) and req.get("request_id") == marked and req.get("kind") == "coach":
        return "plan"
    return "agent"


REFUSED = {"": NOT_ASK, "agent": NOT_ASK, "ended": ENDED, "plan": PLAN_RUN}


def _days(saved):
    return {"days_per_week": saved.get("days_per_week"), "weekdays": list(weekdays.saved(saved) or [])}


def _parsed(args):
    """(days, the weekdays as typed or None, error)."""
    days, typed = None, None
    rest = list(args)
    if "--weekdays" in rest:
        i = rest.index("--weekdays")
        if i + 1 >= len(rest):
            return None, None, USAGE
        typed = [w.strip() for w in rest[i + 1].split(",") if w.strip()]
        rest = rest[:i] + rest[i + 2 :]
    if len(rest) != 1:
        return None, None, USAGE
    if not rest[0].isdigit() or not 1 <= int(rest[0]) <= 7:
        return None, None, BAD_DAYS
    days = int(rest[0])
    return days, typed, ""


def verb_ask_set_days(ctx, args):
    """ask-set-days DAYS [--weekdays mon,tue,…]: Your setup's days a week, and which days or none, and nothing else.
    The values before stay beside it, so the window's Undo puts them back exactly."""
    who = caller(ctx.store)
    if who != "ask":
        return cli.refuse(REFUSED[who])
    days, typed, error = _parsed(args)
    if error:
        return cli.refuse(error)
    stored, errors = weekdays.check(typed or [], days)
    if errors:
        return cli.refuse(errors[0])
    after = {"days_per_week": days, "weekdays": stored}
    with ctx.store.locked():
        saved = profile.load(ctx.store)
        raw = ctx.store.read_json(profile.FILE)
        if not saved or not isinstance(raw, dict):
            return cli.refuse(NO_SETUP)
        before = _days(saved)
        if before == after:
            return {"ok": True, "changed": False, "text": SAME.format(days=profile.days_text(after))}, cli.EXIT_OK
        pending = shown(ctx.store)
        changed = {k: x for k, x in raw.items() if k not in ("weekdays", "saved_at")} | {"days_per_week": days}
        profile.save(ctx.store, changed | ({"weekdays": stored} if stored else {}), ctx.now)
        note = {
            "format": FORMAT,
            "request_id": runs.marked_id(launch.REQUEST_MARK),
            "at": iso(ctx.now),
            # a second change in the same Ask keeps the first one's values before: Undo goes back past both
            "before": pending["before"] if pending else before,
            "after": after,
        }
        ctx.store.write_json(FILE, note)
    return {"ok": True, "changed": True, "text": SAVED.format(days=profile.days_text(after))}, cli.EXIT_OK


def shown(store):
    """The change the window shows, or None: not yet answered, Your setup still as the agent left it, and no plan
    passed since (the plan it was made for came, so the line's work is done)."""
    note = store.read_json(FILE)
    if not isinstance(note, dict) or note.get("format") != FORMAT or note.get("ended"):
        return None
    if not isinstance(note.get("before"), dict) or not isinstance(note.get("after"), dict):
        return None
    saved = profile.load(store)
    if not saved or _days(saved) != note["after"]:
        return None
    changed_at = store.mtime(FILE)
    if changed_at is None or jobs.passed_since(store, changed_at):
        return None
    return note


def line(store):
    """The card's `setup_change`: {title, details, text, undo, keep} while the window shows the change, else None."""
    note = shown(store)
    if note is None:
        return None
    details = profile.days_text(note["after"]) + "."
    return {"title": TITLE, "details": details, "text": f"{TITLE} {details}", "undo": UNDO, "keep": KEEP}


def _window(ctx):
    return runs.from_window(ctx.env) and not runs.under(launch.REQUEST_MARK)


def verb_setup_undo(ctx, args):
    """Undo on the line: the days and which days as they were before the agent's change; the plan is left as it is."""
    if args:
        return cli.refuse("usage: setup-undo")
    if not _window(ctx):
        return cli.refuse(WINDOW_ONLY)
    with ctx.store.locked():
        note = shown(ctx.store)
        raw = ctx.store.read_json(profile.FILE)
        if note is None or not isinstance(raw, dict):
            return cli.refuse(NOTHING)
        before = note["before"]
        back = {k: x for k, x in raw.items() if k not in ("weekdays", "saved_at")}
        back["days_per_week"] = before["days_per_week"]
        profile.save(ctx.store, back | ({"weekdays": before["weekdays"]} if before["weekdays"] else {}), ctx.now)
        ctx.store.write_json(FILE, {**note, "ended": "undone", "ended_at": iso(ctx.now)})
    return {"ok": True, "text": UNDONE.format(days=profile.days_text(before))}, cli.EXIT_OK


def verb_setup_keep(ctx, args):
    """Keep on the line: the change stays, and the line goes."""
    if args:
        return cli.refuse("usage: setup-keep")
    if not _window(ctx):
        return cli.refuse(WINDOW_ONLY)
    with ctx.store.locked():
        note = shown(ctx.store)
        if note is None:
            return {"ok": True, "text": ""}, cli.EXIT_OK
        ctx.store.write_json(FILE, {**note, "ended": "kept", "ended_at": iso(ctx.now)})
    return {"ok": True, "text": ""}, cli.EXIT_OK


VERBS = {"ask-set-days": verb_ask_set_days, "setup-undo": verb_setup_undo, "setup-keep": verb_setup_keep}
