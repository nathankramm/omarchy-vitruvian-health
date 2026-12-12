"""local-watch <request id> <model> started|running: beside a document the local model reads (round 64, item 3).
Every 15 s it reads free memory and the model's state; a server that goes away is said at once (R62-8). Vitruvian
stops only the server its read started (round 66, the marketplace review): the first one up after the read began, when
none ran before it, told by systemd's id for that start. At the 3 GiB floor it stops that one, or else stops waiting
and leaves the model on; when the read ends (its check passed, the person stopped waiting, its 10 minutes ran out, or
another Add took its place) it stops that one only."""

import os
import time

from . import cli, clock, intake, jobs, localmodel, reader
from .clock import iso

SECONDS = 15
# a server that was up and is now one of these has gone; "" (status unreadable) is never taken for gone
DOWN = ("failed", "inactive", "deactivating")
MEMORY_STOPPED = (
    "The local model was stopped: this computer ran short of memory. Nothing from this document was saved. Try again "
    "with fewer apps open, or read it with {agent}."
)
# a model this read didn't start is never stopped, at the floor either: the read ends and says why it's still on
MEMORY_LEFT_ON = (
    "This computer ran short of memory, so Vitruvian stopped waiting for this read. Nothing from it was saved. {why} "
    "Try again with fewer apps open, or read it with {agent}."
)
# whose the server up now is
MINE, BEFORE, OTHER, UNKNOWN = "mine", "before", "other", "unknown"
LEFT_ON = {
    BEFORE: "The local model was already running before this read, so Vitruvian left it on.",
    OTHER: "The local model running now isn't the one this read started, so Vitruvian left it on.",
    UNKNOWN: "Vitruvian couldn't tell that the local model is the one this read started, so it didn't stop it.",
}
SERVER_GONE = (
    "The local model stopped before it finished reading {name}. Nothing from it was saved. Try again, or read it "
    "with {agent}."
)


def interval(env):
    """15 s; VITRUVIAN_WATCH_SECONDS in a test."""
    try:
        return max(float(env.get("VITRUVIAN_WATCH_SECONDS") or SECONDS), 0.05)
    except ValueError:
        return SECONDS


def _local(store, rid):
    """This read's `local` while its request is still the one asked, else None."""
    req = store.read_json("request.json")
    if not isinstance(req, dict) or req.get("request_id") != rid or not isinstance(req.get("local"), dict):
        return None
    return req


def finished(store, req):
    """The read is over: answered and checked, stopped, or past its wait."""
    rid = req.get("request_id")
    if req.get("kind") != "add" or store.has(os.path.join("proposals", f"{rid}.json")):
        return True
    if intake.checked_for(store, rid):
        return True
    asked = store.mtime("request.json")
    return asked is None or time.time() - asked > jobs.ADD_WAIT_SECONDS


def end(ctx, req, why):
    """The person stops waiting, as Stop waiting does, and the window says `why`."""
    with ctx.store.locked():
        now = ctx.store.read_json("request.json")
        if isinstance(now, dict) and now.get("request_id") == req.get("request_id") and now.get("kind") == "add":
            stopped = iso(clock.now(ctx.env))
            ctx.store.write_json("request.json", {**now, "kind": jobs.ADD_STOPPED, "stopped": stopped, "ended": why})
    jobs.tidy(ctx.store)


def whose(env, local):
    """(whose, local): MINE when the server up now is the start this read made, BEFORE when the model ran before the
    read, OTHER when it has started again since, UNKNOWN when none is up or systemd can't say. The read's own start is
    the first one seen up after it began, when none ran before it: `local` comes back naming it."""
    if local.get("started") is not True:
        return BEFORE, local
    now = localmodel.server(env, local.get("recipe") or "")
    if not now:
        return UNKNOWN, local
    if not local.get("server"):
        return MINE, {**local, "server": now}
    return (MINE if now == local["server"] else OTHER), local


def release(env, req):
    """After the read: the model stops only when the server up now is the one this read started."""
    mine, local = whose(env, req.get("local") or {})
    if mine == MINE:
        localmodel.stop(env, local["recipe"])


def _taken_over(store, first):
    """Another Add took this one's place; its model is left alone when the new read uses it too."""
    now = store.read_json("request.json")
    local = now.get("local") if isinstance(now, dict) else None
    return isinstance(local, dict) and local.get("recipe") == first["local"].get("recipe")


def _keep(ctx, rid, server):
    """The server this read started, kept in its request too, for Stop waiting's release. The request keeps its time:
    its 10 minutes and the status line's minutes count from it."""
    path = ctx.store.p("request.json")
    with ctx.store.locked():
        now = ctx.store.read_json("request.json")
        if not (isinstance(now, dict) and now.get("request_id") == rid and isinstance(now.get("local"), dict)):
            return
        try:
            asked = os.stat(path)
        except OSError:
            return
        ctx.store.write_json("request.json", {**now, "local": {**now["local"], "server": server}})
        os.utime(path, ns=(asked.st_atime_ns, asked.st_mtime_ns))


def _claim(ctx, first):
    """The watcher's own `local` (its command line's), naming this read's server once it is first seen up."""
    if first["local"].get("started") is not True or first["local"].get("server"):
        return first["local"]
    mine, local = whose(ctx.env, first["local"])
    if mine == MINE:
        _keep(ctx, first["request_id"], local["server"])
    return local


def _at_the_floor(ctx, req, local):
    """Short of memory: the read ends, and its model stops only when this read started it."""
    mine, local = whose(ctx.env, local)
    agent = reader.who(ctx.env)
    if mine == MINE:
        localmodel.stop(ctx.env, local["recipe"])
        end(ctx, req, MEMORY_STOPPED.format(agent=agent))
        return
    end(ctx, req, MEMORY_LEFT_ON.format(why=LEFT_ON[mine], agent=agent))


def tick(ctx, first, seen_up):
    """One look at the read `first` started. (go on, seen_up): False once the read has ended, whatever ended it.
    `first` keeps the read's own server once it is seen (_claim)."""
    req = _local(ctx.store, first["request_id"])
    if req is None:
        if not _taken_over(ctx.store, first):
            release(ctx.env, first)
        return False, seen_up
    first["local"] = _claim(ctx, first)
    if finished(ctx.store, req):
        release(ctx.env, first)
        return False, seen_up
    free = localmodel.available_gib(ctx.env)
    if free is not None and free < localmodel.FLOOR_GIB:
        _at_the_floor(ctx, req, first["local"])
        return False, seen_up
    state = localmodel.state(ctx.env, first["local"]["recipe"])
    if state in localmodel.RUNNING:
        return True, True
    if (seen_up and state in DOWN) or state == "failed":
        what = jobs.document_name(jobs.read_request(ctx.store))
        end(ctx, req, SERVER_GONE.format(name=what, agent=reader.who(ctx.env)))
        return False, seen_up
    return True, seen_up


USAGE = "usage: local-watch <request id> <model> started|running"


def verb_local_watch(ctx, args):
    """The read it watches comes on its command line: another Add can take request.json before its first look."""
    if len(args) != 3 or args[2] not in ("started", "running"):
        return cli.refuse(USAGE)
    first = {"request_id": args[0], "local": {"recipe": args[1], "started": args[2] == "started"}}
    seconds = interval(ctx.env)
    go, seen_up = True, False
    while go:
        go, seen_up = tick(ctx, first, seen_up)
        if go:
            time.sleep(seconds)
    return {"ok": True}, cli.EXIT_OK
