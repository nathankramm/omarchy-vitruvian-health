import QtQuick
import qs.Commons
import qs.Commons as Commons
import "zoom.js" as Zoom

// What is running, on one line (round 26): "Importing export.zip · 45%" with its share painted under it, "Claude is
// reading lab-report.pdf in a terminal window · 2 min"; then its result as a notice, until × or the next job's (round
// 78, item 103: it went after 20 seconds). The engine words it all and says how far; this only paints it.
Column {
    id: root

    property var card: null
    // the room the line has
    property real room: Zoom.px(parent, Style.space(600))
    // the job kinds this line shows: every kind by default
    property var kinds: ["import", "add", "coach"]
    readonly property var activity: root.card && root.card.activity ? root.card.activity : null
    readonly property bool running: root.activity !== null && root.activity.running === true
    readonly property string text: root.activity !== null && root.kinds.indexOf(root.activity.kind) >= 0 ? root.activity.text : ""
    readonly property bool hasShare: root.running && typeof root.activity.progress === "number"
    // what the view paints beside this line already (the job notice, the document's banner): a result that says the
    // same is left to it, never said twice (round 68)
    property var said: []
    // a result that is a problem, in the theme's attention color (the engine's, D204)
    property color attention: Commons.Color.urgent
    // Stop waiting, for a run whose agent Vitruvian can't watch (round 35, F-2): the verb it runs, else ""
    readonly property string action: root.running && root.text !== "" && root.activity.action ? root.activity.action : ""

    // the host runs the verb: this only paints
    signal acted(string action)
    // × on the result: the card's id of it (notice-close)
    signal closed(string id)

    visible: root.text !== "" && (root.running || root.said.indexOf(root.text) < 0)
    spacing: Zoom.px(parent, Style.spacing.xs)

    Flow {
        visible: root.running
        width: root.room
        spacing: Zoom.px(parent, Style.spacing.lg)
        VText {
            width: Math.min(implicitWidth, root.room)
            text: root.running ? root.text : ""
        }
        VLink {
            visible: root.action !== ""
            text: root.action !== "" ? root.activity.link : ""
            activeFocusOnTab: visible
            onClicked: root.acted(root.action)
        }
    }
    VNotice {
        objectName: "activity-result"
        room: root.room
        text: root.running ? "" : root.text
        good: root.activity === null || root.activity.good !== false
        attention: root.attention
        onClosed: root.closed(root.activity.id || "")
    }
    // the share read so far, as a thin bar the line's text says in numbers
    Rectangle {
        id: track
        objectName: "activity-track"
        visible: root.hasShare
        width: Math.min(Zoom.px(parent, Style.space(240)), root.room)
        height: Zoom.px(parent, Style.space(3))
        radius: height / 2
        color: Qt.alpha(Commons.Color.foreground, 0.18)
        Accessible.ignored: true
        Rectangle {
            objectName: "activity-share"
            width: root.hasShare ? track.width * root.activity.progress : 0
            height: track.height
            radius: track.radius
            color: Commons.Color.foreground
        }
    }
}
