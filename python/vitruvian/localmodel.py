"""Omarchy's local model, asked through `omarchy models` (round 64, item 3): which installed model a local read uses,
its peak memory as Omarchy measured it, whether it runs, and Omarchy's own stop, which only the person's click runs
(round 68). Free memory is read from /proc/meminfo. Nothing here talks to the model itself."""

import json
import os
import shutil
import subprocess

from . import launch

# what the desktop keeps free while the model reads: below it Vitruvian stops waiting for the read (round 62 froze at
# 2.6 GiB free)
FLOOR_GIB = 3
MEMINFO = "/proc/meminfo"
ASK_SECONDS = 30
STOP_SECONDS = 60
# a systemd unit's states while its server is up or coming up, as `omarchy models status --json` names them
RUNNING = ("active", "activating", "reloading")
LABEL = "Local model on this computer"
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


def pinned(env):
    """The model Omarchy's "local" default pins, as omarchy-agent reads it, or "". Under a test only
    VITRUVIAN_LOCAL_MODEL_FILE, as the agent's file is VITRUVIAN_AGENT_FILE."""
    path = env.get("VITRUVIAN_LOCAL_MODEL_FILE") or ""
    if not path and not launch.dry(env):
        path = os.path.join(env.get("HOME") or "", ".config", "omarchy", "defaults", "local-model")
    if not path:
        return ""
    try:
        with open(path, encoding="utf-8") as f:
            return f.readline().strip()
    except (OSError, UnicodeDecodeError):
        return ""


def opened(env):
    """The model Omarchy's "local" default opens, worked out as omarchy-agent and omarchy-agent-resume do: the one
    pinned, a paired computer's ("host/recipe") or one set up here, else the one started last; "" with neither. Read
    with the agent's own line, so a pin changed a moment later opens no other (round 74)."""
    want = pinned(env)
    if "/" in want:
        return want
    status = omarchy(env, "models", "status", "--json")
    if not isinstance(status, dict):
        return ""
    if want and want in (status.get("models") or {}):
        return want
    last = status.get("last")
    return last if isinstance(last, str) else ""


def _installed(rows):
    """The installed text models a list names, each with its id."""
    if not isinstance(rows, list):
        return []
    found = [r for r in rows if isinstance(r, dict) and r.get("installed") is True and r.get("kind", KIND) == KIND]
    return [r for r in found if isinstance(r.get("id"), str) and r["id"]]


def model(env):
    """The installed text model a local read uses, as `omarchy models list --json` lists it: the one Omarchy's "local"
    default pins, else the one running, else the one it recommends, else the first; None without Pi or a model."""
    if command(env, "pi") is None:
        return None
    mine = _installed(omarchy(env, "models", "list", "--json"))
    want = pinned(env)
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
