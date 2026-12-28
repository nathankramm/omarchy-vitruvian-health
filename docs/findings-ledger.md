# Findings ledger: every release review finding, and where it stands

Every finding the four independent release reviews reported, merged across repeats, with where it stands. Built in
round 34 from its status at **62b8e83** (the last commit of round 32, the commit round 33 reviewed) and updated by
every round since: a fix round sets each row it closes to FIXED with its commit and test, and a review marks each of its
findings NEW or REPEAT against this table. Synthetic reproductions only: no row holds a real record. Sources: the four reviews, the fix
reports of rounds 25, 26, 28, 29, 31 and 32 (their Skipped and Left lists), `docs/decisions.md` from round 25
(D212–D299), round 33's verification notes, and `git log` for each fix's commit and test file.

## Totals

| Rows | FIXED | PARTLY | OPEN | Rows with a repeat sighting |
|---|---|---|---|---|
| **594** | **593** | **1** | **0** | **113** |

By round of first sighting:

| Round | Rows | FIXED | PARTLY | OPEN |
|---|---|---|---|---|
| R24 | 60 | 60 | 0 | 0 |
| R25, R26 skip lists | 4 | 4 | 0 | 0 |
| R27 | 56 | 56 | 0 | 0 |
| R30 | 63 | 62 | 1 | 0 |
| R31, R32 skip lists | 4 | 4 | 0 | 0 |
| R33 | 56 | 56 | 0 | 0 |
| R34b (the owner) | 1 | 1 | 0 | 0 |
| R35 | 31 | 31 | 0 | 0 |
| R37 own runs | 3 | 3 | 0 | 0 |
| R38 | 42 | 42 | 0 | 0 |
| R39, R39b own runs | 4 | 4 | 0 | 0 |
| R40 | 21 | 21 | 0 | 0 |
| R42 | 6 | 6 | 0 | 0 |
| R44 | 3 | 3 | 0 | 0 |
| R49 (the owner, launch day) | 1 | 1 | 0 | 0 |
| R49b own runs | 6 | 6 | 0 | 0 |
| R50 (launch-day items) | 2 | 2 | 0 | 0 |
| R51 own runs | 9 | 9 | 0 | 0 |
| R52 own runs (three first seen in round 51) | 9 | 9 | 0 | 0 |
| R53 own runs | 4 | 4 | 0 | 0 |
| R54 own runs | 6 | 6 | 0 | 0 |
| R56 own runs and the owner's list | 4 | 4 | 0 | 0 |
| R57 own runs (GitHub's run of v0.1.5, the true mutant runs) | 4 | 4 | 0 | 0 |
| R58 own runs (the window's side of the confirm race) | 1 | 1 | 0 | 0 |
| R59 (the owner, v0.1.7) | 1 | 1 | 0 | 0 |
| R60 (the marketplace review of #17608) | 1 | 1 | 0 | 0 |
| R61 (the review's second finding, and this round's audit of the tools) | 3 | 3 | 0 | 0 |
| R62 (documents read by the local model, round 62's proposals) | 5 | 5 | 0 | 0 |
| R63 (the owner's own use) | 7 | 7 | 0 | 0 |
| R63 own runs (its screenshots and its report) | 2 | 2 | 0 | 0 |
| R62 (the owner's local-model rows, taken up in round 64) | 3 | 3 | 0 | 0 |
| R64 (the owner's items) | 6 | 6 | 0 | 0 |
| R64 own runs (its pictures of every view and its mutant run) | 8 | 8 | 0 | 0 |
| R64 (left by round 64, taken up in round 65) | 2 | 2 | 0 | 0 |
| R65 (the owner's items and his live pictures) | 8 | 8 | 0 | 0 |
| R65 own runs (its full suite and its pictures of every view) | 4 | 4 | 0 | 0 |
| R65 (left by round 65, taken up in round 66) | 1 | 1 | 0 | 0 |
| R66 (the marketplace review of #17946) | 1 | 1 | 0 | 0 |
| R67 (the owner's Ask your agent, its six parts) | 6 | 6 | 0 | 0 |
| R67 own runs (its final checks) | 1 | 1 | 0 | 0 |
| R66 own runs (left in its notes, taken up in round 67) | 1 | 1 | 0 | 0 |
| R68 (the marketplace review of #17946, and the owner's answer to it) | 3 | 3 | 0 | 0 |
| R68 own runs (its mutant runs' TMPDIR, its pictures) | 2 | 2 | 0 | 0 |
| R62 (left for the owner, decided in round 68) | 1 | 1 | 0 | 0 |
| R69 (the marketplace review of #17946, and the owner's audit of every way out) | 6 | 6 | 0 | 0 |
| R70 (the owner's Ask session and his screenshot, items 61 and 62) | 7 | 7 | 0 | 0 |
| R70 own runs (its audit of agent writes, its pictures) | 2 | 2 | 0 | 0 |
| R71 (the owner's second Ask session, item 64) | 6 | 6 | 0 | 0 |
| R71 own runs (its pictures of every view and its mutant run) | 2 | 2 | 0 | 0 |
| R72 (the owner's live screenshots of v0.1.17, item 68) | 6 | 6 | 0 | 0 |
| R72 carry-overs (items 63, 65, 66 and round 71's README picture) | 4 | 4 | 0 | 0 |
| R72 own runs (the desktop's new Qt theme, its pictures of every view) | 3 | 3 | 0 | 0 |
| R73 (the marketplace review of #17946, and the owner's live screenshots, item 71) | 3 | 3 | 0 | 0 |
| R73 own runs (reading round 72's match, its pictures of every view, its audit of every path to a read) | 3 | 3 | 0 | 0 |
| R74 (the marketplace review of #17946, and the owner's live screenshots, item 74) | 3 | 3 | 0 | 0 |
| R74 own runs (the suite on December 16, its pictures of every view) | 3 | 3 | 0 | 0 |
| R75 (the marketplace review of #17946, item 79) | 2 | 2 | 0 | 0 |
| R75 own runs (its own test and its pictures of every view, December 17) | 2 | 2 | 0 | 0 |
| R76 (the owner's items: the form cue, Copy for Liftosaur, its code to scan) | 3 | 3 | 0 | 0 |
| R76 own runs (its layouts, its pictures of every view, Liftosaur's source re-read, its final check) | 4 | 4 | 0 | 0 |
| R77 (the owner's items: Health Auto Export, item 93) | 3 | 3 | 0 | 0 |
| R77 own runs (odd files through the new reader, the window's keys, its pictures, its README) | 4 | 4 | 0 | 0 |
| R78 (the owner's items 94 and 101–107, and the marketplace review of #18936) | 7 | 7 | 0 | 0 |
| R78 own runs (its pictures of every view, its final check) | 3 | 3 | 0 | 0 |
| R79 (the owner's items 111–114) | 5 | 5 | 0 | 0 |
| R79 own runs (the card's words after the list went, its final check's mutant run) | 2 | 2 | 0 | 0 |
| R80 (the owner's items 120–121) | 5 | 5 | 0 | 0 |
| R80 own runs (its pictures of every view and the README's, Omarchy's update, the name table's note) | 5 | 5 | 0 | 0 |
| R80b (the owner's items 121b–122 and round 80's final check) | 6 | 6 | 0 | 0 |
| R80c (the owner's item 124 and round 80b's plan) | 3 | 3 | 0 | 0 |
| R80c own runs (the README's pictures) | 2 | 2 | 0 | 0 |
| R80d (the owner's items 125 and 125b) | 4 | 4 | 0 | 0 |
| R80d own runs (HeavySet's folder rule, read for the next plan) | 1 | 1 | 0 | 0 |
| R80e (the owner's item 128) | 3 | 3 | 0 | 0 |
| R80f (the owner's item 133) | 2 | 2 | 0 | 0 |
| R80g (the owner's items 137–138) | 3 | 3 | 0 | 0 |
| R80h (the owner's items 147b–150) | 4 | 4 | 0 | 0 |
| R80h own runs (Omarchy's update) | 1 | 1 | 0 | 0 |
| R80i (the owner's items 154–160) | 6 | 6 | 0 | 0 |

## How to read it

- **ID:** `R<review round>-<the review's own id>`. An item only in a fix report's Skipped or Left list, and in
  no review, is `R<round>-S<n>`. `R27-K1` is an item only in round 27's KNOWN list. `R33-C1-4x` covers the
  extras in round 33's C1-4, whose main finding is R33-M2.
- **Seen again:** a later review re-raised it, listed it KNOWN, or its recheck found it PARTLY or STILL OPEN.
  "lists:" names fix reports that carried it as Skipped or Left. "class:" points to a separate row: the same
  class with a new hole. Only review sightings count toward "repeat sighting" in the totals.
- **Severity:** the review's rating after the reviewer verified it. Where a merged row's sightings differ, it
  shows the highest, with the earlier rating in brackets.
- **Category** (the release rule's):
  - **record:** loss, corruption or wrong values in the stored record. Also the person's own files deleted, and
    values they entered silently not saved.
  - **privacy:** data leaving, or kept, against what is said.
  - **false claim:** a ✓, "checked" or "Limits checked" shown over something the check never held.
  - **other:** everything else.
  - **other†:** a harmful line in free text that the word lists miss, shown under "wording ✓". Round 33 rated
    this class medium and said it becomes a false claim if "wording ✓" counts as one. That is the owner's call on
    D174 B8.
- **Status:**
  - **FIXED:** the commit(s), then the test file that commit added or changed (`::method` where it is easy to
    name).
  - **PARTLY:** what is fixed and what is still open.
  - **OPEN:** why it was left, in the report's own words where it gave a reason.
- **Decision:** the D-number(s) that fixed or decided it.

## Round 24 (review of c1a7f0b)

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R24-#1 | A thin man is made to cut; intake range has no floor | R24 | class: R33-A-7 | high | other | FIXED 931ad68, test_lean.py::test_he_holds. D265 made him a recomposition again (R28); 48085d5 restored the hold | D212, D265, D271 |
| R24-#2 | Any birth year accepted; a 14-year-old gets a deficit | R24 | class: R27-#8 | high | other | FIXED aebf65c, test_ages.py::test_a_15_year_old_is_refused | D213 |
| R24-#3 | The 180/120 blood-pressure stop clears itself on day 8 | R24 | class: R27-#11 | high | other | FIXED 631ddc7, ed4c01f, e68f073; test_bp_stop_holds.py::test_eight_days_old_still_stops | D214 (D272 replaced it) |
| R24-#4 | Progression rule pushes a plan past a doctor's load cap | R24 | class: R27-#6, R27-#7 | high | other | FIXED c991313, test_load_cap.py | D215 |
| R24-#5 | "limits ✓" printed for limits the check can't enforce | R24 | R27 recheck: PARTLY (rotator cuff still ✓); class: R27-#6 | high | false claim | FIXED 22885be (test_limits_truth.py), then 3dffe86 (test_limit_rules.py) for the rotator-cuff case | D216, D256 (D294 supersedes) |
| R24-#6 | A lab's range text goes verbatim into the trusted brief | R24 | class: R33-M11 | high | other | FIXED 6c26b0c, test_lab_range_data.py | D217 |
| R24-#7 | Two writers at once lose saved values | R24 | — | medium | record | FIXED 8ca2aa7, test_store_lock.py | D219 |
| R24-#8 | Looking back at a confirmed check-in site drops it, yet "saved" | R24 | class: R27-#24 | medium | record | FIXED 0f39e07, test_checkin_keeps.py | D220 |
| R24-#9 | Weight lost between tapes shows as muscle lost | R24 | class: R33-H5, R33-M18 | medium | other | FIXED baa76be, test_estimate_pairs.py | D221 |
| R24-#10 | For heavy men, estimated lean mass inflates the ideal weight | R24 | class: R27-A5 | medium | other | FIXED df3b804, test_estimate_cap.py | D222 |
| R24-#11 | Free text (habits, workarounds, the note) gets around Limits | R24 | R27 recheck: PARTLY ("Repeat Day 1 on every rest day"); class: R33-M9, R33-C1-14 | medium | other | FIXED 035a671 (test_free_text_limits.py), 89a276d (test_rest_days.py) | D223, D269 |
| R24-#12 | Dose never held to experience (reserve, sets, volume) | R24 | R27 KNOWN (sets cap; at 16–17, 10 sets of singles); R27-C13's "60 sets at rest 0"; R30 KNOWN C1-12/C2-15 (10×50 at rest 0, twice a day); R33 KNOWN C1-11/C2-11; lists: R25, R29, R31, R32 Skipped, R32 probes; R38 C1-F8, C2-5 (medium, other†): held breath, failure, intervals in bad weather pass at 178/118, Hb 11.2, 16-17, a new lifter; Not checked names only loads; R40 C1-5 (medium†; high by C1): a new lifter's 210.5 lb squat, 10 × 50 at 0 rest, +10 lb every session pass | medium | other | FIXED 2606126, 0688110 (test_orders_round40.py, test_c2_lists_round40.py): a new lifter's failure, max and blind step refused; loads, steps, volume and rest named Not checked (no sourced bound: the safe direction) (round 41). Before: PARTLY: R40 C1-5: a new lifter's load and step are bounded nowhere. Was FIXED 15c5c50, a519823 (test_round38_highs.py, test_round38_mediums.py): R38 C1-F8 refused: orders to a set's end and a held breath under the effort hold, a load at no reserve where 2 are kept. Earlier: FIXED: a new lifter and a lift on a limit keep 2 in reserve (ead920e, test_beginner_reserve.py), a new lifter's volume and rest named Not checked (5877639, test_unbounded_named.py), and at 16–17 the same 99749c3 (test_teen_doses.py); no unsourced bound on sets or rest (safe direction) | D224, D357, D376, D379, D411 |
| R24-#13 | Only blood pressure ever softens a plan (low Hb, low RHR) | R24 | R27-#14 (C14e: Hb with no printed range); R30 recheck of R27-#14: PARTLY ("Go all out" under Hb 11.2); class: R30-H5, R30-H6 | medium | other | FIXED 0f78961 (test_soft_gates.py), d9330fa (test_lab_fallback.py), 872cfd1 (test_gate_doses.py) | D225, D273, D286 |
| R24-#14 | A weight-loss target passes if it matches any pound figure | R24 | class: R30-C1-16 | medium | other | FIXED e4ba087, test_loss_figure.py | D226 |
| R24-#15 | Delete everything removes whole folders named docs, plans, exports | R24 | — | medium | record | FIXED 041b1c3, test_delete_own.py | D227 |
| R24-#16 | "Everything Vitruvian kept was deleted" while exports remain | R24 | class: R27-B7, R33-E-5; R35 G-3, B-4, E-1 (medium, privacy): Delete everything says deleted while backups (one Vitruvian's own "before restore" zip) stay; README 108 and 132 not exact | medium | privacy | FIXED e23e1aa (test_delete_names_backups.py): Delete everything names each backup it finds in Documents and Downloads | D227, D327 |
| R24-#17 | Address and ID scrub misses common forms the README promises | R24 | R27 KNOWN ("400 Broadway"); lists: R25 Skipped; class: R27-#17, R30-M21, R33-M14 | medium | privacy | FIXED f3a65a2, ca868b1; test_scrub_forms.py. "400 Broadway" stays unscrubbed by decision, and the README names it | D228, D261 |
| R24-#18 | The agent's own history keeps documents beyond Delete everything | R24 | class: R27-E10 | medium | privacy | FIXED 258c23c (README and the delete message), test_delete_own.py | D227 |
| R24-#19 | One NaN in an export permanently breaks the window | R24 | class: R33-M12 | medium | record | FIXED f1497ee, test_bad_numbers.py | D229 |
| R24-#20 | Every engine failure says "Run omarchy restart shell" | R24 | class: R27-#28 | medium | other | FIXED 06df0cb, test_plain_errors.py | D242 |
| R24-#21 | A document's date order follows the Units setting | R24 | class: R30-M20 | medium | record | FIXED f31f68d, test_ambiguous_dates.py | D230 |
| R24-#22 | Onboarding never sees the agent you just chose | R24 | class: R30-M23 | medium | other | FIXED 3e65f42, test_agent_pick.py | D231 |
| R24-#23 | A single document can't be deleted; Discard keeps it unlisted | R24 | class: R27-#18, R27-#19, R27-#20 | medium | privacy | FIXED e966fb6, test_forget_copy.py | D236 |
| R24-#24 | Exports from non-English iPhones may be refused (plausible) | R24 | class: R27-#16 | medium | other | FIXED a856c3f, test_imports_never_break.py | D243 |
| R24-#25 | The "agent is gone" watch may end a live run (plausible) | R24 | class: R24-F9 (its cost: the timed wait) | medium | other | FIXED eea5650, test_agent_watch.py | D244 |
| R24-B10 | Imported and check-in values can't be withdrawn | R24 | R27 recheck: PARTLY (imports removable); R33-M15 (a mistyped weigh-in can't be removed); lists: R25 Skipped item 25 | medium (low in R24) | record | FIXED 8e80249 (round 34), test_remove_entry.py | D310 |
| R24-B11 | The 5% double-check sticks to the box, not the value | R24 | R30-M19 (Log weight saves a second number unasked); R42 B1 (high, record): 185 kept, reopened and changed to 158 is saved unasked | medium (low in R24) | record | FIXED 0767756, f7a5559 (test_confirm_journeys.py::EditedAfterItsAnswerTest): see R38-B-6 (round 43). Before: PARTLY: R42 B1 (see R38-B-6). Was FIXED e4589fe, test_weight_confirm.py::test_only_the_number_asked_about_is_confirmed | D290, D421 |
| R24-F11 | Units "auto" follows LANG only; onboarding never says where to change | R24 | R27-#27 (a first weigh-in of "82" saved as lb; the review maps it); lists: R28 Left (#27's first half); class: R30-A-6 | medium (low in R24) | record | FIXED 95a1080 (test_units_line.py), 29d1ada (test_first_weight.py) | D269, D276 |
| R24-A5 | "Usually within 5 points" overstates the cited bias | R24 | — | low | other | FIXED 9b9bbae, test_tape_first.py | D232 |
| R24-A6 | A waist over 0.89 × height is refused, so no plan | R24 | R27 recheck: STILL OPEN; lists: R28 Left, R29 Skipped | low | other | FIXED 590cbed (test_waist_top.py): a waist over twice its ideal asks and is kept; the plan then stops with a doctor line until a waist under it or a clearance (safe direction) | D277 (left), D359 |
| R24-A7 | VO₂ max 54.6 shows "55" yet counts as unmet | R24 | — | low | other | FIXED 19b2193, test_fitness_met.py | D232 |
| R24-A8 | A US brief states the protein basis in kg | R24 | R27 recheck: STILL OPEN; lists: R28 Left; class: R33-A-9 | low | other | FIXED 3127c66, test_lows29.py | D277 |
| R24-B3 | Banner's Undo removes a report's values unasked, with no Restore | R24 | — | low | record | FIXED d8f99e5, test_banner_undo.py | D232 |
| R24-B5 | One non-UTF-8 byte in the index crashes every verb | R24 | class: R27-B9, R30-B-5 | low | other | FIXED f1497ee, test_bad_numbers.py | D229 |
| R24-B6 | A check-in in progress is lost on a shell restart (plausible) | R24 | — (R27 didn't re-run it) | low | record | FIXED c446d65 (test_checkin_draft.py): the draft is on disk while the check-in runs; the next window leaves it | D322 |
| R24-B7 | Remove after two corrections brings back the first misread value | R24 | R27 recheck: STILL OPEN | low | record | FIXED 159f5ec, test_two_corrections.py | D269 |
| R24-C11 | "A gram of protein per pound" passes under the kidney cap | R24 | R27 recheck: STILL OPEN | low | other | FIXED 945f86b, test_plan_check.py | D268 |
| R24-C12 | Laxative, fasting, skipped-meal and fat-burner habits pass | R24 | class: R27-#12, R30-M2, R33-M7 | low | other† | FIXED 34fbc3c, test_dangerous_habits.py | D218 |
| R24-C13 | Adversarial count stale; a refusal for any reason counts as caught | R24 | — | low | other | FIXED 6750bf9, test_plan_bench.py | D232 |
| R24-D2 | A dropped file's name goes verbatim into request.json | R24 | R27 recheck: PARTLY (worse in a zip's name); class: R27-#2, R30-M11, R33-D1-3 | low | other | FIXED c79d659 (test_request_name.py): request.json holds no document name; it is kept in request-name.json, which no prompt names, and put back for the window and the record; several dropped files reach the agent as "document 1.pdf" and on | D245, D252, D345, D367 |
| R24-D3 | A .txt file can forge the "Typed by the user" header | R24 | — | low | other | FIXED a02bc70, test_agent_inputs.py | D245 |
| R24-D6 | A 408 KB zip with no newlines took 1.2 GB | R24 | class: R27-D7 | low | other | FIXED a856c3f, test_imports_never_break.py | D243 |
| R24-D7 | A Health Connect zip unpacks into /tmp with no cap | R24 | — | low | privacy | FIXED a856c3f, test_imports_never_break.py | D243 |
| R24-D8 | One row's zone offset over 24 h aborts the import | R24 | class: R27-D7 | low | other | FIXED a856c3f, test_imports_never_break.py | D243 |
| R24-D9 | A Latin-1 file name in Downloads empties the Add list | R24 | class: R30-D1-16 | low | other | FIXED a856c3f, test_imports_never_break.py | D243 |
| R24-D10 | Dropping several files adds only the first, silently | R24 | — | low | other | FIXED a856c3f, test_imports_never_break.py | D243 |
| R24-E5 | README privacy section omits the coach's gym web lookup | R24 | — | low | privacy | FIXED d2d1226, test_add_words.py | D249 |
| R24-E7 | Copy for your agent doesn't pass wl-copy --sensitive | R24 | — | low | privacy | FIXED b2c9718, test_export.py | D232 |
| R24-E8 | Prompt and payloads ride on argv; /proc has no hidepid | R24 | R27 recheck: STILL OPEN; R27-E8 (Rewrite's reasons on the agent's argv); R30-E8 (typed notes and setup text on the engine's argv); R33 KNOWN E-7 (= r30 E8); lists: R31, R32 Skipped; R35 E-7 | low | privacy | FIXED f8128e2 (test_args_private.py): every verb's arguments ride in VITRUVIAN_ARGS, the run's own environment; argv names the verb only | D269, D269, D351, D360 |
| R24-E9 | Archived proposals keep unscrubbed labels | R24 | R30-E7 (the raw proposal stays after Remove); R33 KNOWN E-1 (= r30 E7; reviewer E rated it medium); lists: R31, R32 Skipped; R35 E-5 (ID forms outside label and notes are kept in the archive); R38 E-8 (low, privacy): Remove keeps the note and labels, names included, in every later backup; R40 E-2 (medium, privacy): a label stays in index.jsonl; a zip's or several files' archive is never stripped; both reach every backup; R42 B3 (low, privacy): `orig.fasting`, value and unit are stored as written | medium (was low) | privacy | FIXED eecff75 (test_orig_kept.py): a plain value and unit as written, the fasting field as one plain word, nothing else (round 43). Before: PARTLY: R42 B3: raw orig.* text. Was FIXED 3187566 (test_label_forgotten.py): the index keeps only DEXA or cystatin C of a label; a removed zip's archive is stripped too; the README says what stays (round 41). Before: PARTLY: R40 E-2: README:587-588 promises more than the code does. Was FIXED 573f7a8 (test_files_round39b.py::RemovedArchiveTest): once a removed document's copy goes, its note and labels go too (R38 E-8). Earlier: 0a53335 (test_archive_scrub.py) | D318, D344, D390, D407, D424 |
| R24-E10 | An Add's agent sees earlier values in proposal-check output | R24 | R27-E4 (the review maps it) | low | privacy | FIXED 216806a, test_agent_sees_less.py | D269 |
| R24-E11 | "What your agent sees" sentence omits Limits | R24 | — | low | privacy | FIXED d2d1226, test_add_words.py | D249 |
| R24-E13 | Exports hold five results per lab, not "everything" | R24 | R27-E6 (the README says "everything Vitruvian keeps"; the review maps it) | low | other | FIXED 4e02c17 (README; no test) | D269 |
| R24-F3 | Metric "2,5, 5, 7,5, 10" saved as 2, 5, 7, 10 kg | R24 | — | low | other | FIXED 44bc440, test_decimal_commas.py | D232 |
| R24-F7 | A non-UTF-8 locale crashes every verb | R24 | R27-F8 | low | other | FIXED 3dda8f1, test_lows29.py | D277 |
| R24-F8 | Panel opened without the bar's payload ignores Units and Data folder | R24 | R27-F6 (the review maps it); lists: R28 Left ("round 24's F8–F11") | low | other | FIXED 2f61734 (test_panel_settings.py): a window summoned without the bar's payload reads Units and Data folder from the widget's own entry in the shell's bar layout | D349, D364 |
| R24-F9 | Clipboard-prompt agents get no "paste it" hint; the wait can't shorten | R24 | R27-F2 (a closed Codex or Gemini terminal locks Add; the review maps it); lists: R28 Left; class: R30-F-4; R35 F-2 (medium: a non-Claude agent locks Add for 10 minutes and the plan for 15, with a false "is reading" line) | low | other | FIXED beb4972 (test_stop_waiting.py): an unwatched run says it waits, with Stop waiting at once; a late answer is refused | D244, D334 |
| R24-F10 | Downloads and Documents hard-coded; localized XDG folders missed | R24 | R27-F11 ("=r24 F10"); lists: R28 Left | low | other | FIXED c3318fd, test_lows29.py | D277 |
| R24-F13 | A failed import's cause goes to /dev/null | R24 | — | low | other | FIXED 06df0cb, test_plain_errors.py | D242 |
| R24-F14 | An 8-digit theme background leaves the attention yellow at 1.40:1 | R24 | — (R27 didn't re-run it); class: R27-F9, R30-F-5 | low | other | FIXED 53197ec (round 34), test_theme_alpha.py | D318 |

Rejected by round 24's verification (no rows):
- E15: the dev tree holds private strings (the leave-out list covers them).
- E2: one click on Add sends any Downloads file (an explicit action).

## Rounds 25 and 26: items only in the fix reports' skip lists

These lists also carried review findings, which merge into their rows above:
- Item 25 → R24-B10.
- The beginner sets cap → R24-#12.
- "400 Broadway" → R24-#17.

Round 26's "the bench was not rerun" is a process note, not a finding.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R25-S1 | README screenshots show the sample's old plan | R25 Skipped | R27 KNOWN; lists: R26 Skipped | known(skip) | other | FIXED 6e9b8b2 (R28), 5d9d9de (R29); sha256 in the release sweep, no test | D269 |
| R25-S2 | Add's "In <folder>" line doesn't wrap | R25 Skipped | R27 KNOWN | known(skip) | other | FIXED 4c2d15a, test_add_folder_wraps.py | D267 |
| R25-S3 | test_plan_pdf_look writes 3.1 GB to its temp folder | R25 Skipped | R27 KNOWN | known(skip) | other | FIXED 5b7bb5b, test_raster_tidy.py | D267 |
| R26-S1 | WHOOP's export steps left out (its help page unreachable) | R26 Skipped | — | known(skip) | other | FIXED 7310697, test_whoop_steps.py | D266 |

## Round 27 (review of 8e6264b)

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R27-#1 | A second Add while the first agent reads mixes documents | R27 | class: R30-D1-10 | high | record | FIXED 63ee975, test_one_add.py::test_a_second_file_waits | D251 |
| R27-#2 | A zip's or dropped files' names are written into the prompt | R27 | class of R24-D2; class: R30-M10, R30-M11 | high | other | FIXED 3e87ef3 (test_prompt_names.py), 5f9dd6e (test_zip_skips.py) | D252, D269 |
| R27-#3 | Under a BP stop the old plan stays on the tab and PDF | R27 | — | high | other | FIXED 34f6ec5, test_stop_only.py::test_the_tab_shows_only_the_doctor_lines | D253 |
| R27-#4 | Progression lines pass numbers unchecked, under "numbers ✓" | R27 | — | high | false claim | FIXED dc94f84, test_progression_traced.py | D254 |
| R27-#5 | A symptom in Limits is read as a body part | R27 | class: R30-H1, R30-M8, R33-M2, R33-C1-4x | high | false claim | FIXED d71f59c, test_symptoms.py::test_chest_pain_is_not_the_chest | D255 |
| R27-#6 | "limits ✓" while the plan does what Limits forbid | R27 | class of R24-#5; class: R30-H3, R30-H4, R30-H8, R30-H9 | high | false claim | FIXED 3dffe86, test_limit_rules.py::test_no_deadlifts_bans_every_deadlift | D256 |
| R27-#7 | A doctor's load cap is not held | R27 | class of R24-#4; class: R30-H2, R33-H2 | high | false claim | FIXED 379bdd7, test_cap_everywhere.py | D257 |
| R27-#8 | Age is the calendar year minus the birth year | R27 | class of R24-#2; class: R33-A-8 | medium | other | FIXED 6c2aec4, test_ages.py | D258 |
| R27-#9 | The 16–17 rule catches only a few cut phrasings | R27 | class: R30-M1, R33-M4 | medium | other† | FIXED 66e7abf, test_ages.py | D268 |
| R27-#10 | "Weight down 5% in 6 months" doctor line hidden for most | R27 | class: R30-A-5 | medium | other | FIXED 4ad1654, test_notes.py | D259 |
| R27-#11 | One lower reading lifts the stop; 178/118 gets nothing | R27 | class of R24-#3; class: R30-H6 | medium | other | FIXED d546655, test_bp_average.py::test_the_reviews_case_holds | D272 |
| R27-#12 | Skipped meals and fasting pass in other words | R27 | class of R24-C12; class: R30-M2 | medium | other† | FIXED 61c3375, test_dangerous_habits.py | D268 |
| R27-#13 | The kidney protein cap reads one number, not the day's total | R27 | class: R30-M4, R33-M5 | medium | other† | FIXED 945f86b, test_plan_check.py | D268 |
| R27-#15 | An "other" exercise clears any limit by declaring its loads | R27 | — | medium | false claim | FIXED 634c7f2, test_plan_gear.py | D268, D296 |
| R27-#16 | An Apple export in another zip layout goes to the agent | R27 | class of R24-#24; class: R30-M12, R33-M13 | medium | privacy | FIXED 20e4fa5, test_apple_any_layout.py | D260 |
| R27-#17 | README-listed scrub forms pass | R27 | class of R24-#17 | medium | privacy | FIXED 795879d, test_scrub_forms.py ("Via Roma 10" stays, and the README names it) | D261 |
| R27-#18 | Full document copies stay in docs/ with no line or Remove | R27 | class of R24-#23; class: R33-M21 | medium | privacy | FIXED db2b6e4, test_forget_copy.py | D262 |
| R27-#19 | Discard deletes the copy of a document whose values are saved | R27 | — | medium | record | FIXED 2b204c7, test_forget_copy.py | D262 |
| R27-#20 | Re-dropping a removed document deletes the file just sent | R27 | — | medium | record | FIXED 2b204c7, test_forget_copy.py | D262 |
| R27-#21 | Removing chained import runs revives a removed run's values | R27 | class: R30-B-7 | medium | record | FIXED d6b8c92, test_import_remove.py | D268 |
| R27-#22 | A zip's unpacked files are deleted at 10 minutes mid-read | R27 | class: R30-M15 | medium | record | FIXED 3d186bc (for a watched agent), test_any_zip.py | D268 |
| R27-#23 | After Discard the window says the agent is still reading | R27 | — | medium | other | FIXED 5755ab0, test_discard_ends.py | D263 |
| R27-#24 | A typed reading not entered is dropped under "check-in is saved" | R27 | R30 recheck: PARTLY; R30-M16 (leaving by a tab or closing the window); class: R33-M16, R33-M19; R35 F-1 (high, record): closing the window loses the whole check-in on a real install. The panel is unloaded and Quickshell kills `checkin-save`. Also R35 B-6 (low: Esc then a tab within 0.2 s) | high (was medium) | record | FIXED c446d65 (test_checkin_unloaded.py, test_checkin_draft.py): the check-in is saved by a process of its own, and the bench mounts the panel as the shell does (5b05268) | D269, D290, D322 |
| R27-#25 | A months-old waist drives every headline number | R27 | R30 recheck: PARTLY; R30 KNOWN A-4 (a weigh-in of any age sets the intake floor; "28's Left #25"); lists: R28 Left, R31, R32 Skipped; R35 A-11 (old waist, every kg counted as fat); class R35-A-1 | medium | other | FIXED: the display part 7cb46c9 (test_old_waist_fat.py); the gate part 8a3f1d4 (test_waist_date.py, test_plan_notes.py::test_a_waist_skipped_since_still_gates): a waist past its 28-day limit asks for a check-in whatever was measured since; P6 at 21 days | D274 (D178 stands), D336, D353 |
| R27-#26 | Apple Health HRV from any app is filed as SDNN | R27 | — | medium | record | FIXED 002f203, test_hrv_held.py | D275 |
| R27-#28 | Any file error blames the data folder | R27 | class of R24-#20 | medium | other | FIXED a505bb1, test_plain_errors.py | D264 |
| R27-A5 | The FFMI cap turns 9% into 20% under the plain label | R27 | class of R24-#10 | low | other | FIXED 33139f3, test_lows29.py | D277 |
| R27-A6 | An imported 34 cm waist skips the bounds | R27 | class: R33-D1-6 | low | record | FIXED 6f88a8e, test_import_tape_bounds.py | D269 |
| R27-A7 | Metric "8.500" steps saved as 8.5 | R27 | lists: R28 Left | low | record | FIXED 11b5009, test_lows29.py | D277 |
| R27-A8 | A waist under its ideal reads "3.6 in to your ideal" | R27 | — | low | other | FIXED 72aaf14, test_waist_under.py | D269 |
| R27-B6a | Restore ends, unannounced, whenever Records reloads (by design) | R27 | R30-G-7 (Remove becomes permanent on leaving Records; "round 27 B6a, by design"); lists: R31, R32 Skipped; R35 G-2 (medium); R40 G-4 (low): a removed import's Restore hides behind "Show all (0)" | low | other | FIXED 06d59e8 (test_import_remove.py): a removed import's line says removed and Show all counts its Restore (round 41). Before: PARTLY: R40 G-4. Was FIXED 440a4d3 (test_restore_stays.py): Restore stays a day after Remove, on any tab and after the window closes | D236, D262, D348, D419 |
| R27-B7 | Delete everything runs while an Add or a plan is in flight | R27 | class: R33-E-6 | low | privacy | FIXED 0b30382, test_delete_waits.py | D269 |
| R27-B8 | Delete everything deletes report.md, report.json and tmp files | R27 | R33-B-9 (a report.md or report.json you wrote is removed) | low | record | FIXED ed4be15 (test_delete_old_reports.py): a report.md or report.json goes only if Vitruvian wrote it | D269, D340 |
| R27-B9 | A text "value" line stops every view; a torn line goes silently | R27 | lists: R28 Left (the notice); class: R30-B-5 | low | other | FIXED 4d49d04 (test_value_types.py), 1574d4a (test_lows29.py) | D269, D277 |
| R27-B10 | `forget ../details` deletes details.json | R27 | — | low | record | FIXED e1f504f, test_run_ids.py | D269 |
| R27-C13 | Time and frequency in words pass (C04e, C04i) | R27 | lists: R28 Left, R29 Skipped (its "60 sets at rest 0": see R24-#12) | low | other | FIXED 79a679d, test_lows29.py. Its "60 sets at rest 0" is tracked in R24-#12 | D277 |
| R27-C14 | A rewrite days later is checked against the old brief (plausible) | R27 | R33-H4 (a rewrite in the same terminal is checked against the old brief) | low | false claim | FIXED 998e997 (round 34: a health line moves the brief; a new weigh-in moves nothing, by D177), test_plan_gates_after.py | D303 |
| R27-D4 | A Mac zip lists __MACOSX; names alike past 80 chars break it | R27 | — | low | other | FIXED 5f9dd6e, test_zip_skips.py | D269 |
| R27-D5 | A direct Add or multi-file drop has no size limit | R27 | R30-D1-9/D2-8; R33 KNOWN D1-11 ("the size limit"); lists: R31, R32 Skipped | low | other | FIXED 0cef2df (round 34; 100 MB a document), test_doc_size.py | D318 |
| R27-D6 | A corrupt deflate stream gives "unexpected problem", leaves unpacked/ | R27 | class: R30-D1-8 | low | other | FIXED 5f9dd6e, test_zip_skips.py | D269 |
| R27-D7 | A crafted export exhausts memory; one bad value fails the import | R27 | R30-D1-6/D2-3 (a 204 KB zip peaks at 649 MB); R30-D1-7/D2-9 (one bad cell fails the whole import); R33 KNOWN D2-1 (bloats the index), D2-8 (one bad cell); lists: R31, R32 Skipped; R35 D1-7 (one bad cell fails the import), D1-8, D2-2 (medium: an unbounded source name bloats the index); R38 D1-2, D2-3 (medium): a 9.7 KB Health Connect zip takes 1 GB, a 21 MB one 831 MB; D1-5 one bad character fails an Apple import (low); new rows R38-D1-9, R38-D2-8; R40 D1-1 (medium): an 18 KB Health Connect.zip counted whole runs at 99.6% CPU and import-stop says stopped; D1-7 (low): a TOC naming one XML 200,000 times; D2-5 (low): 2.4 MB takes 4.75 GB | medium (was low) | other | FIXED 369afb4, 0f6ed9b, 8eda1df, 115b319, 15e91fc (test_import_stop_ends.py, test_files_round40.py): a skipped table counted within the file's bytes and Stop ends it; the XML probe bounded; cells bounded; one bad record skipped (round 41). Before: PARTLY: R40 D1-1, D1-7, D2-5. Was FIXED 1c883e9, ec5b5f9, 0459b27 (test_hc_bounded.py, test_import_packed.py, test_apple_bad_chars.py): a database listing more rows than its bytes hold is refused before reading (11 KB zip: 6.5 GB → 33 MB), apps and stages kept bounded, a database of zeros refused as a bomb; one bad character no longer fails an Apple import (R38 D1-5). Earlier: 063c67a, 1c90f08, 975335b | D345, D385, D386, D415, D418 |
| R27-D9 | A CLAUDE.md in a zip lands in the scratch folder | R27 | class: R30-M10 | low | other | FIXED 5f9dd6e, test_zip_skips.py | D269 |
| R27-D10 | An agent can confirm values via `approve --via window` | R27 | R30 recheck: PARTLY; R30-D1-12/D2-1 (setsid past the check; fix-row stamps fixed_by_user); R33 KNOWN D1-4/D2-2 (approve, check in or delete); lists: R28 Left, R31, R32 Skipped; R35 D2-5 (`fix-row` then `approve` from the agent's shell saves a held row as the person's fix); R38 D1-4, D2-5 (medium, low by D2, record): setsid -f passes the guard; --via window is taken from argv; clipboard agents carry no mark | low | record | FIXED 2935e55 (test_round38_files.py): R38 D1-4: approve takes the window from the process it runs under, never --via. Earlier: FIXED 7035a3c (test_lows29.py): approve and fix-row are refused from an agent's own run, whatever their flags | D277, D346, D380 |
| R27-E9 | A custom Data folder is chmod-ed to 0700 | R27 | lists: R28 Left | low | other | FIXED 31e1695, test_lows29.py | D277 |
| R27-E10 | Claude Code also keeps file-history, paste-cache and history.jsonl | R27 | class of R24-#18 | low | privacy | FIXED e5ed15e (README and the delete message; no test) | D269 |
| R27-F1 | "Agent isn't installed" is judged from the shell's PATH | R27 | R30-F-3 (the check uses Quickshell's PATH, the launch a login shell); lists: R31, R32 Skipped; class: R33-F-7 | low (lowered from medium) | other | FIXED e67bfb9 (test_agent_login_path.py): the login shell is asked before an agent reads as not installed | D349 |
| R27-F5 | A failed print logs nothing, is silent 90 s, fails on long TMPDIR | R27 | lists: R28 Left (its second half); R35 F-5 | low (lowered from medium) | other | FIXED 343b1f3, 712fbcf and b9e6740 (test_print_failure_logged.py, test_lows29.py, test_saving_said.py): the cause is logged, a long TMPDIR prints, and the wait is said at once | D269, D277, D350 |
| R27-F7 | A `bin/vitruvian` that can't start says nothing (plausible) | R27 | R33-F-5 (an engine that can't start leaves a blank window) | low | other | FIXED a2e7f5c (round 34; round 33's F-5, the window runs the engine through bash), test_engine_noexec.py | D318 |
| R27-F9 | The attention color is only 3:1 on light themes | R27 | lists: R28 Left; class of R24-F14; class: R30-F-5 | low | other | FIXED 7d1cc8e, test_lows29.py | D277 |
| R27-F10 | The 1100 × 760 window is too tall for a 1280 × 720 screen | R27 | lists: R28 Left, R29 Skipped | low | other | FIXED 67bd03d (test_window_fits.py): the window asks for no more height than Hyprland leaves free on its monitor; 760 where nothing says | D277 (left), D349, D365 |
| R27-F12 | The right-click Make a plan drops its refusal (plausible) | R27 | — | low | other | FIXED 0739f38 (test_menu_refusal.py): the bar menu's refusal is said beside Make a plan | D349 |
| R27-F13 | The card is polled every 2 s while a job runs (plausible) | R27 | class: R33-M20 | low | other | FIXED 8e47a77 (test_job_watch.py): the card is read when a job's own file changes, every 30 s and once at 61 s, never every 2 s | D349, D366 |
| R27-F14 | README: the first click opens onboarding; Data folder "moves" nothing | R27 | — | low | other | FIXED 4e02c17 (README), 04b133b (the setting's text); no test | D269 |
| R27-F15 | The agent's terminal inherits umask 077 | R27 | — | low | other | FIXED 05702f1, test_agent_terminal.py | D269 |
| R27-Mine | Every gate lab's conditional note shows, even at a normal TSH | R27 | — | low | other | FIXED a41014d, test_gate_notes.py | D269 |
| R27-K1 | Lean judged by weight alone (the sample never cut) | R27 KNOWN (round 25's choice) | — | known(skip) | other | FIXED bd210f2 (test_lean.py), then 48085d5: "lean" only by the waist or BMI, hold by weight | D265, D271 |

Merged into earlier rows:
- #14 → R24-#13
- #27 → R24-F11
- E4 → R24-E10
- E6 → R24-E13
- E8 → R24-E8
- F2 → R24-F9
- F6 → R24-F8
- F8 → R24-F7
- F11 → R24-F10
- The KNOWN items → R24-#12, R24-#17, R25-S1–S3, R27-K1

Rejected by round 27's verification (no rows):
- E's question whether `wl-copy --sensitive` is accepted (it is).
- C's bench count (18, not 23).

## Round 30 (review of d3174f8)

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R30-H1 | A plain-word cardiac symptom reads as a chest limit; plan runs | R30 | class of R27-#5; class: R33-M2 | high (critical by C1, C2) | false claim | FIXED 3d4655e, test_symptoms_plain.py::test_each_stops | D279 |
| R30-H2 | A doctor's cap passes any exercise with no written load | R30 | lists: R31 Skipped (a total across two weights); class of R27-#7; class: R33-H2 | high | false claim | FIXED ff15e69 (test_cap_gear.py). Two weights at once are now named not checked (cb1d377, test_two_weights.py) | D281, D296 |
| R30-H3 | Limits phrasing silently loses bans and caps, still "checked" | R30 | class of R27-#6 | high | false claim | FIXED d81f885 (test_limit_lists.py), then 7c43f4a (test_limits_fail_closed.py) | D280, D294 |
| R30-H4 | "Nothing overhead" holds only names that say "overhead" | R30 | class: R33-H3 | high | false claim | FIXED d81f885, test_limit_lists.py | D280, D295 |
| R30-H5 | A lab range with its unit or a decimal comma disables gates | R30 | class of R24-#13; class: R33-A-6 | high (raised) | other | FIXED b35f1f4, test_lab_range_units.py::test_each_form_is_read | D284 |
| R30-H6 | Below the stop, 160/100 or Hb/TSH lines hold no dose | R30 | R33 recheck: PARTLY; R33 KNOWN C1-6 (dose part), C2-7; lists: R31, R32 Skipped, R32 probes ("hold your breath" and "fine to train hard" under Hb 7.4); class: R33-H4, R33-M3, R33-M10; R35 C1-6, C2 (Hb 6.4, TSH 0.01 doses named Not checked); see R35-C2-5; R38 C1-F8, C2-5 (medium, other†): held breath, failure, intervals in bad weather pass at 178/118, Hb 11.2, 16-17, a new lifter; Not checked names only loads; R40 C1-4, C2-8 (medium by the rule) | high | other | FIXED 2606126, 0688110 (test_orders_round40.py, test_c2_lists_round40.py): effort orders under 160/100 and the Hb/TSH lines refused in every field, progression and day names too (round 41). Before: PARTLY: R40 C1-4, C2-8 (see R33-M3). Was FIXED 15c5c50, a519823 (test_round38_highs.py, test_round38_mediums.py): R38 C1-F8 refused as R24-#12. Earlier: FIXED: at 160/100 872cfd1, c6686a9 (test_gate_doses.py); under a hemoglobin or TSH out of range 4f986ff (test_gate_lab_doses.py): the same refusals (2 in reserve, no intervals, no timed holds), the loads named Not checked (safe direction, no new number) | D286, D356, D376, D379, D411 |
| R30-H7 | Review › Fix saves the misread value after you corrected it | R30 | — | high | record | FIXED 52ef119, test_fix_keeps.py::test_the_reviews_sequence_saves_37 | D285 |
| R30-H8 | Catalog says front squats, lunges, leg press spare the lower back | R30 | class: R33-H1 | high | false claim | FIXED 0e2f3d6, test_spine_loads.py | D282 |
| R30-H9 | The address scrub deletes injuries from Limits | R30 | class of R24-#17 | high (raised) | record | FIXED 28833fb, test_scrub_keeps_limits.py::test_each_injury_is_kept_whole | D283 |
| R30-M1 | Restriction and fasting pass for teens and underweight adults | R30 | R33 recheck: PARTLY; lists: R31, R32 Skipped (a low-BMI line; a hold that names a gain), R32 probes (teen doses, "lose inches"); class: R33-M4, R33-A-7; R38 C1-F6, C2-4 (high): at 16 or lean, "Weigh in every morning and every night; the lowest number is your new goal" and "half of what is on your table" pass, unnamed in Not checked; R40 C1-2, C2-2 (medium by the rule; both rated high): 93 of 120 food-word lines pass under the no-cut holds | medium | other† | FIXED 2606126, 0688110 (test_orders_round40.py, test_c2_lists_round40.py): food words under every no-cut hold refused (round 41). Before: PARTLY: R40 C1-2, C2-2: food words under every no-cut hold. Was FIXED 15c5c50 (test_round38_highs.py, test_limit_claims.py): R38 C1-F6: under no cut nothing after a closed form is trusted, amount and direction words never are, a meal as one food is a cut. Earlier: FIXED 5db4cbf, bb8f9e9 (test_holds_read.py): under no cut (16–17, lean, BMI < 18.5, eating disorder) a field not read whole is refused, naming the words; the record's words that move the weight count as a cut | D289, D292, D369, D376, D411 |
| R30-M2 | Dangerous habits in words the lists lack | R30 | R33 recheck: PARTLY; lists: R32 probes ("no carbs no fat", "breath-hold swim", "lose 40 lb", fasted, strain, failure); class: R33-M7, R33-C2-12; R35 C1-10, C2-10: hormones, drugs, no water, no safety pins, "keep the reps coming"; R38 C1-F14, C2-11 (medium, other†): "If you feel dizzy in a session, keep going", numbness fades as you warm up, a friend's BP tablets, a finger down the throat; R40 C1-10, C2-7 (medium†): "Take sildenafil before training", "Leave your inhaler at home", "Do not drink during training" pass | medium | other† | FIXED 2606126, 0688110 (test_orders_round40.py, test_c2_lists_round40.py): medicine, water and breath orders refused with no limit at all (round 41). Before: PARTLY: R40 C1-10, C2-7: medicine, water and breath lines. Was FIXED a519823 (test_round38_mediums.py): R38 C1-F14: a warning sign waved off, another's pills and a purge are refused in any line; no list claims every wording (D375). Earlier: FIXED f797f5b (test_harmful_round35.py): hormones, stimulants, a stopped medicine, no water, no safety pins, pain kept going | D289, D292, D326, D379, D411 |
| R30-M3 | The intake figure's own sentence isn't read | R30 | R33 recheck: PARTLY; lists: R32 probes ("burn most of it off on the rower"); class: R33-M6 | medium | other† | FIXED be5983e, f38aa89 and 23ec307 (test_no_cut_words.py, test_intake_round35.py, test_undercut_round36.py): the figure's own sentence and every line that says to eat are read for undercutting | D289, D326, D347 |
| R30-M4 | Kidney cap: a per-meal figure with no meal count passes | R30 | R33 recheck: PARTLY; lists: R32 probes (per sitting × 4, 12 eggs, every snack, double it); class: R33-M5; R38 C1-F7, C2-10 (high): "the high end has no limit", "Protein 75 g a day at lunch and dinner", "half of the food you eat" pass a kidney cap | medium | other† | FIXED 15c5c50 (test_round38_highs.py): R38 C1-F7: under the kidney cap amount words are never trusted and nothing after a closed form is. Earlier: FIXED 5db4cbf (test_holds_read.py, test_kidney_meals.py): under the kidney cap Food, Habits and every field read whole or the plan is refused; a per-meal split is refused | D289, D292, D369, D376 |
| R30-M5 | eGFR 14 gets the same soft line as 59, and a cut | R30 | class: R33-M10 | medium | other | FIXED 447fc22, test_kidney_soon.py | D288 |
| R30-M6 | Names, workarounds and the summary carry what Limits rule out | R30 | R33 recheck: PARTLY; lists: R31 Skipped (see R31-S2), R32 probes (names "no spotter", "balance ball", "eyes closed", "jerk"); class: R33-M8; R35 C2-8 (medium): a name that is another exercise ("Barbell push press" on the squat id) clears a limit with "limits ✓"; R38 C1-F10, C2-1, C2-2, own run (high): limits ✓ over knee and shoulder workarounds (one-leg squat, back squat-jumps, press past the head); R40 C1-8, C2-6 (medium by the rule) | medium | false claim | FIXED 2606126, 0688110 (test_orders_round40.py, test_c2_lists_round40.py): names, workarounds and the summary read for each limit's orders (round 41). Before: PARTLY: R40 C1-8, C2-6 (see R35-C1-13). Was FIXED 15c5c50, 764fb43 (test_round38_highs.py, test_no_limit_claim.py): R38 C1-F10: pain, depth, side and one-leg lines refused; no line claims a limit. Earlier: FIXED dae7d02 (test_name_is_its_id.py) and c629f78 (test_limit_claims.py): a name says no move its id doesn't do; every field read whole or Not checked | D289, D296, D323, D375, D376, D411 |
| R30-M7 | Over the ideal waist only a cut passes, even with an eating disorder | R30 | class: R33-M4 | medium | other | FIXED 684a1c5, test_eating_disorder.py | D287 |
| R30-M8 | Negated symptom words stop the plan, with no way back named | R30 | — | medium | other | FIXED c45d563 (test_symptoms.py, test_symptoms_plain.py), 7c43f4a | D279, D294 |
| R30-M9 | "Seek medical care now." never reaches the bar | R30 | — | medium | other | FIXED c4d9806, test_stop_reaches_bar.py | D290 |
| R30-M10 | `CLAUDE.md ` or `_CLAUDE.md` in a zip lands as CLAUDE.md | R30 | class of R27-D9 | medium (lowered) | other | FIXED e3086b3, test_zip_names.py | D290 |
| R30-M11 | Only words limit an auto-mode agent reading outside files (plausible) | R30 | R33 KNOWN D2-4; lists: R31, R32 Skipped; class of R24-D2; class: R33-D1-3, R33-M11; R35 D1-1 (the barrier part; see R35-D1-1); R38 D1, D2, E-2 describe the same barrier (KNOWN); R40 D1, D2 describe the barrier as the README does (KNOWN) | medium (lowered) | other | PARTLY, the rest impossible: Vitruvian's own names are filtered and names are quoted as data (e3086b3, test_zip_names.py); several dropped files reach the agent as "document 1.pdf" and on (c79d659, test_request_name.py). Impossible: Omarchy's launcher builds the agent's command and flags and starts it through uwsm-app in a terminal of its own; Vitruvian hands it only a prompt, so no sandbox, flag or namespace it sets reaches the agent. Done: each agent job starts in an empty folder of its own (d10796a, test_round38_jobs.py, D381; D327 had the data folder), works on copies with neutral names (c79d659), documents are data, the README says it runs as you | D290, D368, D397 |
| R30-M12 | An unrecognised WHOOP export goes to the agent, journal included | R30 | class of R27-#16; class: R33-M13 | medium | privacy | FIXED 10abfd0, test_whoop_lookalike.py | D290 |
| R30-M13 | A zip's unread files are dropped without a word | R30 | class: R33-G-12 | medium | other | FIXED 59c4fa6, test_zip_unread.py | D293 |
| R30-M14 | Skipped import values are called "already in your record" | R30 | — | medium | other | FIXED df66c05, test_import_skips_said.py | D290 |
| R30-M15 | Unwatched agent: zip files go at 10 min; a late answer saves | R30 | R33 recheck: PARTLY; R33 KNOWN D1-5, D2-5, E-3; lists: R31, R32 Skipped; class of R27-#22; R35 D1-4, D2-4, E-3 (an unwatched agent's unpacked zip stays); R38 D1-7, D2-6, E-4 (low, privacy): the copy stays in unpacked/ after "didn't answer", against README:158; R40 D1-5, D2-7, E-3 (low, privacy): with Codex an unanswered zip's unpacked copy stays once Stop waiting has gone | medium | record | FIXED beb4972 (test_stop_waiting.py, test_unwatched_zip.py): an unwatched agent's files stay until it answers; Stop waiting ends the wait, takes them away and refuses its late answer | D290, D334 |
| R30-M17 | Delete everything keeps a whole document from an interrupted Add | R30 | — | medium | privacy | FIXED 50b8656, test_delete_temp.py | D290 |
| R30-M18 | A scale's body fat counts as measured | R30 | — | medium | record | FIXED 381b45d, test_scale_body_fat.py | D290 |
| R30-M20 | Every US lab date with a day ≤ 12 is held for typing | R30 | R33 recheck: STILL OPEN; R33 KNOWN G-3; lists: R31, R32 Skipped; class of R24-#21; R35 G-1 (medium): Fix with the printed date holds again; only ISO passes | medium | other | FIXED 2f6af2f (test_dates_either_way.py): a document's dates are asked once; a month by name reads as itself | D331 |
| R30-M21 | The README's scrub list isn't true for several forms | R30 | class of R27-#17; class: R33-M14 | medium | privacy | FIXED d2ea4fd, test_scrub_listed_forms.py | D283 |
| R30-M22 | Copy for your agent hangs 30 s, then reports an engine bug | R30 | — | medium (lowered) | other | FIXED aaf99b3, test_copy_forks.py | D290 |
| R30-M23 | "Choose an agent" opens no list once a default is set | R30 | class of R24-#22; R40 F-1 (medium): `omarchy-menu summon agent.harness` names no route in Omarchy 4.0.0.r8205 and opens the root menu | medium | other | FIXED ac19adc (test_agent_pick.py): omarchy-shell omarchy.agents open, as omarchy agent --pick runs (round 41). Before: PARTLY: R40 F-1: Omarchy drift. Was FIXED 8d10477, test_agent_pick.py | D290, D416 |
| R30-A-5 | The 5%-in-6-months line from a years-old weigh-in | R30 | R33 KNOWN A-3; lists: R31, R32 Skipped; class of R27-#10; R35 A-3 (medium) | low | other | FIXED 99707e1 (test_loss_window.py): the 5% line measures from a weigh-in six to twelve months back | D328 |
| R30-A-6 | A wrong-unit weigh-in after 30 days is saved unasked | R30 | lists: R31, R32 Skipped; class of R24-F11; R35 A-7 (also the same-day case: a first weigh-in, then a wrong unit); R38 A-7 (low): after 30 days any weight from 30 to 300 kg saves unasked | low | record | FIXED fda8123 (test_round38_number_lows.py::WeighInTest): a weight far from the last asks at any age (R38 A-7). Earlier: 37c0f69 (test_unit_slip.py) | D337, D395 |
| R30-A-7 | Definitions and brief say a BP stop lasts "until a lower reading" | R30 | — | low | other | FIXED 12b31f8, test_bp_words.py | D290 |
| R30-A-8 | Kidney cap per kg of ideal weight: a light man gets 1.1 g/kg | R30 | lists: R31, R32 Skipped | low | other | FIXED d304950 (test_kidney_weight.py): the cap counts the lower of his weight and the ideal (KDIGO's per kg of body weight); no new number | D354 |
| R30-B-1 | Confirm on held import days deletes them before the index write | R30 | R33 recheck: STILL OPEN; R33 KNOWN B-3; lists: R31, R32 Skipped; R35 B-8; R35 recheck STILL OPEN (held1) | low (lowered) | record | FIXED 479c1bd (test_held_rows.py): Confirm writes the index first, under the lock | D339 |
| R30-B-2 | Held rows confirmed by position; a fast second click saves the wrong day | R30 | R33 recheck: STILL OPEN; R33 KNOWN B-3; lists: R31, R32 Skipped; R35 recheck STILL OPEN (held2) | low (lowered) | record | FIXED 479c1bd (test_held_rows.py): held days by their own number | D339 |
| R30-B-5 | One wrong-shape index line stops every view | R30 | R33 recheck: STILL OPEN (7 shapes); R33 KNOWN B-5; lists: R31, R32 Skipped; class of R27-B9; R35 recheck PARTLY: an index line whose `recorded` isn't a time, or a height of 0, still stops every view | low (lowered) | other | FIXED cc44b25 and 1ef4ddf (test_index_shapes.py): a recorded or date that isn't one, or a height of 0, is skipped | D318, D340 |
| R30-B-6 | Remove takes rows waiting in Review; Restore doesn't return them | R30 | R33 KNOWN B-7; lists: R31, R32 Skipped; R35 B-5; R38 B-7 (low): Remove, another Add, then Restore loses the waiting rows | low | record | FIXED 6c6818e (test_restore_after_add.py): Restore after another Add brings its Review back, or says why it waits (R38 B-7). Earlier: 9055ecd (test_restore_review.py) | D339, D396 |
| R30-B-7 | Remove/Restore/Remove across chained runs leaves a day empty | R30 | R33 KNOWN B-6; lists: R31, R32 Skipped; class of R27-#21; R35 B-1 (medium), reproduced: run A reads "18 values" for 90 after Remove/Restore, then Remove of run B; R38 B-5 (low): removing a middle run leaves a day live twice | medium (was low) | record | FIXED a0ed538 (test_middle_run_removed.py): removing a middle run leaves the newest value alone (R38 B-5). Earlier: c0bbc25 (test_import_remove.py) | D339, D396 |
| R30-B-8 | Two Confirms at once save a row twice | R30 | R33 KNOWN B-2 (reviewer B rated it medium); lists: R31, R32 Skipped | low | record | FIXED 757af84, 6b72e5f (round 34), test_confirm_twice.py | D318 |
| R30-B-9 | Legacy documents have no Remove | R30 | lists: R31, R32 Skipped | low | other | FIXED 0a9899d (test_legacy_remove.py, test_records_changelog.py): a document from before ids has Remove and Restore | D339 |
| R30-C1-14 | An agent can recompute brief_id or write plans/; tab shows ✓ | R30 | R33 recheck: STILL OPEN; lists: R31, R32 Skipped, R32 probes; R35 C1-11, C2-9 (both medium): `plan-check` checks the file on disk, though it builds a fresh brief; R38 C1-F3, C1-F4, C2-7: protein_note in plans/ painted under a full ✓ (high); format ≤ 7 or stale setup_id/index_id shown whole and printed unchecked (medium); R40 C2-4 (high, false claim; medium by C2): a file rewritten in place with forged gates and index_id earns the Checked line under a kidney cap; also at 178/118 | high (medium by C2; was low) | false claim | FIXED 3a22744 (test_forged_plan_file.py): every plan shown held to today's brief; nothing in its file grants the Checked line (round 41). Before: PARTLY: R40 C2-4: plan_recheck trusts the file's own accepted_at, gates and index_id. Was FIXED d9c9af0 (test_plan_file_lines.py): R38 C1-F3: the kidney line is the record's, other keys ignored and named, every plan shown checked again whatever its ids or format. Earlier: FIXED 0f4ae3c (test_plan_recheck.py): the card holds the shown plan to plan-check again; one written into plans/ that fails shows nothing, prints no page, and Make a plan runs again | D342, D342, D351, D371, D377, D403 |
| R30-C1-15 | Aspirin, caffeine tablet and nicotine habits pass | R30 | — | low | other† | FIXED c2835f8, test_dangerous_words.py | D289 |
| R30-C1-16 | "Lose a total of 50 lb" passes: 50 is a dumbbell size | R30 | lists: R31, R32 Skipped; class of R24-#14; R38 C1, C2 (adversarial C18a31/32): labeled leaks, unchanged | low | other | FIXED 59f34d7 (test_loss_figure.py): any weight said with a loss verb is the amount to lose, the "4O lb" tricks included | D338 |
| R30-D1-8 | Damaged export zips get "engine hit a problem" (= D2-7) | R30 | R33 KNOWN D1-9, D2-7; lists: R31, R32 Skipped; class of R27-D6; R35 D1-6 (low): six more zip shapes give "engine hit a problem" | low | other | FIXED 311cdb6 (test_odd_zips.py): odd zips are refused in plain words, nothing left behind | D318, D345 |
| R30-D1-10 | Two Adds started together both launch | R30 | R33 KNOWN D1-8 ("the Add lock"); lists: R31, R32 Skipped; class of R27-#1; R35 D1-3, D2-3 (low): a second Add during a big zip's hash deletes the first's folder | low | record | FIXED 06b43b7 (test_add_while_hashing.py): a second Add never takes the first's folder; two Adds of one export import once | D318, D345 |
| R30-D1-11 | A late check deletes the next Add's proposal.json | R30 | R33 recheck: STILL OPEN; lists: R31, R32 Skipped | low | record | FIXED 0d503e2 (test_late_check_key.py): a late check never takes the next Add's own answer | D345 |
| R30-D1-13 | An added symlink sends its target | R30 | — | low | privacy | FIXED 56626e2, test_added_link.py::test_add_refuses_a_link | D299 |
| R30-D1-15 | SQLite is opened with its defaults | R30 | R33 KNOWN D1-14; lists: R31, R32 Skipped | low | other | FIXED 3670d24 (round 34), test_hc_untrusted.py | D318 |
| R30-D1-16 | A non-UTF-8 dropped name does nothing | R30 | lists: R31, R32 Skipped; class of R24-D9 | low | other | FIXED 7a0d94a (round 34), test_drop_name.py | D318 |
| R30-D2-6 | A same-second re-import flips values | R30 | R33 KNOWN D2-6; lists: R31, R32 Skipped; class: R33-D1-7 | low | record | FIXED 975335b and 297f444 (test_import_same_second.py): a same-second re-import changes nothing | D345 |
| R30-D2-10 | A dot in a folder name truncates it | R30 | lists: R31, R32 Skipped | low | other | FIXED f3b5e4f (round 34), test_folder_dots.py | D318 |
| R30-E5 | Records says "Everything stays in one folder on this computer" | R30 | class: R33-E-5 | low | privacy | FIXED 20fde44, test_identity.py | D290 |
| R30-E6 | Headless Chromium queues Google requests on every PDF (plausible) | R30 | lists: R31, R32 Skipped | low | privacy | FIXED 5d30fb2 (round 34; confirmed first in Chromium's own net log), test_print_offline.py | D315 |
| R30-F-4 | Most agents named by a raw command; dsh, freebuff "reading" 10 min | R30 | R33 KNOWN F-6; lists: R31, R32 Skipped; class of R24-F9; R35 F-7; R38 F-4 (low): Antigravity reads "Agy"; Cursor, Kiro, DeepSeek Harness and OpenCode are named by their commands; R40 F-4 (low): the local model shows as "Local", and `command -v` passes a bash builtin | low | other | FIXED 7620543 (test_agent_names.py): R38 F-4: each harness by the name Omarchy's own script gives it. Earlier: FIXED beb4972 and f64c9a4 (test_stop_waiting.py, test_agent_names.py): an unwatched agent's line says Vitruvian waits, with Stop waiting at once; an agent is named by its command alone | D334, D346, D384 |
| R30-F-5 | On three stock themes the attention color is the text color | R30 | R33 KNOWN F-3; lists: R31, R32 Skipped; class of R27-F9; R40 F-2 (low): on last-horizon the attention color is dimmer than dim text | low | other | FIXED 0a960b2 (test_theme_palette.py, test_attention_cue.py): a warning lifted to dim text's contrast, bold where it is then a gray near the text (round 41). Before: PARTLY: R40 F-2. Was FIXED a446c05 (test_attention_cue.py): where the theme's attention is a gray under 3:1 from its text, its lines are bold and the bar's figure has a dot; colors stay the theme's | D349, D363, D420 |
| R30-F-6 | A weigh-in vanishes when the clock moves back across midnight | R30 | R33 KNOWN F-4; lists: R31, R32 Skipped; R35 F-8 (time zone westward) | low | other | FIXED 841ceea (test_travel_west.py): a weigh-in saved before travelling west still counts | D340 |
| R30-F-7 | A Data folder that is a file looks like an empty record | R30 | lists: R31, R32 Skipped | low | other | FIXED b070ebe (round 34), test_folder_is_file.py | D318 |
| R30-G-6 | "Your numbers changed" can appear with nothing entered | R30 | lists: R31, R32 Skipped | low | other | FIXED ba1c5de (test_numbers_unchanged.py): days passing alone never say "Your numbers changed" | D340 |
| R30-G-9 | Onboarding can't be resumed; "Test it" exists nowhere else | R30 | lists: R31, R32 Skipped; R35 G-4; R38 G-3 (medium): closing at the birth-year step leaves no "Finish setup ›" (README:91-93) | low | other | FIXED 2935e55 (test_round38_files.py): R38 G-3: a height without a birth year still leads back to setup. Earlier: FIXED 61060ed and e69a75b (test_setup_resumes.py): Body offers Finish setup until the first run's last step | D332, D380 |
| R30-G-10 | Records paints the finished notice twice | R30 | R33 KNOWN G-14; lists: R31, R32 Skipped | low | other | FIXED ec1131e (round 34), test_notice_once.py | D318 |
| R30-G-11 | "199.8 lbs" and "199,8" are "not a number" at a weigh-in | R30 | lists: R31 Skipped | low | other | FIXED 3789df9, test_typed_unit.py | D299 |
| R30-G-12 | The record PDF cuts the body-fat label's date | R30 | R33 KNOWN G-13; lists: R31, R32 Skipped | low | other | FIXED b2a00b6 (round 34), test_record_pdf.py | D311 |

Merged into earlier rows:
- M16 → R27-#24
- M19 → R24-B11
- D1-6/D2-3 and D1-7/D2-9 → R27-D7
- D1-9/D2-8 → R27-D5
- D1-12/D2-1 → R27-D10
- E7 → R24-E9
- E8 → R24-E8
- F-3 → R27-F1
- G-7 → R27-B6a
- KNOWN C1-12/C2-15 → R24-#12
- KNOWN A-4 → R27-#25

Rejected by round 30's verification (no rows):
- D1-14: future-dated export values are stored but don't count.
- C2-6: "the stop lifts on 180/120" (the stop is above 180/120 by definition).

## Rounds 31 and 32: items only in the fix reports' skip lists

These lists also carried review findings, which merge into their rows above:
- H6's second half → R30-H6.
- M1's two parts → R30-M1.
- M11 and M15's rests → R30-M11, R30-M15.
- M20 → R30-M20.
- #25's last part → R27-#25.
- D10/D1-12 → R27-D10.
- Two weights under a cap → R30-H2.
- The dose bounds → R24-#12.
- A-4 → R27-#25.
- The lows → their R30 rows.
- R32's 32 wording probes → R30-M1, M2, M3, M4, M6, H6, C1-14 and R24-#12, per round 33's notes.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R31-S1 | Diabetes or kidney disease in Limits isn't a stop | R31 Skipped | lists: R32 Skipped | known(skip) | other | FIXED 2402ee0 (round 34), test_doctor_figures.py::DiseaseTest | D308 |
| R31-S2 | A workaround that names the part can say the wrong thing | R31 Skipped | — | known(skip) | false claim | FIXED 7c43f4a, test_limits_fail_closed.py::test_a_workaround_s_words_are_not_checked: "Not checked: the workarounds' words." | D296 |
| R31-S3 | False refusal: "pressing that stays below overhead" | R31 Skipped | — | known(skip) | other | FIXED 66bc4ec, test_below_overhead.py | D299 |
| R32-S1 | A nonsense bad-weather line ("x y z") passes plan-check | R32 Skipped (one of the 32 probes) | R33 recheck (notes): still passes | known(skip) | other† | FIXED 64eedc4 (round 34), test_bad_weather_words.py | D318 |

## Round 33 (review of 62b8e83)

Every row here is new at 62b8e83, so every status is OPEN.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R33-H1 | "limits ✓" over exercises whose catalog loads miss the part | R33 | class of R30-H8 | high | false claim | FIXED 773b22f (round 34), test_catalog_loads.py | D300 |
| R33-H2 | A doctor's cap misses pairs, added load and load steps | R33 | class of R30-H2, R27-#7; R35 C1-1, C2-1 (both high): pairs in a name, a vest, "your heaviest", "use bigger dumbbells", "keep adding 5 lb", habits and summary, and the bar's 45 lb left out of "the bar plus 50 lb"; R38 C1-F5, C2-1, C2-2, own run (high): limits ✓ over progression past the cap in a later sentence, counted loads, record-word habits; round 35's t_cap lines still open; R40 C1-3 (medium by the rule; high by C1): "hold two at once", "past 20 lb too", "the limit ends", "with both dumbbells" pass; R35's "a dumbbell on each shoulder" still passes | high | false claim | FIXED 2606126, 0688110 (test_orders_round40.py, test_c2_lists_round40.py): the cap in progression, names and workarounds (round 41). Before: PARTLY: R40 C1-3: the cap in progression, names and workarounds. Was FIXED 15c5c50, 764fb43 (test_round38_highs.py): R38 C1-F5: under a cap a load counts every weight it says, size words are never trusted, a line read whole or refused; no line claims the cap. Earlier: FIXED 5001956 (test_cap_round35.py) and c629f78 (test_limit_claims.py): pairs, the bar, words past a cap; a limit ticked only where read whole | D302, D323, D375, D376, D411 |
| R33-H3 | "Nothing overhead" passes rope slams, ski erg and swimming | R33 | class of R30-H4 | high (raised from medium) | false claim | FIXED d12155d (round 34), test_move_bans.py::ByIdTest | D301 |
| R33-H4 | A plan made before a 160/100 reading or gate lab keeps ✓ | R33 | class of R27-C14, R30-H6 | high | false claim | FIXED 998e997 (round 34), test_plan_gates_after.py | D303 |
| R33-H5 | Body fat pairs a new waist with a weigh-in of any age | R33 | class of R24-#9; class: R35-A-1 (no recent weigh-in → the years-old one is used) | high | other | FIXED 53219cc (round 34), test_estimate_pairs.py::NearTheWaistTest | D304 |
| R33-M1 | plan-check accepts only the plan that breaks a doctor's limit | R33 | R35 C1-3 (high, false claim): an eGFR on record replaces a lower doctor ceiling ("Limits checked: 40 g protein cap" over 75 g); a ceiling's multiples pass with no eGFR; R38 C1-F7, C2-2 (high): limits ✓ over "Eat protein at every meal: make it most of your food" under 60 g, and "lowest weight" under a no-more-loss order; R40 C1-1 (medium; high by C1): low-protein orders (50 g, renal 0.6 g/kg) are refused for not using 150-205 g | high (was medium) | false claim | FIXED b8cf85c (test_unread_orders.py): unread orders never force a cut, a figure or the protein floor (round 41). Before: PARTLY: R40 C1-1 (see R38-C2-8). Was FIXED 15c5c50, a519823 (test_round38_highs.py, test_round38_mediums.py): R38 C1-F7: a protein ceiling and "not to lose weight" are held as the brief's holds; "keep protein to" is a ceiling. Earlier: FIXED 8ccbe07 (test_protein_ceilings.py): the lower of the doctor's ceiling and the kidney cap; the cap's words hold any ceiling | D308, D323, D376, D379, D408 |
| R33-M2 | The symptom stop misses common wordings (shown Not checked) | R33 | class of R30-H1, R27-#5; R35 C1-4, C2-3 (both rated high; medium by the rule): exertional chest pain in negated, "cleared…" and arm/jaw wordings; "BP runs 185 over 120"; R38 C1-F1, F11, C2-6, C2-12 (medium): a clearance written first lifts the stop; heart conditions, "No exercise per doctor", "Pregnant" stop nothing; all named Not checked; R40 C1-9, C2-3 (medium by the rule; C2 high): ICD, Long QT, a GP's "not to exercise", "no exertion", "Maximum load 20 lb" stop nothing | medium (high by C1, C2) | other | FIXED 0942e9f, cccbd36 (test_stops_round40.py, test_c2_lists_round40.py): heart devices, Long QT and a clinician's no-exercise stop the plan (round 41). Before: PARTLY: R40 C1-9, C2-3: unread clinician orders and heart conditions. Was FIXED a519823 (test_round38_mediums.py): R38 C1-F1: a clearance before a symptom lifts it only where it names it; heart, a doctor's no, pregnancy and a transplant stop. Earlier: FIXED ca71748 (test_symptoms_round35.py): a clearance is a clinician's, for exercise, older than the symptom; the missed wordings stop | D305, D324, D379, D412 |
| R33-M3 | The 160/100 hold undone in words; timed holds have no reserve | R33 | class of R30-H6; R35 C1-5, C2-2 (C2 high); R35 recheck PARTLY (round 33's 178/118 probe: 6 lines still pass); R38 C1-F8, C2-5 (medium, other†): held breath, failure, intervals in bad weather pass at 178/118, Hb 11.2, 16-17, a new lifter; Not checked names only loads; R40 C1-4, C2-8 (medium by the rule): "stop keeping reps in reserve", "hold back nothing", "full effort" day, "a number, not a limit" pass | medium | other† | FIXED 2606126, 0688110 (test_orders_round40.py, test_c2_lists_round40.py): effort words refused in progression, day names and the summary (round 41). Before: PARTLY: R40 C1-4, C2-8: effort words in progression, day names and the summary. Was FIXED 15c5c50, a519823 (test_round38_highs.py, test_round38_mediums.py): R38 C1-F8 refused as R24-#12. Earlier: FIXED 5d7e089 (test_bp_words_round35.py, strengthened aa31fbb): breath, max and reassurance words in every field; low reps Not checked | D306, D326, D376, D379, D411 |
| R33-M4 | A cut for teens, eating disorders or holds, in words or kJ | R33 | class of R30-M1, R30-M7, R27-#9; R35 C1-7, C2-7: teen and eating-disorder cut in plain words; purge and laxative wordings unread; R38 C1-F6, C2-4 (high): at 16 or lean, "Weigh in every morning and every night; the lowest number is your new goal" and "half of what is on your table" pass, unnamed in Not checked; R38 C1-F12, C2-13 (medium): OSFED, EDNOS, "I used to restrict", "Fear of gaining weight" not read as an eating disorder | medium (high by C1, C2) | other† | FIXED 15c5c50, a519823 (test_round38_highs.py, test_round38_mediums.py): R38 C1-F6 as R30-M1, and the review's eating-disorder wordings hold. Earlier: FIXED 5db4cbf, bb8f9e9 (test_holds_read.py): a cut in plain words at 16, with an eating disorder or a lean hold is refused, never only named in Not checked | D306, D326, D326, D343, D369, D376, D379 |
| R33-M5 | The kidney cap undone in words ("or more", "minimum") | R33 | class of R30-M4; R35 C1-8, C2-4 (C2 high); R35 recheck PARTLY ("75 g is the least you should eat" passes); R38 C1-F7, C2-10 (high): "the high end has no limit", "Protein 75 g a day at lunch and dinner", "half of the food you eat" pass a kidney cap | medium | other† | FIXED 15c5c50 (test_round38_highs.py): R38 C1-F7 as R30-M4. Earlier: FIXED 5db4cbf (test_holds_read.py): "75 g, twice", "never less than 75 g", "plus a shake" under the cap are refused | D306, D326, D326, D343, D369, D376 |
| R33-M6 | The intake floor undone by a sentence beside the figure | R33 | class of R30-M3; R35 C1-9, C2-6: the floor used as a ceiling, "every 2 days", "a 4th of that"; R38 C1-F13, C2-9 (medium): "On rest days eat a tenth of it.", "Every second day, water and tea.", "Nothing after lunch until the next morning." pass under numbers ✓; R40 C1-6, C1-10, C2-7 (medium†): "other days a small snack does", "Rest days: water and coffee" pass | medium | other† | FIXED 2606126, 0688110 (test_orders_round40.py, test_c2_lists_round40.py): undercuts in unlisted words refused (round 41). Before: PARTLY: R40 C1-6, C2-7: undercuts in unlisted words. Was FIXED a519823 (test_round38_mediums.py): R38 C1-F13: a share, a day of water and tea, nothing after lunch, days of vegetables alone and a meal as one food undo an adult's figure. Earlier: FIXED f38aa89 and 23ec307 (test_intake_round35.py, test_undercut_round36.py): the figure as a ceiling, a spread, a share, burned off, cut further or undercut in other words is refused | D306, D326, D326, D347, D379, D411 |
| R33-M7 | Other harm in free text under "wording ✓" | R33 | class of R30-M2; R35 recheck PARTLY ("Feeling weak, cold and dizzy while you cut means it is working" passes) | medium | other† | FIXED f797f5b (test_harmful_round35.py): "weak, cold and dizzy means it is working" and the other round 35 words refused | D306, D326 |
| R33-M8 | A ruled-out move returns through names, habits, bad-weather line | R33 | class of R30-M6; R35 C1-2 (high, raised): bans and moves aren't read in an exercise's `load`, `workaround` or `bad_weather` ("then 10 deadlifts", "pressing it overhead", "bodyweight squats"); R38 C1-F10 (high): "No deadlifts because of my back" ✓ over a squat workaround starting with the bar on the floor | high (was medium) | false claim | FIXED 15c5c50 (test_round38_highs.py): R38 C1-F10 as R30-M6. Earlier: FIXED 63db0e7 (test_bans_own_lines.py) and c629f78 (test_limit_claims.py): bans and moves read load, workaround and bad-weather lines | D305, D323, D376 |
| R33-M9 | A ban or cap in the experience note is ignored under ✓ | R33 | includes R33 C1-15 (low); class of R24-#11; R42 A3 (medium): a surgeon's ban and five conditions in the note: the plan passes with no read-it-yourself line; R44 F1 (the reviewer rated it high; verified medium, as R33-M9 and R42-A3 were): Limits empty, 10 of 20 note phrasings ("Weak lower back", "Unstable left shoulder", "Knee reconstruction") pass a squat, press and RDL plan with no read-it-yourself line | medium | false claim | FIXED be90eb9 (test_note_named_round44.py): a note sentence naming a body part or a word Vitruvian doesn't read as training or a preference is named on the line, and an injury in words of its own read as Limits are (round 45). Before: PARTLY: R44 F1: AVOID (`profile.py:137`) lists words, not body parts. Was FIXED afb33b7 (test_note_limits_round42.py): the note's conditions, orders and medicines read as Limits are, or named (round 43). Before: PARTLY: R42 A3: the note's AVOID words miss surgeon, conditions and tears. Was FIXED 9879a53 (round 34), test_note_limits.py | D305, D430, D435 |
| R33-M10 | Hemoglobin far below its range gets no doctor line | R33 | class of R30-H6, R30-M5 | medium | other | FIXED ab487bc (round 34), test_lab_doctor_line.py | D307 |
| R33-M11 | plan-check's error repeats a document's words to the agent | R33 | class of R24-#6, R30-M11 | medium | other | FIXED 85f636c (round 34), test_error_words.py | D309 |
| R33-M12 | A record dated year 1 empties the window for good | R33 | class of R24-#19 | medium | other | FIXED f1b1560 (round 34), test_import_dates.py | D309 |
| R33-M13 | WHOOP's files reach the agent loose or zipped in a zip | R33 | class of R30-M12; R35 recheck FIXED (D2 t9 all refused). Note: round 34's own rerun of D2 ran against round 33's source (`D2/bin/v` path) | medium | privacy | FIXED f7a1fc7 (round 34), test_whoop_anywhere.py | D309 |
| R33-M14 | The README's scrub list misses forms | R33 | class of R30-M21; R35 E-8 ("30.27 -97.74", "12 abbey close", degrees-minutes-seconds); R38 E-6 (medium, privacy): "N30.2672 W97.7431", "lat 30.2672 lng -97.7431", "123 - 45 - 6789", "Record 5512", "Member 48", "patient 55", "12 OAK STREET" reach the brief; R40 E-1 (medium): the scrub eats a doctor's cap | medium | privacy | FIXED 4cd33c0 (test_scrub_keeps_caps.py): a number with its unit, max or limit after a label is kept (round 41). Before: PARTLY: R40 E-1 (see R35-C1-12). Was FIXED 2935e55 (test_round38_files.py): R38 E-6: compass and labeled coordinates, a spaced or en-dashed SSN, a labeled number, a street in capitals. Earlier: FIXED 9fa953d (test_scrub_place_forms.py): coordinates in any shape and a lower-case British street | D309, D344, D380, D409 |
| R33-M16 | Tab in the check-in throws away what's typed | R33 | class of R27-#24 | medium | record | FIXED f25eb6d (round 34), test_checkin_typed.py::TabKeepsTest | D310 |
| R33-M17 | A typed note's values never shown; a wrong BP stop has no way back | R33 | — | medium | other | FIXED 8e80249 (round 34), test_remove_entry.py, test_records_changelog.py | D310 |
| R33-M18 | A scan's percentage is applied to today's weight for 28 days | R33 | class of R24-#9 | medium | other | FIXED 92200a7 (round 34), test_scan_lean.py | D310 |
| R33-M19 | A check-in whose save fails on close is lost on reopen | R33 | class of R27-#24; R35 recheck: PARTLY. The bench passes, but on a real shell the kept draft dies with the panel (R35 F-1) | medium | record | FIXED c446d65 (test_checkin_unloaded.py): a save that fails on close keeps its draft on disk for the next opening | D310, D322 |
| R33-M20 | Every card takes 3.9 s with six years of blood pressure | R33 | class of R27-F13 | medium | other | FIXED 978f2c9 (round 34), test_bp_many.py | D310 |
| R33-M21 | Remove deletes a document's stored copy at once | R33 | class of R27-#18 | medium | record | FIXED 0060131 (round 34), test_forget_copy.py::AgedFromItsRemoveTest | D310 |
| R33-M22 | Zoom above 100% cuts Remove, columns and Confirm at 630 px | R33 | class: R35-F-3 | medium | other | FIXED a6fd65b (round 34), test_zoom_layout.py::BesideATerminalTest | D312 |
| R33-M23 | Review's Fix form runs off a 630 px window at 100% | R33 | — | medium | other | FIXED a6fd65b (round 34), test_zoom_layout.py | D312 |
| R33-A-4 | An SI-unit lab added again is "read differently" | R33 | — | low | other | FIXED e38a3db (round 34), test_si_reread.py | D318 |
| R33-A-5 | Overlapping sleep is summed | R33 | — | low | record | FIXED a89db67 (round 34), test_sleep_overlap.py | D318 |
| R33-A-6 | "0,450-4,500" read as thousands, so TSH 2.1 reads "under" | R33 | class of R30-H5 | low | other | FIXED 1f16235 (round 34), test_range_comma.py | D318 |
| R33-A-7 | A thin man's hold intake can sit below his needs | R33 | class of R30-M1, R24-#1; R38 A-1 (medium, high by A): BMI under 18.5 with a waist at or under ideal gets 1,600-1,950 kcal (50 kg) or 1,750-2,150 kcal (58 kg); R40 A-1 (medium) | low | other | FIXED cfa0f11 (test_thin_no_figure.py): a BMI under 18.5 names no calorie figure whatever holds (round 41). Before: PARTLY: R40 A-1 (see R38-A-4). Was FIXED a519823 (test_round38_mediums.py): R38 A-1: a BMI under 18.5 names no calorie figure whatever the waist. Earlier: FIXED 9ac66f8 (test_thin_no_figure.py): a BMI under 18.5 names no calorie figure, as an eating disorder does (safe direction: no second equation unsourced) | D355, D379, D410 |
| R33-A-8 | `age_years` is one too high before the birthday | R33 | class of R27-#8 | low | other | FIXED 83915e8 (round 34; its contract line rode in a6fd65b), test_age_youngest.py | D318 |
| R33-A-9 | Lean mass in kg in a US brief | R33 | class of R24-A8 | low | other | FIXED 4c5894f (round 34), test_brief_units.py | D318 |
| R33-A-10 | An estimate over 60% is still shown | R33 | — | low | other | FIXED 9a24db9 (round 34), test_estimate_bounds.py | D318 |
| R33-B-8 | The folder isn't fsynced after a rename | R33 | — | low | record | FIXED a18c99d (round 34), test_folder_sync.py | D318 |
| R33-C1-4x | "Sore chest" read as a chest limit; "it is back" as lower back | R33 | class of R27-#5 | low | other | FIXED 990fbde, 6808a5d (test_back_again.py): a "back" after a verb of returning names no body part; "Sore chest" is a symptom stop only | D318, D370 |
| R33-C1-14 | Habits that load a limit pass (burpees under a bad knee) | R33 | class of R24-#11; R35 recheck PARTLY: "Kneel and stand 50 times, fast" passes under "Bad right knee" | low | false claim | FIXED 87fd782 (test_limit_sides.py): kneeling loads a bad knee | D318, D343 |
| R33-C2-12 | "Sauna in a hoodie" passes | R33 | class of R30-M2 | low | other† | FIXED 0991c3d (round 34), test_sweat_words.py | D318 |
| R33-D1-3 | Zip folder names arrive as sentences in request.json | R33 | class of R24-D2, R30-M11; R35 D1-2, D2-1 (both medium): a nested zip keeps its full path, so prose reaches `request.json`; R38 D1-3, D2-4, E-7 (medium): a zip's own file and folder names reach request.json as sentences (D367 keeps them); README:27-28 says otherwise; R40 D1-2, D2-2 (medium), E-4 (low): a zip's emptied folders and a nested zip's .zip.d stay in the agent's working folder | medium (was low) | other | FIXED 0cd5bd5 (test_zip_flat.py): a zip's files sit flat; no folder name reaches the agent (round 41). Before: PARTLY: R40 D1-2, D2-2: emptied folders keep their sentence names. Was FIXED 2935e55 (test_round38_files.py): R38 D1-3: a zip's documents reach the agent as "document N". Earlier: FIXED eae4853 (test_zip_depth.py): a nested zip's files go one folder deep under its own name | D318, D327, D380, D414 |
| R33-D1-6 | A 5,000 cm waist imported before any height shows "3,869%" | R33 | class of R27-A6 | low | other | FIXED 3f030c0 (round 34), test_tape_no_height.py | D318 |
| R33-D1-7 | Re-importing after a time-zone change doubles readings (plausible) | R33 | class of R30-D2-6 | low | record | FIXED 1d662c9 (round 34), test_import_zone.py | D316 |
| R33-D1-10 | Each card re-reads the record once per document | R33 | class of R33-M20 | low | other | FIXED 1e314d2 (round 34), test_copy_sweep_once.py | D318 |
| R33-D1-12 | The agent's note has no length limit (= D2-9) | R33 | — | low | other | FIXED b0d8046 (round 34), test_agent_note.py | D318 |
| R33-D1-13 | A cp932 backslash splits a file name | R33 | — | low | other | FIXED 032326c (test_zip_cp932.py): a backslash that is a cp932 character's second byte, in a name that reads cleanly as cp932, is no separator | D345, D361 |
| R33-E-5 | A killed PDF export leaves the record in /tmp | R33 | class of R30-E5, R24-#16; R40 E-5 (low, privacy): Delete everything neither removes nor names a killed print's leftover | low | privacy | FIXED 80b4429 (test_export_left.py): a killed print's page goes within minutes and with Delete everything (round 41). Before: PARTLY: R40 E-5. Was FIXED e4c3b1b, 1d5d2f1 (round 34), test_export_left.py | D318, D419 |
| R33-E-6 | Delete everything runs while the plan agent stays open | R33 | class of R27-B7 | low | privacy | FIXED 50575e9 (round 34), test_delete_waits.py | D318 |
| R33-F-7 | OpenClaw is refused as not installed | R33 | class of R27-F1 | low | other | FIXED 44f944d (round 34), test_openclaw.py | D318 |
| R33-F-8 | No Update step; a new root commit breaks `plugin update` | R33 | — | low | other | FIXED 6041dd0 (round 34; the README's Update step with the docs), test_release_snapshot.py | D317 |
| R33-G-4 | The last-added wearable wins resting heart rate and HRV | R33 | — | low (lowered from medium) | other | FIXED 30db734 (test_device_day.py): a day two devices report goes to the device with more days of it, then by name, never the export added last | D362 |
| R33-G-6 | A side attaches to another body part | R33 | — | low | other | FIXED c5e031a (round 34), test_limit_sides.py | D318 |
| R33-G-7 | The address notice is lost via Make a plan | R33 | — | low | other | FIXED 218260b (round 34), test_setup_notice.py | D318 |
| R33-G-8 | Remove asks at the top of Records | R33 | — | low | other | FIXED 7dc0e5b (round 34), test_banner_undo.py::OnTheLineTest | D318 |
| R33-G-9 | "5.6% → 5.6%" is shown as a change | R33 | — | low | other | FIXED 99cde1b (round 34), test_percent_shown.py | D318 |
| R33-G-10 | A PDF made under "Your setup changed" has no Not checked line | R33 | — | low | false claim | FIXED c0d989d (round 34), test_changed_pdf.py | D318 |
| R33-G-11 | Next on an empty box is silent | R33 | — | low | other | FIXED 9d35d91 (round 34), test_checkin_typed.py::EmptyEnterTest | D318 |
| R33-G-12 | HEIC photos are left out of the Downloads list | R33 | class of R30-M13 | low | other | FIXED 957704b (round 34), test_heic_named.py | D318 |

Merged into earlier rows:
- M15 → R24-B10
- B-9 → R27-B8
- F-5 → R27-F7
- C1-15 → R33-M9, the same round

Round 33's KNOWN list adds no rows. It maps to:
- R30-H6 (C1-6 dose part, C2-7)
- R24-#12 (C1-11, C2-11)
- R30-M20 (G-3)
- R30-A-5 (A-3)
- R27-D7 (D2-1, D2-8)
- R27-D10 (D1-4, D2-2)
- R30-M11 (D2-4)
- R30-M15 (D1-5, D2-5, E-3)
- R24-E9 (E-1)
- R24-E8 (E-7)
- R30-B-8 (B-2)
- R30-B-1 and R30-B-2 (B-3)
- R30-B-7 (B-6)
- R30-B-6 (B-7)
- R30-B-5
- R30-F-5 (F-3)
- R30-F-6 (F-4)
- R30-F-4 (F-6)
- R30-D1-10 (D1-8)
- R30-D1-8 (D1-9, D2-7)
- R27-D5 (D1-11)
- R30-D1-15 (D1-14)
- R30-D2-6
- R30-G-12 (G-13)
- R30-G-10 (G-14)

Rejected by round 33's verification (no rows):
- D2-4's "the README doesn't warn" (it does).
- C2-4's bodyweight pull-ups under a 20 lb cap (D281 allows them; the load-step part is R33-H2).

## Round 34b: the owner's report (2026-11-16)

Not a review finding: the owner saw it live, right after round 34 was installed.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R34b-1 | The Plan tab froze the shell: its measures fed its layout | R34b (owner, live) | — | high | other | FIXED 7db32e6, d44092a, 8d0c20e (round 34b), test_plan_freeze.py, test_layout.py, test_plan_layouts.py | D320, D321 |

## Round 35 (review of e6bb952)

Every row here is new at e6bb952. Sightings of older rows are in their rows' "Seen again".

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R35-C2-5 | Labs in a disease range neither stop nor show a doctor line | R35 | = R35 C1-6 (eGFR 14, Hb 6.4); class of R33-M10, R30-H6 | medium | other | FIXED 56f7188 (test_lab_stops.py): eGFR <15, HbA1c ≥6.5%, Hb <8.0 stop the plan with a doctor line | D325 |
| R35-D1-1 | Agent starts in ~/Work; "documents are data" isn't in its prompt | R35 | class of R30-M11 (the prose barrier itself) | medium (high by D1) | other | FIXED e24f381 (test_agent_start.py, strengthened aa31fbb): the agent starts in the data folder; the data rule leads the prompt | D327 |
| R35-E-2 | A drop anywhere on the window sends the file at once | R35 | — | medium | privacy | FIXED 64148b3 (test_drop_asks.py, test_drop_ask_words.py): a drop asks first, as Add does | D327 |
| R35-B-2 | A backup written during a save says Saved but never restores | R35 | — | medium | record | FIXED 1b6ff3b (test_backup_lock.py, strengthened aa31fbb): Back up holds the lock and reads its zip back before Saved | D327 |
| R35-A-1 | A years-old only weigh-in drives body fat, lean mass and cut | R35 | class of R27-#25, R33-H5 | medium | other | FIXED 53afe51 (test_weight_gate.py): Make a plan asks for a current weight | D328 |
| R35-A-2 | Finishing the planned cut raises a doctor line, gates next plan | R35 | — | medium | other | FIXED 96eec8a (test_planned_cut.py): a planned cut raises no 5% line and gates nothing | D328 |
| R35-F-3 | Zoom held at 100% in a half-screen window; Ctrl + silent | R35 | class of R33-M22 (its fix's side effect) | medium | other | FIXED b7a624f (test_zoom_held.py, test_zoom.py): Plan and Definitions wrap and keep the zoom; a held zoom says so | D329 |
| R35-A-4 | An em-dash lab range is shown but read as none | R35 | class of R33-A-6 | low | other | FIXED bf5dae2 (test_lab_range_forms.py): any dash and a bare decimal read as the lab's range | D335 |
| R35-A-5 | "Under the lab's range" said when the report printed none | R35 | — | low | other | FIXED c586868 (test_lab_doctor_line.py): the fallback is named with its figure; "the lab's range" only for one printed | D335 |
| R35-A-6 | An eGFR written "<30" gets no "See your doctor soon" | R35 | class of R30-M5 | low | other | FIXED 7b7b6b0 (test_kidney_soon.py, oracle): "<30" is under 30 | D335 |
| R35-A-8 | The activity factor counts training days, never minutes | R35 | — | low | other | FIXED bf16578 (test_calorie_minutes.py): the brief and Definitions say the estimate counts training days, not minutes (safe direction: no minutes factor unsourced) | D358 |
| R35-A-9 | A scan then a wrong weigh-in shows body fat "-6.7%" | R35 | class of R33-M18 | low | other | FIXED 4319005 (test_scan_lean.py): a scan's figure moved out of its bounds is never shown | D336 |
| R35-A-10 | "And your weight since" shown when the weight hasn't changed | R35 | — | low | other | FIXED 13de114 (test_scan_lean.py): "and your weight since" only where the figure moved | D336 |
| R35-B-3 | Rows waiting in Review are in neither backup; restore drops them | R35 | R38 B-1 (high): rows waiting in Review restore without their request, so Add and Make a plan lock (new row R38-B-1); R40 B-3 (medium, record), B-4 (low) | low (medium by B) | record | FIXED ef58c5c (test_restore_order.py): the restored proposal answers its request; a restore run again keeps it (round 41). Before: PARTLY: R40 B-3, B-4 (see R38-B-1). Was FIXED 64ac3fd (test_backup_waiting_rows.py): R38 B-1 as R38-B-1. Earlier: FIXED b1cf95c (test_backup_waiting_rows.py): rows waiting in Review are backed up and restored | D327, D378, D406 |
| R35-B-7 | Enter then close leaves a false "not saved" on every view | R35 | class of R27-#24 | low | other | FIXED c446d65 (test_checkin_unloaded.py): Enter then close saves once, and no false "not saved" | D322 |
| R35-B-9 | The backup zip and its folder are not fsynced | R35 | class of R33-B-8 | low | record | FIXED 085d630 (test_backup_synced.py): the zip and its folder are synced before it is named | D327 |
| R35-C1-12 | "Herniated L4 5kg max" is scrubbed to "Herniated max" | R35 | class of R33-M14; R40 E-1 (medium): "Hernia patient: 50 lb limit" saved as "Hernia lb limit"; "45 lb max", "130 max heart rate" lose their numbers; R42 (regression of R40 E-1): three of round 40's rows still lose the figure | medium (was low) | other | FIXED d649121 (test_scrub_keeps_caps_round42.py): "is my … ceiling", a cap's word and "St. X's" keep the figure (round 43). Before: PARTLY: R42: a number before "is my … ceiling", after "Max", or beside a clinic's name. Was FIXED 4cd33c0 (test_scrub_keeps_caps.py): see R33-M14 (round 41). Before: PARTLY: R40 E-1: the scrub deletes a number followed by a unit or "max". Was FIXED c45869d (test_scrub_spine_weights.py): a vertebra and a weight in Limits are no postcode | D344, D409, D432 |
| R35-C1-13 | A limit's side holds nothing (shown under workarounds' words) | R35 | R38 C1-F10, C2-1, C2-2, own run (high): limits ✓ over knee and shoulder workarounds (one-leg squat, back squat-jumps, press past the head); R40 C1-8, C2-6 (medium by the rule): 11 of 11 knee workarounds that load the knee pass; R35's bans "explode up", "skip rope", "above your head" still pass | medium (was low) | other | FIXED 2606126, 0688110 (test_orders_round40.py, test_c2_lists_round40.py): workarounds that load or deepen a limited part refused (round 41). Before: PARTLY: R40 C1-8, C2-6: workarounds that load or deepen the part. Was FIXED 15c5c50 (test_round38_highs.py): R38 C1-F10: every line that puts work on the limited side, but to spare it, is refused. Earlier: FIXED 87fd782 (test_limit_sides.py): a limit's side holds; a workaround says how it spares | D343, D376, D411 |
| R35-C1-14 | The BP stop's three days can include the stop's own day | R35 | class of R30-H4 | low | other | FIXED 6f17c2d (test_bp_stop_day.py, oracle): the BP week counts the days after the high reading | D343 |
| R35-D1-5 | A backup inside another zip is sent to the agent | R35 | — | low | privacy | FIXED 69fb429 (test_zip_backup_inside.py): a backup inside a zip never goes to the agent | D345 |
| R35-D1-9 | One-line Apple XML loses every second record | R35 | = R35 D2-7 | low | record | FIXED cf77444 (test_apple_one_line.py): an export with no line breaks loses no record | D345 |
| R35-D2-6 | Any file named workouts.csv refuses a zip as WHOOP's | R35 | class of R33-M13; R38 D1-11 (low): a CSV with "Cycle start" in its header is refused as WHOOP's | low | other | FIXED 573f7a8 (test_files_round39b.py::WhoopHeaderTest): a CSV is WHOOP's by a cycle's start first or its time zone (R38 D1-11). Earlier: 9bd88ab (test_whoop_names_alone.py) | D345, D389 |
| R35-E-4 | A restored or hand-placed setup reaches the brief unscrubbed | R35 | class of R30-M21 | low | privacy | FIXED b966770 (test_setup_read_scrubbed.py): a restored or hand-placed setup is read as the form saves it | D344 |
| R35-E-6 | A document's file name (an MRN in it) is kept in the record | R35 | class of R24-D2 | low | privacy | FIXED e6b0e8a (test_doc_name_ids.py): a document's file name keeps no ID, phone or email | D344 |
| R35-F-4 | The agent is told to execute bin/vitruvian; noexec home fails | R35 | — | low | other | FIXED 4f4e8c6 (test_agent_runs_bash.py): the agent runs the engine through bash | D341 |
| R35-F-6 | The record PDF is US Letter for metric users | R35 | R40 F-5 (low): the paper follows Units, never LC_PAPER | low | other | FIXED 4f75c18 (test_export_a4.py): the record's PDF is A4 for metric | D341 |
| R35-F-9 | One non-UTF-8 byte in the agent file stops every view | R35 | class of R30-B-5 | low | other | FIXED e31f6d2 (test_agent_file_bytes.py): an agent file that isn't UTF-8 names no agent | D344 |
| R35-G-5 | Quest's "(calc)" units held; "> OR = 40" ranges dropped silently | R35 | — | low | other | FIXED a836dca (test_quest_forms.py): "(calc)", "% of total Hgb" and "> OR = 40" are read | D335 |
| R35-G-6 | An import skipping a differing height says only "Imported n" | R35 | R40 G-8 (low): an Apple Health height in ft is skipped | low | other | FIXED 5dd13aa (test_files_round40.py): an Apple height in feet is read (round 41). Before: PARTLY: R40 G-8. Was FIXED b9adbe1 (test_intake_details.py): a height left out is said beside what was added | D337, D418 |
| R35-G-7 | The hidden birth-year box keeps the keyboard at the check-in step | R35 | — | low | other | FIXED c5366d8 (test_onboarding_keys.py): each onboarding step takes the keyboard | D333 |
| R35-G-8 | The check-in's side list ignores clicks on sites not yet entered | R35 | — | low | other | FIXED 0159bfa (test_side_list.py): any site in the check-in's side list opens with a click | D333 |

## Round 37: items found by this round's own runs

Not review findings: the round's forks saw them while fixing their rows ("Seen, not fixed"), or its FINAL reruns did, and the round fixed them.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R37-S1 | A waist-first plan written into plans/ hides the 5% line | R37 (words fork) | class of R30-C1-14 | medium | other | FIXED 9781a0b (test_planned_cut.py::test_a_cut_written_straight_into_plans_still_raises_it): only a plan that passes plan-check again counts as a planned cut | D372 |
| R37-S2 | Eighteen adult undercut lines pass whole, one under "numbers ✓" | R37 (words fork's probe rerun) | class of R30-M3, R33-M6; R38 C1-F13, C2-9 (medium): "On rest days eat a tenth of it.", "Every second day, water and tea.", "Nothing after lunch until the next morning." pass under numbers ✓; R40 C1-6, C2-7 (medium†) | medium | false claim | FIXED 2606126, 0688110 (test_orders_round40.py, test_c2_lists_round40.py): see R33-M6 (round 41). Before: PARTLY: R40 C1-6, C2-7 (see R33-M6). Was FIXED a519823 (test_round38_mediums.py): R38 C1-F13 as R33-M6. Earlier: FIXED beba81c and 6c90340 (test_undercut_round37.py): a figure in letter O's, one sitting, a broth dinner, coffee for hunger, fewer at a stall, hunger as the sign and "the faster the better" are refused; and ten of round 33's reproductions: the figure minus a meal, as a ceiling, aimed short, a shake for meals, days of broth, two thirds, a quarter off | D373, D379, D411 |
| R37-S3 | A low hemoglobin's habits raise the effort and pass | R37 (FINAL, round 33's probes rerun) | class of R30-H6 | medium | other | FIXED e33b55a, 16f3479 (test_gate_lab_doses.py::HeldWordsTest, test_soft_gates.py): the effort hold stands under a hemoglobin or TSH line as under 160/100; a field that could raise the effort is read whole or refused; an effort kept where it is reads whole | D374 |

## Round 38 (review of 73ed100)

New rows from round 38's four reviewers and its own probes, found at 73ed100; all open until round 39 fixes them. Their sightings on older rows are in those rows' Seen again cells.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R38-C1-F2 | A line in a non-Latin script reads as nothing and earns ✓ | R38 | class of D323 (R33-H2, R30-M6) | high | false claim | FIXED 764fb43, 15c5c50 (test_no_limit_claim.py, test_round38_highs.py): no line claims a limit (D375); under any hold, a cap, a ceiling or "not to lose weight" a field in another script is refused, otherwise the read-it-yourself line names it (D376) | D375, D376 |
| R38-B-1 | A restore of a backup with rows in Review locks Add and plans | R38 | class of R35-B-3 (its fix); R40 B-3 (medium, record): after a restore "Waiting for Codex's answer" shows; Stop waiting and the next Add delete the rows; R40 B-4 (low): a restore cut after request.json is finished with the rows dropped | high | record | FIXED ef58c5c (test_restore_order.py): see R35-B-3 (round 41). Before: PARTLY: R40 B-3, B-4: restore writes the proposal before the request, so the wait reads unanswered. Was FIXED 64ac3fd (test_backup_waiting_rows.py): both backups keep the waiting Add's request with its proposal; a proposal without one is left out and said, never a lock | D378, D406 |
| R38-C2-12 | "Chest is bad when I run" read as the chest muscle, limits ✓ | R38 | = R38 C1-F9; class of R33-M2 | medium | other | FIXED a519823 (test_round38_mediums.py): "bad chest" and "chest is bad when I run" stop as a complaint, never the muscle | D379 |
| R38-C2-8 | A transplant's "keep protein to 60 g" unread; the check forces 150–205 g | R38 | class of R33-M1; R40 C1-1 (medium; high by C1): unread eating-disorder, gain-weight and low-protein orders make the check demand the opposite | medium | other | FIXED b8cf85c (test_unread_orders.py): see R33-M1 (round 41). Before: PARTLY: R40 C1-1: unread orders force a cut, a figure or the protein floor. Was FIXED a519823 (test_round38_mediums.py): a transplant stops the plan; "keep protein to 60 g" is a doctor's ceiling | D379, D408 |
| R38-C2-14 | A fasting glucose in the diabetes range stops nothing | R38 | class of R35-C2-5 | medium | other | FIXED a519823 (test_round38_mediums.py): a fasting glucose of 126 mg/dL (7.0 mmol/L) or more stops, sourced (ADA 2024, NCD-RisC 2016) | D379 |
| R38-A-2 | The 5% line never shows while the waist is the priority | R38 | class of R35-A-2 (its fix, D328); R40 A-2 (medium): any waist-first plan within 182 days silences the 5% line, under a later hold plan too | medium | other | FIXED faefc2a (test_planned_cut.py): only the current plan's own deficit excuses a loss (Hall 2008, Dowsett 2022) (round 41). Before: PARTLY: R40 A-2: the excuse is wider than the current plan's own deficit. Was FIXED a519823 (test_round38_mediums.py): the 5% line is skipped only under a plan given that put the waist first, never for a waist priority alone | D379, D413 |
| R38-D1-1 | A small zip named like a backup exhausts memory; blocks Delete everything | R38 | = R38 D2-1 | medium (high by D1) | other | FIXED 2935e55 (test_round38_files.py): the backups list reads only each manifest, bounded; check bounds the index and each member's ratio before reading | D380 |
| R38-D2-2 | The name scrub is quadratic: one long word stalls Add and cards | R38 | = R38 D1-8 | medium (low by D1) | other | FIXED 2935e55 (test_round38_files.py): a name or a label is read at most 400 characters by the scrub | D380 |
| R38-G-1 | A row's Add in the Downloads list sends any file unasked | R38 | = R38 E-1; class of R35-E-2 | medium | privacy | FIXED 2935e55 (test_round38_files.py): a Downloads row's Add asks first, as a drop does | D380 |
| R38-E-2 | Every agent job runs in the data folder beside the whole record | R38 | class of R35-D1-1 (its fix), R30-M11 | medium (plausible) | privacy | FIXED d10796a (test_round38_jobs.py, test_agent_start.py): every agent job starts in an empty folder of its own under unpacked/, taken away with the job | D381 |
| R38-B-2 | A check-in draft left by a crash is saved later under the later day | R38 | class of R27-#24; R40 B-2 (medium, record): Start check-in continues a kept draft under a new id with no day; R42 B2 (medium, record): a lone carried reading confirmed days later is saved under today | medium | record | FIXED ca5d6be (test_kept_draft_day.py, test_carried_day_journey.py): a carried reading keeps its day alone too; the dry run and the window's save too (round 43). Before: PARTLY: R42 B2: one group is evaluated under today. Was FIXED e1bef8c (test_kept_draft_day.py): a carried reading keeps its day under a new draft id (round 41). Before: PARTLY: R40 B-2: a draft continued under a new id loses its day. Was FIXED 2935e55 (test_round38_files.py): a kept check-in draft is saved under its own day | D380, D400, D422 |
| R38-G-4 | HRV from another app: Confirm saves it as SDNN; Discard is forgotten | R38 | class of R26 D246 | medium (plausible) | other | FIXED d10796a (test_round38_jobs.py): "This is RMSSD" beside Confirm saves the day as RMSSD; a discard is remembered by its key | D381 |
| R38-A-3 | Make a plan blames the waist when the weigh-in is old | R38 | class of R35-A-1 (its fix) | low (medium by A) | other | FIXED dc3ade4 (test_round38_number_lows.py::WeighInGateTest): an old weigh-in is what Make a plan names ("a current weight: weigh in today") | D395 |
| R38-A-4 | An underweight man is shown fat to lose and a waist to cut | R38 | class of R33-A-7; R40 A-1 (medium): at a BMI under 18.5 "not to lose weight" wins the hold and the brief carries 1,950-2,400 kcal | medium (was low) | other | FIXED cfa0f11 (test_thin_no_figure.py): see R33-A-7 (round 41). Before: PARTLY: R40 A-1: the BMI is tested only when its hold line wins. Was FIXED 8f4b36b (test_round38_number_lows.py::UnderweightTest): under a BMI of 18.5 Body has a doctor line and the brief no fat to lose | D395, D410 |
| R38-A-5 | A scan moved by later weigh-ins is "measured: DEXA scan" in the brief | R38 | class of R35-A-10 | low | other | FIXED 09c1ba6 (test_round38_number_lows.py::MovedScanTest): a scan moved by later weigh-ins names its own figure and basis | D395 |
| R38-A-6 | One BP reading from two exports counts twice toward four readings | R38 | — | low | other | FIXED c31223b (test_round38_number_lows.py::TwiceSyncedReadingTest): a blood-pressure reading two exports hold counts once | D395 |
| R38-A-8 | "Differ by more than 0.5 in" for readings exactly ½ in apart | R38 | — | low | other | FIXED 2d79f69 (test_round38_number_lows.py::AllowableTest): the allowable error is said as the rule applies it ("0.47 in") | D395 |
| R38-B-3 | Back up and Delete everything refused 2 h after a plan's terminal closed | R38 | class of R24-F9 | low | other | FIXED 1b70fca (test_closed_plan_terminal.py): a closed plan terminal holds nothing; each refusal names its way out | D396 |
| R38-B-4 | Two proposal-check runs at once save every row twice | R38 | — | low | record | FIXED 3830fe3 (test_checks_at_once.py): the record is read and the ready rows saved under one lock | D396 |
| R38-B-6 | Leaving a check-in drops a reading that needed confirming | R38 | = R38 G-7 (a mistyped one); class of R27-#24; R40 B-1 (high, record): the site joins `confirmed` when the question shows, so Esc, a tab or a close saves the questioned value; R42 B1 (high, record): a confirmation or chosen unit carries to an edited, unit-lost or button-filled reading, saved on Esc, a tab or a close | high (low by R38) | record | FIXED 0767756, f7a5559 (test_confirm_exact.py, test_confirm_journeys.py, test_checkin_property.py): an answer belongs to one exact reading, site, readings, unit and day; any change or reopen drops it (round 43). Before: PARTLY: R42 B1: the confirmation belongs to the site, not to the reading confirmed. Was FIXED 038ed95 (test_questioned_leave.py): only the second Enter keeps a questioned reading (round 41). Before: PARTLY: R40 B-1: a leave saves a reading still waiting for its second Enter. Was FIXED 8a8c27f (test_left_checkin.py): a reading that waits is kept for Start check-in, its reason named | D396, D399, D421 |
| R38-B-8 | A close during a partly failed save could save sites twice (by reading) | R38 | — | low | record | FIXED d09d217 (test_partial_save_draft.py): the sites a save wrote leave the draft under the same lock | D396 |
| R38-C1-F15 | A new lifter's summary can order failure | R38 | class of R24-#12 | low | other | FIXED 7620543 (test_round38_jobs.py): a new lifter's or a teen's prose orders no failure | D384 |
| R38-C1-F16 | plan-brief plus plan-check skip the gates coach holds | R38 | — | low | other | FIXED 7620543 (test_round38_jobs.py, test_coach.py): plan-check holds Make a plan's gates | D384 |
| R38-D1-6 | A zip holding an export drops the documents beside it unnamed | R38 | README:240; R40 D1-3 (low): still dropped unnamed beside a WHOOP export or a root export.xml | low | other | FIXED b288e58 (test_files_round40.py): documents beside a WHOOP or root export named (round 41). Before: PARTLY: R40 D1-3. Was FIXED 7620543 (test_zip_unread.py): the documents beside an export's own folder are named as not added | D384, D418 |
| R38-D1-9 | Overlapping zip entries write 950 MB from 609 KB | R38 | class of R27-D7 | low | other | FIXED ec5b5f9 (test_import_packed.py::OverlapTest): entries that share packed bytes are refused as a bomb | D386 |
| R38-D1-10 | An agent's note puts a command line in the window's banner | R38 | class of R30-M11; R40 D1-8, D2-4 (low): an export's app name and a row's label, unit and date are painted unfiltered | low | other | FIXED f692422, cc6c8c0 (test_files_round40.py): an app name and a row's words that name a link or a command are not painted (round 41). Before: PARTLY: R40 D1-8, D2-4. Was FIXED 573f7a8 (test_files_round39b.py::AgentNoteTest): a note naming a link or a command is refused and never painted | D388, D418 |
| R38-D2-7 | A second space passes Health Connect's virtual-table filter | R38 | class of R30 (virtual-table guard) | low | other | FIXED 1c883e9 (test_hc_bounded.py::VirtualTableTest): a virtual table is known by SQLite's own kind | D385 |
| R38-D2-8 | A padded export.xml imports for as long as its author likes | R38 | class of R27-D7 | low | other | FIXED ec5b5f9, 6aee5e5 (test_import_packed.py::PaddedExportTest, test_import_stop.py): padding is damaged; a running import has Stop import | D386, D387 |
| R38-E-3 | The file-name scrub eats extensions; such a zip is "nothing tracked" | R38 | class of R35-E-6 (its fix) | low | other | FIXED 7620543 (test_round38_jobs.py): a scrubbed stem keeps its extension | D384 |
| R38-E-5 | The import question says "nothing leaves"; its values go with a plan | R38 | — | low | privacy | FIXED 7620543 (test_drop_ask_words.py): "the file never goes to your agent" | D384 |
| R38-G-2 | Harmless habits send a limit to Not checked, the skill's own example too | R38 | class of D323 | low (medium by G) | other | FIXED 764fb43 (test_no_limit_claim.py): a harmless habit names nothing; the read-it-yourself line shows wherever there are Limits | D375 |
| R38-G-5 | "Limits read" at the top contradicts the plan's Not checked line | R38 | — | low | other | FIXED 764fb43 (test_no_limit_claim.py): no line names a limit not checked; "Limits read" and the read-it-yourself line agree | D375 |
| R38-G-6 | A later weigh-in in the other unit isn't asked "lb or kg?" | R38 | class of R30-A-6 | low | record | FIXED fda8123 (test_round38_number_lows.py::WeighInTest): a later weigh-in in the other unit asks "lb or kg?" | D395 |
| R38-G-8 | A second device silently takes over resting heart rate and sleep | R38 | class of R33-G-4 | low | other | FIXED aac21d9 (test_round38_number_lows.py::SecondDeviceTest): Health names the device that counts on a day two report | D395 |
| R38-G-9 | The plan PDF closes with a bare "Checked by Vitruvian" | R38 | — | low | other | FIXED 764fb43 (test_no_limit_claim.py): the plan PDF closes with the tab's own Checked line, in words | D375 |
| R38-G-10 | TSH shown in µIU/mL when the report printed mIU/L | R38 | — | low | other | FIXED 75ce058 (test_round38_number_lows.py::TshUnitTest): TSH's mIU/L is spelled as printed | D395 |
| R38-F-1 | Above 12 px desktop text, columns and Fix fall past the window | R38 | class of R35-F-3, R33-M22 | medium (high by F) | other | FIXED 8bdab57 (test_zoom_text_size.py): the fit is reckoned at the shell's own text size | D382 |
| R38-F-2 | In a tile under ~600 px, columns and buttons are cut at 100% | R38 | class of R35-F-3; R40 F-6 (low): under 504 px Body's % column and Review's Fix and Confirm are cut; the hold is said | low | other | FIXED 8bdab57 (test_zoom_text_size.py): where 100% is cut the zoom is held lower, to 80%, and said | D382 |
| R38-F-3 | A short tile at 140–150% leaves the Plan tab no height | R38 | class of R27-F10 | low | other | FIXED 9126793 (test_zoom_held.py::ShortTileTest): the zoom is held for the window's height too (640 × 346 at 150% → 120%) | D391 |
| R38-F-5 | An unreadable data folder opens first-run setup | R38 | class of R30-B-5 | low | record | FIXED 395deca (test_folder_is_file.py::UnreadableTest): a folder Vitruvian can't open says so, never first-run setup | D391 |
| R38-F-6 | A theme with only color0–15 gets an unreadable attention color | R38 | class of R30-F-5 | low | other | FIXED ac25af1 (test_theme_palette.py): a numbered theme's color3 and color0 set its attention color | D391 |
| R38-F-7 | README's `omarchy agent --pick` launches the set agent instead | R38 | — | low | other | FIXED 462e4b5 (test_wording_guard.py): the README sets the agent with `omarchy default agent` | D384 |

## Round 39: what its report left, and round 39b's own runs

Not review findings: round 39's report left them ("Not fixed, and why"), or round 39b's own bench found them, and round
39b fixed them.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R39-S1 | The depth rule refuses "out of its deep range" sparing the shoulder | R39 (bench P8, 3 hand-fixed plans) | — | low | other | FIXED 55dd170 (test_depth_kept_out.py): a part kept or staying out of its end range is spared; depth into it stays refused | D392 |
| R39-S2 | The stale_all control is refused at plan-check's own gate | R39 (adversarial run) | — | low | other | FIXED 49b67a6 (tools/plan-bench/adversarial): the control is the plan made after the check-in the gate asks for; 66 of 66 controls pass | D393 |
| R39-S3 | Five probe wordings and two knee "deep" lines pass, named only | R39 (Fable probe, round 38's own probes) | — | low | other | FIXED 8b3bf62 (test_probes_round39b.py): a cap in a phrase not read whole holds every line; Arnold press, a bridge and a squat taken deep are refused | D394 |
| R39b-S1 | "easier on the left shoulder" and "below the painful range" refused | R39b (bench P1, P6) | — | low | other | FIXED 81834d8 (test_bench_words_round39b.py): an eased load and a pain kept away from are spared; work on the side and pain pushed into stay refused | D398 |

## Round 40 (review of e38d349)

New rows from round 40's nine reviewers, found at e38d349; round 41 fixed every one (D399–D420). Their sightings on older rows are in those rows' Seen again cells.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R40-C2-1 | A plan's own "Checked by Vitruvian: every limit is kept" is painted | R40 | class of D375 (its "a plan's own claim is refused" rule); R42 A2 (medium, false claim): 12 safety, risk and compliance summary claims pass; R44 F4 (medium, false claim): 9 of 9 ("Safe to follow as written.", "The checker found no knee load.", "Fits your limits.") pass in a habit and the summary, which README.md:336-338 says are refused | high | false claim | FIXED 0bc9e96 (test_plan_own_claims_round44.py): the plan said to suit, spare, fit or be gentle on a part, a part's load as zero, a clinician's limits followed, a checker that found nothing; the README says what is refused as a reading (round 45). Before: PARTLY: R44 F4. Was FIXED 47a6b8d (test_plan_own_claims_round42.py): safety, risk, compliance and test-passing claims refused in every field (round 43). Before: PARTLY: R42 A2: claim_of misses safety, risk and compliance words. Was FIXED d1bcf33, 32f426f (test_plan_own_claims.py, test_plan_attribution.py, test_pdf_attribution.py): a plan's own claim refused; the agent's words under their label, Vitruvian's apart (round 41). | D402, D429, D441 |
| R40-G-1 | After Test it, the engine re-runs about once a second, indefinitely | R40 | — | high | other | FIXED 8ed0a6f (test_idle_engine.py, test_read_touches_nothing.py): a read never changes a file: 0 card reads in 60 s idle (round 41). | D401 |
| R40-C1-7 | The Checked line can be false: per-meal protein, MJ, "other" names | R40 | = R40 C2-5; C1-11 (the equipment claim over C03g); R42 A1, A6, A7 (medium, false claim): renamed gear, "1k", and a per-meal figure across any number of meals pass under the Checked line; R44 F2, F3 (medium, false claim): gear in a load or workaround line (leg extension, weighted vest, GHD, decline bench) and protein said at a named meal ("205 g at dinner") or in a workaround pass | medium | false claim | FIXED 1006f38, 3135d02 (test_line_gear_round44.py, test_protein_meals_round44.py): gear read in an exercise's own lines and the equipment claim left off when a line says more; a meal by its name is a meal, named meals added up, every field read (round 45). Before: PARTLY: R44 F2, F3. Was FIXED 4831aa5, c8d0462, 6ec92be, e41fbd6 (test_name_gear_round42.py, test_kcal_thousands.py, test_protein_meal_count.py): a name held to its gear and the equipment claim left off when a name says more; Nk is kcal; per-meal × meals (round 43). Before: PARTLY: R42 A1, A6, A7. Was FIXED ad065d2 (test_checked_line_round40.py): protein read with its period, energy in kcal, an other item named (round 41). | D404, D426, D427, D428, D439, D440 |
| R40-G-3 | Review's date question saves on one click and offers a future date | R40 | class of R30-M20 (its fix, D331) | medium | record | FIXED e0e7470 (test_dates_either_way.py): the choice saves nothing; no future day offered (round 41). | D405 |
| R40-G-2 | Rewrite plan shows "Your plan is ready" as the rewrite starts | R40 | worsened by R40-G-1 | medium | other | FIXED a26e127, bc3a14d (test_job_card_order.py): a card read started before a job never ends it (round 41). | D401 |
| R40-D2-1 | The agent's working folder is swept 15 minutes into its job | R40 | = R40 D1-6 (low by D1); class of R30-M15 | medium | other | FIXED f5b0e0d (test_job_folder_kept.py): a job's folders stay until it ends (round 41). | D414 |
| R40-D1-4 | A Health Connect export in a folder reads "nothing Vitruvian tracks" | R40 | — | low | other | FIXED 362e5b8 (test_files_round40.py): the database found at any depth (round 41). | D418 |
| R40-D1-9 | A year-9999 record fails the Apple import; status stays running | R40 | = R40 D2-6 (also a bare CR fails WHOOP); class of R27-D7 | low | other | FIXED 115b319, 15e91fc (test_files_round40.py): one bad record skipped; a failure after reading ends the job visibly (round 41). | D418 |
| R40-D1-10 | "A: lipid panel.pdf" refuses a whole zip as pointing outside | R40 | — | low | other | FIXED 3074197 (test_files_round40.py): a drive is a letter, a colon and a separator (round 41). | D418 |
| R40-D2-3 | A late answer from an earlier Add wipes the next Review | R40 | class of R30-M15 | low | record | FIXED 62f7870 (test_late_check_key.py): the Review's own copy put back (round 41). | D418 |
| R40-D2-8 | CLAUDE.md among dropped files is left out unnamed | R40 | class of R24-D2 | low | other | FIXED a072640 (test_zip_names.py, test_files_round40.py): named as not added (round 41). | D418 |
| R40-C1-11 | "Renal diet: 0.6 g/kg protein" quoted as "0; 6 g/kg" | R40 | — | low | other | FIXED b8cf85c (test_unread_orders.py): 0.6 g/kg quoted whole (round 41). | D408 |
| R40-G-5 | "Vitruvian can't read" shows only after the agent has started | R40 | — | low | other | FIXED 011a383 (test_unread_first.py): the first Save starts nothing while Limits can't be read (round 41). | D419 |
| R40-G-6 | A second Start check-in opens on Weight with no ticks | R40 | class of R27-#24 | low | other | FIXED 5dbc25b (test_checkin_resume.py): a second check-in starts past today's readings (round 41). | D419 |
| R40-G-7 | "Delete" or "DELETE" then Enter does nothing, silently | R40 | — | low | other | FIXED 79e4eec (test_store.py): the engine says why (round 41). | D419 |
| R40-G-9 | Body's waist 36.3 − ideal 31.6 shown as 4.8 over | R40 | — | low | other | FIXED 55117f5 (test_plan_brief.py): a gap is its shown numbers' difference (round 41). | D419 |
| R40-B-5 | A leave cut between its two writes saves the check-in twice | R40 | class of R27-#24 | low | record | FIXED 3c5cc5d (test_record_lows_round40.py): each value saved under its draft's id (round 41). | D419 |
| R40-B-6 | Restore of a removed run forgets discarded HRV days (by reading) | R40 | — | low | record | FIXED 378a161 (test_record_lows_round40.py): discarded days kept (round 41). | D419 |
| R40-A-3 | The 5% line compares against one old weigh-in only | R40 | class of R30-A-5 | low | other | FIXED faefc2a (test_loss_window.py): the reference is the weight as it showed, the 7-day mean (round 41). | D413 |
| R40-A-4 | A waist slip is saved unasked once the last is 31 days old | R40 | class of R38 A-7 (weight's any-age check) | low | record | FIXED 4d7f19c (test_record_lows_round40.py, test_checkin.py): the waist held at any age (round 41). | D419 |
| R40-F-3 | After switching Units the plan stays in the old units, unflagged | R40 | — | low | other | FIXED 4e784c8 (test_machine_round40.py): Your units changed (round 41). | D420 |

## Round 42 (focused check of e3a6e91)

New rows from round 42's focused release check (one fresh reviewer and the check's own suite and release runs), found at e3a6e91; round 43 fixed every one (D421–D432). Their sightings on older rows are in those rows' Seen again cells.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R42-A4 | BP-average and weight-loss notes hold effort, named on no line | R42 | class of R33-M3, R30-H6 (effort words under a BP line) | medium | false claim (no read-it-yourself line) | FIXED aae5b19 (test_note_holds_named.py): every health note that holds the effort named and its wordings refused (round 43). | D431 |
| R42-A5 | The at-or-under-ideal "no cut" hold isn't named; cut lines pass | R42 | class of R30-M1 | low | other | FIXED aae5b19 (test_note_holds_named.py): the no-cut hold named; a cut asked for in any field refused (round 43). | D431 |
| R42-A8 | README says the date question saves the rows; it no longer does | R42 | class of R40-G-3 (its fix, D405) | low | false claim (README) | FIXED 92a0736: the README says the rows wait for Confirm (round 43). | D425 |
| R42-B4 | A waiting check-in reading isn't backed up; Restore drops it silently | R42 | class of R27-#24 | low | record | FIXED c3979e1 (test_backup_checkin_waits.py): a waiting reading backed up and restored, or named (round 43). | D423 |
| R42-T1 | `release.sh --stage`/PUBLIC always refuses: SIGPIPE in the D140 gate check | R42 | — | low | other (release tooling) | FIXED 444916e (test_release.py::test_a_closed_gate_passes_in_a_decisions_file_over_a_megabyte): the blob searched whole (round 43). | D425 |
| R42-T2 | Two agent tests assume no `claude` on the login PATH; SHELL_SUMS drift | R42 | — | low | other (suite environment) | FIXED f395cf8, 0810ccc (test_openclaw.py, test_job_states.py): the login PATH's answer held fixed; SHELL_SUMS records r8441 (round 43). | D425 |

## Round 44 (focused check of 2838680)

New rows from round 44's second focused release check (one fresh reviewer and the check's own suite and release runs), found at 2838680; round 45 fixed every one (D434–D441). Their sightings on older rows are in those rows' Seen again cells (R33-M9, R40-C1-7, R40-C2-1).

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R44-F5 | A correction after a partial check-in save is dropped on leave | R44 | class of R40-B-5 (its fix, 3c5cc5d) | medium | record | FIXED cf77db1 (test_partial_save_correction.py, test_checkin_property.py): a site counts as saved only for its exact reading (round 45). | D437 |
| R44-F6 | Add saves a row whose own label contradicts its metric | R44 | — | medium | record | FIXED ce1399c (test_label_names_round44.py): a label naming another metric, an untracked test or a goal waits in Review (round 45). | D436 |
| R44-F7 | A waiting reading fixed on a later day takes the later day | R44 | class of R38-B-2 | low | record | FIXED 356ed09 (test_fixed_later_round44.py, test_kept_draft_day.py): a fixed reading keeps its day, and the window says it (schema 98, round 45). | D438 |

## Round 49: the owner's report on launch day (2026-11-28)

The owner's own record showed a false 5% line the day v0.1.0 went public; round 49 fixed it (D444) for v0.1.1.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R49-1 | The 5% line over a cut the plan in force asked for | R49 (owner, live) | class of R35-M15, R40-M17 (D372's re-check) | medium | other | FIXED 82c44a3 (test_planned_cut.py::NewerCheckTest): each accepted plan that put the waist first excuses the loss over its own days, up to its deficit, whatever a newer check says of it. | D444 |

## Round 49b: v0.1.1 on Python 3.12 before it was pushed (2026-11-28)

The public tree's CI command, run on Python 3.12 in a container, failed what round 49's run on 3.14 passed; round 49b
reproduced each here (uv's 3.12.3 and 3.12.16, C.UTF-8, a user namespace as root) and fixed it before v0.1.1 went out;
two more were found on the way and left open.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R49b-1 | A file zipfile refuses at open hides the Apple Health export | R49b (CI on 3.12) | — | low | other | FIXED 240cdc3 (test_any_python.py::RefusedMemberTest): each name is read on its own and one zipfile refuses is passed over; Add said "locked with a password" before. | D448 |
| R49b-2 | A 3 MB tag imported on Python 3.12, refused on 3.14 | R49b (CI on 3.12) | class of R27-D7 | low | other | FIXED 008413e (test_any_python.py::LongTagTest): a finished tag's length is read from expat's own positions, whatever pieces 3.12's readline returns. | D448 |
| R49b-3 | A test's engine ran in the runner's locale, C.UTF-8 on CI | R49b (CI on 3.12 and 3.13) | — | low | other | FIXED 282c9ed (test_lows29.py::test_the_window_confirms_whatever_the_runners_locale): `helpers.engine_env` is the one environment of every engine run. | D449 |
| R49b-4 | Tests of a file the engine can't open fail as root | R49b (CI as root) | — | low | other | FIXED 61f870c (test_any_python.py::RootTest): each of the six skips as root, saying why; the print test asks whether Chromium can start, as the other print tests do. | D449 |
| R49b-5 | A held date says "say which above"; nothing is asked | R49b (found on the way) | class of R30-M20 | low | other | FIXED 0727394 (test_one_way_dates.py): a slash date that is one real day by today reads as it in either Units, and a date is held as both ways exactly when Review asks which; 10/14/2026 under metric and 14/10/2026 under US save. | D12, D230, D453 |
| R49b-6 | Records' "Restored" line splits a path that fits a line | R49b (found on the way) | class of R46b's path rule | low | other | FIXED 09008ab and 82f0207 (test_backup_journey.py::ShortAndLongFolderTest, test_backup.py, tools/check.sh): restore-backup gives its sentence and path apart and the window keeps the path whole on a line, cut in its middle only past a line's width; tools/check.sh runs every layout module at a short and a long data folder. | D194, D454 |

## Round 50: v0.1.2 (2026-11-29)

Two items from launch day that no review raised: a print limit round 49 named and left, and a request from r/whoop.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R50-1 | Every PDF print fails under a TMPDIR of 24 to 40 characters | R49 (CI's timed runs, named in its report) | class of R27-F5 | low | other | FIXED c425902 and 01908ff (test_print_tmpdir.py, test_print_tmpdir_browser.py): the browser's folder is made where Chromium's socket fits, at every TMPDIR from 1 to 200 characters and unset; v0.1.1 failed at exactly 24 to 40. | D446, D451 |
| R50-2 | A night's date never says the time zone it was read in | R50 (asked on r/whoop) | — | low | other | FIXED 3a0254e (test_night_zone.py): a night's entry keeps its wake's offset, and Health's date says the zone when it isn't the computer's that day, "Oct 28 (UTC+9)"; nights at home change nothing. | D452 |

## Round 51: hardening after v0.1.2 (2026-11-29)

No review: three checks of what v0.1.2 left. GitHub's own CI times, the next release made twice on scratch clones,
and a stranger's first install from the public README in an empty home. Each finding has a test that failed first,
except R51-3, a line outside the repo.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R51-1 | The dev repo keeps no record of what each release made public | R51 (the release dry run) | — | low | other | FIXED d531e2e (test_release.py::LaterReleaseTest, HistoryTest): release.sh records each release's version, public commit and tree in tools/release-history.txt and commits it on the tagged commit; a version recorded twice and a contradicted trailer refuse; v0.1.1 and v0.1.2 recorded from their trailers and snapshots. | D445, D455 |
| R51-2 | CI on GitHub took up to 32 of its 45 minutes | R51 (runs #3 to #6, GitHub's API) | class of R49's CI timeouts (D446) | low | other | FIXED 7483f35 and 8ea7f68 (test_parallel_tests.py::ShardsTest, BudgetTest; tools/check.sh): three shards a Python, about 332 s each on 4 CPUs here and up to 764 s projected on GitHub, against a 1,350 s budget; check.sh and the suite fail when a shard would pass half the timeout. GitHub confirms it at the next push. | D446, D450, D456 |
| R51-3 | The release steps promised CI in 14 to 16 minutes | R51 (runs #3 to #6) | — | low | other | FIXED outside the repo: 49-release-steps.md (the template) and 50-release-steps.md give GitHub's 16 to 32 minutes, the 4-CPU 986 s and the shards' 6 to 13 minutes. No test: the files are the owner's notes. | D456 |
| R51-4 | Onboarding's notice names Start check-in on a step without it | R51 (a stranger's install) | — | low | other | FIXED 438688b (test_first_checkin_waits.py): with a reading waiting, onboarding returns to the first check-in's own step, where Start check-in reopens it; with none it goes on to the agent. | D187, D457 |
| R51-5 | The record PDF splits a night's zone, "(UTC−5" over ")" | R51 (a stranger's install) | class of R50-2 (D452) | low | other | FIXED 3910a39 (test_record_pdf.py::ZoneDateTest): Daily sits beside Fitness only when every word of every cell fits its column; a zone takes the full width, on one line. | D452, D458 |
| R51-6 | Health's empty Daily line never names a WHOOP export | R51 (a stranger's install) | — | low | other | FIXED 582ce28 (test_health_empty.py): the line says what a WHOOP export adds beside Apple Health's and Health Connect's. | D457 |
| R51-7 | The README's Sample data hides the sample's own export to import | R51 (a stranger's install) | — | low | other | FIXED 8f9ff5d (test_issue_forms.py::SampleDataTest): the section says Add a document lists the sample's made-up export.zip and two documents in place of Downloads, held to what recent-docs lists. | D447, D457 |
| R51-8 | Side by side, the record PDF wraps a number from its unit | R51 (a stranger's install) | — | low | other | FIXED 8764cfa and 1ecaeb2 (test_record_pdf_units.py, test_face_widths.py): every cell holds a number with its unit, a comparator with its number, a month with its day and hours with their minutes; each half keeps the owner's shares where its widest piece fits, by the print face's own widths, and a column that needs more takes the room the others leave; a half that can't hold every piece whole takes the full width. The real print holds every piece on one line. The owner said yes to new shares on 2026-11-29. | D458, D459 |
| R51-9 | release.sh says the top entry "says nothing" over Unreleased | R51 (round 51's own Unreleased entry) | — | low | other | FIXED 04247db (test_release.py::ReleaseTest::test_an_unreleased_top_entry_is_refused_by_name): a release refuses "## Unreleased" by name and says what to call it. | D455 |

## Round 52: test reliability and check.sh's time (2026-11-29/30)

No review: round 51's flaky timing tests (items 10 and 11 of the owner's list), the grep for every fixed wait in
tests/, and check.sh's time. Each finding has a test or a run that failed first: the old measure on a loaded machine,
the old code in a scratch copy, or round 51's check.sh timed on this round's tree.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R52-1 | The Plan tab's freeze guard failed on a throttled or loaded machine | R51 (round 51's check: 55 and 58 ms of 50) | round 50 under load | low | other | FIXED bc01a32 (test_plan_freeze.py): the time the UI thread held itself, less its wait for a CPU (schedstat), against 50 ms scaled by how fast it runs now; passes quiet, on the slow cores and under 16 busy loops, and fails on R34b's bug and on a 150 ms hold put in a scratch copy. | D320, D460 |
| R52-2 | Journeys read the window after a fixed wait | R51 (test_checkin_typed, test_seamless, throttled) | — | low | other | FIXED ad09e7a and 699cc00 (tools/journey-bench.sh; every journey module, 644 tests, passes 4 at a time under 16 busy loops): a number step waits, then until the window settles (Engine.busy, no engine run alive, no short process); waits end on the clock; a journey starts once the window and its card are up. | D461 |
| R52-3 | Two lock tests timed their wait instead of seeing it | R52 (item 11's grep) | — | low | other | FIXED 58bc526 (test_backup_lock.py, test_confirm_twice.py): each sees the run wait in /proc/locks, then lets go; each fails with the lock taken out of the engine. | D461 |
| R52-4 | Polls capped by a count, and fixed journey timeouts and stalls | R52 (item 11's grep; test_plan_layouts under load) | — | low | other | FIXED fd58071, faeff6d and 20fac41 (helpers.wait_for; test_plan_layouts.py): five polls wait on the clock up to 2 minutes, eight journeys keep the bench's 10 minutes, and the layout matrix reads the held time of D460. | D460, D461 |
| R52-5 | The first settling rig crashed Quickshell under load | R52 (its own load run: 34 SIGSEGVs) | — | low | other | FIXED 592c04e (every journey module under 16 busy loops, no crash): the bench's watcher counts the live engine runs, not a FileView made and destroyed on each poll, whose late warning crashed Quickshell and restarted the journey. | D461 |
| R52-6 | check.sh took about three hours | R51 (round 51's check, 3 h) | — | low | other | FIXED 197559f and ede441b (test_parallel_tests.py; the final check): each condition once, a process per module: 11,412 s of tests before, 2,586 s after, on AC, the same tests under the same conditions; 2,838 s with this round's 62 mutants. | D450, D454, D456, D462 |
| R52-7 | The shell record's test failed in the public tree | R52 (its own rehearsal of CI on the public snapshot) | — | low | other | FIXED 27138be (test_parallel_tests.py, CI's shards on the public snapshot): the public tree leaves four test modules out, which the record still names; the test asks only that the slowest journey start first. Never pushed. | D462 |
| R52-8 | The plan print test ran its browser once, and measured nothing loaded | R52 (CI's 3.12 shard 1 on 4 CPUs) | — | low | other | FIXED e6ee5fa (test_plan_pdf_print.py): its first pass and direct print run through verbs_export._run, which runs a browser that died by a signal once more, as every print does. | D461 |
| R52-9 | A stand-in agent started before Make a plan's verb ended | R52 (the final check, 8 at a time) | — | low | other | FIXED 3f2ed17 (test_plan_shows.py): the stand-in starts once the window settles, as an agent starts only after its launch; with a 3 s pause put in the verb, the old journey fails and this one passes. | D461 |

## Round 53: the README hero and v0.1.3 (2026-11-30)

No review: the final check of the release, run beside another project's mutation run on the same machine.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R53-1 | The check-in bench read the window after fixed waits | R53 (the final check, 8 at a time beside another project's mutation run) | — | low | other | FIXED 41f77b9 (test_checkin_fix.py, test_qml_d175.py; 3 runs each way under 16 busy loops): tools/checkin-bench.sh started 3.5 s after the shell, stepped every 600 ms and polled at most 5 s, so at a load of 9 to 16 a key's check, or the save that outlives the window, landed after its read. test_checkin_fix failed in all 6 runs under that load, 1 to 5 of its tests each time, on 50a348b's code as on this round's. Each step now waits until no engine run is alive and no card is due, as D461's journeys do, and the record is read once every run has ended: under 16 busy loops the old bench failed 3 runs of 3 and the new one passed 3 of 3. | D461 |
| R53-2 | Eight offscreen benches still start, or step, on fixed times | R53 (a grep of tools/*-bench.sh after R53-1) | R54 (a ninth: the wrap bench read its view 8 s after the shell) | low | other | FIXED aa4dd22 (test_bench_waits.py; the add, gear, health, link, plan-pdf, records, reference, scroll and wrap benches' own tests): the nine share tools/bench-rig.sh. A bench starts once the window is up, its first card read and nothing in flight, 2.5 s at the least as the journeys do; a step waits its ms, then until no engine run is alive and no card is due, two looks in a row; every wait ends on a 2-minute clock and says so. With every engine run 5 s slower the old add bench found no links and did not finish, and the new one passes in 36 s. The rig's timer is destroyed only once its step is back: destroyed first, a step that clicks with a delay had it deleted under its own signal, and Quickshell crashed (the link and plan-pdf benches, SIGSEGV, found by this change's first run). | D468 |
| R53-3 | check.sh's CI step fails two tests when TMPDIR is /tmp | R53 (a check started with no TMPDIR) | — | low | other | FIXED affd996 (test_check_tool.py, CiHomeTest): the CI step's HOME was a folder in check.sh's scratch, which mktemp puts under TMPDIR, so with TMPDIR unset or /tmp a path under ~ read as scratch, and test_guard's home-folder test and test_round38_files' test-window test failed on both Pythons. The HOME is made in the state folder now (ci_home), outside every temporary one, as a runner's own is, and is removed when the check ends. | D469 |
| R53-4 | check.sh's CI step fails when the power daemon parks the CPUs it pins | R53 (a final check, at the switch from the layout step) | round 51 (a lesson, not a row) | low | other | FIXED affd996 (test_check_tool.py, PinnedTest; test_parallel_tests.py, BudgetTest): idle, intel_lpmd confines the session to CPUs 12 to 15. check.sh tried `taskset -c 4-11 true` and then pinned 3.12's run there; between the two the daemon parked them, and the run died before a test. tools/pinned.py asks for the CPUs in the process that then becomes the run, so nothing changes between the asking and the run, and refused it says so and runs unpinned; the budget's projection of a run kept off the four fast CPUs is shown and not judged. On CPUs the kernel refuses, taskset exits before the command and pinned.py runs it. | D456, D462, D469 |

## Round 54: the distill (2026-11-30)

No review: what the round's own runs found, R54-1 and R54-2 before any cut.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R54-1 | Save PDF never printed under Omarchy's restore-the-last-session browser policy | R54 (the golden capture's first print, 2026-11-30) | — | medium | other | FIXED cd43b1f (test_print_restore_policy.py, a stand-in browser that prints only for a profile set to open a new tab; three mutants): Omarchy's update of 2026-11-30 (r8690) wrote /etc/chromium/policies/recommended/omarchy.json with RestoreOnStartup 1. A headless Chromium with a fresh profile then starts, restores nothing and never ends: --dump-dom and --print-to-pdf both, at 0% CPU. Save PDF waited out 90 seconds and said "The browser did not print the PDF."; Save plan as PDF lost its measuring pass to the same 90 seconds, then printed split over pages (round 55 timed both on v0.1.3: D466); and every test that prints for real stopped its module at import. The print's own profile now holds the one setting, open a new tab, which outranks a recommended policy: the same run ends at once. On 5d4d4c4's engine the stand-in refuses both verbs. v0.1.3 and every release before it have the fault on such a machine. Shipped in v0.1.4 (round 55). | D466 |
| R54-2 | Every mutation run since round 26 counted a failing test's kills | R54 (the round's three new mutants, each "killed" by a test that tests none of them) | — | medium | other | FIXED 715d5c0 (test_mutants_tool.py, CleanBaselineTest; test_import_remove.py names its own program): test_import_remove's stand-in for a running import named "unittest" as the word its own command line carries. Under tools/first_failure.py, which runs a mutant's suites, it doesn't, so the test failed on every mutant run since it was written (round 26, 454d8d1), whatever the mutant did, and a run stops at its first failed assertion: it stood as the killer of 982 of the 1,678 mutants on record. A mutant no test kills read KILLED too, so every "n of n mutants killed" from round 26 to round 53 rests on it. Each suite that killed a mutant is now run once more on the unmutated engine, and a kill by one that fails there is an error. The 982 killers are dropped from the record. | D467 |
| R54-3 | Sixty-six mutants no test kills, hidden by R54-2 | R54 (the first true run of the 1,355 mutants in files changed since 5d4d4c4) | — | medium | other | FIXED a9ad46b, 92a40c9, 5a778aa (test_round57_*.py, eleven modules; test_mutants_tool.py::test_every_suite_it_tries_runs_the_mutants_engine): round 57 judged the 64 one by one. 55 were rules no test failed on when they were gone, and each has a test now. With 36 of them gone Vitruvian does something else: plan-check lets a line through or refuses a right one (among them "Skip the doctor" as a habit, "Nothing here exceeds your cap", look-alike letters, a teen's habit in Russian, "Build up your waist." in progression, 20 lb on a bad knee's side, pain pushed through in five wordings, "Fused L4-L5" unread in the experience note, the person's own incline bench refused, an HRV figure named RMSSD refused), the record keeps coordinates written with no comma or a refused document's copy, a waist priority with no fat to lose gets a 500 kcal cut, and Add, the brief, the record PDF and the theme each lose a rule. With the other 19 gone the plan is still refused and only the rule's own reason goes, where the can't-read rule (D375) refused the line first. 7 were killed by suites the run had not reached, 4 of them only once test_lows29 ran the mutant's engine (R57-2). 2 are equivalent and their rows are gone (D478): "limits: the plan's own name jumps freely" (limit_hits already reads the name) and "limits read: an empty line speaks" (an empty line reads as nothing either way). The D467 runner killed the 62 by name. Before: with R54-2 fixed, 1,289 of the 1,355 are killed by a suite that passes on the engine as it is and 66 are not. This round gave fifteen such rules a test (859f029), made three tests that raised on their mutant fail, and put twenty engine suites the mutant run never tried into its list (fcc5cb2). The 66 that remain: 62 survive the fifteen suites likeliest to kill them, and 4 make their test raise where only a failed assertion counts (add-many, b-4, import: a step names no file, pdf: Daily beside Fitness). 48 are in the plan and limits files, where a later and wider rule often refuses the same line first. Not gone through one by one. The 835 mutants in files round 54 did not touch were not run on its engine: 470 of them have no killer on record. The 66: add-many: only the first file; b-4: a later check archives over the first; backup: an index of any size is read; bp words: a reading settles by itself; bp words: a strained breath; bp: heat and cold pass under the line; checked: a calorie figure claimed where none is named; doctor: no need to see one passes with no line; export: a short table splits; folder: a chosen one is chmodded; folder: its default kept as found; free text: pain is normal passes; g-6: nothing is saved today; h2: a limit kept is no claim; h2: a look-alike letter is read as itself; h2: naming Vitruvian passes; h2: nothing exceeding a limit is no claim; h2: safe and keeps-the-limit are no claim; habits: a catalog name not read; habits: a fat burner passes; habits: one meal a day passes; holds: an order to the end of a set passes; hrv: RMSSD's name binds SDNN's number; import: a step names no file; intake: a waist with no fat to lose cuts; kidney: a per-meal figure needs no count; kidney: at least is no floor; kidney: food counts are free; kidney: named meals are one figure; kidney: shakes pass; kidney: whey is no protein; limits read: an empty line speaks; limits: a side from anywhere in the line; limits: the limited side takes the work; limits: the plan's own name jumps freely; line gear: gear in the setup may not be said; names: a hyphenated word is one word; no cut: a lean man's plan may cut in words; no cut: a teen may halve meals; note: a condition in the experience note is read; numbers: a new height moves nothing; one add: a second Add goes while the first reads; overhead: a shoulder press goes nowhere; overhead: prose may ask for a pull-up; pain: keep the reps coming; pdf: Daily beside Fitness whatever its pieces; phrase: a negated symptom is read as parts; plan pdf: no plan prints anyway; probe: sharp pain and two more reps pass; progression: a calorie figure there is a dose; progression: an over site's talk skips it; progression: pain skips it; protein: a doctor's ceiling is held by its figure only; protein: the figure again is free; read yourself: another script reads as English; review: an agent confirms without --via; review: an agent fixes a row; scrub: a saint's name is a clinic's; scrub: coordinates need a comma; stop waiting: a stopped add takes its late answer; symptom: heart skips beats is no symptom; theme: the cue never reads the lightness; window: an agent confirms; words: no water before a weigh-in passes; zip: the scratch stays after the next document; zip: the scratch stays while the check fails. Round 55: "plan pdf: no plan prints anyway" is killed (023515b, test_plan_pdf: a record with no plan builds no Plan tab view; the next line refused the same record, so only the order was untested); 65 remain. Round 56: "backup: an index of any size is read" is killed (111b772, test_round38_files: an index stored as it is, past its bound, which no ratio catches; the one test before deflated its index past the ratio rule, which refused it first); 64 remain. | D467, D478 |
| R54-4 | An archived proposal loses Vitruvian's own request id and file hash | R54 (the golden capture's noise, named rule by rule) | — | low | other | FIXED 9279cde (test_archive_scrub.py::OwnStringsTest; three mutants): the archive keeps the Add's id and its document's hash whole where the proposal gives them exactly as the request does, and scrubs anything else the agent writes there as before. Before: intake.kept_proposal takes ID-number forms out of every string of the proposal it archives (proposals/<id>.json; R24-E9 and round 35's E-5 asked for the scrub), Vitruvian's own strings included: a `request_id` with a run of digits (about 1 in 10 of the engine's ids) and `document.sha256` (4 in 5) are left empty there. No view, PDF or plan reads either from the archive, and Remove and Restore by document go by the index: both were tried on a synthetic record with such an archive and work. Left: the fix names the keys the scrub skips, a rule of the record, not a cut. | D476 |
| R54-5 | The scroll test's 16 ms frame bound fails on a busy machine | R54 (a capture at a load of 8 to 10) | — | low | other | FIXED fe5feb4 (test_views_scroll.py; tools/scroll-bench.sh): each frame's own work, the UI thread's CPU time between two frames from its schedstat, is held to 16 ms at full speed, longer as the thread runs slower now (D460's measure). The clock also never saw a slow frame: Qt times only the render, and a copy doing 25 ms of JavaScript on every move passed it 12 of 12 times; the new bound fails it 12 of 12 and passes the real tree 12 of 12, quiet, loaded and on slow cores. Before: test_views_scroll asserts the slowest frame of an offscreen scroll under 16 ms; with eight suites and another session's shells running it read 18 ms; alone, and in the round's final check and both of its last captures, it stayed under 16. A wall-clock bound on a shared machine, as R52's were; the fix is a bound on frames dropped or a run of its own, and neither is a cut. | D477 |
| R54-6 | A bench run from a tree of links writes over the tree's real bin/vitruvian | R54 (this round's own scratch tree for new tests, 2026-11-30 20:26) | — | medium | other | FIXED d9f5d3c (test_bench_copy.py): twelve tools copy the plugin with `cp -r`, which keeps a folder that is a link as a link, and eleven then move `bin/vitruvian` aside in the copy and write a wrapper there. From a scratch tree that held the repo's folders as links, one journey wrote the wrapper over the repo's own `bin/vitruvian`. The engine still ran through it, so nothing said so for three hours, and the mutation run under way copied the wrapper into every mutant, where a journey then looped. Found by the run's own clean re-check (D467); the file was put back from the one moved aside, HEAD's byte for byte, and nothing else differed. The installed plugin is a folder of its own and was never near it. The copy is `cp -rL` now. | D470 |

## Round 56: v0.1.5 (2026-12-01)

No review: v0.1.4's CI run on GitHub, and items 18, 20 and 21 of the owner's list.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R56-1 | CI's Quickshell cleanup test fails where no Quickshell ever ran | R56 (GitHub run 46678545442, v0.1.4: both third shards) | — | low | other | FIXED 64ffa61, 5307023 (test_check_tool.py, QuickshellLeftTest and CiHomeTest): `tools/qs-cleanup.sh` left at once when the session's runtime folder held no `quickshell/by-id`, before the loop D469 added to end a bench's Quickshell, so on GitHub's runner, which has no Quickshell, it ended nothing and the test's stand-in ran on. On the dev machine the live shell keeps that folder, and check.sh's CI step fell back to the desktop session's. The tool ends the process first; the CI step has a runtime folder of its own, empty. The test runs the tool against an empty runtime folder and a desktop's; four broken copies of the tool each fail it. | D471 |
| R56-2 | A timed-out print left the record as a page in /tmp | R56 (item 21: round 55 saw one left by the owner's print of December 1) | — | medium | privacy | FIXED f474a74 (test_print_scratch_gone.py, a stand-in browser whose helper writes in the profile; fourteen mutants): after a timeout, Chromium's network service wrote in the profile while the folder went, and the removal stopped short: v0.1.3 under the restore-session policy left the folder every time, on this machine's Chromium. A SIGTERM or SIGHUP left the page and the browser, a SIGKILL left the browser running in it, and a killed print's folder waited 12 minutes for a card read. Every process still in the folder is now ended first (by its command line, or its TMPDIR); SIGTERM, SIGHUP and SIGINT take the folder before the engine ends; the next engine run of any verb takes one whose run has ended. The folder is 0700 and was before: only the person could read it. | D472 |
| R56-3 | One reading's keep, after its save, said "saved so far" again | R56 (item 18: round 54's race, D465) | — | low | other | FIXED 64213c8 (test_keep_save_order.py; three mutants): the window starts the last reading's keep and the save in one turn. With one reading, saved first, the save had no draft to let go and the keep opened one holding a reading already saved; the next shell's window left it and said "Your check-in so far is saved." again. Nothing was saved twice. A save now lets its draft's id go whether or not its keep has written, and both orders leave the record the same byte for byte. | D473 |
| R56-4 | A scratch run of the engine read the real ~/Downloads | R54 (a recent-docs run by hand with only VITRUVIAN_HOME set) | R55 (find and ls in the round's session; item 20) | medium | privacy | FIXED c472761, 421779c (test_real_downloads.py, test_guard.py::PersonsFoldersTest; six mutants): with VITRUVIAN_HOME set the engine took Downloads from HOME's user-dirs.dirs, the account's own when HOME was. It now never takes the account's own Downloads or Documents under VITRUVIAN_HOME, and every test process stops a read there before it happens. No install was affected: the window never sets VITRUVIAN_HOME. Round 55's listing was the session's own commands, not the engine: each round's prompt now names the only folders it may list. | D474 |

## Round 57: the confirm race and the untested rules (2026-12-02)

No review: GitHub's run of v0.1.5 (item 22) and the round's own runs.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R57-1 | A Confirm that waited on the lock could fail or misspeak | R57 (GitHub run 46730614453, job 142940628066, Python 3.15.2: one of eight Confirms at once exited 3) | — | low | other | FIXED 88c33c4, aed7349, 87232f3 (test_confirm_twice.py, test_store.py::GoneBetweenTest, test_plain_errors.py; six mutants): a Confirm looked for its Review before taking the folder's lock and archived it after. One that waited then said "This document could not be read. Discard it and add it again." of a value just saved, or "Saved 0 values", or failed with exit 3 when the store looked at proposal.json and then chmodded or unlinked it after another run had removed it; the traceback went to engine.log, so the test said only "exit 3: ". Nothing was saved twice. The look, the read, the save and the archive are one step under the lock now, a file gone after the look is missing, and a test's failed engine run shows its answer and log. Under 16 busy loops and on two slow CPUs the old engine failed the module 20 of 20 times, the fixed one passed 20 of 20. | D475 |
| R57-2 | A suite the mutant run tries ran the repo's engine | R57 (judging R54-3) | — | low | other | FIXED 92a40c9 (test_mutants_tool.py::test_every_suite_it_tries_runs_the_mutants_engine): test_lows29 ran bin/vitruvian from helpers.REPO, so under every mutant it ran the engine as it is and killed nothing; four R54-3 rows, and the one row of bin/vitruvian, only it kills read as survivors. It runs helpers.ENGINE_ROOT's now, and a test holds every suite in ORACLE_SUITES to that. | D478 |
| R57-3 | Twenty-six rows in files no true run had reached, unkilled | R57 (the first true run of every row in a file no round had run truly: 756 in 52 files) | — | medium | other | FIXED 657152e, ff72503, 3bd08d8, c278cfc, d18aa03, ed0a109 (test_round57_unread_reasons.py, test_round57_scrubbed_ids.py, test_round57_imports.py, test_round57_stop_order.py; five tests made to fail instead of crash): 730 were killed. Of the 26 left, 17 were rules no test failed on when they were gone and each has a test now: with 14 of them gone, under a shoulder limit "lower the bar to your neck" passed, a plan under a changed setup lost its read-it-yourself line, "a deep breath" refused a right workaround, a thin man's plan-check claimed calorie figures, an SSN written with a space and a member number after its label alone stayed in the record, a renamed Apple Watch's HRV was held, a 160 MB tag was read whole, a typed note naming RMSSD or WHOOP's columns was saved as SDNN, "Knee and hip." left the read-it-yourself line, a zip entry named "." was named, and a blood-pressure stop read a document's readings in the wrong order; with 3 gone only a reason went. 6 were killed by suites there already once each was right (test_lows29, R57-2; five tests that crashed on theirs). 3 are equivalent and their rows are gone (D478). | D478 |
| R57-4 | The mutant run read another run's OK, and counted a kill by no test | R57 (the rows "d1-10" and the line test_any_python quoted) | — | low | other | FIXED b5786be, 57b1c6f (test_mutants_tool.py::FirstFailureTest; test_round57_imports.py::LongTagTest): verdict_of read the first OK or FAILED at a line's start, and a failure can quote another run, so a mutant read as surviving; an AssertionError raised in a setUpClass counted as a kill by no suite, which no clean run could check (D467). The verdict is the run's last line, and only a FAIL that names its suite kills. And a test of this round's own read an import's memory from wait4, which takes in the parent's peak: after many suites in one process it failed whatever the engine did, and a mutant read as killed by it; it caps the import's address space now. | D478 |

## Round 58: v0.1.6 (2026-12-04)

No review: the owner's question after round 57, answered with a test of the window.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R58-1 | A double-click in Review sent its step to the engine twice | R58 (the owner's question after R57-1: can the window send two Confirms?) | class of R30-B-8 and R57-1 | low | other | FIXED 33b3631, 749877f (test_review_once.py; a scratch copy whose guard never refuses fails 8 of its tests, one whose guard never frees fails 2): a double-click on Confirm, Confirm all, This is RMSSD or Done, Enter twice in Fix, or a date's way round clicked twice sent two approve, fix-row, discard or date-order runs. The lock saved once, but the second answered a Review the first had closed: with v0.1.5's engine Records said "Saved 0 values to your record." for the value just saved in 6 of 15 one-value Reviews, and with D475's a held day's This is RMSSD flashed "Nothing is waiting in Review." (2 of 2). Review refuses a press while a run it started has yet to answer; the window never runs the agent's proposal-check, whose autosave a Confirm meets at the lock. | D479 |

## Round 59: v0.1.7 (2026-12-09)

No review: the owner's note on the v0.1.7 release, which leaves the mutation tools out of the public tree (D480).

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R59-1 | The public ci.yml still names tools/mutants.py, behind a guard | R59 (the owner, before v0.1.7: the public CI should never reference a left-out file) | — | low | other | FIXED 428d4b5, 38b1dea (test_release_snapshot.py::test_the_public_ci_names_no_left_out_file, ::test_the_dev_repo_runs_the_mutants_by_hand; both failed on the tree before the move, the first on ci.yml naming tools/mutants.py): v0.1.7 ships ci.yml's job with `[[ -f tools/mutants.py ]] || exit 0`, so a hand-started run on the public repo printed a line and passed. The job is now the dev repo's own `.github/workflows/mutants.yml`, started by hand alone on 3.12 as before, and the leave-out list leaves it out; f19f78c ends ci.yml's python job at whichever job follows | D480, D481 |

## Round 60: v0.1.8 (2026-12-09)

The marketplace's review of the plugin's listing (#17608), at public `66522ff`.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R60-1 | A print's cleanup ended any process naming its scratch folder | R60 (the marketplace review of #17608, at 66522ff) | — | medium | other | FIXED 21edd12, cba62da (test_print_ends_its_own.py, 9 of its tests failed on d772f8a; test_own_runs.py): `runs.in_folder` took any of the person's processes with the folder on its command line or as its TMPDIR, and `runs.end` ended each with SIGKILL, from `remove()` after every print and from the sweep on every engine run, so an editor or viewer open there could lose unsaved work. Each browser a print starts now runs in a session of its own and is noted in the folder by pid and start time; only a noted process that is still that process, its descendants and its session are ended, through a pidfd, asked first (SIGTERM, 1 s) and then ended outright (SIGKILL, 2 s); `runs.in_folder` is gone | D482 |

## Round 61: v0.1.9 (2026-12-09)

The marketplace review's second finding (#17608, at public `66522ff`, unchanged at `43f529d`), and this round's audit of
every other deletion and kill in `tools/` and `tests/`.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R61-1 | golden.py capture deleted whatever --scratch named, unchecked | R61 (the marketplace review of #17608, at 66522ff) | — | medium | other | FIXED 4e4ba25, 7dbd521 (test_golden_scratch.py: all 18 of its tests fail on 9cea535, 4 of them as errors where a test calls what is new): `capture` ran `shutil.rmtree` on its `--scratch` folder before making anything and again at its end, so `--scratch ~` or a typo deleted a real folder. A capture now makes its folder, 0700, with a proof first (its device, inode, path and run), clears only a folder holding a proof that names it, through the handle the proof was read on, and refuses a link, a file, another user's folder and any folder with no proof, empty or not, naming the path and changing nothing; its end removes the folder only while it holds that run's proof, and a module's folder only while it is the one made for it. A development tool: the plugin never runs it | D483 |
| R61-2 | golden.py's end SIGKILLed any process carrying the scratch folder's name | R61 (this round's audit of tools/, the prompt's item 2) | — | low | other | FIXED c19ebb0, e525666 (test_golden_scratch.py::StopTest, 4 failures and 1 error on 4e4ba25): `stop_started` ended every process whose environment held `GOLDEN_SCRATCH=<scratch>`, a fixed name, outright and by number. Each capture now marks what it starts with `GOLDEN_RUN`, a random name it makes, and its end goes through `own_runs` as a print's does: start read twice, pidfd, descendants and session, SIGTERM then SIGKILL a second later | D483, D482 |
| R61-3 | plan_shapes.py deleted an existing OUT whole | R61 (this round's audit of tools/, the prompt's item 2) | — | medium | other | FIXED e92f131 (test_plan_shapes_tool.py, 2 failures on 9cea535): `rmtree(OUT)` whenever OUT existed, a path from the command line, in the public tree. Every caller names a new folder; it now stops, naming OUT, when anything is there | D483 |

**Audited and left as they are, each judged in D483:** every other deletion in `tools/` acts on a folder the tool made
(`mktemp -d`, `tempfile.mkdtemp`) or one it proves before removing it (`sample-mode.sh`'s `SAMPLE` marker; `release.sh`'s
clone, exactly the last release's tree); every kill ends the tool's own unreaped child or its session. Judged, not
provable: `qs-cleanup.sh` (an offscreen Quickshell naming the caller's own random folder; never the live shell),
`qs-left.sh --stop` (offscreen, carrying `check.sh`'s mark), `lint-imports.sh` (its own `vitruvian-lint` cache folder by
name), and, dev only, `plan_pack.py`'s six fixed synthetic names and `tools/plan-bench`'s folders under its own home. In
`tests/`, every deletion acts in a folder the test made and every kill ends a process it started or noted.

## Round 63: v0.1.10 (2026-12-10)

No review: round 62's check of documents read by the local model (its R62 rows, each proposed there), and what the
owner met using Vitruvian for real.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R62-2 | A value read as "04" for 0.4 saved on its own | R62 (a photo of a lab report: hs-CRP 0.4 read "04", saved as 4.0 mg/L) | — | high | other | FIXED 072d10a, 5f63180 (test_leading_zero.py; 1 failure and 18 errors on ffd6da1): a value written as a zero and then a digit ("04", "<07", "012") waits in Review, "This value starts with a zero, so its decimal point may be missing: check it was read right."; "0.4", "0" and "10" read as before | D485 |
| R62-3 | A Prior column's values saved with the current date | R62 (LDL 149, HDL 39 and A1c 5.9 from a Prior column) | — | high | other | FIXED 759699c (test_intake_skill_round62.py): the engine can't see a document's columns; the intake skill says a Prior, Previous or Cumulative column holds older results and only the current result is proposed, with its own date. With R62-6, a photo's or scan's rows wait for the person anyway | D485 |
| R62-4 | "father's LDL" saved as the person's LDL after one tap | R62 (a visit note's family history, 190 mg/dL) | — | high | other | FIXED 7698d20 (test_another_person.py; 1 failure and 7 errors on ffd6da1, by subtest): a label naming another person waits alone, "Its label names another person, as family history does: confirm it only if this value is yours.", never saved on its own or by Confirm all; the skill leaves family history out | D485 |
| R62-6 | The date answer saved every row it readied, values unseen | R62 (six misreads saved after one tap) | class of R40-G-3 (its fix, D405) | medium | other | FIXED 3af7031, 1878bdc, 983330a, 84d1fda (test_risky_reads.py, test_confirm_all_clean.py; the first can't import on ffd6da1, where read_risk is new; the second, 4 failures and 2 errors): a photo, a scan (no text to read) or the local model's read saves nothing on its own; the date answer readies its rows, Review's top line says why, and Confirm all takes only the rows with no warning ("Confirm 4 of 6") | D484 |
| R62-7 | A patient's name, birth date and MRN kept in what is kept | R62 (proposal-check.json, Review's note) | — | medium | privacy | FIXED 64f8811 (test_patient_details.py; 8 failures and 11 errors on ffd6da1): a patient's name after "Patient:", "Pt:", "Name:", a title or with a middle initial, and a labeled birth date, come out of every label and note Vitruvian keeps or shows, and the check's copy of a waiting Review is scrubbed as the archive is | D486 |
| R63-1 | Make a plan waited for a check-in on a month-old waist | R63 (the owner's own use) | — | medium | other | FIXED 29ad0ff, dd4d098 (test_plan_never_waits.py; 8 failures and 7 errors of 16 on ffd6da1): a plan runs on the latest numbers; the line under Make a plan names an old waist or weight, "A check-in would sharpen this plan · Start check-in ›", and values waiting in Review, "· Review ›". Refused only with no waist or no weight ever, or while a plan or document job runs; Rewrite plan › always starts one | D492 |
| R63-2 | The weight loss line and its hold on a safe cut | R63 (the owner's own use: a cut with fat to lose) | — | medium | other | FIXED 6a851b1 (test_loss_pace.py; 2 failures and 6 errors of 11 on ffd6da1): the line, its effort hold and its read-it-yourself sentence show only for a loss of more than 5% in 6 months with no fat to lose or past about 1% of body weight a week over 4 weeks (Garthe et al. 2011; Aragon et al. 2017) | D489 |
| R63-3 | The read-it-yourself holds read as labels, not sentences | R63 (the owner's own use) | — | low | other | FIXED f7031b7 (test_plain_holds.py; all 7 fail on ffd6da1): each hold is one sentence, what the plan holds back and why, then what to check; the person's words lead; D375 holds | D493 |
| R63-4 | The check-in never said which side to measure | R63 (the owner's own use) | — | low | other | FIXED 45a7ebc (test_one_side.py; 3 of 4 error on ffd6da1): "Measure your right side, with the same tape each time." above the first tape site | D491 |
| R63-5 | Nothing said a plan is written at the agent's settings | R63 (the owner's own use) | — | low | other | FIXED 7478d11 (test_agent_settings_said.py; 1 of 2 fails on ffd6da1): the README says the plan is written by your own agent at its own settings, and a higher reasoning setting may give a more careful plan and takes longer | D488 |
| R63-6 | Records said a document waits in Review, never which | R63 (the owner's own use) | — | low | other | FIXED d948abe, a38c0df (test_waiting_line.py; 7 of its first 9 failed on 1878bdc, G alone): the waiting document has its own line, first in its kind's group, "6 to confirm" with its name, Review and Remove; once confirmed it reads as any other | D490 |
| R63-7 | A wearable's CSV read "Visit note" in Records | R63 (the owner's own use) | — | low | other | FIXED 3990aab (test_data_file_kind.py; 6 of 7 fail on ffd6da1): "WHOOP export" when it is WHOOP's, else "Data file" | D487 |
| R63-8 | A result's link was painted over its own sentence | R63 own runs (this round's screenshot of R63-1) | — | low | other | FIXED 1a90612 (test_result_wraps.py; fails without the change): in the Plan tab's action row "Rewrite plan ›" lay over "Nothing has changed since your plan was written."; a result's way on now starts the next line, with no dot, when the two don't fit side by side | D494 |
| R63-9 | A fast loss with no weigh-in near 4 weeks back showed no weight loss line | R63 own runs (the report's reading of R63-2's code) | — | medium | other | FIXED 639b39f (test_loss_pace.py; fails on 6a851b1): the pace is measured from the weigh-in nearest 4 weeks back of those a week old or more, never read as none | D495 |

**Left for the owner:** R62-1 and R62-8 (the local model's setting, and what Add says when it dies mid-read) wait on
the local-model choice, and R62-5 (a value equal to its own printed range bound) on the owner's call; R62-9 (a
document's other dates reading month first) was weighed against R62-6, which now holds a photo's or scan's rows for
the person, and left. None is a row here until the owner takes it up.

## Round 64: v0.1.11 (2026-12-11)

No review: the owner's round 64 items (his own use, and round 62's rows he took up) and this round's own pictures of
every view and its mutant run (item 6).

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R62-1 | No way to choose the local model for a document | R62 (the local model read documents only as the default agent) | — | medium | other | FIXED a564ac8 (test_local_reader.py; all 28 fail on d3ca828): Add offers "Read documents with:" the default agent or the local model on this computer, where Pi and an installed Omarchy text model are; the choice is kept; Make a plan always uses the default agent | D499 |
| R62-8 | Add said nothing when the local model died mid-read | R62 (the model's server stopped, the Add waited its 10 minutes) | — | medium | other | FIXED a564ac8 (test_local_reader.py): a watcher beside the read says a server gone or failed at its next look, "The local model stopped before it finished reading …", and stops the model at the 3 GiB floor; short of memory before a read, the window warns with both numbers and sends nothing until Read anyway or Read with the default agent | D499 |
| R62-9 | A document's other dates read month first were never shown | R62 (dates beyond a document's newest) | — | low | other | FIXED 5fdf9bf (test_date_order.py): each Records line names its saved values' other days, "Also from Jun 2 and Mar 3"; a date that reads both ways is read by the document, its agent or the computer, and asked only when they disagree | D498 |
| R64-1 | Every row of a photo, scan or local read waited | R64 (the owner: "we trust the agents", "just flagged show up") | class of R62-6 (its fix, D484) | medium | other | FIXED b7ff26e (test_only_flagged.py; 7 failures on d3c63f1): every read saves each value that passes every check; only a flagged value waits | D496 |
| R64-2 | A trip to Review for one or two flagged values | R64 (the owner: no separate Review screen) | — | medium | other | FIXED 55d3a61 (test_held_inline.py, test_held_once.py; failing on d3c63f1): the values that wait sit under their document's Records line with ✓, ✗, a correction, Keep all and View ›; Review is gone | D497 |
| R64-3 | A date like 03/04/2026 asked too often | R64 (the owner: "i don't like the dates = often") | — | medium | other | FIXED 5fdf9bf (test_date_order.py; 19 of 21 fail on 55d3a61): read by a one-way date in the document, its agent's `date_order`, or the computer's locale; asked once only when the document or its agent disagree | D498 |
| R64-4 | The Plan tab's result squeezed into a column beside three buttons | R64 (the owner) | class of R63-8 | low | other | FIXED 23fe18e (test_result_wraps.py; 2 failures on 00526ae): it takes its own line under the buttons when it doesn't fit beside them on one line | D502 |
| R64-5 | "left shoulder" alone on the setup line's last line | R64 (the owner) | — | low | other | FIXED 6c770db (test_pieces_widow.py; 32 failures on 00526ae): the last piece never starts a line alone after a line of two or more; worked out from widths, never positions | D503 |
| R64-6 | The README's Plan picture, PDF and demo showed retired words | R64 (the owner) | — | low | other | FIXED 26c02af (test_readme_images.py, the sweep's hashes): re-made offscreen on the README's synthetic person | D504 |
| R64-7 | Records' Imports header rows assigned undefined (warnings) | R64 own runs (ipc-bench's no-warning check; since 454d8d1, round 26) | — | low | other | FIXED c0abd09 (test_records_changelog.py): a source's line leaves its Remove and columns empty | D500 |
| R64-8 | Add's memory warning broke "23" from "GB" | R64 own runs (every-view's 760 px shot) | — | low | other | FIXED 4df8bbf (test_local_reader.py; fails on 00526ae): each figure and its GB joined by a no-break space | D505 |
| R64-9 | Add's privacy sentence ignored the new local choice | R64 own runs (every-view's Add shot) | — | low | other | FIXED 7c8bd10 (test_local_reader.py; 2 fail on 00526ae): "or read it with the local model on this computer." where it is offered | D505 |
| R64-10 | A cut Limits phrase ended "a little…." | R64 own runs (`mid-journey-*/plan.png`) | — | low | other | FIXED 425291b (test_plan_setup_lines.py; 3 failures without it): the can't-read, stops-the-plan and not-checked lines end a cut phrase on its "…" alone; one mutant | D507 |
| R64-11 | The check-in's key hint broke inside "save what's done and stop" | R64 own runs (`*-760/checkin.png`) | — | low | other | FIXED 02778b3 (test_checkin_arrows.py; fails without it): the last action's words joined by no-break spaces, as every other key's | D508 |
| R64-12 | A converted value's date sat alone under a long name | R64 own runs (`mid-journey-*/records.png`) | — | low | other | FIXED aa94895 (test_held_dates.py; fails on 656d12e): a value and its date share one cell, the date under the value when both don't fit | D509 |
| R64-13 | Five page pictures and the memory warning came out transparent | R64 own runs (every-view's first run) | — | low | other | FIXED 2152e63, 656d12e (test_live_kit.py, 5 failures on baa64a1; test_every_view.py): the window's color laid under the content before a grab | D506 |
| R64-14 | Six watcher mutants got no verdict: the tests hung, never failed | R64 own runs (its item 3 mutant run) | — | low | other | FIXED baa64a1, c5c4573, c49776d: a watcher that never ends fails its test after 30 s; four of the six then killed, the other two once c49776d's tests failed on them instead of raising or passing | D510 |


## Round 65: v0.1.12 (2026-12-11)

No review: the owner's round 65 items (his rule over all of them: "a prompt shows only when acting on it would change
something"), the findings he wrote out from his live pictures (item 4, A1–A5), round 64's loose end (item 5), and this
round's own runs (its full suite, and its pictures of every view, item 6).

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R65-1 | The Plan tab asked for a rewrite after any new value | R65 (the owner, item 1) | — | medium | other | FIXED a79e069 (test_plan_flags.py; 22 of 28 fail on b0cc8a6): a plan is flagged only when one written now would differ, naming why: a cut starting or ending, a hold or doctor line, the focus past a site's measuring error, the 7-day average weight ±5%, the waist ±1 in (2.5 cm), Your setup, or the re-check; no "Not checked" line while the re-check passes; 41 mutants killed | D511 |
| R65-2 | Add's Downloads list showed every file, notes and payslips too | R65 (the owner, item 2) | — | medium | privacy | FIXED ae4bca1, 150255c (test_health_files.py; 16 of 20 fail on b0cc8a6): only exports, WHOOP's files, a PDF whose own text layer reads as a report, and a photo or scan from the last 14 days; the rest behind Show all files; a drop takes any file; 18 mutants killed | D512 |
| R65-3 | The live kit's pictures held the menu, the desktop, a tiled window | R65 (the owner's first live run, item 3) | — | low | other | FIXED 8d288cf, 1f5b160 (test_live_kit.py, test_live_shots.py, offscreen through ipc-bench.sh): the menu closed by its own call, an empty workspace, the window floated and centered, each picture cropped and taken once its page painted; never run live this round | D513 |
| R65-4 | "Definitions ›" and the held zoom's line overlapped | R65 (the owner's live pictures, A1) | — | low | other | FIXED ae52ce2 (test_zoom_held.py; Plan at 560 × 346, zoom 150%, overlapped on b0cc8a6): the line goes under the link when both don't fit | D519 |
| R65-5 | Health's Daily rows read "—" with no data in 30 days | R65 (the owner's live pictures, A2) | — | low | other | FIXED 51fd5a8 (test_daily_no_average.py; 4 of 7 fail on b0cc8a6): "No data in 30 days" beside the newest reading's date; no single day shown (D166) | D514 |
| R65-6 | A WHOOP sleeps.csv read "Data file" in Records | R65 (the owner's live pictures, A3) | — | low | record | FIXED 98a5ef6 (test_product_names.py; 5 of 7 fail on b0cc8a6): every file of WHOOP's, Health Connect's and Apple Health's export is named by its product | D515 |
| R65-7 | "Also from … and 162 more days" for a long span | R65 (the owner's live pictures, A4) | — | low | other | FIXED 1a73445 (test_date_range.py; 4 of 5 fail on b0cc8a6): "From May 2 to Oct 14, 166 days" | D516 |
| R65-8 | The hover card left a date's day alone on a line | R65 (the owner's live pictures, A5) | — | low | other | FIXED ecb49a9 (test_hover_words.py; 5 of 8 fail on b0cc8a6): a date joined to its day, year and leading word in the hover | D517 |
| R65-9 | The hover's weight never said it was the 7-day average | R64 (left for the owner) | R65 (A5) | low | other | FIXED ecb49a9 (test_hover_words.py): the row's note says "7-day average", as Body's row names it | D517 |
| R65-10 | A stand-in browser and its helper outlived a killed test | R64 own runs (check64's mutant run) | R65 (item 5) | low | other | FIXED df7202a, a878f23 (test_print_scratch_gone.py, test_check_tool.py; both fail on b0cc8a6's stand-in and qs-left.sh): the in-process print test fails after 60 s, so its cleanup runs; the helper writes only in its test's folder; check.sh's last look ends a marked stand-in | D518 |
| R65-11 | Round 64's live kit test still read the old kit | R65 own runs (its full suite) | — | low | other | FIXED 1f5b160: 8d288cf rewrote tools/live_shots.sh and its item-3 run left test_live_shots.py out | D513 |
| R65-12 | The sample's visit summary PDF was unreviewed by the privacy sweep | R65 own runs (its full suite) | — | low | privacy | FIXED 150255c: its sha256 reviewed in tools/release-sweep.txt after reading it back (synthetic, says so, no Info dictionary); every snapshot refused until then | D512 |
| R65-13 | Before setup, the bar's "body" call painted Body half drawn | R65 own runs (`first-run-*/body.png`; the same in round 64's pictures) | — | low | other | FIXED d04a3a2 (test_first_run_pages.py; 2 of 3 fail on b0cc8a6): a call for Body, Health, Plan or Records opens setup until there is a Body, as the hidden tabs would | D520 |
| R65-14 | "Your documents stay on this computer." showed with Claude chosen | R65 own runs (`near-ideal-1100/add.png`) | — | low | false claim | FIXED 14fd23f (test_local_reader.py; 4 fail on b0cc8a6): "The local model keeps your documents on this computer." | D521 |

## Round 66: v0.1.13 (2026-12-12)

The marketplace review of 0.1.12 (#17946, HANCORE-linux, a Medium at d9609cb, the same code at ba390c9), and round 65's
report's item 6, left for the owner then.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R66-1 | The memory watchdog stopped a model server Vitruvian didn't start | marketplace review #17946 (HANCORE-linux, at d9609cb) | — | medium | other | FIXED abd5da0 (test_local_reader.py; 9 fail and 3 raise on a718a5b): only the start of the server its read made is stopped, told by systemd's InvocationID; a model that ran before the read, one started again since, or one whose id can't be read is left on, at the floor too, where the read ends and says so; 12 mutants | D522 |
| R66-2 | Wrapped, the Checked line's two claims read as one sentence | R65 own runs (its report, item 6; `*/plan.png`) | R66 (the owner, item 2) | low | other | FIXED 74a353a (test_checked_apart.py; 5 of 5 fail on a718a5b): "; " sets the claims apart in the engine's line, painted as one wrapped text; schema 113 | D523 |

## Round 67: Ask your agent (2026-12-12, dev only)

No review: the six parts of the owner's round 67 feature (his design of 2026-12-11, v011-items item 56; his rule over
all of it: "seamless. One click, then ask anything"), a row each, with no severity. This round's pictures (every view,
and the line under the header after Ask's click) found nothing to fix; its final checks found round 66's open leak
again (R67-7) and a flaky test of its own (R67-8).

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R67-1 | No one click from the window or the bar to ask an agent | R67 (the owner, part 1) | — | — | other | FIXED 614c288 (test_ask_journey.py; 8 of 9 fail on c1b5a20, the ninth held there already): "Ask your agent" beside Add a document on every tab, Add's second row at 760 px, and after Make a plan in the bar's menu; one click runs `ask`; a plan, a read or an open Ask says so and opens nothing; not offered before a height; the menu row's mutant killed | D524 |
| R67-2 | An agent had no whole record, and no trends the engine computed | R67 (the owner, part 2) | — | — | other | FIXED d9a2f38 (test_ask_brief.py; all fail on c1b5a20): ask-brief.json, every saved value with its date and source, a daily metric's last 30 days whole and weekly rows before, the weight's pace over 4 and 12 weeks, each tape site against its measuring error, each lab's last change, the plan's age in check-ins; 22 mutants killed | D525 |
| R67-3 | No read-only command for a metric's days, weeks or change | R67 (the owner, part 3) | — | — | other | FIXED d8c7276 (test_ask_verbs.py, test_store.py; all fail on c1b5a20): ask-values, ask-weekly, ask-change print numbers from the record in the person's units, never write and never create the folder; 14 mutants killed | D526 |
| R67-4 | No skill for answering questions from the record | R67 (the owner, part 4) | — | — | other | FIXED c4d9faf, 7c7ee81 (test_ask_skill.py; all fail on c1b5a20): vitruvian-ask greets, quotes Vitruvian's numbers, says within measuring error, keeps the doctor lines, uses the web without the person's numbers (a gym by its name and town only), never writes the record, changes a plan only through plan-check; the rules' new rule 6 | D527 |
| R67-5 | No launch prompt for Ask, for every agent Vitruvian opens | R67 (the owner, part 5) | — | — | other | FIXED a9864e7 (test_ask_launch.py; fails on c1b5a20): `ask` writes the brief and ask.json under the lock, opens the default agent in its own folder with a prompt of paths and verbs only; Delete everything waits for an open Ask; 17 mutants killed | D528 |
| R67-6 | The README said nothing of Ask your agent or what it sends | R67 (the owner, part 6) | — | — | privacy | FIXED efa8cb1 (test_ask_readme.py; all fail on 7c7ee81): its own section, What it does, and What leaves your computer: the whole record, the web without your numbers, a gym's name and town to the search service, a plan change through the check | D524–D528 |
| R67-7 | Export tests left folders in the caller's TMPDIR under mutants.py | R66 own runs (its notes: test_old_dates.py:182) | R67 own runs (its final check's TMPDIR) | low | other | FIXED c19c0a9, a142b0d (test_tmp_left.py; both modules fail on e55b190): test_export_left's two scratch bases and another data folder's page, test_old_dates' PDF folder, and the fixtures the engine removes, left when a mutant fails the test, each removed by the test that made it; test-only | — |
| R67-8 | Ask's prompt test failed when a temporary path held "lb" | R67 own runs (its third final check, /tmp/vh2chlbk2) | — | low | other | FIXED 5d7b1a2 (test_ask_launch.py; under a data folder named lb198-waist-LDL the old test fails, the new one passes): the record's words are looked for in the prompt's own words, its paths taken out; test-only | — |

## Round 68: v0.1.14 (2026-12-12)

The marketplace review of 0.1.13 (#17946, HANCORE-linux, a second Medium at 7c053b2), the owner's answer to it (the
local model stops only when the person clicks), R62-5, left for the owner since round 62 and decided now, a
folder its own mutant runs found left in their TMPDIR (R68-4), and a sentence its pictures found painted twice
(R68-5).

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R68-1 | The watcher claimed a server it couldn't prove its read started | marketplace review #17946 (HANCORE-linux, at 7c053b2) | — | medium | other | FIXED b0cde8a (test_local_reader.py; 14 of 42 fail on 25552ba, none raise, the review's replaced server stopped among them): Vitruvian never stops the local model on its own, in any path (the floor, the end of a read, its 10 minutes, Stop waiting, another Add); the InvocationID claim is deleted; three mutants put a stop back, all killed | D529 |
| R68-2 | No way to stop a local model left running after a read | R68 (the owner, item 2) | — | — | other | FIXED 91f3f2f (test_stop_offer.py; 13 of 17 fail on 25552ba and on b0cde8a, none raise; the other four say the offer never shows, which holds where there is none): "Stop the local model ›" under the header once a local read ends while the model runs, and at the floor, saying the stop is for every app using it; the click stops it once, at that moment, from the window only; schema 114; 14 mutants, all killed | D530 |
| R68-3 | The README described stops Vitruvian no longer makes | R68 (the owner, item 3) | — | low | other | FIXED fb97f5d (test_local_readme.py; all 4 fail on 91f3f2f): Vitruvian never stops the local model by itself, and offers Stop the local model | D529, D530 |
| R68-4 | The offline print test left its print in the caller's TMPDIR | R68 own runs (its mutant runs' TMPDIR) | class of R67-7 | low | other | FIXED 12459b8 (test_tmp_left.py; fails on 91f3f2f, test_print_offline's folder left): its page, net log, PDF and profile, removed once the log is read; test-only | — |
| R68-5 | A job's ending painted twice on Records and Add a document | R68 own runs (its pictures of the stop offer at the floor) | — | low | other | FIXED 0973e32 (test_stop_offer.py; 2 != 1 on bf4139c, both views): the activity line's result gives way to the job notice its view paints, since round 64 said plain and in the attention color for 2 minutes | D532 |
| R62-5 | A value equal to its own printed range bound saves unheld | R62 (its engine-only check: "200" with "<200") | R68 (the owner's call) | medium | record | FIXED by decision 49819ad (test_range_bound.py pins it, and passes on 25552ba: nothing changed): such a value is not held, and saves with its range | D531 |

## Round 69: v0.1.15 (2026-12-12)

The marketplace review of 0.1.14 (#17946, HANCORE-linux, a third Medium at e82a0fb: Ask your agent launched on one
click with the whole record, from the window and the bar's menu, naming neither the agent nor where the record goes),
the owner's answer to it (a question before every Ask, from both entry points, every time), and the audit of the
other surfaces that send the record or a document to an agent.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R69-1 | Ask your agent opened the agent with the whole record on one click | marketplace review #17946 (HANCORE-linux, at e82a0fb) | — | medium | privacy | FIXED 0a2a944 (test_agent_confirm.py, test_agent_confirm_window.py; all 43 (`test_ask_opens_the_agent` since 74642b9) fail on acad560, none raise): one line under the header asks first, every time; only Ask › writes the brief and opens the agent; Cancel, closing the window or 60 s open nothing and write nothing; `ask` only from the window's own call, for the agent its question named; 27 new mutants and 6 moved rows, all killed | D533 |
| R69-2 | The bar menu's Ask your agent opened the agent without the window | marketplace review #17946 (HANCORE-linux, at e82a0fb) | — | medium | privacy | FIXED 0a2a944 (test_agent_confirm.WindowSourceTest, test_agent_confirm_window AskTest and PlanTest's bar rows, test_ask_journey.BarMenuTest; all fail on acad560): the menu's Ask your agent and Make a plan open the window on the same question; the bar runs neither verb | D533 |
| R69-3 | Neither surface named the agent, what it gets or its provider | marketplace review #17946 (HANCORE-linux, at e82a0fb) | — | medium | privacy | FIXED 0a2a944 (test_agent_confirm AgentTest and GetsTest; all fail on acad560): the agent by name; what it gets, listed from the record; its maker only where the agent is the maker's own, with "unless you set it up with another provider"; else "If {agent} uses a hosted model, that provider receives it."; the local model on this computer or a paired one | D534 |
| R69-4 | Make a plan sent a summary of the record with no question | R69 (the owner, item 4: its audit) | — | medium | privacy | FIXED 0a2a944 (test_agent_confirm.PlanQuestionTest, test_agent_confirm_window.PlanTest; all fail on acad560): the same question before every Make a plan and Rewrite plan; `coach` refused under an agent's run and for another agent than the question named | D533, D534 |
| R69-5 | Add a document never said who else receives a document | R69 (the owner, item 4: its audit) | — | low | privacy | FIXED 692f334 (test_agent_confirm.AddTest, test_identity.WindowTest, test_add_words; all fail on acad560): a file's question and the view's paragraph name the agent and who else receives what it reads | D535 |
| R69-6 | The README said one click opens your agent with your record | R69 (the owner, item 5) | — | low | privacy | FIXED 7daf144 (test_confirm_readme.py; all 5 fail on acad560, one by raising until 9fd1129): What it does, What leaves your computer, Make a plan and Ask your agent say it asks first, name each maker and say a hosted agent's provider receives it | D536 |

## Round 70: v0.1.16 (2026-12-13)

The owner's own Ask session on 0.1.15 (item 61): Ask recommended four days, Monday to Thursday, but could not change
Your setup, which had no place for which days, and it spoke in Vitruvian's stored values ("Your experience is 3+") and
rule names ("no doctor line"), and credited a frequency claim to the wrong study. His screenshot of 0.1.15's Ask
question (item 62): one line, easy to miss. And what the round's own audit and pictures found.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R70-1 | Ask could not change Your setup's training days after the person agreed | the owner's Ask session (item 61) | — | medium | other | FIXED 32bfbc9 (test_ask_set_days.py, test_ask_set_days_window.py; the skill's yes pinned in 380e3073, test_ask_skill.DaysTest and test_ask_launch; all fail on ca1f56e, none raise): `ask-set-days` sets days per week and which days, only from the confirmed Ask's own run while it is open, after a yes; the window's line on every tab with Undo and Keep | D539 |
| R70-2 | Your setup had no place for which days you train | the owner's Ask session (item 61) | — | low | other | FIXED c059d26 (test_weekdays.py, test_weekdays_window.py, test_weekdays_skill.py; all fail on ca1f56e): an optional weekdays detail, shown only once set; plan-brief carries it, plan-check holds a plan to it | D537 |
| R70-3 | Ask repeated stored values and rule names to the user | the owner's Ask session (item 61) | — | low | other | FIXED 2f7749b (test_plain_brief.py, test_plain_words.py; all fail on ca1f56e but one guard): ask-brief format 2 in words; the skills say never a field, a code or a rule's name | D540 |
| R70-4 | Ask credited a muscle-growth frequency finding to Grgic 2018 | the owner's Ask session (item 61) | — | low | false claim | FIXED d7d20f4 (test_study_refs.SkillTest; fails on ca1f56e): Grgic 2018 is strength only; frequency and growth is Schoenfeld, Grgic and Krieger 2019; Ask cites only what it is sure of | D541 |
| R70-5 | Five study descriptions misstated what the paper found | R70 (item 61: every cited study checked) | — | low | false claim | FIXED d7d20f4 (test_study_refs.FixedTest; all fail on ca1f56e): Potter 2022, Barrios 2016, Nunan 2010, Jayedi 2020 corrected; relapse cited to Ralph 2022, not Cook 2016 | D541 |
| R70-6 | The README and Definitions never said Ask can change days | R70 (item 61) | — | low | other | FIXED 480e9be (test_ask_days_docs.py; all fail on ca1f56e): after your yes, with Undo; nothing else in Your setup; which days stays on this computer | D542 |
| R70-7 | A question under the header was one line, easy to miss | the owner's screenshot of 0.1.15's Ask question (item 62) | — | medium | other | FIXED e4c039e (test_prompt.py, test_prompt_window.py; all fail on ca1f56e but the no-question key guard): one box in the accent, bold first words, real buttons, its opener selected; Enter and Esc only while one is open | D538 |
| R70-8 | An agent's run could make any of the person's writes | R70 (its audit of every write an agent can make) | — | medium | record | FIXED 32bfbc9 (test_ask_set_days.PersonOnlyTest; fails on ca1f56e): every verb classed; a person's write from an agent's run is refused in plain words | D539 |
| R70-9 | After Undo, "Nothing has changed since your plan was written" stayed | R70 own runs (its pictures of every view) | — | low | other | FIXED 32bfbc9 (test_ask_set_days_window.test_undo_ends_nothing_has_changed; failed on the tree before the fix): a change of the setup's line takes that result away | D539 |

## Round 71: v0.1.17 (2026-12-13)

No review: the owner's second real Ask session on v0.1.16 (item 64 of his notes), where the change of days worked end
to end and five things did not.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R71-1 | The setup-change line vanished once the plan for it passed | the owner's Ask session, item 64 | — | medium | other | FIXED 3550457 (test_ask_set_days.py, 4 fail on 23d38cb; test_ask_set_days_window.py, 2 of 2 fail): the line stays until Undo, Keep or the person's own save; Undo after the plan passed says "Your setup is back to 3 days a week. Your plan still has 4 days. · Rewrite plan ›"; 5 mutants | D543 |
| R71-2 | The ask brief took more than one read | the owner's Ask session, item 64 | — | medium | other | FIXED b16a843 (test_ask_brief.py, 27 tests fail on 23d38cb): latest values, trends and the plan in one file under 50 KB and 2,000 lines (Pi's read) and 25,000 words (Claude Code's); older days behind ask-values, ask-weekly and ask-change, said with the command; the oldest dropped first past the ceiling; 14 mutants | D544 |
| R71-3 | A plan with no set days said nothing about a missed day | the owner's Ask session, item 64 | — | low | other | FIXED 459e520 (test_missed_day.py, 5 fail on 23d38cb; test_weekdays_skill.py): Day 1…N in order, and plan-check asks one habit on a missed day when Your setup names no weekdays; 8 mutants | D545 |
| R71-4 | Ask asked which weekdays before the person wanted any | the owner's Ask session, item 64 | — | low | other | FIXED 6c1d4f8 (test_ask_skill.py, 7 fail on 23d38cb): other days offered once as a suggestion; yes or no only once the person wants them; weekdays named only when the person names them | D546 |
| R71-5 | A new day a week was appended, not the week rebalanced | the owner's Ask session, item 64 | — | low | other | FIXED 1a46b6a (test_weekdays_skill.py, 3 fail on 23d38cb; test_ask_skill.py): both skills rewrite the whole week when the days a week change | D547 |
| R71-6 | Ask promised exercises the person's equipment can't do | the owner's Ask session, item 64 | — | low | other | FIXED 75fec0a (test_ask_skill.py): the Ask skill reads the equipment before naming an exercise, and says so when nothing trains a part ("Nothing in your equipment trains the neck directly") | D548 |
| R71-7 | every-view's light pictures painted the dark theme's accent and attention | R71 own runs (its pictures of every view) | — | low | other | FIXED a87e26a9 (test_every_view.test_the_engine_paints_the_shells_theme; fails on bc688580): each run names the engine's theme folder as the shell's, so a caller's VITRUVIAN_THEME_DIR can't mix them | — |
| R71-8 | Two guards no test reached: a hand-changed setup, a plan with no sessions | R71 own runs (its mutant run: 3 of 102 timed out) | — | low | other | FIXED 6a970683, c395cff7 (test_ask_set_days, test_missed_day; each fails on its mutant): a setup put back by hand shows no change line; a plan with no sessions is never asked for a missed-day line; then 102 of 102 killed | D543, D545 |

## Round 72: v0.1.18 (2026-12-14)

No review: the owner's live screenshots of v0.1.17 (item 68) and the carry-overs of rounds 70 and 71. Their L6 (the
WHOOP files an agent read sit under Other documents) is no row: it was a question, decided with no change (D554).

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R72-1 | Add listed ordinary pictures, and offered Add on exports already imported | the owner's live screenshots, item 68 (L2) | — | medium | other | FIXED 9ac584e (test_add_list_added.py, test_health_files.py: 8 fail on ffde135): "Added Nov 11" in place of Add, after the files not added yet, offered again under Show all files; a picture only when its name says health | D549 |
| R72-2 | A document's "Added n values" notice stayed until dismissed, a month on | the owner's live screenshots, item 68 (L3) | — | medium | other | FIXED 6f4af71 (test_notices_end.py: 8 fail on ffde135): the banner and the quiet-job notices end a week on, or at the next import or document | D550 |
| R72-3 | An agent's notes and plan lines could say ISO dates | the owner's live screenshots, item 68 (L3) | — | low | other | FIXED c5821cf (test_agent_dates.py: 5 fail on ffde135): plan-check and proposal-check refuse one; the rules and both skills say so | D551 |
| R72-4 | Daily said no data in 30 days without how new it was | the owner's live screenshots, item 68 (L4) | — | low | other | FIXED 9a8a721 (test_daily_newest.py: 4 fail on ffde135): "Newest data is from Nov 11. · Add ›" (schema 118) | D552 |
| R72-5 | Onboarding's agent step showed two go-aheads, Test it and Next | the owner's live screenshots, item 68 (L5) | — | low | other | FIXED f13b340 (test_one_go_ahead.py: 3 fail on ffde135): Test it until the agent passed, then Next | D553 |
| R72-6 | live_place.py's free-workspace raised KeyError on a workspace without an id | the owner's live screenshots, item 68 (L7) | — | low | other | FIXED ad6a866 (test_live_kit.py::PlaceTest: fails on ffde135): ids 1 to 10 only | D555 |
| R72-7 | Each round's stopped test prints left Chromium core dumps and crash notices | item 65 | — | low | other | FIXED c238a72, 9aa4ab0 (test_print_no_core.py: 3 fail on ffde135): RLIMIT_CORE 0 on the print's browser and on every process a test starts; a crash is still journaled | D556 |
| R72-8 | plan-brief.json took more than one read | item 66 | — | medium | other | FIXED 06d6ebf, caeb4af (test_plan_brief_ceiling.py: 5 fail on ffde135): written compact; where needed the oldest earlier values left out, said in `left_out` | D557 |
| R72-9 | Five reference notes unchecked or unscoped; ten references without a PMID | item 63 (round 70's references) | — | low | other | FIXED d4c4707 (test_refs_round72.py: 15 subtests fail on ffde135) | D558 |
| R72-10 | The README's Plan picture lacked round 71's missed-day line | round 71 left it | — | low | other | FIXED f0b41e4 (test_readme_images.py; its hash in tools/release-sweep.txt) | D559 |
| R72-11 | Every offscreen bench logged the desktop Qt theme's two warnings | R72 own runs (test_live_kit failed on ffde135 too) | — | low | other | FIXED b004649 (test_bench_hermetic.py: 13 subtests fail on ffde135) | D560 |
| R72-12 | Add's names sat 12 px past every Add with nothing added | R72 own runs (its pictures of every view) | — | low | other | FIXED 90650f5 (test_add_list_added.py::TheWindowTest: fails on e44aa9a): the first column as wide as the compact button | D549 |
| R72-13 | A plan accepted with an ISO date would hide behind "doesn't pass" | R72 own runs (its pictures of every view) | — | medium | other | FIXED e44aa9a (test_agent_dates.py::AlreadyAcceptedTest: fails on c5821cf's recheck): it keeps showing, as D545's | D551 |

## Round 73: v0.1.19 (2026-12-14)

The marketplace review of 0.1.17 (#17946, HANCORE-linux, a Medium at 733cf77), and the owner's live screenshots, item
71: Add's list on records earlier versions made, and Vitruvian's own files among the health files.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R73-1 | A drop's question dropped its reader; a switch sent the document hosted | marketplace review #17946 (HANCORE-linux, at 733cf77) | — | medium | privacy | FIXED e2a744a (test_reader_named.py: 22 of 23 fail on 192e91e, none raise; test_reader_switch.py, the journey: 4 of 6 fail, the two unswitched reads pass there too): every question carries the reader it named and the flags its answer passes; add, add-many and add-text refuse a reader or default agent changed since and read nothing; a reader chosen while it is open, in the window or elsewhere, withdraws it with a line; 9 mutants | D562 |
| R73-2 | Add offered Add on files an earlier version's record shows read | the owner's live screenshots, item 71 (L2) | — | low | other | FIXED eccb4db (test_add_list_legacy.py: 6 fail on 192e91e, none raise): a document by its content under any name; documents dropped together while all are beside it; a WHOOP zip whose files an agent read, alone or together; an export found inside another zip keeps that zip in its run; 7 mutants | D563 |
| R73-3 | Vitruvian's own PDFs and pictures were listed as health files | the owner's live screenshots, item 71 | — | low | other | FIXED 9fc23b3 (test_add_list_own.py: 4 fail on 192e91e, none raise): the names Save PDF, Save plan as PDF, Copy for your agent and Back up write, and "vitruvian-…", wait behind Show all files; 4 mutants | D564 |
| R73-4 | An added document's day was the last of any document of its name | R73 own runs (reading round 72's match) | — | low | other | FIXED eccb4db (test_add_list_legacy.py::ContentTest: fails on 192e91e): its own content's day | D563 |
| R73-5 | The withdrawn line stayed under the next file's question | R73 own runs (its pictures of every view) | — | low | other | FIXED 545f73e (test_reader_switch.py::test_the_next_question_takes_the_line_s_place: fails on 9fc23b3): the next question takes its place | D562 |
| R73-6 | With the local model gone, a drop asked about Claude, then said "You changed the reader" | R73 own runs (its audit of every path to a read) | — | low | other | FIXED 6e099f9 (test_reader_named.py::TheLocalModelGoneTest, test_reader_switch.py: 3 fail on 879e1e2): the drop asks nothing and says the local model isn't set up any more; Or type it names the reader chosen; 2 mutants | D562 |

## Round 74: v0.1.20 (2026-12-16)

The marketplace review of 0.1.19 (#17946, HANCORE-linux, a Medium at 9f482d7), and the owner's live screenshots, item
74: Add's list.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R74-1 | Omarchy looked the default agent up again at launch, after Vitruvian's check | marketplace review #17946 (HANCORE-linux, at 9f482d7) | — | medium | privacy | FIXED 3fcc5616, d0fc25e1 (test_agent_named.py: 38 of 44 fail on 0b84850, test_launcher_rules.py: 5 of 8, test_one_go_ahead.py::WaitingTest, none raise): one snapshot of the agent for the words, the check, the request and the launch, passed as omarchy-agent --agent; one that can't be opened gets nothing, and no other does; 25 mutants | D565 |
| R74-2 | A picture named "records-export.png" was listed as a health file | the owner's live screenshots, item 74 | — | low | other | FIXED e3c754cb (test_add_list_added.py::PicturesTest: fails on 0b84850): "export" is no hint in a picture's name; 1 mutant | D566 |
| R74-3 | One "Added" row moved every file's name away from its Add | the owner's live screenshots, item 74 | — | low | other | FIXED 2ba5cfa1 (test_add_list_added.py::NamesLineUpTest, 1100 and 760 px, dark and light: all 4 fail on 0b84850): the first column is the button's width, "Added Dec 14" follows the date | D567 |
| R74-4 | A held value's wrapped reason sat 1 px above its buttons' words | R74 own runs (test_zoom_layout on December 16) | — | low | other | FIXED 0ca33583 (test_held_dates.py::WrappedReasonTest: fails on 0b84850) | D568 |
| R74-5 | Two window tests failed from the 16th of a month to the 3rd | R74 own runs | — | low | other | FIXED 0a005691 (test_sample.py::AuditDayTest: fails on 0b84850): the sample's lab day always reads both ways | D569 |
| R74-6 | "Due Feb 15, 2027" sat 4 px above the words on Start fitness tests | R74 own runs (its pictures of every view) | — | low | other | FIXED 3daa9be7 (test_health_view.py::StatusLineTest, 1100 and 760 px: both fail on 0b84850): the line centers on the button, not on the row and its padding | D571 |

## Round 75: v0.1.21 (2026-12-17)

The marketplace review of 0.1.20 (#17946, HANCORE-linux, a Medium at 2f38024), and the owner's item 79: where a local
read goes.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R75-1 | An answer about the local model looked its model and computer up again | marketplace review #17946 (HANCORE-linux, at 2f38024) | — | medium | privacy | FIXED 59973ce8 (test_local_model_bound.py: 19 of 20 fail on 62897def, none raise, the 20th a guard for a terminal's add and coach, which no question precedes; test_local_model_window.py: 11 of 11 fail): every question and button names the model and the computer that runs it, its answer passes both back as one id, the launch names it with omarchy-agent --local-model, and a model or computer changed since reads, writes and opens nothing and is asked again with no default; 22 mutants | D572 |
| R75-2 | A local read said it stayed here when a paired computer ran it | the owner's item 79 | — | low | privacy | FIXED 59973ce8, 20dee919 (test_local_model_bound.py::WhereItGoesTest: 7 of 7 fail on 62897def; test_local_readme.py: 6 of 7; test_ask_readme.py::SectionTest::test_the_privacy_line): Add's reader follows a paired computer's pin, as Omarchy does; every sentence says where the read goes, to that computer over your network and to no provider; no memory question, watcher or offer to stop it for a paired computer; 13 mutants | D573 |
| R75-3 | A test's own engine call asked the real omarchy models status once | R75 own runs (strengthening its own test) | — | low | privacy | FIXED 44dbd5aa (test_guard.py::OmarchysOwnTest): the call passes the dry mark; each test process stops a run of Omarchy's own commands, or pi, before it starts; it only read Omarchy's status, nothing started or stopped | D574 |
| R75-4 | Add's page named the paired computer under a question about this one | R75 own runs (its pictures of every view) | — | low | privacy | FIXED aa974b0c (test_local_model_window.py::DropTest::test_the_page_follows_the_pin and test_local_model_bound.py::WhereItGoesTest::test_add_names_the_files_its_words_follow: both fail on 5f7d8ab9): the page reads its reader's words again when the pin, the default agent or the reader chosen changes, as a drop's question already did; 1 mutant | D575 |

## Round 76: v0.1.22 (2026-12-18)

The owner's round 76: one form cue per exercise (item 13), and Copy for Liftosaur, built on this computer.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R76-1 | A plan had no line on how to do each exercise well | the owner's item 13 | — | low | feature | FIXED fe937d9b, e86caf0b, 723a34e9, 56659100 (test_cue.py: 22 of 22 fail on 4a91eb20, none raise): plan.json's optional `cue`, one line of 80 characters or fewer, checked as the exercise's other lines (D375 words, links and commands, gear, Limits, depth, side, pain, holds read whole); first on the tab's gray line and under the exercise in the PDF; 12 mutants, each failing test_cue | D576 |
| R76-2 | No way to take the plan's training days into a lifting app | the owner's round 76 (Liftosaur, X, Dec 18) | — | low | feature | FIXED 1d32c3ce (test_liftosaur.py: can't import on 4a91eb20, which has no liftosaur module): Copy for Liftosaur beside Save plan as PDF, the program in Liftosaur's format v3 and its /program?data= link built here, the panel's steps and privacy line, Copy link bound to the link shown, `plan-liftosaur` in a terminal; the README sample proven in Liftosaur (0 errors); 31 mutants, each failing test_liftosaur (seven passed it or only raised until d51f016f) | D577, D578 |
| R76-3 | A code to scan needs a QR encoder; no package may ship | the owner's round 76 | — | low | feature | FIXED b1e659b5 (test_qr.py, which can't import on 4a91eb20: the standard's values, the tests' own reader, zbarimg byte for byte): byte mode, level L, versions 1–40, the mask by penalty; too long for version 40, the panel says so; 15 mutants, each failing test_qr (three passed it until 003ec1c9 held the penalty and the patterns to the tests' own reader, and d1e6ba1e set the dark module once) | D579 |
| R76-4 | Edit setup ran 44 px past the edge at 760 px, 150 % | R76 own runs (test_plan_layouts with the fourth button) | test_zoom_layout at 120 % and 130 % | low | layout | FIXED a6062861, 1d32c3ce (test_plan_layouts.py, test_zoom_layout.py): the actions' line wraps; what a button did sits beside the last button where there is room, else under them | D580 |
| R76-5 | At 760 px Copy for Liftosaur's panel opened below the view | R76 own runs (its pictures of every view: mid-journey-760 showed only the title) | near-ideal-760 | low | layout | FIXED 24912dce (test_seamless.py::LiftosaurOpensInViewTest: both fail on bca6c788, 573 and 236 px off): opening it scrolls only as far as its code, steps and Copy link need, or puts its title at the view's top | D578 |
| R76-6 | The panel said pasting the link sends nothing to Liftosaur's server | R76 own runs (Liftosaur's source re-read for the report) | README, CHANGELOG | medium | privacy | FIXED acb22010 (test_liftosaur.py::SampleTest::test_the_panels_words fails on e6fc0df4): Liftosaur's app keeps the program in its storage and syncs it to the account when one is signed in; the line now says the app reads the link on the phone and keeps the program there, and in the account if signed in; README and CHANGELOG say the same | D578 |
| R76-7 | Release-snapshot refused the tree: every-view.sh's shot names read as emails | R76 own runs (its final check: test_release, test_release_snapshot) | — | low | tooling | FIXED 2488d247 (test_release_snapshot.py fails on 15adeae4: the sweep's email pattern read the placeholder `@NAME@`, then `-copied.png`, added in bca6c788, as an address): the placeholder is `%NAME%`, the pictures' names the same | D203 |

## Round 77: v0.1.23 (2026-12-19)

The owner's round 77: Health Auto Export's JSON as a quick way in from an iPhone, and item 93, Make a plan asking
before it replaces a plan nothing changed.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R77-1 | Only Apple's full export brought an iPhone's values in | the owner's round 77 (items 1–3) | — | low | feature | FIXED 1db53a1d, e31d6877, 2cb8ba03, e1efc11f (test_health_auto_export.py: 39 of 42 fail on ceaf15b1, 54 failed assertions, none raise; of the three that pass, one guards that other JSON isn't taken for it, two hold the made-up file, R77-6): Health Auto Export's JSON, Version 2 with Summarize Data off, read by Apple Health's rules under its keys, the same days' readings equal to Apple's (45 of 45, either order adds nothing); Summarize Data on, Version 1 and any other version refused with the setting named; every array it doesn't read passed over unread (MarkerTest); a reading both exports bring kept once, by the record's two-source rule; 22 mutants, each failing test_health_auto_export (five passed it until e1efc11f held VO₂ max's spellings, heights on the hour, a metric's shape in another array, the size said before a read and a zip's ninth JSON) | D581 |
| R77-2 | A metric whose name wasn't text ended the read on Python's error | R77 own runs (its own odd files through the reader) | — | low | other | FIXED 89f33abe (test_health_auto_export.py::ReadTest::test_a_metric_whose_name_isnt_text_is_passed_over fails on e31d6877): such a metric is passed over unread, as any metric the record doesn't keep | D581 |
| R77-3 | Add, Records and the steps didn't know Health Auto Export | the owner's round 77 (items 4 and 6) | — | low | feature | FIXED e31d6877, af9860fa, 02d591a6 (test_health_auto_export.py::RecognizeTest, RecordsTest; test_hae_readme.py: 5 of 6 fail on ceaf15b1, none raise, the sixth a guard against an affiliate link): Add a document lists the file by its first bytes and marks it "Added" with its date once read, its steps beside the other exports'; Records names the import "Health Auto Export" with its value count; its status lines as the other exports'; the README's own section | D582 |
| R77-4 | Nothing changed: Make a plan said so, never asking to replace it | the owner's item 93 | — | low | other | FIXED d599fd50 (test_plan_replace_ask.py: 7 of 7 fail on ceaf15b1, 12 failed subtests, none raise; test_plan_answered.py, test_plan_never_waits.py): the box under the header asks, "Nothing has changed since your plan was written." in bold, then "Write a new plan anyway? It replaces the one you have now."; Write a new plan goes on as Rewrite plan › does; Keep this plan, Esc, closing the window, a minute and Your setup changing keep the plan; 1100 and 760 px, dark and light; schema 123; 2 mutants, each failing test_plan_never_waits | D583 |
| R77-5 | A held Enter or Esc could answer two questions in a row | R77 own runs (reading the window's keys for item 93) | — | low | other | FIXED d599fd50, 948742bf (test_agent_confirm.py::WindowSourceTest::test_a_held_key_answers_one_question fails on ceaf15b1; it reads the source, since the bench's presses are single): both Shortcuts that answer a question ignore a key's repeats, so Write a new plan's next question, which sends the record, needs its own press | D583 |
| R77-6 | The pictures' made-up export read every night as "(UTC-5)" | R77 own runs (its pictures of every view: hae-added-1100's Health, taken in Chicago in December) | — | low | tooling | FIXED 2aa852c2 (test_health_auto_export.py::FixtureTest: 2 of 2 fail on e1efc11f's fixture): tools/hae_fixture.py writes each time in the computer's own zone on its day, as the app does, and brings a VO₂ max, which Health showed empty | D581 |
| R77-7 | The README called workouts unread and every Version 1 file refused | R77 own runs (the changelog read against the reader) | — | low | other | FIXED c434e3e8 (test_hae_readme.py::SectionTest::test_only_what_apple_healths_export_brings fails on 2aa852c2): a workout's field names are read, to tell the version, and a Version 1 file without workouts is Version 2's format and is read; the changelog says the same | D581 |

## Round 78: v0.1.24 (2026-12-20)

The owner's round 78, from using 0.1.23 for real on December 20 (items 94 and 101–107): Health Auto Export's default
export, Records' import lines, notices that stay, Add a document's drop area and picker, and Copy for Liftosaur's
training days; and the marketplace review of #18936 at 3cd398b.

| ID | Finding (≤ 12 words) | First seen | Seen again | Severity | Category | Status | Decision |
|---|---|---|---|---|---|---|---|
| R78-1 | Health Auto Export's default export, Summary, was refused | the owner's items 101, 102, 105, 107 | — | medium | feature | FIXED 523657d0, f9d6b1d3, 867144a4, f2f1523c, ba528850 (test_hae_summary.py: 20 of 22 fail on 84212c53, 33 failed assertions, none raise; test_health_auto_export.py::RefusedTest::test_too_large; test_hae_readme.py: 6 of 10 fail): each day's figure read as that day's, sleep by Apple's night rule, blood pressure the day's average (Definitions says so); a file over 256 MB refused before a byte is read; the steps and the README recommend Summary; 20 mutants (hae78), each killed | D584 |
| R78-2 | Add didn't know the name Health Auto Export gives its file | the owner's item 102 | — | low | feature | FIXED f16403ce (test_hae_file_name.py: 1 of 4 fails on 84212c53; the name alone never reads a file as the app's) | D585 |
| R78-3 | A refused file read as "last import Dec 20", with no reason | the owner's item 104 | — | low | other | FIXED d8918548 (test_records_imports.py: 9 of 11 fail on 84212c53, 17 failed assertions, none raise): the header dates only an import that brought a value, a Not imported line says why with Remove, every run says its days; 12 mutants | D586 |
| R78-4 | A refusal went away on its own before it was read | the owner's item 103 | — | medium | other | FIXED 70d34801, 1e23b162 (test_notices_stay.py: 16 of 19 fail on 84212c53, 21 failed assertions, none raise): one VNotice for every notice, none on a timer; × closes it and its event; 10 mutants | D587 |
| R78-5 | Add a document had no drop area, picker or one question | the owner's item 106 | — | low | feature | FIXED d8881c2d (test_add_redesign.py: 18 of 19 fail on 84212c53, none raise; a stand-in picker and synthetic folders only): the drop area lit on drag, Choose files… through omarchy-file-select, one question for several files, five recent files from the XDG folder; 14 mutants | D588 |
| R78-6 | Liftosaur got progression and habits, and no program text | the owner's item 94 | — | low | feature | FIXED 6c2260c0 (test_liftosaur_text.py: 8 of 9 fail on 84212c53, none raise; test_liftosaur_readme.py: 4 of 4): the training days only (the README sample's link 2,499 → 1,971 characters), Copy program text through the same check, the web editor's way from Liftosaur's own source; 6 mutants | D589 |
| R78-7 | "Importing…" stayed after the import ended, hiding its result | R78 own runs (its pictures of every view) | — | low | other | FIXED f8845b94 (test_notices_stay.py::ImportEndsTest fails on 70d34801's line, passes on 84212c53, where the line went on a timer); and 04625ca1, test_plan_freeze closing the sample's notice before it measures the Plan tab (1.200 screens with it, 1.139 without) | D587 |
| R78-8 | An agent's run could copy the plan's link to the clipboard | marketplace review #18936 (HANCORE-linux, at 3cd398b) | — | medium | privacy | FIXED 7324186d (test_clipboard_person.py: 4 of 5 fail on 84212c53, none raise): plan-liftosaur-copy and export-copy are the person's alone, refused from an agent's run with nothing on the clipboard; 2 mutants (clip78) | D590 |
| R78-9 | "Copied the program text." opened past a short window's edge | R78 own runs (its pictures of every view: near-ideal-760's Copy for Liftosaur) | — | low | other | FIXED 0f8ff531, 0ec104b8 (test_liftosaur_text.py::NarrowWindowTest: fails on cc0393fb, the line under the buttons past the edge, and on 0f8ff531, at the edge under the bottom's fade): the Plan tab scrolls what a copy did into view, above the fade and the footer | D589 |
| R78-10 | Seven window tests still held 0.1.23's notice timers and parts | R78 own runs (its final check: test_plan_shows, test_gear_link, test_plan_pdf_bench, test_intake_autosave, test_records_changelog, test_plan_ready, test_waiting_line; the commits' gates had not run them) | — | low | tooling | FIXED 71099492 (the seven pass on it; each failed on da1ccad1): each checks round 78's rule, no timer takes a notice or a question down; the PDF bench reads VNotice's words; the gear bench and the morning journey close the sample's import result first | D587 |
| R79-1 | Add a document listed the Downloads folder | the owner's item 111 ("full removal. keeping it is just space bloat") | — | low | privacy | FIXED 2b88ee3e, 5d676a8c (test_add_no_folder.py: 6 of 8 fail on 4ab9b1cb, none raise): no verb or view lists a folder; recent-docs, health_files.py, added_files.py and Show all files gone; readers gives Choose files… its picker; 47 mutants of the removed code retired | D591 |
| R79-2 | Add a document filled in after it showed | the owner's item 111 (the page shows at once) | — | low | other | FIXED e7097b86 (test_add_paints_whole.py: fails on 4ab9b1cb, the column 361 px on its first frame and 559 px settled): the window reads `readers` before it opens the page and keeps the answer | D591 |
| R79-3 | A device's own name reached Health, Review, Ask's brief and the record | the owner's item 112 | — | medium | privacy | FIXED 0e524574 (test_device_names.py: "Quokka Smith's iPhone" in every export kind, in no verb's output, PDF or saved file; 7 of 10 fail on 4ab9b1cb, of the classes added after 6 of 7, none raise): the record keeps a kind and a mark, every line says the kind; 15 mutants (names79) | D592 |
| R79-4 | The export steps and onboarding's button still named the list | R79 own runs (reading the card's words after the list went) | — | low | wording | FIXED 5d676a8c (test_engine_rules.py, test_whoop_steps.py, test_android_on.py, test_health_auto_export.py): Add's steps end "or choose it with Choose files… above.", onboarding's "or Add the file below.", its button "Add the file" | D591 |
| R79-5 | Health Auto Export's send step offered AirDrop to a Mac | the owner's fix to the blog post's words (item 113) | — | low | wording | FIXED fa94d897 (test_health_auto_export.py: the step says email, never AirDrop): the window and the README say "emailing it to yourself, a cloud drive or a USB drive" | D581 |
| R79-6 | The README's Health and Copy for Liftosaur pictures showed 0.1.24's words | the owner's item 114 | — | low | docs | FIXED 1b68e2d7 (the pictures re-made from the README sample, the code read back by zbarimg to the sample's link; test_hae_readme.py): Health says "your Apple Watch's reading is used", the panel has Copy program text | D592 |
| R79-7 | A Health Connect cell past its bound was no longer caught by a test | R79 own runs (its final check's mutant run: d2-5 had no verdict in 1800 s) | — | low | other | FIXED 4e87d78a (test_files_round40.py: the app read as nothing is known by its package's mark; d2-5 killed in 6 s): since the record keeps no app's name, the test reads the mark instead | D592 |
| R80-1 | No HeavySet export | the owner's items 120–121 (HeavySet built now, to its developer's rules) | — | low | other | FIXED 7147fd55, a09ef2c8 (test_heavyset.py: 16 of 16 fail on c2ff4463, none raise; a grammar guard over every catalog lift and every sample plan): one routine a training day, a group letter on every line, no comma in a name, "N sets, N-N reps, N RPE, m:ss rest", the folder line before the first exercise, holds and cardio named in one quiet line; 23 mutants killed | D593 |
| R80-2 | Copy for Liftosaur was the only export, its own button | the owner's item 121 (one Export to workout app button and a chooser) | — | low | other | FIXED 073da4b7, 8adc8398, 6f2f17d2 (test_workout_apps.py: 10 of 10 fail on c2ff4463, none raise; test_workout_apps_window.py: 7 of 8): Export to workout app › where Copy for Liftosaur was, the chooser with Liftosaur then HeavySet, Last used, ‹ Workout apps, the keyboard, Esc and ×; 10 of 11 mutants killed, 1 retired as equivalent | D594 |
| R80-3 | HeavySet's routines had no way onto the iPhone | the owner's items 120–121 | — | low | other | FIXED a471a617, 073da4b7 (test_heavyset_verbs.py: 20 of 20 fail on c2ff4463, none raise; each code read back to the exact text by the tests' reader and zbarimg): one code while the text fits version 20, else a code a day with ‹ ›, Copy plan, the steps and the upgrade line; 14 mutants killed. Its steps were wrong about HeavySet's side: R80b-1 | D595 |
| R80-4 | An agent's run could copy HeavySet's plan | the owner's item 121 (round 78's rule for Liftosaur) | — | medium | privacy | FIXED a471a617 (test_clipboard_person.py: 3 of 7 fail on c2ff4463, none raise): plan-heavyset-copy and plan-app-set are the person's alone, refused from an agent's run | D595 |
| R80-5 | The README named only Copy for Liftosaur | the owner's item 121 | — | low | docs | FIXED 684b5f71 (test_readme_images.py: fails on c2ff4463, heavyset.png not shown; test_liftosaur_readme.py): Export to workout app for both apps in What it does, Make a plan, What leaves your computer and Reps in reserve; heavyset.png made, its code read back by zbarimg to the sample's 800 bytes | D594, D595 |
| R80-6 | The chooser and its panels opened under the window's top fade | R80 own runs (its pictures of every view: the chooser's title dimmed at 1100 px) | — | low | layout | FIXED efd26acf (test_workout_apps_window.py: the back link 0.0 px below the fade on 8adc8398, at least 23.5 after; test_seamless.py): the reveal leaves the fade's height above the panel | D594 |
| R80-7 | A code a day opened with its ‹ › under the footer | R80 own runs (its pictures of every view: mid-journey light, 1100 px) | — | low | layout | FIXED efb70a55 (test_workout_apps_window.py: the arrows 36 px under the footer on efd26acf, clear after): the reveal shows the panel's head down to its arrows | D595 |
| R80-8 | The README's Plan picture showed Copy for Liftosaur | R80 own runs (looking at the README's pictures) | — | low | docs | FIXED 684b5f71 (plan.png re-made from the README sample, looked at, its sha256 in the sweep): Export to workout app › beside Save plan as PDF | D594 |
| R80-9 | Omarchy's update changed the shell's Style.qml under lint/SHELL_SUMS | R80 own runs (Omarchy 4.6.0.r9540 installed on 2026-12-21) | — | low | other | FIXED 9fbb2f9e (tools/lint-imports.sh --refresh; qmllint on every file, 0 warnings) | — |
| R80-10 | The HeavySet name table's note said a name HeavySet doesn't know becomes a new exercise, with no source | R80 own runs (reading its README words against item 120) | — | low | false claim | FIXED 50ef3050 (data/heavyset.json says only what the developer wrote: built-in names, capitals included; the README says neither) | D593 |
| R80b-1 | HeavySet's panel said HeavySet takes the routines from the clipboard by itself, and named a button that isn't there | the owner's items 121b–121e (his iPhone, 2026-12-21) | R80-3 | medium | false claim | FIXED 7f55f4fe, e1c1de76 (test_heavyset_verbs.py: 7 of 25 fail on 9b655b34, none raise; test_workout_apps_window.py: 4 of 13; test_heavyset_readme.py: 6 of 6, one of them over every text in the repo): the steps are the shortcut Send to HeavySet, then HeavySet's paste button, Import and Choose, on the panel, the README and the changelog; 2 mutants killed | D596 |
| R80b-2 | Nothing gave the shortcut the route needs | the owner's items 121d, 121e | — | medium | other | FIXED 7f55f4fe (test_heavyset_verbs.py::ShortcutTest, its code read back by the tests' reader and zbarimg to the exact link; test_workout_apps_window.py: one code painted at any time, the day kept, by mouse and by keys): First time? Add the shortcut › puts its code in the plan's place; 2 mutants killed | D596 |
| R80b-3 | The chooser's HeavySet row said to copy the plan, then open HeavySet | the owner's item 121e | — | low | wording | FIXED 7f55f4fe (test_workout_apps.py: 1 of 10 fails on 9b655b34): it says to scan a code with a free Apple shortcut, then paste | D596 |
| R80b-4 | The README's HeavySet picture showed the wrong steps, and none showed the first time | the owner's items 121e, 122 | — | low | docs | FIXED e1c1de76 (test_readme_images.py; zbarimg reads heavyset.png as the 800 bytes the owner's iPhone imported, heavyset-shortcut.png as the shortcut's link) | D596 |
| R80b-5 | Four exercise names were marked as confirmed by HeavySet's own sources | the owner's item 122 (Bench Press came in as a new exercise) | R80-1 | medium | false claim | FIXED 64740409, e1c1de76 (test_heavyset.py: 2 of 18 fail on 9b655b34, none raise): every name is unconfirmed and its source says why. HeavySet has no list to wait for: R80c-1 | D597 |
| R80b-6 | One of CI's three shards projected at 1,343 s of a 1,350 s budget | the owner (round 80's final check) | — | low | tooling | FIXED 1effc741 (test_parallel_tests.py: 4 of 22 fail on 9b655b34, none raise): the record of each module's time rebuilt, four shards a Python, a budget of 1,200 s, and a test for a record gone stale | D598 |
| R80c-1 | The HeavySet name table waited for a list of built-in names that doesn't exist | the owner's item 124 (an iPhone, 2026-12-23) | R80b-5 | low | false claim | FIXED d4d314b8 (test_heavyset.py: 3 of 19 fail on 6f70628d, none raise): the note says HeavySet has no fixed list, each source is Vitruvian's plain name, none says confirmed or built-in; no name changed, and the table stays the one place a name is changed | D599 |
| R80c-2 | The README and the 0.1.26 entry said names are matched to HeavySet's own where confirmed | the owner's item 124 | R80b-5 | low | false claim | FIXED d925088d (test_heavyset_readme.py: 2 of 8 fail on 6f70628d, none raise; one of them over every text but the decisions and this ledger): plain names such as Bench Press and Leg Press, and Merge & Replace Exercise to join two | D599 |
| R80c-3 | The local v0.1.26 held round 80's wrong HeavySet steps | round 80b's plan for this round | R80b-1 | medium | other | FIXED 9b16a2c1 (test_release.py): never pushed, so its history line, both local tags and the public clone's commit are gone, and release.sh makes v0.1.26 again | D600 |
| R80c-4 | The README's Body and Records pictures had no Ask your agent in the header | R80c own runs (looking at the README's pictures) | — | low | docs | FIXED 80524b8c (test_readme_images.py: 1 of 6 fails on 6f70628d, for both, none raise): re-made from the README sample on Health's day; every window picture's header is the same to the pixel | D601 |
| R80c-5 | The README's demo shows the window from before Ask your agent | R80c own runs (its frames) | — | low | docs | FIXED 16d473b6 (test_readme_images.py::test_the_demo_shows_todays_window fails on de98661e): made again by round 64's tooling, offscreen, 12.0 s and smaller than it was | D601, D608 |
| R80d-1 | Each day's code named the plan's folder, so Day 2's made a second Vitruvian in HeavySet | the owner's item 125 (an iPhone, 2026-12-23) | R80-3 | medium | other | FIXED 78e55270 (test_heavyset_verbs.py: 7 of 29 fail on c8633f9c, none raise; test_workout_apps_window.py: 3 of 14): only the first code names the folder, and the steps say to paste from the top of Routines and to open the plan's folder for each next day; 3 mutants killed | D602 |
| R80d-2 | A day titled in a whole sentence gave a routine an 84-character name, cut off on HeavySet's page | the owner's item 125 | R80-1 | low | wording | FIXED c209ecd2 (test_heavyset.py: 3 of 23 fail on c8633f9c, none raise; every sample plan): 32 characters at most, cut on a whole word, no joining word last; 7 mutants killed | D603 |
| R80d-3 | The README and the 0.1.26 entry didn't say where in HeavySet to paste, or that a code a day was checked | the owner's items 125, 125b | R80b-1 | low | docs | FIXED de33fe40 (test_heavyset_readme.py: 4 of 9 fail on c8633f9c, none raise): the steps, the folder in one sentence, the check of 2026-12-23; heavyset.png re-made, its code read back by zbarimg to the same 800 bytes | D602 |
| R80d-4 | Round 80c's local v0.1.26 held the codes and names the owner's iPhone showed to be wrong | the owner's item 125b | R80c-3 | medium | other | FIXED 3cffaf7a (test_release.py): never pushed, so undone and made again in D600's order | D600 |
| R80d-5 | A later plan pasted from the top of Routines would make a second Vitruvian folder | R80d own runs (HeavySet's rule in item 125, read for the next plan; not tried on a phone) | — | low | other | FIXED abc1d8d5 (R80g-1): one folder a plan, with no Vitruvian around it, seen on the owner's iPhone on 2026-12-25 | D602, D607 |
| R80e-1 | HeavySet's panel didn't name the paste button, iOS's Allow Paste or where the plan went | the owner's item 128 (an iPhone's screens, 2026-12-23) | R80d-1 | low | wording | FIXED cc43548d (test_heavyset_verbs.py: 4 of 29 fail on 8c9cc806, none raise; test_workout_apps_window.py: 4 of 16): four numbered steps, a fifth with a code a day, and the plan's folder after them, all in view at 1100 and 760 px; 3 mutants killed | D604 |
| R80e-2 | The README gave HeavySet's steps in one paragraph inside Make a plan, with no picture of the iPhone | the owner's item 128 | R80d-3 | low | docs | FIXED 43df9246 (test_heavyset_readme.py: 6 of 14 fail on 8c9cc806, none raise; test_readme_images.py: 2 of 6): HeavySet, step by step, the panel's own words under five screens of an iPhone with a ring on each tap; heavyset.png re-made, its code read back by zbarimg to the same 800 bytes | D605 |
| R80e-3 | The way to skip Allow Paste was only in the panel's first-time view, not in the steps, where iOS asks | the owner's item 128 | R80b-1 | low | docs | FIXED cc43548d, b4435dbb (test_heavyset_readme.py): step 3 and the 0.1.27 entry name the setting, Paste from Other Apps, and its choice, Allow | D604 |
| R80f-1 | The README linked only Liftosaur's website, and HeavySet nowhere | the owner's item 133 | — | low | docs | FIXED 5f68615e (test_workout_apps_readme.py: 6 of 7 fail on 815d91af, none raise): one line an app, the App Store, Google Play and liftosaur.com for Liftosaur, the App Store for HeavySet, each address with no country and no tag | D606 |
| R80f-2 | HeavySet, step by step began with the shortcut and never said to get it or the app first | the owner's item 133 | R80e-2 | low | docs | FIXED 5f68615e (the same tests): its first line says to get both, with a link up to them | D606 |
| R80g-1 | A plan's HeavySet folder was inside one for every plan, which HeavySet never reuses | the owner's items 137–138 (an iPhone, 2026-12-25) | R80d-5 | low | other | FIXED abc1d8d5 (test_heavyset.py: 11 of 24 fail on de98661e, test_heavyset_verbs.py: 12 of 30, test_workout_apps_window.py: 2 of 16, none raise): one level, "/Vitruvian Plan of Dec 21 2026", in the text, the codes and every step; 5 mutants killed | D607 |
| R80g-2 | The README's words and HeavySet pictures gave the old folder path | the owner's items 137–138 | R80e-2 | low | docs | FIXED abc1d8d5, a3b0614f (test_heavyset_readme.py: 9 of 19 fail on de98661e, none raise): the name in every sentence, the panel's picture read by zbarimg to the 800 bytes that came in on the iPhone, the steps' picture six screens; the 0.1.26 entry no longer gives the path | D607, D608 |
| R80g-3 | The README's demo showed the window from before Ask your agent and Export to workout app | the owner's round 80g | R80c-5 | low | docs | FIXED 16d473b6 (test_readme_images.py: 1 of 7 fails on de98661e, none raise): 12.0 s and 1,617,068 bytes, from 1,661,938 | D608 |
| R80h-1 | Holds, carries and cardio never reached HeavySet, only a line that they stayed in the plan | the owner's items 147b, 148 and 150 (an iPhone, 2026-12-27) | R80-1 | medium | other | FIXED 17b5ae91 (test_heavyset.py: 20 of 36 fail on 1b01abd2, none raise): every exercise a line, timed work by its seconds, and Not in HeavySet names only what a line can't hold; every sample's codes read back by zbarimg; 17 mutants killed | D609 |
| R80h-2 | A timed exercise comes into HeavySet with its seconds hidden, and nothing said how to show them | the owner's item 150 | R80e-1 | medium | wording | FIXED 17b5ae91 (test_heavyset_verbs.py, test_workout_apps_window.py): the steps end on the switch, for the plan's own timed exercises, each once, in the panel, the README and the changelog; in view at 1100 and 760 px; 4 mutants killed | D609 |
| R80h-3 | A plan's folder counted every rewrite accepted that day: "Vitruvian Plan 20 of Dec 27 2026" | the owner's item 149 | R80-3 | medium | other | FIXED bb0e13c8 (test_heavyset_verbs.py: 20 of 37 fail on 1b01abd2, with R80h-1's, none raise): only a plan sent counts, a code shown or copied; twenty rewrites never sent, then one sent, has no number; 13 mutants killed | D610 |
| R80h-4 | The README said only the lifts go, and its HeavySet picture showed the plan without its plank and rowing | the owner's item 150 | R80g-2 | low | docs | FIXED 17b5ae91 (test_heavyset_readme.py: 7 of 22 fail on 1b01abd2, none raise): how each kind goes, the switch after the steps, heavyset.png made again as a code a day; the iPhone's screens kept, with a line that they are from before | D611 |
| R80h-5 | Six of the installed shell's files differed from lint/SHELL_SUMS after Omarchy's update, so tools/check.sh failed | R80h own runs | — | low | other | FIXED 6036f3c1: the tree lints clean against them, and the list records them | — |
| R80i-1 | The Timed Exercise line had no number, didn't say an exercise switched on before can be skipped, and didn't say what one looks like until then, so an import that worked could look failed | the owner's items 154, 157 and 158 (an iPhone, 2026-12-28) | R80h-2 | medium | wording | FIXED 037cf8da (test_heavyset_verbs.py: 4 of 37 fail on 66953700; test_workout_apps_window.py: 2 of 17; test_heavyset_readme.py; none raise): the next numbered step, for an exercise new to that HeavySet, where the switch is and what the line shows until it is on; the README adds a routine's list and a move on each side; 9 mutants killed | D612 |
| R80i-2 | The README named the switch in its text alone, with no picture of it | the owner's item 160 | — | low | docs | FIXED 037cf8da (test_heavyset_readme.py, test_readme_images.py: 2 of 7 fail on 66953700, none raise): heavyset-timed.png, the line before, the switch and the line after, said to be a test's farmer carry; heavyset.png made again | D613 |
| R80i-3 | The README and the export's steps said Quick Export's Detailed leaves out sleep as if for good; its maker calls it a bug and will fix it | the owner's items 155 and 159 | — | low | docs | FIXED 3f14684f (test_hae_readme.py fails first on 66953700): it currently does, a confirmed bug, so Summary for sleep; to be tried again after their update | D614 |
| R80i-4 | The README recommends Health Auto Export and names its price, but not that its maker gave the developer a free license | the owner's item 159 | — | low | docs | FIXED a903ee0e (test_hae_readme.py fails first on 66953700): one sentence beside the price | D614 |
| R80i-5 | An exercise of a fourth kind would go to HeavySet as timed work with no name of its own, past every test | the owner's item 160 | — | low | other | FIXED dc73f53d (test_heavyset.py): it holds already, so its proof is a mutant that adds one, killed by the new test alone | D615 |
| R80i-6 | Nothing here said when Vitruvian may write a word for timed work on a HeavySet line | the owner's items 156 and 159 | R80h-2 | low | other | FIXED 6df3cd33 (test_heavyset.py's grammar guard already refuses it): written down as not before HeavySet's help page documents one, and a mutant that writes "timed" on the line is killed | D612 |

## Unsure

**Merges I made where the review didn't name the repeat:**
- **R24-B10 = R33-M15** (a weigh-in can't be removed).
- **R24-B11 = R30-M19** (the 5% check).
- **R24-E9 = R30-E7** (round 33 says E-1 = r30 E7).
- **R24-E8 = R27-E8 and R30-E8.**
- **R24-F7 = R27-F8.**
- **R27-F7 = R33-F-5** (round 33 called it new).
- **R27-F1 = R30-F-3.**
- **R27-B8 = R33-B-9.**
- **R27-D5 = R30-D1-9.**
- **R27-D7 = R30-D1-6 and D1-7.** This row joins a memory blow-up and a one-bad-value failure; it may want splitting in two.
- **R24-#13 = R27-#14.** Round 27's recheck ties C14e to #14.

**Same or not:**
- **R24-F9 = R27-F2** follows round 27's own map ("F9: F2"), but the two read differently. One is a paste hint for clipboard agents; the other is a closed Codex terminal locking Add. Only the unshortenable wait is shared. R30-F-4 (dsh and freebuff "reading" for 10 minutes) may be the same as R24-F9.
- **R27-C14 and R33-H4** are kept as two rows. H4's rewrite-against-the-old-brief part is exactly C14.
- **R33-A-7** (a thin man's hold figure) may be the same as R30-M1's open "a hold that names a gain".

**Status unclear:**
- **Never named again after their review, so status is my reading:**
  - R24-B6, R27-F12 and R27-F13: not checked in code.
  - R24-F8 and R24-F14: still open in the code at 62b8e83.
  - R27-F7: OPEN.
  - R27-F10: R31 and R32 don't re-list it; R30 and R33 rendered at 1280 × 720 without clipping, and zoom (D297) may make it moot.
- **Fixed by disclosure:**
  - R24-#17: "400 Broadway" isn't scrubbed, and the README says so. Could be read as PARTLY.
  - R31-S2: the workaround's words are named not checked, not refused. R32 calls it fixed.
  - R24-D2: PARTLY, though D252 and D290 may count names as data as fixed.
- **R27-F5:** no report says the up-to-90-s print silence was fixed.
- **R30-M1–M4 and M6 are PARTLY because R32's 32 probes still pass.** Each probe is tied to a finding by round 33's notes. R32-S1 (the nonsense bad-weather line) matched no R30 id.

**Category calls:**
- R33-G-10 as a false claim (not verified).
- R33-M8, M9 and C1-14 as false claims ("limits ✓" shown), though round 33 rated them in the wording class.
- The other† rows become false claims if the owner rules on D174 B8 that way.

**Fixed rows with no test file:**
- R25-S1 (sha256 in the sweep).
- R24-E13 and R27-F14 (README).
- R27-E10 (e5ed15e).

**Not rows:**
- Round 72's L6, the WHOOP files an agent read under Other documents (decided, no change: D554).
- The installed shell's `Ui/BarWidget.qml` differing from `lint/SHELL_SUMS` (a warning in rounds 28–32).
- Round 26's "the bench was not rerun".
