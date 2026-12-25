"""Round 80f, item 133: the README links each workout app where people get it, in one line of its own where Export to
workout app first describes it. Every link is the store's region-free address with nothing added: Google Play's id is
the one query it may carry. The window gives no store link, and its chooser says the same devices as the README."""

import os
import re
import unittest
from urllib.parse import urlsplit

import helpers
from test_hae_readme import flat, readme, section
from test_heavyset_readme import changelog
from vitruvian import workout_apps

LIFTOSAUR = (
    ("App Store", "https://apps.apple.com/app/id1661880849"),
    ("Google Play", "https://play.google.com/store/apps/details?id=com.liftosaur.www.twa"),
    ("liftosaur.com", "https://www.liftosaur.com"),
)
HEAVYSET = (("App Store", "https://apps.apple.com/app/id1171500310"),)
LINES = {
    "**Liftosaur** is a free lifting app for iPhone, Android and the web that needs no account:": LIFTOSAUR,
    "**HeavySet** is a lifting app for iPhone only:": HEAVYSET,
}
LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
HOSTS = ("apps.apple.com", "itunes.apple.com", "play.google.com", "liftosaur.com", "www.liftosaur.com")
PLAY_ID = "id=com.liftosaur.www.twa"
SHIPPED = ("data", "python/vitruvian", "qml")


def app_links(text):
    """(words, address) of each link in the text to an app store or to an app's own site, in order."""
    return [(words, url) for words, url in LINK.findall(text) if urlsplit(url).hostname in HOSTS]


class StoreLinksTest(unittest.TestCase):
    def setUp(self):
        self.text = readme()
        self.section = section(self.text, "Export to workout app")

    def test_each_app_has_a_line_of_its_own_with_its_links(self):
        paragraphs = [flat(p) for p in self.section.split("\n\n")]
        for said, links in LINES.items():
            with self.subTest(app=said.split("**")[1]):
                line = said + " " + " · ".join(f"[{words}]({url})" for words, url in links) + "."
                self.assertIn(line, paragraphs)

    def test_the_readme_links_the_apps_there_and_nowhere_else(self):
        self.assertEqual(app_links(self.section), [*LIFTOSAUR, *HEAVYSET])
        self.assertEqual(app_links(self.text), [*LIFTOSAUR, *HEAVYSET])

    def test_no_address_carries_a_country_or_a_tag(self):
        """No referral: the address is the app's own, so each visitor lands in the store of their own country."""
        stores = [urlsplit(url) for _, url in app_links(self.text) if "liftosaur.com" not in urlsplit(url).netloc]
        self.assertEqual(len(stores), 3)
        for parts in stores:
            with self.subTest(host=parts.netloc):
                play = parts.netloc == "play.google.com"
                self.assertRegex(parts.path, r"^/store/apps/details$" if play else r"^/app/id\d+$")
                self.assertEqual((parts.query, parts.fragment), (PLAY_ID if play else "", ""))

    def test_the_walkthrough_says_what_to_get_first(self):
        """A reader sent straight to the steps has neither the app nor the shortcut yet."""
        walk = flat(self.section[self.section.find("#### HeavySet, step by step") :])
        first = (
            "First get HeavySet and the Send to HeavySet shortcut on your iPhone: both links are "
            "[just above](#export-to-workout-app)."
        )
        self.assertIn(first, walk)
        self.assertLess(walk.index(first), walk.index("1. On your iPhone, run Send to HeavySet"))

    def test_the_changelog_says_where_and_that_the_app_is_the_same(self):
        with open(os.path.join(helpers.REPO, "CHANGELOG.md"), encoding="utf-8") as f:
            entry = changelog("0.1.28") if "## 0.1.28 " in f.read() else ""
        self.assertIn("Liftosaur on the App Store, Google Play and the web, and HeavySet on the App Store", entry)
        self.assertIn("Nothing in the app itself changed.", entry)


class WindowTest(unittest.TestCase):
    def test_the_chooser_says_the_same_devices(self):
        rows = {row["app"]: row["line"] for row in workout_apps.APPS}
        said = flat(section(readme(), "Export to workout app"))
        self.assertTrue(rows["liftosaur"].startswith("Free on iPhone, Android and the web."))
        self.assertIn("a free lifting app for iPhone, Android and the web", said)
        self.assertTrue(rows["heavyset"].startswith("iPhone."))
        self.assertIn("a lifting app for iPhone only", said)

    def test_the_plugin_holds_no_store_link(self):
        found = []
        for folder in SHIPPED:
            for root, _, names in os.walk(os.path.join(helpers.REPO, folder)):
                for name in (n for n in names if n.endswith((".py", ".qml", ".js", ".json"))):
                    with open(os.path.join(root, name), encoding="utf-8") as f:
                        text = f.read()
                    found += [name for host in ("apps.apple.com", "play.google.com") if host in text]
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
