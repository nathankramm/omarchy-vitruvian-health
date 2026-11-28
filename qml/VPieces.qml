pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import "zoom.js" as Zoom

// A line of pieces joined by " · " (the setup line, a dose's rest and reserve): it breaks only between pieces,
// never inside one, and the dot between two pieces shows only while they share a line, so no line starts or ends
// on one (round 20). A piece wider than the whole line wraps on lines of its own. `pieces` is the list, or `text`
// the engine's joined line; `label` a soft word opening it and `softTail` soft pieces closing it ("Focus:", the sites,
// "3 of your 4 days", D352).
Flow {
    id: root

    property string text: ""
    property var pieces: []
    property bool dim: false
    property string label: ""
    property var softTail: []
    property int pixelSize: Zoom.px(parent, Style.font.body)
    // an empty piece takes no place: a row with no equipment to name starts with its note
    readonly property var own: (root.pieces.length > 0 ? root.pieces : root.text.split(" · ")).filter(piece => piece !== "")
    readonly property var parts: root.own.concat(root.softTail.filter(piece => piece !== ""))
    // the rig finds a line of pieces by this
    readonly property bool joinedLine: true

    visible: root.parts.length > 0

    // one space either side of the dot, as every " · " (D173), read once the font is set
    TextMetrics {
        id: space
        font.family: Style.font.family
        font.pixelSize: root.pixelSize
        text: " "
    }
    TextMetrics {
        id: dotWidth
        font.family: Style.font.family
        font.pixelSize: root.pixelSize
        text: "\u00b7"
    }

    // on the first piece's line, a space before it, soft as the setup's own labels
    VText {
        visible: root.label !== "" && root.parts.length > 0
        rightPadding: space.advanceWidth
        text: root.label
        dim: true
        font.pixelSize: root.pixelSize
    }

    Repeater {
        id: pieceList
        model: root.parts
        delegate: Row {
            id: piece
            required property string modelData
            required property int index
            readonly property bool last: piece.index === root.parts.length - 1
            // a piece of the soft tail, and the dot before one
            readonly property bool soft: root.dim || piece.index >= root.own.length
            readonly property real room: root.width - root.leftPadding - root.rightPadding
            // what the dot after a piece takes: a space either side of it
            readonly property real dotRoom: piece.last ? 0 : dotWidth.advanceWidth + 2 * space.advanceWidth
            // a piece wider than the line wraps alone, and the next starts a line of its own
            readonly property bool alone: said.implicitWidth + piece.dotRoom > piece.room
            // the next piece on this line: read again once every piece is laid out
            readonly property bool nextShares: {
                const next = pieceList.count > piece.index + 1 ? pieceList.itemAt(piece.index + 1) : null;
                return next !== null && Math.abs(next.y - piece.y) < 1;
            }
            VText {
                id: said
                width: Math.min(implicitWidth, piece.room)
                text: piece.modelData
                dim: piece.soft
                font.pixelSize: root.pixelSize
            }
            // its width stays whether it shows or not, so showing it never moves a piece
            VText {
                visible: !piece.last && !piece.alone
                opacity: piece.nextShares ? (root.dim || piece.index + 1 >= root.own.length ? 0.7 : 1) : 0
                leftPadding: space.advanceWidth
                rightPadding: space.advanceWidth
                text: "·"
                font.pixelSize: root.pixelSize
                Accessible.ignored: true
            }
        }
    }
}
