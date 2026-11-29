"""Back up and Restore from a backup (round 34, item 5): one plain zip of Vitruvian's own lasting files, and a restore
that checks the zip, says what it holds, asks first and replaces the record whole, the record before it saved first as
its own backup. A restore is staged in RESTORING and placed only once COMMIT is written: a run stopped before COMMIT
leaves the old record as it was, one stopped after it is finished by the next verb (finish)."""

import datetime as dt
import hashlib
import json
import os
import shutil
import stat
import zipfile

from . import checkin_draft, units, xdg
from . import store as store_mod

FORMAT = 1
MANIFEST = "vitruvian-backup.json"
TITLE = "Vitruvian backup"
BEFORE = "Vitruvian backup before restore"
# the files that hold what a person entered, accepted or kept; a run's state (a request, a status, a check, the log,
# the brief the engine writes again) is never restored into a later day
# and the rows waiting in Review, with the fixes typed on them: a restore dropped them (round 35, B-3)
FILES = (
    "index.jsonl",
    "training-profile.json",
    "details.json",
    "preferences.json",
    "held-import.json",
    "proposal.json",
    "fixes.json",
)
DIRS = ("docs", "proposals", "plans", "imports")
# the Add a waiting proposal answers: its request, the document's name and its check go with it, or the restored rows
# lock Add and Make a plan for good (round 38, H7)
WAITING = ("request.json", "request-name.json", "proposal-check.json")
LEFT_OUT = (
    "The values that waited in Review weren't whole in this backup, so they were left out: add that document again."
)
# a reading left waiting for Start check-in is one a person typed: it goes into a backup and comes back with it (round
# 42, B4: a restore dropped it without a word); a check-in still open in a window is that window's to save
CHECKIN = "checkin-draft.json"
# a run's leftovers belong to the record they ran on: a restore takes them away with it, never into the one it places
LEFTOVERS = (
    "request.json",
    "request-name.json",
    "plan-brief.json",
    "plan.json",
    "plan-check.json",
    "status.json",
    "intake.json",
    "proposal-check.json",
    "checkin-draft.json",
)
RESTORING = store_mod.RESTORING
COMMIT = "COMMIT"
CHUNK = 1 << 20
# a zip that says more than this is no backup this computer can take in
MOST_BYTES = 8 << 30
# a record's index a backup may hold, and how far a member may unpack past its packed size: a 400 KB zip whose index
# was 400 MB of line breaks took the memory of every backup listing and of Delete everything (round 38, M13). These are
# file safety bounds, not health ones: 20,000 entries are about 6 MB
INDEX_MOST = 64 << 20
RATIO_MOST = 200

NOTHING = "There is nothing to back up yet."
ANYONE = "Anyone with this file can read your record."
NOT_A_ZIP = "This file is not a zip. Pick a Vitruvian backup."
NOT_OURS = "This zip is not a Vitruvian backup. Pick the file Back up saved."
NEWER = "This backup is from a newer Vitruvian. Update Vitruvian, then restore it."
DAMAGED = "This backup is damaged: a file in it doesn't match. Nothing was changed."
UNREAD = "The backup didn't read back whole, so it was not kept. Try Back up again."
FOREIGN = "This backup holds a file Vitruvian never writes ({name}), so it is not restored."
LINKED = "This backup holds a link ({name}), so it is not restored."
TOO_BIG = "This backup is larger than any record Vitruvian keeps, so it is not restored."
BUSY = "Something is still running. Restore the backup when it finishes."
BUSY_BACKUP = "Something is still running. Back up when it finishes."
ASK = "Replace your record with this backup? Your record now is saved first, beside it."
ASK_EMPTY = "Restore this backup as your record?"


def folder(ctx):
    """The person's Documents, as user-dirs.dirs names it; a sample folder or a test keeps its backups in its own
    exports folder, as its PDFs (verbs_export.export_folder)."""
    if ctx.env.get("VITRUVIAN_BACKUP_DIR"):
        return ctx.env["VITRUVIAN_BACKUP_DIR"]
    if ctx.env.get("VITRUVIAN_HOME") or ctx.store.has("SAMPLE"):
        return ctx.store.p("exports")
    return xdg.user_dir(ctx.env, "DOCUMENTS")


