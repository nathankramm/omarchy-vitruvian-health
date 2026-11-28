"""The line a plan shows wherever the person has limits, a doctor's cap or a hold (D375). Free text can't prove a plan
keeps a limit, so Vitruvian claims none: it refuses every plan it reads breaking one, and names each, in the person's
own words, for the person to read the plan against."""

import re

from . import brief, details, dictionary, limit_claims, note_words, notes, profile, views_add

LEAD = "Vitruvian refused what it could read against these. Read your plan against them yourself: "
# the brief's own holds, said as what the plan is held to
GROWING = "at 16 and 17, no cut, and each lift's load, step, volume and rest"
LEAN = "no cut while your waist is at or under its ideal"
THIN = "no cut and no calorie figure at a BMI under 18.5"
EATING_DISORDER = "no cut and no calorie figure with an eating disorder"
KIDNEY = "your kidney protein cap ({})"
BP = "your blood pressure line: the effort and the lifts' loads"
LAB = "your {} line: the effort and the lifts' loads"
# the at-or-under-ideal weight's own hold, and every doctor line that holds the effort (round 42, A4 and A5: under the
# 130/80 average and the weight loss line, with Limits empty, the line named nothing)
UNDER_WEIGHT = "no cut while your weight is at or under its ideal"
NOTE_HOLDS = {
    "blood_pressure": "your blood pressure line: the effort, and no breath held on a lift",
    "weight_loss": "your weight loss line: the effort",
    "kidney": "your kidney line: the effort",
    "resting_hr": "your resting heart rate line: the effort",
}
# a Limits line and the experience note's limits, each sentence as the person wrote it
# a sentence ends at a stop, never inside a figure: "Renal diet: 0.6 g/kg protein" read "0; 6 g/kg" (round 40, C1-11)
SENTENCE = re.compile(r"(?<!\d)\.|\.(?!\d)|[;\n]+")
# what Vitruvian's word lists read: a letter of any other script is a word it can't read (round 38, H5)
OTHER_SCRIPT = "Vitruvian reads English only, so it read nothing in {}."


def person_words(prof):
    """Each sentence of Limits and of the experience note's limits, as written (D375: never shortened), then each
    other sentence of the note that names a body part or a word Vitruvian doesn't read (round 44, F1)."""
    said = [s.strip(" -–:") for s in SENTENCE.split(profile.limits_text(prof))]
    said += [s.strip(" -–:") for s in note_words.named(prof)]
    return list(dict.fromkeys(s for s in said if s))


def hold_names(v, saved):
    """The brief's holds on this record, each as the line names it, in a fixed order."""
    out = []
    hold = brief.hold(v)
    if details.growing(v.store, v.today):
        out.append(GROWING)
    elif profile.eating_disorder(saved):
        out.append(EATING_DISORDER)
    elif hold == brief.LEAN_BMI_LINE:
        out.append(THIN)
    elif hold == brief.LEAN_LINE:
        out.append(LEAN)
    elif hold == brief.UNDER_WEIGHT_LINE:
        out.append(UNDER_WEIGHT)
    if brief.kidney_limited(v.record):
        out.append(KIDNEY.format(brief.protein(v)["text"]))
    high = notes.bp_high_note(v.record, v.today, v.sys)
    if high:
        out.append(BP)
    for line in views_add.gate_lab_lines(v):
        label = dictionary.get(line["id"])["label"]
        out.append(LAB.format(label if label.isupper() else label.lower()))
    return out + _note_holds(v, high)


def _note_holds(v, high):
    """Each doctor line that holds the effort, in Health's order; the 130/80 average not under 160/100's own."""
    said = [line["id"] for line in views_add.health_lines(v)]
    return [NOTE_HOLDS[i] for i in said if i in NOTE_HOLDS and not (i == "blood_pressure" and high)]


def held(v, saved):
    """Everything the line names: the person's words, then the brief's holds; [] with none."""
    return person_words(saved) + hold_names(v, saved)


def line(items, unread=()):
    """The line, or "" with nothing held. `unread`: the fields written in another script."""
    if not items:
        return ""
    out = LEAD + "; ".join(items) + "."
    if unread:
        out += " " + OTHER_SCRIPT.format(limit_claims.in_places(list(unread)))
    return out


def for_plan(v, saved, plan):
    """The line under a plan shown on the tab, its PDF and plan-check's answer (a stop shows no plan)."""
    return line(held(v, saved), limit_claims.other_script_fields(plan))
