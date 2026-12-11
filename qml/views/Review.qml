pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons
import ".."
import "../zoom.js" as Zoom

// The review card (§6.10): the rows of the agent's proposal still waiting (D168), as written and
// converted, with the engine's status. Confirm saves a row in one click, and Fix corrects it and saves
// it, or Cancel (or Esc) closes it; Confirm all saves every one with no warning (D173). Discard keeps
// nothing more, and asks first in place, as Remove does (D187).
VScroll {
    id: root

    property var host: null
    readonly property var card: root.host ? root.host.card : null
    readonly property var review: root.card ? root.card.review : null
    property int fixing: -1
    property string message: ""
    // the row a message is about, beside its own buttons; -1 for Confirm all's line (round 18)
    property int messageRow: -1
    // Discard's question in place of the buttons, until Yes, No, Esc or about five seconds (D187)
    property bool askingDiscard: false
    // an engine run Review started has yet to answer: a second press is refused until it does (round 58: a double-click
    // on Confirm, or Enter twice in Fix, sent the same step twice, and the second answered a Review the first had closed)
    property bool busy: false

    contentHeight: column.implicitHeight
    Keys.onEscapePressed: root.askingDiscard = false

    function askDiscard() {
        root.askingDiscard = true;
        discardTimer.restart();
        root.forceActiveFocus();
    }

    Timer {
        id: discardTimer
        interval: 5000
        onTriggered: root.askingDiscard = false
    }

    // every run Review starts, one at a time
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

    // saves rows as they are; the review stays open while a row still waits (D173). The saved count goes
    // to Records, where the values now are, after the move: a notice set before it was lost (round 18)
    function save(rows, extra) {
        root.once(["approve", root.review.id].concat(rows.map(r => String(r.row))).concat(extra || []), function (result, code) {
            if (!result || !result.ok) {
                root.messageRow = rows.length === 1 ? rows[0].row : -1;
                root.message = result ? result.error : "Vitruvian could not save that.";
                return;
            }
            root.message = "";
            if (!result.open) {
                root.host.go("records");
                root.host.report("records", "top", result.text, true);
            }
        });
    }

    function discard() {
        const done = root.review.empty ? "" : root.review.discard_done;
        root.askingDiscard = false;
        root.once(["discard", root.review.id], function (result, code) {
            root.host.go("records");
            if (result && result.ok && done !== "")
                root.host.report("records", "top", done, true);
        });
    }

    // the choice saves nothing: the rows it reads right wait for Confirm, and the other way round can still be chosen
    // until they are saved (round 40, M2: one click saved every row, with no Undo)
    function dateOrder(order) {
        root.once(["date-order", root.review.id, order], function (result, code) {
            if (result && !result.ok) {
                root.messageRow = -1;
                root.message = result.error;
            }
        });
    }

    function fix(r, value, unit, date) {
        const args = ["fix-row", root.review.id, String(r.row), value, unit];
        if (date !== "")
            args.push("--date", date);
        root.once(args, function (result, code) {
            // a fix that reads right is saved at once: no second Confirm (D187)
            if (result && result.ok && result.row && result.row.status !== "held") {
                root.cancelFix();
                root.save([r]);
            } else {
                root.messageRow = r.row;
                root.message = result && result.row ? result.row.reason : (result ? result.error : "");
            }
        });
    }

    Column {
        id: column
        width: root.width
        spacing: Zoom.px(parent, Style.spacing.lg)

        VText {
            visible: root.review === null
            text: "No values to check."
        }

        VHeading {
            visible: root.review !== null
            width: root.measure
            text: root.review ? "Review: " + root.review.document : ""
        }

        // a photo, a scan or the local model's read: nothing was saved on its own, and this says why (round 63)
        VText {
            objectName: "review-risky"
            visible: root.review !== null && root.review.risky !== ""
            width: root.measure
            text: root.review ? root.review.risky : ""
            color: root.host ? root.host.attention : Commons.Color.urgent
        }

        VText {
            visible: root.review !== null && root.review.notes !== ""
            width: root.measure
            text: root.review ? "Your agent's note: " + root.review.notes : ""
            dim: true
        }

        // a reply that could not be read: one sentence, never the engine's format errors (D175)
        VText {
            visible: root.review !== null && root.review.error_text !== ""
            width: root.measure
            text: root.review ? root.review.error_text : ""
            color: root.host ? root.host.attention : Commons.Color.urgent
        }

        // a date that reads both ways round is asked once for the document, never typed on every row (round 35, G-1);
        // the way round chosen is the primary button, and the rows it reads right wait for Confirm (round 40, M2)
        Column {
            objectName: "date-ask"
            visible: root.review !== null && !!root.review.date_ask
            width: root.measure
            spacing: Zoom.px(parent, Style.spacing.sm)

            VText {
                width: parent.width
                text: root.review && root.review.date_ask ? root.review.date_ask.text : ""
            }
            Row {
                spacing: Zoom.px(parent, Style.spacing.lg)
                Repeater {
                    model: root.review && root.review.date_ask ? root.review.date_ask.choices : []
                    delegate: VButton {
                        required property var modelData
                        objectName: "date-" + modelData.order
                        text: modelData.label
                        primary: root.review !== null && !!root.review.date_ask && root.review.date_ask.chosen === modelData.order
                        onClicked: root.dateOrder(modelData.order)
                    }
                }
            }
        }

        // the agent found nothing to propose (D132): one line and Done
        // one sentence, in the body text's size, as every empty view says it (round 18)
        VText {
            visible: root.review !== null && root.review.empty
            width: root.measure
            text: root.review ? root.review.empty_text : ""
        }

        Repeater {
            model: root.review ? root.review.rows : []
            delegate: Rectangle {
                id: line
                required property var modelData
                // as wide as the tables, never the whole of a wide window (round 18)
                width: Math.min(column.width, Zoom.px(parent, Style.space(800)))
                height: rowColumn.implicitHeight + Zoom.px(parent, Style.spacing.md) * 2
                radius: Style.cornerRadius
                color: "transparent"
                border.width: 1
                // held or held by the change check (D169): the attention color
                readonly property bool attention: line.modelData.status === "held" || line.modelData.status === "check"
                border.color: line.attention && root.card ? root.card.theme.attention : (root.card ? root.card.theme.border : Style.normalBorderColor)

                Column {
                    id: rowColumn
                    x: Zoom.px(parent, Style.spacing.md)
                    y: Zoom.px(parent, Style.spacing.md)
                    width: line.width - Zoom.px(parent, Style.spacing.md) * 2
                    spacing: Zoom.px(parent, Style.spacing.sm)

                    // at half width the value, date and range wrap under the name; none is cut (D114)
                    // each cell at its own height, so every cell starts on the row's first baseline and no
                    // blank band opens between the lines (round 18)
                    Flow {
                        id: cells
                        width: rowColumn.width
                        spacing: Zoom.px(parent, Style.spacing.lg)
                        // the mapped name only when it differs from the label as written (D110), after a " · " that
                        // a line breaks at, never inside either (round 20)
                        VPieces {
                            width: Math.min(Zoom.px(parent, Style.space(400)), cells.width)
                            rightPadding: Zoom.px(parent, Style.spacing.lg)
                            text: line.modelData.name
                        }
                        VText {
                            width: Zoom.px(parent, Style.space(240))
                            text: line.modelData.converted !== "" ? line.modelData.converted : line.modelData.as_written
                            font.bold: true
                        }
                        VText {
                            width: Zoom.px(parent, Style.space(100))
                            text: line.modelData.date
                            dim: true
                        }
                        VText {
                            visible: text !== ""
                            text: line.modelData.lab_range !== "" ? "Lab's range " + line.modelData.lab_range : ""
                            dim: true
                        }
                    }
                    Row {
                        // no status for a row that is simply ready (D102); Confirm beside Fix (D173)
                        visible: line.modelData.status_text !== "" || line.modelData.savable
                        spacing: Zoom.px(parent, Style.spacing.lg)
                        VText {
                            anchors.verticalCenter: parent.verticalCenter
                            visible: line.modelData.status_text !== ""
                            text: line.modelData.status_text
                            color: line.attention && root.card ? root.card.theme.attention : Commons.Color.foreground
                            dim: !line.attention
                        }
                        // outlined: Confirm all is the view's one filled button (round 18)
                        VButton {
                            visible: line.modelData.savable && root.review.ok
                            text: "Confirm"
                            onClicked: root.save([line.modelData])
                        }
                        VButton {
                            visible: line.modelData.fixable && root.fixing !== line.modelData.row
                            text: "Fix"
                            onClicked: root.fixing = line.modelData.row
                        }
                        // an app's HRV Apple Health files as SDNN: the person says it is RMSSD (round 38, M23)
                        VButton {
                            visible: (line.modelData.rmssd || "") !== "" && root.review.ok
                            text: line.modelData.rmssd || ""
                            onClicked: root.save([line.modelData], ["--rmssd"])
                        }
                    }
                    // the boxes and their buttons wrap where the window is narrow, and Enter in any box confirms
                    // (round 33, M23: in a 630 px window Cancel ended 49 px past the edge)
                    Flow {
                        id: fixForm
                        objectName: "fix-form"

                        function confirm() {
                            root.fix(line.modelData, fixValue.text.trim(), fixUnit.text.trim(), fixDate.text.trim());
                        }

                        visible: root.fixing === line.modelData.row
                        width: rowColumn.width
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
                        // each button on its box's line, centered as it was in a row
                        Item {
                            width: fixConfirm.width
                            height: fixValue.height
                            VButton {
                                id: fixConfirm
                                objectName: "fix-confirm"
                                anchors.verticalCenter: parent.verticalCenter
                                text: "Confirm"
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
                    // why this row's fix or save didn't take, in the row (round 18)
                    VText {
                        width: Math.min(rowColumn.width, root.measure)
                        visible: root.message !== "" && root.messageRow === line.modelData.row
                        text: root.message
                        color: root.host ? root.host.attention : Commons.Color.urgent
                    }
                }
            }
        }

        VButton {
            visible: root.review !== null && root.review.empty
            text: "Done"
            primary: true
            onClicked: root.discard()
        }

        Row {
            visible: root.review !== null && !root.review.empty && !root.askingDiscard
            spacing: Zoom.px(parent, Style.spacing.lg)
            VButton {
                objectName: "confirm-all"
                visible: root.review !== null && root.review.all_label !== ""
                text: root.review ? root.review.all_label : ""
                primary: true
                // only the rows with no warning of their own: each with one is confirmed, or fixed, alone (round 63)
                onClicked: root.save(root.review.rows.filter(r => r.clean), ["--all"])
            }
            VButton {
                objectName: "discard"
                text: "Discard"
                onClicked: root.askDiscard()
            }
            VResult {
                anchors.verticalCenter: parent.verticalCenter
                room: column.width - Zoom.px(parent, Style.space(260))
                text: root.messageRow === -1 ? root.message : ""
                good: false
                host: root.host
            }
        }

        Row {
            objectName: "discard-ask"
            visible: root.review !== null && !root.review.empty && root.askingDiscard
            spacing: Zoom.px(parent, Style.spacing.lg)
            VText {
                anchors.verticalCenter: parent.verticalCenter
                text: root.review ? root.review.discard_ask : ""
            }
            VButton {
                objectName: "discard-yes"
                text: "Yes"
                urgent: true
                onClicked: root.discard()
            }
            VButton {
                objectName: "discard-no"
                text: "No"
                onClicked: root.askingDiscard = false
            }
        }
    }
}
