pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons
import "zoom.js" as Zoom

// Copy for Liftosaur (round 76): the plan's training days exactly as Liftosaur will read them, shown before anything is
// shared; the code to scan beside the steps on the phone, Copy link, and what each way sends. A box as a question is
// (round 70). The code is dark on light in either theme, with its quiet zone, each module whole pixels. Every word is
// the engine's (plan-liftosaur --qr).
Rectangle {
    id: root

    property var host: null
    // plan-liftosaur's answer: the words, the program's text, the link's fingerprint and the code's runs
    property var program: null
    readonly property var code: root.program !== null ? root.program.qr : null
    readonly property real pad: Zoom.px(parent, Style.spacing.lg)
    readonly property real gap: Zoom.px(parent, Style.spacing.lg)
    // the steps beside the code where both fit side by side, at no less than this width; under it otherwise
    readonly property real stepsLeast: Zoom.px(parent, Style.space(260))

    // from the panel's top to the end of its code and steps, with Copy link: what opening it brings into view
    readonly property real headHeight: column.y + head.y + head.height + root.pad

    signal closed

    objectName: "liftosaur-panel"
    implicitHeight: column.implicitHeight + 2 * root.pad
    height: implicitHeight
    color: "transparent"
    radius: Style.cornerRadius
    border.width: 2
    border.color: Commons.Color.accent
    Accessible.role: Accessible.Grouping
    Accessible.name: root.program !== null ? root.program.title : ""

    // what a copy did, under the buttons: the Plan tab scrolls it into view, which a short window cut off (round 78)
    signal resultShown(Item item)

    // lays the panel out now, inside first, so its height is known before the next frame (Plan's reveal)
    function settle() {
        steps.forceLayout();
        head.forceLayout();
        column.forceLayout();
    }

    // the link, or with --text the program as text (round 78): the same hash check, so only what is shown is copied
    function copyLink(asText) {
        const verb = ["plan-liftosaur-copy", root.program.sha].concat(asText ? ["--text"] : []);
        root.host.run(verb, function (result, code) {
            if (!result || !result.ok)
                root.host.report("plan", "liftosaur", result ? result.error : "Vitruvian could not copy that. Try again.", false);
            else
                root.host.report("plan", "liftosaur", result.said, true);
            root.settle();
            root.resultShown(copied);
        });
    }

    Column {
        id: column
        x: root.pad
        y: root.pad
        width: root.width - 2 * root.pad
        spacing: Zoom.px(parent, Style.spacing.md)

        VText {
            objectName: "liftosaur-title"
            width: column.width
            text: root.program !== null ? root.program.title : ""
            font.bold: true
        }
        Flow {
            id: head
            width: column.width
            spacing: root.gap

            // the code with its quiet zone, light in either theme: whole pixels a module, as large as the line leaves
            // it up to 3 px
            Rectangle {
                id: codeBox
                readonly property int modules: root.code !== null ? root.code.modules : 0
                readonly property int cell: codeBox.modules > 0 ? Math.max(2, Math.min(Math.floor(Zoom.px(parent, 3)), Math.floor(column.width / codeBox.modules))) : 0
                visible: root.code !== null
                width: codeBox.modules * codeBox.cell
                height: codeBox.width
                color: "#ffffff"

                Canvas {
                    id: canvas
                    objectName: "liftosaur-code"
                    anchors.fill: parent
                    onWidthChanged: canvas.requestPaint()
                    onPaint: {
                        const ctx = canvas.getContext("2d");
                        ctx.fillStyle = "#ffffff";
                        ctx.fillRect(0, 0, canvas.width, canvas.height);
                        if (root.code === null)
                            return;
                        ctx.fillStyle = "#000000";
                        const cell = codeBox.cell;
                        for (const run of root.code.runs)
                            ctx.fillRect(run[0] * cell, run[1] * cell, run[2] * cell, cell);
                    }
                }
            }
            Column {
                id: steps
                readonly property real beside: column.width - codeBox.width - root.gap
                width: codeBox.visible && steps.beside >= root.stepsLeast ? steps.beside : column.width
                spacing: Zoom.px(parent, Style.spacing.sm)

                VText {
                    objectName: "liftosaur-too-long"
                    visible: root.program !== null && root.program.too_long !== ""
                    width: steps.width
                    text: root.program !== null ? root.program.too_long : ""
                    color: root.host ? root.host.attention : Commons.Color.urgent
                }
                VText {
                    objectName: "liftosaur-steps"
                    width: steps.width
                    text: root.program !== null ? root.program.steps : ""
                }
                VText {
                    objectName: "liftosaur-android"
                    visible: root.code !== null
                    width: steps.width
                    text: root.program !== null ? root.program.android : ""
                }
                VText {
                    objectName: "liftosaur-iphone"
                    visible: root.code !== null
                    width: steps.width
                    text: root.program !== null ? root.program.iphone : ""
                }
                // the program as text, for Liftosaur's web editor with an account (round 78)
                VText {
                    objectName: "liftosaur-web"
                    width: steps.width
                    text: root.program !== null ? root.program.web : ""
                }
                VText {
                    objectName: "liftosaur-customs-text"
                    visible: root.program !== null && root.program.customs_text !== ""
                    width: steps.width
                    text: root.program !== null ? root.program.customs_text : ""
                    dim: true
                }
                VText {
                    objectName: "liftosaur-privacy"
                    width: steps.width
                    text: root.program !== null ? root.program.privacy : ""
                    dim: true
                }
                Row {
                    topPadding: Zoom.px(parent, Style.spacing.xs)
                    spacing: Zoom.px(parent, Style.spacing.md)
                    VButton {
                        objectName: "liftosaur-copy"
                        text: root.program !== null ? root.program.copy : ""
                        selected: true
                        onClicked: root.copyLink(false)
                    }
                    VButton {
                        objectName: "liftosaur-copy-text"
                        text: root.program !== null ? root.program.copy_text : ""
                        onClicked: root.copyLink(true)
                    }
                    VButton {
                        objectName: "liftosaur-close"
                        text: root.program !== null ? root.program.close : ""
                        onClicked: root.closed()
                    }
                }
                // under the buttons, as wide as the steps: never past the panel's edge beside three buttons
                VResult {
                    id: copied
                    objectName: "liftosaur-result"
                    room: steps.width
                    host: root.host
                    view: "plan"
                    slot: "liftosaur"
                }
            }
        }
        // said once: what Liftosaur doesn't get (round 78, item 94)
        VText {
            objectName: "liftosaur-kept"
            width: column.width
            text: root.program !== null ? root.program.kept : ""
        }
        VText {
            objectName: "liftosaur-lead"
            width: column.width
            text: root.program !== null ? root.program.lead : ""
        }
        // the program as Liftosaur reads it, every line as it is sent; selectable, never edited here
        TextEdit {
            id: programText
            objectName: "liftosaur-text"
            width: column.width
            readOnly: true
            selectByMouse: true
            textFormat: TextEdit.PlainText
            wrapMode: TextEdit.Wrap
            text: root.program !== null ? root.program.text : ""
            color: Commons.Color.foreground
            selectionColor: Commons.Color.accent
            font.family: Style.font.family
            font.pixelSize: Zoom.px(parent, Style.font.caption)
        }
        VText {
            objectName: "liftosaur-customs"
            visible: root.program !== null && root.program.customs !== ""
            width: column.width
            text: root.program !== null ? root.program.customs : ""
            dim: true
        }
    }
}
