"""One status line for whatever is running (round 26, D241): an import with how far it has read, an agent's job with
how long it has run, then its result for a short while. The window paints it under the header on every tab; nothing
here is a number the window works out."""

import time

from . import agent, held_imports, intake, jobs, views_plan

# a finished job's result stays on the card this long; the window shows it for 20 s of that
RESULT_SECONDS = 2 * 60


def _who(env):
    name = agent.default_agent(env)
    return agent.display_name(name) if name else "Your agent"


def _age(store, name):
    written = store.mtime(name)
    return None if written is None else time.time() - written


def _minutes(store, name):
    """ " · 2 min" once a minute has passed, counting up; "" before."""
    age = _age(store, name)
    if age is None or age < 60:
        return ""
    return f" · {int(age // 60)} min"


def _fresh(store, name):
    age = _age(store, name)
    return age is not None and age < RESULT_SECONDS


def _line(kind, text, running, progress=None, stop="", link=""):
    """`stop` is the verb Stop waiting runs, for a run Vitruvian can't watch (round 35, F-2), or Stop import's."""
    link = link or (STOP_WAITING if stop else "")
    return {"kind": kind, "text": text, "running": running, "progress": progress, "link": link, "action": stop}


# an agent whose terminal Vitruvian can't see (only an agent that takes its prompt on its command line is watched,
# round 23): the line says it waits, never that the agent "is reading", and the way out is there at once (round 35,
# F-2: a closed Codex terminal locked Add for 10 minutes and the plan for 15 behind "is reading")
STOP_WAITING = "Stop waiting ›"
# a running import's way out, there from its start (round 38, D2-8)
STOP_IMPORT = "Stop import ›"


def _unwatched(req):
    """A request that says its run can't be watched; one from before round 23 says nothing and waits as before."""
    return isinstance(req, dict) and req.get("watch") is False


def importing_line(store):
    """ "Importing export.zip · 45%", from the bytes the import has read; the share never reads 100% while it runs."""
    status = store.read_json("status.json") or {}
    name = status.get("name") or "your export"
    share = status.get("progress")
    if not isinstance(share, (int, float)) or isinstance(share, bool):
        return _line("import", f"Importing {name}", True, None, "import-stop", STOP_IMPORT)
    share = min(max(float(share), 0.0), 0.99)
    return _line("import", f"Importing {name} · {int(share * 100)}%", True, round(share, 2), "import-stop", STOP_IMPORT)


def adding_line(v):
    req = jobs.read_request(v.store)
    took = _minutes(v.store, "request.json")
    if _unwatched(req):
        return _line(
            "add", f"Waiting for {_who(v.env)}'s answer about {jobs.document_name(req)}{took}", True, None, "add-stop"
        )
    text = f"{_who(v.env)} is reading {jobs.document_name(req)} in a terminal window{took}"
    return _line("add", text, True)


def coaching_line(v):
    took = _minutes(v.store, "request.json")
    if _unwatched(v.store.read_json("request.json")):
        return _line("coach", f"Waiting for {_who(v.env)}'s plan{took}", True, None, "coach-reset")
    text = f"{_who(v.env)} is writing your plan in a terminal window{took}"
    return _line("coach", text, True)


def result_line(v, built):
    """The last job's result while it is new: the import's, the document's (or that the agent didn't answer), or that
    the plan is ready; else nothing."""
    store = v.store
    status = store.read_json("status.json")
    if isinstance(status, dict) and status.get("state") in ("done", "failed") and _fresh(store, "status.json"):
        return _line("import", str((built.get("import") or status).get("message") or ""), False)
    if jobs.unanswered(store) and _wait_ended_lately(store):
        return _line("add", built["job_notice"], False)
    banner = built.get("intake")
    if banner and _fresh(store, intake.BANNER):
        return _line("add", banner["text"], False)
    if (built.get("review") or {}).get("id") not in (None, held_imports.ID) and _fresh(store, intake.CHECKED):
        return _line("add", f"Values from {jobs.document_name(jobs.read_request(store))} wait in Review.", False)
    if jobs.came_back(store) and _fresh(store, "plan-check.json"):
        return _line("coach", views_plan.ready_text(v), False)
    return _line("", "", False)


def _wait_ended_lately(store):
    """An Add's wait ended a little while ago: its 10 minutes ran out, or its terminal closed sooner."""
    age = _age(store, "request.json")
    return age is not None and age < jobs.ADD_WAIT_SECONDS + RESULT_SECONDS


def line(v, built, extra):
    """The card's `activity`: what runs now, else the last result while it is new."""
    if extra.get("importing"):
        return importing_line(v.store)
    if extra.get("adding"):
        return adding_line(v)
    if extra.get("coaching"):
        return coaching_line(v)
    return result_line(v, built)
