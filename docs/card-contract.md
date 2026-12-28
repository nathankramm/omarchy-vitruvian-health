# The card contract (schema 131)

Schema 131 (2026-12-27, round 80h, D609, D610): every exercise of a training day is a line of `plan-heavyset`'s `text`
and `codes`, timed work too: a hold or carry "A. Plank, 3 sets, 30 seconds, 1:00 rest", intervals a set a round with the
easy piece as the rest, steady cardio "B. Rowing, 1 set, 1800 seconds". With timed work its `steps` end on one more line
with no number, naming each timed exercise once: the Timed Exercise switch to turn on in HeavySet (since round 80i the
next number, before where the plan is). `left_out` names only
what the lines can't hold: form cues, gear, weights, each day's time, a hold's seconds in reserve, steady cardio's pace
and the bad-weather swaps, each only when the plan has it. `no_lifts` is gone: a plan the window offers always has a
line. The number in the plan's folder counts the plans sent to HeavySet that day, no longer the plans accepted: the new
`plan-heavyset-sent SHA`, the person's alone, which the window runs once the panel shows a code, and
`plan-heavyset-copy` keep each in `preferences.json` as `heavyset_sent`, `{day, plans}`, one day's at a time.

Schema 130 (2026-12-23, round 80b, D596): `plan-heavyset` leads with the owner's Apple shortcut, Send to HeavySet.
`steps` are its steps, for a code a day the first naming the first code's day; the new `no_shortcut` is the quiet line
for the Camera alone. With `--qr` it gains `setup`, the first-time view in the panel's place: `{link, line, url, code,
allow, privacy, back}`, `url` the shortcut's page on iCloud and `code` its own `{label, modules, runs}`. The window
paints one code at a time. `plan-apps`' HeavySet `line` says the shortcut.

Not a schema change (2026-12-23, round 80d, D602, D603): of `plan-heavyset`'s `codes`, a code a day names the plan's
folder in the first one only, and the last of its `steps` names that folder. `text`, what Copy plan copies, names it for
every routine, since it is pasted once. A routine's name is 32 characters at most: "Vitruvian", the day, and the whole
words of its title that fit.

Not a schema change (2026-12-23, round 80e, D604): `plan-heavyset`'s `steps` name every tap on the iPhone, numbered, and
end on a line with no number, where the plan is. One code has four numbered steps; a code a day has a fifth, for each
next day's code.

Not a schema change (2026-12-25, round 80g, D607): the plan's folder in `plan-heavyset`'s `text`, `codes` and `steps` is
one level deep, "/Vitruvian Plan of Dec 21 2026" in the text and "Vitruvian Plan of Dec 21 2026" in the steps; a second
plan of that day (since schema 131, a second one sent) is "Vitruvian Plan 2 of Dec 21 2026".

Not a schema change (2026-12-28, round 80i, D612): with timed work, `plan-heavyset`'s `steps` have one more number, 5 for
one code and 6 for a code a day: the Timed Exercise switch, for each timed exercise new to that HeavySet, where it is and
what the exercise's line shows until it is on. The line with no number, where the plan is, ends the steps again. `text` and
`codes` are as they were.

Schema 129 (2026-12-21, round 80, D593–D595): `plan.liftosaur_link` is now `plan.workout_link`, "Export to workout
app ›", under the same rule: beside Save plan as PDF under a plan that passed, "" with none, with a plan whose doses are
in its own words and when Your setup's units changed since the plan was written. Its click runs the new read verb
`plan-apps`, the chooser's words: `{ok, title, lead, rows, last_used, note, back, close}`, each row `{app, name,
line, quiet, last}` in one fixed order, Liftosaur then HeavySet, `last` true only on the app picked last (none before
the first pick). Picking a row runs `plan-app-set liftosaur|heavyset`, the person's alone, which keeps the pick in
`preferences.json` as `workout_app`, then the app's own read verb: `plan-liftosaur --qr`, unchanged, or the new
`plan-heavyset --qr`, `{ok, title, lead, text, sha, steps, another_way, upgrade, privacy, left_out, kept, no_lifts,
copy, close, previous, next, previous_name, next_name, codes, too_long}`: `text` the plan's lifts as HeavySet routines,
one a training day, `codes` the codes to scan, each `{label, modules, runs}`, one with no label while the whole text fits
a version 20 code, else one a day labeled "Day 1 of 4", and `left_out` the one line naming what HeavySet can't hold.
Copy plan runs `plan-heavyset-copy SHA`, the person's alone, through the same clipboard call as Copy link. Each panel's
`‹ Workout apps` (the chooser's `back`) returns to the chooser.

Schema 128 (2026-12-20, round 79, D591): Add a document lists no folder (item 111, the owner's decision). `recent-docs`
is gone, and with it the Downloads list, its "Added Nov 11" and Show all files: the drop area and Choose files… are the
way in. `readers`, the one verb the page runs, gains what `recent-docs` gave Choose files…: `picker`, `no_picker` and
`picker_failed`, as schema 126 has them. An import run no longer keeps its file's `size` or the zip it was found in
(`within`): only the list read them. Restore from a backup still looks in Downloads, as XDG names it.

Not a schema change (2026-12-20, round 79, D591): each export's last step names its view's own way in, never a list.
`onboarding.add_exports` ends "Drop export.zip on this window, or choose it with Choose files… above.", and
`onboarding.exports` "Drop export.zip on this window, or Add the file below.", after onboarding's button, now "Add the
file" (it opens Add a document).

Schema 127 (2026-12-20, round 78, D589): Copy for Liftosaur sends the training days only. The program's week no longer
carries the plan's progression and habits as its description, so `text` and `link` hold the days alone (the README
sample's link 2,499 characters before, 1,971 now). `plan-liftosaur` gains `kept`, "Your progression and habits stay in
Vitruvian; Liftosaur gets the training days.", said once; `copy_text`, "Copy program text", a button beside Copy link;
`web`, the line under the steps that says how the text reaches Liftosaur's web editor and the phone ("Or, with a free
Liftosaur account: open liftosaur.com/planner on a computer, choose Full Program, paste the program text over what is
there, and choose Add this program to your account. It appears in Liftosaur on your phone."); and `customs_text`, ""
or the exercise of the person's own the text can't bring ("The program text can't bring Floor Press: add it in
Liftosaur as an exercise of your own first."). `plan-liftosaur-copy SHA --text` copies `text` through the same
`wl-copy --sensitive` and the same check of `sha`, and both forms say `said`, "Copied the link." or "Copied the
program text.", which the window paints in place of its own "Copied". The link's format is unchanged. From an agent's
run (a command carrying "Vitruvian request <id>."), `plan-liftosaur-copy` and `export-copy` are refused, "Only you can do
this, in Vitruvian's window. Your agent can't.", and nothing reaches the clipboard (D590, the marketplace review of
#18936).

Schema 126 (2026-12-20, round 78, D588): Add a document has a drop area with Choose files…, Omarchy's own file picker,
and asks one question for several files. `recent-docs` lists five health files at most (`docs`), under `title` "Recent
in ~/Downloads"; it has no `none`, and where the folder isn't there or holds no health file, `docs` and `others` are
both empty and the window shows no list. The folder is `XDG_DOWNLOAD_DIR` when the session sets it, then
user-dirs.dirs, as before. It gains `picker`, the command Choose files… runs:
`["/usr/share/omarchy/bin/omarchy-file-select","--title","Choose files to add","--multiple"]` (found on PATH, then where Omarchy keeps its commands; under a test only in
`VITRUVIAN_AGENT_BIN`), or `[]` with none; `no_picker`, "This computer has no file picker. Drop the files on this window
instead.", and `picker_failed`, "The file picker didn't open. Drop the files on this window instead.", which the window
says when it exits with neither a file nor nothing picked. `add-ask` with several files asks once: `title` "Add 3
files?" or "Add 2 of 3 files?", `button` "Add", `files` `[{"name":"lab.pdf","goes":"goes to your agent (Claude)"},
{"name":"export.zip","goes":"read on this computer"},{"name":"notes.docx","goes":"not added: Vitruvian can't read that
file type"}]` (a document the local model reads "read by the local model (Qwen3 30B) on this computer"), and `paths`,
the files its answer adds, the export first; nothing goes before Add. With none that can be added, it is refused with
`add-many`'s "Not added: …". `add-ask` and `add-many` take ten files at a time; the rest are "not added: ten files at a
time: add it after these".

Schema 125 (2026-12-20, round 78, D587): every notice stays until the person closes it with ×, acts on it, or a newer
one takes its place; nothing ends one on a timer (item 103: a refusal went before it was read). `activity` gains `id`
and `good`. A finished job's result, the import's, the document's (or that the agent didn't answer, or the local model
stopped), or that the plan is ready, is no longer said only for two minutes: the newest one the person hasn't closed
stays, its `id` the event that said it, `"<file>@<microseconds it was written>"` ("status.json@1734700000123456"),
`""` while a job runs; `good` is false for a refused file or an agent that didn't answer. New `job_notice_id`, the same
for `job_notice`, which no longer ends a week on, only at the next import or document or ×; `""` with no notice. The
"Added 7 values …" banner (`intake`) no longer ends a week on either: × (`intake-dismiss`) or the next import or
document. New verb `notice-close <id>`, the person's ×, keeps the id in `notices.json` (the last 20) so that event
isn't said again; the next import or document writes its file anew, a new notice. An agent's run can't run it.

Schema 124 (2026-12-20, round 78, D586): Records says what each import did. A source's `text` dates its last import
that brought a value, kept or waiting to be checked ("Health Auto Export · last import Dec 20"); a file not imported,
or one that brought nothing new, never dates it, and with no such import the line is "Health Auto Export · nothing
imported yet". Each of `runs[]` gains `why` and `days`. A "Not imported" run's `why` says why in a few words ("Summarize
Data was on", "too big", "Version 1"), from the words its refusal starts with, those of earlier versions too; its
`remove` is true and `remove_ask` "Remove this line?", and `undo` with its id deletes its `imports/<run id>.json` and
nothing else (`{"ok":true,"undone":0,"forgotten":1}`). Every other run's `days` is "From Sep 30 to Oct 29, 30 days"
("On Oct 21" for one day): the days its file held a value on, new or already in the record, which `imports/<run
id>.json` now keeps as `days` `{first, last, count}`, or for a run whose file kept none, the days of the values it
brought; `""` with none. The window paints `why` under the run's line, and `days` under that.

Schema 123 (2026-12-19, round 77, D583): Make a plan when nothing has changed since the plan was written asks before it
replaces the plan. `coach`'s and `coach-confirm`'s answer for a plan on file that answers this very brief
(`"current":true`, `text` "Nothing has changed since your plan was written.") gains `confirm`, a question as
`coach-confirm`'s is, and loses `link`: `{"job":"current","title":"Nothing has changed since your plan was
written.","details":"Write a new plan anyway? It replaces the one you have now.","text":"…","go":"Write a new
plan","cancel":"Keep this plan","seconds":60}`. The window paints it in the box under the header, with Make a plan
shown as selected. Write a new plan goes on as Rewrite plan › does (`coach-confirm --rewrite`, Make a plan's own
question next); Keep this plan, Esc, closing the window, a minute without a click and Your setup changing close it and
change nothing. Enter takes Write a new plan, and a held Enter or Esc answers one question only. Rewrite plan ›
elsewhere is unchanged.

Without a schema change (2026-12-19, round 77, D581, D582): Health Auto Export's JSON is read natively. `add` hands a
file, loose or in a zip, whose first bytes are the app's (`{"data":{` and one of its arrays), whatever its name, to the
new verb `import-health-auto-export`, which reads Version 2 with Summarize Data off by Apple Health's own rules and
under its keys, its entries `"source":"health_auto_export"`, and refuses a summarized file, Version 1 or another shape
in one line (`status.json` `failed`, the line as its message). `recent-docs` lists such a JSON among the health files
and marks it Added once read; `onboarding.exports` and `onboarding.add_exports` gain its row second, "iPhone: Health
Auto Export (JSON)"; Records names its runs "Health Auto Export"; `reference` names it in `comes_from` where it brings
a value.

Schema 122 (2026-12-18, round 76): `plan.liftosaur_link` is new: "Copy for Liftosaur" beside Save plan as PDF under a
plan that passed, "" with none, with a plan whose doses are in its own words (no numbers to write sets from), and when
Your setup's units changed since the plan was written. Painted as a button; its click runs the new read verb
`plan-liftosaur --qr`, which builds the shown plan's training days as a Liftosaur program on this computer and says
`{ok, title, lead, text, customs, link, sha, steps, android, iphone, privacy, copy, close, qr, too_long}`: `text` the
program exactly as Liftosaur's editor shows it, `link` the `https://www.liftosaur.com/program?data=` link that carries
it whole, `qr` `{modules, runs}` (each run `[x, y, width]` in modules, the quiet zone counted) or null when the link is
too long for a code, and then `too_long` says so. The window paints every word as given. Copy link runs
`plan-liftosaur-copy SHA` with the `sha` it was shown: the link goes on the clipboard through `wl-copy --sensitive`
only while the plan still builds that same link, and otherwise nothing is copied and it says why. Neither verb writes
the record or sends anything anywhere.

Schema 121 (2026-12-18, round 76, item 13): `plan.sessions[].exercises[].cue` is new, the one short line the agent
wrote on how to do the exercise well ("brace, then sit down between your heels, chest up"), as it wrote it, and ""
when it wrote none: Vitruvian never writes one. The tab paints it first on the exercise's gray line, before its
workaround and the gear it names, and the plan PDF first under the exercise. plan-check reads a plan's `cue` as it
reads the exercise's other lines (one line of 80 characters or fewer, never a link or a command, and held to the same
words, numbers, gear, Limits, depth, side and effort rules), and a plan without one passes as before.

