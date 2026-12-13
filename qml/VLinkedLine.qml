import QtQuick
import qs.Commons
import qs.Commons as Commons
import "zoom.js" as Zoom

// A sentence and the link that acts on it: " · " between them when the two fit one line; when they don't,
// the link starts the next line on its own, with no dot left hanging at a line's end and nothing past the
// edge (round 18).
Flow {
    id: root

    property string text: ""
    property string link: ""
    // a second answer after the link, " · " between them (Cancel after Ask ›, round 69)
    property string second: ""
    property color color: Commons.Color.foreground
    property bool linkEnabled: true

    signal clicked
    signal secondClicked

    // one space either side of the dot (D173), read once the font is set
    spacing: oneSpace.advanceWidth

    TextMetrics {
        id: oneSpace
        font.family: Style.font.family
        font.pixelSize: Zoom.px(root, Style.font.body)
        text: " "
    }

    readonly property real secondWidth: root.second !== "" ? root.spacing + dot2.implicitWidth + root.spacing + other.implicitWidth : 0
    readonly property bool oneLine: said.implicitWidth + root.spacing + dot.implicitWidth + root.spacing + action.implicitWidth + root.secondWidth <= root.width

    VText {
        id: said
        // with two answers they start the next line together whenever all of it doesn't fit one
        width: root.second !== "" && !root.oneLine ? root.width : Math.min(implicitWidth, root.width)
        text: root.text
        color: root.color
    }
    VText {
        id: dot
        visible: root.link !== "" && root.oneLine
        text: "·"
        color: root.color
        Accessible.ignored: true
    }
    VLink {
        id: action
        visible: root.link !== ""
        text: root.link
        enabled: root.linkEnabled
        opacity: enabled ? 1 : 0.5
        onClicked: root.clicked()
    }
    VText {
        id: dot2
        visible: root.second !== "" && root.link !== ""
        text: "·"
        color: root.color
        Accessible.ignored: true
    }
    VLink {
        id: other
        visible: root.second !== ""
        text: root.second
        enabled: root.linkEnabled
        opacity: enabled ? 1 : 0.5
        onClicked: root.secondClicked()
    }
}
