"""D174: the wording guard. Everything a user reads must keep the audit's standard: live cards, the
engine's strings, the QML's strings, the README and the other shipped text. Agent-facing text and
CLI verb names are exempt (Part C10), and every exemption is listed here by name."""

import ast
import glob
import json
import os
import re
import shutil
import tempfile
import unittest

import helpers
import scenarios

REPO = helpers.REPO
FORBIDDEN = (
    ("Looks right", re.compile(r"\b(?:Looks|looks|Look|look) right\b")),
    ("approve", re.compile(r"\bapprov(?:e|es|ed|al)\b", re.IGNORECASE)),
    ("untick", re.compile(r"\bunti(?:ck|cked)\b", re.IGNORECASE)),
    ("tick", re.compile(r"\bti(?:ck|cks|cked)\b", re.IGNORECASE)),
    ("coach", re.compile(r"\bcoach", re.IGNORECASE)),
    ("mean", re.compile(r"\bmean\b", re.IGNORECASE)),
    ("plan-brief.json", re.compile(r"plan-brief\.json")),
    ("brief_id", re.compile(r"brief_id")),
    ("a decision tag", re.compile(r"\bD\d{1,3}\b")),
    ("a space before %", re.compile(r"\d %")),
    ("a lower-case agent name", re.compile(r"(?<![\w/.-])(?:claude|codex|gemini)(?![\w/.-])")),
    # "Due Nov 16" (2026-11-05): "Next" stays only a button's word
    ("Next before a date", re.compile(r"\bNext (?:check-in |fitness tests )?(?:today\b|[A-Z][a-z]{2} \d)")),
    ("Fitness tests today", re.compile(r"\bFitness tests today\b")),
)
# "Health › Daily", never "Health → Daily"; a value's change ("112 → 250") is not a breadcrumb
BREADCRUMB = re.compile(r"[A-Za-z*] → [A-Za-z*]")


def problems(text):
    return [name for name, pattern in FORBIDDEN if pattern.search(text)]


# ---- exemptions (Part C10): the text an agent reads, and names that are not prose -----------------

# card keys whose value is an id, a path, a command or the agent's own document
EXEMPT_KEYS = {
    "id",
    "metric",
    "proposal",
    "folder",
    "figure",
    "generated",
    "agent",
    "theme",
    "numbers",
    "groups_ids",
    "agent_how",
}
# engine strings only an agent or a terminal reads, by the file and the fragment that names them
AGENT_FACING = {
    "cli.py": ("usage:",),
    "verbs_add.py": ("usage: approve",),
    "verbs_coach.py": ("usage: coach", "usage: plan-brief", "Read ", "brief_id"),
    "launch.py": ("",),  # every line is the agent's prompt
    "plan.py": ("",),  # plan-check's refusals go to the agent; CHECKED_LINE is tested on the card
    "plan_binding.py": ("",),  # the same refusals
    "plan_index.py": ("",),  # the same refusals
    "plan_words.py": ("",),  # the same refusals, and the word lists themselves
    "proposal.py": ("",),  # proposal-check's refusals go to the agent; held rows are tested on the card
    "dose.py": ("",),  # the same refusals; its text() lines are tested on the card
    "brief.py": ("",),  # the brief is the agent's file; what the user sees of it is tested on the card
}
# QML strings that are CLI verbs or card keys, never prose
QML_NAMES = re.compile(r"^(?:approve|coach|[a-z_-]+)$")


def is_agent_facing(name, text):
    return any(fragment in text for fragment in AGENT_FACING.get(name, ()))


def card_strings(value, path=""):
    """(path, text) for every string a card holds, skipping the exempt keys."""
    if isinstance(value, dict):
        for k, v in value.items():
            if k not in EXEMPT_KEYS:
                yield from card_strings(v, f"{path}.{k}")
    elif isinstance(value, list):
        for n, v in enumerate(value):
            yield from card_strings(v, f"{path}[{n}]")
    elif isinstance(value, str):
        yield path, value


def docstrings(tree):
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                out.add(id(body[0].value))
    return out


def engine_strings(path):
    """Every string constant in a Python file except its docstrings; f-string parts included."""
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    skip = docstrings(tree)
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in skip:
            yield node.lineno, node.value


QML_STRING = re.compile(r'"((?:[^"\\\n]|\\.)*)"')
QML_COMMENT = re.compile(r"(^|\s)//.*$")


def qml_strings(path):
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if line.lstrip().startswith(("import ", "//")):
                continue
            for text in QML_STRING.findall(QML_COMMENT.sub("", line)):
                if not QML_NAMES.match(text):
                    yield n, text


