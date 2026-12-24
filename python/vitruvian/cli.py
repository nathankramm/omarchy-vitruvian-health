"""bin/vitruvian: every verb prints one JSON object (§7 CLI verbs).

Global options, anywhere on the line: --data PATH (the widget's dataPath),
--units auto|us|metric (the widget's units setting). `VERB --args-env` takes the verb's arguments from
VITRUVIAN_ARGS, a JSON list of strings: the window's typed text and values never ride on a command line, which any
user on the machine can read, while a process's environment is its owner's alone (round 37, R24-E8)."""

import functools
import json
import os
import sys

from . import (
    agent,
    card,
    checkin,
    checkin_draft,
    clock,
    failure,
    jobs,
    launch,
    prefs,
    store,
    theme,
    trends,
    units,
)

EXIT_OK, EXIT_REFUSED, EXIT_USAGE = 0, 1, 2


class Ctx:
    def __init__(self, env, data_path, units_setting):
        self.env = env
        self.store = store.Store(store.resolve_home(env, data_path), store.chosen(env, data_path))
        self.sys = units.system(env, units_setting)
        self.today = clock.today(env)
        self.now = clock.now(env)

    @functools.cached_property
    def agent(self):
        """The default agent, as Omarchy's defaults name it, read once a run (round 74, #17946): what a run says and
        what it opens are one agent."""
        return agent.default_agent(self.env)

    @functools.cached_property
    def opens(self):
        """That agent as a run names and opens it, with the model of Omarchy's local model and the computer that runs it
        (round 75): looked up once, and only where a question or a launch needs it."""
        return launch.snapshot(self.env, self.agent)


def split_globals(argv):
    opts = {"data": "", "units": "auto"}
    rest = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--data", "--units") and i + 1 < len(argv):
            opts[a[2:]] = argv[i + 1]
            i += 2
            continue
        rest.append(a)
        i += 1
    return opts, rest


# the verb's arguments, out of the command line (R24-E8)
ARGS_ENV = "VITRUVIAN_ARGS"
ARGS_FLAG = "--args-env"


def args_from_env(args, environ):
    """The verb, then the arguments VITRUVIAN_ARGS holds in place of `--args-env`; the variable leaves the environment
    at once, so nothing this run starts (an agent, an import, a browser) inherits it. None when it isn't a list of
    strings."""
    if ARGS_FLAG not in args:
        return args
    raw = environ.pop(ARGS_ENV, None)
    try:
        given = json.loads(raw) if raw is not None else None
    except ValueError:
        given = None
    if not isinstance(given, list) or not all(isinstance(a, str) for a in given):
        return None
    at = args.index(ARGS_FLAG)
    return args[:at] + given + args[at + 1 :]


def refuse(message, **more):
    out = {"ok": False, "error": message}
    out.update(more)
    return out, EXIT_REFUSED


# ---- verbs ------------------------------------------------------------------


FOLDER_IS_A_FILE = (
    "Vitruvian's data folder, {path}, is a file, not a folder. Move the file, or point Data folder in the bar's "
    "settings at a folder."
)


# a folder Vitruvian can't open read as no record and opened first-run setup (round 38, F-5: one copied over with sudo)
FOLDER_UNREADABLE = (
    "Vitruvian can't open its data folder, {path}: its owner or permissions changed. Your record is still there, and "
    "nothing was changed. Make the folder yours again, then reopen Vitruvian."
)


def _folder_problem(ctx):
    """The line for a Data folder that is a file, or one Vitruvian can't open; else "". A record it can't read fails as
    the engine's own failure, naming the cause and engine.log (round 26, D242)."""
    path = ctx.store.path
    shown = store.shown_path(ctx.env, path)
    # a Data folder that is a file read as an empty record and onboarding (round 30, F-7): the window says what it is
    if os.path.lexists(path) and not os.path.isdir(path):
        return FOLDER_IS_A_FILE.format(path=shown)
    if os.path.isdir(path) and not os.access(path, os.R_OK | os.W_OK | os.X_OK):
        return FOLDER_UNREADABLE.format(path=shown)
    return ""


def verb_card(ctx, args):
    from . import extras, intake, verbs_add

    problem = _folder_problem(ctx)
    if problem:
        return {"ok": False, "error": problem, "failure": {"kind": "data folder", "log": ""}}, EXIT_REFUSED
    jobs.tidy(ctx.store)
    jobs.sweep(ctx.store)
    verbs_add.sweep_copies(ctx.store)
    intake.put_back_review(ctx.store)

    extra = extras.gather(ctx)
    built, view = card.build(ctx.store, ctx.env, ctx.sys, ctx.today, ctx.now, extra)
    extras.decorate(ctx, built, view, extra)
    return units.keep_together(built), EXIT_OK


