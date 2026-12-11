"""The line a plan shows wherever the person has limits, a doctor's cap or a hold (D375). Free text can't prove a plan
keeps a limit, so Vitruvian claims none: it refuses every plan it reads breaking one, and names each, in the person's
own words, for the person to read the plan against."""

import re

from . import brief, details, dictionary, limit_claims, note_words, notes, profile, views_add

# the person's own words first, each sentence as written (D375)
LEAD = "You wrote: {}. Vitruvian refused any plan it read going against these; check that nothing in this one does."
# the brief's own holds, each in one plain sentence: what the plan holds back and why, then what to check (round 63)
CHECK_EATING = "Check that nothing in it asks you to eat less to lose weight."
CHECK_CALORIES = "Check that nothing in it asks you to eat less or to count calories."
CHECK_HARDER = "Check that nothing in it asks you to train harder."
GROWING = (
    "Because you are 16 or 17, this plan has no cut and no calorie figure, and keeps 2 or more reps in reserve on "
    "every lift. Check that nothing in it asks you to eat less, to count calories, to lift to failure or to add load "
    "quickly."
)
LEAN = f"Because your waist is at or under its ideal, this plan has no cut. {CHECK_EATING}"
THIN = f"Because your BMI is under 18.5, this plan has no cut and no calorie figure. {CHECK_CALORIES}"
EATING_DISORDER = f"Because you named an eating disorder, this plan has no cut and no calorie figure. {CHECK_CALORIES}"
KIDNEY = (
    "Because of your kidney result, this plan keeps protein to your cap, {}. Check that nothing in it asks you to eat "
    "more protein than that."
)
BP = (
    "Because a blood pressure reading was 160/100 or more, this plan keeps its effort and the lifts' loads where they "
    "are. Check that nothing in it asks you to train harder, lift heavier or hold your breath."
)
LAB = (
    "Because of your {} result, this plan keeps its effort and the lifts' loads where they are. Check that nothing in "
    "it asks you to train harder or lift heavier."
)
# the at-or-under-ideal weight's own hold, and every doctor line that holds the effort (round 42, A4 and A5: under the
# 130/80 average and the weight loss line, with Limits empty, the line named nothing)
UNDER_WEIGHT = f"Because your weight is at or under its ideal, this plan has no cut. {CHECK_EATING}"
NOTE_HOLDS = {
    "blood_pressure": (
        "Because your blood pressure averages 130/80 or more, this plan keeps its effort where it is and never has you "
        "hold your breath on a lift. Check that nothing in it asks you to train harder or hold your breath."
    ),
    "weight_loss": (
        f"Because your weight is down more than 5% in 6 months, this plan keeps its effort where it is. {CHECK_HARDER}"
    ),
    "kidney": f"Because of your kidney result, this plan keeps its effort where it is. {CHECK_HARDER}",
    "resting_hr": f"Because of your resting heart rate, this plan keeps its effort where it is. {CHECK_HARDER}",
}
# a Limits line and the experience note's limits, each sentence as the person wrote it
# a sentence ends at a stop, never inside a figure: "Renal diet: 0.6 g/kg protein" read "0; 6 g/kg" (round 40, C1-11)
SENTENCE = re.compile(r"(?<!\d)\.|\.(?!\d)|[;\n]+")
# what Vitruvian's word lists read: a letter of any other script is a word it can't read (round 38, H5)
OTHER_SCRIPT = "Because Vitruvian reads only English, it read nothing in {}. Check that part yourself."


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


def line(words, holds=(), unread=()):
    """The line, or "" with nothing held: the person's words, then each hold's sentences. `unread`: the fields written
    in another script."""
    if not words and not holds:
        return ""
    said = ([LEAD.format("; ".join(words))] if words else []) + list(holds)
    if unread:
        said.append(OTHER_SCRIPT.format(limit_claims.in_places(list(unread))))
    return " ".join(said)


def for_plan(v, saved, plan):
    """The line under a plan shown on the tab, its PDF and plan-check's answer (a stop shows no plan)."""
    return line(person_words(saved), hold_names(v, saved), limit_claims.other_script_fields(plan))
