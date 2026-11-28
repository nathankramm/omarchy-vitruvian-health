import QtQuick

// Lint-only stand-in for omarchy-shell's Ui/PanelKeyCatcher.qml: the members
// this repo uses, with the real names.
Item {
    property bool blocked: false

    signal closeRequested
    signal returnRequested
    signal activateRequested
    signal tabRequested(int direction)
}
