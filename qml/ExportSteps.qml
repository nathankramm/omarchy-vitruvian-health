pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import "zoom.js" as Zoom

// Each health export on offer with its steps, from the card's rows: onboarding and Add a document both
// paint them here, so the two never drift apart (D146, D186).
Column {
    id: root

    property var exports: []

    spacing: Zoom.px(parent, Style.spacing.lg)

    Repeater {
        model: root.exports
        delegate: Column {
            id: exportBlock
            required property var modelData
            width: root.width
            spacing: Zoom.px(parent, Style.spacing.sm)

            VText {
                text: exportBlock.modelData.title
                font.bold: true
            }
            Repeater {
                model: exportBlock.modelData.steps
                delegate: VText {
                    required property string modelData
                    required property int index
                    width: root.width
                    text: (index + 1) + ". " + modelData
                }
            }
        }
    }
}