def where_found(ctx):
    """The folders a backup is looked for in: where Back up saves it, then Downloads."""
    first = folder(ctx)
    if ctx.env.get("VITRUVIAN_HOME") or ctx.store.has("SAMPLE") or ctx.env.get("VITRUVIAN_BACKUP_DIR"):
        return [first]
    downloads = ctx.env.get("VITRUVIAN_DOWNLOADS") or xdg.user_dir(ctx.env, "DOWNLOAD")
    return [first] + ([downloads] if os.path.normpath(downloads) != os.path.normpath(first) else [])


# ---- what a backup holds ---------------------------------------------------------


def own(name):
    """One of the names a backup may hold: a lasting file, the waiting Add's own files, or one of its folders' own
    names, never a temp file."""
    if name in FILES or name in WAITING or name == CHECKIN:
        return True
    parts = name.split("/")
    return len(parts) == 2 and parts[0] in DIRS and bool(store_mod.KNOWN_DIRS[parts[0]].match(parts[1]))


def members(st):
    """The relative names of the record's own lasting files, as they are now."""
    names = [n for n in FILES if os.path.isfile(st.p(n)) and not os.path.islink(st.p(n))]
    names += [n for n in WAITING if _waiting(st) and os.path.isfile(st.p(n)) and not os.path.islink(st.p(n))]
    if _checkin_waits(st) and not os.path.islink(st.p(CHECKIN)):
        names.append(CHECKIN)
    for sub in DIRS:
        path = st.p(sub)
        if not os.path.isdir(path) or os.path.islink(path):
            continue
        for entry in sorted(os.listdir(path)):
            full = os.path.join(path, entry)
            if own(f"{sub}/{entry}") and os.path.isfile(full) and not os.path.islink(full):
                names.append(f"{sub}/{entry}")
    return names


def _waiting(st):
    """A proposal waits in Review for the request it answers: the two go into a backup together."""
    proposal = st.read_json("proposal.json", agent_written=True) if st.has("proposal.json") else None
    request = st.read_json("request.json") if st.has("request.json") else None
    if not isinstance(proposal, dict) or not isinstance(request, dict):
        return False
    return (
        request.get("kind") == "add"
        and bool(request.get("request_id"))
        and (proposal.get("request_id") == request.get("request_id"))
    )


def _checkin_waits(st):
    """The labels of the readings a check-in left waiting for Start check-in, or []."""
    obj = checkin_draft.read(st) if st.has(CHECKIN) else None
    if not obj or obj.get("state") != "kept" or not isinstance(obj.get("draft"), dict):
        return []
    draft = obj["draft"]
    waiting = {**(draft.get("values") or {}), **(draft.get("pending") or {})}
    labels = {s.get("id"): s.get("label") for s in draft.get("sites") or [] if isinstance(s, dict)}
    return [str(labels.get(mid) or mid) for mid in waiting]


def _not_restored(labels):
    """ "Weight waited for your check-in and isn't in this backup: it is in your record before it." """
    if not labels:
        return ""
    names = ", ".join(labels[:-1]) + " and " + labels[-1] if len(labels) > 1 else labels[0]
    many = len(labels) > 1
    return (
        f"{names} waited for your check-in and {'aren' if many else 'isn'}'t in this backup: "
        f"{'they are' if many else 'it is'} in your record before it."
    )


def summary_of(index_bytes, names):
    """What the record holds: its values (those still in it), their first and last day, its plans and documents."""
    entries = []
    for raw in index_bytes.splitlines():
        obj = store_mod._line(raw)
        if obj is not None:
            entries.append(obj)
    from . import record

    gone = record.gone(entries)
    days = sorted(
        str(e["date"])[:10]
        for e in entries
        if not e.get("void") and e["id"] not in gone and isinstance(e.get("date"), str) and "value" in e
    )
    return {
        "values": len(days),
        "first": days[0] if days else "",
        "last": days[-1] if days else "",
        "plans": sum(n.startswith("plans/") for n in names),
        "documents": sum(n.startswith("docs/") for n in names),
    }


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def _count(n, one, many):
    return f"{n:,} {one if n == 1 else many}"


