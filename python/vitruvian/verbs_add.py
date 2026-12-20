"""The Add verbs (§7): add, proposal-check, approve, drop, fix-row, date-order, view-doc,
import-apple-health, import-health-connect, import-whoop, import-health-auto-export, recent-docs, readers, reader-set,
local-watch."""

import hashlib
import json
import os
import posixpath
import re
import secrets
import shutil
import signal
import subprocess
import threading
import time
import zipfile

from . import (
    agent,
    apple_health,
    archives,
    backup,
    change_check,
    changelog,
    cli,
    clock,
    consent,
    date_order,
    failure,
    health_auto_export,
    health_connect,
    held_imports,
    hrv,
    import_runs,
    imports,
    intake,
    jobs,
    launch,
    local_offer,
    local_watch,
    local_words,
    localmodel,
    notices,
    parse,
    prefs,
    proposal,
    runs,
    units,
    unzip,
    views_add,
    whoop,
)
from . import reader as reader_mod
from . import store as store_mod
from .clock import iso
from .record import Record, gone
from .store import new_id

# any health document: a PDF, an image or photo of paper, text, many pages (D132)
DOC_TYPES = (".pdf", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".txt", ".md", ".csv")
# the exports the engine reads itself, never the agent (D140); Health Auto Export's JSON, loose or zipped (round 77)
EXPORTS = (
    (apple_health, health_connect, whoop, health_auto_export)
    if health_connect.ENABLED
    else (apple_health, whoop, health_auto_export)
)


# a link is added as the file it points to, which may be any file at all (round 30, D1-13): never followed
LINK = "That is a link to a file, not the file. Add the file it points to."
LINK_WHY = "it is a link, not the file"
NOT_READ = "Vitruvian cannot read that file type. It reads PDF, PNG, JPG, WebP, GIF, TXT, MD, CSV and ZIP files."
# a typed note (D138): one line or a short paragraph
MAX_TYPED_CHARS = 2000
NOT_WAITING = "Nothing from that document waits to be checked."
# a second Add while values of the last wait (round 64: rare, since only a flagged value waits)
KEEP_FIRST = "Keep or drop the values waiting in Records first."
# ✓ on a value that can't be kept as it reads: it is corrected, or dropped
CORRECT_FIRST = "Correct that value first: it can't be kept as it reads."
# two jobs never overlap: a plan's brief would no longer match, and both would write one file (M-102)
PLAN_FIRST = "Wait for your agent to finish your plan first."
# one Add at a time: a second would take request.json from the first, whose values could be saved under it (review #1)
ADD_FIRST = "Your agent is still reading {name}. Add this when it finishes."
# a proposal-check run for an Add the window stopped waiting for, after another Add went (review #1)
WINDOW_ONLY = "Only the window keeps a value there. Your agent proposes; the person keeps or drops it in Records."
LATE = "This proposal answers an earlier Add, and Vitruvian stopped waiting for it. Nothing was saved; add it again."


def verb_add(ctx, args):
    if len(args) != 1:
        return cli.refuse("usage: add <file>")
    path = os.path.abspath(os.path.expanduser(args[0]))
    if os.path.islink(path):
        return cli.refuse(LINK)
    if not os.path.isfile(path):
        return cli.refuse("Vitruvian could not find that file. Pick it again.")
    if path.lower().endswith(".zip"):
        return _add_zip(ctx, path)
    # Health Auto Export's JSON, whatever its name: read here, never sent (round 77)
    if health_auto_export.is_export(path):
        return _add_export(ctx, path, health_auto_export)
    if path.lower().endswith(views_add.HEIC):
        return cli.refuse("This is an iPhone photo (HEIC). " + views_add.HEIC_WAY)
    if not path.lower().endswith(DOC_TYPES):
        return cli.refuse(NOT_READ)
    if whoop.is_own(path):
        return cli.refuse(WHOOP_FILE.format(name=unzip.safe_name(os.path.basename(path))))
    if too_large(path):
        return cli.refuse(TOO_LARGE)
    blocked = _send_blocked(ctx)
    if blocked:
        return blocked
    sha, rel = ctx.store.copy_doc(path)
    # the name as data, never a path or a command (round 26, review D2)
    return _send(ctx, sha, rel, unzip.safe_name(os.path.basename(path)))


def _reader_flags(ctx, args, first=1):
    """An Add's own flags after its first argument, kept on ctx for its send. `--reader` is the reader the window's
    question named, `--agent` the agent it named for a hosted read (round 73, #17946), and `--local-model` the local
    model it named, with the computer that runs it (round 75); `--anyway` and `--instead` are the memory question's
    answers, read anyway or with the agent it names instead (round 64). A file the window passes is an absolute path,
    never a flag, and the first argument (typed text too) is never read as one."""
    rest, reading = args[:first], {"asked": "", "agent": None, "model": None, "anyway": False, "instead": False}
    i = first
    while i < len(args):
        flag = args[i]
        if flag in SWITCHES:
            reading[SWITCHES[flag]] = True
            i += 1
        elif flag in NAMING and i + 1 < len(args):
            reading[NAMING[flag]] = args[i + 1]
            i += 2
        else:
            rest.append(flag)
            i += 1
    ctx.reading = reading
    return rest


SWITCHES = {"--anyway": "anyway", "--instead": "instead"}
NAMING = {"--reader": "asked", "--agent": "agent", "--local-model": "model"}


HOW_USAGE = (
    "usage: {verb} … [--reader agent --agent AGENT [--local-model MODEL] [--instead] | --reader local --local-model "
    "MODEL [--anyway] | --reader import]"
)


def _flags_wrong(reading, files):
    """Flags no question passes: a hosted read with no agent named, an agent with no hosted read, the local model with
    no model named, an export named for typed text."""
    named = reading["asked"]
    if named and named not in reader_mod.NAMED:
        return True
    # a hosted read names its agent, and only a hosted read does
    if (named == reader_mod.AGENT) != (reading["agent"] is not None):
        return True
    # the local model, chosen here or the default agent, is named with its model, and nothing else is (round 75)
    if (named == reader_mod.LOCAL or consent.is_local(reading["agent"])) != (reading["model"] is not None):
        return True
    if named == reader_mod.IMPORT and not files:
        return True
    if reading["instead"] and named != reader_mod.AGENT:
        return True
    return reading["anyway"] and named not in ("", reader_mod.LOCAL)


def _asked_for(ctx, paths):
    """The refusal of a question's answer whose reader isn't the one that would read now, or None: nothing is read
    (round 73, #17946: a document the question said stays here went to the hosted agent chosen while it was open). An
    Add typed in a terminal names none, and the reader chosen reads it."""
    named = ctx.reading["asked"]
    if not named:
        return None
    if named == reader_mod.IMPORT:
        changed = next((p for p in paths if not _is_export_file(p)), None)
        name = unzip.safe_name(os.path.basename(changed or ""))
        return cli.refuse(reader_mod.NOT_AN_EXPORT.format(name=name)) if changed else None
    said = reader_mod.changed(ctx.store, ctx.agent, named, ctx.reading["agent"], ctx.reading["instead"])
    return cli.refuse(said) if said else _model_changed(ctx)


def _model_changed(ctx):
    """The refusal of an answer about the local model when the model, or the computer that runs it, isn't the one that
    would read now, or None (round 75, #17946): nothing is read, and the window asks again naming the one it is now."""
    asked = ctx.reading["model"]
    if asked is None:
        return None
    reading = _how(ctx)
    if reading["how"] == reader_mod.LOCAL and reading["row"] is None:
        return _model_gone(ctx)
    return cli.refuse(consent.LOCAL_CHANGED, ask_again=True) if _opens(ctx).model != asked else None


def _model_gone(ctx):
    return cli.refuse(reader_mod.GONE.format(agent=reader_mod.who(ctx.agent)))


def _is_export_file(given):
    path = os.path.abspath(os.path.expanduser(given))
    if os.path.islink(path) or not os.path.isfile(path):
        return False
    return export_reader(path) is not None


def _reading(verb, name, files=True):
    """The verb, its reader's flags read and its question's reader checked first."""

    def run(ctx, args):
        rest = _reader_flags(ctx, args)
        if _flags_wrong(ctx.reading, files):
            return cli.refuse(HOW_USAGE.format(verb=name))
        return _asked_for(ctx, rest if files else []) or verb(ctx, rest)

    return run


def _how(ctx):
    """(reader, model row) for this Add, read once: the local model's list is a process of its own."""
    reading = getattr(ctx, "reading", None) or {"asked": "", "anyway": False}
    if "how" not in reading:
        reading["how"], reading["row"] = reader_mod.chosen(ctx.env, ctx.store, ctx.agent, reading["asked"])
        ctx.reading = reading
    return reading


def _opens(ctx):
    """The agent this Add opens: the default, or the local model chosen, by its own name (round 74, #17946)."""
    row = _how(ctx)["row"]
    return _local(row) if row else ctx.opens


def _local(row):
    """The local model chosen as an Add opens it: its model, the computer that runs it, and its name (round 75)."""
    return launch.Snapshot(launch.LOCAL, row["id"], localmodel.name(row))


def _cannot_open(ctx):
    missing = launch.no_agent(ctx.env, _opens(ctx))
    return (missing, cli.EXIT_REFUSED) if missing else None


def _local_blocked(ctx):
    """A local read with no model left is refused, nothing sent elsewhere in its place; short of memory, it warns
    with both numbers and two ways on (round 64: warn, never block)."""
    reading = _how(ctx)
    if reading["row"] is None:
        return _model_gone(ctx)
    missing = _cannot_open(ctx)
    if missing:
        return missing
    ask = None if reading["anyway"] else reader_mod.memory_ask(ctx.env, reading["row"], ctx.opens)
    return cli.refuse(ask["text"], memory_ask=ask) if ask else None


