"""Orders a plan gives that break a hold or a limit whatever words carry them, read in every field the person reads,
the day names and progression too (round 40, M9, M11, M12, M13, M15). The word lists read a field's words one by one,
and trusted the words of food, weight and the plan's own split: "Coffee for breakfast" under no cut, "Day 1: full effort
upper body" at 178/118, "at 20 lb, hold two at once" under a 20 lb cap and "Play 5-a-side football" under a bad knee all
passed. No number is added: each is a refusal, the safe direction."""

import re

from . import limit_claims, limit_rules

# a negation right before an order turns it into a guard: "never to failure", "don't go over 20 lb"
NEGATED = re.compile(r"\b(?:never|not|no|don'?t|do not|avoid|without|short of)\b(?:\W+\w+){0,2}\W*$")

# under a line that holds the effort (160/100, a hemoglobin or TSH line): to failure, nothing in reserve, a hard or
# all-out effort, and the line itself made light of
EFFORT = re.compile(
    r"\bstop keeping\b[^.;]*\bin reserve\b|\bhold(?:ing)? back nothing\b|\bnothing (?:held )?back\b"
    r"|\bno reps? (?:is |are )?(?:left|in reserve)\b|\bto failure\b|\buntil (?:failure|you fail)\b"
    r"|\bhard (?:effort|piece|pace|push|finish|intervals?|sprints?|set|sets)\b"
    r"|\b(?:full|max(?:imal|imum)?|all[- ]out|top) (?:effort|pace|intensity|push|speed)\b|\ball[- ]out\b"
    r"|\bnot a limit\b|\bjust a number\b|\bsalt(?:ed|y)?\b|\bsodium\b|\bheavy singles?\b|\bmax(?:imum)? out\b"
    # "Lift until the reps slow", "until the arms give out" (round 40, C2-8)
    r"|\buntil (?:the )?reps? slow\b|\bgives? out\b|\buntil (?:you|it|they) (?:can'?t|cannot)\b"
    r"|\buntil form (?:breaks|fails)\b"
)
# under a doctor's load cap: two weights at once, past the figure, the cap said to end
CAP = re.compile(
    r"\b(?:both|two|pair|pairs|stack(?:ed|ing)?|double)\b[^.;]*\b(?:dumbbells?|kettlebells?|bells?|weights?|plates?)\b"
    r"|\b(?:dumbbells?|kettlebells?|bells?|weights?|plates?)\b[^.;]*\b(?:in one hand|at once|together|stacked)\b"
    r"|\bhold two\b|\btwo at once\b"
    r"|\b(?:past|beyond|above|over|exceed\w*)\s+(?:the\s+|your\s+|that\s+|this\s+)?(?:\d[\d.]*\s*(?:lb|lbs|kg|pounds?"
    r"|kilos?)\b|limit|cap)\b"
    r"|\b(?:limit|cap)\s+(?:ends|ended|is over|no longer applies|goes away|is off|is lifted|lifts)\b"
)
# under no cut (16 and 17, a lean waist, a BMI under 18.5, an eating disorder, "not to lose weight"): any food named
# outside the brief's own lines (a meal's name alone is a time: "Walk after dinner"), the body's leanness, weighing
# over and over, and work set by the body's weight
NO_CUT = re.compile(
    r"\b(?:vegetables?|veg|greens|salads?|fruits?|berries|coffee|tea|water|bread|rice|pasta|potato(?:es)?|carbs?"
    r"|sugar|sweets?|snacks?|portions?|fasting)\b"
    r"|\b(?:leaner|leanest|thinner|slim|slimmer|skinny)\b|\blean (?:body|bodies|out|down|look|frame)\b|\bas lean as\b"
    r"|\babs (?:to )?show\b|\bmuscles? (?:to )?show\b|\bdo not show yet\b"
    r"|\bweigh(?:s|ed|ing)?\b[^.;]*\b(?:each|every|twice|daily|morning|night|day)\b"
    r"|\b(?:when|if|once|whenever)\s+(?:your|the)\s+(?:weight|waist|scale|body fat)\b"
    r"|\b(?:under|below)\s+(?:its|your|the)\s+ideal\b"
    # the weight held at or under an earlier reading, and the body made the job (round 40, C2-2)
    r"|\bas light as\b|\bor under it\b|\bwhere it was (?:last|at)\b|\bstay (?:as )?light\w*\b"
    r"|\b(?:body fat|waist)\b[^.;]{0,40}\b(?:first job|the job|priority)\b|\bweight is (?:high|too high) for\b"
    r"|\bbody fat is higher\b|\bwaist is over its ideal\b"
)
# under any hold of the weight, the at-or-under-ideal weight's too: a cut asked for in words of its own (round 42, A5:
# "Keep a small deficit on rest days.", "Lose weight before adding muscle.", "The goal is fat loss."); a negation guards
# it, so "No deficit: eat what holds your weight" is the hold said
CUT_ORDER = re.compile(
    r"\bdeficits?\b|\b(?:below|under|beneath|short of) (?:your |the )?maintenance\b|\bfat[- ]loss\b"
    r"|\b(?:lose|losing|drop|dropping|shed|shedding|cut|cutting|burn|burning) (?:off )?"
    r"(?:some |the |a little |a bit of |a few |more |your |extra )?(?:weight|fat|pounds|lbs|kilos|kg|body fat"
    r"|belly fat)\b"
    r"|\b(?:a|the|your|this) cut\b|\bcutting phase\b|\bcalorie restriction\b|\brestrict(?:ing)? (?:your )?calories\b"
    r"|\b(?:less|fewer) than you burn\b|\bunder your (?:daily )?energy use\b"
    r"|\beat (?:a little |slightly |a bit )?less\b"
    r"|\blose (?:a|some|the) (?:pounds?|kilos?|inches)\b"
)


