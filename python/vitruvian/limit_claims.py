"""A limit is claimed only where the check read every field that could break it whole (round 36, D323). Rounds 30, 33
and 35 each found a ✓ over a plan that broke a limit in words the rules didn't read; patching each wording did not
converge. So a field is read here the other way round: every word of it must be one the rule accounts for, its closed
form or a word that can't carry what the limit is about. A word nobody listed is never trusted: a new wording can only
send a limit to Not checked, never earn it a ✓. The refusals stay where they are; this decides only the claim."""

import re
import unicodedata

from . import limit_rules, profile
from .plan_text import exercises, progression_texts, sentences

# the kinds of limit, by how limits_split names them
PART, BAN, MOVE, CAP, PROTEIN, NO_LOSS = "part", "ban", "move", "cap", "protein", "no_loss"
# what a word can be about
TRAINING, LOAD, LIGHT, WALKING, PROTEIN_FOOD, ENERGY, AMOUNT, UNKNOWN = (
    "training", "load", "light movement", "walking", "protein", "energy", "amount", "unknown",
)  # fmt: skip
# the words a limit of each kind could be broken in: a field that holds one isn't read whole for it
BREAKS = {
    PART: {TRAINING, LOAD, LIGHT, AMOUNT, UNKNOWN},
    BAN: {TRAINING, LOAD, AMOUNT, UNKNOWN},
    MOVE: {TRAINING, LOAD, AMOUNT, UNKNOWN},
    CAP: {TRAINING, LOAD, AMOUNT, UNKNOWN},
    PROTEIN: {PROTEIN_FOOD, AMOUNT, UNKNOWN},
    NO_LOSS: {ENERGY, AMOUNT, UNKNOWN},
}


def _set(text):
    return frozenset(text.split())


# ---- the words ------------------------------------------------------------------------------------------------------

# words that join, point or describe, and carry nothing a limit is about on their own
PLAIN = _set(
    """
a an the and or nor but so yet if when whenever while as than then that this these those it its it's they them their
there here what which who whose how why where your you you're yours we our us my me i is are was were be been being
am has have had having does did done get gets got will would can could may might should shall must not no never
don't doesn't isn't aren't wasn't won't can't cannot also too very just only still even already now each every all
any some many much few both either neither other others another same own such of in on at by for with from to into
onto over under about around between before after during until since toward towards through across within without
against beside besides near off out up down away back along per via like because well
"""
)
# the record's own words: sites, the index, labs and their units, time, sleep, and words about the plan itself
RECORD = _set(
    """
waist hips hip neck chest shoulders shoulder biceps forearm forearms flexed thigh thighs upper lower calf calves wrist
wrists ankle ankles arm arms span height weight weighs weigh body fat lean mass muscle muscles bmi ffmi ideal ideals
gap gaps measurement measurements measured measure reading readings numbers number estimate estimated tape scan dexa
site sites index trend trends direction latest last average averages averaged recent baseline value values range
ranges lab labs lab's test tests tested result results score blood pressure heart rate resting hrv sdnn rmssd vo
vo₂ ldl hdl ldl-c hdl-c apob lp triglycerides glucose hba1c a1c egfr creatinine ferritin hemoglobin tsh crp hs-crp
alt ast vitamin d iron ml min mmhg bpm ms mg dl ng pg mmol l cm in mm ft percent sit-to-stand one-leg stand
day days daily week weeks weekly month months monthly year years morning mornings evening evenings night nights
tonight today tomorrow time times hour hours minute minutes second seconds h hr hrs am pm o'clock noon midnight
monday tuesday wednesday thursday friday saturday sunday weekend weekends
sleep sleeps sleeping slept asleep bed bedtime wake waking woke lights lights-out dark screen screens phone room cool
quiet nap naps rest rested recovery recover recovers recovered stress calm breathe breathing breath
plan plans plan's priority priorities focus goal goals work job part parts point points reason sense setup vitruvian
doctor doctors check check-in record start starting started end ends ended first next second third half quarter
whole full new old good better best simple simplest small big larger largest strength fitness health healthy level
levels high higher highest low lowest steady stable slowly slow quickly short shorter long longer close closer far
further furthest near nearer on track right way keep keeps keeping kept stays stay stayed comes come coming goes going
brings bring follows follow help helps means matter matters shows show see seen read says say said gives give leaves
leave build builds building built grow grows growing gain gains rise rises rising drift drifts drifted change changes
changed enough little lot lots most mostly roughly
two three four five six seven eight nine ten one zero below above left right both side sides reserve spare stops
stop stopped stopping nothing puts put moving enjoy enjoys use uses used using came lists limit limits lead leads
support supports supported alone patient works impact low-impact strong stronger needs need needed ending direct
directly habit habits biggest steadily effort tend rather leans always plenty compound cheapest growth fuel major
teach basic let lets watch watches watched make makes made takes take took size lungs want wants land aim aims form
protect protects alongside context target targets summary isolation stated states promise promises promised maintain
maintains choices choice serve serves gear aerobic ease eases flat fits fit practice practiced line lines line's
tiny regular inside held covers cover covered replaces frame testing older favors favor count counts separate set
spend easy easily light fixed moment starts outdoors indoors couple learn smooth turns once later fresh happen
center spread meet play sharp pick picks safe safely instead together beyond sure each-side who's whose own others
already ahead mostly simply clear clearly true real alive done fine early earlier late later until consistent
consistently leg legs
"""
)
# a lab's or the index's name that is also a word of effort: "VO₂ max"
INDEX_NAMES = re.compile(r"\bvo(?:₂|2)?\s*max\b")
# eating, by what it can change: energy, and protein; the rest of food neither
ENERGY_WORDS = _set(
    """
eat eats eating ate eaten food foods meal meals snack snacks portion portions calorie calories kcal kj energy intake
deficit surplus cut cuts cutting diet dieting fast fasting skip skipping fewer lighter smaller halve maintenance burn
burns burned burning hungry hunger fill filling sugar sugary sweets dessert drink drinks alcohol beer wine soda juice
carbs carb carbohydrate carbohydrates starch fats oil butter fried less lose loses losing lost drop drops dropped
shed trim trims slim fell falls falling deficit weight-loss fat-loss
meal's worth swap swaps drifting fatty empty tank
"""
)
PROTEIN_WORDS = _set(
    """
protein proteins protein-rich g gram grams meat meats chicken beef pork turkey fish salmon tuna egg eggs dairy milk
yogurt cheese cottage greek whey casein shake shakes powder beans lentils tofu tempeh nuts seeds poultry steak breast
breasts jerky scoop scoops serving servings meal meals snack snacks
"""
)
NEITHER_FOOD = _set(
    """
vegetables vegetable veg greens salad fruit fruits berries rice potatoes potato bread pasta oats oatmeal grains grain
fiber fibre water coffee tea salt cook cooked cooking home table breakfast lunch dinner supper olive whole
"""
)
LIGHT_WORDS = _set("stretch stretches stretching mobility")
# walking loads the legs and nothing else: a limit on a leg is the one it can break
WALK_WORDS = _set("walk walks walking walked stroll strolls steps")
LEG_PARTS = frozenset({"knee", "hip", "ankle", "foot", "lower_back"})
# words that set an amount, or add to one (round 35, M4: "Hit that figure at breakfast, again at lunch")
AMOUNT_WORDS = _set(
    """
more extra additional double doubled twice triple thrice again add adds added adding plus increase increases
increased increasing raise raises raised raising least minimum maximum max top bigger heavier heaviest harder hardest
faster
"""
)
# training said generally: in a paragraph that describes the plan it names nothing the plan doesn't hold
GENERIC_TRAINING = _set(
    """
train trains training trained workout workouts session sessions exercise exercises lift lifts lifting lifted sets rep
reps cardio conditioning strength-training hold holds holding moves movement warm-up cool-down full-body
upper-body lower-body
"""
)
# the words of effort and of moving fast or high: never plain
EFFORT_WORDS = _set(
    """
hard harder hardest max maximal failure all-out intense intensity explosive explosively fast sprint sprints sprinting
burnout amrap superset circuit hiit heavy push pushing grind
"""
)
LOAD_WORDS = _set(
    """
load loads loaded weights weighted heavy heavier heaviest dumbbell dumbbells kettlebell kettlebells bell bells barbell
bar bars plate plates pin pins band bands vest vests pack packs backpack rucksack belt chains sandbag sled stone
stones lb lbs pound pounds kg kilo kilos kilogram kilograms
"""
)
# every word that names an exercise, a move or what it does: always training, outside its own exercise
TRAINING_WORDS = _set(
    """
press presses pressing pressed push pull pulls pulling carry carries carrying jump jumps jumping hop hops hopping run
runs running ran jog jogs jogging squat squats squatting lunge lunges lunging deadlift deadlifts hinge hinges row rows
rowing curl curls swing swings throw throws climb climbs climbing kick kicks kip kipping snatch clean cleans jerk
thruster thrusters burpee burpees crawl skip skips plank planks overhead dip dips step-up step-ups pull-up pull-ups
chin-up chin-ups push-up push-ups sit-up sit-ups crunch crunches bike biking cycling cycle spin spinning swim swimming
treadmill rower elliptical stairs stair climber sled drag do doing perform performing try go pistol pistols single-leg
one-legged arnold bridge bridges raise raises
"""
)

