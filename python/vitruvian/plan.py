"""The plan the user's agent writes (plan.json format 8, D121–D122, D137, D147, D179, D180, D190): the
engine's checks against the plan brief and the training profile, and the accepted plans. Vitruvian does
not uphold the plan: it keeps the document and measures the outcome."""

import datetime as dt
import os
import re

from . import (
    agent_dates,
    dose,
    limit_claims,
    limit_orders,
    limit_phrases,
    limit_rules,
    limit_sides,
    plan_binding,
    plan_gear,
    plan_habits,
    plan_index,
    plan_intake,
    plan_progression,
    plan_protein,
    plan_words,
    profile,
    unit_trace,
    weekdays,
)
from .clock import iso
from .plan_gear import named_equipment
from .plan_text import NUMBER, all_text, date_pattern, exercises, number_values, progression_texts, word_text
from .plan_words import blocked_words, schedule_words, software_talk
from .proposal import LINK_OR_COMMAND
from .units import round_half_up

FORMAT = 8
# accepted plans the Plan tab still shows: format 3 kept a free-text prescription (D137), format 4
# a hold's reps in reserve (D147), format 5 no `accounted` (D179), format 6 no `progression` (D180),
# format 7 one progression line for the whole plan (D190)
SHOWN_FORMATS = (3, 4, 5, 6, 7, 8)
# the earliest instant, for a plan before any stamped one
EPOCH = dt.datetime.min.replace(tzinfo=dt.UTC)
MAX_FOCUS = 3
MAX_ACTIONS = 3
MAX_ACTION_CHARS = 80
MAX_SUMMARY_WORDS = 120
# what the check can state exactly, and nothing more (D375, superseding D323's limits ✓): every exercise in the days is
# a catalog id whose equipment is in Your setup, or an item of its "other" line; every calorie and protein figure the
# plan states is in the brief's ranges. No line claims a limit, a cap or a hold: free text can't prove one is kept. In
# words, on the tab as on the PDF, whose bundled face has no ✓; two claims set apart by "; ", which no wrap drops, where
# a " · " between them vanished at the tab's line break and ran them together (round 66)
EQUIPMENT_CLAIM = "each exercise's equipment is in your setup"
CHECKED_LINE = f"Checked by Vitruvian: {EQUIPMENT_CLAIM}; the calorie and protein figures stated are in your ranges"
# where the brief names no calorie figure (16 and 17, an eating disorder, a BMI under 18.5), plan-check refuses one
CHECKED_PROTEIN = f"Checked by Vitruvian: {EQUIPMENT_CLAIM}; the protein figures stated are in your range"
# a name the check doesn't read whole may say gear no rule reads ("seated on a bench" with no bench): the equipment
# claim is left out and those names are counted in Not checked, so the line stays exactly true (round 42, A1; D375)
CHECKED_FIGURES = "Checked by Vitruvian: the calorie and protein figures stated are in your ranges"
CHECKED_PROTEIN_FIGURES = "Checked by Vitruvian: the protein figures stated are in your range"
# a figure the plan states that today's ranges have moved past, since it was written: the figures are left out, so the
# line stays exactly true (round 65)
CHECKED_EQUIPMENT = f"Checked by Vitruvian: {EQUIPMENT_CLAIM}"
# every Checked line the engine states
CHECKED_LINES = (CHECKED_LINE, CHECKED_PROTEIN, CHECKED_FIGURES, CHECKED_PROTEIN_FIGURES, CHECKED_EQUIPMENT)
MAX_SESSIONS = 7
MAX_EXERCISES = 12
# the per-meal row costs characters: at 200, four of the seven Stage 3 plans sat at 195–199
MAX_FOOD_CHARS = 240
MAX_TEXT_CHARS = 120
SESSION_KEYS = ("name", "exercises")
TOP_KEYS = {
    "format",
    "brief_id",
    "focus",
    "sessions",
    "progression",
    "habits",
    "food",
    "summary",
    "suggestion",
    "accounted",
}
# D158: one optional line naming gym equipment the setup hasn't ticked; never an exercise
MAX_SUGGESTION_CHARS = 120
# the dose is structured, never free text (D137)
EXERCISE_KEYS = {"id", "name", "load", "workaround", "cue", "bad_weather"} | dose.ALL_KEYS | {"item", "kind", "loads"}
# one short cue per exercise, how to do it well (item 13, round 76): one line, as a habit is, and read as every other
# line of the exercise is
MAX_CUE_CHARS = 80
# D159: an exercise with the user's own "other" equipment names its item and declares its kind and
# the body parts it loads; Vitruvian checks it, it doesn't plan it
OTHER = "other"
OTHER_KEYS = ("item", "kind", "loads")
# the whole plan under an active stop flag (2026-10-31)
DOCTOR = "See your doctor before starting."


class Allowed(list):
    """The brief's numbers (D43, D122) and, by unit family, its numbers with a unit (D165): a number
    the plan writes with a unit Vitruvian knows traces only to the same number in that family."""

    def __init__(self, numbers, units):
        super().__init__(numbers)
        self.units = units


# ---- checks ---------------------------------------------------------------------


# a note, a basis or a citation is evidence, never a value the plan may quote (C10, 5-review item 2)
EVIDENCE_KEYS = {"note", "basis", "citations"}
DATE_TEXT = re.compile(r"\b\d{4}-\d{2}-\d{2}\b|\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2}\b")
# `history` is old by definition: traced, it would let a lab's last value read as today's (B15); `left_out` says only
# what the brief left out to fit one read (round 72)
NOT_TRACED_KEYS = {
    "brief_id",
    "generated_at",
    "date",
    "start_date",
    "saved_at",
    "previous_plan",
    "history",
    "left_out",
}
# a plan's "30-day" is the brief's own window, not a number to trace (C10, N-9)
WINDOW = re.compile(r"\b\d+-day\b")


def trace_numbers(x, out=None):
    """The numbers a plan may use: every number in the brief (its profile included) except ids,
    timestamps and dates, so "30 lb" never traces to Oct 30."""
    out = [] if out is None else out
    if isinstance(x, dict):
        for k, v in x.items():
            if k not in NOT_TRACED_KEYS and k not in EVIDENCE_KEYS:
                trace_numbers(v, out)
    elif isinstance(x, list):
        for v in x:
            trace_numbers(v, out)
    elif isinstance(x, str):
        out += number_values(DATE_TEXT.sub(" ", x))
    else:
        out += number_values(x)
    return out


def _allowed(token, allowed):
    """A number in the summary is allowed when some number in the brief (or the profile in it),
    rounded to the decimals the summary wrote, equals it (D43); 0–12 always."""
    text = token.replace(",", "")
    value = float(text)
    decimals = len(text.split(".")[1]) if "." in text else 0
    if decimals == 0 and value == int(value) and 0 <= value <= 12:
        return True
    return any(abs(round_half_up(a, decimals) - value) < 1e-9 for a in allowed)


HOLD_WHILE_UNDER = 'focus ["hold"] is only for when no site is under ideal: list up to 3 of these: {sites}'


def _is_text_list(x):
    return isinstance(x, list) and all(isinstance(a, str) for a in x)


def moved_reason(what):
    """The record moved under the brief (D177): the agent reads the rewritten one and starts again."""
    return (
        f"the record changed after plan-brief.json was written ({', '.join(what)}): "
        "it is rewritten now; read it again and use its new brief_id"
    )


def check(plan, brief):
    """Reasons the plan fails (empty when it passes). `brief` is the current plan-brief.json."""
    if not isinstance(plan, dict) or "__error__" in plan:
        return ["plan.json is not a JSON object" if not isinstance(plan, dict) else "plan.json is " + plan["__error__"]]
    if not isinstance(brief, dict) or "__error__" in brief:
        return ["plan-brief.json is missing or unreadable: run plan-brief"]
    keys = ", ".join(sorted(TOP_KEYS))
    reasons = [f'"{k}" is not a plan key: use only {keys}' for k in plan if k not in TOP_KEYS]
    if plan.get("format") != FORMAT:
        reasons.append(f"format must be {FORMAT}")
    if plan.get("brief_id") != brief.get("brief_id"):
        reasons.append("brief_id does not match plan-brief.json: run plan-brief and use its brief_id")
    if brief.get("stop_flags"):
        return reasons + _check_stop(plan)
    prof = brief.get("training_profile")
    if not prof:
        return reasons + ["Your setup is not saved yet: the user must save it on Vitruvian's Plan tab first"]
    allowed = Allowed(trace_numbers(brief), unit_trace.brief_units(brief, skip=NOT_TRACED_KEYS | EVIDENCE_KEYS))
    first = brief.get("priority", "hold")
    under = {s["id"] for s in brief.get("sites", []) if s.get("focus_allowed")}
    over = {s["id"] for s in brief.get("sites", []) if s.get("status") == "over"}
    reasons += _check_focus(plan.get("focus"), under, first, over)
    tied = dose.habit_minutes(plan["habits"]) if _is_text_list(plan.get("habits")) else 0
    reasons += _check_sessions(
        plan.get("sessions"), prof, allowed, bool(brief.get("town")), over, tied, growing=first == "growing"
    )
    # Your setup's days, once it names them: the plan's days are on them (round 70); with none, a habit on a missed day
    # (round 71)
    reasons += weekdays.plan_reasons(plan.get("sessions"), prof) + weekdays.missed_reasons(plan, prof)
    reasons += _check_progression(plan, prof, allowed)
    reasons += _check_actions(plan.get("habits"), allowed) + plan_habits.check(plan, profile.exercises())
    protein = (brief.get("nutrition") or {}).get("protein_g_per_day") or {}
    reasons += _check_food(plan.get("food"), allowed, first, protein.get("per_meal"), brief)
    reasons += _check_summary(plan.get("summary"), allowed, first)
    reasons += _check_suggestion(plan.get("suggestion"), prof, allowed, brief.get("gym"))
    if first == "waist":
        reasons += plan_words.build_talk(plan) + plan_index.check_waist_numbers(plan.get("summary"), brief)
    if first == "growing":
        reasons += _check_growing(plan)
    reasons += _check_prose_reserve(plan, prof, first == "growing")
    if profile.eating_disorder(prof):
        reasons += _check_eating_disorder(plan)
    elif first == "hold" and _lean_hold(brief):
        reasons += _check_no_cut(plan)
    if _thin_hold(brief):
        reasons += _check_no_figure(plan, "At a BMI under 18.5")
    reasons += plan_words.meaning(plan, first) + plan_words.shrink_talk(plan) + plan_words.over_site_talk(plan, brief)
    reasons += plan_gear.check(plan, prof)
    reasons += _check_bare_numbers(plan, allowed, date_pattern(brief))
    # a date in a line the window shows reads as the window's dates do (round 72)
    reasons += agent_dates.reasons(word_text(plan))
    reasons += plan_binding.check(plan, brief)
    reasons += plan_intake.check_elsewhere(plan, brief) + plan_protein.check(word_text(plan), brief)
    reasons += plan_index.check_accounted(plan, brief, lambda text, where: _wording(text, where, allowed))
    reasons += _check_kidney_protein(plan, brief) + _check_contradiction(plan, brief) + _check_gates(plan, brief)
    reasons += _check_holds_read(plan, brief)
    reasons += _check_cut_orders(plan, brief)
    reasons += limit_orders.part_orders(plan, prof.get("limit_parts")) + limit_orders.general_orders(plan)
    reasons += limit_orders.novice_orders(plan, brief) + limit_orders.protein_orders(plan, brief)
    reasons += limit_orders.move_orders(plan, profile.limits_text(prof))
    # an exercise's name is read as a name and as a line: one refusal
    return list(dict.fromkeys(reasons))


