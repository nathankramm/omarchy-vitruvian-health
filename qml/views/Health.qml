pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons
import ".."
import "../zoom.js" as Zoom

// Health (§9.4): three sections, daily metrics, fitness against the ideal and labs as written
// (D163: no other results), and health notes; no import line, Records lists imports (D173). Every
// table reads the bold value · its dim context · its comparison, in the same columns (D155, D165, D166).
VScroll {
    id: root

    property var host: null
    readonly property var card: root.host ? root.host.card : null
    readonly property var health: root.card ? root.card.health : null
    // the Body table's widths, so both views line up (D82)
    readonly property real labelWidth: Zoom.px(parent, Style.space(200))
    // the tables stop at Body's width on a wide window, so a value stays near its name (round 18)
    readonly property real col: Math.max(Zoom.px(parent, Style.space(90)), (Math.min(root.width, Zoom.px(parent, Style.space(800))) - Zoom.px(parent, Style.space(220))) / 4)
    // with no fitness test done yet, Latest and Date would be columns of dashes: only the ideal shows
    // (round 18)
    readonly property bool anyFitness: root.health !== null && root.health.fitness.some(r => r.measured)

    contentHeight: column.implicitHeight

    // wrap, never cut a value off (D72); a space before the next column, and the value's column wider
    // than the date's, so "54 mL/min/1.73 m²" never touches its date (round 18). Body's columns match.
    component Cell: VText {
        property real span: 1
        width: root.col * span
        rightPadding: Zoom.px(parent, Style.spacing.lg)
    }
    component ValueCell: Cell {
        span: 1.2
    }

    // a row's date: past its limit it takes the attention color, and nothing else changes (D185)
    component DateCell: Cell {
        span: 0.8
        property bool old: false
        dim: !old
        color: old && root.card ? root.card.theme.attention : Commons.Color.foreground
    }

    // three columns in every table, in the same places: the bold value, its dim context, then
    // what it is compared with (D155, D165). Daily: 30-day average · Date · Ideal (D166)
    component TableHead: Row {
        id: head
        property string value: "Latest"
        property string context: "Date"
        property string comparison: ""
        // false: only the comparison's column, for a table with nothing measured yet (round 18)
        property bool measured: true
        objectName: "health-head"
        VText {
            width: root.labelWidth
            text: " "
        }
        ValueCell {
            visible: head.measured
            text: head.value
            dim: true
        }
        Cell {
            span: 0.8
            visible: head.measured
            text: head.context
            dim: true
        }
        Cell {
            text: head.comparison
            dim: true
        }
    }

    Column {
        id: column
        width: root.width
        spacing: Zoom.px(parent, Style.spacing.xxl)

        Repeater {
            model: root.health ? root.health.notes : []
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
            VHeading {
                text: "Daily"
            }
            // no Daily row with a reading in 30 days: how new the newest is, and where more comes from (round 72)
            VLinkedLine {
                objectName: "health-daily-newest"
                visible: root.health !== null && !!root.health.daily_newest
                width: root.measure
                opacity: 0.7
                text: visible ? root.health.daily_newest.text : ""
                link: visible ? root.health.daily_newest.link : ""
                onClicked: root.host.goAfterClick("add")
            }
            // what an empty section says, in the text color, as every empty view says it (round 18)
            VText {
                width: root.measure
                visible: root.health !== null && root.health.daily.length === 0
                // every export that fills Daily, WHOOP's too: with WHOOP alone, the line read as if it never would (round 51)
                text: "No daily data yet. An Apple Health or Health Connect export adds resting heart rate, HRV, sleep, steps and blood pressure; a WHOOP export adds resting heart rate, HRV and sleep."
            }
            TableHead {
                visible: root.health !== null && root.health.daily.length > 0
                value: "30-day average"
                comparison: "Ideal"
            }
            Repeater {
                model: root.health ? root.health.daily : []
                delegate: Row {
                    id: daily
                    required property var modelData
                    objectName: "health-row"
                    MetricName {
                        width: root.labelWidth
                        text: daily.modelData.label
                        host: root.host
                        metric: daily.modelData.id
                    }
                    // the ideal is judged on the average, so the average is the bold value (D165); under a
                    // blood-pressure stop, or over it, it takes the attention color (round 25)
                    ValueCell {
                        text: daily.modelData.mean30
                        font.bold: true
                        color: daily.modelData.flag && root.card ? root.card.theme.attention : Commons.Color.foreground
                    }
                    // the newest reading's day: daily data is often days old without sync (D166); an HRV past
                    // twice its window takes the attention color (round 25)
                    DateCell {
                        text: daily.modelData.date
                        old: daily.modelData.old === true
                    }
                    // the ideal, met on the 30-day average (D164), marked "✓" as a finished site is in the check-in:
                    // the accent is this window's link color (round 20)
                    Cell {
                        text: daily.modelData.ideal + (daily.modelData.met === true ? " ✓" : "")
                    }
                }
            }
            Repeater {
                model: root.health ? root.health.daily_flags : []
                delegate: VText {
                    required property string modelData
                    width: root.measure
                    text: modelData
                    dim: true
                }
            }
        }

        Column {
            width: column.width
            spacing: Zoom.px(parent, Style.spacing.sm)
            VHeading {
                text: "Fitness"
            }
            TableHead {
                comparison: "Ideal"
                measured: root.anyFitness
            }
            Repeater {
                model: root.health ? root.health.fitness : []
                delegate: Row {
                    id: fit
                    required property var modelData
                    objectName: "health-row"
                    MetricName {
                        width: root.labelWidth
                        text: fit.modelData.label
                        host: root.host
                        metric: fit.modelData.id
                    }
                    ValueCell {
                        visible: root.anyFitness
                        text: fit.modelData.latest
                        font.bold: true
                    }
                    DateCell {
                        visible: root.anyFitness
                        text: fit.modelData.date
                        old: fit.modelData.old
                    }
                    Cell {
                        text: fit.modelData.ideal
                    }
                }
            }
            Repeater {
                model: root.health ? root.health.fitness_footnotes : []
                delegate: VText {
                    required property string modelData
                    width: root.measure
                    text: modelData
                    dim: true
                    font.pixelSize: Zoom.px(parent, Style.font.caption)
                }
            }
            // one button and one line under the table, as Body's tape line (D73, D173, D185)
            // as far under its table as Body's check-in row is under the tape (round 18)
            Row {
                objectName: "fitness-status"
                topPadding: Zoom.px(parent, Style.spacing.xxl) - Zoom.px(parent, Style.spacing.sm)
                spacing: Zoom.px(parent, Style.spacing.xxl)
                VButton {
                    id: startFitness
                    objectName: "start-fitness"
                    text: root.health ? root.health.fitness_status.button : ""
                    primary: root.health !== null && root.health.fitness_status.due
                    onClicked: root.host.goAfterClick("fitness")
                }
                // the status, then fitness tests just saved, " · " between them: beside the button that
                // starts them (round 18)
                Row {
                    // level with the button, not with the row: the row's padding is above both
                    anchors.verticalCenter: startFitness.verticalCenter
                    spacing: root.wordSpace
                    VText {
                        text: root.health ? root.health.fitness_status.text : ""
                        color: root.health && root.health.fitness_status.due && root.card ? root.card.theme.attention : Commons.Color.foreground
                    }
                    VText {
                        visible: fitnessResult.visible
                        text: "·"
                        Accessible.ignored: true
                    }
                    VResult {
                        id: fitnessResult
                        room: Zoom.px(parent, Style.space(320))
                        host: root.host
                        view: "health"
                        slot: "checkin"
                    }
                }
            }
        }

        Column {
            width: column.width
            spacing: Zoom.px(parent, Style.spacing.sm)
            visible: root.health !== null && root.health.labs.length > 0
            VHeading {
                text: "Labs"
            }
            TableHead {
                comparison: "Lab's range"
            }
            Repeater {
                model: root.health ? root.health.labs : []
                delegate: Row {
                    id: lab
                    required property var modelData
                    objectName: "health-row"
                    MetricName {
                        width: root.labelWidth
                        text: lab.modelData.label
                        host: root.host
                        metric: lab.modelData.id
                    }
                    ValueCell {
                        text: lab.modelData.text
                        font.bold: true
                    }
                    DateCell {
                        text: lab.modelData.date
                        old: lab.modelData.old
                    }
                    Cell {
                        text: lab.modelData.lab_range
                    }
                }
            }
        }
    }
}
