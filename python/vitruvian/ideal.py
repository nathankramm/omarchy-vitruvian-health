"""The perfect body for a height: one shape per sex, defined at a reference height and scaled
exactly (§6.1). Only "male" is filled in; a women's version adds an anchor here and a value per
sex in the dictionary, with no change to the code (D88)."""

from . import dictionary

MALE = "male"
ANCHORS = {
    MALE: {
        "ref_height_m": 1.80,
        "body_fat_pct": 13.5,
        "ffmi_at_ref": 22.0,
    },
}
FFMI_FACT_LINE = 25.0


def anchor(sex=MALE):
    return ANCHORS[sex]


def scale(height_cm, sex=MALE):
    return (height_cm / 100.0) / anchor(sex)["ref_height_m"]


def ideal(height_cm, sex=MALE):
    a = anchor(sex)
    s = scale(height_cm, sex)
    lean_at_ref = a["ffmi_at_ref"] * a["ref_height_m"] ** 2
    lean = lean_at_ref * s**3
    weight = lean / (1 - a["body_fat_pct"] / 100.0)
    height_m = height_cm / 100.0
    sites = {sid: dictionary.ideal_ratio(sid, sex) * height_cm for sid in dictionary.TAPE_SITES}
    fitness = {m: dictionary.ideal_value(m, sex) for m in dictionary.ids_in("fitness")}
    return {
        "sex": sex,
        "height_cm": height_cm,
        "scale": s,
        "lean_kg": lean,
        "weight_kg": weight,
        "fat_kg": weight - lean,
        "body_fat_pct": a["body_fat_pct"],
        "ffmi": a["ffmi_at_ref"] * s,
        "bmi": weight / height_m**2,
        "sites": sites,
        "fitness": fitness,
    }


def ffmi_above_line(height_cm, sex=MALE):
    """From about 6'9" the ideal's FFMI passes 25; said once, as fact (§6.1)."""
    return anchor(sex)["ffmi_at_ref"] * scale(height_cm, sex) > FFMI_FACT_LINE