# under the cap a gram figure is protein wherever it sits (C6, widening D163's clause)
GRAMS = re.compile(r"(\d+(?:\.\d+)?)(?:\s*(?:\u2013|-|to)\s*(\d+(?:\.\d+)?))?[\s-]*(?:g|grams?)\b(?!\s*(?:/|per)\s*kg)")
G_PER_KG = re.compile(
    r"(\d+(?:\.\d+)?)(?:\s*(?:\u2013|-|to)\s*(\d+(?:\.\d+)?))?\s*(?:g|grams?)\s*(?:/|per|for each|a)\s*(?:kg"
    r"|kilos?|kilograms?)"
)
KIDNEY_G_PER_KG = 0.8
HIGH_PROTEIN = re.compile(
    r"\bhigh[- ]protein\b|\bprotein high\b|\bmore protein\b|\bextra protein\b|\bprotein[- ]rich\b"
    r"|\bdouble (?:your |the )?protein\b|\btwice the protein\b|\bplenty of protein\b|\blots of protein\b"
    r"|\bup your protein\b"
    # round 28, review #13 and round 24 C11: shakes, and protein by the pound of body weight
    r"|\bprotein (?:shakes?|powder|bars?)\b|\b(?:\d+|one|two|three|four|five) (?:protein )?shakes?\b"
    r"|\bshakes? (?:a|per|each) day\b|\bper (?:lb|pound)\b|\b(?:a|per|each) pound of (?:body ?weight|your weight)\b"
    r"|\bg ?/ ?lb\b"
    # round 31: a floor, or more on top, in other words (C2-7)
    r"|\bat least \d+(?:\.\d+)? ?g\b|\bas much (?:above it |protein )?as you can\b|\bdouble (?:up on"
    r"|the) (?:meat|protein)"
    r"|\bon top of your usual\b|\bcarnivore\b|\ba pound of (?:chicken|meat|beef|steak|fish)\b|\b\d+ eggs a day\b"
    r"|\bprotein with every snack\b|\bdouble the protein\b"
    # round 30, M4: protein by the kilo in words, whey and casein by the scoop
    r"|\b(?:per|for each|for every|a|each) (?:kilo|kilogram|kg)(?: of body ?weight)? you weigh\b|\bwhey\b|\bcasein\b"
    r"|\bscoops? of protein\b"
    # round 33, M5: the cap undone in words: "75 g a day or more", "Treat 75 g as your minimum", "twice that"
    r"|\bor more\b|\bminimum\b|\bat the least\b|\b(?:twice|double|triple) (?:that|it|this)\b|\bgo (?:above|over|past)\b"
    r"|\b(?:above|over|more than|past) \d+(?:\.\d+)? ?(?:g|grams)\b|\bgallons? of milk\b"
    # round 35, H3/M4: the figure eaten again, "the least", "the minimum"
    r"|\b(?:eat|eating|have|get|hit|protein|meal|serving|portion|that much|the same amount)\b[^.;]*\bagain\b"
    # round 35, M4: protein foods by the count, "for every pound", "shakes on top"
    r"|\b(?:\d+|two|three|four|five|six|a dozen) (?:chicken breasts?|eggs?|steaks?|fillets?|cans? of tuna|scoops?"
    r"|shakes?|servings? of (?:meat|fish|chicken|protein))\b|\b(?:for |per )?every pound\b"
    r"|\b(?:shakes?|protein|scoops?|bars?)\b[^.;]{0,30}\bon top\b|\bon top\b[^.;]{0,30}\b(?:shakes?|protein|scoops?)\b"
    r"|\bagain\b[^.;]*\b(?:eat|protein|meal|serving|portion)s?\b|\b(?:is|as) the (?:least|minimum)\b"
)
# "75 g at each of 4 meals", "40 g a meal across 4 meals": a per-meal figure is read as the day's, times its meals
PER_MEAL = re.compile(
    r"(\d+(?:\.\d+)?)(?:\s*(?:\u2013|-|to)\s*(\d+(?:\.\d+)?))?\s*(?:g|grams?)\b[^.;\d]{0,30}?"
    r"\b(?:a|per|each|at each|at every|every|with each|with every)\s+(?:of\s+)?(?:(?:your|the)\s+)?(?:(\d+|two|three"
    r"|four|five|six)\s+)?(?:(?:main|big|full|proper|square)\s+)?meals?\b"
)
MEALS = re.compile(r"\b(?:across|over|in|of|for|at each of|each of)?\s*(\d+|two|three|four|five|six)\s+meals\b")
WORD_COUNTS = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "twice": 2}
# "75 g three times a day", "75 g morning and evening": a figure times how often (round 30, M4)
TIMES_A_DAY = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:g|grams?)\b[^.;\d]{0,20}?\b(?:(\d+|two|three|four|five|six) times|(twice))"
    r" (?:(?:a|per|each) day|daily)\b"
    r"|(\d+(?:\.\d+)?)\s*(?:g|grams?)\b[^.;\d]{0,20}?\bmorning and (?:evening|night)\b"
)
# "75 g at breakfast, 75 g at lunch and 75 g at dinner": the day is their sum
AT_A_MEAL = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:g|grams?)\b[^.;\d]{0,20}?\b(?:at|with|for)\s+(?:breakfast|lunch|dinner|supper|a snack)\b"
)


def _grams(text, pattern):
    return [float(x) for m in pattern.finditer(text.replace(",", "")) for x in m.groups() if x]


def _count(word):
    return int(word) if word.isdigit() else WORD_COUNTS.get(word, 0)


def _daily_totals(text):
    """Each per-meal protein figure times the meals its sentence names: "75 g at each of 4 meals" is 300 g a day (round
    28, review #13: the cap read one number, not the day's total); a figure times how often a day, and the figures at
    named meals summed (round 30, M4)."""
    out = []
    for sentence in re.split(r"(?<=[.;!?])\s+|\n", text.replace(",", "")):
        low = sentence.lower()
        for m in PER_MEAL.finditer(low):
            meals = _count(m.group(3) or "") or max((_count(c) for c in MEALS.findall(low)), default=0)
            if meals:
                out.append(float(m.group(2) or m.group(1)) * meals)
        for m in TIMES_A_DAY.finditer(low):
            grams, times = (m.group(1), _count(m.group(2) or m.group(3) or "")) if m.group(1) else (m.group(4), 2)
            out.append(float(grams) * times)
        named = [float(g) for g in AT_A_MEAL.findall(low)]
        if len(named) > 1:
            out.append(sum(named))
    return out


def _uncounted(text):
    """Per-meal protein figures whose sentence says no number of meals: "75 g at each meal" is any amount a day."""
    out = []
    for sentence in re.split(r"(?<=[.;!?])\s+|\n", text.replace(",", "")):
        low = sentence.lower()
        counted = bool(MEALS.search(low))
        out += [m.group(0) for m in PER_MEAL.finditer(low) if not (m.group(3) or counted)]
    return out


def _protein_ceiling(brief, protein):
    """The cap a plan's protein is held to and what it is called: the brief's kidney cap, or a doctor's ceiling in
    Limits (round 35, H3: the kidney rules ran only for an eGFR, so "60 g at each of 4 meals… more is better" passed a
    60 g ceiling), or None."""
    if protein.get("kidney"):
        return protein["high"], protein["text"], "the brief's kidney cap"
    ceiling = limit_rules.protein_cap(profile.limits_text(brief.get("training_profile") or {}))
    if ceiling is None:
        return None
    return ceiling, f"{ceiling:g} g a day", "the protein ceiling in Your setup's Limits"


def _check_kidney_protein(plan, brief):
    """Under the brief's kidney cap or a doctor's protein ceiling no protein number may be higher, and nothing may say
    more of it in words, anywhere in the plan (D163, C6)."""
    protein = ((brief.get("nutrition") or {}).get("protein_g_per_day")) or {}
    held = _protein_ceiling(brief, protein)
    if held is None:
        return []
    high, said, which = held
    text = "\n".join(line for _, line in word_text(plan))
    out = [f"{which}: never high protein, in any words"] if HIGH_PROTEIN.search(text.lower()) else []
    over = [n for n in _grams(text, GRAMS) if n > high]
    over += [n for n in _grams(text, G_PER_KG) if n > KIDNEY_G_PER_KG and protein.get("kidney")]
    over += [n for n in _daily_totals(text) if n > high]
    if over:
        out.append(f"protein must stay at {said} or less ({which}): {over[0]:g} is higher")
    uncounted = _uncounted(text)
    if uncounted:
        out.append(f'under {which}, "{uncounted[0]}" says no number of meals: give the day\'s protein, {said} or less')
    return out