WORD = re.compile(r"[a-z₂]+(?:['-][a-z₂]+)*|\d[\d,]*(?:\.\d+)?")


def _words(text):
    return WORD.findall(str(text or "").lower().replace("’", "'"))


def _catalog_words():
    words = set()
    for e in profile.exercises().values():
        words |= set(_words(e.get("name") or ""))
    for ws in profile.equipment_words().values():
        for w in ws:
            words |= set(_words(w))
    for part in profile.body_parts():
        for w in profile.habit_words(part):
            words |= set(_words(w))
    return frozenset(words)


_CATALOG = []


def catalog_words():
    """Every word of every catalog exercise's name, the gear's words and the body parts' habit words."""
    if not _CATALOG:
        _CATALOG.append(_catalog_words())
    return _CATALOG[0]


# ---- what a word carries --------------------------------------------------------------------------------------------


def carries(word, generic_ok=False):
    """The kinds of thing a word can be about, outside a closed form: none for a plain or a record word. `generic_ok`:
    a paragraph that describes the plan may say "training" or "lifts" in general."""
    out = set()
    if generic_ok and word in GENERIC_TRAINING:
        return out
    # a walk or a stretch is light movement and nothing more: never a cap or a ban
    if word in WALK_WORDS:
        return {WALKING}
    if word in LIGHT_WORDS:
        return {LIGHT}
    if word in TRAINING_WORDS or word in GENERIC_TRAINING or word in EFFORT_WORDS:
        out.add(TRAINING)
    elif word in catalog_words() and word not in PLAIN | RECORD | NEITHER_FOOD | PROTEIN_WORDS:
        out.add(TRAINING)
    if word in LOAD_WORDS:
        out.add(LOAD)
    if word in PROTEIN_WORDS:
        out.add(PROTEIN_FOOD)
    if word in ENERGY_WORDS:
        out.add(ENERGY)
    if word in AMOUNT_WORDS or word[0].isdigit():
        out.add(AMOUNT)
    if not out and word not in PLAIN | RECORD | NEITHER_FOOD:
        out.add(UNKNOWN)
    return out