def held_words(manifest, today):
    """ "Made Nov 16: 1,234 values from May 3, 2025 to Nov 15, 2 plans and 14 documents." in the engine's dates."""
    made = units.date_text(manifest["made"][:10], "us", today)
    values = _count(manifest["values"], "value", "values")
    if manifest["values"] and manifest.get("first") and manifest.get("last"):
        first = units.date_text(manifest["first"], "us", today)
        last = units.date_text(manifest["last"], "us", today)
        values += f" from {first} to {last}" if first != last else f" on {first}"
    rest = [_count(manifest["plans"], "plan", "plans"), _count(manifest["documents"], "document", "documents")]
    return f"Made {made}: {values}, {rest[0]} and {rest[1]}."


# ---- Back up ------------------------------------------------------------------------


def write_zip(st, target, now):
    """The record's own lasting files and the manifest, as one zip written atomically at `target`."""
    names = members(st)
    index = b""
    if "index.jsonl" in names:
        with open(st.p("index.jsonl"), "rb") as f:
            index = f.read()
    manifest = {"format": FORMAT, "made": now.isoformat(timespec="seconds"), **summary_of(index, names)}
    manifest["files"] = {n: _sha(st.p(n)) for n in names}
    os.makedirs(os.path.dirname(target), exist_ok=True)
    tmp = f"{target}.tmp-{os.getpid()}"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, store_mod.FILE_MODE)
    try:
        with os.fdopen(fd, "wb") as raw:
            with zipfile.ZipFile(raw, "w", zipfile.ZIP_DEFLATED) as zf:
                for n in names:
                    zf.write(st.p(n), n)
                zf.writestr(MANIFEST, json.dumps(manifest, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
            # on the disk before it is named, and its name with it (round 35, B-9)
            raw.flush()
            os.fsync(raw.fileno())
        os.chmod(tmp, store_mod.FILE_MODE)
        os.replace(tmp, target)
        store_mod.sync_folder(os.path.dirname(target))
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    return manifest


def free_name(where, day, title):
    """ "Vitruvian backup 2026-11-16.zip", then "… 2026-11-16 2.zip" the same day."""
    base = f"{title} {day.isoformat()}"
    name, n = f"{base}.zip", 2
    while os.path.lexists(os.path.join(where, name)):
        name, n = f"{base} {n}.zip", n + 1
    return os.path.join(where, name)


def held_by(st, importing_line, act):
    """The line `act` is refused with while a job may still write into the folder, or "": an import's, else an agent's
    job as Vitruvian can see it, with the way out (round 38, B-3: a closed plan terminal held both for two hours)."""
    from . import jobs

    if not st.exists():
        return ""
    if jobs.importing(st):
        return importing_line
    return jobs.waiting_line(st, act)


def back_up(ctx):
    """(result, refused line)."""
    if not ctx.store.exists() or not members(ctx.store):
        return None, NOTHING
    held = held_by(ctx.store, BUSY_BACKUP, "Back up")
    if held:
        return None, held
    where = folder(ctx)
    # under the record's lock, so no write lands between its files and its manifest, and read back before it is called
    # saved: a backup that wouldn't restore was found only on the day of the restore (round 35, M13)
    with ctx.store.locked():
        target = free_name(where, ctx.today, TITLE)
        write_zip(ctx.store, target, ctx.now)
    _, refused = check(target)
    if refused:
        os.unlink(target)
        return None, UNREAD
    shown = store_mod.shown_path(ctx.env, target)
    text = f"Saved as {shown}. {ANYONE}"
    return {"ok": True, "path": target, "text": text}, ""


# ---- Restore: check --------------------------------------------------------------------


def is_backup(path):
    """A zip Back up wrote: Add sends it nowhere, Restore from a backup takes it."""
    try:
        with zipfile.ZipFile(path) as zf:
            return MANIFEST in zf.namelist()
    except (OSError, zipfile.BadZipFile, ValueError, NotImplementedError, EOFError):
        # a zip Python can't open, a "version needed" past what it reads (round 35, D1-6), is no backup
        return False


def _is_link(info):
    return stat.S_ISLNK(info.external_attr >> 16)


def check(path):
    """(what the zip holds, refused line): the zip is a Vitruvian backup of a format this engine reads, holds only
    Vitruvian's own names, no link, no folder above its own, and every file matches the manifest. What it holds is
    read from its own files, never taken from the manifest's word."""
    try:
        zf = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile, ValueError, NotImplementedError, EOFError):
        return None, NOT_A_ZIP
    with zf:
        infos, manifest, refused = _opened(zf)
        refused = refused or _sums_refused(zf, infos, manifest)
        if refused:
            return None, refused
        index = zf.read("index.jsonl") if "index.jsonl" in manifest["files"] else b""
        return {"made": manifest["made"], "files": manifest["files"], **summary_of(index, manifest["files"])}, ""


def _opened(zf):
    """(its entries, its manifest, refused line): a zip is a backup of a format this engine reads, its members only
    Vitruvian's own names, each bounded, before anything of it is read through."""
    infos = zf.infolist()
    if MANIFEST not in [i.filename for i in infos]:
        return infos, None, NOT_OURS
    manifest = _manifest(zf)
    if manifest is None:
        return infos, None, NOT_OURS
    if manifest["format"] > FORMAT:
        return infos, None, NEWER
    return infos, manifest, _members_refused(infos, manifest)


def _manifest(zf):
    try:
        raw = zf.read(MANIFEST)
        manifest = json.loads(raw.decode("utf-8")) if len(raw) < CHUNK else None
    except (OSError, zipfile.BadZipFile, UnicodeDecodeError, ValueError, RuntimeError):
        return None
    if not isinstance(manifest, dict) or type(manifest.get("format")) is not int:
        return None
    if not isinstance(manifest.get("files"), dict) or not isinstance(manifest.get("made"), str):
        return None
    try:
        dt.date.fromisoformat(manifest["made"][:10])
    except ValueError:
        return None
    return manifest


def _sums_refused(zf, infos, manifest):
    """Every file read through once, its size held to what the zip says and its sha256 to the manifest's."""
    for info in infos:
        if info.filename == MANIFEST:
            continue
        h, size = hashlib.sha256(), 0
        try:
            with zf.open(info) as src:
                for block in iter(lambda: src.read(CHUNK), b""):
                    size += len(block)
                    if size > info.file_size:
                        return DAMAGED
                    h.update(block)
        except (OSError, zipfile.BadZipFile, EOFError, RuntimeError, NotImplementedError, ValueError):
            return DAMAGED
        if h.hexdigest() != manifest["files"][info.filename]:
            return DAMAGED
    return ""


def _packed_past(info):
    """A member that unpacks to far more than it is packed in, as no record's file does."""
    return info.file_size > (1 << 20) and info.file_size > RATIO_MOST * max(info.compress_size, 1)


def listed(path):
    """(the manifest's own word on what it holds, refused line) for the backups list: the manifest alone, bounded,
    never the index (round 38, M13). Restore reads the whole zip through check before it places anything."""
    try:
        zf = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile, ValueError, NotImplementedError, EOFError):
        return None, NOT_A_ZIP
    with zf:
        _, manifest, refused = _opened(zf)
        if refused:
            return None, refused
        said = {k: manifest.get(k) for k in ("values", "first", "last", "plans", "documents")}
        if not all(isinstance(said[k], int) for k in ("values", "plans", "documents")):
            return None, NOT_OURS
        return {"made": manifest["made"], "files": manifest["files"], **said}, ""


