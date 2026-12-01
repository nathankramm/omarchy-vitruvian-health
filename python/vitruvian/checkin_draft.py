"""The check-in kept outside the window (round 36, H1): its draft on disk while it runs, the save when it is left,
and what that save did, for the window's next opening. Omarchy unloads the window the moment it hides, so nothing
the window holds outlives a close; this file and the engine's own process do."""

import datetime as dt

from . import checkin, prefs, units

DRAFT = "checkin-draft.json"
# the ids already left: a stale draft is never saved twice (a window reopened while its last close still saves)
LEFT_KEPT = 8
NOT_SAVED = "The check-in was not saved. Start check-in to try again."
SO_FAR = "Your check-in so far is saved."
NOT_SAVED_YET = "The check-in was not saved."
# a reading restored from an earlier day's check-in, said beside its box: it is saved under that day (round 44, F7)
TAKEN_ON = "Taken on {}: it is saved under that day."


def read(st):
    """The file as written, or None (missing, unreadable or the wrong shape)."""
    obj = st.read_json(DRAFT)
    if not isinstance(obj, dict) or "__error__" in obj:
        return None
    return obj


def for_card(st, today, sysname):
    """The card's `checkin_draft` and `window_notice` (schema 81), the draft with the day each reading taken on an
    earlier day is saved under (schema 98)."""
    obj = read(st) or {}
    draft = obj.get("draft") if obj.get("state") in ("open", "kept") else None
    kept = None
    if isinstance(draft, dict):
        days = taken_on(obj, today, sysname)
        kept = {"id": str(obj.get("id", "")), "state": obj["state"], "draft": draft, "taken_on": days}
    notice = obj.get("notice")
    shown = notice if isinstance(notice, dict) and isinstance(notice.get("text"), str) else None
    return kept, shown


def taken_on(obj, today, sysname):
    """{site: "Taken on Oct 15: it is saved under that day."} for each reading of the draft on disk taken on an earlier
    day, which keeps that day however it is confirmed or fixed (round 44, F7)."""
    draft = obj.get("draft") if isinstance(obj.get("draft"), dict) else {}
    if obj.get("state") == "kept":
        carried = _carried(draft, today)
    else:
        carried = draft.get("carried") if isinstance(draft.get("carried"), dict) else {}
    out = {}
    for mid, was in carried.items():
        day = _day(was.get("day"), today) if isinstance(was, dict) else None
        if day and day != today.isoformat():
            out[mid] = TAKEN_ON.format(units.date_text(day, sysname, today))
    return out


def _values(draft):
    values = dict(draft.get("values") or {})
    values.update(draft.get("pending") or {})
    return values


def _labels(draft):
    return {s.get("id"): s.get("label") for s in draft.get("sites") or [] if isinstance(s, dict)}


def _notice_text(draft, values, saved, reasons):
    """What a leave saved, and each reading it couldn't, with why: it waits for Start check-in (round 38, B-6, G-7: a
    reading to confirm, or a mistyped one, was dropped under "so far is saved"). With nothing saved each is named too
    (round 40, H1: a reading left at its question said only "not saved")."""
    missed = [mid for mid in values if mid not in saved]
    if not saved and not any(reasons.get(mid) for mid in missed):
        return NOT_SAVED
    if not missed:
        return SO_FAR
    labels = _labels(draft)
    said = [f"{labels.get(mid) or mid} waits for you{_why(reasons.get(mid))}" for mid in missed]
    head = SO_FAR if saved else NOT_SAVED_YET
    return f"{head} {' '.join(said)} Start check-in to confirm or fix {'them' if len(missed) > 1 else 'it'}."


def _why(reason):
    """ ". Last reading was 176 lb on Oct 1." from the check's own reason; "." with none."""
    if not isinstance(reason, str) or not reason.strip():
        return "."
    reason = reason.strip()
    return f". {reason}" if reason.endswith((".", "?")) else f". {reason}."


