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
// anywhere on the window, and "Or type it": a typed note saved as a text document and read the same way (D138). No
// folder is listed: the drop area and the picker are the way in (round 79, item 111, the owner's decision).
// Scrolls when taller than the window (D136). A refusal sits beside what was added: the drop area or
// Send to your agent (round 18).
VScroll {
    id: root

    property var host: null
    property bool stepsOpen: false
    // what `readers` said, which the window keeps so the page paints whole on its first frame (round 79)
    readonly property var given: root.host && root.host.addOffer ? root.host.addOffer : ({})
    // what reads a document, where the local model can (round 64): {title, choices, chosen, note}, or null
    readonly property var offer: root.given.offer || null
    // what your agent sees and who else receives what it reads, from the engine (round 69)
    readonly property string privacy: root.given.privacy || ""
    // the flags Or type it passes for each reader its button can name, so that one reads (round 73, #17946), and the
    // button's words for each: the local model's say which model, and on which computer (round 75)
    readonly property var how: root.given.how || null
    readonly property var buttons: root.given.buttons || null
    // the reader chosen, as the engine reads it: the one Or type it names where no choice is offered (round 73)
    readonly property string chosen: root.given.chosen || "agent"
    readonly property string named: root.offer !== null ? root.offer.chosen : root.chosen
    // Choose files…: Omarchy's file picker's command line from the engine, [] where there is none, and the words for
    // none and for one that didn't open (round 78)
    readonly property var picker: root.given.picker || []
    readonly property string noPicker: root.given.no_picker || ""
    readonly property string pickerFailed: root.given.picker_failed || ""
    readonly property var paint: Palette.of(root)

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
            if (result && result.ok)
                root.host.addReaderChosen(id);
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
    }
}
