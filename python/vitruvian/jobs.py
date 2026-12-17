"""What the running jobs are doing, read from their files (D112): an import, an Add sent to the
agent, a plan being written. Two jobs never overlap, and one that went quiet says so (U8–U10)."""

import os
import time

from . import intake, runs, unzip

IMPORT_STALE_SECONDS = 15 * 60
# the window waits at most 10 minutes for an agent's proposal (D112)
ADD_WAIT_SECONDS = 10 * 60
# a notice about one import or document ends on its own a week on, or at the next import or document (round 72)
NOTICE_SECONDS = 7 * 24 * 60 * 60
COACHING_SECONDS = 2 * 60 * 60
# a run took under 2 minutes on the bench; past this the tab offers a way out (Q41)
STUCK_SECONDS = 15 * 60
# an agent Vitruvian can't watch that never answers: its zip's copy goes a day after the Add, with its job (round 40,
# D1-5: a closed Codex terminal left up to 1 GB of documents in unpacked/ for good)
UNWATCHED_KEEP_SECONDS = 24 * 60 * 60
# an agent runs plan-check moments after it writes plan.json: this is what "moments" allows
UNCHECKED_SECONDS = 2 * 60
IMPORT_STOPPED = "The import stopped before it finished. Add the file again."
# what status.json keeps for the check below, never painted (the card's import is its state and message)
IMPORT_PROCESS = ("pid", "verb", "run", "name", "progress", "writing")
TYPED = "your typed note"
# an Add the person stopped waiting for (round 35, F-2): it waits no more, its late answer is refused, its files go
ADD_STOPPED = "add-stopped"


def age_of(store, name):
    written = store.mtime(name)
    return None if written is None else time.time() - written


def gone(req, age):
    """The run `req` launched has no process left a minute on: its terminal closed, or never opened (round 23). Only a
    request that says it can be watched (its agent takes the prompt on its command line), and never where the process
    table can't be read."""
    if not isinstance(req, dict) or not req.get("watch") or age is None or age < runs.GONE_SECONDS:
        return False
    return runs.carried(req.get("request_id")) is False


def importing(store):
    """An import is running: status.json says so and was written recently, and the import's own process, which it
    names, is still there (round 23). The window's "starting" gets a minute for that process to write."""
    status = store.read_json("status.json")
    if not isinstance(status, dict) or status.get("state") not in ("starting", "running"):
        return False
    age = age_of(store, "status.json")
    if age is None or age >= IMPORT_STALE_SECONDS:
        return False
    if "pid" in status:
        return runs.running(status["pid"], status.get("verb") or "") is not False
    return status["state"] == "running" or age < runs.GONE_SECONDS


def import_status(store):
    """The card's import block. A killed import leaves "running" behind, and missing data must not
    read as still on its way (M-111)."""
    status = store.read_json("status.json")
    if not isinstance(status, dict) or "__error__" in status:
        return None
    shown = {k: v for k, v in status.items() if k not in IMPORT_PROCESS}
    if status.get("state") in ("starting", "running") and not importing(store):
        return {**shown, "state": "failed", "message": IMPORT_STOPPED}
    return shown


def opened_agent(store, name="request.json"):
    """(the agent a job opened, as Omarchy's defaults named it then, its local model): the line is "" for a request an
    earlier version wrote, which kept none, and the words about it name the default, as before (round 74, #17946); the
    model's id says the computer that runs it (round 75)."""
    req = store.read_json(name)
    kept = [req.get(key) if isinstance(req, dict) else None for key in ("agent", "local_model")]
    line, model = (value if isinstance(value, str) else "" for value in kept)
    return line, model


def alive(req):
    """A watched agent's run still carries the request's id: its terminal is open (round 23)."""
    return isinstance(req, dict) and bool(req.get("watch")) and runs.carried(req.get("request_id")) is True


def adding(store):
    """An Add sent to the agent has no proposal yet (and was sent in the last 10 minutes)."""
    req = store.read_json("request.json")
    if not isinstance(req, dict) or req.get("kind") != "add":
        return False
    asked = store.mtime("request.json")
    if asked is None or time.time() - asked > ADD_WAIT_SECONDS or gone(req, time.time() - asked):
        return False
    # D168: the agent's own proposal-check saves the ready rows; wait for it to pass
    if store.has(os.path.join("proposals", f"{req.get('request_id')}.json")):
        return False
    answered = store.mtime("proposal.json")
    if answered is None or answered < asked:
        return True
    return not intake.checked_for(store, req.get("request_id"))


def stopped(store):
    """The person stopped waiting for the last Add (round 35, F-2): a proposal.json its agent writes late answers
    nothing."""
    req = store.read_json("request.json")
    return isinstance(req, dict) and req.get("kind") == ADD_STOPPED


# the person's own name for what an Add sent, beside request.json, which the agent reads: a file's name, sentence-shaped
# or not, never reaches the request the agent is told to read (round 37, R24-D2)
NAME_FILE = "request-name.json"


