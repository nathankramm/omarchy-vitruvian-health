"""The body state every view and the report start from: ideal, weight, fat, gaps, phase."""

from . import bodyfat, gaps, ideal, phase, trends


def state(record, today):
    height = record.current("height")
    out = {
        "height_cm": None,
        "ideal": None,
        # the ideal's weight, or this body at 13.5% when its lean mass is above the ideal's (D184)
        "weight_ideal_kg": None,
        "weight": None,
        "body_fat": None,
        "gaps": None,
        "phase": None,
        "tape": [],
    }
    if height is None:
        return out
    idl = ideal.ideal(height["value"])
    weight = trends.weight_shown(record, today)
    bf = bodyfat.body_fat(record, today)
    tape = gaps.tape(idl, record)
    out.update(height_cm=height["value"], ideal=idl, weight_ideal_kg=idl["weight_kg"], weight=weight, tape=tape)
    out["body_fat"] = bf
    if weight is not None and bf is not None:
        g = gaps.body(idl, weight["kg"], bf["pct"])
        out["gaps"] = g
        out["weight_ideal_kg"] = g["weight_ideal_kg"]
        out["phase"] = phase.phase(bf["pct"], g["lean_kg"], idl["lean_kg"])
    return out
