"""Round 63, item G: a read that can be wrong in ways no check sees waits for the person. Round 62's photo of a lab
report (doc 1) and its scan (doc 2) were read with values off by ten and saved on their own; a text PDF (doc 4) read by
the default agent was read right. A photo, a scan and anything the local model reads save nothing on their own, Review
says why, and Confirm all takes only the rows with no warning of their own. Synthetic documents."""

import json
import os
import tempfile
import unittest
import zlib

import helpers
import scenarios
from test_add import check, row, write_proposal
from vitruvian import read_risk

ROUND62 = os.path.join(helpers.FIXTURES, "round62")
PHOTO = os.path.join(ROUND62, "IMG_20261030_184417.jpg")
SCAN = os.path.join(ROUND62, "Scan_2026-11-01_0915.pdf")
TEXT = os.path.join(ROUND62, "CDP_Results_2026-11-03.pdf")
LINES = {
    "photo": "Read from a photo: check each value against your paper, then confirm.",
    "scan": "Read from a scan: check each value against your paper, then confirm.",
    "local": "Read by the local model: check each value against your paper, then confirm.",
}
ROWS = [
    row(1, "ldl_c", "LDL-CHOLESTEROL", "104", "mg/dL"),
    row(2, "hdl_c", "HDL CHOLESTEROL", "52", "mg/dL"),
    row(3, "triglycerides", "TRIGLYCERIDES", "88", "mg/dL"),
]


def added(document, agent=None):
    """A folder with a height and this document added; returns (home, request_id, env)."""
    home = helpers.new_home()
    helpers.write_index(home, scenarios.height_only())
    env = {}
    if agent:
        path = os.path.join(home, "..", "agent-" + agent)
        with open(path, "w", encoding="utf-8") as f:
            f.write(agent + "\n")
        env["VITRUVIAN_AGENT_FILE"] = path
    out, code = helpers.run(home, "add", document, env=env)
    assert code == 0, out
    return home, out["request_id"], env


def saved(home):
    with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
        return [e for e in map(json.loads, f) if e.get("source") == "document"]


def request(home):
    with open(os.path.join(home, "request.json"), encoding="utf-8") as f:
        return json.load(f)