def read_request(store):
    """request.json with its document's name put back from NAME_FILE, for the window and the record; a request from
    before round 37 keeps the name it holds."""
    req = store.read_json("request.json")
    if not isinstance(req, dict) or not isinstance(req.get("document"), dict):
        return req
    kept = store.read_json(NAME_FILE)
    if isinstance(kept, dict) and kept.get("request_id") == req.get("request_id") and isinstance(kept.get("name"), str):
        return {**req, "document": {**req["document"], "name": kept["name"]}}
    return req


def document_name(req):
    """The name of the document an Add sent, as the window shows it: "your typed note" for one typed."""
    doc = (req.get("document") if isinstance(req, dict) else None) or {}
    name = str(doc.get("name") or "your document")
    return TYPED if doc.get("typed") or name.startswith("Typed note") else name


def tidy(store):
    """A zip's scratch copy goes once its Add no longer waits: the agent answered, or the wait ended (round 26); never
    while a watched agent's run is still open with no answer yet, which may still be reading it (round 28, review #22:
    a long zip went at 10 minutes, half read). The next Add takes it, since that agent's late answer is never saved."""
    req = store.read_json("request.json")
    if not isinstance(req, dict) or not req.get("unpacked") or adding(store):
        return
    answered = store.has("proposal.json") or store.has(os.path.join("proposals", f"{req.get('request_id')}.json"))
    # an agent Vitruvian can't watch may still be reading at 10 minutes, and its late answer saves: its files stay
    # until it answers, Discard, or the next Add (round 30, M15: Codex lost a 40-file zip at 11 minutes)
    if (alive(req) or not req.get("watch")) and not answered and req.get("kind") != ADD_STOPPED and not _ended(store):
        return
    unzip.tidy(req["unpacked"], store.p(unzip.FOLDER))


def _ended(store):
    """An unwatched Add with no answer a day after it was sent: its job has ended."""
    asked = store.mtime("request.json")
    return asked is not None and time.time() - asked >= UNWATCHED_KEEP_SECONDS


def sweep(store):
    """A scratch folder no job reads, left by an import that was killed (Health Connect's database, review D7), goes
    once it is older than an import may run; never while an import runs."""
    parent = store.p(unzip.FOLDER)
    if not os.path.isdir(parent) or importing(store):
        return
    for name in os.listdir(parent):
        folder = os.path.join(parent, name)
        age = time.time() - os.lstat(folder).st_mtime
        if folder not in _job_folders(store) and age >= IMPORT_STALE_SECONDS:
            unzip.tidy(folder, parent)


def _job_folders(store):
    """The folders a job's agent works in, its zip's copy and its own: each stays until its job ends and the next job
    takes it, never swept under a running agent (round 40, M18: a plan's folder went 15 minutes in, and the agent's
    plan-check then failed in a folder that was gone)."""
    out = set()
    for name, agent_written in (("request.json", False), ("agent-test.json", True), (ASK_FILE, False)):
        req = store.read_json(name, agent_written=agent_written)
        if isinstance(req, dict):
            out |= {req[k] for k in ("unpacked", "workspace") if isinstance(req.get(k), str)}
    return out


def stable_free(store):
    """Whether a new job may take the one job folder (unzip.AGENT_FOLDER): no other job's agent may still be in it, an
    import reading it, an Add or a plan waiting, or a terminal left open there. Else the job gets a folder of its
    own."""
    folder = os.path.join(store.p(unzip.FOLDER), unzip.AGENT_FOLDER)
    if folder not in _job_folders(store):
        return True
    test = store.read_json("agent-test.json", agent_written=True)
    testing = isinstance(test, dict) and runs.carried(test.get("request_id")) is True
    return not (importing(store) or adding(store) or plan_writing(store) or request_open(store) or testing)


def unanswered(store):
    """The document an Add sent and never heard back about, or "": it is listed nowhere, and the
    person may think it is in the index (M-107)."""
    req = read_request(store)
    if not isinstance(req, dict) or req.get("kind") != "add" or adding(store):
        return ""
    if store.has("proposal.json") or store.has(os.path.join("proposals", f"{req.get('request_id')}.json")):
        return ""
    return (req.get("document") or {}).get("name") or ""


def ended_why(store):
    """Why the local model's read ended without an answer, as its watcher said it (round 64), or ""."""
    req = store.read_json("request.json")
    if not isinstance(req, dict) or req.get("kind") != ADD_STOPPED:
        return ""
    return str(req.get("ended") or "")


def notice(store):
    """The line a job that went quiet leaves in the window, or "": for a week, and only until the next import or
    document (round 72)."""
    name = unanswered(store)
    said = ended_why(store) or (f"Your agent didn't answer about {name}. Add it again." if name else "")
    if said and _since(store, "request.json") and not _import_after(store, store.mtime("request.json")):
        return said
    status = import_status(store)
    if not (status and status.get("state") == "failed") or not _since(store, "status.json"):
        return ""
    return "" if _document_after(store, store.mtime("status.json")) else status["message"]


