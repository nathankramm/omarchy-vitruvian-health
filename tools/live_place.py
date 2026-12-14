"""Where tools/live_shots.sh works and what it crops (round 65, K2 and K3), from Hyprland's own JSON on stdin: an empty
workspace to work on, the Vitruvian window's box, a popup's box on its screen, the window's centered place. It prints
only what it is asked for and never another window's title. Not shipped (tools/release-leave-out.txt).

    hyprctl workspaces -j | live_place.py free-workspace        → the lowest of 1 to 10 with no window, else exit 1
    hyprctl clients -j | live_place.py window                   → "address floating x,y wxh" of the Vitruvian window
    live_place.py popup STATUS_JSON < hyprctl monitors -j       → "x,y wxh" of the open popup, else its whole screen
    live_place.py center WIDTH HEIGHT SCREEN < monitors -j      → "x y": the window's corner, centered on SCREEN"""

import json
import sys

WORKSPACES = range(1, 11)
TITLE = "Vitruvian"


def free_workspace(spaces):
    """Hyprland lists special and scratch workspaces with no "id", or one outside 1 to 10: they are passed over."""
    busy = {w.get("id") for w in spaces if w.get("id") in WORKSPACES and w.get("windows", 0) > 0}
    return next((n for n in WORKSPACES if n not in busy), None)


def window(clients):
    """The Vitruvian window: its title, on a Quickshell surface (the class Quickshell gives its windows)."""
    for c in clients:
        if c.get("title") == TITLE and "quickshell" in str(c.get("class", "")).lower():
            (x, y), (w, h) = c["at"], c["size"]
            return f"{c['address']} {'1' if c.get('floating') else '0'} {x},{y} {w}x{h}"
    return None


def _screen(monitors, name):
    named = [m for m in monitors if m.get("name") == name]
    focused = [m for m in monitors if m.get("focused")]
    return (named or focused or monitors or [None])[0]


def _logical(m):
    scale = m.get("scale") or 1
    return m["x"], m["y"], round(m["width"] / scale), round(m["height"] / scale)


def popup(status, monitors):
    """The open popup's box: its rectangle on its screen, moved to that screen's place; its whole screen without one."""
    m = _screen(monitors, status.get("screen", ""))
    if m is None:
        return None
    mx, my, mw, mh = _logical(m)
    rect = status.get("rect") or []
    if len(rect) == 4 and rect[2] > 0 and rect[3] > 0:
        return f"{mx + rect[0]},{my + rect[1]} {rect[2]}x{rect[3]}"
    return f"{mx},{my} {mw}x{mh}"


def center(width, height, name, monitors):
    m = _screen(monitors, name)
    if m is None:
        return None
    mx, my, mw, mh = _logical(m)
    return f"{mx + max(0, (mw - width) // 2)} {my + max(0, (mh - height) // 2)}"


def main(argv):
    if not argv:
        print(__doc__, file=sys.stderr)
        return 2
    data = json.load(sys.stdin)
    if argv[0] == "free-workspace":
        got = free_workspace(data)
    elif argv[0] == "window":
        got = window(data)
    elif argv[0] == "popup" and len(argv) == 2:
        got = popup(json.loads(argv[1]), data)
    elif argv[0] == "center" and len(argv) == 4:
        got = center(int(argv[1]), int(argv[2]), argv[3], data)
    else:
        print(__doc__, file=sys.stderr)
        return 2
    if got is None:
        return 1
    print(got)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
