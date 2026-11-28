"""What a plan says against what the index holds (D179). Each rule proves a fact about the plan from
the brief, and none chooses an exercise, a food, a load or a target."""

import re

from .plan_text import all_text

# what a sentence may call each row: a label alone misses "biceps" for "Flexed biceps"
SITE_WORDS = {
    "waist": r"waist",
    "neck": r"neck",
    "shoulders": r"shoulders?",
    "chest": r"chest",
    "hips": r"hips?",
    "biceps_flexed": r"biceps?",
    "forearm_flexed": r"forearms?",
    "wrist": r"wrists?",
    "thigh_upper": r"(?:upper |lower )?thighs?",
    "thigh_above_knee": r"(?:upper |lower )?thighs?",
    "calf": r"calf|calves",
    "ankle": r"ankles?",
    "arm_span": r"arm span",
}
DAILY_WORDS = {
    "steps": r"steps?",
    "sleep_total": r"sleep",
    "resting_hr": r"resting heart rate|heart rate",
    "bp": r"blood pressure|systolic|diastolic",
    "bp_systolic": r"blood pressure|systolic",
    "bp_diastolic": r"blood pressure|diastolic",
    # HRV's two kinds never mix (round 26): "HRV (RMSSD)" is never SDNN's, nor the other way
    "hrv_sdnn": r"hrv(?!\s*\(?\s*rmssd)|sdnn",
    "hrv_rmssd": r"hrv(?!\s*\(?\s*sdnn)|rmssd",
}
FITNESS_WORDS = {
    "vo2max": r"vo.{0,2} ?max",
    "pushups": r"push-?ups?",
    "one_leg_stand": r"one-?leg stand|balance",
    "sit_to_stand": r"sit-?to-?stand",
}
MEASURE_WORDS = {"weight": r"weight|weigh|scale", "body_fat_pct": r"body fat", "lean_mass": r"lean mass"}


MAX_ACCOUNTED_ROWS = 8
MAX_ACCOUNTED_IDS = 10
MAX_ACCOUNTED_CHARS = 80
# a line is a reason, not a stamp: "Later." and "x" prove nothing (5-review item 5)
MIN_ACCOUNTED_WORDS = 3


LAB_WORDS = {
    "ldl_c": r"ldl(?:-c)?",
    "hdl_c": r"hdl(?:-c)?",
    "non_hdl_c": r"non-?hdl(?:-c)?",
    "lpa_mass": r"lp\(a\)",
    "lpa_molar": r"lp\(a\)",
    "hs_crp": r"hs-?crp|crp",
    "glucose_fasting": r"(?:fasting )?glucose",
    "hba1c": r"hba1c|a1c",
    "testosterone_total": r"testosterone",
    "vitamin_d_25oh": r"vitamin d",
}


def lab_words(row):
    return LAB_WORDS.get(row["id"]) or re.escape(row["label"].lower())


def check_waist_numbers(summary, brief):
    """Waist first in fact: the summary states the waist and its ideal, as the brief has them (C4)."""
    waist = next((s for s in brief.get("sites") or [] if s["id"] == "waist"), None)
    if not isinstance(summary, str) or not waist or not waist.get("you"):
        return []
    wanted = (("the waist", waist["you"]), ("its ideal", waist["ideal"]))
    return [
        f'the waist is the priority: the summary must state {name} "{text}"'
        for name, text in wanted
        if text not in summary
    ]


def _accounted_row(row, known, wording):
    """(ids, reasons) for one row of `accounted`; what its line says is the agent's."""
    if not isinstance(row, dict) or not isinstance(row.get("line"), str) or not isinstance(row.get("ids"), list):
        return [], ['each accounted row needs "ids", a list, and "line", a sentence']
    ids = [i for i in row["ids"] if isinstance(i, str)]
    line = row["line"]
    out = [f'accounted: "{i}" is not in the brief\'s to_account' for i in ids if i not in known]
    if len(ids) != len(row["ids"]) or not ids or len(ids) > MAX_ACCOUNTED_IDS:
        out.append(f"an accounted row needs 1 to {MAX_ACCOUNTED_IDS} ids")
    if "\n" in line or len(line) > MAX_ACCOUNTED_CHARS or len(line.split()) < MIN_ACCOUNTED_WORDS:
        out.append(
            f"an accounted line is one line of {MIN_ACCOUNTED_WORDS} words or more and "
            f"{MAX_ACCOUNTED_CHARS} characters or fewer"
        )
    return ids, out + wording(line, "an accounted line")


def check_accounted(plan, brief, wording):
    """Every unmet ideal, gap, trend and flagged lab is in `focus`, in a row, or stated in the plan
    (Q5). This proves nothing was dropped, never that a line is honest: the judge reads those."""
    wanted = brief.get("to_account") or []
    rows = plan.get("accounted", [])
    if not isinstance(rows, list) or len(rows) > MAX_ACCOUNTED_ROWS:
        return [f"accounted must be a list of at most {MAX_ACCOUNTED_ROWS} rows"]
    focus = plan.get("focus")
    seen = {f for f in focus if isinstance(f, str)} if isinstance(focus, list) else set()
    said = " ".join(text for _, text in all_text(plan))
    seen |= {u["id"] for u in wanted if u["value"] and u["value"] in said}
    known = {u["id"] for u in wanted}
    out = []
    for row in rows:
        ids, reasons = _accounted_row(row, known, wording)
        seen |= set(ids)
        out += reasons
    missing = [u["id"] for u in wanted if u["id"] not in seen]
    if missing:
        out.append(f"not accounted for: {', '.join(missing)}: put each in focus or in accounted, with one line")
    return out
