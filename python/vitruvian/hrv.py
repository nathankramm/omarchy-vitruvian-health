"""HRV is never mislabeled (round 26, D246; the owner's real use): WHOOP, Oura, Garmin and Polar report HRV as RMSSD,
and only Apple Health's is SDNN. A row the agent filed as hrv_sdnn from a document that names RMSSD or one of those
wearables waits in Review."""

import os
import re

# a name or a header that says RMSSD, or names a wearable known to report it; "oura_export.csv" too
RMSSD_SAID = re.compile(r"(?<![a-z])(?:rmssd|whoop|oura|garmin|polar)(?![a-z])", re.IGNORECASE)
# WHOOP's own export says none of the names in its columns: its cycle columns are its mark
WHOOP_COLUMNS = re.compile(r"\bcycle timezone\b|\brecovery score\b|\bday strain\b", re.IGNORECASE)
# what a document's text is read for, at most this much of each file
TEXT_TYPES = (".csv", ".tsv", ".txt", ".md", ".json", ".xml")
HEAD = 64 * 1024
MAX_FILES = 50
HELD = "WHOOP, Oura, Garmin and Polar report HRV as RMSSD, not SDNN: check which this is."


def said(text):
    return bool(RMSSD_SAID.search(text) or WHOOP_COLUMNS.search(text))


def _head(path):
    try:
        with open(path, "rb") as f:
            return f.read(HEAD).decode("utf-8", errors="replace")
    except OSError:
        return ""


def named(name, paths):
    """True when the document's name, or the start of any of its text files, says RMSSD or a wearable that reports it:
    read once, when it is sent, and kept in request.json."""
    if said(str(name or "")):
        return True
    for path in paths[:MAX_FILES]:
        if said(os.path.basename(path)) or (path.lower().endswith(TEXT_TYPES) and said(_head(path))):
            return True
    return False


def held(row, raw, document):
    """An hrv_sdnn row from such a document, or whose own column says so, waits in Review; the user's own fix stands."""
    if row["metric"] != "hrv_sdnn" or row["status"] != "ok" or row.get("fixed"):
        return row
    if document.get("rmssd") is True or said(str(raw.get("label_as_written") or "")):
        return {**row, "status": "check", "reason": HELD}
    return row
