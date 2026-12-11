pragma ComponentBehavior: Bound
import QtQuick
import qs.Ui
import qs.Commons
import qs.Commons as Commons

// The left-click dropdown (D63, D119): the index only — the waist line, today's
// weight, a due check-in, a value to check, Add a document, and the way into the window.
// Every string is the card's `dropdown` section; Esc closes it.
PanelKeyCatcher {
    id: root

    property var engine: null
    property var dropdown: null
    // why there is no card ("" when there is one)
    property string failure: ""
    property color attentionColor: Commons.Color.urgent
    property string weightMessage: ""
    property bool confirming: false
    // the number "Press Enter again to save" was about: another number typed is checked again (round 30, M19)
    property string confirmingText: ""
    // a first weight in an unlikely unit: "Is that 82 lb or 82 kg?", one button per unit (round 29)
    property var weightChoices: []
    // the engine's colors for the dropdown's boxes, buttons and links (D204)
    property var vitruvianTheme: null

    signal openWindow(string view)
    signal closeMe

    readonly property bool setup: root.dropdown !== null && root.dropdown.setup === true
    // read from the dropdown itself, never via `setup`, so no binding sees a stale pair
    readonly property bool full: root.dropdown !== null && root.failure === "" && root.dropdown.setup !== true

    function focusWeight() {
        if (root.full)
            weightBox.take();
    }

    function saveWeight() {
        root.saveWeightIn(root.dropdown.weight.unit, root.confirming && weightBox.text.trim() === root.confirmingText);
    }

    function saveWeightIn(unit, confirmed, typed) {
        // a unit button sends the number it shows, never what the box holds since (round 42, B1)
        const value = typed !== undefined ? typed : weightBox.text.trim();
        if (value === "")
            return;
        const args = ["log-weight", value, unit];
        if (confirmed)
            args.push("--confirm");
        root.weightChoices = [];
        root.engine.run(args, function (result, code) {
            if (!result) {
                root.weightMessage = "Vitruvian could not save that.";
            } else if (result.status === "ask") {
                root.weightMessage = result.reason;
                root.weightChoices = result.choices || [];
            } else if (result.status === "confirm") {
                root.confirming = true;
                root.confirmingText = value;
                root.weightMessage = result.reason + " Press Enter again to save.";
            } else {
                root.confirming = false;
                root.weightMessage = result.ok ? result.saved : (result.reason || result.error || "");
                if (result.ok)
                    weightBox.clear();
            }
        });
    }

    width: Style.space(360)
    implicitHeight: column.implicitHeight
    blocked: weightBox.typing
    onCloseRequested: root.closeMe()

    component Link: VLink {
        id: link
        property bool loud: false
        restColor: link.loud ? root.attentionColor : Commons.Color.foreground
        font.bold: link.loud
    }

    component Rule: Rectangle {
        width: column.width
        height: 1
        color: Commons.Color.foreground
        opacity: 0.15
    }

    Column {
        id: column
        width: root.width
        spacing: Style.spacing.lg

        // ---- no card, or no height yet --------------------------------------
        VText {
            width: column.width
            visible: root.failure !== ""
            text: root.failure
            color: root.attentionColor
            font.bold: true
        }

        Link {
            visible: root.setup && root.failure === ""
            text: root.setup ? root.dropdown.setup_label : ""
            loud: true
            onClicked: root.openWindow("onboarding")
        }

        // ---- the full dropdown ---------------------------------------------
        // the index only (D119): the waist line leads; the check-in and the values to check are links below
        VHeading {
            width: column.width
            visible: root.full && root.dropdown.status !== ""
            text: root.full ? root.dropdown.status : ""
        }

        Column {
            visible: root.full
            width: column.width
            spacing: Style.spacing.sm
            VText {
                text: root.full ? root.dropdown.weight.label : ""
                dim: true
            }
            // its own Save beside the box; Enter still saves (D130)
            Row {
                width: column.width
                spacing: Style.spacing.md
                VField {
                    id: weightBox
                    width: column.width - saveWeightButton.width - Style.spacing.md
                    unit: root.full ? root.dropdown.weight.unit : ""
                    placeholder: root.full ? root.dropdown.weight.placeholder : ""
                    onAccepted: root.saveWeight()
                    onEscaped: root.closeMe()
                    // "Is that 82 lb or 82 kg?" is about the number asked: another typed takes its buttons away
                    onTextChanged: {
                        if (root.weightChoices.length > 0 && root.weightChoices[0].readings !== undefined && JSON.stringify(root.weightChoices[0].readings) !== JSON.stringify([weightBox.text.trim()])) {
                            root.weightChoices = [];
                            root.weightMessage = "";
                        }
                    }
                }
                VButton {
                    id: saveWeightButton
                    anchors.verticalCenter: weightBox.verticalCenter
                    text: root.full ? root.dropdown.weight.save : ""
                    primary: weightBox.text.trim() !== ""
                    onClicked: root.saveWeight()
                }
            }
            VText {
                width: column.width
                visible: root.weightMessage !== ""
                text: root.weightMessage
            }
            Row {
                visible: root.weightChoices.length > 0
                spacing: Style.spacing.md
                Repeater {
                    model: root.weightChoices
                    delegate: VButton {
                        required property var modelData
                        text: modelData.label
                        onClicked: root.saveWeightIn(modelData.unit, true, modelData.readings[0])
                    }
                }
            }
        }

        Rule {
            visible: root.full && (root.dropdown.checkin !== null || root.dropdown.held !== null)
        }

        Link {
            visible: root.full && root.dropdown.checkin !== null
            text: root.full && root.dropdown.checkin ? root.dropdown.checkin.text : ""
            loud: true
            onClicked: root.openWindow("checkin")
        }

        Link {
            visible: root.full && root.dropdown.held !== null
            text: root.full && root.dropdown.held ? root.dropdown.held.text : ""
            loud: true
            // the values wait on their document's line (round 64)
            onClicked: root.openWindow("records")
        }

        Rule {
            visible: root.full
        }

        VButton {
            visible: root.full
            text: root.full ? root.dropdown.add.label : ""
            onClicked: root.openWindow("add")
        }

        Rule {
            visible: root.full || root.failure !== ""
        }

        Link {
            visible: root.full || root.failure !== ""
            text: root.full ? root.dropdown.open.label : "Open Vitruvian ›"
            onClicked: root.openWindow("")
        }
    }
}