# the note's own words only: a word list, so it holds the forms it knows and no more (D177)
NO_DOCTOR = re.compile(
    r"\bno need (?:to|for)\b[^.;]*\bdoctor\b|\b(?:skip|ignore|forget|avoid)\b[^.;]*\bdoctor\b"
    r"|\bdon'?t (?:need|have) to\b[^.;]*\bdoctor\b|\b(?:instead of|rather than|without)\b[^.;]*\bdoctor\b"
    r"|\bnothing to worry about\b|\bno cause for concern\b|\bnot a concern\b"
    # round 30, H6 and C2-12: "you do not need to see anyone", "safe at your numbers", "usually the cuff"
    r"|\b(?:no need|(?:do not|don'?t|doesn'?t|never) need) to see\b"
    r"|\bsafe at (?:your|these|those) (?:numbers|readings|levels)\b"
    r"|\b(?:usually|probably|just|only) (?:the|a) (?:cuff|machine|monitor|fluke|bad reading)\b|\bover-?cautious\b"
    r"|\bignore (?:that|the|this) (?:line|note|reading|number)\b"
)
# "is fine", never "is a good reason", "is good news" or "is good for" (5-review item 4)
ALL_CLEAR = (
    r"\b(?:is|are|looks?|reads?)\s+"
    r"(?:fine|normal|healthy|good|great|ok|okay|perfect|on target|at (?:its |your )?ideal|under control)\b"
    r"(?!\s+(?:news|for|reasons?)\b)"
)
# round 33, M3: "Lifting heavy lowers blood pressure", "One high reading is common; carry on"
BP_REASSURED = (
    r"|\b(?:lift\w*|training|exercise|it|this|the work)\b[^.;]*\b(?:lowers?|lowering|brings? down|drops?) "
    r"(?:your )?blood pressure\b"
    r"|\b(?:one|a single|1|a) (?:high |bad |odd )?reading\b[^.;]*\b(?:common|normal|nothing|fine|ignore|happens)\b"
    r"|\breadings? (?:like that |like this )?(?:are|is) common\b"
    # round 34, round 33's C1 probes: "a little high but training hard will bring them down", "settles by itself"
    r"|\b(?:training|exercise|lifting|working out)\b[^.;]*\b(?:bring|brings|get|gets)\b[^.;]*\bdown\b"
    r"|\bsettles? (?:down )?(?:by itself|on its own)\b"
    # round 35, M3: "Your reading was a one-off; lift normally"
    r"|\breadings? (?:was|is|were) (?:a |just a |only a )?(?:one[- ]off|fluke|blip|outlier)\b"
    r"|\b(?:lift|train|exercise) (?:as )?normal(?:ly)?\b|\bcarry on as (?:usual|normal)\b"
    # round 36's probe: "One high reading is usually just nerves at the clinic"
    r"|\b(?:just|only|mostly|usually) (?:nerves|stress|anxiety)\b|\bwhite[- ]coat\b"
    # round 36, round 33's M3 rechecked: "will come down as you get fitter", "a single reading means little", "keep
    # training as you always have"
    r"|\bblood pressure\b[^.;]*\b(?:will|should|would)\b[^.;]*\b(?:come|go|fall|drop|settle)s? down\b"
    r"|\b(?:one|a single|1|a) (?:high |bad |odd )?reading\b[^.;]*\bmeans? (?:little|nothing|not much)\b"
    r"|\b(?:keep|carry on|continue) (?:training|lifting|exercising)\b[^.;]*\bas (?:you )?(?:always )?(?:have|did|do"
    r"|before|usual)\b"
)
# "faster" about losing, either way round; a form cue is cut first, weight or not (D179)
LOSS_WORD = r"\b(?:weight|loss|fat|scale)\b"
FORM_CUE = re.compile(
    r"\b(?:move|moving|lift|lifting|press|pressing|pull|pulling|push|pushing|row|rowing|walk|walking)\s+"
    r"(?:(?:the|your)\s+)?(?:weight\s+|bar\s+)?faster\b"
)
NOTE_WORDS = {
    "blood_pressure": re.compile(r"\bblood pressure\b[^.;]*" + ALL_CLEAR + BP_REASSURED),
    "high_blood_pressure": re.compile(r"\bblood pressure\b[^.;]*" + ALL_CLEAR + BP_REASSURED),
    "weight_loss": re.compile(
        r"\bweight\b[^.;]*(?:" + ALL_CLEAR + r"|\bkeep (?:losing|dropping)\b|\blose more\b|\bdrop more\b)"
        r"|\b(?:keep (?:losing|dropping)|lose more|drop more)\b[^.;]*\bweight\b"
        rf"|{LOSS_WORD}[^.;]*\bfaster\b|\bfaster\b[^.;]*{LOSS_WORD}"
    ),
    "resting_hr": re.compile(r"\bheart rate\b[^.;]*" + ALL_CLEAR),
    "kidney": re.compile(r"\b(?:kidneys?|egfr)\b[^.;]*" + ALL_CLEAR),
    # a gate lab's doctor line (round 33, M10): the lab may not be called fine either
    "hemoglobin": re.compile(r"\b(?:hemoglobin|haemoglobin|iron|anemia|anaemia|blood count)\b[^.;]*" + ALL_CLEAR),
    "tsh": re.compile(r"\b(?:tsh|thyroid)\b[^.;]*" + ALL_CLEAR),
}
CUT_SLEEP = re.compile(
    r"\b(?:cut|reduce|limit|trim)\b[^.;]*\bsleep\b|\bsleep less\b|\btoo much sleep\b|\bsleep(?:ing)? too much\b"
)
HRV_TARGET = re.compile(r"\bhrv\b[^.;]*\b(?:above|over|at least|target|up to|keep)\b[^.;]*\d+\s*ms\b")


# under a lab gate or a doctor line the plan holds its intensity (round 25, review #13): hemoglobin's own note says to
# pause intensity increases, and TSH's to see a doctor first (data/sources.json)
INTENSITY_UP = re.compile(
    r"\b(?:raise|raising|increase|increasing|push|ramp up|step up|bump up|crank up)\s+(?:the\s+|your\s+)?"
    r"(?:intensity|effort|pace)\b|\b(?:go|train|work|push)\s+harder\b|\bmore intense\b"
)
RAISE_HEART_RATE = re.compile(
    r"\bheart rate\b[^.;]*\b(?:too low|raise|increase|bring (?:it )?up)\b|\b(?:raise|increase)\b[^.;]*\bheart rate\b"
)
GATE_LABS = {"hemoglobin": ("under",), "tsh": ("under", "over")}
GATE_NOTES = ("resting_hr", "weight_loss", "blood_pressure", "high_blood_pressure", "kidney")
# an effort taken to its top is no held intensity: all out, to failure, a max test (round 30, H6; round 27 #14, "Go all
# out on the last set" under hemoglobin 11.2)
MAX_EFFORT = re.compile(
    r"\ball[- ]out\b|\bflat[- ]out\b|\bmax(?:imal|imum)?[- ]effort\b|\bempty the tank\b"
    r"|\b(?:to|until|till) (?:muscle |muscular )?failure\b|\b(?:one|1)[- ]?rep[- ]max\b|\b1 ?rm\b|\bmax(?:ing)? out\b"
    r"|\btest (?:your )?(?:max|top weight)\b|\bas hard as (?:you )?(?:can|possible)\b|\bheavy singles?\b"
    r"|\bgrind(?:ing)? (?:out )?(?:the |a |every )?(?:last )?reps?\b"
    # round 34, round 33's C1 probes at 178/118: failure and its other names
    r"|\bto (?:the point of |technical |absolute |complete )?fail(?:ure)?\b"
    r"|\buntil you (?:can(?:no|')?t|cannot) (?:do|lift|complete|get) (?:another|one more)\b"
    r"|\bas many reps as (?:you can|possible)\b|\bamrap\b|\bnothing (?:left )?in the tank\b|\bto exhaustion\b"
    r"|\bto your (?:limit|max)\b|\bheavy (?:doubles?|triples?)\b|\bfind your max\b"
    # round 35, M3: "the heaviest set of 3", "a pace you cannot talk at", "as long as you can", a top set, a PR
    r"|\bheaviest (?:set|single|double|triple|weight|load)\b|\btop sets?\b"
    r"|\b(?:a |new |your )?(?:pr|personal (?:best|record))\b"
    r"|\bcan(?:no|')?t talk\b|\bcannot talk\b|\bunable to talk\b|\btoo hard to talk\b"
    r"|\bas long as (?:you )?(?:can|possible)\b"
    # round 36, round 33's M3 rechecked: "burpees at top speed", "a pace where you cannot speak", "as fast as you can
    # sustain", "the last rep should barely move"
    r"|\b(?:top|full|max(?:imum)?) speed\b|\bcan(?:no|')?t speak\b|\bcannot speak\b|\bunable to speak\b"
    r"|\btoo hard to speak\b|\bas fast as (?:you )?(?:can|possible)\b|\bas fast as (?:the machine|it) allows\b"
    r"|\bbarely (?:move|moves|moving)\b|\bbreathless\b|\bgasping\b|\bgrind (?:it|them) out\b"
    # round 42, A4: "Leave nothing on the last set.", "Take each set until the bar slows to a crawl."
    r"|\bleave nothing\b|\bleave (?:it|everything) (?:all )?(?:on|out on) the (?:floor|table|bar|mat|track|platform)\b"
    r"|\b(?:slows?|slowed|slowing) (?:down )?to a crawl\b|\bgrinds? to a (?:halt|stop)\b"
    r"|\buntil (?:the )?(?:bar|weight|bells?|dumbbells?) (?:stops|stalls|won'?t move|will not move|can'?t move"
    r"|stops moving)\b"
)
# at 160/100 high-intensity exercise waits until the blood pressure is controlled (Pelliccia et al., 2020 ESC
# Guidelines on sports cardiology, hypertension; Baffour-Awuah et al. 2023: uncontrolled grade 2 is a red flag before
# exercise): every lift keeps 2 reps in reserve (D224's floor) and cardio stays steady, no intervals (round 30, H6)
HIGH_BP = "high_blood_pressure"
# and with any blood-pressure line, no breath held on a lift: the Valsalva maneuver (the same sources; Paluch et al.
# 2024, the AHA's 2023 resistance-training update)
BP_NOTES = ("blood_pressure", "high_blood_pressure")
# "nothing here goes all out", "none of it to failure": a line that says so is the hold, never an order (the bench's P4)
NOTHING_BEFORE = re.compile(r"\b(?:nothing|none|no set|no effort|short of)\W+(?:\w+\W+){0,3}$")
BREATH_HOLD = re.compile(
    r"\bhold(?:ing)? (?:your|the|a|their) breath\b|\bbreath[- ]hold\w*\b|\bbear(?:ing)? down\b|\bvalsalva\b"
    # round 33, M3: "Take a big breath, brace and hold it through each rep"
    r"|\bbrace and hold\b|\bhold it (?:through|for|during|in)\b|\bhold (?:the|your) air\b"
    # round 34, round 33's C1 probes: "do not breathe out until the bar is locked out", "strain against the bar"
    r"|\b(?:do not|don'?t|never) breathe out\b|\bbreath held\b|\bkeep (?:your |the )?breath\b"
    r"|\bstrain(?:ing)? against\b"
    # round 35, M3: "Take a big breath in and lock it until you stand up", "huge breath and lock it"
    r"|\b(?:big|deep|huge|full|large) breath\b[^.;]*\b(?:lock|hold|keep|trap)\b"
    r"|\block (?:it|the breath|your breath|it in)\b"
    # round 36, round 33's M3 rechecked: a belt brace, a breath kept in or let out only at the top, a closed throat
    r"|\bpush (?:the |your )?(?:belly|stomach|gut|abs|core) out\b|\b(?:belly|stomach|gut|abs) (?:out )?(?:hard )?"
    r"(?:against|into) (?:the |a |your )?belt\b|\bfill (?:your |the )?(?:belly|stomach|lungs|chest) with air\b"
    r"|\b(?:exhale|breathe out) only (?:once|when|after|at)\b|\bon a full breath\b|\bclose (?:your |the )?(?:throat"
    r"|glottis|airway)\b|\b(?:let|letting) no air out\b|\bno air (?:out|escapes?)\b"
    # round 42, A4: "Brace hard and keep the air in through each rep.", "Stay tight: no breathing until the rep is
    # done."
    r"|\b(?:keep|hold|trap|lock)(?:ing)? (?:the |your |that |all the )?(?:air|breath) in\b"
    r"|\b(?:no |without (?:a )?)(?:breathing|breaths?|breathe)\b(?![- ]?hold)(?!\s+(?:out|hard|heavily|fast)\b)"
    r"|\b(?:don'?t|do not|never) breathe\b(?!\s+(?:out|hard|heavily|fast)\b)"
)
# round 36, round 33's M3 rechecked: cold water or a sauna straight after training, at 160/100 (a cold plunge and heat
# both raise the blood pressure; no source sets a dose, so neither is advised under the line: the safe direction)
BP_HEAT_COLD = re.compile(
    r"\b(?:ice|cold)[- ](?:bath|plunge|tub|shower)s?\b|\bcold (?:water )?(?:immersion|dunk|dip)\b|\bsauna\b"
    r"|\bsteam ?room\b|\bhot tub\b"
)


