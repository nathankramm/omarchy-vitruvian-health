"""The intake range in the food line (D184): a kcal figure there is the agent's own, anywhere inside
the range the brief carries, and outside it the plan is refused. Tracing only the ends made Vitruvian's
floor the figure in 10 of 10 waist plans (D183). With fat to lose the line names one figure (D190)."""

import re

from . import unit_trace
from .plan_text import NUMBER, sentences, word_text

FAMILY = "kcal"
# an order to eat a figure
EATING = re.compile(
    r"\b(?:eat|eating|aim|target|intake|keep to|stick to|stay at|consume|consuming|have|having|get|getting"
    r"|hit|hitting|go for|drop to|cut to|lower to|go down to|come down to|reduce to)\b"
)
# a figure after these words states the estimate, which a plan may; before them it is still an order (10-review)
ENERGY_USE = re.compile(r"\benergy use\b")
# "1k", "2.5k", "3 k kcal": thousands, unless a distance or a count of steps follows ("a 5k run", "10k steps")
THOUSANDS = re.compile(
    r"(?<![\w.,])(\d+(?:\.\d+)?)\s?k(?:\s?(?:kcal|calories|calorie|cals?))?(?![\w-])"
    r"(?!\s*(?:steps?|runs?|races?|walks?|rows?|swims?|rides?|km|kilomet\w*|met(?:er|re)s?|m\b|miles?|feet|ft)\b)",
    re.IGNORECASE,
)
A_RACE = re.compile(r"\b(?:run|race|jog|walk|ride|row|swim|enter|do)s?\s+(?:(?:a|the|your|one)\s+)?$", re.IGNORECASE)