class TheGuardItself(unittest.TestCase):
    def test_it_catches_every_forbidden_word(self):
        for bad, name in (
            ("Looks right", "Looks right"),
            ("you approve each one", "approve"),
            ("Fix or untick the rows", "untick"),
            ("tick it in Your setup", "tick"),
            ("to coach", "coach"),
            ("your 30-day mean", "mean"),
            ("read plan-brief.json", "plan-brief.json"),
            ("the brief_id", "brief_id"),
            ("as decided in D123", "a decision tag"),
            ("13.5 % body fat", "a space before %"),
            ("sent to claude in a terminal", "a lower-case agent name"),
            ("Last check-in Nov 2 · Next Nov 16", "Next before a date"),
            ("Next check-in Nov 16", "Next before a date"),
            ("Fitness tests today", "Fitness tests today"),
        ):
            with self.subTest(bad=bad):
                self.assertIn(name, problems(bad))

    def test_it_catches_a_readme_arrow(self):
        self.assertTrue(BREADCRUMB.search("Health → your picture"))
        self.assertFalse(BREADCRUMB.search("LDL-C 112 → 250"))

    def test_next_stays_a_buttons_word(self):
        self.assertEqual(problems("Next"), [])
        self.assertEqual(problems("Save and next"), [])

    def test_it_leaves_good_text_alone(self):
        for good in (
            "Your 30-day average",
            "Your weight is down more than 5% in 6 months.",
            "This means nothing",
            "statistics",
            "Claude is writing your plan in a terminal.",
            "a thick tape",
        ):
            with self.subTest(good=good):
                self.assertEqual(problems(good), [])


class Cards(unittest.TestCase):
    def scan(self, home):
        card = helpers.run(home, "card")[0]
        return [f"{p}: {t!r} ({', '.join(problems(t))})" for p, t in card_strings(card) if problems(t)]

    def test_the_sample_and_the_review_sample(self):
        for name in ("sample", "sample-review"):
            with self.subTest(name=name):
                home = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), name)
                shutil.copytree(os.path.join(helpers.FIXTURES, name), home)
                self.assertEqual(self.scan(home), [])

    def test_a_first_day_and_a_new_user(self):
        for entries in (scenarios.empty(), scenarios.height_only(), scenarios.one_checkin(), scenarios.dexa(5)):
            home = helpers.new_home()
            helpers.write_index(home, entries)
            self.assertEqual(self.scan(home), [])

    def test_the_export(self):
        home = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
        shutil.copytree(os.path.join(helpers.FIXTURES, "sample"), home)
        text = helpers.run(home, "export-copy")[0]["markdown"]
        self.assertEqual([line for line in text.split("\n") if problems(line)], [])


class Sources(unittest.TestCase):
    def test_engine_strings(self):
        bad = []
        for path in sorted(glob.glob(os.path.join(REPO, "python", "vitruvian", "*.py"))):
            name = os.path.basename(path)
            for line, text in engine_strings(path):
                if " " in text and problems(text) and not is_agent_facing(name, text):
                    bad.append(f"{name}:{line}: {text!r} ({', '.join(problems(text))})")
        self.assertEqual(bad, [])

    def test_qml_strings(self):
        bad = []
        for path in sorted(glob.glob(os.path.join(REPO, "qml", "**", "*.qml"), recursive=True)):
            for line, text in qml_strings(path):
                if problems(text):
                    bad.append(f"{os.path.relpath(path, REPO)}:{line}: {text!r} ({', '.join(problems(text))})")
        self.assertEqual(bad, [])


class ShippedText(unittest.TestCase):
    def lines_of(self, name):
        with open(os.path.join(REPO, name), encoding="utf-8") as f:
            return f.read().split("\n")

    def assertClean(self, lines):
        self.assertEqual([line[:140] for line in lines if problems(line)], [])

    def test_the_readme(self):
        lines = self.lines_of("README.md")
        self.assertClean(lines)
        self.assertEqual([line[:140] for line in lines if BREADCRUMB.search(line)], [])

    def test_the_notice(self):
        self.assertClean(self.lines_of("NOTICE"))

    def test_the_top_changelog_entry_only(self):
        text = "\n".join(self.lines_of("CHANGELOG.md"))
        top = text.split("\n## ")[1]
        self.assertClean(top.split("\n"))

    def test_the_manifest(self):
        with open(os.path.join(REPO, "manifest.json"), encoding="utf-8") as f:
            m = json.load(f)
        self.assertClean([m["description"], *m["keywords"], *(s.get("description", "") for s in m.get("settings", []))])

    def test_what_definitions_paints_from_the_data(self):
        with open(os.path.join(REPO, "data", "sources.json"), encoding="utf-8") as f:
            src = json.load(f)
        fields = ("what", "why", "ideal", "source", "measure", "short", "note")
        shown = [g.get(k, "") for g in src["groups"].values() for k in fields]
        for own in src["metrics"].values():
            shown += [own[k] for k in ("what", "why", "ideal", "source", "measure", "short") if k in own]
            shown += [c["cite"] for c in own.get("citations", [])]
        self.assertClean(shown)

    def test_the_dictionarys_labels_and_instructions(self):
        with open(os.path.join(REPO, "data", "dictionary.json"), encoding="utf-8") as f:
            metrics = json.load(f)["metrics"]
        self.assertClean(
            [m["label"] for m in metrics] + [(m.get("checkin") or {}).get("instruction", "") for m in metrics]
        )


if __name__ == "__main__":
    unittest.main()
