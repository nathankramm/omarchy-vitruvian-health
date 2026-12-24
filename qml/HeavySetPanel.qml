pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons
import "zoom.js" as Zoom

// Copy for HeavySet (round 80): the plan's training days exactly as HeavySet will read them, shown before anything is
// shared; the code the iPhone's shortcut scans beside the steps, a code a day with ‹ › when the whole plan is too big
// for one, Copy plan, what the routines leave out and that importing needs HeavySet's upgrade. "First time? Add the
// shortcut ›" puts the shortcut's own code in the panel's place, "‹ Back" the way back (round 80b): never two codes at
// once, since the shortcut takes the first one it sees. The same box as Copy for Liftosaur's. Every word is the
// engine's (plan-heavyset --qr).
Rectangle {
    id: root

    property var host: null
    // plan-heavyset's answer: the words, the routines' text, its fingerprint and each code's runs
    property var program: null
    // the chooser's way back, "‹ Workout apps"
    property string back: ""
    // the code shown, when there is one a day
    property int at: 0
    // the first-time view, the shortcut's code, in the plan's place
    property bool adding: false
    // the link the keyboard goes to once the Plan tab has the panel in view, none after a click
    property Item handTo: null
    readonly property var setup: root.program !== null && root.program.setup ? root.program.setup : null
    readonly property var codes: root.program !== null && root.program.codes ? root.program.codes : []
    readonly property var code: root.at < root.codes.length ? root.codes[root.at] : null
    readonly property real pad: Zoom.px(parent, Style.spacing.lg)
    readonly property real gap: Zoom.px(parent, Style.spacing.lg)
    // the steps beside the code where both fit side by side, at no less than this width; under it otherwise
    readonly property real stepsLeast: Zoom.px(parent, Style.space(260))
    // from the panel's top to the end of its code and steps, with Copy plan: what opening it brings into view
    readonly property real headHeight: root.adding ? root.height : column.y + head.y + head.height + root.pad

    signal closed
    signal backed
    // what Copy plan did, under the buttons: the Plan tab scrolls it into view
    signal resultShown(Item item)
    // the first-time view opened or closed: the Plan tab brings the panel's top back into view
    signal swapped

    objectName: "heavyset-panel"
    implicitHeight: (root.adding ? shortcut.implicitHeight : column.implicitHeight) + 2 * root.pad
    height: implicitHeight
    color: "transparent"
    radius: Style.cornerRadius
    border.width: 2
    border.color: Commons.Color.accent
    Accessible.role: Accessible.Grouping
    Accessible.name: root.program !== null ? root.program.title : ""

    Keys.onEscapePressed: root.closed()
    onActiveFocusChanged: {
        const link = root.handTo;
        root.handTo = null;
        if (root.activeFocus && link !== null)
            link.forceActiveFocus();
    }
    onProgramChanged: {
        root.at = 0;
        root.adding = false;
    }

    // lays the panel out now, inside first, so its height is known before the next frame (Plan's reveal): the code's
    // column too, or a code a day's ‹ Day 1 of 4 › is left out of it
    function settle() {
        codeColumn.forceLayout();
        steps.forceLayout();
        head.forceLayout();
        column.forceLayout();
        shortcutWords.forceLayout();
        shortcutHead.forceLayout();
        shortcut.forceLayout();
    }

    // the plan's code or the shortcut's, one in the other's place; the day shown is kept. A link the keyboard pressed
    // hides with its view: the keyboard goes on to the other view's link, not back to the top of the window
    function swap(adding) {
        const keyed = adding ? setupLink.activeFocus : setupBack.activeFocus;
        root.adding = adding;
        root.handTo = !keyed ? null : adding ? setupBack : setupLink;
        root.swapped();
    }

    // the next or the last day's code, at either end staying there
    function step(by) {
        root.at = Math.max(0, Math.min(root.codes.length - 1, root.at + by));
    }

    // the plan's text on the clipboard, only while the plan still builds the text shown (its fingerprint)
    function copyPlan() {
        root.host.run(["plan-heavyset-copy", root.program.sha], function (result, code) {
            if (!result || !result.ok)
                root.host.report("plan", "heavyset", result ? result.error : "Vitruvian could not copy that. Try again.", false);
            else
                root.host.report("plan", "heavyset", result.said, true);
            root.settle();
            root.resultShown(copied);
        });
    }

    Column {
        id: column
        visible: !root.adding
        x: root.pad
        y: root.pad
        width: root.width - 2 * root.pad
        spacing: Zoom.px(parent, Style.spacing.md)

        // back to the chooser
        VLink {
            objectName: "heavyset-back"
            text: root.back
            activeFocusOnTab: true
            onClicked: root.backed()
        }
        VText {
            objectName: "heavyset-title"
            width: column.width
            text: root.program !== null ? root.program.title : ""
            font.bold: true
        }
        Flow {
            id: head
            width: column.width
            spacing: root.gap

            // the code with its quiet zone, light in either theme, and under it which day's it is
            Column {
                id: codeColumn
                visible: root.code !== null
                spacing: Zoom.px(parent, Style.spacing.sm)

                VCode {
                    id: codeBox
                    objectName: "heavyset-code"
                    code: root.code
                    most: Zoom.px(parent, 3)
                    room: column.width
                }
                // a code a day: ‹ Day 1 of 4 ›
                Item {
                    visible: root.codes.length > 1
                    width: codeBox.width
                    height: visible ? Math.max(previous.height, dayLabel.height) : 0
                    VButton {
                        id: previous
                        objectName: "heavyset-previous"
                        compact: true
                        enabled: root.at > 0
                        text: root.program !== null ? root.program.previous : ""
                        accessibleName: root.program !== null ? root.program.previous_name : ""
                        onClicked: root.step(-1)
                        onEscaped: root.closed()
                    }
                    VText {
                        id: dayLabel
                        objectName: "heavyset-day"
                        anchors.horizontalCenter: parent.horizontalCenter
                        anchors.verticalCenter: previous.verticalCenter
                        text: root.code !== null ? root.code.label : ""
                    }
                    VButton {
                        objectName: "heavyset-next"
                        anchors.right: parent.right
                        compact: true
                        enabled: root.at < root.codes.length - 1
                        text: root.program !== null ? root.program.next : ""
                        accessibleName: root.program !== null ? root.program.next_name : ""
                        onClicked: root.step(1)
                        onEscaped: root.closed()
                    }
                }
            }
            Column {
                id: steps
                readonly property real beside: column.width - codeColumn.width - root.gap
                width: codeColumn.visible && steps.beside >= root.stepsLeast ? steps.beside : column.width
                spacing: Zoom.px(parent, Style.spacing.sm)

                // why there is no code, or nothing to copy
                VText {
                    objectName: "heavyset-too-long"
                    visible: root.program !== null && (root.program.too_long || root.program.no_lifts) !== ""
                    width: steps.width
                    text: root.program !== null ? root.program.no_lifts || root.program.too_long || "" : ""
                    color: root.host ? root.host.attention : Commons.Color.urgent
                }
                Repeater {
                    model: root.code !== null && root.program !== null ? root.program.steps : []
                    delegate: VText {
                        required property string modelData
                        objectName: "heavyset-step"
                        width: steps.width
                        text: modelData
                    }
                }
                VLink {
                    id: setupLink
                    objectName: "heavyset-setup"
                    visible: root.code !== null && root.setup !== null
                    text: root.setup !== null ? root.setup.link : ""
                    dim: true
                    activeFocusOnTab: true
                    onClicked: root.swap(true)
                }
                // the same code by the Camera alone
                VText {
                    objectName: "heavyset-no-shortcut"
                    visible: root.code !== null
                    width: steps.width
                    text: root.program !== null ? root.program.no_shortcut : ""
                    dim: true
                }
                VText {
                    objectName: "heavyset-another-way"
                    visible: root.program !== null && root.program.no_lifts === ""
                    width: steps.width
                    text: root.program !== null ? root.program.another_way : ""
                }
                // what an import needs, said before anything is copied
                VText {
                    objectName: "heavyset-upgrade"
                    width: steps.width
                    text: root.program !== null ? root.program.upgrade : ""
                }
                VText {
                    objectName: "heavyset-privacy"
                    width: steps.width
                    text: root.program !== null ? root.program.privacy : ""
                    dim: true
                }
                Row {
                    topPadding: Zoom.px(parent, Style.spacing.xs)
                    spacing: Zoom.px(parent, Style.spacing.md)
                    VButton {
                        objectName: "heavyset-copy"
                        visible: root.program !== null && root.program.no_lifts === ""
                        text: root.program !== null ? root.program.copy : ""
                        selected: true
                        onClicked: root.copyPlan()
                        onEscaped: root.closed()
                    }
                    VButton {
                        objectName: "heavyset-close"
                        text: root.program !== null ? root.program.close : ""
                        onClicked: root.closed()
                        onEscaped: root.closed()
                    }
                }
                // under the buttons, as wide as the steps: never past the panel's edge
                VResult {
                    id: copied
                    objectName: "heavyset-result"
                    room: steps.width
                    host: root.host
                    view: "plan"
                    slot: "heavyset"
                }
            }
        }
        // what HeavySet's routines can't hold, named so nothing is dropped unsaid
        VText {
            objectName: "heavyset-left-out"
            visible: text !== ""
            width: column.width
            text: root.program !== null ? root.program.left_out : ""
            dim: true
        }
        VText {
            objectName: "heavyset-kept"
            width: column.width
            text: root.program !== null ? root.program.kept : ""
        }
        VText {
            objectName: "heavyset-lead"
            visible: root.program !== null && root.program.text !== ""
            width: column.width
            text: root.program !== null ? root.program.lead : ""
        }
        // the routines as HeavySet reads them, every line as it is sent; selectable, never edited here
        TextEdit {
            objectName: "heavyset-text"
            visible: text !== ""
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
    }

    // the first-time view: the shortcut's page as a code for the Camera and as text, and how iOS stops asking
    Column {
        id: shortcut
        objectName: "heavyset-shortcut"
        visible: root.adding
        x: root.pad
        y: root.pad
        width: root.width - 2 * root.pad
        spacing: Zoom.px(parent, Style.spacing.md)

        VLink {
            id: setupBack
            objectName: "heavyset-setup-back"
            text: root.setup !== null ? root.setup.back : ""
            activeFocusOnTab: true
            onClicked: root.swap(false)
        }
        VText {
            objectName: "heavyset-setup-line"
            width: shortcut.width
            text: root.setup !== null ? root.setup.line : ""
            font.bold: true
        }
        Flow {
            id: shortcutHead
            width: shortcut.width
            spacing: root.gap

            VCode {
                id: shortcutCode
                objectName: "heavyset-setup-code"
                code: root.setup !== null ? root.setup.code : null
                most: Zoom.px(parent, 6)
                room: shortcut.width
            }
            Column {
                id: shortcutWords
                readonly property real beside: shortcut.width - shortcutCode.width - root.gap
                width: shortcutWords.beside >= root.stepsLeast ? shortcutWords.beside : shortcut.width
                spacing: Zoom.px(parent, Style.spacing.sm)

                TextEdit {
                    objectName: "heavyset-setup-url"
                    width: shortcutWords.width
                    readOnly: true
                    selectByMouse: true
                    textFormat: TextEdit.PlainText
                    wrapMode: TextEdit.WrapAtWordBoundaryOrAnywhere
                    text: root.setup !== null ? root.setup.url : ""
                    color: Commons.Color.foreground
                    selectionColor: Commons.Color.accent
                    font.family: Style.font.family
                    font.pixelSize: Zoom.px(parent, Style.font.caption)
                }
                VText {
                    objectName: "heavyset-setup-allow"
                    width: shortcutWords.width
                    text: root.setup !== null ? root.setup.allow : ""
                    dim: true
                }
                VText {
                    objectName: "heavyset-setup-privacy"
                    width: shortcutWords.width
                    text: root.setup !== null ? root.setup.privacy : ""
                    dim: true
                }
            }
        }
    }
}
