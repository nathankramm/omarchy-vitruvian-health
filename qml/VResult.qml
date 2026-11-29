import QtQuick
import qs.Commons
import qs.Commons as Commons
import "zoom.js" as Zoom

// What a control just did, beside it on its own line (round 18): good news in the text color, a
// problem in the attention color (D187), and an optional way on after " · " ("Open folder ›"). It
// takes no room until it has something to say, and the line it sits on never moves the page.
Row {
    id: root

    // the window's last result when it is this control's: `view` and `slot` name the place (round 18)
    property var host: null
    property string view: ""
    property string slot: ""
    readonly property var mine: root.host !== null && root.host.result !== null && root.host.result.view === root.view && root.host.result.slot === root.slot ? root.host.result : null
    property string text: root.mine ? root.mine.text : ""
    property bool good: root.mine ? root.mine.good : true
    property string link: root.mine ? root.mine.link : ""
    property color attention: root.host ? root.host.attention : Commons.Color.urgent
    // the room the line leaves it
    property real room: Zoom.px(parent, Style.space(400))
    // a result that ends on a path ("…saved as ~/Documents/Vitruvian/….zip."): the engine's sentence, then the path
    // whole on one line after it or on the next, cut in its middle only where it alone is wider than the line, as
    // Records' folder is (round 46b; round 50, R49b-6: a short path split across two lines)
    readonly property string lead: root.mine ? root.mine.lead || "" : ""
    readonly property string path: root.mine ? root.mine.path || "" : ""
    readonly property real textRoom: root.room - (wayOn.visible ? dot.implicitWidth + wayOn.implicitWidth + 2 * root.spacing : 0)

    visible: root.text !== ""
    // one space either side of the dot, as every " · " (D173)
    spacing: space.advanceWidth

    TextMetrics {
        id: space
        font: said.font
        text: " "
    }

    VText {
        id: said
        visible: root.path === ""
        width: Math.min(implicitWidth, root.textRoom)
        text: root.text
        color: root.good ? Commons.Color.foreground : root.attention
    }
    Flow {
        id: pathed
        visible: root.path !== ""
        width: Math.min(lead.implicitWidth + pathed.spacing + whole.implicitWidth, root.textRoom)
        spacing: root.spacing
        VText {
            id: lead
            width: Math.min(implicitWidth, pathed.width)
            text: root.lead
            color: said.color
        }
        VText {
            id: whole
            objectName: "result-path"
            width: Math.min(implicitWidth, pathed.width)
            text: root.path
            color: said.color
            wrapMode: Text.NoWrap
            elide: Text.ElideMiddle
        }
    }
    VText {
        id: dot
        visible: root.link !== ""
        text: "·"
        color: said.color
        Accessible.ignored: true
    }
    VLink {
        id: wayOn
        objectName: "result-link"
        visible: root.link !== ""
        text: root.link
        onClicked: root.host.followResult()
    }
}
