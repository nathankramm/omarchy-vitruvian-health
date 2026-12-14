"""The plan the Plan tab shows is held to plan-check again each time it is shown (round 37, R30-C1-14): every file in
plans/ is the agent's to write, so no mark the engine leaves there can tell its own write from the agent's, and a ✓ is
never read off a file. The check runs read-only against the brief the engine builds from today's record, as plan-check
holds a new plan (round 40, H3: a file rewritten in place kept its own accepted_at, gates and index_id, was checked
against the record of its own day, and earned the Checked line under a later kidney cap). Only numbers the plan quoted
from the record, which it has moved past since, and a focus site the record has moved past are let stand, and only
where the record as it stood when the plan was accepted passes it: plan_flags says when they ask for a rewrite (round
65). Nothing is written."""

import datetime as dt
import re

from . import agent_dates, brief, plan, weekdays
from .clock import time_order


def _other(sysname):
    return "metric" if sysname == "us" else "us"


def as_accepted(v, p, sysname):
    """A view of the record on the day the plan was accepted, with only what had been recorded by then; None without
    its day."""
    try:
        day = dt.date.fromisoformat(str(p.get("start_date")))
    except ValueError:
        return None
    mark = time_order(p.get("accepted_at"))
    then = [e for e in v.record.all if time_order(e.get("recorded")) <= mark]
    return type(v)(v.store, v.env, sysname, day, v.now, read=(then, v.unread_lines))


def _in(v, sysname):
    """The same view in other units, the index not read again."""
    return type(v)(v.store, v.env, sysname, v.today, v.now, read=(v.record.all, v.unread_lines))


def document(p, brief_id):
    """The accepted plan as an agent's plan.json says it: the plan's own keys, in today's format."""
    doc = {k: p[k] for k in plan.TOP_KEYS if k in p}
    return {**doc, "format": plan.FORMAT, "brief_id": brief_id}


# tests that print hand-made plans (80 days, a character no face has) set this; the window never does, and an agent
# that sets it on its own run of the engine changes only what that run prints
AS_SAVED = "VITRUVIAN_PLANS_AS_SAVED"


def older(p):
    """A plan in an older format (D137 to D190): today's check can't hold it, so it is shown with no ✓."""
    return p.get("format") != plan.FORMAT


# what a setup changed since the plan refuses by its own gear, days and minutes: the change's own line says so, and
# the rest of the check still holds the plan (round 38, M4: a stale setup id showed a plan unchecked)
SETUP_REASONS = re.compile(
    r'needs "[^"]+", which Your setup does not have$|names "[^"]+" equipment, which Your setup does not have$'
    r"|^\d+ sessions: Your setup has \d+ training days? a week$|with the warm-up.*: Your setup allows \d+ min$"
    r"|is not a weight in Your setup \(|is outside the weights in Your setup \("
)
LOAD_UNTRACED = re.compile(r'^exercise "(.+)": [\d.,]+ is not in the brief$')


def _not_the_setups(found):
    """The reasons that are no gear, day or minute of a changed setup, nor a load number of an exercise it took the
    gear of."""
    gear = [r for r in found if SETUP_REASONS.search(r)]
    named = {r.split('"')[1] for r in gear if r.startswith('exercise "')}
    return [
        r for r in found if r not in gear and not (LOAD_UNTRACED.match(r) and LOAD_UNTRACED.match(r).group(1) in named)
    ]


