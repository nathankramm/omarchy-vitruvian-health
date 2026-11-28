"""What identifies a person and never belongs in the record or the brief (D192): an ID number (a Social
Security number, a record or member number), a phone number and an email address. Vitruvian asks for
none of them; one typed into Your setup, or written into a label by the agent, is left out."""

import re

# 123-45-6789 and 123 45 6789; a run of 6 or more digits, the word around it too (MRN 00123456, Kaiser12345678,
# ID_12345678, 12345678A: round 28, review #17); and, after the word that says so, an SSN in parts and a labeled ID
# in parts (round 25: "SSN 123 45 6789", "member ID ABC-123-456")
# a number with its unit, or a cap's word, after the label is a count or a doctor's figure, never an ID: "Hernia
# patient: 50 lb limit", "Policy 45 lb max per my surgeon", "Heart patient 130 max heart rate" lost their numbers (round
# 40, M7), and "Family member 2 days a week" its count (round 38, M19)
KEPT = (
    r"\b(?!\s*(?:lbs?|kgs?|pounds?|kilos?|days?|weeks?|months?|years?|reps?|sets?|times?|minutes?|mins?|hours?|%|cm"
    r"|in\b|mmhg|bpm|max\b|maximum|limit|cap\b|g\b|grams?|beats|steps|miles?|km))"
    # and a number said to be the person's ceiling: "As a back patient 135 is my squat ceiling" (round 42, M7)
    r"(?!\s*(?:is|was|are)\s+(?:my|the|his|her|our|your)\s+(?:[a-z-]+\s+){0,2}"
    r"(?:ceiling|limit|max(?:imum)?|cap|top|most)\b)"
)
ID_NUMBER = re.compile(
    r"\b\d{3}-\d{2}-\d{4}\b|\b\d{3} \d{2} \d{4}\b|\b\w*\d{6,}\w*"
    r"|\b(?:SSN|social security(?: number| no\.?)?)\W{0,3}\d{3}[\s-]?\d{2}[\s-]?\d{4}\b"
    r"|\b(?:member|patient|policy|account|subscriber|insurance|record)\s+(?:id|#|no\.?|number)\s*[:#]?\s*"
    r"(?=[A-Za-z0-9-]*\d)[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*"
    # round 30, M21: after the label alone, three digits or more ("Member: 4821", "MRN 4821", "Policy 4821-A")
    r"|\b(?:member|patient|policy|mrn|subscriber|insurance|account)\s*[:#]?\s*(?=[A-Za-z0-9-]*\d{3})"
    r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*"
    + KEPT
    +
    # round 33, M14: "Policy 12-A", "MRN 12", "Record: 5512" and any number after a label and its colon; and an SSN
    # written with dots, "123.45.6789"
    r"|\b(?:policy|mrn)\s*[:#]?\s*(?=[A-Za-z0-9-]*\d)[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*"
    + KEPT
    + r"|\b(?:record|member|patient|subscriber|insurance|account)\s*[:#]\s*"
    r"(?=[A-Za-z0-9-]*\d)[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*" + KEPT + r"|\b\d{3}\.\d{2}\.\d{4}\b"
    # round 38, M19: an SSN with its dashes spaced or as en dashes ("123 - 45 - 6789", "123–45–6789"), and any number
    # after a member's, patient's, policy's or record's label ("Record 5512", "Member 48", "patient 55")
    r"|\b\d{3}\s*[-–—]\s*\d{2}\s*[-–—]\s*\d{4}\b"
    r"|\b(?:record|member|patient|policy|mrn|subscriber|insurance|account)\s*(?:id|#|no\.?|number)?\s*[:#]?\s*"
    r"(?=[A-Za-z0-9-]*\d)[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*" + KEPT,
    re.IGNORECASE,
)
# a US number, or any number led by its country code: "+44 20 7946 0958" (round 28); a "+" before a digit and three
# groups after it is no dose ("+2 reps")
PHONE = re.compile(
    r"(?:\+?1[\s.-]?)?(?:\(\d{3}\)\s?|\b\d{3}[\s.-])\d{3}[\s.-]\d{4}\b"
    r"|\+\d{1,3}(?:[\s.-]?\(?\d{1,4}\)?){2,4}[\s.-]?\d{3,4}\b"
    # in short groups, as France or Denmark write it: "+33 1 23 45 67 89" (round 30, M21)
    r"|\+\d{1,3}(?:[\s.-]\d{1,4}){4,6}\b"
)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
NUMBERS = (ID_NUMBER, PHONE)


# a name or a label is read only this far: the scrub's patterns are slow on one long word, and a 30,000-character
# label made every card wait 2.4 s (round 38, M15). No document's name or a lab's label is near it
LABEL_MOST = 400


def bounded(text):
    """A name or a label as far as the scrub reads it."""
    return text[:LABEL_MOST] if isinstance(text, str) else text


def numbers_out(text):
    """The text with every ID and phone number taken out."""
    for pattern in NUMBERS:
        text = pattern.sub("", text)
    return text


def email_out(text):
    return EMAIL.sub("", text)


# a camera's or a scanner's date stamp, "IMG_20261110_123456", is a file's date, not an ID; never after an ID's label
STAMP = re.compile(
    r"(?<![A-Za-z0-9])(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])(?:[_-]\d{6})?(?![A-Za-z0-9])"
)
ID_LABEL_BEFORE = re.compile(
    r"(?:\b(?:mrn|id|member|patient|policy|account|record|ssn|no)\W{0,3}|#\s*)$", re.IGNORECASE
)


def name_out(name):
    """A file's name with every ID, phone and email form taken out, its date stamps kept (round 35, E-6: a portal's
    "Jane Public labs MRN00123456.txt" went into the record whole)."""
    out, at = [], 0
    for m in STAMP.finditer(name):
        if ID_LABEL_BEFORE.search(name[: m.start()]):
            continue
        out += [email_out(numbers_out(name[at : m.start()])), m.group(0)]
        at = m.end()
    return "".join(out + [email_out(numbers_out(name[at:]))])


def has_number(text):
    return any(pattern.search(text) for pattern in NUMBERS)