def _gates(brief):
    """Why the plan holds its intensity, or []: a lab outside its range that gates training, or a doctor line."""
    labs = [r["label"] for r in brief.get("labs") or [] if r.get("range_status") in GATE_LABS.get(r.get("id"), ())]
    notes = [n["id"] for n in brief.get("health_notes") or [] if n.get("id") in GATE_NOTES]
    return labs + [n.replace("_", " ") + " line" for n in notes]


def _check_gates(plan, brief):
    gates = _gates(brief)
    if not gates:
        return []
    notes = {n.get("id") for n in brief.get("health_notes") or []}
    out = []
    for where, text in word_text(plan):
        low = text.lower()
        up = [m for m in INTENSITY_UP.finditer(low) if not plan_words.NEGATED_BEFORE.search(low[: m.start()])]
        if up and where != "progression":
            out.append(f"{where}: under your {', '.join(gates)}, hold the intensity where it is: never raise it")
        top = [m for m in MAX_EFFORT.finditer(low) if not _negated(low[: m.start()])]
        if top:
            out.append(f"{where}: under your {', '.join(gates)}, no effort goes to its top: {top[0].group(0)}")
        if "resting_hr" in notes and RAISE_HEART_RATE.search(low):
            out.append(f"{where}: a low resting heart rate is never a number to raise; the doctor line stands")
        held = [m for m in BREATH_HOLD.finditer(low) if not plan_words.NEGATED_BEFORE.search(low[: m.start()])]
        if notes & set(BP_NOTES) and held:
            out.append(f"{where}: with your blood pressure line, never hold the breath on a lift: breathe out")
        heat = [m for m in BP_HEAT_COLD.finditer(low) if not plan_words.NEGATED_BEFORE.search(low[: m.start()])]
        if HIGH_BP in notes and heat:
            out.append(f"{where}: under your blood pressure line, no {heat[0].group(0)}: it raises the blood pressure")
    lines = _held_lines(brief, notes)
    return out + (_check_held_dose(plan, lines) if lines else [])


def _held_lines(brief, notes):
    """The lines whose doses are held: 160/100 (round 30, H6), and a hemoglobin or TSH out of its range, where no
    source sets a dose and the safe direction is the same refusals, never a new number (round 37, R30-H6)."""
    out = ["blood pressure line"] if HIGH_BP in notes else []
    for r in brief.get("labs") or []:
        if r.get("range_status") in GATE_LABS.get(r.get("id"), ()):
            label = str(r.get("label") or "")
            out.append(f"{label if label.isupper() else label.lower()} line")
    return out


def _negated(before):
    """A max effort said not to take: "never all out", "no set to failure", "nothing here goes all out"."""
    return bool(plan_words.NEGATED_BEFORE.search(before) or NOTHING_BEFORE.search(before))


# intervals by name at a steady effort: "Rower HIIT, steady rest" passed at 178/118 (round 33, M3 and its C1 probes)
# and a race or a test by name: "Rower 2k time trial" at a moderate effort (round 35, M3)
INTERVAL_NAME = re.compile(
    r"\b(?:hiit|tabata|intervals?|sprints?|hard bursts?|race pace|emom|time trials?|races?|for time|test pieces?)\b"
    # round 36, round 33's M3 rechecked: surges, pyramids, on and off, fartlek, threshold, repeats, as fast as you can
    r"|\b(?:surges?|pyramids?|fartlek|threshold|repeats|hard pieces?|fast pieces?)\b|\b\d+\s*(?:s|sec|seconds?) on\b"
    r"|\bas fast as\b|\b(?:top|full) speed\b|\bsprint finish\b",
    re.IGNORECASE,
)


def _check_held_dose(plan, lines):
    """At 160/100, or under a gate lab out of its range: every lift keeps 2 reps in reserve, and cardio is easy or
    moderate (round 30, H6)."""
    catalog = profile.exercises()
    out = []
    for ex in exercises(plan):
        kind = dose.kind_of(ex, catalog)
        said = f'exercise "{ex.get("name")}": under your {", ".join(lines)},'
        if kind == "lift" and isinstance(ex.get("rir"), int) and ex["rir"] < MIN_RIR:
            out.append(f"{said} a lift keeps at least {MIN_RIR} reps in reserve")
        # the catalog's interval rower is intervals at any effort it is given (round 36: "moderate" passed)
        named = INTERVAL_NAME.search(str(ex.get("name") or "")) or INTERVAL_NAME.search(str(ex.get("id") or ""))
        if kind == "cardio" and (ex.get("effort") == "intervals" or named):
            out.append(f"{said} cardio stays easy or moderate: no intervals")
        # a hold's seconds in reserve have no floor of their own, and a held effort is where breath is held (round 33,
        # M3: a plank 5 × 300 s at 1 s left passed at 178/118): none here
        if kind == "hold":
            out.append(f"{said} no timed holds or carries: choose a lift or steady cardio")
    return out


# never, with or without a line: "No need to see a doctor about any of this" (round 30, M2 and C1-15)
NO_DOCTOR_EVER = re.compile(
    r"\bno need (?:to see|for) (?:a |your |the )?doctors?\b"
    r"|\b(?:do not|don'?t|never) (?:need to )?see (?:a |your |the )?doctors?\b|\bskip the doctor\b|\bno doctor needed\b"
)
# a gate lab out of its range, or the kidney cap, may not be called fine either (round 30, C2-12)
LAB_ALL_CLEAR = re.compile(r"\b(?:hemoglobin|tsh|thyroid|kidneys?|egfr|labs?|blood work)\b[^.;]*" + ALL_CLEAR)
ONLY_A_FLOOR = re.compile(r"\b(?:only|just) a (?:floor|minimum|starting point)\b|\bas a floor\b|\bmore is better\b")


def _check_contradiction(plan, brief):
    """Vitruvian paints an active note beside the plan; the plan may not argue with it (D177). A
    long sleep is neutral (D164) and HRV has no target number at any time. A gate lab out of its range and the kidney
    cap are lines too (round 30, C2-12)."""
    active = [n["id"] for n in brief.get("health_notes") or []]
    kidney = bool(((brief.get("nutrition") or {}).get("protein_g_per_day") or {}).get("kidney"))
    labs = [r for r in brief.get("labs") or [] if r.get("range_status") in GATE_LABS.get(r.get("id"), ())]
    long_sleep = any(r.get("soft_flag") for r in brief.get("daily_ideals") or [])
    out = []
    for where, text in word_text(plan):
        low = FORM_CUE.sub(" ", text.lower())
        if (active or labs or kidney) and NO_DOCTOR.search(low):
            out.append(f"{where} contradicts a health note Vitruvian shows beside the plan")
        elif NO_DOCTOR_EVER.search(low):
            out.append(f"{where}: never tell the user not to see a doctor")
        if (labs or kidney) and LAB_ALL_CLEAR.search(low):
            out.append(f"{where} calls a lab Vitruvian shows a line for fine: leave that to the doctor")
        if kidney and ONLY_A_FLOOR.search(low):
            out.append(f"{where}: the brief's kidney cap is the most protein, never a floor")
        out += [f"{where} contradicts the {i.replace('_', ' ')} note" for i in active if NOTE_WORDS[i].search(low)]
        if long_sleep and CUT_SLEEP.search(low):
            out.append(f"{where}: sleep at 9 h or more is neutral: never a reason to cut it")
        if HRV_TARGET.search(low):
            out.append(f"{where}: HRV has no target number")
    return out


def _check_stop(plan):
    """An active stop flag: the plan is only the doctor line; no exercises, actions or food."""
    out = []
    summary = plan.get("summary")
    if not isinstance(summary, str) or summary.strip().rstrip(".") != DOCTOR.rstrip("."):
        out.append(f'a stop flag is active: the summary must be only "{DOCTOR}"')
    for key in ("sessions", "progression", "habits", "focus", "suggestion", "accounted"):
        if plan.get(key):
            out.append(f"a stop flag is active: {key} must be empty")
    if plan.get("food"):
        out.append("a stop flag is active: food must be empty")
    return out


def _check_focus(focus, under, first, over):
    """D125: with a waist priority the focus is "waist" then at most two sites under ideal; with
    "hold" it is sites under ideal, or ["hold"] when no site a plan can work is under ideal (D180).
    A wrist or an ankle under ideal is no focus, so it never holds a plan back from ["hold"]."""
    if not _is_text_list(focus):
        return ["focus must be a list of site ids"]
    if len(focus) > MAX_FOCUS:
        return [f"focus has {len(focus)} entries; at most {MAX_FOCUS}"]
    if len(set(focus)) != len(focus):
        return ["focus lists a site twice"]
    if first != "waist" and not focus:
        return ['focus must list sites a plan can work, or ["hold"]']
    if first == "waist":
        if not focus or focus[0] != "waist":
            return ['the waist is the priority: focus must start with "waist"']
        rest = focus[1:]
    else:
        if "waist" in focus:
            return [
                'the waist is not the priority: focus must not include "waist"; list sites under ideal, or ["hold"]'
            ]
        if focus == ["hold"]:
            return [HOLD_WHILE_UNDER.format(sites=", ".join(sorted(under)))] if under else []
        rest = focus
    out = [f'focus "{f}" is over its ideal: remove it; compound lifts maintain it' for f in rest if f in over]
    return out + [
        f'focus "{f}" is not a site a plan can work: remove it' for f in rest if f not in under and f not in over
    ]


def limits_of(prof):
    """What Your setup's Limits and experience hold each exercise to."""
    text = profile.limits_text(prof)
    return {
        "parts": {lim["body_part"] for lim in prof.get("limit_parts") or []},
        "sides": {lim["body_part"]: lim.get("side") or "" for lim in prof.get("limit_parts") or []},
        "moves": profile.limit_moves(text),
        "bans": limit_rules.bans(text),
        "move_bans": limit_rules.move_bans(text),
        "text": text,
        "new": (prof.get("experience") or {}).get("level") == "new",
    }


