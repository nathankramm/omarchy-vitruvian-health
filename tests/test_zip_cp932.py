"""Round 37, R33-D1-13: a zip made on a Japanese Windows writes its names in cp932 and doesn't set the UTF-8 flag, so
Python reads them as cp437; a name whose character ends in the byte 0x5C (ソ is 0x83 0x5C) showed a backslash, and the
backslash split it into a folder and a file. When the bytes before a backslash are a cp932 character's first byte and
the whole name reads cleanly as cp932, the name is that reading; a real backslash between folders still separates
them, and a cp437 name stays as it was. Every file is synthetic."""

import os
import tempfile
import unittest
import zipfile

import helpers  # noqa: F401  (puts the engine on the path)
from vitruvian import unzip
from vitruvian.verbs_add import EXPORTS


def raw_zip(names):
    """A zip whose entries are named by raw bytes and no UTF-8 flag, as an old Windows zipper writes them."""
    work = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    path = os.path.join(work, "docs.zip")
    stand_ins = [f"n{i:0{len(raw) - 1}d}"[: len(raw)].encode("ascii") for i, raw in enumerate(names)]
    with zipfile.ZipFile(path, "w") as z:
        for stand_in in stand_ins:
            z.writestr(stand_in.decode("ascii"), "%PDF-1.4\n")
    data = open(path, "rb").read()
    for stand_in, raw in zip(stand_ins, names, strict=True):
        assert data.count(stand_in) == 2, stand_in
        data = data.replace(stand_in, raw)
    with open(path, "wb") as f:
        f.write(data)
    return work, path


def unpacked(names):
    """Each entry's name as the unpacker reads it, its folders and file: since round 38 (M16) a document reaches the
    agent as "document N", so the reading is checked where it is made."""
    work, path = raw_zip(names)
    found = unzip.unpack(path, EXPORTS, os.path.join(work, "unpacked"))
    assert len(found.files) == len(names), found.files
    with zipfile.ZipFile(path) as z:
        return ["/".join(unzip._parts(unzip.entry_name(info))) for info in z.infolist()]


class Cp932Test(unittest.TestCase):
    def test_a_trail_byte_is_never_a_folder(self):
        self.assertEqual(unpacked(["ソフト.pdf".encode("cp932")]), ["ソフト.pdf"])

    def test_in_a_folder_too(self):
        self.assertEqual(unpacked(["検査結果\\ソフト.pdf".encode("cp932")]), ["検査結果/ソフト.pdf"])

    def test_a_windows_folder_still_separates(self):
        self.assertEqual(unpacked([b"labs\\result.pdf"]), ["labs/result.pdf"])

    def test_a_cp437_name_stays_as_it_was(self):
        # "Résumé\lab.pdf" in cp437: é is 0x82, and 0x82 0x5C is no cp932 character
        self.assertEqual(unpacked(["Résumé\\lab.pdf".encode("cp437")]), ["Résumé/lab.pdf"])

    def test_a_cp437_name_that_also_reads_as_cp932_stays(self):
        # both read cleanly as cp932 ("f〉 M〕ler", "a､o"), yet no backslash in them is a character's second byte
        self.assertEqual(unpacked(["Ergebnis für Müller.pdf".encode("cp437")]), ["Ergebnis für Müller.pdf"])
        self.assertEqual(unpacked(["año\\lab.pdf".encode("cp437")]), ["año/lab.pdf"])


if __name__ == "__main__":
    unittest.main()