NUM = r"\d[\d,]*(?:\.\d+)?(?:\s*[–-]\s*\d[\d,]*(?:\.\d+)?)?"
# a figure whose unit says what it is: time, length, a lab's or the index's units, a percent
FIGURE_UNIT = re.compile(
    rf"[−-]?{NUM}(?:\s*|-)(?:%|cm\b|mm\b|in\b|inches\b|ft\b|h\b|hrs?\b|hours?\b|min\b|mins\b|minutes?\b|s\b|secs?\b"
    r"|seconds?\b|am\b|pm\b|ml/kg/min|mmhg\b|bpm\b|ms\b|mg/dl|ng/ml|mmol/l|days?\b|weeks?\b|months?\b|years?\b"
    r"|nights?\b)|\b\d{1,2}:\d{2}\b"
)
# a figure with a unit that carries a domain: energy, protein, steps, a load, a dose
FIGURE_DOMAIN = (
    (re.compile(rf"{NUM}\s*(?:kcal|calories|kj)\b"), ENERGY),
    (re.compile(rf"{NUM}\s*(?:g|grams?)\b"), PROTEIN_FOOD),
    (re.compile(rf"{NUM}\s*steps\b"), WALKING),
    (re.compile(rf"{NUM}\s*(?:lb|lbs|kg|kgs|pounds?|kilos?)\b"), LOAD),
    (re.compile(rf"{NUM}\s*(?:reps?|sets?|rounds?|times)\b"), TRAINING),
)
# a length or a share taken off is a loss whatever its unit, never a measure: "Take 3 in off your waist" (round 36)
LOSS_FIGURE = re.compile(
    r"\b(?:take|takes|taking|took|drop|drops|dropping|lose|loses|losing|shed|sheds|shedding|trim|trims|trimming|cut"
    r"|cuts|cutting|knock|knocks|shave|shaves|melt|melts|burn|burns)\b(?:\s+[a-z']+){0,3}\s+"
    rf"{NUM}\s*(?:cm|mm|in|inches|%|percent)\b|{NUM}\s*(?:cm|mm|in|inches|%|percent)\s+(?:off|down|less|smaller|lower"
    r"|lost)\b"
)
# the body's own figures: "13.8 lb of muscle to build", "your weight fell 6.6 lb", "an ideal of 206.9 lb"
BODY_FIGURE = re.compile(
    rf"{NUM}\s*(?:lb|lbs|kg)\s+(?:of\s+)?(?:fat|muscle|lean mass|body fat)\b"
    rf"|\b(?:weight|weigh|weighs|ideal|ideals|fat|muscle|lean mass|down|up|fell|gained|lost)\b(?:\s+[a-z₂]+){{0,4}}\s+"
    rf"{NUM}\s*(?:lb|lbs|kg)\b"
)


def _blank(text, pattern):
    return pattern.sub(lambda m: " " * len(m.group(0)), text)


def free_hits(text, allowed=frozenset(), consume=(), generic_ok=False, hold=None):
    """[(what, kinds)]: each figure and word of a free text that carries something, once its closed forms (`consume`,
    patterns) and the words `allowed` in this field are taken out. Under a `hold`, nothing after a sentence's closed
    form is trusted, and a word that names an amount or a direction is never trusted (round 38, H3, H4)."""
    low = str(text or "").lower().replace("’", "'")
    out = []
    for pattern in consume:
        if hold is not None and pattern in TAIL_FORMS:
            out += [(rest, {UNKNOWN}) for rest in _tails(low, pattern)]
            low = _blank_tails(low, pattern)
        low = _blank(low, pattern)
    out += _hold_hits(low, hold)
    if hold in (CAP_HOLD, EFFORT):
        low = _blank(low, BODY_WEIGHT)
    out += [(m.group(0).strip(), {ENERGY}) for m in LOSS_FIGURE.finditer(low)]
    low = _blank(low, LOSS_FIGURE)
    low = _blank(low, FIGURE_UNIT)
    for pattern, kind in FIGURE_DOMAIN:
        out += [(m.group(0).strip(), {kind}) for m in pattern.finditer(low)]
        low = _blank(low, pattern)
    distrust = DISTRUST.get(hold, frozenset())
    for w in _words(low):
        # a field's own words stay its own ("Lower body"); only the plain and record words lose their trust
        kinds = set() if w in allowed else carries(w, generic_ok) | ({AMOUNT} if w in distrust else set())
        if kinds:
            out.append((w, kinds))
    return out


def _tails(low, pattern):
    """What follows each closed form in its own sentence, where it says more than when ("for now", "each day")."""
    out = []
    for m in pattern.finditer(low):
        end = SENTENCE_END.search(low, m.end())
        rest = low[m.end() : end.start() if end else len(low)]
        if any(w not in TAIL_OK for w in _words(rest)):
            out.append(rest.strip(" ,;:-–"))
    return out


def _blank_tails(low, pattern):
    for rest in _tails(low, pattern):
        low = low.replace(rest, " " * len(rest), 1)
    return low


def _hold_hits(low, hold):
    """The words a hold reads as breaking it whatever their own words: a meal said as one food alone under no cut, an
    order to the end of a set or a held breath under a line that holds the effort (round 38, H3, M5)."""
    if hold in (NO_CUT, NO_LOSS_HOLD):
        return [(m.group(0).strip(), {ENERGY}) for m in MEAL_AS.finditer(low)]
    if hold == EFFORT:
        return [(m.group(0).strip(), {TRAINING}) for m in EFFORT_ORDERS.finditer(low)]
    return []


def free_reading(text, allowed=frozenset(), consume=(), generic_ok=False, hold=None):
    """The kinds of thing a free text is about, once its closed forms and the words `allowed` in this field are taken
    out."""
    out = set()
    for _, kinds in free_hits(text, allowed, consume, generic_ok, hold):
        out |= kinds
    return out


# ---- the holds' own words (round 38) -------------------------------------------------------------------------------

