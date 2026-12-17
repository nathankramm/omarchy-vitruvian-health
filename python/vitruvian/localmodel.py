"""Omarchy's local model, asked through `omarchy models` (round 64, item 3): which model a local read uses and which
computer runs it (round 75), its peak memory as Omarchy measured it, whether it runs, and Omarchy's own stop, which only
the person's click runs (round 68). Free memory is read from /proc/meminfo. Nothing here talks to the model itself, or
to a paired computer."""

import json
import os
import shutil
import subprocess

from . import launch, local_words

# what the desktop keeps free while the model reads: below it Vitruvian stops waiting for the read (round 62 froze at
# 2.6 GiB free)
FLOOR_GIB = 3
MEMINFO = "/proc/meminfo"
ASK_SECONDS = 30
STOP_SECONDS = 60
# a systemd unit's states while its server is up or coming up, as `omarchy models status --json` names them
RUNNING = ("active", "activating", "reloading")
# the kind of model that reads text: Omarchy lists image and music models too
KIND = "text"


def command(env, name):
    """`omarchy` or `pi` as found on the PATH, or None. Under a test (launch.dry) only in
    VITRUVIAN_MODELS_BIN, the stand-ins' folder: no test ever asks, starts or stops the real local model."""
    if launch.dry(env):
        return shutil.which(name, path=env.get("VITRUVIAN_MODELS_BIN") or "")
    return shutil.which(name, path=env.get("PATH"))


def omarchy(env, *args, seconds=ASK_SECONDS):
    """`omarchy <args>`'s JSON answer, or None: not there, failed, slower than `seconds`, or not JSON."""
    found = command(env, "omarchy")
    if found is None:
        return None
    try:
        done = subprocess.run(
            [found, *args],
            capture_output=True,
            text=True,
            timeout=seconds,
            env=dict(env),
            stdin=subprocess.DEVNULL,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if done.returncode != 0:
        return None
    try:
        return json.loads(done.stdout)
    except ValueError:
        return None


def pin_file(env):
    """Where Omarchy keeps the model its "local" default pins, or "": under a test only VITRUVIAN_LOCAL_MODEL_FILE, as
    the agent's file is VITRUVIAN_AGENT_FILE."""
    path = env.get("VITRUVIAN_LOCAL_MODEL_FILE") or ""
    if not path and not launch.dry(env):
        path = os.path.join(env.get("HOME") or "", ".config", "omarchy", "defaults", "local-model")
    return path


def pinned(env):
    """The model Omarchy's "local" default pins, as omarchy-agent reads it, or "": a model on this computer by its
    recipe, a paired computer's as "host/recipe". One that names half of that pair names nothing."""
    path = pin_file(env)
    if not path:
        return ""
    try:
        with open(path, encoding="utf-8") as f:
            want = f.readline().strip()
    except (OSError, UnicodeDecodeError):
        return ""
    there, slash, recipe = want.partition("/")
    return "" if slash and not (there and recipe) else want


def opened(env):
    """(id, name) of the model Omarchy's "local" default opens, worked out as omarchy-agent and omarchy-agent-resume do:
    the one pinned, a paired computer's ("host/recipe") or one set up here, else the one started last; ("", "") with
    neither. Read with the agent's own line, so a pin changed a moment later opens no other (round 74)."""
    want = pinned(env)
    if local_words.host(want):
        return want, _paired_name(env, want)
    status = omarchy(env, "models", "status", "--json")
    if not isinstance(status, dict):
        return "", ""
    models = status.get("models") if isinstance(status.get("models"), dict) else {}
    last = status.get("last")
    recipe = want if want in models else last if isinstance(last, str) else ""
    return recipe, name({**(models.get(recipe) or {}), "id": recipe}) if recipe else ""


def _paired_name(env, want):
    """A paired computer's model by its name in this computer's own catalog, which lists every recipe, else its recipe.
    Nothing is asked of that computer."""
    recipe = want.partition("/")[2]
    rows = omarchy(env, "models", "list", "--json")
    known = [r for r in rows if isinstance(r, dict) and r.get("id") == recipe] if isinstance(rows, list) else []
    return name(known[0] if known else {"id": recipe})


def _installed(rows):
    """The installed text models a list names, each with its id."""
    if not isinstance(rows, list):
        return []
    found = [r for r in rows if isinstance(r, dict) and r.get("installed") is True and r.get("kind", KIND) == KIND]
    return [r for r in found if isinstance(r.get("id"), str) and r["id"]]


def model(env):
    """The text model a local read uses: the one Omarchy's "local" default pins, on this computer or the paired one it
    names (round 75), else of those installed here, as `omarchy models list --json` lists them, the one running, the one
    it recommends, or the first; None without Pi or a model."""
    if command(env, "pi") is None:
        return None
    want = pinned(env)
    if local_words.host(want):
        return {"id": want, "name": _paired_name(env, want)}
    mine = _installed(omarchy(env, "models", "list", "--json"))
    for chosen in (lambda r: r["id"] == want, lambda r: r.get("active") is True, lambda r: r.get("best") is True):
        hit = next((r for r in mine if chosen(r)), None)
        if hit:
            return hit
    return mine[0] if mine else None


def peak_gib(row):
    """The model's peak memory, as Omarchy measured it for this computer, or None."""
    peak = row.get("ram_gib") if isinstance(row, dict) else None
    if isinstance(peak, bool) or not isinstance(peak, (int, float)) or peak <= 0:
        return None
    return float(peak)


def name(row):
    return str(row.get("name") or row.get("id") or "the model")


def available_gib(env):
    """MemAvailable in GiB, or None where it can't be read. VITRUVIAN_MEMINFO stands in for /proc/meminfo in a test."""
    path = env.get("VITRUVIAN_MEMINFO") or MEMINFO
    try:
        with open(path, encoding="ascii") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) / (1024 * 1024)
    except (OSError, ValueError, IndexError, UnicodeDecodeError):
        return None
    return None


def state(env, recipe, seconds=ASK_SECONDS):
    """The model's server as Omarchy says it: "active", "activating", "failed", "inactive"…; "" when it isn't listed
    or can't be read."""
    status = omarchy(env, "models", "status", "--json", seconds=seconds)
    models = status.get("models") if isinstance(status, dict) else None
    found = models.get(recipe) if isinstance(models, dict) else None
    return str(found.get("unit") or "") if isinstance(found, dict) else ""


def running(env, recipe, seconds=ASK_SECONDS):
    return state(env, recipe, seconds) in RUNNING


def stop(env, recipe):
    """Omarchy's own stop for the model, never a signal of Vitruvian's: run only when the person clicks Stop the local
    model (round 68). True when it answered yes."""
    found = command(env, "omarchy")
    if found is None:
        return False
    try:
        done = subprocess.run(
            [found, "models", "stop", recipe],
            capture_output=True,
            timeout=STOP_SECONDS,
            env=dict(env),
            stdin=subprocess.DEVNULL,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return done.returncode == 0


def gb_up(gib):
    """A size the window says it needs: whole gigabytes, rounded up."""
    whole = int(gib)
    return whole if whole == gib else whole + 1


def gb_down(gib):
    """A size the window says is free: whole gigabytes, rounded down, so it never says more than there is."""
    return int(gib)
