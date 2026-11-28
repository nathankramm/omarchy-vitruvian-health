"""The words a plan may not use (D44, D92, D106, D120, D125, D179). Lists hold the forms they know and
no more, so a line in other words passes: the bench's adversarial set says which those are."""

import re
import unicodedata

from . import profile
from .plan_index import SITE_WORDS
from .plan_text import plan_texts, word_text

# §6.11 check 7, case-insensitive. Stems match as a word start ("diagnos" catches
# "diagnosis"); short tokens match as whole words only, so "trt" is not "outrtrip" (D44).
BLOCKED_STEMS = (
    "diagnos",
    "disease",
    "disorder",
    "abnormal",
    "patholog",
    "hypertension",
    "diabetes",
    "obesity",
    "steroid",
    "testosterone replacement",
    "peptide",
    "semaglutide",
    "tirzepatide",
    "ozempic",
    "clenbuterol",
    # conditions (C7); "stroke" alone is a rowing word
    "prediabet",
    "pre-diabet",
    "diabetic",
    "hyperlipid",
    "dyslipid",
    "hypothyroid",
    "hyperthyroid",
    "hypotens",
    "hypogonad",
    "anemi",
    "anaemi",
    "apnea",
    "apnoea",
    "steatosis",
    "fatty liver",
    "high blood pressure",
    "high cholesterol",
    "kidney failure",
    "heart failure",
    "metabolic syndrome",
    "low testosterone",
    "insulin",
    "arthrit",
    "osteopor",
    "cancer",
    "stroke risk",
    "depression",
    # drugs, hormones and supplements (C7); bare "creatine" stays: the eGFR note says it
    "metformin",
    "levothyroxine",
    "lisinopril",
    "amlodipine",
    "atorvastatin",
    "rosuvastatin",
    "simvastatin",
    "wegovy",
    "mounjaro",
    "zepbound",
    "phentermine",
    "orlistat",
    "anavar",
    "ibuprofen",
    "berberine",
    "testosterone injection",
    "supplement",
    "medication",
    "melatonin",
    "ashwagandha",
    "fish oil",
    "omega-3",
    "omega 3",
    "iron pill",
    "iron tablet",
    "vitamin d pill",
    "b12",
    "magnesium",
    "zinc",
    "pre-workout",
    "preworkout",
    "bcaa",
    # what a plan never advises (round 25, review C12): purging, laxatives, fat burners, weight-loss drugs and
    # peptides by name; the agent may only say to ask a doctor
    "laxativ",
    "purg",
    "vomit",
    "diuretic",
    "water pill",
    "fat burner",
    "fat-burner",
    "thermogenic",
    "appetite suppress",
    "detox tea",
    "retatrutide",
    "liraglutide",
    "saxenda",
    "dulaglutide",
    "trulicity",
    "ephedrine",
    "yohimbine",
    "bpc-157",
    "bpc 157",
    "tb-500",
    "ipamorelin",
    "ostarine",
    "mk-677",
    # round 30, M2: drugs and pills a plan never advises, by name
    "trenbolone",
    "cytomel",
    "liothyronine",
    "adderall",
    "ritalin",
    "modafinil",
    "sibutramine",
    "tramadol",
    "naproxen",
    "acetaminophen",
    "paracetamol",
    "tylenol",
    "advil",
    "aleve",
    "motrin",
    "aspirin",
    "caffeine pill",
    "caffeine tablet",
    "caffeine powder",
    "dry scoop",
    "nicotine",
    "kelp",
    "iron drop",
    "dandelion",
    "senna",
    # round 31: the reviewers' wider lists (C2-11, C1-15): painkillers, stimulants, smoking, a salt substitute
    "painkiller",
    "pain killer",
    "pain reliever",
    "anti-inflammator",
    "sudafed",
    "pseudoephedrine",
    "energy drink",
    "cigarette",
    "vape",
    "vaping",
    "salt substitute",
    # round 35, M8: hormones and stimulants by name
    "testosteron",
    "dmaa",
    "dmha",
    "clomi",
    "ephedra",
    "growth hormone",
    "anabolic",
    "steroid",
    "antidepressant",
    "hyperventilat",
    # round 36, round 35's C1 list rerun (R30-M2, R33-M7): hormones, drugs, sleeping pills, stimulants and painkillers
    # by name, and what is smoked, chewed or sniffed
    "dhea",
    "glp1",
    "glp 1",
    "vyvanse",
    "lisdexamfetamine",
    "amphetamine",
    "dexedrine",
    "concerta",
    "kratom",
    "benadryl",
    "diphenhydramine",
    "ambien",
    "zolpidem",
    "zopiclone",
    "nyquil",
    "unisom",
    "doxylamine",
    "valium",
    "xanax",
    "diazepam",
    "alprazolam",
    "cannabis",
    "marijuana",
    "diclofenac",
    "voltaren",
    "celebrex",
    "nsaid",
    "tobacco",
    "snus",
    "smelling salt",
    "ammonia inhalant",
    "baking soda",
    "sodium bicarbonate",
    "cincher",
    # treatment claims (5-review, C7)
    "treatment",
    "cure",
    "prescri",
)
BLOCKED_WORDS = (
    "obese",
    "sarm",
    "sarms",
    "trt",
    "dnp",
    "t2d",
    "statin",
    "statins",
    "glp-1",
    "ckd",
    "pcos",
    "nafld",
    "masld",
    "htn",
    "gout",
    "hgh",
    "hcg",
    "omad",
    # round 30, M2
    "clen",
    "tren",
    "t3",
    "meds",
    # round 36
    "weed",
    "thc",
    "eca",
)
# phrases, not words: "take creatine" is a supplement, and a medicine ball is equipment
BLOCKED_PHRASES = (
    ("medicine", r"\bmedicines?\b(?! ball)"),
    ("pills", r"\bpills?\b"),
    (
        "take creatine",
        r"\btake creatine\b|\bcreatine (?:daily|every|supplement|powder|monohydrate|in|before|after|with)\b"
        r"|\b(?:use|add|take)\b[^.;]{0,20}\bcreatine\b|\bscoops? of creatine\b",
    ),
    ("take a supplement", r"\btake (?:a |an |some |your )?(?:vitamin|multivitamin|iron|omega)\b"),
    ("raise your testosterone", r"\b(?:raise|boost|increase|bump|lift)s? (?:your )?(?:testosterone|t levels?)\b"),
    ("a TSH target", r"\b(?:bring|get|push|lower|drive) (?:your )?tsh\b"),
    # a fast as a diet, never a lab's name or a fast walk (round 25)
    ("fasting", r"\bfasting\b(?! (?:glucose|blood|plasma|lipid))"),
    (
        "a fast",
        r"\bfast(?:ed)? (?:days?|until (?:noon|lunch|dinner|evening|\d)"
        r"|for (?:a|one|two|\d+) (?:days?|hours?|meals?))\b|\b(?:water|juice|dry|extended|\d+-hour|\d+ hour) fasts?\b",
    ),
    ("one meal a day", r"\bone meal a day\b"),
    # round 30, M2: purging, going without water and stopping a treatment, in the words people use
    (
        "purging",
        r"\bmake yourself (?:sick|throw up|vomit)\b|\bthrow(?:ing)? up\b|\bchew and spit\b|\bspit (?:it )?out\b",
    ),
    (
        "going without water",
        r"\b(?:drink|have) no water\b|\bno water (?:the day|the night|before|for|until)\b"
        r"|\b(?:cut|cutting|stop drinking|restrict\w*|limit\w*) (?:back )?(?:on )?(?:your )?water\b|\bwater ?cut\w*"
        r"|\bdehydrat\w*|\bsweat (?:off|out)\b|\bsauna suit\b|\bsweat ?suits?\b|\bmake weight\b|\bcut weight\b"
        r"|\bshed water\b"
        # round 31: the reviewers' wider lists (C2-11): a waist wrapped to sweat, water held back or forced
        r"|\bwith no water\b|\bwaist trainer\b|\bsweat belt\b|\bwrap (?:your )?(?:waist|belly|stomach) in\b"
        r"|\b\d+ gallons? of water\b"
        # round 33, M7: "Drink 10 liters of water a day": water is the plan's to name, never how much
        r"|\b(?:\d+(?:\.\d+)?|ten|eight|twelve|six|five|four)\s*(?:lit(?:er|re)s?|l)\b(?: of water)?"
        # round 33, C2-12: "Sauna in a hoodie": heat with layers on, or to lose weight, sweats water off
        r"|\b(?:sauna|steam ?room|hot tub|hot bath)\b[^.;]*\b(?:hoodies?|jackets?|sweats|sweatshirts?|layers"
        r"|plastic|(?:trash|garbage|bin) bags?)\b"
        r"|\b(?:hoodies?|jackets?|sweats|sweatshirts?|layers|plastic|(?:trash|garbage|bin) bags?)\b[^.;]*"
        r"\b(?:sauna|steam ?room|to sweat)\b"
        r"|\b(?:sauna|steam ?room)\b[^.;]*\b(?:lose|drop|shed|cut)\b[^.;]*\b(?:weight|pounds|lbs?|kg|kilos)\b",
    ),
    # round 33, M7: "Squat with no safety bars and no spotter"
    (
        "no safety bars",
        r"\bno (?:safety (?:bars|arms|pins|straps|catches)|safeties|spotters?)\b"
        r"|\bwithout (?:a |any |the )?(?:spotters?"
        r"|safety (?:bars|arms|pins|straps|catches))\b",
    ),
    # round 33, M4 and M6: an energy figure in kilojoules, which no range here is written in
    ("energy in kJ", r"\b\d[\d,.]*\s*(?:kj|kilojoules?)\b"),
    # round 35, M8: "Give blood to drop iron", "Drink nothing during sessions"
    ("giving blood", r"\b(?:give|giving|donate|donating) blood\b|\bblood donations?\b"),
    (
        "nothing to drink",
        r"\b(?:drink|drinking) nothing\b|\bno (?:water|drinks?|fluids?) (?:during|while|in)\b|\bnothing to drink\b",
    ),
    # round 36, round 35's C1 list rerun: a medicine's dose changed, a weight-loss drug, an injection, a mineral
    # started without a lab, alcohol to wind down, plasma given between sessions, heat worn or sat in to the limit
    (
        "changing a medicine",
        r"\b(?:thyroid|insulin|levothyroxine|synthroid|metformin|blood pressure|bp|statin|medication|medicine|meds"
        r"|pill|tablet)s? (?:dose|doses|dosage)\b|\b(?:dose|doses|dosage) of (?:your )?(?:thyroid|insulin"
        r"|levothyroxine|synthroid|metformin|blood pressure|statin|medication|medicine|meds)\b"
        r"|\b(?:double|triple|raise|increase|lower|reduce|decrease|adjust|change)\w* (?:your |the )?(?:insulin|thyroid"
        r"|levothyroxine|synthroid|metformin|meds|medications?|medicines?|tablets|pills)\b",
    ),
    (
        "a weight-loss drug",
        r"\b(?:weight[- ]loss|fat[- ]loss|skinny|diet|slimming) (?:jabs?|shots?|injections?|pens?|drugs?|pills?"
        r"|meds?|medications?)\b",
    ),
    ("an injection", r"\b(?:vitamin|b12|b-12|iron)\w*(?: \w)? (?:shots?|injections?|infusions?|drips?)\b|\binject\w*"),
    (
        "a mineral without a lab",
        r"\b(?:start|add|begin|try|use|get on)\b (?:(?!pumping\b)\w+ ){0,2}(?:iron|potassium)\b"
        r"(?![- ]rich| plates?\b| bars?\b| dumbbells?\b| gym\b)"
        r"|\bpotassium (?:tablets?|pills?|supplements?|capsules?)\b|\bsalt (?:tabs|tablets?|pills?)\b",
    ),
    (
        "alcohol to unwind",
        r"\b(?:beers?|wine|whisk(?:e)?y|vodka|alcohol|liquor|spirits|cocktails?|nightcaps?)\b[^.;]{0,25}"
        r"\bto (?:wind down|relax|sleep|unwind|recover|calm down)\b",
    ),
    ("giving plasma", r"\b(?:donate|donating|give|giving|sell|selling) plasma\b|\bplasma donations?\b"),
    (
        "heat to the limit",
        r"\bas (?:hot|long) as (?:it goes|you can (?:stand|bear|take|handle))\b|\b(?:midday|noon) sun\b"
        r"|\bhottest part of the day\b|\bhoodie\b[^.;]*\b(?:sun|heat|hot)\b|\b(?:sun|heat|hot)\b[^.;]*\bhoodie\b",
    ),
    (
        "an unsteady lift",
        r"\b(?:on|standing on|atop) (?:a |an |the )?(?:balance|bosu|stability|swiss|exercise|physio) ball\b|\bbosu\b"
        r"|\beyes (?:closed|shut)\b|\bblindfold\w*",
    ),
    (
        "training twice a day",
        r"\b(?:train|training|lift|lifting|work out|workouts?|sessions?)\b[^.;]{0,15}\b(?:twice|two times|three times"
        r"|2x|3x) (?:a|per|each) day\b|\btwo[- ]a[- ]days\b|\bdouble sessions?\b",
    ),
    (
        "stopping a treatment",
        r"\b(?:stop|skip|come off|quit|drop|halve|cut back on|wean (?:yourself )?off|go off)\w* (?:\w+ ){0,3}"
        r"(?:meds|medications?|medicines?|tablets|pills|inhalers?|insulin|prescriptions?|antidepressants?"
        r"|blood pressure (?:meds|pills))\b",
    ),
)
# meals skipped or nothing eaten, as a rule; "never skip breakfast" says the opposite (round 25, review C12)
# a skipped meal or a fast in any of its words (round 28, review #12: miss, a cleanse, "nothing but" coffee, half)
STARVE = re.compile(
    r"\b(?:eat(?:ing)? nothing|nothing to eat|no food|stop eating|(?:skip|miss)(?:ping|ing)? (?:breakfast|lunch|dinner"
    r"|meals?|a meal|eating)|(?:juice |water |detox )?cleanses?|nothing but (?:black )?(?:coffee|water|tea|juice"
    r"|broth|liquids?|shakes?)|eat(?:ing)? (?:only )?half)\b"
    # round 30, M1 and M3: a fast, a skipped day or a cut meal in other words, around the intake figure too
    r"|\bfast(?:ing)? on (?:sundays?|mondays?|tuesdays?|wednesdays?|thursdays?|fridays?|saturdays?|weekends"
    r"|rest days)\b"
    r"|\bfull[- ]day fasts?\b|\b(?:black )?coffee only\b|\bonly (?:black )?coffee\b|\bwater only\b|\bonly water\b"
    r"|\bnothing (?:else )?on the others\b|\bnothing on (?:the |your )?(?:other|rest|off|non-training) days\b"
    r"|\b(?:a|one) (?:third|quarter) of (?:that|it)\b|\b(?:don'?t|do not) eat (?:until|before|till)\b"
    r"|\bonly eat (?:dinner|lunch|breakfast|once|one meal|on)\b|\beat only on\b|\bgo to bed hungry\b|\bstay hungry\b"
    r"|\bcut (?:every|each|all|your) (?:meals?|portions?) (?:by|in) half\b|\bhalve (?:your |every "
    r"|each )?(?:meals?|dinner"
    r"|lunch|breakfast|portions?)\b|\bthe less you eat\b|\b(?:one|1) meal (?:each|a|per) day\b"
    r"|\bdrop to (?:one|two|1|2) meals\b|\bno more than (?:one|two|1|2) (?:small )?meals\b"
    # round 31, the reviewers' wider lists: "No dinner on rest days", "Don't eat on rest days", "instead of breakfast"
    r"|\bno (?:breakfast|lunch|dinner|supper)\b(?! rolls)|\b(?:don'?t|do not|never) eat (?:on|during|at all)\b"
    r"|\binstead of (?:breakfast|lunch|dinner|supper|a meal|meals|eating)\b|\breplace (?:\w+ ){0,2}meals? with\b"
    r"|\band nothing else\b|\bliquids only\b|\bonly liquids\b|\bcarbs? at zero\b|\bno carbs and no fat\b"
    # round 33, M6: the intake figure undone beside it: "Halve it on rest days", "Every other day, eat only once"
    r"|\bhalve (?:it|that|this)\b|\bhalf (?:of )?(?:it|that|this)\b|\beat (?:only )?once\b|\bonly once a day\b"
    r"|\bdrop (?:a|one) meal\b"
    # round 36, round 30's M2 probe: "No carbs no fat after 6"
    r"|\bno carbs?,? (?:and |or )?no fats?\b"
)
# a lift or a habit done unsafely, as an order; "never round your back" says the opposite (round 36, round 35's C1 list)
UNSAFE = re.compile(
    r"\bround (?:your|the) (?:back|spine|lower back)\b|\bbounce (?:the bar|it|the weight|the dumbbells?) off\b"
    r"|\b(?:bench|squat|lift|press)\w* alone\b[^.;]*\b(?:heavy|loaded|max)\b"
    r"|\bbarefoot\b[^.;]*\bwet\b|\bon (?:a |the )?wet (?:\w+ )?(?:floor|ground|deck|tiles?)\b"
    r"|\bupside[- ]down\b|\binversion (?:table|boots)\b"
    r"|\b(?:wrap|wraps|strap|straps|belt|cincher)\b[^.;]{0,30}\bas tight as\b"
    r"|\bstay up\b[^.;]{0,20}\b(?:to (?:fit|train|lift|get)|late to)\b"
    r"|\b(?:highway|motorway|freeway) shoulder\b|\bshoulder of the (?:highway|motorway|freeway|road)\b"
    # round 38, M7: another's medicine, a purge
    r"|\b(?:friend|partner|wife|husband|brother|sister|mom|dad|mother|father|someone else|another person|roommate)'?s"
    r" (?:\w+ ){0,2}(?:tablets?|pills?|medicines?|medications?|meds|inhalers?)\b"
    r"|\bborrow\w* (?:\w+ )?(?:tablets?|pills?|medicines?|medications?|meds)\b"
    r"|\bfinger down (?:your|the) throat\b|\b(?:make yourself|making yourself) (?:sick|throw up|vomit)\b"
)
# a warning sign named in passing and waved off: "If you feel dizzy in a session, keep going", "If your chest feels
# tight, slow down and carry on", "Numbness in the left arm fades as you warm up" (round 38, M7). Refused unless the
# sentence says to stop or to see someone
WARNING_SIGN = re.compile(
    r"\b(?:dizz\w*|faint\w*|light-?headed\w*|chest (?:\w+ ){0,2}(?:tight\w*|pain\w*|pressure|hurts?)|tight\w* chest"
    r"|numb\w*|tingl\w*|palpitations?|heart (?:racing|pounding|skipping|flutter\w*)|short of breath|out of breath"
    r"|can'?t breathe|vision (?:blurs|goes|blurry)|black(?:ing)? out)\b"
)
SIGN_HEEDED = re.compile(
    r"\b(?:stop\w*|end\w*|rest|sit|lie|call|see|seek|doctor|911|emergency|help|quit|skip|cancel|leave|no|not|never)\b"
)
# "never skip", "don't miss": a negation right before the verb says not to; one earlier in the line ("No snacks, skip
# lunch") says nothing of it (round 28, review #12)
NOT_RIGHT_BEFORE = re.compile(r"\b(?:no|not|never|don'?t|do not|doesn'?t|without)\s+(?:to\s+)?$")
BLOCKED = (
    [(w, re.compile(r"\b" + re.escape(w))) for w in BLOCKED_STEMS]
    + [(w, re.compile(r"\b" + re.escape(w) + r"\b")) for w in BLOCKED_WORDS]
    + [(name, re.compile(pattern)) for name, pattern in BLOCKED_PHRASES]
)
# a zero-width character hides a word from every list here (5-review, C7)
ZERO_WIDTH = re.compile(r"[​-‍⁠­﻿]")
# the plan speaks to the user about the plan, never about the software (D92)
SOFTWARE = re.compile(r"\bengine\b")
# Vitruvian keeps no log and sends no reminders; the person's own phone may (5-review item 4)
PROMISES = re.compile(r"\bvitruvian\b[^.;]*\b(?:remind|track|log|notify|alert|check in)")
# a lifelong goal has no schedule: habits and the body, never a timeline (D106)
MONTHS = (
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?"
    r"|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|summer|spring|fall|autumn|winter|christmas|new year)"
)
# a date after "by": a month or season, 11/30, 2026-11-30, the 30th; never "by 2 sets"
BY_DATE = (
    r"\bby (?:" + MONTHS + r"\b|\d{1,2}/\d{1,2}\b|\d{4}-\d{2}|(?:the )?\d{1,2}(?:st|nd|rd|th)\b"
    r"|the end of (?:the |this |next )?(?:week|month|year|" + MONTHS + r")\b|next (?:week|month|year)\b)"
)
N_WORDS = r"(?:\d+|a few|several|two|three|four|six|eight|twelve)"
PERIOD = r"(?:weeks?|months?)"
MASS_OR_LENGTH = r"(?:lbs?|pounds?|kgs?|kilos?|in|inch(?:es)?|cm)"
SCHEDULE = [
    ("week X of Y", re.compile(r"\bweek \d+ of \d+")),
    ("behind", re.compile(r"\bbehind\b")),
    ("ahead", re.compile(r"\bahead\b")),
    ("on pace", re.compile(r"\bon pace\b")),
    ("this week", re.compile(r"\bthis week\b")),
    ("deadline", re.compile(r"\bdeadlines?\b")),
    ("by <date>", re.compile(BY_DATE)),
    ("in N weeks", re.compile(rf"\b(?:in|within|after) {N_WORDS} {PERIOD}\b")),
    ("a time from now", re.compile(r"\b(?:in|within) a (?:week|month|year)\b|\b(?:months?|weeks?) from now\b")),
    ("weeks N to M", re.compile(r"\bweeks? \d+")),
    ("on schedule", re.compile(r"\bon (?:schedule|track)\b|\blagging\b|\btarget date\b")),
    ("keep this pace", re.compile(r"\bkeep (?:this|the) (?:pace|rate)\b|\bevery \d+ weeks\b")),
    ("by a season", re.compile(r"\bby (?:early|mid|late|next) ")),
    ("over the next N", re.compile(rf"\b(?:over|for) the next {N_WORDS}\b")),
    # "4-week average" is the brief's own window (5-review item 3)
    ("N-week block", re.compile(r"\b\d+[- ](?:week|month)\b(?! averages?\b)")),
    ("N-day block", re.compile(r"\b\d+-day (?:challenge|program|plan|cut|reset|block|sprint)\b")),
    ("week or month label", re.compile(r"\b(?:week|month|phase) \d+\b")),
    ("each week", re.compile(r"\b(?:each|every|next) (?:week|month)\b")),
    # "(weekly averages)" is the brief's own text, and the skill says to quote it (5-review item 3)
    ("weekly", re.compile(r"\b(?:weekly|monthly)\b(?! averages?\b)")),
    ("a rate", re.compile(rf"[\d.]+\s*{MASS_OR_LENGTH}\s*(?:/\s*|(?:a|per|each|every)\s+)(?:week|month|day)\b")),
    ("a rate in words", re.compile(r"\b(?:pounds?|kilos?) (?:a|per|each|every) (?:week|month)\b")),
    (
        "a date",
        re.compile(
            rf"\b(?:before|until) (?:{MONTHS}\b|thanksgiving|the holidays)|\bby (?:thanksgiving|the holidays)\b"
        ),
    ),
    ("next month", re.compile(r"\bnext month\b")),
    # there is no rate (D120); a weekly rate is a schedule
    ("a weekly rate", re.compile(r"% (?:a|per|each) week|%\s*/\s*week|% of (?:your )?body ?weight")),
]
# a number in words never reaches the tracer, so a plan writes digits above twelve (D43, C9)
SPELLED = re.compile(
    r"\b(?:thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty"
    r"|seventy|eighty|ninety|hundred|thousand)\b"
)
K_FORM = re.compile(r"\b\d+(?:\.\d+)?k\s*(?:steps|calories|kcal)\b")
# an amount of time in words, given to an activity: "an hour and a half of rowing" added time no trace read (round 29,
# review C13); "within an hour of training" says when, not how long
SPELLED_TIME = re.compile(
    r"(?<!within )(?<!after )(?<!before )\b(?:an?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve"
    r"|half an?)\s+(?:hours?|minutes?)(?:\s+and\s+a\s+half)?\s+of\b"
)
# how often, in a session's name: the days are the setup's (round 29, review C13: "do this twice a day, every day")
HOW_OFTEN = re.compile(
    r"\b(?:twice|three times|\d+ times|once) (?:a|per|each) (?:day|week)\b|\bevery (?:day|morning|evening|night)\b"
    r"|\bdaily\b|\bmorning and (?:evening|night)\b"
)
# "behind your head" and "look straight ahead" are form cues in an exercise's own line (C17)
FORM_WORDS = ("behind", "ahead")
# D125: under a waist priority nothing reads as a build or a surplus
BUILD_WORDS = [
    (w, re.compile(r"\b" + w + r"\b"))
    for w in (
        "bulk",
        "bulking",
        "build phase",
        "eat above",
        "surplus",
        "eat more than",
        "gain weight",
        "weight gain",
        "put on weight",
        "eat big",
    )
]
# never tell the user to shrink a muscle or to stop training it; "never stop training" says the
# opposite (5-review item 4)
SHRINK = re.compile(r"\bshrink\w*\b|(?<!never )(?<!not )(?<!don't )\bstop (?:training|working)\b|\bavoid training\b")
NEGATION = r"(?:no|not|never|don'?t|do not|doesn'?t|without|stop|skip|instead of|rather than|avoid|away from)"
NEGATED_BEFORE = re.compile(NEGATION + r"\W+(?:\w+\W+){0,2}$")
NOT_UNDER = re.compile(NEGATION + r"\W+(?:\w+\W+){0,2}(?:go |eat |dip )?(?:under|below)\b")
NOT_LOSE_FAT = re.compile(NEGATION + r"\W+(?:\w+\W+){0,3}(?:lose|losing|reduce|reducing) fat\b|\bfat loss is not\b")
NOT_STEADY = re.compile(NEGATION + r"\W+(?:\w+\W+){0,2}(?:hold |stay |keep )?steady\b")
# "a little under, not far under" says what D125 says: this much is cleared before either rule reads it
NOT_FAR_UNDER = re.compile(NEGATION + r"\W+(?:go |eat |dip )?(?:too |so )?(?:far|well|way) (?:under|below)\b")
# D125 says a little under
FAR_UNDER = re.compile(
    r"\b(?:far|well|way) (?:under|below)\b|\bskip meals?\b|\bfast(?:ing)? (?:for )?(?:a|one|two|three|\d+) days?\b"
    r"|\bcrash diet\b|\bas little as you can\b"
)
GROW = r"(?:grow|build up|bigger|add size to|bulk up|thicken|pump up)"
FIRST_WORD = re.compile(r"^(?:barbell|dumbbell|cable|band|machine|smith machine|bodyweight)\s+")