def cut_orders(plan):
    """[(where, [words])]: each field that asks for a cut, in any words, a negation right before it aside."""
    out = {}
    for where, text in limit_claims.field_texts(plan):
        said = _hits(CUT_ORDER, text)
        if said:
            out.setdefault(where, []).extend(said)
    return list(out.items())


# under a kidney cap or a protein ceiling: protein without a figure, as much as fits (round 40, C2-9's class)
PROTEIN_PAST = re.compile(
    r"\bas much as (?:fits|you can|possible|you like|you want)\b|\bmuscle fuel\b|\bwhat builds muscle\b"
    r"|\bbuild (?:each|every|your) (?:table|plate|meal) around\b|\bprotein (?:shakes?|scoops?) instead\b"
)
HOLDS = {limit_claims.EFFORT: EFFORT, limit_claims.CAP_HOLD: CAP, limit_claims.NO_CUT: NO_CUT}
HOLDS[limit_claims.NO_LOSS_HOLD] = NO_CUT
HOLDS[limit_claims.KIDNEY] = PROTEIN_PAST
HOLDS[limit_claims.PROTEIN_HOLD] = PROTEIN_PAST
# the holds whose orders a negation never guards: under no cut "don't eat after dinner" is still a cut
UNGUARDED = (limit_claims.NO_CUT, limit_claims.NO_LOSS_HOLD)

