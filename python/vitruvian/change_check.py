"""The change check (D169, D170): a reading check on values the agent read, never a health
judgment. A row is held for one tap when, converted, it changed by the metric's fold limit or more
since the last stored value (data/dictionary.json `change_fold`, from the Change Check Evidence of
2026-11-02). A unit change alone holds nothing (D170): each limit sits below the unit's conversion
factor, so a value read under the wrong unit still trips it."""

from . import dictionary, units
from .clock import day_of
from .record import written

CHECK = ": check it was read right."
# a fold exactly at the limit holds (">= U"); float noise must not decide it
EPSILON = 1e-9


def prior(record, metric, proposal_id):
    """The metric's last stored value, leaving out this document's own rows; None the first time."""
    rows = [e for e in record.of(metric) if not proposal_id or e.get("proposal") != proposal_id]
    return rows[-1] if rows else None


def same_unit(metric, a, b):
    """The same unit when both convert alike ("IU/L" is "U/L"): the last value is then quoted as
    written, else converted to this row's unit."""
    if units.normalize_unit(a) == units.normalize_unit(b):
        return True
    rule_a, rule_b = units.accepted(metric, a), units.accepted(metric, b)
    return rule_a is not None and rule_a == rule_b


def reason(row, record, proposal_id, sysname, today):
    """Why this row is held, or "" (D169). `row` has metric, value (canonical), qualifier and the
    unit and value as read."""
    last = prior(record, row["metric"], proposal_id)
    if last is None:
        return ""
    return fold_reason(row, last, sysname, today)


def censored(row, last):
    """ ">90", "<5" or below a detection limit: never fold-compared."""
    return bool(row.get("qualifier") or last.get("qualifier"))


def is_fold(reason):
    """The reason is this check's own: "LDL-C 250 → 40 mg/dL since Nov 10: check it was read right." """
    return " → " in reason and " since " in reason and reason.endswith(CHECK)


def fold_reason(row, last, sysname, today):
    limit = dictionary.get(row["metric"]).get("change_fold")
    if limit is None or censored(row, last):
        return ""
    # both converted to the stored unit: 2.9 mmol/L of LDL-C is about 112 mg/dL (D170)
    old, new = last["value"], row["value"]
    if old <= 0 or new <= 0:
        return ""
    if new < old * limit * (1 - EPSILON) and new * limit > old * (1 + EPSILON):
        return ""
    label = dictionary.get(row["metric"])["label"]
    since = units.date_text(day_of(last["date"]), sysname, today)
    return f"{label} {_before_text(last, row)} → {row['value_text']} {row['unit']} since {since}{CHECK}"


def _before_text(last, row):
    """The last value as it was written when it is in the same unit, else in this row's unit."""
    shown = written(last)
    if shown.get("value") is not None and shown.get("unit") and same_unit(row["metric"], shown["unit"], row["unit"]):
        return str(shown["value"])
    return units.num(units.from_canonical(row["metric"], last["value"], row["unit"]), 2)
