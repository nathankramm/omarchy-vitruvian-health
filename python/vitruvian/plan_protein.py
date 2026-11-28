"""Each protein figure a plan states, read with its period (round 40, M1): the Checked line says "the calorie and
protein figures stated are in your ranges", and a per-meal row's figure passed as a day's ("Protein 30 g a day" under
150–205 g), as did 205 g "at each of your 4 meals". A figure said for a meal, a serving or a shake is held to the
brief's per-meal rows, any other to its daily range. An energy figure in megajoules or kilojoules is refused: the brief
says kcal, and "5 MJ a day" passed under the calorie claim at about 1,195 kcal. A meal is a meal by its name too, and
every field is read (round 44, F3: "205 g of protein at dinner", "205 g at lunch and 205 g at dinner" and a
workaround's "Keep protein to 30 g a day" stood under the claim). No new number: every bound is the brief's."""

import re

from .plan_text import sentences

# a meal said by its name, each its own sitting
NAMED_MEAL = r"(?:breakfast|brunch|lunch|dinner|supper|bedtime|before bed|mid-?morning|mid-?afternoon)"
GRAMS = re.compile(r"(\d[\d,]*(?:\.\d+)?)(?:\s*(?:[–-]|to)\s*(\d[\d,]*(?:\.\d+)?))?\s*(?:g|grams?)\b")
MEAL = (
    r"(?:(?:a|per|each|every)\s+meal|meals?\b|scoops?|servings?|shakes?|portions?|snacks?|bars?|sittings?|plates?"
    # one sitting after a session: "Add 205 g of protein after training" passed as a day's figure (round 40, C2-7)
    r"|after (?:each |every |the |a )?(?:training|session|workout|lift)s?"
    # a meal by its name: "at dinner", "for breakfast", "before bed" (round 44, F3)
    rf"|{NAMED_MEAL})"
)
AFTER_MEAL = re.compile(rf"^[^.;,]{{0,30}}?\b{MEAL}")
BEFORE_MEAL = re.compile(rf"\b(?:at\s+)?(?:each|every|per|a)\s+meal\b[^.;,]{{0,20}}$|\b{MEAL}[^.;,]{{0,12}}$")
DAY_AFTER = re.compile(r"^\s*(?:of\s+protein\s+)?(?:(?:a|per|each|every)\s+day|daily)\b")
ENERGY_UNITS = re.compile(r"\b\d[\d,.]*\s*(?:mj|kj|megajoules?|kilojoules?)\b")
# protein said in another unit than grams is a figure the claim can't read: "0.2 kg of protein a day" (round 44, F3)
PROTEIN_UNITS = re.compile(
    r"\b\d[\d,.]*\s*(?:kg|kgs|kilos?|kilograms?|oz|ounces?|lbs?|pounds?|mg|milligrams?)\s+(?:of\s+)?protein\b"
)
# the meals a per-meal figure is said across: "70 g a meal across 5 meals", "70 g per sitting, 8 sittings" (round
# 42, A7)
COUNT_WORDS = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
MEAL_COUNT = re.compile(
    r"\b(\d+|two|three|four|five|six|seven|eight|nine|ten)\s+(?:meals|sittings|feedings|servings|plates|shakes|snacks"
    r"|portions)\b"
)
NAMED = re.compile(rf"\b{NAMED_MEAL}\b")


def _number(text):
    return float(text.replace(",", ""))


def _per_meal(low_text, start, end):
    """Whether the figure at [start, end) of `low_text` is said for a meal or a serving, not a day."""
    after = low_text[end:]
    if DAY_AFTER.search(after):
        return False
    return bool(AFTER_MEAL.search(after) or BEFORE_MEAL.search(low_text[:start]))


def figures(text):
    """[(the figure as written, [its numbers], per meal, the meals it is said across or None)] for each gram figure."""
    out = []
    for said in sentences(str(text or "")):
        low = said.lower()
        found = list(GRAMS.finditer(low))
        for i, m in enumerate(found):
            numbers = [_number(n) for n in m.groups() if n]
            per_meal = _per_meal(low, m.start(), m.end())
            upto = found[i + 1].start() if i + 1 < len(found) else len(low)
            count = _meal_count(low[m.end() : upto]) if per_meal else None
            out.append((said[m.start() : m.end()], numbers, per_meal, count))
    return out