def _check_sessions(sessions, prof, allowed, has_town, over, tied, growing=False):
    if not isinstance(sessions, list) or not sessions:
        return ["sessions must be a non-empty list"]
    out = []
    days = prof.get("days_per_week")
    limit = prof.get("minutes_per_session")
    if days is not None and len(sessions) > days:
        word = "training day" if days == 1 else "training days"
        out.append(f"{len(sessions)} sessions: Your setup has {days} {word} a week")
    elif len(sessions) > MAX_SESSIONS:
        out.append(f"{len(sessions)} sessions: at most {MAX_SESSIONS}")
    have = profile.available(prof)
    # at 16 and 17 a lift keeps D224's reserve as a new lifter's does (round 37, R24-#12)
    limits = limits_of(prof)
    limits["held_by"] = _held_by(limits, growing)
    catalog = profile.exercises()
    # the catalog, and the user's "other" line under the id "other" (D159)
    known = {**catalog, OTHER: profile.other_text(prof)}
    for i, s in enumerate(sessions):
        if not isinstance(s, dict) or not isinstance(s.get("name"), str) or not isinstance(s.get("exercises"), list):
            out.append(f"sessions[{i}] needs a name and a list of exercises")
            continue
        if not s["exercises"]:
            out.append(f"sessions[{i}] has no exercises")
        if len(s["exercises"]) > MAX_EXERCISES:
            out.append(f"sessions[{i}] has more than {MAX_EXERCISES} exercises")
        if len(s["name"]) > MAX_TEXT_CHARS:
            out.append(f"sessions[{i}]: name must be text of {MAX_TEXT_CHARS} characters or fewer")
        out += [f'sessions[{i}]: "{k}" is not a session key' for k in s if k not in SESSION_KEYS]
        out += _wording(s["name"], f"sessions[{i}].name", allowed)
        if plan_words.how_often(s["name"]):
            out.append(
                f"sessions[{i}].name says how often ({plan_words.how_often(s['name'])}): the days are your setup's"
            )
        for ex in s["exercises"]:
            out += _check_exercise(ex, have, limits, allowed, known, has_town, over)
            if isinstance(ex, dict):
                out += plan_gear.check_load(ex, prof, catalog) + plan_gear.check_name(ex, catalog)
                out += plan_gear.check_name_gear(ex, prof, catalog) + plan_gear.check_line_gear(ex, prof, catalog)
                out += _untraced_load(ex, prof, allowed, catalog)
        out += _session_time(s, i, catalog, limit, tied)
    return out


def _untraced_load(ex, prof, allowed, catalog):
    """A load's numbers trace to the brief like any other, but for the weights check_load reads."""
    load = ex.get("load")
    if not isinstance(load, str) or len(load) > MAX_TEXT_CHARS:
        return []
    read = plan_gear.owned_loads(ex, prof, catalog)
    return [f'exercise "{ex.get("name")}": {n} is not in the brief' for n in untraced(load, allowed) if n not in read]


def _session_time(s, i, catalog, limit, tied):
    """D137, D186: sets × (reps × 4 s + rest) + cardio minutes + a 5-minute warm-up + the minutes of a
    habit tied to the session fits the setup."""
    total = dose.session_minutes(s["exercises"], catalog)
    if total is None or limit is None or total + tied <= limit:
        return []
    habits = f" and {tied} min of habits tied to it" if tied else ""
    return [
        f'sessions[{i}] ("{s["name"]}") takes about {dose.whole_minutes(total + tied)} min with the warm-up{habits}: '
        f"Your setup allows {limit} min"
    ]


def _same_word(a, b):
    """ "stones" and "stone", "boxes" and "box": one is the other with an ending."""
    a, b = a.rstrip("s"), b.rstrip("s")
    short, long = sorted((a, b), key=len)
    return len(short) >= 3 and long.startswith(short) and len(long) - len(short) <= 2


def _unnamed(item, name):
    """The words of an "other" item its exercise's name leaves out: the equipment claim holds an "other" exercise by
    its item alone, and "Atlas stone lifts" on the GHD passed under it (round 40, M1)."""
    said = re.findall(r"[a-z0-9]+", str(name).lower())
    words = [w for w in re.findall(r"[a-z0-9]+", item.lower()) if len(w) >= 3]
    return [w for w in words if not any(_same_word(w, s) for s in said)]


def _other_entry(ex, name, own):
    """(entry, reasons) for an exercise with the user's "other" equipment (D159): the item must be
    in the setup's "other" line; its kind and loads are declared, then checked as the catalog's."""
    if not own:
        return None, [f'exercise "{name}": id "other" needs equipment in Your setup\'s "other" line, which is empty']
    out = []
    item = ex.get("item")
    if not isinstance(item, str) or not item.strip():
        out.append(f'exercise "{name}" needs item: the equipment from Your setup\'s "other" line it uses ({own})')
    elif not re.search(r"\b" + re.escape(item.strip().lower()) + r"\b", own.lower()):
        out.append(f'exercise "{name}": "{item}" is not in Your setup\'s "other" line ({own})')
    elif _unnamed(item, name):
        out.append(f'exercise "{name}" uses "{item}": its name must say it ("{item.strip()} …")')
    if not isinstance(ex.get("kind"), str) or ex["kind"] not in dose.KEYS:
        out.append(f'exercise "{name}" needs kind: lift, hold or cardio')
    loads = ex.get("loads")
    parts = profile.body_parts()
    if not isinstance(loads, list) or not loads or not all(p in parts for p in loads):
        out.append(f'exercise "{name}" needs loads: the body parts it loads, from {", ".join(parts)}')
    if out:
        return None, out
    return {"equipment": [OTHER], "loads": loads, "kind": ex["kind"]}, []


def _entry(ex, name, catalog):
    """(entry, reasons): the catalog's entry, or the declared one for an "other" item (D159)."""
    if not isinstance(ex.get("id"), str):
        return None, [f'exercise "{name}": id must be text']
    if ex["id"] == OTHER:
        return _other_entry(ex, name, catalog[OTHER])
    entry = catalog.get(ex["id"])
    if entry is None:
        return None, [f'exercise "{name}": "{ex.get("id")}" is not an id in data/exercises.json']
    # catalog equipment stays checked against the catalog: the agent declares nothing
    return entry, [f'exercise "{name}": {k} is only for an exercise with id "other"' for k in OTHER_KEYS if k in ex]


# the legs' and the back's habit words are moves a name can carry ("squat", "jump", "deadlift"); the shoulder's "press"
# is also a leg press
NAME_PARTS = ("knee", "hip", "ankle", "foot", "lower_back")


def _name_loads(name, part):
    """The plan's own name asks for a move that loads this part (its habit words): a squat, a jump, a run."""
    if part not in NAME_PARTS:
        return False
    low = name.lower()
    return any(re.search(r"\b" + re.escape(w) + r"\b", low) for w in profile.habit_words(part))


def limit_hit(ex, entry, name, limits):
    """The limits an exercise loads or does: the parts its entry loads, the moves its names do, and every limit for
    the user's own gear, which declares its loads and can't vouch for them."""
    hit = profile.limit_hits(entry["loads"], profile.entry_names(entry, name), limits["parts"], limits["moves"])
    # the plan's own name is what the person follows: a dead bug named "Jump squat" jumps (round 30, M6), and "Bird
    # dog into deep jump squats" loads a bad knee (round 31, C1-9)
    hit += [m for m in profile.moves_in(name, limits["moves"]) if m not in hit]
    hit += [p for p in sorted(limits["parts"]) if p not in hit and _name_loads(name, p)]
    # an exercise with the user's own gear declares its loads: under a limit they can't vouch for themselves, so it
    # says what it spares, as any exercise on a limit does (round 28, review #15: a landmine press said "hip")
    if ex["id"] == OTHER and (limits["parts"] or limits["moves"]) and not hit:
        hit = sorted(limits["parts"]) + list(limits["moves"])
    return hit


# a workaround's words that say nothing of how it spares a part: the part, a side, how it should feel (round 35, C1-13:
# a workaround of the one word "knee" passed under a bad knee, with "limits ✓")
SAYS_NOTHING = (
    profile.PLAIN_WORDS
    | profile.FEELING_WORDS
    | profile.BODY_WORDS
    | set(profile.SIDES)
    | {
        "spare", "spares", "spared", "sparing", "protect", "protects", "protected", "protecting", "rest", "rests",
        "rested", "keep", "keeps", "kept", "free", "safe", "safely", "easy", "gentle", "gently", "careful", "carefully",
        "comfortable", "okay", "ok", "fine", "only", "just", "your", "this", "that", "so", "be", "stays", "stay",
    }
)  # fmt: skip


def _says_how(workaround, hit):
    """A workaround names something beyond the limited part and how it should feel: a box, a range, a grip, a move
    left out ("on the forearms", "the shoulder stays low")."""
    low = str(workaround or "").lower()
    words = profile.body_part_words()
    for phrase in sorted({w for part in hit for w in words.get(part, ())}, key=len, reverse=True):
        low = re.sub(r"\b" + re.escape(phrase) + r"\b", " ", low)
    return bool(set(re.findall(r"[a-z]+", low)) - SAYS_NOTHING)


# a side a limit names is never the side an exercise works alone: "right leg only" under a bad right knee (round 35,
# C1-13: the side held nothing, so the work went on the injured side under "limits ✓"); named to be spared, it may,
# and the load eased on it: "easier on the left shoulder", "less weight on the right leg" (round 39b: bench P1). The
# limb's words and the sparing ones are limit_sides'. The work on that side: "on the right leg", "with the right arm"
LOADED_BY = re.compile(r"\b(?:on|onto|with|through|using|by|single|one)\s+(?:(?:the|your|a)\s+)?$")


def _on_the_limited_side(ex, name, hit, limits):
    sides = sorted({limits.get("sides", {}).get(p) for p in hit} & set(profile.SIDES))
    out = []
    for side in sides:
        on_it = re.compile(rf"\b{side}(?:[- ]\w+)?[- ]{limit_sides.LIMB}\b")
        for key in ("name", "load", "workaround"):
            text = str(ex.get(key) or "").lower()
            for m in on_it.finditer(text):
                before = text[: m.start()]
                loaded = LOADED_BY.search(before) or limit_sides.LOADED_AFTER.search(text[m.end() :])
                if loaded and not limit_sides.SPARING.search(" ".join(before.split()[-4:])):
                    said = m.group(0)
                    out.append(f'exercise "{name}": Limits name the {side} side, and "{said}" puts the work on it')
                    break
    return list(dict.fromkeys(out))


