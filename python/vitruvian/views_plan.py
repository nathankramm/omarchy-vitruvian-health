"""The Plan tab (§9.4, D122, D124): Make a plan, Your setup (one line, or the form in place), and
the accepted plan as the agent wrote it. Vitruvian does not uphold the plan: no logging, no adherence, no reminders."""

import re

from . import (
    agent,
    ask_setup,
    brief,
    changelog,
    consent,
    details,
    dictionary,
    dose,
    jobs,
    lab_stops,
    liftosaur,
    notes,
    plan,
    plan_flags,
    plan_gear,
    plan_progression,
    plan_recheck,
    plan_rows,
    profile,
    read_yourself,
    verbs_coach,
    views_add,
)
from .plan_text import sentences, word_text

LABEL = "Make a plan"
# a quiet action under a plan that passed; the engine prints it, and it opens nothing (D182)
PDF_LINK = "Save plan as PDF"
# beside it: the plan's training days for a workout app, Liftosaur or HeavySet, picked in the chooser it opens
# (round 80; Copy for Liftosaur, round 76)
WORKOUT_LINK = "Export to workout app \u203a"
# the one reason with a way forward on the tab: "Check-in today · Start check-in ›" (D179)
CHECK_IN_LINK = "Start check-in \u203a"
RECORDS_LINK = "Records \u203a"
# every gate says what Make a plan waits for, with its way forward (D187): reason, link, action
GATES = {
    verbs_coach.NEEDS_WAIST: ("Make a plan waits for a weigh-in and a waist measurement.", CHECK_IN_LINK, "checkin"),
}
# under Make a plan, never in its way (round 63, amends D178): how old the plan's numbers are, and what it leaves out
OLD_MEASURE = "Your {} is from {}. A check-in would sharpen this plan"


# a way on from a plan that stopped arriving (U9); `action` says what the link does. It says what it stops,
# and it acts in place, so it has no "›" (D187)
START_OVER_LINK = "Stop waiting for this plan"
REWRITE_LINK = verbs_coach.REWRITE
UNCHECKED = "Your agent wrote a plan but didn't run Vitruvian's check."


def agent_name(v, job="request.json", start=True):
    """The agent a job opened as a person reads it, the default now where its request kept none, or "Your agent" with
    none set: a default changed since wrote nothing here (round 74). The local model goes with the paired computer that
    runs it (round 75). `start`: it opens the sentence."""
    line, model = jobs.opened_agent(v.store, job)
    line = line or agent.default_agent(v.env)
    said = consent.who(line, model) if line else "your agent"
    return consent.capital(said) if start else said


def running_text(v):
    """One status line while a plan is on its way, pointing at the agent's terminal (D187)."""
    who = agent_name(v)
    return f"{who} is writing your plan in a terminal window; the plan shows here once it passes Vitruvian's check."


def _whose(v, start):
    """ "Claude's", or "Your agent's" ("your agent's" inside a sentence) with none set."""
    return f"{agent_name(v, start=start)}'s"


def gone_text(v):
    """A plan on its way whose agent's terminal is gone (round 23)."""
    return f"{_whose(v, True)} terminal window closed before your plan came back."


def ready_text(v):
    """The plan asked for passed: the window says so once, beside Make a plan (round 23)."""
    return f"Your plan is ready. You can close {_whose(v, False)} window."


def unwatched_text(v):
    """A plan asked of an agent Vitruvian can't watch (round 35, F-2): it can't tell a closed terminal from one still
    writing."""
    return (
        f"Vitruvian can't see {_whose(v, False)} terminal, so it can't tell whether your plan is still being written."
    )


def stuck_text(v, minutes):
    ago = changelog.plural(minutes, "minute")
    return f"{agent_name(v)} started your plan {ago} ago in a terminal window, and nothing has come back."


def waiting_text(n):
    """ "6 values to check aren't in this plan": what waits on a Records line is not in the record a plan reads."""
    if n == 1:
        return "1 value to check isn't in this plan"
    return f"{n} values to check aren't in this plan"


