"""An added link is never followed (round 30, D1-13): Add copied and sent the file a link pointed to, which may be any
file at all ("labs.pdf" pointing to a private key). Add and a drop of several files refuse a link and say so."""

import os
import unittest

import helpers


def linked(home_parent):
    target = os.path.join(home_parent, "secret.txt")
    with open(target, "w", encoding="utf-8") as f:
        f.write("not a health document")
    link = os.path.join(home_parent, "labs.pdf")
    os.symlink(target, link)
    return link


class AddedLinkTest(unittest.TestCase):
    def test_add_refuses_a_link(self):
        home = helpers.new_home()
        out, code = helpers.run(home, "add", linked(os.path.dirname(home)))
        self.assertNotEqual(code, 0, out)
        self.assertEqual(out["error"], "That is a link to a file, not the file. Add the file it points to.")
        self.assertFalse(os.path.isdir(os.path.join(home, "docs")))

    def test_a_drop_names_the_link(self):
        home = helpers.new_home()
        parent = os.path.dirname(home)
        link = linked(parent)
        other = os.path.join(parent, "notes.zip")
        with open(other, "wb") as f:
            f.write(b"PK\x05\x06" + b"\x00" * 18)
        out, code = helpers.run(home, "add-many", link, other)
        self.assertNotEqual(code, 0, out)
        self.assertIn({"name": "labs.pdf", "why": "it is a link, not the file"}, out["not_added"])


if __name__ == "__main__":
    unittest.main()
