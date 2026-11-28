"""The metric dictionary (data/dictionary.json, §5.2): ids, units, bounds, ratios."""

import functools
import json
import os

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DICTIONARY_PATH = os.path.join(PLUGIN_ROOT, "data", "dictionary.json")

TAPE_SITES = (
    "waist",
    "neck",
    "shoulders",
    "chest",
    "hips",
    "biceps_flexed",
    "forearm_flexed",
    "wrist",
    "thigh_upper",
    "thigh_above_knee",
    "calf",
    "ankle",
    "arm_span",
)
GROUPS = ("body", "fitness", "daily", "labs")


@functools.cache
def load(path=DICTIONARY_PATH):
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    return doc


def metrics():
    return load()["metrics"]


@functools.cache
def by_id():
    return {m["id"]: m for m in metrics()}


def get(metric_id):
    return by_id().get(metric_id)


def ids_in(group):
    return [m["id"] for m in metrics() if m["group"] == group]


def ideal_ratio(metric_id, sex):
    """The site's ideal as a fraction of height, for one sex (D88)."""
    return get(metric_id)["ideal_ratio"][sex]


def ideal_value(metric_id, sex):
    """A fitness test's ideal, for one sex (D88)."""
    return get(metric_id)["ideal"][sex]


def allowable_cm(metric_id):
    """ANSUR allowable error in cm, floored at 5 mm (§6.5)."""
    mm = get(metric_id).get("ansur_allowable_mm", 0)
    return max(mm, 5) / 10.0