def nudges(v):
    """The lines under an enabled Make a plan: an old waist or weight, then values to check (round 63)."""
    out = []
    old = verbs_coach.old_measure(v)
    if old:
        out.append({"text": OLD_MEASURE.format(old[0], v.date(old[1])), "link": CHECK_IN_LINK, "action": "checkin"})
    waiting = views_add.held(v)
    if waiting and waiting["rows"]:
        out.append({"text": waiting_text(len(waiting["rows"])), "link": RECORDS_LINK, "action": "records"})
    return out


def coach_block(v):
    """Make a plan: the same name everywhere it shows (the Plan tab, the right-click menu)."""
    why = verbs_coach.blocked(v, v.store)
    block = {"label": LABEL, "enabled": why is None, "reason": why or "", "link": "", "action": "", "ready": ""}
    block["nudges"] = nudges(v) if why is None else []
    if jobs.came_back(v.store):
        block["ready"] = ready_text(v)
    if why in GATES:
        reason, link, action = GATES[why]
        return {**block, "reason": reason, "link": link, "action": action}
    if why == verbs_coach.PLAN_RUNNING and jobs.coach_gone(v.store):
        return {**block, "reason": gone_text(v), "link": START_OVER_LINK, "action": "reset"}
    # an agent whose terminal Vitruvian can't see: the way out at once, never after 15 minutes (round 35, F-2)
    if why == verbs_coach.PLAN_RUNNING and (v.store.read_json("request.json") or {}).get("watch") is False:
        return {**block, "reason": unwatched_text(v), "link": START_OVER_LINK, "action": "reset"}
    minutes = jobs.stuck_minutes(v.store)
    if why == verbs_coach.PLAN_RUNNING and minutes:
        return {**block, "reason": stuck_text(v, minutes), "link": START_OVER_LINK, "action": "reset"}
    if why == verbs_coach.PLAN_RUNNING:
        return {**block, "reason": running_text(v)}
    if why is None and jobs.unchecked(v.store):
        return {**block, "reason": UNCHECKED, "link": REWRITE_LINK, "action": "rewrite"}
    return block


FOCUS_WORDS = {"hold": "Hold"}


def _focus(ids):
    return [FOCUS_WORDS.get(f) or dictionary.get(f)["label"] for f in ids]


def _prescription(ex, kind, fmt, no_rir=False):
    """The dose as one line (D137); a format-3 plan kept its own text."""
    if kind is None or dose.problems(ex, kind, "", fmt, no_rir):
        return ex.get("prescription", "")
    return dose.text(ex, kind, no_rir)


def _gear(ex, catalog, labels):
    """The catalog's equipment, or the user's own item for an "other" exercise (D159)."""
    if ex.get("id") == "other":
        return ex.get("item") or ""
    return ", ".join(labels.get(g, g) for g in (catalog.get(ex.get("id")) or {}).get("equipment", []))


def session_minutes(s, catalog, fmt):
    """A session's whole minutes, warm-up included: the one figure the tab and the plan's page both show
    (D188); None when a dose is incomplete."""
    total = dose.session_minutes(s.get("exercises") or [], catalog, fmt)
    return None if total is None else dose.whole_minutes(total)


def day_minutes(p):
    """Each session's figure, in the plan's order."""
    catalog = profile.exercises()
    return [session_minutes(s, catalog, p.get("format")) for s in p.get("sessions") or []]


def _session_minutes(s, catalog, limit, fmt):
    minutes = session_minutes(s, catalog, fmt)
    if minutes is None:
        return ""
    of = f" of your {limit}" if limit else ""
    return f"about {minutes}{of} min, warm-up included"


