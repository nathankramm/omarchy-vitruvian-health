"""The plan verbs (D121–D122): plan-brief, profile-save, coach (Make a plan), plan-check, agent-test."""

import json
import os
import time

from . import (
    ask_setup,
    brief,
    cli,
    consent,
    details,
    jobs,
    lab_stops,
    launch,
    localmodel,
    notes,
    plan,
    plan_recheck,
    profile,
    retest,
    runs,
    unzip,
)
from .card import Record, View
from .clock import iso
from .store import new_id

AGENT_TEST_SECONDS = 10 * 60


def view(ctx):
    return View(ctx.store, ctx.env, ctx.sys, ctx.today, ctx.now)


NO_SETUP = "Save Your setup on the Plan tab first."
NO_BIRTH_YEAR = "Add your birth year in Your details first."
NEEDS_WAIST = "A plan needs a weigh-in and a waist measurement first."
PLAN_RUNNING = "A plan is being made in your agent's terminal."
# two jobs never overlap: a lab half read must not miss the plan (M-101)
DOCUMENT_FIRST = "Wait for your agent to finish the document first."
# Make a plan on a brief its plan already answers: no second run (round 23)
PLAN_CURRENT = "Nothing has changed since your plan was written."
# and the question it asks then, in the window's box: a new plan only on a yes (round 77)
REPLACE_ASK = "Write a new plan anyway? It replaces the one you have now."
WRITE_NEW = "Write a new plan"
KEEP_PLAN = "Keep this plan"
# on every line that offers a new plan: it rewrites whatever the brief says (round 63)
REWRITE = "Rewrite plan \u203a"
# an agent's run never opens another agent with the record: Make a plan is the person's (round 69)
AGENT_RUN = "Only you can make a plan, in Vitruvian's window: an agent's run can't."


def _stopped(v):
    """A stop from the record: a blood pressure above 180/120, or a lab in a disease's range (round 35, M2). The plan
    is then only the doctor line, which needs no setup, birth year or fresh waist."""
    return bool(notes.bp_stop(v.record, v.today, v.sys) or lab_stops.stop(v))


def waist_gate(v):
    """A plan rests on the waist and the weight: NEEDS_WAIST until each was recorded once (Q11), or None. How old they
    are never holds a plan back: it runs on the latest, and the line under Make a plan says how old (round 63, amends
    D178)."""
    waist = next((r for r in v.body["tape"] if r["id"] == "waist"), None)
    if v.body["height_cm"] is None or v.body["gaps"] is None or waist is None or v.body.get("weight") is None:
        return NEEDS_WAIST
    return None


def old_measure(v):
    """(the measure a check-in would bring up to date, its day) when the waist or the weight is past the tape's limit
    (D178's 28 days), the waist first; else None. Under a stop the plan is only the doctor line: nothing to sharpen."""
    if waist_gate(v) or _stopped(v):
        return None
    waist = next(r for r in v.body["tape"] if r["id"] == "waist")
    if retest.is_old(waist["date"], v.today, retest.TAPE_DAYS):
        return "waist", waist["date"]
    weight = v.body["weight"]
    if weight.get("date") and retest.is_old(weight["date"], v.today, retest.TAPE_DAYS):
        return "weight", weight["date"]
    return None


def blocked(v, store):
    """Why Make a plan cannot start now, or None: no waist or weight yet, or a job running. Old numbers and values
    waiting in Review never block it (round 63): the line under it says so. A missing setup is not a block: the button
    opens Your setup first (D124)."""
    gate = waist_gate(v)
    if gate:
        return gate
    if jobs.adding(store):
        return DOCUMENT_FIRST
    # a plan that was written and never checked ends the wait: Rewrite plan is the way on
    if jobs.coaching(store) and not jobs.unchecked(store):
        return PLAN_RUNNING
    return None


def verb_plan_brief(ctx, args):
    """Writes plan-brief.json from the record and the saved profile (D121)."""
    if args:
        return cli.refuse("usage: plan-brief")
    v = view(ctx)
    if v.body["height_cm"] is None:
        return cli.refuse("Add your height in Your details first.")
    b = brief.write(v)
    return {"ok": True, "path": ctx.store.p(brief.FILE), "brief_id": b["brief_id"]}, cli.EXIT_OK


