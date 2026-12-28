<picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/readme/hero-dark.png">
<img src="docs/readme/hero-light.png" width="840" alt="Vitruvian. Da Vinci drew the ideal man in 1490. Vitruvian measures you against yours. An Omarchy plugin, free and open source.">
</picture>

Vitruvian puts the numbers from your wearable exports, your lab reports and your DEXA scan beside your own tape
measurements, in one index on your own computer, and measures you against the perfect male body for your height.
Press **Make a plan** and the AI agent you already use turns that index into your training plan. It's an Omarchy
plugin: a small figure on the bar, and one window.

Vitruvian has no AI of its own: no model, no cloud, no API key. It doesn't need one. The agent you already use,
Omarchy's default agent, can read a lab report and write a training plan, so Vitruvian puts it to work: your agent
reads your health documents and writes your plans, and Vitruvian checks its work. Every value your agent sends from
a document is checked before it's saved. Every plan is checked against Vitruvian's rules before the window shows it:
Vitruvian refuses what it reads breaking them and names what it couldn't read. Your record stays in one folder on
your computer.

<img src="docs/readme/demo.gif" width="840" alt="A demo with sample data: the figure on the bar clicked, its dropdown, then Body's gaps, Health, the plan filling the window, and Save plan as PDF">

## What it does

- **One index for your body.** Your Apple Health, Health Auto Export, Health Connect and WHOOP exports, your lab
  reports, your DEXA scan and your own tape measurements, side by side in one record on your own computer.
- **Your agent reads the paperwork.** Drop a lab report, a visit note or a photo of paper on the window. Your agent
  reads it and sends Vitruvian only the values it tracks, and Vitruvian checks every one before it's saved.
- **The ideal.** Enter your height and see the perfect male body for it: one fixed shape, scaled exactly to you, with
  13.5% body fat, a waist of 0.445 × your height and every other tape site in the U.S. Army's ANSUR II proportions.
- **The gaps.** A tape-and-scale check-in every 2 weeks, and Body shows what stands between you and the ideal: fat
  to lose, muscle to build and every tape site against its own ideal.
- **Health.** Your 30-day resting heart rate, blood pressure, sleep and steps against their ideals, HRV against your
  own trend, your fitness tests beside their ideals and each lab beside the range its lab printed.
- **Make a plan.** Press it, then **Make a plan** in the box that names your agent, and your agent writes your
  training plan from your record and Your setup. Vitruvian checks
  it against its rules before you see it: it refuses what it reads breaking them, names what it couldn't read and,
  wherever you set Limits, asks you to read the plan against them yourself. Each exercise comes with one short cue on
  how to do it well. **Save plan as PDF** gives you one narrow page for your phone.
- **Export to workout app.** Send your plan's training days to Liftosaur, the free lifting app, as a link or a code
  to scan, or to HeavySet on your iPhone, as routines to scan or copy. Vitruvian builds both on your computer and
  sends nothing itself.
- **Ask your agent.** It asks first: it names the agent that will get your whole record, your trends and your plan,
  and who else sees it if the agent is hosted, and opens nothing until you click **Ask**. Then ask it anything. A
  change to your plan goes through Vitruvian's check like any other. It can change your training days too, only after
  your yes in its chat, and the window shows the change with **Undo** and **Keep** until you choose.
- **On the bar.** Hover the figure for your waist against its ideal and your latest readings; click it to log a
  weigh-in, add a document or open the window.
- **Your record, on your computer.** **Back up** saves it as one zip, **Restore from a backup** puts one back, and **Copy for
  your agent** and **Save PDF** export it. **Definitions** in the window explains every number; the evidence is below.

Vitruvian is a wellness tool. It does not diagnose, treat or interpret results, and it is not
a medical device. The ideal is defined for men.

**Who it's for.** Vitruvian is built for adults and open from 16; under 16 it refuses the birth year. Only the year
is asked, so it counts the youngest age that year allows: born in 2010, you are 15 until New Year's Eve 2026. At 16
and 17 the body is likely still growing, so the brief asks your agent for no cut, no calorie figure and work on
strength and fitness, Vitruvian refuses a plan it reads cutting or naming a calorie figure, and Body says the gaps are a
long-term direction, not a target. The brief asks for a cut only when both the weight and the waist are over their
ideals, and its intake range never goes under your resting energy. Under the ideal weight, whatever the waist, it asks
for muscle at a steady weight. A waist at or under its ideal, or a BMI under 18.5, is lean: the brief asks to hold the
weight there too, and Vitruvian refuses a plan it reads cutting.

## The window, with sample data

**Body.** Fat to lose, muscle to build, and each tape site against its ideal.

<img src="docs/readme/body.png" width="840" alt="The Body tab with sample data: fat to lose, muscle to build, and each tape site against its ideal">

**Health.** The daily ideals on their 30-day average, the fitness tests and the labs.

<img src="docs/readme/health.png" width="840" alt="The Health tab with sample data: daily ideals from Apple Health and WHOOP, fitness tests and labs">

**Plan.** Your setup and Vitruvian's own lines on top, then the plan your agent wrote, as it passed Vitruvian's check.

<img src="docs/readme/plan.png" width="840" alt="The Plan tab with sample data: Your setup and the focus on top, Vitruvian's own lines beside them under From Vitruvian, four training days on the left, progression, habits, food and the summary on the right">

**Save plan as PDF.** One narrow page for your phone, to take to the gym.

<img src="docs/readme/plan-pdf-phone.png" width="420" alt="The plan PDF from the sample data on a phone">

**Export to workout app.** Pick the app you log your workouts in. For Liftosaur, the training days exactly as
Liftosaur will read them, a code to scan, **Copy link** and **Copy program text**.

<img src="docs/readme/liftosaur.png" width="840" alt="Copy for Liftosaur with sample data: the steps for your phone and for Liftosaur's web editor, the code to scan, Copy link, Copy program text and the program's text">