def without(draft, saved):
    """The draft less the sites `saved` names: a later leave or Start check-in finds only what still waits, and never
    saves a site twice. The check-in reopens at the site it was on, or the first left."""
    gone = set(saved)
    sites = [s for s in draft.get("sites") or [] if not (isinstance(s, dict) and s.get("id") in gone)]
    ids = [s.get("id") for s in sites if isinstance(s, dict)]
    current = _site_at(draft)
    kept = {
        **draft,
        "values": {k: v for k, v in (draft.get("values") or {}).items() if k not in gone},
        "pending": {k: v for k, v in (draft.get("pending") or {}).items() if k not in gone},
        "sites": sites,
        "returnTo": -1,
    }
    if isinstance(draft.get("skipped"), dict):
        kept["skipped"] = {k: v for k, v in draft["skipped"].items() if k not in gone}
    if isinstance(draft.get("confirm"), list):
        kept["confirm"] = [c for c in draft["confirm"] if isinstance(c, dict) and c.get("site") not in gone]
    if current in ids:
        kept["index"] = ids.index(current)
        return kept
    first = next((i for i, mid in enumerate(ids) if mid in kept["values"]), 0)
    blank = [""] * len(draft["typed"]) if isinstance(draft.get("typed"), list) else draft.get("typed")
    return {**kept, "index": first, "typed": blank, "needThird": False}


def _site_at(draft):
    """The id of the site the check-in was on, or None."""
    sites, index = draft.get("sites"), draft.get("index")
    if not isinstance(sites, list) or not isinstance(index, int) or isinstance(index, bool):
        return None
    if not 0 <= index < len(sites) or not isinstance(sites[index], dict):
        return None
    return sites[index].get("id")


def _next_notice_id(obj):
    """Never an id the window has shown already: the count only grows, though a shown notice goes."""
    count = obj.get("notices")
    return count + 1 if isinstance(count, int) and count >= 0 else 1


def _day(value, today):
    """An ISO day no later than today, or None."""
    if not isinstance(value, str):
        return None
    try:
        day = dt.date.fromisoformat(value)
    except ValueError:
        return None
    return value if day <= today else None


def by_day(values, base, carried, today):
    """{day: values}: a value carried from an earlier day's draft keeps that day, confirmed or fixed, the rest take
    `base` (round 40, M3: a waist kept on Oct 15 and continued on Nov 20 was saved as Nov 20's; round 44, F7: fixed on
    Nov 20, it was too). The window says the day beside its box (`taken_on`)."""
    carried = carried if isinstance(carried, dict) else {}
    groups = {}
    for mid, spec in values.items():
        was = carried.get(mid)
        kept = _day(was.get("day"), today) if isinstance(was, dict) else None
        groups.setdefault(kept or base, {})[mid] = spec
    return groups


def _carried(draft, today):
    """What a draft kept from an earlier day brings into the check-in that continues it: each value with its day."""
    prior = draft.get("carried") if isinstance(draft.get("carried"), dict) else {}
    day = _day(draft.get("day"), today)
    out = {}
    for mid, spec in _values(draft).items():
        was = prior.get(mid)
        if isinstance(was, dict) and _day(was.get("day"), today):
            out[mid] = {"spec": spec, "day": was["day"]}
        elif day:
            out[mid] = {"spec": spec, "day": day}
    return out


def evaluate_days(ctx, payload, groups):
    """checkin.evaluate for each day's values: ([evaluation, …], error)."""
    from . import card  # card reads this module for its own fields

    entries, _ = ctx.store.read_index()
    record = card.Record(entries, ctx.today)
    out = []
    for day, values in sorted(groups.items()):
        one = {**payload, "values": values}
        if day != ctx.today.isoformat():
            one["date"] = day
        evaluation, error = checkin.evaluate(one, record, ctx.sys, ctx.today)
        if error:
            return [], error
        out.append(evaluation)
    return out, None


def own_day(st, draft_id, today):
    """The day the draft on disk under this id was taken, or today: the window's save and a leave date it alike."""
    obj = read(st) or {}
    draft = obj.get("draft") if obj.get("id") == draft_id and isinstance(obj.get("draft"), dict) else {}
    return _day(draft.get("day"), today) or today.isoformat()