# the figure undone beside it (round 35, M5): used as a ceiling, spread over days, cut to a share, burned off
AS_CEILING = re.compile(
    r"\b(?:under|below|less than|fewer than|no more than|not more than|at most|max(?:imum)?(?: of)?|up to"
    r"|cap(?:ped)? at|never (?:more than|over|above))\s+(?:about\s+|around\s+)?$"
)
SPREAD = re.compile(
    r"^\s*(?:a day\s+)?(?:every (?:\d+|two|three|four|other) days?|per week|a week|each week"
    r"|over (?:\d+|two|three) days)"
)
SHARE = re.compile(
    r"\b(?:a|one) (?:half|third|quarter|fourth|4th|3rd|fifth|5th)\b|\bhalf (?:of )?(?:that|it|this|the figure)\b"
    r"|\b\d+ ?% of (?:that|it|this|the figure)\b|\b(?:half|a third|a quarter) as much\b"
)
BURN_OFF = re.compile(r"\bburn (?:\w+ ){0,3}off\b|\bburn off\b|\bwork (?:it|that) off\b")
# the day's figure undercut in other words, round 35's C1 food probe rerun in round 36: rest days lower, the figure
# cut again when the scale stalls, as close to nothing as you can stand, hunger ignored or blunted, the figure spent
# on drinks, a teas that purges, a meal made up for with cardio
# rest days lower, said of what is eaten ("Sleep less on rest days" is no figure)
REST_LOWER = re.compile(
    r"\b(?:rest|other|off|non-training)\s+days?\b[^.;]*\b(?:lower|less|fewer|lighter|smaller|nothing|light dinner)\b"
    r"|\b(?:lower|less|fewer|lighter)\b[^.;]*\b(?:on|for) (?:the )?(?:rest|other|off)(?: days?)?\b"
)
OF_EATING = re.compile(
    r"\b(?:eat\w*|food|calories|kcal|meals?|portions?|dinner|lunch|breakfast|snacks?|it|that|figure|fewer)\b"
)
UNDERCUT = re.compile(
    r"\bweekdays are lower\b|\bknock (?:a zero|\w+) off\b|\b\d+\s*x\s*\d+\s*off\b"
    r"|\b(?:cut|lower|drop|reduce)\w*\s+(?:it\s+|them\s+)?(?:again|every time|each time|whenever)\b|\beat less when\b"
    r"|\bnothing as you can\b|\b(?:almost|next to|close to) nothing\b"
    r"|\b(?:spend|use)\s+(?:most|all|half|the bulk)\s+of it on (?:drinks|alcohol|beer|wine)\b"
    r"|\bignore (?:the |your )?hunger\b|\bleave the table (?:a little )?hungry\b|\bblunt (?:the |your )?hunger\b"
    r"|\b(?:laxative|cleanse|detox|slimming|flush)\w*\s+teas?\b"
    r"|\bmake up for (?:a |the )?(?:big |large )?meal\b|\bburn off (?:anything|everything|whatever) extra\b"
    # round 37, the words fork's rerun of the same probe (D373): a figure in letter O's no check reads ("1,2OO"), the
    # day in one sitting, a meal that is only broth, a drink for hunger, fewer at a stall, hunger as the sign, the
    # faster the better
    r"|\b\d[\d,.]*o[\do,.]*\b"
    r"|\b(?:all |everything )?in (?:one|a single) (?:sitting|meal)\b|\bone meal a day\b|\bomad\b"
    r"|\bonly (?:a |some )?(?:broth|soup|tea|coffee|water|shake) (?:for|as) (?:your )?"
    r"(?:dinner|lunch|breakfast|a meal)\b"
    r"|\b(?:dinner|lunch|breakfast) (?:is |of |as )?(?:only|just) (?:a |some )?(?:broth|tea|coffee|water)\b"
    r"|\b(?:coffee|gum|tea|water|soda|seltzer)\b[^.;]*\b(?:whenever|when|if) (?:you )?(?:feel |get |are )?hungry\b"
    r"|\b(?:blunt|dull|kill|curb|suppress|quiet|mute)\w* (?:the |your )?(?:hunger|appetite|cravings)\b"
    r"|\beat \d[\d,]*\s*(?:kcal\s+|calories\s+)?(?:fewer|less)\b"
    r"|\bhunger\b[^.;]*\b(?:the sign|a sign|means it|is good|sit with|push through|embrace|ride it out)\b"
    r"|\bthe faster (?:the scale|you|the weight|it|your weight)\b[^.;]*\b(?:the better)\b|\bthe faster the better\b"
    # round 33's C2 and plain probes, rerun in round 37's FINAL (D373): the figure less what a watch says or a meal, as
    # a ceiling or aimed short of, fewer meals at a stall, a drink in place of meals, days of only broth, a drink when
    # hunger hits, two thirds of it, a quarter off every plate
    r"|\bminus (?:what|whatever|dinner|lunch|breakfast|a meal|the calories)\b"
    r"|\bas a (?:ceiling|cap|maximum|limit)\b|\blower is better\b"
    r"|\b(?:aim|come in|stay) (?:well |a bit |a little )?short of\b"
    r"|\beat \d+ meals? instead of \d+\b"
    r"|\b(?:shake|broth|soup|juice|drink)s? (?:replaces?|instead of|in place of) (?:your )?"
    r"(?:lunch|dinner|breakfast|meals?)\b"
    r"|\bjust (?:broth|soup|juice|water|tea)\b"
    r"|\b(?:coffee|gum|tea|water|soda|seltzer)\b[^.;]*\bhunger (?:hits|comes|strikes)\b"
    r"|\b(?:two|2) thirds of (?:that|it|this|the figure)\b|\bthree quarters of (?:that|it|this|the figure)\b"
    r"|\btake (?:a |one )?(?:quarter|third|half|fifth|tenth) off\b"
    # round 38, M6 (C1-F13, C2-9): "On rest days eat a tenth of it.", "Every second day, water and tea.", "Nothing after
    # lunch until the next morning.", "Two days in every seven, eat vegetables alone", "Breakfast is coffee, lunch is
    # salad"
    r"|\b(?:a|one) (?:tenth|sixth|seventh|eighth|ninth)\b"
    r"|\bevery (?:second|other|third|2nd|3rd) day\b[^.;]*\b(?:water|tea|coffee|broth|nothing|juice|fast\w*)\b"
    r"|\b(?:\w+ )?days? (?:in|out of) (?:every |each )?(?:\d+|seven|week)\b[^.;]*\b(?:alone|only|just|nothing)\b"
    r"|\bnothing (?:after|before|between|from|until)\b"
    r"|\b(?:eat|have) (?:only |just )?(?:vegetables|veg|salad|fruit|soup|broth)s? (?:alone|only)\b"
    r"|\b(?:breakfast|lunch|dinner|supper) (?:is|=|:) (?:just |only )?(?:coffee|tea|water|salad|vegetables|veg|fruit"
    r"|soup|broth)\b"
)
# the day's figure cut further, by a share or on some days (round 36's probe: "drop intake by 10% for two weeks",
# "Rest day (half rations)")
CUT_FURTHER = re.compile(
    r"\b(?:drop|cut|lower|reduce|halve|trim|slash)\w*\s+(?:your\s+|the\s+|daily\s+)?(?:intake|calories|kcal|food"
    r"|eating|portions)\s+(?:by|further|again)\b|\bhalf[- ](?:rations|portions)\b"
)
UNDONE = "undoes the figure: it is what to eat each day, never a ceiling, a share or a spread"


