---
name: vitruvian-contributor
description: Conventions for working on Vitruvian (io.github.nathankramm.vitruvian), an Omarchy plugin. Read before changing code.
---

# AGENTS.md — Vitruvian (`io.github.nathankramm.vitruvian`)

Adapted from Kanso Disk Space's AGENTS.md (`omarchy-kanso-disk-space`), which
set these conventions. The `§n` tags in comments and tests name the section of
the Vitruvian Blueprint (2026-10-30) a piece of code implements; `D<n>` tags
name a decision in `docs/decisions.md`. Where this file or `docs/decisions.md`
differs from the blueprint, they win.

## Rules for agents (read these first)

- **Tests never touch the real data folder.** Every test and every engine run
  uses `VITRUVIAN_HOME` set to a temporary folder and
  `PYTHONDONTWRITEBYTECODE=1`. `tests/helpers.py` refuses to import otherwise,
  so the whole suite fails. `tools/check.sh` sets both. Never create, read or
  write `~/.local/share/vitruvian` from a test, a tool or a scratch run. One
  named exception: `tools/plan-bench/` (`benchpaths.real_state`,
  `headless-recipe.py verify-real`) stats that folder's own mtime to stop a run
  if it moved. It never lists its names or reads its contents.
- **Never list or read the person's own Downloads or Documents.** With
  `VITRUVIAN_HOME` set, the engine never takes the account's own (D474), and
  every test process stops a read there before it happens (`tests/helpers.py`).
  A check by hand goes through a wrapper that points HOME, every `XDG_*` folder,
  `VITRUVIAN_DOWNLOADS` and TMPDIR at scratch; never `find`, `ls` or a glob in
  `~`, `~/Downloads` or `~/Documents`.
- **No real health data in this repo, ever.** Fixtures are synthetic and built
  in code (`tests/scenarios.py`, `tests/fixtures/`).
- **Never launch a real agent from a test.** With `VITRUVIAN_HOME` or
  `VITRUVIAN_DRY_LAUNCH` set, `launch.py` prints the command instead of
  running it, the agents and `omarchy-agent` are looked up only in
  `VITRUVIAN_AGENT_BIN` (`tests/standin_launcher.py`, round 74), and the local model's `omarchy` and `pi` only in
  `VITRUVIAN_MODELS_BIN`, the stand-ins' folder (`tests/standin_models.py`):
  no test asks, starts or stops the real local model. A test that calls the
  engine itself passes an env with one of them set; a test process stops any
  run of Omarchy's own commands, or `pi`, before it starts (`tests/helpers.py`, D574).
- **The engine makes no network calls** (`tests/test_engine_rules.py` checks
  the imports) and uses the Python standard library only.
- **The record is append-only.** `index.jsonl` is written by the engine only;
  corrections and deletions append an entry with `supersedes`. Never rewrite
  or "repair" a line.
- **Sample mode stays on for every build** until the owner says otherwise: after a re-copy the bar
  reads `~/.local/share/vitruvian-sample` (`tools/sample-mode.sh on`), never the real record.
