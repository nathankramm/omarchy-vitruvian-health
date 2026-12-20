pragma ComponentBehavior: Bound
import QtQuick
import Quickshell.Io
import qs.Commons
import qs.Commons as Commons
import ".."
import "../palette.js" as Palette
import "../zoom.js" as Zoom

// Add a document (§9.4, D130, D132, D140): any health document goes to your agent; a health export goes
// to the importer. A drop area with Choose files… in it, Omarchy's own file picker (round 78, item 106), a drop
// anywhere on the window, "Or type it": a typed note saved as a text document and read the same way (D138), and the
// five newest health files in Downloads (the rest behind Show all files, D512).
// Scrolls when taller than the window (D136). A refusal sits beside what was added: the file's row or
// Send to your agent (round 18).
VScroll {
    id: root

    property var host: null
    property var docs: []
    // the rest of the folder, newest first, shown under Show all files (D512)
    property var others: []
    property bool showAll: false
    // files left out of the list, said once under it: a name that isn't UTF-8 (round 26)
    property string unlisted: ""
    // the list's heading, the folder it lists (D187)
    property string title: ""
    property bool stepsOpen: false
    // what reads a document, where the local model can (round 64): {title, choices, chosen, note}, or null
    property var offer: null
    // what your agent sees and who else receives what it reads, from the engine (round 69)
    property string privacy: ""
    // the flags Or type it passes for each reader its button can name, so that one reads (round 73, #17946), and the
    // button's words for each: the local model's say which model, and on which computer (round 75)
    property var how: null
    property var buttons: null
    // the reader chosen, as the engine reads it: the one Or type it names where no choice is offered (round 73)
    property string chosen: "agent"
    readonly property string named: root.offer !== null ? root.offer.chosen : root.chosen
    // the file list's first column: Add, a compact button, padded as VButton pads one. Its width alone, so every name
    // starts at one place whether or not a file says when it was added (round 74)
    readonly property real actionWidth: Math.ceil(addLabel.advanceWidth) + 2 * Zoom.px(parent, Style.spacing.sm)
    // what "Added Nov 11" takes after the date, where any file listed says it
    readonly property real addedRoom: widestAdded > 0 ? widestAdded + Zoom.px(parent, Style.spacing.lg) : 0
    // the file list's name column: the longest name it shows, never wider than the measure allows
    readonly property real nameWidth: Math.min(root.measure - actionWidth - dateWidth - addedRoom - 2 * Zoom.px(parent, Style.spacing.lg), Math.max(Zoom.px(parent, Style.space(160)), widestName))
    readonly property real dateWidth: longestDate.advanceWidth
    property real widestName: 0
    property real widestAdded: 0
    // Choose files…: Omarchy's file picker's command line from the engine, [] where there is none, and the words for
    // none and for one that didn't open (round 78)
    property var picker: []
    property string noPicker: ""
    property string pickerFailed: ""
    readonly property var paint: Palette.of(root)

    FontMetrics {
        id: addWidth
        font.family: Style.font.family
        font.pixelSize: Zoom.px(root, Style.font.body)
    }
    TextMetrics {
        id: addLabel
        font: addWidth.font
        text: "Add"
    }
    TextMetrics {
        id: longestDate
        font: addWidth.font
        text: "Oct 30, 2026"
    }
    contentHeight: column.implicitHeight

    // a quiet link: dim and small, the accent under the pointer (D186)
    component Link: VLink {
        dim: true
        font.pixelSize: Zoom.px(parent, Style.font.caption)
    }

    function chooseReader(id) {
        // a question open for another reader goes first (round 73, #17946)
        root.host.readerChosen(id);
        root.host.run(["reader-set", id], function (result, code) {
            if (!result || !result.ok)
                return;
            root.chosen = id;
            if (root.offer !== null)
                root.offer = Object.assign({}, root.offer, {
                    "chosen": id
                });
        });
    }

    function readReaders() {
        root.host.run(["readers"], function (result, code) {
            if (result && result.ok) {
                root.offer = result.offer;
                root.privacy = result.privacy || "";
                root.how = result.how;
                root.buttons = result.buttons;
                root.chosen = result.chosen || "agent";
                root.host.readersWatch = result.watch || [];
            }
        });
    }
    // what was typed was refused, or a file its words follow changed: the reader its button names may not be the one
    // that reads now (round 75)
    Connections {
        target: root.host
        function onReadersStaleChanged() {
            root.readReaders();
        }
    }

    Component.onCompleted: {
        root.readReaders();
        root.host.run(["recent-docs"], function (result, code) {
            if (result && result.ok) {
                const names = result.docs.concat(result.others || []).map(d => addWidth.advanceWidth(d.name));
                root.widestName = Math.max.apply(null, [0].concat(names));
                const added = result.docs.map(d => addWidth.advanceWidth(d.added || ""));
                root.widestAdded = Math.max.apply(null, [0].concat(added));
                root.docs = result.docs;
                root.others = result.others || [];
                root.title = result.title;
                root.unlisted = result.unlisted || "";
                root.picker = result.picker || [];
                root.noPicker = result.no_picker || "";
                root.pickerFailed = result.picker_failed || "";
            }
        });
    }

    // the picker prints one path a line; nothing picked exits 1, and a chooser that never ran 2 (omarchy-file-select)
    Process {
        id: pickerRun
        stdout: StdioCollector {
            id: picked
        }
        onExited: (exitCode, exitStatus) => root.pickerDone(exitCode, picked.text)
    }

    function chooseFiles() {
        if (pickerRun.running)
            return;
        if (root.picker.length === 0) {
            root.host.report("add", "drop", root.noPicker, false);
            return;
        }
        pickerRun.command = root.picker;
        pickerRun.running = true;
    }

    // what the picker chose goes where a drop goes: one question first, listing each file (round 78)
    function pickerDone(exitCode, text) {
        const paths = text.split("\n").filter(line => line !== "");
        if (exitCode === 0 && paths.length > 0)
            root.host.dropped(paths);
        else if (exitCode !== 1)
            root.host.report("add", "drop", root.pickerFailed, false);
    }

    function sendTyped() {
        const text = typedBox.text.trim();
        if (text === "" || root.how === null)
            return;
        // the reader its button names
        root.host.sendToAgent(["add-text", text], root.how[root.named], "typed");
    }

    Column {
        id: column
        width: root.width
        spacing: Zoom.px(parent, Style.spacing.lg)

        VHeading {
            text: "Add a document"
        }
        // a quiet job about a document says so here, where documents are added (U10, round 18), until × (round 78)
        VNotice {
            objectName: "add-job-notice"
            room: root.measure
            text: root.host && root.host.card && root.host.card.job_notice ? root.host.card.job_notice : ""
            good: false
            attention: root.host ? root.host.attention : Commons.Color.urgent
            onClosed: root.host.closeNotice(root.host.card.job_notice_id || "")
        }
        VResult {
            room: root.measure
            host: root.host
            view: "add"
            slot: "drop"
        }
        // a drop's question and the memory question are the window's prompts, under the header (round 70)

        // the place to drop files, lit while one is dragged over it, with the picker in it (round 78, item 106); a drop
        // anywhere else on the window still adds
        Rectangle {
            id: dropZone
            objectName: "add-drop"
            readonly property bool lit: dropHere.containsDrag
            width: root.measure
            height: Zoom.px(parent, Style.space(150))
            radius: Style.cornerRadius
            color: dropZone.lit ? Style.hoverFill : "transparent"
            border.width: 2
            border.color: dropZone.lit ? Commons.Color.accent : (root.paint ? root.paint.border : Style.normalBorderColor)

            Column {
                anchors.centerIn: parent
                spacing: Zoom.px(parent, Style.spacing.md)
                VText {
                    objectName: "add-drop-here"
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: "Drop files here"
                    font.pixelSize: Zoom.px(parent, Style.font.title)
                }
                VButton {
                    objectName: "add-choose"
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: "Choose files…"
                    onClicked: root.chooseFiles()
                }
            }
            DropArea {
                id: dropHere
                anchors.fill: parent
                keys: ["text/uri-list"]
                onDropped: drop => root.host.dropped(drop.urls.map(url => root.host.droppedPath(url.toString())))
            }
        }
        VText {
            objectName: "add-works"
            width: root.measure
            text: "Any health document works: a lab report, visit note, scan or photo of paper; and Apple Health, Health Auto Export, Health Connect and WHOOP exports."
            dim: true
        }
        VText {
            width: root.measure
            text: "Your agent reads a document and sends Vitruvian the values it tracks. Each one that passes Vitruvian's checks is saved; any that doesn't waits in Records for you to check. Vitruvian reads an export itself; any other zip goes to your agent."
        }
        // what your agent sees, said once, here (2026-11-09, D192): the agent by name and who else receives what it
        // reads (round 69). Where the local model can read, the way to share less is the choice under it (round 64)
        VText {
            objectName: "add-privacy"
            visible: text !== ""
            width: root.measure
            text: root.privacy
        }

        // Read documents with: the default agent, or the local model by its name and computer, and what the local model
        // needs; shown only where it can read (round 64). Make a plan always uses the default agent
        Column {
            objectName: "readers"
            visible: root.offer !== null
            width: root.measure
            spacing: Zoom.px(parent, Style.spacing.sm)
            Row {
                spacing: Zoom.px(parent, Style.spacing.md)
                VText {
                    anchors.verticalCenter: parent.verticalCenter
                    text: root.offer ? root.offer.title : ""
                }
                Repeater {
                    model: root.offer ? root.offer.choices : []
                    delegate: VButton {
                        required property var modelData
                        objectName: "reader-" + modelData.id
                        anchors.verticalCenter: parent.verticalCenter
                        compact: true
                        selected: root.offer !== null && root.offer.chosen === modelData.id
                        text: modelData.label
                        onClicked: root.chooseReader(modelData.id)
                    }
                }
            }
            VText {
                objectName: "readers-note"
                width: root.measure
                text: root.offer ? root.offer.note : ""
                dim: true
            }
        }

        // the steps for an export, and which values are worth bringing in (D186)
        Column {
            width: column.width
            spacing: Zoom.px(parent, Style.spacing.md)
            // two links that read as two: " · " between them, one style (round 18)
            Row {
                spacing: dotSpace.advanceWidth
                TextMetrics {
                    id: dotSpace
                    font.family: Style.font.family
                    font.pixelSize: Zoom.px(root, Style.font.caption)
                    text: " "
                }
                Link {
                    objectName: "add-export-steps"
                    text: "How to export Apple Health, Health Auto Export, Health Connect or WHOOP " + (root.stepsOpen ? "⌄" : "›")
                    onClicked: root.stepsOpen = !root.stepsOpen
                }
                VText {
                    text: "·"
                    dim: true
                    font.pixelSize: Zoom.px(parent, Style.font.caption)
                    Accessible.ignored: true
                }
                Link {
                    objectName: "add-what-reads"
                    text: "What Vitruvian reads ›"
                    onClicked: root.host.openReference("", "labs")
                }
            }
            ExportSteps {
                objectName: "export-steps"
                visible: root.stepsOpen
                width: root.measure
                exports: root.host.card ? root.host.card.onboarding.add_exports : []
            }
        }

        // Or type it (D138): saved as a text document, then the same agent and check
        Column {
            width: column.width
            spacing: Zoom.px(parent, Style.spacing.sm)
            VText {
                text: "Or type it"
                dim: true
            }
            Row {
                width: column.width
                spacing: Zoom.px(parent, Style.spacing.md)
                VField {
                    id: typedBox
                    // the button stops short of the view's edge, where the clip would take its border (D187)
                    width: Math.min(column.width - sendButton.width - Zoom.px(parent, Style.spacing.md) - Zoom.px(parent, Style.spacing.xs), Zoom.px(parent, Style.space(640)))
                    placeholder: "e.g. BP 128/82 this morning"
                    onAccepted: root.sendTyped()
                }
                VButton {
                    id: sendButton
                    objectName: "add-send"
                    anchors.verticalCenter: typedBox.verticalCenter
                    text: root.buttons !== null ? root.buttons[root.named] : "Send to your agent"
                    primary: typedBox.text.trim() !== ""
                    onClicked: root.sendTyped()
                }
            }
            VResult {
                objectName: "add-typed-result"
                room: root.measure
                host: root.host
                view: "add"
                slot: "typed"
            }
        }

        // the folder on one line, never past the edge (round 28) and never broken inside a name: a path longer than
        // the view's measure is elided in its middle, so its start and its last name both show (round 46b). Filled after
        // the page shows; none at all with no health file there (round 78)
        VText {
            objectName: "add-list-title"
            visible: root.docs.length > 0
            width: Math.min(implicitWidth, root.measure)
            text: root.title
            wrapMode: Text.NoWrap
            elide: Text.ElideMiddle
            dim: true
        }
        Repeater {
            model: root.docs
            delegate: fileRow
        }
        // the rest of the folder, never the first thing offered: a payslip or a passport is one click from the agent
        // (round 65, D512); a drop takes any file
        Link {
            objectName: "add-show-all"
            visible: root.others.length > 0
            text: "Show all files " + (root.showAll ? "⌄" : "›")
            onClicked: root.showAll = !root.showAll
        }
        Repeater {
            model: root.showAll ? root.others : []
            delegate: fileRow
        }
        VText {
            visible: text !== ""
            width: root.measure
            text: root.unlisted
            dim: true
        }
    }

    // name and date in columns, as Records' rows; a file that couldn't be added says why on its own row (round 18)
    Component {
        id: fileRow
        Row {
            id: doc
            required property var modelData
            objectName: "add-file"
            spacing: Zoom.px(parent, Style.spacing.lg)
            // a row's own action at the row's height, as Records' Remove (D187, round 18); none on a file Vitruvian
            // already read, which says when beside its date and is offered again under Show all files (round 72)
            Item {
                id: action
                anchors.verticalCenter: parent.verticalCenter
                width: root.actionWidth
                height: addFile.height
                VButton {
                    id: addFile
                    visible: !doc.modelData.added
                    compact: true
                    text: "Add"
                    // asks first, as a drop does: the ten newest files here are whatever they are, and one misclick
                    // sent a passport to the agent's provider (round 38, M18)
                    onClicked: root.host.dropped([doc.modelData.path])
                }
            }
            VText {
                objectName: "add-name"
                anchors.verticalCenter: parent.verticalCenter
                width: root.nameWidth
                text: doc.modelData.name
                wrapMode: Text.NoWrap
                elide: Text.ElideMiddle
            }
            VText {
                anchors.verticalCenter: parent.verticalCenter
                width: root.dateWidth
                text: doc.modelData.modified
                dim: true
            }
            VText {
                id: added
                objectName: "add-added"
                visible: text !== ""
                anchors.verticalCenter: parent.verticalCenter
                text: doc.modelData.added || ""
                wrapMode: Text.NoWrap
                dim: true
            }
            // exactly the room the row leaves, so a long refusal wraps there and is never cut at the edge; a
            // floor of 200 px pushed it past a narrow window's edge (round 25)
            VResult {
                anchors.verticalCenter: parent.verticalCenter
                room: column.width - action.width - root.nameWidth - root.dateWidth - (added.visible ? added.width + doc.spacing : 0) - 3 * doc.spacing
                host: root.host
                view: "add"
                slot: doc.modelData.path
            }
        }
    }
}