# what the record's numbers moving makes a plan say wrong, never a rule it breaks (round 40, H3): a number the summary,
# a habit or the food line quoted, a calorie or protein figure its range has moved past, the sites to account for, fat
# to lose. Never a load, a step, a cap or a ceiling: the kidney cap and a doctor's ceiling refuse in their own words
QUOTED = r"(?:the summary|a habit|food)"
STALE_NUMBER = re.compile(
    rf"^{QUOTED}: [\d.,]+(?:[\u2013-][\d.,]+)?(?:\s*\S+)? is not in the brief$"
    rf"|^{QUOTED}: [\d.,]+ is not [\w' ]+'s number$"
    rf"|^the number \S+ in {QUOTED} is not in the brief$|^the waist is the priority: the summary must state "
    r'|^food: [\d,]+ kcal is outside your intake range \(|^not accounted for: |: "[^"]+" is not your fat to lose \('
    rf'|^{QUOTED}: "[^"]+" (?:for a meal )?is outside (?:your protein range|the brief\'s per-meal protein) \('
    r"|^food must give protein per meal, using one of the brief's per_meal rows as written$"
)
# a site the plan accounted for that today's record no longer asks about: it says nothing wrong (a line that clears
# moves nothing, round 33, H4)
NO_LONGER_ASKED = re.compile(r'^accounted: "[^"]+" is not in the brief\'s to_account$')
# a focus site the record has moved to, or past, the line where it counts as under its ideal: plan_flags asks for a
# rewrite only a full measuring error past it (round 65), so a site on the line never flips the plan back and forth
FOCUS_SITE = re.compile(
    r'^focus "[^"]+" is (?:not a site a plan can work|over its ideal): remove it|^focus \["hold"\] is only for when no '
)
# a figure the plan states that today's ranges have moved past: the Checked line leaves the figures out (D375)
FIGURE = re.compile(
    r"^food: [\d,]+ kcal is outside your intake range \(|is outside (?:your protein range|the brief's per-meal protein)"
    r"|^food must give protein per meal"
)
PASS, NUMBERS, FAIL = "pass", "numbers", "fail"


def verdict(v, p, before, setup_changed=False):
    """(PASS, []), (NUMBERS, reasons) or (FAIL, reasons) for the shown plan `p`; `before`, the accepted plans before
    it. PASS: it passes today's brief. NUMBERS: today's brief refuses only what the record's numbers moving makes it
    say wrong, or a focus site the record moved, and the brief rebuilt from the record as it stood when the plan was
    accepted passes it whole: it shows, and claims a figure only where today's ranges hold it; a figure a file made
    up was in no day's ranges. FAIL: it shows nothing of itself. A plan in an older format passes here; the tab says it
    can't read it. Under a changed setup, what its gear, days and minutes refuse is the change's own line's."""
    if older(p) or v.env.get(AS_SAVED):
        return PASS, []
    found = [r for r in _today(v, p, before) if not NO_LONGER_ASKED.match(r)]
    found = _not_the_setups(found) if setup_changed else found
    if not found:
        return PASS, []
    if all(STALE_NUMBER.search(r) or FOCUS_SITE.search(r) for r in found) and passes_as_accepted(
        v, p, before, setup_changed
    ):
        return NUMBERS, found
    return FAIL, found


def _since_accepted(found):
    """The reasons today's check gives that a plan accepted before them may lack: a habit on a missed day, asked of a
    new plan since round 71, and a date written as 2026-10-07, refused since round 72 (D551). A plan the person already
    has keeps showing; its next rewrite carries one and says its dates the window's way."""
    return [r for r in found if r != weekdays.NEED_MISSED and not agent_dates.is_reason(r)]


def _today(v, p, before):
    """plan-check's reasons against the brief built from today's record, in the person's units and the other (round
    36): [] when either passes."""
    found = []
    for sysname in (v.sys, _other(v.sys)):
        now = v if sysname == v.sys else _in(v, sysname)
        b = brief.build(now, before)
        if b is None:
            continue
        got = _since_accepted(plan.check(document(p, b["brief_id"]), b))
        if not got:
            return []
        found = found or got
    return found or [NO_BRIEF]


def passes_as_accepted(v, p, before, setup_changed):
    """The brief rebuilt from the record as it stood when the plan was accepted passes it whole, in either units."""
    for sysname in (v.sys, _other(v.sys)):
        then = as_accepted(v, p, sysname)
        b = brief.build(then, before) if then is not None else None
        if b is None:
            continue
        found = _since_accepted(plan.check(document(p, b["brief_id"]), b))
        if not (_not_the_setups(found) if setup_changed else found):
            return True
    return False


NO_BRIEF = "no brief can be built for this plan"
