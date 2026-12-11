"""Which way round a document writes its dates (round 64, R62-9 widened; the owner: "i don't like the dates = often").
A date like 03/04/2026 is a real day both ways round. It is read by the first of these that says: the person's own
answer; a date in the same document that reads only one way (14/10/2026); the order the agent saw it written in (a
"MM/DD/YYYY" header, the lab's country), which the proposal carries; the computer's own locale, then the person's
units. The document is asked only when its own dates disagree, or disagree with its agent."""

from . import parse

# the United States and its territories: their slash dates put the month first
MONTH_FIRST = ("US", "PR", "GU", "VI", "AS", "MP", "UM")
# the proposal's field, the agent's reading of how the document writes its dates; the request's, the computer's
FIELD = "date_order"
NOT_AN_ORDER = 'date_order must be "mdy" or "dmy", or left out when the document doesn\'t say'


def computer(env):
    """The computer's own way round, from the country its locale names, by POSIX's order (LC_ALL, LC_TIME, LANG):
    kept in the request when Add starts. "" when the locale names none (C.UTF-8): the person's units say then."""
    for key in ("LC_ALL", "LC_TIME", "LANG"):
        value = env.get(key) or ""
        if value:
            base = value.split(".")[0].split("@")[0]
            if "_" not in base:
                return ""
            return "mdy" if base.split("_")[1].upper() in MONTH_FIRST else "dmy"
    return ""


def one_way(text):
    """ "mdy" or "dmy" for a slash date only one way round can be (10/14/2026 is month first), else ""."""
    m = parse.SLASH_DATE.match(str(text or "").strip())
    if not m or len(m.group(3)) != 4:
        return ""
    a, b = int(m.group(1)), int(m.group(2))
    if 12 < a <= 31 and 1 <= b <= 12:
        return "dmy"
    if 12 < b <= 31 and 1 <= a <= 12:
        return "mdy"
    return ""


def _written(raw, fixes):
    """Each row's date as the document wrote it, a corrected one as corrected."""
    for row in (raw.get("rows") if isinstance(raw, dict) else None) or []:
        if isinstance(row, dict):
            fixed = (fixes or {}).get(str(row.get("row"))) or {}
            yield fixed.get("date", row.get("date_as_written"))


def _own(raw, fixes):
    """The ways round the document's own one-way dates say."""
    return {o for o in (one_way(t) for t in _written(raw, fixes)) if o}


def _agents(raw):
    said = raw.get(FIELD) if isinstance(raw, dict) else None
    return said if said in parse.ORDERS else ""


def resolve(raw, request, fixes, sysname):
    """(order, strong): the way round the document's dates read. Strong for the person's answer, the document's own
    dates and its agent's reading, which every slash date is read by; else the computer's or the units', which reads
    only a date that is a real past day both ways round. (None, True) when the document is asked."""
    answer = (fixes or {}).get(FIELD)
    if answer in parse.ORDERS:
        return answer, True
    found, agent = _own(raw, fixes), _agents(raw)
    if len(found) > 1 or (found and agent and agent not in found):
        return None, True
    if found:
        return next(iter(found)), True
    if agent:
        return agent, True
    kept = request.get(FIELD) if isinstance(request, dict) else None
    return (kept if kept in parse.ORDERS else ("mdy" if sysname == "us" else "dmy")), False


def problems(raw):
    """The proposal's own field, when it holds something else."""
    if not isinstance(raw, dict) or raw.get(FIELD) in (None, *parse.ORDERS):
        return []
    return [NOT_AN_ORDER]
