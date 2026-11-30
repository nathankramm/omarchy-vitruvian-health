"""Export (D171, D173): the record as one engine-built document, written as Markdown (Copy for your
agent) or as a print-friendly HTML page that a headless browser prints to PDF. Never the agent's
words: the card's own texts and the record's values. Page 1 is a one-page summary; the full tape
and a capped history follow, so the export stays a fixed size."""

import html
import re

from . import card as card_view
from . import dictionary, pdf_type, retest, units, views_add
from .clock import day_of
from .record import written

TITLE = "Vitruvian"
# the PDF's own title under the brand line, as the plan's page has its own (D195); the file keeps TITLE
HEADING = "Your record"
WELLNESS = (
    "Vitruvian is a wellness tool. It does not diagnose, treat or interpret results, and it is not "
    "a medical device. The ideal is defined for men."
)
# body measurements in the history: the check-in's tape, body fat and the weight of those days
BODY_GROUP = "body"
# D173 caps: the last results of each lab, and the newest check-ins plus the very first
LAB_RESULTS = 5
CHECK_INS = 5
FIRST = "First"
CONTINUED = " (continued)"
NONE_YET = "None yet"
# Health: the bold value, its dim date, the comparison. Body and Tape: You bold, Ideal and Gap
# plain, % of ideal dim (D165, D174)
HEALTH_CELLS = ("value", "dim", "")
BODY_CELLS = ("value", "", "", "dim")


class OldDate(str):
    """A date past its limit (D185): the PDF paints it in the attention color, and the Markdown, which has
    no color, bolds it. Riding on the text itself, it survives every slice a page makes of a table."""


def dated(text, old):
    return OldDate(text) if old else text


def section(title, head, rows, note="", plain=False, inline=False, foot="", cells=HEALTH_CELLS):
    """One table: `plain` prints every cell alike (a history by date), else the app's grammar;
    `inline` prints its rows as one line ("Height 6′2″ · Birth year 1986"); `foot` is a line under
    the table; `cells` styles the columns after the label, as the window's rows do (D174)."""
    return {
        "title": title,
        "head": head,
        "rows": rows,
        "note": note,
        "plain": plain,
        "inline": inline,
        "foot": foot,
        "cells": cells,
    }


def details_section(card):
    d = (card.get("details") or {}).get("values") or {}
    rows = [["Height", (card.get("body") or {}).get("height") or ""]]
    if d.get("birth_year"):
        rows.append(["Birth year", d["birth_year"]])
    # no column heads: what you entered, on one line on the page
    return section("Your details", [], rows, inline=True)


def gaps_note(b):
    """ "Fat to lose 9.4 lb · Muscle to build 15.7 lb": Body's two headlines, as one line."""
    return " · ".join(f"{h['label']} {h['value']}" for h in b.get("headline") or [])


def body_fat_label(v, block):
    """ "Body fat (DEXA scan, Oct 25)" or "Body fat (estimate from your waist on May 3)": a printed row names its
    source, and an estimate its waist's date (round 29)."""
    bf = v.body["body_fat"]
    if bf["kind"] == "measured":
        return f"{block['label']} ({card_view.measured_note(v, bf)})"
    return f"{block['label']} ({card_view.estimate_note(v, bf)})"


def body_summary(card, v):
    """Body: weight and body fat under Fat to lose · Muscle to build (D173); the waist is in Tape."""
    b = card.get("body")
    if not b:
        return section("Body", ["You", "Ideal", "Gap"], [], card_view.NEEDS_DATA)
    rows = []
    if b.get("weight"):
        rows.append([b["weight"]["label"], b["weight"]["you"], b["weight"]["ideal"], ""])
    fat = b.get("body_fat")
    if fat:
        rows.append([body_fat_label(v, fat), fat["you"], fat["ideal"], ""])
    # the waist is Tape's first row: no section repeats another's numbers (the owner, 2026-11-15)
    estimated = bool(fat) and fat["kind"] == "estimate"
    foot = card_view.ESTIMATE_NOTE if estimated else ""
    return section("Body", ["You", "Ideal", "Gap"], rows, gaps_note(b), foot=foot, cells=BODY_CELLS)


