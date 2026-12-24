pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons
import "zoom.js" as Zoom

// Export to workout app (round 80): the chooser its button opens, in the accent box with × Vitruvian's notices use:
// the title, the line that asks, an app's button and its lines in one fixed order (Liftosaur, then HeavySet), the one
// picked last saying "Last used", and what stays in Vitruvian. A click picks an app, or Enter or Space on the button the
// keyboard is on: given the keyboard, the chooser puts it on the app used last, else the first, and Tab goes from app to
// app, then to ×; Esc and × close it. Every word is the engine's (plan-apps).
Rectangle {
    id: root

    property var host: null
    // plan-apps' answer: the words and the rows
    property var apps: null
    readonly property real pad: Zoom.px(parent, Style.spacing.lg)
    readonly property real gap: Zoom.px(parent, Style.spacing.md)
    // what opening it brings into view: the whole box
    readonly property real headHeight: root.height

    signal picked(string app)
    signal closed

    objectName: "workout-apps"
    implicitHeight: column.implicitHeight + 2 * root.pad
    height: implicitHeight
    color: "transparent"
    radius: Style.cornerRadius
    border.width: 2
    border.color: Commons.Color.accent
    Accessible.role: Accessible.Grouping
    Accessible.name: root.apps !== null ? root.apps.title : ""

    Keys.onEscapePressed: root.closed()
    // given the keyboard (Plan's reveal), the chooser hands it to an app's button: Enter picks at once
    onActiveFocusChanged: {
        if (root.activeFocus)
            root.focusRow();
    }

    // lays it out now, so its height is known before the next frame (Plan's reveal)
    function settle() {
        column.forceLayout();
    }

    // the button of the app used last, else the first
    function focusRow() {
        let row = null;
        for (let i = 0; i < rows.count; i++) {
            const item = rows.itemAt(i);
            if (item !== null && (row === null || item.modelData.last))
                row = item;
        }
        if (row !== null)
            row.button.forceActiveFocus();
    }

    // Tab and Shift+Tab on an app's button: the next or the last app's, and past either end ×
    function stepFrom(index, step) {
        const next = rows.itemAt(index + step);
        if (next !== null)
            next.button.forceActiveFocus();
        else
            close.forceActiveFocus();
    }

    Column {
        id: column
        x: root.pad
        y: root.pad
        width: root.width - 2 * root.pad - close.width - root.gap
        spacing: Zoom.px(parent, Style.spacing.md)

        VText {
            objectName: "workout-apps-title"
            width: column.width
            text: root.apps !== null ? root.apps.title : ""
            font.bold: true
        }
        VText {
            objectName: "workout-apps-lead"
            width: column.width
            text: root.apps !== null ? root.apps.lead : ""
        }
        Repeater {
            id: rows
            model: root.apps !== null ? root.apps.rows : []

            // an app: a button with its name, "Last used" beside it, and under it what it is and how it gets the days
            delegate: Column {
                id: row
                required property var modelData
                required property int index
                property alias button: pick
                objectName: "workout-app-row-" + row.modelData.app
                width: column.width
                spacing: Zoom.px(parent, Style.spacing.xs)

                Row {
                    spacing: Zoom.px(parent, Style.spacing.md)
                    VButton {
                        id: pick
                        objectName: "workout-app-" + row.modelData.app
                        text: row.modelData.name
                        accessibleName: [row.modelData.name, row.modelData.line, row.modelData.quiet, row.modelData.last ? root.apps.last_used : ""].filter(t => t !== "").join(" ")
                        onClicked: root.picked(row.modelData.app)
                        onStepped: step => root.stepFrom(row.index, step)
                        onEscaped: root.closed()
                    }
                    VText {
                        objectName: "workout-app-last"
                        visible: row.modelData.last
                        anchors.verticalCenter: pick.verticalCenter
                        text: root.apps !== null ? root.apps.last_used : ""
                        dim: true
                        font.pixelSize: Zoom.px(parent, Style.font.caption)
                    }
                }
                VText {
                    objectName: "workout-app-line"
                    width: row.width
                    text: row.modelData.line
                }
                VText {
                    objectName: "workout-app-quiet"
                    visible: row.modelData.quiet !== ""
                    width: row.width
                    text: row.modelData.quiet
                    dim: true
                }
            }
        }
        // said once, for both apps
        VText {
            objectName: "workout-apps-note"
            width: column.width
            text: root.apps !== null ? root.apps.note : ""
            dim: true
        }
    }
    // × closes it, as it closes a notice
    VLink {
        id: close
        objectName: "workout-apps-close"
        anchors.right: parent.right
        anchors.rightMargin: root.pad
        y: root.pad
        text: "×"
        activeFocusOnTab: true
        Accessible.role: Accessible.Button
        Accessible.name: root.apps !== null ? root.apps.close : ""
        onClicked: root.closed()
    }
}