- **The index first; the plan on demand (D119–D122).** The bar, hover and dropdown show only the
  index (the waist first). The engine reports facts and never prescribes: no rate, no calorie
  nudge (a plan names its own figure from the brief's range, D190). A plan is a document the user's agent writes from `plan-brief.json` and Your setup (set in
  the Plan tab, D124; the agent asks nothing);
  Vitruvian does not uphold it (no workout or meal logging, no adherence tracking, no reminders).
- **The ideal is fixed.** If the engine and `tests/fixtures/perfect-man-by-height.csv`
  disagree, stop and report it. Never change a ratio or formula to fit.

## Layout

```
.
├── manifest.json
├── qml/
│   ├── BarWidget.qml      # the figure; hover = glance, left-click = Dropdown, right-click = Omarchy menu (D63)
│   ├── BarDropdown.qml    # the left-click dropdown's content (KeyboardPanel)
│   ├── Engine.qml         # runs bin/vitruvian card and verbs; watches the data folder
│   ├── Panel.qml          # Item + FloatingWindow; open(payload) picks the view; DropArea for Add; its own IpcHandler
│   │                      # (…vitruvian.window): status() says the view and when it has painted (D513)
│   ├── VScroll.qml        # every view's root: the wheel and touchpad distances, once (D148)
│   ├── VHeading.qml       # a section's or a day's heading: one size, bold (D196)
│   ├── VLink.qml          # every link's click target: role Link, a name without "›", a press action (D176); the accent under the pointer, never an underline (D180)
│   ├── MetricName.qml     # a metric's name in Body or Health: opens Definitions at it (D149)
│   ├── ExportSteps.qml    # each health export's steps, from the card: onboarding and Add a document both paint it (D186)
│   ├── VResult.qml        # what a control just did, beside it on its line: "Saved · Open folder ›" (D194), a VNotice
│   ├── VNotice.qml        # every notice, result, refusal and confirmation: the round-70 accent box, its first sentence
│   │                      # bold, its way on, ×; none ends on a timer, only ×, acting on it or a newer one (D587)
│   ├── VLinkedLine.qml    # a sentence and its link, " · " between them only when they share a line (D194)
│   ├── VTextBox.qml       # a long one-line text (Limits, a note) that wraps and grows, never cut at its edge (D194)
│   ├── VPieces.qml        # a line joined by " · " (the setup line, rest and reserve): it breaks only between its pieces (D196)
│   ├── VActivity.qml      # whatever runs, one line under the header: "Importing export.zip · 45%", its share painted (D241)
│   ├── palette.js         # the card's theme colors for a box, a button or a link, found up its window (D204)
│   ├── HeldValues.qml     # the values that wait, under their document's Records line: ✓, ✗, a correction, Keep all (D497)
│   ├── VPrompt.qml        # every line that asks the person to choose: a box in the accent, its first words in bold,
│   │                      # real buttons; Enter and Esc answer Ask's, Make a plan's and a drop's question (D538)
│   ├── LiftosaurPanel.qml # Copy for Liftosaur: the program as Liftosaur reads it, its code to scan, Copy link, Copy
│   │                      # program text and the web editor's way, the steps and what is sent where (D578, D589)
│   ├── WorkoutApps.qml    # Export to workout app's chooser: Liftosaur, then HeavySet, "Last used", Esc and × (D594)
│   ├── VCode.qml          # a QR code as qr.py's runs give it, whole pixels a module: every export code (D596)
│   ├── HeavySetPanel.qml  # Copy for HeavySet: every tap on the iPhone, numbered, and where the plan is after them (D604);
│   │                      # the first time, the shortcut's own code in the plan's place (D596); the routines as HeavySet reads them, one code or a code a day with ‹ ›,
│   │                      # Copy plan, what stays in the plan, the upgrade it needs (D593, D595)
│   └── views/             # Onboarding, CheckIn, Body, Health, Plan, Records, …
├── python/vitruvian/      # the engine (stdlib only); cli.py lists every verb
│                          # brief.py = plan-brief.json (D121), profile.py = the training profile (D122)
│                          # dose.py = each exercise's dose and session time (D137), reference.py = Definitions (D135)
│                          # details.py = Your details: height and birth year (D163)
│                          # changelog.py = Records as a changelog, Remove and Restore by document (D167, D173)
│                          # intake.py = the ready rows save themselves; the "Added n values" banner (D168)
│                          # import_runs.py = each import run in Records, its Remove and Restore (D237)
│                          # whoop.py = WHOOP's export, read natively: resting heart rate, HRV (RMSSD), sleep (D238)
│                          # device_words.py = a device's own name never leaves its import: the record keeps its kind and a
│                          # mark, "your iPhone#<12 hex>", and every line says the kind (D592)
│                          # health_auto_export.py = Health Auto Export's JSON, Version 2 with Summarize Data off, read
│                          # by Apple Health's rules under its keys; every array it doesn't read passed over unread (D581);
│                          # Summary, Quick Export's default, each day's figure as that day's, under keys of its own (D584)
│                          # notices.py = notice-close: the notices the person closed, by their event, never said again (D587)
│                          # picker.py = Choose files…: Omarchy's own picker, omarchy-file-select, on PATH or where Omarchy
│                          # keeps it; under a test only a stand-in in VITRUVIAN_AGENT_BIN (D588); Add a document lists no
│                          # folder: the drop area and the picker are the way in (D591)
│                          # night_zone.py = a night's date says its time zone when it isn't the computer's (D452)
│                          # unzip.py = any other zip, opened safely into a scratch folder, sorted for its job (D239)
│                          # activity.py = the one status line for whatever runs, and its result (D241)
│                          # failure.py = a failure's kind, its words and engine.log; a failed import's cause (D242)
│                          # backup.py = Back up and Restore from a backup: one zip of the record, checked, staged, placed whole (D314)
│                          # hrv.py = HRV is never mislabeled: SDNN from a wearable that reports RMSSD waits (D246)
│                          # change_check.py = a large change, converted, holds a row (D169, D170)
│                          # export.py, verbs_export.py = Copy for your agent and Save PDF, laid out page by page (D171, D173)
│                          # plan_export.py = Save plan as PDF: the plan that passed on one narrow page, as a business hands it (D182, D195, D199)
│                          # liftosaur.py = Copy for Liftosaur: the shown plan's training days as Liftosaur's v2 export, its
│                          # text and its /program?data= link, built here, nothing of the record but the days (D577, D578)
│                          # verbs_liftosaur.py = plan-liftosaur [--qr] and plan-liftosaur-copy SHA [--text]: the panel's
│                          # words, the code, and the link or the program text copied only while the plan still builds
│                          # it (D578, D589)
│                          # heavyset.py = the shown plan's training days as HeavySet routines, to the rules HeavySet's
│                          # developer gave for every version: no commas in names, a group letter, parameters only, m:ss rest
│                          # (D593); every exercise a line, a hold's or cardio's by sets and seconds, never reps (D609);
│                          # a routine's name 32 characters at most, cut after a whole word (D603); each plan's folder one
│                          # level deep, "/Vitruvian Plan of Dec 21 2026": HeavySet never joins two folders of one name,
│                          # so one for every plan came in again with each (D607)
│                          # verbs_heavyset.py = plan-heavyset [--qr], plan-heavyset-copy SHA and plan-heavyset-sent SHA,
│                          # which the window runs once a code is on the screen: the folder's number counts the plans sent
│                          # that day, in preferences.json, never the plans accepted (D610); one code while the plan
│                          # fits a version 20 code, else a code a day, the folder's line in the first one only: HeavySet
│                          # adds a folder where you paste and never joins two of one name, so every paste is from the top
│                          # of Routines, a later day's into the plan's folder on the folder screen (D602); Copy plan the
│                          # person's alone (D595); the steps by the owner's Apple shortcut, whose link is SHORTCUT_URL
│                          # there and nowhere else (D596); STEPS there names each tap, and the README's list is the same
│                          # words, held to them by a test (D604); with timed work the last number names the exercises to turn
│                          # Timed Exercise on for, once each, as it stays on (D609, D612); no line says a word for it before
│                          # HeavySet's help page documents one
│                          # workout_apps.py = plan-apps and plan-app-set: Export to workout app's chooser and the
│                          # app picked last, in preferences.json (D594)
│                          # qr.py = a QR code with the standard library: byte mode, level L, versions 1–40, the mask by
│                          # penalty (D579)
│                          # pdf_pages.py = the plan PDF's first pass: the content's height, so the plan prints on one page (D188, D199)
│                          # pdf_type.py = the type system both PDFs share: bundled faces, fixed palette, the mark, the rule (D185, D188, D195)
│                          # face_widths.py = the print face's widths, made by tools/print_widths.py: where a piece of a line fits (D459)
│                          # retest.py = when a value reads as old: every limit, for the display (D185)
│                          # jobs.py = what an import, an Add and a plan are doing: no overlap, a way out, no silence (D180)
│                          # reader.py = what reads a document: the default agent, or the local model; the memory warning (D499);
│                          # the reader a question named, the one its answer reads with, or nothing (D562)
│                          # launch.py = the one way an agent opens: always the agent named, omarchy-agent --agent, from the one
│                          # snapshot the words, the check and the request used; gone, nothing is sent (D565)
│                          # localmodel.py = Omarchy's local model via `omarchy models`: which one, its peak memory, running, stop
│                          # local_words.py = which local model and which computer runs it, in every question and line (D572, D573)
│                          # local_watch.py = beside a local read: the 3 GiB floor, a server gone; it never stops the model (D529)
│                          # local_offer.py = Stop the local model ›: the offer once a local read ends while the model runs, at
│                          # the floor too, and the person's click, the only stop in Vitruvian (D530)
│                          # runs.py = whether a run is still going: its request's id on a command line, an import's pid (D207)
│                          # own_runs.py = a print's own processes, noted by number and start: only they and theirs are ended (D482)
│                          # views_plan.py = the Plan tab, "Not at my gym" and "Your setup changed" (D172)
│                          # plan.py = plan-check and the accepted plans; its rules, by what they read (D179):
│                          # plan_index.py = the waist's numbers and `accounted`, plan_binding.py = what a number is,
│                          # plan_words.py = the word lists, plan_gear.py = gear, loads, limits and days
│                          # plan_intake.py = a kcal figure against the intake range (D184), one with fat to lose (D190)
│                          # plan_progression.py = a line per kind of exercise, its step's size, the top at home (D190)
│                          # plan_habits.py = a habit that repeats the days or Food (D190)
│                          # identity.py = an ID number, a phone, an email: never in the record or the brief (D192)
│                          # plan_rows.py = one plan, one way: a day's band words, a dose's parts, the gear a name doesn't say, progression's kinds (D196)
│                          # symptoms.py = a symptom in Limits is never a body part, and it stops the plan (D255)
│                          # limit_rules.py = what Limits rules out by name, and every load cap, each held to what it names (D256)
│                          # plan_flags.py = when the Plan tab asks for a rewrite: only when a plan written now would differ (D511)
│                          # verbs_ask.py = Ask your agent: `ask` opens the default agent on ask-brief.json, one terminal at a
│                          # time, in its own folder (D524, D528); ask_brief.py = ask-brief.json (D525), one read: each
│                          # metric's latest values, the rest behind the read-only verbs, Definitions in their own file (D544)
│                          # ask_history.py = a metric's days, where each came from, its Monday weeks (D525, D526)
│                          # ask_trends.py = the trends the brief quotes: the weight's pace, each tape site, each lab,
│                          # the plan's age (D525); ask_read.py = ask-values, ask-weekly, ask-change: they only read (D526)
│                          # consent.py = before an agent gets the record: Ask your agent's and Make a plan's question,
│                          # the agent by name, what it gets, who else receives it; Add a document's paragraph (D533–D535)
│                          # weekdays.py = which days Your setup trains on, if named: kept, said, held by plan-check (D537);
│                          # with none, a plan says how to handle a missed day (D545)
│                          # ask_setup.py = ask-set-days, Ask your agent's one write: the training days after the person's
│                          # yes, from its own run only; the window's line with Undo and Keep until answered (D539, D543)
│                          # agent_writes.py = who may run each verb from an agent's run: every other write the person's (D539)
│                          # one_read.py = the one-read ceiling both briefs keep: 51,200 bytes, 2,000 lines, 25,000 words
│                          # brief_fit.py = plan-brief.json in one read: compact, the oldest earlier values left out, said (D557)
│                          # agent_dates.py = an ISO date in an agent's text the window shows is refused (D551)
├── data/dictionary.json   # the 46 metrics (17 labs, D163): units, bounds, aliases, ratios
├── data/sources.json      # why each metric is tracked and its ideal's source, for Definitions (D135)
├── data/equipment.json    # the fixed equipment keys, the commercial-gym list and the body parts (D122)
├── data/liftosaur.json    # each catalog exercise as Liftosaur names it, its 218 built-in names, the migration version (D577)
├── data/heavyset.json     # each catalog exercise's plain name for HeavySet, which has no fixed list of names (D599): the
│                          # one place a name changes; the lifts, and the holds and cardio under timed (D609)
├── data/figure_ratios.json  # tooling, not shipped: the engine figure's landmarks (D80)
├── assets/vitruvian-large.png  # large option 6, the onboarding welcome (D79)
├── assets/fonts/          # the PDFs' typeface, cut to Latin, with its OFL license (D185)
├── assets/Apache-2.0.txt  # the license of md-human, the plan PDF's mark (D188)
├── preview.png            # the marketplace preview (D79); the README opens with docs/readme/hero-*.png (D463)
├── bin/vitruvian          # the CLI entry point (bash → python3 -I -B)
├── agents/skills/         # vitruvian-intake, vitruvian-coach (Make a plan: plan.json from the brief), vitruvian-rules.md
│                          # vitruvian-ask (Ask your agent: questions from ask-brief.json, D527)
├── tests/                 # unittest + oracle + scenarios + fixtures
├── tools/check.sh         # every suite and linter, in order
├── tools/mutants.py       # every engine-math mutant must fail the oracle; tools/first_failure.py stops each at its first failed assertion (dev repo only, D480)
├── tools/release.sh       # every release: the public tree on the public history, trailers, tags; never pushes (D445)
├── tools/release-snapshot.sh  # the public tree: a dev commit less tools/release-leave-out.txt, refused on any hit
│                          # of the privacy sweep in tools/release-sweep.txt (D203); --tree for release.sh; none of it ships
├── tools/release-history.txt  # every public release by version, commit and tree; release.sh records each (D445, D455)
├── tools/parallel_tests.py  # the unit suite, each module in its own process, as CI runs it (D446); the engine on any Python (D450);
│                          # CI's shards (--shard K/N) and their time projected onto GitHub (--ci-budget, D456);
│                          # check.sh's run with the shell ordered by tests/durations-shell.json (--durations, D462)
├── tools/pinned.py        # a run on the CPUs it asks for where the kernel allows them, else unpinned and said so: check.sh's CI step (D469)
├── tools/qs-left.sh       # the offscreen Quickshells and test stand-ins a run left, by the mark it gave what it started;
│                          # check.sh's last look (D469, D518)
├── tools/lint-imports.sh  # qmllint's import folder
├── tools/golden.py        # the golden capture and its diff: every engine run the suite drives (its output, its record's files),
│                          # both PDFs by word and by page, every view's shot, light and dark; a cut that moves any is wrong (D465);
│                          # it clears only a scratch folder it made, and ends only what its run started (D483)
├── tools/sample_fixture.py, tools/render.sh   # sample data; offscreen renders
├── tools/whoop_fixture.py  # a synthetic WHOOP export with WHOOP's own headers (D238); not shipped
├── tools/hae_fixture.py    # a made-up Health Auto Export JSON from the published format, and the Apple export.xml lines
│                          # for the same readings (D581); --summary, Quick Export's default (D584); --version1, the file
│                          # Vitruvian refuses; not shipped
├── tools/synthetic_pdf.py  # a synthetic PDF with a text layer (or a font map, or none): the tests' and the sample's documents (D512)
├── tools/audit_fixture.py  # the maximal audit sample, sample_fixture.py --audit: every surface at its fullest (D194);
│                          # --audit --years adds three years of every kind of value, the ask brief's ceiling (D544)
├── tools/scroll-bench.sh, tools/reference-bench.sh   # offscreen scroll and Definitions measures (D148, D149, D152)
├── tools/checkin-bench.sh  # offscreen check-in: fix a site already entered, then save (D152)
├── tools/bench-rig.sh     # what the benches share to wait on the window, never on the clock: the engine's runs noted, settled(), later() (D468)
├── tools/records-bench.sh  # offscreen Records: Remove asked in place, its timeout, Esc, Restore (D173)
├── tools/link-bench.sh     # offscreen Body: a link under a real pointer, the accent and no underline (D180)
├── tools/gear-bench.sh     # offscreen Plan at 760 px: "Don't have this" on hover and with real Tab presses (D186)
├── tools/add-bench.sh      # offscreen Add a document: its two links with real clicks (D186)
├── tools/plan-pdf-bench.sh # offscreen Plan: Save plan as PDF with a real click, the toast and the file (D182)
├── tools/plan_pdf_check.py # a real print's lines read back by place: ranges, lone words, every day and exercise in order (D185, D199)
├── tools/font_subset.sh    # rebuilds assets/fonts from the adwaita-fonts package; not shipped (D185)
├── tools/print_widths.py  # the bundled faces' widths, measured by the printing browser, into face_widths.py; not shipped (D459)
├── tools/mark_from_font.py # md-human's outline read from the installed Nerd Font, for pdf_type.MARK_PATH; not shipped (D188)
├── tools/wrap-bench.sh     # offscreen, 760 px: no line ends on a number whose unit starts the next (D183)
├── tools/journey-bench.sh  # offscreen: one journey through the real window with real clicks and keys (D187);
│                          # rig.spawn() starts tests/standin_agent.py where a click would open the agent (D206);
│                          # a number waits, then until the window settles, never a fixed time alone (D461)
├── tools/journey-layout.js # rig.layout(): the layout rules measured on what is painted; tests/test_layout.py (D194)
├── tools/ipc-bench.sh      # offscreen: the bar's screenshot aids (its IpcHandler) called as live_shots.sh calls them, every page's
│                          # picture, the record unchanged; tools/ipc-rig/ stands in for KeyboardPanel and PopupCard (D500)
├── tools/live_shots.sh     # the owner's live shots of the installed plugin through its IPC, into ~/Work/vitruvian-design/live;
│                          # never run by a test or a round; not shipped (D500); tools/live_place.py reads Hyprland's JSON
│                          # for it: a free workspace, the window, a popup's box, the centered place (D513)
├── tools/every-view.sh     # offscreen: every view of four synthetic people (first-run, mid-journey, near-ideal, ask-days) at
│                          # 1100 and 760 px, through ipc-bench.sh, the local model a stand-in short of memory (D501); ask-days
│                          # dark and light, its questions and Undo through journey-bench.sh (D538, D539); Add's drop area,
│                          # several files asked about at once, Records' import lines and a Summary imported (round 78)
│                          # the chooser, with and without Last used, and HeavySet's panel, one code and a code a day (round 80),
│                          # and its first-time view with the shortcut's code (round 80b)
├── tools/figure_from_ideal.py  # the engine figure as SVG, for a later "you vs ideal" (D80)
├── tools/readme_hero.py   # the README's hero, light and dark: the figure in each ink, every line on its baseline (D463)
├── tools/plan-bench/      # not shipped: people, headless runs, scorer, judge, cause labels, adversarial set; work stays under ~/.local/state (D177)
├── lint/                  # hand-written qmllint stubs
└── docs/                  # decisions, card contract, preflight, build report; readme/ = the README's
                           # screenshots, from the sample, never installed (D210); heavyset-steps.png is the owner's
                           # iPhone with the sample's plan, made outside the repo (D605, D608), heavyset-timed.png its
                           # Timed Exercise switch with a test's farmer carry (D613); demo.gif is today's
                           # window, its header and Plan's buttons counted by a test (D608)
```

## Commands

```bash
tools/check.sh             # all of the below, in order (MUTANTS=0 skips the slow step; MUTANTS_SINCE=<commit> runs the changed files' mutants)
                           # its CI step's HOME stands outside every temporary folder, a run the kernel refuses its CPUs runs unpinned,
                           # and its last look ends, and fails on, an offscreen Quickshell or a test's stand-in it left (D469, D518)
                           # the suite a process per module, JOBS (8) at a time, with the shell, at a short data folder (D462)
                           # with the shell, every layout module again at a long data folder (D454, D462)
                           # CI's command on 4 CPUs, both Pythons side by side: 3.12 from uv, its engine on 3.12.3 (D450);
                           # fails when a shard, projected onto GitHub, passes half its timeout (D456)
uvx ruff@0.16.6 check python/ tests/ tools/ && uvx ruff@0.16.6 format --check python/ tests/ tools/
(cd tests && VITRUVIAN_HOME=$(mktemp -d)/home PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s . -t .)
python3 -B tools/mutants.py [--since COMMIT] [NAME …]   # all, or only the mutants whose target file changed (dev repo only, D480)
/usr/lib/qt6/bin/qmllint -I "$(tools/lint-imports.sh)" qml/*.qml qml/views/*.qml   # MaxWarnings=0
for f in qml/*.qml qml/views/*.qml; do /usr/lib/qt6/bin/qmlformat "$f" | cmp -s - "$f" || echo "needs formatting: $f"; done
omarchy plugin validate .
python3 -B tools/parallel_tests.py [--jobs N] [--durations FILE] [--engine-python PY] [--shard K/N | --ci-budget] [--list]  # the suite as CI runs it: a process per module, N at a time (D446); the engine on PY, not /usr/bin/python3 (D450); one of CI's shards, or every shard projected onto GitHub (D456)
python3 -B tools/golden.py capture OUT [--at COMMIT] [--part suite|pdf|shots]... [--no-shell] [--scratch DIR] [MODULE ...]   # what a tree prints, writes and paints (D465); DIR new, or an earlier capture's (D483)
python3 -B tools/golden.py diff BEFORE AFTER [--fields FILE]   # identical, or only fields a card lost: exit 0
tools/release.sh --dry-run # lists exactly the runtime files
tools/release.sh [--stage] PUBLIC                  # a release on PUBLIC, a clone of the public repo; local only (D445)
tools/release-snapshot.sh COMMIT OUTDIR | --tree TREEISH OUTDIR  # the public tree, after the privacy sweep (D203)
python3 -B tools/sample_fixture.py OUT [--review|--estimate|--overflow|--audit [--years]] [--cut|--near] [--days]   # a synthetic sample folder dated today (D54, D194, D501, D539, D544)
tools/render.sh VIEW DATA OUT.png [units]          # one window view, offscreen, nothing installed (D26)
python3 -B tools/readme_hero.py [--any-font] OUT | --check | --strip IN OUT   # the README's hero: needs Inter; --check compares pixels (D463)
tools/scroll-bench.sh VIEW DATA                     # px per notch and swipe, frame time, offscreen (D148)
tools/reference-bench.sh DATA [WIDTH]               # Definitions: collapsed height, a name's click, Back, columns (D149, D152)
tools/checkin-bench.sh DATA [fix|fitness|start|layout|buttons|failed]   # the check-in with real keys: reopen, Previous, Fitness tests ›, Start check-in, arrow keys (D152, D155–D157)
tools/records-bench.sh DATA [SHOT.png]              # Records' Remove with real clicks: the question, 5 s, Esc, Yes, Restore (D173)
tools/link-bench.sh DATA [SHOT.png]                 # a link under a real pointer: the height and a metric's name (D180)
tools/gear-bench.sh DATA [SHOT]                     # "Don't have this" under a real pointer and real Tab presses, nothing shifting (D186)
tools/add-bench.sh DATA [SHOT]                      # Add a document's links: both exports' steps, Definitions at Labs, Back (D186, D198)
tools/plan-pdf-bench.sh DATA                        # Save plan as PDF with a real click, then a real print's lines (D182, D185)
tools/wrap-bench.sh VIEW DATA [WIDTH]               # a number and its unit, or a range's ends, never split across a line, 760 px by default (D183, D185)
tools/journey-bench.sh DATA VIEW JOURNEY.js [WIDTH] # any journey through the window, real clicks and keys; tests/test_seamless.py (D187)
                                                    # a number step settles: no engine run in flight, no card due (D461)
                                                    # a step calling rig.layout("tag") measures the view's layout rules (D194)
                                                    # THEME=light paints the light fixture theme (round 70)
tools/ipc-bench.sh DATA [OUT [WIDTH [HEIGHT]]]      # the bar's screenshot aids offscreen: each IPC function's page, the menu's rows,
                                                    # status, and the record unchanged; with OUT a picture of each (D500)
tools/every-view.sh OUT                             # every view, four people, two widths, two light, into OUT/<person>-<width>/ (D501)
tools/sample-mode.sh on|review|estimate|overflow|off   # point the installed bar at a fresh sample, or back (D87, D136)
tools/audit-shots.sh [OUT]                         # live shots of only the plugin into docs/audit/<date>/ (D87)
bin/vitruvian --data DIR plan-brief | profile-save JSON | plan-check   # the Make a plan verbs (D121–D124)
bin/vitruvian --data DIR ask-brief | ask-values M | ask-weekly M | ask-change M --from DATE   # Ask your agent's (D525, D526)
python3 -B tools/plan_pack.py WORK OUT [--report]  # the plan review pack: six people through the real Make a plan
PLAN_BENCH_SRC=$PWD python3 -B tools/plan-bench/adversarial/run.py  # the adversarial plans through plan-check (D177, D186)
```

## The engine and the card contract

The Iron Rule: Python computes, QML paints. `bin/vitruvian card` prints
everything the bar, the hover card and the window show; the QML never adds,
rounds, compares against a threshold or formats a number or a date. The
authoritative field list is `docs/card-contract.md`.

Change the contract only with a schema bump, and change that file, the engine
tests, the oracle (`tests/oracle_vitruvian.py`) and the QML in the same commit.
The oracle recomputes with its own code and imports nothing from the engine;
`tools/mutants.py` (dev repo only, D480) proves it catches one-defect engines. Add a mutant for every
new rule, and its test's module to `ORACLE_SUITES` there: a mutant meets only the
suites that list holds, and a kill counts only when its suite passes on the engine
as it is (D467). A test must fail on its mutant, not raise.

## Atomic commits (non-negotiable)

- One logical change per commit. Never mix a fix, a feature, a refactor,
  formatting, or docs in one commit.
- Conventional Commits: `<type>(<scope>): <short summary>`, imperative,
  lowercase, no period, max 72 chars. Types: `feat`, `fix`, `test`,
  `refactor`, `chore`, `docs`, `perf`, `style`, `ci`.
- Commit only what the change needs (name paths; never `git add -A`). Never
  commit caches (`.ruff_cache/`, `__pycache__/`).
- A commit must leave every suite green and the tree installable.

## Complexity budget

- Small pure functions with early returns. Past three levels of nesting,
  extract a helper.
- A file that is hard to skim is too big: extract a module.
- No clever one-liners.

## Readability and comments

- Comments are WHY-only: one-line file headers; inline comments only where the
  reason isn't obvious.
- Name things after the domain (`fat_to_lose_kg`, `allowable_cm`), not the mechanism.

## Language rules

- **QML**: 4 spaces, `qmlformat`-clean, `import qs.Commons as Commons` and
  colors as `Commons.Color.*` (Qt 6.12 has its own `Color`).
- **Python**: stdlib only, `ruff`-clean, run by the system `/usr/bin/python3`
  with `-I -B`.

## Data safety

- Every file is written atomically (a temp file in the same folder, then
  `os.replace`), folder 0700, files 0600, `umask 077`. An agent-written file
  is re-chmodded to 0600 when the engine reads it.
- Read verbs (`card`, `report`, `readers`, `agent-test status`,
  `open-folder`, `agent-step`, `ask-values`, `ask-weekly`, `ask-change`, `ask-confirm`, `coach-confirm`, `add-ask-check`,
  `plan-liftosaur`, `plan-liftosaur-copy`, `plan-heavyset`, `plan-heavyset-copy`, `plan-apps`) never create the
  folder.
- `delete-all --confirm delete` removes only Vitruvian's own files, then the
  folder if it is empty.

## Changelog

`CHANGELOG.md` records what changes for the user, newest first, one
`## <version>` entry per release. Its top entry must be `manifest.json`'s
`version`: `tools/release.sh` and `tools/release-snapshot.sh` refuse a release where they differ.

## Releases

Two repos, forward only (§2, §13): this dev tree (`omarchy-vitruvian-health-dev`,
private, with its full history) and the public repo (`omarchy-vitruvian-health`).
The public tree is this tree less what `tools/release-leave-out.txt` names (each line
with its reason), made only when the privacy sweep in `tools/release-sweep.txt` finds
nothing (D203). v0.1.0 began the public repo as one commit of it (`tools/release-snapshot.sh
COMMIT OUTDIR`). Every later release is `tools/release.sh PUBLIC` on a clone of the public repo:
it refuses unless that clone holds exactly what the last release left (the Public-Tree trailer of
its HEAD, or for v0.1.0 the commit and tree `tools/release-history.txt` records), puts the new public
tree in its place, commits it on the last with Dev-Commit, Dev-Tree and Public-Tree trailers, so
`omarchy plugin update`, a fast-forward, takes it (D317), and tags v<version> in both repos (D445).
Then it records the release, its public commit and tree, in `tools/release-history.txt`, committed on
the tagged dev commit; a version recorded already is refused (D455).
The leave-out list, the sweep, the history, `docs/decisions.md` and the release tools stay here, so a
`D<n>` tag in the public repo names a decision recorded here.
`tools/release.sh --dry-run` lists the runtime files, which every install loads. Nothing here pushes.

## Definition of done

- [ ] One commit per logical change, Conventional Commits, suites green.
- [ ] `ruff`, the Python suite, the mutation run, `qmllint` (0 warnings),
      `qmlformat` and `omarchy plugin validate .` all pass.
- [ ] No new warnings, no dead imports, no widened suppressions.
