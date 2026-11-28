"""Fat to lose, lean to gain, and each tape site against its ideal (§6.3)."""

from . import dictionary


def body(ideal, weight_kg, bf_pct):
    fat = weight_kg * bf_pct / 100.0
    lean = weight_kg - fat
    bf = ideal["body_fat_pct"]
    # muscle above the ideal stays, so the target is 13.5% of this body, never of a smaller one (D184)
    target_lean = max(lean, ideal["lean_kg"])
    ideal_fat = target_lean * bf / (100.0 - bf)
    return {
        "fat_kg": fat,
        "lean_kg": lean,
        "fat_to_lose_kg": fat - ideal_fat,
        "lean_to_gain_kg": ideal["lean_kg"] - lean,
        "weight_ideal_kg": max(ideal["weight_kg"], lean / (1 - bf / 100.0)),
    }


def tape(ideal, record):
    """Measured sites, over-ideal first (largest you ÷ ideal first)."""
    rows = []
    for sid in dictionary.TAPE_SITES:
        entry = record.current(sid)
        if entry is None:
            continue
        you = entry["value"]
        target = ideal["sites"][sid]
        gap = you - target
        allow_cm = dictionary.get(sid)["ansur_allowable_mm"] / 10.0
        rows.append(
            {
                "id": sid,
                "you_cm": you,
                "ideal_cm": target,
                "gap_cm": gap,
                "pct": you / target * 100.0,
                "at_ideal": abs(gap) < allow_cm,
                "date": str(entry["date"])[:10],
            }
        )
    rows.sort(key=lambda r: (-r["pct"], r["id"]))
    return rows


def focus_ids(tape_rows):
    """The sites a plan may focus on: measured and under ideal, a negative gap outside the
    allowable error (§6.11 check 4, D90). Over-ideal sites shrink with the fat; focus builds."""
    return [r["id"] for r in tape_rows if not r["at_ideal"] and r["gap_cm"] < 0]