class RiskyReadsTest(unittest.TestCase):
    def read(self, document, agent=None, rows=ROWS):
        home, rid, env = added(document, agent)
        write_proposal(home, rid, rows)
        out, code = check(home)
        self.assertEqual(code, 0, out)
        card, _ = helpers.run(home, "card", env=env)
        return home, rid, out, card

    def test_a_photo_saves_nothing_and_review_says_why(self):
        home, _, out, card = self.read(PHOTO)
        self.assertEqual(request(home)["risky"], "photo")
        self.assertEqual((out["saved"], out["waiting"]), (0, 3))
        self.assertEqual(saved(home), [])
        self.assertEqual(card["review"]["risky"], LINES["photo"])
        self.assertEqual(card["review"]["all_label"], "Confirm all 3")

    def test_a_scan_with_no_text_saves_nothing(self):
        home, _, out, card = self.read(SCAN)
        self.assertEqual(request(home)["risky"], "scan")
        self.assertEqual(out["saved"], 0)
        self.assertEqual(card["review"]["risky"], LINES["scan"])

    def test_a_text_pdf_read_by_the_default_agent_saves_its_rows(self):
        home, _, out, card = self.read(TEXT)
        self.assertEqual(request(home)["risky"], "")
        self.assertEqual((out["saved"], out["waiting"]), (3, 0))
        self.assertEqual([e["value"] for e in saved(home)], [104, 52, 88])
        self.assertIsNone(card["review"])

    def test_the_local_model_s_read_of_a_text_pdf_waits(self):
        home, _, out, card = self.read(TEXT, agent="local")
        self.assertEqual(request(home)["risky"], "local")
        self.assertEqual(out["saved"], 0)
        self.assertEqual(card["review"]["risky"], LINES["local"])

    def test_a_row_with_its_own_warning_is_left_out_of_confirm_all(self):
        rows = ROWS[:2] + [row(3, "triglycerides", "TRIGLYCERIDES", "88", "mg/dL", unsure=True)]
        home, rid, _, card = self.read(PHOTO, rows=rows)
        self.assertEqual([r["clean"] for r in card["review"]["rows"]], [True, True, False])
        self.assertEqual(card["review"]["all_label"], "Confirm 2 of 3")
        out, code = helpers.run(home, "approve", rid, "1", "2", "--all")
        self.assertEqual(code, 0, out)
        self.assertEqual([e["value"] for e in saved(home)], [104, 52])

    def test_the_date_answer_readies_a_risky_read_but_saves_none(self):
        both_ways = [row(n, m, label, value, "mg/dL", date="04/03/2026") for n, m, label, value in (
            (1, "ldl_c", "LDL-CHOLESTEROL", "104"), (2, "hdl_c", "HDL CHOLESTEROL", "52"),
        )]  # fmt: skip
        for document, ready in ((PHOTO, []), (TEXT, [1, 2])):
            with self.subTest(document=os.path.basename(document)):
                home, rid, _, card = self.read(document, rows=both_ways)
                self.assertIsNotNone(card["review"]["date_ask"])
                out, code = helpers.run(home, "date-order", rid, "mdy")
                self.assertEqual(code, 0, out)
                self.assertEqual(out["ready"], ready)
                self.assertEqual(saved(home), [])

    def test_a_typed_note_is_never_risky(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out, code = helpers.run(home, "add-text", "LDL 104 mg/dL today")
        self.assertEqual(code, 0, out)
        self.assertEqual(request(home)["risky"], "")


def pdf(content, head=b"", trailer=b""):
    """A one-stream PDF in the test's own folder."""
    path = os.path.join(tempfile.mkdtemp(prefix="pdf-", dir=os.environ["VITRUVIAN_HOME"]), "made.pdf")
    body = b"%PDF-1.4\n1 0 obj\n<< /Length " + str(len(content)).encode() + head + b" >>\nstream\n" + content
    with open(path, "wb") as f:
        f.write(body + b"\nendstream\nendobj\n" + trailer + b"%%EOF\n")
    return path


class TextLayerTest(unittest.TestCase):
    SHOWN = b"BT /F1 12 Tf 72 712 Td (LDL 104) Tj ET"

    def test_shown_text_is_text(self):
        self.assertTrue(read_risk.has_text(pdf(self.SHOWN)))

    def test_packed_text_is_text(self):
        self.assertTrue(read_risk.has_text(pdf(zlib.compress(self.SHOWN), b" /Filter /FlateDecode")))

    def test_text_drawn_invisibly_over_a_scan_is_none(self):
        self.assertFalse(read_risk.has_text(pdf(b"BT 3 Tr /F1 12 Tf 72 712 Td (LDL 104) Tj ET")))

    def test_an_encrypted_pdf_has_none_it_can_trust(self):
        self.assertFalse(
            read_risk.has_text(pdf(b"BT /F1 1 Tf 0 0 Td (x7\x01) Tj ET", trailer=b"trailer\n<< /Encrypt 2 0 R >>\n"))
        )
        self.assertFalse(read_risk.has_text(pdf(b"q 612 0 0 792 0 0 cm /Im1 Do Q", trailer=b"<< /Encrypt 2 0 R >>\n")))

    def test_a_typed_note_is_no_risk_whatever_agent_reads_it(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        path = os.path.join(home, "..", "agent-local")
        with open(path, "w", encoding="utf-8") as f:
            f.write("local\n")
        out, code = helpers.run(home, "add-text", "LDL 104 mg/dL today", env={"VITRUVIAN_AGENT_FILE": path})
        self.assertEqual(code, 0, out)
        self.assertEqual(request(home)["risky"], "")


class ReviewPaintsItTest(unittest.TestCase):
    def test_review_paints_the_line_under_its_heading(self):
        with open(os.path.join(helpers.REPO, "qml", "views", "Review.qml"), encoding="utf-8") as f:
            qml = f.read()
        self.assertIn('objectName: "review-risky"', qml)
        self.assertIn("root.review.risky", qml)
        self.assertLess(qml.index('"Review: " + root.review.document'), qml.index('objectName: "review-risky"'))


if __name__ == "__main__":
    unittest.main()