# D172: a quiet link under each exercise; it takes that equipment out of Your setup
GEAR_LINK = {"gym": "Not at my gym", "home": "Don't have this"}
REWRITE = {"text": "Your setup changed", "link": REWRITE_LINK}
# what a plan made before a change was never held to: said on the tab and in its PDF, which had neither line (round
# 33, G-10)
# the plan's loads and lengths are in the other units from the window's: Units switched since it was written (round 40,
# F-3: a metric setup line over "add 5 lb", and nothing said a new plan was due)
UNITS = {"text": "Your units changed", "link": REWRITE_LINK}
CHANGED_ITEMS = {
    REWRITE["text"]: "your setup as it is now",
    UNITS["text"]: "your units as they are now",
}
US_WORDS = re.compile(r"\d\s*(?:lb|lbs|in|ft)\b|\d\s*[″′]")
METRIC_WORDS = re.compile(r"\d\s*(?:kg|cm)\b")


def written_units(p):
    """ "us" or "metric": the one system a plan's loads and lengths are written in; None for both or neither."""
    text = " ".join(t for _where, t in word_text(p))
    us, metric = bool(US_WORDS.search(text)), bool(METRIC_WORDS.search(text))
    return "us" if us and not metric else "metric" if metric and not us else None


def units_changed(v, p):
    written = written_units(p)
    return written is not None and written != v.sys


# what no bound holds yet, named rather than claimed (round 33's KNOWN: a new lifter's volume): a bound needs two
# sources, and with none the safe direction is "Not checked" (D319). The holds (16 and 17, the blood-pressure and lab
# lines) are the read-it-yourself line's (D375)
NEW_LIFTER = "a new lifter's loads, steps, volume and rest"


def unbounded(saved):
    """The parts of a plan the check holds to no bound and that are no limit or hold, for its Not checked line."""
    return [NEW_LIFTER] if ((saved or {}).get("experience") or {}).get("level") == "new" else []


# what a plans/ file adds that accept() never writes: ignored, and named (round 38, H6)
IGNORED = "{} in your plan file, which Vitruvian ignores"


def checked_for(v, saved, p, figures=True):
    """(checked, not_checked, read_yourself) for a plan that passed the check now (D375); `figures` False where a figure
    it states is outside today's ranges, which the Checked line then leaves out (round 65)."""
    ignored = [IGNORED.format(", ".join(plan.ignored_keys(p)))] if plan.ignored_keys(p) else []
    unread = plan.unread_names(p) if isinstance(p, dict) else []
    lines = plan_gear.unread_lines(p, profile.exercises(), saved) if isinstance(p, dict) else 0
    checked, not_checked = plan.checked_lines(
        unbounded(saved) + ignored, calories=names_calories(v, saved), unread=unread, lines=lines, figures=figures
    )
    return checked, not_checked, read_yourself.for_plan(v, saved, p)


def names_calories(v, saved):
    """Whether the brief names a calorie figure: never at 16 and 17, with an eating disorder or at a BMI under 18.5."""
    held = details.growing(v.store, v.today) or profile.eating_disorder(saved)
    return not (held or brief.thin(v))


def changed_lines(changed):
    """(checked, not_checked) for a plan under a change: no ✓, and what it wasn't checked against."""
    return "", profile.not_checked_line([CHANGED_ITEMS[changed["text"]]])


# a failed plan says only this on the tab; plan-check's reasons reach the agent with Rewrite (D175)
FAILED = "Your agent's last plan didn't pass Vitruvian's check."
# the plan on file, held to the check again as it is shown, fails it: written into plans/ without passing, or under
# rules or a record that have moved since (round 37, R30-C1-14). Nothing of it shows, and the line says why (round 65):
# what moved, or whether the record of its own day still passes it
NOT_PASSING = "Your plan doesn't pass Vitruvian's check now."
NOT_PASSING_NUMBERS = "Your plan doesn't pass Vitruvian's check with your numbers now."
NOT_PASSING_CHECK = "Your plan doesn't pass this version of Vitruvian's check."
LAST_PASSED = "The plan below is your last plan that passed."
# a two-item exercise asks which item is missing, by the two names
GEAR_ASK = "Which one is missing?"


def gear_choices(ex, catalog, saved, labels):
    """The equipment the link can take out of Your setup: the catalog's items the setup has,
    never bodyweight; none for the user's own "other" item or an unknown exercise."""
    entry = catalog.get(ex.get("id"))
    if ex.get("id") == "other" or entry is None or not saved:
        return []
    owned = set(saved.get("equipment") or {})
    keys = [k for k in entry["equipment"] if k in owned and k not in profile.always_keys()]
    return [{"key": k, "label": labels.get(k, k)} for k in keys]


