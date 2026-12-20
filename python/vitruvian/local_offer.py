"""Stop the local model ›: the window's offer once a local read has ended while the model still runs, at the memory
floor too, and the person's click that answers it (round 68, the marketplace review of 0.1.13). The click is the only
way Vitruvian ever stops the model: Omarchy runs one server for every app that uses it, so the offer says so before
the click. The offer goes once the model no longer runs, and never shows for a document the default agent read."""

from . import cli, jobs, launch, local_words, localmodel, notices, runs

# a button, as the window's every go-ahead is (round 70)
LINK = "Stop the local model"
ACTION = "local-model-stop"
# said before the click: the stop is Omarchy's, for the one server every app shares
EVERY_APP = "If you stop it, it stops for every app that uses it."
AFTER = "{model} is still running on this computer and holding about {gb} GB of memory."
# a model Omarchy has no measure for
AFTER_UNSIZED = "{model} is still running on this computer."
FLOOR_TITLE = "This computer ran short of memory, so Vitruvian stopped waiting for this read."
FLOOR = f"{FLOOR_TITLE} Nothing from it was saved. {AFTER_UNSIZED}"
STOPPED = "Stopped the local model."
ALREADY = "The local model had already stopped."
FAILED = "Vitruvian couldn't stop the local model. Try again."
NO_READ = "No document was read with a local model on this computer."
READING = "The local model is still reading a document. Wait for it, or stop waiting first."
WINDOW_ONLY = "Only Stop the local model in Vitruvian's window stops it."
# the card asks Omarchy no longer than this: a slow answer never holds the window up
CARD_SECONDS = 5


def _recipe(req):
    """The model of this computer's a request's local read used, or "": a document the default agent read, or a plan,
    has none, and a paired computer's model is never this one's to stop (round 75)."""
    local = req.get("local") if isinstance(req, dict) else None
    recipe = local.get("recipe") if isinstance(local, dict) else None
    return recipe if isinstance(recipe, str) and not local_words.host(recipe) else ""


def _named(req):
    """The model by its name, as the read's question said it; "The local model" for a read from an earlier version."""
    name = req["local"].get("name")
    return f"The local model ({name})" if isinstance(name, str) and name else "The local model"


def _last_local_read(store):
    """The last request when it was a local read that has ended, else None: during a read the model is in use, and a
    request since (another Add, a plan) is not one the local model read."""
    req = store.read_json("request.json")
    if not _recipe(req):
        return None
    if jobs.adding(store):
        return None
    return req


def _short_of_memory(req):
    return req.get("kind") == jobs.ADD_STOPPED and req.get("short_of_memory") is True


def offer(ctx):
    """The card's `local_model`: {title, details, text, link, action, attention} while the model the last local read
    used still runs after it, or None: its first sentence in bold (`title`), the rest (`details`) and the whole
    (`text`). At the floor the text is the floor's own, in the attention color."""
    req = _last_local_read(ctx.store)
    if req is None or not localmodel.running(ctx.env, req["local"]["recipe"], CARD_SECONDS):
        return None
    model, attention = _named(req), _short_of_memory(req)
    if attention:
        title = FLOOR_TITLE
    else:
        peak = localmodel.peak_gib(req["local"])
        title = AFTER.format(model=model, gb=localmodel.gb_up(peak)) if peak else AFTER_UNSIZED.format(model=model)
    text = f"{FLOOR.format(model=model)} {EVERY_APP}" if attention else f"{title} {EVERY_APP}"
    details = text[len(title) :].strip()
    return {"title": title, "details": details, "text": text, "link": LINK, "action": ACTION, "attention": attention}


def job_notice(ctx, offered):
    """The card's `job_notice` and its `job_notice_id`, the id × closes it by (round 78): at the floor, while the model
    still runs, the offer says it, so both are empty; and once the person closed it."""
    if offered is not None and offered["attention"]:
        return "", ""
    said, name = jobs.notice(ctx.store)
    shown = notices.open_id(ctx.store, name) if said else ""
    return (said, shown) if shown else ("", "")


def verb_local_model_stop(ctx, args):
    """The person's click on Stop the local model: Omarchy's own stop, once, at that moment, for the model the last
    local read used. Only the window's own call stops it; an agent's run, or one from a terminal, is refused."""
    if args:
        return cli.refuse("usage: local-model-stop")
    if runs.under(launch.REQUEST_MARK) or not runs.from_window(ctx.env):
        return cli.refuse(WINDOW_ONLY)
    recipe = _recipe(ctx.store.read_json("request.json"))
    if not recipe:
        return cli.refuse(NO_READ)
    if jobs.adding(ctx.store):
        return cli.refuse(READING)
    if not localmodel.running(ctx.env, recipe):
        return {"ok": True, "stopped": False, "text": ALREADY}, cli.EXIT_OK
    if not localmodel.stop(ctx.env, recipe):
        return cli.refuse(FAILED)
    return {"ok": True, "stopped": True, "text": STOPPED}, cli.EXIT_OK
