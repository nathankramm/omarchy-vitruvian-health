"""Fixes from the first real use (D70–D74): US English, natural labels, the full Body
table before any tape, and optional fitness tests."""

import json
import os
import re
import unittest

import helpers
import scenarios

BRITISH = (
    "colour",
    "centre",
    "metre",
    "litre",
    "behaviour",
    "favourite",
    "grey",
    "analyse",
    "organise",
    "recognise",
    "catalogue",
    "programme",
    "defence",
    "licence",
    "labelled",
    "anonymis",
)
RUNTIME = ("python", "qml", "data", "agents", "bin", "README.md", "NOTICE", "CHANGELOG.md", "manifest.json")
BRITISH_RE = re.compile(r"\b(" + "|".join(BRITISH) + r")", re.IGNORECASE)


def british_hits(text):
    return BRITISH_RE.findall(text)


def runtime_files():
    for top in RUNTIME:
        path = os.path.join(helpers.REPO, top)
        if os.path.isfile(path):
            yield path
            continue
        for root, _dirs, files in os.walk(path):
            for name in files:
                yield os.path.join(root, name)


class UsEnglishTest(unittest.TestCase):
    """D70: no British spellings in anything the user sees."""

    def test_no_british_spellings_in_runtime_files(self):
        hits = []
        for path in runtime_files():
            with open(path, encoding="utf-8", errors="replace") as f:
                for n, line in enumerate(f, 1):
                    for word in british_hits(line):
                        hits.append(f"{os.path.relpath(path, helpers.REPO)}:{n}: {word}")
        self.assertEqual(hits, [])

    def test_positive_control_the_scanner_catches_them(self):
        self.assertEqual(
            [w.lower() for w in british_hits("The Colour of the centre, analysed in grey; licence; labelled")],
            ["colour", "centre", "analyse", "grey", "licence", "labelled"],
        )
        self.assertEqual(british_hits("color, center, gray, Commons.Color, analyze"), [])

    def test_the_scan_reads_files(self):
        self.assertGreater(len(list(runtime_files())), 30)


class LabelsTest(unittest.TestCase):
    """D71: natural site names, never a comma."""

    def test_no_label_has_a_comma(self):
        from vitruvian import dictionary

        self.assertEqual([m["label"] for m in dictionary.metrics() if "," in m["label"]], [])

    def test_the_four_site_names(self):
        from vitruvian import dictionary

        self.assertEqual(
            [
                dictionary.get(m)["label"]
                for m in ("biceps_flexed", "forearm_flexed", "thigh_upper", "thigh_above_knee")
            ],
            ["Flexed biceps", "Flexed forearm", "Upper thigh", "Lower thigh"],
        )


class BodyBeforeTapeTest(unittest.TestCase):
    """D73: the full table from the start; one line and one button under it."""

    def card(self, entries):
        home = helpers.new_home()
        helpers.write_index(home, entries)
        return helpers.run(home, "card")[0]

    def test_height_only(self):
        body = self.card(scenarios.height_only())["body"]
        self.assertEqual(len(body["tape"]), 13)
        self.assertTrue(all(not r["measured"] for r in body["tape"]))
        for r in body["tape"]:
            self.assertEqual((r["you"], r["gap"], r["pct"]), ("—", "—", "—"))
            self.assertTrue(r["ideal"].endswith(" in"))
        self.assertEqual(body["tape_status"], {"text": "No check-in yet", "due": True, "button": "Start check-in"})
        self.assertNotIn("tape_missing", body)

    def test_measured_first_then_the_rest(self):
        body = self.card(scenarios.mockup())["body"]
        self.assertEqual([r["id"] for r in body["tape"] if r["measured"]], ["waist"])
        self.assertEqual(len(body["tape"]), 13)
        self.assertTrue(body["tape"][0]["measured"])


