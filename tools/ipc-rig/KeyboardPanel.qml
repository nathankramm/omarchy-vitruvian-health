import QtQuick
import Quickshell
import qs.Commons
import qs.Commons as Commons

// tools/ipc-bench.sh's stand-in for the shell's KeyboardPanel, which needs a Wayland layer shell: the members
// Vitruvian's bar uses, and its content in a FloatingWindow on the popups' colors while it is open. Never installed.
FloatingWindow {
    id: root
    required property Item anchorItem
    required property QtObject bar
    property var owner: null
    property int padding: Style.spacing.popupPadding
    property int contentWidth: Style.space(280)
    property int contentHeight: Style.space(200)
    property var borderSpec: Border.surfaceSpec("popups", "border", Commons.Color.popups.border, Math.max(1, Style.space(2)))
    property bool centerOnBar: false
    property bool open: false
    property Item focusTarget: null
    property Component content: null
    readonly property Item loadedContent: loader.item
    readonly property real loadedContentHeight: loader.item ? loader.item.implicitHeight : 0
    readonly property var coordinatorKey: owner || root
    readonly property Item frame: frameItem
    // where the real panel draws its card on its full-screen layer
    readonly property rect cardTarget: Qt.rect(900, Style.bar.sizeHorizontal + 8, root.contentWidth, root.implicitHeight)

    function fittedContentWidth(width, cap) {
        return width;
    }
    function fittedContentHeight(height, cap) {
        return height;
    }
    function close() {
        root.open = false;
    }

    title: "rig-dropdown"
    visible: root.open
    implicitWidth: root.contentWidth
    implicitHeight: Math.max(1, root.contentHeight + 2 * root.padding)
    color: Commons.Color.popups.background

    // the panel whole, its padding and color, for a picture
    Rectangle {
        id: frameItem
        anchors.fill: parent
        color: Commons.Color.popups.background

        Loader {
            id: loader
            x: root.padding
            y: root.padding
            width: root.contentWidth - 2 * root.padding
            active: root.content !== null
            sourceComponent: root.content
        }
    }
}
