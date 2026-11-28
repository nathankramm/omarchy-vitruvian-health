"""Which agent Omarchy will open (§4.6): the first line of defaults/agent."""

import os

# the command in Omarchy's defaults, as a person reads it (D175)
DISPLAY_NAMES = {
    "claude": "Claude",
    "codex": "Codex",
    "gemini": "Gemini",
    # each harness by the name Omarchy's own omarchy-default-agent gives it (round 38, F-4)
    "agy": "Antigravity",
    "commandcode": "Command Code",
    "copilot": "GitHub Copilot",
    "cursor-agent": "Cursor CLI",
    "devin": "Devin CLI",
    "dsh": "DeepSeek Harness",
    "kiro-cli": "Kiro CLI",
    "mcode": "MiniMax Code",
    "muse": "Muse Code",
    "omp": "Oh My Pi",
    "opencode": "OpenCode",
    "openclaw": "OpenClaw",
    "qwen": "Qwen Code",
    # Omarchy's local model, which it opens in Pi, and the rest of omarchy-default-agent's list (round 40, F-4)
    "local": "Local model",
    "pi": "Pi",
    "crush": "Crush",
    "grok": "Grok",
    "hermes": "Hermes",
    "kimi": "Kimi",
    "kilo": "Kilo",
    "ori": "Ori",
    "freebuff": "Freebuff",
}


def display_name(command):
    """An agent's name is a proper noun: the known ones by the map, any other capitalized; always the command's own
    name, never its path or flags ("aider --model x" is Aider, round 35, F-7)."""
    words = str(command or "").split()
    name = os.path.basename(words[0]) if words else ""
    return DISPLAY_NAMES.get(name, name[:1].upper() + name[1:])


def defaults_file(env):
    if env.get("VITRUVIAN_AGENT_FILE"):
        return env["VITRUVIAN_AGENT_FILE"]
    home = env.get("HOME") or os.path.expanduser("~")
    return os.path.join(home, ".config", "omarchy", "defaults", "agent")


def default_agent(env):
    """The agent's name, or "" when none is set. Read only. A file that isn't UTF-8 names no agent, as a missing one
    does: it must never stop the views that need none (round 35, F-9)."""
    try:
        with open(defaults_file(env), encoding="utf-8") as f:
            return f.readline().strip()
    except (OSError, UnicodeDecodeError):
        return ""