def _members_refused(infos, manifest):
    seen, total = set(), 0
    for info in infos:
        name = info.filename
        if name == MANIFEST:
            continue
        if _is_link(info):
            return LINKED.format(name=name)
        if not own(name) or name in seen or name not in manifest["files"]:
            return FOREIGN.format(name=name)
        if (name == "index.jsonl" and info.file_size > INDEX_MOST) or _packed_past(info):
            return TOO_BIG
        seen.add(name)
        total += info.file_size
    if total > MOST_BYTES:
        return TOO_BIG
    if seen != set(manifest["files"]):
        return DAMAGED
    return ""


# ---- Restore: place ----------------------------------------------------------------------


def _stage(zf, manifest, staging):
    """Each file out of the zip into the staging folder, its size held to what the zip says and its sha to the
    manifest's; False when one doesn't match."""
    for info in zf.infolist():
        if info.filename == MANIFEST:
            continue
        out = os.path.join(staging, *info.filename.split("/"))
        os.makedirs(os.path.dirname(out), mode=store_mod.DIR_MODE, exist_ok=True)
        h, size = hashlib.sha256(), 0
        fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, store_mod.FILE_MODE)
        with zf.open(info) as src, os.fdopen(fd, "wb") as dst:
            for block in iter(lambda: src.read(CHUNK), b""):
                size += len(block)
                if size > info.file_size:
                    return False
                h.update(block)
                dst.write(block)
            dst.flush()
            os.fsync(dst.fileno())
        if h.hexdigest() != manifest["files"][info.filename]:
            return False
    return True


