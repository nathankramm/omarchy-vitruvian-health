"""The person's own Downloads and Documents (round 29, round 24 F10): a desktop in another language, or one moved,
names them in user-dirs.dirs, which xdg-user-dirs writes."""

import os
import pwd
import re

USUAL = {"DOWNLOAD": "Downloads", "DOCUMENTS": "Documents"}
LINE = re.compile(r'^\s*XDG_([A-Z]+)_DIR\s*=\s*"(.*)"\s*$')


def downloads(env):
    """The person's Downloads: VITRUVIAN_DOWNLOADS, else as user-dirs.dirs names it."""
    return user_dir(env, "DOWNLOAD", env.get("VITRUVIAN_DOWNLOADS") or "")


def user_dir(env, kind, given=""):
    """`given`, else the folder user-dirs.dirs names for `kind` ("DOWNLOAD", "DOCUMENTS"), else ~/Downloads or
    ~/Documents. A run on a scratch record (VITRUVIAN_HOME set: a test, a bench, a check by hand) never takes the
    person's own: rounds 54 and 55 listed names from the real ~/Downloads, one through recent-docs run with only
    VITRUVIAN_HOME set (round 56, item 20). It takes the record's own downloads/ or documents/ instead."""
    scratch = bool(env.get("VITRUVIAN_HOME"))
    # the account's own HOME: its user-dirs.dirs, never read here, may name the person's folder anywhere
    if scratch and not given and _same(env.get("HOME") or account_home(), account_home()):
        return _scratch_dir(env, kind)
    folder = given or _named(env, kind)
    if scratch and _inside(folder, os.path.join(account_home(), USUAL[kind])):
        return _scratch_dir(env, kind)
    return folder


def account_home():
    """The account's home folder as the system names it, whatever HOME says."""
    try:
        return pwd.getpwuid(os.getuid()).pw_dir
    except KeyError:
        return os.path.expanduser("~")


def _same(a, b):
    return os.path.realpath(a) == os.path.realpath(b)


def _inside(path, folder):
    path, folder = os.path.realpath(path), os.path.realpath(folder)
    return path == folder or path.startswith(folder + os.sep)


def _scratch_dir(env, kind):
    return os.path.join(env["VITRUVIAN_HOME"], USUAL[kind].lower())


def _named(env, kind):
    """The folder user-dirs.dirs names for `kind`, else the usual one. A value that is $HOME alone turns the folder
    off, so the usual name stands."""
    home = env.get("HOME") or os.path.expanduser("~")
    config = env.get("XDG_CONFIG_HOME") or os.path.join(home, ".config")
    usual = os.path.join(home, USUAL[kind])
    # a session that sets XDG_DOWNLOAD_DIR itself names its folder first, as the file's own line would (round 78)
    given = _folder(env.get(f"XDG_{kind}_DIR") or "", home)
    if given:
        return given
    try:
        with open(os.path.join(config, "user-dirs.dirs"), encoding="utf-8") as f:
            lines = f.read().splitlines()
    except (OSError, UnicodeDecodeError):
        return usual
    for line in lines:
        m = LINE.match(line)
        if not m or m.group(1) != kind:
            continue
        return _folder(m.group(2), home) or usual
    return usual


def _folder(value, home):
    """A folder as user-dirs.dirs writes it, "$HOME/…" or a whole path; "" where it names none or $HOME alone."""
    if value.startswith("$HOME"):
        value = home + value[len("$HOME") :]
    if not os.path.isabs(value) or os.path.normpath(value) == os.path.normpath(home):
        return ""
    return value