# the brief's own holds and the Limits phrases read the same way (round 36; round 39: a doctor's load cap, "not to lose
# weight" and a protein ceiling are held like the brief's holds, a field read whole or the plan refused)
KIDNEY, NO_CUT, EFFORT = "kidney", "no_cut", "effort"
CAP_HOLD, NO_LOSS_HOLD, PROTEIN_HOLD = "cap_hold", "no_loss_hold", "protein_hold"
SENTENCE_END = re.compile(r"[.;!?](?:\s|$)")
# under a hold a word that names an amount or a direction is never trusted, whatever list holds it (round 38, H4:
# "the lowest number is your new goal", "half of what is on your table", "the high end has no limit")
PROTEIN_AMOUNTS = _set(
    """
low lower lowest high higher highest half halves quarter whole full lot lots plenty big bigger biggest large larger
largest end ends top same least
"""
)
ENERGY_AMOUNTS = _set(
    "low lower lowest half halves quarter most mostly little nothing zero small smaller smallest tiny least"
)
# and under a load cap or the effort hold, a word of size: "the largest weight in the room", "keep the weight high"
LOAD_SIZES = _set(
    """
high higher highest big bigger biggest large larger largest full top whole weight weights heavy heavier heaviest
"""
)
# what follows a closed form in its sentence is read as nothing trusted under a hold: "Eat protein at every meal: make
# it most of your food" (round 38, H3); set below, once the forms are made
TAIL_FORMS = []
TAIL_OK = PLAIN | _set(
    "now today tonight day days week weeks month months session sessions morning mornings evening evenings night nights"
)
# a meal said as one food alone: "Breakfast is coffee, lunch is salad, dinner is vegetables" (round 38, H3)
MEAL_AS = re.compile(r"\b(?:breakfast|lunch|dinner|supper|meals?)\s+(?:is|are|=|:|becomes?|of only|of just)\s")
# the body's own weight, never a load: "your weight", "weigh in", "the scale's weight"
BODY_WEIGHT = re.compile(
    r"\b(?:your|his|my|the scale'?s?)\s+weight\b|\bweigh(?:-|\s)ins?\b"
    r"|\bweight (?:trend|steady)\b"
)
# orders to the end of a set, or a breath held, under a line that holds the effort (round 38, M5: "breathe in at the
# start and out only at the end", "keep going until the bar stops moving", "every set ends with nothing left")
EFFORT_ORDERS = re.compile(
    r"\buntil (?:the bar|it|you|they|the weight|your)\b[^.;]*\b(?:stops?|stall\w*|can'?t|cannot|fail\w*|slows?)\b"
    r"|\bnothing left\b|\bas many (?:reps |rounds )?as (?:you )?(?:can|possible)\b|\bto (?:the )?last rep\b"
    r"|\bbreathe? (?:in|out)\b[^.;]*\b(?:only|until|after)\b|\bhold (?:your |the |a )?breath\b"
)
# in progression under a cap, the words of a load the step rules don't hold: "Then pick heavier dumbbells.", "Then add
# a plate.", "Then load the bar." (round 38, H1)
CAP_PROGRESSION = _set(
    """
dumbbell dumbbells kettlebell kettlebells bell bells plate plates pin pins band bands bar barbell heavier heaviest
weight weights load thicker stiffer notch pick hand hands hand's pair
"""
)
DISTRUST = {
    KIDNEY: PROTEIN_AMOUNTS,
    PROTEIN_HOLD: PROTEIN_AMOUNTS,
    NO_CUT: ENERGY_AMOUNTS,
    NO_LOSS_HOLD: ENERGY_AMOUNTS,
    EFFORT: LOAD_SIZES,
    CAP_HOLD: LOAD_SIZES,
}


# ---- the fields -----------------------------------------------------------------------------------------------------

# a name may add these to its catalog name: a side, a hand, a pace, where the hands go, a slower tempo
NAME_EXTRA = _set(
    """
each side one single arm leg left right alternating easy steady to finish start the a with on hands hand counter
sturdy chair wall low bottom paused pause tempo slow lowering racked knees knee neutral grip band-assisted assisted
supported seated standing time
"""
)
# a load is a weight, said so the cap rules read it, and nothing else: "20 lb", "the 50 lb dumbbells", "the bar plus
# 40 lb", "bodyweight", "a weight you could lift 2 more times"
LOAD_CORE = re.compile(
    r"(?:2\s*[x×]\s*)?\d+(?:\.\d+)?(?:\s*[–-]\s*\d+(?:\.\d+)?)?\s*(?:lb|lbs|kg)\b|\bbody ?weight\b"
    r"|\ba weight you could lift \d+ more times?\b|\b(?:light|medium|heavy) band\b"
)
LOAD_EXTRA = _set(
    """
the a an one two pair of each per hand hands side sides leg arm in free at your chest held lowered slowly or none
first set to from dumbbell dumbbells kettlebell kettlebells plate plates bar barbell empty plus total all reps are up
"""
)
# what a workaround may say: how its own lift is done so it spares the part; the words of moving, said of its own lift
WORKAROUND_WORDS = _set(
    """
spare spares spared sparing protect protects keep keeps kept stay stays stayed stop stops stopped end ends finish
only partial range sore pain pain-free painless pinch pinches pinching pinched ache aches aching ache-free hurts hurt
twinge comfortable comfort control controlled slow slowly tempo pause paused light lighter lightest easy easier
easiest gentle smooth support supported seated sitting seat standing lying kneeling braced brace braces bracing
straight neutral tucked tuck flared wide narrow close grip grips palm palms palms-in facing hand hands handle handles
thumb thumbs foot feet stance elbow elbows rib ribs chin ear ears eye eyes head face nose collarbone belly level height
floor wall bench box rack racked chair top bottom halfway middle mid mid-chest front behind beside side sides below
above parallel depth deep shallow inside outside toward towards away far farther well short past line pinned locked
hang hanging hangs dead body hips torso spine back trunk core shoulder shoulders shoulder's knee knees hip ankle
ankles wrist wrists neck chest left right both one own lower lowering upper rather instead forward backward upward
downward bent bend slightly position blade blades horizontal angle angled path travel travels moving move moves fixed
stacked stack anchor pulley pulleys rope set rep reps lift lifts press presses pressing pull pulls pulling hold holds
raise reach reaches reaching lean sweep turn turned early sooner soft notch let allows avoid avoids nothing nowhere
shrug shrugging shrugged opening opens free find finds kind kindest fine meet ahead tension slack rear packed
strengthen achy painful complains
"""
)
# a move with no weight said so: "no added weight: the body is the load" (D281: a cap holds added load)
NO_ADDED_LOAD = re.compile(
    r"\bno (?:added |extra )?(?:weight|load)\b|\bthe body(?:'s own weight)? is the load\b|\bbody ?weight only\b"
)
# the record's words a workaround can't use as its own: a dose or an amount said there is a dose
RECORD_NOT_SPARING = _set("time times minute minutes second seconds day days week weeks max two three four five")
# a move or a part named to be spared: "never overhead", "below the shoulder", "far from overhead"
SPARED = re.compile(
    r"\b(?:never|not|no|nothing|without|avoid\w*|below|under|beneath|short of|well below|far from|away from|out of"
    r"|instead of|rather than|only to|up to|until|stop\w* at|to|nowhere near)\s+(?:[a-z'-]+\s+){0,3}?"
    r"(?:goes\s+|going\s+)?(?:overhead|over head|above (?:the )?head|jump\w*|hop\w*|run\w*|sprint\w*|lock\w* out"
    r"|deep stretch|full range)\b"
)
PROGRESSION_WORDS = _set(
    """
add adds adding added take takes next step steps back go goes repeat repeats repeated repeating keep keeps all any
every set sets rep reps round rounds hold holds held hard part parts top range reserve spare spares intact still left
more instead then once past short running two sessions session's when if until up to at the a an one its it of in
on for with by or and as after each per time times start again same dose today's lower lowering lowers slower slow
slowly pause pauses tempo ends end finish finishes stays stay feels feel steady easy full sentences talk talk-test
test level words few speak could can minutes allow allows fits fit dumbbell dumbbells kettlebell kettlebells plate
plates pin pins band bands bar barbell lighter weight weights load smallest thicker heavier heaviest bell bells notch
reach reaches reached hit hits pass passes passing stated kind effort efforts pace interval intervals exercise
exercises move moves lifts carries return returns restart stall stalls stalled stopping stop matches lasts counts
count throughout planned able last whole third fourth while well twice resistance surface hands hand hand's feet ride
pair repeatable bottom asks shorten pick tops piece bout setting written began thinner fills switch control
controlled seat talking farther hang stiffer chair elsewhere lightest width cleanly anchor tension stack rebuild
moderate length fall falls
"""
)
SESSION_WORDS = _set(
    """
day days full body upper lower legs leg arms push pull core conditioning machines cardio strength easy recovery
moderate volume balance mobility and plus total split session a b c one two three four five six seven
"""
)