def tape_section(card):
    """Page 2: the Body view's full tape table, every site (D73)."""
    b = card.get("body")
    rows = [[r["label"], r["you"], r["ideal"], r["gap"], r["pct"]] for r in (b or {}).get("tape") or []]
    return section("Tape", ["You", "Ideal", "Gap", "% of ideal"], rows, cells=BODY_CELLS)


def health_sections(card):
    h = card["health"]
    daily = [[r["label"], r["mean30"], r["date"], r["ideal"]] for r in h["daily"]]
    fitness = [[r["label"], r["latest"], dated(r["date"], r["old"]), r["ideal"]] for r in h["fitness"]]
    labs = [[r["label"], r["text"], dated(r["date"], r["old"]), r["lab_range"]] for r in h["labs"]]
    return {
        "labs": section("Labs", ["Latest", "Date", "Lab's range"], labs),
        "daily": section("Daily", ["30-day average", "Date", "Ideal"], daily),
        "fitness": section("Fitness", ["Latest", "Date", "Ideal"], fitness),
    }


def lab_history(v):
    """Each lab with two or more results, its last LAB_RESULTS newest first, as the document wrote
    them; None when no lab has two (D173)."""
    rows = []
    for mid in dictionary.ids_in("labs"):
        results = []
        for e in v.record.of(mid):
            shown = written(e)
            value = views_add.as_written(e, shown)
            unit = str(shown.get("unit") or e["unit"])
            rng = units.range_text(units.lab_range(mid, e.get("lab_range")))
            results.append((day_of(e["date"]), units.with_unit(value, unit), rng))
        if len(results) < 2:
            continue
        label = dictionary.get(mid)["label"]
        newest = sorted(results, key=lambda r: r[0], reverse=True)[:LAB_RESULTS]
        # only the value in use: the rows under it are a history, and a history is old by nature
        old = retest.is_old(newest[0][0], v.today, retest.LAB_DAYS)
        rows += [[label, r[1], dated(v.date(r[0]), old and r is newest[0]), r[2]] for r in newest]
    if not rows:
        return None
    return section("Lab history", ["Value", "Date", "Lab's range"], rows, plain=True)


def check_in_days(v):
    """{day: {metric: value}} for each day with a tape measurement or a body fat, with that day's
    weight. Not every weigh-in: no raw daily data."""
    days = {}
    for mid in dictionary.ids_in(BODY_GROUP):
        if mid in ("height", "weight", "lean_mass"):
            continue
        for day, e in v.record.daily(mid).items():
            days.setdefault(day, {})[mid] = e["value"]
    for day, kept in days.items():
        weight = v.record.daily("weight").get(day)
        if weight:
            kept["weight"] = weight["value"]
    return days


def body_history(v):
    """One table: the CHECK_INS newest check-ins and, when there are older ones, the very first as
    a baseline headed "First" (D173)."""
    days = check_in_days(v)
    order = sorted(days, reverse=True)
    shown = order[:CHECK_INS]
    heads = [v.date(d) for d in shown]
    if shown and retest.is_old(shown[0], v.today, retest.TAPE_DAYS):
        heads[0] = OldDate(heads[0])
    note = ""
    if len(order) > CHECK_INS:
        shown.append(order[-1])
        heads.append(FIRST)
        note = f"First is {v.date(order[-1])}, your first check-in."
    # only a measure with more than one reading: one taken once is Tape's or Body's already, and an empty column says
    # nothing (the owner, 2026-11-15: twelve near-empty rows on his PDF)
    metrics = [m for m in ORDER if sum(m in days[d] for d in shown) > 1]
    kept = [i for i, d in enumerate(shown) if any(m in days[d] for m in metrics)]
    heads = [heads[i] for i in kept]
    rows = [
        [_label(m)] + [_body_text(v, m, days[shown[i]][m]) if m in days[shown[i]] else "" for i in kept]
        for m in metrics
    ]
    if not rows:
        return None
    return section("Body history", heads, rows, note, plain=True)


def _label(mid):
    return dictionary.get(mid)["label"]


ORDER = {mid: n for n, mid in enumerate(m["id"] for m in dictionary.metrics() if m["group"] == BODY_GROUP)}