def _since(store, name):
    """`name` was written in the last week."""
    age = age_of(store, name)
    return age is not None and age <= NOTICE_SECONDS


def _import_after(store, written):
    status = store.read_json("status.json")
    later = store.mtime("status.json")
    return isinstance(status, dict) and "state" in status and later is not None and later > written


def _document_after(store, written):
    req = store.read_json("request.json")
    later = store.mtime("request.json")
    return isinstance(req, dict) and req.get("kind") in ("add", ADD_STOPPED) and later is not None and later > written


def coaching(store):
    """From `coach` until a plan passes plan-check (a passing plan-check.json newer than
    request.json), or 2 hours. A first draft that fails does not end it (live, 2026-10-31)."""
    req = store.read_json("request.json")
    if not isinstance(req, dict) or req.get("kind") != "coach":
        return False
    asked = store.mtime("request.json")
    if asked is None or time.time() - asked > COACHING_SECONDS:
        return False
    return not passed_since(store, asked)


def agent_open(store):
    """The terminal of the agent last asked is still open: a plan's agent is told to stay once its plan passes, and a
    reply there writes into the folder again (round 33, E-6); or Ask your agent's, which may rewrite the plan (D528)."""
    return request_open(store) or asking(store)


def request_open(store):
    """The terminal of the agent request.json last asked, for an Add or a plan, is still open."""
    req = store.read_json("request.json")
    return isinstance(req, dict) and runs.carried(req.get("request_id")) is True


# Ask your agent's job (D528): its request's id, whether its run can be watched, and its folder
ASK_FILE = "ask.json"


def asking(store):
    """Ask your agent's terminal may still be open: its first minute, while its agent starts, or after it while a
    watched agent's run still carries the request's id. One Vitruvian can't watch counts only that first minute."""
    req = store.read_json(ASK_FILE)
    age = age_of(store, ASK_FILE)
    if not isinstance(req, dict) or age is None:
        return False
    if age < runs.GONE_SECONDS:
        return True
    return alive(req)


def passed_since(store, asked):
    """A passing plan-check.json written at or after `asked`."""
    check = store.read_json("plan-check.json")
    passed = store.mtime("plan-check.json") if isinstance(check, dict) and check.get("ok") is True else None
    return passed is not None and passed >= asked


def came_back(store):
    """The plan last asked for passed the check: the end of `coaching` the window says out loud (round 23)."""
    req = store.read_json("request.json")
    asked = store.mtime("request.json")
    return isinstance(req, dict) and req.get("kind") == "coach" and asked is not None and passed_since(store, asked)


def coach_gone(store):
    """A plan on its way whose agent run has no process left (round 23): nothing more will come."""
    return coaching(store) and gone(store.read_json("request.json"), age_of(store, "request.json"))


def plan_writing(store):
    """A plan on its way whose agent may still write into the folder: its run is not known to be gone (round 38, B-3:
    a closed terminal held Back up, Restore and Delete everything for two hours)."""
    return coaching(store) and not coach_gone(store)


# why an action waits for an agent's job, as Vitruvian can see it: a watched agent's terminal is open, and closing it
# ends the wait; one it can't watch may still answer, and only the person can stop the wait (round 38, B-3)
ADD_WATCHED = "Your agent is still reading your document in its terminal. {act} when it finishes, or close it."
ADD_UNWATCHED = (
    "Your agent may still answer about your document. {act} when it does, or choose Stop waiting at the top of the "
    "window."
)
PLAN_WATCHED = "Your agent is still writing your plan in its terminal. {act} when it finishes, or close it."
PLAN_UNWATCHED = (
    "Your agent may still send your plan. {act} when it comes, or choose Stop waiting for this plan in the Plan tab."
)


def unwatched(store):
    """The last request says its run can't be watched (round 23); one from before says nothing and waits as before."""
    req = store.read_json("request.json")
    return isinstance(req, dict) and req.get("watch") is False


def waiting_line(store, act):
    """The line `act` ("Back up", "Delete everything") is refused with while an agent's job may still write into the
    folder, with the way out; "" when none may."""
    if adding(store):
        return (ADD_UNWATCHED if unwatched(store) else ADD_WATCHED).format(act=act)
    if plan_writing(store):
        return (PLAN_UNWATCHED if unwatched(store) else PLAN_WATCHED).format(act=act)
    return ""


def stuck_minutes(store):
    """How long a plan has been on its way, once that is long enough to offer a way out, else 0."""
    age = age_of(store, "request.json")
    if not coaching(store) or age is None or age < STUCK_SECONDS:
        return 0
    return int(age // 60)


def unchecked(store):
    """plan.json is newer than any check and has sat there: a run that ended without plan-check,
    which would otherwise never be accepted, and nobody told (M-105)."""
    written = store.mtime("plan.json")
    if written is None or time.time() - written < UNCHECKED_SECONDS:
        return False
    checked = store.mtime("plan-check.json")
    return checked is None or checked < written
