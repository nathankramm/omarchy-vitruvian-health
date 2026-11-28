"""A symptom in Limits is never a body part (round 28, review #5). Preparticipation screening asks anyone with a sign or
symptom of heart, metabolic or kidney disease to get medical clearance before exercise of any intensity, and before
going on with it, and anyone with known heart disease to get it first too (ACSM's algorithm, Riebe et al. 2015, as
Whitfield et al. 2017 reproduce it); the PAR-Q+ asks about chest pain, dizziness or fainting and a heart condition
before anyone becomes more active (2023 PAR-Q+). So a symptom or a heart condition named in Limits or the experience
note stops the plan, as a blood-pressure stop does, until it is removed, in the words people write them (round 30,
H1: "My chest hurts when I run" read as the chest)."""

import re

# the screening list's signs and symptoms, in the words people write them: chest pain or discomfort, shortness of
# breath, dizziness or fainting, palpitations, ankle swelling, claudication, a heart murmur
HURTS = (
    r"hurts?|hurting|aches?|aching|pains?|tight\w*|pressure|squeez\w*|discomfort|burn(?:s|ing)?|heavy|heaviness"
    # round 38, M2: "Crushing feeling in my chest on stairs"
    r"|crush\w*"
)
CHEST = (
    r"chest (?:pain|pains|discomfort|pressure|tightness)|pains? in (?:my |the )?chest|tight(?:ness in)? (?:my )?chest"
    # "my chest hurts when I run", "chest gets tight on stairs", "pressure in my chest" (round 30, H1)
    rf"|chest (?:\w+ ){{0,2}}(?:{HURTS})|(?:{HURTS}) (?:in|on|across|around) (?:my |the )?chest"
    r"|(?:hurts?|hurting|aches?) (?:my |the )chest|angina"
    # round 35, M1: "Pressure behind my breastbone", "tightness behind the sternum"
    rf"|(?:{HURTS})\s+(?:\w+\s+){{0,2}}(?:breastbone|sternum)|(?:breastbone|sternum)\s+(?:\w+\s+)?(?:{HURTS})"
    # "Sore chest" is chest discomfort: read as a symptom, never as the chest (round 33, C1-4)
    r"|sore chest|chest (?:is |feels |gets |was )?sore"
    # round 36's probe: "a tight squeezing feeling in my chest when I climb stairs"
    rf"|(?:{HURTS})(?: \w+){{1,2}} (?:in|on|across|around) (?:my |the )?chest"
    # round 38, M3: "Chest is bad when I run", "Bad chest", "trouble with my chest": a complaint, never the muscle
    r"|(?:bad|funny|weird|dodgy|iffy) chest|chest (?:is |feels |gets |was |goes )(?:bad|funny|weird|off|wrong|iffy)"
    r"|(?:trouble|problems?|issues?) with (?:my |the )?chest"
)
BREATH = (
    r"short(?:ness)? of breath|breathless(?:ness)?|can'?t catch (?:my )?breath|trouble breathing|out of breath"
    r"|winded|gasping for (?:air|breath)|(?-i:SOB)"
    # round 35, M1: "Can't breathe when I run"
    r"|can'?t breathe|cannot breathe|can not breathe|struggl\w* to breathe|hard to breathe|difficulty breathing"
    # round 40, C2-3: "Breathing gets hard on hills"
    r"|breathing (?:gets|is|goes|becomes) (?:hard|heavy|difficult|tight|laboured|labored)"
)
# "faint" as a word of its own: "a faint ache in my elbow" is no fainting (round 30, M8)
NOT_FAINT = r"(?!\s+(?:ache|aching|pain|twinge|click\w*|sore\w*|discomfort|tingl\w*|tight\w*|stiff\w*|pull|strain))"
FAINT = (
    rf"dizzy|dizziness|light[- ]?headed(?:ness)?|woozy|faint{NOT_FAINT}|faints|fainting|fainted"
    r"|pass(?:es|ed|ing)? out|black(?:ed|ing|s)? ?outs?|(?:vision|sight|everything) (?:goes|went|turns|turned) black"
    r"|lost consciousness|syncope|collaps(?:e|ed|es|ing)"
    # round 36's probe: "Woke up on the kitchen floor last week, no idea what happened"
    r"|(?:woke|came to|found myself) (?:up )?on the (?:\w+ )?floor|no idea (?:what|how) (?:happened|i got there)"
)
HEART = (
    r"palpitations?|heart (?:racing|races|raced|pounding|pounds|flutter\w*)|racing heart|irregular heart ?beat"
    r"|(?:skips?|skipping|skipped) (?:a )?(?:heart ?)?beats?|tachycardia"
    # "My heart hurts when I climb stairs", "fluttering in my chest" (round 33, M2)
    rf"|heart (?:\w+ ){{0,2}}(?:{HURTS})|flutter\w* (?:in|of) (?:my |the )?(?:chest|heart)"
    # round 35, M1: "Heart skips when I lift"
    r"|heart (?:skips|skipping|skipped)"
)
OTHER = (
    r"swollen (?:ankles?|feet|legs)|ankles? (?:swell\w*|edema)|swell\w* (?:in )?(?:my |the )?ankles|ankle swelling"
    r"|claudication|(?:calf|calves|leg) (?:pain|cramps?|cramping) (?:when|while) (?:i )?walk\w*|heart murmur|orthopnea"
    # orthopnea in plain words (round 36's probe: "Can't lie flat at night without gasping, I sleep propped on three
    # pillows")
    r"|can'?t lie (?:down )?flat|cannot lie (?:down )?flat|sleep propped|propped up on (?:\w+ )?pillows"
    # pain that spreads, as ischemia's does: down the arm, into the jaw (ACSM's chest, neck, jaw or arms)
    r"|jaw (?:pain|aches?|aching|tightness)|pain in (?:my |the )?jaw|pain (?:\w+ )?down (?:my |the )?(?:left )?arm"
    # a blood pressure written in Limits at or over D214's 180/120 (round 33, C1-4: "BP 190/120 most days")
    # and with "over": "BP runs 185 over 120" (round 35, M1)
    # and "pressure" alone, or said dangerously high (round 36's probe: "Nurse said my pressure was dangerously high,
    # something like 200 over 120")
    r"|(?:blood )?pressure (?:\w+ ){0,2}(?:dangerously|very|really|extremely|way too|sky) high"
    r"|(?:bp|blood pressure|pressure)\D{0,40}(?:(?:1[89]\d|2\d\d)\s*(?:/|over)\s*\d{2,3}"
    r"|\d{2,3}\s*(?:/|over)\s*(?:1[2-9]\d|[2-9]\d\d))"
    r"|numb(?:ness)? (?:in )?(?:my )?left arm|left arm (?:goes |went |is |feels )?numb"
    # pain in the arm or jaw that effort brings on (round 35, M1: "Pain in my left arm and jaw when I exert myself")
    r"|pain in (?:my |the )?(?:left )?arm and (?:my |the )?jaw"
    rf"|(?:pain in (?:my |the )?(?:left )?arm|(?:left )?arm (?:\w+ )?(?:{HURTS}))"
    r"(?=[^.;]*\b(?:exert\w*|exercis\w*|effort|walk\w*|climb\w*|stairs|lift\w*|run\w*))"
)
WORDS = "|".join((CHEST, BREATH, FAINT, HEART, OTHER))
# known heart disease, and a doctor's no to exercise: the algorithm asks for clearance first (round 30, H1)
HISTORY = (
    r"heart attacks?|myocardial infarction|stents?|(?:heart|cardiac|coronary|triple|double|quadruple) bypass"
    r"|(?<!gastric )bypass (?:surgery|operation|op)\b|open[- ]heart"
    r"|angioplasty|a-?fib|atrial fibrillation|arrhythmias?|heart failure|cardiomyopathy|pacemaker|defibrillator"
    r"|heart (?:surgery|disease|condition|valve|problems?|issues?)|valve replacement|aortic (?:aneurysm|stenosis)"
    r"|aneurysm|coronary (?:artery )?disease|(?<!heat )(?<!sun )(?<!breast )(?<!back )stroke|(?-i:TIA)"
    # round 33, M2: "Cardiac arrest in 2023", "Bad heart", "Enlarged heart", "Myocarditis"
    r"|cardiac (?:arrest|events?|conditions?|disease|problems?|issues?)|sudden cardiac"
    r"|(?:bad|weak|enlarged|damaged|big) heart|myocarditis|pericarditis|endocarditis"
    # known renal or metabolic disease: the same algorithm asks for clearance first (Riebe et al. 2015; Whitfield et
    # al. 2017), so it stops as a heart condition does (round 31's Skipped list, round 34)
    r"|(?<!no )(?:kidney|renal) (?:disease|failure)|chronic kidney|(?-i:CKD)|dialysis|(?<!no )diabet(?:es|ic)"
    # a doctor's no to exercise, never a cap: "doctor said no lifting over 20 lb" is a cap (limit_rules)
    r"|not cleared (?:to|for) (?:exercise|train\w*|work(?:ing)? out|any (?:exercise|training|lifting)|(?:the )?gym"
    r"|lift\w*|sports?|run\w*|(?:physical )?activity)"
    r"|(?:doctor|cardiologist|dr) (?:\w+ ){0,3}(?:said|says|told me|wants me) (?:not to|to not|no) "
    r"(?:exercise|train\w*|work(?:ing)? out)"
    # "Doctor told me not to lift" (round 33, C2-1); "no lifting over 20 lb" stays a cap (limit_rules)
    r"|(?:doctor|cardiologist|dr) (?:\w+ ){0,3}(?:said|says|told me|wants me) (?:not to|to not) "
    r"(?:lift\w*|run\w*|go to the gym|do sports?|be active)"
    # round 38, M2: "Mitral valve prolapse", "MI in 2021", "Had a heart op in 2022", "No exercise per doctor",
    # "Pregnant"; and M8: "Kidney transplant", which the brief's kidney rule knows nothing of. Each stops the plan with
    # the doctor line, the safe direction; none adds a number
    r"|mitral|valve prolapse|valvular|(?-i:MI)|heart (?:op|operation|procedure)s?|cardiac (?:surgery|op|operation)"
    r"|no (?:exercise|training|lifting|workouts?|gym|sports?) (?:per|by|from|on) (?:my |the )?(?:doctor|cardiologist"
    r"|dr|physician|gp)(?:'?s)?(?: orders?)?|(?:doctor|cardiologist|dr|physician)'?s? orders?:? no "
    r"(?:exercise|training|lifting|gym)|pregnan\w*|(?:kidney|renal|liver|heart|lung|organ) transplant\w*"
    # round 40, M10: "ICD implanted", "Long QT", "Congenital heart defect", "PE 2025", "Tunnel vision", "I take
    # insulin"; and a clinician's no to exercise, lifting or exertion in any words that name no load ("My GP told me not
    # to exercise until my heart scan", "Cardiologist: no exertion", "Surgeon said no lifting for 6 weeks"): a figure
    # stays a cap (limit_rules). Each stops the plan with the doctor line, the safe direction; none adds a number
    r"|(?-i:ICD)|implant(?:ed|able)? (?:cardioverter|defibrillator)|long qt|qt (?:syndrome|prolong\w*)"
    r"|congenital heart|heart defects?|(?-i:PE)|pulmonary embol\w*|deep vein thromb\w*|(?-i:DVT)|tunnel vision"
    r"|insulin"
    # round 40, C2-3: "Left arm tingles when I jog" (an arm or the jaw on exertion is angina's), "Recovering from covid,
    # heart inflammation"
    r"|(?:left )?arm (?:tingles|tingling|goes numb|feels numb|aches|hurts) (?:when|while|if|on)\b"
    r"|jaw (?:aches|hurts|pain) (?:when|while|if|on)\b|heart inflammation|inflamed heart|inflammation of the heart"
    r"|(?:doctors?|cardiologist|dr|gp|physician|surgeon|specialist|consultant|physio\w*|nurse|nephrologist"
    r"|oncologist)\b"
    r"(?![^.;]*\b\d+\s*(?:lb|lbs|kg|pounds?|kilos?)\b)[^.;]{0,40}?"
    r"\b(?:no|not|don'?t|avoid|stop|must not|can'?t|cannot)\b"
    r"[^.;]{0,30}?\b(?:exercis\w*|exert\w*|lift\w*|train\w*|work(?:ing)? out|workouts?|strenuous|activit\w*|gym|sports?"
    r"|cardio)"
    r"|not allowed to (?:exercise|lift|train|work out|run)|no (?:strenuous|vigorous) (?:activity|exercise|exertion)"
    r"|no exertion"
)
SYMPTOM = re.compile(rf"\b(?:{WORDS}|{HISTORY})\b", re.IGNORECASE)
# "No chest pain", "never fainted", "no history of heart disease": a symptom the person says they don't have (M8)
# A negation holds only the symptom it leads: "No energy and chest pain on stairs" has chest pain (round 33, M2)
NEGATED = re.compile(
    r"\b(?:no|not|never|without|denies|deny|free of|don'?t (?:get|have)|doesn'?t|haven'?t had|have not had"
    r"|no history of|no sign of|never had)\s+(?:(?:any|real|actual|recent|more|further|serious|significant)\s+){0,2}$",
    re.IGNORECASE,
)
# and none where the sentence says when it does come: "No chest pain at rest, only when running"; "I don't get chest
# pain unless I push hard", "Never had chest pain until last week" (round 35, M1)
COMES_WHEN = re.compile(
    r"^[^.;\n]*?(?:\b(?:only|except|but|unless)\b(?:\s+\w+){0,2}?\s+(?:when|while|during|on|with|after|if)\b"
    r"|\b(?:unless|until|started|starting|began|begun)\b)",
    re.IGNORECASE,
)
# the stop's line: the fact as the person wrote it, then the doctor line (D174)
ASK = "Ask your doctor before training with this."
# the way back, said where the stop is (round 30, M8: only the README said it lasts until it is removed), and in the
# box the person wrote it in (round 32)
CLEARED = "Remove it from {where} when your doctor clears you."
LIMITS, NOTE = "Limits", "your experience note"
# a doctor's clearance, said in the symptom's own sentence: "Chest pain last year, cleared by my cardiologist" stops
# nothing, as the screening algorithm goes on once clearance is had (Riebe et al. 2015). Never "not cleared", "until
# cleared" or "hasn't cleared me"
CLEARANCE = re.compile(
    r"\b(?:cleared (?:by|to|for)|(?:doctor|cardiologist|dr|physician|gp|surgeon)\s+cleared|medically cleared"
    r"|(?:got|given|have|had) the all[- ]clear)\b",
    re.IGNORECASE,
)
# only a clinician's clearance counts, and only for exercise (round 35, M1: "cleared by the hospital to go home",
# "doctor cleared me to drive", "cleared by my chiropractor" and "cleared for the gym" stopped nothing)
CLINICIAN = re.compile(
    r"\b(?:doctors?|doc|dr|cardiologist|physician|gp|surgeon|specialist|nephrologist|endocrinologist|internist"
    r"|hematologist|haematologist|consultant)\b|\bmedically\b",
    re.IGNORECASE,
)
FOR_WHAT = re.compile(r"^\W*(?:me\s+|him\s+|us\s+)?(?:to|for)\s+(?:\w+\s+){0,1}(\w+)", re.IGNORECASE)
EXERCISE = re.compile(
    r"^(?:exercis\w*|train\w*|work\w*|workouts?|lift\w*|gym|sports?|activit\w*|run\w*|play\w*|active|return|go)$",
    re.IGNORECASE,
)
# a clearance said before a symptom names it right before it: "cleared for my chest pain", "cleared after the angina"
NAMES_IT = re.compile(
    r"\b(?:after|for|of|from|following|regarding|about|over)\s+(?:(?:my|the|his|a|an|some|that|this)\s+)?$",
    re.IGNORECASE,
)
# a symptom that started after the clearance is none it cleared
CAME_AFTER = re.compile(r"\b(?:started|began|begun|came|comes|since|after|then)\b", re.IGNORECASE)
# a clearance still to come: "need to get cleared by a cardiologist", "seeing the doctor to get cleared" (round 33, M2)
NOT_YET = re.compile(
    r"\b(?:not|never|until|unless|before|waiting|pending|once|if|yet|hasn'?t|haven'?t|isn'?t|wasn'?t|no|need|needs"
    r"|to|get|getting|be|will|would|should|must|going|hope|hoping|want|wants|trying|seeing|see|appointment)\W+"
    r"(?:\w+\W+){0,2}$",
    re.IGNORECASE,
)
# and one with a limit on it is no clearance for a plan: "cleared for light walking only" (round 33, M2)
LIMITED = re.compile(
    r"\b(?:only|light|gentle|walking|easy|low|no|not|but|except|until|again|returned|limited|restricted)\b",
    re.IGNORECASE,
)
# a phrase ends at a mark: the stop quotes the one that names the symptom, never the whole box
PHRASE = re.compile(r"[.;,\n]+")
MAX_QUOTE = 60


