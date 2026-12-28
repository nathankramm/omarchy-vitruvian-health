"""preferences.json: Vitruvian's own settings. It held only the fitness tests a user hid (D74); D155 removed the
chooser, so the write verbs drop those silently and nothing reads them. Since round 32 it keeps the window's zoom,
Ctrl + and Ctrl − in steps of 10% from 80% to 150%, remembered across restarts."""

FILE = "preferences.json"
GONE = ("fitness_skip",)
ZOOM_KEY = "zoom_percent"
# the first run's last step reached (round 35, G-4: closed at the first check-in, it could never be resumed)
SETUP_KEY = "setup_done"
ZOOMS = (80, 90, 100, 110, 120, 130, 140, 150)
NO_ZOOM = 100
# what reads a document: the default agent, or Omarchy's local model (round 64)
READER_KEY = "reader"
READERS = ("agent", "local")
# the workout app picked last under Export to workout app, which the chooser marks "Last used" (round 80)
WORKOUT_KEY = "workout_app"
WORKOUT_APPS = ("liftosaur", "heavyset")
# the plans of one day sent to HeavySet, each by its mark, in the order they were: its folder's number counts them, and
# another day's start over (round 80h)
SENT_KEY = "heavyset_sent"


def forget_test_choices(store):
    """Drops the old fitness choices; the file goes once nothing else is left in it."""
    d = store.read_json(FILE)
    if not isinstance(d, dict) or "__error__" in d:
        return
    kept = {k: v for k, v in d.items() if k not in GONE}
    if kept == d:
        return
    if kept:
        store.write_json(FILE, kept)
    else:
        store.remove(FILE)


def _saved(store):
    d = store.read_json(FILE) if store.exists() else None
    return d if isinstance(d, dict) and "__error__" not in d else {}


def zoom_percent(store):
    """The window's zoom, in percent: 100 when unset, or saved as anything but one of the steps."""
    value = _saved(store).get(ZOOM_KEY)
    return value if value in ZOOMS else NO_ZOOM


def zoom_step(store, how):
    """The zoom one step in ("in"), out ("out") or back to 100% ("reset"), saved, in percent; it stops at each end. A
    step's own percent ("90") is saved as it is: Ctrl − from a zoom the window holds lower goes below what it shows
    (round 35, M16)."""
    at = ZOOMS.index(zoom_percent(store))
    if how.isdigit() and int(how) in ZOOMS:
        new = int(how)
    elif how == "in":
        new = ZOOMS[min(at + 1, len(ZOOMS) - 1)]
    elif how == "out":
        new = ZOOMS[max(at - 1, 0)]
    else:
        new = NO_ZOOM
    kept = {k: v for k, v in _saved(store).items() if k != ZOOM_KEY}
    store.write_json(FILE, kept | ({ZOOM_KEY: new} if new != NO_ZOOM else {}))
    return new


def _kept(d):
    return d if isinstance(d, dict) and "__error__" not in d else {}


def reader(store):
    """ "agent" unless the person chose "local" under Add a document."""
    value = _saved(store).get(READER_KEY)
    return value if value in READERS else READERS[0]


def set_reader(store, value):
    store.update_json(FILE, lambda d: {**_kept(d), READER_KEY: value})


def workout_app(store):
    """The workout app picked last, or "" before the first pick."""
    value = _saved(store).get(WORKOUT_KEY)
    return value if value in WORKOUT_APPS else ""


def set_workout_app(store, app):
    store.update_json(FILE, lambda d: {**_kept(d), WORKOUT_KEY: app})


def _sent(d, day):
    sent = d.get(SENT_KEY)
    marks = sent.get("plans") if isinstance(sent, dict) and sent.get("day") == day else None
    return marks if isinstance(marks, list) else []


def heavyset_sent(store, day):
    """The marks of the plans of `day` sent to HeavySet, in the order they were."""
    return _sent(_saved(store), day)


def add_heavyset_sent(store, day, mark):
    """One more plan of `day` sent; one sent already keeps its place."""

    def add(d):
        kept = _kept(d)
        marks = _sent(kept, day)
        return {**kept, SENT_KEY: {"day": day, "plans": marks if mark in marks else [*marks, mark]}}

    store.update_json(FILE, add)


def setup_done(store):
    return _saved(store).get(SETUP_KEY) is True


def finish_setup(store):
    """The first run's steps are over: the window stops offering to finish them."""
    store.update_json(FILE, lambda d: {**(d if isinstance(d, dict) and "__error__" not in d else {}), SETUP_KEY: True})