def _body_text(v, mid, value):
    if dictionary.get(mid)["canonical_unit"] == "cm":
        return v.length(value)
    return units.value_text(mid, value, v.sys)


def content(card, v):
    """The one document both exports carry (D171, D173): a section with nothing to say is left out, never "None yet"
    beside the rest (the owner, 2026-11-15: the record on one page when it fits)."""
    health = health_sections(card)
    labs = lab_history(v)
    history = body_history(v)
    summary = [details_section(card), health["labs"], health["daily"], health["fitness"], body_summary(card, v)]
    return {
        # a dated document's title always carries the year (D174)
        "title": f"{TITLE} · {units.date_text(v.today, v.sys)}",
        "date": units.date_text(v.today, v.sys),
        "summary": [s for s in summary if s["rows"] or s["title"] == "Body"],
        "history": [tape_section(card), *([labs] if labs else []), *([history] if history else [])],
        "made": f"Made by Vitruvian on {units.date_text(v.today, v.sys)}.",
        "note": WELLNESS,
        "paper": paper(v.env, v.sys),
    }


# the territories whose glibc locale prints on US Letter (its LC_PAPER): Canada, Mexico, Chile, Colombia, the
# Philippines and the rest are metric on Letter paper (round 40, F-5: their record PDF came out A4)
LETTER_TERRITORIES = {"BO", "CA", "CL", "CO", "CR", "GT", "MX", "NI", "PA", "PH", "PR", "SV", "US", "VE"}
TERRITORY = re.compile(r"^[a-z]{2,3}_([A-Z]{2})\b")


def paper(env, sysname):
    """The locale's own paper, as LC_PAPER says it (LC_ALL first, then LANG); the units' where it says none."""
    env = env or {}
    for key in ("LC_ALL", "LC_PAPER", "LANG"):
        m = TERRITORY.match(str(env.get(key) or ""))
        if m:
            return "Letter" if m.group(1) in LETTER_TERRITORIES else "A4"
    return "A4" if sysname == "metric" else "Letter"


# ---- Markdown --------------------------------------------------------------------------


def _md_cell(text):
    """A cell never breaks its row: a line break reads as a space, a bar as text (round 25, review #6)."""
    cell = " ".join(str(text).replace("|", "\\|").splitlines())
    return f"**{cell}**" if isinstance(text, OldDate) else cell


def _md_table(s):
    out = [f"## {s['title']}", ""]
    if s["note"]:
        out += [s["note"], ""]
    if not s["rows"]:
        return out if s["note"] else out + [NONE_YET, ""]
    if not s["head"]:
        return out + [f"- {r[0]}: {r[1]}" for r in s["rows"]] + [""]
    head = [""] + [h for h in s["head"]]
    width = max(len(r) for r in s["rows"])
    head = (head + [""] * width)[:width]
    out.append("| " + " | ".join(_md_cell(h) for h in head) + " |")
    out.append("|" + "---|" * width)
    for r in s["rows"]:
        out.append("| " + " | ".join(_md_cell(c) for c in r) + " |")
    return out + ([""] + [s["foot"], ""] if s["foot"] else [""])


def markdown(doc):
    lines = [f"# {doc['title']}", ""]
    for s in doc["summary"] + doc["history"]:
        lines += _md_table(s)
    lines += [doc["made"], "", doc["note"], ""]
    return "\n".join(lines)


# ---- Pages (the PDF) -------------------------------------------------------------------
# The engine lays out the pages itself, in points, so a table continued on the next page repeats
# its heading with "(continued)" (D173). The CSS below draws each block at exactly these heights. No
# page numbers (D195): the plan's page has none either.