Schema 120 (2026-12-16, round 75, D572, D573, the marketplace review of 0.1.20): a question that names the local model
names which model and the computer that runs it, and its answer opens that one or nothing. Omarchy names the two in one
id, "recipe" for this computer and "host/recipe" for a paired one. `ask-confirm`'s and `coach-confirm`'s `confirm`
gains `how`, the flags its go-ahead passes (`["--agent","claude"]`, or `["--agent","local","--local-model","den/
qwen3-30b-a3b"]`); `ask`, `coach`, `agent-test` and every Add with `--reader` take `--local-model`, always with the
local model and never with another agent. When the model or the computer isn't the one that would open now, the verb
reads, writes and opens nothing and answers `{"ok":false,"error":"The local model changed since Vitruvian asked, so
nothing was sent. Ask again.","ask_again":true}`, and the window asks again about the one it is now.
`onboarding.agent_line` (the agent step's sentence, "" with no agent set) and `onboarding.agent_how` (Test it's flags;
`[]` for the local model, which the step asks the new verb `agent-step` about) are new, and `onboarding.agent_name` is
gone. `request.json`, `ask.json` and `agent-test.json` keep `local_model`. `local_model` (the card's) names the model
and this computer, and never shows for a paired computer's.

Schema 119 (2026-12-16, round 74, D565, the marketplace review of 0.1.19): the agent Vitruvian names is the agent it
opens. A run reads the default agent once, and every launch passes it by name: `omarchy-agent --agent <line> --prompt …`
(with `--local-model <model>` for Omarchy's local model), never `omarchy-agent-prompt`, which looks the default up again
as it opens. Every verb that opens one (`add`, `add-text`, `add-many`, `coach`, `ask`, `agent-test`) returns
`agent_name`, the agent opened as the window says it ("Claude", "the local model"), and keeps its line as `agent` in
`request.json`, `ask.json` or `agent-test.json`: `activity`, `coach`, `plan` and a second Ask name that one, whatever the
default is by then, and the default only where the file kept none (an earlier version's). `onboarding.agent_testing` is
new, Test it's button while it waits: "Testing Claude…" ("Testing your agent…" with none set). An agent that can't be
opened now is refused and nothing is sent, never to another in its place: "Claude isn't installed, so nothing was sent.
Pick another agent.", "Omarchy can't open Claude, so nothing was sent. Pick another agent." and "The local model isn't
set up on this computer, so nothing was sent. Pick another agent." (each with `pick`); "This version of Omarchy can't
open an agent by name, so nothing was sent. Update Omarchy, then try again." (without). Under a test the agents and
`omarchy-agent` are looked up only in `VITRUVIAN_AGENT_BIN`, and with none named every agent counts as there.

Schema 118 (2026-12-14, round 72, D552): `health.daily_newest` is new, the line under the Daily heading when Daily has
rows and none has a reading in the last 30 days (every row's `mean30` is "No data in 30 days"): `{"text":"Newest data
is from Nov 11.","link":"Add ›"}`, the newest day among the Daily rows' readings in the app's date style, the link
opening Add a document; null when any row has a 30-day average, and with no daily data at all (the section's empty
line stays).

Round 72 (2026-12-14, D550), schema unchanged: a notice about one import or document ends on its own. `intake` is null
a week after its `at` (one whose `at` can't be read ends as before), and an import's run removes `intake.json` when it
starts, as the next document's Add does. `job_notice`'s quiet Add ("Your agent didn't answer about …") and a local read's
`ended` are said for a week after `request.json` and only until an import is written after it; a failed import's message
for a week after `status.json` and only until a document's Add after it. The document's Records line keeps Remove.

Schema 117 (2026-12-13, round 70, D539): `setup_change` is new, the line saying Ask your agent changed Your setup's
training days after the person's yes, with Undo and Keep, on every tab: `{title, details, text, undo, keep}` while the
change stands, until Undo, Keep, the person's own save of Your setup, or a plan passing after it. While it shows, the
Plan tab's "Your setup changed" (`plan.setup_changed`, or `plan.failed` for a plan that fails the check under the new
days) has `link` "": the line's agent writes the new plan, and nothing asks twice. Every verb that writes the record,
Your setup or the settings is the person's: from an agent's run (one under "Vitruvian request <id>.") it answers "Only
you can do this, in Vitruvian's window. Your agent can't." and changes nothing (`agent_writes.py` lists each verb's
callers).

Schema 116 (2026-12-13, round 70, D538): every line that needs the person to choose is one prompt, a box in the
theme's accent under the header with its first words in bold and real buttons. `local_model` gains `title` (its first
sentence, in bold) and `details` (the rest); `text` stays the whole, and `link` is the button's word, "Stop the local
model". `ask-confirm`, `coach-confirm`, `add-ask` and `memory_ask` gain the same `title` and `details`; their `go` is
"Ask" or "Make a plan". Enter takes the go-ahead and Esc cancels while Ask's, Make a plan's or a drop's question is open.

Schema 115 (2026-12-13, round 70, D537): Your setup can name which days it trains on. `plan.setup.weekdays` lists the
seven days (`{"id":"mon","label":"Mon"}`, …, Monday first), `plan.setup.values.weekdays` the ids saved, in the week's
order (`[]` with none), and `plan.setup.labels` gains `weekdays` ("Which days"), `weekdays_open` ("Which days ›") and
`weekdays_clear` ("Clear"): the form shows the link until days are set or it is opened, never asking for them.
`profile-save` takes `weekdays` (as many as `days_per_week`, each once, or none; refused as "Which days must name 3
days, as many as Days per week, or none."), and `profile_line` says them: "4 days a week, Monday to Thursday". A plan's
session may open with its weekday ("Monday: upper body"); its `day` is then that day ("Monday"). With none set, the
setup, its `setup_id`, the brief and its `brief_id` are as before.

Schema 114 (2026-12-12, round 68, D530): `local_model` is new, the window's offer to stop the local model once a local
read has ended while the model still runs, and at the memory floor: `{"text":"The local model is still running and
holding about 20 GB of memory. If you stop it, it stops for every app that uses it.","link":"Stop the local model
›","action":"local-model-stop","attention":false}`, or null. Vitruvian never stops the model on its own (D529): the
link's verb, run by the window at the person's click, is the only stop. While the floor's offer shows, `job_notice` is
"" (the offer says it).

Schema 113 (2026-12-12, round 66, D523): `plan.checked`'s two claims are set apart by "; " in place of " · ": "Checked by
Vitruvian: each exercise's equipment is in your setup; the calorie and protein figures stated are in your ranges" ("…;
the protein figures stated are in your range"), and the Plan tab paints it as one wrapped text, so no line break drops
what parts them. The claims and the lines with one claim are unchanged.

Schema 112 (2026-12-11, round 65, D517): the hover's Weight row has a `note`, "7-day average" ("7-day average (3
days)" short of a full week) when its value is one, as Body's row names it, else ""; and every date in `quick`'s
notes and lines is joined to its day, its year and the word that leads it in ("on", "from", "since", "due") by
no-break spaces, so the narrow name column never leaves "10" alone under "on Dec". Every other part of the card keeps
its spaces.

Schema 111 (2026-12-11, round 65, D516): a Records line's `days`, past three other days, names their range and how
many days the values are from, "From May 2 to Oct 14, 166 days", in place of three named and "and 162 more days"; up
to three other days are each named as before ("Also from Jun 2 and Mar 3").

Schema 110 (2026-12-11, round 65, D514): a `health.daily` row with no reading in 30 days has `mean30` "No data in
30 days" in place of "—": the row says why it has no average, and its date stays the newest reading's. The brief's
`mean_30_days` is still null for it.

Schema 109 (2026-12-11, round 65, D511; the owner: "a prompt shows only when acting on it would change something";
retires schema 55's `index_id` line): `plan.setup_changed` carries "Your numbers changed" no longer. Besides "Your setup
changed" and "Your units changed" it carries one sentence naming what moved since the plan, its link "Rewrite plan ›":
a cut that starts or ends ("You reached your ideal waist: this plan still has a cut"), a hold, a doctor line or the
kidney cap that appears or clears ("Since this plan, your eGFR is under 60, which caps your protein"), a site that
joins or leaves the focus by more than its own measuring error, the waist moved 1 in (2.5 cm) or more ("Your waist
moved 1.2 in since this plan"), the 7-day average weight moved 5% or more. A weigh-in, a night's sleep, a removed entry
or days passing alone flag nothing (a birthday at 18 does). Under such a sentence `plan.checked` keeps its line while
the plan passes the re-check; `plan.not_checked` names nothing for it. A stated calorie or protein figure outside
today's range drops that piece: "Checked by Vitruvian: each exercise's equipment is in your setup". A plan that no
longer passes shows nothing of itself, as before; its `setup_changed.text` names why: the sentence and "Your plan
doesn't pass Vitruvian's check now.", else "Your plan doesn't pass Vitruvian's check with your numbers now." or "Your
plan doesn't pass this version of Vitruvian's check.". `reference.terms` gains the row "Rewrite plan: …", each
trigger and its size, with its evidence. A plan accepted now saves no `index_id` and keeps the doctor lines it was
written under (`gates`), as before.

Schema 108 (2026-12-11, round 64; the owner: "i don't like the dates = often"): a date like 03/04/2026 is read by the
document's own one-way dates, then its agent's `date_order` in the proposal, then the computer's locale (the request's
`date_order`, set when Add starts), then Units, and asked only when the document's own dates or its agent disagree.
Every Records line gains `days`: "Also from Jun 2 and Mar 3", the other days its saved values are from, newest first,
three named and then "and 2 more days" (schema 111: past three, the range); "" when they share one day. A waiting line's `days` names its saved values'
other days; each value that waits says its own date beneath.

Schema 107 (2026-12-11, round 64; the owner: "just flagged show up"; retires the Review tab and screen, amends schema
102): a value waits only for its own warning, on its document's Records line. `review` is now `held`, its `id`,
`document`, `ok`, `error_text`, `notes` and `rows` as before, `source` the health export a held import's days came from
("" for a document), and `keep_all`, "Keep all" when two or more of its values can be kept as they read, else "".
`date_ask` is set only while a value waits for the date question, its `text` "This document writes dates like
11/05/2026. Which is it?" with its two `choices`; `chosen` is gone. Each row gains `value` (what the line shows, the
converted value or as written) and `date_waits` (true when only the date question holds it); `clean` is gone, as are
`empty`, `empty_text`, `count`, `all_label`, `discard_ask` and `discard_done`. The Records line flag `review` is now
`waiting`, and that line gains `view`, "View ›" when Vitruvian keeps the document's copy, else "" (a typed note, a zip);
its `what` reads "12 saved, 1 to check", "1 to check", or "Not read" when the reply couldn't be read. `dropdown.review`
is now `dropdown.held`, "1 value to check ›", and the hover card's line "1 value to check". `start_view` is `records`
while a value waits. `intake.text` ends " · 1 to check" while values wait; with none saved it is "1 value from
labs.pdf to check", or "Nothing Vitruvian tracks was found in labs.pdf." for a reply with no values, with `undo` and
`ask` "". The coach nudge reads "1 value to check isn't in this plan" ("6 values to check aren't in this plan") with
"Records ›" and `records`. New verbs: `drop <proposal-id> <row>...` (✗: never saved; the window only) and `view-doc
<proposal-id>` (View ›: opens the stored copy with the computer's own viewer; with `VITRUVIAN_HOME` set it only names
it). `discard` is gone: dropping every value that waits ends the document as Discard did. `approve`'s `--all` keeps
every listed value that can be kept as it reads.

Schema 106 (2026-12-11, round 64; the owner: "we trust the agents", "just flagged show up"; retires schema 101's
risky reads): a photo, a scan or the local model's read saves every value that passes every check, as any document
does. `review.risky` is gone, `request.json` no longer carries `risky`, and `date-order`'s `ready` lists the rows the
answer readied whatever read them. A value waits only for its own warning.

Schema 105 (2026-12-10, round 63, amends D375's wording): `plan.read_yourself` is plain sentences. The person's words
lead, each sentence of Limits as written: "You wrote: Bad right knee; No running. Vitruvian refused any plan it read going
against these; check that nothing in this one does." Then each hold in a sentence of its own, why and what the plan
holds back, then what to check: "Because your weight is down more than 5% in 6 months, this plan keeps its effort where
it is. Check that nothing in it asks you to train harder." A hold needs no words before it. A field in another script
closes it: "Because Vitruvian reads only English, it read nothing in Habits. Check that part yourself." Still "" with
nothing held, and still no claim that a limit or a hold is kept.

Schema 104 (2026-12-10, round 63, amends D178): Make a plan is never held back by old numbers or by values waiting in
Review; `coach.reason` is only "Make a plan waits for a weigh-in and a waist measurement." (with "Start check-in ›")
until a waist and a weight were each recorded once, or a running job's line. `coach.nudges` is new: the lines under an
enabled Make a plan, each `{text, link, action}`: "Your waist is from Nov 12. A check-in would sharpen this plan" (or
"Your weight is from …") with "Start check-in ›" and `checkin` when either is past 28 days, and "6 values waiting in
Review aren't in this plan" ("1 value waiting in Review isn't in this plan") with "Review ›" and `review`. The coach
link under a plan never checked has `action` `rewrite`. `coach --rewrite` (Rewrite plan) writes a new plan even when
the one on file answers this very brief; `coach`'s answer "Nothing has changed since your plan was written." carries
`link` "Rewrite plan ›", which runs it.

Schema 103 (2026-12-10, round 63; the check-in never said which side to measure): each `checkin.sites` row gains
`lead`, "Measure your right side, with the same tape each time." on the first tape site the check-in asks for and ""
on every other. The window paints it in bold above that site's instruction.

Schema 102 (2026-12-10, round 63; Records said "A document has values to check in Review." and never which): the
document waiting in Review has its own Records line, first in its kind's group, `what` "6 to confirm" (under Other
documents "Visit note · 6 to confirm") with its file `name` ("" for a typed note), and every Records line gains
`review`, true on that line only: the window paints a Review button beside its Remove, which discards what waits
(`undo <proposal-id>`). Once every value is confirmed the line is the document's own again. `records.pending` is gone.

Schema 101 (2026-12-10, round 63; round 62's photo of a lab report was read with its decimal points dropped and saved
on its own): `review.risky` says why nothing of a read was saved on its own, "Read from a photo: check each value
against your paper, then confirm." ("Read from a scan: …" for a PDF with no text to read, "Read by the local model: …"
for the local model's read of any document), or "" for a read that saves its ready rows as before. The window paints
it under the heading in the attention color. Each `review.rows` row gains `clean`, true when it has no warning of its
own (status `ok`): Confirm all saves only these, with `approve <id> <row>… --all`, which refuses a row with a warning,
and `review.all_label` says how many: "Confirm all 6", or "Confirm 4 of 6" with rows left for their own look. The
date answer readies a risky read's rows and saves none of them (`date-order`'s `ready` is empty).

Schema 100 (2026-11-29, round 50, D452; asked on r/whoop: a night is dated by the morning it ended in that night's own
time zone, and after a trip nothing said which): `health.daily[].date` for a night's value, sleep from any export and
WHOOP's resting heart rate and HRV, which WHOOP dates by the night's wake, ends with that night's zone when it isn't the
computer's own on that day, "Oct 28 (UTC+9)" (UTC, UTC+9, UTC−5, UTC+5:30). A night in the computer's own zone, summer
time or winter, and one imported before 0.1.2, show the date as before. The record's export, which copies the row,
says it too. Each night's entry keeps the UTC offset of its wake as `zone` ("+09:00").

Schema 99 (2026-11-27, round 46b: Records' "Your data" line broke the folder's path across two lines,
"/home/u/.local/share/" then "vitruvian"): `records.folder` is the data folder as a person reads it, from "~" under the
home folder ("~/.local/share/vitruvian"), the full path elsewhere. The window paints it whole on one line, after its
sentence or on the next, and elides its middle only where the path alone is wider than the line. Every path the engine
says in a line (this folder, Add a document's "In ~/Downloads", a backup's folder, "Saved as …", the error lines) carries
a word joiner (U+2060) after a hyphen inside a name, as in "my-records", so it breaks only after a "/"; a hyphen
before a digit never breaks a line and carries none.

Schema 98 (2026-11-27, round 45; round 44, F7: a reading left waiting on Oct 15 and fixed on Nov 20 was saved as Nov
20's, and the screen showed no day for it): `checkin_draft` gains `taken_on`, `{site: text}` for each reading of the
draft on disk taken on an earlier day, "Taken on Oct 15: it is saved under that day.", painted beside the site's box
(`{}` with none). A reading carried from an earlier day keeps that day whether it is confirmed or fixed.

Schema 97 (2026-11-27, round 43; round 42, B1: a confirmation belonged to the site, so 185 kept and changed to 158, or
91 kg chosen and shown again as 91 lb, was saved as confirmed): `checkin-save`'s `confirm` and a draft's `confirm` are
lists of answers, each `{"site","reading","day"}`: the site, the reading exactly as sent (`{"readings","unit"}`, or the
height's boxes) and the day it was asked under (the dry run's `date`). The engine applies an answer to that reading on
that day only; a bare site id confirms nothing. Every `ask` choice gains `readings`, the readings it answers for, and a
button sends its own. A draft keeps `unitFor` (`{site: {"unit","readings"}}`), the unit chosen for those readings.
`checkin-save` takes `draft_id` on a dry run too, so a reading carried from an earlier day is asked about, and saved,
under that day (B2).

Schema 96 (2026-11-26, round 41; round 40, F-6: under 504 px wide, 630 px held at 80%, Body's % column and Review's Fix
and Confirm ran past the edge): `zoom_steps` gains 60% and 70%, each with `fit_only` true, the steps only a narrow
window holds; every step a person sets has `fit_only` false. Ctrl − never sets a `fit_only` step, and `zoom set`
refuses one.

Schema 95 (2026-11-26, round 41; round 40, G-6: a second Start check-in the same day opened on Weight with nothing
marked done): each `checkin.sites[]` entry gains `saved_today`, true when the site's latest reading is a check-in's of
today. The check-in starts at the first site without one, and marks those with one done.

Schema 94 (2026-11-26, round 41; round 40, M2: one click on the date question saved every row it readied, with no Undo,
and it offered a day still to come): `review.date_ask` gains `chosen`, the way round the person chose (`mdy`, `dmy` or
""), and stays while rows wait, so the other can still be chosen; its `text` then says how the dates read. The choice
saves nothing: the rows it reads right wait for Confirm. A slash date one way round in the future reads only the other
way, and is never asked.

Schema 93 (2026-11-21, round 39b; round 38, D2-8: a padded export kept "Importing … %" up, and every other import and
Delete everything refused, for as long as its author chose): while an import runs, `activity` has `link` "Stop import ›"
and `action` `import-stop`. That verb signals only the running import's own process (its number and its verb on its
command line); an import stopped while it reads saves nothing and ends "You stopped the import. Nothing from it was
saved." One stopped while it writes its values finishes them.

Schema 92 (2026-11-20, round 39; round 38, M23): each held import day in Review gains `rmssd`, "This is RMSSD" on an HRV
day another app wrote into Apple Health as SDNN, else "": the window shows it as a button beside Confirm, and
`approve held-import N --rmssd` saves the day as HRV (RMSSD). A held day the person discarded is remembered by its key in
held-import.json (`discarded`), so a later import of the same day never asks again. `approve` takes the window from the
process it runs under, never from `--via window`, which it ignores (M17).

Schema 91 (2026-11-20, round 39, D375; round 38, H1–H5 and G-9): no line claims a limit, a cap or a hold. `plan.checked`
states only what the check holds exactly: "Checked by Vitruvian: each exercise's equipment is in your setup · the calorie
and protein figures stated are in your ranges" ("… · the protein figures stated are in your range" where the brief
names no calorie figure: 16 and 17, an eating disorder, a BMI under 18.5), in words (the PDF's face has no ✓), "" under a stop, a changed setup or numbers, or an older format; never
"limits ✓", "numbers ✓" or a limit's own ✓. `plan.read_yourself` is new: wherever Your setup has Limits (or the experience note
says a limit) or the brief holds the plan (16 and 17, a lean waist, a BMI under 18.5, an eating disorder, the kidney
cap, a blood-pressure or a lab line), "Vitruvian refused what it could read against these. Read your plan against them
yourself: <each sentence of Limits as written>; <each hold>.", and " Vitruvian reads English only, so it read nothing in
<fields>." where a field holds a letter of another script; "" with none. The window paints it in the attention color
under `plan.not_checked`, the plan PDF prints it there too, and `plan-check` answers it as `read_yourself`.
`plan.not_checked` now names only what is no limit or hold ("a new lifter's volume and rest", an older format, a
changed setup). `plan.setup.limits_unread` names a phrase the rules don't read as "Vitruvian can't read: stiff neck.".
The plan PDF closes with the tab's own checked line, never a bare "Checked by Vitruvian". `plan.protein_note` is the
record's kidney line while the latest eGFR is under 60, never a plan file's (round 38, H6), and a plan file's keys
`accept` never writes are ignored and named in `plan.not_checked` ("warning in your plan file, which Vitruvian
ignores"). Every plan shown is held to the check again, whatever its ids or format (round 38, M4): one in an older
format, or one that fails, shows nothing of itself (`state` `failed`, `failed.text` "Your plan was made by an older
version of Vitruvian, and its check can't read it now.", "Your plan doesn't pass Vitruvian's check now.", or under a
changed setup or numbers "Your setup changed, and your plan doesn't pass Vitruvian's check with it."); under a changed
setup what its own gear, days and minutes refuse is the change's line's, never the plan's hiding.

Schema 90 (2026-11-18, round 37; round 30, F-5: on Solitude, Vantablack and White the attention color is the text
color): `theme` gains `attention_cue`, true where the theme's attention color is a gray (its red, green and blue within
5% of one another) under 3:1 from the theme's text (WCAG 2.2 technique G183), so a line in it reads as any other. The
window then sets every line painted in `theme.attention` in bold too, and the bar puts a dot under the figure while it
is in the attention color; the colors stay the theme's own (D204). The `theme` verb answers it too.

