"""The plan to take to the gym (D182): the accepted plan the Plan tab paints, as one narrow page. Built
by the engine from what the tab shows, never by the agent, and with no link or button: the export's
own record (D171) stays without a plan."""

import html
import math
import re

from . import pdf_type, plan, units
from .plan_rows import day_parts, dose_parts, progression_rows

TITLE = "Vitruvian plan"
# the page's own title, under the brand line (D195); the file and the window keep TITLE
HEADING = "Training plan"
NO_PLAN = "No plan has passed Vitruvian's check yet."


def doctor_lines(painted):
    """Every doctor line the tab paints, word for word: the stop, the notes, and a stop plan's one
    line, which the tab paints as its summary."""
    lines = [painted["stop"]] if painted["stop"] else []
    lines += painted["health_notes"]
    return lines + ([plan.DOCTOR] if painted["summary"] == plan.DOCTOR else [])


def _with_minutes(sessions, minutes):
    """Each day with the tab's figure for it, "about 47 min" (D188); "" where the tab shows none."""
    return [{**s, "time": f"about {m} min" if m is not None else ""} for s, m in zip(sessions, minutes, strict=True)]


def document(painted, minutes, today, sysname):
    """The page's content from the Plan tab's own fields and `minutes`, each day's figure from
    views_plan.day_minutes; `checked` is "" where the tab claims nothing (a stop, a changed setup, D177),
    and the page claims nothing there either. Vitruvian's own lines open the page under its heading, apart from
    everything the agent wrote, which follows under its own label (round 40, H2). The date shows once, beside the
    heading (D188, D195)."""
    day = units.date_text(today, sysname)
    return {
        "title": f"{TITLE} · {day}",
        "date": day,
        "focus": " · ".join(painted["focus"]),
        "sessions": _with_minutes(painted["sessions"], minutes),
        "progression": painted["progression"],
        "habits": painted["habits"],
        "food": painted["food"],
        "protein_note": painted["protein_note"],
        "doctor": doctor_lines(painted),
        # the tab's own line, whole: a bare "Checked by Vitruvian" claimed more than it held (round 38, G-9)
        "checked": painted["checked"],
        # what the check didn't hold the plan to, as the tab says it (round 32)
        # and under a changed setup, what it wasn't checked against (round 33, G-10)
        "not_checked": painted["not_checked"],
        # every limit, cap and hold, for the person to read the plan against (D375)
        "read_yourself": painted.get("read_yourself", ""),
    }


# the brand line's mark: as tall as an icon beside a word, a little over its capitals (D195)
MARK_PX = 11
# Half a Letter sheet wide: filling a phone's width the type reads at its usual size, and it prints at full
# size down the middle of a sheet, with no scaling. One page as tall as the plan, from the first pass's measure
# (D199); a page with no measure is 660 pt, about a phone screen, and the browser breaks the pages. Text wraps,
# never cuts. No footer and no page numbers (D195): the margins are the page's own
WIDTH_PT, HEIGHT_PT = 306, 660
TOP_PT, SIDE_PT, BOTTOM_PT = 24, 22.5, 25.5
# PDF viewers show a page up to 14,400 pt tall: a plan taller than this prints on pages this tall, and the
# browser breaks them between blocks (D199)
TALLEST_PT = 14000


