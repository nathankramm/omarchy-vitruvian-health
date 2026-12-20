#!/usr/bin/env bash
# tools/every-view.sh OUT: every view, offscreen, for three synthetic people, at the usual size (1100 × 760) and at
# 760 px (round 64, item 4b). Each person's pictures go to OUT/<person>-<width>/ through tools/ipc-bench.sh: the bar
# (at 4×), the hover card, the dropdown, the right-click menu's rows, and every page (Body, Health, Plan, Your setup,
# Records, Add, Definitions, Check-in, Details, Onboarding), with bench.txt, what the bench said. The people:
#
#     first-run     an empty record
#     mid-journey   tools/sample_fixture.py --audit: values waiting on their document's line, a date it asks, the local
#                   model chosen to read documents
#     near-ideal    tools/sample_fixture.py --near: his waist 0.7 in over; and Add's question and memory warning,
#                   add-question.png and add-memory.png, through tools/journey-bench.sh with real clicks
#     ask-days      tools/sample_fixture.py --days: Your setup on Monday to Thursday as Ask's agent left it, its plan on
#                   those days; and through tools/journey-bench.sh with real clicks, dark and light: the change's line
#                   (setup-change.png), Ask's question (ask-question.png), Make a plan's when nothing has changed
#                   (plan-current.png, round 77), Write a new plan's next (plan-question.png), and the window after Undo (after-undo.png, Your setup back to 3 days a week; setup-after-undo.png)
#                   and after Keep (after-keep.png, round 71)
#     returning     tools/sample_fixture.py --audit dated 45 days ago (round 72): Daily's newest data is old, the export
#                   in Downloads was imported 10 days ago (Added), a picture whose name says nothing of health and one
#                   named for an export (round 74) wait behind Show all files (add-list.png, add-all.png), the
#                   document's notice was checked 8 days ago and is gone from Records, and onboarding's agent step
#                   before Test it, while it waits ("Testing Claude…", round 74) and after (onboarding-before-test.png,
#                   onboarding-testing.png, onboarding-after-test.png), dark and light
#     hae-new       a new record, its height and birth year, and a Health Auto Export file in its Downloads, made up by
#                   tools/hae_fixture.py (round 77): Add lists it
#     hae-added     the same record once that file is imported: Add says Added, Records names the import, Health and
#                   Body show what it brought
#     hae-summary   a new record with Health Auto Export's Summary, the default, imported, and a Version 1 file refused
#                   (round 78): Records' import lines, the days each brought and why one was not, Health after a summary
#                   (records-imports.png, Show all opened)
#     hae-drop      the same record before either: Add's page (add-empty.png), a file dragged over its drop area
#                   (add-dragging.png), three files dropped at once and asked about (add-several.png), Choose files…
#                   with no picker (notice-no-picker.png) and the Summary added (notice-importing.png), through
#                   tools/journey-bench.sh, dark and light
#     legacy        the record earlier versions left (round 73): exports imported before runs kept a size, a WHOOP
#                   export whose files an agent read alone and one whose files it read dropped together, two lab
#                   reports dropped together, one read under another name, an export changed since its run, and
#                   Vitruvian's own PDF and picture; Add's list (legacy-list.png) and Show all files
#                   (legacy-all.png), dark and light
#
# and near-ideal's drop questions (round 73): one for each reader, with the local model, the agent and an export
# dropped (drop-local.png, drop-agent.png, drop-import.png), and the line in the question's place after the reader is
# switched while it is open, each way (drop-withdrawn.png, drop-withdrawn-local.png), dark and light; with his agent not
# installed (round 74), what a drop's answer and Make a plan say (gone-add.png, gone-plan.png), dark and light; and
# (round 76) Copy for Liftosaur's panel and Copy link, near-ideal's dark and light (liftosaur.png, liftosaur-copied.png,
# liftosaur-text.png) and mid-journey's link too long for a code (liftosaur-too-long*.png); (round 78) Copy program
# text (liftosaur-copied-text.png);
# (round 75) every question about the local model, on this computer and on den, a paired computer: with the local model
# his default agent, Ask's (ask-local-here.png, ask-local-paired.png), the line and the question asked again once the
# model changed before Ask (ask-again.png), Rewrite plan's (plan-local-here.png, plan-local-paired.png), a drop's
# (drop-default-paired.png, drop-default-here.png) and onboarding's agent step (onboarding-local-here.png,
# onboarding-local-paired.png); with the local model chosen
# under Add, its choice and note (add-local-paired.png), a drop's question (drop-local-paired.png) and the question
# asked again (drop-again.png), dark and light; and mid-journey, ask-days and returning once more on the light theme,
# OUT/<person>-light-<width>/. The local model is a stand-in
# (tests/standin_models.py): installed, not running, and short of memory (12 GB free for a 19.2 GB model), so Add offers
# it and warns. Nothing installed, nothing on screen, no agent and no model started. Ends with one line a person and
# width: its pictures, and whether every bench finished, logged no warning and left its record as it was.
set -euo pipefail
[[ $# -eq 1 ]] || { echo "usage: tools/every-view.sh OUT" >&2; exit 2; }
out=$(realpath -m -- "$1")
cd "$(dirname "${BASH_SOURCE[0]}")/.."
work=$(mktemp -d -t vitruvian-views-XXXXXX)
trap 'rm -rf "$work"' EXIT
mkdir -p "$out" "$work/models/bin" "$work/downloads" "$work/home"
printf '#!/bin/sh\nexec /usr/bin/python3 -I -B %q omarchy "$@"\n' "$PWD/tests/standin_models.py" >"$work/models/bin/omarchy"
printf '#!/bin/sh\nexit 0\n' >"$work/models/bin/pi"
chmod +x "$work/models/bin/omarchy" "$work/models/bin/pi"
cat >"$work/models/list.json" <<'JSON'
[{"id": "qwen3-30b-a3b", "kind": "text", "name": "Qwen3 30B", "installed": true, "active": false, "best": true, "ram_gib": 19.2},
 {"id": "gemma3-4b", "kind": "text", "name": "Gemma 3 4B", "installed": true, "active": false, "best": false, "ram_gib": 5.1}]
JSON
printf 'MemTotal:       33554432 kB\nMemAvailable:   %d kB\n' $((12 * 1024 * 1024)) >"$work/models/meminfo"
# a lab report Add lists by its own text (D512): a text file never is
python3 -B -c 'import sys; sys.path.insert(0, "tools"); import synthetic_pdf
open(sys.argv[1], "wb").write(synthetic_pdf.document(["LDL 104 mg/dL", "HDL 52 mg/dL"]))' "$work/downloads/synthetic-lipids.pdf"
export VITRUVIAN_MODELS_BIN=$work/models/bin STANDIN_MODELS=$work/models VITRUVIAN_MEMINFO=$work/models/meminfo
export VITRUVIAN_DOWNLOADS=$work/downloads PYTHONDONTWRITEBYTECODE=1
python3 -B tools/sample_fixture.py "$work/mid-journey" --audit >/dev/null
python3 -B tools/sample_fixture.py "$work/near-ideal" --near >/dev/null
python3 -B tools/sample_fixture.py "$work/ask-days" --days >/dev/null
HOME=$work/home VITRUVIAN_HOME=$work/mid-journey VITRUVIAN_DRY_LAUNCH=1 bin/vitruvian reader-set local >/dev/null

# round 77: a made-up Health Auto Export file in a new record's own Downloads (D66), then the same record once it is
# imported
mkdir -m 700 "$work/hae-new" "$work/hae-new/downloads"
python3 -B tools/hae_fixture.py "$work/hae-new/downloads/health-data.json" >/dev/null
printf 'Synthetic. tools/every-view.sh made this folder.\n' >"$work/hae-new/SAMPLE"
HOME=$work/home VITRUVIAN_HOME=$work/hae-new VITRUVIAN_DRY_LAUNCH=1 bin/vitruvian details-save \
  '{"birth_year": "1988", "height": {"feet": "5", "inches": "11"}}' >/dev/null
cp -a "$work/hae-new" "$work/hae-added"
HOME=$work/home VITRUVIAN_HOME=$work/hae-added VITRUVIAN_DRY_LAUNCH=1 bin/vitruvian import-health-auto-export \
  "$work/hae-added/downloads/health-data.json" >/dev/null
# round 78: Quick Export's Summary under the name the app gives it, and a Version 1 file, in a new record's Downloads;
# hae-drop is that record before either is added, hae-summary after the Summary is imported and the other refused
hae_sum="HealthAutoExport-$(date -d '30 days ago' +%F)-$(date -d yesterday +%F).json"
hae_v1="HealthAutoExport-$(date -d '30 days ago' +%F)-$(date -d yesterday +%F) (1).json"
mkdir -m 700 "$work/hae-summary" "$work/hae-summary/downloads"
python3 -B tools/hae_fixture.py "$work/hae-summary/downloads/$hae_sum" --summary >/dev/null
python3 -B tools/hae_fixture.py "$work/hae-summary/downloads/$hae_v1" --summary --version1 >/dev/null
printf 'Synthetic. tools/every-view.sh made this folder.\n' >"$work/hae-summary/SAMPLE"
printf 'Synthetic notes.\n' >"$work/hae-summary/downloads/notes.docx"
HOME=$work/home VITRUVIAN_HOME=$work/hae-summary VITRUVIAN_DRY_LAUNCH=1 bin/vitruvian details-save \
  '{"birth_year": "1988", "height": {"feet": "5", "inches": "11"}}' >/dev/null
cp -a "$work/hae-summary" "$work/hae-drop"
for f in "$hae_sum" "$hae_v1"; do
  HOME=$work/home VITRUVIAN_HOME=$work/hae-summary VITRUVIAN_DRY_LAUNCH=1 bin/vitruvian import-health-auto-export \
    "$work/hae-summary/downloads/$f" >/dev/null || true
done

# round 72: the person back 45 days on. Add lists a sample's own downloads/ (D66): there, the sample's export,
# imported 10 days ago by a run that kept its size; a new lab report; a picture whose name says health and one whose
# name doesn't; the sample's eight scans left out, so the list is these. His document's notice was checked 8 days
# ago: a week on, it has ended on its own
python3 -B tools/sample_fixture.py "$work/returning" --audit --today "$(date -d '45 days ago' +%F)" >/dev/null
rm -f "$work/returning/downloads/sample-scan-0"{1,2,3,4,5,6,7,8}.pdf
cp -p "$work/downloads/synthetic-lipids.pdf" "$work/returning/downloads/"
printf '\x89PNG\r\n\x1a\n' >"$work/returning/downloads/Lab results.png"
printf '\x89PNG\r\n\x1a\n' >"$work/returning/downloads/IMG_2041.png"
printf '\x89PNG\r\n\x1a\n' >"$work/returning/downloads/records-export.png"
python3 -I -B - "$work/returning" "$work/returning/downloads/export.zip" <<'PY'
import datetime as dt
import json
import os
import sys

home, export = sys.argv[1], sys.argv[2]
now = dt.datetime.now().astimezone()
run = "01JR7200000000000000000RTN"
started = now - dt.timedelta(days=10)
checked = now - dt.timedelta(days=8)
log = {"format": 1, "id": run, "source": "apple_health", "name": "export.zip", "size": os.path.getsize(export),
       "started": started.isoformat(timespec="seconds"), "state": "done"}
os.makedirs(os.path.join(home, "imports"), mode=0o700, exist_ok=True)
with open(os.path.join(home, "intake.json"), encoding="utf-8") as f:
    banner = json.load(f)
banner["at"] = checked.isoformat(timespec="seconds")
# each file as old as what it tells: the status line counts a result's age by its file's time
for name, value, when in (
    (os.path.join("imports", run + ".json"), log, started),
    ("intake.json", banner, checked),
    ("status.json", None, now - dt.timedelta(days=45)),
):
    path = os.path.join(home, name)
    if value is not None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(value, f)
        os.chmod(path, 0o600)
    os.utime(path, (when.timestamp(), when.timestamp()))
PY

# round 73: the record earlier versions left, in a sample's own downloads/ (D66): each shape as that version wrote it,
# the files synthetic. The sample's own reports left out, so the list is these
python3 -B tools/sample_fixture.py "$work/legacy" >/dev/null
rm -f "$work/legacy/downloads/sample-"*.pdf
cp -p "$work/downloads/synthetic-lipids.pdf" "$work/legacy/downloads/lipids.pdf"
python3 -I -B - "$work/legacy" "$PWD/tools" <<'PY'
import datetime as dt
import hashlib
import json
import os
import shutil
import sys
import zipfile

home, tools = sys.argv[1], sys.argv[2]
sys.path.insert(0, tools)
import synthetic_pdf  # noqa: E402
import whoop_fixture  # noqa: E402

down = os.path.join(home, "downloads")
now = dt.datetime.now().astimezone().replace(microsecond=0)
today = now.date()


def path(name):
    return os.path.join(down, name)


def dated(name, days):
    when = (now - dt.timedelta(days=days)).timestamp()
    os.utime(path(name), (when, when))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(name):
    with open(path(name), "rb") as f:
        return sha(f.read())


def whoop(name, days):
    made = dt.datetime.combine(today - dt.timedelta(days=days), dt.time(9, 0))
    whoop_fixture.month(today - dt.timedelta(days=days), days=7).write(path(name), made)
    dated(name, days)
    with zipfile.ZipFile(path(name)) as z:
        return {os.path.basename(n): sha(z.read(n)) for n in z.namelist()}


def report(name, lines, days):
    with open(path(name), "wb") as f:
        f.write(synthetic_pdf.document(lines))
    dated(name, days)


runs = []


def old_run(name, source, days):
    """An import run as v0.1.0 to v0.1.17 wrote it: no size."""
    started = (now - dt.timedelta(days=days)).isoformat()
    runs.append({"added": 3, "finished": started, "format": 1, "held": 0, "id": f"01JR73LEGACY0000000000RUN{len(runs)}",
                 "name": name, "skipped": 0, "source": source, "started": started, "state": "done", "unchanged": 0,
                 "updated": 0})


entries = []


def read(doc_name, doc_sha, days, metric="ldl_c", value=104, unit="mg/dL"):
    """A value a document added, as every version keeps it: the document's name and sha256."""
    recorded = (now - dt.timedelta(days=days)).isoformat()
    n = len(entries)
    entries.append({"id": f"01JR73LEGACY000000000000{n:02d}", "recorded": recorded, "metric": metric, "value": value,
                    "unit": unit, "date": recorded[:10], "source": "document", "lab_range": None, "supersedes": None,
                    "doc": {"sha256": doc_sha, "name": doc_name, "typed": False}, "proposal": f"01JR73LEGACYPROPOSAL0000{n:02d}",
                    "row": 1, "orig": {"value": str(value), "unit": unit, "label": metric}, "approved_via": "review"})


# exports imported before 0.1.18: Apple Health's, Health Connect's and WHOOP's, each unchanged since its run
dated("export.zip", 40)
old_run("export.zip", "apple_health", 39)
with zipfile.ZipFile(path("Health Connect.zip"), "w") as z:
    z.writestr("health_connect_export.db", b"SQLite format 3\x00 a synthetic database")
dated("Health Connect.zip", 38)
old_run("Health Connect.zip", "health_connect", 37)
whoop("my_whoop_data_2026_10_20.zip", 36)
old_run("my_whoop_data_2026_10_20.zip", "whoop", 35)
# an export downloaded again after its run: nothing the record holds says which one the run read
shutil.copyfile(path("export.zip"), path("export 2.zip"))
dated("export 2.zip", 20)
old_run("export 2.zip", "apple_health", 30)
# WHOOP's files read by an agent before Vitruvian read the export itself: alone, and dropped together
inside = whoop("my_whoop_data_2026_09_20.zip", 60)
read("physiological_cycles.csv", inside["physiological_cycles.csv"], 59, "resting_hr", 57, "bpm")
read("sleeps.csv", inside["sleeps.csv"], 59, "resting_hr", 57, "bpm")
inside = whoop("my_whoop_data_2026_08_20.zip", 90)
names = ["physiological_cycles.csv", "sleeps.csv", "workouts.csv", "journal_entries.csv"]
read("_ ".join(names), sha("".join(inside[n] for n in names).encode()), 89, "resting_hr", 58, "bpm")
# two lab reports dropped together, and one read under another name
report("panel.pdf", ["Lipid panel", "LDL-C 98 mg/dL  Reference range 0-99", "HDL-C 55 mg/dL"], 12)
dated("lipids.pdf", 12)
read("lipids.pdf_ panel.pdf", sha((file_sha("lipids.pdf") + file_sha("panel.pdf")).encode()), 11)
report("a1c (1).pdf", ["Hemoglobin A1c 5.4 %  Reference range 4.0-5.6"], 8)
read("a1c.pdf", file_sha("a1c (1).pdf"), 7, "hba1c", 5.4, "%")
# Vitruvian's own: Save PDF's report and a picture its tools left
report(f"Vitruvian {(today - dt.timedelta(days=2)).isoformat()}.pdf", ["LDL-C 104 mg/dL  Reference range 0-99", "HDL-C 52 mg/dL"], 2)
with open(path("vitruvian-health.png"), "wb") as f:
    f.write(b"\x89PNG\r\n\x1a\n")
dated("vitruvian-health.png", 3)

os.makedirs(os.path.join(home, "imports"), mode=0o700, exist_ok=True)
for log in runs:
    with open(os.path.join(home, "imports", log["id"] + ".json"), "w", encoding="utf-8") as f:
        json.dump(log, f)
with open(os.path.join(home, "index.jsonl"), "a", encoding="utf-8") as f:
    for e in entries:
        f.write(json.dumps(e, sort_keys=True) + "\n")
PY

# Add's memory warning: the local model chosen with a real click, a document's Add, then its question
cat >"$work/memory.js" <<'JS'
        { wait: "Read documents with:" },
        function () { rig.clickItem(rig.byName("reader-local")); },
        { until: function () { return rig.byName("reader-local").selected === true; } },
        function () {
            var add = null;
            rig.each(rig.byName("add-file"), function (it) {
                if (!add && it.text === "Add" && it.clicked !== undefined) add = it;
            });
            rig.clickItem(add);
        },
        { until: function () { var b = rig.byName("drop-ask-go"); return b !== null && rig.shownChain(b); } },
        600,
        function () { rig.memo.shot("@DIR@/add-question.png"); },
        function () { rig.clickItem(rig.byName("drop-ask-go")); },
        { until: function () { var b = rig.byName("memory-ask-cancel"); return b !== null && rig.shownChain(b); } },
        600,
        function () { rig.memo.shot("@DIR@/add-memory.png"); },
        1500,
JS

# a journey's picture: the window's color laid under its content once, as ipc-bench.sh lays it, since the grab leaves
# it out (round 64)
cat >"$work/shot.js" <<'JS'
        function () {
            rig.memo.shot = function (path) {
                if (!rig.memo.backdrop) {
                    var top = rig.win.contentItem.children[0];
                    rig.memo.backdrop = Qt.createQmlObject("import QtQuick\nRectangle { z: -1000; anchors.fill: parent }", top, "backdrop");
                    rig.memo.backdrop.color = rig.win.color;
                }
                rig.shot(path);
            };
        },
JS

# round 70: the change Ask's agent made, each question in its box, and Undo, with real clicks on the Plan tab
cat >"$work/prompts.js" <<'JS'
        { until: function () { var l = rig.byName("setup-change"); return l !== null && rig.shownChain(l); } },
        600,
        function () { rig.memo.shot("@DIR@/setup-change.png"); },
        function () { rig.click("Ask your agent", true); },
        { until: function () { var c = rig.byName("agent-confirm-go"); return c !== null && rig.shownChain(c); } },
        600,
        function () { rig.memo.shot("@DIR@/ask-question.png"); },
        function () { rig.clickItem(rig.byName("agent-confirm-cancel")); },
        { until: function () { var c = rig.byName("agent-confirm"); return c === null || !rig.shownChain(c); } },
        function () { rig.clickItem(rig.byName("plan-make")); },
        { until: function () { return panel.agentConfirm !== null && panel.agentConfirm.job === "current"; } },
        600,
        function () { rig.memo.shot("@DIR@/plan-current.png"); },
        function () { rig.clickItem(rig.byName("agent-confirm-go")); },
        { until: function () { return panel.agentConfirm !== null && panel.agentConfirm.job === "coach"; } },
        600,
        function () { rig.memo.shot("@DIR@/plan-question.png"); },
        function () { rig.esc(); },
        { until: function () { var c = rig.byName("agent-confirm"); return c === null || !rig.shownChain(c); } },
        function () { rig.clickItem(rig.byName("setup-change-go")); },
        { wait: "Your setup is back to 3" },
        600,
        function () { rig.memo.shot("@DIR@/after-undo.png"); },
        function () { rig.clickItem(rig.byName("edit-setup")); },
        { wait: "Where you train" },
        600,
        function () { rig.memo.shot("@DIR@/setup-after-undo.png"); },
JS

prompt_shots="setup-change.png ask-question.png plan-current.png plan-question.png after-undo.png setup-after-undo.png"

# round 72: Add's list with what was added, then Show all files with a real click
cat >"$work/show-all.js" <<'JS'
        { until: function () { var l = rig.byName("add-show-all"); return l !== null && rig.shownChain(l); } },
        function () { rig.bring(rig.byName("add-show-all")); },
        600,
        function () { rig.memo.shot("@DIR@/add-list.png"); },
        function () { rig.clickItem(rig.byName("add-show-all")); },
        { wait: "IMG_2041.png" },
        function () { var s = rig.scroller(); s.contentY = s.maxY; },
        600,
        function () { rig.memo.shot("@DIR@/add-all.png"); },
JS

# round 72: onboarding's agent step, one go-ahead before Test it and one after; the stand-in's answer is written as
# tests/test_one_go_ahead.py writes it, into the window's own copy of the folder
cat >"$work/onboarding.js" <<'JS'
        { until: function () { var b = rig.byName("onboarding-test-agent"); return b !== null && rig.shownChain(b); } },
        600,
        function () { rig.memo.shot("@DIR@/onboarding-before-test.png"); },
        function () { rig.clickItem(rig.byName("onboarding-test-agent")); },
        { until: function () { return rig.byName("onboarding-test-agent").text.indexOf("Testing") === 0; } },
        600,
        function () { rig.memo.shot("@DIR@/onboarding-testing.png"); },
        function () { rig.run(["/usr/bin/python3", "-I", "-c", "import sys; open(sys.argv[1], 'w').write('{\"ok\": true}')", rig.data() + "/agent-test.json"]); },
        { until: function () { var b = rig.byName("onboarding-agent-next"); return b !== null && b.primary === true; } },
        600,
        function () { rig.memo.shot("@DIR@/onboarding-after-test.png"); },
JS

# round 71: Keep ends the line, and the plan for the new days stays, with a real click
cat >"$work/keep.js" <<'JS'
        { until: function () { var l = rig.byName("setup-change"); return l !== null && rig.shownChain(l); } },
        function () { rig.clickItem(rig.byName("setup-change-cancel")); },
        { until: function () { var l = rig.byName("setup-change"); return l === null || !rig.shownChain(l); } },
        600,
        function () { rig.memo.shot("@DIR@/after-keep.png"); },
JS
# round 73: a drop's question for each reader, and the line in its place when the reader is switched while it is open,
# each way, with real clicks on the reader's buttons
cat >"$work/drops.js" <<JS
        { wait: "Read documents with:" },
        function () { rig.clickItem(rig.byName("reader-local")); },
        { until: function () { return rig.byName("reader-local").selected === true; } },
        function () { panel.dropped(["$work/downloads/synthetic-lipids.pdf"]); },
        { until: function () { var b = rig.byName("drop-ask-go"); return b !== null && rig.shownChain(b); } },
        600,
        function () { rig.memo.shot("@DIR@/drop-local.png"); },
        function () { rig.clickItem(rig.byName("reader-agent")); },
        { until: function () { return rig.byName("drop-ask") === null; } },
        600,
        function () { rig.memo.shot("@DIR@/drop-withdrawn.png"); },
        function () { panel.dropped(["$work/downloads/synthetic-lipids.pdf"]); },
        { until: function () { var b = rig.byName("drop-ask-go"); return b !== null && rig.shownChain(b); } },
        600,
        function () { rig.memo.shot("@DIR@/drop-agent.png"); },
        function () { rig.clickItem(rig.byName("reader-local")); },
        { until: function () { return rig.byName("drop-ask") === null; } },
        600,
        function () { rig.memo.shot("@DIR@/drop-withdrawn-local.png"); },
        function () { panel.dropped(["$work/near-ideal/downloads/export.zip"]); },
        { until: function () { var b = rig.byName("drop-ask-go"); return b !== null && rig.shownChain(b); } },
        600,
        function () { rig.memo.shot("@DIR@/drop-import.png"); },
        function () { rig.esc(); },
JS
drop_shots="drop-local.png drop-withdrawn.png drop-agent.png drop-withdrawn-local.png drop-import.png"

# round 73: Add's list on the legacy record, then Show all files with a real click: Vitruvian's own files there
cat >"$work/legacy.js" <<'JS'
        { until: function () { var l = rig.byName("add-show-all"); return l !== null && rig.shownChain(l); } },
        function () { rig.bring(rig.byName("add-show-all")); },
        600,
        function () { rig.memo.shot("@DIR@/legacy-list.png"); },
        function () { rig.clickItem(rig.byName("add-show-all")); },
        { wait: "vitruvian-health.png" },
        function () { var s = rig.scroller(); s.contentY = s.maxY; },
        600,
        function () { rig.memo.shot("@DIR@/legacy-all.png"); },
JS
# round 74: an agent that isn't installed gets nothing and no other does; what Add and the Plan tab say, the agents
# looked up in an empty folder
mkdir -p "$work/no-agents"
cat >"$work/gone.js" <<JS
        { wait: "Read documents with:" },
        function () { panel.dropped(["$work/downloads/synthetic-lipids.pdf"]); },
        { until: function () { var b = rig.byName("drop-ask-go"); return b !== null && rig.shownChain(b); } },
        function () { rig.clickItem(rig.byName("drop-ask-go")); },
        { wait: "so nothing was sent" },
        600,
        function () { rig.memo.shot("@DIR@/gone-add.png"); },
        function () { rig.click("Plan", true); },
        { until: function () { var b = rig.byName("plan-make"); return b !== null && rig.shownChain(b); } },
        function () { rig.clickItem(rig.byName("plan-make")); },
        { wait: "so nothing was sent" },
        600,
        function () { rig.memo.shot("@DIR@/gone-plan.png"); },
JS
# round 75: the local model by its name and computer. Omarchy's pin is a scratch file each journey sets as it starts,
# a model here or one den, a paired computer, runs; nothing asks either
printf 'local\n' >"$work/agent-local"
cat >"$work/pin.js" <<JS
        function () {
            rig.memo.pin = function (model) {
                var write = "import os, sys; open(sys.argv[1] + '.new', 'w').write(sys.argv[2]); os.replace(sys.argv[1] + '.new', sys.argv[1])";
                rig.run(["/usr/bin/python3", "-I", "-c", write, "$work/pin", model]);
            };
        },
JS
cat >"$work/local-default.js" <<JS
        function () { rig.memo.pin("qwen3-30b-a3b"); }, 800,
        function () { rig.click("Ask your agent", true); },
        { until: function () { var c = rig.byName("agent-confirm-go"); return c !== null && rig.shownChain(c); } },
        600,
        function () { rig.memo.shot("@DIR@/ask-local-here.png"); },
        function () { rig.memo.pin("den/qwen3-30b-a3b"); }, 800,
        function () { rig.clickItem(rig.byName("agent-confirm-go")); },
        { until: function () { var c = rig.byName("agent-confirm"); return c !== null && rig.shownChain(c) && c.text.indexOf("on den") !== -1; } },
        600,
        function () { rig.memo.shot("@DIR@/ask-again.png"); },
        function () { rig.esc(); },
        { until: function () { var c = rig.byName("agent-confirm"); return c === null || !rig.shownChain(c); } },
        function () { rig.click("Ask your agent", true); },
        { until: function () { var c = rig.byName("agent-confirm-go"); return c !== null && rig.shownChain(c); } },
        600,
        function () { rig.memo.shot("@DIR@/ask-local-paired.png"); },
        function () { rig.esc(); },
        function () { rig.memo.pin("qwen3-30b-a3b"); }, 800,
        function () { panel.coach(false, "", true); },
        { until: function () { var c = rig.byName("agent-confirm-go"); return c !== null && rig.shownChain(c); } },
        600,
        function () { rig.memo.shot("@DIR@/plan-local-here.png"); },
        function () { rig.esc(); },
        function () { rig.memo.pin("den/qwen3-30b-a3b"); }, 800,
        function () { panel.coach(false, "", true); },
        { until: function () { var c = rig.byName("agent-confirm-go"); return c !== null && rig.shownChain(c); } },
        600,
        function () { rig.memo.shot("@DIR@/plan-local-paired.png"); },
        function () { rig.esc(); },
        function () { panel.go("add"); },
        { wait: "Or type it" },
        function () { panel.dropped(["$work/downloads/synthetic-lipids.pdf"]); },
        { until: function () { var b = rig.byName("drop-ask-go"); return b !== null && rig.shownChain(b); } },
        600,
        function () { rig.memo.shot("@DIR@/drop-default-paired.png"); },
        function () { rig.esc(); },
        function () { rig.memo.pin("qwen3-30b-a3b"); }, 800,
        function () { panel.dropped(["$work/downloads/synthetic-lipids.pdf"]); },
        { until: function () { var c = rig.byName("drop-ask"); return c !== null && rig.shownChain(c) && c.text.indexOf("on this computer") !== -1; } },
        600,
        function () { rig.memo.shot("@DIR@/drop-default-here.png"); },
        function () { rig.esc(); },
        function () { panel.go("onboarding"); panel.onboardingStep = "agent"; },
        { until: function () { var l = rig.byName("onboarding-agent-line"); return l !== null && l.text.indexOf("on this computer") !== -1; } },
        600,
        function () { rig.memo.shot("@DIR@/onboarding-local-here.png"); },
        function () { rig.memo.pin("den/qwen3-30b-a3b"); },
        { until: function () { var l = rig.byName("onboarding-agent-line"); return l !== null && l.text.indexOf("on den") !== -1; } },
        600,
        function () { rig.memo.shot("@DIR@/onboarding-local-paired.png"); },
JS
local_default_shots="ask-local-here.png ask-again.png ask-local-paired.png plan-local-here.png plan-local-paired.png
  drop-default-paired.png drop-default-here.png onboarding-local-here.png onboarding-local-paired.png"
cat >"$work/local-reader.js" <<JS
        function () { rig.memo.pin("den/qwen3-30b-a3b"); }, 800,
        { wait: "Read documents with:" },
        function () { rig.clickItem(rig.byName("reader-local")); },
        { until: function () { return rig.byName("reader-local").selected === true; } },
        600,
        function () { rig.memo.shot("@DIR@/add-local-paired.png"); },
        function () { panel.dropped(["$work/downloads/synthetic-lipids.pdf"]); },
        { until: function () { var b = rig.byName("drop-ask-go"); return b !== null && rig.shownChain(b); } },
        600,
        function () { rig.memo.shot("@DIR@/drop-local-paired.png"); },
        function () { rig.memo.pin("qwen3-30b-a3b"); },
        { until: function () { var c = rig.byName("drop-ask"); return c !== null && rig.shownChain(c) && c.text.indexOf("on this computer") !== -1; } },
        600,
        function () { rig.memo.shot("@DIR@/drop-again.png"); },
        function () { rig.esc(); },
JS
local_reader_shots="add-local-paired.png drop-local-paired.png drop-again.png"

# round 78: Add's page, a file dragged over its drop area, three files asked about at once, Choose files… with no
# picker (none under a test), then the Summary added: "Importing…" (a test's import never starts, so its result and a
# refusal are hae-added's and hae-summary's pages, imported on the command line)
cat >"$work/add78.js" <<JS
        { wait: "Drop files here", timeout: 60000 },
        600,
        function () { rig.memo.shot("@DIR@/add-empty.png"); },
        function () {
            var zone = rig.byName("add-drop");
            var drag = Qt.createQmlObject('import QtQuick; Item { width: 4; height: 4; Drag.keys: ["text/uri-list"] }',
                rig.win.contentItem);
            var mid = zone.mapToItem(rig.win.contentItem, zone.width / 2, zone.height / 2);
            drag.x = mid.x; drag.y = mid.y;
            drag.Drag.active = true;
            rig.memo.drag = drag;
        },
        400,
        function () { rig.memo.shot("@DIR@/add-dragging.png"); },
        400,
        function () { rig.memo.drag.Drag.cancel(); rig.memo.drag.Drag.active = false; rig.memo.drag.destroy(); },
        function () {
            panel.dropped(["$work/hae-drop/downloads/$hae_sum", "$work/downloads/synthetic-lipids.pdf",
                "$work/hae-drop/downloads/notes.docx"]);
        },
        { until: function () { var b = rig.byName("drop-ask-go"); return b !== null && rig.shownChain(b); }, timeout: 30000 },
        600,
        function () { rig.memo.shot("@DIR@/add-several.png"); },
        function () { rig.clickItem(rig.byName("drop-ask-cancel")); },
        { until: function () { return rig.byName("drop-ask") === null; }, timeout: 30000 },
        function () { rig.clickItem(rig.byName("add-choose")); },
        { wait: "This computer has no file picker.", timeout: 30000 },
        600,
        function () { rig.memo.shot("@DIR@/notice-no-picker.png"); },
        function () { panel.dropped(["$work/hae-drop/downloads/$hae_sum"]); },
        { until: function () { var b = rig.byName("drop-ask-go"); return b !== null && rig.shownChain(b); }, timeout: 30000 },
        function () { rig.clickItem(rig.byName("drop-ask-go")); },
        { wait: "Importing your Health Auto Export export.", timeout: 30000 },
        600,
        function () { rig.memo.shot("@DIR@/notice-importing.png"); },
JS
# hae-summary's Records with Show all open: the Summary's days and the Version 1 file's line, why it was not imported
cat >"$work/records78.js" <<'JS'
        { wait: "Show all (2)", timeout: 60000 },
        function () { rig.click("Show all (2)"); },
        { wait: "Not imported", timeout: 30000 },
        600,
        function () { rig.memo.shot("@DIR@/records-imports.png"); },
JS
add78_shots="add-empty.png add-dragging.png add-several.png notice-no-picker.png notice-importing.png"

# round 76: Copy for Liftosaur's panel with a real click, then Copy link; for mid-journey, whose plan's link is too long
# for a code, the same steps under LONG's names
cat >"$work/liftosaur.js" <<'JS'
        { until: function () { var b = rig.byName("plan-liftosaur"); return b !== null && rig.shownChain(b); } },
        function () { rig.clickItem(rig.byName("plan-liftosaur")); },
        { until: function () { var p = rig.byName("liftosaur-panel"); return p !== null && rig.shownChain(p); } },
        600,
        function () { rig.memo.shot("@DIR@/%NAME%.png"); },
        function () { rig.clickItem(rig.byName("liftosaur-copy")); },
        { until: function () { var r = rig.byName("liftosaur-result"); return r !== null && rig.shownChain(r); } },
        600,
        function () { rig.memo.shot("@DIR@/%NAME%-copied.png"); },
        function () { rig.clickItem(rig.byName("liftosaur-copy-text")); },
        { wait: "Copied the program text.", timeout: 30000 },
        600,
        function () { rig.memo.shot("@DIR@/%NAME%-copied-text.png"); },
        function () { var s = rig.scroller(); s.contentY = Math.min(s.maxY, rig.byName("liftosaur-text").mapToItem(s.contentItem, 0, 0).y); },
        600,
        function () { rig.memo.shot("@DIR@/%NAME%-text.png"); },
JS
sed 's|%NAME%|liftosaur|g' "$work/liftosaur.js" >"$work/liftosaur-short.js"
sed 's|%NAME%|liftosaur-too-long|g' "$work/liftosaur.js" >"$work/liftosaur-long.js"
liftosaur_shots="liftosaur.png liftosaur-copied.png liftosaur-copied-text.png liftosaur-text.png"
long_shots="liftosaur-too-long.png liftosaur-too-long-copied.png liftosaur-too-long-copied-text.png liftosaur-too-long-text.png"
summary=()
# journeyed PERSON DATA VIEW JOURNEY.js WIDTH DIR NAME SHOT...: a journey with real clicks, its pictures into DIR
journeyed() {
  local person=$1 data=$2 view=$3 steps=$4 width=$5 dir=$6 name=$7
  shift 7
  mkdir -p "$dir"
  { cat "$work/shot.js" "$work/pin.js"; sed "s|@DIR@|$dir|g" "$steps"; } >"$dir/$name.js"
  "${BENCH_ENV[@]}" tools/journey-bench.sh "$data" "$view" "$dir/$name.js" "$width" >"$dir/$name.txt" 2>&1 || true
  rm -f "$dir/$name.js"
  local shot
  for shot in "$@"; do
    [[ -f $dir/$shot ]] && summary+=("$person $width: $shot") || summary+=("$person $width: $shot MISSING ($name.txt)")
  done
}
one() {
  local person=$1 data=$2 width=$3 dir=$4
  mkdir -p "$dir"
  local said=0
  "${BENCH_ENV[@]}" tools/ipc-bench.sh "$data" "$dir" "$width" >"$dir/bench.txt" 2>&1 || said=$?
  local pictures warnings done record
  pictures=$(find "$dir" -maxdepth 1 -name '*.png' | wc -l)
  warnings=$(grep -c '^warning=' "$dir/bench.txt" || true)
  done=$(grep -c '^done=1$' "$dir/bench.txt" || true)
  # Check-in, opened and closed, notes its draft's id as left, and the store's empty lock with it: nothing else may change
  record=changed
  if grep -q '^data_unchanged=1$' "$dir/bench.txt"; then
    record=unchanged
  elif ! grep '^data=[<>]' "$dir/bench.txt" | grep -qv '\./checkin-draft\.json$\|\./\.lock$'; then
    record="unchanged but check-in's note"
  fi
  summary+=("$person $width: $pictures pictures, finished=$done exit=$said warnings=$warnings record $record")
}
# locally PERSON WIDTH DIR: round 75's questions about the local model, with it his default agent, then chosen under Add
locally() {
  local person=$1 width=$2 dir=$3
  VITRUVIAN_AGENT_FILE=$work/agent-local VITRUVIAN_LOCAL_MODEL_FILE=$work/pin journeyed "$person" "$work/near-ideal" \
    plan "$work/local-default.js" "$width" "$dir" local-default $local_default_shots
  VITRUVIAN_LOCAL_MODEL_FILE=$work/pin journeyed "$person" "$work/near-ideal" add "$work/local-reader.js" "$width" \
    "$dir" local-reader $local_reader_shots
}
# returning PERSON WIDTH DIR: round 72's person, every page and both journeys
returning() {
  local person=$1 width=$2 dir=$3
  one "$person" "$work/returning" "$width" "$dir"
  journeyed "$person" "$work/returning" add "$work/show-all.js" "$width" "$dir" show-all add-list.png add-all.png
  journeyed "$person" "$work/returning" onboarding "$work/onboarding.js" "$width" "$dir" onboarding \
    onboarding-before-test.png onboarding-testing.png onboarding-after-test.png
}
# the engine's colors from the shell's own theme: a caller's VITRUVIAN_THEME_DIR painted round 71's light pictures
# in the dark theme's accent and attention
for width in 1100 760; do
  BENCH_ENV=(env THEME=dark VITRUVIAN_THEME_DIR="$PWD/tests/fixtures/theme-dark")
  one first-run - "$width" "$out/first-run-$width"
  one mid-journey "$work/mid-journey" "$width" "$out/mid-journey-$width"
  one near-ideal "$work/near-ideal" "$width" "$out/near-ideal-$width"
  journeyed near-ideal "$work/near-ideal" add "$work/memory.js" "$width" "$out/near-ideal-$width" add-memory \
    add-question.png add-memory.png
  one ask-days "$work/ask-days" "$width" "$out/ask-days-$width"
  journeyed ask-days "$work/ask-days" plan "$work/prompts.js" "$width" "$out/ask-days-$width" prompts $prompt_shots
  journeyed ask-days "$work/ask-days" plan "$work/keep.js" "$width" "$out/ask-days-$width" keep after-keep.png
  returning returning "$width" "$out/returning-$width"
  journeyed near-ideal "$work/near-ideal" add "$work/drops.js" "$width" "$out/near-ideal-$width" drops $drop_shots
  VITRUVIAN_AGENT_BIN=$work/no-agents journeyed near-ideal "$work/near-ideal" add "$work/gone.js" "$width" \
    "$out/near-ideal-$width" gone gone-add.png gone-plan.png
  journeyed legacy "$work/legacy" add "$work/legacy.js" "$width" "$out/legacy-$width" legacy legacy-list.png \
    legacy-all.png
  locally near-ideal "$width" "$out/near-ideal-$width"
  journeyed near-ideal "$work/near-ideal" plan "$work/liftosaur-short.js" "$width" "$out/near-ideal-$width" liftosaur \
    $liftosaur_shots
  journeyed mid-journey "$work/mid-journey" plan "$work/liftosaur-long.js" "$width" "$out/mid-journey-$width" \
    liftosaur-long $long_shots
  one hae-new "$work/hae-new" "$width" "$out/hae-new-$width"
  one hae-added "$work/hae-added" "$width" "$out/hae-added-$width"
  one hae-summary "$work/hae-summary" "$width" "$out/hae-summary-$width"
  journeyed hae-summary "$work/hae-summary" records "$work/records78.js" "$width" "$out/hae-summary-$width" records78 \
    records-imports.png
  journeyed hae-drop "$work/hae-drop" add "$work/add78.js" "$width" "$out/hae-drop-$width" add78 $add78_shots
done
BENCH_ENV=(env THEME=light VITRUVIAN_THEME_DIR="$PWD/tests/fixtures/theme-light")
one mid-journey-light "$work/mid-journey" 1100 "$out/mid-journey-light-1100"
for width in 1100 760; do
  one ask-days-light "$work/ask-days" "$width" "$out/ask-days-light-$width"
  journeyed ask-days-light "$work/ask-days" plan "$work/prompts.js" "$width" "$out/ask-days-light-$width" prompts \
    $prompt_shots
  journeyed ask-days-light "$work/ask-days" plan "$work/keep.js" "$width" "$out/ask-days-light-$width" keep \
    after-keep.png
  returning returning-light "$width" "$out/returning-light-$width"
  journeyed near-ideal-light "$work/near-ideal" add "$work/drops.js" "$width" "$out/near-ideal-light-$width" drops \
    $drop_shots
  VITRUVIAN_AGENT_BIN=$work/no-agents journeyed near-ideal-light "$work/near-ideal" add "$work/gone.js" "$width" \
    "$out/near-ideal-light-$width" gone gone-add.png gone-plan.png
  journeyed legacy-light "$work/legacy" add "$work/legacy.js" "$width" "$out/legacy-light-$width" legacy \
    legacy-list.png legacy-all.png
  locally near-ideal-light "$width" "$out/near-ideal-light-$width"
  journeyed near-ideal-light "$work/near-ideal" plan "$work/liftosaur-short.js" "$width" "$out/near-ideal-light-$width" \
    liftosaur $liftosaur_shots
  one hae-new-light "$work/hae-new" "$width" "$out/hae-new-light-$width"
  one hae-added-light "$work/hae-added" "$width" "$out/hae-added-light-$width"
  one hae-summary-light "$work/hae-summary" "$width" "$out/hae-summary-light-$width"
  journeyed hae-summary-light "$work/hae-summary" records "$work/records78.js" "$width" \
    "$out/hae-summary-light-$width" records78 records-imports.png
  journeyed hae-drop-light "$work/hae-drop" add "$work/add78.js" "$width" "$out/hae-drop-light-$width" add78 \
    $add78_shots
done
printf '%s\n' "${summary[@]}"
