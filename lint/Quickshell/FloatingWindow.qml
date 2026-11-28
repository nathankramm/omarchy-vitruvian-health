import QtQuick

// Lint-only stand-in for Quickshell's FloatingWindow (a top-level window):
// the members the panel uses, with the real names.
Item {
    id: root
    property string title: ""
    property color color: "transparent"
    property size minimumSize: Qt.size(0, 0)
    property size maximumSize: Qt.size(0, 0)
}
