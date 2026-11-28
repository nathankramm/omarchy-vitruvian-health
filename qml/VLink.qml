import QtQuick
import qs.Commons as Commons
import "palette.js" as Palette

// A word or line that acts: a pointing hand and the accent under the pointer, the Omarchy way, never
// an underline (D180), and named for a screen reader without its arrow (D176). Not enabled, it is
// plain text. A view that sets activeFocusOnTab gets the accent on focus and Enter or Space = clicked.
VText {
    id: root

    readonly property alias hovered: mouse.containsMouse
    // its color away from the pointer; `color` is the hover's
    property color restColor: Commons.Color.foreground
    // false paints nothing but keeps the link's place in the Tab order, which `visible` would lose (D186)
    property bool shown: true
    readonly property bool lit: mouse.containsMouse || root.activeFocus
    // the engine's colors where the theme's own fall short (D204)
    readonly property var paint: Palette.of(root)

    signal clicked

    color: root.lit ? (root.paint ? root.paint.link : Commons.Color.accent) : root.restColor
    opacity: !root.shown ? 0 : root.lit || !root.dim ? 1 : 0.7
    Accessible.role: root.enabled ? Accessible.Link : Accessible.StaticText
    Accessible.focusable: root.activeFocusOnTab
    Accessible.name: root.text.replace(/ [›⌄]$/, "")
    Accessible.onPressAction: {
        if (root.enabled)
            root.clicked();
    }

    Keys.onReturnPressed: root.clicked()
    Keys.onEnterPressed: root.clicked()
    Keys.onSpacePressed: root.clicked()

    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.clicked()
    }
}
