"""§13.1 index fixtures: synthetic records, built in code (no real health data, ever)."""

import datetime as dt

from helpers import entry

TODAY = dt.date(2026, 10, 30)
H74 = 74 * 2.54  # 6'2"
LB = 0.45359237
INCH = 2.54


def d(days_ago):
    return (TODAY - dt.timedelta(days=days_ago)).isoformat()


def weights(kg_by_days_ago, source="quick"):
    return [entry("weight", kg, d(n), source) for n, kg in kg_by_days_ago.items()]


def full_tape(height_cm, share, days_ago=3):
    """Every tape site at `share` × its ideal."""
    from oracle_vitruvian import RATIO

    return [entry(site, round(r * height_cm * share, 2), d(days_ago)) for site, r in RATIO.items()]


def empty():
    return []


def height_only():
    return [entry("height", H74, d(5), "onboarding")]


def one_checkin():
    return height_only() + [
        entry("weight", 97.3, d(1)),
        entry("waist", 101.0, d(1)),
        entry("chest", 106.0, d(1)),
        entry("calf", 39.0, d(1)),
    ]


def mockup():
    """6'2", 214.6 lb, 19.0 % measured → 12.8 lb to lose, 5.1 lb lean to gain (§6.3)."""
    return height_only() + [
        entry("weight", 214.6 * LB, d(0)),
        entry("body_fat_pct", 19.0, d(10), "document"),
        entry("waist", 36.0 * INCH, d(2)),
    ]


def build():
    """Lean and under-muscled: 12 % fat from a DEXA scan, well under the ideal lean."""
    scan = entry("body_fat_pct", 12.0, d(3), "document", doc={"sha256": "0" * 64, "name": "dexa-scan.pdf"})
    return height_only() + weights({0: 82.0, 1: 82.2, 2: 81.9}) + [scan]


def at_ideal():
    from oracle_vitruvian import ideal

    i = ideal(H74)
    return (
        height_only()
        + weights({0: i["weight_kg"], 2: i["weight_kg"], 4: i["weight_kg"]})
        + [entry("body_fat_pct", 13.5, d(1), "document")]
        + full_tape(H74, 1.0)
    )


def dexa(days_ago):
    """DEXA body fat `days_ago` old next to a tape and weights; fresh = measured.
    The weight 7 days ago sits just outside the 7-day window."""
    return (
        height_only()
        + weights({0: 95.0, 1: 95.4, 3: 95.2, 6: 95.8, 7: 99.0})
        + [entry("body_fat_pct", 21.0, d(days_ago), "document"), entry("waist", 99.0, d(2))]
    )


def d5_same_day():
    """Same-day check-in weight beats an Apple Health weight recorded later that day."""
    return height_only() + [
        entry("weight", 96.0, d(0) + "T06:30:00-05:00", "apple_health", key="weight|a"),
        entry("weight", 95.0, d(0), "checkin"),
        entry("weight", 97.0, d(0) + "T21:00:00-05:00", "apple_health", key="weight|b"),
        entry("waist", 100.0, d(0)),
    ]


def superseded_and_voided():
    first = entry("waist", 120.0, d(3))
    fix = entry("waist", 100.0, d(3), supersedes=first["id"])
    wrong = entry("weight", 150.0, d(1))
    void = entry("weight", 150.0, d(1), supersedes=wrong["id"], void=True)
    return height_only() + [first, fix, wrong, void, entry("weight", 96.0, d(2))]


def tall():
    """6'10": the ideal's FFMI is above 25."""
    return [entry("height", 82 * 2.54, d(1), "onboarding")]


def latest_only():
    """Two weights in the last week: the latest is shown, not a mean."""
    return height_only() + weights({1: 99.0, 5: 98.0, 20: 100.0}) + [entry("waist", 100.0, d(1))]


def measured(bf, kg):
    """A measured body fat with three weights this week: the phase lines are tested here."""
    return height_only() + weights({0: kg, 1: kg, 2: kg}) + [entry("body_fat_pct", bf, d(2), "document")]


def lean_short(share):
    """13.5 % body fat with lean mass `share` of the ideal lean (6'2")."""
    from oracle_vitruvian import ideal

    kg = share * ideal(H74)["lean_kg"] / 0.865
    return measured(13.5, kg)


def document_vs_import():
    """Same day: a document's weight beats an Apple Health weight recorded later."""
    return height_only() + [
        entry("weight", 93.0, d(0) + "T20:00:00-05:00", "apple_health", key="weight|c"),
        entry("weight", 92.0, d(0), "document"),
        entry("waist", 98.0, d(0)),
    ]


def near_ideal_tape():
    """Waist 1.5 cm over (allowable 1.2: a gap) and wrist 0.25 cm over (allowable 0.3: at ideal)."""
    from oracle_vitruvian import RATIO

    tape = full_tape(H74, 1.0)
    for e in tape:
        if e["metric"] == "waist":
            e["value"] = round(RATIO["waist"] * H74 + 1.5, 4)
        if e["metric"] == "wrist":
            e["value"] = round(RATIO["wrist"] * H74 + 0.25, 4)
    return height_only() + tape


ALL = {
    "empty": empty,
    "height_only": height_only,
    "one_checkin": one_checkin,
    "mockup": mockup,
    "build": build,
    "at_ideal": at_ideal,
    "dexa_20": lambda: dexa(20),
    "dexa_40": lambda: dexa(40),
    "d5_same_day": d5_same_day,
    "superseded_and_voided": superseded_and_voided,
    "tall": tall,
    "latest_only": latest_only,
    "dexa_28": lambda: dexa(28),
    "dexa_29": lambda: dexa(29),
    "bf_15_cut": lambda: measured(15.0, 95.0),
    "bf_14_maintain": lambda: measured(14.0, 95.0),
    "bf_12_build_lean_rich": lambda: measured(12.0, 100.0),
    "bf_13_maintain_lean_rich": lambda: measured(13.0, 100.0),
    "lean_above_ideal_at_13_5": lambda: lean_short(1.1),
    "lean_above_ideal_with_fat": lambda: measured(20.0, 110.0),
    "lean_97_5_build": lambda: lean_short(0.975),
    "lean_98_5_maintain": lambda: lean_short(0.985),
    "document_vs_import": document_vs_import,
    "near_ideal_tape": near_ideal_tape,
}