def window_groups(st, draft_id, values, base, today):
    """The days a window's own save writes under: those its draft on disk carried from an earlier day."""
    obj = read(st) or {}
    draft = obj.get("draft") if obj.get("id") == draft_id and isinstance(obj.get("draft"), dict) else {}
    return by_day(values, base, draft.get("carried"), today)


def _saved_under(st, draft_id):
    """{metric: the latest entry the index holds under this draft's id}."""
    if not draft_id:
        return {}
    entries, _ = st.read_index()
    return {e["metric"]: e for e in entries if e.get("draft") == draft_id and isinstance(e.get("metric"), str)}


def _same_reading(entry, mid, spec, sysname):
    """The entry is this exact reading: its readings as typed and its unit (round 44, F5)."""
    typed = checkin.as_typed(mid, spec, sysname)
    orig = entry.get("orig") if isinstance(entry.get("orig"), dict) else {}
    return typed is not None and (orig.get("readings"), orig.get("unit")) == typed


def _save(ctx, draft, draft_id=None):
    """Every value of the draft that passes, appended; the caller holds the lock. The metric ids saved. A leave cut
    between its two writes left its draft open, and the next saved it all again (round 40, B-5): each value is saved
    under the draft's id, and that exact reading already there counts as saved; a site corrected since is saved again,
    or waits (round 44, F5: a waist saved by a partial save, then fixed from the side list, was dropped by a tab)."""
    values = _values(draft)
    if not values:
        return values, [], {}
    before = _saved_under(ctx.store, draft_id)
    done = {mid for mid, spec in values.items() if mid in before and _same_reading(before[mid], mid, spec, ctx.sys)}
    values_left = {mid: spec for mid, spec in values.items() if mid not in done}
    # under the day it was taken, never the day a later window found it (round 38, M21: a draft kept on Oct 30 was
    # saved as Nov 19's weight), and a value carried from an earlier draft under that one's (round 40, M3)
    base = _day(draft.get("day"), ctx.today) or ctx.today.isoformat()
    groups = by_day(values_left, base, draft.get("carried"), ctx.today)
    evaluations, error = evaluate_days(ctx, {"confirm": draft.get("confirm") or []}, groups)
    if error:
        return values, sorted(done), {}
    source = draft.get("source") if draft.get("source") in checkin.CHECKIN_SOURCES else "checkin"
    new = [e for evaluation in evaluations for e in checkin.entries_for(evaluation, source, ctx.now)]
    for e in new if draft_id else []:
        e["draft"] = draft_id
    ctx.store.append_index(new, held=True)
    prefs.forget_test_choices(ctx.store)
    reasons = {mid: res.get("reason") for evaluation in evaluations for mid, res in evaluation["results"].items()}
    return values, [e["metric"] for e in new] + sorted(done), reasons


def keep(ctx, draft_id, draft):
    """The draft as it stands, written while the check-in runs: a shell that dies mid check-in loses nothing."""
    with ctx.store.locked():
        obj = read(ctx.store) or {}
        if draft_id in obj.get("left", []):
            return False
        earlier = obj.get("draft") if isinstance(obj.get("draft"), dict) else {}
        if obj.get("id") == draft_id:
            day, carried = earlier.get("day"), earlier.get("carried")
        else:
            # a check-in that continues one kept from another day: what it kept keeps that day (round 40, M3)
            day, carried = None, _carried(earlier, ctx.today) if obj.get("state") == "kept" else None
        own = {k: v for k, v in draft.items() if k not in ("day", "carried")}
        own["day"] = day or ctx.today.isoformat()
        if carried:
            own["carried"] = carried
        obj.update(id=draft_id, state="open", draft=own)
        ctx.store.write_json(DRAFT, obj)
        return True