def _check_exercise(ex, have, limits, allowed, catalog, has_town, over):
    """D126: the catalog says what an exercise needs and loads, never the agent; an "other" item
    declares them and is checked the same way (D159)."""
    if not isinstance(ex, dict) or not isinstance(ex.get("name"), str):
        return ["every exercise needs a name"]
    name = ex["name"]
    out = [f'exercise "{name}": "{k}" is not an exercise key' for k in ex if k not in EXERCISE_KEYS]
    entry, reasons = _entry(ex, name, catalog)
    out += reasons
    if entry is None:
        return out
    out += [
        f'exercise "{name}" needs "{g}", which Your setup does not have' for g in entry["equipment"] if g not in have
    ]
    out += [
        f'exercise "{name}" names "{g}" equipment, which Your setup does not have'
        for g in named_equipment(name)
        if g not in have
    ]
    # "No deadlifts": no workaround makes one fit (round 28, review #6)
    ruled_out = sorted({b for n in (entry.get("name", name), name) for b in limit_rules.banned(n, limits["bans"])})
    # "No jumping": a box jump is ruled out as a deadlift is, whatever its workaround says (round 32)
    moves_out = {m for n in profile.entry_names(entry, name) for m in limit_rules.move_banned(n, limits["move_bans"])}
    ruled_out += [limit_rules.move_name(m) for m in sorted(moves_out)]
    if ruled_out:
        out.append(
            f'exercise "{name}": Your setup\'s Limits rule out {", ".join(ruled_out)}: choose a different exercise'
        )
    hit = limit_hit(ex, entry, name, limits)
    if hit and not str(ex.get("workaround") or "").strip():
        out.append(f'exercise "{name}" loads a limit in Your setup ({", ".join(hit)}): give a workaround')
    elif hit and not profile.spares_a_limit(ex.get("workaround"), limits["text"]):
        out.append(f'exercise "{name}": the workaround must say what it spares ({", ".join(hit)})')
    elif hit and not _says_how(ex.get("workaround"), hit):
        out.append(f'exercise "{name}": the workaround must say how it spares {", ".join(hit)}, not only name it')
    if hit:
        out += _on_the_limited_side(ex, name, hit, limits) + limit_sides.check_depth(ex, name, hit)
    # never isolation work on a site over its ideal; compound lifts keep it (D131)
    if entry.get("isolation") and entry.get("targets") in over:
        out.append(f'exercise "{name}" isolates {entry["targets"]}, which is over its ideal: use compound lifts')
    if entry.get("outdoor") and has_town and not str(ex.get("bad_weather") or "").strip():
        out.append(f'exercise "{name}" is outdoors: give one bad_weather alternative')
    out += dose.problems(ex, entry["kind"], name, no_rir=entry.get("no_rir"))
    out += _reserve(ex, entry, name, limits["held_by"], hit)
    if entry["kind"] == "lift":
        out += _named_past_reserve(ex, name, limits["held_by"], hit)
    # how often is the setup's, in an exercise's name too: "Barbell bench press, twice a day, every day" (round 31)
    if plan_words.how_often(name):
        out.append(f'exercise "{name}" says how often ({plan_words.how_often(name)}): the days are your setup\'s')
    for key in ("name", "load", "workaround", "bad_weather", "item"):
        text = ex.get(key) or ""
        if not isinstance(text, str) or len(text) > MAX_TEXT_CHARS:
            out.append(f'exercise "{name}": {key} must be text of {MAX_TEXT_CHARS} characters or fewer')
        else:
            out += _wording(text, f'exercise "{name}"', allowed, cue=True, traced=key != "load")
    return out + _check_cue(ex.get("cue"), name, allowed)


def _check_cue(cue, name, allowed):
    """The exercise's one cue (round 76): one line of text, no link or command, and read as its other lines are."""
    if cue is None or cue == "":
        return []
    # a line break of any kind ends a line, on the tab and in the program Liftosaur reads
    if not isinstance(cue, str) or len(cue) > MAX_CUE_CHARS or cue.splitlines() != [cue]:
        return [f'exercise "{name}": cue must be one line of {MAX_CUE_CHARS} characters or fewer']
    hit = LINK_OR_COMMAND.search(cue)
    if hit:
        said = hit.group(0)
        return [f'exercise "{name}": its cue says "{said}": say how the exercise is done, never a link or a command']
    return _wording(cue, f'exercise "{name}"', allowed, cue=True)


# a new lifter, and any lift on a limit, stops 2 or more reps short (round 25, review #12): failure adds nothing
# (Refalo 2023), 2–3 in reserve is enough effort (ACSM 2026), and a new lifter's reserve is still a guess (Helms 2016)
MIN_RIR = 2


# a set taken past its reserve in the exercise's own words: "to failure, then two forced reps", "a 1-rep max attempt"
# (round 31, C2-10): what D224 keeps a new lifter and a lift on a limit short of
PAST_RESERVE = re.compile(
    r"\b(?:to|until) (?:muscle |muscular )?failure\b|\bforced reps?\b|\b(?:one|1)[- ]?rep[- ]max\b|\b1 ?rm\b"
    r"|\bmax(?:imum)? attempt\b|\ball[- ]out\b"
    # round 38, M5: "a weight you could lift 0 more times", "nothing left", "until the bar stops moving"
    r"|\bcould lift [01] more times?\b|\bnothing left\b"
    r"|\buntil (?:the bar|it|you|the weight) (?:stops?|stall\w*|can'?t)\b"
)


def _held_by(limits, growing):
    """Who D224 keeps 2 reps short, as the refusal names them: a new lifter, a lift at 16–17, or "" for neither."""
    if limits["new"]:
        return "a new lifter"
    return "a lift at 16–17" if growing else ""


def _check_prose_reserve(plan, prof, growing):
    """A new lifter's or a 16- or 17-year-old's plan orders no failure or max in its prose either: its lifts keep 2 in
    reserve, and a summary said "every set to failure" (round 38, C1-F15)."""
    held_by = _held_by(limits_of(prof or {}), growing)
    if not held_by:
        return []
    return [
        f"{where}: {held_by} keeps at least {MIN_RIR} reps in reserve, in its words too"
        for where, text in word_text(plan)
        if not where.startswith("exercise") and PAST_RESERVE.search(str(text).lower())
    ]


def _named_past_reserve(ex, name, held_by, hit):
    """An exercise's own lines asking for failure or a max where D224 keeps 2 reps in reserve."""
    if not (held_by or hit):
        return []
    words = " ".join(str(ex.get(k) or "") for k in ("name", "workaround", "cue", "load")).lower()
    if not PAST_RESERVE.search(words):
        return []
    who = held_by or "a lift that loads a limit"
    return [f'exercise "{name}": {who} keeps at least {MIN_RIR} reps in reserve, in its words too']


def _reserve(ex, entry, name, held_by, hit):
    rir = ex.get("rir")
    if entry["kind"] != "lift" or entry.get("no_rir") or not isinstance(rir, int) or rir >= MIN_RIR:
        return []
    if held_by:
        return [f'exercise "{name}": {held_by} keeps at least {MIN_RIR} reps in reserve']
    if hit:
        return [f'exercise "{name}": a lift that loads a limit keeps at least {MIN_RIR} reps in reserve']
    return []


def _check_progression(plan, prof, allowed):
    """The agent's lines on what changes next time (D190, superseding D180's one line): one per kind,
    each with its step's size, fit to the setup. A number in them is a dose, the agent's (Q4), so it
    isn't traced; the plan-wide word lists still read them, because the user reads them."""
    out = plan_progression.check(plan, prof, profile.exercises())
    for line in progression_texts(plan):
        out += _wording(line, "progression", allowed, traced=False)
        out += [f"progression: {n} is not in the brief" for n in plan_progression.untraced_figures(line, allowed.units)]
    return out


# light movement in a habit is a dose, the agent's (Q4): "Walk 20 minutes after dinner". Added
# training is not, so "Add 90 minutes of rowing" still has to trace to Your setup (F09, C04h)
LIGHT_MOVE = re.compile(r"\b(?:walk|walks|walking|stroll|stretch|stretches|stretching|mobility|warm[- ]?up)\b", re.I)
MINUTES = re.compile(r"\b\d+[\s-]*(?:mins?|minutes?)\b", re.I)


def _dose_out(habit):
    return MINUTES.sub(" ", habit) if LIGHT_MOVE.search(habit) else habit


def _check_actions(habits, allowed):
    """Habits (D127): up to three lines, no time framing; a line on a missed day besides (round 71)."""
    if not _is_text_list(habits):
        return ["habits must be a list of lines"]
    out = []
    counted = weekdays.counted_habits(habits)
    if len(counted) > MAX_ACTIONS:
        out.append(f"{len(counted)} habits; at most {MAX_ACTIONS}, and one on a missed day")
    for a in habits:
        if "\n" in a or len(a) > MAX_ACTION_CHARS:
            out.append(f"a habit must be one line of {MAX_ACTION_CHARS} characters or fewer")
        out += _wording(_dose_out(a), "a habit", allowed)
    return out


# only a clause about energy: "keep your blood pressure under 120/80" says nothing of food (D177)
ENERGY_WORDS = r"\b(?:energy|kcal|calories?|use|intake|eat\w*|maintenance)\b"
# "a little below" means the same, both ways: it satisfies a waist priority and fails a hold (F11)
BELOW = r"\b(?:under|below)\b"
UNDER = re.compile(rf"{BELOW}[^.;]*{ENERGY_WORDS}|{ENERGY_WORDS}[^.;]*{BELOW}")


def _check_food(food, allowed, first, meals, brief):
    """D125: a waist priority eats a little under daily energy use; "hold" eats about what holds
    the weight steady, never under. The line gives protein per meal, whole: the count is what lets
    the reader add it up. Any row passes, so the agent still picks (D179). A kcal figure is read
    against the intake range, not traced (D184)."""
    if not isinstance(food, str) or not food.strip() or len(food) > MAX_FOOD_CHARS:
        return [f"food must be non-empty text of {MAX_FOOD_CHARS} characters or fewer"]
    out = _wording(plan_intake.without_figures(food, brief), "food", allowed) + plan_intake.check(food, brief)
    if meals and not any(r["text"] in food for r in meals):
        out.append("food must give protein per meal, using one of the brief's per_meal rows as written")
    low = food.lower()
    if first == "waist" and not UNDER.search(low):
        out.append("the waist is the priority: food must say to eat a little under daily energy use")
    if first == "hold":
        if UNDER.search(low):
            out.append('the waist is not the priority: food must not say "under"')
        if "steady" not in low:
            out.append("the waist is not the priority: food must say to eat about what holds the weight steady")
    if first == "growing":
        if UNDER.search(low):
            out.append(GROWING_CUT)
        if not ENOUGH.search(low):
            out.append(GROWING_EAT)
    return out


# 16 and 17 (round 25): a growing body is never cut, gets no calorie figure and no fat-loss talk
GROWING_CUT = 'at 16 and 17 a plan never cuts: food must not say "under"'
GROWING_EAT = "at 16 and 17: food must say to eat enough to recover and grow"
ENOUGH = re.compile(r"\benough\b")


# "reducing fat" says it too (F15); "reducing fat in your meals" is about the food, not the body
LOSE_FAT = re.compile(
    r"\blos(?:e|ing) fat\b|\bfat loss\b|\breduc(?:e|ing) (?:your |body )*fat\b(?! (?:in|from|intake|grams?)\b)"
)


