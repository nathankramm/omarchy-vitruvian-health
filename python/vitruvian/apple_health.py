"""Apple Health export.zip → index entries, streamed, idempotent by key (§6.12)."""

import datetime as dt
import posixpath
import re
import zipfile
from xml.parsers import expat

from . import device_words, imports, unzip

NAME = "Apple Health"
EXPORT = "an Apple Health export (export.zip)"
VERB = "import-apple-health"
SOURCE = "apple_health"
MEMBER = "apple_health_export/export.xml"
FOLDER = "apple_health_export"
# an iPhone in another language may name its export otherwise: it is the XML here that opens <HealthData (review #24),
# found in its first bytes (Apple's own DTD comes first, about 10 KB)
HEAD = 256 * 1024
OPENS = b"<HealthData"
# an export holds export.xml and export_cda.xml; the shallowest of this many *.xml are the only ones opened
PROBED = 8
# an export's own files beside export.xml when it sits at the zip's root: everything else there is a document beside it
OWN_AT_ROOT = re.compile(r"^(?:export(?:_cda)?\.xml|electrocardiograms/|workout-routes/|clinical-records/)", re.I)
HK = "HKQuantityTypeIdentifier"
# only an Apple Watch's HRV is SDNN for sure: by its name, or by the device Apple records with it, which a renamed
# watch keeps; any other app's waits in Review (round 29, review #26)
WATCH = re.compile(r"\bapple watch\b|\bmodel:\s*watch\b", re.IGNORECASE)
SLEEP_TYPE = "HKCategoryTypeIdentifierSleepAnalysis"
IN_BED = "HKCategoryValueSleepAnalysisInBed"
AWAKE = "HKCategoryValueSleepAnalysisAwake"
ASLEEP = {
    "HKCategoryValueSleepAnalysisAsleepCore",
    "HKCategoryValueSleepAnalysisAsleepDeep",
    "HKCategoryValueSleepAnalysisAsleepREM",
    "HKCategoryValueSleepAnalysisAsleepUnspecified",
    "HKCategoryValueSleepAnalysisAsleep",
}
# no body fat or lean mass: bioimpedance scales are too hydration-sensitive for the gap (D141)
EVERY = {
    HK + "BodyMass": "weight",
    HK + "WaistCircumference": "waist",
    HK + "BloodPressureSystolic": "bp_systolic",
    HK + "BloodPressureDiastolic": "bp_diastolic",
    HK + "VO2Max": "vo2max",
}
APPLE_UNITS = {
    "kg": "kg",
    "lb": "lb",
    "g": None,
    "cm": "cm",
    "m": "m",
    "in": "in",
    "ft": "ft",
    "%": "%",
    "count/min": "bpm",
    "ms": "ms",
    "mmHg": "mmHg",
    "mL/min·kg": "mL/kg/min",
    "ml/(kg*min)": "mL/kg/min",
    "count": "count",
}
# a second startDate in the same tag: never past its end, so the next record keeps its own
DUP_START = re.compile(r'(\sstartDate="[^"]*")([^<>]*?)\sstartDate="[^"]*"')
# a line is read at most this long, so one with no newline never fills memory (round 26, review D6)
PIECE = 1024 * 1024
# how often the share read is written: every 2,000 lines, or 8 MB of a file with long lines
CHUNK_LINES = 2000
PROGRESS_BYTES = 8 * 1024 * 1024
# a real export.xml holds a record every few hundred bytes; past 16 MB, a file averaging over 64 KB a tag is padding,
# which kept an import running for as long as its author chose (round 38, D2-8: 3 GB of spaces in an 8.5 MB zip)
PADDED_FROM = 16 * 1024 * 1024
MOST_BYTES_A_TAG = 64 * 1024


def stamp(text):
    """'2026-05-01 09:14:23 -0700' → aware datetime."""
    return dt.datetime.strptime(text, "%Y-%m-%d %H:%M:%S %z")


# a character XML forbids, or a bare "&", in a value an app wrote: expat stopped the whole import at it (round 38, D1-5)
FORBIDDEN = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")
BARE_AMP = re.compile(r"&(?!(?:amp|lt|gt|quot|apos|#[0-9]+|#x[0-9a-fA-F]+);)")


def _repaired(data):
    text = FORBIDDEN.sub(" ", data.decode("utf-8", errors="replace"))
    text = BARE_AMP.sub("&amp;", text) if "&" in text else text
    return DUP_START.sub(r"\1\2", text) if text.count("startDate=") >= 2 else text