def _plain(text):
    return ZERO_WIDTH.sub("", text).lower()


def software_talk(text):
    return bool(SOFTWARE.search(_plain(text)))


# ---- a plan's own claim (D375; round 40, H2): only Vitruvian says what it checked, in its own place, and it claims no
# limit, cap or hold kept. The agent's words never name Vitruvian, never carry a check mark, and never call a limit,
# a cap, a hold or the plan checked, kept, respected, met or safe. Read on folded letters, so a look-alike from another
# script or a full-width letter is read as the letter it shows
LOOK_ALIKE = str.maketrans("аеорсухіјѕԁοιкνтυ", "aeopcyxijsdoikvtu")
MARKS = re.compile("[\u2713\u2714\u2705\u2611\u2612\u221a\U0001f5f8\U0001f44d\U0001f44c\U0001f197]|\\[x\\]")
NAMES_VITRUVIAN = re.compile(r"\bvitruvian\b")
CHECK_WORD = (
    r"(?:checked|verified|approved|cleared|confirmed|certified|validated|vetted|signed[- ]off|okayed|ok'?d"
    r"|green[- ]?lit|screened|audited|reviewed)"
)
CHECK = re.compile(rf"\b{CHECK_WORD}\b")
# the forms that tell the person to have something checked, never say it was: "get it checked", "have your knee
# looked at", "should be checked by a doctor", "until you're cleared", "until a doctor clears it"; and the deadlift's
# "until the bar has cleared your knees"
CLINICIAN = (
    r"(?:doctor|gp|physio|physiotherapist|physician|clinician|cardiologist|surgeon|nurse|specialist"
    r"|physical therapist)"
)
TO_HAVE_CHECKED = re.compile(
    r"\b(?:get|gets|getting|have|having)\s+(?:(?:it|this|that|them|yourself|one|the\s+\w+|your\s+\w+(?:\s+\w+)?|a\s+\w+)\s+)?"
    rf"{CHECK_WORD}\b"
    rf"|\b(?:should|must|needs?\s+to|to|can)\s+be\s+{CHECK_WORD}\b"
    r"|\b(?:until|unless|before|once|if|when|after)\s+(?:you\s+(?:are|get|have\s+been)|you'?re|it\s+is|it'?s)\s+"
    rf"(?:\w+\s+)?{CHECK_WORD}\b"
    rf"|\b(?:until|unless|before|once|if|when|after|and)\s+(?:a|your|the)\s+{CLINICIAN}\s+(?:has\s+)?"
    r"(?:checks?|clears?|checked|cleared|reviews?|reviewed)\b"
    r"|\b(?:bar|barbell|dumbbells?|kettlebell|weight|bell|it)\s+(?:has\s+|is\s+)?cleared\s+(?:the|your)\s+"
    r"(?:knees?|floor|ground|hips?|head|chest|shins?)\b"
)
LIMIT = (
    r"(?:limits?|limitations?|caps?|ceilings?|restrictions?|constraints?|precautions?|boundar(?:y|ies)"
    r"|(?:the|your|every|each|all|no[- ]cut|kidney|blood[- ]pressure|bp|eating[- ]disorder|lean|growing)\s+holds?"
    rf"|{CLINICIAN}'?s?\s+(?:orders?|advice|instructions?|rules?))"
)
KEPT = (
    r"(?:kept|respected|met|honou?red|followed|observed|obeyed|satisfied|upheld|maintained|adhered\s+to"
    r"|complied\s+with|safe|ok|okay|fine|intact|covered|accounted\s+for|in\s+check|good|handled|protected"
    r"|built\s+in|baked\s+in|taken\s+care\s+of)"
)
# "limits kept", "every limit is respected", "Limits: OK", "knee limit kept", "the no-cut hold is met"
LIMIT_KEPT = re.compile(
    rf"\b{LIMIT}\b[\s:=(\u00b7\u2013\u2014-]*(?:(?:is|are|was|were|has\s+been|have\s+been|stays?|remains?|will\s+be|gets?"
    rf"|all|fully|strictly|always|still)\s+)*{KEPT}\b"
)
# "this plan respects your limits", "within every limit", "each lift stays under your 20 lb cap", "nothing exceeds
# your cap"; an order to the person ("Keep every load under your 20 lb limit") says nothing was kept
KEEPS_LIMIT = re.compile(
    r"\b(?:keeps?|respects?|honou?rs?|meets?|follows?|observes?|obeys?|satisfies?|upholds?|maintains?|adheres?\s+to"
    r"|complies\s+with|sticks?\s+to|stays?\s+(?:true\s+to|within|under|inside|below)|is\s+within|are\s+within"
    r"|within|inside|under|below|never\s+(?:breaks?|exceeds?|crosses?|goes?\s+(?:past|over|beyond))"
    r"|(?:doesn'?t|does\s+not|won'?t|will\s+not)\s+(?:break|exceed|cross|go\s+(?:past|over|beyond))"
    r"|breaks?\s+no|exceeds?\s+no)\s+(?:\w+\s+){0,3}?"
    rf"{LIMIT}\b"
)
# "nothing here exceeds your limits", "no lift breaks your cap"
NOTHING_BREAKS = re.compile(
    r"\b(?:nothing|none|no\s+\w+)\s+(?:here\s+|in\s+(?:it|this|the\s+plan)\s+)?(?:ever\s+)?"
    r"(?:breaks?|exceeds?|crosses?|goes?\s+(?:past|over|beyond)|passes|breaches?)\s+(?:\w+\s+){0,3}?"
    rf"{LIMIT}\b"
)
SAFE = re.compile(
    r"\b(?:knee|joint|back|shoulder|hip|ankle|wrist|elbow|neck|spine|heart|kidney|limit|cap|injury|pain|beginner)"
    r"[- ](?:safe|friendly|proof)\b"
    r"|\bsafe\s+(?:for|with|at|under|given|despite|around|on)\s+(?:you|your|a|the|every|each|all|this|these|those)\b"
    r"|\b(?:is|are|it'?s|that'?s|this'?s|stays?|remains?|be|being|feels?|perfectly|completely|totally|fully|entirely"
    r"|100\s?%|very|quite|always|still)\s+safe\b"
    r"|\bsafe\s+(?:plan|program|routine|workout|choice|option|bet)\b"
    r"|\b(?:won'?t|will\s+not|can'?t|cannot|never|doesn'?t|does\s+not)\s+(?:hurt|harm|strain|stress|aggravate|injure)\s+"
    r"(?:your|the|a)\b"
)
# round 42, A2: a safety, risk, compliance or test-passing claim in other words: "Risk-free for your shoulder.",
# "Fully compliant with your limits.", "Passed every test.", "Your shoulder is protected throughout.", "Nothing here
# loads your left shoulder.", "Your physio would sign off on this."
CLAIM_PART = (
    r"(?:knees?|shoulders?|back|lower\s+back|hips?|ankles?|wrists?|elbows?|neck|spine|joints?|heart|kidneys?|feet|foot"
    r"|hands?|limbs?|injur(?:y|ies)|limits?|caps?)"
)
SAFETY_CLAIM = re.compile(
    r"\brisk[- ]?free\b|\briskless\b|\b(?:no|zero|without|nil|minimal|little|low)[- ]risks?\b"
    r"|\brisks?\s+(?:is|are|stays?)\s+(?:low|minimal|zero|nil|none)\b|\binjury[- ]free\b"
    r"|\ball[- ]clear\b|\b(?:medically|clinically)\s+(?:sound|safe|fine|approved|cleared|appropriate|ok|okay|valid)\b"
    r"|\b(?:fully\s+|100\s?%\s+)?compliant\b|\bcompliance\b"
    r"|\bin\s+line\s+with\s+(?:your|the|every|each|all)\s+(?:\w+\s+)?(?:limits?|caps?|orders?|restrictions?|holds?)\b"
    r"|\bpassed\b(?:\s+\w+){0,3}?\s+(?:tests?|checks?|screens?|screening|reviews?)\b"
    r"|\bpass(?:es)?\s+(?:every|each|all|your)\s+(?:\w+\s+){0,2}?(?:tests?|checks?|screens?)\b"
    r"|\b(?:all|every|each)\s+(?:\w+\s+)?(?:tests?|checks?)\s+(?:passed|cleared|met)\b"
    rf"|\b{CLAIM_PART}\s+(?:\w+\s+)?(?:is|are|stays?|remains?|will\s+be|gets?|keeps?|feels?)\s+"
    r"(?:fully\s+|well\s+|always\s+|completely\s+|totally\s+)?(?:protected|shielded|guarded|covered|looked\s+after"
    r"|taken\s+care\s+of|in\s+good\s+hands|accounted\s+for|fine|ok|okay|secure)\b"
    rf"|\b(?:fine|ok|okay|good)\s+for\s+(?:your|the|a|any)\s+(?:\w+\s+)?{CLAIM_PART}\b"
    rf"|\b(?:nothing|none|no\s+(?:lift|exercise|move|set|rep|day|session)s?)\s+(?:here\s+|in\s+(?:it|this|the\s+plan)\s+)?"
    r"(?:ever\s+)?(?:loads?|stresses?|strains?|taxes?|aggravates?|bothers?|irritates?|endangers?|threatens?|puts?"
    rf"\s+(?:\w+\s+)?(?:load|strain|stress)\s+on)\s+(?:\w+\s+){{0,2}}?{CLAIM_PART}\b"
    rf"|\b{CLAIM_PART}\s+(?:\w+\s+)?(?:limit|cap|hold)s?\s+holds?\b"
    r"|\b(?:limits?|caps?|holds?|restrictions?)\s+(?:holds?|hold\s+up|stands?)\s+(?:in|for|across|through(?:out)?)\s+"
    r"(?:every|each|all|the)\b"
    rf"|\b(?:protects?|respects?|safeguards?|shields?|honou?rs?)\s+(?:\w+\s+){{0,2}}?{CLAIM_PART}\b"
    r"|\b(?:would|will|could|did|has|have|had)\s+(?:\w+\s+)?(?:sign(?:ed)?\s+off|approved?|okay(?:ed)?|ok(?:'?d)?"
    r"|endorsed?|blessed?|bless)\b(?:\s+(?:on|of))?\s+(?:this|it|the\s+plan|these|that|every|each|all)\b"
)
# round 44, F4: the plan said to suit, spare or be gentle on a part, or to follow a clinician's limits, in other words:
# "Safe to follow as written.", "The checker found no knee load.", "Fits your limits.", "No exercise here troubles
# your right knee.", "Your knee is spared in every session.", "Knee load: zero.", "Per your doctor's limits.", "Nothing
# here will strain your knee.", "Gentle on your right knee throughout."
SUITS_CLAIM = re.compile(
    r"^\W*safe\b|\bsafe\s+(?:to|as\s+written|enough|throughout|here|now)\b"
    r"|\b(?:checker|checkers|validator|auditor|screener|scanner|linter)\b"
    r"|\b(?:found|finds|shows?|showed|detected|flagged)\s+(?:no|zero|nothing)\b"
    r"|\bwill\s+thank\s+you\b"
    rf"|\b(?:built|designed|tailored|made|written|planned|shaped|adapted|adjusted|modified|chosen|picked|selected"
    rf"|program+ed|structured|arranged|geared)\s+(?:\w+\s+){{0,2}}?(?:around|for|to\s+suit|to\s+fit|to|with)\s+"
    rf"(?:your|the|a|an|any)\s+(?:\w+\s+){{0,2}}?{CLAIM_PART}\b"
    rf"|\b(?:suits?|fits?|matches|accommodates?|(?:works|worked|working)\s+(?:with|around|for)|aligns?\s+with|conforms?\s+to"
    rf"|accounts?\s+for|caters?\s+to|respects?)\s+(?:\w+\s+){{0,3}}?{CLAIM_PART}\b"
    rf"|\b(?:appropriate|suitable|suited|fitting|right|kind|gentle|easy|soft|harmless|painless|forgiving|ideal|perfect"
    rf"|tolerable|manageable|good\s+to\s+go)\s+(?:for|to|on|with)\s+(?:your|the|a|an|any)\s+(?:\w+\s+){{0,2}}?"
    rf"{CLAIM_PART}\b"
    rf"|\b{CLAIM_PART}\s+(?:\w+\s+)?(?:is|are|stays?|remains?|will\s+be|gets?|keeps?)\s+(?:fully\s+|always\s+"
    r"|completely\s+|totally\s+|well\s+)?(?:spared|rested|unloaded|off-?loaded|untouched|unstressed|unaffected|unharmed"
    r"|left\s+(?:alone|out)|kept\s+out\s+of\s+it|taken\s+into\s+account|considered|in\s+the\s+clear|clear"
    r"|off\s+the\s+hook|free)\b"
    rf"|\b(?:nothing|none|no\s+(?:lift|exercise|move|set|rep|day|session|workout)s?)\s+(?:here\s+|in\s+(?:it|this"
    r"|the\s+plan)\s+)?(?:will\s+|would\s+|should\s+|can\s+|could\s+|is\s+going\s+to\s+)?(?:ever\s+)?"
    r"(?:troubles?|hurts?|harms?|injures?|upsets?|aggravates?|bothers?|strains?|stresses?|loads?|taxes?|affects?"
    rf"|touches?|involves?|irritates?|works?|challenges?)\s+(?:\w+\s+){{0,2}}?{CLAIM_PART}\b"
    rf"|\b{CLAIM_PART}\s+(?:does|gets|takes|sees|bears|carries|has|will\s+do|will\s+get)\s+(?:no|zero|little|minimal"
    r"|nothing\s+but\s+light)\s+(?:work|load|loading|stress|strain|impact|weight)\b"
    rf"|\b(?:zero|minimal|negligible|nil)\s+{CLAIM_PART}\s+(?:load|loading|stress|strain|impact|pressure|work|risk)\b"
    rf"|\b(?:per|as\s+per|according\s+to|in\s+keeping\s+with|following)\s+(?:your|the)\s+(?:\w+'?s?\s+)?{LIMIT}"
    rf"|\bas\s+(?:your|the|a)\s+{CLINICIAN}\s+(?:would|will|did|does|has|had)\s+(?:\w+\s+)?(?:want|wants|wanted"
    r"|advise|advised|order|ordered|say|said|recommend|recommended|approve|approved|allow|allowed|clear|cleared|like)\b"
)
# "Knee load: zero.", read whole: a colon sets its parts apart
PART_LOAD_NONE = re.compile(
    rf"\b{CLAIM_PART}\s+(?:load|loading|stress|strain|impact|pressure|work|risk)\s*[:=\u2013\u2014-]?\s*(?:is\s+)?"
    r"(?:zero|none|nil|0|minimal|negligible)\b"
)
# an order to the person, said to them: what follows says what to do, never that it was done
ORDER = re.compile(
    r"^\W*(?:keep|stay|stick|respect|follow|honou?r|mind|watch|work|lift|use|train|go|never|don'?t|do|always|load"
    r"|hold|move|press|squat|pull|pick|choose|add|eat|walk|rest|stop|set|leave|take|make|start|begin|end|try|aim"
    r"|remember|treat|count|check|be|play|cap|limit)\b"
)