def verb_profile_save(ctx, args):
    """Saves Your setup from the Plan tab as the training profile; never an address (D124)."""
    if len(args) != 1:
        return cli.refuse("usage: profile-save <json>")
    try:
        raw = cli.load_payload(args[0])
    except (OSError, ValueError):
        return cli.refuse("not valid JSON")
    clean, errors = profile.clean(raw, ctx.sys)
    if errors:
        # the window paints `shown`: each refusal by its field's label, never a JSON path (D175)
        return {"ok": False, "reasons": errors, "shown": profile.shown_reasons(errors)}, cli.EXIT_REFUSED
    # D163: the birth year moved to Your details; carry an older setup's year there first
    details.migrate(ctx.store, ctx.now)
    profile.save(ctx.store, clean, ctx.now)
    # the person's own save answers the line saying Ask's agent changed the days (round 71)
    ask_setup.answered_by_person(ctx.store, ctx.now)
    return {
        "ok": True,
        "line": profile.line(clean, ctx.sys),
        "profile": clean,
        "dropped": profile.dropped(raw),
        # Make a plan's first Save starts nothing while Limits holds words Vitruvian can't read: the line saying so
        # showed only once the agent was already writing (round 40, G-5)
        "unread_first": UNREAD_FIRST if profile.limits_lines(clean)[1] else "",
    }, cli.EXIT_OK


UNREAD_FIRST = (
    "Vitruvian can't read part of your Limits (named below): reword it with Edit setup, or Make a plan as it is."
)


def verb_setup_remove(ctx, args):
    """setup-remove <equipment key>: "Not at my gym" / "Don't have this" (D172). Nothing launches:
    the Plan tab then says Your setup changed."""
    if len(args) != 1:
        return cli.refuse("usage: setup-remove <equipment key>")
    saved = profile.load(ctx.store)
    key = args[0]
    if not saved or key not in (saved.get("equipment") or {}):
        return cli.refuse("Your setup does not have that equipment.")
    if key in profile.always_keys():
        return cli.refuse("Bodyweight is always part of Your setup.")
    profile.save(ctx.store, profile.without(saved, key), ctx.now)
    return {"ok": True, "removed": key, "line": profile.line(profile.load(ctx.store), ctx.sys)}, cli.EXIT_OK


def verb_details_save(ctx, args):
    """Your details (D163): {"birth_year": "1988", "height": {"feet","inches"} | {"text"}}. A
    changed height is a new entry; the birth year is required."""
    if len(args) != 1:
        return cli.refuse("usage: details-save <json>")
    try:
        raw = cli.load_payload(args[0])
    except (OSError, ValueError):
        return cli.refuse("not valid JSON")
    if not isinstance(raw, dict):
        return cli.refuse("not a JSON object")
    year, why = details.parse_year(raw.get("birth_year"), ctx.today)
    if why:
        return {"ok": False, "reasons": [why]}, cli.EXIT_REFUSED
    new = []
    if raw.get("height") is not None:
        entries, _ = ctx.store.read_index()
        new, refusal = details.height_entry(raw["height"], Record(entries, ctx.today), ctx.sys, ctx.today, ctx.now)
        if refusal:
            return {"ok": False, "height": refusal, "reasons": [refusal.get("reason", "")]}, cli.EXIT_REFUSED
    if new:
        ctx.store.append_index(new)
    details.save_year(ctx.store, year, ctx.now)
    return {"ok": True, "birth_year": year, "height_changed": bool(new)}, cli.EXIT_OK


def last_reasons(store):
    """What the last plan-check refused in the plan.json on disk: one rewritten since has no failure
    yet (D177). They go to the agent with Rewrite plan; the Plan tab never paints them (D175)."""
    check = store.read_json("plan-check.json")
    if not store.has("plan.json") or not isinstance(check, dict) or check.get("ok") is not False:
        return []
    if (store.mtime("plan-check.json") or 0) < (store.mtime("plan.json") or 0):
        return []
    return [str(r) for r in check.get("reasons") or []]


