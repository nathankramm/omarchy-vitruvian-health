"""One status line for whatever is running (round 26, D241): an import with how far it has read, an agent's job with
how long it has run, then its result until the person closes it or the next job's takes its place (round 78, item 103:
a result went after 20 seconds, a refusal before it was read). The window paints it under the header on every tab;
nothing here is a number the window works out."""

from . import intake, jobs, notices, views_plan


def _reads(v, req):
    """Who reads the document: the local model for a local read (round 64), else the agent its Add opened (round 74)."""
    return views_plan.agent_name(v, start=False)


def _minutes(store, name):
    """ " · 2 min" once a minute has passed, counting up; "" before."""
    age = jobs.age_of(store, name)
    if age is None or age < 60:
        return ""
    return f" · {int(age // 60)} min"


def _line(kind, text, running, progress=None, stop="", link="", said="", good=True):
    """`stop` is the verb Stop waiting runs, for a run Vitruvian can't watch (round 35, F-2), or Stop import's. `said`:
    a result's id, which × closes it by (notices.py); "" while a job runs. `good`: false for a result that is a problem
    (a refused file, an agent that didn't answer), painted in the attention color."""
    link = link or (STOP_WAITING if stop else "")
    out = {"kind": kind, "text": text, "running": running, "progress": progress, "link": link, "action": stop}
    return out | {"id": said, "good": good}


# an agent whose terminal Vitruvian can't see (only an agent that takes its prompt on its command line is watched,
# round 23): the line says it waits, never that the agent "is reading", and the way out is there at once (round 35,
# F-2: a closed Codex terminal locked Add for 10 minutes and the plan for 15 behind "is reading")
STOP_WAITING = "Stop waiting ›"
# a running import's way out, there from its start (round 38, D2-8)
STOP_IMPORT = "Stop import ›"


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
    if jobs.unwatched(v.store):
        waiting = f"Waiting for {_reads(v, req)}'s answer about {jobs.document_name(req)}{took}"
        return _line("add", waiting, True, None, "add-stop")
    text = f"{views_plan.agent_name(v)} is reading {jobs.document_name(req)} in a terminal window{took}"
    return _line("add", text, True)


def coaching_line(v):
    took = _minutes(v.store, "request.json")
    if jobs.unwatched(v.store):
        return _line(
            "coach", f"Waiting for {views_plan.agent_name(v, start=False)}'s plan{took}", True, None, "coach-reset"
        )
    text = f"{views_plan.agent_name(v)} is writing your plan in a terminal window{took}"
    return _line("coach", text, True)


def results(v, built):
    """Every finished job's result the card can say, each by the file that says it: the import's, the document's (or
    that the agent didn't answer, or the local model stopped), that the plan is ready."""
    store = v.store
    status = store.read_json("status.json")
    if isinstance(status, dict) and status.get("state") in ("done", "failed"):
        message = str((built.get("import") or status).get("message") or "")
        yield "import", message, "status.json", status.get("state") == "done"
    # the agent didn't answer; the local model stopped short of memory, or its server went (round 64)
    if (jobs.unanswered(store) or jobs.ended_why(store)) and built["job_notice"]:
        yield "add", built["job_notice"], "request.json", False
    banner = built.get("intake")
    if banner:
        yield "add", banner["text"], intake.BANNER, True
    if jobs.came_back(store):
        yield "coach", views_plan.ready_text(v), "plan-check.json", True


def result_line(v, built):
    """The newest finished job's result the person hasn't closed; else nothing. A newer job's takes its place."""
    store = v.store
    shown = []
    for kind, text, name, good in results(v, built):
        said = notices.open_id(store, name)
        if text and said:
            shown.append((store.mtime(name) or 0, kind, text, said, good))
    if not shown:
        return _line("", "", False)
    _at, kind, text, said, good = max(shown, key=lambda s: s[0])
    return _line(kind, text, False, said=said, good=good)


def line(v, built, extra):
    """The card's `activity`: what runs now, else the last result while it is new."""
    if extra.get("importing"):
        return importing_line(v.store)
    if extra.get("adding"):
        return adding_line(v)
    if extra.get("coaching"):
        return coaching_line(v)
    return result_line(v, built)