def _place(st):
    """Moves the staged record into place: Vitruvian's own lasting files not in it go, each staged file replaces its
    own. Run again after a stop, it finishes the same restore: nothing in it depends on how far the last run got."""
    staging = st.p(RESTORING)
    with open(os.path.join(staging, COMMIT), encoding="utf-8") as f:
        keep = set(json.load(f)["files"])
    for name in members(st):
        if name not in keep:
            os.unlink(st.p(name))
    # the leftovers the backup doesn't hold: one it holds is placed below, and a restore run again after a stop keeps
    # the one it placed (round 40, B-4: the next verb took the restored request away, and the rows that waited with it)
    for name in LEFTOVERS:
        if name not in keep:
            st.remove(name)
    st.remove_old_reports()
    for name in sorted(keep):
        src = os.path.join(staging, *name.split("/"))
        if os.path.isfile(src):
            st.ensure(os.path.dirname(name) or None)
            os.replace(src, st.p(name))
    # a proposal restored without the request it answers locks Add: it is left out, said (round 38, H7)
    if st.has("proposal.json") and not _waiting(st):
        for name in ("proposal.json", "fixes.json", *WAITING):
            st.remove(name)
    elif st.has("proposal.json"):
        _answered(st)
    for sub in DIRS:
        path = st.p(sub)
        if os.path.isdir(path) and not os.path.islink(path) and not os.listdir(path):
            os.rmdir(path)
    shutil.rmtree(staging)
    store_mod.sync_folder(st.path)


def _answered(st):
    """The restored proposal answers its restored request: no older than it, as when it was written. Placed in name
    order, the proposal came first, and the Add read as still waiting for the agent: Stop waiting, then the next Add,
    took the rows that waited in Review (round 40, M4)."""
    asked = st.mtime("request.json")
    if asked is not None and (st.mtime("proposal.json") or 0) < asked:
        os.utime(st.p("proposal.json"), (asked, asked))


def finish(st):
    """A restore a stop interrupted: placed whole when it got as far as COMMIT, else dropped, the old record intact."""
    staging = st.p(RESTORING)
    if not os.path.isdir(staging) or os.path.islink(staging):
        return
    with st.locked():
        if not os.path.isdir(staging):
            return
        if os.path.isfile(os.path.join(staging, COMMIT)):
            _place(st)
        else:
            shutil.rmtree(staging)