def plan_prompt(home, sysname, reasons=(), request_id=""):
    bj, pj = (os.path.join(home, n) for n in (brief.FILE, "plan.json"))
    bin_ = f"{launch.engine_command()} {launch.engine_flags(home, sysname)}"
    # the reasons stay in request.json, never on a command line other processes can read (round 28, review E8)
    asked = os.path.join(home, "request.json")
    failed = (
        f"Your last plan.json failed plan-check: its reasons are in {asked} under last_reasons. " if reasons else ""
    )
    return (
        f"{launch.request_line(request_id)}{failed}"
        f"Read {bj}. Follow {launch.skill('vitruvian-coach')} and {launch.rules()} "
        "(if your harness has no skill mechanism, read those files). "
        f"Write {pj} from the brief, run `{bin_}plan-check` and fix it until it passes, "
        "then tell me the plan is ready and stay: I may reply with anything the plan should know, "
        "and you then rewrite plan.json and run plan-check again until it passes. "
        "Ask me nothing unless the brief is missing something required."
    )


def _fails_now(v):
    """The plan on file fails the check again (round 37): its brief answers nothing, so Rewrite plan runs."""
    plans = plan.accepted_plans(v.store)
    return bool(plans) and plan_recheck.verdict(v, plans[-1], plans[:-1])[0] == plan_recheck.FAIL


def _gate(ctx):
    """What Make a plan would refuse to start on that a plan's check needs: a setup, a birth year, an age, a waist."""
    v = view(ctx)
    if _stopped(v):
        return None
    if profile.load(ctx.store) is None:
        return NO_SETUP
    if details.birth_year(ctx.store) is None:
        return NO_BIRTH_YEAR
    if details.too_young(ctx.store, ctx.today):
        return details.TOO_YOUNG
    return waist_gate(v)


def _coach_args(args, confirming=False):
    """(rewrite, the agent the question named and its local model, or None) from `coach [--rewrite] [--agent AGENT
    [--local-model MODEL]]`, or None: the question itself takes no agent."""
    rewrite = args[:1] == ["--rewrite"]
    rest = args[1:] if rewrite else args
    if not rest:
        return rewrite, None
    asked = None if confirming else launch.answered(rest)
    return (rewrite, asked) if asked else None


def _first(ctx, v, rewrite):
    """What Make a plan says or opens before any agent, or None when it would make a plan now: a block, Your setup or
    Your details first, no agent set, or the plan on file already answering this very brief (round 23)."""
    why = blocked(v, ctx.store)
    if why:
        return cli.refuse(why)
    # under a stop flag the plan is only the doctor line: no setup needed (D122)
    if profile.load(ctx.store) is None and not _stopped(v):
        return cli.refuse(NO_SETUP, setup=True)
    # no birth year yet: Your details opens on it (D163)
    if details.birth_year(ctx.store) is None and not _stopped(v):
        return cli.refuse(NO_BIRTH_YEAR, details=True)
    if details.too_young(ctx.store, ctx.today):
        return cli.refuse(details.TOO_YOUNG, details=True)
    missing = launch.no_agent(ctx.env, ctx.opens)
    if missing:
        return missing, cli.EXIT_REFUSED
    if not rewrite and brief.answered(v) and not _fails_now(v):
        current = {"launched": False, "current": True, "text": PLAN_CURRENT, "confirm": replace_question()}
        return {"ok": True, "kind": "coach", **current}, cli.EXIT_OK
    return None


def replace_question():
    """Make a plan when nothing has changed (round 77): the question whose yes goes on as Rewrite plan does, and whose
    no, Esc or wait keeps the plan as it is."""
    return {
        "job": "current",
        "title": PLAN_CURRENT,
        "details": REPLACE_ASK,
        "text": f"{PLAN_CURRENT} {REPLACE_ASK}",
        "go": WRITE_NEW,
        "cancel": KEEP_PLAN,
        "seconds": 60,
    }


def verb_coach_confirm(ctx, args):
    """Make a plan's question (round 69): which agent, what it gets and who else receives it, for the line under the
    window's header; or what Make a plan would say or open before any agent. Read only: the brief is written at Make
    a plan ›."""
    parsed = _coach_args(args, confirming=True)
    if parsed is None:
        return cli.refuse("usage: coach-confirm [--rewrite]")
    v = view(ctx)
    first = _first(ctx, v, parsed[0])
    if first:
        return first
    return {"ok": True, "confirm": consent.confirm(v, "coach", ctx.opens)}, cli.EXIT_OK


