"""The person's own Downloads and Documents (round 29, round 24 F10): a desktop in another language, or one moved,
names them in user-dirs.dirs, which xdg-user-dirs writes."""

import os
import re

USUAL = {"DOWNLOAD": "Downloads", "DOCUMENTS": "Documents"}
LINE = re.compile(r'^\s*XDG_([A-Z]+)_DIR\s*=\s*"(.*)"\s*$')


def user_dir(env, kind):
    """The folder user-dirs.dirs names for `kind` ("DOWNLOAD", "DOCUMENTS"), else ~/Downloads or ~/Documents. A
    value that is $HOME alone turns the folder off, so the usual name stands."""
    home = env.get("HOME") or os.path.expanduser("~")
    config = env.get("XDG_CONFIG_HOME") or os.path.join(home, ".config")
    usual = os.path.join(home, USUAL[kind])
    try:
        with open(os.path.join(config, "user-dirs.dirs"), encoding="utf-8") as f:
            lines = f.read().splitlines()
    except (OSError, UnicodeDecodeError):
        return usual
    for line in lines:
        m = LINE.match(line)
        if not m or m.group(1) != kind:
            continue
        value = m.group(2)
        if value.startswith("$HOME"):
            value = home + value[len("$HOME") :]
        if not os.path.isabs(value) or os.path.normpath(value) == os.path.normpath(home):
            return usual
        return value
    return usual
