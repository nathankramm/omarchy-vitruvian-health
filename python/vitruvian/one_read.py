"""One read (round 71, D544): the most an agent takes from a file at once on the agents Vitruvian opens. Pi, the agent
Omarchy's local model runs in, reads at most 2000 lines or 50 KB of a file at once (pi-coding-agent 1.10.0, its read
tool and docs/extensions.md); Claude Code reads up to 25,000 tokens at once (2.1.346, its Read tool), more than 50 KB
of a brief holds; and a ceiling of 25,000 words. The ask brief and the plan brief are each held under it."""

CEILING_BYTES = 50 * 1024
CEILING_LINES = 2000
CEILING_WORDS = 25_000


def fits(written):
    """The written file is one read for any agent: under the ceiling in bytes, lines and words."""
    data = written.encode("utf-8")
    return len(data) <= CEILING_BYTES and written.count("\n") <= CEILING_LINES and len(written.split()) <= CEILING_WORDS