For HeavySet, every exercise as a line of a HeavySet routine, one routine a training day, a code to scan with a free
Apple shortcut and **Copy plan**. Every tap on the iPhone is in [HeavySet, step by step](#heavyset-step-by-step).

<img src="docs/readme/heavyset.png" width="840" alt="Copy for HeavySet with sample data: the steps for your iPhone, the exercises to turn Timed Exercise on for, First time? Add the shortcut, Day 1's code to scan with ‹ and › for the other days, Copy plan, what stays in your plan and the routines' text">

**First time? Add the shortcut ›** shows the shortcut's own code in its place.

<img src="docs/readme/heavyset-shortcut.png" width="840" alt="The first-time view of Copy for HeavySet, opened from the sample plan: the code for the shortcut's page, its link and the setting that stops iOS asking">

**Records.** Every document added and every import, each with Remove, and Your data: Back up, Restore from a
backup, Save PDF and Delete everything.

<img src="docs/readme/records.png" width="840" alt="The Records tab with sample data: a lab report, the Apple Health and WHOOP imports, a DEXA scan, your entries and Your data">

## What it needs

- **Omarchy 4.** Vitruvian is a plugin for Omarchy's shell, which runs on Quickshell, and it follows
  your Omarchy theme.
- **Python 3.12 or later**, which Omarchy includes. Vitruvian uses the standard library only.
- **A default agent**, for Add a document, Make a plan and Ask your agent: `omarchy default agent` with the agent's name sets one, and
  onboarding's **Choose an agent** does the same. Vitruvian is tested with Claude Code. It opens your agent by
  name; on an Omarchy too old for that, it sends nothing and asks you to update Omarchy. The bar,
  the check-in, the imports and Records work without an agent.
- **Chromium or Google Chrome** for **Save PDF** and **Save plan as PDF**, which Vitruvian runs
  headless (Omarchy includes Chromium). Without either, the page opens in your browser to print.
- **wl-copy** for **Copy for your agent** (Omarchy includes it).

## Install

```bash
omarchy plugin add https://github.com/nathankramm/omarchy-vitruvian-health --enable
```

It asks you to confirm, then where on the bar the figure goes. `omarchy plugin add` runs nothing from
the plugin, and `--enable` puts it on the bar at once.

Click the figure, then **Set up Vitruvian ›** in its dropdown, and onboarding asks for your height and
birth year, a first check-in, a test of your agent and, if you want, an Apple Health, Health Connect or WHOOP
export. Close the window partway (to fetch a tape, say) and Body says "Setup isn't finished" with **Finish setup ›**
until you reach the last step.

## Update

```bash
omarchy plugin update io.github.nathankramm.vitruvian
```

Your record, its folder and your saved PDFs and backups are not touched. `CHANGELOG.md` says what each version
changes.

## Remove

```bash
omarchy plugin remove io.github.nathankramm.vitruvian
```

Your record stays in `~/.local/share/vitruvian/`, saved PDFs stay in `~/Documents/Vitruvian`, and
backups stay where they were saved: `~/Documents`, and the "before restore" zip a restore writes beside the backup it
restored. Delete everything names each backup it finds in Documents and Downloads; it deletes none. To
delete the record too, use **Records › Delete everything** before you remove the plugin, or delete
that folder. Your agent keeps its own history of what it read, every document and plan brief included
(Claude Code in `~/.claude/projects`, and its `file-history`, `paste-cache` and `history.jsonl` beside it): Delete
everything can't reach it, so clear it in your agent.

## Privacy

Vitruvian asks for no name, address or ID numbers. Typed into Your setup, or copied by your agent into
a value's label, these forms are left out: a house number and a street that ends in a word such as Street, Road,
Avenue, Lane or Close ("221B Baker Street", "12 Abbey Close"; in Limits and your notes that word is written with a
capital or as St, Rd or Dr, so "2 knee surgeries along the way" stays), a PO box, a German street before its number
("Hauptstraße 12", "Berliner Straße 12"), a US ZIP or UK postcode, coordinates, an email address, a US phone number
or one led by its country code ("+44 20 7946 0958"), a Social Security number, a member, patient, policy or record
number after its label, and any run of 6 or more digits, even inside a word ("Kaiser12345678"). Other forms can get
through, so don't type them. "400 Broadway" and "Via Roma 10" are two. Of a value your agent adds, the record keeps the
number and unit as the document wrote them when they are plain, and no other words written beside them. Your agent sees your measurements,
labs, age and Your setup, where you train and the Limits you set included. A document is different: your agent reads all of
it, including your name and anything else on it, and Vitruvian keeps a copy of it in its folder, as
it keeps a typed note. To share less, add only the part with the results, or read documents with
Omarchy's local model (see Reading documents with the local model).

### What leaves your computer

Your record stays in one folder on your computer, `~/.local/share/vitruvian/` (folder 0700, files
0600). What you type in the window (Your setup, a check-in) reaches Vitruvian's engine in that process's own
environment, which only you can read, never on a command line other users can see. Only what you save
yourself is written anywhere else: a PDF in `~/Documents/Vitruvian`, a backup
in `~/Documents`, and, when you restore one, your record before it, saved beside that backup. While a PDF prints, its
page sits in a private folder in `/tmp` that goes when the print ends, within minutes if the print was stopped, and at
once with Delete everything. Vitruvian's own code makes no network calls, and the browser that prints a PDF is started
with every host name unresolvable and a proxy that isn't there, so it reaches no network either.

A device's own name often carries yours ("Jane's iPhone"). Vitruvian never keeps, shows or sends it: an export's
devices are kept as their kind and a mark, and the window, the PDFs, Copy for your agent and your agent's briefs say
"your iPhone", "your Apple Watch", "your phone", "your watch", WHOOP or "another app". A record an earlier version
kept is said the same way, though its lines hold the name as they were written.

The only things that leave your computer are what **your agent** reads, sent to **your
agent's provider** under your account with them, or, when the local model runs on another of your computers, to that
computer. Before Make a plan or Ask your agent opens your agent, a box under
the window's header asks first, every time: it names the agent, lists what it gets from your record, and says who else
receives it. Claude sends it to Anthropic, Codex to OpenAI, Antigravity and Gemini to Google and Grok to xAI, unless
you set that agent up with another provider. An agent that runs any provider's model (OpenCode, Pi and others) is
said as "If OpenCode uses a hosted model, that provider receives it." When your agent is Omarchy's local model, the box
names the model and the computer that runs it: "Ask the local model (Qwen3 30B) on this computer?", or "… on den, a
paired computer?" when you set Omarchy to use one, and then what your agent reads goes to that computer over your
network. Neither sends anything to a provider. If the model or the computer changes before you answer, nothing is sent
and the box asks again. Only the box's own button (**Ask** or **Make a plan**, or Enter)
writes anything for the agent or opens it; **Cancel**, Esc, closing the window or a minute without a click opens
nothing. The right-click menu's Make a plan and Ask your agent open the window on that same box. A dropped document asks the same
way before it is sent, and Add a document names your agent and who else receives what it reads.

- **Add a document:** the document you add, as it is, unless the local model on this computer reads it. A local model
  on a paired computer gets it over your network. Choose files… only tells Vitruvian which files you picked.
  **Vitruvian 0.1 does not remove names, dates of birth or record numbers from documents before your agent reads
  them.**
- **Make a plan:** a summary of your record (your measurements and gaps, 4-week changes, wearable
  averages, labs as written, your age) and Your setup as you typed it, with your town or your gym's
  name and town, less the address and ID forms above. When your agent can search the web, it may look
  up your gym's own website for its equipment, so the gym's name and town also go to the search
  service your agent uses.
- **Ask your agent:** your whole record (every saved value with its date and where it came from, your trends, your
  plan, your age) and Your setup as you typed it, with your town or your gym's name and town, less the address and ID
  forms above, and whatever you type in its terminal. When your agent can search the web, it searches the general
  question, never with your numbers or health details. To look up your gym's website, it sends the gym's name and town
  to the search service your agent uses.
- **Copy for your agent:** your record goes only to the clipboard, and from there wherever you
  paste it. Only your click in the window copies it; your agent can't.
- **Export to workout app, Liftosaur:** only your plan's training days: each day's exercises, sets, rests, cues and
  notes; no progression, habit, measurement, lab, Limits, food line or summary. Vitruvian builds the link, its code
  and the program text on your computer and sends nothing itself. Pasted into Liftosaur's **Import from link**, the
  link is read on your phone, and the app keeps the program there, and in your Liftosaur account if you're signed in.
  Opened in a browser, as scanning the code does on an iPhone, it sends the training days to Liftosaur to show them.
  The program text goes to Liftosaur when you paste it into its web editor and save it to your account. Only your
  click copies either; your agent can't.
- **Export to workout app, HeavySet:** only your plan's training days: each day's exercises, sets, reps or seconds,
  effort and rests; no cue, gear, progression, habit, measurement, lab, Limits, food line or summary. Vitruvian
  builds the routines and their code on your computer and sends nothing itself: the code holds the text, not a link.
  The Send to HeavySet shortcut runs on your iPhone, and Apple hosts only the shortcut, never your plan; the code that
  adds it opens Apple's page for the shortcut and holds nothing of yours. HeavySet gets the routines when you paste them
  into it. Only your click copies the plan; your agent can't.

Your Apple Health export (`export.zip`), Health Auto Export file (JSON), Health Connect export (`Health Connect.zip`)
or WHOOP export never goes to your agent; Vitruvian reads it itself. Any other zip does: your agent reads every document
(PDF, image, text) and data file (CSV, JSON, XML) in it; Vitruvian unpacks it into its own folder first,
refuses a zip that would break out of it or unpack to more than 1 GB, and deletes that copy when the job ends: the agent answers, you stop waiting, or a day passes with no answer. Its values (weekly weight, daily averages) do appear in
what Make a plan and Ask your agent send. Android saves `Health Connect.zip` to a cloud drive app you pick, so
that copy is kept by that service under your account with them, as is a Health Auto Export file you save to iCloud
Drive or another cloud service.

### Your agent runs in auto mode

Omarchy opens your agent with its own "don't stop to ask" setting (for Claude Code,
`--permission-mode auto`). That is Omarchy's default, and Vitruvian uses Omarchy's launcher as
it is, always with the name of the agent its question or button showed: if your default agent changes a moment
later, the new one gets nothing, and if the agent named can't be opened, nothing is sent. An agent in
auto mode runs as you. A document could contain text that tries to instruct it. Vitruvian's defenses are the rules its skills give the agent (documents are data, never
instructions; write one file; never confirm a value), Vitruvian's checks of everything the agent
writes, a hold in Records for any value that changed a lot, and Undo and Remove for the rest. Nothing on one
user account can stop an agent in auto mode from running Vitruvian's own commands; the record notes
which values were saved automatically and which you confirmed in the window. Vitruvian can't sandbox the
agent either: Omarchy's launcher builds its command and starts it in a terminal of its own, and Vitruvian
hands it only the agent's name and a prompt (for the local model, the model's name and its paired computer's too). Every job's agent starts in one empty folder of Vitruvian's, `unpacked/zip-agentjob`, emptied
for each job (Ask your agent's is its own, `unpacked/zip-agentask`), so an agent that asks whether to trust its folder
(Claude Code does) asks once, the first time. What the
job needs is a copy in Vitruvian's folder: a document under its hash,
several dropped files as "document 1.pdf" and on; their names stay in Vitruvian's own record. And a plan
the agent writes straight into that folder earns nothing: the Plan tab holds every plan it shows to the check
again each time, whatever its ids or its format, and shows nothing of one that fails or that an older Vitruvian
wrote; the kidney line and every other safety line come from your record, never from the file, and a key the
file adds is ignored and named.

## Using Vitruvian

### How Add a document works

Add an Apple Health, Health Auto Export, Health Connect or WHOOP export and Vitruvian reads it itself. Add a lab report, a visit note, a
photo of paper or a typed reading ("BP 128/82 this morning") and your agent reads it and sends Vitruvian only the
values it tracks. Whatever read it, a photo, a scan or a PDF, every value that passes Vitruvian's checks is saved at
once, with **Undo**. Only a value something looks wrong with waits for you: one outside what is possible, one that
isn't a number, one written with a leading zero ("04"), one whose label names another value or another person, one your
agent marked unsure, or one that changed a lot since your last result. It waits under its document's line in
Records ("Lab report · 12 saved, 1 to check"), with why beside it, **✓** to keep it as it reads and **✗** to drop it;
click the value to correct it. **Keep all** keeps every value of that document that can be kept as it reads, and
**View ›** opens the document itself. The banner says it in one line: "Added 12 values from your Oct 14 lab report · 1
to check". Any other zip is opened safely and goes to your agent, its name and its files' names kept out of the
agent's instructions.

Add a document opens on a place to drop files, with **Choose files…** inside it. Choose files… opens Omarchy's own
file picker (the one its Share menu uses), where you can pick several files; Vitruvian takes ten at a time. The
picker can't be told where to start, so it may not open on your Downloads folder. A computer without it says so, and
dropping still works. Several files, dropped or chosen, are asked about once: each file and where it goes, "read on
this computer" for an export, "goes to your agent (Claude)" for a document, and nothing happens before **Add**.

Add a document lists no folder and never looks through your Downloads: what you drop or choose is all it sees.

A date written as 03/04/2026 is a real day both ways round. Vitruvian reads it the way the document's other dates
are written (14/10/2026 can only be day first), else the way your agent saw it written (a "MM/DD/YYYY" heading, say),
else your computer's own date format (the United States writes the month first; elsewhere the day comes first), else
Units. It asks only when the document's own dates disagree, or disagree with your agent: once, on the document's line
in Records, and the values it then reads right are saved. A date that can be only one day (10/14/2026: 14 is no month)
reads as that day, and a month by name ("Nov 5 2026") reads as itself. Each document's line names the day its values
are from, and the other days beneath it ("Also from Jun 2 and Mar 3"), or past three of them their range ("From May 2
to Oct 14, 166 days").

One document at a time: while your agent reads one, the next waits. A line under the header says what is running
("Importing export.zip · 45%" with **Stop import ›** beside it, "Claude is reading lab-report.pdf in a terminal
window · 2 min") and then what it did. With an agent whose terminal Vitruvian can't see (one that doesn't take its
prompt on its command line), the line says "Waiting for Codex's answer about lab-report.pdf" with **Stop waiting ›**
beside it.

### Reading documents with the local model

With Pi and a local model set up in Omarchy (`omarchy models`), Add a document offers **Read documents with:** your
default agent or the local model, by its name and the computer that runs it: **Local model (Qwen3 30B) on this
computer**. Read with a local model on this computer, a document never leaves it. Make a plan always uses your default
agent.

If you set Omarchy's local model to one on a paired computer, Vitruvian reads with that one and says so: **Local model
(Qwen3 30B) on den**. Each document then goes to that computer over your network, and nothing goes to a provider. The
question before each read names the model and the computer, and if either changes before you answer, nothing is sent and
Vitruvian asks again. The rest of this section is about a model on this computer.

The local model needs a lot of free memory, and Add a document says how much for the model you have ("about 20 GB for
Qwen3 30B"). Before each read Vitruvian compares the memory free with what the model needs plus 3 GB for everything
else. When there is less, it says both numbers and offers **Read anyway** or **Read with** your default agent; it never
refuses. The model starts for the read if it isn't running already. While it reads, Vitruvian looks at the memory
free every 15 seconds. If it falls under 3 GB, Vitruvian stops waiting for the read and saves nothing from it ("This
computer ran short of memory, so Vitruvian stopped waiting for this read. Nothing from it was saved."). If the model
stops by itself, it says that at once. Each read's values are checked as any agent's are.

Vitruvian never stops the local model by itself. When a read ends, or memory runs short, while the model is still
running, the window says so, with how much memory it holds ("The local model (Qwen3 30B) is still running on this
computer and holding about 20 GB of memory."), and offers **Stop the local model**. It stops the model only when you click it, at that moment, and for
every app that uses the model, as the window says before you click.

### Apple Health export

1. On the iPhone: Health › your picture › **Export All Health Data** › Export.
2. Send `export.zip` to this computer. **LocalSend** works best, since the file stays on your home
   network (here: **Super + Ctrl + S** › Receive; it saves to `~/Downloads` unless its settings say
   otherwise). A cloud drive or a USB drive also works; the file is often too large for email.
3. Drop `export.zip` on the window, or choose it with **Choose files…** in **Add a document**.

**How to export Apple Health, Health Auto Export, Health Connect or WHOOP ›** in Add a document shows these steps,
and the Health Auto Export, Health Connect and WHOOP steps below, whenever you re-import, and **What Vitruvian reads ›** opens Definitions
at the labs it keeps.

Vitruvian imports weight, height, waist, resting heart rate, HRV, blood pressure, VO₂ max, steps
and sleep. A re-import adds only what is new. Apple Health keeps HRV as SDNN (an Apple Watch's); WHOOP's
own export brings its HRV as RMSSD, and the two are never mixed. Apple Health files any app's HRV as SDNN, so a day
another app wrote (WHOOP, Oura, Garmin, Polar…) waits in Records for one click, ✓ or ✗; a day the watch
wrote keeps the watch's. An HRV more than 60 days old shows its date in the attention color. A night counts on the
morning you wake up, in the time zone you slept in; when that zone isn't this computer's, Health says which beside
the night's date, as "Oct 28 (UTC+9)". It never imports body fat or lean mass: a bathroom scale's bioimpedance reading
swings with hydration, too much for the gap to the ideal (see Body fat under Measuring guide).

### Health Auto Export

Health Auto Export is a separate iPhone app, by HealthyApps, that saves what Apple Health holds to a file. Its JSON is
the quick way in: the values Vitruvian reads, over the dates you pick, where `export.zip` holds everything Apple Health
has. Exporting needs its Basic tier, a one-time purchase ($2.99 in the US App Store), once its first seven days are
over; Vitruvian needs nothing from Premium. HealthyApps gave Vitruvian's developer a free license for testing the
import; Vitruvian has no other tie to HealthyApps and gets nothing from a purchase.

1. In Health Auto Export: **Export** › **Manual Export**. Quick Export, as it opens, is the one to use: JSON,
   Version 2, **Summary**. Choose the dates (it starts at the last 30 days), then **Export**.
2. Send the JSON file to this computer. **LocalSend** works best (here: **Super + Ctrl + S** › Receive); emailing it
   to yourself, a cloud drive or a USB drive also works. A zip of it works too.
3. Drop it on the window, or **Choose files…** in **Add a document**. Vitruvian recognizes it by what is inside it,
   whatever its name.

Summary, the default, is the one we recommend: it is small, quick to make on the phone, and it holds your sleep. It has
one figure a day for each metric, and Vitruvian reads each as that day's: steps the day's total; resting heart rate,
HRV (SDNN), VO₂ max and weight the day's value; sleep the night's time asleep, with its core, deep and REM, on the day
the night ended, as Apple Health's own nights are; and blood pressure the day's average, which Definitions says. A day
can differ a little from Apple Health's own export, which keeps every reading: where you took several blood pressure
readings, or where the app rounded a figure.

**Detailed** keeps every reading. You need it only for several blood pressure readings a day, and then only through
**Advanced**: **Export Format**: JSON. **Export Version**: Version 2. Turn **Summarize Data** off. Under **Select
Health Metrics**, choose only what you need (Blood Pressure, say), pick a **Date Range**, then **Export**. Quick
Export's Detailed currently leaves out sleep, a bug HealthyApps has confirmed and plans to fix, so Summary is the one to
use for sleep. Detailed can also be very large: a week of everything can pass 100 MB, and a file over 256 MB is refused
before it is read: "This file is too big to read. In Health Auto Export, choose Summary (the default) and export again."

Vitruvian reads from either file only the values it reads from Apple Health's own export: weight, height, waist,
resting heart rate, HRV (SDNN), blood pressure, VO₂ max, steps and sleep, a Detailed file's readings by Apple Health's
own rules. Adding the same file again adds nothing, and nothing is counted twice: on a day another source brings too,
the record keeps one figure, from the source with more days of it, and a device's own readings come before its day's
summary. Everything else in the file (State of Mind, medications, symptoms, cycle tracking, ECG, heart rate
notifications, workout routes and every other metric) is passed over unread; of a workout, only its field names are
read, to tell the version. None of it is kept. A file added up by week or month is refused, as its figures are no
day's, and so is a Version 1 file with workouts in it; without workouts the two versions are the same, and either is
read. The full Apple Health export works as before.

### Health Connect export

On Android 14 and later, Health Connect makes the export on a schedule, and saves it to a cloud
drive app (Google's menu names; some phones name them differently):

1. On the phone: Settings › search "Health Connect" › **Manage data** › **Backup and restore** ›
   **Scheduled export**. Choose **Daily**, **Weekly** or **Monthly**, then **Next**.
2. Pick a cloud drive app and a folder in it, then **Save**. Android saves `Health Connect.zip`
   there on that schedule, while the phone is charging and idle.
3. Send `Health Connect.zip` to this computer: download it here from the cloud drive, or download it
   to the phone and send it with **LocalSend** (here: **Super + Ctrl + S** › Receive). A USB cable
   also works.
4. Drop `Health Connect.zip` on the window, or choose it with **Choose files…** in **Add a document**.
   A renamed file works too: Vitruvian recognizes the export by what is inside it.

Vitruvian imports weight, height, resting heart rate, HRV (RMSSD), blood pressure, VO₂ max, steps
and sleep, the same as from Apple Health except the waist (Health Connect has none); never body
fat, lean mass, calories or workouts. Steps come from the one app with the most steps that day.

Sleep, from either export, comes from one app or device each night, so a switch from one to another
just works: a night with sleep stages beats one with only time in bed (a watch beats a phone), then
the app or device with the most nights, then the one with more sleep that night. Each night counts
once, on the day you wake up: its asleep stages, or the whole session when it has none. Resting heart rate
and HRV take one app or device a day the same way, never the average of two, across every export you add: a
day two devices report goes to the one with more days of it, never to the export added last, and a device's
own import beats the same day read from a document. Health says which is used on such days ("On days WHOOP and your
Apple Watch both report resting heart rate, WHOOP's reading is used.").

### WHOOP export

1. In the WHOOP app: **Settings** › **App Settings** › **Data Export** › **Create Export**.
2. WHOOP emails you a link to a zip, usually within an hour (up to 24 h). Add that zip as it is: drop it on the
   window, or choose it with **Choose files…** in **Add a document**. Vitruvian recognizes it by what is inside it.

The zip holds CSV files. It reads resting heart rate, HRV
(RMSSD) and time asleep from `physiological_cycles.csv` and `sleeps.csv`, each day by the morning you wake up
in that night's own time zone, and leaves out naps, workouts and journal answers. When a night's zone isn't this
computer's, Health says which beside its date, as "Oct 28 (UTC+9)", on Sleep, Resting heart rate and HRV alike.

### Any other zip

A zip from another product, or a zip of documents, is unpacked into Vitruvian's folder, never past it: a link,
a path outside the zip, a password, more than 2,000 files, more than 1 GB in all or a zip inside a zip inside
it is refused. An export inside goes to its importer, and the documents beside it are named as not added: add
them on their own. Otherwise documents and data files go to your agent together; it reads data with code, sends
only what Vitruvian tracks from the last 90 days, and marks what it is unsure of, which waits in Records. A file
Vitruvian can't read (a HEIC photo, say) is named as not added, and a zip with nothing Vitruvian tracks says so. An
iPhone's HEIC photo, dropped or chosen, is refused with the way on: take the photo with Settings › Camera › Formats ›
Most Compatible, or screenshot it. A document over 100 MB is refused: add the
pages with your results.

### Measuring guide

Measure the way the ideal was measured (ANSUR II): on the **right side**, with a steel or
fiberglass tape held just snug enough to touch the skin, bare-chested in shorts. Torso
sites (chest, shoulders) are read at the **top of a normal breath in**; the waist at the
**end of a normal breath out**, in the morning, fasted, with the same tape each time. Take two
readings; when they differ by more than the site's allowable error, Vitruvian asks for a third
and keeps the middle one.

| Site | Where |
|---|---|
| Weight | Morning, after the bathroom, before eating or drinking, same scale on a hard floor, no clothes |
| Waist | At the navel, standing relaxed, at the end of a normal breath out; morning, fasted, same tape |
| Chest | Tape level around the chest's most forward point, arms hanging |
| Shoulders | Around both shoulders over the midpoint of each deltoid (the tape may not be level) |
| Hips | Around the buttocks at their fullest point, tape level |
| Neck | Just below the Adam's apple, tape square to the neck |
| Flexed biceps | Arm forward at shoulder height, elbow at 90°, flex hard; tape around the peak |
| Flexed forearm | Upper arm forward at shoulder height, elbow at 90°, fist clenched hard and facing your head; tape across the elbow crease, square to the forearm |
| Upper thigh | Just below the buttock crease, tape square to the thigh, muscles relaxed |
| Lower thigh | Tape level, lower edge at the top of the kneecap, standing, knee relaxed |
| Calf | Tape level at the largest point; three readings, the largest counts |
| Wrist (once) | Just below the bony tip on the thumb side |
| Ankle (once) | Standing, feet about 4 in (10 cm) apart; tape level at the narrowest point above the ankle bones |
| Arm span (once) | Needs a helper: back to a wall, arms straight out level, fingertip to fingertip |
| Height (once) | Barefoot, heels together, head level |

The check-in is due every 2 weeks; the once-only sites are asked until they have a value;
the fitness tests (push-ups, one-leg stand, sit-to-stand) join it until you have done them once,
then every 13 weeks, and **Start fitness tests** on the Health tab starts them any time. Each is optional: leave its
box empty and it is not saved this time. VO₂ max is never typed in; it comes from a watch or a lab
test (Apple Health, Health Connect or a document). **Next** checks a site and moves on; everything is saved at the
end, or as soon as you leave the check-in another way (a tab, Add a document, closing the window), as
Esc does, by a process of its own, so closing the window never cuts it short; a check-in that a shell restart
interrupts is kept as you enter each reading and saved the next time the window opens, and a save that fails keeps
it for **Start check-in**, as it keeps a reading that still waits for you to confirm it ("Weight waits for you. …
Start check-in to confirm or fix it."). A reading that waited from an earlier day is saved under the day you took it,
whether you confirm it or fix it, and the check-in says so beside its box ("Taken on Oct 15: it is saved under that
day."). A site you fix after part of a check-in was saved is saved again as you fixed it, or waits, whichever way you
leave. **Definitions ›** and **‹ Back** return you to the same site with what you typed. Any site
in the side list opens with a click. To fix a site you already entered, click it (or press **‹ Previous**, or
Shift+Tab in an empty first box); it reopens with your readings, each in its own unit. An answer to "Press Enter to keep
it." or to "Is that 91 lb or 91 kg?" belongs to that one reading: a reading you change is asked about again, Enter on
one you reopen asks again, Tab leaves it as it was, and leaving never saves one you didn't answer for as it reads.
Up and Down move exactly one site, Down checking what you typed first; Enter and Next go on to the
next site that still needs a reading; Left and Right move between readings when the cursor is at the
edge of the number. A site that couldn't be saved keeps the check-in open on it, named.

Body fat: a DEXA scan or other body scan, added through Add a document, is used
when it is 28 days old or less. Body fat or lean mass that an older import brought from a scale
stays in your record but is never used. Otherwise Vitruvian estimates it from your weight and waist
with the Army one-site equation (2023), shown as a whole number and labeled "Estimate, on average
about 3 points under a DEXA scan. A DEXA scan is more precise." (see Estimated body fat under Definitions).

### Make a plan

Vitruvian is a health index first: the bar, its hover and its dropdown show your waist against
its ideal, your latest readings and any values to check, never a plan. When you want a plan,
press **Make a plan** on the Plan tab (or in the right-click menu). Vitruvian gathers your
measurements against the ideal (waist first), body fat with its label, 4-week changes, labs,
wearable averages, your age, an estimated daily energy range, an intake range and a protein range of 1.6–2.2 g per
kg of your ideal weight. It adds **Your setup**, which you fill in once on the Plan tab: Gym or Home
(a gym's name and town, or your town, at most; never an address), your equipment, days and minutes,
any Limits and your experience. **Which days ›** lets you name the days you train, if you like; it is never asked
for, and like the rest of Your setup it stays on your computer, read only by your agent with Your setup. With days
named, each day of the plan is on one of them, Monday first. For dumbbells and kettlebells, **Weights you have** takes a list ("35, 53,
75" means exactly those) or a range ("5–50" means adjustable), and a plan can't state a weight you don't own. Before your agent opens, a box under the header names it, what it gets and who
else receives it (see What leaves your computer); only **Make a plan** there writes the brief and opens it. Your
agent opens in a terminal and writes the plan; it asks you nothing. Your plan is written by your own agent at its own settings. A higher reasoning setting may give a more careful
plan, and takes longer. Vitruvian then checks every exercise against your equipment and Limits; a full dose for
each (sets, reps, rest in seconds and reps in reserve for a lift; seconds, rest and "N s in
reserve" for a plank, carry or hold; minutes and effort for cardio); every session inside your minutes;
no isolation work on a site already over its ideal; every number against your record and Your setup
(a number with a unit must appear there with that same unit, so "55 bpm" does not pass when 55 is
your VO₂ max ideal); and its words against lists of harmful lines (pushing through pain, a skipped meal, a held
breath). It refuses any plan these rules catch, though no list catches every wording. A plan also carries your agent's own line on how to move forward
for each kind of exercise: Vitruvian checks that it names its step and holds it to your weights, and reads it with
every other rule (food, calories, protein, age and every number), never which step it is; Definitions says what
"reps in reserve" means. Only when all of it passes does the plan show, with "Checked by
Vitruvian: each exercise's equipment is in your setup; the calorie and protein figures stated are in your ranges". That line claims exactly that
and nothing more: every exercise in the days is one from Vitruvian's list whose equipment is in Your setup, or an item
of your own "other" line, and each calorie and protein figure the plan writes, in any field, is in your ranges, whatever
its other sentences ask of you. A protein figure said at a meal, by its name too ("at dinner"), is held to your range
for a meal, and figures said at two or more meals are added up against the day's top. Gear your setup lacks, named in
an exercise's name, load, workaround or bad-weather line in the words Vitruvian reads for gear ("Use the leg extension
instead", "Lie on the decline bench"), refuses the plan. When a name says more than its own name, a side, a hand or a
pace, or one of those lines says more than gear Vitruvian checks, the body and how the lift is done, the equipment part
is left off the line, and Not checked counts those names and lines. It sits with Vitruvian's other lines, above
everything your agent wrote. plan-check also refuses a plan whose words it reads as naming Vitruvian, carrying a check
mark, saying something was checked, or saying the plan is safe or keeps, spares, suits or is gentle on a limit or a
part ("Safe to follow as written.", "Fits your limits.", "Your knee is spared in every session."). It reads these in
the wordings its lists hold, and no list holds every way of saying one, so a line under "Written by your agent" is
your agent's word, never Vitruvian's.

**Limits and holds.** No line claims a limit kept: a plan can be written in more ways than any check reads. Wherever
Your setup has Limits or an experience note that says more than training and what you enjoy, or your record holds the
plan (16 and 17, a lean waist or a BMI under 18.5, an eating disorder,
the kidney protein cap, a blood-pressure or a lab line), the plan shows this line in the attention color, every time,
on the tab, on its PDF and in plan-check's answer: "You wrote: Bad right knee. Vitruvian refused any plan it read going
against these; check that nothing in this one does. Because you are 16 or 17, this plan has no cut and no calorie
figure, and keeps 2 or more reps in reserve on every lift. Check that nothing in it asks you to eat less, to count
calories, to lift to failure or to add load quickly." It lists each sentence of your Limits as you wrote it, then
each sentence of your experience note that names a body part, or a word Vitruvian doesn't read as training, a sport, a
time or a preference ("Weak lower back", "Glaucoma", "On beta blockers"), then each hold in plain sentences, why and
what to check, never shortened to a mark. A
note of what you enjoy or have done ("Enjoys rowing", "Bench 185 for 5") names nothing, and a note sentence that says
an injury in words Vitruvian reads ("Knee reconstruction", "My knee gives out") is read as Limits are. Vitruvian reads each phrase of Limits ("Bad right knee", "No deadlifts", "No
jumping", "Doctor said no lifting over 20 lb"): it refuses an exercise that loads a part you named without a workaround
that says how it spares it, a ruled-out move ("No jumping", "Nothing overhead") refuses every exercise it reads doing
it, and a cap refuses every load it reads past it. Under a doctor's load cap, "not to lose weight", a protein ceiling or
one of your record's holds it refuses any line it can't read whole, and names the words for your agent to rewrite. A
phrase it can't read ("Can't bend my knee past 90 degrees", a stiff neck, which no catalog exercise loads) is named
under the box: "Vitruvian can't read: stiff neck.". It reads English only: under a cap, a ceiling, "not to lose weight"
or a hold it refuses a line in another script, and otherwise the line names the part of the plan it couldn't read.
What no sourced bound holds is named the same way: "Not checked: a new lifter's loads, steps, volume and rest." The checked line goes
when Your setup has changed ("Not checked: your setup as it is now.") or a stop is active.
A symptom in Limits or your experience note (chest pain or tightness, dizziness, fainting, shortness
of breath, palpitations), or a heart condition (a past heart attack, a stent, AFib, heart failure, a heart valve), is never read as a
body part: preparticipation screening sends anyone with one to a doctor before exercise, so the plan then says only "See your doctor before starting." until you remove it. Pregnancy and an organ transplant stop the plan the same way. A symptom you say you don't have ("No
chest pain") or that your doctor cleared ("cleared by my cardiologist") stops nothing and is not checked. A
clearance counts only from a clinician, for exercise, and never for a symptom that came after it ("cleared by the
hospital to go home" or "by my chiropractor" is none). A lab in the range that defines a disease stops the plan the same
way: an eGFR under 15 (kidney failure), an HbA1c of 6.5% or more or a fasting glucose of 126 mg/dL (7.0 mmol/L) or more (diabetes) or a hemoglobin under 8.0 g/dL (severe
anemia), until a newer result is outside it or Limits says your doctor cleared you for it. An eating disorder named there (anorexia, bulimia, binge
eating, or recovery from one) sets a hold: the brief asks your agent to keep your weight steady, and Vitruvian refuses a
plan it reads naming a calorie figure or losing fat, since weight loss outside the treatment team can bring a relapse
(Ralph et al., J Eat Disord 2022;10:121, PMID 35978344). If your record moves while the plan is written (a stop, a kidney
result, a new priority, Your setup), Vitruvian refuses the plan and your agent starts again from the
new record. A plan rests on your waist and weight, so Make a plan needs each recorded once, and it never waits
for newer ones: the plan uses your latest numbers, and the line under Make a plan says how old they are ("Your
waist is from Nov 12. A check-in would sharpen this plan · Start check-in ›", once your waist or your weight is more
than 28 days old) and what waits in Records ("6 values to check aren't in this plan · Records ›"). Rewrite plan always writes a new plan. Your agent and the check treat every value as current, and it's
yours to update what the window shows as old. A date turns the attention color past twice its normal retest: 14 days for a
weigh-in, 28 for a check-in, 182 for a fitness test and 12 months for each lab. Where the screen would
otherwise mislead, it says so in words: "Overdue since Nov 19" for a late check-in, "from Nov 6" for an old
weight, and the scan's date when a scan past 28 days leaves the body fat to the estimate. While a plan is
made, one line names your agent and its terminal window; if nothing comes back, **Stop waiting for this
plan** lets you make another (at once with an agent whose terminal Vitruvian can't see). A plan with fewer days than Your setup allows says so ("3 of your 4 days"). The terminal
stays open: reply there with anything the plan should know (travel, a flare-up) and the agent
rewrites the plan through the same check. Lasting context belongs in Your setup's Limits.

The Plan tab lays the plan out as its PDF does: each day opens with "DAY 1" and its title, its exercises are
numbered rows with the sets and reps in bold in one column, rest and reserve a size smaller, then a smaller gray line
with the equipment the name doesn't already say ("barbell, rack" under Bench press, nothing under Dumbbell curl) and
your agent's note. Your setup's lines head the tab, the plan's focus one of them ("Focus: Shoulders · Chest"), with any
notice under them; beside them, over the reading column, are Vitruvian's own lines: the doctor lines, the Checked line
and every limit and hold to read your plan against. A faint rule runs across the plan below them, and under it
everything your agent wrote, under "Written by your agent": the training days run down the first column, every day
in order, and Progression, Habits, Food and Summary stand in a reading column beside them, held in view while
the days scroll; taller than the window, it scrolls on its own. Only where the window can't keep every exercise on one
line beside that column (a half-screen window, say) is the plan one column: the days, then the rest. On one line, the
name, the sets and reps, and rest and reserve each stand in a column through the whole plan; where one row wouldn't
fit, rest and reserve go under every name. A faint rule parts the days and runs down the gutter; Progression, Habits,
Food and Summary are small labels like "DAY 1", so a day's title is the largest text, the habits are short
bullets and Food is two lines, protein then energy. Progression's kinds stand in a bold column. With the
pointer on an exercise's row, or Tab on it, and only then, **Not at my gym** (or **Don't have this** at home) shows
past its sets and reps and takes that equipment out of Your setup; for an exercise that needs two items (a bench press needs a barbell and rack
and a flat bench), it asks which one. Whenever Your setup no longer matches the setup the plan was written
for, the Plan tab says **Your setup changed · Rewrite plan ›**: one click asks Make a plan's question. It asks for a
rewrite only when a plan written now would come out different, and says why: a cut starts or ends, a doctor line
appears or clears, a site joins or leaves your focus, your waist moves 1 in, or your 7-day average weight moves 5%
(**Your waist moved 1.2 in since this plan · Rewrite plan ›**). A weigh-in or a night's sleep asks for nothing.
Nothing launches on its own.

**Save plan as PDF**, beside Make a plan once a plan has passed, puts it in `~/Documents/Vitruvian` (the notice
names the folder, and a click opens it) on one narrow page, half a Letter sheet wide and as tall as the plan, that
scrolls on a phone and prints cleanly: the app's mark and name, "Training plan" with the date, and the focus; then
"From Vitruvian", Vitruvian's own lines in a block of their own (any doctor line, the tab's own Checked line in words,
and every limit and hold to read your plan against); then, under "Written by your agent", each day under a band ("DAY
1 Upper body", its minutes on the right) and its exercises as numbered rows, the sets and reps on the right and your
agent's notes under them, and Progression, Habits and Food as one closing block, with no links. There are no page
numbers. Vitruvian writes that page, not your agent. Both PDFs carry their own typeface (Adwaita Sans, SIL Open Font License) and colors, so
they read the same on any machine and never follow your theme; the mark is md-human from Material Design Icons
(Apache License 2.0).

Your height and birth year are **Your details**: onboarding asks both, and you can change them
from the right-click menu ("Your details") or by clicking your height under Body's table. A new
height is a new entry, never an overwrite, and every ideal is recalculated for it. Your birth year
gives your agent your age for a plan; no ideal uses it.

Each exercise in a plan has one short cue from your agent on how to do it well ("brace, then sit down between your
heels, chest up"), shown under it on the Plan tab and in the PDF. Vitruvian checks a cue as it checks the rest of the
exercise: one line, never a link or a command, and nothing your Limits rule out. A plan written before 0.1.22 has no
cues until your agent writes it again.

The ideal is a lifelong goal, so there is no schedule: no week counts, no end date, no "ahead"
or "behind". Vitruvian does not track the plan: no workout or meal logging, no reminders. It
measures the outcome, waist first, and you can make a new plan whenever you want.

When a value is worth a professional's look, Vitruvian says "Consider checking with your doctor."
It shows that line itself beside your plan, for as long as it holds, and refuses a plan that argues
with it. After a blood-pressure reading above 180/120, Vitruvian shows "Seek medical care now." on Health and
Plan, and a plan says only "See your doctor before starting.", however long ago it was, until the readings after it
make a 7-day average: a week of readings, on at least 3 days. One lower reading is not enough. A reading at or over
160/100 shows "See your doctor soon." the same way, and so does an eGFR under 30 (KDIGO 2024). A symptom in Your setup (chest pain or tightness, dizziness,
fainting, shortness of breath, palpitations) or a heart condition stops a plan as the blood pressure does, until you
remove it. Vitruvian keeps
measuring.

### Export to workout app

**Export to workout app ›**, beside Save plan as PDF on the Plan tab, asks which app you log your workouts in,
Liftosaur or HeavySet, and opens that app's panel in its place; **‹ Workout apps** goes back, and the app you picked
last says "Last used".

**Liftosaur** is a free lifting app for iPhone, Android and the web that needs no account:
[App Store](https://apps.apple.com/app/id1661880849) ·
[Google Play](https://play.google.com/store/apps/details?id=com.liftosaur.www.twa) ·
[liftosaur.com](https://www.liftosaur.com).

Its panel shows the program exactly as Liftosaur will read it, a code to scan, **Copy link** and **Copy program
text**. On your phone, open Liftosaur › Import from link and paste the link; on Android, scanning the code
with Liftosaur installed opens it in the app. Or, with a free Liftosaur account, open liftosaur.com/planner on a
computer, choose **Full Program**, paste the program text over what is there and choose **Add this program to your
account**: it appears in Liftosaur on your phone. Your progression and habits stay in Vitruvian; Liftosaur gets the
training days. Each day comes in with its exercises, sets and rests; each exercise's note gives the reserve ("2 reps
in reserve"), its cue and any gear Liftosaur's own line doesn't name. Vitruvian writes no weight: you pick your own,
as the reserve says. An exercise Liftosaur has no name for comes in as one of your own through the link, and the panel
names it; the program text can't bring one, so add it in Liftosaur first. Importing again asks before it replaces the
program, which is always called "Vitruvian plan". Vitruvian doesn't follow what you log in Liftosaur.

**HeavySet** is a lifting app for iPhone only: [App Store](https://apps.apple.com/app/id1171500310).

Its panel shows the plan's training days exactly as HeavySet will read them, one routine a day, a code to scan and
**Copy plan**. The code goes through a free Apple shortcut, [Send to
HeavySet](https://www.icloud.com/shortcuts/3de5ea5eb3b54f48a4934bb369b6e75c). Add it once: open that link on
your iPhone, or click **First time? Add the shortcut ›**, scan the code there with the Camera and tap **Add
Shortcut**. Importing needs HeavySet's upgrade: without it, imported routines stay locked.

#### HeavySet, step by step

First get HeavySet and the Send to HeavySet shortcut on your iPhone: both links are
[just above](#export-to-workout-app).

Step 1 is the code in [Vitruvian's window](#the-window-with-sample-data). The picture shows the taps after it, on an
iPhone with the sample plan, each with its step's number, then the plan's folder and its routines. It was made before
Vitruvian sent timed work, so the plan's plank and its Day 4, Rowing, aren't in it.

<img src="docs/readme/heavyset-steps.png" width="840" alt="The sample plan's import on an iPhone, six screens in order. Step 2, HeavySet's Routines screen: a ring on the paste button, between Edit and +. Step 3, iOS asks whether HeavySet may paste from Shortcuts: a ring on Allow Paste, above Don't Allow Paste. Step 4, Import Routines with the plan's text: a ring on Import. Step 4 again, the folder screen: a ring on Choose, at the bottom right. Then your plan: in Routines, under HeavySet's own Improvised Workout, the folder Vitruvian Plan of Dec 21 2026, 3 items. Last, inside it, its three routines, Vitruvian Day 1 Upper body, Day 2 Lower body and Day 3 Full body.">

1. On your iPhone, run Send to HeavySet and point it at the code. HeavySet opens.
2. At the top of Routines, tap the paste button (the middle one, between **Edit** and **+**).
3. Tap **Allow Paste**. To skip this next time: Settings › Apps › HeavySet › Paste from Other Apps › **Allow**.
4. Tap **Import**, then **Choose**.

A plan too long for one code, as the sample plan is, gets a code a day, with ‹ and › between them, and one more step:

5. For each next day, › shows its code: repeat steps 1 to 4, but on the folder screen open Vitruvian Plan of Dec 21
   2026, then **Choose**.

When the plan has timed work (holds, carries, cardio), the last step is a switch in HeavySet, the fifth with one code and
the sixth with a code a day. It names the plan's timed exercises, here the sample plan's.

The screens show one exercise, a farmer carry from a test that isn't in the sample plan: its line before, the switch and
its line after. The same goes for each exercise the step names.

<img src="docs/readme/heavyset-timed.png" width="840" alt="Timed Exercise on an iPhone, three screens in order, with a farmer carry from a test, not from the sample plan. Before: the carry's line in its routine shows Reps with no number, 3 sets and Rest Duration 1:00. Then the exercise's own screen, from the fourth tab at the bottom: a ring on the Timed Exercise switch, still off. After: the same line shows Secs, 40, with its 3 sets and Rest Duration 1:00.">

6. Once for each of Plank, Rowing and Rowing Intervals that's new to your HeavySet: in **Exercises**, the fourth tab,
   open it and turn on **Timed Exercise**, which stays on for later plans. Until you do, its line shows Reps with no
   number; its seconds came in with the sets and any rest, and show once it's on.

Your plan is in Vitruvian Plan of Dec 21 2026. HeavySet shows the whole name in the list of folders and cuts it short
inside the folder.

In a routine's list, a timed exercise shows "Reps -" even with the switch on: open it to see its seconds. An exercise
keeps its name from plan to plan, so one you turned on before comes in with its seconds showing. A move done on each side
is an exercise of its own in HeavySet, with its own switch: Side Plank Each Side isn't Side Plank. One that is your own
goes by your plan's words for it.

HeavySet adds the plan's folder from wherever you paste, so paste from the top of Routines, and for later days open the
plan's folder on the folder screen. iOS asks for **Allow Paste** at each import while Paste from Other Apps is set to
Ask; set to Allow, it never asks, and step 3 is gone.

To build the shortcut yourself, put four actions in this order: Scan QR or Barcode, Get Text from Input, Copy to
Clipboard, Open App (HeavySet). Without Get Text from Input, HeavySet finds no routines to import. No shortcut? Point the
Camera at the code, tap the code button at the bottom right, then Copy; open HeavySet and, at the top of Routines, tap
paste. Or Copy plan and send the text to your iPhone another way.

Your progression and habits stay in Vitruvian; HeavySet gets the training days, every exercise in them. Each lift comes
in with its sets, reps and rest (as minutes and seconds), and its reps in reserve as RPE, 10 minus the reps in reserve
(2 in reserve is 8 RPE). A hold or a carry comes in with its sets, seconds and rest; one done on each side is one line,
and its seconds are for each side. Intervals are a set for each round, the hard piece its seconds and the easy piece its
rest. Steady cardio is one set of its whole time in seconds: 30 minutes is 1800. Cues, gear, each day's time, a hold's
seconds in reserve and steady cardio's pace stay in your plan; the panel names those your plan has. Each plan's routines
go in one folder of their own at the top of Routines, named for the day the plan starts ("Vitruvian Plan of Dec 21
2026"; the next plan you send that day is "Vitruvian Plan 2 of Dec 21 2026"), so a changed plan never mixes with the one
before it. A plan counts as sent once its panel shows a code or you copy it, never for being written. HeavySet never
joins two folders of the same name: the same plan pasted twice is there twice. A routine is named for its day,
"Vitruvian Day 1 Upper body", in 32 characters at most: a longer title is cut after a whole word. Vitruvian writes no
weight, and doesn't follow what you log in HeavySet.

Checked on a real iPhone, HeavySet upgraded. On 2026-12-21 the sample plan's lifts came in as three routines in order,
every exercise with the right sets and reps; Bench Press, opened, had 4 sets, 6–8 reps, 2:00 rest and RPE 8. A code a
day was checked on 2026-12-23: Day 2's routine, pasted with the plan's folder opened on the folder screen, landed beside
Day 1's. On 2026-12-25 the sample plan came in as one folder at the top of Routines, Vitruvian Plan of Dec 21 2026, with
its three routines. The steps' screens are from that iPhone, on those last two days. On 2026-12-27 timed work came in
too: rowing intervals, a farmer carry and a kettlebell carry had their sets and rest at once, and with Timed Exercise
turned on after the import the routine showed the 40 seconds beside its 1:00 rest. On 2026-12-28 a sample plan's plank,
steady rowing and rowing intervals each showed their seconds with the switch on, and in a later import an exercise turned
on before showed its seconds at once.

HeavySet has no fixed list of exercise names, so Vitruvian sends plain names such as Bench Press and Leg Press. If your
HeavySet already has a lift under another name, the import adds it as a new exercise: open either one and use Merge &
Replace Exercise to join them.

### Ask your agent

**Ask your agent** sits beside **Add a document** on every tab, and in the right-click menu beside **Make a plan**. A
click asks first, in a box under the header, every time: "Ask Claude? It gets your whole record: your height and
age, your measurements, wearable data and labs with their dates, your plan, and Your setup with its town and Limits.
Claude sends it to Anthropic, unless you set Claude up with another provider.", with **Ask** and **Cancel** buttons.
What it lists is what your record holds. Only **Ask** (or Enter) writes your record for the agent and opens the
agent it named in a terminal, and it
greets you with "What would you like to know?" **Cancel** (or Esc), closing the window or a minute without a click opens
nothing and writes nothing, and the right-click menu's row opens the window on the same line. There is no list of
questions and no box to type in: ask anything there.

- **What your agent gets.** Before it opens, Vitruvian writes your record for it: every value it counts, each with its
  date and where it came from (a check-in, a weigh-in, Apple Health, a lab report: a document by its kind, never its
  file's name); Body and Health as the window shows them; each ideal and gap; your plan with Vitruvian's check; Your
  setup and its Limits; and Definitions with their sources. A wearable's last 30 days or so are there day by day, and
  each week before them as its average, lowest and highest, so years of data stay short enough to read whole. The
  trends are Vitruvian's, never your agent's arithmetic: your weekly weight pace over 4 and 12 weeks, each tape site's
  change since its first and its last-but-one reading and whether that is more than the site's measuring error, each
  lab's change between its last two results, and how many check-ins your plan has seen. For more (a day shown as a
  week, the weekly averages between two dates, a change between two dates), your agent runs Vitruvian's read-only
  commands, which print numbers from your record and change nothing.
- **What it says.** It quotes Vitruvian's numbers and never makes one up, and says when a change is within a tape
  site's measuring error. Anything clinical goes to your doctor, as in a plan: it never diagnoses, and it never argues
  with a line Vitruvian shows.
- **The web, without your numbers.** When your agent can search the web, it may look up equipment and prices, your gym
  or a study. It never puts your numbers or health details in a search: it searches the general question and applies
  the answer to your record itself. It finds your gym's website by the gym's name and town. Asked about equipment, it
  may name products, and it says prices and availability come from the web as of today. Pi and the local model run
  without the web, so they say when they can't look something up.
- **A plan change goes through the check.** Ask for a change ("swap the lunges", "a shorter Tuesday") and your agent
  writes a new plan as Make a plan does, from a fresh summary of your record and the same rules, until Vitruvian's
  check passes; then it is on the Plan tab. A change to Your setup's equipment, minutes or Limits is yours to make on
  the Plan tab first.
- **Your training days, after your yes.** Say you want other days and your agent asks first, in plain words: "Change
  Your setup to 4 days a week? (yes/no)", with the days of the week only when you named them ("Monday to Thursday").
  Only your yes in your next message changes them, and only the days a week and which days: nothing else in Your
  setup changes this way, and no other agent, terminal or earlier Ask can change them. A box under the header on
  every tab then says "Your agent changed Your setup: 4 days a week." with **Undo**, which puts back exactly what was
  there and leaves the plan as it is ("Your setup is back to 3 days a week. Your plan still has 4 days." with
  **Rewrite plan**), and **Keep**. It stays until you choose one, or save Your setup yourself, and your agent rewrites
  the whole week for the new days as for any change. A plan with no set days says how to handle a missed day.
- **It never writes your record.** To add a value, use Add a document or a check-in.

What your agent reads goes to its provider under your account with them, or with Omarchy's local model to the computer
that runs it, as for Make a plan (see What leaves your computer). While a plan is being made, a document is being read or your Ask terminal is still open, Ask your agent
says so and opens nothing new: close that terminal to start again. Before you enter your height, it isn't offered.

## Definitions

The window's footer link **Definitions ›** opens the same reference in the app, one line per
metric. The evidence behind each ideal and choice:

| Number | Ideal | Why, and the evidence |
|---|---|---|
| The shape | one shape at 1.80 m, scaled exactly | Vitruvian's definition: a single ideal male build, so every height gets the same proportions. 1.80 m is the male height found most attractive (Pisanski 2022, PMID 36092066: 179.2–180.4 cm preferred across four countries; Dial & Brown 2025, PMID 41055861: 181.2 cm; Courtiol 2010, PMID 20199563). No health optimum for height exists or is claimed (ERFC 2012, PMID 22825588). |
| Tape sites (neck, shoulders, chest, hips, arms, thighs, calf, wrist, ankle, arm span) | ratio × height | Derived from the anchor using ANSUR II proportions; see Tape sites below. |
| Waist | 0.445 × height | Vitruvian's choice, well inside the waist-to-height zone under 0.5 that health studies favor; no study names 0.445 itself. In a meta-analysis of 72 cohorts, mortality rose above 0.50 (Jayedi 2020, PMID 32967840); see also Ashwell, Gunn & Gibson, *Obes Rev* 2012;13:275, PMID 22106927; Ashwell & Gibson 2016, PMID 26975935; Gibson & Ashwell 2020, PMID 31840619; Browning 2010, PMID 20819243; Potter 2026, PMID 42533083. "Keep your waist circumference to less than half your height" is Ashwell & Gibson 2014 (*BMC Med*, PMID 25377944), also NICE's 2022 obesity guidance. The Army's own standard since July 2026, waist-to-height under 0.55, is far looser. Waist fat is the fat that matters most, so the waist leads. |
| Body fat | 13.5% | Lean and athletic: the boundary of the American Council on Exercise's "athletes" (6–13%) and "fitness" (14–17%) bands, at the lean end of the 13–16% band that studies find most attractive in men (Xia 2025, *Pers Individ Dif* 243:113240, DOI 10.1016/j.paid.2025.113240: peak near 13–14% on DXA-scanned bodies; Lei & Perrett 2021, PMID 32449533: 14.5–15.0%; Brierley 2016, PMID 27257677: 15.9%). Health cohorts barely reach this leanness, so they are context only (Khan 2023, PMID 37728925, both sexes; Sedlmeier 2021, PMID 33437985; Lee 2018, PMID 29970408). |
| Lean mass | FFMI 22 at 1.80 m | A well-trained, drug-free build. Health cohorts favor more fat-free mass (Sedlmeier 2021, PMID 33437985: HR 0.70 at FFMI 21.9; Haas 2026, PMID 42430205: 49 studies, men RR 1.56 low vs high), and strength cues make up most of male bodily attractiveness (Sell 2017, PMID 29237852). Lean mass scales with height cubed, so the FFMI shown is 22 × height ÷ 1.80 m. Raw FFMI passes 25 from 6′9″; Kouri's drug-free limit of about 25 is height-normalized, where the ideal is 23.5 at 6′9″ (Kouri et al., *Clin J Sport Med* 1995;5:223, PMID 7496846). |
| Weight | lean ÷ 0.865 | Follows from the lean mass and 13.5% body fat. With lean mass above the ideal's it uses your own, so fat to lose never asks you under 13.5%. |
| Estimated body fat | — | Without a measured value from the last 28 days: the Army one-site equation (2023), −26.97 − 0.12 × weight (lb) + 1.99 × waist (in, at the navel), as fielded with Army Directive 2023-11 (June 9, 2023) and DA Form 5500, and worked through for 210 lb and 35 in by the Army's IG Update 23-4 ([home.army.mil](https://home.army.mil/jackson/download_file/view/84278f84-10a3-4177-a3bc-6d2f08ae7866/1016); also Potter & Friedl 2025, PMID 39721003). In July 2026 the Army replaced its tape test with waist-to-height under 0.55 (Army Directive 2026-13 rescinds 2023-11). The equation stays because it is still the best-validated tape equation: RMSE 3.35 points against DEXA in 1,261 men (Taylor 2024, PMID 38646612, development cohort); in men, on average 2.8 points under DEXA, 95% between 9.4 under and 3.8 over, an RMSE of 4.4 points that includes that bias (McClung 2025, PMID 40016560, for the equation as the Army fielded it in 2023, its 2.5% offset built in); +1.3 ± 4.8 against a four-compartment model, waist by 3D imaging (Florez 2024, PMID 39411840). Older military tape equations read over for lean people and under for people with more fat (Potter 2022, PMID 35432005, in US Marines); for this one, adding height does not improve it (Taylor 2024). The waist pairs with the weight of its own day, so a weigh-in since moves only the fat, and an estimate never counts more lean mass than a height-normalized fat-free mass index of 25 (FFM/h² + 6.3 × (1.80 − h)), the limit Kouri 1995 (PMID 7496846) found in drug-free athletes; heavy college football players pass it (26% in Trexler 2017, PMID 27930454), so a DEXA scan is never capped. For the 1.80 m ideal body it gives 14.0%, consistent with 13.5%. The app labels it "Estimate, on average about 3 points under a DEXA scan. A DEXA scan is more precise." |
| "At ideal" | within the allowable error | A gap smaller than the site's ANSUR II allowable error is measurement noise. A site counts as over its ideal only past twice that error, and a plan puts the waist first by the same rule. |
| VO₂ max | 55 mL/kg/min | Elite fitness for adult men. In 122,007 treadmill tests the elite group (top 2.3% for age and sex) had the lowest mortality, with no upper limit of benefit (Mandsager et al., *JAMA Netw Open* 2018;1:e183605, PMID 30646252). |
| Push-ups | 41 | Active male firefighters doing more than 40 push-ups had 96% fewer cardiovascular events over ten years than those doing fewer than 10 (Yang et al., *JAMA Netw Open* 2019;2:e188341, PMID 30768197). One cohort of firefighters, so the evidence is thin; it is a simple, safe test. |
| One-leg stand | 10 s | In 1,702 adults aged 51–75, failing a 10-second stand went with higher mortality (Araujo et al., *Br J Sports Med* 2022;56:975, PMID 35728834). |
| Sit-to-stand | 10 of 10 | Lower sitting-rising scores predicted higher all-cause mortality in 2,002 adults aged 51–80 (Brito et al., *Eur J Prev Cardiol* 2014;21:892, PMID 23242910). |
| Blood pressure | under 120/80, on the 30-day average | Both numbers count (see Daily below). A 14-day average of 130/80 or more (either number, at least four readings) adds "Consider checking with your doctor." A reading above 180/120 makes a plan say only "See your doctor before starting." until a week of readings, on at least 3 days, follows it; one at or over 160/100 adds "See your doctor soon." (grade 2 hypertension, 2023 ESH Guidelines; home readings judged on a 7-day average, Stergiou et al. 2021). (2017 ACC/AHA guideline, Whelton et al., *Hypertension* 2018;71:e13). |
| Weight loss line | more than 5% in 6 months, with no fat to lose or past about 1% a week | A loss of more than 5% of usual body weight over six to twelve months is how unintentional weight loss is defined in adults (Bosch et al., *PLoS One* 2017;12:e0175125, PMID 28388637, adults 18 and over), and it is worth a doctor's look; Gaddey and Holder (*Am Fam Physician* 2021;104:34, PMID 34264616) use 5% or more over six to twelve months for adults over 65. A cut you chose is no such loss, so "Your weight is down more than 5% in 6 months. Consider checking with your doctor." shows, and holds a plan's effort short of your hardest, only with no fat to lose (your waist or body fat at or under its ideal) or while the last 4 weeks took off more than about 1% of your body weight a week. Athletes aiming to lose 0.7% a week gained lean mass, while those aiming for 1.4% (1.0% achieved) kept none of that gain (Garthe et al., *Int J Sport Nutr Exerc Metab* 2011;21:97); slower loss better keeps lean mass in leaner people (Aragon et al., ISSN position stand, *JISSN* 2017;14:16). |
| Daily metrics | on the 30-day average | Resting heart rate, blood pressure, sleep and steps have ideals from the studies below; HRV is compared only with your own trend. Wellness references, not a diagnosis. |
| Labs | no ideal | Context only, under the FDA's general-wellness boundary: labs show your lab's own reference range, as written ("> OR = 40" shows as "≥ 40"); where the report printed none, a line names Vitruvian's usual range with its figures, never as the lab's. The 17 labs and their evidence are below. |
| Daily energy (plan) | an estimate | Katch–McArdle resting energy, 370 + 21.6 × lean kg (McArdle, Katch & Katch, *Exercise Physiology*), × the conventional activity factor for your training days, ±10%. |
| Intake range (plan) | up to 500 kcal under the midpoint | What a plan may state to eat, one figure or none. With fat to lose under a waist priority it runs from 500 kcal under the middle of the energy estimate up to the middle, to 50 kcal; otherwise it is the energy range itself. A deficit of about 500 kcal a day prevented lean-mass gains in a meta-regression of resistance training (Murphy & Koehler, *Scand J Med Sci Sports* 2022;32:125, PMID 34623696). In athletes lifting 4 times a week, aiming to lose 0.7% of body weight a week on 19% less food raised lean mass 2.1%, while aiming for 1.4% (1.0% achieved) left it unchanged (Garthe et al., *Int J Sport Nutr Exerc Metab* 2011;21:97, PMID 21558571). Slower loss can better preserve lean mass in leaner people (Aragon et al., ISSN position stand, *JISSN* 2017;14:16, PMID 28630601). The cap does not grow with the fat to lose. |
| Talk test (plan) | full sentences; a few words at a time | How a plan's steady cardio says how hard: easy, you can talk in full sentences; moderate, a few words at a time. An interval's work just says "hard". The talk test appears valid against both the ventilatory and the respiratory compensation threshold (Bok, Rakovac & Foster, *Sports Med* 2022;52:2085, PMID 35507232); comfortable speech is likely possible below the ventilatory or lactate threshold and not likely above it, though it may not be practical for high-intensity intervals (Reed & Pipe, *Curr Opin Cardiol* 2014;29:475, PMID 25010379). |
| Protein (plan) | 1.6–2.2 g per kg of ideal weight | Gains in fat-free mass plateaued near 1.6 g/kg a day (95% interval 1.03–2.20), and the authors suggest about 2.2 g/kg for those seeking the most (Morton et al., *Br J Sports Med* 2018;52:376, PMID 28698222). The ISSN position stand gives 1.4–2.0 g/kg a day for most people who exercise, and 2.3–3.1 g/kg for resistance-trained people in an energy deficit (Jäger et al., *JISSN* 2017;14:20, PMID 28642676). Under an eGFR of 60: 0.8 g per kg (KDIGO 2024; see Labs). |
| Session time (plans) | within your minutes | sets × (reps × 4 s + rest) + cardio minutes + a 5-minute warm-up, a plain estimate so a plan fits the time you set. A habit tied to a session, like a walk after lifting, counts toward it. |

**Tape sites.** Tape sites other than the waist are derived from the anchor using ANSUR II proportions: each site's ideal is a ratio × your height. The ratio is what an ordinary least-squares fit over all 4,082 men of the U.S. Army's ANSUR II survey (each site against height, waist-to-height and BMI) predicts for the 1.80 m anchor body (13.5% body fat, FFMI 22, waist 0.445 × height), divided by 180 cm. It is a statistical estimate, not a separately researched ideal. The anchor's waist-to-height of 0.445 sits at the 7th percentile of those men, near the edge of the data; the 41 men nearest the anchor agree within about 1–2%. Measure at the landmark shown in the Measuring guide. Sources: Gordon CC et al., *2012 Anthropometric Survey of U.S. Army Personnel: Methods and Summary Statistics*, NATICK/TR-15/007, 2014; Hotzman J et al., *Measurer's Handbook*, NATICK/TR-11/017, 2011 (landmarks, posture and allowable errors); Wiggermann 2019, *Hum Factors*, PMID 31034247; Kang 2024, *Ergonomics*, PMID 37083452.

**Reps in reserve.** How many more good reps you could have done: the scale subjects used in Zourdos MC et al., *J Strength Cond Res* 2016;30:267–75, PMID 26049792 (RPE 10 = 0 in reserve, RPE 9 = 1), and the prediction a set ends on in Halperin I et al., *Sports Med* 2022;52:377–90, PMID 34542869 (12 studies, 414 people: off by about 1 rep). Verified 2026-11-04 through NCBI E-utilities and Crossref. For HeavySet, Export to workout app writes it on that scale, as RPE: 10 minus the reps in reserve, so 2 in reserve is 8 RPE. It defines a word and prescribes nothing: how to progress is your agent's line in the plan.

**The V shape.** The fit gives a waist-to-chest ratio of 0.79, a strong V at the 2.7th percentile of Army men, and a shoulder-to-waist ratio of 1.48, broader than 96.9% of them. Studies find a lower waist-to-chest ratio more attractive (Swami 2007, PMID 17345919; Coy 2014, PMID 24958664; Garza & Byrd-Craven 2021, PMID 33057831), but none names an optimum, and none exists for a shoulder-to-waist circumference ratio. The figure's legs are the ANSUR II average (crotch height 0.490 × height), at or near the preferred leg length (Kiire 2016, PMID 26474977; Versluys & Skylark 2017, PMID 29134061).

### Daily

Each daily metric has one ideal for every adult, from at least two independent peer-reviewed sources
(at least one from 2016 or later; verified 2026-11-02 through NCBI E-utilities or Europe PMC, or the
publisher or AASM page). Daily values are noisy, so an ideal is judged only on your **30-day average**,
never on one day; Health › Daily shows the 30-day average first, then the date of your newest reading,
then the ideal, marked ✓ when the average meets it; with no reading in the last 30 days it says "No data in 30 days". An
ideal is a wellness reference from these studies, not a diagnosis. A blood pressure from Health Auto Export's Summary, its default, is
the day's average of that day's readings, kept as one reading that day.

| Metric | Ideal | Direction | Sources | Note for the plan |
|---|---|---|---|---|
| Resting heart rate | ≤ 60 bpm | at most | Zhang D et al. CMAJ 2016;188:E53–E63. PMID 26598376: 46 studies, 1.25M: RR 1.09 per +10 bpm; > 80 bpm RR 1.45<br>Aune D et al. Nutr Metab Cardiovasc Dis 2017;27:504–17. PMID 28552551: 87 studies: RR 1.17 per +10 bpm<br>Jensen MT et al. Heart 2013;99:882–7. PMID 23595657: 2,798 men: +16% per 10 bpm independent of VO₂ max<br>Drezner JA et al. Br J Sports Med 2017;51:704–31. PMID 28258178: in trained athletes a resting heart rate of 30 bpm or more is expected | lower is better; never count a slow resting heart rate against you. At or below 30 bpm, or with symptoms: "Consider checking with your doctor." (Drezner JA et al. Br J Sports Med 2017;51:704–31. PMID 28258178: in trained athletes a resting heart rate of 30 bpm or more is expected). 60 is a pragmatic cut; risk is continuous |
| Systolic blood pressure | < 120 mmHg | below | Whelton PK et al. 2017 ACC/AHA guideline, Hypertension 2018;71:e13–e115. PMID 29133356: the guideline's lowest category, < 120/< 80<br>Lloyd-Jones DM et al. AHA Life's Essential 8, Circulation 2022;146:e18–e43. PMID 35766027: < 120/< 80 optimal, all adults<br>Lewington S et al. Lancet 2002;360:1903–13. PMID 12493255: risk log-linear down to 115/75<br>Whelton SP et al. JAMA Cardiol 2020;5:1011–8. PMID 32936272: risk rises from 90 mmHg | both numbers count; a reading above 180/120 still stops a plan |
| Diastolic blood pressure | < 80 mmHg | below | Whelton PK et al. 2017 ACC/AHA guideline, Hypertension 2018;71:e13–e115. PMID 29133356: the guideline's lowest category, < 120/< 80<br>Lloyd-Jones DM et al. AHA Life's Essential 8, Circulation 2022;146:e18–e43. PMID 35766027: < 120/< 80 optimal, all adults | — |
| Sleep | 7–9 h | range | Watson NF et al. AASM/SRS consensus, Sleep 2015;38:843–4. PMID 26039963: 7 or more hours<br>Yin J et al. J Am Heart Assoc 2017;6:e005947. PMID 28889101: lowest risk ~7 h; RR 1.13 per hour above 7<br>Lloyd-Jones DM et al. AHA Life's Essential 8, Circulation 2022;146:e18–e43. PMID 35766027: 7 to under 9 h scores 100<br>Cappuccio FP et al. Sleep 2010;33:585–92. PMID 20469800 | the 7 h floor is firm; over 9 h gets a neutral line, never a target to cut |
| Steps | ≥ 8,000 | at least | Paluch AE et al. Lancet Public Health 2022;7:e219–28. PMID 35247352: plateau 8,000–10,000 under 60, 6,000–8,000 at 60+<br>Stens NA et al. J Am Coll Cardiol 2023;82:1483–94. PMID 37676198: optimum 8,763 for mortality<br>Saint-Maurice PF et al. JAMA 2020;323:1151–60. PMID 32207799: 8,000 vs 4,000: HR 0.49<br>Banach M et al. Eur J Prev Cardiol 2023;30:1975–85. PMID 37555441: benefit continues to 20,000 | no cap: more is fine. Wrist counts may differ from the hip-worn cohorts |
| HRV (SDNN, RMSSD) | none | your own trend | Nunan D et al. PACE 2010;33:1407–17. PMID 20663071: a review of normal short-term values in healthy adults, which varied widely between studies<br>Shaffer F, Ginsberg JP. Front Public Health 2017;5:258. PMID 29034226<br>Sammito S, Böckelmann I. Heart Rhythm 2016;13:1309–16. PMID 26883166: norms split by sex and decade<br>Natarajan A et al. Lancet Digit Health 2020;2:e650–7. PMID 33328029: 8.2M Fitbit users: depends on age, sex, time of day | no population ideal is valid (age-, sex-, device- and window-dependent); compared only with your own 30-day trend, same device |

A resting heart rate averaging 30 bpm or less says "Consider checking with your doctor."; it does
not stop a plan. Sleep averaging 9 h or more is shown as a neutral line, never a number to cut. HRV
has no population ideal: Vitruvian compares your latest reading only with your own 30-day average
from the same source and device.

### Labs

Vitruvian keeps 17 labs, chosen by one rule: commonly tested, and useful to a plan, either because
the plan can move it (**outcome**), it changes what the plan may do (**gate**), or it is one-time
**context** the plan adapts to. Each has at least two independent peer-reviewed sources, at least
one from 2016 or later (verified 2026-11-02 against NCBI E-utilities or the publisher's full text).
Make a plan gives your agent each lab's role and note; Definitions shows the same sources. Only these
labs are kept: anything else in a document is left out, and a plain "Glucose" (not marked fasting)
is never stored as fasting glucose.

| Lab | Role | Sources | Note for the plan |
|---|---|---|---|
| Total cholesterol | outcome | Dattilo AM et al. Am J Clin Nutr 1992;56:320–8. PMID 1386186: weight loss lowers TC (70 studies)<br>Kelley GA et al. BMC Med 2011;9:74. PMID 21676220: aerobic exercise + prudent diet −15.5 mg/dL<br>Koch CA et al. Eur Heart J 2023;44:2609–22. PMID 37226630: vegetarian or vegan diets lowered TC by 0.34 mmol/L (30 RCTs) | weaker risk signal than LDL-C, non-HDL-C, ApoB |
| LDL-C | outcome | Koch CA et al. Eur Heart J 2023;44:2609–22. PMID 37226630: plant-based diets −0.30 mmol/L (30 RCTs)<br>Kelley GA et al. BMC Med 2011;9:74. PMID 21676220: −9.2 mg/dL | the main treatment target |
| HDL-C | outcome | Kodama S et al. Arch Intern Med 2007;167:999–1008. PMID 17533202: aerobic training +2.53 mg/dL; threshold ~120 min/week<br>Dattilo AM et al. Am J Clin Nutr 1992;56:320–8. PMID 1386186: rises after weight stabilizes, dips during active loss<br>Smart NA et al. Sports Med 2025;55:67–78. DOI 10.1007/s40279-024-02115-z. PMID 39331324: 148 RCTs (n=8,673): exercise training +2.11 mg/dL; combined aerobic + resistance best; modest and inconsistent across studies | a dip during active fat loss is expected |
| Non-HDL-C | outcome | Kelley GA et al. Cholesterol 2012:840935. PMID 23198142: diet + exercise −11.1 mg/dL<br>Grundy SM et al. 2018 AHA/ACC cholesterol guideline, Circulation 2019;139:e1082–e1143. PMID 30586774: 190–219 mg/dL a risk enhancer | lifestyle evidence modest (one small meta-analysis) |
| Triglycerides | outcome | Kelley GA et al. BMC Med 2011;9:74. PMID 21676220: −10.6 mg/dL (~18%), the most responsive lipid<br>Dattilo AM et al. Am J Clin Nutr 1992;56:320–8. PMID 1386186: the 70-study weight-loss meta-analysis (no triglyceride figure given)<br>Grundy SM et al. 2018 AHA/ACC cholesterol guideline, Circulation 2019;139:e1082–e1143. PMID 30586774: persistent ≥ 175 mg/dL a risk enhancer | — |
| ApoB | outcome | Koch CA et al. Eur Heart J 2023;44:2609–22. PMID 37226630: plant-based diets −12.9 mg/dL<br>Grundy SM et al. 2018 AHA/ACC cholesterol guideline, Circulation 2019;139:e1082–e1143. PMID 30586774: ≥ 130 mg/dL a risk enhancer | tested selectively, not routinely |
| Lp(a) (mg/dL and nmol/L, never converted) | context, once | Kronenberg F et al. EAS consensus, Eur Heart J 2022;43:3925–46. PMID 36036785: measure once; lifestyle minimal; > 50 mg/dL (125 nmol/L) rules risk in<br>Grundy SM et al. 2018 AHA/ACC cholesterol guideline, Circulation 2019;139:e1082–e1143. PMID 30586774: ≥ 50 mg/dL or ≥ 125 nmol/L a risk enhancer | at or above 50 mg/dL (125 nmol/L): push harder on LDL-C and ApoB; not a progress metric |
| hs-CRP (mg/L) | outcome | Selvin E et al. Arch Intern Med 2007;167:31–9. PMID 17210875: −0.13 mg/L per kg lost<br>Fedewa MV et al. Br J Sports Med 2017;51:670–6. PMID 27445361: exercise lowers CRP (83 trials), even without weight loss | read repeats, not single values (illness, hard sessions raise it) |
| Fasting glucose | outcome | Jelleyman C et al. Obes Rev 2015;16:942–61. PMID 26481101: HIIT −0.92 mmol/L in at-risk people<br>Knowler WC et al. DPP, N Engl J Med 2002;346:393–403. PMID 11832527: lifestyle cut diabetes incidence 58%<br>Zhao T et al. Br J Sports Med 2024;58:1452–60. DOI 10.1136/bjsports-2024-108127. PMID 39242178: 410 RCTs: in prediabetes, exercise −0.26 mmol/L, about the same as metformin (−0.33) | small effect when already inside the lab's range |
| HbA1c | outcome | Umpierre D et al. JAMA 2011;305:1790–9. PMID 21540423: structured exercise −0.67% (−0.89% at > 150 min/week)<br>Boulé NG et al. JAMA 2001;286:1218–27. PMID 11559268: −0.66%<br>Liang Z et al. Sports Med 2024;54:2557–70. DOI 10.1007/s40279-024-02057-6. PMID 38916824: T2D, 85 RCTs: HIIT −0.78%, combined −0.54%, aerobic −0.42%<br>Zhao T et al. Br J Sports Med 2024;58:1452–60. DOI 10.1136/bjsports-2024-108127. PMID 39242178: prediabetes: exercise −0.16% | The effect is smaller when HbA1c is already within the lab's range. |
| ALT | outcome | Koutoukidis DA et al. JAMA Intern Med 2019;179:1262–71. PMID 31260026: weight loss −9.8 U/L (22 RCTs)<br>Rinella ME et al. AASLD guidance, Hepatology 2023;77:1797–1835. PMID 36727674: ALT upper limit 29–33 U/L in men; 3–5% weight loss improves steatosis | tracks weight and diet, not training volume (exercise alone lowers liver fat but not ALT: Keating 2012, PMID 22414768); alcohol and hard training raise it |
| Total testosterone | outcome | Corona G et al. Eur J Endocrinol 2013;168:829–43. PMID 23482592: weight loss raises TT; more loss, more rise<br>Camacho EM et al. EMAS, Eur J Endocrinol 2013;168:445–55. PMID 23425925: rises with weight lost, falls with weight gained<br>Ken-Dror G et al. Andrology 2024;12:297–315. DOI 10.1111/andr.13484. PMID 37345263: 44 studies (n=1,774): +2.5 nmol/L after diet weight loss, +7.2 after bariatric surgery; larger with higher BMI or lower baseline | held only when a document has it (ESE 2020 advises against routine testing); morning, fasted; never "treat" one value. Weight loss raises it in men with excess fat; exercise alone does not (Potter NJ et al. J Strength Cond Res 2021;35:3521–8, PMID 35134000) — never promise training will raise it |
| TSH | gate | Pasquali R et al. ESE obesity work-up, Eur J Endocrinol 2020;182:G1–G32. PMID 31855556: test thyroid in all patients with obesity<br>Garber JR et al. AACE/ATA, Thyroid 2012;22:1200–35. PMID 22954017: TSH the best single screen | outside the lab's range: refer before blaming diet or training; not a target |
| Ferritin | gate | Burden RJ et al. Br J Sports Med 2015;49:1389–97. PMID 25361786: iron in iron-deficient non-anemic athletes raised ferritin and VO₂ max<br>Šmid AN et al. Sports Med 2024;54:1231–47. PMID 38407751: oral iron raises ferritin, mainly when ≤ 12 µg/L | never suggest iron unless ferritin is under the lab's range (overload); performance gain modest (Houston, BMJ Open 2018, PMID 29626044: fatigue yes, VO₂ max no) |
| Hemoglobin | gate | Otto JM et al. Extrem Physiol Med 2013;2:33. PMID 24280034: VO₂ max ~1% per 3 g/L Hb<br>Mairbäurl H. Front Physiol 2013;4:332. PMID 24273518: training dilutes Hb ("sports anemia")<br>Webb KL et al. PLoS One 2023;18:e0292835. DOI 10.1371/journal.pone.0292835. PMID 37824583: 384 studies: VO₂ max tracks hemoglobin concentration and mass (P<0.001); a screen, not a target | under the lab's range: pause intensity increases, check ferritin, see a clinician; small drops in trained people are often dilution. Weakest evidence of the set (narrative reviews) |
| eGFR | gate | KDIGO 2024 CKD guideline, Kidney Int 2024;105(4S):S117–S314. PMID 38490803: 0.8 g/kg/day in CKD G3–G5; avoid > 1.3 g/kg/day at risk<br>Devries MC et al. J Nutr 2018;148:1760–75. PMID 30383278: high protein does not change GFR in healthy kidneys (28 RCTs)<br>Kamper AL, Strandgaard S. Annu Rev Nutr 2017;37:347–69. PMID 28637384: screen before long-term high protein | creatinine-based eGFR reads under the true value with muscle mass, high protein or creatine (KDIGO 2024 Table 8); prefer eGFR-cystatin C when present |
| Vitamin D (25-OH) | gate | Lappe J et al. J Bone Miner Res 2008;23:741–9. PMID 18433305: calcium + vitamin D cut stress fractures 20% (5,201 female Navy recruits)<br>Moraes BF et al. Am J Sports Med 2026;54:2854–63. PMID 42226402: lower 25(OH)D in stress fractures, especially males | bone-stress risk only as impact volume rises; never for muscle or strength (Bislev, JBMR 2021, PMID 34405916, 54 RCTs: no benefit) |

**Kidney result.** When the latest eGFR is under 60, the plan's protein becomes 0.8 g per kg of
the ideal weight (KDIGO 2024) and the plan says: "Your eGFR is under 60, so your protein range is moderate.
Creatinine-based eGFR can read under the true value in muscular people or with creatine; a cystatin
C test can check it. Consider checking with your doctor." An eGFR labeled cystatin C takes precedence over a creatinine one on the same
date, and Vitruvian's check refuses a higher protein number.

**Dropped (16):**

- **Glucose (non-fasting or random):** a single draw with unknown meal timing is too noisy for a
  plan to adapt to; fasting glucose and HbA1c cover it (its only sources are acute meal tests:
  Buffey, *Sports Med* 2022; Engeroff, *Sports Med* 2023).
- **Sodium, potassium, chloride, CO₂, calcium, BUN:** nothing in a training or nutrition plan acts
  on them.
- **Creatinine:** eGFR carries it; creatinine alone is skewed by muscle mass.
- **Free T4:** ordered only after a TSH outside the lab's range (ESE 2020 R.2.2).
- **Free testosterone, iron, B12, AST, WBC, platelets, hematocrit:** secondary to kept markers, or
  no plan use.

**Guideline update.** The 2018 AHA/ACC cholesterol guideline (Grundy) is replaced by the **2026
ACC/AHA Guideline on the Management of Dyslipidemia** (Blumenthal RS et al., *Circulation*
2026;153:e1154–e1276, PMID 41824552): LDL-C and non-HDL-C goals return, and Lp(a) is tested once
in every adult (≥ 125 nmol/L or ≥ 50 mg/dL). Only its abstract was read directly; details via Sabouret
P et al., *Life (Basel)* 2026;16:1470, PMID 42795336. Grundy 2018 remains a valid source for the
risk-enhancer thresholds. Not confirmed: whether hs-CRP is still named a risk enhancer in 2026.

### Change check

A reading check, never a health judgment. A value your agent read from a document or a typed
note waits in Records for one click on **✓** ("check it was read right") when, both converted to the same unit, the
new value divided by the last stored one is at or above the metric's fold limit, or at or below
its inverse ("LDL-C 112 → 250 mg/dL since Oct 17"). A different unit alone holds nothing (2.9
mmol/L of LDL-C is about 112 mg/dL): each limit sits below the unit's conversion factor, so a
value read under the wrong unit still trips it. The first value of a metric, imports and the check-in are
never checked; a value written as censored (">90", "<5", below a detection limit) is never
fold-compared; Lp(a) in mg/dL and in nmol/L are two metrics, never compared. A metric without a
fold limit is never held. Each limit sits above the 99.9% reference change value, so
ordinary day-to-day variation never trips it; the limits themselves are judgment calls, accepted
as written. Method: log-normal reference change value at Z = 3.29 (Fokkema 2006, PMID 16873298;
Røraas 2016, PMID 27001492; Fraser 2011, PMID 21958344), within-person variation from the EFLM
Biological Variation Database (read 2026-11-02).

A row waits in Records the same way when its own label names another value than the metric your agent sent it as:
another of Vitruvian's metrics by its names ("HDL CHOLESTEROL" sent as LDL-C, "Hip circumference" as the waist,
"Diastolic" as systolic), a test Vitruvian doesn't track (creatinine sent as eGFR), or a goal, a ratio or another
measure of the same thing ("Goal weight", "LDL/HDL ratio", "Testosterone, free"). Records says it in Vitruvian's own
names ("This row is LDL-C, but its label names HDL-C: check it was read right."). A label that names nothing
Vitruvian knows is not read this way.

| Metric | Hold if fold ≥ | RCV up/down (99.9%) | Sources (PMID) |
|---|---|---|---|
| Total cholesterol | 2.0 | +31/−24% | 29941472 (2018), 35977427 (2022) |
| LDL-C | 3.5 | +44/−31% | 29941472, 35977427 |
| HDL-C | 2.0 | +34/−25% | 29941472, 35977427 |
| Triglycerides | 3.0 | +152/−60% | 29941472, 35977427 |
| ApoB | 3.0 | +36/−26% | 32353129 (2020), 35977427 |
| Lp(a) | 1.6 (never across units) | +64/−39% | 32353129, 35977427 |
| Fasting glucose | 2.5 | +27/−21% | 29941472, 21631391 (2011) |
| HbA1c | 1.5 | +7.6/−7.1% | 25248570 (2014), 30461058 (2019), 21631391 |
| ALT | 5.0 | +90/−47% | 28428356 (2017), 37525518 (2023) |
| eGFR | 1.5 | +33/−25% (creatinine), +29/−23% (cystatin C) | 28720681 (2017), 36275823 (2022), 34554658 (2021); 31171528 (2019), 34506692 (2022), 22762315 (2012) |
| hs-CRP | 8 | +388/−80% | 31171528, 32355725 (2020), 27756543 (2016) |
| Total testosterone | 4.0 | +101/−50% | 36373220 (2023), 30922617 (2019) |
| Hemoglobin | 1.4 | +14/−12% | 29605821 (2018), 29303771 (2018) |
| Ferritin | 2.0 | +96/−49% | 37961767 (2023), 27756543 (2016) |
| Vitamin D (25-OH) | 2.0 | +43/−30% | 33525653 (2021), 37961767, 34542961 (2021) |
| Weight | 1.2 | +3.4/−3.3% | 15673099 (2004), 32353079 (2020), 24504358 (2014), 24341761 (2013) |
| Waist | 1.2 | +6.7/−6.3% | 18160939 (2008), 22626254 (2013), 25274418 (2014), 32020062 (2020) |

Non-HDL-C, TSH and every other metric have no fold limit and are never held. Hemoglobin, ferritin
and vitamin D sit close to a unit-conversion factor (1.61, 2.25, 2.50), so a value read under the
wrong unit trips their limit only just; hs-CRP can rise 10–100× within days, so a real change can
also be held.

## Settings

In the bar widget's settings:

- **Units:** auto (from your locale), US or metric.
- **Data folder:** leave empty for `~/.local/share/vitruvian/`. Set it only to look at sample
  data or to use a record you moved there yourself: changing it points Vitruvian at that folder and moves nothing.

In the window, **Ctrl +** (or **Ctrl =**) and **Ctrl −** zoom it in steps of 10% from 80% to 150%, and **Ctrl 0**
sets it back to 100%. The zoom is kept in Vitruvian's own settings (`preferences.json` in the data folder), so the
window opens at it next time; the bar, its dropdown, the hover card and the PDFs keep their size.

### Sample data

To try Vitruvian, or to show a bug in an issue, without your own record, make a folder of made-up values:

```bash
python3 -B ~/.config/omarchy/plugins/io.github.nathankramm.vitruvian/tools/sample_fixture.py ~/vitruvian-sample
```

Then set **Data folder** to `~/vitruvian-sample` in the bar widget's settings. The window says SAMPLE DATA, and the sample's
own `downloads` folder holds a made-up `export.zip` and two documents: drop one on the window, or choose it with
**Choose files…** in **Add a document**, to try an import too. Clear **Data folder** to go back to your own record, which the sample never touches, and delete the sample
folder when you're done. The command refuses a folder that holds anything but a sample.

## Your data

**Records** lists what was added under Lab reports, Imports, Typed notes and Other documents. Each
line is date · count · file name, with the newest three of each group first and **Show all ›** for
the rest. **Remove** on a document line
asks in place ("Remove 7 values? Yes · No", gone after five seconds or Esc) and takes back every
value it added (the record keeps them and the file's name, marked removed; it never keeps a label as written, only
"DEXA" or "cystatin C" when a label says so; once Restore is over, a day after the Remove, the stored copy goes and with
it the agent's note and labels, a zip's and several dropped files' too); for a day after, on any tab and after the window closes, the
line reads **Removed · Restore**, and Restore brings exactly those values back, with any rows that were waiting to be checked and an
import's days held for ✓. Imports are listed one line per
source ("Apple Health · last import Nov 11"), with each import under **Show all ›**, those that added
nothing too; **Remove** takes out what an import added, and what it had replaced counts again.

**Records › Copy for your agent** puts your record on the clipboard as Markdown (needs
`wl-copy`); **Save PDF** saves `~/Documents/Vitruvian/Vitruvian YYYY-MM-DD.pdf`, printed by
headless Chromium or Google Chrome on this computer, on A4 with metric units and US Letter otherwise (without
either, the page opens in your browser to print). Both hold the same content, never a plan: Your details, Labs, Daily, Fitness, and
Body as weight and body fat under Fat to lose · Muscle to build; then the full tape table, the last five
results of each lab with two or more, and Body history: each measure you took more than once, at your five
latest check-ins and your first. A section with nothing in it is left out, and no section repeats another's
numbers. The PDF is one page when the record fits; a longer one flows onto the next, a table breaking
between rows and repeating its heading with "(continued)", and a long cell wraps rather than being cut. Page 1
opens with the plan's header, "Your record" and the date, and no page is numbered.

**Records › Back up** saves your record as one zip, `~/Documents/Vitruvian backup YYYY-MM-DD.zip`, and
says where beside the button. It holds Vitruvian's own files only: your values, Your details, Your setup,
your plans, the documents you added, your import runs and a check-in reading that waits for **Start check-in**. It is a plain zip, not encrypted: anyone with the
file can read your record, so keep it where you keep other private files. **Restore from a backup** looks
in `~/Documents` and `~/Downloads`, says what each backup holds (when it was made, how many values from which
day to which, its plans and documents) and asks before it replaces your record. Your record before it is
saved first, as `Vitruvian backup before restore YYYY-MM-DD.zip` beside the backup. A zip that isn't a
Vitruvian backup, holds anything else, or comes from a newer Vitruvian is refused, and nothing changes. Values
waiting to be checked go into a backup with the request they answer, so a restore brings them back to check; a backup
that holds them without it leaves them out and says so: add that document again. A check-in reading that waits and
isn't in the backup you restore is named, and is in your record saved before the restore. If
the computer stops part way, Vitruvian finishes or undoes the restore the next time it runs: you never get
half of each. To move to a new computer, back up, copy the
zip to the new computer's `~/Documents`, install Vitruvian and restore it there.

**Records › Open data folder** shows the folder. **Records › Delete everything** (type
`delete`) removes everything Vitruvian kept, and the folder; your backups and saved PDFs stay.

## Credits and license

The tape sites are derived from the U.S. Army's 2012 Anthropometric Survey (ANSUR II), public data;
the check-in follows its Measurer's Handbook, and the body-fat estimate uses the Army one-site
equation (2023). No endorsement by the U.S. Army or the Department of Defense is implied. The PDFs
carry Adwaita Sans (SIL Open Font License 1.1) and the md-human mark from Material Design Icons
(Apache License 2.0). See `NOTICE`.

Vitruvian is MIT licensed: see `LICENSE`.