def fixed_lines(raw):
    """(text, bytes read) a line at a time, each line at most PIECE bytes (CPython 3.12's readline reads a few hundred
    more); a tag with two startDate attributes loses the second (iOS 16). The repair stays inside one tag, and a tag cut
    at a piece's end waits for its rest, so a file with no line breaks loses nothing (round 35, D1-9: every second
    record went)."""
    carry = b""
    for line in iter(lambda: raw.readline(PIECE), b""):
        data, carry = carry + line, b""
        cut = data.rfind(b"<")
        if not data.endswith(b"\n") and cut >= 0 and b">" not in data[cut:] and len(data) - cut <= PIECE:
            data, carry = data[:cut], data[cut:]
        yield _repaired(data), len(line)
    if carry:
        yield _repaired(carry), 0


def export_member(z):
    """apple_health_export/export.xml, or whatever the export is called and wherever it sits: on an iPhone in another
    language, at the zip's root, or under a folder of its own (round 28, review #16: those went to the agent whole,
    clinical records included). The first *.xml that opens <HealthData, its usual place first; None when none does."""
    names = z.namelist()
    if MEMBER in names:
        return MEMBER
    xmls = [n for n in dict.fromkeys(names) if n.lower().endswith(".xml") and not n.endswith("/")]
    # a few, read once each: a table naming one file 200,000 times held the drop question 36 s (round 40, D1-7)
    for name in sorted(xmls, key=lambda n: (posixpath.dirname(n) != FOLDER, n.count("/"), n))[:PROBED]:
        if _opens_health_data(z, name):
            return name
    return None


def _opens_health_data(z, name):
    """True when the file's first bytes open <HealthData. A file zipfile refuses is not the export, and the next name is
    still read: an encrypted one is refused on every Python, and one name listed twice at one place ("Overlapped
    entries") on CPython 3.12.3, Ubuntu 24.04's, where a later Python only warns (D448)."""
    try:
        with z.open(name) as f:
            return OPENS in f.read(HEAD)
    except unzip.ZIP_ERRORS:
        return False


def is_export(path):
    try:
        with zipfile.ZipFile(path) as z:
            return export_member(z) is not None
    except unzip.ZIP_ERRORS:
        return False


def beside(path):
    """What a zip holds outside the export's own folder: a folder of documents zipped with the export was imported and
    the documents never named (round 38, D1-6; README: "the documents beside it are named as not added"). At the zip's
    root, what is not the export's own (round 40, D1-3: a lab report zipped beside a root export.xml went unnamed)."""
    try:
        with zipfile.ZipFile(path) as z:
            member, names = export_member(z), z.namelist()
    except unzip.ZIP_ERRORS:
        return []
    if member is None:
        return []
    folder = posixpath.dirname(member)
    files = [n for n in names if not n.endswith("/") and n != member]
    if folder:
        files = [n for n in files if not n.startswith(folder + "/")]
    else:
        files = [n for n in files if not OWN_AT_ROOT.match(n)]
    return [posixpath.basename(n) for n in files if not unzip.SKIPPED.search(n)][: unzip.MAX_FILES]


class Collector(imports.Collector):
    """Reads one <Record> at a time while the XML streams by."""

    def __init__(self):
        super().__init__()
        # the sources whose HRV no Apple Watch wrote (round 29)
        self.not_watch = set()

    def record(self, a, stats):
        kind = a.get("type", "")
        try:
            start = stamp(a["startDate"])
        except (KeyError, ValueError):
            stats.skip("no start date")
            return
        if kind == SLEEP_TYPE:
            self._sleep(a, start, stats)
            return
        if self.on_export_day(start.date()):
            stats.skip("export day")
            return
        try:
            value = float(a.get("value", ""))
        except ValueError:
            stats.skip("not a number")
            return
        unit = a.get("unit", "")
        source = imports.source_name(a.get("sourceName"))
        self.kind_of(source, device_words.of_apple(source, a.get("device")))
        if kind in EVERY:
            self.add_every(EVERY[kind], start, value, unit, source)
        elif kind == HK + "Height":
            self.add_height(start, value, unit, source)
        elif kind == HK + "RestingHeartRate":
            self.add_resting(start.date(), source, value, unit)
        elif kind == HK + "HeartRateVariabilitySDNN":
            # Apple Health keeps HRV as SDNN whatever wrote it (round 25); WHOOP's RMSSD comes from its own export
            if not is_watch(source, a.get("device", "")):
                self.not_watch.add(source)
            self.add_hrv("hrv_sdnn", start.date(), source, value, unit)
        elif kind == HK + "StepCount":
            self.add_steps(start.date(), source, value)

    def _sleep(self, a, start, stats):
        """A stage, awake or in-bed record joins its night; the night is dated later (D143)."""
        value = a.get("value")
        kind = "asleep" if value in ASLEEP else {IN_BED: "in_bed", AWAKE: "awake"}.get(value)
        if kind is None:
            return
        try:
            end = stamp(a["endDate"])
        except (KeyError, ValueError):
            stats.skip("no end date")
            return
        source = imports.source_name(a.get("sourceName"))
        self.kind_of(source, device_words.of_apple(source, a.get("device")))
        self.add_sleep_record(source, start, end, kind)


