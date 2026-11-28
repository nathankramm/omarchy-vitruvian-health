"""Round 35, M12 (E-2), the engine's half: what a drop would do, asked before it does it. An export Vitruvian reads
itself is asked as an import ("nothing in it leaves your computer"); any other file as a send to the agent, which reads
all of it. Every file is synthetic."""

import os
import tempfile
import unittest

import helpers
from test_apple_any_layout import export_xml, zip_of


def a_pdf():
    path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "lab report.pdf")
    with open(path, "wb") as f:
        f.write(b"%PDF-1.4\n% a synthetic lab report\n")
    return path


class AskTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()

    def test_an_export_is_asked_as_an_import(self):
        out, _ = helpers.run(self.home, "add-ask", zip_of({"apple_health_export/export.xml": export_xml()}))
        self.assertEqual((out.get("kind"), out.get("button")), ("import", "Import"), out)
        # the file stays; its values go with a plan as every value does (round 38, E-5)
        self.assertIn("the file never goes to your agent", out.get("text", ""))

    def test_a_document_is_asked_as_a_send(self):
        out, _ = helpers.run(self.home, "add-ask", a_pdf())
        self.assertEqual((out.get("kind"), out.get("button")), ("add", "Send to your agent"), out)
        self.assertTrue(out.get("text", "").startswith("Send lab report.pdf to "), out)


if __name__ == "__main__":
    unittest.main()
