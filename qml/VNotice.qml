import QtQuick
import qs.Commons
import qs.Commons as Commons
import "zoom.js" as Zoom

// Every notice in one look (round 78, item 103): what a control did, an import's or a document's result, a refusal, a
// confirmation, an error. The round-70 box in the theme's accent, its first sentence in bold, a way on after it, and ×.
// It stays until the person closes it with ×, acts on it, or a newer notice takes its place: nothing here, or in any
// view, takes one down on a timer (tests/test_notices_stay.py). Every word is the engine's or the view's.
Rectangle {
    id: root

    property string text: ""
    // good news in the text color; a problem in the attention color (D187)
    property bool good: true
    property color attention: Commons.Color.urgent
    // the way on after the sentence ("Open folder ›"), or ""
    property string link: ""
    // a notice that ends on a path: the engine's sentence, then the path whole on one line, cut in its middle only
    // where it alone is wider than the line (round 46b, round 50)
    property string lead: ""
    property string path: ""
    // the room the line leaves it
    property real room: Zoom.px(parent, Style.space(600))
    property bool closable: true

    // what a notice offers besides its way on (the banner's Undo), under its words
    default property alias content: more.data

    signal closed
    signal followed

    // the journey rig reads a notice as one text, as a person does, never its parts (tools/journey-bench.sh)
    readonly property font font: title.font
    readonly property string sentence: root.path !== "" ? root.lead : root.text
    // the first sentence, bold: up to its first ".", "!", "?" or ":" that a space follows, else the whole
    readonly property int leadEnd: {
        const m = /[.!?:](?=\s)/.exec(root.sentence);
        return m ? m.index + 1 : root.sentence.length;
    }
    readonly property string titleText: root.sentence.slice(0, root.leadEnd)
    readonly property string detailsText: root.sentence.slice(root.leadEnd).trim()
    // what it holds, from its own words, never from its parts' `visible`, which a hidden parent turns off: a view that
    // hides it by its oneLine would loop (Plan's beside-the-buttons line)
    readonly property bool hasDetails: root.detailsText !== ""
    readonly property bool hasPath: root.path !== ""
    readonly property bool hasLink: root.link !== ""
    readonly property bool hasMore: more.children.length > 0
    readonly property color ink: root.good ? Commons.Color.foreground : root.attention
    readonly property real pad: Zoom.px(parent, Style.spacing.md)
    readonly property real gap: Zoom.px(parent, Style.spacing.md)
    readonly property real closeRoom: root.closable ? close.implicitWidth + root.gap : 0
    // the most its words may take: the room less the box's padding and ×
    readonly property real maxRoom: Math.max(0, root.room - 2 * root.pad - root.closeRoom)
    // a short sentence and its way on share one line, " · " between them, as "Saved · Open folder ›" always has
    // (round 18); a longer one puts the way on under it, never painted over the sentence (round 63)
    readonly property real besideWidth: title.implicitWidth + 2 * space.advanceWidth + dot.implicitWidth + wayOn.implicitWidth
    readonly property bool linkBeside: root.hasLink && !root.hasDetails && !root.hasPath && root.besideWidth <= root.maxRoom
    // what it says on its widest line, and the room its words get within the room
    // a notice with more under its words (the banner's buttons) takes the whole room
    readonly property real natural: root.hasMore ? root.room : root.linkBeside ? root.besideWidth : Math.max(title.implicitWidth, root.hasDetails ? details.implicitWidth : 0, root.hasPath ? whole.implicitWidth : 0, root.hasLink ? wayOn.implicitWidth : 0)
    readonly property real textRoom: Math.min(root.natural, root.maxRoom)
    // it says all of it with no line wrapped, within the room: a view sets it beside its buttons, else under them
    readonly property bool oneLine: root.natural <= root.textRoom && !root.hasDetails && !root.hasPath && (!root.hasLink || root.linkBeside) && !root.hasMore

    visible: root.text !== "" || root.path !== ""
    width: Math.ceil(root.textRoom + 2 * root.pad + root.closeRoom)
    implicitHeight: Math.max(column.implicitHeight, close.implicitHeight) + 2 * root.pad
    height: root.visible ? implicitHeight : 0
    color: "transparent"
    radius: Style.cornerRadius
    border.width: 2
    border.color: Commons.Color.accent
    Accessible.role: Accessible.AlertMessage
    Accessible.name: root.path !== "" ? root.lead + " " + root.path : root.text

    TextMetrics {
        id: space
        font: title.font
        text: " "
    }

    // its words top to bottom: the sentence, its path, its way on (beside the sentence where both fit), what it offers
    Item {
        id: column
        x: root.pad
        y: root.pad
        width: root.textRoom
        implicitHeight: root.hasMore ? more.y + more.implicitHeight : root.hasLink && !root.linkBeside ? wayOn.y + wayOn.height : root.hasPath ? whole.y + whole.height : root.hasDetails ? details.y + details.height : title.height
        readonly property real spacing: Zoom.px(parent, Style.spacing.xs)

        VText {
            id: title
            objectName: "notice-title"
            readonly property bool noticePart: true
            width: Math.min(implicitWidth, column.width)
            text: root.titleText
            font.bold: true
            color: root.ink
        }
        VText {
            id: details
            objectName: "notice-details"
            readonly property bool noticePart: true
            visible: root.hasDetails
            y: title.height + column.spacing
            width: Math.min(implicitWidth, column.width)
            text: root.detailsText
            color: root.ink
        }
        VText {
            id: whole
            objectName: "result-path"
            readonly property bool noticePart: true
            visible: root.hasPath
            y: (root.hasDetails ? details.y + details.height : title.height) + column.spacing
            width: Math.min(implicitWidth, column.width)
            text: root.path
            color: root.ink
            wrapMode: Text.NoWrap
            elide: Text.ElideMiddle
        }
        VText {
            id: dot
            readonly property bool noticePart: true
            visible: root.linkBeside
            x: title.width + space.advanceWidth
            text: "·"
            color: root.ink
            Accessible.ignored: true
        }
        VLink {
            id: wayOn
            objectName: "result-link"
            visible: root.hasLink
            x: root.linkBeside ? dot.x + dot.width + space.advanceWidth : 0
            y: root.linkBeside ? title.baselineOffset - wayOn.baselineOffset : (root.hasPath ? whole.y + whole.height : root.hasDetails ? details.y + details.height : title.height) + column.spacing
            text: root.link
            activeFocusOnTab: visible
            onClicked: root.followed()
        }
        Column {
            id: more
            visible: root.hasMore
            y: (root.hasLink && !root.linkBeside ? wayOn.y + wayOn.height : root.hasPath ? whole.y + whole.height : root.hasDetails ? details.y + details.height : title.height) + column.spacing
            width: column.width
            topPadding: Zoom.px(parent, Style.spacing.xs)
            spacing: Zoom.px(parent, Style.spacing.sm)
        }
    }
    // × closes it, and only it
    VLink {
        id: close
        objectName: "notice-close"
        readonly property bool noticePart: true
        visible: root.closable
        anchors.right: parent.right
        anchors.rightMargin: root.pad
        y: root.pad
        text: "×"
        activeFocusOnTab: visible
        Accessible.role: Accessible.Button
        Accessible.name: "Close"
        onClicked: root.closed()
    }
}
