#!/usr/bin/env python3
"""What a printed plan's lines did, read from the PDF itself (D185).

    python3 -B tools/plan_pdf_check.py PLAN.pdf CARD_PLAN.json

Prints key=value lines: pages, range_splits (a number range across two lines), lone_words (a paragraph
ending on one short word), bad_breaks (a day or an exercise not found in order, or, where a plan past
TALLEST_PT breaks (D199), a break inside an exercise or after a day's label) and one `broken=` line for
each. CARD_PLAN.json is the card's `plan` block, which says what the paragraphs and the days are.
"""

import html
import json
import re
import subprocess
import sys
import tempfile

PAGE = re.compile(r'<page width="[\d.]+" height="([\d.]+)">(.*?)</page>', re.S)
WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="[\d.]+" yMax="([\d.]+)">(.*?)</word>')
OPEN_RANGE = re.compile(r"\d–⁠?$")
# "it." alone on a line: a word this short can't carry a line
SHORT_WORD = 6
# a progression line's kind, which prints in a column of its own (plan_progression.LABELS)
KIND = re.compile(r"^(?:Lifts|Bodyweight|Holds|Cardio): ")
# a day's band reads its name's "Day 1" and the rest of it (plan_export.day_parts): "DAY 1 Upper body"
DAY_NAME = re.compile(r"(day\s+\d+)\b\s*[:·.,–—-]?\s*(.*)", re.I | re.S)


def page_rows(page, words):
    """A page's words as lines, top to bottom and each left to right: a word whose middle is inside the line
    so far is on it. By place, not pdftotext's order, which reads a right-aligned dose apart from its name."""
    rows = []
    for x, top, bottom, word in sorted(words, key=lambda w: ((w[1] + w[2]) / 2, w[0])):
        middle = (top + bottom) / 2
        if rows and rows[-1]["top"] <= middle <= rows[-1]["bottom"]:
            row = rows[-1]
            row["top"], row["bottom"] = min(row["top"], top), max(row["bottom"], bottom)
            row["placed"].append((x, word))
        else:
            rows.append({"page": page, "top": top, "bottom": bottom, "placed": [(x, word)]})
    for row in rows:
        row["words"] = [word for _, word in sorted(row.pop("placed"))]
    return rows


def lines_of(pdf):
    """[{page, top, bottom, words}] in reading order, with each page's height."""
    with tempfile.NamedTemporaryFile(suffix=".html") as out:
        subprocess.run(["pdftotext", "-bbox", pdf, out.name], check=True, capture_output=True)
        text = out.read().decode("utf-8")
    rows, heights = [], []
    for n, (height, body) in enumerate(PAGE.findall(text), 1):
        heights.append(float(height))
        words = [(float(x), float(top), float(bottom), html.unescape(w)) for x, top, bottom, w in WORD.findall(body)]
        rows += page_rows(n, words)
    return rows, heights


def squash(text):
    return "".join(ch for ch in text if not ch.isspace() and ch != "⁠")


def folded(text):
    """Text without spaces and in one case: a day's label prints in capitals."""
    return squash(text).casefold()


class Stream:
    """Every character on the pages, without spaces and in one case, each knowing its line: pdftotext can
    split a word or drop a kerned space, so text is found by its characters."""

    def __init__(self, rows):
        self.rows = rows
        self.text = ""
        self.owner = []
        for n, row in enumerate(rows):
            for ch in squash("".join(row["words"])):
                # a character can fold to two ("ß" to "ss"): each keeps its line
                self.text += ch.casefold()
                self.owner += [n] * len(ch.casefold())

    def find(self, text, start=0):
        """Where `text` starts and ends at or after `start`, or None when it isn't there."""
        want = folded(text)
        at = self.text.find(want, start) if want else -1
        return None if at < 0 else (at, at + len(want))

    def find_around(self, text, inside, start=0):
        """Where `text` starts and ends at or after `start`, read with `inside` anywhere within it: a name that
        wraps reads with its dose, right-aligned on its first line, between its words (D195)."""
        want, other = folded(text), folded(inside)
        found = [self.find(text, start)]
        found += [self.find(want[:k] + other + want[k:], start) for k in range(1, len(want))] if other else []
        found = [span for span in found if span is not None]
        return min(found) if found else None

    def lines_of(self, text, start=0):
        """The line numbers `text` runs over, or [] when it isn't there."""
        span = self.find(text, start)
        return [] if span is None else sorted(set(self.owner[span[0] : span[1]]))

    def page_at(self, at):
        return self.rows[self.owner[at]]["page"]

    def line_end(self, at):
        """Where the line holding `at` ends: past a day's label, its minutes too."""
        line = self.owner[at]
        while at < len(self.owner) and self.owner[at] == line:
            at += 1
        return at