def verb_coach(ctx, args):
    """Make a plan; `--rewrite` (Rewrite plan) writes one even when the plan on file answers this very brief. The
    window's Make a plan button passes `--agent`, the agent its question named, with the local model's model and
    computer (round 75): another since opens nothing."""
    parsed = _coach_args(args)
    if parsed is None:
        return cli.refuse("usage: coach [--rewrite] [--agent AGENT [--local-model MODEL]]")
    if runs.under(launch.REQUEST_MARK):
        return cli.refuse(AGENT_RUN)
    rewrite, asked = parsed
    changed = launch.changed(ctx.opens, *asked) if asked else None
    if changed:
        return changed, cli.EXIT_REFUSED
    v = view(ctx)
    first = _first(ctx, v, rewrite)
    if first:
        return first
    b = brief.write(v)
    # the last job's own folder goes, as an Add's does; this one starts in a new empty one (round 38, M20)
    _tidy_workspace(ctx.store, ctx.store.read_json("request.json"))
    workspace = unzip.workspace(ctx.store.p(unzip.FOLDER), stable=jobs.stable_free(ctx.store))
    request = {
        "format": 1,
        "kind": "coach",
        "request_id": new_id(),
        "brief_id": b["brief_id"],
        "started": iso(ctx.now),
        # its run is watched by the id in its prompt (round 23)
        "watch": launch.watchable(ctx.agent),
        # the agent opened to write it, as every word about this plan's run names it (round 74)
        "agent": ctx.agent,
        "local_model": ctx.opens.model,
        # what the last plan-check refused, for Rewrite plan: data, never on the agent's command line (review E8)
        "last_reasons": last_reasons(ctx.store),
        "workspace": workspace,
    }
    ctx.store.write_json("request.json", request)
    prompt = plan_prompt(ctx.store.path, ctx.sys, request["last_reasons"], request["request_id"])
    # the agent starts clean: the last plan is in the brief, and a leftover would be read instead (N-5)
    ctx.store.remove("plan.json")
    ctx.store.remove("plan-check.json")
    started = launch.open_agent(ctx.env, ctx.opens, prompt, workspace)
    return {"ok": True, "kind": "coach", "brief_id": b["brief_id"], **started}, cli.EXIT_OK


def _tidy_workspace(store, kept):
    """A finished job's own empty folder, named in what it kept (request.json, agent-test.json)."""
    if isinstance(kept, dict) and isinstance(kept.get("workspace"), str):
        unzip.tidy(kept["workspace"], store.p(unzip.FOLDER))


def verb_plan_check(ctx, args):
    raw = ctx.store.read_json("plan.json", agent_written=True)
    if raw is None:
        return cli.refuse("no plan.json")
    # the gates Make a plan holds hold a plan written from plan-brief alone too: with no birth year it was checked by an
    # adult's rules (round 38, C1-F16)
    gate = _gate(ctx)
    if gate:
        return cli.refuse(gate)
    current = ctx.store.read_json(brief.FILE)
    v = view(ctx)
    fresh = brief.build(v)
    what = brief.moved(current, fresh)
    if what:
        # the same brief in the other units is no move: the brief was written in metric and the check ran without
        # --units, or Units changed between them (round 36: the bench's metric controls were refused)
        other = View(ctx.store, ctx.env, "metric" if ctx.sys == "us" else "us", ctx.today, ctx.now)
        in_other = brief.build(other)
        if not brief.moved(current, in_other):
            what, fresh, v = [], in_other, other
    if what:
        brief.keep(ctx.store, fresh)
    reasons = [plan.moved_reason(what)] if what else plan.check(raw, current)
    if reasons:
        ctx.store.write_json("plan-check.json", {"ok": False, "reasons": reasons, "at": iso(ctx.now)})
        return {"ok": False, "reasons": reasons}, cli.EXIT_REFUSED
    plan.save(ctx.store, plan.accept(raw, current, ctx.today, ctx.now, brief.gates(v)))
    ctx.store.write_json("plan-check.json", {"ok": True, "reasons": [], "at": iso(ctx.now)})
    # under a stop the plan is only the doctor line: nothing was checked (D177)
    stopped = current.get("stop_flags")
    from . import views_plan  # the tab's own lines, so the agent hears what the person reads

    prof = current.get("training_profile")
    checked, not_checked, reading = ("", "", "") if stopped else views_plan.checked_for(v, prof, raw)
    return {"ok": True, "checked": checked, "not_checked": not_checked, "read_yourself": reading}, cli.EXIT_OK


# Test it's button while it waits: the agent the click opened, whatever the default is by then (round 74)
TESTING = "Testing {who}\u2026"


