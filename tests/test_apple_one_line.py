"""Round 35, D1-9 (= D2-7): the iOS 16 repair (a Record with its startDate twice) took the second startDate on any
line that held two, so an export re-saved with no line breaks lost every second record as "no start date" and still
said it was imported. The repair now stays inside one Record's tag, and a tag cut where a long line is read in pieces
is read whole. Every export is synthetic."""

import io
import unittest
import zipfile

import helpers
import scenarios
from test_apple_health import HK, entries, make_zip, rec, run_import
from vitruvian import apple_health


def weights(n, dup=False):
    out = []
    for day in range(1, n + 1):
        start = f"2026-10-{day:02d} 07:00:00 -0500"
        line = rec(HK + "BodyMass", 200 + day / 10, start, unit="lb", source="Scale")
        out.append(line.replace(f'startDate="{start}"', f'startDate="{start}" startDate="{start}"') if dup else line)
    return out


def one_line(path):
    """The same export with every line break taken out, as a re-saved or minified file has it."""
    with zipfile.ZipFile(path) as z:
        files = {n: z.read(n) for n in z.namelist()}
    with zipfile.ZipFile(path, "w") as z:
        for name, data in files.items():
            z.writestr(name, data.replace(b"\n", b" ") if name.endswith("export.xml") else data)
    return path


class OneLineTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())

    def test_every_record_on_one_line_is_read(self):
        for dup in (False, True):
            with self.subTest(dup=dup):
                home = helpers.new_home()
                helpers.write_index(home, scenarios.height_only())
                out, code = run_import(home, one_line(make_zip(weights(28, dup))))
                self.assertEqual(code, 0, out)
                self.assertEqual(len(entries(home, "weight")), 28, out)

    def test_a_tag_cut_between_pieces_is_repaired_whole(self):
        dup = weights(1, dup=True)[0]
        cut = dup.index("startDate=") + 5
        pad = " " * (apple_health.PIECE - cut)
        lines = list(apple_health.fixed_lines(io.BytesIO((pad + dup).encode())))
        text = "".join(t for t, _ in lines)
        self.assertEqual(text.count("startDate="), 1, text[-300:])
        self.assertEqual(sum(n for _, n in lines), len(pad + dup))


if __name__ == "__main__":
    unittest.main()