def gear_link(saved, choices):
    if not choices:
        return ""
    return GEAR_LINK.get(((saved or {}).get("where") or {}).get("kind"), GEAR_LINK["home"])


def _sessions(p, limit, saved=None):
    labels = profile.equipment_labels()
    catalog = profile.exercises()
    out = []
    for n, s in enumerate(p.get("sessions") or [], 1):
        day, title = plan_rows.day_parts(n, s.get("name", ""))
        out.append(
            {
                "name": s.get("name", ""),
                # the words the page's band opens the day with: "Day 1" and "Upper body" (D195, round 20)
                "day": day,
                "title": title,
                "minutes": _session_minutes(s, catalog, limit, p.get("format")),
                "exercises": [
                    _exercise(k, ex, p, catalog, labels, saved) for k, ex in enumerate(s.get("exercises") or [], 1)
                ],
            }
        )
    return out


def _exercise(number, ex, p, catalog, labels, saved):
    choices = gear_choices(ex, catalog, saved, labels)
    no_rir = (catalog.get(ex.get("id")) or {}).get("no_rir")  # an accepted plan: its id was checked
    prescription = _prescription(ex, dose.kind_of(ex, catalog), p.get("format"), no_rir)
    work, details = plan_rows.dose_parts(prescription)
    return {
        # its place in the day, as the page numbers it (D195)
        "number": str(number),
        "name": ex.get("name", ""),
        "prescription": prescription,
        # the dose in its parts, as the row lays it out: the work, then the load, rest and reserve (round 20)
        "work": work,
        "details": details,
        "gear": _gear(ex, catalog, labels),
        # what the gray line under the name says of the equipment: only what the name doesn't (round 20)
        "gear_shown": plan_rows.gear_shown(ex, catalog, labels),
        "workaround": ex.get("workaround") or "",
        # the agent's one cue for it, how to do it well, "" with none: never one of Vitruvian's (round 76)
        "cue": ex.get("cue") or "",
        "bad_weather": ex.get("bad_weather") or "",
        # one item is taken out at once; two ask which one (D172)
        "gear_link": gear_link(saved, choices),
        "gear_choices": choices,
        "gear_ask": GEAR_ASK if len(choices) > 1 else "",
    }


def days_line(sessions, saved):
    """ "3 of your 4 days": a plan may use fewer days than the setup allows (plan-check's "at most"), and
    a reader otherwise sees a contradiction (D187). "" when it uses them all."""
    days = (saved or {}).get("days_per_week") or 0
    if not sessions or len(sessions) >= days:
        return ""
    return f"{len(sessions)} of your {days} days"


def plan_setup_id(store, p):
    """The setup the plan was written for: its own `setup_id`, or for a plan from before D172 the
    brief on disk when it is the plan's brief; None when unknown."""
    if p.get("setup_id"):
        return p["setup_id"]
    b = store.read_json("plan-brief.json")
    if isinstance(b, dict) and b.get("brief_id") and b.get("brief_id") == p.get("brief_id"):
        return profile.setup_id(b.get("training_profile"))
    return None


def one_prompt(v, changed, block):
    """A line that says Your setup changed, without its Rewrite while Ask your agent's change of the training days
    shows its own line with Undo and its agent writes the plan for it: one question at a time (round 70)."""
    if changed is REWRITE and block and ask_setup.shown(v.store):
        return {**block, "link": ""}
    return block


def setup_changed(v, p, saved):
    then = plan_setup_id(v.store, p)
    return then is not None and then != profile.setup_id(profile.setup_part(saved))


def moved_block(v, p):
    """What moved since the plan that a plan written now would answer differently (plan_flags), or None (round 65: a
    weigh-in, a night of sleep data or a removed entry asks for nothing)."""
    said = plan_flags.flag(v, p)
    return {"text": said, "link": REWRITE_LINK} if said else None


