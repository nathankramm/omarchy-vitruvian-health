import QtQuick
import qs.Commons
import qs.Commons as Commons
import "palette.js" as Palette
import "zoom.js" as Zoom

// A text button in theme colors; `primary` fills with the accent; `urgent` is an outline
// button with its text in the theme's urgent color (Delete everything, D104). A view that hands
// it the keyboard gets Enter or Space = clicked, Tab and Shift+Tab =
// stepped, Esc = escaped; its screen reader name drops the arrow (D176). `compact` is the same
// outlined button at a text line's height, for an action inside a row (Remove, D187).
Rectangle {
    id: root

    property string text: ""
    property bool primary: false
    property bool selected: false
    property bool urgent: false
    property bool compact: false
    // what a screen reader says for a button whose label is a mark (✓ is "Keep"); else its label
    property string accessibleName: ""
    // the engine's colors where the theme's own fall short (D204)
    readonly property var paint: Palette.of(root)

    signal clicked
    signal stepped(int step)
    signal escaped

    implicitWidth: label.implicitWidth + (root.compact ? Zoom.px(parent, Style.spacing.sm) : Zoom.px(parent, Style.spacing.controlPaddingX)) * 2
    implicitHeight: root.compact ? label.implicitHeight + 2 : Math.max(Zoom.px(parent, Style.spacing.controlHeight), label.implicitHeight + Zoom.px(parent, Style.spacing.controlPaddingY) * 2)
    radius: Style.cornerRadius
    opacity: root.enabled ? 1 : 0.45
    color: root.primary ? Commons.Color.accent : (mouse.containsMouse || root.selected ? Style.hoverFill : "transparent")
    // a filled button that is selected (Make a plan while its question is open, round 70) gets the focus ring: an accent
    // border on the accent fill would not show
    border.width: root.activeFocus || (root.primary && root.selected) ? 2 : (root.primary ? 0 : 1)
    border.color: (root.activeFocus || root.selected) && root.primary ? Commons.Color.foreground : (root.selected || root.activeFocus ? Commons.Color.accent : (root.paint ? root.paint.border : Style.normalBorderColor))

    Accessible.role: Accessible.Button
    Accessible.name: root.accessibleName !== "" ? root.accessibleName : root.text.replace(/^‹ | ›$/g, "")
    Accessible.focusable: true
    Accessible.onPressAction: {
        if (root.enabled)
            root.clicked();
    }

    Keys.onReturnPressed: root.clicked()
    Keys.onEnterPressed: root.clicked()
    Keys.onSpacePressed: root.clicked()
    Keys.onTabPressed: root.stepped(1)
    Keys.onBacktabPressed: root.stepped(-1)
    Keys.onEscapePressed: root.escaped()

    Text {
        id: label
        anchors.centerIn: parent
        // a label never wraps, so a range needs no word joiner: without it, its font's taller line can't
        // move the label off its neighbors' baseline ("1–3 years", round 18)
        text: root.text.replace(/\u2060/g, "")
        textFormat: Text.PlainText
        color: root.primary ? (root.paint ? root.paint.on_accent : Commons.Color.background) : (root.selected ? (root.paint ? root.paint.link : Commons.Color.accent) : (root.urgent ? (root.paint ? root.paint.urgent : Commons.Color.urgent) : Commons.Color.foreground))
        font.family: Style.font.family
        font.pixelSize: Zoom.px(parent, Style.font.body)
        font.bold: root.primary || root.selected
        renderType: Text.NativeRendering
        Accessible.ignored: true
    }

    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.clicked()
    }
}
