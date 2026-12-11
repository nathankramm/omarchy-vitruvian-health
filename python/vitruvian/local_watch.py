"""local-watch <request id> <model> started|running: beside a document the local model reads (round 64, item 3).
Every 15 s it reads free memory and the model's state: at the 3 GiB floor it stops the model and says why; a server
that goes away is said at once (R62-8). When the read ends (its check passed, the person stopped waiting, its 10
minutes ran out, or another Add took its place), the model stops only if this read started it."""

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


def release(env, req):
    """After the read: the model stops only when this read started it."""
    local = req.get("local") or {}
    if local.get("started") is True and localmodel.running(env, local.get("recipe") or ""):
        localmodel.stop(env, local["recipe"])


def _taken_over(store, first):
    """Another Add took this one's place; its model is left alone when the new read uses it too."""
    now = store.read_json("request.json")
    local = now.get("local") if isinstance(now, dict) else None
    return isinstance(local, dict) and local.get("recipe") == first["local"].get("recipe")


def tick(ctx, first, seen_up):
    """One look at the read `first` started. (go on, seen_up): False once the read has ended, whatever ended it."""
    req = _local(ctx.store, first["request_id"])
    if req is None:
        if not _taken_over(ctx.store, first):
            release(ctx.env, first)
        return False, seen_up
    recipe = req["local"].get("recipe") or ""
    if finished(ctx.store, req):
        release(ctx.env, req)
        return False, seen_up
    free = localmodel.available_gib(ctx.env)
    if free is not None and free < localmodel.FLOOR_GIB:
        # at the floor the model stops whoever started it: the computer comes first
        localmodel.stop(ctx.env, recipe)
        end(ctx, req, MEMORY_STOPPED.format(agent=reader.who(ctx.env)))
        return False, seen_up
    state = localmodel.state(ctx.env, recipe)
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
