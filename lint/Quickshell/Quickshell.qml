pragma Singleton
import QtQuick

// Lint-only stand-in for Quickshell's application singleton: environment
// lookup and execDetached, the two members this repo uses.
QtObject {
    id: root
    property var screens: []

    function env(name) {
        return "";
    }

    function execDetached(command) {
    }
}