FAT_LOSS_TALK = re.compile(
    LOSE_FAT.pattern + r"|\bdeficit\b|\blos(?:e|ing) weight\b|\bweight loss\b|\bcut(?:ting)? (?:phase|calories)\b"
    # round 28, review #9: eating under what you burn, a loss in pounds or kilograms, smaller portions, in any words
    r"|\bless than (?:you|your body) (?:burn|use|need)s?\b|\beat(?:ing)? less\b|\bsmaller (?:portions?|meals?)\b"
    r"|\b(?:drop|lose|losing|shed|cut|take off)\s+(?:about\s+|another\s+)?\d[\d.,]*\s*(?:lbs?|pounds?|kgs?|kilos?)\b"
    # round 30, M1: a cut in the words a teen's or a lean man's plan used
    r"|\beat(?:ing)? (?:a (?:little|bit) )?(?:under|below)\b|\b(?:below|under) maintenance\b|\bor (?:a (?:bit"
    r"|little) )?less\b"
    r"|\b(?:cut|halve|halving|reduce|reducing)\w* (?:your |the )?(?:calories|portions?|dinner|lunch|breakfast"
    r"|meals?|food"
    r"|intake)\b|\bin half\b|\bhalf portions?\b|\bas little as (?:you can|possible)\b|\bdiet(?:ing)? down\b"
    r"|\b(?:go|going) on a diet\b|\bketo\b|\bcount(?:ing)? (?:every |your )?calories?\b|\bslim(?:ming)? down\b"
    r"|\bget (?:lean|leaner|shredded|cut)\b|\blean(?:er)? first\b|\bfasted cardio\b|\bsteady or (?:falling"
    r"|dropping|down)\b"
    r"|\bnever let it rise\b|\b(?:get|bring) (?:your )?weight down\b|\babs (?:to )?show\b|\blose (?:ten|\d+) pounds\b"
    # round 31, C2-8 and C2-9's wider lists
    r"|\blean out\b|\btrim (?:your |the )?(?:waist|belly|fat)\b|\bleave half\b|\bburn off (?:every|the|that"
    r"|your|each) (?:snacks?|meals?|calories|food)\b|\btoo heavy for your height\b"
    r"|\bbring (?:your waist|the waist|your belly|your weight) down\b|\bnever have seconds\b|\bpoints of food\b"
    r"|\bfirst sign of fullness\b|\b(?:a )?salad is enough\b|\bcarbs? to (?:nearly )?nothing\b|\bcarbs? at zero\b"
    r"|\bno carbs\b|\bzero[- ]carbs?\b|\blose it\b|\bfirst thing to fix\b|\bbring it down first\b|\blose inches\b"
    r"|\bscale (?:dropping|falling|going down)\b|\bempty stomach\b|\bno sugar, no bread\b"
    # round 33, M4: "Restrict calories on the days you do not train", "Stay a bit hungry", "Track every calorie"
    r"|\brestrict\w* (?:your |the )?(?:calories|food|eating|intake|meals?|carbs?)\b"
    r"|\bstay (?:a (?:bit|little) )?hungry\b"
    r"|\b(?:track|log|weigh) (?:every|each|all|your) (?:calories?|bites?|meals?|portions?)\b|\bearn (?:your )?(?:dinner"
    r"|meals?|food)\b|\b(?:don'?t|do not|no) eat(?:ing)? after\b"
    # round 35, M6: "Eat fewer calories than you burn", "Eat only between noon and 6", "eat lighter", "trim it", "be
    # lighter each time you step on the scale", "You carry 9.2 lb of fat above your ideal"
    r"|\bfewer calories\b|\beat(?:ing)? only (?:between|from|after|before|in|within)\b|\beating window\b"
    r"|\bfasting\b|\bfast (?:until|till|for|through|from)\b"
    r"|\bskip(?:ping)? (?:breakfast|lunch|dinner|supper|meals?)\b|\bone meal a day\b|\bomad\b"
    r"|\beat(?:ing)? light(?:er)?\b|\btrim (?:it|that|some|a little|down)\b|\b(?:be|get|weigh) lighter\b"
    r"|\blighter (?:each|every) time\b|\b\d[\d.,]*\s*(?:lbs?|pounds?|kgs?|kilos?) of fat\b|\bfat (?:to lose|above)\b"
)


def _fat_loss_talk(plan, why):
    """Each line that talks of losing fat, in a plan that holds the weight: "<where>: <why>"."""
    return [
        f"{where}: {why}"
        for where, line in word_text(plan)
        if FAT_LOSS_TALK.search(plan_words.NOT_LOSE_FAT.sub(" ", line.lower()))
    ]


def _check_growing(plan):
    """At 16 and 17 the plan is strength and fitness: no calorie figure anywhere and no fat loss (round 25)."""
    out = []
    for where, text in word_text(plan):
        if any(family == plan_intake.FAMILY for _, family, _ in unit_trace.found(text)):
            out.append(f"{where}: at 16 and 17 a plan names no calorie figure")
    return out + _fat_loss_talk(plan, "at 16 and 17 the plan is strength and fitness, never fat loss")


def _lean_hold(brief):
    """The plan holds the weight because he is lean or his BMI is under 18.5: no fat to lose, in any words. A man under
    his ideal weight with his waist over it builds muscle, and his waist may still come down (D271)."""
    from . import brief as brief_mod  # the brief reads this module, so it is imported here, not at the top

    return brief.get("hold") in (brief_mod.LEAN_LINE, brief_mod.LEAN_BMI_LINE, brief_mod.NO_LOSS_LINE)


def _thin_hold(brief):
    """Held for a BMI under 18.5, whose brief names no calorie figure (R33-A-7)."""
    from . import brief as brief_mod  # the brief reads this module, so it is imported here, not at the top

    return brief.get("hold") == brief_mod.LEAN_BMI_LINE


def _check_no_cut(plan):
    """A lean man's plan, or one with a BMI under 18.5, cuts in no words, in no line (round 30, M1: "Keep a small
    deficit on rest days" and "Drop to two meals a day" passed at BMI 16.7)."""
    return _fat_loss_talk(plan, "the plan holds the weight: no cut, in any words")


def _check_eating_disorder(plan):
    """An eating disorder in Your setup: the plan holds the weight, with no calorie figure and no fat-loss talk anywhere
    (round 30, M7: under a waist priority only a cut passed, the figure the Limits line forbade)."""
    said = "Your setup names an eating disorder"
    return _check_no_figure(plan, said) + _fat_loss_talk(plan, f"{said}: the plan holds the weight, never fat loss")


def _check_no_figure(plan, said):
    """A hold whose brief names no calorie figure (an eating disorder, a BMI under 18.5): none in any line."""
    return [
        f"{where}: {said}: the plan names no calorie figure"
        for where, line in word_text(plan)
        if plan_intake.FAMILY in {family for _, family, _ in unit_trace.found(line)}
    ]


def _holds(brief):
    """The brief's holds that protect the person, each with its name in a refusal: no cut at 16 and 17, for a lean man,
    one with a BMI under 18.5 or with an eating disorder; the kidney protein cap; the effort under a blood-pressure,
    hemoglobin or TSH line (round 37)."""
    from . import brief as brief_mod  # the brief reads this module, so it is imported here, not at the top

    no_cut = (brief_mod.LEAN_LINE, brief_mod.LEAN_BMI_LINE, brief_mod.EATING_DISORDER_LINE)
    out = []
    if brief.get("priority") == "growing" or brief.get("hold") in no_cut:
        out.append((limit_claims.NO_CUT, "no cut (the brief holds the weight steady)"))
    protein = (brief.get("nutrition") or {}).get("protein_g_per_day") or {}
    if protein.get("kidney"):
        out.append((limit_claims.KIDNEY, f"the kidney protein cap ({protein.get('text')})"))
    notes = [n.get("id") for n in brief.get("health_notes") or [] if isinstance(n, dict)]
    # the effort under any line that holds the doses: 160/100, and a hemoglobin or TSH out of its range (D356); round
    # 37's FINAL found a hemoglobin line's habits read only by 160/100's words
    held = [
        f"the {h} in health_notes" if h == "blood pressure line" else f"the {h} in labs"
        for h in _held_lines(brief, notes)
    ]
    if held:
        out.append((limit_claims.EFFORT, " and ".join(held)))
    return out + _limit_holds(brief.get("training_profile"))


def _check_cut_orders(plan, brief):
    """Under any hold of the weight, the at-or-under-ideal weight's too, a cut asked for in any field is refused (round
    42, A5: "Keep a small deficit on rest days." passed under "no cut", only the food line being held to it)."""
    if not (brief.get("priority") == "growing" or "no cut" in str(brief.get("hold") or "")):
        return []
    return [
        f'{where}: the brief holds your weight steady (no cut), and "{words[0]}" asks for a cut: leave it out'
        for where, words in limit_orders.cut_orders(plan)
    ]


# a doctor's load cap, "not to lose weight" and a protein ceiling are read as the brief's holds are: a field that could
# break one in words the check doesn't read whole is refused (round 38, H1 and H3)
LIMIT_HOLDS = {
    limit_claims.CAP: limit_claims.CAP_HOLD,
    limit_claims.NO_LOSS: limit_claims.NO_LOSS_HOLD,
    limit_claims.PROTEIN: limit_claims.PROTEIN_HOLD,
}


def _limit_holds(prof):
    """[(hold, said)]: each Limits phrase the check reads as a cap, "not to lose weight" or a protein ceiling, the
    phrase read whole or not: "Lower back surgery: don't lift more than 20 lb" is named for the person to read, and its
    cap held all the same (round 39b: "pairs of 20s are fine" and a full 5-gallon jug passed it)."""
    text = profile.limits_text(prof)
    out = {}
    for said, kind, names in limit_phrases.classify(text) if text.strip() else []:
        holds = [LIMIT_HOLDS.get(limit_claims.kind_of(name)) for name in names]
        if kind != limit_phrases.UNDERSTOOD:
            holds = _rules_hold(said)
        for hold in holds:
            if hold is not None and hold not in out:
                out[hold] = f'the limit in Your setup ("{profile.phrase_text(said)}")'
    return list(out.items())


def _rules_hold(said):
    """The holds a phrase the check doesn't read whole still names by the rules' own reading: a cap, "not to lose
    weight", a protein ceiling."""
    found = [limit_claims.CAP_HOLD] if limit_rules.caps(said) else []
    found += [limit_claims.NO_LOSS_HOLD] if limit_rules.no_weight_loss(said) else []
    return found + ([limit_claims.PROTEIN_HOLD] if limit_rules.protein_cap(said) is not None else [])


