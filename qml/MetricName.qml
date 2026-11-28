import QtQuick

// A metric's name in a view's table: clicking it opens Definitions at its entry (D149).
VLink {
    id: root

    property var host: null
    property string metric: ""
    readonly property bool linked: root.host !== null && root.metric !== ""

    objectName: root.linked ? "metric-" + root.metric : ""
    enabled: root.linked
    onClicked: root.host.openReference(root.metric)
}