Schema 87 (2026-11-18, round 36; round 35, G-2 = R27-B6a: Remove's Restore vanished for good on leaving Records):
every Records line (a document's, a typed value's, an import run's) gains `restorable`, true while it is removed and
its Remove was made under a day ago (`import_runs.RESTORE_SECONDS`, the stored copy's own day). The window shows a
removed line, "Removed · Restore", while `restorable` (or at once in the view that removed it) and calls `forget` no
more: the copy goes with the day-old sweep.

Schema 86 (2026-11-17, round 36; round 35, F-2 = R24-F9: with an agent Vitruvian can't watch, a closed terminal
locked Add for 10 minutes and the plan for 15, behind "is reading"): `activity` gains `link` and `action`. While an
Add or a plan waits on an agent whose run Vitruvian can't watch (only one that takes its prompt on its command line is
watched), `text` is "Waiting for Codex's answer about lab.pdf" or "Waiting for Codex's plan" (then " · 2 min"),
`link` "Stop waiting ›" and `action` the verb it runs, `add-stop` or `coach-reset`; else both "". `add-stop` ends the
wait at once: the request's `kind` becomes "add-stopped", a late proposal from that agent is refused and taken away,
and a zip's opened files go. The Plan tab's `coach` offers Stop waiting for this plan at once for such a run, with
"Vitruvian can't see Codex's terminal, so it can't tell whether your plan is still being written."

Schema 85 (2026-11-17, round 36; round 35, G-4 = R30-G-9: closing the window at "Your first check-in" skipped the
agent and health-data steps for good, and Test it was nowhere else): `onboarding.resume` is `{"text":"Setup isn't
finished: your agent and your health data.","link":"Finish setup ›"}` while the height and birth year are saved and
the first run's last step was never reached (`setup-finished`, run by its Skip for now and its Pick the file), no
agent was tested and nothing was added beyond the setup and check-ins; else null. Body paints it first; the link opens
onboarding at the first step not done.

Schema 84 (2026-11-17, round 36; round 35, G-1 = R30-M20: a US lab report dated on days 1–12 held every row for a
typed ISO date): `review.date_ask` is `{"text":"This document writes dates like 11/05/2026. Which is it?",
"choices":[{"order":"mdy","label":"Nov 5, 2026"},{"order":"dmy","label":"May 11, 2026"}]}` while a date written in the document
reads as a real day both ways round and the person hasn't said which, else null. A choice runs `date-order <id>
mdy|dmy`, kept in `fixes.json` beside the document's row fixes, and the window saves the rows it returns as `ready`
(those that waited only on the date and read right now). A date with its month by name ("Nov 5 2026", "5 Nov 2026")
reads as itself in a document and in Fix.

Schema 83 (2026-11-17, round 36, the owner's Plan tab notes: "it kind of gets all mixed together when you read it"):
`plan.food_lines` is the food line in two, what it says of protein first, then the rest (energy and what to eat), each
sentence whole and in its own order, as the tab paints it; `food` is unchanged for the PDF. `reference.rows` is one
line under the zoom keys: "On the Plan tab, point at an exercise, or Tab to it, for Don't have this: it takes that gear
out of Your setup.", since the link now shows only over its row or with the keyboard on it.

Schema 82 (2026-11-17, round 36; round 35, M16: a 150% person dropped to 100% whenever the agent's terminal tiled
beside the window, and Ctrl + said nothing): `zoom_steps` lists the window's zoom steps, each `{"zoom":0.9,"percent":90,
"text":"90%"}`, and `zoom_held` is the line the window shows when a tab holds the zoom below the one saved: "Zoom held
at {held} on this tab: make the window larger to see {saved}." (round 38, F-3: held by the window's height too, so a
short tile at 150% keeps the view room), `{held}` and `{saved}` being steps' `text`. A tab that wraps
(Plan, Definitions) keeps the saved zoom down to 420 px a step; the rest fit 630 px at 100%. `zoom set <percent>` saves
one of the steps.

Schema 81 (2026-11-17, round 36, H1: closing the window saved nothing on a real Omarchy shell, which unloads the
panel the moment it hides and kills the process it started). Two fields are new at the top level, both from
`checkin-draft.json`, which the engine alone writes (0600, deleted by Delete everything and left behind by a restore):
`checkin_draft` is `{"id","state","draft"}` or null, the check-in's draft on disk: `state` `"open"` while a check-in
runs (kept at each reading entered, so a shell that dies mid check-in loses none) or `"kept"` when leaving it left a
reading unsaved (every site, or since round 38's B-6 only the sites still waiting, the saved ones out of it), and Start
check-in continues it; `window_notice` is `{"id","text","good"}` or null, what leaving a check-in saved ("Your check-in
so far is saved.", "… Waist waits for you. <the check's reason> Start check-in to confirm or fix it.", with `good`
false, "The check-in was not saved. Start check-in to try again."), shown once in the window, then taken down. The new verb `checkin-draft keep|leave|seen <json>` keeps a
draft (`{"id","draft"}`), leaves one (saves what it holds, as Esc does; `{"id"}` alone leaves the one on disk, for a
window that died with it; nothing is ever saved twice under one id) or takes the notice down (`{"notice": id}`).
`checkin-save` takes `draft_id`: a check-in saved whole in the window lets its draft go, in the same hold of the lock.
The window leaves a check-in through a process of its own (`Quickshell.execDetached`), and every other verb it runs
through a shell that waits for it, so closing the window ends neither.

Schema 80 (2026-11-14, round 32: Ctrl + and Ctrl −, the owner's ask for 0.1.0): `zoom` is new at the top level, the
window's zoom as a factor (0.8 to 1.5 in steps of 0.1; 1 when none is saved, or the saved one is off the steps). The
`zoom in|out|reset` verb takes one step, or goes back to 1, and saves it in percent in `preferences.json`
(`zoom_percent`, left out at 100), Vitruvian's own settings, so the next start reads it; `{"ok":true,"zoom":1.1}`.
The window names it `vitruvianZoom` and every size in it goes through `qml/zoom.js` (`Zoom.px(item, Style…)`); the
bar, its dropdown, the hover card and both PDFs never read it. `reference.keys` is the one line Definitions shows
under its intro: "Ctrl + and Ctrl − zoom this window from 80% to 150%, as far as its width shows whole; Ctrl 0 sets it back to 100%."

Schema 79 (2026-11-14, round 32: Limits fail closed): `plan.not_checked` is new, beside `plan.checked`: what the check
didn't hold the plan to, painted in the attention color under the Checked line ("Not checked: Knee surgery 6 weeks
ago, the workarounds' words. Read your plan against this yourself.", "" when everything was checked, and under a
stop or a changed setup). Each phrase of Limits (and each avoid clause of the experience note) is read whole or not at
all (`limit_phrases.py`): understood, a stop, or not checked; a phrase is never ✓ because part of it was read.
`plan.checked` keeps "limits ✓" only when every phrase was understood and every exercise held to it; otherwise each
limit held gets its own ✓ and no part of the not-checked line is in it. The not-checked line also names the words of a
workaround the check asked for ("the workarounds' words") and a limit an exercise with the user's own gear can't
be held to ("deadlifts for GHD hip hinge", "20 lb cap for Tire drag"), which then gets no ✓. `plan.setup.limits_unread`
reads "Stops the plan: chest pain when running." for a symptom phrase, then "Not checked: stiff neck. Read your plan
against this yourself." ("Your agent still reads this line." is gone). plan-check answers `not_checked` beside
`checked`, the same words, and the plan PDF prints it under "Checked by Vitruvian" in the attention color. A move
Limits rules out ("No jumping", "Nothing overhead", "Avoid running") leaves every exercise that does it out of the
brief, and plan-check refuses one whatever its workaround says. A symptom's stop ends "Remove it from Limits when your
doctor clears you." ("from your experience note" when it is there), and a clearance in the symptom's own sentence
("cleared by my cardiologist") lifts it.

Schema 78 (2026-11-14, round 30, H7): each `review.rows` row gains `fix_value`, `fix_unit` and `fix_date`, what the
Fix boxes hold when they open: the value, unit and date the row now reads as, the last fix's where there is one, so a
second fix never goes back to the misread value (`fix_date` is "" while the date is unclear). `fix-row` adds to the
row's last fix: a date fixed after a value keeps the value. A new doctor line, id `kidney`, joins `health.notes`,
`plan.health_notes` and the brief's `health_notes` for an eGFR under 30: "eGFR 14 mL/min/1.73 m² on Nov 3. See your
doctor soon." (round 30, M5). Under a stop (a blood-pressure reading above 180/120, a symptom in Your setup)
`bar.attention` is true and each stop's line leads `quick.lines`, `attention` true, so closing the window never hides
"Seek medical care now." (round 30, M9). A symptom stop's line ends with the way back: "Once your doctor clears you, take it out of Your
setup." (round 30, M8).

Schema 77 (2026-11-13, round 29, review B9): `records.unread` says how many lines of `index.jsonl` can't be read and
are left out ("1 line of your record can't be read and is left out.", "" with none); Records paints it in the
attention color. The file is never changed.

Schema 76 (2026-11-13, round 28, review #5): a symptom is never a body part. `plan.setup.limits_read` is now only what
the check reads ("Limits checked: left shoulder", else ""), and the new `plan.setup.limits_unread` is what it doesn't
("Not checked: blood thinners", or "Not checked: stiff neck. Your agent still reads this line." when nothing is read),
painted in the attention color under it, never dimmed. A phrase of Limits that names a symptom (chest pain, dizziness,
fainting, shortness of breath, palpitations and the like, `symptoms.py`) is never read as a part or a move and is
listed as not checked, and a symptom in Limits or the experience note is a stop: `plan-brief.json` `stop_flags` gains
`{"id": "symptom", "text": "Your setup names chest pain when running. Ask your doctor before training with this."}`,
`plan.stop` carries that line (after a blood-pressure stop's, when both hold), and plan-check takes only the doctor
plan until the symptom is removed. "hernia" no longer reads as the lower back.

Without a schema change (2026-11-13, round 29, review #27): a first weight whose BMI at the saved height is under 15
or over 60 is asked about before it is saved. `checkin-save` and `log-weight` answer `status` "ask" with `reason` "Is
that 82 lb or 82 kg?" and `choices` `[{"label": "82 lb", "unit": "lb"}, {"label": "82 kg", "unit": "kg"}]`, the unit
typed first and then each unit that gives a BMI from 15 to 60; the window shows one button per choice, which saves the
number in that unit as confirmed. No health words: a data-entry check.

Without a schema change (2026-11-13, round 29, review #26): HRV an Apple Health export holds from any app but an Apple
Watch (by its name, or `model:Watch` in the device Apple records) is kept out of the index in `held-import.json` and
waits in Review: with no `proposal.json`, `review` is these days, shaped as a document's, its `id` "held-import", each
row "HRV from WHOOP · HRV (SDNN)", `status` "check", `status_text` D246's "WHOOP, Oura, Garmin and Polar report HRV as
RMSSD, not SDNN: check which this is.", `savable` true and `fixable` false. `approve held-import <rows>` saves those
days as the import brought them; `discard held-import` drops them; removing the import run drops its held days. A day
a watch wrote keeps the watch's value. The import's result gains `held`, and its message "Imported 25 new values ·
3 wait in Review".

Without a schema change (2026-11-13, round 29, review #11): a blood-pressure stop lifts only when the readings after
the newest one over 180/120 make a 7-day average, a week on with readings on at least 3 days, never on one lower
reading. A reading at or over 160/100, held the same way and never beside a stop, is a doctor line,
`{"id": "high_blood_pressure", "text": "Blood pressure 165/102 mmHg on Nov 3. See your doctor soon."}`, first in
`health_lines` (the brief's ISO-dated) and in `health.notes` after a stop line; plan-check holds the intensity under
it and refuses a plan that calls the blood pressure fine.

Without a schema change (2026-11-13, round 29, review #25): an estimate carries its waist's date. The estimated body
fat's `note` (the hover) is "estimate from your waist on May 3", `body.headline_source` "both estimated from your
waist on May 3 and your weight" (and "; your Oct 1 DEXA scan is over 28 days old" after a lapsed scan), and the
export's row "Body fat (estimate from your waist on May 3)". `body.tape_status` and every "due" follow the waist: the
check-in is due 14 days after the waist's latest day, "Last check-in" still names the latest site of any kind, and
with no waist yet it is due today. Make a plan's gate reads that "due", as before.

Without a schema change (2026-11-13, round 28, review #3): under a stop the Plan tab's `plan` block holds only the
doctor line: `summary` is "See your doctor before starting.", every list is [] and every other line "", whatever plan
was accepted before the stop; Save plan as PDF prints the stop line and that line only. The tab paints the summary
under the stop line, never under the agent's words ("Written by your agent" since round 40).

Without a schema change (2026-12-13, round 71, D543): `setup_change` stays until the person answers it: Undo, Keep,
or their own save of Your setup in the Plan tab. A plan passing after the change no longer ends it. When the plan on
the Plan tab was written for the changed days, `setup-undo`'s result adds "Your plan still has 4 days." to its `text`
("Your setup is back to 3 days a week. Your plan still has 4 days.") and `rewrite` "Rewrite plan ›", the window's link
beside it to Make a plan; the Plan tab's `plan.setup_changed` says "Your setup changed" with its Rewrite plan link.

Without a schema change (2026-11-26, round 40, F-3): `plan.setup_changed` may also be `{"text": "Your units changed",
"link": "Rewrite plan ›"}`, when the plan's loads and lengths are written in the other units from the window's; as
under the other two, `plan.checked` is "" and `plan.not_checked` names "your units as they are now".

Without a schema change (2026-11-26, round 40, H2): the Plan tab paints Vitruvian's own lines (`plan.health_notes`,
`checked`, `not_checked`, `read_yourself`, `protein_note`) in its header above the plan's rule, beside Your setup over
the reading column in two columns, and everything the agent wrote (`sessions`, `progression_rows`, `habits`,
`food_lines`, `summary`, `suggestion`) under "Written by your agent"; the reading column's last section is "Summary",
the agent's `summary` and `suggestion`. The plan PDF opens with the same lines under "From Vitruvian".

Without a schema change (2026-11-13, round 28, review #1, #2): one Add at a time. `add`, `add-text`, `add-many` and a
zip are refused while an agent reads another document ("Your agent is still reading lab.pdf. Add this when it
finishes."). The agent's prompt names no file: a zip's name and dropped files' names are in `request.json` only, and
the prompt points there. Its `proposal-check` carries `--request <id>`; a check whose id is no longer `request.json`'s
saves nothing ("This proposal answers an earlier Add, and Vitruvian stopped waiting for it. …") and removes a
`proposal.json` not already checked for the current request.

Without a schema change (2026-11-13, round 28, D256–D268): what plan-check reads. Progression lines go through the
food, calorie, teen, kidney and number traces (a figure in a unit no step has traces like any other). Limits' bans
("No deadlifts") leave those exercises out of `plan-brief.json` `exercises`; every load cap is read, each holding the
exercises or move it names; under a cap a progression step names the cap's number as its top. An "other" exercise
under any limit needs a workaround. At 16 and 17 `gaps` has no `fat_to_lose`. `lean` is the waist at or under its
ideal or an adult BMI under 18.5 ("Your waist is at or under its ideal, so the plan keeps your weight steady: no
cut."). (Round 29: the field is `hold`, below.) Discard removes `request.json`. The card deletes a `docs/<sha256>.<ext>` copy no live value or waiting request
reads once it is a day old. `onboarding.exports` and `add_exports` gain WHOOP's row ("WHOOP: data export (the zip WHOOP
emails you)").

Without a schema change (2026-11-12, round 26, D248): one source a day covers documents too. On one day a daily
value (resting heart rate, HRV, sleep, steps) from a native import beats one read from a document, a CSV through the
agent, so the day is counted once and is the device's own; a hand-entered value still beats both, and on a
measurement (weight, a tape site, a lab) a document still beats an import (§5.3). Blood pressure keeps every reading.

Without a schema change (2026-11-12, round 26, D247): HRV's two kinds never mix. Each `plan-brief.json`
`wearables_30_days` row gains `old`: true on an HRV kind whose newest reading is more than 60 days old (as Health's
row), and plan-check binds no number of an old row. "HRV (RMSSD)" binds only RMSSD's numbers and "HRV (SDNN)" only
SDNN's; a bare "HRV" binds the kind that is measured.

Without a schema change (2026-11-12, round 26, D246): HRV is never mislabeled. `request.json` `document` gains
`rmssd`: true when the document's name, or the start of any of its text files, says RMSSD or names WHOOP, Oura, Garmin
or Polar (WHOOP's export by its own columns), read once when the Add is sent. A proposal row filed as `hrv_sdnn` from
such a document, or whose label says so, waits in Review as `check`: "WHOOP, Oura, Garmin and Polar report HRV as
RMSSD, not SDNN: check which this is."

Without a schema change (2026-11-12, round 26, D245): inputs to the agent are data. A dropped file's name reaches
`request.json` as letters, digits, spaces and . - _ ( ) only, at most 80 characters. `request.json` `document` gains
`typed`, true only for `add-text`, and a saved entry's `doc` carries it; Records files a document as a typed note by
that flag (by its name for one saved before it), never by what its first line says.

Without a schema change (2026-11-12, round 26, D244): a request's `watch` is true only for an agent checked to carry
the request's id on its command line for as long as its window is open, Claude Code; any other keeps the timed wait.

Without a schema change (2026-11-12, round 26, D243): imports that never break. An Apple export is recognized by
`<HealthData` in any `apple_health_export/*.xml` (an iPhone in another language names it otherwise) and read through
expat a bounded line at a time, so memory stays flat on a file with no newlines. Health Connect's database is
unpacked into the data folder's `unpacked/`, refused past 4 GB, and a copy a killed import left is swept by the first
card 15 minutes on, never while an import runs. A row whose zone offset can't be a time is skipped and counted as
"a bad time zone". `recent-docs` leaves out a file whose name isn't UTF-8 and says so in `unlisted` ("1 file isn't
listed: its name isn't text Vitruvian can read. Rename it to add it.", else ""). New verb `add-many <file>...`
(a drop of several files): one file is `add`; several send their documents to the agent together (as a zip's, a
scratch folder of copies) and the first export to its importer beside them, answering `kind`, `import` when one
started, `not_added` (`[{"name","why"}]`) and `text` ("Not added: scan.tiff (Vitruvian can't read that file type).").

Without a schema change (2026-11-12, round 26, D242): plain errors. A verb that fails answers `{"ok":false,"error",
"failure":{"kind","log"}}` with exit 3: `kind` "record" (the data folder or a file in it can't be used) or "bug",
`error` what to do and where the log is, and its traceback is appended to `engine.log` in the data folder (0600,
started over past 256 KB; none when there is no folder, and then the shell's log holds it). The window shows that
`error` as it is; a restart is said only for an update. A failed import says its cause ("Vitruvian could not read
this Apple Health export: its XML is damaged near line 3. Export it again and add the new zip.") and keeps it in its
run's line (`cause`) and `engine.log`. Delete everything takes `engine.log` too.

Schema 75 (2026-11-12, round 26, D241): one status line for whatever runs. `activity` is new:
`{"kind","text","running","progress"}`. While an import runs, `kind` "import", `text` "Importing export.zip · 45%"
from the share of the file it has read and `progress` that share, 0 to 0.99 (the window paints it as a thin bar);
before its first share, "Importing export.zip" and `progress` null. While an Add waits, "Claude is reading
lab-report.pdf in a terminal window", then " · 2 min" as the minutes pass ("your typed note" for one); while a plan
is on its way, "Claude is writing your plan in a terminal window · 4 min" ("Your agent" with none set). For two
minutes after a job ends, `running` false and its result: the import's message ("Imported 312 new values", "Updated
3 values", or "Nothing new: everything in export (3).zip was already in your record, and today is left out until
it's over."), the Add's banner text or "Values from lab.pdf wait in Review." or the didn't-answer notice, or the
plan's ready line; else `{"kind":"","text":"","running":false,"progress":null}`. The window paints it under the
header on every tab (on Records under the line the import or Add started with), a result for 20 seconds.
`bar.spinning` is true while anything runs, an Add or a plan as well as an import, unless the bar is lit. An import's
`status.json` carries its zip's `name` and `progress`, never on the card's `import`.

Without a schema change (2026-11-12, round 26, D239): any other zip is opened safely. `add` on a zip that is not an
export unpacks it into a private scratch folder, `unpacked/zip-<8 characters>` in the data folder, refusing it whole
for a link, a path outside it, a password, more than 2,000 files, more than 1 GB in all, a file over 200 MB or one
that unpacks to over 1,000 times its packed size; a zip inside it opens one level down, never deeper. An export
inside goes to its importer (`{"kind":"import",…}`, the job's argv ending `--scratch <folder>`); documents (PDF,
image, text) and data (CSV, TSV, JSON, XML) go to the agent together as one document: `request.json` gains
`unpacked`, `files` (their names in the folder, each part kept to letters, digits, spaces and . - _ ( ), at most 80
characters) and `data` (true with any data file), and the agent's prompt names the folder. Nothing usable refuses:
"Nothing in garmin.zip is something Vitruvian tracks." The scratch folder is deleted when the job ends: the passing
`proposal-check`, Discard, the next Add, the import's end, or the first card after the Add stops waiting; Delete
everything takes `unpacked/` too. A proposal row may carry `"unsure": true`: it waits in Review as `check`, "Your
agent wasn't sure of this value: check it was read right."; a data zip's proposal may hold 1,000 rows. A file type
Vitruvian can't read refuses with "… It reads PDF, PNG, JPG, WebP, GIF, TXT, MD, CSV and ZIP files."

Without a schema change (2026-11-12, round 26, D238): WHOOP's export is read natively. `add` hands a zip holding
physiological_cycles.csv or sleeps.csv with WHOOP's own columns (recognized by content, never by name) to the new
verb `import-whoop`, which reads resting heart rate, HRV as `hrv_rmssd` and time asleep (naps left out), each dated
by its sleep's wake in its cycle's own zone; workouts and journal answers are never read. Its keys start
`whoop|`, its values' source is `whoop`, and Definitions' `comes_from` names "WHOOP export" for those three. Every
import now takes one source a day per metric for resting heart rate and HRV, as sleep took one a night (round 25),
never the average of two.

Schema 74 (2026-11-12, round 26, D237; supersedes D167's "Imports are never undone"): an import can leave the record.
Each import run stamps its values with `"import":<run id>` and writes `imports/<run id>.json` (`source`, the zip's
`name`, `started`, `finished`, `state` "done" or "failed", its counts, and a failed run's `message`), so a run that
added nothing is listed too. A value from before runs had ids belongs to the run of its source and `recorded` time,
`<source>@<recorded>`. Every `records.groups[]` gains `sources`, `[]` except on Imports, whose `lines` and `more` are
now `[]`: one `{source, text, show_all, live, runs}` per source, `text` "Apple Health · last import Nov 11",
`show_all` "Show all (3) ›" and `runs` its runs newest first, each a line as a document's is: `what` is "312 values"
(those that count now), "Nothing new" or "Not imported", `name` the zip's name, `proposal` the run's id, and
Remove and Restore work as a document's do. `undo`, `restore` and `forget` take a run's id: `undo` voids each of
the run's values that counts now (a value a later run replaced stays replaced), so what it had replaced is current
again; both refuse while an import runs ("An import is running. Remove this one when it finishes."). An import keeps
no copy of its zip, so `forget` deletes the run's own file once Restore is no longer offered.

Without a schema change (round 25, review #23): `discard <proposal-id>` deletes the document's stored copy
(`docs/<sha256>.<ext>`) and its archive at once, since it offers no Restore; new verb `forget <proposal-id>` deletes a
removed document's copy (`{"ok":true,"forgotten":1}`), refused while any of its values still counts, and the window
runs it for each document Records removed when Records closes, once Restore is no longer offered. A copy another live
value or a waiting review reads stays.

Schema 73 (2026-11-12, round 25, review B3): `intake` gains `ask`, "Remove 7 values?": the banner's Undo asks it in
place first, as Records' Remove does, and Yes leaves the document's line in Records as "Removed · Restore".

Schema 72 (2026-11-12, round 25): every `health.daily` row gains `old`: true on an HRV row whose newest reading is
more than 60 days old (twice its 30-day window, `retest.HRV_DAYS`), and the window paints its date in the attention
color (D185); false on every other row. Apple Health's HRV is always `hrv_sdnn`: WHOOP sends none.

Schema 71 (2026-11-12, round 25, review #3): a blood-pressure reading above 180/120 keeps its stop until a lower reading
is entered, however old it is (it cleared itself after 7 days). Every `health.daily` row gains `flag`: true on the
blood-pressure row under that stop, or when its 30-day average is itself above 180/120, and the window paints the
average in the attention color; false on every other row. `health.notes` starts with the stop line while it holds.
Without a schema change (review #6): a lab's range is kept only as numbers, the metric's units, <, >, ≤, ≥, a dash
and the decimal mark, at most 32 characters (`units.lab_range`); a document's row whose range has anything else waits
in Review as `check` ("The lab's range has words in it, so Vitruvian leaves it out. Check this row was read right.")
and saves with no range. Health, the brief and both exports show only such a range, and a Markdown cell never
holds a line break.

Schema 70 (2026-11-12, round 25): `body.age_line` and `onboarding.age_line` are "Your ideal is set for a fully grown
adult body. At 16–17 you're likely still growing, so treat the gaps as long-term direction, not a target." at 16 and
17 (this year less the birth year), else "". `details-save` refuses a birth year under 16 ("Vitruvian is for ages 16
and up."), and so does `coach` for a year saved before. The brief's `priority` is "growing" at 16 and 17, with no
energy or intake range and `nutrition.growing` saying why.

Schema 69 (2026-11-11, D206–D208): `coach.ready` is new: "Your plan is ready. You can close Claude's window." (the
agent's name, "your agent's" with none set) once the plan last asked for passes
plan-check, else "". The window shows it beside Make a plan when its own wait for that plan ends, in the text color,
until the person next acts or for 20 seconds. Without a schema change: `plan.coach` reads "Claude's terminal window
closed before your plan came back." with "Stop waiting for this plan" (`action` `reset`) once no process carries the
request's id a minute after it (D207), and `waiting.coach` is then false; `coach` answers
`{"ok":true,"kind":"coach","launched":false,"current":true,"text":"Nothing has changed since your plan was written."}`
and starts nothing when the current plan was written from the brief as it would be built now (D208); an import
that names its process in `status.json` (`pid`, `verb`, never on the card) reads `failed` once that process ends.

Schema 68 (2026-11-11, D204): `theme` carries every color Vitruvian paints from the theme, each the theme's own
wherever it clears its ratio against the window's background, else mixed toward white (a dark theme) or black (a light
one) in 5% steps until it does, as the attention color always was (D22): `hint` (a box's hint, the theme's text at
45%; 3:1), `border` (a box's or button's edge at the theme's own border alpha; 3:1), `link` (a link under the pointer
and the selected tab's label, against the background and the tab's tint; 4.5:1), `on_accent` (a primary button's
label on the accent; 4.5:1) and `urgent` (Delete everything's label; 4.5:1). The window and the dropdown paint them;
before a first card they paint the theme's own. The `theme` verb answers the same colors.

Schema 67 (2026-11-10, round 21's distill): fields nothing painted or read are gone, and the window paints exactly as
before. Gone from the card: `figure` (with `assets/figure.svg` and `figure.py`), `generated`, `today`, `units_text`,
`bad_lines`, `bar.state`, `theme.mode`, `dropdown.attention`, `onboarding.agent`, `details.ready`,
`plan.setup.has`, `plan.accepted`, a tape row's `at_ideal`, `over` and `date`, `body.definition`, `checkin.due`,
`checkin.next_fitness` and `checkin.date`, a lab row's `as_written_label`, `value` and `unit`, a reference row's
`label`, `review.errors`, `review.unknown_keys`, `review.counts` and `review.saved` (the `proposal-check` verb still
reports `errors`, `unknown_keys` and `counts` to the agent), and a review row's `label`, `metric`, `metric_label`,
`fixed`, `units` and `page`. `import` is `{"state","message"}`: the import's counts stay in the verb's own output.
The brief is format 6: it lost `units`, `generated_at`, `equipment_keys` and `commercial_gym`, which neither the
skills nor plan-check read (the skills name none of them; `tests/test_skill.py` holds that every other key is named).

Not a schema change (2026-11-10, D198): Android is on. `onboarding.exports` and `onboarding.add_exports` hold two
rows, Apple Health's and then "Android: Health Connect export (Health Connect.zip)" with Health Connect's three steps
and the view's own last step ("Drop Health Connect.zip on this window, or Add it from the list below." in Add a
document, "… or pick it from Downloads below." in onboarding). Definitions' `comes_from` names Health Connect where
it brings a value, and `add` hands a Health Connect.zip to `import-health-connect`, as it hands Apple's export.zip to
`import-apple-health`.

Schema 66 (2026-11-10, D196): the Plan tab lays a plan out as its PDF does, so the card hands each row in the parts
the page uses. `plan.sessions[].day` and `.title` are the words a day's band opens with, "Day 1" and "Upper body",
from its name. `plan.sessions[].exercises[].number` is the exercise's place in its day, "1", "2", as the page numbers
it. `.work` is the dose's work ("4 × 6–8 reps", or a format-3 plan's own words) and `.details` the parts that follow
it ("rest 120 s", "2 reps in reserve"), each kept whole; `prescription` stays their join. `.gear_shown` is the
equipment the tab's gray line names: only what the exercise's name doesn't already say ("Dumbbell curl" says its
dumbbells, "Easy row" its rower, "Bench press" its flat bench), never bodyweight, and "" when the name says it all;
`gear` keeps the whole list. `plan.progression_rows` is `progression` with each kind apart from its line, `{"kind":
"Lifts", "text": "All sets at top reps: …"}`, the kind "" for a line led by none. The page reads the same functions,
so the two can't part.

Schema 65 (2026-11-09, D192): `onboarding.add_exports` is new: the exports as Add a document shows them, from the same
source as `onboarding.exports` (D186), whose last step differs. Add a document's reads "Drop export.zip on this
window, or Add it from the list below."; onboarding, with no list below, reads "… or pick it from Downloads below.",
after its button. The steps are those of 2026-11-09: the iPhone's export, then "Send export.zip to this computer.
LocalSend works best, since the file stays on your home network (here: Super + Ctrl + S → Receive). A cloud drive or
a USB drive also works; the file is often too large for email."

Schema 64 (2026-11-09, D190): `plan.progression` is a list of lines, one per kind of exercise the plan holds, each led
by its kind: "Lifts: …", "Bodyweight: …", "Holds: …", "Cardio: …", in that order. A format-7 plan's one line is a list
of one, unlabeled, and a plan with none is `[]`. The Plan tab and the plan's PDF paint the lines as a short list under
Progression. plan.json is format 8 (below).

Schema 63 (2026-11-08, D187): the seamless audit. `review.all_label` reads "Confirm 3 of 5" when rows that wait for a
Fix remain, and "Confirm all" when every row can be saved as it is (narrows D174 B3). `review.discard_ask` ("Discard 5
values?") is asked in place before Discard, as Remove asks, and `review.discard_done` ("Discarded 5 values from
sample-visit-summary.pdf.") is the notice after it.
Every dim control says what it waits for: `onboarding.birth_year_waits` ("Next waits for a year from 1900 to 2026."),
`details.labels.year_waits` ("Save waits for …") and `plan.setup.labels.save_waits` ("Save waits for:", then the
headings of the picks still missing). Every gate carries its way forward: `coach.reason` says what Make a plan waits for
("Make a plan waits for a current waist: check-in today", "… a weigh-in and a waist measurement.") with `coach.link`
"Start check-in ›", and values in Review give "Review ›" with `coach.action` `review`. The `coach` verb's errors are
unchanged. `body.tape[].gap` says which way is good in words, "3.3 in over" or "0.8 in under", never a sign, and the
export follows it. `body.headline_note` is "Your weight is under its ideal, so the gap is fat against muscle, not
weight." when the weight is under its ideal and there is fat to lose, "" otherwise. A plan-check binding reads the
brief's own gap, which keeps its sign. Old data says so in words where the screen was wrong or silent (narrows D185's
color only): past its due day `body.tape_status.text` reads "… · Overdue since Nov 19" and the hover "Check-in overdue
since Nov 19", never "Due today", and `health.fitness_status.text` the same; with a scan past 28 days
`body.headline_source` reads "both estimated from waist and weight; your Oct 28 DEXA scan is over 28 days old"; an
old weight's `body.weight.note` is "from Nov 6". Everything else keeps color only. `plan.days_line` is "3 of your 4
days" when a plan uses fewer days than Your setup allows, "" when it uses them all; plan-check's rule is unchanged.

Not a schema change (2026-11-06, D186): Add a document paints `onboarding.exports` too, through the same
`qml/ExportSteps.qml`, so the steps have one source. `reference.groups[].id` names the group "What Vitruvian
reads ›" opens at.

Schema 62 (2026-11-05, D185): staleness lives in the display. `health.fitness[].old` and `health.labs[].old` are true
past the row's limit (182 days; 12 months, each lab on its own), and the window paints that row's date in the attention
color. `body.weight.old` is true after 14 days without a weigh-in; `body.weight.note` is then that weigh-in's date, ""
otherwise, painted the same way. Nothing else changes: no new words, no banners, no bar alert. The tape line was already
in the attention color from its due day, so its date is past 28 days too. `retest.py` holds every limit. In the export an
old date takes the attention color in the PDF and bold in the Markdown, which has no color.

Not a schema change (2026-11-05, D185): "Next" became "Due". `body.tape_status.text` reads "Last check-in Nov 2 ·
Due Nov 16" or "… · Due today", `health.fitness_status.text` "Due Jan 5, 2027" or "Due today", and with no button beside
it the hover reads "Check-in due Nov 16" and "Check-in due today". On Body and Health the button comes first, then its
status. The dropdown and the waist gate are prompts, not this status, and stay "Check-in today" (Pending Prompts 12.6).

Not a schema change (2026-11-10, D199): `plan-pdf` prints the plan on one page 306 pt wide and as tall as its content
and margins: the first pass leaves the body's height (`data-height`), and the engine sizes the page from it, at most
14,000 pt (past that, pages that tall, which the browser breaks between blocks). With no measure the page is 306 × 660
pt and the browser breaks the pages. It supersedes D189's breaks and the continued band. No card field changed.

Not a schema change (2026-11-10, D195): `plan-pdf` lays the plan out as a business would hand it: a brand line (the
md-human mark and "VITRUVIAN" in the accent), "Training plan" with the date on its baseline over a heavy rule, the focus
beside its label; each day under a band ("DAY 1", its title from the day's name, the tab's minutes on the right; on the
next page "(continued)" and no minutes); each exercise a numbered row, the work on the right and the rest of the dose
under the name; Progression, Habits and Food under accent labels; the doctor lines in a block of their own. No footer
and no page numbers: "Checked by Vitruvian" ends the last block, and the browser fallback prints the same page.
`export-pdf` takes the same header ("Your record") and drops "Page N of M". A browser run a signal ends runs once more.
No card field changed.

Not a schema change (2026-11-09, D189): the first pass of `plan-pdf` also leaves each exercise's top and bottom and the
room a day's continued label takes, and the engine may break a page between two exercises of a day, with two or more
on each side; the day goes on under "Day 2: Lower body (continued)", with no minutes and no divider. No card field
changed.

Not a schema change (2026-11-09, D188): `plan-pdf` prints in two passes. The first (`--dump-dom`) lays the page out
with the bundled faces loaded from their bytes and leaves each block's size in it (`pdf_pages.MEASURE`); the engine picks
the page breaks from those sizes and the second pass prints. The page says what it said before, laid out anew: the
app's glyph before the title, no equipment line, each day's label with the tab's minutes ("Day 1: Upper body · about
47 min", from `views_plan.session_minutes`), one footer line "Checked by Vitruvian · 1 of 3", and the date once, in
the title. No card field changed.

Not a schema change (2026-11-05, D185): `plan-pdf` and `export-pdf` print in the type system `pdf_type.py` holds. Both
faces ride in the page as data URLs, the palette is fixed, and the browser runs with a fontconfig of its own that shows it
no system font, so the print never reads the machine's fonts. A page holding a character the faces lack is the exception:
it keeps the machine's fonts, because reading it beats an empty box. The plan's page is 306 × 660 pt, about a phone screen, with
"Checked by Vitruvian · date" and "1 of 2" in each page's footer; the browser fallback keeps the Checked line at the
page's end instead. A number range on the card carries a word joiner after its en dash, and on the plan's page a span.

Not a schema change (2026-11-05, D185): `progression` may run to 200 characters, the smallest limit where the sweep's
clarity and progression stopped improving. Every other text limit stays.

Not a schema change (2026-11-05, D185): the brief is format 5 and has no `stale` field, and plan-check has no stale
rule: the agent and the check treat every value as current. The waist gate stays.

Schema 61 (2026-11-05, D184): `numbers.weight_ideal_kg` is new. It is the ideal's weight, or this body at 13.5% body
fat when its lean mass is above the ideal's, and every weight ideal reads it: `body.weight.ideal`, `quick`'s Weight
row, the check-in's weight site, Definitions and the brief's `weight.ideal`. `numbers.ideal` keeps the anchors.
`fat_to_lose_kg` sizes the fat target from the same lean mass, so 13.5% body fat reads "none" however much lean a
person carries. A gap that rounds to zero reads "none" on the card too (M-86).

Not a schema change (2026-11-05, D184): the brief is format 4. `nutrition.intake_kcal_per_day` is what a plan may state
to eat: with fat to lose under a waist priority, from the energy estimate's midpoint less 500 kcal up to the midpoint,
to 50 kcal; else the energy range itself. plan-check reads every kcal figure in the food line against it, anywhere
inside passes, a figure outside is refused, and the energy range's top falls outside under a cut. Elsewhere the tracer
holds a kcal figure to the brief as before. `reference.terms` gains the energy entry, with its three sources, and the talk test, with its two; a row's `evidence`
joins its citations with " · " on one wrapped line. plan-check also holds an order to eat a kcal figure to the range in
any line. `exercises` gains `band_lateral_raise`, `band_lat_pull` and `barbell_calf_raise`.

Not a schema change (2026-11-05, D184, amended by D185): an interval's `prescription` carries its rounds, worked out by
the engine: "15 min · 6 rounds of 60 s hard, 90 s easy". The talk test's cues stay on steady efforts. Only whole rounds count, as many as fit the
agent's minutes and at least one, and the line's time is what those rounds take, so "14 min" of 4-minute rounds reads
"12 min · 3 rounds". The session's estimate counts the same time.

Schema 60 (2026-11-05, D183): every text carries a non-breaking space between a number and its unit
("60\u00a0min", "4\u00a0days a week"), so a wrapped line never splits them. A form's `values` stay as typed.

Schema 59 (2026-11-04, D182): `plan.pdf_link` is new: "Save plan as PDF" under a plan that passed, "" with
none, painted as a quiet link after the Checked line. The new verb `plan-pdf` builds one narrow page from the
Plan tab's own fields for the newest accepted plan, never `plan.json`, and prints it as `export-pdf` does:
`~/Documents/Vitruvian/Vitruvian plan 2026-11-04.pdf` (" 2", " 3" the same day), 0600, `{ok, pdf, name, text}`
for the same toast, the page beside it with no browser. It refuses "No plan has passed Vitruvian's check yet."

Not a schema change (2026-11-04, D181): `plan-check` refuses a stated load the person doesn't own: a weight
not in the item's list, or outside its range, read in the load's own unit with 0.5 for rounding. A blank box
vouches for nothing, so a load there traces as any number does. A weight `check_load` reads needs no tracing:
any weight across an adjustable range is the user's own and in no brief.

Not a schema change (2026-11-04, D181): the brief's `heaviest` becomes `weights_owned`: `{id, label, weights}`
with the exact weights ("35 lb"), or `{id, label, range}` with an adjustable item's ends ("5–50 lb"), in the
user's units and never rounded to a weight the person lacks.

Schema 58 (2026-11-04, D181): Your setup's top-weight box is "Weights you have". Each `plan.setup.equipment`
row's `max_lb` and `max_label` become `weights` (bool) and `weights_label` ("Kettlebells · Weights you have"),
and `plan.setup.labels` trades `max_unit` for `weights_unit` and `weights_hint`. `plan.setup.values.equipment`
reads "35, 53, 75" or "5–50". `profile-save` takes `{"weights": "35, 53, 75"}`, a comma list, or
`{"weights": "5–50"}`, a range, in the user's units or the unit typed, and refuses `max_lb`.
`training-profile.json` stays format 2: an item holds `weights_lb` or `range_lb`, always in pounds, and a
`max_lb` saved before reads as a one-item `weights_lb`, in memory until the next Save. `setup_id` hashes a
one-item list as the top weight it was, so the migration alone never says Your setup changed. `plan.profile_line`
reads "kettlebell 75 lb", "kettlebells 35, 53, 75 lb" or "dumbbells 5–50 lb". A gym's grid opens when an item
has stated weights.

Not a schema change (2026-11-04, D180): v0.1 ships Apple Health only. `onboarding.exports` holds one row,
Definitions' `comes_from` names no Health Connect, and `add` reads a Health Connect.zip as any other zip. The
importer, the `import-health-connect` verb and their tests stay, dormant behind `health_connect.ENABLED`.

Not a schema change (2026-11-04, D180): `health.fitness_status.text` drops its "Last fitness tests …" half and
reads "Due Jan 3, 2027" or "Due today" (every row dates itself; this date shows nowhere else).

Not a schema change (2026-11-04, D180): `plan.profile_line` reads "Your saved setup couldn't be read." over a
corrupt or old-format `training-profile.json`.

Schema 57 (2026-11-04, D180): `intake.note` is new: "Your agent's note: …" when the document left nothing
waiting in Review, else "". A document's height that differs from yours waits in Review ("Height: check it was
read right."), and so does a row a document read differently last time; an export's is skipped and counted in
`status.json`. A duplicate compares within documents, and a review of duplicates alone closes itself.

Schema 56 (2026-11-04, D180): `coach.action` is new: what `coach.link` does ("checkin", "reset" or "coach",
"" with no link). A plan quiet for 15 minutes reads "Your agent started 20 minutes ago. Start over ›", and
`coach-reset` clears the request; a plan.json no check read reads "Your agent wrote a plan but didn't run
Vitruvian's check. Rewrite plan ›". `job_notice` is new: "Your agent didn't answer about Lab report.pdf. Add
it again." or "The import stopped before it finished. Add the file again.", else "". A dead import's
`import.state` reads "failed". `coach` removes plan.json and plan-check.json once it has read the last
reasons. An Add and a plan never overlap: each refuses while the other runs.

Schema 55 (2026-11-04, D180): `plan.setup.limits_read` is new: "Limits checked: left shoulder, overhead",
"Vitruvian read no body part here. Your agent still reads this line." or "" with no Limits line, painted
under the Limits box and under the setup line. `plan.setup.max_text` (200) caps the setup's text boxes.
Limits is no longer cut in the engine. `plan.setup_changed` also carries "Your numbers changed · Rewrite
plan ›": a plan's `index_id` is a hash of the height, the priority, the kidney line and the stop flags.

Not a schema change (2026-11-04, D180): `plan.sessions[].minutes` reads "about 44 of your 45 min, warm-up
included" and a hold's `prescription` reads "3 × 30 s · rest 60 s · 10 s in reserve" (the key stays `left_s`).

Schema 54 (2026-11-04, D180): `plan.progression` is new: the agent's own line on moving forward, "" on a
plan from before format 7. `reference.terms` is new: `{title, rows: [{text, evidence}]}`, a word a plan
uses that no metric defines, painted after the Labs group. plan.json is format 7 and gains `progression`.

Schema 53 (2026-11-04, D179): `coach.link` is new: "Start check-in ›" when `coach.reason` is "Check-in
today", else "". The Plan tab paints the two as one line, "Check-in today · Start check-in ›", in the
attention color, and the link opens the check-in; any other reason stays a dim line.

Not a schema change (2026-11-04, D179): plan.json is format 6 and gains `accounted`. The brief stays
format 3 and gains `stale` on every row, `to_account`, `per_meal`, `heaviest`, `labs_not_measured`,
`range_status`, `pct_of_ideal`, `readings_30_days`, `previous_plan.sessions` and the anchors; the last
section of this file lists every key. `focus_allowed` is false for the waist, wrist, ankle and arm span.
An empty 30-day mean is null in both blocks, and a gap of zero reads "none". A second plan on one day is
`plans/<date>-2.json`. A lift on a `no_rir` catalog row shows no reps in reserve.

Schema 52 (2026-11-03, D177): `plan.health_notes` is new: the doctor lines as Body and Health show
them, read live, so a note after the plan was written shows and one that clears goes; [] without one.
Painted just under the stop line, plain, outside the agent's words. `plan.checked` is "" under a stop
or while `plan.setup_changed` shows, and drops "limits ✓" when Your setup has Limits text with no body
part read. Since round 25 (review #5) Limits is read phrase by phrase: "limits ✓" only when every phrase holds a
part some catalog exercise loads, a move or a load cap; otherwise each part read gets its own ✓ and the line ends
"not checked: <phrase>, …" ("Checked by Vitruvian: equipment ✓ · left shoulder ✓ · numbers ✓ · not
checked: stiff neck"), and `plan.setup.limits_read` reads "Limits checked: left shoulder · Not checked: stiff neck"
(or "Not checked: stiff neck. Your agent still reads this line."). `plan-check`'s `checked` is the same line, "" under a stop. A failed plan-check counts only
for the plan.json it read: one rewritten since is neither `plan.failed` nor in the next prompt. The
brief is format 3 and gains `health_notes` (`[{id, text}]`: `blood_pressure`, `weight_loss`,
`resting_hr`, in that order), for the agent to write around, never to repeat; plan-check refuses a
line that contradicts an active one. `plan-brief.json` is written in reading order, the person first
and the catalog last, and each `exercises` row is `id`, `name`, `kind`, `targets`, `outdoor`,
`loads_limit` and `isolates_over_ideal`: plan-check reads the rest from the catalog. The agent's
prompts name `--data` and `--units`, so its plan-check and proposal-check keep the window's units.
`plan-check` rebuilds the brief in memory and compares what decides safety: the stop flags, the kidney
line, the priority, the setup, and the saved brief's own `brief_id`. On a difference it writes the new
brief and refuses, naming what moved; a new day or a new weigh-in alone moves none of these.
`coach.enabled` is false and `coach.reason` is "Check-in today" (D178) when the waist is more than 28 days old
and a check-in is due, not under a stop; a record with no waist on the tape reads "A plan needs a
weigh-in and a waist measurement first." like one with no gaps. Nothing else is gated by age.

Schema 51 (2026-11-03, D174–D176): `plan.reasons` is gone and `plan.failed` is new: null, or
`{text, link, passed}` ("Your agent's last plan didn't pass Vitruvian's check.", "Rewrite plan ›",
and "The plan below is your last plan that passed." when an accepted plan still shows, else ""):
plan-check's reasons stay in `plan-check.json` and reach the agent in the Rewrite plan prompt, never
the tab. `plan.text` is "" when `plan.failed` or `coach.reason` already says it. `onboarding.agent_name`
is new (Claude; `agent` stays the command; gone in schema 120). `health.labs[].text` is new: the value with its unit in
its one display spelling ("30 U/L", "5.3%"), and `unit` and `lab_range` are display spellings;
`daily[].mean30` is "—" with no reading in 30 days (the brief then has ""; schema 110: "No data in 30 days"). `review.error_text` is
new: one sentence in place of `errors` (kept for the agent). A review row gains `units_text`
("mg/dL or mmol/L"); a held row's `status_text` is the reason alone. A Definitions group gains
`note` (the ANSUR II ratios, on Body), a row loses `for_the_plan`, and `evidence` is the citations
without their findings; a derived site's `source` names its ratio. `profile-save` refusals gain
`shown`: each refusal by its field's label. Dates read "Nov 2" in every unit system.

Schema 50 (2026-11-03, D173): a review row's `ticked` is gone and `savable` is new: true for a row
to check (the change check) or one fixed to ok, which **Looks right** saves in one click (`approve
<id> <row>`); a held row (unit unclear, out of bounds, no date) has Fix only. `review.all_label` is
"All look right" when two or more rows are savable, else "": it saves them all. `approve` keeps the
review open while a held or savable row still waits (a row already in the record never keeps it
open alone) and returns `open` and `text` ("Saved 1 value to your record.").

Schema 49 (2026-11-03, D173): a Records line is `{date, what, name, proposal, remove, remove_ask,
removed}` in place of `{text, name, proposal, undo}`: date · count · file name in columns, never
the group's heading again ("Oct 18" · "7 values" · "lab.pdf"); under Other documents `what` names
the kind ("DEXA scan · 1 value", "Body scan", "Visit note"); an import's `name` is its export.
`remove_ask` is "Remove 7 values?". A document removed and not restored keeps its line with
`removed: true` (and `remove: false`); the window shows it, as "Removed · Restore", only in the
session that removed it. Each group gains `live` (its lines not removed; `show_all` counts these),
and `records.empty` is true when no group has one. New verb `restore <proposal-id>`.

Schema 48 (2026-11-03, D173): `health.sources` (the "Apple Health, last import …" line) is gone:
every row carries its date and Records lists imports. `health.fitness_link` and `health.fitness_next`
become `health.fitness_status` `{text, due, button}`, Body's tape pattern: "No fitness tests yet",
"Last tests Oct 4 · Next Jan 3, 2027" or "Last tests Jul 22 · Fitness tests today" (the attention
color when `due`), and the button "Start fitness tests" (primary when due) opens the fitness check-in.

Schema 47 (2026-11-03, D173): `body.weight` and `body.body_fat` gain `label`, the row's name: "Weight,
7-day average" ("Weight, 7-day average (5 days)" short of a week) or "Weight" for a single weigh-in,
and "Body fat". `body.weight.note` is always "": no lone "7-day average" in the fourth column.

Schema 46 (2026-11-03, D172): each `plan.sessions[].exercises[]` gains `gear_link` ("Not at my gym"
for a gym setup, "Don't have this" at home, "" for an "other" item, bodyweight or an item the setup
no longer has), `gear_choices` (`[{key, label}]`, the catalog items Your setup has) and `gear_ask`
("Which one is missing?" when there are two, else ""). `plan.setup_changed` is `{"text":"Your setup
changed","link":"Rewrite plan ›"}` when Your setup no longer matches the setup the plan was written
for, else null. An accepted plan keeps `setup_id` (sha256 of the brief's `training_profile`); a
plan from before has its setup from `plan-brief.json` when that is its brief, else none (no line).
New verb `setup-remove <key>`.

Schema 45 (2026-11-03, D171): export. `records.export` is `{"copy":"Copy for your agent ›","pdf":"Save
PDF ›"}`. New verbs `export-copy` and `export-pdf` build one document from the card and the record
(Your details; Body you · ideal · gap; Daily 30-day mean · Date · Ideal; Fitness and Labs latest ·
Date · comparison; then every lab value by date and the body measurements by check-in day; the
date made and the wellness note; no plan, no raw daily data, no charts).

Schema 44 (2026-11-03, D169): the change check. A review row may have status `check` (held by the
change check): `status_text` is the reason, "LDL-C 112 → 250 mg/dL since Oct 17: check it was read
right." (not a schema change, 2026-11-03, D170: a unit change alone no longer holds a row, so
"Different unit from last time …" is gone); `ticked`
false, `fixable` true, and one tick then Approve saves it (only `held` rows are refused).
`review.counts` and `proposal-check`'s `counts` gain `check`. Each fold limit is the metric's
`change_fold` in data/dictionary.json; its evidence is `change_check` in data/sources.json.

Schema 43 (2026-11-03, D168): intake saves on its own. When `proposal-check` passes it saves every
ok row at once (`approved_via` "auto"; each entry keeps its proposal `row`), prints `saved` and
`waiting`, and stamps `proposal-check.json` (`{request_id, ok, at}`); with nothing left waiting the
proposal is archived as approved. `review.rows` holds only rows not saved yet (held, duplicate),
`review.counts` counts those, and `review.saved` is how many saved themselves. `waiting.add` stays
true until the agent's check passes. New top-level `intake`: `{"text":"Added 7 values from your Oct
17 lab report","proposal":"01J…","undo":"Undo"}` or null, until dismissed (`intake-dismiss`), the
next document, or Undo. `approve` archives every value of the document, those saved on their own too.

Schema 42 (2026-11-03, D167): Records is a changelog. `records.documents` is replaced by
`records.groups`: Lab reports · Imports · Typed notes · Other documents, only those with lines, each
`{id, title, lines, more, show_all}`; `lines` are the newest 3, `more` the rest, `show_all` is
"Show all (n) ›" or "". A line is `{text, name, proposal, undo}`: "Oct 17 · Lab report · 7 values"
(the newest reading date of that document's live values), the file's name ("" for a typed note),
and Undo when the values carry a proposal id; an export is one line, "Apple Health · 14 imports ·
last Nov 2", with no Undo. New verb `undo <proposal-id>`.

Schema 41 (2026-11-03, D166): Health › Daily reads 30-day mean · Date · Ideal. Each `health.daily`
row loses `latest` and has `date` again: the day of the newest reading in that row (blood
pressure: the newer of its two), in the format Fitness and Labs use. `health.sources` is the import
line only: D165's "Latest typed reading …" / "Latest reading from a document …" is gone, since every
row is dated. The brief's `wearables` keep each daily metric's `latest` and ISO `date`.

Schema 40 (2026-11-02, D165): Health's three tables share three columns in the same places, the
bold value · its dim context · its comparison. Daily reads 30-day mean · Latest · Ideal: its rows
lose `date`, and HRV's `ideal` is just "Your own trend" (the latest-against-mean words stay in the
brief's `daily_ideals[].trend`). `health.sources` adds, after the import line and " · ", "Latest
typed reading Nov 1" or "Latest reading from a document Nov 1" when the newest daily reading is
not from an import. The brief's steps figures and threshold carry "steps"
(`daily_ideal.brief_unit`). plan-check traces a number written with a unit Vitruvian knows (lb,
kg, g, g/kg, kcal, cm, in, %, bpm, mmHg, steps, h, min, mL/kg/min, ms, and every lab unit in the
dictionary; each with its spellings) only to the same number in the same unit family in the brief
(`python/vitruvian/unit_trace.py`): "55 bpm" fails though 55 is the VO₂ max ideal. Numbers without
a unit keep their rules.

Schema 39 (2026-11-02, D164): the daily ideals, judged on the 30-day mean (data/dictionary.json's
`daily_ideal`; the citations and notes in data/sources.json, from the Daily Evidence of
2026-11-02). Each `health.daily` row gains `ideal` ("≤ 60 bpm", "< 120/80 mmHg", "7–9 h",
"≥ 8,000", "Your own trend (latest above your mean)") and `met` (true, false, or null for HRV and
without a mean); the view paints a met ideal in the accent, as Body's "at ideal". The mean is
judged at the precision shown (whole bpm, mmHg, steps and minutes of sleep). HRV's 30-day mean
uses only the latest reading's source and device. `health.notes` gains "Resting heart rate
averages 30 bpm or less over 30 days: See your doctor." (not a stop flag) and `health.daily_flags`
holds the neutral sleep line ("9 h or more on average, outside the 7–9 h range; not a number to
cut.") and, where two devices reported a day of resting heart rate, sleep or steps in the last 30, which one counts
on such a day ("On days WHOOP and Apple Watch both report resting heart rate, WHOOP's counts.", round 38, G-8). Each
`reference` row gains `direction` ("" outside the daily metrics), and a daily row has
`evidence` and `for_the_plan` as the labs do. The brief (format 2) gains `daily_ideals`: per daily
metric `ideal`, `direction` (at_most, below, range, at_least, own_trend), `threshold`,
`mean_30_days`, `met`, `soft_flag`, `doctor`, `trend` and `note`. plan-check traces numbers with
bpm, mmHg, steps or hours like any number with a unit.

Not a schema change (2026-11-02, D163): every date in `plan-brief.json` is ISO (YYYY-MM-DD): the
labs' `date` (was the display date) and the wearables' new `date` (each row's latest).

Schema 38 (2026-11-02, D163): Your details. The birth year leaves Your setup (`plan.setup` has no
`birth_year`, `year_min`, `year_max` or `focus`; `profile-save` refuses `birth_year`) for
`details.json`. The card gains `details`: `{"title":"Your details","ready":true,"focus":"",
"year_min":1900,"year_max":2026,"recalc":"Every ideal will be recalculated for your new height.",
"labels":{"height","birth_year","birth_year_hint","birth_year_why","save","cancel"},
"values":{"feet":"6","inches":"2","cm":"188","birth_year":"1986"}}`; `focus` is "birth_year"
without one. `details-save {"birth_year":"1986","height":{"feet","inches"}|{"text"}}` saves the
year (required, 1900 to this year) and, when the height differs, appends a new height entry
(`source: "details"`, the check-in's priority), never an overwrite; an unreadable or ambiguous
height refuses with `height` (its `status`, `reason`, `choices`). `onboarding` gains
`has_birth_year`, `birth_year_title`, `birth_year_intro` and `birth_year_button`: the step after
the height. `body.definition_parts` (`before`, `height`, `after`) is the footer line, its height
a link to Your details; the menu gains `{"id":"details","label":"Your details"}`. `coach` with no
birth year refuses `{"ok":false,"error":"Add your birth year in Your details first.","details":true}`
and the window opens Your details with the year focused, Save then starting the plan. A birth year
an older setup kept is read from `training-profile.json` until the next `profile-save` moves it.
The brief's `training_profile` never carries it; `age_years` comes from Your details.

Schema 37 (2026-11-02, D163): Make a plan has no note line. `plan.note` is gone, `coach` and
`plan-brief` take no arguments (`--note` is refused) and the brief has no `note`. The agent's
terminal stays open after the plan passes: the user may reply there, and the agent rewrites
`plan.json` through `plan-check`.

Schema 36 (2026-11-02, D163): Vitruvian holds only dictionary metrics. `health.other` is gone (Health
has three sections: Daily, Fitness, Labs) and the brief's `other_results` with it. A proposal row
with `metric: null` is a format error ("row N: <label> is not a value Vitruvian tracks: leave it
out"); review rows have no `unmapped` status, `counts` no `unmapped` key, and only `ok` rows are
ticked. An entry saved unmapped before D163 stays in `index.jsonl` but is shown nowhere (Records
included) and never carried. "Or type it" follows the same rule.

Schema 35 (2026-11-02, D163): the kidney rule. When the latest eGFR is under 60 (on its day, one
labeled cystatin C beats a creatinine one), the brief's `nutrition.protein_g_per_day` is one
number, 0.8 g per kg of the ideal weight (`low` = `high`), its `basis` names KDIGO 2024, and
`kidney` holds the line "Your kidney result means protein stays moderate. Creatinine-based eGFR
can read low in muscular people or with creatine; ask your doctor, or about an eGFR with
cystatin C." (`kidney` is "" otherwise). plan-check refuses a protein number above it (grams, or
grams per kg above 0.8, in a clause naming protein). An accepted plan keeps the line as
`protein_note`; `plan.protein_note` shows it, dimmed, under the food ("" without the cap).

Schema 34 (2026-11-02, D163): the lab dictionary is the 17 labs of the verified Lab Evidence
(2026-11-02): total cholesterol, LDL-C, HDL-C, non-HDL-C, triglycerides, ApoB, Lp(a) (mass and
molar, never converted), hs-CRP (new, mg/L), fasting glucose, HbA1c, ALT, total testosterone,
TSH, ferritin, hemoglobin, eGFR and vitamin D (25-OH). The plain glucose and fifteen other labs
are gone: a proposal row naming one is a format error, a plain glucose row
(`glucose_fasting` without "fasting" in its name or its fasting field) is refused ("… is not
marked fasting by its name or a fasting field: leave it out"), and a value saved under a removed
metric stays in `index.jsonl` but is never shown or carried. Each lab's `reference` row gains
`role` ("Outcome: a plan can move it." / "Gate: it changes what a plan may do." / "Context:
measured once; a plan adapts to it."), `evidence` (every citation, one per line, "cite: finding")
and `for_the_plan` (the evidence note); all three are "" for any other metric and the view hides
an empty field. The brief's `labs` rows gain `role` (outcome, gate or context) and `note`.

Schema 33 (2026-11-02, D162): the birth year is required. `plan.setup.labels.birth_year` is
"Birth year"; the box comes first in Your setup and Save waits for a year from
`plan.setup.year_min` (1900) to `plan.setup.year_max` (this year), the box's validator bounds.
`plan.setup.ready` is true for a saved setup with a birth year; `plan.setup.focus` is
"birth_year" for one saved without (the box takes the keyboard when Your setup opens).
`profile-save` refuses a setup without a birth year; `coach` refuses one saved without it with
`{"ok":false,"error":"Add your birth year in Your setup first.","setup":true}` and the window
opens Your setup, Save then starting the plan.

Schema 32 (2026-11-02, D160): Make a plan takes one optional line. `plan.note` is
`{"label": "Anything the plan should know? (optional)", "hint": "e.g. traveling, a knee flare-up,
a new diet or medication"}`: a box above Make a plan. `coach` and `plan-brief` take
`--note TEXT` (one line, 300 characters or fewer, whitespace collapsed); the brief carries it as
`note`, as written, "" without one. Since D161 its numbers trace like the setup's (the user's own
answers); schedule and pacing words stay refused in the plan whatever their source.

Schema 31 (2026-11-02, D160): an optional birth year in Your setup. `plan.setup.labels` gains
`birth_year` ("Birth year (optional)") and `birth_year_hint` ("e.g. 1988"); `values.birth_year`
is the saved year as text, "" without one. `profile-save` takes `birth_year` (a year from 1900 to
this year, or blank). The brief carries `age_years` (the youngest the birth year allows today, as the age
gates count it, round 34; null without one); no ideal uses it.

Schema 30 (2026-11-02, D159): "other" equipment has its own line. Each `plan.setup.equipment` row
gains `text` (true for "other") and `text_hint` ("e.g. GHD, landmine"); once "other" is ticked a
one-line box shows, and `values.equipment.other` holds the line. The brief gains
`other_equipment` (the line, "" without one). A plan exercise may use it: `id` "other" with
`item` (in the line), `kind` (lift, hold or cardio) and `loads` (body parts); plan-check applies
the limits to the declared loads and the dose rules by the declared kind, and refuses `item`,
`kind` or `loads` on a catalog exercise. On the Plan tab such an exercise's `gear` is its `item`.
plan.json stays format 5.

Schema 29 (2026-11-02, D159): a gym shows only its name. `plan.setup.labels.edit_equipment`
("Gym missing something? Edit equipment ›") is a link under a gym's text box that reveals the
equipment grid, pre-ticked with `presets.gym`; until then a gym shows no grid and saves the
standard list. `plan.setup.values.equipment_open` is true for a saved gym whose equipment is not
the standard list (its grid shows on open). Home shows the grid as before. Switching between Gym
and Home clears the text box.

Schema 28 (2026-11-02, D158): a named gym's suggestion line. An active plan gains `suggestion`:
one line naming gym equipment Your setup hasn't ticked, "" without one. The brief gains `gym`
(the gym's name-and-town line, "" at home). plan.json stays format 5 with an optional
`suggestion` (plan-check: one line of 120 characters or fewer, only when the brief's `gym` is not
"", naming only equipment the setup lacks; empty under a stop flag). Exercises still use only
ticked equipment.

Schema 27 (2026-11-02, D158): Your setup is simpler. `plan.setup.kinds` is Gym and Home only
(`presets` has `gym` and `home`); a saved Minimal or None setup reads as Home with its equipment.
`plan.setup.place_label` is the text box's visible label (Gym "Gym name and town", Home "Town
(optional)") and the new `place_hint` its placeholder; each `equipment` row gains `max_label`
("Heaviest dumbbell", "Heaviest kettlebell", "" for the others) and `labels.max` is gone.

Schema 26 (2026-11-01, D155): the Health tables read alike and the test chooser is gone. Fitness
rows' `you` is `latest`. `health.fitness_choices`, `health.next_fitness` and `checkin.skip_label`
are gone, and so is the `fitness-skip` verb; `health.fitness_link` ("Fitness tests ›") starts
the fitness check-in (the window's "fitness" view: the check-in with only the quarterly sites)
and `health.fitness_next` ("next Jan 28, 2027", "" until a test is done) follows it, dimmed.
Every check-in offers the three hand tests; an empty box is not done this time. An old
`preferences.json` is ignored, and `checkin-save` and `log-weight` drop its `fitness_skip`
silently (the file goes when nothing else is in it).

Schema 25 (2026-11-01, D150): Why these numbers reads well. Each `reference` row's `inputs` is
replaced by `units` (the canonical unit and at most two common others, from `data/sources.json`,
the user's display unit first: "in, cm", "10³/µL or 10⁹/L"; the parser still takes every
spelling) and `comes_from` ("the check-in, Apple Health, Add a document"). `ideal` puts the number
first: "32.9 in at your height (0.445 × height)", the ratio to three decimals; without a height,
just how it is set ("0.445 × height", "Ideal lean mass ÷ 0.865").

Schema 24 (2026-11-01, D149): Why these numbers is findable. Each `reference` row gains `line`
("Waist · ideal 32.9 in ›": the label and the ideal in a few words, or `data/sources.json`'s
`short` where Vitruvian sets none: "no ideal", "your lab's range") and `line_open`, the same line
ending "⌄". The window shows every row as its line; clicking one opens its full entry, one at a time.

Schema 23 (2026-11-01, D146): onboarding offers both health exports. `onboarding.apple_steps` is
replaced by `onboarding.exports`, `[{"title", "steps": [...]}]`: Apple Health export.zip, then
Android Health Connect.zip.

Not a schema change (2026-11-01, D147): plan.json is format 5. A hold states `left_s` in place of
`rir`, and its `prescription` reads "3 × 30 s · rest 60 s · stop with 10 s left"; plan-check refuses
`rir` on a timed item. An accepted format-4 plan still shows, a hold's reps in reserve left out.

Schema 22 (2026-10-31, D139): a fixed hover. `quick.rows` are always Weight, Waist and Body fat, in
that order: `you` is a dash ("—") until it is known, `ideal` always shows, and Body fat's `note` is
its source ("DEXA Oct 22") or "estimate". No ranked site rows.

Schema 21 (2026-10-31, D135): `reference`, Why these numbers: one read-only row per metric (what,
why, ideal, source, measure, inputs) built from the dictionary and `data/sources.json`.

Schema 20 (2026-10-31, D132, D138): any document, and Or type it. `review.empty` and
`review.empty_text` ("Nothing Vitruvian tracks was found in this document.") show an empty proposal
with one Done button; the `add-text` verb sends a typed note through the same intake as a file;
`add` takes WebP, GIF and Markdown too.

Schema 19 (2026-10-31, D137): Body is facts only. `body.phase` (its word and its coaching line) is
gone: fat to lose, muscle to build, the weight and body-fat rows and the tape table remain. The plan
owns direction; `numbers.phase` stays for the oracle and the weight-loss note.

Schema 18 (2026-10-31, D137): specific plans. plan.json is format 4: a lift states `sets`, `reps`
(a number or [low, high]), `rest_s` and `rir`, a hold `seconds` in place of reps, cardio `minutes`
and `effort` (easy or moderate by the talk test, or intervals with `hard_s` and `easy_s`); `intensity`
and the free-text `prescription` are gone. Each session's `minutes` is its estimated time (sets ×
(reps × 4 s + rest) + cardio minutes + a 5-minute warm-up) against the setup's, and each exercise's
`prescription` is the engine's line from that dose. A format-3 plan still shows its own text.

Schema 17 (2026-10-31, D134): no evidence hedge on a screen. A check-in site loses `ideal_note`; no
fitness `ideal` carries "*" and `fitness_footnotes` holds only where an unmeasured value comes from;
the estimated body fat's `note` is "estimate" and `headline_source` "both estimated from waist and
weight" (no "±4 points"). The README's "Definitions" carries the evidence.

Schema 16 (2026-10-31, D130): the dropdown's `weight` gains `save` ("Save", its own button beside
the box; Enter still saves) and `add.label` is "Add a document", as in the window header and the menu.

Schema 15 (2026-10-31, D125–D128): the plan's `actions` become `habits` (painted under "Habits");
`focus` may start with "Waist" or be "Hold"; each session exercise gains `bad_weather` ("" when
none) and its `gear` comes from the exercise catalog. plan.json is format 3 (catalog `id`s,
`habits`, `bad_weather`); the brief gains `priority`, `town` and `exercises`.

Schema 14 (2026-10-31, D124): Your setup is set in Vitruvian. `plan.setup` is the form the Plan
tab shows in place (labels, choices, presets, saved values); `profile-save` takes the setup's
fixed keys; `coach` refuses with `"setup":true` when none is saved (the window opens Your setup;
under a stop flag none is needed). The agent asks nothing.

Schema 13 (2026-10-31, D119–D122): the index first. `bar.state` is `empty` · `review` ·
`checkin_due` · `importing` · `index` · `needs_data` (no `cut`/`build`/`maintain`/`coaching`;
the figure spins only while importing). `quick.status` is always the waist line; `quick.lines` are
`{"text","attention"}` (the check-in, "N to review", "Importing…"). The dropdown loses
`status_action`, `week` and `coach`; its check-in and review are links under the waist line.
`coach` is `{"label":"Make a plan","enabled","reason"}` (no `stopped`); the plan loses `phase`,
`phase_line`, `note`, `levers` and the stopped state, and gains `profile_line`, `stop`, `sessions`
and `food`. The `report` verb is gone; `plan-brief` and `profile-save` are new; `plan.json` is
format 2.

Schema 12 (2026-10-31, D112): `waiting` says which jobs still wait for their own result,
`{"agent_test":false,"add":true,"import":false,"coach":false}`: the test until `agent-test.json`
says ok, Add until a proposal newer than its request (10 minutes at most), an import while
`status.json` says starting or running, Make a plan until a plan passes plan-check after its
request (2 hours; a failing first draft does not end it). The
bar and the window re-read the card every 2 s while their job, or any job the card names, waits,
and stop at its result or after 10 minutes. A finished import's `status.json` is never a job.

Schema 11 (2026-10-31, D110–D111): a review row's `name` is the label as written, plus " · " and
the mapped name only when they differ (`metric_label` stays, unpainted);
`body.headline` loses `note` and `body.headline_source` says once where both gaps come from
("both from DEXA, Oct 22", "both estimated from waist and weight (body fat about ±4 points)"); the
Body table's body-fat `note` is then "".

Schema 10 (2026-10-31, D109): `plan.phase_line` says what the plan's phase is ("Lose fat while
building muscle. Strength training and protein are part of every cut."), the same line as
`body.phase.explain`, which no longer repeats the gaps' numbers.

Schema 9 (2026-10-31, D107–D108): lead with the tape and the scale. `quick.status` (and the
dropdown's) is "Waist: 3.4 in to your ideal" in a cut, the site furthest under ideal in a build,
"At your ideal" in maintain, "Measure your waist to start" before any waist; `quick.title` is
gone, `quick.header` heads the You / Ideal table and rows carry `note`; `body.headline` is "Fat
to lose" and "Muscle to build" with a `note` saying measured ("DEXA Oct 21") or estimated; the
body-fat note names what measured it; the report's `gaps.basis` says which the gaps are.

Schema 8 (2026-10-31, D105): no schedule. The plan loses `week`, `pace`, `chart` and the Pace
lever; `replan`/`replan_attention` become `note`/`note_attention` ("Your phase is now … Re-plan
with Coach." to act on, or "Calories updated from your recent trend." as information); the hover
loses its plan line.

Schema 7 (2026-10-30, D93–D103): `body.phase.explain`; the plan's `rate` becomes the last lever,
`{"label":"Pace",…}`, and `plan.replan_attention` says whether `replan` is to act on;
`onboarding.height_intro` and `height_button`; the dropdown's weight `placeholder` is the last
weight ("Last 199.8", or ""); `coach.label` is "Re-plan" whenever a plan exists, blocked or not,
and the menu's coach row carries it; a review row's `status_text` is "" when it is simply ready.

Schema 6 (2026-10-30, D82): an unmeasured fitness value is "—"; fitness rows drop `skippable`;
`health.fitness_footnotes` (a list, for the rows shown) replaces `fitness_footnote`, and
`health.fitness_choices` replaces `fitness_hidden` and the skip and show labels.

Schema 5 (2026-10-30, D70–D75): `body.tape` always lists every site (`measured`), `body.tape_status`
replaces `tape_missing`/`last_tape`/`next_tape`/`due`; check-in sites carry `boxes` and
`third_label`; fitness rows carry `measured` and `skippable`, VO₂ max is not a check-in site, and
`health` gains `fitness_footnote`, `fitness_hidden` and the skip labels.

Schema 4 (2026-10-30, D65): `dropdown.status_action`; `dropdown.checkin` is null unless a
check-in is due and is not the status line; `dropdown.week` carries only the actions.

Schema 3 (2026-10-30, D63): the bar has four layers — hover glance (`quick`), left-click
dropdown (`dropdown`), right-click menu (`menu`), the full window. `log-weight` adds `saved`.

Schema 2 (2026-10-30, D59): the bar is the figure alone; `bar.text` is gone and the state's
words are `quick.status`. `importing` now turns the circle too.

The QML paints exactly what this file lists; it never adds, rounds, compares,
converts or formats. Every string is final display text in the user's units.
`bin/vitruvian card` prints the card; every other verb prints one JSON object
and the window re-reads the card afterwards. Changing a field means a schema
bump and, in the same commit, this file, the engine tests, the oracle and the QML.

Global options on every verb: `--data PATH` (the widget's `dataPath`, `""` = default)
and `--units auto|us|metric` (the widget's `units`). Tests pin today with
`VITRUVIAN_TODAY=YYYY-MM-DD`.

## Top level

| Field | Type | Example | Meaning |
|---|---|---|---|
| `schema` | int | `5` | this contract |
| `units` | `"us"`\|`"metric"` | `"us"` | the system in force |
| `folder` | string | `"/home/u/.local/share/vitruvian"` | the data folder (the QML watches `<folder>/index.jsonl`, which fires for any change in the folder) |
| `exists` | bool | `true` | the folder exists |
| `sample` | bool | `false` | the folder holds `SAMPLE`: show the SAMPLE DATA badge |
| `start_view` | string | `"onboarding"`\|`"review"`\|`"body"` | the view the window opens on |
| `zoom` | number | `1.1` | the window's zoom, 0.8 to 1.5 (round 32); the bar and the hover card keep their size |
| `theme` | object | `{"attention":"#e0af68","attention_cue":false,"hint":"#5f6580","border":"#6b7290","link":"#7aa2f7","on_accent":"#1a1b26","urgent":"#f7768e"}` | the "needs attention" color (D22) and the colors Vitruvian paints from the theme, each nudged only where it falls short (D204) |
| `bar` | object | see Bar | the bar figure's state |
| `quick` | object | see Quick view | the hover card |
| `body` | object\|null | see Body | null until a height exists |
| `checkin` | object | see Check-in | the guided check-in |
| `onboarding` | object | see Onboarding | |
| `health` | object | see Health | P2 |
| `records` | object | see Records | P2 |
| `review` | object\|null | see Review | the pending proposal, P2 |
| `import` | object\|null | `{"state":"running","message":"Importing"}` | the last `status.json` (P2) |
| `coach` | object | `{"enabled":true,"label":"Make a plan","reason":"","link":"","nudges":[]}` | Make a plan (D122), on the Plan tab and the menu only; disabled with `reason` while a plan or a document job runs, or until a waist and a weight were each recorded once (`link` "Start check-in ›"); never for old numbers or values waiting in Review (schema 104). `nudges`, only while it is enabled, each `{text, link, action}`: an old waist or weight ("Your waist is from Nov 12. A check-in would sharpen this plan", "Start check-in ›", `checkin`) and values waiting in Review ("6 values waiting in Review aren't in this plan", "Review ›", `review`) |
| `plan` | object | see Plan | P3 |
| `dropdown` | object | see Dropdown | the left-click dropdown (D63) |
| `menu` | object | see Menu | the right-click menu (D63) |
| `waiting` | object | `{"agent_test":false,"add":true,"import":false,"coach":false}` | jobs still waiting for their result (D112) |
| `checkin_draft` | object\|null | `{"id":"mx1-k2","state":"kept","draft":{…},"taken_on":{}}` | the check-in's draft on disk (schema 81): `open` while one runs, `kept` when leaving it saved nothing; `taken_on` (schema 98) `{site: "Taken on Oct 15: it is saved under that day."}` for each reading taken on an earlier day |
| `local_model` | object\|null | `{"title":"The local model (Qwen3 30B) is still running on this computer and holding about 20 GB of memory.","details":"If you stop it, it stops for every app that uses it.","text":"The local model (Qwen3 30B) is still running on this computer and holding about 20 GB of memory. If you stop it, it stops for every app that uses it.","link":"Stop the local model","action":"local-model-stop","attention":false}` | schema 114 (D530); `title` and `details` since schema 116 (D538), the window's prompt painting `title` in bold, `details` under it and `link` as its button: while the model the last local read used still runs once that read has ended (checked, stopped, past its wait or at the floor), never during a read, once the model has stopped, for a document the default agent read, or for one a paired computer's model read (schema 120); the window paints it under the header on every tab, its link running `action`. At the floor: "This computer ran short of memory, so Vitruvian stopped waiting for this read. Nothing from it was saved. The local model (Qwen3 30B) is still running on this computer. If you stop it, it stops for every app that uses it.", `attention` true (and `job_notice` ""). Without Omarchy's measure of the model: "The local model (Qwen3 30B) is still running on this computer. If you stop it, …". The card asks `omarchy models status --json` only in that case, for at most 5 s |
| `setup_change` | object\|null | `{"title":"Your agent changed Your setup:","details":"4 days a week, Monday to Thursday.","text":"Your agent changed Your setup: 4 days a week, Monday to Thursday.","undo":"Undo","keep":"Keep"}` | schema 117 (D539): Ask your agent's `ask-set-days` changed the days a week and which days, after the person's yes; the window paints it under the header on every tab as a prompt, `undo` running `setup-undo` (the days as they were, the plan untouched; its result's `text` is "Your setup is back to 3 days a week.") and `keep` running `setup-keep`. null once answered (Undo, Keep, or the person's own save of Your setup), or once Your setup's days differ from the change; a plan passing leaves it (round 71) |
| `window_notice` | object\|null | `{"id":3,"text":"Your check-in so far is saved.","good":true}` | what leaving a check-in saved, shown once (schema 81) |
| `numbers` | object | | raw values for the oracle; **the QML never reads it** (D23) |

## Bar

```json
{"attention":false,"spinning":false}
```
The bar shows the figure and nothing else (D59), and only the index (D119). `attention: true` (a review waits or a
check-in is due) paints the whole figure in `theme.attention`; `spinning: true` (importing, the bar not lit) pulses the
glyph; otherwise the theme's colors. Both are false with no height. Nothing about a plan or a phase.

## Quick view (`quick`)

```json
{"status":"Waist: 3.4 in to your ideal",
 "header":{"you":"You","ideal":"Ideal at 6′2″"},
 "rows":[{"label":"Weight","you":"200.6 lb","ideal":"206.9 lb","note":""},
         {"label":"Waist","you":"36.3 in","ideal":"32.9 in","note":""},
         {"label":"Body fat","you":"18.6 %","ideal":"13.5 %","note":"DEXA Oct 21"}],
 "lines":[{"text":"Check-in due Nov 13","attention":false},{"text":"1 to review","attention":true}],
 "footer":"Click for actions · right-click for the menu"}
```
`status` leads the card and is always the waist (D107, D119): "Waist: 3.4 in to your ideal",
"Waist: at your ideal" (inside the allowable error), or "Measure your waist to start"; `""` with
no height. It is never in the attention color. When the window cannot use a card it shows its own
refusal reason as the status line instead, in the attention color (D60, D61). `lines` come after
the table: "Check-in due today" (attention) or "Check-in due Nov 13", then "N to review" (attention),
then "Importing…"; paint a line in `theme.attention` when its `attention` is true.

The table: `header` heads the You and Ideal columns (null with no height, and the QML hides it
with no rows). Rows, always and in this order (D139): Weight, Waist, Body fat. `you` is "—" until
the value is known (no weight, no waist, or no body fat to measure or estimate); `ideal` always
shows. Body fat's `note` names what measured it ("DEXA Oct 21") or says "estimate" (the tape
estimate, also used when no measurement is from the last 28 days); Weight's says "7-day average" when it is one
(schema 112); Waist's is "". No
ranked or changing site rows: the full table lives on Body. No fat-to-lose or muscle-to-build
rows (those live in the window). No plan, phase or tips (D119).

## Dropdown (`dropdown`, D63): left-click on the figure

A KeyboardPanel under the figure (Omarchy's bar-dropdown pattern); Esc closes it; the hover
card is hidden while it is open. With no height: `{"setup":true,"setup_label":"Set up Vitruvian ›"}`
and nothing else. Otherwise, painted top to bottom:

```json
{"setup":false,"status":"Waist: 3.4 in to your ideal",
 "weight":{"label":"Weight today","unit":"lb","placeholder":"Last 199.8","save":"Save"},
 "checkin":{"text":"Check-in today · Start ›"},
 "review":{"text":"5 to review ›"},
 "add":{"label":"Add a document"},
 "open":{"label":"Open Vitruvian ›"}}
```
The index only (D119): the waist line (plain text), the weight box, then links for a due check-in
(`checkin`, "Measure your waist to start ›" before any waist) and a waiting review (`review`), each
null when there is none, Add a document (D130: never "+ Add", which read as adding a weight) and Open Vitruvian. No plan, phase, actions or Make a plan. The
weight box and its `save` button (D130; Enter still saves) run `log-weight <value> <unit>` and shows its `saved` line ("Saved · 7-day average
200.6 lb"), or its `reason` ("Double-check? …", Enter again sends `--confirm`). With no usable card
the dropdown shows the refusal reason and Open Vitruvian only.

## Menu (`menu`, D63): right-click on the figure

```json
{"title":"Vitruvian","items":[{"id":"log_weight","label":"Log weight"},{"id":"checkin","label":"Start check-in"},
 {"id":"add","label":"Add a document"},{"id":"coach","label":"Make a plan"},{"id":"ask","label":"Ask your agent"},
 {"id":"details","label":"Your details"},{"id":"open","label":"Open Vitruvian"},{"id":"folder","label":"Open data folder"}]}
```
Shown with `omarchy-menu-select <title> <label>…`; the chosen label maps back to its `id`.
`log_weight` opens the dropdown with the weight box focused; `checkin`, `add`, `open` open the
window there; `coach` opens the window's Plan tab with Make a plan's question, and `ask` opens the window with Ask your
agent's (round 69, D533: payload `"confirm"`): the bar never runs `coach` or `ask`, so both end at the window's one
question, which also says why a job can't start; `folder` opens the data folder. With no height the only row is `{"id":"setup","label":"Set up Vitruvian"}`. The window's header offers Ask your
agent, beside Add a document, exactly when this menu holds the `ask` row: the row is its content, with no field of its
own and no schema change (round 67).

## Body (`body`)

```json
{"height":"6′2″",
 "headline":[{"id":"fat","label":"Fat to lose","value":"9.4 lb"},
             {"id":"lean","label":"Muscle to build","value":"15.7 lb"}],
 "headline_source":"both from DEXA, Oct 21",
 "needs":"",
 "weight":{"label":"Weight, 7-day average (5 days)","you":"214.6 lb","ideal":"206.9 lb","note":""},
 "body_fat":{"label":"Body fat","you":"18.6 %","ideal":"13.5 %","note":"","kind":"measured"},
 "tape":[{"id":"waist","label":"Waist","you":"36.0 in","ideal":"32.9 in","gap":"+3.1 in","pct":"109 %",
          "measured":true},
         {"id":"neck","label":"Neck","you":"—","ideal":"16.1 in","gap":"—","pct":"—",
          "measured":false}],
 "tape_status":{"text":"Last check-in Oct 28 · Due Nov 11","due":false,"button":"Start check-in"},
 "ffmi_note":"",
 "notes":[]}
```
`headline` is empty and `needs` says "Needs a weigh-in and a waist measurement" until both
exist. `headline_source` says once which the gaps are (D108, D111): measured body fat → "both
from DEXA, Oct 21" ("a measurement") and values to 0.1; the tape estimate → "both
estimated from waist and weight" and "about 9 lb", a whole number (no "±4 points" on a screen, D134;
the body-fat row's estimate `note` is "estimate").
With gaps shown, the body-fat row's `note` is "" (the source is not said twice). `weight`/`body_fat` are null without data. `tape` is every site, always (D73): measured
sites first, over-ideal first, then the rest with their ideal at this height and "—" for You, Gap
and % of ideal. `tape_status.text` is "No check-in yet", "Last check-in Oct 28 · Due Nov 11" or
"Last check-in Oct 15 · Due today"; the button comes first, then this line, in the attention color when `due`.
`notes` (P2) holds health-note strings for this view.

## Check-in (`checkin`)

```json
{"fitness_due":true,
 "height":{…site…},
 "sites":[{"id":"waist","label":"Waist","unit":"in","readings":2,"cadence":"biweekly","included":true,
           "instruction":"At the navel, standing relaxed, …",
           "lead":"Measure your right side, with the same tape each time.","last":"36.0 in · Oct 16","ideal":"32.9 in",
           "allowable":"0.47 in","boxes":["Reading 1","Reading 2 (optional)"],"third_label":"Reading 3"}]}
```
`sites` is in check-in order (weight first). `included: false` sites are not asked
(once-only sites already measured; the fitness block, offered when `fitness_due`).
`readings`: how many boxes (calf 3); `boxes` are the labels above them ("Reading 1", "Reading 2
(optional)"; calf "Reading 1"–"Reading 3"; one-reading sites "Reading"), and `third_label` heads the
third box when the engine asks for it. The unit is shown outside the box (D75). VO₂ max is never a
check-in site; the three fitness sites (`cadence: "quarterly"`) are optional: an empty box is not
done this time, and nothing is saved for it (D155).

### `checkin-save <json>` (input; D7)

```json
{"date":"2026-10-30","source":"checkin","dry_run":true,"draft_id":"mx1-k2",
 "confirm":[{"site":"waist","reading":{"readings":["40","40"],"unit":"in"},"day":"2026-10-30"}],
 "values":{"waist":{"readings":["36","36.1"],"unit":"in"},"weight":{"readings":["214.6"],"unit":"lb"}}}
```
`source`: `checkin` | `onboarding` (the height). `date` defaults to today. Readings are passed as
typed: the engine reads 35.75, 35 3/4, 35-3/4, 35¾ (and comma decimals in metric) (D69). The
height may instead be `{"feet":"6","inches":"6"}` (the US boxes) or `{"text":"198"}` (the metric
box); the feet box also takes 5'11", 5' 11", 5 11, 5ft 11in, 71 in, 180 cm. Output:

```json
{"ok":false,"date":"2026-10-30","saved":[],
 "results":{"waist":{"status":"needs_third","reason":"The two readings differ by more than 0.6 in: take a third."},
            "weight":{"status":"ok","text":"214.6 lb"}}}
```
`status`: `ok` (`text` is the value read back, e.g. "5′11″") · `needs_third` (show a third box) ·
`confirm` (show `reason` and "Press Enter to keep it."; Enter on the same reading sends it again with the answer
`{"site","reading","day"}` in `confirm`, `day` the answer's `date`; any change to the reading, its unit or its site, and
any reopen, drops the answer) · `ask` (show `reason`, "5 ft 11 in or 5.11 ft?" or "Is that 91 lb or 91 kg?", and one
button per `choices[]` entry, `{"label","feet","inches"}` for the height or `{"label","unit","readings"}` for a
weight's unit; a height choice is sent back as the height, a unit choice as the answer for its own `readings` in that
unit) · `refused` (show `reason`). With `dry_run` nothing is
written; without it every `ok` site is saved and listed in `saved`.

### `log-weight <value> [unit] [--confirm]`

`{"ok":true,"status":"ok","text":"7-day average 214.1 lb","saved":"Saved · 7-day average 214.1 lb"}`, or `{"ok":false,"status":"confirm","reason":"Double-check? …"}`. `--confirm` is the answer for exactly the value and unit on its
command line; a unit button sends the number it shows.

## Onboarding (`onboarding`)

```json
{"has_height":false,"has_checkin":false,"agent":"claude","agent_set":true,"agent_test":"none",
 "exports":[{"title":"iPhone: Apple Health export.zip","steps":["On the iPhone: Health → your picture → Export All Health Data → Export.","…"]},
            {"title":"Android: Health Connect.zip","steps":["On the phone: Health Connect → Backup and restore → Export, and save Health Connect.zip.","…"]}],
 "height_intro":"Enter your height. Vitruvian works out the ideal male build for it: one shape, defined at 5′11″ (1.80 m) and scaled exactly to you.",
 "height_button":"Continue"}
```
The window walks: height (required) → first check-in (skippable) → agent (name, **Test it**,
or **Choose an agent** when `agent_set` is false) → Health data (optional): both exports, one pick button.

## Health (`health`, P2)

```json
{"daily":[{"id":"resting_hr","label":"Resting heart rate","mean30":"60 bpm","date":"Oct 29","ideal":"≤ 60 bpm","met":true},
          {"id":"bp","label":"Blood pressure","mean30":"126/80 mmHg","date":"Oct 29","ideal":"< 120/80 mmHg","met":false}],
 "fitness":[{"id":"vo2max","label":"VO₂ max","latest":"—","measured":false,"ideal":"55 mL/kg/min","date":""},
            {"id":"pushups","label":"Push-ups","latest":"32","measured":true,"ideal":"41","date":"Sep 30"}],
 "fitness_footnotes":["VO₂ max comes from a watch or a lab test."],
 "fitness_status":{"text":"Due Dec 30","due":false,"button":"Start fitness tests"},
 "labs":[{"id":"ldl_c","label":"LDL-C","text":"104 mg/dL","date":"Oct 14","lab_range":"<100"}],
 "notes":["Evaluation by a healthcare professional may be helpful."]}
```
Labs show the value, unit and range **as written** (never interpreted, §6.10 step 7). Every table
reads its value · Date · its comparison under matching headers (Daily: 30-day mean · Date · Ideal;
Fitness: Latest · Date · Ideal; Labs: Latest · Date · Lab's range; D155, D165, D166; D163 removed
Other results). Fitness shows every test; `latest` is the value or "—", as on the Body view. Under the
table, `fitness_footnotes` says where an unmeasured value comes from (VO₂ max), for the rows shown only;
no ideal carries an evidence mark (D134). Under it, `fitness_status` is one line and the
"Start fitness tests" button, as Body's tape line (D173). Text wraps; nothing is cut off (D72).

## Records (`records`, P2)

```json
{"groups":[{"id":"labs","title":"Lab reports","show_all":"Show all (5) ›",
             "live":5,
             "lines":[{"date":"Oct 17","what":"7 values","name":"lab.pdf","proposal":"01J…","remove":true,
                       "remove_ask":"Remove 7 values?","removed":false,
                       "review":false}],
             "more":[…]},
            {"id":"imports","title":"Imports","show_all":"","live":1,
             "lines":[],"more":[],
             "sources":[{"source":"apple_health","text":"Apple Health · last import Nov 2","show_all":"Show all (2) ›",
                         "live":2,"runs":[{"date":"Nov 2","what":"312 values","name":"export.zip","proposal":"01J…",
                                           "remove":true,"remove_ask":"Remove 312 values?","removed":false}]}]}],
 "empty":false,"folder":"~/.local/share/vitruvian"}
```
`folder` is the data folder as a person reads it: from "~" under the home folder, the full path elsewhere, a word joiner
after a hyphen inside a name (schema 99).
Undo is keyed by the proposal id, never the sha256 (identical typed notes share one). It appends one
entry per live value of that document, `{"void":true,"supersedes":<id>,"source":"undo","undo":<proposal id>}`;
a voided entry's own `supersedes` no longer counts, so what it had replaced is current again. A
review still waiting for that document is discarded. An import run's id removes that run (schema 74). The window calls
it Remove (D173): one click turns the word into "Remove 7 values? Yes · No" for about five seconds
(Esc puts it back); Yes runs `undo`. `restore <proposal-id>` appends one
`{"void":true,"supersedes":<a Remove void's id>,"source":"restore","restore":<proposal id>}` per
Remove void that still counts, so exactly those values are live again; a void withdrawn by a later
void no longer counts (the index is read newest first). The banner right after adding keeps "Undo".

## Review (`review`, P2): the pending proposal

```json
{"id":"01J…","document":"lab.pdf","ok":true,"notes":"",
 "count":1,"empty":false,"empty_text":"","all_label":"",
 "rows":[{"row":2,"name":"LDL-CHOLESTEROL · LDL-C",
          "as_written":"104 mg/dL","value_as_written":"104","unit_as_written":"mg/dL","converted":"104 mg/dL → 104 mg/dL","date":"Oct 14","lab_range":"<100",
          "status":"check","status_text":"LDL-C 112 → 400 mg/dL since Oct 17: check it was read right.",
          "savable":true,"clean":false,"fixable":true}]}
```
A fasting glucose row's `name` says what makes it fasting (D153): "GLUCOSE · Fasting glucose
(Fasting: Y)", "Glucose, Fasting · Fasting glucose (the test name says fasting)". The test name or
the row's optional `fasting_as_written` (the report's fasting field as printed) must say fasting;
a plain glucose is refused (D163). An approved entry keeps the field as `orig.fasting`.
`ok: false` means the proposal has format problems (`errors`): show them and offer Discard only.
`status`: `ok` (ticked) · `duplicate` (unticked) ·
`held` (unticked; `fixable`: offer value, unit and date boxes → `fix-row`). Approve sends the
ticked rows: `approve <id> <row>… --via window`. `empty` (D132): the agent read the document and
proposed `rows: []`; the view shows `empty_text` ("Nothing Vitruvian tracks was found in this
document.") and one Done button, which runs `discard <id>`.

## Definitions (`reference`, D135)

```json
{"title":"Definitions","intro":"What each number is, …","link":"Definitions ›",
 "groups":[{"id":"body","title":"Body","rows":[{"id":"waist","label":"Waist","what":"Your waist girth at the navel.",
   "why":"…","ideal":"32.9 in at your height (0.445 × height)","source":"0.445 × height, Vitruvian's choice, …",
   "measure":"At the navel, standing relaxed, …","units":"in, cm","comes_from":"the check-in, Apple Health, Add a document",
   "line":"Waist · ideal 32.9 in ›","line_open":"Waist · ideal 32.9 in ⌄"}]},
  {"id":"fitness",…},{"id":"daily",…},{"id":"labs",…}]}
```
One row per dictionary metric, every field filled (a test fails otherwise); a lab also has
`role` and `evidence` (D163, D174: citations only), "" elsewhere. `ideal` is computed (a
ratio × height and its value at the user's height, the weight, lean mass and body-fat anchors, a
fitness ideal) or, where Vitruvian sets none, `data/sources.json`'s line; `measure` is the
check-in instruction when there is one; `units` shows at most three units and `comes_from` the
ways in. The window's footer shows `link` on every view but onboarding; it swaps in the read-only view, every
row as its `line`, whose ‹ Back returns to the view it came from, at the place it was scrolled to.
A metric's name in Body (the weight, body-fat and tape rows) or Health (daily, fitness and lab rows,
by their `id`) opens the view with that row open and scrolled into view (D149).

## Add verbs (P2)

| Verb | Output |
|---|---|
| `add-ask <file>...` | a drop asks first (round 36; round 35, M12): starts nothing, and says what the drop would do: `{"ok":true,"kind":"add","title":"Send lab report.pdf to Claude?","details":"Claude reads all of it, including your name and anything else on it. Claude sends it to Anthropic, unless you set Claude up with another provider.","text":"Send lab report.pdf to Claude? Claude reads all of it, including your name and anything else on it. Claude sends it to Anthropic, unless you set Claude up with another provider.","button":"Send to your agent"}` (who else receives it is said as Ask your agent's question says it, D535; with no agent set, "your agent" and no such sentence), or for one health export `{"kind":"import","text":"Import export.zip? Vitruvian reads this export itself: nothing in it leaves your computer.","button":"Import"}`. The window paints it as its prompt under the header (D538): `title` in bold, `details`, the button and Cancel; the button (or Enter) runs `add` or `add-many`, Cancel (or Esc) runs nothing. Each also names its reader (round 73, #17946): `"reader"` is `"agent"`, `"local"` or `"import"` (Vitruvian itself, for an export), `"how"` the flags the button passes with it (`["--reader","agent","--agent","claude"]`, the default agent by its line; `["--reader","local","--local-model","qwen3-30b-a3b"]`; `["--reader","import"]`), `"changed"` the line the window says in its place when the person picks another reader while it is open ("You changed the reader, so nothing was read. Add it again."), and `"watch"` the files whose change can change its reader: `preferences.json`, the default agent's file and the file of the local model Omarchy pins. A change to any while it is open runs `add-ask-check`. The local model's question names the model and the computer that runs it (schema 120): `"title":"Read lab.pdf with the local model (Qwen3 30B) on this computer?"`, `"details":"It reads all of it here, and nothing leaves this computer."`, `"button":"Read with Qwen3 30B on this computer"`; for one a paired computer runs, "Read lab.pdf with the local model (Qwen3 30B) on den, a paired computer?", "It goes to that computer over your network, and nothing goes to a provider." and "Read with Qwen3 30B on den". Several files ask once, each file and where it goes in `files`, the files its Add adds in `paths` (schema 126). With the local model chosen and gone since, it asks nothing: it is refused with `reader.GONE` ("The local model isn't set up any more, so nothing was sent. …"), which the window says in the question's place (round 73) |
| `add-ask-check <flags>` | (round 73, #17946) a question's `how`, asked when what it was built on changes: `{"ok":true,"withdraw":"","ask_again":false}` while it names the reader that would read now, else the line the window says in its place, the question gone: "You changed the reader, so nothing was read. Add it again." or "Your default agent changed, so nothing was read. Add it again."; or, with `ask_again` true, "The local model changed since Vitruvian asked, so nothing was sent. Ask again.", over a new question about the one it is now (schema 120); an export's question never changes by these. Reads nothing, starts nothing, never creates the folder |
| `add-many <file>...` | several files at once (D243): documents together to the agent, the first export to its importer, ten files at a time (schema 126); `not_added`, `text` |
| `add <file>` | any document (D132): PDF, PNG, JPG, WebP, GIF, TXT, MD, CSV; `{"ok":true,"kind":"add","request_id":"…","agent_name":"Claude","launched":true,"command":[…]}`; for a health export, recognized by its content (D140: Apple's `export.zip`, Android's `Health Connect.zip`): `{"ok":true,"kind":"import","name":"Apple Health"\|"Health Connect",…}`, the job `import-apple-health` or `import-health-connect`. Any other zip (D239) answers either way and, when it held files Vitruvian didn't add, `not_added` (`[{"name","why"}]`) and `text` ("Not added from labs.zip: IMG_0001.heic, IMG_0002.heic, IMG_0003.heic and 3 more (Vitruvian can't read that file type)."; a document beside an export: "only the export in a zip is imported: add it on its own"), which the window appends to its line (round 30, M13). Refusals: `{"ok":false,"error":"…"}`; no agent: plus `"pick":["omarchy-agent","--pick"]` |
| `add-text <text>` | Or type it (D138): the text, stamped "Typed by the user in Vitruvian on YYYY-MM-DD:", is saved as `docs/<sha256>.txt` named "Typed note, Oct 31, 2026" and sent like `add`; same output and refusals; empty or over 2,000 characters is refused |
| `proposal-check` | `{"ok":bool,"errors":[…],"unknown_keys":[…],"rows":[…],"counts":{…},"saved":5,"waiting":1}`, exit 1 when not ok (then nothing is saved); writes `proposal-check.json` (D168) |
| `intake-dismiss` | `{"ok":true}`: hides the `intake` banner (D168) |
| `setup-remove <key>` | `{"ok":true,"removed":"bench_flat","line":"…"}`: that equipment leaves Your setup; refused for one the setup lacks or bodyweight; nothing launches (D172) |
| `export-copy` | `{"ok":true,"copied":true,"text":"Copied"}`: the export as Markdown through `wl-copy`; with `VITRUVIAN_HOME` set (tests) `{"copied":false,"dry_run":true,"markdown":"…"}` (D171) |
| `plan-pdf` | `{"ok":true,"pdf":"…/Vitruvian plan 2026-11-04.pdf","name":"…","text":"Saved …"}`, the newest accepted plan on one narrow page (4.25 × 11 in), printed as `export-pdf` prints, with the same fallback; refused with no plan that passed (D182) |
| `export-pdf` | `{"ok":true,"pdf":"…/Vitruvian 2026-11-03.pdf","name":"…","text":"Saved …"}`, printed by headless Chromium or Google Chrome into `~/Documents/Vitruvian` (" 2", " 3" the same day; a sample or a test: its own `exports/`); without either browser `{"pdf":null,"html":"….html","opened":bool,"text":"…"}`, the page opened by `xdg-open` with "Print → Save as PDF" on top, not printed (D171). D173: the engine lays out the pages in points: page 1 the summary (Your details, Labs, Daily, Fitness, Body as weight, body fat and waist), then from page 2 the tape, Lab history (labs with two or more results, the last five each; left out when none) and Body history (the five newest check-ins and the first, headed "First"); a table continued on a new page repeats its heading with "(continued)" and its column heads; page 1 opens with the plan's header, and no page is numbered (D195). `export-copy` carries the same sections and caps |
| `approve <id> <row>… [--via window]` | `{"ok":true,"approved":3}`, or `{"ok":false,"refused":[{"row":7,"reason":"…"}]}` |
| `discard <id>` | `{"ok":true}` |
| `undo <proposal-id>` | `{"ok":true,"undone":7}`; refused when nothing of that document is live and no review waits (D167) |
| `restore <proposal-id>` | `{"ok":true,"restored":7,"review":bool}`: the values Remove voided come back, one whose key a later run replaced included (D339); `review` is true when the document's Review, or an import's held days, came back with them |
| `fix-row <id> <row> <value> <unit> [--date YYYY-MM-DD] [--metric id]` | `{"ok":true,"row":{…the re-checked row…}}` |
| `add-stop` | `{"ok":true,"stopped":bool}`: Stop waiting for an Add (round 35, F-2); false when none waits |
| `import-stop` | `{"ok":true,"stopped":bool}`: Stop import (round 38, D2-8); false when no import of Vitruvian's own runs |
| `setup-finished` | `{"ok":true}`: the first run's last step reached; `onboarding.resume` goes |
| `date-order <id> mdy\|dmy` | `{"ok":true,"ready":[row…]}`; refused from an agent's own run |
| `import-apple-health <zip>` | `{"ok":true,"added":n,"updated":n,"unchanged":n,"skipped":n,"reasons":{…}}`; the finished `status.json` adds `"source":"apple_health"` |
| `import-whoop <zip>` | the same (D238), `"source":"whoop"`; physiological_cycles.csv and sleeps.csv only |
| `import-health-auto-export <file>` | the same (D581), `"source":"health_auto_export"`; Health Auto Export's JSON, loose or in a zip, Version 2 with Summarize Data off; a summarized file, Version 1 or another shape fails the job with one line: `status.json` `{"state":"failed","message":"This file was exported with Summarize Data on, which averages readings together. …"}` |
| `import-health-connect <zip>` | the same (D140), `"source":"health_connect"`; a database without a table or column it reads fails the job: `status.json` `{"state":"failed","message":"Not an Android Health Connect.zip Vitruvian can read: no <table>.<column>"}` |
| `readers` | what Add a document offers to read with (round 64): `{"ok":true,"offer":{"title":"Read documents with:","choices":[{"id":"agent","label":"Claude"},{"id":"local","label":"Local model (Qwen3 30B) on this computer"}],"chosen":"agent","note":"The local model keeps your documents on this computer. It needs a lot of free memory (about 20 GB for Qwen3 30B); …"}}`; `offer` is null without Pi, without an installed Omarchy text model (`omarchy models list --json`), or when the default agent is the local model. The model is the one Omarchy pins, a paired computer's too, else one installed here; for a paired computer's the choice is "Local model (Qwen3 30B) on den" and the note "The local model on den reads your documents there: each goes to that computer over your network, and nothing goes to a provider." (schema 120). Make a plan always uses the default agent. `privacy` (D535) is Add a document's paragraph, the agent by name and who else receives what it reads: "Vitruvian asks for no name, address or ID numbers. Claude sees your measurements, labs, age, where you train and the Limits you set. A document sent to Claude is different: … Claude sends what it reads to Anthropic, unless you set Claude up with another provider. To share less, add only the part with the results, or …". `how` (round 73, #17946) is what Or type it passes for the reader its button names: `{"agent":["--reader","agent","--agent","claude"],"local":["--reader","local","--local-model","qwen3-30b-a3b"]}`, `buttons` its button's words for each (`{"agent":"Send to your agent","local":"Read with Qwen3 30B on this computer"}`; with a default of the local model, `agent` names it the same way; schema 120), and `chosen` the reader chosen (`"agent"` or `"local"`), which its button names where `offer` is null (round 73). `watch` (schema 120) is the files whose change changes these words, as a drop's question names them: the reader chosen, the default agent and the local model Omarchy pins; the window reads `readers` again when one changes. Under a test the model's commands are looked up only in `VITRUVIAN_MODELS_BIN` and the pinned model only in `VITRUVIAN_LOCAL_MODEL_FILE`. `picker`, `no_picker`, `picker_failed` (schema 128, from `recent-docs`, schema 126): Choose files…'s command line, `["/usr/share/omarchy/bin/omarchy-file-select","--title","Choose files to add","--multiple"]` or `[]` with none, and its two lines |
| `reader-set agent\|local` | keeps the choice in `preferences.json` (`reader`) |
| `add`, `add-text`, `add-many` with `--reader agent --agent AGENT [--local-model MODEL] [--instead]`, `--reader local --local-model MODEL [--anyway]`, `--reader import` | the reader a question or button named, and only it, reads (round 73, #17946): its answer is refused, nothing copied, written or launched, when the reader chosen is another now ("You changed the reader, so nothing was read. Add it again."), when the default agent isn't the one named ("Your default agent changed, so nothing was read. Add it again."), or for `--reader import` when a file isn't an export now ("export.zip changed since Vitruvian asked and isn't an export now, so nothing was read. Add it again."), or, with `ask_again`, when the local model or the computer that runs it isn't the one named (schema 120). `--instead` is the memory question's other answer, the agent it names read in place of the local model chosen. With no `--reader` (a terminal), the reader chosen reads; flags no question passes are refused with their usage. A local read (the choice, or `--reader local`) runs `omarchy-agent --agent local --local-model <model> --prompt …`, adds `"reader":"local"` and `"watcher":{…}` (`local-watch`, started beside it) to the output and `"local":{"recipe":"…","name":"Qwen3 30B","ram_gib":19.2}` to `request.json` (`ram_gib`: the model's peak memory as `omarchy models list --json` measures it, null without one, for `local_model`'s "about 20 GB"). Omarchy's launcher starts the model when it isn't running; Vitruvian never stops it on its own (round 68). Short of memory (MemAvailable under the model's peak plus 3 GiB, or 3 GiB alone while it runs) it is refused with `"memory_ask":{"title":"This computer has 9 GB of memory free.","details":"Reading with the local model needs about 23 GB: …","text":"This computer has 9 GB of memory free. Reading with the local model needs about 23 GB: …","anyway":"Read anyway","other":"Read with Claude","anyway_how":["--reader","local","--local-model","qwen3-30b-a3b","--anyway"],"other_how":["--reader","agent","--agent","claude","--instead"],"changed":"You changed the reader, so nothing was read. Add it again."}`, and nothing is sent (never for a paired computer's model, whose memory isn't this one's, and which has no `watcher`): each button passes its `…_how`, read anyway or with the default agent it names. A local choice with no model left is refused, nothing sent elsewhere |
| `local-watch <request-id> <model>` | beside a local read: every 15 s (`VITRUVIAN_WATCH_SECONDS` in a test). Round 68 (the marketplace review of 0.1.13): it never stops the model, in any path: Omarchy's launcher starts it, so no read can tell a server is its own. MemAvailable under 3 GiB ends the Add with `request.json` `"kind":"add-stopped"`, `"short_of_memory":true` and `"ended"`: "This computer ran short of memory, so Vitruvian stopped waiting for this read. Nothing from it was saved. Try again with fewer apps open, or read it with Claude."; the model is left running, and while it runs `local_model` says the floor with its stop (D530), else `job_notice` and the activity line say `ended`. A server that was up and is down, or failed, ends it with "The local model stopped before it finished reading …". When the read ends (checked, stopped, past 10 minutes, another Add) the watcher ends and stops nothing; `add-stop` ends the wait only |

| `local-model-stop` | the person's click on `local_model`'s link (D530): `omarchy models stop <model>` once, at that moment, for the model the last local read used: `{"ok":true,"stopped":true,"text":"Stopped the local model."}`; a model already stopped is not stopped again: `{"stopped":false,"text":"The local model had already stopped."}`. Refused (exit 1) from anything but the window's own call ("Only Stop the local model in Vitruvian's window stops it.": an agent's run, a terminal), during a read ("The local model is still reading a document. Wait for it, or stop waiting first."), with no local read ("No document was read with a local model on this computer.") and when Omarchy says no ("Vitruvian couldn't stop the local model. Try again."). The only call of Omarchy's stop in Vitruvian |

`agent_test`: `none` · `waiting` · `passed` (show ✓) · `failed` (P3).

## Plan (`plan`, D122)

```json
{"state":"active","coach":{"label":"Make a plan","enabled":true,"reason":"","link":""},"failed":null,
 "profile_line":"Home: barbell, rack, dumbbells 5–50 lb, rower · 4 days a week · 60 min · left shoulder",
 "setup":{"kinds":[{"id":"gym","label":"Gym"},{"id":"home","label":"Home"}],
          "place_label":{"gym":"Gym name and town","home":"Town (optional)"},
          "place_hint":{"gym":"e.g. Gold's Gym, Austin, TX","home":"e.g. Austin, TX"},
          "equipment":[{"id":"dumbbells","label":"dumbbells","weights":true,"weights_label":"Dumbbells · Weights you have"},…],
          "presets":{"gym":["barbell_rack",…],"home":[]},
          "days":[{"value":1,"label":"1"},…],"minutes":[{"value":30,"label":"30 min"},…],
          "levels":[{"id":"new","label":"New"},{"id":"1-3","label":"1–3 years"},{"id":"3+","label":"3+ years"}],
          "labels":{"title":"Your setup","where":"Where you train",…,"save":"Save","cancel":"Cancel","edit":"Edit setup"},
          "values":{"kind":"home","place":"Austin, TX","equipment":{"dumbbells":"5–50"},"days_per_week":4,
                    "minutes_per_session":60,"limits":"Left shoulder hurts pressing overhead.","level":"3+","note":""}},
 "stop":"",
 "focus":["Waist","Shoulders","Chest"],
 "sessions":[{"name":"Day 1: upper body","minutes":"about 47 of your 60 min, warm-up included",
   "day":"Day 1","title":"Upper body",
   "exercises":[{"number":"1","name":"Bench press","prescription":"4 × 6–8 reps · rest 120 s · 2 reps in reserve",
   "work":"4 × 6–8 reps","details":["rest 120 s","2 reps in reserve"],
   "gear":"barbell, rack, flat bench","gear_shown":"barbell, rack","cue":"…","workaround":"…","bad_weather":""}]}],
 "progression":["Lifts: …"],"progression_rows":[{"kind":"Lifts","text":"…"}],
 "habits":["…"],"food":"Protein 150–205 g a day. …","summary":"…",
 "suggestion":"Your gym's website lists a sled. Add it in Your setup to include sled work.",
 "checked":"Checked by Vitruvian: each exercise's equipment is in your setup; the calorie and protein figures stated are in your ranges",
 "not_checked":"","read_yourself":"You wrote: Left shoulder hurts pressing overhead. Vitruvian refused any plan it read going against these; check that nothing in this one does."}
```
`state`: `none` (show `text`) · `active` · `failed` (the agent's last `plan.json` failed: show
`failed`, never its reasons; an older accepted plan may still show). Make a plan (`coach`) leads the tab, then
`profile_line` (Your setup in one plain line, "" before one is saved) with Edit setup. Edit setup,
or Make a plan with no saved setup, swaps the tab's content for Your setup in place (D124): where
you train (Gym pre-ticks `presets.gym`; Home starts empty, bodyweight only), the text box with
`place_label` above it and `place_hint` inside, equipment chips (`weights_label` and the "Weights you have" box for
dumbbells and kettlebells), days, minutes, a limits line, experience and a note. Save
runs `profile-save` and returns to the plan, or starts Make a plan when that opened it.
`health_notes` is the doctor lines, painted under `stop` in plain text (D177).
`stop` is the stop-flag text in the attention color, "" without one: the index keeps tracking and
Make a plan stays clickable; the plan is then only "See your doctor before starting." The plan is
a document the agent wrote: Vitruvian does not log workouts, track adherence or remind.

## Plan verbs (D121–D122)

| Verb | Output |
|---|---|
| `plan-brief` | writes `plan-brief.json`: `{"ok":true,"path":"…","brief_id":"…"}` |
| `profile-save <json\|@file>` | Your setup from the Plan tab: `{"where":{"kind","place"},"equipment":{id:true\|{"weights":"35, 53, 75"}\|{"weights":"5–50"}},"days_per_week":1–7,"minutes_per_session":30\|45\|60\|90,"limits":"…","experience":{"level":"new\|1-3\|3+","note":"…"}}` → `{"ok":true,"line":"Home gym: …","profile":{…},"dropped":""}` or `{"ok":false,"reasons":[…]}` (exit 1); writes `training-profile.json` (format 2, with `limit_parts` read from the limits line, read again on load); drops any street, ZIP or coordinates, and `dropped` then says so ("An address was left out of Limits."), for the window to show |
| `coach-confirm [--rewrite]` | Make a plan's question (round 69, D533, D534), read only: `{"ok":true,"confirm":{"job":"coach","agent":"claude","how":["--agent","claude"],"title":"Make a plan with Claude?","details":"It gets a summary of your record: …","text":"Make a plan with Claude? It gets a summary of your record: your height and age, your latest measurements and 4-week changes, wearable averages, fitness tests and labs, your last plan, and Your setup with its town and Limits. Claude sends it to Anthropic, unless you set Claude up with another provider.","go":"Make a plan","cancel":"Cancel","seconds":60}}`; or what `coach` would answer before any agent: its refusals, `"setup":true`, `"details":true`, and the plan on file that answers this very brief (`current`) |
| `coach [--rewrite] [--agent AGENT [--local-model MODEL]]` | Make a plan: writes `plan-brief.json` and `request.json`, launches the agent by name, which asks nothing; `{"ok":true,"kind":"coach","brief_id":"…","agent_name":"Claude","launched":…}`; refusals: no waist or weight, a waiting review, a plan already being made, no saved setup (`"setup":true`; not under a stop flag), under an agent's run ("Only you can make a plan, in Vitruvian's window: an agent's run can't."), and, with `--agent` (the window's Make a plan button), a default agent other than the one its question named ("Your default agent changed since Vitruvian asked, so nothing opened. Try again."), or another local model or computer (`ask_again`, schema 120). A plan on file that answers this very brief starts nothing: `{"ok":true,"kind":"coach","launched":false,"current":true,"text":"Nothing has changed since your plan was written.","confirm":{"job":"current",…}}` (schema 123) |
| `coach-reset` | `{"ok":true}`: clears a plan's `request.json`, so Make a plan works again (U9) |
| `plan-check` | `{"ok":true,"checked":"…","not_checked":"…","read_yourself":"…"}` or `{"ok":false,"reasons":[…]}` (exit 1); writes `plan-check.json`, and on pass `plans/<today>.json` or `<today>-2.json` (format 6) |
| `agent-step` | the agent step's own line and Test it's flags when the default agent is the local model (schema 120), read only: `{"ok":true,"line":"Yours is the local model (Qwen3 30B) on this computer, your Omarchy default. Vitruvian checks everything it writes.","how":["--agent","local","--local-model","qwen3-30b-a3b"],"watch":"…/defaults/local-model"}`, asked as the step opens, when the file in `watch` changes, and after a Test it refused |
| `agent-test [--agent AGENT [--local-model MODEL]]` / `agent-test status` | `{"ok":true,"agent_name":"Claude","launched":…}` / `{"ok":true,"state":"none"\|"waiting"\|"passed"\|"failed"}`; with `--agent` (the window's Test it), refused when the default agent, or its local model or computer (`ask_again`), is another now |

`plan-brief.json` (format 8), written in reading order, the person first and the catalog last:
`format`; `priority` ("waist" or "hold", D125; "waist" only past twice the waist's allowable error,
D129, and only when the weight is over its ideal too); `hold` (why the plan holds the weight, else "": the waist at
or under its ideal or an adult's BMI under 18.5, which are lean, or the weight at or under its ideal, which is not;
round 29, format 8, was `lean`); `stop_flags` (`[{id, text}]`, the text's date ISO); `health_notes` (`[{id, text}]`);
`height`; `sites` (waist first: `id`, `label`, `ideal`, `you`, `gap`, `date`, `pct_of_ideal`,
`focus_allowed`, `status`); `weight` (`you`, `kind`, `date`, `ideal`); `body_fat`
(`pct`, `label`, `ideal`, `date`); `gaps` (`fat_to_lose`, `muscle_to_build`, `lean_mass`,
`ideal_lean_mass`, `ideal_ffmi`, `basis`, `date`); `trends_4_weeks` (waist, weight: the change
over 4 weeks, never a rate; the weight's text names its two weeks and their day counts); `nutrition`
(`energy_kcal_per_day`: `low`, `high`, `text`, `label: "estimate"`, `basis`, null until days per
week are saved; `intake_kcal_per_day`: `low`, `high`, `text`, `basis`, null with it, its low end never under resting energy; `protein_g_per_day`: `low`, `high`, `text`, `basis`, `kidney`, `per_meal`); `body_measures`
(`id`, `label`, `latest`, `date`; never a scale's body fat or lean mass); `fitness` (`id`, `label`,
`latest`, `date`, `ideal`, `unit`, `met`, `history`); `labs` (`id`, `label`, `as_written`, `date`,
`range`, `range_status`, `range_source` ("lab", "fallback" or "", round 29: with no range printed, hemoglobin reads
against "≥ 13.0 g/dL" and TSH against "0.45–4.5 mIU/L", in `range`), `role`, `note`, `history`: the last 3 earlier values, newest first, as
`{value, date}`, never traced); `labs_not_measured` (`id`, `label`); `wearables_30_days` (`id`,
`label`, `latest`, `date`, `mean_30_days`, `old`); `daily_ideals` (`id`, `label`, `ideal`, `direction`,
`threshold`, `mean_30_days`, `readings_30_days`, `met`, `soft_flag`, `doctor`, `trend`, `note`);
`training_profile` (with `weekdays`, ids in the week's order, once Your setup names its days, D537); `weights_owned`
(`id`, `label`, and `weights` or `range`, in the user's units; outside the profile, so `setup_id` holds);
`training_days` (the days' names, `["Monday","Tuesday","Wednesday","Thursday"]`, only once Your setup names them:
with none the brief and its `brief_id` are as before round 70, D537); `town` (D128); `gym`; `other_equipment`; `age_years`; `previous_plan` (`start_date`,
`focus`, `progression`, `habits`, `food`, `summary`, and `sessions`, names only); `since_previous_plan` (`start_date`,
`waist`, `weight`, `sites`, `fitness` as `{id, label, change}`, and `body_fat` when both ends are measured); `to_account`
(`id`, `label`, `kind`, `value`); `exercises` (the catalog entries the setup allows: `id`, `name`, `kind`,
`targets`, `outdoor`, `no_rir`, `loads_limit`, `isolates_over_ideal`, D126); `body_parts`; `brief_id` (sha256 of
the keys sorted, without itself and a format-5 brief's `generated_at`).

`plan.json` (format 8): `format`, `brief_id`, `focus`, `sessions` (`name`, `exercises`), `progression`
(`{lifts, bodyweight, holds, cardio}`: one line of 220 characters or fewer for each kind the plan's exercises hold and
no other, each naming its step's size, D190), `habits`, `food`, `summary`, `suggestion`, `accounted` (at most 8 rows of
`{ids, line}`: 1 to 10 ids, a line of 3 words or more and 80 characters or fewer; kept with the plan and never
painted). An accepted plan is `plans/<date>.json`, then `<date>-2.json` for a second plan that day; formats 3 to 8
still show, and a format-7 plan's one progression line shows as it was.

## Window payloads (`shell.summon(id, payload)`, D3)

`{"view":"body"|"health"|"plan"|"records"|"onboarding"|"checkin"|"review"|"add"|"", "dataPath":"…", "units":"auto"}`.
An empty `view` opens `card.start_view`. The bar menu's Make a plan and Ask your agent add `"confirm"`: `"coach"` or
`"ask"`, the job whose question the window asks once it is up (round 69, D533), exactly as its own buttons do; a refusal
is the window's own then. The bar widget always sends its settings; a payload without them keeps the last ones.

## Ask your agent verbs (D524–D528)

| Verb | Output |
|---|---|
| `ask-confirm` | Ask your agent's question (round 69, D533, D534), read only, never creating the folder: `{"ok":true,"confirm":{"job":"ask","agent":"claude","how":["--agent","claude"],"title":"Ask Claude?","details":"It gets your whole record: …","text":"Ask Claude? It gets your whole record: your height and age, your measurements, wearable data, fitness tests and labs with their dates, your plan, and Your setup with its town and Limits. Claude sends it to Anthropic, unless you set Claude up with another provider.","go":"Ask","cancel":"Cancel","seconds":60}}`; `ask`'s refusals before any agent (no height, a job, an Ask open, no agent set with `pick`) |
| `ask --agent AGENT [--local-model MODEL]` | Ask, the answer to the window's question: writes `ask-brief.json` and `ask.json` (`format`, `request_id`, `started`, `watch`, `agent`, `workspace`), launches that agent by name in `unpacked/zip-agentask`; `{"ok":true,"kind":"ask","agent_name":"Claude","text":"Claude is open in a terminal with your record. Ask it anything there.","launched":…}`; refusals (exit 1, `error`): no height ("Add your height in Your details first."), a document being read, a plan being made (Make a plan's own words), an Ask still open ("Claude is already open for your questions. Ask there, or close its terminal to start again."), no agent set or one that can't be opened (with `pick`, schema 119), anything but the window's own call ("Only the Ask button in Vitruvian's window opens your agent with your record."), a default agent other than `AGENT` ("Your default agent changed since Vitruvian asked, so nothing opened. Try again."), or a local model or computer other than `MODEL` (`ask_again`, schema 120) |
| `ask-brief` | writes `ask-brief.json`: `{"ok":true,"path":"…"}`; refused with no height |
| `ask-values METRIC [--from D] [--to D]` | read-only: `{"ok":true,"metric","label","from","to","columns","values":[[date, value, from(, the lab's range)]],"count"}` |
| `ask-weekly METRIC [--weeks N \| --from D] [--to D]` | read-only: `{"ok":true,"metric","label","from","to","columns","weeks":[[week of, average, lowest, highest, days]]}` |
| `ask-change METRIC --from D [--to D]` | read-only: `{"ok":true,"metric","label","from","to","earlier","latest","change"}` (`{date, value}` each), a tape site's `beyond_measuring_error` and `measuring_error`, or `why` with no value to compare |
| `ask-set-days DAYS [--weekdays mon,tue,…]` | Ask your agent's one write (D539), from its own run only, after the person's yes in its chat: Your setup's `days_per_week` (1–7) and `weekdays` (as many as the days, or none), nothing else; the values before go to `setup-change.json` for Undo. `{"ok":true,"changed":true,"text":"Your setup now trains 4 days a week, Monday to Thursday. Run plan-brief, write the plan and run plan-check until it passes."}`, or `changed` false and "Your setup already trains …". Refused from a terminal or the window ("Only Ask your agent, opened from Vitruvian's window, can change your training days. …"), another agent's run (the same), Make a plan's run ("Make a plan doesn't change Your setup. …") and an Ask that has ended ("This Ask has ended, so it can't change Your setup. …") |
| `setup-undo` · `setup-keep` | the window's answers to `setup_change` (D539), refused from a terminal or an agent's run: Undo puts the days back as they were and leaves the plan (`text` "Your setup is back to 3 days a week."); Keep ends the line |

`ask-brief.json` (format 2 since round 70, D540: Your setup and the stops in words), written for an agent to read top
to bottom (a short row on one line): `format`, `read_me`, `today`, `units`, `person` (`height`, `age_years`),
`health_notes`, `stop_flags` (each stop's own sentence, no id), `trends` (`weight_pace`:
4 and 12 weeks of weekly averages, `latest`, `earlier`, `change`, `per_week`, `per_week_share`, or `why`; `tape`: each
site's `first`, `last_but_one`, `latest`, `since_first`, `since_last_but_one` as `{change, beyond_measuring_error}` and
its `measuring_error`; `labs`: the last two results and `change`; `plan_age`: `start_date`, `check_ins_since`), `body`
and `health` (the card's own), `ideals` (the plan brief's, each daily ideal's `direction` in words: "at least", "at
most", "below", "against your own usual", "within a range"), `plan` (the Plan tab's, sessions trimmed), `setup`
(`line`, `where_and_equipment`, `days`, `minutes`, `experience` in words such as "training for over 3 years",
`experience_note`, `limits`, `limits_read`, `limits_unread`: never the stored setup, its codes or `limit_parts`),
`record` (every metric with values: `[date, value, from]` a day, a daily metric's days before the Monday 30 days back
as `weekly` rows), `definitions`. Every change is its two shown values subtracted. Sources are named by kind, never by
a file's name.

## Other verbs

| Verb | Output |
|---|---|
| `open-folder` | `{"ok":true,"path":"…","exists":true}` (the QML opens `path`) |
| `zoom in\|out\|reset` | `{"ok":true,"zoom":1.1}`: one step of the window's zoom (80% to 150% by 10%), or back to 100%, saved in `preferences.json` |
| `theme` | `{"ok":true,"attention":"#e0af68","hint":"#5f6580",…,"watch":{"colors":"…/current/theme/colors.toml","generation":"…/current/theme.generation"}}`: the attention color from the theme file only; never reads the data folder, so it answers when `card` fails (D68). `watch` names the files the window watches to ask again when the theme changes (D77) |
| `delete-all --confirm delete` | `{"ok":true,"removed":7,"folder_removed":true}` |