def restore(ctx, path):
    """(result, refused line): the record before it saved beside the backup, then the backup placed whole."""
    manifest, refused = check(path)
    if refused:
        return None, refused
    held = held_by(ctx.store, BUSY, "Restore the backup")
    if held:
        return None, held
    st = ctx.store
    st.ensure()
    before = ""
    with st.locked():
        # a reading that waits now and isn't in the backup is named, kept in the record saved before it
        dropped = _checkin_waits(st) if CHECKIN not in manifest["files"] else []
        shown = (checkin_draft.read(st) or {}).get("notices")
        if members(st):
            where = os.path.dirname(os.path.abspath(path))
            before = free_name(where if os.access(where, os.W_OK) else folder(ctx), ctx.today, BEFORE)
            write_zip(st, before, ctx.now)
            # the record as it was is read back whole before anything of it is replaced
            if check(before)[1]:
                os.unlink(before)
                return None, UNREAD
        staging = st.p(RESTORING)
        if os.path.lexists(staging):
            shutil.rmtree(staging)
        os.makedirs(staging, mode=store_mod.DIR_MODE)
        with zipfile.ZipFile(path) as zf:
            if not _stage(zf, manifest, staging):
                shutil.rmtree(staging)
                return None, DAMAGED
        store_mod.sync_folder(staging)
        commit = os.path.join(staging, COMMIT)
        with open(commit + ".tmp", "w", encoding="utf-8") as f:
            json.dump({"files": sorted(manifest["files"])}, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(commit + ".tmp", commit)
        store_mod.sync_folder(staging)
        whole = "proposal.json" not in manifest["files"] or "request.json" in manifest["files"]
        _place(st)
        checkin_draft.count_at_least(st, shown)
    text = f"Restored the backup made {units.date_text(manifest['made'][:10], 'us', ctx.today)}."
    if not whole:
        text += " " + LEFT_OUT
    if dropped and before:
        text += " " + _not_restored(dropped)
    whole = None
    if before:
        # the sentence and the path apart, so the window keeps the path whole on a line (round 50, R49b-6)
        lead = text + " Your record before it is saved as"
        whole = {"lead": lead, "path": store_mod.shown_path(ctx.env, before) + "."}
        text = f"{whole['lead']} {whole['path']}"
    return {"ok": True, "text": text, "before": before, "whole": whole}, ""


def found(ctx):
    """The backups in Documents and Downloads, newest first: each one's name, folder and what it holds, or why not."""
    out = []
    for where in where_found(ctx):
        if not os.path.isdir(where):
            continue
        for entry in os.listdir(where):
            full = os.path.join(where, entry)
            if not (entry.startswith(TITLE) and entry.endswith(".zip")) or not os.path.isfile(full):
                continue
            manifest, refused = listed(full)
            held = held_words(manifest, ctx.today) if manifest and not refused else ""
            out.append(
                {
                    "path": full,
                    "name": entry,
                    "folder": store_mod.shown_path(ctx.env, where),
                    "held": held,
                    "refused": refused,
                    "_made": manifest["made"] if manifest else "",
                }
            )
    out.sort(key=lambda b: (b["_made"], b["name"]), reverse=True)
    for b in out:
        del b["_made"]
    return out


# ---- the verbs ------------------------------------------------------------------------------

NONE_FOUND = "No backup in {where}. Put the file Back up saved there, then try again."


def verb_backup(ctx, args):
    from . import cli

    if args:
        return cli.refuse("usage: backup")
    result, refused = back_up(ctx)
    return cli.refuse(refused) if refused else (result, cli.EXIT_OK)


def verb_backups(ctx, args):
    from . import cli

    if args:
        return cli.refuse("usage: backups")
    listed = found(ctx)
    where = " or ".join(store_mod.shown_path(ctx.env, w) for w in where_found(ctx))
    return {"ok": True, "backups": listed, "text": "" if listed else NONE_FOUND.format(where=where)}, cli.EXIT_OK


def verb_restore_backup(ctx, args):
    """restore-backup PATH: what the backup holds and the question; with --confirm restore, the restore."""
    from . import cli

    if len(args) not in (1, 3) or (len(args) == 3 and args[1:] != ["--confirm", "restore"]):
        return cli.refuse("usage: restore-backup <zip> [--confirm restore]")
    path = os.path.abspath(os.path.expanduser(args[0]))
    if os.path.islink(path) or not os.path.isfile(path):
        return cli.refuse("Vitruvian could not find that backup. Pick it again.")
    if len(args) == 1:
        manifest, refused = check(path)
        if refused:
            return cli.refuse(refused)
        ask = ASK if ctx.store.exists() and members(ctx.store) else ASK_EMPTY
        return {"ok": True, "path": path, "held": held_words(manifest, ctx.today), "ask": ask}, cli.EXIT_OK
    result, refused = restore(ctx, path)
    return cli.refuse(refused) if refused else (result, cli.EXIT_OK)


VERBS = {"backup": verb_backup, "backups": verb_backups, "restore-backup": verb_restore_backup}