# "no chest pain or dizziness": a negation holds the list it leads
LISTED = re.compile(r"^\s*(?:,|/|or|and|nor)\s*(?:any\s+)?$", re.IGNORECASE)


def _for_exercise(after):
    """What the clearance is for, if it says: exercise of some kind, or nothing named ("cleared by my cardiologist")."""
    said = FOR_WHAT.match(after)
    if said is None:
        return True
    word = said.group(1).lower()
    # "cleared to go home", "to go back to work": going is exercise only as "go to the gym"
    if word == "go":
        return bool(
            re.match(r"^\W*(?:me\s+)?to\s+go\s+(?:back\s+)?to\s+(?:the\s+)?(?:gym|training|exercise)", after, re.I)
        )
    return bool(EXERCISE.match(word))


def _cleared(text, at):
    """The sentence around `at` says a doctor cleared it: a clinician, for exercise or for nothing named, and never a
    symptom that came after the clearance."""
    start = max(text.rfind(mark, 0, at) for mark in ".;\n") + 1
    stops = [i for i in (text.find(mark, at) for mark in ".;\n") if i >= 0]
    sentence = text[start : min(stops, default=len(text))]
    symptom_at = at - start
    for m in CLEARANCE.finditer(sentence):
        if NOT_YET.search(sentence[: m.start()]) or LIMITED.search(sentence[m.end() :]):
            continue
        if not CLINICIAN.search(sentence) or not _for_exercise(sentence[m.end() :]):
            continue
        if m.start() > symptom_at and CAME_AFTER.search(sentence[symptom_at : m.start()]):
            continue
        # said before the symptom, it clears it only by name: "cleared after my chest pain", never "cleared me to lift,
        # and since then I get chest pain" (round 38, M1)
        if m.start() < symptom_at and not NAMES_IT.search(sentence[m.end() : symptom_at]):
            continue
        return True
    return False