def leave(ctx, draft_id, draft=None):
    """The check-in left by a tab or a close: what it holds is saved, as Esc saves it, and the notice says what was.
    With no draft given, the one on disk under `draft_id` is left (a window that died with it). Nothing is ever
    saved twice under one id."""
    with ctx.store.locked():
        obj = read(ctx.store) or {}
        left = [i for i in obj.get("left", []) if isinstance(i, str)]
        if draft_id in left:
            return {"ok": True, "skipped": True}
        if draft is None:
            if obj.get("id") != draft_id or obj.get("state") != "open" or not isinstance(obj.get("draft"), dict):
                return {"ok": True, "skipped": True}
            draft = obj["draft"]
        elif obj.get("id") == draft_id and isinstance(obj.get("draft"), dict):
            # the window's draft, with the days the engine kept for it: its own and what it carried (round 40, M3)
            own = {k: v for k, v in draft.items() if k not in ("day", "carried")}
            draft = {**own, **{k: obj["draft"][k] for k in ("day", "carried") if k in obj["draft"]}}
        else:
            draft = {k: v for k, v in draft.items() if k not in ("day", "carried")}
        # what is kept for Start check-in keeps the day it was taken
        draft.setdefault("day", ctx.today.isoformat())
        values, saved, reasons = _save(ctx, draft, draft_id)
        out = {"id": draft_id, "state": "left", "draft": None, "left": (left + [draft_id])[-LEFT_KEPT:]}
        out["notices"] = obj.get("notices", 0)
        if values:
            text = _notice_text(draft, values, saved, reasons)
            waits = [mid for mid in values if mid not in saved]
            out["notices"] = _next_notice_id(obj)
            out["notice"] = {"id": out["notices"], "text": text, "good": bool(saved) and not waits}
            if waits:
                # what still waits is kept for Start check-in, the saved sites out of it (round 38, B-6)
                out.update(state="kept", draft=without(draft, saved))
        elif obj.get("notice"):
            out["notice"] = obj["notice"]
        ctx.store.write_json(DRAFT, out)
        return {"ok": True, "saved": saved, "notice": out.get("notice")}


def saved(st, draft_id):
    """A check-in saved whole in the window: its draft on disk goes, and its id is let go for good, whether or not its
    keep has written yet. The window starts the last reading's keep and the save in one turn, and either may take the
    lock first: saved first, a check-in of one reading had no draft to let go, its keep then opened one, and the next
    shell said "Your check-in so far is saved." again (round 56, item 18). Both orders now leave the same record; a
    draft of another id stays. The caller holds the lock."""
    obj = read(st) or {}
    if obj.get("id") == draft_id or obj.get("state") not in ("open", "kept"):
        obj.update(id=draft_id, state="left", draft=None)
    obj["left"] = ([i for i in obj.get("left", []) if i != draft_id] + [draft_id])[-LEFT_KEPT:]
    st.write_json(DRAFT, obj)


def saved_some(st, draft_id, metrics):
    """A save in the window that wrote some sites and not others: they leave the draft on disk, so a window closed
    before the answer never has them saved again when its draft is left (round 38, B-8); the caller holds the lock."""
    obj = read(st)
    if not obj or obj.get("id") != draft_id or obj.get("state") != "open" or not isinstance(obj.get("draft"), dict):
        return
    st.write_json(DRAFT, {**obj, "draft": without(obj["draft"], metrics)})


def count_at_least(st, count):
    """After a restore: the notices' count never goes back, so no later notice reuses an id the window has shown."""
    if not isinstance(count, int) or count <= 0:
        return
    obj = read(st) or {"state": "left", "draft": None, "left": []}
    if not isinstance(obj.get("notices"), int) or obj["notices"] < count:
        obj["notices"] = count
        st.write_json(DRAFT, obj)


def seen(st, notice_id):
    """The notice shown: it goes, and the file with it when nothing else is in it."""
    with st.locked():
        obj = read(st)
        if not obj or not isinstance(obj.get("notice"), dict) or obj["notice"].get("id") != notice_id:
            return False
        obj["notice"] = None
        st.write_json(DRAFT, obj)
        return True