def _send_blocked(ctx):
    # a late answer to an Add the person stopped waiting for is nothing to finish first (round 35, F-2)
    if jobs.stopped(ctx.store):
        ctx.store.remove("proposal.json")
    if jobs.plan_writing(ctx.store):
        return cli.refuse(jobs.waiting_line(ctx.store, "Add this") if jobs.unwatched(ctx.store) else PLAN_FIRST)
    if jobs.adding(ctx.store):
        return cli.refuse(ADD_FIRST.format(name=jobs.document_name(jobs.read_request(ctx.store))))
    # a reply with nothing left to check (from before round 64, when Review's Done took it) waits for nothing
    if ctx.store.has("proposal.json"):
        _archive_if_done(ctx)
    if ctx.store.has("proposal.json"):
        return cli.refuse(KEEP_FIRST)
    if _how(ctx)["how"] == reader_mod.LOCAL:
        return _local_blocked(ctx)
    return _cannot_open(ctx)


def typed_name(ctx):
    """The typed note's name in Records: "Typed note · Oct 31, 2026"."""
    return "Typed note \u00b7 " + units.date_text(ctx.today, ctx.sys)


HERE = "It reads all of it here, and nothing leaves this computer."


def verb_add_ask(ctx, args):
    """add-ask <file>...: what a drop would do, asked before it does it (round 35, M12: a file dropped anywhere on the
    window went to the agent at once, and what leaves the computer can't be taken back). Starts nothing."""
    if not args:
        return cli.refuse("usage: add-ask <file>...")
    paths = [os.path.abspath(os.path.expanduser(a)) for a in args]
    if len(paths) > 1:
        return _asked_several(ctx, paths)
    names = [unzip.safe_name(os.path.basename(p)) for p in paths]
    said = names[0]
    exports = [p for p in paths if _is_export_file(p)]
    if len(exports) == len(paths) == 1:
        details = "Vitruvian reads this export itself: the file never goes to your agent."
        return _asked(ctx, reader_mod.IMPORT, f"Import {said}?", details, "Import"), cli.EXIT_OK
    how, row = reader_mod.chosen(ctx.env, ctx.store, ctx.agent)
    # the local model chosen and gone since: said now, never a question naming a reader the person didn't choose, whose
    # answer would be refused (round 73)
    if how == reader_mod.LOCAL and row is None:
        return _model_gone(ctx)
    if how == reader_mod.LOCAL:
        opens = _local(row)
        goes = local_words.goes(opens.model, "It goes" if len(names) == 1 else "They go")
        title, details = f"Read {said} with {opens.full}?", goes if opens.host else HERE
        return _asked(ctx, how, title, details, local_words.button(opens.model, opens.title), row), cli.EXIT_OK
    opens = ctx.opens
    # no question names a local model that isn't there (round 75)
    missing = launch.no_model(opens)
    if missing:
        return missing, cli.EXIT_REFUSED
    who = opens.name if opens.line else "your agent"
    reads = f"{consent.capital(who)} reads all of it, including your name and anything else on it."
    # who else receives it, as Ask your agent and Make a plan say it (round 69)
    details = f"{reads} {consent.receives(opens)}" if opens.line else reads
    to = opens.full if opens.line else who
    return _asked(ctx, reader_mod.AGENT, f"Send {said} to {to}?", details, "Send to your agent"), cli.EXIT_OK


def _asked_several(ctx, paths):
    """Several files (round 78, item 106): one question listing every file and where it goes, an export read on this
    computer and a document to the reader named, or why it won't be added; Add or Cancel, and nothing before Add. Its
    answer adds the files it lists as going somewhere (`paths`), never the rest."""
    docs, exports, not_added = _sort_dropped(paths)
    going = [path for path, _reader in exports] + docs
    if not going:
        return cli.refuse(_not_added_text(not_added), not_added=not_added)
    reader, row, goes, details = reader_mod.IMPORT, None, "", EXPORTS_HERE
    if docs:
        reader, row = reader_mod.chosen(ctx.env, ctx.store, ctx.agent)
        if reader == reader_mod.LOCAL and row is None:
            return _model_gone(ctx)
        said = _goes_several(ctx, reader, row)
        if "error" in said:
            return said, cli.EXIT_REFUSED
        goes, details = said["goes"], said["details"]
    rows = _rows(paths, {path for path, _reader in exports}, set(docs), not_added, goes)
    count = f"{len(going)} files" if len(going) == len(paths) else f"{len(going)} of {len(paths)} files"
    asked = _asked(ctx, reader, f"Add {count}?", details, "Add", row)
    listed = "; ".join(f"{r['name']}: {r['goes']}" for r in rows)
    return asked | {"files": rows, "paths": going, "text": f"Add {count}? {listed}. {details}"}, cli.EXIT_OK


def _goes_several(ctx, reader, row):
    """Where the documents go, as each file's line says it, and the question's details; or the refusal."""
    if reader == reader_mod.LOCAL:
        opens = _local(row)
        goes = local_words.goes(opens.model, "They go")
        return {"goes": f"read by {opens.full}", "details": goes if opens.host else HERE}
    opens = ctx.opens
    missing = launch.no_model(opens)
    if missing:
        return missing
    who = opens.name if opens.line else "your agent"
    reads = f"{consent.capital(who)} reads all of each document, including your name and anything else on it."
    details = f"{reads} {consent.receives(opens, 'them')}" if opens.line else reads
    # the default agent is Omarchy's local model: its model and the computer that runs it, as every question names it
    if consent.is_local(opens.line):
        return {"goes": f"read by {opens.full}", "details": details}
    return {"goes": f"goes to your agent ({opens.name})" if opens.line else "goes to your agent", "details": details}


def _rows(paths, exports, docs, not_added, goes):
    """Each file, in the order given, and where it goes."""
    left = iter(not_added)
    rows = []
    for given in paths:
        path = os.path.abspath(os.path.expanduser(given))
        name = unzip.safe_name(os.path.basename(path))
        if path in exports:
            rows.append({"name": name, "goes": READ_HERE})
        elif path in docs:
            rows.append({"name": name, "goes": goes})
        else:
            rows.append({"name": name, "goes": "not added: " + next(left)["why"]})
    return rows


def _asked(ctx, reader, title, details, button, row=None):
    """A drop's question as the window asks it (round 70): its first words in bold, then the details, and the whole
    sentence. With it, the reader it names and the flags its answer passes, so that reader reads (round 73, #17946),
    the local model (`row`) by its model and its computer (round 75); the words the window says when the reader changes
    while it is open; and the files whose change can do that, the reader chosen, the default agent and the local model
    Omarchy pins."""
    said = {"title": title, "details": details, "text": f"{title} {details}"}
    kind = "import" if reader == reader_mod.IMPORT else "add"
    named = {"reader": reader, "how": reader_mod.how(ctx.opens, reader, row), "changed": reader_mod.CHANGED}
    return {"ok": True, "kind": kind, **said, "button": button, **named, "watch": _watched(ctx)}


def _watched(ctx):
    """The files whose change changes what Add a document names as its reader: the reader chosen, the default agent and
    the local model Omarchy pins, with the computer that runs it."""
    files = (ctx.store.p(prefs.FILE), agent.defaults_file(ctx.env), localmodel.pin_file(ctx.env))
    return [path for path in files if path]


def verb_add_ask_check(ctx, args):
    """add-ask-check <its flags>: whether a question still open names the reader that would read now, asked when the
    reader chosen, the default agent or the local model pinned changes while it waits. `withdraw` is the line the window
    says in its place, or "", and `ask_again` says to ask about the local model it is now (round 75). Reads nothing,
    starts nothing; an export's question never changes by these."""
    rest = _reader_flags(ctx, args, first=0)
    if rest or not ctx.reading["asked"] or _flags_wrong(ctx.reading, True):
        return cli.refuse(HOW_USAGE.format(verb="add-ask-check"))
    refused = None if ctx.reading["asked"] == reader_mod.IMPORT else _asked_for(ctx, [])
    said = refused[0] if refused else {"error": ""}
    return {"ok": True, "withdraw": said["error"], "ask_again": "ask_again" in said}, cli.EXIT_OK


def verb_add_many(ctx, args):
    """Several files dropped at once (round 26, review D10): the documents go to the agent together, the first export
    to its importer beside them, and the answer says which weren't added and why."""
    if not args:
        return cli.refuse("usage: add-many <file>...")
    if len(args) == 1:
        return verb_add(ctx, args)
    docs, exports, not_added = _sort_dropped(args)
    out = {"ok": True, "kind": "", "not_added": not_added}
    for path, reader in exports[:1]:
        started, code = _add_export(ctx, path, reader)
        if code == cli.EXIT_OK:
            out.update({"kind": "import", "import": started, "name": reader.NAME})
        else:
            not_added.append({"name": unzip.safe_name(os.path.basename(path)), "why": _why(started)})
    if docs:
        sent, code = _send_dropped(ctx, docs)
        if code == cli.EXIT_OK:
            out.update({k: v for k, v in sent.items() if k != "ok"})
        else:
            not_added += [{"name": unzip.safe_name(os.path.basename(p)), "why": _why(sent)} for p in docs]
    out["text"] = _not_added_text(not_added)
    if not out["kind"]:
        return cli.refuse(out["text"] or "Nothing was added.", not_added=not_added)
    return out, cli.EXIT_OK


def _why(refusal):
    return str(refusal.get("error") or "it couldn't be added").rstrip(".")


def _not_added_text(not_added):
    if not not_added:
        return ""
    return "Not added: " + ", ".join(f"{n['name']} ({n['why']})" for n in not_added) + "."


