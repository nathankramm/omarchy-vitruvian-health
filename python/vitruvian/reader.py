"""What reads a document: the default agent, or Omarchy's local model on this computer (round 64, item 3). The local
model is offered only where Pi and an installed model are, and Make a plan always uses the default agent. A local
read short of memory is warned about with both numbers and never refused (the owner: warn, never block)."""

from . import agent, localmodel, prefs

TITLE = "Read documents with:"
AGENT = "agent"
LOCAL = "local"
# said under the choice whichever is chosen: what stays here is the local model's to claim, never the agent's
NOTE = (
    "The local model keeps your documents on this computer. It needs a lot of free memory (about {gb}\u00a0GB for "
    "{name}); on a computer with less, reading can slow it down or freeze it."
)
# a model Omarchy has no measure for
NOTE_UNSIZED = (
    "The local model keeps your documents on this computer. It needs a lot of free memory; on a computer with less, "
    "reading can slow it down or freeze it."
)
SHORT_TITLE = "This computer has {free}\u00a0GB of memory free."
SHORT_DETAILS = (
    "Reading with the local model needs about {need}\u00a0GB: {peak}\u00a0GB for {name} and {floor}\u00a0GB for "
    "everything else. It can slow this computer down or freeze it."
)
SHORT = f"{SHORT_TITLE} {SHORT_DETAILS}"
# the model runs already, or Omarchy has no measure of it: only the floor is known
SHORT_FLOOR_TITLE = (
    "This computer has {free}\u00a0GB of memory free, under the {floor}\u00a0GB it needs for everything besides the "
    "local model."
)
SHORT_FLOOR_DETAILS = "Reading now can slow this computer down or freeze it."
SHORT_FLOOR = f"{SHORT_FLOOR_TITLE} {SHORT_FLOOR_DETAILS}"
ANYWAY = "Read anyway"
OTHER = "Read with {agent}"
# chosen, then taken off the computer: nothing is sent elsewhere in its place
GONE = (
    "The local model isn't set up on this computer any more, so nothing was sent. Set it up again, or choose "
    "{agent} under Read documents with."
)


def who(env):
    """The default agent's display name, "your agent" when none is set."""
    name = agent.default_agent(env)
    return agent.display_name(name) if name else "your agent"


def _default_is_local(env):
    words = agent.default_agent(env).split()
    return bool(words) and words[0] == "local"


def offer(env, store):
    """The choice Add a document shows, or None: no Pi, no installed model, or a default agent that is the local
    model already."""
    if _default_is_local(env):
        return None
    row = localmodel.model(env)
    if row is None:
        return None
    peak = localmodel.peak_gib(row)
    note = NOTE.format(gb=localmodel.gb_up(peak), name=localmodel.name(row)) if peak else NOTE_UNSIZED
    choices = [{"id": AGENT, "label": who(env)}, {"id": LOCAL, "label": localmodel.LABEL}]
    return {"title": TITLE, "choices": choices, "chosen": prefs.reader(store), "note": note}


def chosen(env, store, asked=""):
    """(reader, model row): "local" with the model it uses, or "agent" with None. `asked` is this Add's own choice,
    else the one saved. A local choice with no model left is ("local", None): the caller refuses it."""
    want = asked or prefs.reader(store)
    if want != LOCAL or _default_is_local(env):
        return AGENT, None
    return LOCAL, localmodel.model(env)


def memory_ask(env, row):
    """The warning before a local read short of memory, or None: free memory against the model's peak and a 3 GiB
    floor, or the floor alone when the model runs already. Never a refusal: the person reads anyway or elsewhere."""
    free = localmodel.available_gib(env)
    if free is None:
        return None
    floor = localmodel.FLOOR_GIB
    up = localmodel.running(env, row["id"])
    peak = 0 if up else localmodel.peak_gib(row) or 0
    if free >= peak + floor:
        return None
    said = {"free": localmodel.gb_down(free), "floor": floor, "name": localmodel.name(row)}
    if up or not peak:
        title, details = SHORT_FLOOR_TITLE.format(**said), SHORT_FLOOR_DETAILS
    else:
        title = SHORT_TITLE.format(**said)
        details = SHORT_DETAILS.format(**said, need=localmodel.gb_up(peak + floor), peak=localmodel.gb_up(peak))
    # its first sentence in bold, as every question the window asks (round 70)
    out = {"title": title, "details": details, "text": f"{title} {details}"}
    return {**out, "anyway": ANYWAY, "other": OTHER.format(agent=who(env))}