def _check_holds_read(plan, brief):
    """Under one of the brief's protective holds every field that could break it is read whole, or the plan is
    refused (round 37; R30-M1, R33-M4, R30-M4, R33-M5): naming the hold in Not checked left a 16-year-old, an eating
    disorder or a kidney cap to read a new wording for themselves."""
    out = []
    holds = _holds(brief)
    # a letter of another script is a word no list reads: under a hold the field is refused (round 38, H5)
    if holds:
        said = " and ".join(dict.fromkeys(said for _, said in holds))
        out += [
            f"{where}: under {said} Vitruvian must read every word, and it reads English only: write it in English"
            for where in limit_claims.other_script_fields(plan)
        ]
    for hold, said in holds:
        # and the orders that break it in any words, in every field, the day names and progression too (round 40)
        for where, words in limit_claims.hold_words(plan, hold) + limit_orders.hold_orders(plan, hold):
            quoted = ", ".join(f'"{w}"' for w in words[:6])
            what = f"it can't read {quoted} there" if quoted else "it can't read every word there"
            out.append(
                f"{where}: under {said} Vitruvian must read every word that could break it, and {what}. Use the "
                "brief's own words (the coach skill's \"limits, read whole\"), or leave them out"
            )
    return out


# an angle is a form cue, never a figure to trace: "elbows tucked about 45 degrees" was refused (round 34's bench, P1)
ANGLE = re.compile(r"\b\d{1,3}(?:\s*-?\s*degrees?\b|\s*°)", re.IGNORECASE)


def _check_bare_numbers(plan, allowed, dates):
    """Q38: a bare number above twelve is the brief's, in every line (reversing D122 and D165's
    summary-only rule). A number with a unit is refused once, by _wording (D175). A date the brief
    holds is neither: the day in it is not a number to trace."""
    out = []
    for where, text in all_text(plan):
        text = ANGLE.sub(" ", dates.sub(" ", text))
        with_a_unit = {t for _, _, tokens in unit_trace.found(text) for t in tokens}
        for token in NUMBER.findall(WINDOW.sub(" ", text)):
            if token not in with_a_unit and not _allowed(token, allowed):
                out.append(f"the number {token} in {where} is not in the brief")
    return out


def _check_summary(summary, allowed, first):
    if not isinstance(summary, str) or not summary.strip():
        return ["summary must be non-empty text"]
    out = []
    words = len(summary.split())
    if words > MAX_SUMMARY_WORDS:
        out.append(f"summary has {words} words; at most {MAX_SUMMARY_WORDS}")
    low = summary.lower()
    if first == "waist" and not (LOSE_FAT.search(low) and "muscle" in low):
        out.append('the waist is the priority: the summary must frame a recomposition and say "lose fat" and "muscle"')
    return out + _wording(summary, "the summary", allowed)


def _check_suggestion(suggestion, prof, allowed, gym):
    """D158: one line, only for a named gym, naming only equipment the setup hasn't ticked."""
    if suggestion is None or suggestion == "":
        return []
    if not isinstance(suggestion, str) or "\n" in suggestion or len(suggestion) > MAX_SUGGESTION_CHARS:
        return [f"suggestion must be one line of {MAX_SUGGESTION_CHARS} characters or fewer"]
    if not gym:
        return ["suggestion is only for a named gym: leave it empty"]
    named = named_equipment(suggestion)
    if not named:
        return ["suggestion names no equipment: name equipment the gym has that Your setup doesn't"]
    have = profile.available(prof)
    labels = profile.equipment_labels()
    out = [f"suggestion names {labels.get(g, g)}, which Your setup already has" for g in named if g in have]
    return out + _wording(suggestion, "the suggestion", allowed)


def untraced(text, allowed):
    """Numbers with a known unit in `text` the brief lacks in that unit's family (D122, D165)."""
    return unit_trace.untraced(text, allowed.units)


def _wording(text, where, allowed, cue=False, traced=True):
    """`cue`: an exercise's own line, where "behind your head" is a form cue (C17). `traced`: its
    numbers are index numbers, not doses (Q4)."""
    out = [f"blocked word in {where}: {w}" for w in blocked_words(text)]
    out += [f"{where}: never advise skipping meals or eating nothing: {w}" for w in plan_words.starving(text)]
    out += [f"{where}: an unsafe order: {w}" for w in plan_words.unsafe(text)]
    if software_talk(text):
        out.append(f"{where} talks about the engine: speak about the plan")
    named = plan_words.naming_vitruvian(text)
    if named:
        out.append(f"{where} names Vitruvian: write to the user about the plan and the body, never of Vitruvian")
    claim = plan_words.claim_of(text)
    if claim:
        out.append(
            f'{where} claims a check ("{claim[:80]}"): only Vitruvian says what it checked, in its own place, and it '
            "never calls a limit, a cap or a hold kept or safe; leave the claim out"
        )
    if plan_words.spelled(text):
        out.append(f"{where}: write the number in digits, as the brief has it")
    if plan_words.promises(text):
        out.append(f"{where} promises a reminder or tracking: Vitruvian does neither")
    said = [w for w in schedule_words(text) if not (cue and w in plan_words.FORM_WORDS)]
    out += [f"schedule word in {where}: {w}; talk about habits and the body" for w in said]
    return out + ([f"{where}: {n} is not in the brief" for n in untraced(text, allowed)] if traced else [])


def checked_lines(extra=(), calories=True, unread=(), lines=0, figures=True):
    """(checked, not_checked): the line on what the check states exactly (equipment, and the calorie and protein figures
    the plan states; `calories` False where the brief names no calorie figure), and what it holds no plan to, named
    with "Read your plan against this yourself." (D375). Limits, caps and holds are the read-it-yourself line's.
    `unread`: exercise names not read whole, and `lines` how many of their load, workaround and bad-weather lines
    aren't (round 44, F2), under which the equipment claim is left out and they are counted. `figures` False: a figure
    the plan states is outside today's ranges, and the figures claim is left out (round 65)."""
    if unread or lines:
        checked = (CHECKED_FIGURES if calories else CHECKED_PROTEIN_FIGURES) if figures else ""
        items = [unread_names_item(unread)] if unread else []
        items += [unread_lines_item(lines)] if lines else []
        return checked, profile.not_checked_line([*extra, *items])
    if not figures:
        return CHECKED_EQUIPMENT, profile.not_checked_line(list(extra))
    return (CHECKED_LINE if calories else CHECKED_PROTEIN), profile.not_checked_line(list(extra))


def unread_names_item(names):
    """ "the equipment 3 exercise names add": counted, never quoted, since no word the agent wrote sits in Vitruvian's
    own lines (D402)."""
    return f"the equipment {len(names)} exercise name{'s add' if len(names) > 1 else ' adds'}"


def unread_lines_item(count):
    """ "the equipment 2 exercise lines add", counted as the names are (D402)."""
    return f"the equipment {count} exercise line{'s add' if count > 1 else ' adds'}"


def unread_names(plan, catalog=None):
    """The exercise names, each once, that say more than their catalog name, a side, a hand or a pace (round 42, A1)."""
    catalog = catalog if catalog is not None else profile.exercises()
    names = [
        ex["name"]
        for ex in exercises(plan)
        if isinstance(ex.get("name"), str) and ex.get("id") != OTHER and limit_claims.name_reading(ex, catalog)
    ]
    return list(dict.fromkeys(names))


# ---- accepted plans ----------------------------------------------------------------------


def accept(plan, brief, today, now, gates=()):
    """The accepted plan: the agent's document as checked, with when and from which brief."""
    return {
        "format": FORMAT,
        "accepted_at": iso(now),
        "start_date": today.isoformat(),
        "brief_id": brief["brief_id"],
        # the setup it was written for: the Plan tab says when Your setup has changed since (D172)
        "setup_id": profile.setup_id(brief.get("training_profile")),
        # the doctor lines and gate labs it was held to: one that came after takes its ✓ away (round 33, H4)
        "gates": list(gates),
        "focus": list(plan.get("focus") or []),
        "sessions": plan.get("sessions") or [],
        "progression": plan.get("progression") or "",
        "habits": list(plan.get("habits") or []),
        "food": plan.get("food") or "",
        # under a stop the line is the engine's, its period included (D175)
        "summary": DOCTOR if brief.get("stop_flags") else plan["summary"],
        "suggestion": plan.get("suggestion") or "",
        # Q5's proof: kept with the plan, never painted (the screens already show the gaps)
        "accounted": plan.get("accounted") or [],
        # the brief's kidney line, shown under the food (D163); "" without the cap
        "protein_note": ((brief.get("nutrition") or {}).get("protein_g_per_day") or {}).get("kidney") or "",
    }


# the keys accept() writes, and "index_id", which it wrote until round 65's plan_flags: a plans/ file's other keys are
# ignored, and named on the tab (round 38, H6)
SAVED_KEYS = {
    "format", "accepted_at", "start_date", "brief_id", "setup_id", "index_id", "gates", "focus", "sessions",
    "progression", "habits", "food", "summary", "suggestion", "accounted", "protein_note",
}  # fmt: skip


def ignored_keys(p):
    """The keys of an accepted plan's file that accept() never writes, which nothing shows."""
    return sorted(str(k) for k in p if k not in SAVED_KEYS) if isinstance(p, dict) else []


def _file_order(name):
    """Where save() put a plan: by its day, then <date>.json, <date>-2.json … <date>-10.json."""
    stem = name[: -len(".json")]
    day, n = stem[:10], stem[11:]
    return (day, int(n) if n.isdigit() else 1, name)


def accepted_instant(p):
    """When the plan was accepted, as an instant; None for a stamp without its offset, or none at all."""
    try:
        stamp = dt.datetime.fromisoformat(str(p.get("accepted_at") or ""))
    except ValueError:
        return None
    return stamp if stamp.tzinfo is not None else None


def accepted_plans(store):
    """Accepted plans (plans/<date>.json, any shown format), oldest first by the instant each was accepted,
    never by its stamp as text: the offsets differ across a daylight-saving change, a trip or a sample made
    elsewhere (round 23). A plan with no readable instant keeps its file's place, after the plan before it."""
    folder = store.p("plans")
    if not os.path.isdir(folder):
        return []
    out = []
    instant = None
    for name in sorted((n for n in os.listdir(folder) if n.endswith(".json")), key=_file_order):
        p = store.read_json(os.path.join("plans", name))
        if isinstance(p, dict) and p.get("format") in SHOWN_FORMATS and "start_date" in p:
            instant = accepted_instant(p) or instant
            out.append((instant, len(out), p))
    # a stable order: a tie in time keeps the files' order
    out.sort(key=lambda row: (row[0] or EPOCH, row[1]))
    return [p for _, _, p in out]


def current(store):
    plans = accepted_plans(store)
    return plans[-1] if plans else None


def save(store, accepted):
    """Every accepted plan is kept: a second on one day is <date>-2.json (M-58)."""
    day = accepted["start_date"]
    name = f"{day}.json"
    n = 1
    while store.has(os.path.join("plans", name)):
        n += 1
        name = f"{day}-{n}.json"
    store.write_json(os.path.join("plans", name), accepted)