def parse(path, on_progress=None, store=None):
    """Streams the export's XML through expat, which keeps no text and no tree: memory stays flat whatever the file
    holds (round 26, review D6); returns (Collector, Stats). It unpacks nothing, so `store` goes unused."""
    col, stats = Collector(), imports.Stats()
    read_to = {"fed": 0, "seen": 0, "tags": 0}
    parser = _parser(col, stats, read_to)
    with zipfile.ZipFile(path) as z:
        member = export_member(z) or MEMBER
        size = z.getinfo(member).file_size or 1
        with z.open(member) as raw:
            done, next_share = 0, PROGRESS_BYTES
            for n, (text, read) in enumerate(fixed_lines(raw), 1):
                done += read
                read_to["fed"] = done
                parser.Parse(text, False)
                # expat holds a tag until it ends: one longer than a piece is no export's (round 33, D2-1: a 256 MB
                # attribute took 1.5 GB to read)
                if read_to["fed"] - read_to["seen"] > 2 * PIECE:
                    raise expat.ExpatError("a tag longer than two megabytes")
                if done > PADDED_FROM and done > read_to["tags"] * MOST_BYTES_A_TAG:
                    raise expat.ExpatError("padding, not records")
                if on_progress and (n % CHUNK_LINES == 0 or done >= next_share):
                    on_progress(min(done / size, 0.99))
                    next_share = done + PROGRESS_BYTES
    parser.Parse("", True)
    return col, stats


def _parser(col, stats, read_to):
    """Every direct child of HealthData as it opens: ExportDate and each Record carry all they say on their tag.
    `read_to["seen"]` is how far the file was fed when expat last finished something, a tag or the text between."""
    parser = expat.ParserCreate()
    depth = [0]

    def finished():
        read_to["seen"] = read_to["fed"]
        opened = read_to.pop("opened", None)
        # a tag ends where expat's next event begins (a tag that closes itself, at its own end), so how long it was is
        # exact: how far the file was fed says it only to a piece, and a piece's size is the Python's own (D448)
        if opened is not None and parser.CurrentByteIndex - opened > 2 * PIECE:
            raise expat.ExpatError("a tag longer than two megabytes")

    def start(name, attrs):
        finished()
        read_to["opened"] = parser.CurrentByteIndex
        read_to["tags"] += 1
        depth[0] += 1
        if depth[0] == 2:
            _child(name, attrs, col, stats)

    def end(_name):
        finished()
        depth[0] -= 1

    def text(_data):
        finished()

    def entity(*_declared):
        # Apple's own DTD declares elements and attributes only: an entity is a crafted file's way to grow a short
        # value into gigabytes (round 33, D2-1; R27-D7)
        raise expat.ExpatError("an entity declaration")

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = text
    parser.EntityDeclHandler = entity
    return parser


def _child(tag, attrs, col, stats):
    if tag == "ExportDate":
        try:
            col.export_day = stamp(attrs.get("value", "")).date()
        except ValueError:
            pass
    elif tag == "Record":
        col.record(attrs, stats)


def is_watch(source, device):
    return bool(WATCH.search(source) or WATCH.search(device))


def entries(col, stats, existing_keys, now, height_cm=None, source=SOURCE, prefix=""):
    """The index entries this export adds or supersedes. A day an Apple Watch wrote HRV keeps the watch's. `source`:
    the export the readings came by, under Apple's own keys (Health Auto Export reads Apple Health too, round 77), or
    under keys of its own with `prefix` (a summarized file's days, round 78)."""
    watch_days = {day for (_m, day, name) in col.hrv if name not in col.not_watch}
    col.hrv = {k: v for k, v in col.hrv.items() if k[2] not in col.not_watch or k[1] not in watch_days}
    cands = imports.candidates(col, stats, APPLE_UNITS, prefix)
    return imports.to_entries(cands, existing_keys, now, stats, source, height_cm, imports.night_zones(col), col.kinds)


def held(col, new):
    """The entries that wait in Review: HRV another app wrote (round 29), each kept by its device's token."""
    apps = {device_words.identity(name) for name in col.not_watch}
    return [e for e in new if e["metric"] == "hrv_sdnn" and device_words.identity(e.get("source_name")) in apps]
