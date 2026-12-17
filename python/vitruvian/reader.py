"""What reads a document: the default agent, or Omarchy's local model (round 64, item 3), on this computer or the
paired one Omarchy's pin names (round 75). The local model is offered only where Pi and a model are, and Make a plan
always uses the default agent. A read on this computer short of memory is warned about with both numbers and never
refused (the owner: warn, never block)."""

from . import agent, consent, local_words, localmodel, prefs

TITLE = "Read documents with:"
AGENT = "agent"
LOCAL = "local"
# the reader a question names before a document is read (round 73, #17946): the default agent, the local model, or
# Vitruvian itself for an export it imports. Its answer passes the one named, and is refused when that changed since
IMPORT = "import"
NAMED = (AGENT, LOCAL, IMPORT)
# a reader chosen since the question was asked: it goes, and nothing is read
CHANGED = "You changed the reader, so nothing was read. Add it again."
AGENT_CHANGED = "Your default agent changed, so nothing was read. Add it again."
NOT_AN_EXPORT = "{name} changed since Vitruvian asked and isn't an export now, so nothing was read. Add it again."
# said under the choice whichever is chosen: what stays here is the local model's to claim, never the agent's, and only
# of a model on this computer (round 75)
NOTE_PAIRED = (
    "The local model on {host} reads your documents there: each goes to that computer over your network, and nothing "
    "goes to a provider."
)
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
    "local model ({name})."
)
SHORT_FLOOR_DETAILS = "Reading now can slow this computer down or freeze it."
SHORT_FLOOR = f"{SHORT_FLOOR_TITLE} {SHORT_FLOOR_DETAILS}"
ANYWAY = "Read anyway"
OTHER = "Read with {agent}"
# chosen, then removed here or unpinned from the paired computer: nothing is sent elsewhere in its place
GONE = (
    "The local model isn't set up any more, so nothing was sent. Set it up again, or choose {agent} under Read "
    "documents with."
)


def who(line):
    """The default agent's display name, "your agent" when none is set. Here and below, `line` is the default agent as
    this run read it, once (round 74, #17946): the name said and the flags passed are always the same agent's."""
    return agent.display_name(line) if line else "your agent"


def offered(env, line):
    """The local model Add a document can read with beside the default agent, or None: no Pi, no model, or a default
    agent that is the local model already."""
    return None if consent.is_local(line) else localmodel.model(env)


def offer(store, line, row):
    """The choice Add a document shows, or None with no local model to choose (`row`)."""
    if row is None:
        return None
    local = local_words.label(row["id"], localmodel.name(row))
    choices = [{"id": AGENT, "label": who(line)}, {"id": LOCAL, "label": local}]
    return {"title": TITLE, "choices": choices, "chosen": prefs.reader(store), "note": _note(row)}


def _note(row):
    host, peak = local_words.host(row["id"]), localmodel.peak_gib(row)
    if host:
        return NOTE_PAIRED.format(host=host)
    return NOTE.format(gb=localmodel.gb_up(peak), name=localmodel.name(row)) if peak else NOTE_UNSIZED


def chosen(env, store, line, asked=""):
    """(reader, model row): "local" with the model it uses, or "agent" with None. `asked` is this Add's own choice,
    else the one saved. A local choice with no model left is ("local", None): the caller refuses it."""
    if not _reads_here(asked or prefs.reader(store), line):
        return AGENT, None
    return LOCAL, localmodel.model(env)


def _reads_here(want, line):
    """The local model reads: it was chosen, and the default agent isn't it already."""
    return want == LOCAL and not consent.is_local(line)


def reader_now(store, line):
    """The reader an Add would read with now, by name, with no model looked up."""
    return LOCAL if _reads_here(prefs.reader(store), line) else AGENT


def how(opens, named, row=None):
    """The flags a question's answer passes for the reader it named (round 73, #17946): the default agent as the
    snapshot has it, or the local model (`row`) by its id, which says the computer that runs it too (round 75)."""
    if named == AGENT:
        return ["--reader", AGENT, *opens.how]
    if named == LOCAL:
        return ["--reader", LOCAL, "--local-model", row["id"] if row else ""]
    return ["--reader", named]


def changed(store, line, named, asked, instead=False):
    """The words a question's answer is refused with when the reader it named isn't the one chosen now, or "": a reader
    chosen since (to the local model or away from it), or another default agent than the one it named (`asked`). The
    memory question's other answer (`instead`) reads with the agent it names in place of the local model chosen."""
    if not instead and reader_now(store, line) != named:
        return CHANGED
    if named == AGENT and line != asked:
        return AGENT_CHANGED
    return ""


def memory_ask(env, row, opens):
    """The warning before a local read short of memory, or None: free memory against the model's peak and a 3 GiB
    floor, or the floor alone when the model runs already; never for a paired computer's model, whose memory isn't this
    one's. Never a refusal: the person reads anyway or elsewhere. `opens` is the default agent, the other answer."""
    free = localmodel.available_gib(env)
    if free is None or local_words.host(row["id"]):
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
    # each answer's flags, passed as they are (round 73, #17946): the local model it asks about, or the agent its other
    # answer names, by its line
    answers = {"anyway_how": [*how(opens, LOCAL, row), "--anyway"], "other_how": [*how(opens, AGENT), "--instead"]}
    return {**out, "anyway": ANYWAY, "other": OTHER.format(agent=who(opens.line)), **answers, "changed": CHANGED}