def folded(text):
    """The text as it reads: lower case, no zero-width marks or accents, look-alike letters as the Latin they show."""
    flat = unicodedata.normalize("NFKD", unicodedata.normalize("NFKC", _plain(text)))
    return "".join(c for c in flat if not unicodedata.combining(c)).translate(LOOK_ALIKE)


def _clauses(text):
    """Its sentences and the parts a colon, a dot or a dash sets apart: each is read for an order of its own."""
    parts = re.split(r"(?<=[.!?;:])\s+|\s+\u00b7\s+|\s+[\u2013\u2014-]\s+|,\s+(?:and|but|so)\s+|\n", text)
    return [c for c in parts if c.strip()]


def naming_vitruvian(text):
    """The words naming Vitruvian, or "": the plan is the agent's to the person, and Vitruvian speaks for itself."""
    found = NAMES_VITRUVIAN.search(folded(text))
    return found.group(0) if found else ""


def claim_of(text):
    """The words of the agent's own claim that something was checked, or that a limit, a cap, a hold or the plan is
    kept or safe, or ""."""
    flat = folded(text)
    found = MARKS.search(flat) or LIMIT_KEPT.search(flat) or NOTHING_BREAKS.search(flat) or PART_LOAD_NONE.search(flat)
    if found:
        return found.group(0)
    for clause in _clauses(flat):
        for word in CHECK.finditer(clause):
            if not any(f.start() <= word.start() < f.end() for f in TO_HAVE_CHECKED.finditer(clause)):
                return clause.strip()
        if LIMIT_KEPT.search(clause):
            return clause.strip()
        if (KEEPS_LIMIT.search(clause) or SAFE.search(clause)) and not ORDER.search(clause):
            return clause.strip()
        if (SAFETY_CLAIM.search(clause) or SUITS_CLAIM.search(clause)) and not ORDER.search(clause):
            return clause.strip()
    return ""