AGENT_FILE_WHY = "an agent's instructions or Vitruvian's own file, never sent to your agent"

# Choose files… and a drop take ten files at a time (round 78, item 106): a list a person can read before anything
# leaves the computer
MOST_FILES = 10
MOST_FILES_WHY = "ten files at a time: add it after these"
READ_HERE = "read on this computer"
EXPORTS_HERE = "Vitruvian reads an export itself: it never goes to your agent."


def _sort_dropped(paths):
    """(documents, [(export, its reader)], [{name, why}]): what each dropped file is."""
    docs, exports, not_added = [], [], []
    for index, given in enumerate(paths):
        path = os.path.abspath(os.path.expanduser(given))
        name = unzip.safe_name(os.path.basename(path))
        is_zip = path.lower().endswith(".zip")
        reader = export_reader(path) if os.path.isfile(path) and not os.path.islink(path) else None
        if index >= MOST_FILES:
            not_added.append({"name": name, "why": MOST_FILES_WHY})
        elif os.path.islink(path):
            not_added.append({"name": name, "why": LINK_WHY})
        elif not os.path.isfile(path):
            not_added.append({"name": name, "why": "Vitruvian could not find it"})
        elif reader is not None and exports:
            not_added.append({"name": name, "why": "one import at a time: add it when this one finishes"})
        elif reader is not None:
            exports.append((path, reader))
        elif is_zip and backup.is_backup(path):
            not_added.append({"name": name, "why": BACKUP_WHY})
        elif is_zip:
            not_added.append({"name": name, "why": "add a zip that isn't an export on its own"})
        elif unzip.SKIPPED.search(name):
            # named as left out, and never in the name Records keeps (round 40, D2-8: "CLAUDE.md" was neither)
            not_added.append({"name": name, "why": AGENT_FILE_WHY})
        elif path.lower().endswith(DOC_TYPES) and whoop.is_own(path):
            not_added.append({"name": name, "why": whoop.OWN_WHY})
        elif path.lower().endswith(DOC_TYPES) and too_large(path):
            not_added.append({"name": name, "why": TOO_LARGE_WHY})
        elif path.lower().endswith(DOC_TYPES):
            docs.append(path)
        else:
            not_added.append({"name": name, "why": "Vitruvian can't read that file type"})
    return docs, exports, not_added


def _send_dropped(ctx, docs):
    """One document goes as Add sends it; several go together, copied into a scratch folder as a zip's are."""
    blocked = _send_blocked(ctx)
    if blocked:
        return blocked
    if len(docs) == 1:
        sha, rel = ctx.store.copy_doc(docs[0])
        return _send(ctx, sha, rel, unzip.safe_name(os.path.basename(docs[0])))
    found = unzip.gathered(docs, ctx.store.p(unzip.FOLDER), stable=jobs.stable_free(ctx.store))
    digest = hashlib.sha256("".join(store_mod.sha256_of(p) for p in docs).encode()).hexdigest()
    names = unzip.safe_name(", ".join(os.path.basename(p) for p in docs))
    return _send(ctx, digest, None, names, found, dropped=True)


def verb_add_text(ctx, args):
    """Or type it (D138): the text is saved as a document and goes through the same intake
    agent, proposal-check and review as any file."""
    if len(args) != 1 or not args[0].strip():
        return cli.refuse("Type what you measured, for example: BP 128/82 this morning.")
    text = args[0].strip()
    if len(text) > MAX_TYPED_CHARS:
        return cli.refuse(f"Keep a typed note under {MAX_TYPED_CHARS:,} characters, or add it as a file.")
    blocked = _send_blocked(ctx)
    if blocked:
        return blocked
    stamped = f"Typed by the user in Vitruvian on {ctx.today.isoformat()}:\n{text}\n"
    sha, rel = ctx.store.save_text_doc(stamped)
    return _send(ctx, sha, rel, typed_name(ctx), typed=True)


def _send(ctx, sha, rel, name, found=None, typed=False, dropped=False):
    """The request the agent reads, and the agent started: one document, or what a zip held (round 26)."""
    doc_path = found.folder if found else ctx.store.p(rel)
    row, opens = _how(ctx)["row"], _opens(ctx)
    request = {
        "format": 1,
        "kind": "add",
        "request_id": new_id(),
        # only the user's own typed note says so: a document's first line can't (round 26, review D3)
        # the file's name stays beside it, in jobs.NAME_FILE: never in what the agent reads (round 37, R24-D2)
        "document": {"sha256": sha, "path": doc_path, "typed": typed},
        "started": iso(ctx.now),
        # its run is watched by the id in its prompt (round 23); Pi's, which a local model opens in, isn't one Vitruvian
        # watches by its command line: the timed wait and Stop waiting
        "watch": launch.watchable(opens.line),
        # every word about this read names the agent it opened, whatever the default is later (round 74), and the local
        # model with the computer that runs it (round 75)
        "agent": opens.line,
        "local_model": opens.model,
        # the computer's own way round for a date like 03/04/2026, from its locale: "" leaves it to Units (round 64)
        "date_order": date_order.computer(ctx.env),
    }
    if row:
        # Omarchy's launcher starts the model when it isn't running; Vitruvian never stops it on its own, only at the
        # person's click, which the window offers once the read ends with the memory the model holds (round 68)
        request["local"] = {"recipe": opens.model, "name": opens.title, "ram_gib": localmodel.peak_gib(row)}
    key = secrets.token_hex(12)
    request["answer_key_sha256"] = proposal.answer_key_hash(key)
    if found:
        request.update({"unpacked": found.folder, "files": found.files, "data": bool(found.data)})
    # read once, now, while the document is here: does it say RMSSD or name a wearable that reports it (round 26)
    files = [os.path.join(found.folder, f) for f in found.files] if found else [doc_path]
    request["document"]["rmssd"] = hrv.named(name, files)
    # asked again once the files are copied, however long that took: an agent gone since gets nothing (round 74)
    missing = _cannot_open(ctx)
    if missing:
        unzip.tidy(found.folder if found else None, ctx.store.p(unzip.FOLDER))
        return missing
    # checked again under the folder's lock as it is written: two Adds started together both passed the first check
    # and both launched (round 30, D1-10)
    with ctx.store.locked():
        if jobs.adding(ctx.store):
            # a refused Add takes its own copy away (round 35, D1-3: up to 1 GB stayed)
            unzip.tidy(found.folder if found else None, ctx.store.p(unzip.FOLDER))
            return cli.refuse(ADD_FIRST.format(name=jobs.document_name(jobs.read_request(ctx.store))))
        # the last job's copy goes here, under the lock and once its job has ended: before it, a second Add whose
        # check came first took the folder of one just launched (round 35, D1-3)
        _tidy(ctx, ctx.store.read_json("request.json"))
        # the banner names the last document only (D168)
        ctx.store.remove(intake.BANNER)
        ctx.store.write_json(jobs.NAME_FILE, {"request_id": request["request_id"], "name": name})
        ctx.store.write_json("request.json", request)
    if found:
        prompt = launch.zip_prompt(found.folder, ctx.store.path, ctx.sys, request, dropped, key)
    else:
        prompt = launch.add_prompt(doc_path, ctx.store.path, ctx.sys, request["request_id"], key)
    # a zip's job starts in its own copy, which holds only its files; one document's, in an empty folder of its own
    cwd = found.folder if found else _workspace(ctx, request)
    started = launch.open_agent(ctx.env, opens, prompt, cwd)
    out = {"ok": True, "kind": "add", "request_id": request["request_id"], **started}
    if row:
        out["reader"] = reader_mod.LOCAL
        # this computer's memory and server are what it watches: a paired computer's are its own (round 75)
        if not opens.host:
            out["watcher"] = _watch_local(ctx, request)
    return out, cli.EXIT_OK


def _watch_local(ctx, request):
    """local-watch beside the read, in its own session: memory and the server, never the model's stop."""
    verb = ["local-watch", request["request_id"], request["local"]["recipe"]]
    return launch.start(ctx.env, [*launch.engine_argv(), "--data", ctx.store.path, *verb])


def _workspace(ctx, request):
    """The job's own empty folder, kept in request.json so its end takes it away (round 38, M20)."""
    folder = unzip.workspace(ctx.store.p(unzip.FOLDER), stable=jobs.stable_free(ctx.store))
    ctx.store.update_json("request.json", lambda r: {**(r or {}), "workspace": folder})
    request["workspace"] = folder
    return folder


def export_reader(path):
    """The importer whose export this file is, recognized by its content, or None: a zip, or Health Auto Export's JSON
    (round 77)."""
    if not path.lower().endswith(".zip") and not health_auto_export.is_export(path):
        return None
    return next((reader for reader in EXPORTS if reader.is_export(path)), None)


def _tidy(ctx, request):
    """The scratch copy of a zip goes when the job that reads it ends (round 26), and so does a job's own folder."""
    for key in ("unpacked", "workspace"):
        if isinstance(request, dict) and request.get(key):
            unzip.tidy(request[key], ctx.store.p(unzip.FOLDER))