# the agent step's own line: the agent Test it opens, and for the local model which one and where it runs (round 75)
YOURS = "Yours is {who}, your Omarchy default. Vitruvian checks everything it writes."


def agent_step(ctx):
    """What the first run's agent step says of the agent, and the flags Test it passes for it, so the one named is the
    one tested. Which local model is a process to ask, so the card, read all day by the bar, passes no flags for it:
    the step asks agent-step."""
    line, model = jobs.opened_agent(ctx.store, "agent-test.json")
    line = line or ctx.agent
    testing = TESTING.format(who=consent.who(line, model) if line else "your agent")
    if not ctx.agent:
        return {"agent_testing": testing, "agent_line": "", "agent_how": []}
    opens = launch.Snapshot(ctx.agent)
    how = [] if consent.is_local(ctx.agent) else opens.how
    return {"agent_testing": testing, "agent_line": YOURS.format(who=opens.full), "agent_how": how}


def verb_agent_step(ctx, args):
    """agent-step: the agent step's line and Test it's flags, with the local model and the computer that runs it, and
    the file whose change can change them."""
    if args:
        return cli.refuse("usage: agent-step")
    line = YOURS.format(who=ctx.opens.full) if ctx.agent else ""
    how = ctx.opens.how if ctx.agent else []
    return {"ok": True, "line": line, "how": how, "watch": localmodel.pin_file(ctx.env)}, cli.EXIT_OK


def agent_test_state(store):
    """none | waiting | passed | failed, from agent-test.json."""
    t = store.read_json("agent-test.json", agent_written=True)
    if t is None:
        return "none"
    if isinstance(t, dict) and t.get("ok") is True:
        return "passed"
    written = store.mtime("agent-test.json")
    age = None if written is None else time.time() - written
    if age is not None and age < AGENT_TEST_SECONDS and not jobs.gone(t, age):
        return "waiting"
    return "failed"


def verb_agent_test(ctx, args):
    if args == ["status"]:
        return {"ok": True, "state": agent_test_state(ctx.store)}, cli.EXIT_OK
    # the window passes the agent its line named (round 75); one typed in a terminal tests the default
    asked = launch.answered(args) if args else None
    if args and asked is None:
        return cli.refuse("usage: agent-test [status | --agent AGENT [--local-model MODEL]]")
    changed = launch.changed(ctx.opens, *asked) if asked else None
    if changed:
        return changed, cli.EXIT_REFUSED
    missing = launch.no_agent(ctx.env, ctx.opens)
    if missing:
        return missing, cli.EXIT_REFUSED
    target = ctx.store.p("agent-test.json")
    _tidy_workspace(ctx.store, ctx.store.read_json("agent-test.json", agent_written=True))
    workspace = unzip.workspace(ctx.store.p(unzip.FOLDER), stable=jobs.stable_free(ctx.store))
    test = {"ok": False, "started": iso(ctx.now), "request_id": new_id(), "watch": launch.watchable(ctx.agent)}
    test.update({"agent": ctx.agent, "local_model": ctx.opens.model, "workspace": workspace})
    ctx.store.write_json("agent-test.json", test)
    prompt = (
        f"{launch.request_line(test['request_id'])}"
        f"Vitruvian is checking that it can reach you. Write exactly {json.dumps({'ok': True})} "
        f'to {target} (replace the file), then print exactly "{launch.DONE}" and stop. Do nothing else.'
    )
    started = launch.open_agent(ctx.env, ctx.opens, prompt, workspace)
    return {"ok": True, **started}, cli.EXIT_OK


def verb_coach_reset(ctx, args):
    """Start over (U9): a plan that stopped arriving no longer holds Make a plan."""
    if args:
        return cli.refuse("usage: coach-reset")
    req = ctx.store.read_json("request.json")
    if isinstance(req, dict) and req.get("kind") == "coach":
        _tidy_workspace(ctx.store, req)
        ctx.store.remove("request.json")
    return {"ok": True}, cli.EXIT_OK


VERBS = {
    "plan-brief": verb_plan_brief,
    "profile-save": verb_profile_save,
    "setup-remove": verb_setup_remove,
    "details-save": verb_details_save,
    "coach": verb_coach,
    "coach-confirm": verb_coach_confirm,
    "coach-reset": verb_coach_reset,
    "plan-check": verb_plan_check,
    "agent-step": verb_agent_step,
    "agent-test": verb_agent_test,
}