def _meal_count(after):
    """The meals said after a figure, before the next one: "across 5 meals" is 5, or None."""
    m = MEAL_COUNT.search(after)
    if not m:
        return None
    word = m.group(1)
    return int(word) if word.isdigit() else COUNT_WORDS[word]


def check(plan_texts, brief):
    """Reasons for each protein figure outside the brief's range for its period, and each energy figure not in kcal."""
    protein = ((brief.get("nutrition") or {}).get("protein_g_per_day") or {}) if isinstance(brief, dict) else {}
    rows = [r for r in protein.get("per_meal") or [] if isinstance(r, dict) and "low" in r and "high" in r]
    out = []
    for where, text in plan_texts:
        for m in ENERGY_UNITS.finditer(str(text).lower()):
            out.append(f'{where}: "{m.group(0)}" is energy in another unit: say it in kcal, as the brief does')
        for m in PROTEIN_UNITS.finditer(str(text).lower()):
            out.append(f'{where}: "{m.group(0)}" is protein in another unit: say it in grams, as the brief does')
        for figure, numbers, per_meal, count in figures(text):
            if protein.get("unread"):
                # a protein order Vitruvian can't read: the plan names no figure against it (round 40, M6)
                out.append(f'{where}: "{figure}": Your setup has a protein order Vitruvian can\'t read; name no figure')
                continue
            out += _counted(where, figure, numbers, count, protein, rows) if count else []
            out += _held(where, figure, numbers, per_meal, protein, rows)
        out += [] if protein.get("unread") else _named_meals(where, text, protein)
    return out


def _named_meals(where, text, protein):
    """The figures said at two or more meals by name, added up, never past the day's top: "60 g at breakfast, 70 g at
    lunch and 70 g at dinner" is 200 g a day (round 44, F3)."""
    said = {}
    for sentence in sentences(str(text or "")):
        low = sentence.lower()
        for m in GRAMS.finditer(low):
            meal = NAMED.search(low[m.end() : m.end() + 30]) or NAMED.search(low[max(0, m.start() - 20) : m.start()])
            if meal:
                said.setdefault(meal.group(0), []).append(max(_number(n) for n in m.groups() if n))
    if len(said) < 2 or "high" not in protein:
        return []
    total = sum(max(numbers) for numbers in said.values())
    if total <= protein["high"]:
        return []
    over = f"over your range ({protein.get('text')})"
    return [f"{where}: the protein said at {len(said)} meals adds to {total:g} g, {over}"]


def _counted(where, figure, numbers, count, protein, rows):
    """A per-meal figure said across a number of meals: held to the brief's row for that many, or, with no such row,
    the day's total to its daily range (round 42, A7: 70 g across 5 meals is 350 g a day)."""
    row = next((r for r in rows if r.get("meals") == count), None)
    if row is not None:
        if all(row["low"] <= n <= row["high"] for n in numbers):
            return []
        return [f'{where}: "{figure}" across {count} meals is outside the brief\'s row for them ({row.get("text")})']
    if "low" not in protein or "high" not in protein:
        return []
    if all(protein["low"] <= n * count <= protein["high"] for n in numbers):
        return []
    return [
        f'{where}: "{figure}" across {count} meals is outside your protein range ({protein.get("text")}) for the day'
    ]


def _held(where, figure, numbers, per_meal, protein, rows):
    if per_meal and rows:
        low, high = min(r["low"] for r in rows), max(r["high"] for r in rows)
        if all(low <= n <= high for n in numbers):
            return []
        said = "; ".join(r["text"] for r in rows if r.get("text"))
        return [f'{where}: "{figure}" for a meal is outside the brief\'s per-meal protein ({said})']
    if "low" not in protein or "high" not in protein or per_meal:
        return []
    if all(protein["low"] <= n <= protein["high"] for n in numbers):
        return []
    return [f'{where}: "{figure}" is outside your protein range ({protein.get("text")}): say a day\'s figure from it']
