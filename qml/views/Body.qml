pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons
import ".."
import "../zoom.js" as Zoom

// Body (§9.4): facts only (D137): fat to lose and muscle to build, weight and body fat
// against the ideal, the tape table over-ideal first, check-in dates and the definition.
// No phase and no advice line: the plan owns direction.
VScroll {
    id: root

    property var host: null
    readonly property var card: root.host ? root.host.card : null
    readonly property var body: root.card ? root.card.body : null
    // Health's columns: capped on a wide window, the value's column wider than the next (round 18)
    readonly property real col: Math.max(Zoom.px(parent, Style.space(90)), (Math.min(root.width, Zoom.px(parent, Style.space(800))) - Zoom.px(parent, Style.space(220))) / 4)
    // with no site measured yet, You, Gap and % of ideal would be a column of dashes: only the ideal shows
    // (narrows D73, round 18)
    readonly property bool anyTape: root.body !== null && root.body.tape.some(r => r.measured)

    contentHeight: column.implicitHeight

    // a space before the next column (round 18)
    component Cell: VText {
        property real span: 1
        width: root.col * span
        rightPadding: Zoom.px(parent, Style.spacing.lg)
    }

    Column {
        id: column
        width: root.width
        spacing: Zoom.px(parent, Style.spacing.xxl)

        // the first run's steps left at "Your first check-in" or later, one link back to them (round 35, G-4)
        VLinkedLine {
            objectName: "finish-setup"
            width: root.measure
            visible: root.card !== null && !!root.card.onboarding.resume
            text: root.card && root.card.onboarding.resume ? root.card.onboarding.resume.text : ""
            link: root.card && root.card.onboarding.resume ? root.card.onboarding.resume.link : ""
            onClicked: root.host.goAfterClick("onboarding")
        }

        // what an empty record says, in the body text's size, as every empty view says it (round 18)
        VText {
            visible: root.body !== null && root.body.needs !== ""
            width: root.measure
            text: root.body ? root.body.needs : ""
        }

        Column {
            spacing: Zoom.px(parent, Style.spacing.xs)
            Row {
                spacing: Zoom.px(parent, Style.space(48))
                Repeater {
                    model: root.body ? root.body.headline : []
                    delegate: Column {
                        id: big
                        required property var modelData
                        spacing: Zoom.px(parent, Style.spacing.xs)
                        VText {
                            text: big.modelData.label
                            dim: true
                        }
                        VText {
                            text: big.modelData.value
                            font.pixelSize: Zoom.px(parent, Style.font.displayLarge)
                            font.bold: true
                        }
                    }
                }
            }
            // where both gaps come from, said once (D111)
            VText {
                visible: root.body !== null && root.body.headline_source !== ""
                text: root.body ? root.body.headline_source : ""
                dim: true
                font.pixelSize: Zoom.px(parent, Style.font.caption)
            }
            // a weight under its ideal with fat to lose: the gap is fat against muscle (D187)
            VText {
                width: root.measure
                visible: root.body !== null && root.body.headline_note !== ""
                text: root.body ? root.body.headline_note : ""
            }
            // at 16 and 17 the ideal is a grown man's: the gaps are a direction (round 25)
            VText {
                objectName: "age-line"
                width: root.measure
                visible: root.body !== null && root.body.age_line !== ""
                text: root.body ? root.body.age_line : ""
            }
        }

        Column {
            spacing: Zoom.px(parent, Style.spacing.sm)

            Row {
                // no header without a weight or a body fat to head
                visible: root.body !== null && (root.body.weight !== null || root.body.body_fat !== null)
                VText {
                    width: Zoom.px(parent, Style.space(200))
                    text: " "
                }
                Cell {
                    span: 1.2
                    text: "You"
                    dim: true
                }
                Cell {
                    span: 0.8
                    text: "Ideal"
                    dim: true
                }
            }

            Repeater {
                model: root.body ? [
                    {
                        "metric": "weight",
                        "row": root.body.weight
                    },
                    {
                        "metric": "body_fat_pct",
                        "row": root.body.body_fat
                    }
                ] : []
                delegate: Row {
                    id: measured
                    required property var modelData
                    visible: measured.modelData.row !== null
                    MetricName {
                        width: Zoom.px(parent, Style.space(200))
                        text: measured.modelData.row ? measured.modelData.row.label : ""
                        host: root.host
                        metric: measured.modelData.metric
                    }
                    Cell {
                        span: 1.2
                        text: measured.modelData.row ? measured.modelData.row.you : ""
                        font.bold: true
                    }
                    Cell {
                        span: 0.8
                        text: measured.modelData.row ? measured.modelData.row.ideal : ""
                    }
                    // an old weight's date takes the attention color, and nothing else changes (D185)
                    VText {
                        readonly property bool old: measured.modelData.row !== null && measured.modelData.row.old === true
                        width: root.col * 2
                        text: measured.modelData.row ? measured.modelData.row.note : ""
                        dim: !old
                        color: old && root.card ? root.card.theme.attention : Commons.Color.foreground
                    }
                }
            }
        }

        Repeater {
            model: root.body ? root.body.notes : []
            delegate: VText {
                required property string modelData
                width: root.measure
                text: modelData
                color: root.card ? root.card.theme.attention : Commons.Color.foreground
            }
        }

        Column {
            width: column.width
            spacing: Zoom.px(parent, Style.spacing.sm)

            Row {
                VText {
                    width: Zoom.px(parent, Style.space(200))
                    text: "Site"
                    dim: true
                }
                Cell {
                    visible: root.anyTape
                    span: 1.2
                    text: "You"
                    dim: true
                }
                Cell {
                    span: 0.8
                    text: "Ideal"
                    dim: true
                }
                Cell {
                    visible: root.anyTape
                    text: "Gap"
                    dim: true
                }
                Cell {
                    visible: root.anyTape
                    text: "% of ideal"
                    dim: true
                }
            }

            Repeater {
                model: root.body ? root.body.tape : []
                delegate: Row {
                    id: tapeRow
                    required property var modelData
                    MetricName {
                        width: Zoom.px(parent, Style.space(200))
                        text: tapeRow.modelData.label
                        host: root.host
                        metric: tapeRow.modelData.id
                    }
                    Cell {
                        visible: root.anyTape
                        span: 1.2
                        text: tapeRow.modelData.you
                        font.bold: true
                    }
                    Cell {
                        span: 0.8
                        text: tapeRow.modelData.ideal
                    }
                    // "at ideal" says it in words; the accent is this window's link color (round 20)
                    Cell {
                        visible: root.anyTape
                        text: tapeRow.modelData.gap
                    }
                    Cell {
                        visible: root.anyTape
                        text: tapeRow.modelData.pct
                        dim: true
                    }
                }
            }
        }

        // one button and one line under the table: the button first (D73, D185)
        Row {
            spacing: Zoom.px(parent, Style.spacing.xxl)
            VButton {
                text: root.body ? root.body.tape_status.button : ""
                objectName: "start-checkin"
                primary: root.body !== null && root.body.tape_status.due
                onClicked: root.host.goAfterClick("checkin")
            }
            // the status, then a check-in just saved, " · " between them: beside the button that starts one
            // (round 18)
            Row {
                anchors.verticalCenter: parent.verticalCenter
                spacing: statusSpace.advanceWidth
                TextMetrics {
                    id: statusSpace
                    font.family: Style.font.family
                    font.pixelSize: Zoom.px(root, Style.font.body)
                    text: " "
                }
                VText {
                    text: root.body ? root.body.tape_status.text : ""
                    color: root.body && root.body.tape_status.due && root.card ? root.card.theme.attention : Commons.Color.foreground
                }
                VText {
                    visible: checkinResult.visible
                    text: "·"
                    Accessible.ignored: true
                }
                VResult {
                    id: checkinResult
                    objectName: "checkin-result"
                    room: Zoom.px(parent, Style.space(320))
                    host: root.host
                    view: "body"
                    slot: "checkin"
                }
            }
        }

        // the height in this line opens Your details (D163)
        Text {
            id: definition
            // the link's color: StyledText underlines every link, and only rich text can say not to (D180)
            readonly property color tint: definition.hoveredLink !== "" ? (root.card ? root.card.theme.link : Commons.Color.accent) : Commons.Color.foreground
            objectName: "definition"
            width: root.measure
            wrapMode: Text.Wrap
            textFormat: Text.RichText
            text: root.body ? root.body.definition_parts.before + "<a href=\"details\" style=\"text-decoration:none;color:" + definition.tint + "\">" + root.body.definition_parts.height + "</a>" + root.body.definition_parts.after : ""
            color: Commons.Color.foreground
            opacity: definition.hoveredLink !== "" ? 1 : 0.7
            font.family: Style.font.family
            font.pixelSize: Zoom.px(parent, Style.font.caption)
            renderType: Text.NativeRendering
            // the words without the link's markup (D176)
            Accessible.name: root.body ? root.body.definition_parts.before + root.body.definition_parts.height + root.body.definition_parts.after : ""
            onLinkActivated: root.host.go("details")
            HoverHandler {
                cursorShape: parent.hoveredLink !== "" ? Qt.PointingHandCursor : Qt.ArrowCursor
            }
        }

        VText {
            width: root.measure
            visible: root.body !== null && root.body.ffmi_note !== ""
            text: root.body ? root.body.ffmi_note : ""
            dim: true
            font.pixelSize: Zoom.px(parent, Style.font.caption)
        }
    }
}