# the thin rule that closes each exercise's row, half a point in the faint gray (D195)
THIN = pdf_type.rule("bottom", 0.5, pdf_type.FAINT)
# a day's band opens on the accent's edge, 2.5 pt on the tint's left (D195): a background's
# two stops, both solid, so no edge between them darkens. A scaled box would do it too, but at a page's top it
# bled a sliver of the accent onto the last row of the page before
EDGE = f"linear-gradient(to right, {pdf_type.ACCENT} 2.5pt, {pdf_type.TINT} 2.5pt)"
# Vitruvian's own lines: on the accent's edge with no tint, so they never read as a day's band (round 40, H2); a
# background's two stops, as the band's edge, and no border (D195)
OWN_EDGE = f"background: linear-gradient(to right, {pdf_type.ACCENT} 3px, transparent 3px);"
# the heavy rule under the heading and the one that opens the closing block, 1.25 pt in the ink (D195)
HEAVY = pdf_type.rule("bottom", 1.25, pdf_type.INK)
OPENING = pdf_type.rule("top", 1.25, pdf_type.INK)
# the thin rule between the closing block's sections, as between two rows
BETWEEN = pdf_type.rule("top", 0.5, pdf_type.FAINT)
# a small label in capitals, spaced no wider than 0.08 em: wider, a PDF's text reads letter by letter, and a
# search for "DAY 1" misses it
LABEL = "font-size: 9px; line-height: 11px; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase;"
# Every size, line and space is whole CSS pixels (D188), so each line sits on a whole pixel and the same space
# reads the same everywhere
PAGE = f"""
body {{ font-size: 11px; line-height: 16px; overflow-wrap: break-word; }}
@media screen {{ body {{ max-width: {WIDTH_PT - 2 * SIDE_PT}pt; margin: {TOP_PT}pt auto; }} }}
p.brand {{ font-size: 10px; line-height: 12px; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase;
  color: {pdf_type.ACCENT}; }}
svg.mark {{ vertical-align: -2px; margin-right: 6px; }}
div.top {{ display: flex; align-items: baseline; gap: 12px; margin-top: 11px; padding-bottom: 12px;
  position: relative; }}
div.top::after {{ {HEAVY} }}
h1 {{ flex: 1; font-size: 25px; line-height: 30px; font-weight: 600; letter-spacing: -0.02em; margin: 0; }}
p.date {{ font-size: 11px; line-height: 14px; color: {pdf_type.MUTED}; white-space: nowrap; }}
div.focus {{ display: flex; align-items: baseline; gap: 11px; padding-top: 11px; }}
div.focus h2 {{ {LABEL} color: {pdf_type.MUTED}; flex: none; width: 45px; margin: 0; }}
div.focus p {{ font-size: 12px; line-height: 14px; }}
h2 {{ font-weight: 600; margin: 0; break-after: avoid; }}
p {{ margin: 0; break-inside: avoid; }}
p {{ text-wrap: pretty; }}
span.range, span.word {{ white-space: nowrap; }}
.block {{ break-inside: avoid; display: flow-root; }}
section.block {{ margin-top: 20px; }}
section.block.closing {{ margin-top: 24px; padding-top: 12px; position: relative; }}
section.block.closing::before {{ {OPENING} }}
section.closing h2 {{ {LABEL} color: {pdf_type.ACCENT}; margin: 0 0 7px; break-after: avoid; }}
section.closing p {{ font-size: 11px; line-height: 16px; }}
div.part {{ padding-bottom: 11px; }}
div.part + div.part {{ padding-top: 12px; position: relative; }}
div.part + div.part::before {{ {BETWEEN} }}
div.part > p + p {{ margin-top: 5px; }}
div.kinds {{ display: grid; grid-template-columns: 77px 1fr; column-gap: 11px; row-gap: 5px; }}
div.kinds p.kind {{ font-weight: 600; }}
div.kinds p.whole {{ grid-column: 1 / 3; }}
div.band {{ display: flex; align-items: baseline; gap: 9px; padding: 9px 12px 9px 14px; background: {EDGE};
  break-after: avoid; }}
div.band span.day {{ {LABEL} color: {pdf_type.ACCENT}; white-space: nowrap; flex: none; min-width: 36px; }}
div.band h2 {{ flex: 1; font-size: 16px; line-height: 19px; letter-spacing: -0.01em; text-transform: none;
  color: {pdf_type.INK}; margin: 0; }}
div.band span.time {{ font-size: 10px; line-height: 12px; color: {pdf_type.SOFT}; white-space: nowrap; }}
div.exercise {{ display: grid; grid-template-columns: 18px 1fr auto; column-gap: 6px; align-items: baseline;
  padding: 8px 0; position: relative; break-inside: avoid; }}
div.exercise::after {{ {THIN} }}
div.exercise span.n {{ font-size: 11px; font-weight: 600; color: {pdf_type.ACCENT};
  font-variant-numeric: tabular-nums; }}
p.name {{ font-size: 13px; line-height: 16px; font-weight: 600; }}
p.dose {{ font-size: 13px; line-height: 16px; font-weight: 600; text-align: right; max-width: 160px;
  font-variant-numeric: tabular-nums; }}
p.dose span.unit {{ font-weight: 400; }}
p.sub, p.note {{ grid-column: 2 / 4; }}
p.sub {{ color: {pdf_type.SOFT}; font-size: 11px; line-height: 13px; margin-top: 2px; }}
p.sub span {{ display: inline-block; }}
p.note {{ color: {pdf_type.SOFT}; font-size: 10px; line-height: 12px; margin-top: 1px; }}
section.block.vitruvian {{ margin-top: 16px; padding: 2px 0 2px 12px; {OWN_EDGE} }}
section.vitruvian h2, p.agent {{ {LABEL} margin: 0 0 7px; }}
section.vitruvian h2 {{ color: {pdf_type.ACCENT}; }}
section.vitruvian p {{ font-size: 11px; line-height: 16px; color: {pdf_type.ACCENT}; }}
section.vitruvian p + p {{ margin-top: 5px; }}
section.vitruvian p.checked {{ color: {pdf_type.MUTED}; font-size: 10px; line-height: 12px; }}
p.agent {{ color: {pdf_type.MUTED}; }}
p.print {{ border: 1px solid {pdf_type.FAINT}; padding: 8px; margin-bottom: 8px; }}
@media print {{ p.print {{ display: none; }} }}
"""


