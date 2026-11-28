pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons

// The hover quick view (§9.3, D107): the status line, the engine's You / Ideal table,
// its lines and footer.
Column {
    id: root

    property var quick: null
    // the top line: the bar's state in words, or why there is no card (D59, D61)
    property string status: ""
    // the theme's attention yellow when the bar figure is yellow; "" otherwise
    property string attention: ""

    width: Style.space(420)
    spacing: Style.spacing.md

    readonly property real youWidth: Style.space(110)
    readonly property real idealWidth: Style.space(120)
    readonly property bool hasTable: root.quick !== null && root.quick.header !== null && root.quick.rows.length > 0

    VHeading {
        width: root.width
        visible: root.status !== ""
        text: root.status
        // the waist line is the index, never a warning (D119); a refusal reason is (D61)
        color: root.quick === null && root.attention !== "" ? root.attention : Commons.Color.foreground
    }

    // no card yet and no refusal: say so
    VText {
        width: root.width
        visible: root.quick === null && root.status === ""
        text: "Vitruvian is starting"
        font.pixelSize: Style.font.title
        font.bold: true
    }

    Item {
        visible: root.hasTable
        width: root.width
        height: youHead.implicitHeight

        VText {
            id: youHead
            x: root.width - root.idealWidth - root.youWidth
            width: root.youWidth
            horizontalAlignment: Text.AlignRight
            text: root.hasTable ? root.quick.header.you : ""
            dim: true
            font.pixelSize: Style.font.caption
        }
        VText {
            x: root.width - root.idealWidth
            width: root.idealWidth
            horizontalAlignment: Text.AlignRight
            text: root.hasTable ? root.quick.header.ideal : ""
            dim: true
            font.pixelSize: Style.font.caption
        }
    }

    Repeater {
        model: root.quick ? root.quick.rows : []
        delegate: Item {
            id: row
            required property var modelData
            width: root.width
            height: Math.max(labelColumn.implicitHeight, you.implicitHeight)

            Column {
                id: labelColumn
                width: root.width - root.idealWidth - root.youWidth
                VText {
                    width: parent.width
                    text: row.modelData.label
                    dim: true
                }
                VText {
                    visible: row.modelData.note !== ""
                    width: parent.width
                    text: row.modelData.note
                    dim: true
                    font.pixelSize: Style.font.caption
                }
            }
            VText {
                id: you
                x: root.width - root.idealWidth - root.youWidth
                width: root.youWidth
                horizontalAlignment: Text.AlignRight
                text: row.modelData.you
                font.bold: true
            }
            VText {
                x: root.width - root.idealWidth
                width: root.idealWidth
                horizontalAlignment: Text.AlignRight
                text: row.modelData.ideal
            }
        }
    }

    // a rule between the table and the lines, never above nothing (round 18)
    Rectangle {
        width: root.width
        height: 1
        color: Commons.Color.foreground
        opacity: 0.15
        visible: root.quick !== null && root.quick.lines.length > 0 && (root.status !== "" || root.hasTable)
    }

    // the check-in and what waits for review, in the attention color when they ask for it
    Repeater {
        model: root.quick ? root.quick.lines : []
        delegate: VText {
            required property var modelData
            width: root.width
            text: modelData.text
            color: modelData.attention && root.attention !== "" ? root.attention : Commons.Color.foreground
        }
    }

    VText {
        width: root.width
        // no footer, no line: the card ends where its text does (D68)
        visible: root.quick !== null && root.quick.footer !== ""
        text: root.quick ? root.quick.footer : ""
        dim: true
        font.pixelSize: Style.font.caption
    }
}