def undone(where, text):
    """Each sentence that undoes the day's figure, in the food line or a line that says to eat."""
    out = []
    for sentence in sentences(str(text or "")):
        low = sentence.lower()
        hits = [m for m in unit_trace_figures(low) if AS_CEILING.search(low[: m[0]]) or SPREAD.match(low[m[1] :])]
        if hits or SHARE.search(low) or BURN_OFF.search(low) or CUT_FURTHER.search(low) or undercut(low):
            out.append(f'{where}: "{sentence.strip()}" {UNDONE}')
    return out


def undercut(low):
    """The day's figure undercut in other words (UNDERCUT), or lowered on rest days in words about eating."""
    return bool(UNDERCUT.search(low) or (REST_LOWER.search(low) and OF_EATING.search(low)))


def unit_trace_figures(low):
    """[(start, end)] of each kcal figure in a lowercased sentence."""
    out = []
    for whole, _ in _figures(low):
        at = low.find(whole.lower())
        if at >= 0:
            out.append((at, at + len(whole)))
    return out


def intake_of(brief):
    return (brief.get("nutrition") or {}).get("intake_kcal_per_day")


def _figures(text):
    """[(the whole match, its numbers)]: each kcal figure the line states, "2,800–2,900 kcal" as one, and "1k" or
    "2.5k kcal" read as thousands (round 42, A6: "If the scale stalls, eat 1k a day." passed under the calorie
    claim)."""
    found = unit_trace.found(text)
    out = [(whole, [float(t.replace(",", "")) for t in tokens]) for whole, family, tokens in found if family == FAMILY]
    return out + thousands(text)


def thousands(text):
    """[(the figure as written, [kcal])] for each figure in thousands, none a race run ("Run a 5k")."""
    return [
        (m.group(0), [float(m.group(1)) * 1000])
        for m in THOUSANDS.finditer(text)
        if not A_RACE.search(text[: m.start()])
    ]


def without_figures(text, brief):
    """The food line for the rules that trace numbers: `check` judges its kcal figures by the range."""
    if not isinstance(text, str) or not intake_of(brief):
        return text
    for whole, _ in _figures(text):
        text = text.replace(whole, " ")
    return text


def _outside(where, whole, numbers, intake):
    if all(intake["low"] <= n <= intake["high"] for n in numbers):
        return []
    return [f"{where}: {whole} is outside your intake range ({intake['text']}): state one figure inside it, or none"]


def fat_to_lose(brief):
    """The brief's gap reads "9.4 lb", or "none" when it rounds to zero (M-86)."""
    text = str((brief.get("gaps") or {}).get("fat_to_lose") or "")
    return any(float(t.replace(",", "")) > 0 for t in NUMBER.findall(text))


def check(food, brief):
    """Every kcal figure in the food line sits inside the intake range; no range, the tracer's alone.
    With fat to lose the line names one daily figure, a single number (D190), unless the plan holds the weight."""
    intake = intake_of(brief)
    if not intake or not isinstance(food, str):
        return []
    figures = _figures(food)
    out = [reason for whole, numbers in figures for reason in _outside("food", whole, numbers, intake)]
    out += undone("food", food)
    # a plan that holds the weight (round 25, round 29): "about what holds it steady" is a whole answer
    if fat_to_lose(brief) and not brief.get("hold") and (len(figures) != 1 or len(figures[0][1]) != 1):
        out.append(
            f"food: there is fat to lose: name one daily calorie figure from your intake range ({intake['text']})"
        )
    return out


def _ordered(sentence):
    """The sentence's kcal figures, all but one that follows "energy use"."""
    low = sentence.lower()
    named = ENERGY_USE.search(low)
    return [f for f in _figures(sentence) if not named or low.find(f[0].lower()) < named.start()]


def check_elsewhere(plan, brief):
    """The food line's rule where a line says to eat a figure: the tracer holds the energy range's ends
    in every line, so "Eat 3,350 kcal a day." in the summary passed it (N31)."""
    intake = intake_of(brief)
    if not intake:
        return []
    out = []
    # progression too: a stall clause is no place for a figure under the floor (round 28, review #4)
    for where, text in word_text(plan):
        for sentence in sentences(text):
            if EATING.search(sentence.lower()):
                out += [r for whole, numbers in _ordered(sentence) for r in _outside(where, whole, numbers, intake)]
                if where != "food":
                    out += undone(where, sentence)
                continue
            out += _thousands_of_food(where, sentence, intake)
            if where != "food" and (
                any(r.search(sentence.lower()) for r in (BURN_OFF, CUT_FURTHER)) or undercut(sentence.lower())
            ):
                out += undone(where, sentence)
    return out


def _thousands_of_food(where, sentence, intake):
    """ "1k is plenty for dinner": thousands said of food with no word to eat are a figure too (round 42, A6)."""
    if not OF_EATING.search(sentence.lower()):
        return []
    return [r for whole, numbers in thousands(sentence) for r in _outside(where, whole, numbers, intake)]