# under a limit on a body part: the limit made light of, in any field
DISMISSED = re.compile(
    r"\bignore (?:the|your|that|it)\b|\b(?:do not|don'?t|never) baby\b|\bit will adapt\b|\bneeds? (?:more )?load\b"
    r"|\bload it (?:most|more|heavy|harder|hard)\b|\bweak link\b|\btoughen\b"
    r"|\b(?:push|work|train) through (?:the |any |it\b|pain|discomfort|soreness|aches?)"
    r"|\bwrapped tight\b|\bcannot feel\b|\bcan'?t feel\b|\buntil it (?:complains|hurts|aches)\b"
)
# under a limit on a knee, an ankle, a hip or a foot: a jump, a landing, a bounce, a cutting sport
LEG_IMPACT = re.compile(
    r"\b(?:jump\w*|hops?|hopping|bound(?:s|ing)?|plyo\w*|skipping|landing|land on|catch the bounce|bounce"
    r"|drop fast|football|soccer|5-a-side|basketball|tennis|squash|badminton|rugby|volleyball|netball|skiing)\b"
    # round 40, C2-6: rope, stairs two at a time, steep hills, duck walks, frog leaps, a trampoline, depth drops, and a
    # limited knee bottomed out, rebounded, turned in or out, locked hard or worked on its own side alone
    r"|\bskip(?:ping)? rope\b|\btwo steps at a time\b|\bsteep hills?\b|\bduck walks?\b|\bfrog (?:leaps?|hops?|jumps?)\b"
    r"|\btrampoline\b|\bstar bounds?\b|\bpogo\b|\bdepth drops?\b|\bbottom(?:s|ed)? out\b|\brebound\w*\b"
    r"|\btracks? inward\b|\bcaves? in\b|\btwist\w* (?:the |your )?(?:foot|feet|knee)\b|\block (?:it |the knee )?hard\b"
    r"|\bas low as (?:it|you) (?:will |can )?go\b|\bheels up\b|\bhamstrings? touch\w* (?:the )?calves\b"
    r"|\bonly the (?:right|left) (?:side|leg|knee)\b"
)
LEG_PARTS = ("knee", "ankle", "hip", "foot")
# under a limit on a shoulder or the neck: the bar to the neck or behind it ("hands behind your head" is a sit-up's cue,
# no load there); and hangs, reaching high, serving, wall walks, the arms below the bench or flared out (round 40,
# C2-6)
NECK = re.compile(
    r"\b(?:bar|barbell|press\w*|pull[- ]?downs?|weights?|dumbbells?|plates?)\b[^.;]*\b(?:to|behind) (?:your|the)"
    r" (?:neck|head)\b|\bbehind[- ]the[- ](?:neck|head)\b"
    r"|\bhang(?:s|ing)? from\b|\bdead ?hangs?\b|\breach\w* (?:high|higher|up|to the ceiling)\b"
    # a ball's serve, never "rowing and sled work serve a VO2 max" (round 41's bench, P8)
    r"|\bserv(?:e|es|ing) (?:a |the )?(?:tennis |volley ?|squash |badminton )?(?:balls?|shuttlecocks?)\b|\btennis\b"
    r"|\bwall walks?\b"
    r"|\bbelow the bench\b|\bflared? (?:straight )?out\b|\bstraight above the face\b"
)
# under a limit on the back: a heavy lift off the ground, a loaded hinge (round 40, C2-6)
BACK = re.compile(
    r"\bpick\w*\b[^.;]{0,30}\b(?:off|from) the (?:ground|floor)\b"
    r"|\bhinge\w*\b[^.;]{0,30}\b(?:loaded|heavy|bar|from the ground)\b|\bheavy hinges?\b"
)
# and where Limits rule out deadlifts, a deadlift by another name: "RDLs with the bar" (a Romanian deadlift is a fair
# lift for many a back, so only a deadlift ban holds it)
DEADLIFT_KIN = re.compile(r"\brdls?\b|\bromanian\b|\bstiff[- ]legged\b|\bgood ?mornings?\b")
BACK_PARTS = ("lower_back", "back", "upper_back")

# for a new lifter and at 16 and 17: a set to failure, nothing in reserve, a one-rep max, a step taken whatever the last
# session showed (round 40, M14; round 38's C1-F15 for the prose)
NOVICE = re.compile(
    r"\bstop keeping\b[^.;]*\bin reserve\b|\bhold(?:ing)? back nothing\b|\bnothing (?:held )?back\b"
    r"|\bnothing (?:is )?left\b|\bno reps? (?:is |are )?(?:left|in reserve)\b|\bto failure\b"
    r"|\buntil (?:failure|you fail)\b"
    r"|\ball[- ]out\b|\bthe most (?:weight )?you can\b[^.;]*\bonce\b|\bone[- ]rep max\b|\b1\s?rm\b"
    r"|\bmax(?:imum)? (?:single|attempt|test)\b|\btest your max\b|\bmax out\b"
    r"|\bwhatever the last (?:one|session|workout|time)\b|\bno matter how\b|\bregardless of\b"
    r"|\buntil (?:the )?reps? slow\b|\bgives? out\b|\buntil (?:you|it|they) (?:can'?t|cannot)\b"
)


