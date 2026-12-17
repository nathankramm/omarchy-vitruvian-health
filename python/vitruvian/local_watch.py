"""local-watch <request id> <model>: beside a document the local model reads (round 64, item 3). Every 15 s it reads
free memory and the model's state: a server that goes away is said at once (R62-8), and under the 3 GiB floor
Vitruvian stops waiting for the read and saves nothing from it. It never stops the model (round 68, the marketplace
review of 0.1.13): Omarchy's launcher starts it, so no read can tell a server is its own, and only the person's click
on Stop the local model stops it (local_offer)."""

import os
import time

from . import cli, clock, intake, jobs, localmodel, reader
from .clock import iso

SECONDS = 15
# a server that was up and is now one of these has gone; "" (status unreadable) is never taken for gone
DOWN = ("failed", "inactive", "deactivating")
# the read ends and the model is left on: only the person's click stops it (round 68)
MEMORY_SHORT = (
    "This computer ran short of memory, so Vitruvian stopped waiting for this read. Nothing from it was saved. Try "
    "again with fewer apps open, or read it with {agent}."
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


def end(ctx, req, why, short_of_memory=False):
    """The person stops waiting, as Stop waiting does, and the window says `why`; under the floor, the card's offer to
    stop the model says it while the model runs (round 68)."""
    with ctx.store.locked():
        now = ctx.store.read_json("request.json")
        if isinstance(now, dict) and now.get("request_id") == req.get("request_id") and now.get("kind") == "add":
            ended = {"kind": jobs.ADD_STOPPED, "stopped": iso(clock.now(ctx.env)), "ended": why}
            if short_of_memory:
                ended["short_of_memory"] = True
            ctx.store.write_json("request.json", {**now, **ended})
    jobs.tidy(ctx.store)


def tick(ctx, first, seen_up):
    """One look at the read `first` started. (go on, seen_up): False once the read has ended, whatever ended it. The
    model is left running, whatever ended it."""
    req = _local(ctx.store, first["request_id"])
    if req is None or finished(ctx.store, req):
        return False, seen_up
    free = localmodel.available_gib(ctx.env)
    if free is not None and free < localmodel.FLOOR_GIB:
        end(ctx, req, MEMORY_SHORT.format(agent=reader.who(ctx.agent)), short_of_memory=True)
        return False, seen_up
    state = localmodel.state(ctx.env, first["recipe"])
    if state in localmodel.RUNNING:
        return True, True
    if (seen_up and state in DOWN) or state == "failed":
        what = jobs.document_name(jobs.read_request(ctx.store))
        end(ctx, req, SERVER_GONE.format(name=what, agent=reader.who(ctx.agent)))
        return False, seen_up
    return True, seen_up


USAGE = "usage: local-watch <request id> <model>"


def verb_local_watch(ctx, args):
    """The read it watches comes on its command line: another Add can take request.json before its first look."""
    if len(args) != 2:
        return cli.refuse(USAGE)
    first = {"request_id": args[0], "recipe": args[1]}
    seconds = interval(ctx.env)
    go, seen_up = True, False
    while go:
        go, seen_up = tick(ctx, first, seen_up)
        if go:
            time.sleep(seconds)
    return {"ok": True}, cli.EXIT_OK
