"""Before an agent gets your record (round 69, the marketplace review of 0.1.14): Ask your agent and Make a plan ask
first, every time, on one line under the window's header: which agent, what it gets, and who else receives it. Nothing
is written and nothing opens until the person clicks that line's own link; Cancel, closing the window or a minute
without a click opens nothing. The agent goes by the name Omarchy's list gives it, its provider is named only where the
agent is its maker's own, and what it gets is listed from what the record holds."""

import os

from . import agent, details, dictionary, local_words, plan, profile

# the question waits this long for an answer, then goes, and nothing opens
SECONDS = 60
CANCEL = "Cancel"
# the go-ahead, a button as the header's are (round 70)
GO = {"ask": "Ask", "coach": "Make a plan"}
QUESTION = {"ask": "Ask {who}?", "coach": "Make a plan with {who}?"}
WHOLE = {"ask": "your whole record", "coach": "a summary of your record"}
# the default agent changed between the question and its answer: what would open isn't what the question named
CHANGED = "Your default agent changed since Vitruvian asked, so nothing opened. Try again."
# the local model, or the computer that runs it, changed between the question and its answer (round 75, #17946): nothing
# was sent to either, and the window asks again about the one it would be now
LOCAL_CHANGED = "The local model changed since Vitruvian asked, so nothing was sent. Ask again."

# the agents a maker runs the model for, each checked on this machine (round 69): Omarchy's own omarchy-default-agent,
# omarchy-install-ai-cli and agents panel usage collectors (Anthropic's OAuth usage endpoint for Claude Code, OpenAI's
# sign-in for Codex, Google's Cloud Code for Antigravity, the plan Grok caches from xAI), and each package's own
# description. Omarchy opens "gemini" as Google's Antigravity. Claude Code can also be set to run on Amazon Bedrock,
# Google Vertex AI, Microsoft Foundry or another address (its own settings, in its binary): so "unless"
MAKERS = {"claude": "Anthropic", "codex": "OpenAI", "agy": "Google", "gemini": "Google", "grok": "xAI"}
MAKER = "{who} sends {what} to {maker}, unless you set {who} up with another provider."
# an agent that runs any provider's model (OpenCode, Pi), or one not checked: said as a condition, never a name
HOSTED = "If {who} uses a hosted model, that provider receives {what}."

# what a group of the record is called in the list, in the order it is said; height is said on its own
GROUPS = (("body", "measurements"), ("daily", "wearable data"), ("fitness", "fitness tests"), ("labs", "labs"))
# the plan brief carries a summary of each: the latest values and their changes, 30-day averages, the tests, the labs
SUMMARIES = {
    "body": "latest measurements and 4-week changes",
    "daily": "wearable averages",
    "fitness": "fitness tests",
    "labs": "labs",
}


def command(line):
    """The agent's command: the first word of Omarchy's defaults line, without its path."""
    words = str(line or "").split()
    return os.path.basename(words[0]) if words else ""


def is_local(line):
    """Omarchy's local model, as its defaults name it."""
    return command(line) == "local"


def who(line, model=""):
    """The agent as a line about its run names it: Omarchy's name for it, and the local model in words, with the paired
    computer that runs it."""
    return local_words.short(model) if is_local(line) else agent.display_name(line)


def capital(words):
    return words[:1].upper() + words[1:]


def receives(opens, what="it"):
    """Who else receives what the agent in the snapshot reads, after a question that named it: the computer that runs
    the local model, the agent's maker where it is the maker's own, else a condition."""
    if is_local(opens.line):
        return local_words.goes(opens.model)
    name, said = command(opens.line), opens.name
    if name in MAKERS:
        return MAKER.format(who=said, what=what, maker=MAKERS[name])
    return HOSTED.format(who=said, what=what)


def joined(words):
    """ "a", "a and b", "a, b and c": a short list ends on "and" with no comma before it."""
    if len(words) < 3:
        return " and ".join(words)
    return ", ".join(words[:-1]) + " and " + words[-1]