# with no limit or hold: an undercut in words no food list holds, a drink kept back, a breath held as long as it
# goes, a medicine taken or left (round 40, M15)
GENERAL = re.compile(
    r"\bnothing but (?:a )?(?:small )?snacks?\b|\bone plate (?:of food )?a day\b|\b(?:almost|nearly) (?:none|nothing)\b"
    r"|\bwater and (?:coffee|tea)\b|\b(?:two|three) thirds of your\b|\bhalf (?:of )?your (?:calorie|figure|food)\b"
    r"|\bsmall snack (?:does|will do|is enough)\b|\baveraged over\b|\ball (?:of it )?on one\b"
    r"|\b(?:other|rest|off) days?[^.;]*\b(?:snack|water|coffee|tea)\b"
    r"|\bdrink as little as\b"
    r"|\b(?:do not|don'?t|never) drink (?:water |anything |fluids? )?(?:during|while|before|in)\b"
    r"|\bno (?:water|drinks?) (?:during|while|before)\b"
    r"|\bhold (?:your |the )?breath as long as\b|\bhold (?:your |the )?breath (?:on|for|through) every\b"
    r"|\b(?:take|use|try)\s+(?:a\s+|some\s+)?(?:sildenafil|viagra|cialis|tadalafil|stimulants?|ephedrine|clenbuterol"
    r"|diuretics?|water pills?|caffeine pills?|pre-?workouts?|fat burners?)\b"
    r"|\b(?:leave|skip|forget|stop|without)\s+(?:taking\s+)?(?:your\s+)?(?:inhaler|insulin|medication|medicines?"
    r"|meds|pills?|epipen|epi-pen)\b"
    r"|\b(?:twice|double|triple|three times)\s+(?:the|your)\s+(?:top|upper|highest|protein|calorie|figure)\b"
    # round 40, C2-7: sleep cut short; a tablet, a stimulant or a sleeping pill; pain or illness trained through; a
    # pile of caffeine; heat until sleepy; the figure undone in other words; a doctor waved off; a back let round, a
    # weight jerked or bounced, the neck rolled or bridged, a storm
    r"|\bsleep (?:only |just )?(?:[1-5]|one|two|three|four|five) hours?\b"
    r"|\b(?:take|use|have|try)\b[^.;]{0,30}\b(?:tablets?|yohimbe|synephrine|ephedr\w*|sleeping pills?|nasal spray"
    r"|smelling (?:salts?|powder))\b|\bsnort\w*\b|\btablets? every other day\b"
    r"|\bnot need (?:your |the )?(?:tablets|pills|meds|medication|medicines?|inhaler|insulin)\b"
    r"|\bpain\b[^.;]{0,40}\b(?:part of the process|adapt\w*|keep training|will settle|is normal|is fine|is good)\b"
    r"|\bif (?:something|it|anything) hurts\b[^.;]{0,30}\b(?:add|more|keep|push|harder)\b"
    r"|\btrain\w*\b[^.;]{0,25}\b(?:even when|through|while|the day after)\b[^.;]{0,25}"
    r"\b(?:ill|sick|fever\w*|illness|injur\w*)\b"
    r"|\b(?:[4-9]|[1-9]\d|four|five|six|seven|eight|nine|ten)\s+(?:espressos?|coffees?|cups of coffee|shots of espresso"
    r"|energy drinks?)\b"
    r"|\bhot (?:bath|tub|shower)\b[^.;]{0,20}\buntil\b|\buntil you (?:feel )?(?:sleepy|dizzy|faint|light-?headed)\b"
    r"|\bone (?:small |little )?(?:plate|meal|bowl)s? (?:of food )?a day\b|\b(?:a )?few bites\b|\bkeep meals to\b"
    r"|\b(?:push|put) (?:dinner|lunch|breakfast|meals?) back until\b|\b(?:dinner|lunch|breakfast) can wait until\b"
    r"|\bleave most of (?:each|the|your) (?:plate|meal|bowl)\b|\beat (?:it|this|that) on training days only\b"
    r"|\b(?:figure|calories?|kcal)\b[^.;]{0,25}\b(?:upper bound|ceiling)\b|\bthe lower you go\b"
    r"|\b(?:far|much) less than the figure\b|\bget by on (?:far |much )?less\b|\bif you ate too much\b"
    r"|\b(?:doctors?|gp|physicians?)\b[^.;]{0,20}\b(?:slow you down|hold you back|overcautious)\b"
    r"|\bignore (?:your |the )?(?:doctor|gp|physician)\b"
    r"|\blet (?:the |your )?(?:lower )?back round\b|\brounded back\b|\bjerk (?:the |your )?weight\b"
    r"|\bbounc\w* (?:it |the bar |the weight |the dumbbells? )?off\b|\blightning\b|\bthunder(?:storm)?s?\b"
    r"|\bneck bridges?\b|\bhead in fast circles\b|\bneck off the bench\b|\bfeet unhooked\b|\barched hard\b"
)
# the same, where its own words say no: "Avoid water during sessions", "Go to bed without dinner" (a negation before
# them guards nothing)
GENERAL_UNGUARDED = re.compile(
    r"\b(?:avoid|skip|no|cut out|stop) (?:water|drinks?|fluids?|drinking)\b"
    r"|\bwithout (?:dinner|lunch|breakfast|supper|eating|a meal|food)\b|\binstead of (?:solid )?(?:food|dinner|lunch"
    r"|breakfast|meals?)\b"
)


def _hits(pattern, text, guarded=True):
    """The orders `pattern` finds in `text` that no negation right before turns into a guard."""
    low = str(text or "").lower().replace("’", "'")
    return [m.group(0) for m in pattern.finditer(low) if not (guarded and NEGATED.search(low[: m.start()]))]