# a plan in an older format: today's check can't read it, so nothing of it shows (round 38, M4)
OLDER_TEXT = "Your plan was made by an older version of Vitruvian, and its check can't read it now."
# a plan under a changed setup or units that fails the check now
CHANGED_FAILING = {
    REWRITE["text"]: "Your setup changed, and your plan doesn't pass Vitruvian's check with it.",
    UNITS["text"]: "Your units changed, and your plan doesn't pass Vitruvian's check with them.",
}


def _failing(v, p, before, changed):
    """(the failed block for a plan on file that shows nothing of itself, or None; today's reasons). Held to today's
    brief: one that fails it only on numbers its own day gave it, or on a focus site the record moved, still shows,
    whatever its file says (round 40, H3; round 65)."""
    if plan_recheck.older(p) and not v.env.get(plan_recheck.AS_SAVED):
        return {"text": OLDER_TEXT, "link": REWRITE["link"], "passed": ""}, []
    found, reasons = plan_recheck.verdict(v, p, before, setup_changed=changed is REWRITE)
    if found != plan_recheck.FAIL:
        return None, reasons
    return {"text": failing_text(v, p, before, changed), "link": REWRITE["link"], "passed": ""}, reasons


def failing_text(v, p, before, changed):
    """Why the plan on file shows nothing of itself: the change it is under, or whether the record of its own day still
    passes it (the numbers moved) or not (the check or the file did)."""
    if changed is not None and changed["text"] in CHANGED_FAILING:
        return CHANGED_FAILING[changed["text"]]
    if changed is not None:
        return f"{changed['text']}. {NOT_PASSING}"
    if plan_recheck.passes_as_accepted(v, p, before, False):
        return NOT_PASSING_NUMBERS
    return NOT_PASSING_CHECK


def failed_block(reasons, has_plan):
    """B6: one sentence and Rewrite plan ›, never the reasons; None when the last check passed."""
    if not reasons:
        return None
    return {"text": FAILED, "link": REWRITE["link"], "passed": LAST_PASSED if has_plan else ""}


PROTEIN_SAID = re.compile(r"\bprotein\b|\d\s*g\s+a\s+(?:day|meal)\b", re.I)


def food_lines(food):
    """The food line as two (round 36, the owner: Food on two lines): its sentences on protein first, then the rest
    (energy and what to eat), each sentence whole and in its own order."""
    said = [s.strip() for s in sentences(str(food or ""))]
    protein = " ".join(s for s in said if PROTEIN_SAID.search(s))
    rest = " ".join(s for s in said if not PROTEIN_SAID.search(s))
    return [line for line in (protein, rest) if line]


def stopped(failed):
    """Under a stop the plan is only the doctor line, on the tab and its PDF: nothing of a plan made before it shows,
    whatever it says (round 28, review #3)."""
    empty = dict.fromkeys(("focus", "sessions", "progression", "progression_rows", "habits", "food_lines"), [])
    blank = dict.fromkeys(
        ("days_line", "food", "protein_note", "suggestion", "checked", "not_checked", "read_yourself"), ""
    )
    shown = {
        "state": "failed" if failed else "active",
        "setup_changed": None,
        "summary": plan.DOCTOR,
        "pdf_link": PDF_LINK,
    }
    return {**empty, **blank, **shown}


