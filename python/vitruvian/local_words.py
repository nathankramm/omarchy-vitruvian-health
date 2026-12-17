"""Omarchy's local model in words: which model, and which computer runs it (round 75, #17946). Omarchy names the two in
one id, the id its launcher takes: "recipe" for a model on this computer, "host/recipe" for one a paired computer runs.
Every question names both, so the person answers about the very model and computer that get the document or record."""

THE_LOCAL_MODEL = "the local model"
NO_PROVIDER = "and nothing goes to a provider"


def host(model):
    """The paired computer that runs the model, as Omarchy names it, or "" for one on this computer."""
    return model.partition("/")[0] if "/" in model else ""


def place(model):
    """ "this computer", or "den, a paired computer"."""
    there = host(model)
    return f"{there}, a paired computer" if there else "this computer"


def short(model):
    """As a line about its run names it: "the local model", or "the local model on den"."""
    there = host(model)
    return f"{THE_LOCAL_MODEL} on {there}" if there else THE_LOCAL_MODEL


def full(model, title):
    """As a question names it: "the local model (Qwen3 30B) on this computer". With no model there is none to name."""
    return f"{THE_LOCAL_MODEL} ({title or model}) on {place(model)}" if model else THE_LOCAL_MODEL


def label(model, title):
    """The choice under Read documents with: "Local model (Qwen3 30B) on den"."""
    return f"Local model ({title or model}) on {host(model) or 'this computer'}"


def button(model, title):
    """Its go-ahead: "Read with Qwen3 30B on this computer"."""
    return f"Read with {title or model} on {host(model) or 'this computer'}"


def goes(model, what="All of it goes"):
    """After a question that named the model and its computer: where what it reads goes."""
    if host(model):
        return f"{what} to that computer over your network, {NO_PROVIDER}."
    return f"It runs on this computer, {NO_PROVIDER}."


def runs(model, title):
    """The same where nothing before it named the model: a whole sentence of its own."""
    said = f"The local model ({title or model})"
    if host(model):
        return f"{said} runs on {place(model)}: what it reads goes there over your network, {NO_PROVIDER}."
    return f"{said} runs on this computer, {NO_PROVIDER}."