def _add_zip(ctx, path):
    """A known export goes to its importer; any other zip is unpacked safely, and an export inside goes to its
    importer, documents and data to the agent together (round 26)."""
    reader = export_reader(path)
    if reader is not None:
        beside = [(unzip.safe_name(n), BESIDE_AN_EXPORT) for n in getattr(reader, "beside", lambda _: [])(path)]
        return _naming_unread(_add_export(ctx, path, reader), unzip.safe_name(os.path.basename(path)), beside)
    # a backup holds the record itself: it is restored, never read as a document (round 34, item 5)
    if backup.is_backup(path):
        return cli.refuse(BACKUP_ZIP)
    # WHOOP's files in columns Vitruvian doesn't read: its journal never goes to the agent (round 30, M12)
    if whoop.looks_like(path):
        return cli.refuse(WHOOP_UNREAD.format(name=unzip.safe_name(os.path.basename(path))))
    parent = ctx.store.p(unzip.FOLDER)
    try:
        found = unzip.unpack(path, EXPORTS, parent, stable=jobs.stable_free(ctx.store))
    except unzip.Refused as e:
        return cli.refuse(str(e))
    zip_name = unzip.safe_name(os.path.basename(path))
    if found.export:
        nested, reader = found.export
        beside = [(found.names.get(f, posixpath.basename(f)), BESIDE_AN_EXPORT) for f in found.files]
        started = _add_export(ctx, nested, reader, found.folder, within=path)
        return _naming_unread(started, zip_name, beside + found.unread)
    if not found.files:
        unzip.tidy(found.folder, parent)
        return cli.refuse(f"Nothing in {zip_name} is something Vitruvian tracks.")
    blocked = _send_blocked(ctx)
    if blocked:
        unzip.tidy(found.folder, parent)
        return blocked
    return _naming_unread(_send(ctx, store_mod.sha256_of(path), None, zip_name, found), zip_name, found.unread)


# a document is a few pages: past this it is copied whole into the folder and read whole by the agent, with no limit
# (round 27, D5); an export's zip has the importer's own limits
MOST_DOC_BYTES = 100 * 1024 * 1024
TOO_LARGE = "This file is over 100 MB, more than a health document needs. Add the pages with your results."
TOO_LARGE_WHY = "over 100 MB: add the pages with your results"


def too_large(path):
    try:
        return os.path.getsize(path) > MOST_DOC_BYTES
    except OSError:
        return False


DAMAGED_ZIP = "This zip is damaged: it ends before its last file. Export {export} again and add the new zip."
BACKUP_ZIP = "This is a Vitruvian backup. Restore it in Records, under Your data."
BACKUP_WHY = unzip.BACKUP_WHY
# a document zipped beside an export: the import reads only the export (round 30, M13)
BESIDE_AN_EXPORT = "only the export in a zip is imported: add it on its own"
# past this many names for one reason, the rest are counted
NAMED_UNREAD = 3


def _naming_unread(answer, zip_name, unread):
    """An Add's answer that names what the zip held and Vitruvian didn't add, as add-many does (round 30, M13: a PDF
    beside six HEIC photos was sent with no word of the photos)."""
    out, code = answer
    if code != cli.EXIT_OK or not unread:
        return answer
    by_why = {}
    for name, why in unread:
        by_why.setdefault(why, []).append(name)
    parts = [f"{_some(names)} ({why})" for why, names in by_why.items()]
    not_added = [{"name": name, "why": why} for name, why in unread]
    return {**out, "not_added": not_added, "text": f"Not added from {zip_name}: " + "; ".join(parts) + "."}, code


def _some(names):
    if len(names) <= NAMED_UNREAD:
        return ", ".join(names)
    return ", ".join(names[:NAMED_UNREAD]) + f" and {len(names) - NAMED_UNREAD} more"


WHOOP_FILE = (
    "{name} is one of WHOOP's own files, which never go to your agent. Add the whole WHOOP export zip: Vitruvian "
    "reads it itself."
)
WHOOP_UNREAD = (
    "{name} holds WHOOP's files, but not in the columns Vitruvian reads, so it isn't read or sent to your agent. "
    "Export it again in the WHOOP app and add the new zip."
)


def _add_export(ctx, path, reader, scratch=None, within=None):
    """The import started on its own; `within`, the zip the export was found in, which its run keeps (round 73)."""
    name = unzip.safe_name(os.path.basename(path))
    # checked and claimed under the lock: two Adds of one export started together both imported, every value saved
    # twice (round 35, D1-3)
    with ctx.store.locked():
        if jobs.importing(ctx.store):
            unzip.tidy(scratch, ctx.store.p(unzip.FOLDER))
            return cli.refuse("An import is already running. Add this one when it finishes.")
        ctx.store.write_json("status.json", {"state": "starting", "message": "Starting the import", "name": name})
    # the zip's path in the run's environment, never on its command line, which any user can read (R24-E8); the verb
    # stays there, since a running import is told by it (jobs.importing)
    given = [path, "--scratch", scratch] if scratch else [path]
    if within:
        given += ["--within", within]
    argv = [*launch.engine_argv(), "--data", ctx.store.path, reader.VERB, cli.ARGS_FLAG]
    started = launch.start(ctx.env, argv, extra_env={cli.ARGS_ENV: json.dumps(given)})
    return {"ok": True, "kind": "import", "name": reader.NAME, **started}, cli.EXIT_OK


def _context(ctx):
    entries, _ = ctx.store.read_index()
    record = Record(entries, ctx.today)
    request = jobs.read_request(ctx.store)
    raw = ctx.store.read_json("proposal.json", agent_written=True)
    rid = (request or {}).get("request_id", "")
    fixes = (ctx.store.read_json("fixes.json") or {}).get(rid, {})
    return record, request, raw, fixes


def verb_proposal_check(ctx, args):
    """The agent's check. When it passes, every ok row is saved at once (D168). `--request <id>`, from the agent's
    prompt, is the Add it answers: one the window stopped waiting for saves nothing (review #1)."""
    if args[:1] == ["--request"] and len(args) == 2:
        late = _late(ctx, args[1])
        if late:
            return late
    elif args:
        return cli.refuse("usage: proposal-check [--request <id>]")
    # an answer to an Add the person stopped waiting for saves nothing, whatever id it carries (round 35, F-2)
    if jobs.stopped(ctx.store):
        ctx.store.remove("proposal.json")
        return cli.refuse(LATE)
    record, request, raw, fixes = _context(ctx)
    checked = proposal.check(raw, request, fixes, record, ctx.sys, ctx.today)
    out = _for_the_agent(checked.to_json())
    if checked.ok and ctx.store.has("proposal.json"):
        out["saved"], out["waiting"] = intake.autosave(ctx.store, checked, request, ctx.now)
        # the agent has read what the zip held: its scratch copy goes (round 26)
        _tidy(ctx, request)
    # the window waits for this stamp; never a folder of its own (a read without a request)
    if isinstance(request, dict) and request.get("request_id"):
        stamp = {"request_id": request["request_id"], "ok": checked.ok, "at": iso(ctx.now)}
        # the Review's own copy while rows wait: every Add's agent writes the same proposal.json (round 40, D2-3),
        # scrubbed as the archive is: the agent's note kept a patient's name, birth date and MRN word for word (R62-7)
        if checked.ok and out.get("waiting") and ctx.store.has("proposal.json"):
            stamp["review"] = intake.kept_proposal(raw, request)
        ctx.store.write_json(intake.CHECKED, stamp)
    return out, cli.EXIT_OK if checked.ok else cli.EXIT_REFUSED


# what the agent reads of a large change: never the value stored before, which Records shows the person (review E4)
CHANGED_FOR_AGENT = "A large change since the last stored value: it waits for the person to keep or correct."


def _for_the_agent(out):
    """proposal-check's answer with each change check's earlier value left out."""
    rows = [
        {**r, "reason": CHANGED_FOR_AGENT} if change_check.is_fold(str(r.get("reason") or "")) else r
        for r in out.get("rows") or []
    ]
    return {**out, "rows": rows}


def _late(ctx, asked):
    """The refusal for a check whose Add is no longer the one waiting, else None. Its proposal.json, if it took the new
    Add's id, goes too: the new document's Review must never show the old one's values."""
    request = ctx.store.read_json("request.json")
    current = request.get("request_id") if isinstance(request, dict) else None
    if asked == current:
        return None
    # the waiting Add's own answer, by its key, stays: a late check took the next agent's answer away (round 30, D1-11)
    raw = ctx.store.read_json("proposal.json", agent_written=True)
    mine = proposal.keyed(raw, request)
    others = isinstance(raw, dict) and "answer_key" in raw and not mine
    if intake.put_back_review(ctx.store):
        return cli.refuse(LATE)
    if ctx.store.has("proposal.json") and not mine and (others or not _checked_since(ctx, current)):
        ctx.store.remove("proposal.json")
    return cli.refuse(LATE)


def _checked_since(ctx, current):
    """proposal.json is the waiting Add's own, already checked: nothing has written it since its check passed."""
    raw = ctx.store.read_json("proposal.json", agent_written=True)
    stamp = ctx.store.read_json(intake.CHECKED)
    if not isinstance(raw, dict) or raw.get("request_id") != current:
        return False
    if not isinstance(stamp, dict) or stamp.get("request_id") != current:
        return False
    return (ctx.store.mtime("proposal.json") or 0) <= (ctx.store.mtime(intake.CHECKED) or 0)


def _pending(ctx, pid):
    request = ctx.store.read_json("request.json")
    if not ctx.store.has("proposal.json") or not request or request.get("request_id") != pid:
        return None
    return request


def _archive(ctx, pid, action, extra, held=False):
    """`held`: the caller holds the folder's lock already."""
    raw = ctx.store.read_json("proposal.json", agent_written=True)
    fixes_all = ctx.store.read_json("fixes.json") or {}
    archived = {
        "action": action,
        "at": iso(ctx.now),
        "proposal": intake.kept_proposal(raw, ctx.store.read_json("request.json")),
        "fixes": fixes_all.get(pid, {}),
    }
    archived.update(extra)
    ctx.store.write_json(os.path.join("proposals", f"{pid}.json"), archived)
    ctx.store.remove("proposal.json")
    if pid not in fixes_all:
        return
    if held:
        ctx.store.write_json("fixes.json", {k: v for k, v in fixes_all.items() if k != pid})
        return
    ctx.store.update_json("fixes.json", lambda d: {k: v for k, v in (d or {}).items() if k != pid})