def load_payload(arg):
    """A JSON string, or @path to a JSON file."""
    if arg.startswith("@"):
        with open(arg[1:], encoding="utf-8") as f:
            return json.load(f)
    return json.loads(arg)


def verb_checkin_save(ctx, args):
    if len(args) != 1:
        return refuse("usage: checkin-save <json>")
    try:
        payload = load_payload(args[0])
    except (OSError, ValueError):
        return refuse("not valid JSON")
    if not isinstance(payload, dict):
        return refuse("not a JSON object")
    source = payload.get("source", "checkin")
    if source not in checkin.CHECKIN_SOURCES:
        return refuse("source must be checkin or onboarding")
    if payload.get("dry_run"):
        # checked under the day it will be saved under, so its question and the answer to it are about that day
        evaluations, error = _evaluate_days(ctx, payload)
        saved = []
    else:
        # read, saved and the draft on disk let go in one hold of the lock: a close's own save waits for it (round 36)
        with ctx.store.locked():
            evaluations, error = _evaluate_days(ctx, payload)
            saved = [] if error else _save_checkin(ctx, evaluations, source, payload)
    if error:
        return refuse(error)
    results = {
        mid: {k: res[k] for k in ("status", "reason", "text", "choices") if k in res}
        for evaluation in evaluations
        for mid, res in evaluation["results"].items()
    }
    ok = all(r["status"] == "ok" for r in results.values())
    return {"ok": ok, "date": evaluations[-1]["date"], "results": results, "saved": saved}, EXIT_OK


def _evaluate_days(ctx, payload):
    """The save's values by the day each was taken: a reading a draft carried from an earlier day keeps it (round 40,
    M3), alone in the save too (round 42, B2: one group was evaluated under today), and the rest take the draft's own
    day, as its leave does; with no draft, one evaluation as before."""
    values = payload.get("values")
    if not isinstance(payload.get("draft_id"), str) or not isinstance(values, dict) or not values:
        entries, _ = ctx.store.read_index()
        evaluation, error = checkin.evaluate(payload, card.Record(entries, ctx.today), ctx.sys, ctx.today)
        return ([evaluation] if evaluation else []), error
    base = (
        str(payload["date"])
        if payload.get("date")
        else checkin_draft.own_day(ctx.store, payload["draft_id"], ctx.today)
    )
    groups = checkin_draft.window_groups(ctx.store, payload["draft_id"], values, base, ctx.today)
    return checkin_draft.evaluate_days(ctx, {k: v for k, v in payload.items() if k != "date"}, groups)


def _save_checkin(ctx, evaluations, source, payload):
    new = [e for evaluation in evaluations for e in checkin.entries_for(evaluation, source, ctx.now)]
    # under its draft's id: a leave of that draft after a save cut before its second write saves nothing again (B-5)
    for e in new if isinstance(payload.get("draft_id"), str) else []:
        e["draft"] = payload["draft_id"]
    ctx.store.append_index(new, held=True)
    prefs.forget_test_choices(ctx.store)
    saved = [e["metric"] for e in new]
    asked = sum(len(evaluation["results"]) for evaluation in evaluations)
    if isinstance(payload.get("draft_id"), str) and len(saved) == asked:
        checkin_draft.saved(ctx.store, payload["draft_id"])
    elif isinstance(payload.get("draft_id"), str) and saved:
        checkin_draft.saved_some(ctx.store, payload["draft_id"], saved)
    return saved


CHECKIN_DRAFT_USAGE = "usage: checkin-draft keep|leave|seen <json>"


def verb_checkin_draft(ctx, args):
    """The check-in outside the window (round 36, H1): keep its draft, leave it (save it, as Esc does), or take
    down the notice that said what a leave saved."""
    if len(args) != 2 or args[0] not in ("keep", "leave", "seen"):
        return refuse(CHECKIN_DRAFT_USAGE)
    try:
        payload = load_payload(args[1])
    except (OSError, ValueError):
        return refuse("not valid JSON")
    if not isinstance(payload, dict):
        return refuse("not a JSON object")
    if args[0] == "seen":
        if not isinstance(payload.get("notice"), int):
            return refuse(CHECKIN_DRAFT_USAGE)
        return {"ok": checkin_draft.seen(ctx.store, payload["notice"])}, EXIT_OK
    draft_id, draft = payload.get("id"), payload.get("draft")
    if not isinstance(draft_id, str) or not draft_id or (draft is not None and not isinstance(draft, dict)):
        return refuse("a draft needs its id, and the draft an object")
    if args[0] == "keep":
        if draft is None:
            return refuse("keep needs the draft")
        return {"ok": checkin_draft.keep(ctx, draft_id, draft)}, EXIT_OK
    return checkin_draft.leave(ctx, draft_id, draft), EXIT_OK


