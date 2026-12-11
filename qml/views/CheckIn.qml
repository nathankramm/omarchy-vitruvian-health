pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons
import ".."
import "../zoom.js" as Zoom

// Check-in (§9.4): one site per screen. Enter = check and next, Tab = skip an empty site (and keep a typed one),
// Esc = save what's done and stop. The engine decides "take a third" and
// "check this reading" from a dry run (D7); everything is saved once at the end, or when the
// check-in is left another way: the window keeps it through Definitions and saves it otherwise (D187).
// A finished site reopens from the side list with its readings, and ‹ Previous
// (or Shift+Tab in an empty first box) steps back one site; once confirmed again
// it returns to the site you were on (D152). Up and Down move between sites, as
// the list on the left: each moves exactly one site, Down checking what was typed first; Enter and Next
// go on to the next site that still needs a reading (round 25). Left and Right move between the readings
// at the text's edge (D157). A fitness test left empty is not done this time; "Fitness tests ›" on Health
// opens only them (D155). Every button has its own key, so there is no F6 (round 25, narrows D175).
// Scrolls when taller than the window, at full and half width (D136).
VScroll {
    id: root

    contentWidth: width
    contentHeight: Math.max(side.implicitHeight, main.visible ? main.implicitHeight : 0)

    property var host: null
    readonly property var card: root.host ? root.host.card : null
    property var sites: []
    property int index: 0
    property var done: ({})
    property var skipped: ({})
    // the person's answers, each for one exact reading: {site, reading (readings as typed and unit), day}. A box
    // changed, a site reopened or a check-in restored drops what no longer reads the same, so no answer is ever
    // carried to another reading (round 42, B1)
    property var confirmed: []
    // the reading the check questioned at each site ("Press Enter to keep it."), with its day: only Enter on that same
    // reading confirms it, so a leave by Esc, a tab or a close keeps it waiting (round 40, H1)
    property var asked: ({})
    // a first weight in an unlikely unit asks which it is (round 29): the units offered, each for the readings asked
    // about, and the unit chosen per site with the readings it was chosen for
    property var choices: []
    property string choicesDay: ""
    property var unitFor: ({})
    // the reading the message and the unit buttons are about, "" when they ask nothing
    property string question: ""
    // the answer a reopen set aside: put back when the site is left unchanged within the check-in (Tab "leaves it as
    // it was", D152), never by Enter, which asks again, nor by a way out of the check-in, which keeps it waiting
    property var setAside: null
    property bool needThird: false
    property string message: ""
    property bool saving: false
    // a reading typed and not entered, checked on its way to the save: leaving now takes it along (round 35, B-6)
    property bool checking: false
    // taken by the window: a check or a save that answers after this ends does nothing more
    property bool taken: false
    // this check-in's draft on disk (round 36, H1): kept at each reading entered, let go by its save
    property string draftId: ""
    // the site you were on while fixing an earlier one; -1 when not fixing (D152)
    property int returnTo: -1
    readonly property var site: root.index < root.sites.length ? root.sites[root.index] : null
    // each reading restored from an earlier day's check-in, with the day it is saved under (round 44, F7)
    readonly property var takenOn: root.card && root.card.checkin_draft ? (root.card.checkin_draft.taken_on || ({})) : ({})
    readonly property int boxes: root.site ? Math.max(root.site.readings, root.needThird ? 3 : 0) : 0

    function newDraftId() {
        return Date.now().toString(36) + "-" + Math.floor(Math.random() * 2176782336).toString(36);
    }

    function begin() {
        if (!root.card)
            return;
        const draft = root.host ? root.host.takeCheckinDraft() : null;
        if (draft !== null) {
            root.draftId = draft.id;
            root.restoreDraft(draft);
            return;
        }
        // one a leave couldn't save, kept on disk for this (round 36, H1); continued under a new id
        const kept = root.card.checkin_draft;
        if (kept !== null && kept.state === "kept") {
            root.draftId = root.newDraftId();
            root.restoreDraft(kept.draft);
            root.host.keepCheckin(root.draftNow());
            return;
        }
        root.draftId = root.newDraftId();
        var list = [];
        var all = root.card.checkin.sites;
        const fitnessOnly = root.host && root.host.checkinFitness;
        for (let i = 0; i < all.length; i++) {
            const fitness = all[i].cadence === "quarterly";
            const include = fitnessOnly ? fitness : (all[i].included || (fitness && root.card.checkin.fitness_due));
            if (include)
                list.push(all[i]);
        }
        root.sites = list;
        // a second check-in the same day starts at the first site with no reading of today's (round 40, G-6)
        root.index = Math.max(0, list.findIndex(s => s.saved_today !== true));
        root.resetBoxes();
    }

    // the check-in as it stands, for the window to keep when it is left another way than Esc (D187); null
    // while a save runs. Taking it empties the check-in, so what was entered is saved once.
    function takeDraft() {
        // a save already running ends on its own (it outlives the window) and lets this draft go; its answer then
        // changes nothing in a window that has moved on
        if (root.saving)
            root.taken = true;
        if (root.saving || root.taken || root.sites.length === 0)
            return null;
        const draft = root.draftNow();
        root.taken = true;
        root.done = ({});
        // and the boxes, so a typed reading is saved once too
        root.resetBoxes();
        return draft;
    }

    // the check-in as it stands, without taking it: what goes to disk at each reading entered
    function draftNow() {
        const typed = [];
        for (let i = 0; i < root.boxes; i++)
            typed.push(root.field(i) ? root.field(i).text : "");
        // a reading typed and not entered goes with it, saved as Esc saves it when the check-in is left by a tab or
        // the window closes (round 30, M16)
        const pendingId = root.typedPending();
        const pending = {};
        if (pendingId !== "")
            pending[pendingId] = root.spec();
        return {
            "id": root.draftId,
            "values": root.done,
            "pending": pending,
            "confirm": root.confirmed,
            "unitFor": root.unitFor,
            "fitness": root.host.checkinFitness,
            "sites": root.sites,
            "index": root.index,
            "skipped": root.skipped,
            "returnTo": root.returnTo,
            "needThird": root.needThird,
            "typed": typed
        };
    }

    // on disk at each reading entered: a shell that dies mid check-in loses none of them (round 36, R24-B6)
    onDoneChanged: {
        if (root.host && !root.taken && root.draftId !== "" && Object.keys(root.done).length > 0)
            root.host.keepCheckin(root.draftNow());
    }

    // back from Definitions: the same site, its boxes as they were typed
    function restoreDraft(draft) {
        root.sites = draft.sites;
        root.done = draft.values;
        // only answers for an exact reading: a bare site's id, as an older draft kept it, confirms nothing
        root.confirmed = (draft.confirm || []).filter(c => c !== null && typeof c === "object" && typeof c.site === "string");
        root.unitFor = draft.unitFor || ({});
        root.asked = ({});
        root.skipped = draft.skipped;
        root.returnTo = draft.returnTo;
        root.index = Math.min(draft.index, draft.sites.length - 1);
        root.resetBoxes();
        root.needThird = draft.needThird;
        Qt.callLater(function () {
            for (let r = 0; r < draft.typed.length; r++) {
                if (root.field(r))
                    root.field(r).text = draft.typed[r];
            }
        });
    }

    // the three entry boxes, by slot; only the first `boxes` show
    property var fields: []

    function registerBox(i, box) {
        const next = root.fields.slice();
        next[i] = box;
        root.fields = next;
    }

    function field(i) {
        return i < root.fields.length ? root.fields[i] : null;
    }

    function resetBoxes() {
        root.needThird = false;
        root.message = "";
        root.choices = [];
        root.question = "";
        root.setAside = null;
        for (let i = 0; i < root.fields.length; i++) {
            if (root.fields[i])
                root.fields[i].clear();
        }
        // the boxes may register after this view completes; a check-in the window took is gone by then
        Qt.callLater(function () {
            if (!root.taken && root.field(0))
                root.field(0).take();
        });
    }

    // the text as typed: the engine reads 35 3/4, 35¾, 35.75 (D69)
    function readings() {
        const out = [];
        for (let i = 0; i < root.boxes; i++) {
            const f = root.field(i);
            if (f && f.text.trim() !== "")
                out.push(f.text.trim());
        }
        return out;
    }

    function spec() {
        return {
            "readings": root.readings(),
            "unit": root.unitOf(root.site)
        };
    }

    function unitOf(site) {
        const chosen = site ? root.unitFor[site.id] : undefined;
        return site ? (chosen ? chosen.unit : site.unit) : "";
    }

    // the sites with an answer, by id
    function confirmedSites() {
        return root.confirmed.map(c => c.site);
    }

    function unconfirm(id) {
        root.confirmed = root.confirmed.filter(c => c.site !== id);
    }

    function confirmReading(id, reading, day) {
        root.confirmed = root.confirmed.filter(c => c.site !== id).concat([
            {
                "site": id,
                "reading": reading,
                "day": day
            }
        ]);
    }

    // a box's text changed, typed or filled: an answer, a question or a chosen unit for another reading goes, and the
    // reading as it reads now is checked afresh (round 42, B1). A site reopened starts from empty boxes, so it is
    // asked again too
    function boxChanged() {
        if (!root.site || root.taken)
            return;
        const id = root.site.id;
        const typed = JSON.stringify(root.readings());
        if (root.unitFor[id] && root.unitFor[id].readings !== typed) {
            const units = Object.assign({}, root.unitFor);
            delete units[id];
            root.unitFor = units;
        }
        const now = JSON.stringify(root.spec());
        if (root.confirmed.some(c => c.site === id && JSON.stringify(c.reading) !== now))
            root.unconfirm(id);
        // an edit after a reopen, even back to the same number, drops the answer the reopen set aside
        if (root.setAside !== null && root.setAside.site === id && JSON.stringify(root.setAside.reading) !== now)
            root.setAside = null;
        if (root.asked[id] && root.asked[id].reading !== now) {
            const asked = Object.assign({}, root.asked);
            delete asked[id];
            root.asked = asked;
        }
        if (root.question !== "" && root.question !== now) {
            root.question = "";
            root.message = "";
            root.choices = [];
        }
    }

    // "82 kg" from "Is that 82 lb or 82 kg?": that unit for those readings, kept, and checked again as it is (round
    // 29). A button speaks of the number it shows: a box edited since is checked as it reads now (round 42, B1)
    function choose(choice) {
        const id = root.site.id;
        const typed = root.readings();
        root.choices = [];
        root.question = "";
        if (JSON.stringify(choice.readings || null) !== JSON.stringify(typed)) {
            root.check(false);
            return;
        }
        const units = Object.assign({}, root.unitFor);
        units[id] = {
            "unit": choice.unit,
            "readings": JSON.stringify(typed)
        };
        root.unitFor = units;
        root.confirmReading(id, root.spec(), root.choicesDay);
        root.check(false);
    }

    // a fitness test is optional: an empty box is not done this time, nothing is saved (D155)
    readonly property bool optional: root.site !== null && root.site.cadence === "quarterly"

    // `down`: Down's check, which moves one site; Enter's and Next's go to the next site needing a reading. `again`:
    // Enter or Next, which keeps a reading the check questioned; Down and Tab never do
    function check(down, again) {
        if (!root.site)
            return;
        if (root.readings().length === 0) {
            if (root.optional)
                root.advance();
            else
                // Next on an empty box said nothing (round 33, G-11): the way on, in the hint line's words
                root.message = "Type a reading, or press Tab to skip it.";
            return;
        }
        const id = root.site.id;
        const now = JSON.stringify(root.spec());
        // a site entered again is checked again
        if (root.done[id] && JSON.stringify(root.done[id]) !== now)
            root.unconfirm(id);
        if (again === true && root.asked[id] && root.asked[id].reading === now)
            root.confirmReading(id, root.spec(), root.asked[id].day);
        var values = {};
        values[id] = root.spec();
        // under its draft's id: a reading carried from an earlier day is checked under that day, as it is saved
        var payload = {
            "dry_run": true,
            "values": values,
            "confirm": root.confirmed,
            "draft_id": root.draftId
        };
        root.host.run(["checkin-save", JSON.stringify(payload)], function (result, code) {
            // the window took the check-in, or another site was opened while this one was checked (D152)
            if (root.taken || !root.site || root.site.id !== id)
                return;
            root.choices = [];
            var r = result && result.results ? result.results[id] : null;
            if (!r) {
                root.message = result && result.error ? result.error : "Vitruvian could not check that reading. Try again.";
                return;
            }
            if (r.status === "ok") {
                const next = Object.assign({}, root.done);
                next[root.site.id] = root.spec();
                root.done = next;
                const unskipped = Object.assign({}, root.skipped);
                delete unskipped[root.site.id];
                root.skipped = unskipped;
                if (down === true)
                    root.step(1);
                else
                    root.advance();
            } else if (r.status === "needs_third") {
                root.needThird = true;
                root.message = r.reason;
                if (root.field(2))
                    root.field(2).take();
            } else if (r.status === "confirm") {
                const asked = Object.assign({}, root.asked);
                asked[id] = {
                    "reading": JSON.stringify(values[id]),
                    "day": result.date
                };
                root.asked = asked;
                root.question = JSON.stringify(values[id]);
                root.message = r.reason + " Press Enter to keep it.";
            } else if (r.status === "ask") {
                root.question = JSON.stringify(values[id]);
                root.choicesDay = result.date;
                root.message = r.reason;
                root.choices = r.choices || [];
            } else {
                root.message = r.reason || "";
            }
        });
    }

    // reopens site i with what was entered there; the rules run again on what is confirmed (D152)
    function reopen(i) {
        if (root.saving || i < 0 || i >= root.sites.length || i === root.index)
            return;
        root.putBack();
        if (root.returnTo < 0)
            root.returnTo = root.index;
        root.index = i;
        if (i === root.returnTo) {
            root.returnTo = -1;
            root.resetBoxes();
            return;
        }
        const id = root.sites[i].id;
        const answer = root.confirmed.find(c => c.site === id) || null;
        root.resetBoxes();
        root.fillBoxes(id);
        // a reopen sets the site's answer aside: Enter on the reading asks again before it is kept (round 42, B1)
        root.unconfirm(id);
        const asked = Object.assign({}, root.asked);
        delete asked[id];
        root.asked = asked;
        root.setAside = answer;
    }

    // the answer a reopen set aside, back with its reading when the site is left with the box reading exactly as answered
    function putBack() {
        const answer = root.setAside;
        root.setAside = null;
        if (answer !== null && root.site && root.site.id === answer.site && JSON.stringify(root.spec()) === JSON.stringify(answer.reading))
            root.confirmReading(answer.site, answer.reading, answer.day);
    }

    // a site in the list, clicked: one with readings, or the one you were on, reopens; any other opens empty, and
    // Enter there goes on to the next site that needs a reading, as it does anywhere
    function jump(i) {
        if (root.saving || i < 0 || i >= root.sites.length || i === root.index)
            return;
        if (root.done[root.sites[i].id] !== undefined || i === root.returnTo) {
            root.reopen(i);
            return;
        }
        root.putBack();
        root.returnTo = -1;
        root.index = i;
        root.resetBoxes();
    }

    // what was entered at this site, back in its boxes
    function fillBoxes(id) {
        const was = root.done[id];
        if (!was)
            return;
        root.needThird = was.readings.length > root.site.readings;
        for (let r = 0; r < was.readings.length; r++) {
            if (root.field(r))
                root.field(r).text = was.readings[r];
        }
        // the reading in its own unit, never the site's: "91 kg" read "91 lb" after Definitions and Back (round 42, B1)
        if (was.unit && was.unit !== root.site.unit) {
            const units = Object.assign({}, root.unitFor);
            units[id] = {
                "unit": was.unit,
                "readings": JSON.stringify(root.readings())
            };
            root.unitFor = units;
        }
    }

    function previous() {
        root.reopen(root.index - 1);
    }

    // Down: exactly one site on, what was typed checked first ("take a third" and "check this reading" run);
    // with every box empty, or nothing changed, it just moves (round 25)
    function down() {
        if (root.readings().length === 0 || JSON.stringify(root.done[root.site.id] || null) === JSON.stringify(root.spec()))
            root.step(1);
        else
            root.check(true);
    }

    // one site that way, its readings back in its boxes when it has some
    function step(by) {
        const to = root.index + by;
        if (to < 0)
            return;
        if (to >= root.sites.length) {
            root.finish();
            return;
        }
        if (root.done[root.sites[to].id] !== undefined || to === root.returnTo) {
            root.reopen(to);
            return;
        }
        root.putBack();
        root.index = to;
        root.resetBoxes();
    }

    // the next site after `from` with no reading and not skipped; past the last, the end
    function nextNeeding(from) {
        for (let i = from + 1; i < root.sites.length; i++) {
            const id = root.sites[i].id;
            if (root.done[id] === undefined && root.skipped[id] !== true && root.sites[i].saved_today !== true)
                return i;
        }
        return root.sites.length;
    }

    // Left and Right at a box's edge: the reading before or after it on this site (D157)
    function sideways(slot, step) {
        const to = slot + step;
        if (to < 0 || to >= root.boxes || !root.field(to))
            return;
        root.field(to).take(step > 0);
    }

    // back to the site you were on, after fixing an earlier one
    function resume() {
        root.putBack();
        root.index = root.returnTo;
        root.returnTo = -1;
        root.resetBoxes();
    }

    function skip() {
        if (!root.site)
            return;
        // Tab while fixing leaves the site as it was, its answer included
        if (root.returnTo >= 0) {
            root.resume();
            return;
        }
        // a reading typed in is kept and checked, as Enter does: Tab only skips an empty site (round 33, M16: Tab through
        // every site saved nothing, and nothing said so)
        if (root.readings().length > 0) {
            root.check();
            return;
        }
        var next = Object.assign({}, root.skipped);
        next[root.site.id] = true;
        root.skipped = next;
        root.advance();
    }

    function advance() {
        root.returnTo = -1;
        root.index = root.nextNeeding(root.index);
        if (root.index >= root.sites.length) {
            root.finish();
            return;
        }
        root.resetBoxes();
    }

    // a save that failed: everything typed stays, and past the last site the view goes back to it,
    // so Enter tries again (D175)
    function saveFailed() {
        // past the last site, back to it first: resetting its boxes clears the message
        if (root.index >= root.sites.length) {
            root.index = root.sites.length - 1;
            root.resetBoxes();
            root.fillBoxes(root.site.id);
        }
        // above the buttons, where the save was asked for (round 18)
        root.message = "The check-in was not saved. Try again.";
    }

    // some sites saved and some not: the rest stay, the first of them open, and the message names them
    function notSaved(left) {
        var kept = {};
        for (const id of left)
            kept[id] = root.done[id];
        root.done = kept;
        const names = root.sites.filter(s => left.indexOf(s.id) >= 0).map(s => s.label);
        root.returnTo = -1;
        root.index = root.sites.findIndex(s => s.id === left[0]);
        root.resetBoxes();
        root.fillBoxes(left[0]);
        root.message = names.join(", ") + (names.length > 1 ? " were" : " was") + " not saved. Check and press Enter, then Esc to save.";
    }

    // the site whose boxes hold a reading not yet entered, or "": "Save what's done and stop" saves it too
    // (round 28, review #24: a waist typed but not entered was dropped under "Your check-in is saved.")
    function typedPending() {
        if (!root.site || root.readings().length === 0)
            return "";
        const id = root.site.id;
        if (root.done[id] && JSON.stringify(root.done[id]) === JSON.stringify(root.spec()))
            return "";
        return id;
    }

    function finish() {
        if (root.saving || root.checking)
            return;
        const id = root.typedPending();
        if (id === "") {
            root.finishNow();
            return;
        }
        // checked as Enter checks it; one that doesn't pass waits, named, never dropped in silence
        var values = {};
        values[id] = root.spec();
        root.checking = true;
        root.host.run(["checkin-save", JSON.stringify({
                "dry_run": true,
                "values": values,
                "confirm": root.confirmed,
                "draft_id": root.draftId
            })], function (result, code) {
            // a tab clicked while it was checked took the check-in, this reading with it (round 35, B-6)
            if (root.taken)
                return;
            root.checking = false;
            const r = result && result.results ? result.results[id] : null;
            if (r && r.status === "ok") {
                const next = Object.assign({}, root.done);
                next[id] = values[id];
                root.done = next;
                root.finishNow();
            } else {
                root.leaveWaiting();
            }
        });
    }

    // the window after the check-in: the first one during onboarding goes on to the step after it (D187), or, with a
    // reading waiting, back to its own step, where the notice's Start check-in is (round 51: on the agent step it named
    // a button no step showed)
    function backTo(waiting) {
        if (root.host.onboarding)
            root.host.onboardingStep = waiting ? "checkin" : "agent";
        return root.host.checkinFitness ? "health" : (root.host.onboarding ? "onboarding" : "body");
    }

    // a reading in the box that didn't pass: the window hands the check-in to the engine's leave, as a tab does. It
    // saves what is confirmed, keeps that reading waiting for Start check-in, and its notice says which and why. Saved
    // here, the reading was dropped with a line beside the button (round 42, B1)
    function leaveWaiting() {
        root.host.go(root.backTo(true));
    }

    function finishNow() {
        const back = root.backTo();
        const said = root.host.checkinFitness ? "Your fitness tests are saved." : "Your check-in is saved.";
        if (Object.keys(root.done).length === 0) {
            root.host.go(back);
            return;
        }
        root.saving = true;
        root.host.notice = "";
        var payload = {
            "values": root.done,
            "confirm": root.confirmed,
            "draft_id": root.draftId
        };
        root.host.run(["checkin-save", JSON.stringify(payload)], function (result, code) {
            if (root.taken)
                return;
            root.saving = false;
            // `saved` lists what was written: a site missing from it is a save that failed, named (round 25)
            const saved = result && result.saved ? result.saved : [];
            const left = Object.keys(root.done).filter(id => saved.indexOf(id) < 0);
            if (saved.length > 0 && left.length === 0) {
                root.done = ({});
                // what the boxes held is saved now: leaving must not save it again (round 30, M16)
                root.resetBoxes();
                root.host.go(back);
                // beside the button that starts the next one (round 18)
                root.host.report(back, "checkin", said, true);
            } else if (left.length > 0 && result && result.results) {
                // a reading the engine answered but didn't save (one still to confirm) is named, never "try again"
                root.notSaved(left);
            } else {
                root.saveFailed();
            }
        });
    }

    Component.onCompleted: root.begin()

    Column {
        id: side
        width: Zoom.px(parent, Style.space(220))
        spacing: Zoom.px(parent, Style.spacing.xs)

        Repeater {
            model: root.sites
            delegate: VLink {
                id: entry
                required property var modelData
                required property int index
                readonly property bool finished: root.done[entry.modelData.id] !== undefined || entry.modelData.saved_today === true
                readonly property bool passed: root.skipped[entry.modelData.id] === true
                objectName: "site-" + entry.modelData.id
                width: side.width
                text: (entry.index === root.index ? "▸ " : (entry.finished ? "✓ " : (entry.passed ? "– " : "   "))) + entry.modelData.label
                font.bold: entry.index === root.index
                dim: entry.index !== root.index
                // the marker in words (D176)
                Accessible.name: entry.modelData.label + (entry.index === root.index ? ", current" : (entry.finished ? ", done" : (entry.passed ? ", skipped" : "")))
                // a finished site, or the one you were on, reopens with a click (D152); any other opens as Down reaches
                // it: the list looked clickable and did nothing there (round 35, G-8)
                enabled: entry.index !== root.index
                onClicked: root.jump(entry.index)
            }
        }
    }

    Column {
        id: main
        anchors.left: side.right
        anchors.leftMargin: Zoom.px(parent, Style.space(32))
        anchors.right: parent.right
        spacing: Zoom.px(parent, Style.spacing.lg)
        visible: root.site !== null

        VText {
            text: root.site ? root.site.label : ""
            font.pixelSize: Zoom.px(parent, Style.font.display)
            font.bold: true
        }
        // where the tape sites start: one side, never both (round 63)
        VText {
            objectName: "checkin-side"
            visible: root.site !== null && root.site.lead !== ""
            width: Math.min(main.width, root.measure)
            text: root.site ? root.site.lead : ""
            font.pixelSize: Zoom.px(parent, Style.font.title)
            font.bold: true
        }
        VText {
            width: Math.min(main.width, root.measure)
            text: root.site ? root.site.instruction : ""
            font.pixelSize: Zoom.px(parent, Style.font.title)
        }
        // each row of the entry wraps where the window is narrow for its zoom, never past the edge (round 32)
        Flow {
            width: main.width
            spacing: Zoom.px(parent, Style.space(32))
            VText {
                text: root.site && root.site.last !== "" ? "Last: " + root.site.last : "First time"
                dim: true
            }
            VText {
                text: root.site && root.site.ideal !== "" ? "Ideal at your height: " + root.site.ideal : ""
                dim: true
            }
            VText {
                objectName: "checkin-taken-on"
                text: root.site && root.takenOn[root.site.id] !== undefined ? root.takenOn[root.site.id] : ""
                visible: text !== ""
            }
        }

        // label above each box, the unit outside it, a width that fits any theme font (D75)
        TextMetrics {
            id: widest
            font.family: Style.font.family
            font.pixelSize: Zoom.px(root, Style.font.title)
            text: "0000.00"
        }
        FontMetrics {
            id: labelFont
            font.family: Style.font.family
            font.pixelSize: Zoom.px(root, Style.font.body)
        }

        // every reading's column as wide as the widest, label or box, so the boxes sit evenly apart (round 18)
        readonly property real slotWidth: {
            const labels = root.site ? root.site.boxes.concat([root.site.third_label]) : [];
            const box = Math.max(Zoom.px(parent, Style.space(110)), widest.width + Zoom.px(parent, Style.spacing.controlPaddingX) * 2 + Zoom.px(parent, Style.space(12))) + Zoom.px(parent, Style.spacing.sm) + labelFont.advanceWidth(root.unitOf(root.site));
            return Math.max.apply(null, [box].concat(labels.map(l => labelFont.advanceWidth(l))));
        }

        // two spaces' worth more between readings, so a long label reads apart from the next (round 18)
        Flow {
            width: main.width
            spacing: Zoom.px(parent, Style.space(24))
            Repeater {
                model: 3
                delegate: Column {
                    id: slot
                    required property int index
                    visible: slot.index < root.boxes
                    width: main.slotWidth
                    spacing: Zoom.px(parent, Style.spacing.xs)
                    VText {
                        text: root.site ? (slot.index < root.site.boxes.length ? root.site.boxes[slot.index] : root.site.third_label) : ""
                        dim: true
                    }
                    Row {
                        spacing: Zoom.px(parent, Style.spacing.sm)
                        VField {
                            id: box
                            width: Math.max(Zoom.px(parent, Style.space(110)), widest.width + Zoom.px(parent, Style.spacing.controlPaddingX) * 2 + Zoom.px(parent, Style.space(12)))
                            label: root.site ? root.site.label + " reading " + (slot.index + 1) + ", " + root.unitOf(root.site) : ""
                            onTextChanged: root.boxChanged()
                            onAccepted: root.check(false, true)
                            onSkipped: root.skip()
                            onEscaped: root.finish()
                            // Up: the previous site, reopened with its readings, the keyboard in its first box (D157)
                            onUp: root.previous()
                            onDown: root.down()
                            onLeftEdge: root.sideways(slot.index, -1)
                            onRightEdge: root.sideways(slot.index, 1)
                            onBack: {
                                if (slot.index === 0)
                                    root.previous();
                                else if (root.field(slot.index - 1))
                                    root.field(slot.index - 1).take();
                            }
                            Component.onCompleted: root.registerBox(slot.index, box)
                        }
                        VText {
                            anchors.verticalCenter: parent.verticalCenter
                            text: root.unitOf(root.site)
                        }
                    }
                }
            }
        }

        VText {
            visible: root.optional
            text: "Leave it empty if you did not do this test."
            dim: true
            font.pixelSize: Zoom.px(parent, Style.font.caption)
        }

        VText {
            // gone once the message under it says the same, in its own words (round 18)
            visible: root.site !== null && root.site.allowable !== "" && root.boxes >= 2 && !root.needThird
            text: root.site ? "If two readings differ by more than " + root.site.allowable + ", take a third." : ""
            dim: true
            font.pixelSize: Zoom.px(parent, Style.font.caption)
        }

        VText {
            width: Math.min(main.width, root.measure)
            visible: root.message !== ""
            text: root.message
            color: root.host ? root.host.attention : Commons.Color.urgent
        }

        Flow {
            width: main.width
            visible: root.choices.length > 0
            spacing: Zoom.px(parent, Style.spacing.lg)
            Repeater {
                model: root.choices
                delegate: VButton {
                    required property var modelData
                    objectName: "checkin-unit-" + modelData.unit
                    text: modelData.label
                    onClicked: root.choose(modelData)
                }
            }
        }

        VText {
            width: Math.min(main.width, root.measure)
            visible: root.returnTo >= 0 && root.returnTo < root.sites.length
            text: "Changing an earlier entry. Enter keeps the change and goes on to the next site that needs a reading; Tab leaves it as it was."
            dim: true
        }

        Flow {
            width: main.width
            spacing: Zoom.px(parent, Style.spacing.lg)
            VButton {
                objectName: "checkin-previous"
                text: "‹ Previous"
                enabled: root.index > 0
                onClicked: root.previous()
            }
            VButton {
                objectName: "checkin-save"
                text: "Next"
                primary: true
                onClicked: root.check(false, true)
            }
            VButton {
                text: "Skip"
                onClicked: root.skip()
            }
            VButton {
                objectName: "checkin-stop"
                text: "Save what's done and stop"
                onClicked: root.finish()
            }
        }
        // each " · " keeps its dot with the key before it, so no line starts with one, and a key stays with what
        // it does: a line breaks only after a dot (round 18), never inside "save what's done and stop" (round 64)
        VText {
            width: Math.min(main.width, root.measure)
            text: "↑\u00a0↓\u00a0=\u00a0move\u00a0· Enter\u00a0=\u00a0next\u00a0· ←\u00a0→\u00a0=\u00a0readings\u00a0· Tab\u00a0=\u00a0skip\u00a0· Esc\u00a0=\u00a0save\u00a0what's\u00a0done\u00a0and\u00a0stop"
            dim: true
            font.pixelSize: Zoom.px(parent, Style.font.caption)
        }
    }
}
