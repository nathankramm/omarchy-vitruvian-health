"""When the Plan tab asks for a rewrite (round 65, the owner: "a prompt shows only when acting on it would change
something"). A plan is flagged only when one written now would come out different: its kind flips (a cut starts or
ends, a hold or a doctor line appears or clears), its focus changes past a site's own measuring error, the 7-day
average weight moves 5% or the waist 1 in (2.5 cm) from where they were when it was written. Your setup changing is
views_plan's, and a plan that no longer passes the check is plan_recheck's. Nothing else flags it: a weigh-in, a night
of sleep data or a removed entry never does."""

from . import brief, details, dictionary, notes, plan, plan_recheck, units, views_add
from .clock import time_order

# 5% of the weight the plan was written at, on the 7-day average: past the largest change day-to-day variation makes at
# 99.9% (+3.4/-3.3%, the weight's own change check, data/sources.json), so a move this size is the body, not the scale
WEIGHT_MOVE = 0.05
# 1 in, or 2.5 cm, in the person's own units: twice the waist's ANSUR II allowable error (2 x 1.2 cm), the line D129
# already draws between tape noise and a real gap; a waist measured at home from written steps agrees closely with a
# trained measurer's (Barrios et al. 2016), so the trained measurers' error stands for the person's own tape
WAIST_MOVE_CM = {"us": units.CM_PER_IN, "metric": 2.5}
# a site's own measuring error is its ANSUR II allowable error, the error gaps.tape counts a site at ideal within: two
# sites within one error of each other can't be told apart, so one takes another's place in the focus only past one
# error, a focus site counts as reached only at its ideal (one error past the line where it stopped counting as under),
# and a new site joins only one error past that line
FOCUS_MARGIN_ERRORS = 1
# gaps.tape counts a site at its ideal within one allowable error: past it, under its ideal
UNDER_LINE_ERRORS = 1
# the most sites a focus lists beside the waist (plan.MAX_FOCUS with "waist" first)
FOCUS_SLOTS = {"waist": plan.MAX_FOCUS - 1}

STILL_CUT = "this plan still has a cut"
NO_CUT = "this plan has no cut"
# why a cut ended, by what holds the weight now
CUT_ENDED = {
    "thin": "Your BMI is under 18.5 now",
    "eating_disorder": "You named an eating disorder",
    "no_loss": "Your setup says not to lose weight",
    "lean": "You reached your ideal waist",
    "under_weight": "Your weight is at or under its ideal now",
    "near": "Your waist is near its ideal now",
    "no_fat": "You have no fat to lose now",
}
# why a cut began, by what held the weight then
CUT_BEGAN = {
    "thin": "Your BMI is 18.5 or more now",
    "eating_disorder": "Your setup no longer names an eating disorder",
    "no_loss": "Your setup no longer says not to lose weight",
    "lean": "Your waist is over its ideal again",
    "under_weight": "Your weight is over its ideal now",
    "near": "Your waist is far enough over its ideal for a cut now",
    "no_fat": "You have fat to lose now",
}
GROWN = "You are 18 now: this plan was written for 16 and 17"
YOUNGER = "Your details say you are 16 or 17: this plan was written for an adult"
KIDNEY_CAP = (
    f"Since this plan, your eGFR is under {brief.KIDNEY_EGFR_BELOW}, which caps your protein",
    f"Since this plan, your eGFR is {brief.KIDNEY_EGFR_BELOW} or more, so your protein has no cap",
)
# each doctor line and gate lab (plan.GATE_NOTES, plan.GATE_LABS): (appeared, cleared)
HIGH_BP = f"{notes.HIGH_SYSTOLIC}/{notes.HIGH_DIASTOLIC}"
AVERAGE_BP = f"{notes.BP_DAYS}-day average blood pressure"
LOW_BP = f"{notes.BP_SYSTOLIC_AVG}/{notes.BP_DIASTOLIC_AVG}"
LOSS = f"{notes.LOSS_SHARE:.0%} in 6 months"
GATES = {
    "high_blood_pressure": (
        f"Since this plan, a blood pressure reading was {HIGH_BP} or more",
        f"Since this plan, your blood pressure readings are under {HIGH_BP} again",
    ),
    "blood_pressure": (
        f"Since this plan, your {AVERAGE_BP} is {LOW_BP} or more",
        f"Since this plan, your {AVERAGE_BP} is under {LOW_BP}",
    ),
    "weight_loss": (
        f"Since this plan, your weight is down more than {LOSS}",
        f"Since this plan, your weight is no longer down more than {LOSS}",
    ),
    "kidney": (
        f"Since this plan, your eGFR is under {views_add.KIDNEY_SOON_BELOW}",
        f"Since this plan, your eGFR is {views_add.KIDNEY_SOON_BELOW} or more",
    ),
    "resting_hr": (
        "Since this plan, your 30-day average resting heart rate is 30 bpm or less",
        "Since this plan, your 30-day average resting heart rate is over 30 bpm",
    ),
    "hemoglobin": (
        "Since this plan, your hemoglobin is under the lab's range",
        "Since this plan, your hemoglobin is back in the lab's range",
    ),
    "tsh": (
        "Since this plan, your TSH is outside the lab's range",
        "Since this plan, your TSH is back in the lab's range",
    ),
}