def verb_approve(ctx, args):
    # the window is known by the process it runs under, never by what an argument says (round 38, M17: an agent's
    # setsid -f run passed "--via window" and the record said the person confirmed it)
    via = "window" if runs.from_window(ctx.env) else "cli"
    if "--via" in args:
        i = args.index("--via")
        args = args[:i] + args[i + 2 :]
    # Keep all says so: every value the line lists that can be kept as it reads, each kept as ✓ keeps it (round 64)
    args = [a for a in args if a != "--all"]
    if len(args) < 2:
        return cli.refuse("usage: approve <proposal-id> <row>... [--all]")
    # only the person confirms: an agent's own run never marks a value so (round 29, review D10), nor confirms a held
    # row from its shell another way (round 35, D2-5: fix-row, then approve without --via)
    if runs.under(launch.REQUEST_MARK):
        return cli.refuse(WINDOW_ONLY)
    pid = args[0]
    if pid == held_imports.ID:
        rmssd = "--rmssd" in args
        return _approve_held(ctx, [a for a in args[1:] if a != "--rmssd"], rmssd)
    # the look for the Review, the record read, the rows saved and the Review archived, one step under the lock: two
    # Confirms at once both read the record before either saved, and saved a row twice (round 30, B-8); one that
    # waited read a Review the first had archived, or found it gone mid-read and failed (round 57, item 22)
    with ctx.store.locked():
        if _pending(ctx, pid) is None:
            return cli.refuse(NOT_WAITING)
        try:
            wanted = [int(a) for a in args[1:]]
        except ValueError:
            return cli.refuse("Row numbers must be numbers.")
        record, request, raw, fixes = _context(ctx)
        checked = proposal.check(raw, request, fixes, record, ctx.sys, ctx.today)
        if not checked.ok:
            return cli.refuse("This document could not be read. Remove it and add it again.", errors=checked.errors)
        open_rows = {r["row"] for r in intake.unsaved(checked.rows, intake.saved_rows(record.all, pid))}
        wanted = [n for n in wanted if n in open_rows or n not in {r["row"] for r in checked.rows}]
        new, refused = proposal.entries(checked.rows, wanted, request, ctx.now, via)
        if refused:
            return cli.refuse(CORRECT_FIRST, refused=refused)
        ctx.store.append_index(new, held=True)
        # one row at a time (Confirm, D173): the review stays open while a row still waits
        done = {e["row"] for e in new}
        left = intake.still_open(
            [r for r in checked.rows if r["row"] not in done],
            intake.saved_rows(record.all + new, pid),
            intake.dropped(fixes),
        )
        if not left:
            # the archive lists every value of this document, those saved on their own too (D168)
            intake.archive_approved(ctx.store, pid, record.all + new, ctx.now, held=True)
    text = f"Saved {changelog.plural(len(new), 'value')} to your record."
    return {"ok": True, "approved": len(new), "open": bool(left), "text": text}, cli.EXIT_OK


def _approve_held(ctx, rows, rmssd=False):
    """Confirm on held import days: each row saved as the import brought it (round 29), or as RMSSD (round 38, M23)."""
    try:
        wanted = {int(a) for a in rows}
    except ValueError:
        return cli.refuse("Row numbers must be numbers.")
    new = held_imports.approve(ctx.store, wanted, rmssd)
    if not new:
        return cli.refuse(NOT_WAITING)
    text = f"Saved {changelog.plural(len(new), 'value')} to your record."
    return {"ok": True, "approved": len(new), "open": bool(held_imports.rows(ctx.store)), "text": text}, cli.EXIT_OK


# a copy nothing reads goes once it is this old: Restore is offered for as long after a Remove (RESTORE_SECONDS)
COPY_SWEEP_SECONDS = 24 * 60 * 60
COPY_NAME = re.compile(r"^([0-9a-f]{64})\.[a-z0-9]{1,8}$")


def sweep_copies(store):
    """Each stored copy no live value and no waiting request reads, a day after it was written: an Add never answered,
    a Remove whose `forget` never ran (round 28, review #18). Only Vitruvian's own copy names; never a folder. And
    each removed document's archive once Restore is over, a zip's too, which keeps no copy (round 40, M5)."""
    archives.sweep(store, clock.now())
    folder = store.p("docs")
    if not os.path.isdir(folder):
        return 0
    ctx = _Bare(store)
    gone_now = 0
    in_use = entries = None
    swept = []
    for name in os.listdir(folder):
        m = COPY_NAME.match(name)
        path = os.path.join(folder, name)
        # an interrupted copy reads as nothing: it goes once a day old (round 30, M17)
        if not m and store_mod.own_name(store_mod.KNOWN_DIRS["docs"], name) and os.path.isfile(path):
            if time.time() - os.lstat(path).st_mtime >= COPY_SWEEP_SECONDS:
                os.unlink(path)
                gone_now += 1
            continue
        if not m or not os.path.isfile(path) or os.path.islink(path):
            continue
        if time.time() - os.lstat(path).st_mtime < COPY_SWEEP_SECONDS:
            continue
        # the record read once a sweep, not once a copy: every card ran this (round 33, D1-10)
        if entries is None:
            entries, _ = store.read_index()
            in_use = shas_in_use(store, entries)
        if _copy_in_use(ctx, m.group(1), in_use=in_use):
            continue
        os.unlink(path)
        swept.append(m.group(1))
        gone_now += 1
    if swept:
        archives.forget(store, swept, clock.now(), entries)
    return gone_now


class _Bare:
    """What _copy_in_use reads of a verb's context: its store."""

    def __init__(self, store):
        self.store = store


def shas_in_use(store, entries=None):
    """The documents a live value reads, by sha256."""
    if entries is None:
        entries, _ = store.read_index()
    withdrawn = gone(entries)
    return {(e.get("doc") or {}).get("sha256") for e in entries if not e.get("void") and e["id"] not in withdrawn} - {
        None
    }


def _copy_in_use(ctx, sha, but=None, in_use=None):
    """A live value reads this document, its own included (identical typed notes share one copy), or a request other
    than `but` still waits on it, with or without its proposal yet (round 28, review #19, #20: Discard deleted the copy
    of a value it had saved, and a removed document dropped again lost the copy its agent was just sent). `in_use`:
    the shas a sweep read once."""
    if sha in (shas_in_use(ctx.store) if in_use is None else in_use):
        return True
    waiting = ctx.store.read_json("request.json")
    if not isinstance(waiting, dict) or waiting.get("kind") != "add" or waiting.get("request_id") == but:
        return False
    # waiting: its agent is still reading, or its values wait in Review
    pending = jobs.adding(ctx.store) or ctx.store.has("proposal.json")
    return pending and (waiting.get("document") or {}).get("sha256") == sha


def _age_from_now(ctx, record, pid):
    """A removed document's stored copy counts its day from the Remove, so Restore finds it while Records is open
    (round 33, M21: a copy two days old went at once, and Restore brought the values back without it)."""
    folder = ctx.store.p("docs")
    shas = {str((e.get("doc") or {}).get("sha256")) for e in record.all if changelog.of_document(e, pid)}
    if not os.path.isdir(folder):
        return
    for name in os.listdir(folder):
        if name.split(".", 1)[0] in shas and not os.path.islink(os.path.join(folder, name)):
            os.utime(os.path.join(folder, name))


def _forget_copy(ctx, sha, pid):
    """Deletes the stored copy, docs/<sha>.<ext>, once nothing else reads it (round 25, review #23)."""
    folder = ctx.store.p("docs")
    if not sha or not os.path.isdir(folder) or _copy_in_use(ctx, sha, pid):
        return 0
    names = [n for n in os.listdir(folder) if n.startswith(sha + ".")]
    for name in names:
        os.unlink(os.path.join(folder, name))
    archives.forget(ctx.store, [sha], ctx.now)
    return len(names)


def _archive_if_done(ctx):
    """Archives the waiting document once nothing of it waits: as approved when it saved a value, else discarded, its
    copy forgotten, as Discard did (round 64: ✗ on its last value, or a reply from before with nothing left). Under the
    folder's lock. Returns whether anything waits still."""
    with ctx.store.locked():
        record, request, raw, fixes = _context(ctx)
        pid = (request or {}).get("request_id")
        if not pid or not ctx.store.has("proposal.json"):
            return False
        checked = proposal.check(raw, request, fixes, record, ctx.sys, ctx.today)
        saved = intake.saved_rows(record.all, pid)
        if not checked.ok or intake.still_open(checked.rows, saved, intake.dropped(fixes)):
            return True
        if saved:
            intake.archive_approved(ctx.store, pid, record.all, ctx.now, held=True)
            return False
        _archive(ctx, pid, "discarded", {}, held=True)
    _ended_unsaved(ctx, request, pid)
    return False


def _ended_unsaved(ctx, request, pid):
    """A document that saved nothing ends as Discard ended it: its request, its copy and its archive go."""
    _tidy(ctx, request)
    ctx.store.remove(os.path.join("proposals", f"{pid}.json"))
    ctx.store.remove("request.json")
    ctx.store.remove(jobs.NAME_FILE)
    intake.drop_review_copy(ctx.store)
    _forget_copy(ctx, (request.get("document") or {}).get("sha256"), pid)