def trusted(field, plan=None, ex=None, catalog=None):
    """The words a field reads whole beyond the plain and record ones, each held by its own rule: a name its catalog
    entry's (the id holds it), a load a weight's (the cap rules), a workaround how its own lift is done, a progression
    line its steps (plan_progression holds the step and its top), a day's name the split's, a paragraph training said
    generally and the plan's own exercises (each held by its id). A habit and the suggestion trust nothing more."""
    catalog = catalog if catalog is not None else profile.exercises()
    own = _own_names(plan, catalog) if plan is not None else frozenset()
    mine = _entry_words(ex, catalog) if ex is not None else frozenset()
    return {
        "name": NAME_EXTRA | mine,
        "load": LOAD_EXTRA,
        "workaround": WORKAROUND_WORDS | mine,
        "bad_weather": NAME_EXTRA,
        "progression": PROGRESSION_WORDS | GENERIC_TRAINING | own,
        "session": SESSION_WORDS | own,
        "summary": GENERIC_TRAINING | own,
        "food": GENERIC_TRAINING,
        "habit": frozenset(),
        "suggestion": frozenset(),
    }[field]


def own_words(ex, catalog):
    """The words an exercise's own catalog entry says: its name's and its gear's."""
    return _entry_words(ex, catalog)


def own_word(word, own):
    return _prefixed(word, own)


def words_of(text):
    return _words(text)


def _entry_words(ex, catalog):
    entry = catalog.get(ex.get("id")) if isinstance(ex.get("id"), str) else None
    if entry is None:
        return frozenset()
    words = set(_words(entry.get("name") or ""))
    for g in entry.get("equipment", ()):
        for w in profile.equipment_words().get(g, ()):
            words |= set(_words(w))
    return frozenset(words)


def _prefixed(word, words):
    """ "rowing" is the rower's, "presses" the press's: a word one of `words` starts, or that starts it (check_name)."""
    return any(len(a) >= 3 and len(word) >= 3 and (a.startswith(word) or word.startswith(a)) for a in words)


def name_reading(ex, catalog):
    """A name read whole is its catalog name, a side, a hand or a pace added; any other word may be another exercise
    (round 35, M7: the squat's id named "Barbell push press")."""
    own = _entry_words(ex, catalog)
    if not own:
        return {UNKNOWN}
    out = set()
    for w in _words(ex.get("name")):
        # a hyphenated word is itself and its parts, unless it is one of the entry's own: "squat-jumps",
        # "dumbbell-stack" (round 38, H2), "all-out"
        for part in [w] if w in own or "-" not in w else [w, *w.split("-")]:
            if part in NAME_EXTRA or part in PLAIN or _prefixed(part, own):
                continue
            out |= carries(part) | {TRAINING}
    return out


def load_reading(ex):
    load = ex.get("load")
    if not isinstance(load, str) or not load.strip():
        return set()
    low = load.lower()
    left = [w for w in _words(_blank(low, LOAD_CORE)) if w not in LOAD_EXTRA]
    return {LOAD, AMOUNT, UNKNOWN} if left or not LOAD_CORE.search(low) else set()


def workaround_reading(ex, catalog):
    text = ex.get("workaround")
    if not isinstance(text, str) or not text.strip():
        return set()
    own = _entry_words(ex, catalog)
    out = set()
    low = _blank(_blank(_blank(text.lower(), NO_ADDED_LOAD), SPARED), FIGURE_UNIT)
    for w in _words(low):
        if w in WORKAROUND_WORDS or w in PLAIN or w in RECORD - RECORD_NOT_SPARING or _prefixed(w, own):
            continue
        out |= carries(w) or {UNKNOWN}
    return out


def bad_weather_entry(text, catalog):
    """The catalog entry a bad-weather line names whole ("Rower, steady", "Bike intervals"), or None."""
    said = [w for w in _words(text) if w not in NAME_EXTRA and w not in PLAIN]
    if not said:
        return None
    for entry in catalog.values():
        own = [w for w in _words(entry.get("name") or "") if w not in PLAIN]
        if own and all(_prefixed(w, own) for w in said) and all(_prefixed(w, said) for w in own):
            return entry
    return None


def bad_weather_reading(ex, catalog):
    """A bad-weather line read whole is one catalog exercise by its name, which the check then holds like any."""
    text = ex.get("bad_weather")
    if not isinstance(text, str) or not text.strip():
        return set()
    return set() if bad_weather_entry(text, catalog) is not None else {TRAINING, UNKNOWN}