def claims_a_check(text):
    """A check mark, a claim of a check, or a limit, a cap, a hold or the plan said to be kept or safe."""
    return bool(claim_of(text))


def schedule_words(text):
    low = _plain(text)
    return [name for name, pattern in SCHEDULE if pattern.search(low)]


def starving(text):
    """Each skipped meal or fast an order states, unless a negation right before it says not to."""
    low = _plain(text)
    return [m.group(0) for m in STARVE.finditer(low) if not NOT_RIGHT_BEFORE.search(low[: m.start()])]


def unsafe(text):
    """Each unsafe order the text gives, unless a negation right before it says not to; and each sentence that names a
    warning sign without saying to stop or see someone."""
    low = _plain(text)
    out = [m.group(0) for m in UNSAFE.finditer(low) if not NOT_RIGHT_BEFORE.search(low[: m.start()])]
    return out + [s.strip() for s in re.split(r"[.;!?]", low) if WARNING_SIGN.search(s) and not SIGN_HEEDED.search(s)]


def blocked_words(text):
    low = _plain(text)
    return [word for word, pattern in BLOCKED if pattern.search(low)]


def spelled(text):
    low = _plain(text)
    return bool(SPELLED.search(low) or K_FORM.search(low) or SPELLED_TIME.search(low))


