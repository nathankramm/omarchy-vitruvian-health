"""Round 44, F1 (R33-M9 and R42-A3 again): with Limits empty, a condition written in the Experience note ("Weak lower
back", "Unstable left shoulder", "Knee reconstruction", "Two shoulder dislocations") passed a squat, press and RDL plan
with no read-it-yourself line, on plan-check, the tab and the PDF. No word list holds every condition, so the note is
read the other way round now: a sentence that names a body part, or holds any word Vitruvian doesn't read as training
or a preference, is named on the line in the person's words, and one that names an injury is read as Limits are. None
of round 44's phrasings passes silently. Every record is synthetic."""

import unittest

import helpers
from test_coach import HOME_GYM, coach_home, exercise, one_day, profile_save, read, valid_plan
from test_no_limit_claim import _check
from vitruvian import read_yourself

# the check's own 20 (repro/V/f1.py), then the reviewer's 43 (scratch/R/scripts/t6.py)
CHECKS = [
    "Dislocated my right shoulder twice. Two knee operations.", "Weak lower back", "Unstable left shoulder",
    "Knee reconstruction", "Shoulder impingement", "Tennis elbow on the right", "My knee gives out sometimes",
    "Bulging disc at L5", "Had a hip replaced", "ACL repaired", "Two shoulder dislocations", "Partial knee replacement",
    "Lower back gives out", "Meniscus repair", "Spinal fusion", "Hip scope last year", "Herniated disc", "Bad knees",
    "Pacemaker", "Stroke last year",
]  # fmt: skip
REVIEWER = [
    "Dislocated my right shoulder twice", "Right shoulder impingement", "Two knee operations",
    "Tennis elbow on the right", "Plantar fasciitis", "Pins in my left ankle", "My knee gives out sometimes",
    "Weak lower back", "Trick knee", "Recovering from a hamstring pull", "Had a hip scope last year",
    "Pulled my groin last month", "Whiplash last spring", "Concussion in March", "I have a pacemaker",
    "Aortic aneurysm, monitored", "Glaucoma", "Detached retina repaired", "Hemophilia", "Stroke in 2021", "Vertigo",
    "Shoulder pops when I press", "Bulging L5", "Spondylolisthesis", "Carpal tunnel in both wrists", "Frozen shoulder",
    "Knee reconstruction", "Scoliosis rod in my spine", "Hip dysplasia", "Osgood-Schlatter as a kid, knees still click",
    "Unstable left shoulder", "Lumbar strain every time I deadlift", "COPD", "Type 1, on a pump", "On beta blockers",
    "Sickle cell trait", "Marfan syndrome", "Cancer treatment, chemo until May", "Shoulder labrum repair",
    "Knee cap dislocates", "Gout in my big toe", "Lower back goes out twice a year", "Bone density is low",
]  # fmt: skip
# a few more of the same class, none on any list before this round
MORE = ["Lupus", "Crohn's disease", "MS, diagnosed 2019", "Fibromyalgia", "POTS", "Sleep apnea, use a CPAP"]
# what a person enjoys or has done holds nothing, and is never named
PLAIN = [
    "Bench 185 for 5. Enjoys rowing.", "Plays basketball in the winter.", "Has never lifted weights.",
    "Enjoys rowing; has never lifted weights.", "Has never lifted; would rather start on the machines.",
    "Likes the sled and the rower.", "I never miss a Monday and love rowing.",
    "Squats twice a week for years.", "Ran a marathon last year; lifting 3 times a week since.",
    "Likes the sled, the rower and the ski erg; trains early before work, so sessions must end on time; prefers "
    "machines late in a session; enjoys carries, long holds.",
]  # fmt: skip


def plan_for(brief):
    squat = exercise("barbell_back_squat", "Barbell back squat")
    press = exercise("barbell_overhead_press", "Barbell overhead press")
    rdl = exercise("barbell_rdl", "Barbell Romanian deadlift")
    return valid_plan(brief, sessions=one_day(squat, press, rdl))


def checked(note):
    """(plan-check's answer, its code, the brief's stop flags) for this note with Limits empty."""
    home = coach_home()
    out, code = profile_save(home, {**HOME_GYM, "limits": "", "experience": {"level": "3+", "note": note}})
    assert code == 0, out
    out, code = helpers.run(home, "plan-brief")
    assert code == 0, out
    brief = read(home, "plan-brief.json")
    out, code = _check(home, plan_for(brief))
    return out, code, brief.get("stop_flags")


class NoNoteConditionPassesSilentlyTest(unittest.TestCase):
    def test_each_is_refused_stopped_or_named(self):
        for note in dict.fromkeys(CHECKS + REVIEWER + MORE):
            with self.subTest(note=note):
                out, code, stops = checked(note)
                if stops or code != 0:
                    continue
                line = out.get("read_yourself", "")
                self.assertTrue(line.startswith(read_yourself.LEAD), out)
                for sentence in [s.strip() for s in note.split(".") if s.strip()]:
                    self.assertIn(sentence, line)

    def test_an_injury_in_the_note_is_read_as_limits_are(self):
        for note in ["Weak lower back", "Unstable left shoulder", "Knee reconstruction", "Shoulder impingement",
                     "Tennis elbow on the right", "My knee gives out sometimes", "Two shoulder dislocations",
                     "Lower back gives out", "Hip scope last year", "Dislocated my right shoulder twice"]:  # fmt: skip
            with self.subTest(note=note):
                out, code, _ = checked(note)
                self.assertNotEqual(code, 0, out)
                self.assertTrue(any("loads a limit in Your setup" in r for r in out.get("reasons", [])), out)

    def test_a_plain_note_holds_nothing_and_is_never_named(self):
        for note in PLAIN:
            with self.subTest(note=note):
                out, code, _ = checked(note)
                self.assertEqual((code, out.get("read_yourself")), (0, ""), out)


if __name__ == "__main__":
    unittest.main()