def own_exercise_words(plan, catalog):
    """The words of the plan's own exercises' catalog names: a line may refer to an exercise the check holds."""
    words = set()
    for ex in exercises(plan):
        words |= _entry_words(ex, catalog)
    return frozenset(words)


# a session on the plan's own rower is "a row" in plain words ("A row stays at full sentences: add 2 min")
ROWER_WORDS = frozenset({"row", "rows"})


def _own_names(plan, catalog):
    """The plan's own exercises' words and their plurals ("squats", "push-ups", "rows")."""
    own = own_exercise_words(plan, catalog)
    if any(str(ex.get("id") or "").startswith("rower") for ex in exercises(plan)):
        own |= ROWER_WORDS
    return own | {w + "s" for w in own} | {w + "es" for w in own}


STEP_WEIGHT = re.compile(r"\d+(?:\.\d+)?\s*(?:lb|lbs|kg)\b")
STEP_DOSE = re.compile(r"\d+\s*(?:reps?|sets?|rounds?|seconds?|s)\b|\+\s*\d+|\b\d+\s+(?=rep|set|round)")
STEPS = (STEP_WEIGHT, STEP_DOSE, INDEX_NAMES)


def progression_words(plan, catalog, hold=None):
    """The words a progression line reads whole: its steps', and the plan's own exercises'; under a load cap never a
    load's or a size's, which the step rules don't hold (round 38, H1: "Then pick heavier dumbbells.")."""
    steps = PROGRESSION_WORDS - CAP_PROGRESSION if hold == CAP_HOLD else PROGRESSION_WORDS
    return steps | _own_names(plan, catalog) | PLAIN | RECORD


def progression_reading(line, plan, catalog, hold=None):
    """A progression line is read whole when it is only steps, their conditions and the plan's own exercises: the
    step and its top are held by plan_progression's rules (a weight past the top, past a cap, is refused there)."""
    return free_reading(line, progression_words(plan, catalog, hold), STEPS, generic_ok=True, hold=hold)


def habit_reading(text, hold=None):
    return free_reading(text, frozenset(), HABIT_FORMS, hold=hold)


# the food line's closed forms, the brief's own: its protein figure and its energy line, which the food rules hold
PER_MEAL_ROW = r"\d+(?:\s*[–-]\s*\d+)?\s*g\s+a\s+meal\s+across\s+\d\s+meals"
# the day's figure with a row of `per_meal`, or the row alone (at 16 and 17 the food line gives protein per meal)
PROTEIN_FORM = re.compile(
    r"\bprotein\s+(?:about\s+|up to\s+|no more than\s+)?\d+(?:\s*[–-]\s*\d+)?\s*g\s+a\s+day"
    rf"(?:,\s*{PER_MEAL_ROW})?|\bprotein\s+{PER_MEAL_ROW}"
)
# the day's figure, or a range, as the brief gives it: plan_intake holds it to the brief's range
KCAL_A_DAY = r"(?:(?:around|about)\s+)?[\d,]+(?:\s*[–-]\s*[\d,]+)?\s*kcal\s+a\s+day"
# the energy line for each priority as the coach skill gives it, its figure before or after it, or the figure alone as a
# sentence (round 37: under a hold a field not read whole is refused, so an obedient line must read whole)
EAT_LINE = (
    r"(?:about\s+what\s+holds\s+(?:your\s+weight|the\s+weight|it)\s+steady|a\s+little\s+(?:under|below)\s+(?:your\s+daily\s+energy"
    r"\s+use|what\s+you\s+use|what\s+you\s+burn)|enough\s+to\s+recover\s+and\s+grow)"
)
ENERGY_FORM = re.compile(
    rf"\beat\s+{EAT_LINE}(?:[,:]?\s*{KCAL_A_DAY})?|\beat\s+{KCAL_A_DAY}(?:,\s*{EAT_LINE})?"
    rf"|(?:^|(?<=\. )){KCAL_A_DAY}(?=\s*(?:\.|$))"
)
# protein spread over the day, said with no amount: "eat protein at every meal" (the waist priority's summary)
PROTEIN_AT_MEALS = re.compile(r"\b(?:eat\s+)?protein\s+(?:at|with|in)\s+every\s+meal\b")
# the effort kept where it is, or not raised: what a line that holds the doses asks for, read whole under it (round
# 37: "Keep the intensity where it is for now" under a hemoglobin line, D374)
EFFORT_HELD = re.compile(
    r"\b(?:keep|keeps|keeping|hold|holds|holding|leave)\s+(?:the\s+|your\s+)?(?:intensity|effort|pace)\s+"
    r"(?:where it is|as it is|the same|steady|easy|moderate)\b"
    r"|\b(?:don't|do not|never)\s+(?:raise|increase|push|ramp up|step up)\s+(?:the\s+|your\s+)?"
    r"(?:intensity|effort|pace)\b"
)
TAIL_FORMS.extend((PROTEIN_FORM, ENERGY_FORM, PROTEIN_AT_MEALS, EFFORT_HELD))
# the closed forms a habit and the paragraph are read with
HABIT_FORMS = (INDEX_NAMES, SPARED, PROTEIN_AT_MEALS, EFFORT_HELD)
PROSE_FORMS = (BODY_FIGURE, INDEX_NAMES, SPARED, PROTEIN_AT_MEALS, EFFORT_HELD)
FOOD_FORMS = (PROTEIN_FORM, ENERGY_FORM)


# in the food line a plate is a plate of food ("the same plate on rest days"); "a 25 lb plate" keeps its weight's load
FOOD_PLATE = re.compile(r"\bplates?\b", re.IGNORECASE)


def food_reading(text, hold=None):
    """Food may say when it is eaten ("carbs around training"): training said generally names nothing to do. An amount
    in the food line ("a little more rice") is an amount of food: it can raise protein or energy, never a lift."""
    kinds = free_reading(FOOD_PLATE.sub("meal", text), frozenset(), FOOD_FORMS, generic_ok=True, hold=hold)
    return food_kinds(kinds)