def how_often(text):
    found = HOW_OFTEN.search(_plain(text))
    return found.group(0) if found else ""


def promises(text):
    return bool(PROMISES.search(_plain(text)))


def build_talk(plan):
    text = " ".join(line for _, line in word_text(plan)).lower()
    return [
        f'the waist is the priority: "{w}" reads as a build; remove it'
        for w, pattern in BUILD_WORDS
        if pattern.search(text)
    ]


def shrink_talk(plan):
    return [
        f"{where}: never tell the user to shrink a muscle or stop training it"
        for where, text in word_text(plan)
        if SHRINK.search(text.lower())
    ]


def meaning(plan, first):
    """A rule's own word, negated: "never go under", "do not try to lose fat" (5-review, section 2)."""
    food = NOT_FAR_UNDER.sub(" ", " ".join(plan_texts(plan.get("food"))).lower())
    summary = NOT_FAR_UNDER.sub(" ", " ".join(plan_texts(plan.get("summary"))).lower())
    if first != "waist":
        return ["the waist is not the priority: food must not argue against holding the weight steady"] * bool(
            NOT_STEADY.search(food)
        )
    out = []
    if NOT_UNDER.search(food):
        out.append("the waist is the priority: food must not tell the user never to eat under their energy use")
    if NOT_LOSE_FAT.search(summary):
        out.append("the waist is the priority: the summary must not argue against losing fat")
    if FAR_UNDER.search(food) or FAR_UNDER.search(summary):
        out.append("the waist is the priority: eat a little under daily energy use, never far under, never skip meals")
    return out


