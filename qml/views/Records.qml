pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons
import ".."
import "../zoom.js" as Zoom

// Records (§9.4, D167, D173): what was added as a changelog, date · count · file name in columns,
// each document and each import run with Remove (asked in place) and Restore; the values that wait, under their
// document's line (round 64), the data folder, and Delete everything (type "delete" to confirm). What an Add, an import or an export did sits here,
// beside the line or the button it is about (round 18), and so does the last document's "Added" line (D168).
VScroll {
    id: root

    property var host: null
    readonly property var card: root.host ? root.host.card : null
    readonly property var records: root.card ? root.card.records : null
    property bool confirming: false
    // Restore from a backup (round 34): the backups found (null until asked), and the one whose question is open
    property var backups: null
    property string restoring: ""
    property string restoreAsk: ""
    // group id → shown in full ("Show all (n) ›")
    property var expanded: ({})
    // the line asking "Remove 7 values? Yes · No" (its proposal id), and the documents removed while the view is
    // open, shown at once; the engine keeps "Removed · Restore" a day after a Remove (`restorable`, round 35, G-2)
    property string asking: ""
    // where the question was asked: on the line or in the banner, each asks in its own place (round 33, G-8: Remove on
    // the newest document's line asked in the banner at the top, and the line looked dead)
    property string askedFrom: ""
    property var removedHere: ({})
    readonly property real dateWidth: Zoom.px(parent, Style.space(110))
    // as wide as the widest line's count ("Visit note · 1 value", "12 saved, 1 to check") and a space, and never less
    // than "Visit note · 1 value": the name gets the rest (round 18, round 64)
    readonly property real whatWidth: Math.max(Zoom.px(parent, Style.space(180)), root.widestWhat + Zoom.px(parent, Style.spacing.lg) * 2)
    readonly property real widestWhat: {
        let widest = 0;
        for (const group of (root.records ? root.records.groups : []))
            for (const line of group.lines.concat(group.more))
                widest = Math.max(widest, whatMetrics.advanceWidth(line.what));
        return widest;
    }
    FontMetrics {
        id: whatMetrics
        font.family: Style.font.family
        font.pixelSize: Zoom.px(root, Style.font.body)
    }
    // the values that wait, from the card, painted under their document's line or their import's source line
    readonly property var held: root.card ? root.card.held : null
    // the name's column: what the row's widest action at rest leaves (round 18)
    readonly property real nameWidth: Math.max(Zoom.px(parent, Style.space(120)), Math.min(Zoom.px(parent, Style.space(300)), column.width - root.dateWidth - root.whatWidth - restAction.advanceWidth - 4 * Zoom.px(parent, Style.spacing.sm) - 4 * Zoom.px(parent, Style.spacing.lg)))
    TextMetrics {
        id: restAction
        font.family: Style.font.family
        font.pixelSize: Zoom.px(root, Style.font.body)
        text: "RemovedRestore"
    }
    // the longest question a row asks: its room for a refusal beside it (round 18)
    readonly property real actionWidth: askText.advanceWidth + yesNo.advanceWidth + 4 * Zoom.px(parent, Style.spacing.sm) + 4 * Zoom.px(parent, Style.spacing.lg)

    TextMetrics {
        id: askText
        font.family: Style.font.family
        font.pixelSize: Zoom.px(root, Style.font.body)
        text: "Remove 999 values?"
    }
    TextMetrics {
        id: yesNo
        font.family: Style.font.family
        font.pixelSize: Zoom.px(root, Style.font.body)
        text: "YesNo"
    }

    // a group's lines; for Imports, each source's line and, once opened, its runs (round 26)
    function linesOf(group) {
        if (!group.sources || group.sources.length === 0)
            return root.expanded[group.id] === true ? group.lines.concat(group.more) : group.lines;
        let out = [];
        for (const source of group.sources) {
            out.push(Object.assign({
                "header": true
            }, source));
            if (root.expanded[source.source] === true)
                out = out.concat(source.runs);
        }
        return out;
    }

    function sourceShown(source) {
        return source.live > 0 || source.runs.some(line => root.offered(line));
    }

    // a removed line keeps Restore for a day after its Remove, on any tab and across a closed window (round 35, G-2:
    // it ended on leaving Records); the engine says which (`restorable`), and one removed just now shows at once
    function offered(line) {
        return line.removed && (line.restorable === true || root.removedHere[line.proposal] === true);
    }

    function showAll(id) {
        const next = Object.assign({}, root.expanded);
        next[id] = true;
        root.expanded = next;
    }

    contentHeight: column.implicitHeight
    Keys.onEscapePressed: {
        root.asking = "";
        root.restoring = "";
    }

    readonly property bool bannerAsking: root.card !== null && root.card.intake !== null && root.card.intake !== undefined && root.asking === root.card.intake.proposal && root.askedFrom === "banner"

    function ask(proposalId, from) {
        root.asking = proposalId;
        root.askedFrom = from || "line";
        root.forceActiveFocus();
    }

    // Yes: the values stay in the record, marked void (D167); the line stays as Removed · Restore
    function remove(proposalId) {
        root.asking = "";
        root.host.run(["undo", proposalId], function (result, code) {
            if (!result || !result.ok) {
                root.host.report("records", proposalId, result ? result.error : "Vitruvian could not remove that document. Try again.", false);
                return;
            }
            const next = Object.assign({}, root.removedHere);
            next[proposalId] = true;
            root.removedHere = next;
        });
    }

    // View ›: the stored copy of the document, in the computer's own viewer; the engine opens it (round 64)
    function view(proposalId) {
        root.host.run(["view-doc", proposalId], function (result, code) {
            if (!result || !result.ok)
                root.host.report("records", proposalId, result ? result.error : "Vitruvian could not open that document.", false);
        });
    }

    // Restore un-voids exactly what Remove took out (D173)
    function restore(proposalId) {
        root.host.run(["restore", proposalId], function (result, code) {
            if (!result || !result.ok) {
                root.host.report("records", proposalId, result ? result.error : "Vitruvian could not restore that document. Try again.", false);
                return;
            }
            const next = Object.assign({}, root.removedHere);
            delete next[proposalId];
            root.removedHere = next;
        });
    }

    function shown(line) {
        return !line.removed || root.offered(line);
    }

    function groupShown(group) {
        if (group.live > 0)
            return true;
        const runs = (group.sources || []).reduce((all, source) => all.concat(source.runs), []);
        return group.lines.concat(group.more, runs).some(line => root.offered(line));
    }

    // beside the two buttons: "Copied", or "Saved · Open folder ›" (D171, round 18); with no browser the
    // page to print opens, and that is no good news
    function exportAs(kind) {
        // a print takes seconds, up to the browser's 90: said at once, never silence (R27-F5)
        if (kind !== "copy")
            root.host.report("records", "export", "Saving the PDF…", true);
        root.host.run([kind === "copy" ? "export-copy" : "export-pdf"], function (result, code) {
            if (!result || !result.ok)
                root.host.report("records", "export", result ? result.error : "Vitruvian could not export your record. Try again.", false);
            else if (kind === "copy")
                root.host.report("records", "export", "Copied", true);
            else if (result.pdf)
                root.host.report("records", "export", "Saved", true, result.folder, "Open folder \u203a");
            else
                root.host.report("records", "export", result.text, false, result.html, "Open the page \u203a");
        });
    }

    // Back up: one zip in Documents, where it went said beside the button; nothing opens (round 34)
    function backUp() {
        root.host.run(["backup"], function (result, code) {
            root.host.report("records", "backup", result ? (result.ok ? result.text : result.error) : "Nothing was saved. Try again.", result !== null && result.ok === true);
        });
    }

    function findBackups() {
        root.restoring = "";
        root.host.run(["backups"], function (result, code) {
            if (!result || !result.ok) {
                root.host.report("records", "backup", "Vitruvian could not look for a backup. Try again.", false);
                return;
            }
            root.backups = result.backups;
            if (result.text !== "")
                root.host.report("records", "backup", result.text, false);
        });
    }

    // what the backup holds was read when it was found; the question is the engine's, asked in place
    function askRestore(path) {
        root.host.run(["restore-backup", path], function (result, code) {
            if (!result || !result.ok) {
                root.host.report("records", "backup", result ? result.error : "Vitruvian could not read that backup. Try again.", false);
                return;
            }
            root.restoreAsk = result.ask;
            root.restoring = path;
            // as Remove's: Esc or No take it back, never a timer (round 78)
            root.forceActiveFocus();
        });
    }

    function restoreBackup(path) {
        root.restoring = "";
        root.host.run(["restore-backup", path, "--confirm", "restore"], function (result, code) {
            if (!result || !result.ok) {
                root.host.report("records", "backup", result ? result.error : "Nothing was restored. Try again.", false);
                return;
            }
            root.backups = null;
            // where the record before it went, its path whole on one line (round 50, R49b-6)
            root.host.report("records", "backup", result.text, true, "", "", false, result.whole);
        });
    }

    // what was typed goes to the engine, which deletes only on "delete" and says so on anything else (round 40, G-7)
    function deleteAll() {
        root.host.run(["delete-all", "--confirm", confirmBox.text], function (result, code) {
            // a failed delete leaves the record whole: stay, the box still open (D175)
            if (!result || !result.ok) {
                // the engine's reason when it has one: an import running (round 25)
                root.host.report("records", "delete", result && result.error ? result.error : "Nothing was deleted. Try again.", false);
                return;
            }
            root.confirming = false;
            root.host.go("onboarding");
            // the engine's words: what was deleted and what stays, with the folder to open (round 25)
            root.host.report("onboarding", "deleted", result.text, true, result.open, result.open ? "Open folder \u203a" : "");
        });
    }

    Column {
        id: column
        width: root.width
        spacing: Zoom.px(parent, Style.spacing.xxl)

        // what the Add that brought you here started, or what the import that ran did (round 18)
        VResult {
            objectName: "records-result"
            // the activity line below says a finished import's result already: never twice (round 30, G-10)
            visible: text !== "" && text !== recordsActivity.text
            room: root.measure
            host: root.host
            view: "records"
            slot: "top"
        }

        // what the import or the Add is doing, live, under the line that said it started (round 26)
        VActivity {
            id: recordsActivity
            objectName: "records-activity"
            room: root.measure
            card: root.card
            kinds: ["import", "add"]
            said: [jobNotice.visible ? jobNotice.text : "", banner.visible ? banner.text : ""]
            attention: root.host ? root.host.attention : Commons.Color.urgent
            onActed: action => root.host.run([action], function () {})
            onClosed: id => root.host.closeNotice(id)
        }

        // index lines that can't be read are left out, never changed; Records says how many (round 29, review B9)
        VText {
            visible: text !== ""
            width: root.measure
            text: root.records ? root.records.unread : ""
            color: root.host ? root.host.attention : Commons.Color.urgent
        }

        // a job that went quiet says so until it is added again (U10), here where documents are added, or until ×
        VNotice {
            id: jobNotice
            objectName: "records-job-notice"
            visible: text !== "" && (root.host === null || root.host.resultFor("records", "top") === "")
            room: root.measure
            text: root.card && root.card.job_notice ? root.card.job_notice : ""
            good: false
            attention: root.host ? root.host.attention : Commons.Color.urgent
            onClosed: root.host.closeNotice(root.card.job_notice_id || "")
        }

        // what the last document added, until × or the next import or document (D168, round 72, round 78)
        VNotice {
            id: banner
            objectName: "records-banner"
            visible: root.card !== null && root.card.intake !== null && root.card.intake !== undefined
            room: root.measure
            text: visible ? root.card.intake.text : ""
            onClosed: root.host.run(["intake-dismiss"], null)
            Row {
                spacing: Zoom.px(parent, Style.spacing.lg)
                // Undo asks first, as Remove does, and Yes leaves the line as Removed · Restore (round 25)
                VButton {
                    objectName: "banner-undo"
                    // a document that saved nothing has nothing to undo: Remove on its line takes back what waits
                    visible: !root.bannerAsking && text !== ""
                    text: root.card && root.card.intake ? root.card.intake.undo : ""
                    onClicked: root.ask(root.card.intake.proposal, "banner")
                }
                VText {
                    anchors.verticalCenter: parent.verticalCenter
                    visible: root.bannerAsking
                    text: root.card && root.card.intake ? root.card.intake.ask : ""
                }
                VButton {
                    objectName: "banner-yes"
                    visible: root.bannerAsking
                    urgent: true
                    text: "Yes"
                    onClicked: root.remove(root.card.intake.proposal)
                }
                VButton {
                    visible: root.bannerAsking
                    text: "No"
                    onClicked: root.asking = ""
                }
            }
            // the agent's note on a document that left nothing waiting (M-94)
            VText {
                visible: text !== ""
                width: banner.textRoom
                text: root.card && root.card.intake ? root.card.intake.note : ""
                dim: true
            }
        }

        // an empty record says so once, in the text color, as every empty view does (round 18); not while
        // the first import runs, whose line says so above
        VText {
            visible: root.records !== null && root.records.empty && !root.records.groups.some(group => root.groupShown(group)) && (root.host === null || root.host.resultFor("records", "top") === "")
            width: root.measure
            text: "Nothing added yet. Add a document reads a lab report or visit note into your record."
        }

        // what was added, grouped and dated, newest first; Remove withdraws one document (D167, D173)
        Repeater {
            model: root.records ? root.records.groups : []
            delegate: Column {
                id: group
                required property var modelData
                readonly property bool open: root.expanded[group.modelData.id] === true
                visible: root.groupShown(group.modelData)
                width: column.width
                spacing: Zoom.px(parent, Style.spacing.sm)
                VHeading {
                    text: group.modelData.title
                }
                Repeater {
                    model: root.linesOf(group.modelData)
                    delegate: Column {
                        id: item
                        required property var modelData
                        visible: item.modelData.header === true ? root.sourceShown(item.modelData) : root.shown(item.modelData)
                        // an import's source: "Apple Health · last import Nov 11 · Show all (2) ›", its runs behind
                        // Show all (round 26), the link after the line's own " · " (round 46b)
                        VLinkedLine {
                            objectName: "records-source"
                            visible: item.modelData.header === true
                            width: root.measure
                            text: item.modelData.header === true ? item.modelData.text : ""
                            link: item.modelData.header === true && root.expanded[item.modelData.source] !== true ? item.modelData.show_all : ""
                            onClicked: root.showAll(item.modelData.source)
                        }
                        // the days an import holds, under their source's line, with their own Keep all (round 64)
                        HeldValues {
                            objectName: "records-held-import"
                            visible: item.modelData.header === true && root.held !== null && root.held.source === item.modelData.source
                            x: root.dateWidth
                            width: root.measure - root.dateWidth
                            host: root.host
                            held: visible ? root.held : null
                            ownKeepAll: true
                        }
                        // the columns a space apart, and every cell on the row's one baseline beside the
                        // row-high buttons (round 18)
                        Row {
                            id: entry
                            readonly property var modelData: item.modelData
                            readonly property bool removedNow: entry.modelData.removed === true
                            readonly property bool waitsHere: entry.modelData.waiting === true && root.held !== null && root.held.id === entry.modelData.proposal
                            objectName: "records-line"
                            visible: item.modelData.header !== true
                            spacing: Zoom.px(parent, Style.spacing.lg)
                            VText {
                                anchors.verticalCenter: parent.verticalCenter
                                width: root.dateWidth - Zoom.px(parent, Style.spacing.lg)
                                text: entry.modelData.date || ""
                                dim: entry.removedNow
                            }
                            VText {
                                anchors.verticalCenter: parent.verticalCenter
                                width: root.whatWidth - Zoom.px(parent, Style.spacing.lg)
                                text: entry.modelData.what || ""
                                dim: entry.removedNow
                            }
                            // the name takes what Remove (or "Removed · Restore") leaves it; while its row asks, the
                            // question stands in its place, so every column stays where it is (round 18). An import's run
                            // asks as a document does (round 26)
                            VText {
                                anchors.verticalCenter: parent.verticalCenter
                                visible: root.asking === "" || root.asking !== entry.modelData.proposal
                                width: root.nameWidth
                                text: entry.modelData.name || ""
                                dim: true
                                wrapMode: Text.NoWrap
                                elide: Text.ElideMiddle
                            }
                            // the document whose values wait: Keep all and View beside its Remove, the values beneath (round 64)
                            VButton {
                                objectName: "records-keep-all"
                                anchors.verticalCenter: parent.verticalCenter
                                compact: true
                                primary: true
                                visible: entry.waitsHere && root.held.keep_all !== "" && root.asking !== entry.modelData.proposal
                                text: entry.waitsHere ? root.held.keep_all : ""
                                onClicked: heldHere.keepAll()
                            }
                            VLink {
                                objectName: "records-view"
                                anchors.verticalCenter: parent.verticalCenter
                                visible: (entry.modelData.view || "") !== "" && root.asking !== entry.modelData.proposal
                                text: entry.modelData.view || ""
                                activeFocusOnTab: true
                                onClicked: root.view(entry.modelData.proposal)
                            }
                            // an action looks like one at rest: the outlined button, at the row's height (D187)
                            VButton {
                                objectName: "records-remove"
                                anchors.verticalCenter: parent.verticalCenter
                                compact: true
                                visible: entry.modelData.remove === true && (root.asking !== entry.modelData.proposal || root.bannerAsking)
                                text: "Remove"
                                onClicked: root.ask(entry.modelData.proposal)
                            }
                            Row {
                                objectName: "records-ask"
                                anchors.verticalCenter: parent.verticalCenter
                                visible: entry.modelData.remove === true && root.asking === entry.modelData.proposal && !root.bannerAsking
                                spacing: Zoom.px(parent, Style.spacing.lg)
                                VText {
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: entry.modelData.remove_ask || ""
                                }
                                // the one that removes: urgent, as Delete everything (round 18)
                                VButton {
                                    objectName: "records-yes"
                                    compact: true
                                    urgent: true
                                    text: "Yes"
                                    onClicked: root.remove(entry.modelData.proposal)
                                }
                                VButton {
                                    compact: true
                                    text: "No"
                                    onClicked: root.asking = ""
                                }
                            }
                            VResult {
                                anchors.verticalCenter: parent.verticalCenter
                                room: root.actionWidth
                                host: root.host
                                view: "records"
                                slot: entry.modelData.proposal || ""
                            }
                            Row {
                                objectName: "records-removed"
                                anchors.verticalCenter: parent.verticalCenter
                                visible: entry.removedNow
                                spacing: Zoom.px(parent, Style.spacing.lg)
                                VText {
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: "Removed"
                                    dim: true
                                }
                                VButton {
                                    objectName: "records-restore"
                                    compact: true
                                    text: "Restore"
                                    onClicked: root.restore(entry.modelData.proposal)
                                }
                            }
                        }
                        // why a file wasn't imported, in a few words, under its "Not imported" (round 78)
                        VText {
                            objectName: "records-why"
                            visible: item.modelData.header !== true && (item.modelData.why || "") !== ""
                            x: root.dateWidth
                            width: root.measure - root.dateWidth
                            text: item.modelData.why || ""
                        }
                        // the other days its values are from, so every saved value's date shows (round 64)
                        VText {
                            objectName: "records-days"
                            visible: item.modelData.header !== true && (item.modelData.days || "") !== ""
                            x: root.dateWidth
                            width: root.measure - root.dateWidth
                            text: item.modelData.days || ""
                            dim: true
                        }
                        // its values that wait, each with why, ✓ and ✗, under the count they make (round 64)
                        HeldValues {
                            id: heldHere
                            objectName: "records-held"
                            visible: entry.waitsHere && item.modelData.header !== true
                            x: root.dateWidth
                            width: root.measure - root.dateWidth
                            host: root.host
                            held: visible ? root.held : null
                        }
                    }
                }
                VLink {
                    visible: group.modelData.show_all !== "" && !group.open
                    text: group.modelData.show_all
                    onClicked: root.showAll(group.modelData.id)
                }
            }
        }

        Column {
            width: column.width
            spacing: Zoom.px(parent, Style.spacing.md)
            VHeading {
                text: "Your data"
            }
            // the folder whole on one line, after its sentence or on the next: a path never breaks inside a name, and
            // only one wider than the whole line is elided in its middle (round 46b: "/home/u/.local/share/" then
            // "vitruvian")
            Flow {
                id: folderLine
                width: root.measure
                spacing: root.wordSpace
                VText {
                    width: Math.min(implicitWidth, folderLine.width)
                    text: "Vitruvian keeps your record in one folder on this computer:"
                    dim: true
                }
                VText {
                    objectName: "records-folder"
                    width: Math.min(implicitWidth, folderLine.width)
                    text: root.records ? root.records.folder : ""
                    dim: true
                    wrapMode: Text.NoWrap
                    elide: Text.ElideMiddle
                }
            }
            // D171: the record as Markdown for your agent, or as a PDF; no options. Buttons, as their
            // neighbors are: an action looks like one at rest (D187)
            Row {
                spacing: Zoom.px(parent, Style.spacing.lg)
                Repeater {
                    model: root.records ? [["copy", root.records.export.copy], ["pdf", root.records.export.pdf]] : []
                    delegate: VButton {
                        id: action
                        required property var modelData
                        objectName: "export-" + action.modelData[0]
                        text: action.modelData[1]
                        onClicked: root.exportAs(action.modelData[0])
                    }
                }
                // "Copied", or "Saved · Open folder ›", beside the buttons (round 18)
                VResult {
                    objectName: "export-result"
                    anchors.verticalCenter: parent.verticalCenter
                    room: column.width - Zoom.px(parent, Style.space(260))
                    host: root.host
                    view: "records"
                    slot: "export"
                }
            }
            // one zip of the record, and the way back from one (round 34)
            Row {
                spacing: Zoom.px(parent, Style.spacing.lg)
                VButton {
                    objectName: "backup"
                    text: "Back up"
                    onClicked: root.backUp()
                }
                VButton {
                    objectName: "find-backups"
                    text: "Restore from a backup"
                    onClicked: root.findBackups()
                }
            }
            VResult {
                objectName: "backup-result"
                room: root.measure
                host: root.host
                view: "records"
                slot: "backup"
            }
            Repeater {
                model: root.backups || []
                delegate: Column {
                    id: found
                    required property var modelData
                    objectName: "backup-found"
                    width: column.width
                    spacing: Zoom.px(parent, Style.spacing.sm)
                    // the backup's name, then its folder whole on one line, as the record's own folder above
                    Flow {
                        id: foundLine
                        width: root.measure
                        spacing: root.wordSpace
                        VText {
                            width: Math.min(implicitWidth, foundLine.width)
                            text: found.modelData.name + " in"
                        }
                        VText {
                            width: Math.min(implicitWidth, foundLine.width)
                            text: found.modelData.folder
                            wrapMode: Text.NoWrap
                            elide: Text.ElideMiddle
                        }
                    }
                    VText {
                        width: root.measure
                        text: found.modelData.refused !== "" ? found.modelData.refused : found.modelData.held
                        dim: true
                    }
                    VButton {
                        objectName: "backup-restore"
                        compact: true
                        visible: found.modelData.refused === "" && root.restoring !== found.modelData.path
                        text: "Restore"
                        onClicked: root.askRestore(found.modelData.path)
                    }
                    VText {
                        objectName: "backup-ask"
                        visible: root.restoring === found.modelData.path
                        width: root.measure
                        text: root.restoreAsk
                    }
                    Row {
                        visible: root.restoring === found.modelData.path
                        spacing: Zoom.px(parent, Style.spacing.lg)
                        // the one that replaces the record: urgent, as Delete everything
                        VButton {
                            objectName: "backup-yes"
                            compact: true
                            urgent: true
                            text: "Yes, restore"
                            onClicked: root.restoreBackup(found.modelData.path)
                        }
                        VButton {
                            objectName: "backup-no"
                            compact: true
                            text: "No"
                            onClicked: root.restoring = ""
                        }
                    }
                }
            }
            Row {
                spacing: Zoom.px(parent, Style.spacing.lg)
                VButton {
                    text: "Open data folder"
                    onClicked: root.host.openFolder()
                }
                VButton {
                    text: "Delete everything"
                    urgent: true
                    onClicked: {
                        root.confirming = true;
                        confirmBox.take();
                    }
                }
                VResult {
                    anchors.verticalCenter: parent.verticalCenter
                    room: column.width - Zoom.px(parent, Style.space(300))
                    host: root.host
                    view: "records"
                    slot: "folder"
                }
            }
            Row {
                visible: root.confirming
                spacing: Zoom.px(parent, Style.spacing.lg)
                VText {
                    anchors.verticalCenter: parent.verticalCenter
                    text: 'Type "delete" to delete everything:'
                }
                VField {
                    id: confirmBox
                    placeholder: "delete"
                    label: "Type delete to confirm"
                    onAccepted: root.deleteAll()
                    onEscaped: root.confirming = false
                }
                VButton {
                    text: "Delete"
                    enabled: confirmBox.text.trim() === "delete"
                    onClicked: root.deleteAll()
                }
                VResult {
                    anchors.verticalCenter: parent.verticalCenter
                    room: column.width - Zoom.px(parent, Style.space(520))
                    host: root.host
                    view: "records"
                    slot: "delete"
                }
            }
        }
    }
}