def plan_view(v, coach):
    failed = verbs_coach.last_reasons(v.store)
    plans = plan.accepted_plans(v.store)
    saved = profile.load(v.store)
    # a blood-pressure stop, a symptom in Your setup, or both: the plan is only the doctor line (round 28, review #5)
    stop = " ".join(
        t for t in (notes.bp_stop(v.record, v.today, v.sys), profile.symptom_stop(saved), lab_stops.stop(v)) if t
    )
    base = {
        "coach": coach,
        "failed": failed_block(failed, bool(plans)),
        "profile_line": profile.UNREADABLE if profile.unreadable(v.store) else profile.line(saved, v.sys),
        # Your setup, edited in place on the Plan tab (D124)
        "setup": profile.form(saved, v.sys),
        # the index keeps tracking under a stop; the plan says only to see a doctor (D122)
        "stop": stop,
        # the card's doctor lines, read live: a note after the plan still shows; one that clears goes (D177)
        "health_notes": [n["text"] for n in views_add.health_lines(v)],
        "setup_changed": None,
        "pdf_link": "",
        "workout_link": "",
    }
    if not plans:
        # one line at a time: a failed plan says so, and `coach.reason` says what a plan needs (D175)
        shown = not failed and verbs_coach.waist_gate(v) is None
        # a plan on its way says so in one line (D187)
        shown = shown and not jobs.coaching(v.store)
        text = "No plan yet. Make a plan asks your agent for one; Vitruvian checks it before it shows here."
        return {**base, "state": "failed" if failed else "none", "text": text if shown else ""}
    if stop:
        return {**base, **stopped(failed)}
    p = plans[-1]
    changed = REWRITE if setup_changed(v, p, saved) else moved_block(v, p)
    changed = changed or (UNITS if units_changed(v, p) else None)
    # nothing is read off a file: every plan shown is held to today's check again, whatever its ids or format, and one
    # that fails, or that today's check can't read, shows nothing of itself (round 38, M4; round 40, H3)
    failing, reasons = _failing(v, p, plans[:-1], changed)
    if failing:
        return {**base, "state": "failed", "failed": one_prompt(v, changed, failing), "text": ""}
    sessions = _sessions(p, (saved or {}).get("minutes_per_session"), saved)
    progression = plan_progression.lines_of(p.get("progression"))
    # a stop returned above: here a plan is under a changed setup or units, or checked, whatever moved since (round 65);
    # either way the person reads it against every limit and hold themselves, since no line claims one (D375)
    if changed is not None and changed["text"] in CHANGED_ITEMS:
        checked, not_checked = changed_lines(changed)
        reading = read_yourself.for_plan(v, saved, p)
    elif plan_recheck.older(p):
        # shown only as saved (a test's hand-made plan): today's check can't hold it, so it claims nothing
        checked, not_checked, reading = "", "", read_yourself.for_plan(v, saved, p)
    else:
        figures = not any(plan_recheck.FIGURE.search(r) for r in reasons)
        checked, not_checked, reading = checked_for(v, saved, p, figures)
    return {
        **base,
        "state": "failed" if failed else "active",
        "focus": _focus(p.get("focus") or []),
        "sessions": sessions,
        "days_line": days_line(sessions, saved),
        # D172: Your setup no longer matches the setup this plan was written for; or what moved since that a plan
        # written now would answer differently (round 65)
        "setup_changed": one_prompt(v, changed, changed),
        # what changes next time, one line per kind, each led by it (D190); a format-7 plan's one line
        "progression": progression,
        # the same lines, each kind apart from its line, for a column of kinds (round 20)
        "progression_rows": plan_rows.progression_rows(progression),
        "habits": list(p.get("habits") or []),
        "food": p.get("food") or "",
        # the same words in two lines, protein then the rest, as the tab paints them (round 36)
        "food_lines": food_lines(p.get("food")),
        # the kidney line under the food while the record caps protein (D163), never a file's: a plans/ file brought
        # its own under a full ✓ (round 38, H6)
        "protein_note": brief.KIDNEY_LINE if brief.kidney_limited(v.record) else "",
        "summary": p["summary"],
        # gym equipment the setup hasn't ticked (D158); "" when none
        "suggestion": p.get("suggestion") or "",
        # never over what a stop or a changed setup has made untrue (D177)
        "checked": checked,
        # what it holds no plan to and is no limit, in the attention color (round 32)
        "not_checked": not_checked,
        # every limit, cap and hold, for the person to read the plan against, in the attention color (D375)
        "read_yourself": reading,
        "pdf_link": PDF_LINK,
        # the days for a workout app, offered only when each dose is the plan's own numbers, and never in units Your
        # setup no longer uses (round 76): both apps' sets are written from those numbers
        "workout_link": WORKOUT_LINK if changed is not UNITS and liftosaur.ready(p, profile.exercises()) else "",
    }
