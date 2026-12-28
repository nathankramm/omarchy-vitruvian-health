"""Who may run each verb from an agent's run (round 70). An agent Vitruvian opened carries "Vitruvian request <id>." in
its prompt, and so in every command it runs: there it may run only what its job needs and what writes nothing. Every
other write is the person's alone, in the window or a terminal."""

from . import cli, launch, runs

# what an agent's job runs, each writing only its job's own file: the plan brief and the plan's check (Make a plan, and
# Ask your agent when the person asks for a new plan), a document's check (Add a document), the ask brief
AGENT = frozenset({"plan-brief", "plan-check", "proposal-check", "ask-brief"})
# Ask your agent's one write, after the person's yes in its chat; it checks the run is the open Ask's itself
ASK = frozenset({"ask-set-days"})
# what writes nothing of the record, the setup or the settings: anyone may run these
READ = frozenset(
    {
        "card",
        "theme",
        "open-folder",
        "readers",
        "backups",
        "ask-confirm",
        "coach-confirm",
        "add-ask",
        "add-ask-check",
        "agent-step",
        "plan-liftosaur",
        "plan-heavyset",
        "plan-apps",
        "ask-values",
        "ask-weekly",
        "ask-change",
    }
)
# the person's, refused in an agent's run by the verb itself, in its own words
OWN_WORDS = frozenset(
    {"approve", "drop", "fix-row", "date-order", "coach", "ask", "local-model-stop", "setup-undo", "setup-keep"}
)
# everything else writes the record, the setup or the settings, starts a job, or puts something on the clipboard
# (Copy for your agent, Copy link, Copy program text: the marketplace review of #18936 at 3cd398b; Copy plan, round
# 80): the person's alone
PERSON = frozenset(
    {
        "add",
        "add-many",
        "add-text",
        "add-stop",
        "agent-test",
        "backup",
        "checkin-draft",
        "checkin-save",
        "coach-reset",
        "delete-all",
        "details-save",
        "export-copy",
        "export-pdf",
        "forget",
        "import-apple-health",
        "import-health-auto-export",
        "import-health-connect",
        "import-stop",
        "import-whoop",
        "intake-dismiss",
        "notice-close",
        # started by Add a document beside the local model's read, never by an agent
        "local-watch",
        "log-weight",
        # the app picked under Export to workout app, in the settings (round 80)
        "plan-app-set",
        "plan-heavyset-copy",
        # a code the window showed: which plans were sent, in the settings (round 80h)
        "plan-heavyset-sent",
        "plan-liftosaur-copy",
        "plan-pdf",
        "profile-save",
        "reader-set",
        "restore",
        "restore-backup",
        "setup-finished",
        "setup-remove",
        "undo",
        "view-doc",
        "zoom",
    }
)
CLASSES = {"agent": AGENT, "ask": ASK, "read": READ, "own words": OWN_WORDS, "person": PERSON}

PERSON_ONLY = "Only you can do this, in Vitruvian's window. Your agent can't."


def refused(verb):
    """The refusal a verb of the person's gets from an agent's run, or None."""
    if verb in PERSON and runs.under(launch.REQUEST_MARK):
        return cli.refuse(PERSON_ONLY)
    return None
