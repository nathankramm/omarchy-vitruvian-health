pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons
import "zoom.js" as Zoom

// A line that needs the person to choose (round 70): a box in the theme's accent, the color a selected tab's border
// is, the width of the content under it; the question's first words in bold, then its details, then the choices as
// real buttons: the go-ahead in the accent, as a selected tab, and Cancel plain. Every word is the engine's.
Rectangle {
    id: root

    property string title: ""
    property string details: ""
    property string go: ""
    property string cancel: ""
    // the go-ahead painted as a selected tab; false where neither choice is the default (the memory question)
    property bool goAhead: true
    // the details in the attention color (the local model at the memory floor)
    property bool attention: false
    property color attentionColor: Commons.Color.urgent
    // the whole sentence, as a screen reader reads the box
    property string text: ""
    // what it lists, a line each under its details: [{name, goes}], a file and where it goes (round 78, item 106)
    property var rows: []
    // the names' column: the longest name, never more than half the box
    readonly property real nameWidth: Math.min(column.width / 2, Math.ceil(Math.max.apply(null, [0].concat(root.rows.map(r => rowFont.advanceWidth(r.name))))))

    signal accepted
    signal canceled

    readonly property real pad: Zoom.px(parent, Style.spacing.lg)

    implicitHeight: column.implicitHeight + 2 * root.pad
    height: implicitHeight
    color: "transparent"
    radius: Style.cornerRadius
    border.width: 2
    border.color: Commons.Color.accent
    Accessible.role: Accessible.AlertMessage
    Accessible.name: root.text !== "" ? root.text : root.title + " " + root.details

    Column {
        id: column
        x: root.pad
        y: root.pad
        width: root.width - 2 * root.pad
        spacing: Zoom.px(parent, Style.spacing.sm)

        VText {
            objectName: "prompt-title"
            visible: root.title !== ""
            width: column.width
            text: root.title
            font.bold: true
        }
        VText {
            id: detailsText
            objectName: "prompt-details"
            visible: root.details !== ""
            width: column.width
            text: root.details
            color: root.attention ? root.attentionColor : Commons.Color.foreground
        }
        FontMetrics {
            id: rowFont
            font: detailsText.font
        }
        Repeater {
            model: root.rows
            delegate: Row {
                id: row
                required property var modelData
                objectName: root.objectName + "-row"
                spacing: Zoom.px(parent, Style.spacing.lg)
                VText {
                    objectName: "prompt-row-name"
                    width: root.nameWidth
                    text: row.modelData.name
                    wrapMode: Text.NoWrap
                    elide: Text.ElideMiddle
                }
                VText {
                    objectName: "prompt-row-goes"
                    width: column.width - root.nameWidth - row.spacing
                    text: row.modelData.goes
                    dim: true
                }
            }
        }
        Row {
            topPadding: Zoom.px(parent, Style.spacing.xs)
            spacing: Zoom.px(parent, Style.spacing.md)
            // named after the prompt, so a bench finds each prompt's own: "agent-confirm-go", "drop-ask-cancel"
            VButton {
                objectName: root.objectName + "-go"
                visible: root.go !== ""
                text: root.go
                selected: root.goAhead
                onClicked: root.accepted()
            }
            VButton {
                objectName: root.objectName + "-cancel"
                visible: root.cancel !== ""
                text: root.cancel
                onClicked: root.canceled()
            }
        }
    }
}