# a span holds a range here: a word joiner stays in a PDF's text layer, where a search for "6–8" misses it
JOINED_RANGE = re.compile(rf"\d[\d,.]*\u2013{units.WORD_JOINER}\d[\d,.]*(?<!\.)(?<!,)")
# a word made of words, "pull-aparts" or "5-minute": a line never breaks at its own hyphen (D195). A span too,
# so the PDF's text keeps the hyphen a search finds
HYPHENATED = re.compile(r"\w+(?:-\w+)+")


def e(text):
    """A line for the page: escaped, with each joined range and each hyphenated word in its span."""

    def held(found):
        return f'<span class="range">{found.group().replace(units.WORD_JOINER, "")}</span>'

    words = HYPHENATED.sub(lambda found: f'<span class="word">{found.group()}</span>', html.escape(text))
    return JOINED_RANGE.sub(held, words)


def _part(title, *lines):
    return ['<div class="part">', f"<h2>{e(title)}</h2>", *lines, "</div>"]


# the dot stays on the line of what it follows, so a separator never starts a line
SEPARATOR = f"{units.NBSP}· "


# a word in a dose: "reps", "min", "s"
UNIT = re.compile(r"([^\W\d_]+)")


def _work(work):
    """The work's figures in the semibold and its units in the regular weight, so the numbers stand out at a
    glance (D195, after the critique). A plan's own words for it (format 3) stay as they are."""
    if not work[:1].isdigit():
        return e(work)
    return "".join(f'<span class="unit">{e(p)}</span>' if UNIT.fullmatch(p) else e(p) for p in UNIT.split(work))


def _dose(prescription):
    """The work, sets × reps or the minutes, strongest and on the right of the name's line: what you read at
    the rack (D185, D195). What follows it, the load, rest and reserve, goes under the name, each part whole
    where it fits, so a line never breaks inside "3 reps in reserve". The tab splits it the same way."""
    work, rest = dose_parts(prescription)
    out = [f'<p class="dose">{_work(work)}</p>']
    if rest:
        out.append(f'<p class="sub">{SEPARATOR.join(f"<span>{e(part)}</span>" for part in rest)}</p>')
    return out


def _exercise(number, ex):
    """A numbered row (D195): the exercise's number in its day, its name, its dose; under them the rest of
    the dose and the agent's own note."""
    out = ['<div class="exercise">', f'<span class="n">{number}</span>', f'<p class="name">{e(ex["name"])}</p>']
    if ex["prescription"]:
        out += _dose(ex["prescription"])
    # only what the agent wrote: its cue, its note and the outdoor item's alternative, in the tab's order (round 76).
    # The equipment stays on the tab, where it says nothing new under "Dumbbell curl" either, but it has its link
    # there (D188)
    out += [f'<p class="note">{e(t)}</p>' for t in (ex.get("cue", ""), ex["workaround"], ex["bad_weather"]) if t]
    return out + ["</div>"]


def _band(n, session):
    """The band that opens day n: "DAY 1", its title, and the tab's minutes on the right (D195)."""
    label, title = day_parts(n, session["name"])
    time = f'<span class="time">{e(session["time"])}</span>' if session["time"] else ""
    return f'<div class="band"><span class="day">{e(label)}</span><h2>{e(title)}</h2>{time}</div>'


def _day(n, session):
    """Day n under its band, each exercise numbered in its day (D195)."""
    out = [_band(n, session)]
    for number, ex in enumerate(session["exercises"], 1):
        out += _exercise(number, ex)
    return out


