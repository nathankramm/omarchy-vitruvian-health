"""A notice stays until the person closes it, acts on it, or a newer one takes its place (round 78, item 103): none
ends on its own. A notice the window paints from the card, an import's or a document's result or a quiet job's line, is
known by its event: the file that says it and when that file was written. × keeps that event in notices.json, so it
isn't said again; the next import or document writes its file anew, a new notice."""

import re

from . import cli

FILE = "notices.json"
# the notices last closed: an event is said again only if its file is written again
KEPT = 20
EVENT = re.compile(r"^[a-z-]+\.json@\d+$")


def event_id(store, name):
    """ "status.json@1734700000123456": the file and the microsecond it was written; "" with no file."""
    written = store.mtime(name)
    return "" if written is None else f"{name}@{int(written * 1_000_000)}"


def closed(store):
    return _ids(store.read_json(FILE))


def open_id(store, name):
    """The event's id while its notice is open; "" once the person closed it, or with no file."""
    said = event_id(store, name)
    return said if said and said not in closed(store) else ""


def verb_notice_close(ctx, args):
    """notice-close <id>: the person's × on a notice the card says (its `id`): it isn't said again."""
    if len(args) != 1 or not EVENT.match(args[0]):
        return cli.refuse("usage: notice-close <notice id>")
    ctx.store.update_json(FILE, lambda got: {"closed": [*(i for i in _ids(got) if i != args[0]), args[0]][-KEPT:]})
    return {"ok": True}, cli.EXIT_OK


def _ids(got):
    ids = got.get("closed") if isinstance(got, dict) else None
    return [i for i in ids if isinstance(i, str)] if isinstance(ids, list) else []
