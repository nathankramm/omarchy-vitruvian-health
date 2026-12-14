"""A date an agent writes where the window shows it is said the app's way: "Sep 7", "Sep 7, 2025" when not this year,
never 2025-09-07 (round 72, D551). A data field (a row's date as written, a value's date) is not shown as prose."""

import datetime as dt
import re

from . import units

# 2025-09-07, a time after it or not; never inside a longer run of digits and dashes
ISO_DATE = re.compile(r"(?<![\d-])\d{4}-\d{2}-\d{2}(?![\d-])")


# a refusal reason() gives, as plan_recheck tells it from the rest
REASON = re.compile(r"^the date \d{4}-\d{2}-\d{2} in .+?: write it as the window does, ")


def found(text):
    """Every ISO date in `text`, as written."""
    return ISO_DATE.findall(text) if isinstance(text, str) else []


def reason(where, iso):
    return f"the date {iso} in {where}: write it as the window does, {_example(iso)}, never as {iso}"


def is_reason(text):
    return isinstance(text, str) and REASON.match(text) is not None


def reasons(texts):
    """[(where, text)] -> a reason for each ISO date."""
    return [reason(where, iso) for where, text in texts for iso in found(text)]


def _example(iso):
    try:
        day = dt.date.fromisoformat(iso)
    except ValueError:
        return '"Sep 7", with its year ("Sep 7, 2025") when that is not this year'
    said = units.date_text(day, "us", day)
    return f'"{said}", with its year ("{units.date_text(day, "us")}") when that is not this year'
