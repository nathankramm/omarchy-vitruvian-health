"""Plain errors (round 26, D242; review #20, F13): a failure names its kind and where its log is, instead of always
"restart the shell", and a failed import keeps its cause. The log is engine.log in the data folder, kept small."""

import datetime as dt
import os
import sqlite3
import traceback
import xml.etree.ElementTree as ET
import zipfile
import zlib
from xml.parsers import expat

from . import store as store_mod

LOG = "engine.log"
# past this the log starts over: it holds the last failures, never a history
MAX_LOG = 256 * 1024
# the exit code of a verb that failed (1 is a refusal, 2 a usage error)
EXIT_FAILED = 3
# where the window's own log is: the Omarchy shell's, read with Quickshell's own command
SHELL_LOG = "the shell's log (quickshell log -p /usr/share/omarchy/shell)"


def write(store, what, error):
    """Appends the failure and its traceback to the data folder's engine.log, 0600; nothing when the folder isn't
    there (a read verb never makes it). Returns the log's path, or ""."""
    if not store.exists():
        return ""
    path = store.p(LOG)
    text = f"--- {dt.datetime.now().astimezone().isoformat(timespec='seconds')} {what}\n"
    text += "".join(traceback.format_exception(error))
    try:
        if os.path.exists(path) and os.path.getsize(path) > MAX_LOG:
            os.unlink(path)
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, store_mod.FILE_MODE)
        with os.fdopen(fd, "a", encoding="utf-8") as f:
            f.write(text)
        os.chmod(path, store_mod.FILE_MODE)
    except OSError:
        return ""
    return path


def kind(error):
    """ "record": the data folder or a file in it can't be read or written; "bug": anything else."""
    return "record" if isinstance(error, OSError) else "bug"


def message(env, store, error, log):
    """What the window says: the kind, what to do, and where the log is."""
    where = f" The details are in {store_mod.shown_path(env, log) if log else SHELL_LOG}."
    if kind(error) == "record":
        why = (error.strerror or "it can't be read").lower()
        outside = _outside(store, error)
        if outside:
            # the path it came from, never the data folder for a file elsewhere (round 28, review #28)
            return f"Vitruvian can't use {store_mod.shown_path(env, outside)}: {why}. Check that you own it.{where}"
        folder = store_mod.shown_path(env, store.path)
        return f"Vitruvian can't use its data folder, {folder}: {why}. Check that you own it and its files.{where}"
    return f"Vitruvian's engine hit a problem it didn't expect. Restarting won't fix it.{where}"


def _outside(store, error):
    """The path an OSError names when it is outside the data folder, else ""."""
    path = getattr(error, "filename", None)
    if not isinstance(path, str) or not path:
        return ""
    real, folder = os.path.realpath(path), os.path.realpath(store.path)
    return "" if real == folder or real.startswith(folder + os.sep) else path


def verb_failed(env, store, verb, error):
    """The one JSON answer of a verb that failed: {"ok": false, "error", "failure": {"kind", "log"}}."""
    log = write(store, verb, error)
    if not log:
        # the window logs what the engine printed: the shell's log holds it then
        traceback.print_exception(error)
    out = {"ok": False, "error": message(env, store, error, log), "failure": {"kind": kind(error), "log": log}}
    return out, EXIT_FAILED


def cause(error):
    """Why an export couldn't be read, in a person's words (F13: the cause went nowhere)."""
    # a damaged part of a zip fails to unpack as zlib's error (round 30, D1-8: "something … didn't expect (error)")
    if isinstance(error, (zipfile.BadZipFile, zlib.error)):
        return "it isn't a whole zip file"
    if isinstance(error, EOFError):
        return "the file ends early"
    if isinstance(error, (ET.ParseError, expat.ExpatError)):
        line = getattr(error, "lineno", None) or getattr(error, "position", (None,))[0]
        return f"its XML is damaged near line {line:,}" if line else "its XML is damaged"
    if isinstance(error, sqlite3.DatabaseError):
        return "its database is damaged"
    if isinstance(error, MemoryError):
        return "it is too large to read on this computer"
    if isinstance(error, OSError):
        return (error.strerror or "it can't be read").lower()
    if error.__class__.__name__ == "NotAnExport":
        return str(error)
    return f"something Vitruvian didn't expect ({error.__class__.__name__})"