PAGE_PT = 720  # US Letter's 11 in, less two 0.5 in margins
WIDTH_PT = 540  # its 8.5 in, less two 0.5 in margins
# the plan's header on page 1 (D195): the brand line, the heading with the date, the heavy rule
HEADER_PT = 56
HEADING_PT = 18
ROW_PT = 15
HEAD_PT = 13  # a column head's line, in its smaller type
GAP_PT = 4
END_PT = 50  # the date made and the wellness note, at the end: three lines and their space
BODY_PT = PAGE_PT
# no cell is ever cut (the owner, 2026-11-15: "Body fat (estimate from your …"): each wraps, and its row takes the
# lines it needs, reckoned from its characters at more than the face's average width, so a page never overflows
CHAR_EM = 0.58
CELL_PT, HEAD_FONT_PT, PAD_PT = 11, 9.5, 6
# Daily beside Fitness, where both are this short (the owner, 2026-11-15), each half's cells 5 pt apart and its
# last column at its edge: at 18 pt and 6 pt, Fitness's "Sit-to-stand", "44 mL/kg/min", "Oct 10" and "55 mL/kg/min"
# were 0.3 pt too wide for a half to hold each on one line (round 52, D459)
PAIR_GAP_PT = 12
PAIR_PAD_PT = 5
PAIR_MOST_ROWS = 6
LABEL_SHARE = {"app": 0.30, "plain": 0.22}
# the owner's shares of a half, kept wherever each column's widest piece fits its share (D459)
PAIR_SHARES = (0.32, 0.25, 0.18, 0.25)
# a comparator keeps its number, as a number keeps its unit: "<" at a line's end and "120/80 mmHg" on the next
COMPARATOR = re.compile(r"(?<!\S)([<>≤≥]) (?=\d)")
# and a date its day, and a sleep's hours its minutes: "Oct" over "10" and "7 h" over "10 min" read as two
MONTH_DAY = re.compile(rf"(?<!\S)({'|'.join(units.MONTHS)}) (?=\d)")
HOURS_MINUTES = re.compile(r"(?<=\d\u00a0h) (?=\d+\u00a0min\b)")
# a line can break inside a piece at a hyphen, a dash or a slash, and a joined one never does (D183, D195)
BREAKS_INSIDE = re.compile(r"\S[-–—/\u00a0\u2060]+\S")
PLAIN_SPACE = re.compile(r"[^\S\u00a0]+")


def held(text):
    """`text` with each number joined to its unit and each range's ends, as the card and the plan's page join them
    (D183, D185), and each comparator to its number, a month to its day and hours to their minutes."""
    joined = units.keep_together(COMPARATOR.sub("\\1" + units.NBSP, str(text)))
    return HOURS_MINUTES.sub(units.NBSP, MONTH_DAY.sub("\\1" + units.NBSP, joined))


def pieces(text):
    """What a line may break between: `text`'s held pieces, at every space but a joining one."""
    return PLAIN_SPACE.split(held(text).strip())