class FitnessTest(unittest.TestCase):
    """D74: all optional; "I don't do this one"; VO2 max from a watch or a lab."""

    def card(self, home):
        return helpers.run(home, "card")[0]

    def home(self, entries=None):
        home = helpers.new_home()
        helpers.write_index(home, entries or scenarios.height_only())
        return home

    def test_vo2_max_is_never_asked_by_hand(self):
        card = self.card(self.home())
        self.assertNotIn("vo2max", [s["id"] for s in card["checkin"]["sites"]])
        out, _ = helpers.run(
            self.home(), "checkin-save", json.dumps({"values": {"vo2max": {"readings": ["44"], "unit": "mL/kg/min"}}})
        )
        self.assertEqual(out["results"]["vo2max"]["status"], "refused")

    def test_unmeasured_is_a_dash_and_vo2_max_says_where_it_comes_from(self):
        health = self.card(self.home())["health"]
        rows = {r["id"]: r for r in health["fitness"]}
        self.assertEqual((rows["vo2max"].get("latest"), rows["vo2max"]["measured"]), ("\u2014", False))
        self.assertEqual(rows["pushups"].get("latest"), "\u2014")
        self.assertIn("VO\u2082 max comes from a watch or a lab test.", health["fitness_footnotes"])

    def test_a_measured_vo2_max_drops_its_footnote(self):
        home = self.home(scenarios.height_only() + [helpers.entry("vo2max", 44.0, scenarios.d(1), unit="mL/kg/min")])
        health = self.card(home)["health"]
        self.assertEqual(health["fitness_footnotes"], [])

    def test_no_evidence_hedge(self):
        """D134: no asterisk and no "weak evidence" on any view; the README carries the evidence."""
        card = self.card(self.home())
        rows = {r["id"]: r for r in card["health"]["fitness"]}
        self.assertEqual(rows["pushups"]["ideal"], "41")
        text = json.dumps(card, ensure_ascii=False)
        for hedge in ("weak evidence", "rests on", "\u00b1"):
            self.assertNotIn(hedge, text)
        # no evidence mark on a view ("*" stays legal in a unit like 10*3/uL)
        self.assertNotIn("*", json.dumps([card["health"], card["body"], card["checkin"]], ensure_ascii=False))

    def test_no_next_date_until_a_test_is_done(self):
        home = self.home()
        card = self.card(home)
        status = card["health"]["fitness_status"]
        self.assertEqual(status["text"], "No fitness tests yet")
        self.assertEqual((status["button"], status["due"]), ("Start fitness tests", True))
        self.assertTrue(card["checkin"]["fitness_due"])
        home = self.home(scenarios.height_only() + [helpers.entry("pushups", 30.0, scenarios.d(1), unit="count")])
        card = self.card(home)
        self.assertEqual(card["health"]["fitness_status"]["text"], "Due Jan 28, 2027")
        self.assertFalse(card["checkin"]["fitness_due"])

    def test_no_chooser(self):
        """D155: every check-in offers the three hand tests; there is nothing to choose."""
        home = self.home()
        card = self.card(home)
        self.assertNotIn("fitness_choices", card["health"])
        self.assertNotIn("skip_label", card["checkin"])
        self.assertEqual(
            [r["id"] for r in card["health"]["fitness"]], ["vo2max", "pushups", "one_leg_stand", "sit_to_stand"]
        )
        fitness = [s["id"] for s in card["checkin"]["sites"] if s["cadence"] == "quarterly"]
        self.assertEqual(fitness, ["pushups", "one_leg_stand", "sit_to_stand"])
        out, code = helpers.run(home, "fitness-skip", "pushups", "on", check=False)
        self.assertEqual(out["error"], "unknown verb")
        self.assertNotEqual(code, 0)

    def write_choices(self, home, choices):
        path = os.path.join(home, "preferences.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(choices, f)
        os.chmod(path, 0o600)
        return path

    def test_saved_choices_are_ignored_then_dropped_silently(self):
        """D155: a hidden test shows again at once; the first save drops the old choices."""
        home = self.home()
        path = self.write_choices(home, {"fitness_skip": ["pushups", "sit_to_stand"]})
        card = self.card(home)
        self.assertIn("pushups", [r["id"] for r in card["health"]["fitness"]])
        self.assertIn("pushups", [s["id"] for s in card["checkin"]["sites"]])
        self.assertTrue(os.path.exists(path), "the card is a read verb: it changes nothing")
        out, code = helpers.run(
            home, "checkin-save", json.dumps({"values": {"pushups": {"readings": ["30"], "unit": "count"}}})
        )
        self.assertEqual(code, 0, out)
        self.assertFalse(os.path.exists(path))
        self.assertNotIn("preferences", json.dumps(out))

    def test_a_weigh_in_drops_them_too_and_keeps_anything_else(self):
        home = self.home()
        path = self.write_choices(home, {"fitness_skip": ["pushups"], "later": 1})
        out, code = helpers.run(home, "log-weight", "200", "lb")
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.exists(path), "anything else in the file is kept")
        with open(path, encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"later": 1})

    def test_delete_all_still_removes_an_old_preferences_file(self):
        home = self.home()
        self.write_choices(home, {"fitness_skip": ["pushups"]})
        out, _ = helpers.run(home, "delete-all", "--confirm", "delete")
        self.assertTrue(out["folder_removed"])


if __name__ == "__main__":
    unittest.main()
