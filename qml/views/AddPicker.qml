pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import ".."
import "../zoom.js" as Zoom

// Add a document (§9.4, D130, D132, D140): any health document goes to your agent; a health export goes
// to the importer. The ten newest health files in ~/Downloads (the rest behind Show all files, D512), a drop anywhere
// on the window, or
// "Or type it": a typed note is saved as a text document and read the same way (D138).
// Scrolls when taller than the window (D136). A refusal sits beside what was added: the file's row or
// Send to your agent (round 18).
VScroll {
    id: root

    property var host: null
    property var docs: []
    // the rest of the folder, newest first, shown under Show all files (D512)
    property var others: []
    property bool showAll: false
    // what the list says when it lists no health file
    property string none: ""
    // files left out of the list, said once under it: a name that isn't UTF-8 (round 26)
    property string unlisted: ""
    // the list's heading, the folder it lists (D187)
    property string title: ""
    property bool stepsOpen: false
    // what reads a document, where the local model can (round 64): {title, choices, chosen, note}, or null
    property var offer: null
    // the file list's name column: the longest name it shows, never wider than the measure allows
    readonly property real nameWidth: Math.min(root.measure - addLabel.advanceWidth - 2 * Zoom.px(parent, Style.spacing.controlPaddingX) - dateWidth - 2 * Zoom.px(parent, Style.spacing.lg), Math.max(Zoom.px(parent, Style.space(160)), widestName))
    readonly property real dateWidth: longestDate.advanceWidth
    property real widestName: 0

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
        root.host.run(["reader-set", id], function (result, code) {
            if (result && result.ok && root.offer !== null)
                root.offer = Object.assign({}, root.offer, {
                    "chosen": id
                });
        });
    }

    Component.onCompleted: {
        root.host.run(["readers"], function (result, code) {
            if (result && result.ok)
                root.offer = result.offer;
        });
        root.host.run(["recent-docs"], function (result, code) {
            if (result && result.ok) {
                const names = result.docs.concat(result.others || []).map(d => addWidth.advanceWidth(d.name));
                root.widestName = Math.max.apply(null, [0].concat(names));
                root.docs = result.docs;
                root.others = result.others || [];
                root.none = result.none || "";
                root.title = result.title;
                root.unlisted = result.unlisted || "";
            }
        });
    }

    function sendTyped() {
        const text = typedBox.text.trim();
        if (text === "")
            return;
        root.host.sendToAgent(["add-text", text], "typed");
    }

    Column {
        id: column
        width: root.width
        spacing: Zoom.px(parent, Style.spacing.lg)

        VHeading {
            text: "Add a document"
        }
        // a quiet job about a document says so here, where documents are added (U10, round 18)
        VText {
            visible: text !== ""
            width: root.measure
            text: root.host && root.host.card && root.host.card.job_notice ? root.host.card.job_notice : ""
            color: root.host ? root.host.attention : "orange"
        }
        VResult {
            room: root.measure
            host: root.host
            view: "add"
            slot: "drop"
        }
        // a drop asks first, as Add does with its own button (round 35, M12): what leaves can't be taken back
        Column {
            objectName: "drop-ask"
            visible: root.host !== null && root.host.dropAsk !== null
            width: root.measure
            spacing: Zoom.px(parent, Style.spacing.sm)
            VText {
                width: root.measure
                text: root.host && root.host.dropAsk ? root.host.dropAsk.text : ""
            }
            Row {
                spacing: Zoom.px(parent, Style.spacing.md)
                VButton {
                    objectName: "drop-send"
                    text: root.host && root.host.dropAsk ? root.host.dropAsk.button : ""
                    primary: true
                    onClicked: root.host.confirmDrop()
                }
                VButton {
                    objectName: "drop-cancel"
                    text: "Cancel"
                    onClicked: root.host.dropAsk = null
                }
            }
        }
        // a local read short of memory: both numbers and two ways on, never a refusal (round 64). Neither is the
        // default: one keeps the document here and risks the computer, the other sends it to the default agent
        Column {
            objectName: "memory-ask"
            visible: root.host !== null && root.host.memoryAsk !== null
            width: root.measure
            spacing: Zoom.px(parent, Style.spacing.sm)
            VText {
                width: root.measure
                text: root.host && root.host.memoryAsk ? root.host.memoryAsk.text : ""
                color: root.host ? root.host.attention : "orange"
            }
            Row {
                spacing: Zoom.px(parent, Style.spacing.md)
                VButton {
                    objectName: "memory-anyway"
                    text: root.host && root.host.memoryAsk ? root.host.memoryAsk.anyway : ""
                    onClicked: root.host.answerMemory(["--anyway"])
                }
                VButton {
                    objectName: "memory-other"
                    text: root.host && root.host.memoryAsk ? root.host.memoryAsk.other : ""
                    onClicked: root.host.answerMemory(["--reader", "agent"])
                }
            }
        }
        VText {
            width: root.measure
            text: "Any health document works: a lab report, visit note, scan or photo of paper, one page or many. Your agent reads it and sends Vitruvian the values it tracks, and each one that passes Vitruvian's checks is saved; any that doesn't waits in Records for you to check. Apple Health, Health Connect and WHOOP exports are read by Vitruvian itself; any other zip goes to your agent. You can also drop a file anywhere on this window."
        }
        // what your agent sees, said once, here (2026-11-09): Vitruvian can't prove it keeps no
        // name typed into a free-text box or held in a document, so it says what it asks for (D192). Where the local
        // model can read, the way to share less is the choice under it (round 64)
        VText {
            objectName: "add-privacy"
            width: root.measure
            text: "Vitruvian asks for no name, address or ID numbers. Your agent sees your measurements, labs, age, where you train and the Limits you set. A document is different: your agent reads all of it, including your name and anything else on it. A zip that isn't an export is the same: your agent reads every document and data file in it. To share less, add only the part with the results, or " + (root.offer !== null ? "read it with the local model on this computer." : "set a default agent that runs a local model.")
        }

        // Read documents with: the default agent, or the local model on this computer, and what the local model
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
                    text: "How to export Apple Health, Health Connect or WHOOP " + (root.stepsOpen ? "⌄" : "›")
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
                    text: root.offer !== null && root.offer.chosen === "local" ? "Read with the local model" : "Send to your agent"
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
        // the view's measure is elided in its middle, so its start and its last name both show (round 46b)
        VText {
            objectName: "add-list-title"
            visible: root.title !== ""
            width: Math.min(implicitWidth, root.measure)
            text: root.title
            wrapMode: Text.NoWrap
            elide: Text.ElideMiddle
            dim: true
        }
        VText {
            objectName: "add-none"
            visible: root.docs.length === 0 && root.title !== ""
            text: root.none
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
            // a row's own action at the row's height, as Records' Remove (D187, round 18)
            VButton {
                id: addFile
                anchors.verticalCenter: parent.verticalCenter
                compact: true
                text: "Add"
                // asks first, as a drop does: the ten newest files here are whatever they are, and one misclick
                // sent a passport to the agent's provider (round 38, M18)
                onClicked: root.host.dropped([doc.modelData.path])
            }
            VText {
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
            // exactly the room the row leaves, so a long refusal wraps there and is never cut at the edge; a
            // floor of 200 px pushed it past a narrow window's edge (round 25)
            VResult {
                anchors.verticalCenter: parent.verticalCenter
                room: column.width - addFile.width - root.nameWidth - root.dateWidth - 3 * doc.spacing
                host: root.host
                view: "add"
                slot: doc.modelData.path
            }
        }
    }
}
