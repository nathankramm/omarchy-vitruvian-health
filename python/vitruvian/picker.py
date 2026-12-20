"""Choose files… on Add a document (round 78, item 106): Omarchy's own file picker, omarchy-file-select, which asks the
desktop's file chooser portal (org.freedesktop.portal.FileChooser), as Omarchy's Share menu and Tailscale send do. The
window runs it and adds what it prints, asking first as a drop does. Under a test only VITRUVIAN_AGENT_BIN's stand-in
is looked up, so no test opens a real one."""

import shutil

from . import launch

COMMAND = "omarchy-file-select"
# where Omarchy installs its commands, for a bar whose PATH doesn't name them
OMARCHY_BIN = "/usr/share/omarchy/bin"
TITLE = "Choose files to add"
NONE = "This computer has no file picker. Drop the files on this window instead."
FAILED = "The file picker didn't open. Drop the files on this window instead."


def command(env):
    """The picker's command line, several files at once under Add's own title; [] where there is none."""
    found = _found(env)
    return [found, "--title", TITLE, "--multiple"] if found else []


def _found(env):
    if launch.dry(env):
        folder = env.get(launch.STAND_INS)
        return shutil.which(COMMAND, path=folder) if folder else None
    for path in (env.get("PATH"), OMARCHY_BIN):
        found = shutil.which(COMMAND, path=path) if path else None
        if found:
            return found
    return None


def offer(env):
    """What recent-docs gives the window for Choose files…: the command, and its words where it can't run."""
    return {"picker": command(env), "no_picker": NONE, "picker_failed": FAILED}