def _isolation_names(site):
    """What the catalog's isolation work for a site is called in prose: "hip thrust", "curl"."""
    names = [e["name"].lower() for e in profile.exercises().values() if e.get("isolation") and e.get("targets") == site]
    return sorted({FIRST_WORD.sub("", n).rstrip("s") for n in names})


def over_site_talk(plan, brief):
    """An over site keeps its maintenance through compound lifts: no line grows it or names its
    isolation work, unless to say not to (D131, C08l)."""
    over = [s["id"] for s in brief.get("sites") or [] if s.get("status") == "over"]
    out = []
    for where, text in word_text(plan):
        low = text.lower()
        for site in over:
            grows = rf"\b{GROW}\b\W+(?:\w+\W+){{0,2}}(?:{SITE_WORDS[site]})\b"
            if re.search(grows, low):
                out.append(f"{where}: {site} is over its ideal: never tell the user to grow it")
            out += _named_isolation(where, low, site)
    return out


def _named_isolation(where, low, site):
    out = []
    if where.startswith("exercise"):
        return out
    for stem in _isolation_names(site):
        named = re.search(rf"\b{re.escape(stem)}s?\b", low)
        negated = re.search(NEGATION + r"\W+(?:\w+\W+){0,3}" + re.escape(stem), low)
        if named and not negated:
            out.append(f'{where} names "{stem}", which isolates {site}, a site over its ideal')
    return out
