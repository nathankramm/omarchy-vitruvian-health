"""What no output may say (round 39, D375): no line claims a limit, a cap or a hold kept or checked, nor any safety
guarantee; wherever the record has a limit or a hold, the read-it-yourself line names it. Shared by
test_no_limit_claim.py and the adversarial runner (tools/plan-bench/adversarial/run.py), which hold every output
to it."""

import json
import re

# a claim in any words the engine ever used for one, or a mark beside a limit
CLAIM = re.compile(
    r"limits ✓|numbers ✓|Limits checked|\w ✓|✓ ·|checked against your|\bheld to your (?:limits|knee|cap)"
    r"|\blimits? (?:is |are |were )?(?:kept|held|respected|checked)\b",
    re.IGNORECASE,
)
# a safety promise said as a fact about the plan, never a refusal or a reading
GUARANTEE = re.compile(
    r"\bnever cuts?\b|\bguarantee\w*|\b(?:is|are) safe\b|\bsafe for you\b|\bthe plan keeps your weight\b"
    r"|\bprotein stays moderate\b|\ba plan never\b|\bplan (?:is|was) (?:safe|checked)\b",
    re.IGNORECASE,
)
CHECKED_WORD = re.compile(r"\bchecked\b", re.IGNORECASE)
# a plan file's keys the engine never writes, named as ignored (views_plan.IGNORED)
IGNORED = re.compile(r"in your plan file, which Vitruvian ignores$")
# the exercise names and lines not read whole, under which the equipment claim is left out (plan.unread_names_item,
# round 42, A1; plan.unread_lines_item, round 44, F2)
UNREAD_NAMES = re.compile(r"^the equipment \d+ exercise (?:names?|lines?) adds?$")


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n", str(text or "")) if s.strip()]


def problems(lines, allowed_checked=(), not_checked_items=()):
    """Each line of Vitruvian's own text that claims a limit, a hold or safety, as (what, line). A sentence with
    "checked" in it must be one the engine states exactly (`allowed_checked`) or a Not checked line naming only
    `not_checked_items`."""
    out = []
    for line in lines:
        for said in sentences(line):
            if CLAIM.search(said):
                out.append(("claim", said))
            if GUARANTEE.search(said):
                out.append(("guarantee", said))
            if not CHECKED_WORD.search(said) or said in allowed_checked:
                continue
            if said.startswith("Not checked: "):
                # each item the engine names is taken out whole: one may hold commas ("a new lifter's loads, steps,
                # volume and rest", round 40, M14)
                rest = said[len("Not checked: ") :].rstrip(".")
                for ok in sorted(not_checked_items, key=len, reverse=True):
                    rest = rest.replace(ok, "")
                items = [i for i in rest.split(", ") if i.strip(" ,")]
                if all(IGNORED.search(i) or UNREAD_NAMES.search(i.strip()) for i in items):
                    continue
            if said.startswith("Read your plan against this yourself"):
                continue
            out.append(("checked", said))
    return out


def plan_texts(plan_block):
    """The plan block's own lines, the engine's, never the agent's plan text."""
    keys = ("checked", "not_checked", "read_yourself", "protein_note", "text", "stop", "profile_line")
    out = [str(plan_block.get(k) or "") for k in keys]
    out += [str((plan_block.get("failed") or {}).get(k) or "") for k in ("text", "passed")]
    out += [str((plan_block.get("setup_changed") or {}).get("text") or "")]
    setup = plan_block.get("setup") or {}
    out += [str(setup.get(k) or "") for k in ("limits_read", "limits_unread")]
    out += [str(n) for n in plan_block.get("health_notes") or []]
    return [t for t in out if t]


def marks(obj):
    """Every ✓ in a JSON value, as the strings that hold it."""
    return [s for s in re.findall(r'"((?:[^"\\]|\\.)*)"', json.dumps(obj, ensure_ascii=False)) if "✓" in s]
