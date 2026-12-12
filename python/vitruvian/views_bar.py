"""The bar's left-click dropdown and right-click menu (D63): every string is the engine's."""

from . import changelog, checkin, units

SETUP = "Set up Vitruvian ›"
CHECKIN_DUE = "Check-in today \u00b7 Start \u203a"
FIRST_WAIST = "Measure your waist to start \u203a"


def extras_count(held):
    """ "2 values to check": what waits on its Records line, in the hover and the dropdown."""
    if not held["rows"]:
        # a reply that could not be read has no value to count
        return "A document to check"
    return changelog.plural(len(held["rows"]), "value") + " to check"


def dropdown(card, v):
    """The index only (D119): the waist line, the weight box, a due check-in, a value to
    check, Add a document (D130), Open Vitruvian. No plan, phase or actions. With no height: only setup."""
    if card["body"] is None:
        return {"setup": True, "setup_label": SETUP}
    held = card["held"]
    due = checkin.due(v.record, v.today)["due"]
    first = v.record.current("waist") is None
    return {
        "setup": False,
        "status": card["quick"]["status"],
        "weight": {
            "label": "Log weight",
            "unit": units.mass_unit(v.sys),
            "placeholder": last_weight(v),
            # its own button beside the box; Enter still saves (D130)
            "save": "Save",
        },
        "checkin": {"text": FIRST_WAIST if first else CHECKIN_DUE} if due else None,
        # it opens Records, where the values wait (round 64)
        "held": {"text": f"{extras_count(held)} \u203a"} if held is not None else None,
        "add": {"label": "Add a document"},
        "open": {"label": "Open Vitruvian \u203a"},
    }


def last_weight(v):
    """The dropdown's weight box: "Last 199.8", the last weight in the box's unit (D101)."""
    entry = v.record.current("weight")
    if entry is None:
        return ""
    number, _ = units.value_parts("weight", entry["value"], v.sys)
    return f"Last {number}"


ASK = "Ask your agent"


def menu(card):
    """Right-click: Omarchy's own menu (omarchy-menu-select) with these rows, in order."""
    if card["body"] is None:
        return {"title": "Vitruvian", "items": [{"id": "setup", "label": SETUP}]}
    return {
        "title": "Vitruvian",
        "items": [
            {"id": "log_weight", "label": "Log weight"},
            {"id": "checkin", "label": "Start check-in"},
            {"id": "add", "label": "Add a document"},
            {"id": "coach", "label": card["coach"]["label"]},
            # beside Make a plan: one click opens the default agent on the whole record (D524)
            {"id": "ask", "label": ASK},
            {"id": "details", "label": "Your details"},
            # a menu row opens what it names, as every row does: no "›" on one alone (round 18)
            {"id": "open", "label": "Open Vitruvian"},
            {"id": "folder", "label": "Open data folder"},
        ],
    }