def verb_log_weight(ctx, args):
    confirm = "--confirm" in args
    args = [a for a in args if a != "--confirm"]
    if not args or len(args) > 2:
        return refuse("usage: log-weight <value> [unit] [--confirm]")
    unit = args[1] if len(args) == 2 else units.mass_unit(ctx.sys)
    # the number and unit on this command line are the reading confirmed, and nothing else (round 42, B1)
    reading = {"readings": [args[0]], "unit": unit}
    confirmed = [checkin.confirmation("weight", reading, ctx.today)] if confirm else []
    payload = {"values": {"weight": reading}, "confirm": confirmed}
    entries, _ = ctx.store.read_index()
    record = card.Record(entries, ctx.today)
    evaluation, error = checkin.evaluate(payload, record, ctx.sys, ctx.today)
    if error:
        return refuse(error)
    res = evaluation["results"]["weight"]
    if res["status"] != "ok":
        out = {"ok": False, "status": res["status"], "reason": res.get("reason", "")}
        return out | ({"choices": res["choices"]} if "choices" in res else {}), EXIT_OK
    ctx.store.append_index(checkin.entries_for(evaluation, "quick", ctx.now))
    prefs.forget_test_choices(ctx.store)
    entries, _ = ctx.store.read_index()
    shown = trends.weight_shown(card.Record(entries, ctx.today), ctx.today)
    label = "7-day average" if shown["kind"] == "mean7" else "Latest"
    text = f"{label} {units.mass_text(shown['kg'], ctx.sys)}"
    return {"ok": True, "status": "ok", "text": text, "saved": f"Saved \u00b7 {text}"}, EXIT_OK


def verb_theme(ctx, args):
    """The theme's colors alone (D204): reads the theme files, never the data folder, so the
    window has its yellow even when the card fails (D68), and what to watch to re-ask (D77)."""
    out = theme.palette(ctx.env)
    out["watch"] = theme.watch_paths(ctx.env)
    out["ok"] = True
    return out, EXIT_OK


def verb_setup_finished(ctx, args):
    """The first run's last step reached (round 35, G-4): Body stops offering "Finish setup ›"."""
    prefs.finish_setup(ctx.store)
    return {"ok": True}, EXIT_OK


def verb_zoom(ctx, args):
    """Ctrl + and Ctrl − in the window (round 32): one step in or out, or back to 100%, in Vitruvian's own settings."""
    if args not in (["in"], ["out"], ["reset"]) and not (len(args) == 2 and args[0] == "set" and args[1].isdigit()):
        return refuse("usage: zoom in|out|reset|set <percent>")
    if args[0] == "set":
        if int(args[1]) not in prefs.ZOOMS:
            return refuse("usage: zoom set <percent>, one of " + ", ".join(map(str, prefs.ZOOMS)))
        args = [args[1]]
    percent = prefs.zoom_step(ctx.store, args[0])
    return {"ok": True, "zoom": percent / 100}, EXIT_OK


def verb_open_folder(ctx, args):
    return {"ok": True, "path": ctx.store.path, "exists": ctx.store.exists()}, EXIT_OK


DELETED = "Everything Vitruvian kept is deleted."
# the agent's own history is outside the folder, and outside Vitruvian's reach (round 25, review #18)
AGENT_HISTORY = (
    "Your agent keeps its own history of what it read (Claude Code in ~/.claude/projects, file-history, paste-cache "
    "and history.jsonl); Vitruvian can't delete it."
)
IMPORT_RUNNING = "An import is running. Stop it, or Delete everything when it finishes."


def _backups_line(backups, env):
    """ "2 backups of your record stay: … in ~/Documents. …": every backup Delete everything found, by name and
    folder (round 35, M11: the line said everything was deleted while they stayed)."""
    if not backups:
        return ""
    by_folder = {}
    for b in backups:
        by_folder.setdefault(store.shown_path(env, os.path.dirname(b["path"])), []).append(b["name"])
    where = "; ".join(f"{', '.join(names)} in {folder}" for folder, names in by_folder.items())
    word = "A backup of your record stays" if len(backups) == 1 else f"{len(backups)} backups of your record stay"
    return f"{word}: {where}. {BACKUPS_STAY}"


BACKUPS_STAY = "Anyone with one can read your record: delete it yourself if you no longer want it."


