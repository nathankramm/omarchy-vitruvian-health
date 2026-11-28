import QtQuick
import qs.Commons

// Lint-only stand-in for omarchy-shell's Ui/KeyboardPanel.qml (a layer-shell
// PanelWindow on the installed shell): the members this repo uses, with the
// real names and types, checked against the installed file.
Item {
    id: root

    required property Item anchorItem
    required property QtObject bar
    property var owner: null
    property int padding: Style.spacing.popupPadding
    property int contentWidth: Style.space(280)
    property int contentHeight: Style.space(200)
    property var borderSpec: ({})
    property bool centerOnBar: false
    property bool open: false
    property Item focusTarget: null
    property Component content: null
    readonly property Item loadedContent: null
    readonly property real loadedContentHeight: 0

    function fittedContentWidth(width, cap) {
        return width;
    }

    function fittedContentHeight(implicitHeight, cap) {
        return implicitHeight;
    }

    function close() {
        root.open = false;
    }
}