def flag(v, p):
    """The sentence that asks for a rewrite of the plan `p`, or "": the first trigger that fires, in a fixed order. With
    nothing saved or removed since the plan, only a birthday moves it: the 7-day average emptying into the latest
    weight, as days pass, flipped a plan's kind though nothing had changed (round 30, G-6)."""
    then = plan_recheck.as_accepted(v, p, v.sys) if len(str(p.get("accepted_at") or "")) > 10 else None
    if then is None:
        return ""
    if not entered_since(v, p):
        return age_flip(v, then)
    for trigger in (kind_flip, gate_flip, focus_change, waist_move, weight_move):
        said = trigger(v, then, p)
        if said:
            return said
    return ""


# ---- (1) its kind ----------------------------------------------------------------------------------------------


def held_by(v):
    """What holds the weight, by name, or "" with a cut: the brief's own hold, a waist at its ideal (as Body says it)
    or near it, no fat to lose."""
    hold = brief.hold(v)
    named = {
        brief.EATING_DISORDER_LINE: "eating_disorder",
        brief.LEAN_BMI_LINE: "thin",
        brief.NO_LOSS_LINE: "no_loss",
        brief.LEAN_LINE: "lean",
        brief.UNDER_WEIGHT_LINE: "under_weight",
    }
    if hold:
        return named.get(hold, "near")
    if brief.priority(v) != "waist":
        return "lean" if _waist_at_ideal(v) else "near"
    return "" if cut(v) else "no_fat"


def _waist_at_ideal(v):
    """The waist within its own measuring error of its ideal, where Body says "at ideal"."""
    return any(r["id"] == "waist" and r["at_ideal"] for r in v.body["tape"])


def cut(v):
    """The brief gives a cut, as its intake range is drawn."""
    return brief.cuts(v)


def entered_since(v, p):
    """A value was saved or removed after the plan was accepted."""
    mark = time_order(p.get("accepted_at"))
    return any(time_order(e.get("recorded")) > mark for e in v.record.all)


def age_flip(v, then):
    grew = details.growing(then.store, then.today), details.growing(v.store, v.today)
    if grew[0] == grew[1]:
        return ""
    return GROWN if grew[0] else YOUNGER


def kind_flip(v, then, p):
    """At 16 and 17 or not, a cut or none, the kidney cap or none: at once, whatever the size of the move."""
    if age_flip(v, then) or details.growing(v.store, v.today):
        return age_flip(v, then)
    was, now = cut(then), cut(v)
    if was and not now:
        return f"{CUT_ENDED[held_by(v)]}: {STILL_CUT}"
    if now and not was:
        return f"{CUT_BEGAN[held_by(then)]}: {NO_CUT}"
    capped = brief.kidney_limited(then.record), brief.kidney_limited(v.record)
    if capped[0] != capped[1]:
        return KIDNEY_CAP[0 if capped[1] else 1]
    return ""


def gate_flip(v, then, p):
    """A doctor line or a gate lab appeared or cleared: the plan's own list where it has one (accept writes it)."""
    was = set(p["gates"]) if isinstance(p.get("gates"), list) else set(brief.gates(then))
    now = set(brief.gates(v))
    for gate in sorted(now ^ was):
        if gate in GATES:
            return GATES[gate][0 if gate in now else 1]
    return ""