def verb_drop(ctx, args):
    """drop <proposal-id> <row>...: ✗ on a value that waits: it is never saved, and is gone from the line (round 64).
    Once nothing of the document waits, it is archived. Only the person drops a value, as only the person keeps one."""
    if len(args) < 2:
        return cli.refuse("usage: drop <proposal-id> <row>...")
    if runs.under(launch.REQUEST_MARK):
        return cli.refuse(WINDOW_ONLY)
    pid = args[0]
    try:
        wanted = {int(a) for a in args[1:]}
    except ValueError:
        return cli.refuse("Row numbers must be numbers.")
    if pid == held_imports.ID:
        gone = held_imports.drop(ctx.store, wanted)
        if not gone:
            return cli.refuse(NOT_WAITING)
        return {"ok": True, "dropped": gone, "open": bool(held_imports.rows(ctx.store))}, cli.EXIT_OK
    with ctx.store.locked():
        if _pending(ctx, pid) is None:
            return cli.refuse(NOT_WAITING)
        every = ctx.store.read_json("fixes.json")
        every = every if isinstance(every, dict) and "__error__" not in every else {}
        mine = every.setdefault(pid, {})
        mine[intake.DROPPED] = sorted(intake.dropped(mine) | wanted)
        ctx.store.write_json("fixes.json", every)
    return {"ok": True, "dropped": len(wanted), "open": _archive_if_done(ctx)}, cli.EXIT_OK


def verb_view_doc(ctx, args):
    """view-doc <proposal-id>: opens the stored copy of the document whose values wait with the computer's own viewer
    (round 64: View ›). Never in a test or a sample check, whose runs set VITRUVIAN_HOME: the path is said instead."""
    if len(args) != 1:
        return cli.refuse("usage: view-doc <proposal-id>")
    request = ctx.store.read_json("request.json")
    if not isinstance(request, dict) or request.get("request_id") != args[0]:
        return cli.refuse(NOT_WAITING)
    path = views_add.stored_copy(ctx.store, request)
    if path is None:
        return cli.refuse("Vitruvian keeps no copy of that document to open.")
    opened = False
    if not launch.dry(ctx.env) and shutil.which("xdg-open"):
        subprocess.Popen(["xdg-open", path], stdin=subprocess.DEVNULL, start_new_session=True)
        opened = True
    return {"ok": True, "path": path, "opened": opened}, cli.EXIT_OK


def verb_forget(ctx, args):
    """forget <proposal-id>: once Restore is no longer offered (the Records view closes), a removed document's
    stored copy goes too (round 25, review #23). Refused while any of its values still counts."""
    if len(args) != 1:
        return cli.refuse("usage: forget <proposal-id>")
    pid = args[0]
    # a typed value has no stored copy to forget
    if pid.startswith(changelog.ENTRY):
        return {"ok": True}, cli.EXIT_OK
    entries, _ = ctx.store.read_index()
    record = Record(entries, ctx.today)
    if import_runs.known(record, ctx.store, pid):
        return _forget_import(ctx, record, pid)
    withdrawn = gone(entries)
    mine = [e for e in entries if changelog.of_document(e, pid) and not e.get("void")]
    if not mine:
        return cli.refuse("Nothing from that document is in your record.")
    if any(e["id"] not in withdrawn for e in mine):
        return cli.refuse("That document still has values in your record: Remove it first.")
    sha = next(((e.get("doc") or {}).get("sha256") for e in mine if (e.get("doc") or {}).get("sha256")), None)
    return {"ok": True, "forgotten": _forget_copy(ctx, sha, pid)}, cli.EXIT_OK


def _forget_import(ctx, record, run):
    """An import keeps no copy of its zip: once Restore is no longer offered, the run's own line (the zip's name and
    counts) goes, and its voided values stay in the record, which is append-only (round 26)."""
    if import_runs.values(record, run):
        return cli.refuse("That import still has values in your record: Remove it first.")
    name = import_runs.log_name(run)
    # a run from before runs had ids has no line: nothing to delete, and never a path (review B10)
    forgotten = int(import_runs.own_id(run) and ctx.store.has(name))
    if forgotten:
        ctx.store.remove(name)
    return {"ok": True, "forgotten": forgotten}, cli.EXIT_OK


def verb_undo(ctx, args):
    """undo <id>: withdraws every value that document added (D167), and its review if one still waits, which Restore
    opens again; or, for an import run's id, every value that run brought, its held days kept for Restore (round 26)."""
    if len(args) != 1:
        return cli.refuse("usage: undo <proposal-id>")
    pid = args[0]
    entries, _ = ctx.store.read_index()
    record = Record(entries, ctx.today)
    if import_runs.known(record, ctx.store, pid):
        return _undo_import(ctx, record, pid)
    # a value typed at a check-in or a weigh-in (round 33, M15)
    if pid.startswith(changelog.ENTRY):
        typed = changelog.hand_entry(record, pid)
        if typed is None:
            return cli.refuse("That value is no longer in your record.")
        ctx.store.append_index(changelog._voids([typed], "undo", pid, ctx.now))
        return {"ok": True, "undone": 1}, cli.EXIT_OK
    voids = changelog.undo_entries(record, pid, ctx.now)
    pending = _pending(ctx, pid)
    if not voids and pending is None:
        return cli.refuse("Nothing from that document is in your record.")
    ctx.store.append_index(voids)
    _age_from_now(ctx, record, pid)
    if pending is not None:
        # kept whole, with its fixes, so Restore can open its Review again (round 35, B-5); with its request, so it
        # can after another Add too (round 38, B-7)
        named = ctx.store.read_json(jobs.NAME_FILE)
        kept = {"undone": True, "request": pending}
        if isinstance(named, dict) and named.get("request_id") == pid:
            kept["request_name"] = named
        _archive(ctx, pid, "discarded", kept)
        _tidy(ctx, pending)
    shown = ctx.store.read_json(intake.BANNER)
    if isinstance(shown, dict) and shown.get("proposal") == pid:
        ctx.store.remove(intake.BANNER)
    return {"ok": True, "undone": len(voids)}, cli.EXIT_OK


def _undo_import(ctx, record, run):
    # an import running now would read the keys this changes
    if jobs.importing(ctx.store):
        return cli.refuse("An import is running. Remove this one when it finishes.")
    voids = changelog.undo_import(record, run, ctx.now)
    held = any(e.get("import") == run for e in held_imports.rows(ctx.store))
    # a file that wasn't imported brought nothing: Remove takes its line out of Records, and nothing else (round 78)
    if not voids and not held and import_runs.failed(ctx.store, run):
        ctx.store.remove(import_runs.log_name(run))
        return {"ok": True, "undone": 0, "forgotten": 1}, cli.EXIT_OK
    if not voids and not held:
        return cli.refuse("Nothing from that import is in your record.")
    ctx.store.append_index(voids)
    held_imports.park(ctx.store, run)
    return {"ok": True, "undone": len(voids)}, cli.EXIT_OK


def verb_restore(ctx, args):
    """restore <id>: un-voids exactly the values Remove took out of that document or import run (D173), and puts back
    the rows it took out of Review (round 35, B-5; round 30, B-6)."""
    if len(args) != 1:
        return cli.refuse("usage: restore <proposal-id>")
    entries, _ = ctx.store.read_index()
    record = Record(entries, ctx.today)
    run = import_runs.known(record, ctx.store, args[0])
    if run and jobs.importing(ctx.store):
        return cli.refuse("An import is running. Restore this one when it finishes.")
    voids = changelog.restore_entries(record, args[0], ctx.now)
    waited, held = (held_imports.parked(ctx.store, args[0]), "") if run else _undone(ctx, args[0])
    # what waited can't wait again while another document's values wait: nothing restored yet, nothing lost
    if held:
        return cli.refuse(held)
    if not voids and not waited:
        return cli.refuse(f"Nothing from that {'import' if run else 'document'} was removed.")
    ctx.store.append_index(voids)
    back = held_imports.unpark(ctx.store, args[0], record) if run else _reopen(ctx, args[0], waited)
    # `held`: values that waited wait on the document's line again (round 64)
    return {"ok": True, "restored": len(voids), "held": bool(back)}, cli.EXIT_OK


# Restore of a document whose Review another document's holds: the rows wait for it, said (round 38, B-7: they were
# lost without a word)
REVIEW_TAKEN = "Keep or drop the values waiting in Records first, then Restore this."
RESTORE_AGENT_OPEN = "Your agent's terminal is still open. Close it, then Restore this."


def _undone(ctx, pid):
    """(the Review Remove closed for this document, or None; the line Restore is refused with, or ""). Its Review opens
    again under its own request, kept with it, after another Add too, once nothing else holds the folder: no other
    Review open and no agent's job that may still write. Only an id Vitruvian made names a file: a document from
    before ids is keyed "sha:…" and had no Review to keep."""
    if not import_runs.own_id(pid):
        return None, ""
    archived = ctx.store.read_json(os.path.join("proposals", f"{pid}.json"))
    if not isinstance(archived, dict) or archived.get("action") != "discarded" or not archived.get("undone"):
        return None, ""
    kept = archived.get("proposal")
    if not isinstance(kept, dict) or "__error__" in kept:
        return None, ""
    request = ctx.store.read_json("request.json")
    own = isinstance(request, dict) and request.get("request_id") == pid
    if not own and not isinstance(archived.get("request"), dict):
        # an archive from before round 39b keeps no request to open it under
        return None, ""
    held = _review_held(ctx)
    return (None, held) if held else (archived, "")


def _review_held(ctx):
    """Why another document's job holds Review now, or ""."""
    if ctx.store.has("proposal.json") and not jobs.stopped(ctx.store):
        return REVIEW_TAKEN
    waiting = jobs.waiting_line(ctx.store, "Restore this")
    if waiting:
        return waiting
    return RESTORE_AGENT_OPEN if jobs.agent_open(ctx.store) else ""


