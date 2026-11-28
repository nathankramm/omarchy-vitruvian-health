"""The colors Vitruvian paints from the theme's colors.toml (§4.4, §9.1, D22, D204).

Commons.Color has no warning color, so the engine reads `yellow` (Kanso's
approach) and nudges it to 4.5:1 against the theme background (3:1 until round 29: it
paints words, which on a light theme fell short), toward white on a dark theme and
black on a light one. Every other color Vitruvian paints from the
theme gets the same nudge, and only where the theme's own falls short: words a
person reads clear 4.5:1, a box's hint and a box's edge 3:1 (D204)."""

import os
import re
import tomllib

FALLBACK_YELLOW = "#f0e442"  # Okabe-Ito yellow
# Commons/Color.qml's own colors, for a theme that names none
DEFAULTS = {"foreground": "#cacccc", "background": "#101315", "accent": "#cacccc", "urgent": "#a55555"}
FALLBACK_BACKGROUND = DEFAULTS["background"]
MIN_RATIO = 3.0  # a box's hint, a box's edge
TEXT_RATIO = 4.5  # words a person reads: the attention yellow (round 29, review F9), a link, a button's label
# a color alone tells words apart only at 3:1 from the text around them (WCAG 2.2 technique G183); short of it, and with
# no hue of its own, the attention color reads as the text (round 30, F-5: Solitude, Vantablack, White)
APART_RATIO = 3.0
# dim text, as the window paints it: the text at this opacity (VText, VLink)
DIM_OPACITY = 0.7
# "no hue of its own": its red, green and blue within 5 % of one another, D22's own step
GRAY_SPREAD = 0.05
HINT_ALPHA = 0.45  # a box's hint is the theme's text at 45 % (VField, VTextBox)
# Commons/Style.qml's own [controls] alphas, for a shell.toml that names none
BORDER_ALPHA = 0.4
TINT_ALPHA = 0.08
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
HEX_START = re.compile(r"^#[0-9a-fA-F]{6}")


def theme_dir(env):
    if env.get("VITRUVIAN_THEME_DIR"):
        return env["VITRUVIAN_THEME_DIR"]
    home = env.get("HOME") or os.path.expanduser("~")
    return os.path.join(home, ".local", "state", "omarchy", "current", "theme")


def watch_paths(env):
    """What to watch for a theme change: the theme's colors.toml for an edit in place,
    and theme.generation beside the theme folder for a switch, which replaces the whole
    folder (omarchy-theme-set) and so ends any watch inside it (D77)."""
    folder = theme_dir(env)
    return {
        "colors": os.path.join(folder, "colors.toml"),
        "generation": os.path.join(os.path.dirname(os.path.normpath(folder)), "theme.generation"),
    }


def _rgb(h):
    return tuple(int(h[i : i + 2], 16) for i in (1, 3, 5))


def _lum(h):
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (lin(c) for c in _rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = _lum(a), _lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _mix(a, b, t):
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(_rgb(a), _rgb(b), strict=True))


def _over(color, surface, alpha):
    """`color` at `alpha` on `surface`, as the window paints it."""
    return _mix(surface, color, alpha)


def _lift(color, target, need, *surfaces):
    """`color` mixed toward `target` in 5 % steps until it clears `need` against every surface (D22)."""
    out = color
    for step in range(1, 21):
        if all(contrast(out, s) >= need for s in surfaces):
            break
        out = _mix(color, target, step / 20)
    return out


def _read_toml(path):
    try:
        with open(path, "rb") as f:
            return tomllib.load(f)
    except (OSError, tomllib.TOMLDecodeError):
        return {}


def read_colors(env):
    return _read_toml(os.path.join(theme_dir(env), "colors.toml"))


def _hex(value):
    match = HEX_START.match(str(value or ""))
    return match.group(0) if match else None


def base(colors):
    """The shell's four colors, read as Commons/Color.qml reads them: color0, color7 and color4 stand in for
    a missing background, foreground and accent, and urgent is the file's last red or color1."""
    found = {key: _hex(value) for key, value in colors.items() if _hex(value)}
    urgent = DEFAULTS["urgent"]
    for key, value in found.items():
        if key in ("red", "color1"):
            urgent = value
    return {
        "foreground": found.get("foreground") or found.get("color7") or DEFAULTS["foreground"],
        "background": found.get("background") or found.get("color0") or DEFAULTS["background"],
        "accent": found.get("accent") or found.get("color4") or DEFAULTS["accent"],
        "urgent": urgent,
    }


