import QtQuick
import qs.Commons
import qs.Commons as Commons
import "palette.js" as Palette
import "zoom.js" as Zoom

// A one-line entry box with a unit after it. Enter = accepted, Tab = skipped,
// Esc = escaped, Shift+Tab in an empty box = back, Up and Down = up and down, Left at the
// text's start = leftEdge and Right at its end = rightEdge (otherwise they move the cursor);
// the owner decides what each means.
Rectangle {
    id: root

    property alias text: input.text
    property string unit: ""
    property string placeholder: ""
    // what a screen reader calls a box with no placeholder (D176)
    property string label: ""
    property alias inputFocus: input.focus
    // the engine's bounds for the box, when it takes only those (the birth year, D162)
    property alias validator: input.validator
    // the engine's length for the box, so nothing typed is cut without a word (U3)
    property alias maxLength: input.maximumLength
    readonly property bool acceptable: input.acceptableInput
    readonly property bool typing: input.activeFocus
    // the engine's colors where the theme's own fall short (D204)
    readonly property var paint: Palette.of(root)

    signal accepted
    signal skipped
    signal escaped
    signal back
    signal up
    signal down
    signal leftEdge
    signal rightEdge

    // the keyboard into this box, the cursor at the end of its text, or at its start
    function take(atStart) {
        input.forceActiveFocus();
        input.cursorPosition = atStart ? 0 : input.text.length;
    }

    function clear() {
        input.text = "";
    }

    // a saved text longer than the box shows its start, never its end cut mid-letter (round 18); once laid
    // out, since the box scrolls to its cursor again when it gets its width
    function showStart() {
        if (input.activeFocus)
            return;
        input.cursorPosition = 0;
        input.ensureVisible(0);
    }
    // a box made with its text already set (Your setup's "other" line) gets no change signal: start here too
    Component.onCompleted: Qt.callLater(root.showStart)
    Connections {
        target: input
        function onTextChanged() {
            Qt.callLater(root.showStart);
        }
        function onWidthChanged() {
            Qt.callLater(root.showStart);
        }
    }

    implicitWidth: Zoom.px(parent, Style.space(160))
    implicitHeight: Zoom.px(parent, Style.spacing.controlHeight) + Zoom.px(parent, Style.spacing.inputPaddingY)
    radius: Style.cornerRadius
    color: "transparent"
    border.width: input.activeFocus ? 2 : 1
    border.color: input.activeFocus ? Commons.Color.accent : (root.paint ? root.paint.border : Style.normalBorderColor)

    TextInput {
        id: input
        anchors.left: parent.left
        anchors.right: unitLabel.left
        anchors.verticalCenter: parent.verticalCenter
        anchors.leftMargin: Zoom.px(parent, Style.spacing.controlPaddingX)
        anchors.rightMargin: Zoom.px(parent, Style.spacing.sm)
        color: Commons.Color.foreground
        selectionColor: Commons.Color.accent
        font.family: Style.font.family
        font.pixelSize: Zoom.px(parent, Style.font.title)
        clip: true
        Accessible.role: Accessible.EditableText
        Accessible.name: root.label !== "" ? root.label : root.placeholder
        Keys.onReturnPressed: root.accepted()
        Keys.onEnterPressed: root.accepted()
        Keys.onTabPressed: root.skipped()
        Keys.onEscapePressed: root.escaped()
        Keys.onUpPressed: root.up()
        Keys.onDownPressed: root.down()
        // only at the text's edge, with nothing selected; otherwise the cursor moves (D157)
        Keys.onLeftPressed: event => {
            event.accepted = input.cursorPosition === 0 && input.selectedText === "";
            if (event.accepted)
                root.leftEdge();
        }
        Keys.onRightPressed: event => {
            event.accepted = input.cursorPosition === input.text.length && input.selectedText === "";
            if (event.accepted)
                root.rightEdge();
        }
        // only an empty box: Shift+Tab with text in it is left alone (D152)
        Keys.onBacktabPressed: event => {
            event.accepted = input.text === "";
            if (event.accepted)
                root.back();
        }
    }

    Text {
        anchors.left: input.left
        anchors.verticalCenter: parent.verticalCenter
        visible: input.text === "" && !input.activeFocus
        text: root.placeholder
        textFormat: Text.PlainText
        color: root.paint ? root.paint.hint : Commons.Color.foreground
        opacity: root.paint ? 1 : 0.45
        Accessible.ignored: true
        font.family: Style.font.family
        // the size of what is typed in its place (round 18)
        font.pixelSize: Zoom.px(parent, Style.font.title)
    }

    Text {
        id: unitLabel
        anchors.right: parent.right
        anchors.rightMargin: Zoom.px(parent, Style.spacing.controlPaddingX)
        anchors.verticalCenter: parent.verticalCenter
        text: root.unit
        textFormat: Text.PlainText
        color: Commons.Color.foreground
        opacity: 0.7
        font.family: Style.font.family
        font.pixelSize: Zoom.px(parent, Style.font.body)
    }
}
