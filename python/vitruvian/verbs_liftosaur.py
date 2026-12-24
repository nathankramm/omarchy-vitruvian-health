"""Copy for Liftosaur's verbs (round 76): plan-liftosaur says the shown plan's training days as Liftosaur's program, its
link and, with --qr, the code to scan; plan-liftosaur-copy puts the link on the clipboard. They read the plan the Plan
tab shows and write nothing, and nothing leaves this computer."""

import hashlib

from . import cli, liftosaur, plan, qr, verbs_coach, verbs_export, views_plan

TITLE = "Copy for Liftosaur"
LEAD = "Your plan's training days, exactly as Liftosaur will read them:"
STEPS = "On your phone, open Liftosaur (free, no account needed) › Import from link, and paste the link."
ANDROID = "Android: with Liftosaur installed, scanning the code opens it in the app."
IPHONE = "iPhone: scanning the code opens Safari; copy the address from there and paste it into Import from link."
# Liftosaur's app decodes the link on the phone (importFromLink.ts) and keeps the program in its storage, which it
# syncs to the account when one is signed in (reducer.ts defaultOnActions, thunks.ts Thunk_sync2)
PRIVACY = (
    "Liftosaur's app reads the link on your phone and keeps the program there, and in your Liftosaur account if "
    "you're signed in. A browser that opens the link sends the training days to Liftosaur to show them. Vitruvian "
    "sends nothing itself."
)
TOO_LONG = "This plan's link is too long for a code to scan: copy the link and paste it into Import from link."
COPY = "Copy link"
# the same program as text, for Liftosaur's web editor: its Full Program mode reads it, and a signed-in save there
# reaches the phone (round 78, item 94; Liftosaur's lambda/index.ts /planner and /api/program, PushSync_notify)
COPY_TEXT = "Copy program text"
WEB = (
    "Or, with a free Liftosaur account: open liftosaur.com/planner on a computer, choose Full Program, paste the "
    "program text over what is there, and choose Add this program to your account. It appears in Liftosaur on your "
    "phone."
)
KEPT = "Your progression and habits stay in Vitruvian; Liftosaur gets the training days."
COPIED_LINK = "Copied the link."
COPIED_TEXT = "Copied the program text."
CLOSE = "Close"
NO_PLAN = "There's no plan to copy: Copy for Liftosaur sends the plan the Plan tab shows."
CHANGED = "Your plan changed since this opened, so nothing was copied. Open Copy for Liftosaur again."


def shown(ctx):
    """(plan, the tab's fields) while the Plan tab shows its Export to workout app button, else None."""
    p = plan.current(ctx.store)
    if p is None:
        return None
    v = verbs_coach.view(ctx)
    painted = views_plan.plan_view(v, views_plan.coach_block(v))
    return (p, painted) if painted.get("workout_link") else None


def fingerprint(link):
    """What the window's Copy link names, so it copies the link it showed and none other."""
    return hashlib.sha256(link.encode("ascii")).hexdigest()[:16]


def customs_line(names):
    """The exercises Liftosaur has no name for, which come in as the person's own: "" when there are none."""
    if not names:
        return ""
    if len(names) == 1:
        return f"Liftosaur has no {names[0]} built in, so it comes in as an exercise of your own."
    said = f"{', '.join(names[:-1])} or {names[-1]}"
    return f"Liftosaur has no {said} built in, so they come in as exercises of your own."


def customs_text_line(names):
    """What the program text can't bring: an exercise of the person's own, which Liftosaur's editor knows only once it
    is added there ("Unknown exercise", plannerEvaluator.ts). "" when there are none."""
    if not names:
        return ""
    if len(names) == 1:
        return f"The program text can't bring {names[0]}: add it in Liftosaur as an exercise of your own first."
    said = f"{', '.join(names[:-1])} and {names[-1]}"
    return f"The program text can't bring {said}: add them in Liftosaur as exercises of your own first."


def verb_plan_liftosaur(ctx, args):
    if args not in ([], ["--qr"]):
        return cli.refuse("usage: plan-liftosaur [--qr]")
    found = shown(ctx)
    if found is None:
        return cli.refuse(NO_PLAN)
    payload, rows = liftosaur.export(*found)
    link = liftosaur.link(payload)
    customs = list(dict.fromkeys(r["name"] for r in rows if r["custom"]))
    out = {
        "ok": True,
        "title": TITLE,
        "lead": LEAD,
        "text": liftosaur.shown_text(payload),
        "customs": customs_line(customs),
        "link": link,
        "sha": fingerprint(link),
        "steps": STEPS,
        "android": ANDROID,
        "iphone": IPHONE,
        "privacy": PRIVACY,
        "copy": COPY,
        "copy_text": COPY_TEXT,
        "web": WEB,
        "customs_text": customs_text_line(customs),
        "kept": KEPT,
        "close": CLOSE,
    }
    if args == ["--qr"]:
        grid = qr.encode(link.encode("ascii"))
        out["qr"] = None if grid is None else {"modules": len(grid) + 2 * qr.QUIET, "runs": qr.runs(grid)}
        out["too_long"] = TOO_LONG if grid is None else ""
    return out, cli.EXIT_OK


def verb_plan_liftosaur_copy(ctx, args):
    """plan-liftosaur-copy SHA [--text]: the link the window showed, or with --text the same program as text, on the
    clipboard, only while the plan still builds that link."""
    if len(args) not in (1, 2) or args[1:] not in ([], ["--text"]):
        return cli.refuse("usage: plan-liftosaur-copy SHA [--text]")
    found = shown(ctx)
    if found is None:
        return cli.refuse(NO_PLAN)
    payload = liftosaur.export(*found)[0]
    link = liftosaur.link(payload)
    if fingerprint(link) != args[0]:
        return cli.refuse(CHANGED)
    if args[1:] == ["--text"]:
        text = liftosaur.shown_text(payload)
        return _said(verbs_export.clipboard(ctx, text, {"program_text": text}), COPIED_TEXT)
    return _said(verbs_export.clipboard(ctx, link, {"link": link}), COPIED_LINK)


def _said(copied, words):
    """The copy's answer with what the window says of it."""
    out, code = copied
    return (out | {"said": words}, code) if code == cli.EXIT_OK else (out, code)


VERBS = {"plan-liftosaur": verb_plan_liftosaur, "plan-liftosaur-copy": verb_plan_liftosaur_copy}
