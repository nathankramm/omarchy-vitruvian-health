"""Export to workout app (round 80): one button on the Plan tab, and the chooser it opens. Liftosaur, then HeavySet,
always in that order; the one picked last says "Last used", kept in Vitruvian's own settings. Picking one opens its
panel: Copy for Liftosaur, or Copy for HeavySet."""

from . import cli, prefs, verbs_liftosaur

TITLE = "Export your plan's training days to your workout app"
LEAD = "Pick the app you log your workouts in."
APPS = (
    {
        "app": "liftosaur",
        "name": "Liftosaur",
        "line": "Free on iPhone, Android and the web. Scan a code or paste a link.",
        "quiet": "",
    },
    {
        "app": "heavyset",
        "name": "HeavySet",
        "line": "iPhone. Scan a code with a free Apple shortcut, then paste in HeavySet.",
        "quiet": "Importing needs HeavySet's upgrade.",
    },
)
LAST_USED = "Last used"
NOTE = "Your progression and habits stay in Vitruvian; the app gets the training days."
BACK = "\u2039 Workout apps"
CLOSE = "Close"
NO_PLAN = "There's no plan to export: Export to workout app sends the plan the Plan tab shows."


def verb_plan_apps(ctx, args):
    """The chooser's words and rows, in their fixed order, the last one picked marked."""
    if args:
        return cli.refuse("usage: plan-apps")
    if verbs_liftosaur.shown(ctx) is None:
        return cli.refuse(NO_PLAN)
    last = prefs.workout_app(ctx.store)
    rows = [row | {"last": row["app"] == last} for row in APPS]
    out = {
        "ok": True,
        "title": TITLE,
        "lead": LEAD,
        "rows": rows,
        "last_used": LAST_USED,
        "note": NOTE,
        "back": BACK,
        "close": CLOSE,
    }
    return out, cli.EXIT_OK


def verb_plan_app_set(ctx, args):
    """plan-app-set APP: the app picked, remembered for the chooser's "Last used"."""
    if len(args) != 1 or args[0] not in prefs.WORKOUT_APPS:
        return cli.refuse("usage: plan-app-set " + "|".join(prefs.WORKOUT_APPS))
    if verbs_liftosaur.shown(ctx) is None:
        return cli.refuse(NO_PLAN)
    prefs.set_workout_app(ctx.store, args[0])
    return {"ok": True, "app": args[0]}, cli.EXIT_OK


VERBS = {"plan-apps": verb_plan_apps, "plan-app-set": verb_plan_app_set}
