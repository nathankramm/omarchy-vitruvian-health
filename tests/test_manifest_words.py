"""What the marketplace and Omarchy's plugin menus say of Vitruvian (round 49). `description` is the marketplace's
"Short marketplace summary" and the catalog's line, so it says what the repo's description and the README's opening
say, with no claim that Vitruvian checks a plan (D375). `keywords` name every export Vitruvian imports."""

import json
import os
import re
import unittest

import helpers

SUMMARY = (
    "The perfect male body for your height, your measurements against it, and a training plan your own AI agent writes"
    " from your record."
)


def manifest():
    with open(os.path.join(helpers.REPO, "manifest.json"), encoding="utf-8") as f:
        return json.load(f)


class ManifestWordsTest(unittest.TestCase):
    def test_the_description_is_the_repos_summary(self):
        description = manifest()["description"]
        self.assertEqual(description, SUMMARY)
        self.assertNotRegex(description, r"(?i)\bcheck")

    def test_the_keywords_name_every_export_it_imports(self):
        keywords = manifest()["keywords"]
        for word in ("apple health", "health connect", "whoop", "android"):
            self.assertIn(word, keywords)
        self.assertEqual(len(keywords), len(set(keywords)))
        with open(os.path.join(helpers.REPO, "README.md"), encoding="utf-8") as f:
            exports = re.findall(r"(?m)^### (.+) export$", f.read())
        self.assertEqual(sorted(e.lower() for e in exports), ["apple health", "health connect", "whoop"])
        for export in exports:
            self.assertIn(export.lower(), keywords)


if __name__ == "__main__":
    unittest.main()
