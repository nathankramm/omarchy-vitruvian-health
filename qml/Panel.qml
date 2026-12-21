pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Io
import qs.Commons
import qs.Commons as Commons
import "zoom.js" as Zoom

// The Vitruvian window (§9.4): an Item that owns a FloatingWindow, the
// dev-gallery pattern (D2). open(payload) picks the view; the bar widget sends
// its settings in every payload (D3).
Item {
    id: root

    readonly property string pluginId: "io.github.nathankramm.vitruvian"
    property var shell: null
    property bool closingFromHost: false
    property string view: ""
    property string pendingView: ""
    // the bar menu's Ask your agent or Make a plan: "ask" or "coach", asked once the window is up (round 69)
    property string pendingConfirm: ""
    // Your setup shown in place of the Plan tab's content (D124); Save starts the plan when
    // Make a plan opened it
    property bool setupEditing: false
    property bool startAfterSave: false
    // Your details opened by Make a plan (no birth year yet, D163): its Save starts the plan
    property bool startAfterDetails: false
    // "fitness" is the check-in with only the fitness tests, started from Health (D155)
    property bool checkinFitness: false
    // a check-in left for Definitions (D187): kept whole for ‹ Back. Left any other way, it is saved by the engine on
    // its own (round 36, H1): Omarchy unloads this window the moment it hides, and a save it ran died with it
    property var checkinDraft: null
    // the drafts this window's check-ins kept on disk; any other one still open is a window's that died with it
    property var draftIds: []
    // the last notice of the card's this window showed (`window_notice`, what leaving a check-in saved)
    property int noticeShown: 0
    // onboarding runs from its first step to its last, the first check-in included: no tabs until it ends,
    // and the check-in returns to the step after it (D187)
    property bool onboarding: false
    property string onboardingStep: ""
    property bool wantStart: false
    // Ask your agent is offered where the card's right-click menu offers it: once a height is saved (D524)
    readonly property bool askOffered: root.card !== null && root.card.menu !== undefined && root.card.menu.items.some(i => i.id === "ask")
    property string notice: ""
    // good news ("Saved", "Copied", "Imported"): the normal color, never the attention color, which
    // stays for problems (D187)
    property bool noticeGood: false
    // "Choose an agent ›" after the notice: Ask your agent with no agent set (D524)
    property bool noticePick: false
    // "Rewrite plan ›" after the notice, the engine's words: Undo put back the days of a plan written for the agent's
    // (round 71)
    property string noticeRewrite: ""
    // a notice set anew is a problem until its good news is said after the text, and has no link until one is set
    onNoticeChanged: {
        root.noticeGood = false;
        root.noticePick = false;
        root.noticeRewrite = "";
    }
    // what a control just did, for the view to paint beside that control (round 18): {view, slot, text,
    // good, link, file, pick, closes}. The notice line under the header keeps only what the header's own controls
    // and the window caused. Each stays until ×, its way on, or the next one (round 78, item 103)
    property var result: null
    // the engine's error the person closed with ×: said again only when it changes
    property string closedError: ""
    // "Nothing has changed since your plan was written." holds only while Your setup stays as it is: an Undo, or
    // Ask's agent changing the days, takes its question away (round 70, round 77)
    readonly property string setupLine: root.card !== null && root.card.plan ? root.card.plan.profile_line : ""
    onSetupLineChanged: {
        if (root.agentConfirm !== null && root.agentConfirm.job === "current")
            root.cancelAgent();
    }
    // the view Definitions was opened from; Back returns there (D135)
    property string returnView: "body"
    // where the reference was opened from, and the entry it opened at (D149)
    property real returnY: 0
    property string referenceMetric: ""
    // the group a link opened it at, its title at the top (D186)
    property string referenceGroup: ""
    readonly property var card: engine.card
    // for the views: the attention color even without a card (D68)
    readonly property color attention: engine.attentionColor

    // the tabs, each a view by its name: "Body" opens "body"
    readonly property var tabs: ["Body", "Health", "Plan", "Records"]

    Engine {
        id: engine
        // each job ends on its own result only, never on another's (D112)
        onJobDone: kind => root.finishJob(kind)
        onBusyChanged: {
            if (engine.busy)
                root.painted = false;
        }
    }

    // the page shown and painted, for tools/live_shots.sh (round 65, K4): a frame drawn after its view loaded on the
    // card with no engine run in flight; a picture waits for it, never for a clock
    property bool painted: false
    onViewChanged: root.painted = false
    // a window made larger or smaller lays its page out again: painted once that is drawn
    Connections {
        target: window
        function onWidthChanged() {
            root.painted = false;
        }
        function onHeightChanged() {
            root.painted = false;
        }
    }
    Connections {
        target: viewLoader.Window.window
        ignoreUnknownSignals: true
        function onFrameSwapped() {
            if (!root.painted && window.visible && viewLoader.status === Loader.Ready && root.card !== null && !engine.busy)
                root.painted = true;
        }
    }

    // the window's own screenshot aid: what it shows and whether it is painted, never a value of the record
    IpcHandler {
        target: "io.github.nathankramm.vitruvian.window"

        function status(): string {
            return JSON.stringify({
                "shown": window.visible,
                "view": root.view,
                "setup": root.setupEditing,
                "painted": root.painted
            });
        }
    }

    // the bar widget's settings as shell.json's bar layout holds them, which the shell hands every plugin (its
    // `barConfig`): Units and Data folder reach a window summoned without the bar's payload (round 37, R24-F8)
    function barSettings() {
        const layout = root.shell && root.shell.barConfig ? root.shell.barConfig.layout : null;
        if (!layout || typeof layout !== "object")
            return {};
        for (const section in layout) {
            const entries = Array.isArray(layout[section]) ? layout[section] : [];
            for (const entry of entries) {
                if (entry !== null && typeof entry === "object" && entry.id === root.pluginId)
                    return entry;
            }
        }
        return {};
    }

    // the height Hyprland leaves a window on the window's screen, in logical px: the monitor's height less what its
    // bars reserve (`reserved` is left, top, right, bottom); 0 where nothing says (offscreen, another compositor)
    readonly property var monitor: window.screen ? Hyprland.monitorFor(window.screen) : null
    // what Hyprland says of that monitor (a bench sets its own)
    property var monitorInfo: root.monitor ? root.monitor.lastIpcObject : null
    readonly property real freeHeight: {
        const o = root.monitorInfo;
        if (!o || !Array.isArray(o.reserved) || o.reserved.length !== 4 || !(o.scale > 0) || !(o.height > 0))
            return 0;
        // a monitor turned a quarter shows its width as its height
        const tall = o.transform % 2 === 1 ? o.width : o.height;
        return Math.max(0, Math.floor(tall / o.scale) - o.reserved[1] - o.reserved[3]);
    }

    // the folder and units the window's engine reads, for a bench
    readonly property string dataPath: engine.dataPath
    readonly property string units: engine.units

    function open(payloadJson) {
        root.closingFromHost = false;
        var p = {};
        try {
            p = JSON.parse(String(payloadJson || "{}")) || {};
        } catch (e) {
            p = {};
        }
        // the bar sends its settings; a summon without them (Omarchy's menu, a key) reads the widget's own entry
        const own = root.barSettings();
        if (typeof p.dataPath === "string")
            engine.dataPath = p.dataPath;
        else if (typeof own.dataPath === "string")
            engine.dataPath = own.dataPath;
        if (typeof p.units === "string")
            engine.units = p.units;
        else if (typeof own.units === "string")
            engine.units = own.units;
        root.pendingView = typeof p.view === "string" ? p.view : "";
        root.pendingConfirm = p.confirm === "ask" || p.confirm === "coach" ? p.confirm : "";
        root.wantStart = true;
        root.painted = false;
        window.visible = true;
        root.applyStart();
        engine.refresh();
    }

    // Host-initiated close (`shell hide`): the host already knows.
    function close() {
        root.closingFromHost = true;
        window.visible = false;
        root.closingFromHost = false;
    }

    // User-initiated close: tell the shell so toggle stays consistent.
    function requestClose() {
        if (root.shell && typeof root.shell.hide === "function")
            root.shell.hide(root.pluginId);
        else
            window.visible = false;
    }

    function applyStart() {
        if (!root.wantStart || root.card === null)
            return;
        root.wantStart = false;
        root.go(root.startView());
        root.showWindowNotice();
        // the bar menu's Ask your agent and Make a plan end at the window's own question, as its buttons do: the bar
        // never opens an agent itself (round 69)
        const confirm = root.pendingConfirm;
        root.pendingConfirm = "";
        if (confirm === "ask")
            root.askAgent();
        else if (confirm === "coach")
            root.coach();
    }

    // a page only a tab opens waits for setup, as the tabs do: before it, a page call opens setup (round 65)
    function startView() {
        const want = root.pendingView !== "" ? root.pendingView : root.card.start_view;
        const tabbed = ["body", "health", "plan", "setup", "records"].indexOf(want) >= 0;
        return tabbed && root.card.body === null ? "onboarding" : want;
    }

    // what leaving a check-in saved, said once in the window, then taken down (round 36, H1)
    function showWindowNotice() {
        const n = root.card ? root.card.window_notice : null;
        if (n === null || !window.visible || root.wantStart || n.id === root.noticeShown)
            return;
        root.noticeShown = n.id;
        root.notice = n.text;
        root.noticeGood = n.good;
        engine.run(["checkin-draft", "seen", JSON.stringify({
                "notice": n.id
            })], null);
    }

    // a draft still open on disk that no check-in of this window kept: the window it ran in was closed or died
    // before it was left (a shell restart), so it is left now, as that close would have
    function leaveStaleDraft() {
        const kept = root.card ? root.card.checkin_draft : null;
        if (kept === null || kept.state !== "open" || root.draftIds.indexOf(kept.id) >= 0)
            return;
        root.draftIds = root.draftIds.concat([kept.id]);
        Quickshell.execDetached(engine.detached(["checkin-draft", "leave", JSON.stringify({
                "id": kept.id
            })]));
    }

    // the check-in as it stands, on disk at each reading entered (round 36: R24-B6, a shell restart lost it)
    function keepCheckin(draft) {
        if (root.draftIds.indexOf(draft.id) < 0)
            root.draftIds = root.draftIds.concat([draft.id]);
        engine.run(["checkin-draft", "keep", JSON.stringify({
                "id": draft.id,
                "draft": draft
            })], null);
    }

    // a draft with something entered or typed in it
    function draftHolds(draft) {
        return Object.keys(draft.values || {}).length > 0 || Object.keys(draft.pending || {}).length > 0;
    }

    function takeCheckinDraft() {
        const draft = root.checkinDraft;
        root.checkinDraft = null;
        return draft;
    }

    // leaving the check-in, or Definitions opened from it, for `name` ("" when the window closes): Definitions
    // and the check-in itself keep it whole; anything else saves what was entered, as Esc does (D187)
    function leaveCheckin(name) {
        if (root.view === "checkin" && viewLoader.item && viewLoader.item.takeDraft) {
            const taken = viewLoader.item.takeDraft();
            // an empty check-in never takes the place of one kept after a failed save (round 33, M19)
            if (taken !== null && (root.checkinDraft === null || root.draftHolds(taken)))
                root.checkinDraft = taken;
        }
        if (root.checkinDraft === null || name === "reference" || name === "checkin" || name === "fitness")
            return;
        // detached, in the engine's own process: it outlives this window, which Omarchy unloads as it hides. What it
        // saved comes back as the card's window_notice, and a draft it couldn't save waits on disk for Start check-in
        const draft = root.takeCheckinDraft();
        if (!draft.id)
            return;
        Quickshell.execDetached(engine.detached(["checkin-draft", "leave", JSON.stringify({
                "id": draft.id,
                "draft": draft
            })]));
    }

    Connections {
        target: engine
        function onCardChanged() {
            root.applyStart();
            root.leaveStaleDraft();
            root.showWindowNotice();
        }
    }

    // a check-in still open when this window goes without hiding first (another shell unloading it) is left too
    Component.onDestruction: root.leaveCheckin("")

    // the footer link opens every entry as one line; a metric's name opens its entry (D149);
    // a link about a whole group opens at its title (D186)
    function openReference(metric, group) {
        if (root.view !== "reference") {
            root.returnView = root.view !== "" ? root.view : "body";
            root.returnY = viewLoader.item ? viewLoader.item.contentY : 0;
        }
        root.referenceMetric = typeof metric === "string" ? metric : "";
        root.referenceGroup = typeof group === "string" ? group : "";
        root.go("reference");
    }

    // back to the view and the place in it the reference was opened from
    function closeReference() {
        const y = root.returnY;
        root.go(root.returnView);
        Qt.callLater(function () {
            if (viewLoader.item && viewLoader.item.clampY)
                viewLoader.item.contentY = viewLoader.item.clampY(y);
        });
    }

    // for a button inside the view being replaced: switch once its click is over, or the new
    // view's first key is lost (D155, D156)
    function goAfterClick(name) {
        Qt.callLater(function () {
            root.go(name);
        });
    }

    // a dropped file's path: a name not in UTF-8 has percent bytes decodeURIComponent throws on, and the drop did
    // nothing (round 30, D1-16); read byte for byte, the engine then says it can't find it
    function droppedPath(u) {
        const raw = u.startsWith("file://") ? u.slice(7) : u;
        try {
            return decodeURIComponent(raw);
        } catch (e) {
            return unescape(raw);
        }
    }

    function go(name) {
        root.leaveCheckin(name);
        // a drop's question belongs to the Add view: leaving it is a no
        if (name !== "add") {
            root.dropAsk = null;
            root.memoryAsk = null;
        }
        root.checkinFitness = name === "fitness";
        if (name === "fitness")
            name = "checkin";
        if (name === "checkin" && root.checkinDraft !== null)
            root.checkinFitness = root.checkinDraft.fitness;
        if (name === "onboarding") {
            root.onboarding = true;
        } else if (name !== "checkin" && name !== "reference") {
            root.onboarding = false;
            root.onboardingStep = "";
        }
        // "setup" is the Plan tab with Your setup open in place (D124)
        if (name === "setup") {
            root.setupEditing = true;
            name = "plan";
        } else if (name !== "plan") {
            root.setupEditing = false;
            root.startAfterSave = false;
        }
        if (name !== "details")
            root.startAfterDetails = false;
        root.view = name;
        // Add a document paints whole on its first frame (round 79): from what `readers` last said, read first when
        // nothing has been, then read again behind it
        if (name === "add" && root.addOffer === null) {
            if (!root.addOfferReading)
                root.readAddOffer(function () {
                    if (root.view === "add")
                        root.load("add");
                });
            return;
        }
        root.load(name);
        if (name === "add")
            root.readAddOffer(null);
    }

    function load(name) {
        viewLoader.setSource(Qt.resolvedUrl("views/" + root.fileFor(name) + ".qml"), {
            "host": root
        });
    }

    function fileFor(name) {
        var files = {
            "body": "Body",
            "onboarding": "Onboarding",
            "checkin": "CheckIn",
            "health": "Health",
            "records": "Records",
            "add": "AddPicker",
            "plan": "Plan",
            "details": "Details",
            "reference": "Reference"
        };
        return files[name] || "Body";
    }

    // what a control did, painted beside it (round 18); `view` and `slot` name the place
    // `whole`: the engine's {"lead", "path"} for a result that ends on a path, painted whole (VResult, round 50)
    // `closes`: the card's id of the engine's own notice of the same event, closed with this one (notice-close)
    function report(view, slot, text, good, file, link, pick, whole, closes) {
        root.result = {
            "view": view,
            "slot": slot,
            "text": text,
            "good": good === true,
            "file": file || "",
            "link": link || (file ? "Open folder ›" : ""),
            "pick": pick === true,
            "lead": whole && whole.lead ? whole.lead : "",
            "path": whole && whole.path ? whole.path : "",
            "closes": closes || ""
        };
    }

    // × on a result: it goes, and the engine's notice of the same event with it
    function clearResult(view, slot) {
        if (root.result === null || root.result.view !== view || root.result.slot !== slot)
            return;
        if (root.result.closes !== "")
            engine.run(["notice-close", root.result.closes], null);
        root.result = null;
    }

    // × on a notice the card says (an import's result, a quiet job's line): it isn't said again
    function closeNotice(id) {
        if (id !== "")
            engine.run(["notice-close", id], null);
    }

    // the slot's result text, or ""
    function resultFor(view, slot) {
        return root.result !== null && root.result.view === view && root.result.slot === slot ? root.result.text : "";
    }

    // a result's way on: a saved PDF's folder, the page to print, or Omarchy's list of agents
    // following it is acting on it: the result goes (round 78)
    function followResult() {
        if (root.result === null)
            return;
        if (root.result.pick)
            root.pickAgent();
        else if (root.result.file !== "")
            Quickshell.execDetached(["xdg-open", root.result.file]);
        root.clearResult(root.result.view, root.result.slot);
    }

    // a drop asks first (round 35, M12): a file dropped anywhere went to the agent at once, and what leaves the
    // computer can't be taken back. {paths, kind, text, button, reader, how, changed} while the Add view asks it: the
    // reader it named and the flags its answer passes, so that reader reads (round 73, #17946)
    property var dropAsk: null
    // a local read short of memory (round 64): {args, slot, text, anyway, other, how of each, changed} while the Add
    // view asks it
    property var memoryAsk: null
    // the files whose change can change the reader a question named: the reader chosen, the default agent, and the
    // local model Omarchy pins with the computer that runs it
    property var askWatch: []

    // a question's reader changed while it waited: it goes, its line says so, and nothing is read
    function withdrawAsk(line) {
        root.cancelDrop();
        root.memoryAsk = null;
        root.report("add", "drop", line, false);
    }

    // a reader chosen on Add while a question is open: one that names another goes at once, before the choice is
    // even saved. An export's question names Vitruvian itself, which no choice here changes
    function readerChosen(id) {
        const ask = root.dropAsk !== null ? root.dropAsk : root.memoryAsk;
        if (ask !== null && ask.reader !== "import" && ask.reader !== id)
            root.withdrawAsk(ask.changed);
    }

    // the reader chosen or the default agent changed elsewhere (a terminal, Omarchy's agents panel) while a question
    // waits: the engine says whether it still names the reader that would read
    function recheckAsk() {
        const ask = root.dropAsk !== null ? root.dropAsk : root.memoryAsk;
        if (ask === null)
            return;
        engine.run(["add-ask-check"].concat(ask.how), function (result, code) {
            const open = root.dropAsk === ask || root.memoryAsk === ask;
            if (!open || !result || !result.ok || result.withdraw === "")
                return;
            if (result.ask_again)
                root.askAddAgain(ask.verb, ask.slot, result.withdraw);
            else
                root.withdrawAsk(result.withdraw);
        });
    }

    // the local model, or the computer that runs it, changed since a question or a button named it (round 75,
    // #17946): nothing was sent. A file's question is asked again about the one it is now, its line above it; what
    // was typed stays in its box, whose button names the new one
    function askAddAgain(verbArgs, slot, line) {
        root.cancelDrop();
        root.memoryAsk = null;
        if (slot === "drop") {
            root.dropped(verbArgs.slice(1), line);
            return;
        }
        if (root.view !== "add")
            root.go("add");
        root.report("add", slot, line, false);
        root.readersStale += 1;
    }
    // counts each refusal of what was typed, and each change of a file `readersWatch` names: Add a document reads its
    // words, its button's and its flags again; away from it, what it last read is dropped, never painted stale
    property int readersStale: 0
    onReadersStaleChanged: {
        if (root.view === "add")
            root.readAddOffer(null);
        else
            root.addOffer = null;
    }
    // what `readers` last said, kept so Add a document paints whole on its first frame (round 79): the reading choice,
    // what your agent sees, Or type it's flags and button, Choose files…'s command; null until read
    property var addOffer: null
    property bool addOfferReading: false
    function readAddOffer(then) {
        root.addOfferReading = true;
        engine.run(["readers"], function (result, code) {
            root.addOfferReading = false;
            if (result && result.ok) {
                root.addOffer = result;
                root.readersWatch = result.watch || [];
            }
            if (then)
                then();
        });
    }
    // the reader chosen, at once, before `readers` says it again
    function addReaderChosen(id) {
        if (root.addOffer === null)
            return;
        root.addOffer = Object.assign({}, root.addOffer, {
            "chosen": id,
            "offer": root.addOffer.offer ? Object.assign({}, root.addOffer.offer, {
                "chosen": id
            }) : null
        });
    }
    // the files whose change changes Add a document's words, from `readers` (round 75): the reader chosen, the default
    // agent and the local model Omarchy pins, so the page never names a computer its question doesn't
    property var readersWatch: []
    FileView {
        path: root.readersWatch.length > 0 ? root.readersWatch[0] : ""
        watchChanges: true
        printErrors: false
        onFileChanged: root.readersStale += 1
    }
    FileView {
        path: root.readersWatch.length > 1 ? root.readersWatch[1] : ""
        watchChanges: true
        printErrors: false
        onFileChanged: root.readersStale += 1
    }
    FileView {
        path: root.readersWatch.length > 2 ? root.readersWatch[2] : ""
        watchChanges: true
        printErrors: false
        onFileChanged: root.readersStale += 1
    }
    FileView {
        path: root.askWatch.length > 0 ? root.askWatch[0] : ""
        watchChanges: true
        printErrors: false
        onFileChanged: root.recheckAsk()
    }
    FileView {
        path: root.askWatch.length > 1 ? root.askWatch[1] : ""
        watchChanges: true
        printErrors: false
        onFileChanged: root.recheckAsk()
    }
    FileView {
        path: root.askWatch.length > 2 ? root.askWatch[2] : ""
        watchChanges: true
        printErrors: false
        onFileChanged: root.recheckAsk()
    }

    // `again`: the line that says why a question is asked a second time (round 75), "" for a drop or a click
    function dropped(paths, again) {
        if (paths.length === 0)
            return;
        engine.run(["add-ask"].concat(paths), function (result, code) {
            // a drop refused before any question (the local model chosen and gone since): its line says why
            if (!result || !result.ok) {
                if (result && result.error) {
                    if (root.view !== "add")
                        root.go("add");
                    const pick = result.pick !== undefined;
                    root.report("add", "drop", result.error, false, "", pick ? "Choose an agent ›" : "", pick);
                }
                return;
            }
            // one question at a time (round 70): Enter and Esc answer the one shown
            root.cancelAgent();
            // the line the last question left (a reader changed, a refusal) goes with the next (round 73's pictures)
            if (root.result !== null && root.result.view === "add" && root.result.slot === "drop" && !root.result.good)
                root.result = null;
            root.askWatch = result.watch;
            root.cancelDrop();
            // several files: only those the question lists as going somewhere (round 78)
            const going = result.paths || paths;
            root.dropAsk = {
                "verb": going.length === 1 ? ["add", going[0]] : ["add-many"].concat(going),
                "slot": "drop",
                "again": !!again,
                "kind": result.kind,
                "title": result.title,
                "details": result.details,
                "text": result.text,
                "rows": result.files || [],
                "button": result.button,
                "reader": result.reader,
                "how": result.how,
                "changed": result.changed
            };
            if (root.view !== "add")
                root.go("add");
            if (again)
                root.notice = again;
        });
    }

    function confirmDrop() {
        const ask = root.dropAsk;
        root.cancelDrop();
        if (ask === null)
            return;
        // a document goes to the reader the question named, an export to its importer, never to one chosen since
        // (round 73, #17946); the window waits for the result
        root.sendToAgent(ask.verb, ask.how, ask.slot);
    }

    // an Add, with the flags of the reader its question or button named (`how`). A refusal sits beside what was added
    // (`slot`: "typed", or "drop" for Add's own line)
    function sendToAgent(verbArgs, how, slot) {
        engine.run(verbArgs.concat(how), function (result, code) {
            if (result && result.ask_again) {
                root.askAddAgain(verbArgs, slot, result.error);
                return;
            }
            // short of memory, a local read asks: read anyway, or with the default agent; never refused (round 64)
            if (result && result.memory_ask) {
                root.memoryAsk = {
                    "verb": verbArgs,
                    "slot": slot,
                    "title": result.memory_ask.title,
                    "details": result.memory_ask.details,
                    "text": result.memory_ask.text,
                    "anyway": result.memory_ask.anyway,
                    "other": result.memory_ask.other,
                    "reader": "local",
                    "how": how,
                    "anywayHow": result.memory_ask.anyway_how,
                    "otherHow": result.memory_ask.other_how,
                    "changed": result.memory_ask.changed
                };
                if (root.view !== "add")
                    root.go("add");
                return;
            }
            if (!result || !result.ok) {
                if (root.view !== "add")
                    root.go("add");
                if (slot !== "drop")
                    root.readersStale += 1;
                const pick = result !== null && result.pick !== undefined;
                root.report("add", slot, result ? result.error : "Vitruvian could not add that file. Try again.", false, "", pick ? "Choose an agent ›" : "", pick);
                return;
            }
            engine.startJob(result.kind === "import" ? "import" : "add");
            root.go("records");
            // several files dropped: the ones that weren't added say so after (round 26)
            const left = result.text ? " " + result.text : "";
            if (result.kind === "import")
                root.report("records", "top", "Importing your " + result.name + " export. You can keep using Vitruvian." + left, left === "");
            else
                root.report("records", "top", "Sent to " + result.agent_name + " in a terminal. Its values appear here when it finishes." + left, left === "");
        });
    }

    // the memory warning's answer: the same Add again, read anyway, or with the agent its other answer names
    function answerMemory(anyway) {
        const ask = root.memoryAsk;
        root.memoryAsk = null;
        if (ask !== null)
            root.sendToAgent(ask.verb, anyway ? ask.anywayHow : ask.otherHow, ask.slot);
    }

    // Ask your agent and Make a plan ask first, every time (round 69): {job, agent, how, text, go, cancel, seconds,
    // rewrite, again} while the line under the header asks which agent gets what. Only its link opens the agent; Cancel,
    // closing the window or its seconds without a click open nothing, and nothing was written
    property var agentConfirm: null
    Timer {
        id: agentConfirmWait
        interval: root.agentConfirm !== null ? root.agentConfirm.seconds * 1000 : 60000
        // the question's words hold only so long (the engine's snapshot): it closes, and says so until the person
        // closes that (round 78)
        onTriggered: {
            root.cancelAgent();
            root.notice = "This question closed without an answer, and nothing was sent.";
            root.noticeGood = true;
        }
    }

    // `again`: why it is asked a second time, said above it (round 75)
    function showConfirm(confirm, rewrite, again) {
        root.notice = again || "";
        // one question at a time (round 70): a drop's question waiting on Add a document is a no
        root.dropAsk = null;
        root.memoryAsk = null;
        root.agentConfirm = Object.assign({}, confirm, {
            "rewrite": rewrite === true,
            "again": !!again
        });
        agentConfirmWait.restart();
    }

    function cancelAgent() {
        agentConfirmWait.stop();
        if (root.agentConfirm !== null && root.agentConfirm.again)
            root.notice = "";
        root.agentConfirm = null;
    }

    // the question Enter and Esc answer (round 70): Ask's or Make a plan's, else a drop's; "" with none open. The
    // memory question has no default, and the local model's and Your setup's lines wait for their own buttons
    function openQuestion() {
        if (root.agentConfirm !== null)
            return "agent";
        return root.dropAsk !== null && root.view === "add" ? "drop" : "";
    }

    // a question asked again has no default (round 75): its answer is a click, never an Enter meant for the last one
    function askedAgain() {
        const open = root.openQuestion();
        return open === "agent" ? root.agentConfirm.again : (open === "drop" && root.dropAsk.again);
    }

    function cancelDrop() {
        if (root.dropAsk !== null && root.dropAsk.again)
            root.notice = "";
        root.dropAsk = null;
    }

    function answerQuestion(yes) {
        if (yes && root.askedAgain())
            return;
        const open = root.openQuestion();
        if (open === "agent" && yes)
            root.confirmAgent();
        else if (open === "agent")
            root.cancelAgent();
        else if (open === "drop" && yes)
            root.confirmDrop();
        else if (open === "drop")
            root.cancelDrop();
    }

    // the question's go-ahead: its own job, for the agent it named. Write a new plan, when nothing has changed, goes on
    // as Rewrite plan › does: Make a plan's own question next (round 77)
    function confirmAgent() {
        const asked = root.agentConfirm;
        root.cancelAgent();
        if (asked === null)
            return;
        if (asked.job === "ask")
            root.askNow(asked.how);
        else if (asked.job === "current")
            root.coach(false, "", true);
        else
            root.coachNow(asked.how, asked.rewrite);
    }

    // Ask your agent (D524): the question first (round 69). Why it can't open now is said under the header instead,
    // with the way on when no agent is set. `again`: the local model changed since the last question (round 75)
    function askAgent(again) {
        root.cancelAgent();
        engine.run(["ask-confirm"], function (result, code) {
            if (result && result.ok) {
                root.showConfirm(result.confirm, false, again);
                return;
            }
            root.notice = result ? result.error : "Vitruvian could not open your agent. Try again.";
            root.noticePick = result !== null && result.pick !== undefined;
        });
    }

    // Ask › (D528): the ask brief, then the agent the question named (`how`, its flags); what happened is said under
    // the header
    function askNow(how) {
        engine.run(["ask"].concat(how), function (result, code) {
            if (result && result.ask_again) {
                root.askAgent(result.error);
                return;
            }
            root.notice = result ? (result.ok ? result.text : result.error) : "Vitruvian could not open your agent. Try again.";
            root.noticeGood = result !== null && result.ok === true;
            root.noticePick = result !== null && result.pick !== undefined;
        });
    }

    // Stop the local model ›, the person's click and the only way Vitruvian ever stops it (round 68): what it did is
    // said under the header, where the offer was
    function stopLocalModel() {
        const offer = root.card ? root.card.local_model : null;
        if (!offer)
            return;
        engine.run([offer.action], function (result, code) {
            root.notice = result ? (result.ok ? result.text : result.error) : "Vitruvian couldn't stop the local model. Try again.";
            root.noticeGood = result !== null && result.ok === true;
        });
    }

    // Undo or Keep on the line saying Ask your agent changed the training days (round 70): the engine's words after it,
    // and after an Undo that leaves a plan written for the agent's days, its Rewrite plan (round 71)
    function answerSetupChange(verb) {
        engine.run([verb], function (result, code) {
            root.notice = result ? (result.ok ? result.text : result.error) : "Vitruvian couldn't change Your setup. Try again.";
            root.noticeGood = result !== null && result.ok === true;
            root.noticeRewrite = result !== null && result.ok === true && result.rewrite ? result.rewrite : "";
        });
    }

    // the notice's link: the agents panel, or Rewrite plan's question on the Plan tab
    // `pick`: the notice offered Choose an agent ›, read before following it took the notice down
    function noticeLinked(pick) {
        if (pick) {
            root.pickAgent();
            return;
        }
        root.go("plan");
        root.coach(false, "", true);
    }

    // Make a plan: with no saved setup, Your setup opens first and its Save starts the plan (D124); then the question
    // under the header (round 69), and only its link writes the plan brief and opens the agent, which asks nothing,
    // while the window waits on the Plan tab for the checked plan.
    // `justSaved`: Your setup's Save calls this before the card shows the new setup (live,
    // 2026-10-31: the stale card reopened the setup instead of starting the plan)
    // `rewrite`: Rewrite plan, which writes a new plan even when the one on file answers this very brief (round 63)
    // `again`: why the question is asked a second time, the local model having changed since the last (round 75)
    function coach(justSaved, dropped, rewrite, again) {
        // with no setup Your setup opens first; under a stop flag none is needed (the plan is
        // only the doctor line)
        if (justSaved !== true && root.card !== null && root.card.plan && !root.card.plan.setup.ready && root.card.plan.stop === "") {
            root.startAfterSave = true;
            root.go("setup");
            return;
        }
        root.cancelAgent();
        engine.run(rewrite === true ? ["coach-confirm", "--rewrite"] : ["coach-confirm"], function (result, code) {
            if (root.coachFirst(result, dropped))
                root.showConfirm(result.confirm, rewrite === true, again);
        });
    }

    // Make a plan ›: the plan brief, then the agent the question named (`how`, its flags)
    function coachNow(how, rewrite) {
        engine.run((rewrite === true ? ["coach", "--rewrite"] : ["coach"]).concat(how), function (result, code) {
            if (result && result.ask_again) {
                root.coach(false, "", rewrite, result.error);
                return;
            }
            // the plan below already answers this very brief: its line says so beside Make a plan
            if (root.coachFirst(result, ""))
                // the Plan tab's own line says the plan is on its way, and where (D187)
                engine.startJob("coach");
        });
    }

    // what Make a plan says or opens before any agent; true when the engine's answer goes on (the question, or the
    // plan on its way)
    function coachFirst(result, dropped) {
        // the engine's word wins over a stale card: no setup opens Your setup
        if (result && result.setup === true) {
            root.startAfterSave = true;
            root.go("setup");
            return false;
        }
        // no birth year yet: Your details, the year focused, and its Save starts the plan (D163)
        if (result && result.details === true) {
            root.go("details");
            root.startAfterDetails = true;
            return false;
        }
        root.go("plan");
        // what Save left out of the setup, said beside Make a plan once the tab is up: going there cleared it
        // (round 33, G-7); a refusal below takes the line
        if (dropped)
            root.report("plan", "actions", dropped, false);
        if (!result || !result.ok) {
            // beside Make a plan, with the way on when no agent is set (round 18)
            const pick = result !== null && result.pick !== undefined;
            root.report("plan", "actions", result ? result.error : "Vitruvian could not ask your agent for a plan. Try again.", false, "", pick ? "Choose an agent ›" : "", pick);
            return false;
        }
        // the plan below already answers this very brief: no second run (round 23), and the box under the header asks
        // whether to replace it; only its Write a new plan goes on (round 77)
        if (result.current === true) {
            root.showConfirm(result.confirm, false);
            return false;
        }
        return true;
    }

    // Save in Your setup: the engine checks and saves it; then back to the plan, or on to
    // Make a plan when that is what opened the setup
    function saveSetup(setup, done) {
        engine.run(["profile-save", JSON.stringify(setup)], function (result, code) {
            if (!result || !result.ok) {
                // `shown` names each field by its label; `reasons` keeps the engine's own words (D175)
                done(result && result.shown ? result.shown : [result ? result.error : "Vitruvian could not save your setup."]);
                return;
            }
            done([]);
            root.setupEditing = false;
            // the engine's sentence when an address was left out of a field, beside Edit setup; "" when
            // nothing was (D179, round 18)
            if (result.dropped !== "")
                root.report("plan", "actions", result.dropped, false);
            if (root.startAfterSave) {
                root.startAfterSave = false;
                // the engine says when Limits holds words it can't read: then nothing starts until Make a plan
                if (result.unread_first)
                    root.report("plan", "actions", result.unread_first, false);
                else
                    root.coach(true, result.dropped);
            }
        });
    }

    // Save in Your details (D163): the engine checks and saves; then Make a plan when it opened them
    function saveDetails(payload, done) {
        engine.run(["details-save", JSON.stringify(payload)], function (result, code) {
            if (!result || !result.ok) {
                done(result && result.reasons ? result.reasons : [result ? result.error : "Vitruvian could not save your details."], result ? result.height : null);
                return;
            }
            done([], null);
            if (root.startAfterDetails) {
                root.startAfterDetails = false;
                root.coach(true);
            } else {
                root.go("body");
            }
        });
    }

    function cancelSetup() {
        root.setupEditing = false;
        root.startAfterSave = false;
    }

    // Test it, for the agent its line names (`how`, its flags), whose line is read again after a refusal (`refused`,
    // round 75); a refusal sits beside it (round 18)
    function testAgent(how, refused) {
        engine.run(["agent-test"].concat(how), function (result, code) {
            if (result && result.ok) {
                engine.startJob("agent_test");
            } else {
                const pick = result !== null && result.pick !== undefined;
                root.report("onboarding", "agent", result ? result.error : "Vitruvian could not test your agent. Try again.", false, "", pick ? "Choose an agent ›" : "", pick);
                refused();
            }
        });
    }

    // Omarchy's list writes defaults/agent from its own window, which no watch here sees: the card is asked again
    // every 2 s for 2 minutes after the pick, so onboarding and Test it see the agent chosen (round 25, review #22)
    property int agentChecks: 0
    Timer {
        id: agentPoll
        interval: 2000
        repeat: true
        onTriggered: {
            engine.refresh();
            root.agentChecks -= 1;
            if (root.agentChecks <= 0)
                agentPoll.stop();
        }
    }

    function pickAgent() {
        // Omarchy's agents panel, as its own Agent menu entry and "omarchy agent --pick" open it (round 40, M21)
        Quickshell.execDetached(["omarchy-shell", "omarchy.agents", "open"]);
        root.agentChecks = 60;
        agentPoll.restart();
    }

    // the job's own result is in the card: show it. The engine's card, not root.card:
    // jobDone fires while the engine's card changes, before bindings on it update.
    function finishJob(kind) {
        const card = engine.card;
        if (card === null)
            return;
        // "Sent to Claude in a terminal…" and "Importing your … export." have their answer now, which Records paints
        // only where the window says nothing (round 78)
        if ((kind === "add" || kind === "import") && root.result !== null && root.result.view === "records" && root.result.slot === "top")
            root.result = null;
        if (kind === "add") {
            root.notice = "";
            // the values that pass saved themselves (D168), and what waits is on the document's line (round 64)
            root.go("records");
        } else if (kind === "coach") {
            root.notice = "";
            // a plan passed: one line beside Make a plan says so, and that the agent's window may close (round 23),
            // until × or the next (round 78), the line under the header on other tabs with it
            if (card.coach.ready !== "")
                root.report("plan", "actions", card.coach.ready, true, "", "", false, null, card.activity ? card.activity.id : "");
        }
        // an import's result is the activity line's, on every tab, until × or the next job (round 78)
    }

    // one step of the window's zoom, saved in Vitruvian's own settings; the fresh card carries it (round 32)
    function zoom(how) {
        engine.run(["zoom"].concat(how.split(" ")), null);
    }

    // the step's own words, from the card
    function zoomText(z) {
        const s = (root.card && root.card.zoom_steps ? root.card.zoom_steps : []).find(x => Math.abs(x.zoom - z) < 0.001);
        return s ? s.text : "";
    }

    function run(verbArgs, done) {
        engine.run(verbArgs, done);
    }

    // beside Open data folder when there is none yet (round 18)
    function openFolder() {
        engine.run(["open-folder"], function (result, code) {
            if (result && result.exists)
                Quickshell.execDetached(["xdg-open", result.path]);
            else
                root.report("records", "folder", "Nothing saved yet, so there is no folder to open.", false);
        });
    }

    FloatingWindow {
        id: window
        title: "Vitruvian"
        color: Commons.Color.background
        implicitWidth: 1100
        // the height it asks for (a bench sets its own here), within what Hyprland leaves free on its screen: on a
        // 1280 × 720 screen under a 26 px bar, 760 ran past the bottom (round 27, F10)
        readonly property int askedHeight: 760
        implicitHeight: root.freeHeight > 0 ? Math.min(window.askedHeight, root.freeHeight) : window.askedHeight
        minimumSize: Qt.size(760, 560)
        visible: false

        onVisibleChanged: {
            if (!visible)
                root.leaveCheckin("");
            // a question left unanswered is a no: closing the window opens nothing (round 69)
            if (!visible)
                root.cancelAgent();
            if (!visible && !root.closingFromHost && root.shell && typeof root.shell.hide === "function")
                root.shell.hide(root.pluginId);
        }

        Item {
            id: zoomed
            // the engine's colors for everything in the window, where the theme's own fall short (D204)
            readonly property var vitruvianTheme: root.card ? root.card.theme : null
            // and its zoom, Ctrl + and Ctrl − (round 32): every size in the window reads it through zoom.js. Held to
            // what the window's width shows whole, as every view fits 630 px at 100% (round 33, M22: at 130% in a
            // 630 px window, beside an agent's terminal, Remove ended 27 px past the edge)
            // the zoom saved, held to the largest step this tab shows whole: a view that wraps says how narrow it goes
            // (`fitWidth`, Plan and Definitions), the rest fit 630 px at 100% (round 35, M16: a 150% person dropped to
            // 100% beside the agent's terminal, and nothing said so)
            readonly property real zoomSaved: root.card && root.card.zoom ? root.card.zoom : 1
            // at the shell's own text size: the widths fit at Omarchy's default 12 px, and at 16 px Body's columns and
            // Review's Fix ran past a 760 px window at 100% (round 38, M24)
            readonly property real fitWidth: (viewLoader.item && viewLoader.item.fitWidth !== undefined ? viewLoader.item.fitWidth : Zoom.FIT_WIDTH) * Style.fontScale
            readonly property real fitHeight: Zoom.FIT_HEIGHT * Style.fontScale
            readonly property var steps: root.card && root.card.zoom_steps ? root.card.zoom_steps : []
            readonly property var fitStep: {
                let best = null;
                for (const s of zoomed.steps)
                    if (s.zoom <= window.width / zoomed.fitWidth + 0.0001 && s.zoom <= window.height / zoomed.fitHeight + 0.0001)
                        best = s;
                return best;
            }
            // below 100% too, where even that is cut, down to the smallest step; the line under the view says so
            readonly property real zoomWanted: Math.min(zoomed.zoomSaved, zoomed.fitStep !== null ? zoomed.fitStep.zoom : (zoomed.steps.length > 0 ? zoomed.steps[0].zoom : 1))
            readonly property bool zoomHeld: zoomed.zoomWanted < zoomed.zoomSaved - 0.001
            // the zoom every size reads: the one wanted, an event-loop turn later, so a view can first set down what it
            // only measures (the Plan tab's hidden layouts) and a step is never one long stall (round 34b)
            property real vitruvianZoom: 1

            onZoomWantedChanged: zoomStep.restart()
            Component.onCompleted: zoomed.vitruvianZoom = zoomed.zoomWanted

            Timer {
                id: zoomStep
                interval: 0
                onTriggered: zoomed.vitruvianZoom = zoomed.zoomWanted
            }

            anchors.fill: parent
            anchors.margins: Zoom.px(header, Style.spacing.panelPadding)

            // a browser's keys: Ctrl + (with or without Shift) and Ctrl − a step of 10%, Ctrl 0 back to 100%
            // held, Ctrl + changes nothing it can't show (the line under the view says why), and Ctrl − goes below
            // what is shown, never only below what is saved
            Shortcut {
                sequences: ["Ctrl+=", "Ctrl++", "Ctrl+Shift+=", "Ctrl+Shift++"]
                onActivated: {
                    if (!zoomed.zoomHeld)
                        root.zoom("in");
                }
            }
            Shortcut {
                sequences: ["Ctrl+-"]
                onActivated: {
                    // a step only a narrow window holds is never one Ctrl − sets (round 40, F-6)
                    const below = zoomed.steps.filter(s => !s.fit_only && s.zoom < zoomed.zoomWanted - 0.001);
                    if (zoomed.zoomHeld && below.length > 0)
                        root.zoom("set " + below[below.length - 1].percent);
                    else if (!zoomed.zoomHeld)
                        root.zoom("out");
                }
            }
            Shortcut {
                sequence: "Ctrl+0"
                onActivated: root.zoom("reset")
            }

            // one row on a wide window; at half width (an agent's terminal beside it) the tabs
            // wrap and the actions take their own row, so nothing overlaps (D114)
            Item {
                id: header
                width: parent.width
                readonly property bool oneRow: width >= Zoom.px(parent, Style.space(860))
                readonly property real cell: Zoom.px(parent, Style.space(40))
                // the actions' own row only when it holds something: onboarding hides Add a document (round 18)
                readonly property bool actionsShown: root.card !== null && root.card.body !== null && !root.onboarding
                height: oneRow || !actionsShown ? (oneRow ? header.cell : headerFlow.height) : headerFlow.height + Zoom.px(parent, Style.spacing.md) + actions.height

                Flow {
                    id: headerFlow
                    width: header.oneRow ? header.width - actions.width - Zoom.px(parent, Style.spacing.xxl) : header.width
                    spacing: Zoom.px(parent, Style.spacing.xxl)

                    // the bar's glyph, md-human (U+F02E6), beside the name (D78)
                    Item {
                        width: nameRow.implicitWidth
                        height: header.cell
                        Row {
                            id: nameRow
                            anchors.verticalCenter: parent.verticalCenter
                            spacing: Zoom.px(parent, Style.spacing.md)

                            VText {
                                anchors.verticalCenter: parent.verticalCenter
                                text: String.fromCodePoint(0xf02e6)
                                font.pixelSize: Zoom.px(parent, Style.font.heading)
                                Accessible.ignored: true
                            }

                            VHeading {
                                anchors.verticalCenter: parent.verticalCenter
                                text: "Vitruvian"
                            }
                        }
                    }

                    Item {
                        visible: root.card !== null && root.card.sample
                        width: sampleBadge.width
                        height: header.cell
                        Rectangle {
                            id: sampleBadge
                            anchors.verticalCenter: parent.verticalCenter
                            width: sampleLabel.implicitWidth + Zoom.px(parent, Style.spacing.lg) * 2
                            height: sampleLabel.implicitHeight + Zoom.px(parent, Style.spacing.sm) * 2
                            radius: Style.cornerRadius
                            color: "transparent"
                            border.color: root.card ? root.card.theme.attention : Commons.Color.accent
                            VText {
                                id: sampleLabel
                                anchors.centerIn: parent
                                text: "SAMPLE DATA"
                                font.pixelSize: Zoom.px(parent, Style.font.caption)
                                font.bold: true
                                color: root.card ? root.card.theme.attention : Commons.Color.accent
                            }
                        }
                    }

                    Repeater {
                        model: root.card && root.card.body && !root.onboarding ? root.tabs : []
                        delegate: Item {
                            id: tab
                            required property var modelData
                            width: tabButton.width
                            height: header.cell
                            VButton {
                                id: tabButton
                                anchors.verticalCenter: parent.verticalCenter
                                text: tab.modelData
                                selected: root.view === tab.modelData.toLowerCase()
                                onClicked: root.go(tab.modelData.toLowerCase())
                            }
                        }
                    }
                }

                Row {
                    id: actions
                    x: header.oneRow ? header.width - width : 0
                    y: header.oneRow ? 0 : headerFlow.height + Zoom.px(parent, Style.spacing.md)
                    height: header.cell
                    spacing: Zoom.px(parent, Style.spacing.md)
                    VButton {
                        anchors.verticalCenter: parent.verticalCenter
                        visible: root.card !== null && root.card.body !== null && !root.onboarding
                        text: "Add a document"
                        selected: root.view === "add"
                        onClicked: root.go("add")
                    }
                    // beside Add a document on every tab, offered when the card's menu offers it: a height saved (D524)
                    VButton {
                        anchors.verticalCenter: parent.verticalCenter
                        visible: root.askOffered && !root.onboarding
                        text: "Ask your agent"
                        // the click and its question read as one (round 70)
                        selected: root.agentConfirm !== null && root.agentConfirm.job === "ask"
                        onClicked: root.askAgent()
                    }
                    // Make a plan lives on the Plan tab only (D122)
                }
            }

            Item {
                id: noticeLine
                // the room every line under the header has: the view's measure
                readonly property real room: viewLoader.item && viewLoader.item.measure ? Math.min(viewLoader.item.measure, noticeLine.width) : noticeLine.width
                anchors.top: header.bottom
                anchors.topMargin: noticeText.visible ? Zoom.px(parent, Style.spacing.md) : 0
                width: parent.width
                height: noticeText.height
                VNotice {
                    id: noticeText
                    objectName: "notice"
                    room: noticeLine.room
                    // the header's own feedback and the engine's failure; a quiet job says so on Records and
                    // Add a document, where documents are added (U10, round 18). Each stays until × (round 78)
                    text: root.notice !== "" ? root.notice : (engine.error !== root.closedError ? engine.error : "")
                    link: root.notice === "" ? "" : (root.noticePick ? "Choose an agent ›" : root.noticeRewrite)
                    good: root.notice !== "" && root.noticeGood
                    attention: engine.attentionColor
                    // following it is acting on it: it goes first, so what the link opens can say its own
                    onFollowed: {
                        const pick = root.noticePick;
                        root.notice = "";
                        root.noticeLinked(pick);
                    }
                    onClosed: {
                        if (root.notice !== "")
                            root.notice = "";
                        else
                            root.closedError = engine.error;
                    }
                }
            }

            // Ask your agent's and Make a plan's question, before an agent gets anything, on every tab (round 69):
            // which agent, what it gets and who else receives it, one prompt as every choice is (round 70). Only its
            // go-ahead opens the agent
            VPrompt {
                id: confirmLine
                objectName: "agent-confirm"
                anchors.top: noticeLine.bottom
                anchors.topMargin: visible ? Zoom.px(parent, Style.spacing.md) : 0
                width: noticeLine.room
                visible: root.agentConfirm !== null
                height: visible ? implicitHeight : 0
                title: visible ? root.agentConfirm.title : ""
                details: visible ? root.agentConfirm.details : ""
                text: visible ? root.agentConfirm.text : ""
                goAhead: !visible || !root.agentConfirm.again
                go: visible ? root.agentConfirm.go : ""
                cancel: visible ? root.agentConfirm.cancel : ""
                onAccepted: root.confirmAgent()
                onCanceled: root.cancelAgent()
            }

            // a drop's question (round 35, M12), on Add a document, where the drop took the window: what leaves can't
            // be taken back. Leaving the view is a no
            VPrompt {
                id: dropLine
                objectName: "drop-ask"
                anchors.top: confirmLine.bottom
                anchors.topMargin: visible ? Zoom.px(parent, Style.spacing.md) : 0
                width: noticeLine.room
                visible: root.dropAsk !== null && root.view === "add"
                height: visible ? implicitHeight : 0
                title: visible ? root.dropAsk.title : ""
                details: visible ? root.dropAsk.details : ""
                text: visible ? root.dropAsk.text : ""
                rows: visible ? root.dropAsk.rows : []
                goAhead: !visible || !root.dropAsk.again
                go: visible ? root.dropAsk.button : ""
                cancel: "Cancel"
                onAccepted: root.confirmDrop()
                onCanceled: root.cancelDrop()
            }

            // a local read short of memory: both numbers and two ways on, never a refusal (round 64). Neither is the
            // default: one keeps the document here and risks the computer, the other sends it to the default agent
            VPrompt {
                id: memoryLine
                objectName: "memory-ask"
                anchors.top: dropLine.bottom
                anchors.topMargin: visible ? Zoom.px(parent, Style.spacing.md) : 0
                width: noticeLine.room
                visible: root.memoryAsk !== null && root.view === "add"
                height: visible ? implicitHeight : 0
                title: visible ? root.memoryAsk.title : ""
                details: visible ? root.memoryAsk.details : ""
                text: visible ? root.memoryAsk.text : ""
                attention: true
                attentionColor: engine.attentionColor
                goAhead: false
                go: visible ? root.memoryAsk.anyway : ""
                cancel: visible ? root.memoryAsk.other : ""
                onAccepted: root.answerMemory(true)
                onCanceled: root.answerMemory(false)
            }

            // the local model still running once a local read has ended, or at the memory floor, with the person's
            // way to stop it, on every tab: Vitruvian never stops it on its own (round 68)
            VPrompt {
                id: localModelLine
                objectName: "local-model"
                anchors.top: memoryLine.bottom
                anchors.topMargin: visible ? Zoom.px(parent, Style.spacing.md) : 0
                width: noticeLine.room
                visible: root.card !== null && !!root.card.local_model && !root.onboarding
                height: visible ? implicitHeight : 0
                title: visible ? root.card.local_model.title : ""
                details: visible ? root.card.local_model.details : ""
                text: visible ? root.card.local_model.text : ""
                attention: visible && root.card.local_model.attention
                attentionColor: engine.attentionColor
                go: visible ? root.card.local_model.link : ""
                onAccepted: root.stopLocalModel()
            }

            // Ask your agent changed the training days after the person's yes: the change and its Undo on every tab,
            // until Undo, Keep or the person's own save of Your setup (round 70, round 71). No key answers it: it is
            // no question
            VPrompt {
                id: setupChangeLine
                objectName: "setup-change"
                anchors.top: localModelLine.bottom
                anchors.topMargin: visible ? Zoom.px(parent, Style.spacing.md) : 0
                width: noticeLine.room
                visible: root.card !== null && !!root.card.setup_change && !root.onboarding
                height: visible ? implicitHeight : 0
                title: visible ? root.card.setup_change.title : ""
                details: visible ? root.card.setup_change.details : ""
                text: visible ? root.card.setup_change.text : ""
                goAhead: false
                go: visible ? root.card.setup_change.undo : ""
                cancel: visible ? root.card.setup_change.keep : ""
                onAccepted: root.answerSetupChange("setup-undo")
                onCanceled: root.answerSetupChange("setup-keep")
            }

            // Enter takes the open question's go-ahead and Esc cancels it, only while one is open and the window has
            // the keyboard (round 70); with none open, both keys are the views' own. A held key answers one question:
            // Write a new plan's next is Make a plan's own, which sends the record (round 77)
            Shortcut {
                sequences: ["Return", "Enter"]
                autoRepeat: false
                enabled: window.visible && root.openQuestion() !== ""
                onActivated: root.answerQuestion(true)
            }
            Shortcut {
                sequence: "Escape"
                autoRepeat: false
                enabled: window.visible && root.openQuestion() !== ""
                onActivated: root.answerQuestion(false)
            }

            // whatever runs, one line under the header on every tab (round 26); Records shows an import's or an
            // Add's own line where it said it started, and Plan a plan's beside Make a plan
            VActivity {
                id: activityLine
                objectName: "activity"
                anchors.top: setupChangeLine.bottom
                anchors.topMargin: visible ? Zoom.px(parent, Style.spacing.md) : 0
                height: visible ? implicitHeight : 0
                card: root.card
                onActed: action => root.run([action], function () {})
                room: viewLoader.item && viewLoader.item.measure ? viewLoader.item.measure : parent.width
                kinds: root.view === "records" ? ["coach"] : (root.view === "plan" ? ["import", "add"] : ["import", "add", "coach"])
                // Add a document paints the job notice itself (AddPicker): never twice
                said: root.view === "add" && root.card && root.card.job_notice ? [root.card.job_notice] : []
                attention: engine.attentionColor
                onClosed: id => root.closeNotice(id)
            }

            DropArea {
                anchors.fill: parent
                keys: ["text/uri-list"]
                // every dropped file: several go together, and the window says which weren't added (round 26)
                onDropped: drop => root.dropped(drop.urls.map(url => root.droppedPath(url.toString())))
            }

            // every view's content is capped at about 1000 px and left-aligned, so columns stay
            // close on a wide window (D98); each view scrolls inside it (D136)
            Loader {
                id: viewLoader
                anchors.top: activityLine.bottom
                anchors.topMargin: Zoom.px(parent, Style.spacing.lg)
                anchors.left: parent.left
                anchors.bottom: footer.top
                anchors.bottomMargin: Zoom.px(parent, Style.spacing.md)
                // Plan sets its own columns, two on a wide window (round 26)
                width: root.view === "plan" ? parent.width : Math.min(parent.width, Zoom.px(parent, Style.space(1000)))
                focus: true
            }

            // Definitions ›, on every view once there is a card (D135)
            Item {
                id: footer
                anchors.left: parent.left
                anchors.bottom: parent.bottom
                width: parent.width
                // the link and the held zoom side by side where both fit with a gap, else the zoom under the link:
                // never one over the other at a small window (round 65, A1). From the texts' own widths, never from
                // where they were laid (round 34b)
                readonly property real gap: Zoom.px(parent, Style.spacing.lg)
                readonly property bool sideBySide: !footerLink.visible || !zoomHeldLine.visible || footerLink.implicitWidth + footer.gap + heldWidth.advanceWidth <= footer.width
                height: footer.sideBySide ? Math.max(footerLink.visible ? footerLink.implicitHeight : 0, zoomHeldLine.visible ? zoomHeldLine.implicitHeight : 0) : footerLink.implicitHeight + Zoom.px(parent, Style.spacing.xs) + zoomHeldLine.implicitHeight
                TextMetrics {
                    id: heldWidth
                    font: zoomHeldLine.font
                    text: zoomHeldLine.text
                }
                // a zoom this tab holds lower than the one saved, said once (round 35, M16)
                VText {
                    id: zoomHeldLine
                    objectName: "zoom-held"
                    visible: zoomed.zoomHeld && root.card !== null && root.card.zoom_held !== undefined
                    x: footer.sideBySide ? footer.width - width : 0
                    y: footer.sideBySide ? 0 : footerLink.implicitHeight + Zoom.px(parent, Style.spacing.xs)
                    width: footer.sideBySide ? Math.min(heldWidth.advanceWidth + 1, footer.width) : footer.width
                    wrapMode: Text.WordWrap
                    text: visible ? root.card.zoom_held.replace("{held}", root.zoomText(zoomed.zoomWanted)).replace("{saved}", root.zoomText(zoomed.zoomSaved)) : ""
                    dim: true
                    font.pixelSize: Zoom.px(parent, Style.font.caption)
                }
                VLink {
                    id: footerLink
                    objectName: "footer-link"
                    visible: root.card !== null && root.card.reference !== undefined && root.view !== "reference" && root.view !== "onboarding"
                    text: root.card && root.card.reference ? root.card.reference.link : ""
                    opacity: footerLink.hovered ? 1 : 0.7
                    font.pixelSize: Zoom.px(parent, Style.font.caption)
                    onClicked: root.openReference()
                }
            }
        }
    }
}
