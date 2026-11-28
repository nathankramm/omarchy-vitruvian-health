"""Cut, build or maintain; the engine decides, never the agent (§6.6)."""

CUT_ABOVE_PCT = 14.5
BUILD_BELOW_PCT = 12.5
LEAN_SHORTFALL = 0.02


def phase(bf_pct, lean_kg, ideal_lean_kg):
    if bf_pct > CUT_ABOVE_PCT:
        return "cut"
    if lean_kg < ideal_lean_kg * (1 - LEAN_SHORTFALL) or bf_pct < BUILD_BELOW_PCT:
        return "build"
    return "maintain"