def _reopen(ctx, pid, archived):
    """Restore opens again the Review Remove closed: its rows and the fixes typed on them (round 35, B-5). The
    proposal is written last, since its file is what opens Review. Returns whether it opened."""
    if archived is None:
        return False
    fixes = archived.get("fixes")
    if isinstance(fixes, dict) and fixes:
        ctx.store.update_json("fixes.json", lambda d: {**(d if isinstance(d, dict) else {}), pid: fixes})
    request = ctx.store.read_json("request.json")
    if not (isinstance(request, dict) and request.get("request_id") == pid):
        # another document was added since: this one's request comes back first, its name beside it
        if isinstance(archived.get("request_name"), dict):
            ctx.store.write_json(jobs.NAME_FILE, archived["request_name"])
        ctx.store.write_json("request.json", archived["request"])
    ctx.store.write_json("proposal.json", archived["proposal"])
    ctx.store.remove(os.path.join("proposals", f"{pid}.json"))
    return True


def verb_intake_dismiss(ctx, args):
    """Hides the "Added n values …" banner (D168)."""
    ctx.store.remove(intake.BANNER)
    return {"ok": True}, cli.EXIT_OK


def verb_fix_row(ctx, args):
    """fix-row <proposal-id> <row> <value> <unit> [--date YYYY-MM-DD] [--metric id]"""
    opts = {}
    for flag in ("--date", "--metric"):
        if flag in args:
            i = args.index(flag)
            if i + 1 >= len(args):
                return cli.refuse(f"{flag} needs a value")
            opts[flag[2:]] = args[i + 1]
            args = args[:i] + args[i + 2 :]
    if len(args) != 4:
        return cli.refuse("usage: fix-row <proposal-id> <row> <value> <unit> [--date YYYY-MM-DD] [--metric id]")
    # a fix is the person's, as Confirm is: an agent's own run never makes one (round 35, D2-5)
    if runs.under(launch.REQUEST_MARK):
        return cli.refuse(WINDOW_ONLY)
    pid, row, value, unit = args
    if _pending(ctx, pid) is None:
        return cli.refuse(NOT_WAITING)
    fix = {"value": value, "unit": unit}
    fix.update(opts)

    def with_fix(fixes):
        fixes = fixes if isinstance(fixes, dict) and "__error__" not in fixes else {}
        mine = fixes.setdefault(pid, {})
        # a fix adds to the last one: a date fixed after a value keeps the value (round 30, H7)
        mine[str(int(row))] = {**(mine.get(str(int(row))) or {}), **fix}
        return fixes

    ctx.store.update_json("fixes.json", with_fix)
    record, request, raw, fixes_now = _context(ctx)
    checked = proposal.check(raw, request, fixes_now, record, ctx.sys, ctx.today)
    verdict = next((r for r in checked.rows if r["row"] == int(row)), None)
    return {"ok": True, "row": verdict}, cli.EXIT_OK


def verb_add_stop(ctx, args):
    """Stop waiting for the document an agent Vitruvian can't watch was sent (round 35, F-2: a closed Codex terminal
    locked Add for 10 minutes behind "is reading"). The wait ends now, the agent's answer is refused if it ever comes,
    and the files a zip was opened into go. The local model is left running: only the person's click stops it (round
    68)."""
    if args:
        return cli.refuse("usage: add-stop")
    with ctx.store.locked():
        req = ctx.store.read_json("request.json")
        # past the 10 minutes too: an Add never answered still holds its zip's copy (round 40, D1-5)
        if not (jobs.adding(ctx.store) or jobs.unanswered(ctx.store)):
            return {"ok": True, "stopped": False}, cli.EXIT_OK
        ctx.store.write_json("request.json", {**req, "kind": jobs.ADD_STOPPED, "stopped": iso(ctx.now)})
    jobs.tidy(ctx.store)
    return {"ok": True, "stopped": True}, cli.EXIT_OK


def verb_date_order(ctx, args):
    """date-order <proposal-id> mdy|dmy: the person's answer, once for the document, to which way round its dates are
    written when one reads both ways (round 35, G-1: a US lab report dated on days 1-12 held every row for a typed
    date). Only the person answers it: an agent's own run is refused, as Confirm is (round 29, review D10)."""
    if len(args) != 2 or args[1] not in parse.ORDERS:
        return cli.refuse("usage: date-order <proposal-id> mdy|dmy")
    if runs.under(launch.REQUEST_MARK):
        return cli.refuse(WINDOW_ONLY)
    pid, order = args
    if _pending(ctx, pid) is None:
        return cli.refuse(NOT_WAITING)
    record, request, raw, fixes = _context(ctx)
    before = proposal.check(raw, request, fixes, record, ctx.sys, ctx.today)
    waited = {r["row"] for r in before.rows if r["status"] == "held" and r["reason"] == parse.DAY_MONTH_UNCLEAR}

    def with_order(fixes):
        fixes = fixes if isinstance(fixes, dict) and "__error__" not in fixes else {}
        fixes.setdefault(pid, {})[proposal.DATE_ORDER] = order
        return fixes

    ctx.store.update_json("fixes.json", with_order)
    record, request, raw, fixes_now = _context(ctx)
    checked = proposal.check(raw, request, fixes_now, record, ctx.sys, ctx.today)
    # the rows that waited only on the date and read right now: the window saves them, as it saves a fix (D187)
    ready = [r["row"] for r in checked.rows if r["row"] in waited and r["status"] == "ok"]
    return {"ok": True, "ready": ready}, cli.EXIT_OK


# the way out of a running import (round 38, D2-8: a padded export kept "Importing" up, and every other import and
# Delete everything refused, for as long as its author chose)
STOPPED_BY_YOU = "You stopped the import. Nothing from it was saved."
IMPORT_VERBS = tuple(reader.VERB for reader in (apple_health, health_connect, whoop, health_auto_export))


class Stopped(BaseException):
    """The person stopped the import while it read: a BaseException, so no reader's own except takes it."""


def _stop(_signum, _frame):
    # a second Stop while the first is said is ignored
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    raise Stopped()


def _on_stop(handler):
    """SIGTERM's handler for this import job, the one before it returned; nothing off the main thread, where none can be
    set."""
    if threading.current_thread() is not threading.main_thread():
        return None
    return signal.signal(signal.SIGTERM, handler)


def verb_import_stop(ctx, args):
    """Stops the running import: only its own process is signaled, told by its number and its verb on its command line;
    the import ends as read so far, saving nothing, or finishes if it was already writing its values."""
    if args:
        return cli.refuse("usage: import-stop")
    status = ctx.store.read_json("status.json")
    if not jobs.importing(ctx.store) or not isinstance(status, dict) or status.get("verb") not in IMPORT_VERBS:
        return {"ok": True, "stopped": False}, cli.EXIT_OK
    if runs.running(status.get("pid"), status["verb"]) is not True:
        return {"ok": True, "stopped": False}, cli.EXIT_OK
    try:
        os.kill(status["pid"], signal.SIGTERM)
    except OSError:
        return {"ok": True, "stopped": False}, cli.EXIT_OK
    return _stopped_or_ended(ctx, status), cli.EXIT_OK


# how long a stopped import is given to end on its own while it reads
STOP_WAIT_S = 3.0


def _stopped_or_ended(ctx, status):
    """An import held in SQLite's own code never sees the signal, so it said it stopped and ran on at full CPU (round
    40, M20): one still reading after STOP_WAIT_S is ended outright, and its line says so. One writing its values is
    left to finish them, as a Stop always waited for them (D387)."""
    pid, verb = status["pid"], status["verb"]
    end = time.monotonic() + STOP_WAIT_S
    while time.monotonic() < end:
        if runs.running(pid, verb) is not True:
            return {"ok": True, "stopped": True}
        time.sleep(0.1)
    now = ctx.store.read_json("status.json")
    if isinstance(now, dict) and now.get("writing"):
        return {"ok": True, "stopped": True}
    try:
        os.kill(pid, signal.SIGKILL)
    except OSError:
        pass
    ctx.store.write_json("status.json", {"state": "failed", "message": STOPPED_BY_YOU, "name": status.get("name")})
    return {"ok": True, "stopped": True}


def _failed(ctx, message, run=None, fields=None):
    ctx.store.write_json("status.json", {"state": "failed", "message": message})
    if run is not None:
        import_runs.write_log(
            ctx.store, run, {**fields, "finished": iso(ctx.now), "state": "failed", "message": message}
        )
    return cli.refuse(message)


def cannot_read(reader, error):
    """A failed import names its cause in words, and what to do (round 26, F13: the cause went nowhere); a reader's own
    line where it has one (Health Auto Export's settings, round 77)."""
    said = reader.refusal(error) if hasattr(reader, "refusal") else None
    if said:
        return said
    why = failure.cause(error)
    noun = getattr(reader, "FILE", "zip")
    return f"Vitruvian could not read this {reader.NAME} export: {why}. Export it again and add the new {noun}."


HEIGHT_LEFT_OUT = "its height differs from yours and was left out"


def done_message(result, name):
    """What an import did: "Imported 312 new values", or, with nothing new, why (round 26, the owner's words); and what
    waits in Review (round 29)."""
    held = result.get("held") or 0
    # a height that differs scales every ideal: said beside what was added, never only when nothing was (round 35, G-6)
    height = f" \u00b7 {HEIGHT_LEFT_OUT}" if (result.get("reasons") or {}).get(imports.HEIGHT_DIFFERS) else ""
    if result["added"] or result["updated"]:
        did = (
            f"Imported {changelog.plural(result['added'], 'new value')}"
            if result["added"]
            else f"Updated {changelog.plural(result['updated'], 'value')}"
        )
        return (f"{did} \u00b7 {held} to check" if held else did) + height
    if held:
        return f"{changelog.plural(held, 'value')} to check" + height
    skipped = _skipped(result)
    if skipped:
        n, why = skipped
        rest = "; the rest was already in your record" if result.get("unchanged") else ""
        were = "was" if n == 1 else "were"
        return f"Nothing new: {changelog.plural(n, 'value')} in {name} {were} skipped ({why}){rest}."
    return f"Nothing new: everything in {name} was already in your record, and today is left out until it's over."


