"""A device's or app's own name never leaves the import that read it (round 79, item 112): a phone's is often its
owner's ("Quokka Smith's iPhone"). What the record keeps, and every line says, is its kind, "your iPhone", "your
watch", "WHOOP", "another app", with a fingerprint that tells one device from another of the same kind."""

import hashlib
import re

IPHONE = "your iPhone"
APPLE_WATCH = "your Apple Watch"
PHONE = "your phone"
WATCH = "your watch"
WHOOP = "WHOOP"
APP = "another app"
DEVICE = "a device"
# a summarized day from more than one kind of device: Apple Health summed it (Health Auto Export's Summary, round 78)
APPLE_HEALTH = "Apple Health"
KINDS = (IPHONE, APPLE_WATCH, PHONE, WATCH, WHOOP, APP, DEVICE, APPLE_HEALTH)
DIGITS = 12
TOKEN = re.compile("^(" + "|".join(re.escape(k) for k in KINDS) + f")#([0-9a-f]{{{DIGITS}}})$")
# the device Apple records with a reading, which a renamed phone or watch keeps
MODEL = re.compile(r"\bmodel:\s*(iPhone|Watch)\b", re.IGNORECASE)
# the product a name says, the first that matches: an Apple Watch before any watch, a phone after both
WORDS = (
    (re.compile(r"apple\s*watch", re.IGNORECASE), APPLE_WATCH),
    (re.compile(r"iphone", re.IGNORECASE), IPHONE),
    (re.compile(r"whoop", re.IGNORECASE), WHOOP),
    (re.compile(r"watch", re.IGNORECASE), WATCH),
    (re.compile(r"phone", re.IGNORECASE), PHONE),
)


def fingerprint(name):
    """One device's mark: the same name gives the same mark in every export. It stays in the record's own files; anyone
    holding them could test a guessed name against it, as they could read every value beside it."""
    return hashlib.sha256(str(name).encode("utf-8", "surrogatepass")).hexdigest()[:DIGITS]


def _said(name):
    """The kind a name's own words say, or None."""
    return next((kind for words, kind in WORDS if words.search(name)), None)


def of_apple(name, device):
    """A reading in Apple's export: the device Apple recorded with it, else what its name says, else a device, as
    Health Auto Export's reading of the same, which carries no device, is said (round 77)."""
    model = MODEL.search(str(device or ""))
    if model:
        return IPHONE if model.group(1).lower() == "iphone" else APPLE_WATCH
    return _said(name) or DEVICE


def of_app(name):
    """An app that wrote to Health Connect: WHOOP's says so; any other is another app."""
    return WHOOP if _said(name) == WHOOP else APP


def kind(name):
    """What a name is shown as: a token's own kind, else the product an earlier version's kept name says, else "a
    device". A day Apple Health summed from several kinds is Apple Health's."""
    text = str(name or "")
    token = TOKEN.match(text)
    if token:
        return token.group(1)
    if "|" in text:
        kinds = {kind(part) for part in text.split("|") if part}
        return kinds.pop() if len(kinds) == 1 else APPLE_HEALTH
    return _said(text) or DEVICE


def of_entry(entry):
    """What a kept value's device is shown as: an earlier version's Health Connect name is an app's."""
    name = str(entry.get("source_name") or "")
    if entry.get("source") == "health_connect" and not TOKEN.match(name):
        return of_app(name)
    return kind(name)


def token(name, known=None):
    """What the record keeps for a device: its kind and its fingerprint, never its name. `known`: the kind its
    export says, where it says one."""
    text = str(name or "")
    if not text or TOKEN.match(text):
        return text
    return f"{known or kind(text)}#{fingerprint(text)}"


def identity(name):
    """Which device a kept name is, the same for an earlier version's name and its token: its fingerprint."""
    text = str(name or "")
    if not text:
        return ""
    found = TOKEN.match(text)
    return found.group(2) if found else fingerprint(text)