def range_splits(rows):
    out = []
    for row, after in zip(rows, rows[1:], strict=False):
        if row["words"] and OPEN_RANGE.search(row["words"][-1]) and after["words"][0][:1].isdigit():
            out.append(f"{row['words'][-1]} / {after['words'][0]}")
    return out


def paragraphs(plan):
    """The card's paragraphs: each progression line is one (D190), as is a format-7 plan's one line. A line's
    kind stands in its own column, without its colon (D195), so the paragraph is the line beside it."""
    lines = plan.get("progression")
    lines = [KIND.sub("", line) for line in (lines if isinstance(lines, list) else [lines]) if line]
    texts = [*lines, plan.get("food"), plan.get("protein_note"), *(plan.get("habits") or [])]
    texts += [plan.get("stop"), *(plan.get("health_notes") or [])]
    return [t for t in texts if t]


def lone_words(stream, plan):
    out = []
    for text in paragraphs(plan):
        spanned = stream.lines_of(text)
        if len(spanned) < 2:
            continue
        last = stream.rows[spanned[-1]]["words"]
        if len(last) == 1 and len(last[0]) <= SHORT_WORD:
            out.append(f"{last[0]} ends: {text}")
    return out


def dose_parts(ex):
    """The dose's parts: the work, right-aligned on the name's line, then the rest under the name; the dot
    between the work and the rest stays off the page (D195), so each part is found on its own."""
    return [part for part in (ex["prescription"] or "").split(" · ") if part]


def exercise_pages(stream, ex, cursor):
    """The pages an exercise's lines are on, from its name to its last gray line, and the cursor after it;
    None when it isn't found."""
    parts = dose_parts(ex)
    name = stream.find_around(ex["name"], parts[0] if parts else "", cursor)
    if name is None:
        return None, cursor
    pages, cursor = {stream.page_at(at) for at in range(*name)}, name[1]
    # the work is on the name's first line, so within the name's span or after it
    work = stream.find(parts[0], name[0]) if parts else name
    if work is None:
        return None, cursor
    pages |= {stream.page_at(at) for at in range(*work)}
    cursor = max(cursor, work[1])
    for text in (*parts[1:], ex.get("workaround"), ex.get("bad_weather")):
        span = stream.find(text, cursor) if text else (cursor, cursor)
        if span is None:
            return None, cursor
        pages |= {stream.page_at(at) for at in range(*span)}
        cursor = span[1]
    return pages, cursor


def band_text(n, name):
    """What day n's band reads, but for its minutes; case aside, as the stream reads it (D195)."""
    found = DAY_NAME.fullmatch(name.strip())
    return f"{found.group(1)} {found.group(2)}" if found else f"Day {n} {name.strip()}"


def band_minutes(session):
    """The minutes on the right of a day's band, "about 47 min", from the card's "about 47 of your 60 min"."""
    found = re.match(r"about (\d+)", session.get("minutes") or "")
    return f"about {found.group(1)} min" if found else ""


def day_breaks(stream, n, session, cursor):
    """What is wrong with day n, and the cursor after the day. A band's title that wraps reads with its
    minutes, right-aligned on its first line, between its words (D195)."""
    label = stream.find_around(band_text(n, session["name"]), band_minutes(session), cursor)
    if label is None:
        return [f"no label: {session['name']}"], cursor
    out, cursor, first = [], stream.line_end(label[1] - 1), None
    for ex in session["exercises"]:
        pages, cursor = exercise_pages(stream, ex, cursor)
        if pages is None:
            return out + [f"not found: {ex['name']}"], cursor
        if len(pages) > 1:
            out.append(f"inside an exercise: {ex['name']}")
        first = min(pages) if first is None else first
    if first is not None and stream.page_at(label[0]) != first:
        out.append(f"a label ends a page: {session['name']}")
    return out, cursor


def bad_breaks(stream, plan):
    out, cursor = [], 0
    for n, session in enumerate(plan.get("sessions") or [], 1):
        found, cursor = day_breaks(stream, n, session, cursor)
        out += found
    return out


def main(argv):
    with open(argv[1], encoding="utf-8") as f:
        plan = json.load(f)
    rows, heights = lines_of(argv[0])
    stream = Stream(rows)
    found = {
        "range_splits": range_splits(rows),
        "lone_words": lone_words(stream, plan),
        "bad_breaks": bad_breaks(stream, plan),
    }
    print(f"pages={len(heights)}")
    for key, items in found.items():
        print(f"{key}={len(items)}")
    for items in found.values():
        for item in items:
            print(f"broken={item}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