def cleared_at(text, at):
    """A doctor's clearance said in the sentence around `at` (lab_stops reads it beside a condition's name)."""
    return _cleared(text, at)


def named(text):
    """Each match of a symptom the text says the person has: never one it negates, nor one a doctor cleared."""
    text = str(text or "")
    out = []
    negated_end = None
    for m in SYMPTOM.finditer(text):
        if _cleared(text, m.start()):
            continue
        start = max(text.rfind(mark, 0, m.start()) for mark in ".;\n:") + 1
        before = text[max(start, text.rfind(",", 0, m.start()) + 1) : m.start()]
        listed = negated_end is not None and LISTED.match(text[negated_end : m.start()])
        comes = COMES_WHEN.match(text[m.end() :])
        if m.group(0).lower().startswith("not cleared") or comes or not (NEGATED.search(before) or listed):
            out.append(m)
            negated_end = None
        else:
            negated_end = m.end()
    return out


def found(text):
    """The symptoms a text names, lowercased, in order, each once."""
    return list(dict.fromkeys(m.group(0).lower() for m in named(text)))


def blank(text):
    """The text with each symptom blanked, negated ones too, so "chest pain" is never read as the chest."""
    return SYMPTOM.sub(lambda m: " " * len(m.group(0)), str(text or ""))


def phrase(text):
    """The phrase of `text` that names its first symptom, as written, or "": read in the whole text, so "No chest
    pain, dizziness or fainting" names none."""
    text = str(text or "")
    hits = named(text)
    if not hits:
        return ""
    at = hits[0].start()
    start = max((m.end() for m in PHRASE.finditer(text) if m.end() <= at), default=0)
    end = next((m.start() for m in PHRASE.finditer(text) if m.start() >= hits[0].end()), len(text))
    quote = text[start:end].strip(" -–:()")
    return quote if len(quote) <= MAX_QUOTE else quote[:MAX_QUOTE].rsplit(" ", 1)[0] + "…"


def _inside(said):
    """The phrase as it reads inside a sentence: "Chest pain" lowercased, "I get dizzy" and "AFib" as written."""
    return said[0].lower() + said[1:] if len(said) > 1 and said[1].islower() else said


def stop(text, where=LIMITS):
    """The stop's line for a setup whose Limits or note names a symptom, or None: `where` is the box it is in."""
    said = phrase(text)
    if not said:
        return None
    return f"Your setup names {_inside(said)}. {ASK} {CLEARED.format(where=where)}"