def _progression(lines):
    """One row per kind (D190): the kind in a bold column, its line beside it (D195), as the tab lays them
    out. A line led by no kind, a format-7 plan's one line, takes the row's whole width."""
    rows = []
    for row in progression_rows(lines):
        if row["kind"]:
            rows += [f'<p class="kind">{e(row["kind"])}</p>', f"<p>{e(row['text'])}</p>"]
        else:
            rows.append(f'<p class="whole">{e(row["text"])}</p>')
    return ['<div class="kinds">', *rows, "</div>"]


def _closing(doc):
    """Progression, Habits and Food: one block, on one page (D188), each a section under its label (D195)."""
    out = _part("Progression", *_progression(doc["progression"])) if doc["progression"] else []
    if doc["habits"]:
        out += _part("Habits", *[f"<p>{e(h)}</p>" for h in doc["habits"]])
    if doc["food"]:
        out += _part("Food", f"<p>{e(doc['food'])}</p>")
    return out


def _header(doc):
    """The brand line, the app's glyph and its name as the window's header shows them (D188); the heading with
    the date on its baseline; the focus beside its label under a heavy rule (D195)."""
    brand = f'<p class="brand">{pdf_type.mark(pdf_type.ACCENT, MARK_PX)}Vitruvian</p>'
    top = f'<div class="top"><h1>{e(HEADING)}</h1><p class="date">{e(doc["date"])}</p></div>'
    focus = [f'<div class="focus"><h2>Focus</h2><p>{e(doc["focus"])}</p></div>'] if doc["focus"] else []
    return [brand, top, *focus]


OWN_TITLE = "From Vitruvian"
AGENT_TITLE = "Written by your agent"


def own_lines(doc):
    """Vitruvian's lines, in the tab's order: the doctor lines, what it checked, what it didn't, every limit and hold
    to read the plan against (D375) and the kidney line (D163); each from the record and the check, never the plan
    file (round 40, H2, H3)."""
    lines = [("", line) for line in doc["doctor"]]
    lines += [("checked", doc["checked"])] if doc["checked"] else []
    lines += [("", doc[key]) for key in ("not_checked", "read_yourself", "protein_note") if doc.get(key)]
    return lines


def _own(doc):
    """Vitruvian's own block, under its heading and over the plan: nothing the agent wrote is ever in it."""
    lines = own_lines(doc)
    if not lines:
        return []
    shown = [f'<p class="{kind}">{e(text)}</p>' if kind else f"<p>{e(text)}</p>" for kind, text in lines]
    return [f"<h2>{e(OWN_TITLE)}</h2>", *shown]


def _blocks(doc):
    """The page's blocks, as (kind, content): the title with the focus, Vitruvian's own lines, then what the agent
    wrote under its label (each day, the closing block). The label opens the first day, so it never stands alone."""
    blocks = [("header", _header(doc))]
    own = _own(doc)
    blocks += [("vitruvian", own)] if own else []
    days = [("day", _day(n, s)) for n, s in enumerate(doc["sessions"], 1)]
    closing = _closing(doc)
    agent = days + ([("closing", closing)] if closing else [])
    if agent:
        kind, content = agent[0]
        agent[0] = (kind, [f'<p class="agent">{e(AGENT_TITLE)}</p>', *content])
    return blocks + agent


def page_height(content):
    """The page's height in points: the first pass's `content`, in CSS pixels, with the margins, and at most
    TALLEST_PT (D199); HEIGHT_PT with no measure."""
    if content is None:
        return HEIGHT_PT
    return min(TOP_PT + math.ceil(content) * pdf_type.PX + BOTTOM_PT, TALLEST_PT)


def page(doc, print_line=False, content=None):
    """One column, for the headless print; with `print_line`, the fallback's first line. `content`, the first
    pass's height (pdf_pages.read), makes the page that tall."""
    doc = units.keep_together(doc)
    margins = f"margin: {TOP_PT}pt {SIDE_PT}pt {BOTTOM_PT}pt;"
    size = f"@page {{ size: {WIDTH_PT}pt {page_height(content):g}pt; {margins} }}"
    out = ['<!doctype html><html lang="en"><head><meta charset="utf-8">', f"<title>{e(doc['title'])}</title>"]
    out += [f"<style>{pdf_type.base_css()}\n{size}{PAGE}</style></head><body>"]
    if print_line:
        out.append('<p class="print">Print › Save as PDF</p>')
    for kind, lines in _blocks(doc):
        if kind == "header":
            out += ['<header class="block">', *lines, "</header>"]
        else:
            out += [f'<section class="block {kind}">', *lines, "</section>"]
    out.append("</body></html>")
    return "\n".join(out) + "\n"
