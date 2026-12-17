pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons
import "zoom.js" as Zoom

// The values of one document that wait, under its own line in Records (round 64: only a flagged value waits, and it
// waits here, never on a screen of its own). Each says why it waits; ✓ keeps it, ✗ drops it, and a click on the value
// corrects it and keeps it. A date that reads both ways is asked once, above them.
Column {
    id: root

    property var host: null
    // the card's `held`: the document's rows, its date question, its agent's note
    property var held: null
    // under an import's source line, Keep all is here, since that line has no buttons of its own
    property bool ownKeepAll: false
    property int fixing: -1
    property string message: ""
    // the row a message is about; -1 for the whole document's
    property int messageRow: -1
    // a run started here has yet to answer: a second press is refused until it does (round 58)
    property bool busy: false
    // the names' column: as wide as the widest name, up to 320 px, so the values line up beside them; a longer name
    // breaks between its pieces (round 64)
    readonly property real nameWidth: {
        let widest = 0;
        for (const row of (root.held ? root.held.rows : []))
            widest = Math.max(widest, nameMetrics.advanceWidth(row.name));
        return Math.min(widest + Zoom.px(root, Style.spacing.lg), Zoom.px(root, Style.space(320)), root.width);
    }

    spacing: Zoom.px(parent, Style.spacing.sm)

    FontMetrics {
        id: nameMetrics
        font.family: Style.font.family
        font.pixelSize: Zoom.px(root, Style.font.body)
    }

    function once(verbArgs, done) {
        if (root.busy)
            return;
        root.busy = true;
        root.host.run(verbArgs, function (result, code) {
            root.busy = false;
            done(result, code);
        });
    }

    function cancelFix() {
        root.fixing = -1;
        root.message = "";
    }

    function say(row, text) {
        root.messageRow = row;
        root.message = text;
    }

    // ✓, Keep all, and a correction that reads right: the rows as they read now
    function keep(rows, extra) {
        root.once(["approve", root.held.id].concat(rows.map(r => String(r.row))).concat(extra || []), function (result, code) {
            if (!result || !result.ok) {
                root.say(rows.length === 1 ? rows[0].row : -1, result ? result.error : "Vitruvian could not save that.");
                return;
            }
            root.message = "";
            root.host.report("records", root.held.id, result.text, true);
        });
    }

    function keepAll() {
        root.keep(root.held.rows.filter(r => r.savable), ["--all"]);
    }

    function drop(r) {
        root.once(["drop", root.held.id, String(r.row)], function (result, code) {
            if (!result || !result.ok)
                root.say(r.row, result ? result.error : "Vitruvian could not drop that.");
        });
    }

    // the answer reads the rows that waited on it, and those that read right now are kept at once: a value waits only
    // while something about it is suspect (round 64)
    function dateOrder(order) {
        root.once(["date-order", root.held.id, order], function (result, code) {
            if (!result || !result.ok) {
                root.say(-1, result ? result.error : "");
                return;
            }
            if (result.ready.length > 0)
                root.keep(result.ready.map(n => ({
                            "row": n
                        })));
        });
    }

    function fix(r, value, unit, date) {
        const args = ["fix-row", root.held.id, String(r.row), value, unit];
        if (date !== "")
            args.push("--date", date);
        root.once(args, function (result, code) {
            // a correction that reads right is kept at once: no second press (D187)
            if (result && result.ok && result.row && result.row.status !== "held") {
                root.cancelFix();
                root.keep([r]);
            } else {
                root.say(r.row, result && result.row ? result.row.reason : (result ? result.error : ""));
            }
        });
    }

    // a reply that could not be read: one sentence, never the engine's format errors (D175)
    VText {
        visible: root.held !== null && root.held.error_text !== ""
        width: parent.width
        text: root.held ? root.held.error_text : ""
        color: root.host ? root.host.attention : Commons.Color.urgent
    }

    VText {
        visible: root.held !== null && root.held.notes !== ""
        width: parent.width
        text: root.held ? "Your agent's note: " + root.held.notes : ""
        dim: true
    }

    // asked once for the document, only when what it says of its own dates disagrees (round 64)
    Column {
        objectName: "date-ask"
        visible: root.held !== null && !!root.held.date_ask
        width: parent.width
        spacing: Zoom.px(parent, Style.spacing.sm)
        VText {
            width: parent.width
            text: root.held && root.held.date_ask ? root.held.date_ask.text : ""
        }
        Row {
            spacing: Zoom.px(parent, Style.spacing.lg)
            Repeater {
                model: root.held && root.held.date_ask ? root.held.date_ask.choices : []
                delegate: VButton {
                    required property var modelData
                    objectName: "date-" + modelData.order
                    compact: true
                    text: modelData.label
                    onClicked: root.dateOrder(modelData.order)
                }
            }
        }
    }

    Repeater {
        model: root.held ? root.held.rows : []
        delegate: Column {
            id: line
            required property var modelData
            objectName: "held-row"
            width: root.width
            spacing: Zoom.px(parent, Style.spacing.sm)

            // name, value and date, wrapping under the name where the window is narrow, never cut (D114); the
            // mapped name only when it differs, after a " · " a line breaks at, never inside either (round 20)
            Flow {
                id: cells
                width: line.width
                spacing: Zoom.px(parent, Style.spacing.lg)
                VPieces {
                    width: root.nameWidth
                    rightPadding: Zoom.px(parent, Style.spacing.lg)
                    text: line.modelData.name
                }
                // the value and its date, one cell: the date under the value when both don't fit beside the name,
                // never on a line of its own under a long name (round 64's shots). Its width from the texts' own
                // widths and the room, never from where they were laid (round 34b)
                Flow {
                    id: valueCell
                    objectName: "held-cell"
                    readonly property real room: line.width - root.nameWidth - cells.spacing
                    readonly property real valueWidth: line.modelData.fixable ? heldValue.implicitWidth : plainValue.implicitWidth
                    readonly property real whole: valueCell.valueWidth + valueCell.spacing + heldDate.implicitWidth
                    width: Math.min(valueCell.whole, valueCell.room >= valueCell.valueWidth ? valueCell.room : line.width)
                    spacing: Zoom.px(parent, Style.spacing.lg)
                    // the value is the way to correct it (round 64: the old Fix)
                    VLink {
                        id: heldValue
                        objectName: "held-value"
                        visible: line.modelData.fixable
                        text: line.modelData.value
                        font.bold: true
                        activeFocusOnTab: true
                        onClicked: root.fixing = line.modelData.row
                    }
                    VText {
                        id: plainValue
                        visible: !line.modelData.fixable
                        text: line.modelData.value
                        font.bold: true
                    }
                    VText {
                        id: heldDate
                        objectName: "held-date"
                        text: line.modelData.date
                        dim: true
                    }
                }
            }
            // why it waits, then ✓ and ✗, level with its first line, beside the reason they answer (D173)
            Row {
                id: answers
                spacing: Zoom.px(parent, Style.spacing.lg)
                VText {
                    objectName: "held-why"
                    // its first line level with the buttons' words, however many lines it takes: centered, one that
                    // wrapped sat 1 px above them (round 74)
                    y: Math.round((drop.height - nameMetrics.height) / 2)
                    visible: text !== ""
                    width: Math.min(implicitWidth, line.width - [keep, rmssd, drop].reduce((taken, b) => taken + (b.visible ? b.width + answers.spacing : 0), 0))
                    text: line.modelData.status_text
                    color: root.host ? root.host.attention : Commons.Color.urgent
                }
                VButton {
                    id: keep
                    objectName: "held-keep"
                    visible: line.modelData.savable && root.held.ok
                    compact: true
                    text: "✓"
                    accessibleName: "Keep"
                    onClicked: root.keep([line.modelData])
                }
                // an app's HRV Apple Health files as SDNN: the person says it is RMSSD (round 38, M23)
                VButton {
                    id: rmssd
                    visible: (line.modelData.rmssd || "") !== "" && root.held.ok
                    compact: true
                    text: line.modelData.rmssd || ""
                    onClicked: root.keep([line.modelData], ["--rmssd"])
                }
                VButton {
                    id: drop
                    objectName: "held-drop"
                    compact: true
                    text: "✗"
                    accessibleName: "Drop"
                    onClicked: root.drop(line.modelData)
                }
            }
            // the boxes and their buttons wrap where the window is narrow, and Enter in any box keeps it (round 33, M23)
            Flow {
                id: fixForm
                objectName: "fix-form"

                function confirm() {
                    root.fix(line.modelData, fixValue.text.trim(), fixUnit.text.trim(), fixDate.text.trim());
                }

                visible: root.fixing === line.modelData.row
                width: line.width
                spacing: Zoom.px(parent, Style.spacing.md)
                VField {
                    id: fixValue
                    objectName: "fix-value"
                    placeholder: "value"
                    text: line.modelData.fix_value
                    onEscaped: root.cancelFix()
                    onAccepted: fixForm.confirm()
                }
                VField {
                    id: fixUnit
                    objectName: "fix-unit"
                    text: line.modelData.fix_unit
                    placeholder: line.modelData.units_text
                    onEscaped: root.cancelFix()
                    onAccepted: fixForm.confirm()
                }
                VField {
                    id: fixDate
                    placeholder: "date YYYY-MM-DD"
                    text: line.modelData.fix_date
                    onEscaped: root.cancelFix()
                    onAccepted: fixForm.confirm()
                }
                Item {
                    width: fixKeep.width
                    height: fixValue.height
                    VButton {
                        id: fixKeep
                        objectName: "fix-confirm"
                        anchors.verticalCenter: parent.verticalCenter
                        text: "Keep"
                        onClicked: fixForm.confirm()
                    }
                }
                Item {
                    width: fixCancel.width
                    height: fixValue.height
                    VButton {
                        id: fixCancel
                        objectName: "fix-cancel"
                        anchors.verticalCenter: parent.verticalCenter
                        text: "Cancel"
                        onClicked: root.cancelFix()
                    }
                }
            }
            VText {
                width: line.width
                visible: root.message !== "" && root.messageRow === line.modelData.row
                text: root.message
                color: root.host ? root.host.attention : Commons.Color.urgent
            }
        }
    }

    VButton {
        objectName: "held-keep-all"
        visible: root.ownKeepAll && root.held !== null && root.held.keep_all !== ""
        compact: true
        text: root.held ? root.held.keep_all : ""
        onClicked: root.keepAll()
    }

    VText {
        width: parent.width
        visible: root.message !== "" && root.messageRow === -1
        text: root.message
        color: root.host ? root.host.attention : Commons.Color.urgent
    }
}
