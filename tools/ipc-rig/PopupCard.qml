import QtQuick
import Quickshell
import qs.Commons
import qs.Commons as Commons

// tools/ipc-bench.sh's stand-in for the shell's PopupCard, which needs a Wayland layer shell: the members Vitruvian's
// bar uses, and its content in a FloatingWindow on the popups' colors while it is open. Never installed.
FloatingWindow {
    id: root
    required property Item anchorItem
    required property QtObject bar
    property var owner: null
    property int padding: Style.spacing.popupPadding
    property int contentWidth: Style.space(280)
    property int contentHeight: Style.space(200)
    property var borderSpec: Border.localOrSurfaceSpec("popups", "border", Commons.Color.popups.border, Commons.Color.popups.border, Math.max(1, Style.space(2)))
    property bool open: false
    property string triggerMode: "click"
    readonly property bool containsMouse: false
    readonly property var coordinatorKey: owner || root
    readonly property Item frame: frameItem
    // where the real card sits: its anchor's corner in the bar's window, and the screen and bar it measures from
    readonly property real screenW: 1280
    readonly property real screenH: 800
    readonly property real barThickness: Style.bar.sizeHorizontal
    readonly property QtObject anchor: QtObject {
        readonly property rect rect: Qt.rect(1000, Style.bar.sizeHorizontal + 8, 1, 1)
    }
    default property alias contentItem: holder.children

    function fittedContentWidth(width, cap) {
        return width;
    }
    function fittedContentHeight(height, cap) {
        return height;
    }
    function close() {
        root.open = false;
    }

    title: "rig-hover"
    visible: root.open
    implicitWidth: Math.max(1, root.contentWidth)
    implicitHeight: Math.max(1, root.contentHeight + 2 * root.padding)
    color: Commons.Color.popups.background

    // the card whole, its padding and color, for a picture
    Rectangle {
        id: frameItem
        anchors.fill: parent
        color: Commons.Color.popups.background

        Item {
            id: holder
            x: root.padding
            y: root.padding
            width: root.contentWidth - 2 * root.padding
            height: root.contentHeight
        }
    }
}