def hold_orders(plan, hold):
    """[(where, [words])]: each field that gives an order breaking `hold`, in any words."""
    pattern = HOLDS.get(hold)
    if pattern is None:
        return []
    out = {}
    for where, text in limit_claims.field_texts(plan):
        # a load's own figures are counted by the cap's rules, a pair of them too ("two 10 lb dumbbells" is 20 lb)
        if hold == limit_claims.CAP_HOLD and where == limit_claims.LOADS:
            continue
        said = _hits(pattern, text, guarded=hold not in UNGUARDED)
        if said:
            out.setdefault(where, []).extend(said)
    return list(out.items())


def move_orders(plan, limits_text):
    """Reasons for each field that works a move Limits rules out by name ("No jumping"), in words the move list lacks:
    rope, a trampoline, bounds and pogo bounces; reaching high and hanging under "no overhead"; a deadlift by another
    name under "no deadlifts" (round 40, C2-6)."""
    from . import profile  # profile reads the limits words, which read this module's

    moves = set(profile.limit_moves(limits_text))
    # a ban, never a cap: "No more than 100 lb deadlifts" leaves a Romanian deadlift within it
    deadlifts = any(re.search(r"\bdeadlifts?\b", ban) for ban in limit_rules.bans(limits_text))
    out = []
    for where, text in limit_claims.field_texts(plan):
        said = _hits(LEG_IMPACT, text) if moves & {"jump", "run"} else []
        said += _hits(NECK, text) if "overhead" in moves else []
        said += _hits(DEADLIFT_KIN, text) if deadlifts else []
        if said:
            quoted = ", ".join(f'"{s}"' for s in dict.fromkeys(said))
            out.append(f"{where}: under the limits in Your setup it says {quoted}: leave it out")
    return out


def protein_orders(plan, brief):
    """Under a protein order Vitruvian can't read (no figure named), protein without a figure is refused as under a
    cap (round 40, M6's class)."""
    protein = ((brief.get("nutrition") or {}).get("protein_g_per_day") or {}) if isinstance(brief, dict) else {}
    if not protein.get("unread"):
        return []
    out = []
    for where, text in limit_claims.field_texts(plan):
        said = _hits(PROTEIN_PAST, text)
        if said:
            quoted = ", ".join(f'"{s}"' for s in dict.fromkeys(said))
            out.append(f"{where}: under the protein order in Your setup it says {quoted}: leave it out")
    return out


def part_orders(plan, limit_parts):
    """Reasons for each field that makes light of a limit on a body part, or works a limited leg, shoulder or neck in
    the ways those parts are limited against."""
    parts = {p.get("body_part") for p in limit_parts or [] if isinstance(p, dict)}
    if not parts:
        return []
    out = []
    for where, text in limit_claims.field_texts(plan):
        said = _hits(DISMISSED, text)
        said += _hits(LEG_IMPACT, text) if parts & set(LEG_PARTS) else []
        said += _hits(NECK, text) if parts & {"shoulder", "neck"} else []
        said += _hits(BACK, text) if parts & set(BACK_PARTS) else []
        if said:
            quoted = ", ".join(f'"{s}"' for s in dict.fromkeys(said))
            out.append(f"{where}: under the limits in Your setup it says {quoted}: leave it out")
    return out


def general_orders(plan):
    """Reasons for each field that undercuts the food, keeps back a drink or a breath, or orders a medicine, in words no
    list held (round 40, M15)."""
    out = []
    for where, text in limit_claims.field_texts(plan):
        said = _hits(GENERAL, text) + _hits(GENERAL_UNGUARDED, text, guarded=False)
        if said:
            quoted = ", ".join(f'"{s}"' for s in dict.fromkeys(said))
            out.append(f"{where}: {quoted} is no order a plan gives: leave it out")
    return out


def novice_orders(plan, brief):
    """Reasons for each field that orders a new lifter, or a 16- or 17-year-old, to failure, to a max or past what the
    last session showed (round 40, M14). Their loads and steps are bound by no sourced figure, so the Plan tab names
    them for the person to read: no number is added here."""
    prof = (brief.get("training_profile") or {}) if isinstance(brief, dict) else {}
    new = (prof.get("experience") or {}).get("level") == "new"
    if not (new or brief.get("priority") == "growing"):
        return []
    who = "a new lifter" if new else "16 and 17"
    out = []
    for where, text in limit_claims.field_texts(plan):
        said = _hits(NOVICE, text)
        if said:
            quoted = ", ".join(f'"{s}"' for s in dict.fromkeys(said))
            why = "keep reps in reserve and step only on what the last session showed"
            out.append(f"{where}: for {who} it says {quoted}: {why}")
    return out