# what an import always leaves out, and says so in its own words: today, still going, and WHOOP's naps
QUIET_SKIPS = ("export day", "nap")


def _skipped(result):
    """(how many, why) of the values an import skipped for a reason worth saying: "unit st" (round 30, M14: a weight in
    stone read as "already in your record"); None with none."""
    reasons = {why: n for why, n in (result.get("reasons") or {}).items() if why not in QUIET_SKIPS and n}
    if not reasons:
        return None
    return sum(reasons.values()), ", ".join(reasons)


def _import(ctx, args, reader):
    """The background import job: status.json says how far it is, and how it ended; imports/<run>.json keeps the run
    for Records, those that add nothing too (round 26). An export found inside another zip names its scratch copy,
    deleted when the job ends."""
    scratch, within = None, None
    if len(args) == 5 and args[3] == "--within":
        args, within = args[:3], args[4]
    if len(args) == 3 and args[1] == "--scratch":
        args, scratch = args[:1], args[2]
    try:
        return _import_job(ctx, args, reader, within)
    finally:
        unzip.tidy(scratch, ctx.store.p(unzip.FOLDER))


def cut_short(path):
    """A zip's own first bytes with no table of contents at its end: a download or a copy that stopped part way."""
    try:
        with open(path, "rb") as f:
            starts = f.read(4) == b"PK\x03\x04"
    except OSError:
        return False
    return starts and not zipfile.is_zipfile(path)


def _import_job(ctx, args, reader, within=None):
    if len(args) != 1 or not os.path.isfile(args[0]):
        noun = getattr(reader, "FILE", "zip")
        return cli.refuse(f"usage: {reader.VERB} <{noun}> [--scratch <folder> [--within <zip>]]")
    path = os.path.abspath(args[0])
    # the last document's banner names the last thing added: an import is the next (round 72)
    ctx.store.remove(intake.BANNER)
    run = new_id()
    fields = {"source": reader.SOURCE, "name": unzip.safe_name(os.path.basename(path)), "started": iso(ctx.now)}
    # the zip's size beside its name: Add a document tells the zip this run read from a new export of that name (round
    # 72)
    fields["size"] = os.path.getsize(path)
    # and the zip it was found in, as the person downloaded it, by its name and size (round 73)
    if within and os.path.isfile(within):
        fields["within"] = {"name": unzip.safe_name(os.path.basename(within)), "size": os.path.getsize(within)}
    if not reader.is_export(path):
        # a zip cut short has lost its table of contents: it starts as a zip, never "not an export" (round 30, D1-8)
        said = DAMAGED_ZIP.format(export=reader.EXPORT) if cut_short(path) else f"This file is not {reader.EXPORT}."
        return _failed(ctx, said, run, fields)

    def running(share):
        # each write refreshes status.json's time, and names this process: a running import is told from a stopped one
        # by both (jobs.importing); the share read so far is the status line's (round 26)
        status = {"state": "running", "message": "Importing", "pid": os.getpid(), "verb": reader.VERB, "run": run}
        status.update({"name": fields["name"], "progress": round(min(max(share, 0), 0.99), 3)})
        ctx.store.write_json("status.json", status)

    running(0)
    before = _on_stop(_stop)
    try:
        return _read_import(ctx, path, reader, run, fields, running)
    finally:
        _on_stop(before if before is not None else signal.SIG_DFL)


def _read_import(ctx, path, reader, run, fields, running):
    try:
        col, stats = reader.parse(path, running, ctx.store)
    except Stopped:
        return _failed(ctx, STOPPED_BY_YOU, run, fields)
    except Exception as e:  # noqa: BLE001  (any parse failure ends the job visibly)
        return _import_failed(ctx, reader, e, run, fields)
    finally:
        # once read, the values are written whole: a Stop from here waits for them
        _on_stop(signal.SIG_IGN)
    return _write_import(ctx, reader, col, stats, run, fields)


def _import_failed(ctx, reader, e, run, fields):
    """The job runs detached, so its own output goes nowhere: the cause is kept in its run's line and engine.log."""
    failure.write(ctx.store, reader.VERB, e)
    cause = f"{e.__class__.__name__}: {e}"[:300]
    return _failed(ctx, cannot_read(reader, e), run, {**fields, "cause": cause})


def _import_entries(ctx, reader, col, stats):
    entries, _ = ctx.store.read_index()
    record = Record(entries, ctx.today)
    height = record.current("height")
    new = reader.entries(col, stats, record.keys(), ctx.now, height["value"] if height else None)
    held = reader.held(col, new) if hasattr(reader, "held") else []
    return [e for e in new if not any(e is h for h in held)], held


def _write_import(ctx, reader, col, stats, run, fields):
    # a Stop from here waits for the values: Stop import never ends the job outright while it writes (round 40, M20)
    ctx.store.update_json("status.json", lambda s: {**(s if isinstance(s, dict) else {}), "writing": True})
    try:
        new, held = _import_entries(ctx, reader, col, stats)
    except Exception as e:  # noqa: BLE001  (a failure once the export is read ends the job visibly too, round 40, D1-9)
        return _import_failed(ctx, reader, e, run, fields)
    for e in new + held:
        e["import"] = run
    ctx.store.append_index(new)
    held_imports.add(ctx.store, held, fields["name"])
    result = stats.to_json()
    # a held value is in Review, not the record: it is counted there (round 29)
    result["added"] -= sum(1 for e in held if e["supersedes"] is None)
    result["updated"] -= sum(1 for e in held if e["supersedes"] is not None)
    result["held"] = len(held)
    message = done_message(result, fields["name"])
    days = {"days": stats.day_span()} if stats.days else {}
    import_runs.write_log(ctx.store, run, {**fields, **result, **days, "finished": iso(ctx.now), "state": "done"})
    ctx.store.write_json("status.json", {"state": "done", "message": message, "name": fields["name"]})
    return {"ok": True, **result}, cli.EXIT_OK


def verb_readers(ctx, args):
    """What Add a document offers to read with (round 64): the default agent, and the local model where it can."""
    if args:
        return cli.refuse("usage: readers")
    row = reader_mod.offered(ctx.env, ctx.agent)
    # the paragraph above every way to send a document: the agent by name, and who else receives what it reads
    privacy = consent.add_privacy(ctx.opens, row)
    # what Or type it passes for the reader its button names, so that one reads (round 73, #17946)
    how = {named: reader_mod.how(ctx.opens, named, row) for named in prefs.READERS}
    local = local_words.button(row["id"], localmodel.name(row)) if row else LOCAL_GONE_BUTTON
    mine = local_words.button(ctx.opens.model, ctx.opens.title) if ctx.opens.model else "Send to your agent"
    out = {
        "offer": reader_mod.offer(ctx.store, ctx.agent, row),
        "privacy": privacy,
        "how": how,
        # its button's own words for each, which no question follows: the local model's, chosen here or the default
        # agent, say which model and where it runs (round 75)
        "buttons": {reader_mod.AGENT: mine, reader_mod.LOCAL: local},
        # the reader chosen, which the button names where no choice is offered: a local model gone since (round 73)
        "chosen": reader_mod.reader_now(ctx.store, ctx.agent),
        # and the files whose change changes all of these words, which the window reads again then (round 75)
        "watch": _watched(ctx),
    }
    return {"ok": True, **out}, cli.EXIT_OK


# the local model chosen and gone since: there is none to name, and its answer says so and sends nothing
LOCAL_GONE_BUTTON = "Read with the local model"


def verb_reader_set(ctx, args):
    if len(args) != 1 or args[0] not in prefs.READERS:
        return cli.refuse("usage: reader-set agent|local")
    prefs.set_reader(ctx.store, args[0])
    return {"ok": True, "chosen": args[0]}, cli.EXIT_OK


def verb_recent_docs(ctx, args):
    return views_add.recent_docs(ctx.env, ctx.store, ctx.sys, ctx.today), cli.EXIT_OK


VERBS = {
    "add": _reading(verb_add, "add"),
    "add-text": _reading(verb_add_text, "add-text", files=False),
    "add-many": _reading(verb_add_many, "add-many"),
    "add-ask": verb_add_ask,
    "add-ask-check": verb_add_ask_check,
    "proposal-check": verb_proposal_check,
    "approve": verb_approve,
    "forget": verb_forget,
    "undo": verb_undo,
    "restore": verb_restore,
    "intake-dismiss": verb_intake_dismiss,
    "notice-close": notices.verb_notice_close,
    "fix-row": verb_fix_row,
    "drop": verb_drop,
    "view-doc": verb_view_doc,
    "date-order": verb_date_order,
    "add-stop": verb_add_stop,
    "import-stop": verb_import_stop,
    "import-apple-health": lambda ctx, args: _import(ctx, args, apple_health),
    "import-health-connect": lambda ctx, args: _import(ctx, args, health_connect),
    "import-whoop": lambda ctx, args: _import(ctx, args, whoop),
    "import-health-auto-export": lambda ctx, args: _import(ctx, args, health_auto_export),
    "recent-docs": verb_recent_docs,
    "readers": verb_readers,
    "reader-set": verb_reader_set,
    "local-watch": local_watch.verb_local_watch,
    "local-model-stop": local_offer.verb_local_model_stop,
}