def _what_stays(ctx, result, backups=()):
    """What Delete everything leaves, said plainly, and the folder to open: the saved PDFs and pages first, then the
    backups it found, then anything else in the data folder (round 25, review #16; round 35, M11)."""
    from . import verbs_export

    exports = verbs_export.export_folder(ctx)
    lines, open_at = [], ""
    if os.path.isdir(exports) and os.listdir(exports) and not exports.startswith(ctx.store.path + os.sep):
        lines.append(f"Your saved PDFs and pages stay in {store.shown_path(ctx.env, exports)}.")
        open_at = exports
    left = len(os.listdir(ctx.store.path)) if not result["folder_removed"] and ctx.store.exists() else 0
    if left:
        word = "file stays" if left == 1 else "files stay"
        lines.append(f"{left} other {word} in the data folder, {store.shown_path(ctx.env, ctx.store.path)}.")
        open_at = open_at or ctx.store.path
    if backups:
        lines.append(_backups_line(backups, ctx.env))
        open_at = open_at or os.path.dirname(backups[0]["path"])
    return " ".join([DELETED if not lines else "Vitruvian's own files are deleted.", *lines, AGENT_HISTORY]), open_at


# a terminal left open once its job is done: a reply there writes into the folder again (round 33, E-6)
AGENT_RUNNING = "Your agent's terminal is still open, and it may still write here. Close it, then Delete everything."


# what was typed is the engine's to read, and anything but "delete" says so (round 40, G-7: "Delete" and Enter did
# nothing and said nothing)
NOT_DELETE = 'Type "delete" in lowercase to delete everything. Nothing was deleted.'


def verb_delete_all(ctx, args):
    if len(args) == 2 and args[0] == "--confirm" and args[1].strip() != "delete":
        return refuse(NOT_DELETE)
    if len(args) != 2 or args[0] != "--confirm":
        return refuse("usage: delete-all --confirm delete")
    if ctx.store.exists() and jobs.importing(ctx.store):
        return refuse(IMPORT_RUNNING)
    # an agent still reading or writing would recreate the folder when it writes (round 28, review B7); one whose run
    # is gone writes nothing (round 38, B-3)
    waiting = jobs.waiting_line(ctx.store, "Delete everything") if ctx.store.exists() else ""
    if waiting:
        return refuse(waiting)
    if ctx.store.exists() and jobs.agent_open(ctx.store):
        return refuse(AGENT_RUNNING)
    from . import backup

    # found before the folder goes: its sample or test exports folder may hold them
    backups = backup.found(ctx)
    from . import verbs_export

    verbs_export.sweep_every_base(older_than=0, store_path=ctx.store.path)
    result = ctx.store.delete_all()
    backups = [b for b in backups if os.path.isfile(b["path"])]
    result["text"], result["open"] = _what_stays(ctx, result, backups)
    result["ok"] = True
    return result, EXIT_OK


VERBS = {
    "card": verb_card,
    "checkin-save": verb_checkin_save,
    "checkin-draft": verb_checkin_draft,
    "log-weight": verb_log_weight,
    "open-folder": verb_open_folder,
    "theme": verb_theme,
    "delete-all": verb_delete_all,
    "zoom": verb_zoom,
    "setup-finished": verb_setup_finished,
}


def verbs():
    """Every verb: these, then the Add, Coach, Ask and export phases' own."""
    from . import (
        ask_setup,
        backup,
        verbs_add,
        verbs_ask,
        verbs_coach,
        verbs_export,
        verbs_heavyset,
        verbs_liftosaur,
        workout_apps,
    )

    phases = (verbs_add, verbs_coach, verbs_ask, ask_setup, verbs_export, workout_apps, verbs_liftosaur, verbs_heavyset)
    phases += (backup,)
    return {**VERBS, **{verb: run for phase in phases for verb, run in phase.VERBS.items()}}


def main(argv):
    os.umask(0o077)
    opts, args = split_globals(argv)
    args = args_from_env(args, os.environ)
    table = verbs()
    if args is None:
        print(json.dumps({"ok": False, "error": f"{ARGS_FLAG} needs {ARGS_ENV}: a JSON list of strings"}))
        return EXIT_USAGE
    if not args or args[0] not in table:
        print(json.dumps({"ok": False, "error": "unknown verb", "verbs": sorted(table)}))
        return EXIT_USAGE
    ctx = Ctx(os.environ, opts["data"], opts["units"])
    # a print's scratch folder holds the record as a page: one whose run was killed goes at the next run, whatever its
    # verb (round 56, item 21)
    from . import verbs_export

    verbs_export.sweep_every_base()
    try:
        # a restore a stop interrupted is finished, or dropped, before anything reads the record
        from . import backup

        backup.finish(ctx.store)
        # an agent's run may change only what its job needs (round 70)
        from . import agent_writes

        result, code = agent_writes.refused(args[0]) or table[args[0]](ctx, args[1:])
    except Exception as e:  # noqa: BLE001  (any failure names its kind and its log, round 26, review #20)
        result, code = failure.verb_failed(ctx.env, ctx.store, args[0], e)
    sys.stdout.write(json.dumps(result, ensure_ascii=False, sort_keys=True) + "\n")
    return code