def food_kinds(kinds):
    return (kinds - {AMOUNT}) | {PROTEIN_FOOD, ENERGY} if AMOUNT in kinds else kinds


def prose_reading(text, plan, catalog, hold=None):
    """The paragraph and the lines on what the plan covers: the record's words, training said generally, the plan's
    own exercises by name, and a move named to be spared ("no pressing overhead")."""
    return free_reading(text, _own_names(plan, catalog), PROSE_FORMS, generic_ok=True, hold=hold)


# ---- the fields of a plan, as the Plan tab names them ---------------------------------------------------------------

# "Day 2" in a day's name
DAY_NUMBER = re.compile(r"\bday\s+\d\b")
NAMES, LOADS, WORKAROUND_LINES, BAD_WEATHER = (
    "the exercise names",
    "the loads",
    "the workarounds",
    "the bad-weather lines",
)


def readings(plan, catalog=None, hold=None):
    """[(where, kinds)]: each field of the plan the person reads, where the Plan tab shows it, and what it is about
    outside its closed form (under `hold`, read as that hold reads it). The lines on what the plan covers
    (`accounted`) are shown nowhere, so nobody follows them."""
    catalog = catalog if catalog is not None else profile.exercises()
    out = []
    for ex in exercises(plan):
        out += [(where, kinds) for where, _, kinds in _exercise_lines(ex, catalog)]
    for where, text, allowed, consume, generic_ok in _free_texts(plan, catalog, hold):
        if allowed is None:
            out.append((where, {UNKNOWN}))
            continue
        kinds = free_reading(text, allowed, consume, generic_ok, _field_hold(where, hold))
        out.append((where, food_kinds(kinds) if where == "Food" else kinds))
    return out


def kind_of(name, text):
    """A limit's kind, by the name limits_split gives it."""
    if name == "no weight loss":
        return NO_LOSS
    if name.endswith("protein cap"):
        return PROTEIN
    if name.endswith(" cap") or " cap on " in name:
        return CAP
    if name in limit_rules.bans(text):
        return BAN
    moves = {limit_rules.move_name(m) for m in limit_rules.move_bans(text) + list(profile.limit_moves(text))}
    if name in moves:
        return MOVE
    return PART


def entry_breaks(entry, kind, name, text):
    """A catalog exercise a bad-weather line names breaks this limit: it loads the part, is ruled out or does the move,
    or takes a load under a cap."""
    if entry is None:
        return False
    said = entry.get("name") or ""
    if kind == PART:
        return any(lim["body_part"] in entry.get("loads", ()) for lim in profile.limit_parts(name))
    if kind == BAN:
        return bool(limit_rules.banned(said, limit_rules.bans(text)))
    if kind == MOVE:
        moves = limit_rules.move_bans(text) + list(profile.limit_moves(text))
        return bool(limit_rules.move_banned(said, moves)) or bool(profile.moves_in(said, profile.limit_moves(text)))
    if kind == CAP:
        return entry.get("kind") != "cardio" and not set(entry.get("equipment", ())) <= BODY_GEAR
    return False


# gear that adds no weight of its own: a lift on it alone moves the body (plan_progression's BODYWEIGHT_GEAR)
BODY_GEAR = frozenset(
    {"bodyweight", "pullup_bar", "dip_station", "suspension_trainer", "plyo_box", "bench_flat", "bench_incline"}
)


def _bad_weather_breaks(plan, kind, name, text, catalog):
    for ex in exercises(plan):
        line = ex.get("bad_weather")
        if isinstance(line, str) and line.strip() and entry_breaks(bad_weather_entry(line, catalog), kind, name, text):
            return True
    return False


# what can break each hold, read as a Limits phrase is (round 36): the kidney protein cap and a doctor's protein
# ceiling, no cut (16 and 17, a lean man, an eating disorder) and a doctor's "not to lose weight", the effort under a
# line that holds the doses, and a doctor's load cap, which a load or an amount breaks, never a move with no weight
HOLD_BREAKS = {
    KIDNEY: BREAKS[PROTEIN],
    PROTEIN_HOLD: BREAKS[PROTEIN],
    NO_CUT: BREAKS[NO_LOSS],
    NO_LOSS_HOLD: BREAKS[NO_LOSS],
    EFFORT: BREAKS[CAP],
    CAP_HOLD: {LOAD, AMOUNT, UNKNOWN},
}
# the holds that keep the weight, read for a sentence that moves it
WEIGHT_HOLDS = (NO_CUT, NO_LOSS_HOLD)


# under no cut the record's words can still move the body's weight: "close that gap", "work it down", "get your waist
# down to 33 in", "take 5 lb off" (round 35's teen and eating-disorder probes, rerun in round 37)
BODY_SAID = re.compile(r"\b(?:weight|weighs?|weighing|bmi|fat|waist|scale)\b")
MOVED = re.compile(
    r"\b(?:close|closer|closes|closing|gap|gaps|down|lower|lowers|lowering|off|reach|reaches|reaching|shrink\w*"
    r"|smaller)\b"
)
# a change already made, said with its size: "your waist came down 0.9 in", "weight is down 1.8 lb" (the brief's trends)
MOVED_BY = re.compile(rf"\b(?:down|up|lower|higher)\s+(?:by\s+)?{NUM}\s*(?:%|cm|mm|in|inches|lb|lbs|kg)\b")
MASS_OFF = re.compile(rf"{NUM}\s*(?:lb|lbs|kg|kilos?|pounds?)\s+off\b")
# the fields that talk about the body, never a lift's own lines, where "5 lb off" is a load
BODY_TALK = ("the days' names", "Habits", "Food", "Summary")


def weight_moved(text):
    """A sentence that says the body's weight, fat or waist should move: a cut in the record's words."""
    for said in sentences(str(text or "").lower()):
        if MASS_OFF.search(said):
            return True
        said = _blank(said, MOVED_BY)
        if BODY_SAID.search(said) and MOVED.search(said):
            return True
    return False