def _lines(text, width, font=CELL_PT):
    """How many lines `text` wraps to in a column `width` wide, by its held pieces."""
    room = max(1, int((width - PAD_PT) // (font * CHAR_EM)))
    lines, used = 1, 0
    for word in pieces(text):
        word = word.replace(units.WORD_JOINER, "")
        while len(word) > room:
            lines, used, word = lines + (1 if used else 0), 0, word[room:]
        if used and used + 1 + len(word) > room:
            lines, used = lines + 1, len(word)
        else:
            used += (1 if used else 0) + len(word)
    return lines


def _columns(s, width):
    """Each column's width: the label's share, the rest split evenly, as table-layout: fixed sets them; a half's,
    fitted to its pieces."""
    if s.get("kind") == "pair":
        return pair_columns(s)
    n = 1 + max((len(r) - 1 for r in s["rows"] if r), default=len(s["head"]))
    n = max(n, 1 + len(s["head"]))
    label = width * LABEL_SHARE["plain" if s["plain"] else "app"]
    return [label] + [(width - label) / max(1, n - 1)] * (n - 1)


def _look(s, i, cell):
    """A cell's look (pdf_type.ADVANCE): the label's, the bold value's and an old date's, or the plain one's."""
    if i == 0:
        return "label"
    style = "" if s["plain"] else (s["cells"][i - 1] if i - 1 < len(s["cells"]) else "")
    return "bold" if style == "value" or isinstance(cell, OldDate) else "regular"


def _widest(text, look, size):
    return max(pdf_type.width(p, look, size) for p in pieces(text))


def _needs(s, measure):
    """Each column of a half: the widest of `measure(text, look, size)` over its cells and its head, and the room
    after it."""
    need = [0.0] * len(PAIR_SHARES)
    for row in s["rows"]:
        for i, cell in enumerate(row):
            need[i] = max(need[i], measure(cell, _look(s, i, cell), CELL_PT))
    for i, h in enumerate(s["head"], 1):
        need[i] = max(need[i], measure(h, "regular", HEAD_FONT_PT))
    return [n + (PAIR_PAD_PT if i < len(need) - 1 else 0) for i, n in enumerate(need)]


def _one_line(text, look, size):
    return pdf_type.width(held(text), look, size)


def _give(widths, floors, short):
    """`widths` less up to `short` points, each column giving in proportion to its room above its floor; and what is
    left of `short` when they hold too little."""
    spare = [max(0.0, w - f) for w, f in zip(widths, floors, strict=True)]
    given = min(short, sum(spare))
    return [w - given * room / sum(spare) if given else w for w, room in zip(widths, spare, strict=True)], short - given


def pair_columns(s):
    """A half's columns (D459): the owner's shares, except where a column's widest piece doesn't fit its share. That
    column gets the room it needs, from the room the other columns' cells leave unused, then from their room past their
    widest piece, each column in proportion to its own. None when a section isn't four columns or its pieces don't
    fit the half, so it takes the full width."""
    if any(len(r) != len(PAIR_SHARES) for r in s["rows"]) or len(s["head"]) != len(PAIR_SHARES) - 1:
        return None
    half = (WIDTH_PT - PAIR_GAP_PT) / 2
    need = _needs(s, _widest)
    if sum(need) > half:
        return None
    widths = [max(half * share, n) for share, n in zip(PAIR_SHARES, need, strict=True)]
    lines = [max(n, line) for n, line in zip(need, _needs(s, _one_line), strict=True)]
    short = sum(widths) - half
    # first the room no cell of the column uses, so no cell takes a line more; then the room past its widest piece
    for floors in (lines, need):
        widths, short = _give(widths, floors, short)
    return widths


def _fitted_lines(text, look, room, size=CELL_PT):
    """How many lines `text` wraps to in `room` points, by the face's own widths: a half holds each piece whole."""
    space = pdf_type.width(" ", look, size)
    lines, used = 1, 0.0
    for piece in pieces(text):
        wide = pdf_type.width(piece, look, size)
        if used and used + space + wide > room:
            lines, used = lines + 1, wide
        else:
            used += (space if used else 0) + wide
    return lines


def _room(cols, i):
    """A half's column `i` less the room after it: its last has none."""
    return cols[i] - (PAIR_PAD_PT if i < len(cols) - 1 else 0)


def _row_pt(s, row, width):
    if row is None or s["inline"]:
        return ROW_PT
    cols = _columns(s, width)
    if s.get("kind") == "pair":
        return ROW_PT * max(_fitted_lines(cell, _look(s, i, cell), _room(cols, i)) for i, cell in enumerate(row))
    return ROW_PT * max(_lines(cell, cols[min(i, len(cols) - 1)]) for i, cell in enumerate(row))


def _head_pt(s, width):
    if not (s["head"] and s["rows"]) or s["inline"]:
        return 0
    cols = _columns(s, width)
    if s.get("kind") == "pair":
        fitted = (_fitted_lines(h, "regular", _room(cols, i + 1), HEAD_FONT_PT) for i, h in enumerate(s["head"]))
        return HEAD_PT * max(fitted)
    return HEAD_PT * max(_lines(h, cols[i + 1], HEAD_FONT_PT) for i, h in enumerate(s["head"]))


def _fixed_pt(s, width=WIDTH_PT):
    """A block's heading, note and column heads: what every piece of it repeats."""
    # with no rows the note stands in for "None yet", drawn as the one row
    note = ROW_PT * _lines(s["note"], width) if s["note"] and s["rows"] else 0
    foot = ROW_PT * _lines(s["foot"], width) if s["foot"] else 0
    return HEADING_PT + note + _head_pt(s, width) + foot + GAP_PT


def _rows_of(s):
    """Rows as the page draws them: an inline section is one line, an empty one says None yet."""
    if not s["rows"]:
        return [None]
    return [s["rows"]] if s["inline"] else s["rows"]


def _height(s, width=WIDTH_PT):
    return _fixed_pt(s, width) + sum(_row_pt(s, r, width) for r in _rows_of(s))


def _piece(s, rows, continued):
    return {**s, "title": s["title"] + (CONTINUED if continued else ""), "rows": rows, "continued": continued}


class _Pages:
    def __init__(self):
        self.pages = [[]]
        self.left = BODY_PT - HEADER_PT

    def new_page(self):
        self.pages.append([])
        self.left = BODY_PT

    def place(self, s):
        """A section where the page has room for its heading and a row; a long one goes on between rows, its column
        heads repeated (the owner, 2026-11-15)."""
        rows, continued = _rows_of(s), False
        while rows:
            room = self.left - _fixed_pt(s)
            taken, used = [], 0
            for r in rows:
                if used + _row_pt(s, r, WIDTH_PT) > room:
                    break
                taken.append(r)
                used += _row_pt(s, r, WIDTH_PT)
            # a short table moves whole: only a long one breaks between rows
            if taken and len(taken) < len(rows) and not continued and len(rows) <= PAIR_MOST_ROWS:
                taken = []
            if not taken:
                if not self.pages[-1]:
                    taken, used = rows[:1], _row_pt(s, rows[0], WIDTH_PT)
                else:
                    self.new_page()
                    continue
            rows = rows[len(taken) :]
            self.pages[-1].append(_piece(s, [] if taken == [None] else taken, continued))
            self.left -= _fixed_pt(s) + used
            continued = True

    def place_pair(self, a, b):
        """Two short sections side by side, never split: a new page when they don't fit together."""
        half = (WIDTH_PT - PAIR_GAP_PT) / 2
        a, b = {**a, "kind": "pair"}, {**b, "kind": "pair"}
        tall = max(_height(a, half), _height(b, half))
        if tall > self.left and self.pages[-1]:
            self.new_page()
        self.pages[-1].append({"pair": [_piece(a, a["rows"], False), _piece(b, b["rows"], False)], "height": tall})
        self.left -= tall


def _pairs(sections):
    """Daily beside Fitness where both are short and every piece of theirs fits its half whole: a cell wraps between
    pieces there, never inside one, so a number never leaves its unit ("45" over "mL/kg/min", round 51) and a night's
    zone never its ")" (D458, D459); every other section alone, in order."""
    out, skip = [], set()
    titles = [s["title"] for s in sections]
    for n, s in enumerate(sections):
        if n in skip:
            continue
        if s["title"] == "Daily" and "Fitness" in titles:
            m = titles.index("Fitness")
            other = sections[m]
            short = 0 < len(s["rows"]) <= PAIR_MOST_ROWS and 0 < len(other["rows"]) <= PAIR_MOST_ROWS
            whole = pair_columns({**s, "kind": "pair"}) and pair_columns({**other, "kind": "pair"})
            if m == n + 1 and short and whole:
                out.append((s, other))
                skip.add(m)
                continue
        out.append(s)
    return out


def paginate(doc):
    """[[piece, …] per page]: one flow, the summary then the history, a page only where the next row has no room, so a
    record that fits is one page (the owner, 2026-11-15); the end last."""
    book = _Pages()
    for s in _pairs(doc["summary"] + doc["history"]):
        if isinstance(s, tuple):
            book.place_pair(*s)
        else:
            book.place(s)
    if book.left < END_PT:
        book.new_page()
    return book.pages


# the plan's type and palette (D185), on D173's fixed heights: only the look moves, never a block's height
CSS = f"""
body {{ font-size: 11pt; }}
div.page {{ position: relative; height: 719pt; overflow: hidden; break-after: page; }}
div.page.last {{ break-after: auto; }}
div.head {{ height: {HEADER_PT}pt; }}
p.brand {{ font-size: 8pt; line-height: 12pt; height: 12pt; font-weight: 600; letter-spacing: 0.08em;
  text-transform: uppercase; color: {pdf_type.ACCENT}; }}
svg.mark {{ vertical-align: -1.5pt; margin-right: 4.5pt; }}
div.top {{ display: flex; align-items: baseline; height: 32pt; margin-top: 6pt; position: relative; }}
div.top::after {{ {pdf_type.rule("bottom", 1.25, pdf_type.INK)} }}
h1 {{ flex: 1; font-size: 20pt; font-weight: 600; line-height: 32pt; letter-spacing: -0.02em; margin: 0; }}
p.date {{ font-size: 11pt; color: {pdf_type.MUTED}; white-space: nowrap; }}
h2 {{ font-size: 8.5pt; font-weight: 600; letter-spacing: 0.1em; text-transform: uppercase;
  font-feature-settings: "case"; height: {HEADING_PT}pt; line-height: 28pt; margin: 0; overflow: hidden; }}
p {{ margin: 0; }}
p.note, p.line {{ line-height: 15pt; }}
p.note {{ color: {pdf_type.SOFT}; font-size: 10.5pt; }}
p.print {{ border: 1px solid {pdf_type.FAINT}; padding: 6pt; margin-bottom: 6pt; }}
@media print {{ p.print {{ display: none; }} }}
table {{ border-collapse: collapse; width: 100%; table-layout: fixed; }}
th, td {{ line-height: 15pt; padding: 0 6pt 0 0; white-space: normal; overflow-wrap: break-word;
  text-align: left; vertical-align: top; font-variant-numeric: tabular-nums; }}
th {{ font-weight: 400; color: {pdf_type.MUTED}; font-size: 9.5pt; line-height: 13pt; }}
tr.row {{ box-shadow: inset 0 0.5pt 0 {pdf_type.FAINT}; }}
.label {{ width: 30%; font-variant-numeric: normal; }}
table.plain .label {{ width: 22%; }}
div.pair {{ display: flex; gap: {PAIR_GAP_PT}pt; align-items: flex-start; }}
div.pair > div {{ flex: 1; min-width: 0; }}
div.pair th, div.pair td {{ box-sizing: border-box; padding-right: {PAIR_PAD_PT}pt; }}
div.pair th:last-child, div.pair td:last-child {{ padding-right: 0; }}
span.whole {{ white-space: nowrap; }}
td.value {{ font-weight: 600; }}
td.dim {{ color: {pdf_type.SOFT}; }}
.old {{ color: {pdf_type.ACCENT}; font-weight: 600; }}
div.gap {{ height: 4pt; }}
div.end {{ margin-top: 8pt; color: {pdf_type.SOFT}; font-size: 9.5pt; line-height: 14pt; }}
"""


def _old_class(cell):
    return ' class="old"' if isinstance(cell, OldDate) else ""


def _th(head, sized, room):
    """A column's head; side by side, with its width as the page reckoned it."""
    width = f' style="width: {sized:.2f}pt"' if sized else ""
    return f"<th{_old_class(head)}{width}>{_html_text(head, 'regular', room, HEAD_FONT_PT)}</th>"


def _html_text(text, look, room, size=CELL_PT):
    """`text` escaped, each held piece that fits `room` points in a span no line breaks inside (D459)."""
    out = []
    for piece in pieces(text):
        plain = html.escape(piece.replace(units.NBSP, " ").replace(units.WORD_JOINER, ""))
        whole = BREAKS_INSIDE.search(piece) and pdf_type.width(piece, look, size) <= room
        out.append(f'<span class="whole">{plain}</span>' if whole else plain)
    return " ".join(out)


def _html_cell(cell, style, look, room):
    style = f"{style} old".strip() if isinstance(cell, OldDate) else style
    return f'<td class="{style}">{_html_text(cell, look, room)}</td>'


def _rooms(s, width):
    """Each column's room for its text, the label's first: a half's as fitted, a full table's less its padding."""
    cols = _columns(s, width)
    if s.get("kind") == "pair":
        return [_room(cols, i) for i in range(len(cols))]
    return [w - PAD_PT for w in cols]


def _html_piece(s):
    e = html.escape
    out = [f"<h2>{e(s['title'])}</h2>"]
    if s["note"]:
        out.append(f'<p class="note">{e(s["note"])}</p>')
    if not s["rows"]:
        empty = [] if s["note"] else [f'<p class="note">{NONE_YET}</p>']
        return out + empty + ['<div class="gap"></div>']
    if s["inline"]:
        line = " · ".join(f"{r[0]} {r[1]}" for r in s["rows"][0])
        return out + [f'<p class="line">{e(line)}</p>', '<div class="gap"></div>']
    out.append(f'<table class="{"plain" if s["plain"] else "app"}">')
    width = (WIDTH_PT - PAIR_GAP_PT) / 2 if s.get("kind") == "pair" else WIDTH_PT
    rooms = _rooms(s, width)
    if s["head"]:
        # the first row sets the columns (table-layout: fixed), so it carries the label's width;
        # side by side, each column's width as the page reckoned it
        sized = _columns(s, width) if s.get("kind") == "pair" else None
        heads = [_th(h, sized and sized[i + 1], rooms[min(i + 1, len(rooms) - 1)]) for i, h in enumerate(s["head"])]
        label = f' style="width: {sized[0]:.2f}pt"' if sized else ""
        out.append(f'<tr><th class="label"{label}></th>{"".join(heads)}</tr>')
    for r in s["rows"]:
        cells = [f'<td class="label">{_html_text(r[0], "label", rooms[0])}</td>']
        # the bold value, its dim context, the comparison: the app's three columns (D165)
        classes = [""] * len(r) if s["plain"] else s["cells"]
        cells += [
            _html_cell(c, classes[i] if i < len(classes) else "", _look(s, i + 1, c), rooms[min(i + 1, len(rooms) - 1)])
            for i, c in enumerate(r[1:])
        ]
        # the height the page reckoned for it, so the page holds what it planned
        out.append(f'<tr class="row" style="height: {_row_pt(s, r, width):g}pt">' + "".join(cells) + "</tr>")
    out.append("</table>")
    if s["foot"]:
        out.append(f'<p class="note">{e(s["foot"])}</p>')
    return out + ['<div class="gap"></div>']


# the brand line's mark, a little over its capitals, as on the plan's page (D195)
MARK_PX = 12


def _header(doc):
    """The plan's header (D195): the app's glyph and its name in the accent, then the heading with the date on
    its baseline over a heavy rule, so the two PDFs read as one family."""
    e = html.escape
    brand = f'<p class="brand">{pdf_type.mark(pdf_type.ACCENT, MARK_PX)}Vitruvian</p>'
    top = f'<div class="top"><h1>{e(HEADING)}</h1><p class="date">{e(doc["date"])}</p></div>'
    return ['<div class="head">', brand, top, "</div>"]


# each sheet around the same 540 x 720 pt box the fixed heights above are drawn in, so no row moves between them: a
# metric person's printer holds A4, never US Letter (round 35, F-6)
SHEETS = {
    "Letter": "@page { size: Letter; margin: 36pt; }",
    "A4": "@page { size: A4; margin: 60.95pt 27.64pt; }",
}


def page(doc, print_line=False):
    """A light, print-friendly document on the person's own paper (the locale's, export.paper), laid out page
    by page; with `print_line`, the fallback's first line."""
    e = html.escape
    pages = paginate(doc)
    sheet = SHEETS.get(doc.get("paper"), SHEETS["Letter"])
    out = ['<!doctype html><html lang="en"><head><meta charset="utf-8">', f"<title>{e(doc['title'])}</title>"]
    out += [f"<style>{pdf_type.base_css()}{sheet}{CSS}</style></head><body>"]
    if print_line:
        out.append('<p class="print">Print › Save as PDF</p>')
    for n, pieces in enumerate(pages, 1):
        out.append(f'<div class="page{" last" if n == len(pages) else ""}">')
        if n == 1:
            out += _header(doc)
        for s in pieces:
            if "pair" in s:
                out.append('<div class="pair">')
                for half in s["pair"]:
                    out += ["<div>", *_html_piece(half), "</div>"]
                out.append("</div>")
            else:
                out += _html_piece(s)
        if n == len(pages):
            out.append(f'<div class="end"><p>{e(doc["made"])}</p><p>{e(doc["note"])}</p></div>')
        out.append("</div>")
    out.append("</body></html>")
    return "\n".join(out) + "\n"