def _toward(colors, background):
    """White on a dark theme, black on a light one (D22)."""
    mode = colors.get("mode") if colors.get("mode") in ("light", "dark") else None
    dark = mode == "dark" if mode else _lum(background) < 0.5
    return "#ffffff" if dark else "#000000"


def six_digits(value, fallback):
    """A theme color as #rrggbb: an 8-digit one's alpha set aside (round 24, F14: "#f5f5f5ff" read as no background,
    and the attention yellow was held to a dark default, 1.40:1 on the light one)."""
    return str(value)[:7] if HEX_START.match(str(value or "")) else fallback


def _gray(h):
    rgb = _rgb(h)
    return (max(rgb) - min(rgb)) / 255 <= GRAY_SPREAD


def attention(env):
    """The attention yellow, and `attention_cue`: true where the theme's own yellow reads as its text (a gray theme), so
    the window sets those words in bold too and they still stand apart; the theme's colors stay its own (D204)."""
    colors = read_colors(env)
    # a theme of color0–color15 alone: its color3 is the yellow and its color0 the background, as base() reads the
    # shell's own (round 38, F-6: a light one got the default yellow, 1.17:1 on its real background)
    yellow = six_digits(colors.get("yellow") or colors.get("color3"), FALLBACK_YELLOW)
    background = six_digits(colors.get("background") or colors.get("color0"), FALLBACK_BACKGROUND)
    target = _toward(colors, background)
    text = base(colors)["foreground"]
    # a warning is never fainter than a hint: last-horizon's yellow, a dark mauve, read 4.57:1 beside dim text's
    # 9.45:1, and every refusal looked disabled (round 40, F-2). It is lifted to the dim text's contrast
    dim = _over(text, background, DIM_OPACITY)
    want = max(TEXT_RATIO, contrast(dim, background))
    out = yellow
    for step in range(1, 21):
        if contrast(out, background) >= want:
            break
        out = _mix(yellow, target, step / 20)
    return {"attention": out, "attention_cue": _gray(out) and contrast(out, text) < APART_RATIO}


def _controls(env):
    """The theme's shell.toml [controls], whose alphas the shell's boxes and buttons paint with."""
    controls = _read_toml(os.path.join(theme_dir(env), "shell.toml")).get("controls")
    return controls if isinstance(controls, dict) else {}


def _alpha(controls, key, default):
    try:
        value = float(controls.get(key, default))
    except (TypeError, ValueError):
        return default
    return min(1.0, max(0.0, value))


def _role(token, colors):
    """A [controls] color: a hex, or one of the shell's color names; the theme's text otherwise."""
    name = str(token or "").strip().lower()
    if name == "text":
        name = "foreground"
    return _hex(token) or colors.get(name) or colors["foreground"]


def _away(label, surface, need):
    """Where a label on `surface` moves: to the end on its own side of the surface, unless only the other end
    clears `need` (a mid-tone accent)."""
    near, far = ("#000000", "#ffffff") if _lum(label) < _lum(surface) else ("#ffffff", "#000000")
    if contrast(near, surface) < need <= contrast(far, surface):
        return far
    return near


def palette(env):
    """Every color Vitruvian paints from the theme, each the theme's own wherever it clears its ratio
    against the window's background (D204): `hint` (a box's hint), `border` (a box's or button's edge),
    `link` (a link under the pointer and the selected tab's label, also on the tab's tint), `on_accent`
    (a primary button's label) and `urgent` (Delete everything's label), beside the attention yellow."""
    colors = read_colors(env)
    c = base(colors)
    fg, bg, accent = c["foreground"], c["background"], c["accent"]
    controls = _controls(env)
    target = _toward(colors, bg)
    border = _over(_role(controls.get("normal-color"), c), bg, _alpha(controls, "normal-border-alpha", BORDER_ALPHA))
    tint = _over(
        _role(controls.get("hover-cursor-color"), c), bg, _alpha(controls, "hover-cursor-fill-alpha", TINT_ALPHA)
    )
    away = _away(bg, accent, TEXT_RATIO)
    return {
        **attention(env),
        "hint": _lift(_over(fg, bg, HINT_ALPHA), target, MIN_RATIO, bg),
        "border": _lift(border, target, MIN_RATIO, bg),
        "link": _lift(accent, target, TEXT_RATIO, bg, tint),
        "on_accent": _lift(bg, away, TEXT_RATIO, accent),
        "urgent": _lift(c["urgent"], target, TEXT_RATIO, bg),
    }