# ---- (2) its focus ---------------------------------------------------------------------------------------------


def under_errors(v):
    """{site: how far under its ideal, in its own measuring errors} for each site a plan can work."""
    out = {}
    for r in v.body["tape"]:
        if r["id"] in brief.NOT_A_FOCUS:
            continue
        out[r["id"]] = -r["gap_cm"] / (dictionary.get(r["id"])["ansur_allowable_mm"] / 10)
    return out


def _your(site, verb_one, verb_many):
    label = dictionary.get(site)["label"].lower()
    many = label.endswith("s")
    return f"Your {label} {verb_many if many else verb_one}", "them" if many else "it"


def focus_change(v, then, p):
    """A focus site reached its ideal; a site now clearly under its ideal is past a focus site by a full error, or
    joins a focus with room; each only where it wasn't so when the plan was written."""
    focus = [f for f in p.get("focus") or [] if f not in ("waist", "hold")]
    now, was = under_errors(v), under_errors(then)
    for site in focus:
        if site in now and now[site] <= 0:
            said, it = _your(site, "reached its ideal", "reached their ideal")
            return f"{said}: this plan still works on {it}"
    slots = FOCUS_SLOTS.get(brief.priority(v), plan.MAX_FOCUS)
    for site, errors in sorted(now.items(), key=lambda kv: -kv[1]):
        if site in focus or not _joins(site, errors, focus, now, slots):
            continue
        if site in was and _joins(site, was[site], focus, was, slots):
            continue
        said, it = _your(site, "is under its ideal now", "are under their ideal now")
        return f"{said}: this plan doesn't work on {it}"
    return ""


def _joins(site, errors, focus, under, slots):
    """A site clearly under its ideal (one error past the line), with room in the focus or past a focus site."""
    if errors <= UNDER_LINE_ERRORS + FOCUS_MARGIN_ERRORS:
        return False
    if len(focus) < slots:
        return True
    return any(errors > under.get(f, 0) + FOCUS_MARGIN_ERRORS for f in focus)


# ---- (3) and (4): how far the weight and the waist moved -------------------------------------------------------


def waist_move(v, then, p):
    """The waist as Body shows it then and now, each rounded as shown: a move of 1.0 in reads 1.0 in."""
    was, now = _waist_cm(then), _waist_cm(v)
    if was is None or now is None:
        return ""
    moved = abs(units.shown_gap_cm(now, was, v.sys))
    if units.round_half_up(moved / _scale(v.sys), 1) < units.round_half_up(WAIST_MOVE_CM[v.sys] / _scale(v.sys), 1):
        return ""
    return f"Your waist moved {v.length(moved)} since this plan"


def _waist_cm(v):
    return next((r["you_cm"] for r in v.body["tape"] if r["id"] == "waist"), None)


def _scale(sysname):
    return units.CM_PER_IN if sysname == "us" else 1.0


def weight_move(v, then, p):
    was, now = then.body["weight"], v.body["weight"]
    if was is None or now is None or abs(now["kg"] - was["kg"]) < WEIGHT_MOVE * was["kg"]:
        return ""
    which = "7-day average weight" if now["kind"] == "mean7" else "weight"
    return f"Your {which} moved {v.mass(abs(now['kg'] - was['kg']))} since this plan"


# ---- Definitions ---------------------------------------------------------------------------------------------------


def definition(v):
    """The term Definitions shows for Rewrite plan: every trigger and its size, in the person's units."""
    waist = units.length_text(WAIST_MOVE_CM[v.sys], v.sys, 0 if v.sys == "us" else 1)
    return (
        "Rewrite plan: asked for only when a plan written now would come out different: a cut starts or ends, a doctor "
        "line or a hold appears or clears, a site joins or leaves your focus by more than its measuring error, your "
        f"7-day average weight moves {WEIGHT_MOVE:.0%} or more (past its day-to-day swing), your waist moves {waist} "
        "or more (twice its measuring error), Your setup changes, or the plan no longer passes Vitruvian's check. A "
        "weigh-in or a night's sleep alone asks for nothing."
    )