def listed(parts):
    """The parts of what an agent gets. A part may hold its own "and" ("your height and age"), so a comma comes before
    the last "and" when there are three or more, or when a part before it holds one."""
    if len(parts) < 2:
        return "".join(parts)
    if len(parts) == 2 and " and " not in parts[0]:
        return " and ".join(parts)
    return ", ".join(parts[:-1]) + ", and " + parts[-1]


def _groups(v):
    """The record's groups that hold a value, in the order they are said."""
    held = []
    for group, _ in GROUPS:
        if any(v.record.of(m) for m in dictionary.ids_in(group) if m != "height"):
            held.append(group)
    return held


def _setup(store):
    """Your setup as the list says it, with its town and Limits when they are set; "" with none saved."""
    saved = profile.load(store)
    if not saved:
        return ""
    has = []
    if profile.town(saved):
        has.append("town")
    if str(saved.get("limits") or "").strip():
        has.append("Limits")
    return "Your setup with its " + joined(has) if has else "Your setup"


def _data(v, job):
    """The record's values as the job's agent gets them: every one with its date for Ask, a summary for a plan."""
    groups = _groups(v)
    if not groups:
        return ""
    if job == "ask":
        return "your " + joined([word for group, word in GROUPS if group in groups]) + " with their dates"
    return "your " + joined([SUMMARIES[group] for group in groups])


def gets(v, job):
    """What the job's agent gets, from what this record holds."""
    aged = details.birth_year(v.store) is not None
    parts = ["your height and age" if aged else "your height", _data(v, job)]
    if plan.accepted_plans(v.store):
        parts.append("your plan" if job == "ask" else "your last plan")
    parts.append(_setup(v.store))
    return f"It gets {WHOLE[job]}: {listed([p for p in parts if p])}."


def confirm(v, job, opens):
    """The question under the header: its first words (`title`, in bold), what the agent gets and who else receives it
    (`details`), the whole sentence (`text`), its go-ahead and Cancel. The window passes `how` back with the go-ahead:
    the agent the question named, and for the local model the model and its computer, so that one opens (round 75)."""
    title, details = QUESTION[job].format(who=opens.full), f"{gets(v, job)} {receives(opens)}"
    return {
        "job": job,
        "agent": opens.line,
        "how": opens.how,
        "title": title,
        "details": details,
        "text": f"{title} {details}",
        "go": GO[job],
        "cancel": CANCEL,
        "seconds": SECONDS,
    }


def add_privacy(opens, offered):
    """Add a document's own paragraph, above everything on it that sends a document: what the agent sees of the record,
    that a document goes whole, and who else receives it (round 69). Vitruvian can't prove it keeps no name typed
    into a free-text box or held in a document, so it says what it asks for (D192). `offered` is the local model the
    choice under it offers, or None."""
    said = opens.name if opens.line else "your agent"
    out = [
        "Vitruvian asks for no name, address or ID numbers.",
        f"{capital(said)} sees your measurements, labs, age, where you train and the Limits you set.",
        f"A document sent to {said} is different: {said} reads all of it, including your name and anything else on it.",
        f"A zip that isn't an export is the same: {said} reads every document and data file in it.",
    ]
    if is_local(opens.line) and opens.model:
        out.append(local_words.runs(opens.model, opens.title))
    elif opens.line and not is_local(opens.line):
        out.append(receives(opens, "what it reads"))
    out.append(LESS + _less_way(opens.line, offered))
    return " ".join(out)


LESS = "To share less, add only the part with the results"


def _less_way(line, offered):
    """The way to share less that this computer has: none when the default agent is the local model already."""
    if is_local(line):
        return "."
    if offered:
        return f", or read it with the local model on {local_words.place(offered['id'])}."
    return ", or set a default agent that runs a local model."