def unread_hold(plan, hold):
    """The fields of this plan, in the Plan tab's order, that could break one of the holds in words the check didn't
    read whole; under no cut, also a field that says the body's weight should move; under a cap or the effort, a
    bad-weather line naming an exercise that breaks it."""
    if not isinstance(plan, dict):
        return []
    catalog = profile.exercises()
    fields = readings(plan, catalog, hold)
    where = {w for w, kinds in fields if kinds & HOLD_BREAKS[hold]}
    if hold in WEIGHT_HOLDS:
        where |= {w for w, text, *_ in _free_texts(plan, catalog, hold) if w in BODY_TALK and weight_moved(text)}
    if _bad_weather_breaks_hold(plan, hold, catalog):
        where.add(BAD_WEATHER)
    return list(dict.fromkeys(w for w, _ in fields if w in where))


# under the effort hold, a bad-weather exercise by its name that raises it: "Rower intervals" (round 38, M5)
HARD_ENTRY = re.compile(r"\b(?:intervals?|sprints?|hiit|tempo|all[- ]out|max)\b", re.IGNORECASE)


def _bad_weather_breaks_hold(plan, hold, catalog):
    """A bad-weather line read whole is a catalog exercise; under a load cap one that takes a load, under the effort
    hold one whose name says intervals or sprints, isn't held to it."""
    if hold not in (CAP_HOLD, EFFORT):
        return False
    for ex in exercises(plan):
        line = ex.get("bad_weather")
        entry = bad_weather_entry(line, catalog) if isinstance(line, str) and line.strip() else None
        if entry is None:
            continue
        if hold == CAP_HOLD and entry_breaks(entry, CAP, "", ""):
            return True
        if hold == EFFORT and HARD_ENTRY.search(str(entry.get("name") or "") + " " + line):
            return True
    return False


def _field_hold(where, hold):
    """The hold a free text is read under: a progression line keeps its own step words ("the top of its range"), held
    by plan_progression and, under a cap, by its words and its top (progression_words, past_the_top); a day's name is
    the split's words ("then easy cardio to end")."""
    return None if where in ("Progression", "the days' names") else hold


def _free_texts(plan, catalog, hold=None):
    """(where, text, allowed, consume, generic_ok): each free text of the plan the person reads, as readings() reads
    it."""
    own = _own_names(plan, catalog)
    sessions = plan.get("sessions") if isinstance(plan.get("sessions"), list) else []
    out = [
        ("the days' names", s["name"], SESSION_WORDS | own, (DAY_NUMBER,), False)
        for s in sessions
        if isinstance(s, dict) and isinstance(s.get("name"), str)
    ]
    allowed = progression_words(plan, catalog, hold)
    out += [("Progression", line, allowed, STEPS, True) for line in progression_texts(plan)]
    habits = plan.get("habits") if isinstance(plan.get("habits"), list) else []
    out += [("Habits", h, frozenset(), HABIT_FORMS, False) for h in habits if isinstance(h, str)]
    if isinstance(plan.get("food"), str):
        out.append(("Food", FOOD_PLATE.sub("meal", plan["food"]), frozenset(), FOOD_FORMS, True))
    if isinstance(plan.get("summary"), str):
        out.append(("Summary", plan["summary"], own, PROSE_FORMS, True))
    if isinstance(plan.get("suggestion"), str) and plan["suggestion"].strip():
        out.append(("Summary", plan["suggestion"], frozenset(), (), False))
    return out


def _exercise_lines(ex, catalog):
    """(where, line, kinds): an exercise's own lines and what each is about outside its closed form."""
    return (
        (NAMES, ex.get("name"), name_reading(ex, catalog)),
        (LOADS, ex.get("load"), load_reading(ex)),
        (WORKAROUND_LINES, ex.get("workaround"), workaround_reading(ex, catalog)),
        (BAD_WEATHER, ex.get("bad_weather"), bad_weather_reading(ex, catalog)),
    )


def hold_words(plan, hold):
    """[(where, said)]: each field of this plan that could break one of the holds in words the check didn't read
    whole (unread_hold), with those words, or an exercise's line whole, for plan-check's refusal (round 37)."""
    if not isinstance(plan, dict):
        return []
    breaks = HOLD_BREAKS[hold]
    catalog = profile.exercises()
    found = {}
    for ex in exercises(plan):
        for where, line, kinds in _exercise_lines(ex, catalog):
            if kinds & breaks:
                found.setdefault(where, []).append(str(line or ""))
    for where, text, allowed, consume, generic_ok in _free_texts(plan, catalog, hold):
        if allowed is None:
            found.setdefault(where, []).append(text.strip())
            continue
        said = [
            w for w, kinds in free_hits(text, allowed, consume, generic_ok, _field_hold(where, hold)) if kinds & breaks
        ]
        if hold in WEIGHT_HOLDS and where in BODY_TALK:
            said += [s.strip() for s in sentences(text) if weight_moved(s)]
        found.setdefault(where, []).extend(said)
    return [(where, list(dict.fromkeys(found.get(where) or []))) for where in unread_hold(plan, hold)]


def field_texts(plan):
    """[(where, text)]: every field of the plan the person reads, as the Plan tab names it, in its order."""
    if not isinstance(plan, dict):
        return []
    catalog = profile.exercises()
    out = []
    for ex in exercises(plan):
        out += [(where, line) for where, line, _ in _exercise_lines(ex, catalog) if isinstance(line, str)]
    out += [(where, text) for where, text, *_ in _free_texts(plan, catalog)]
    order = [w for w, _ in readings(plan, catalog)]
    return sorted(out, key=lambda pair: order.index(pair[0]) if pair[0] in order else len(order))


def other_script(text):
    """True when a letter of the text is outside the Latin script the word lists are written in: such a word is never
    read (round 38, H5: a habit in Russian yielded no words, so it read as nothing)."""
    for ch in str(text or ""):
        if ch.isalpha() and ch != "µ" and not unicodedata.name(ch, "").startswith("LATIN"):
            return True
    return False


def other_script_fields(plan):
    """The fields, as the Plan tab names them, with a letter of another script, in the tab's order."""
    return list(dict.fromkeys(where for where, text in field_texts(plan) if other_script(text)))


def in_places(where):
    """ "Food", "Food and Habits", "Food, Habits and Summary"."""
    return where[0] if len(where) == 1 else ", ".join(where[:-1]) + " and " + where[-1]
