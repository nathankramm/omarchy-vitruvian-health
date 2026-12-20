"""What the Add and plan phases add to the card."""

from . import (
    activity,
    ask_setup,
    checkin,
    details,
    intake,
    jobs,
    local_offer,
    prefs,
    verbs_coach,
    views_add,
    views_bar,
    views_plan,
)


def gather(ctx):
    """Facts the bar state needs before the card is built."""
    # a plan whose agent run is gone waits for nothing: the window stops asking (round 23)
    coaching = jobs.plan_writing(ctx.store)
    out = {"importing": jobs.importing(ctx.store), "coaching": coaching, "adding": jobs.adding(ctx.store)}
    # the bar's figure pulses while anything runs (round 26; D119 pulsed for an import only)
    out["running"] = out["importing"] or out["coaching"] or out["adding"]
    if ctx.store.has("proposal.json") and not jobs.stopped(ctx.store):
        out["held_count"] = 1
    return out


def decorate(ctx, built, v, extra):
    """Adds Health, Records and the values that wait on its lines, Plan, the import status and the notes."""
    built["health"] = views_add.health_view(v)
    built["records"] = views_add.records_view(v)
    built["held"] = views_add.held(v)
    # "Added 7 values from your Oct 17 lab report · 1 to check · Undo" (D168, round 64)
    built["intake"] = intake.banner(v, built["held"])
    if built["held"] is not None:
        # what waits to be checked comes after the index (D119)
        built["quick"]["lines"].append({"text": views_bar.extras_count(built["held"]), "attention": True})
    built["import"] = jobs.import_status(ctx.store)
    # the local model still running after a local read, with the person's way to stop it (round 68)
    built["local_model"] = local_offer.offer(ctx)
    built["job_notice"], built["job_notice_id"] = local_offer.job_notice(ctx, built["local_model"])
    # Ask your agent changed the training days after the person's yes: the line with Undo, on every tab (round 70)
    built["setup_change"] = ask_setup.line(ctx.store)
    if built["body"] is not None:
        built["body"]["notes"] += views_add.line_text(views_add.health_lines(v), "weight_loss")
    coach = views_plan.coach_block(v)
    built["coach"] = coach
    built["plan"] = views_plan.plan_view(v, coach)
    built["onboarding"]["agent_test"] = verbs_coach.agent_test_state(ctx.store)
    built["onboarding"].update(verbs_coach.agent_step(ctx))
    built["onboarding"]["resume"] = setup_left(v, built["onboarding"])
    built["waiting"] = waiting(ctx, built, extra)
    # one line for whatever runs (round 26)
    built["activity"] = activity.line(v, built, extra)
    built["dropdown"] = views_bar.dropdown(built, v)
    built["menu"] = views_bar.menu(built)
    return built


# what the first run and check-ins write: the height from onboarding or Your details, and the tape and weight
SETUP_SOURCES = (*checkin.CHECKIN_SOURCES, details.SOURCE)
FINISH_SETUP = {"text": "Setup isn't finished: your agent and your health data.", "link": "Finish setup ›"}


def setup_left(v, facts):
    """The first run's steps after the check-in, left when the window closed at "Your first check-in" or later: a
    line on Body that goes back to them (round 35, G-4: the window opened on Body and nothing led back, so the agent's
    one explanation and Test it were lost). Never once the last step was reached, an agent tested, or anything added
    beyond the setup and check-ins (a record from before the line knew no last step)."""
    # a height without a birth year counts: closing at the birth-year step left everything after it (round 38, M22)
    if not facts["has_height"] or prefs.setup_done(v.store):
        return None
    if facts["agent_test"] != "none" or any(e.get("source") not in SETUP_SOURCES for e in v.record.all):
        return None
    return FINISH_SETUP


def waiting(ctx, built, extra):
    """Which jobs still wait for their result (D112): the window and the bar re-read the
    card every 2 s while theirs does. The bar's face shows only the highest state, so
    these are separate."""
    return {
        "agent_test": built["onboarding"]["agent_test"] == "waiting",
        "add": jobs.adding(ctx.store),
        "import": bool(extra.get("importing")),
        "coach": bool(extra.get("coaching")),
    }
