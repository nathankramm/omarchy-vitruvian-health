pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons
import ".."
import "../zoom.js" as Zoom

// Your details (D163): height (feet and inches, or cm, as onboarding) and birth year, each
// editable, Save and Cancel. Every label and bound is the engine's (card.details); the engine
// checks and saves (details-save): a changed height is a new entry, never an overwrite.
VScroll {
    id: root

    property var host: null
    readonly property var card: root.host ? root.host.card : null
    readonly property var details: root.card ? root.card.details : null
    readonly property bool us: root.card !== null && root.card.units === "us"
    // the height boxes were edited: the view says every ideal follows the new height
    property bool heightEdited: false
    property var reasons: []
    property var choices: []

    contentHeight: column.implicitHeight

    // a section under the page's title, one step smaller, as Definitions' groups (round 18)
    component Heading: VText {
        font.pixelSize: Zoom.px(parent, Style.font.title)
        font.bold: true
    }

    Component.onCompleted: {
        const v = root.details.values;
        feetBox.text = root.us ? v.feet : v.cm;
        inchesBox.text = v.inches;
        yearBox.text = v.birth_year;
        root.heightEdited = false;
        // Make a plan without a birth year opens here, the year box ready to type
        if (root.details.focus === "birth_year")
            Qt.callLater(() => yearBox.take(false));
    }

    function heightSpec() {
        if (!root.heightEdited)
            return null;
        if (root.us)
            return {
                "feet": feetBox.text,
                "inches": inchesBox.text
            };
        return {
            "text": feetBox.text
        };
    }

    function save() {
        root.reasons = [];
        root.choices = [];
        root.host.saveDetails({
            "birth_year": yearBox.text.trim(),
            "height": root.heightSpec()
        }, function (reasons, height) {
            root.reasons = reasons;
            root.choices = height && height.choices ? height.choices : [];
        });
    }

    function choose(choice) {
        feetBox.text = choice.feet;
        inchesBox.text = choice.inches;
        root.save();
    }

    Column {
        id: column
        width: Math.min(root.width, Zoom.px(parent, Style.space(640)))
        spacing: Zoom.px(parent, Style.spacing.xl)

        // the page title at the size of every page title, never under its sections (D187)
        VHeading {
            text: root.details ? root.details.title : ""
        }

        Column {
            width: column.width
            spacing: Zoom.px(parent, Style.spacing.sm)
            Heading {
                text: root.details ? root.details.labels.height : ""
            }
            Row {
                spacing: Zoom.px(parent, Style.spacing.lg)
                VField {
                    id: feetBox
                    width: Zoom.px(parent, Style.space(root.us ? 110 : 160))
                    unit: root.us ? "ft" : "cm"
                    label: root.us ? "Height, feet" : "Height, centimeters"
                    onTextChanged: root.heightEdited = true
                    onAccepted: root.save()
                    onSkipped: root.us ? inchesBox.take() : yearBox.take()
                }
                VField {
                    id: inchesBox
                    visible: root.us
                    width: Zoom.px(parent, Style.space(110))
                    unit: "in"
                    label: "Height, inches"
                    onTextChanged: root.heightEdited = true
                    onAccepted: root.save()
                    onSkipped: yearBox.take()
                }
            }
            // said before Save whenever the height was edited
            VText {
                objectName: "details-recalc"
                visible: root.heightEdited
                width: column.width
                text: root.details ? root.details.recalc : ""
                color: root.card ? root.card.theme.attention : Commons.Color.accent
            }
            Row {
                visible: root.choices.length > 0
                spacing: Zoom.px(parent, Style.spacing.lg)
                Repeater {
                    model: root.choices
                    delegate: VButton {
                        required property var modelData
                        text: modelData.label
                        onClicked: root.choose(modelData)
                    }
                }
            }
        }

        Column {
            width: column.width
            spacing: Zoom.px(parent, Style.spacing.sm)
            Heading {
                text: root.details ? root.details.labels.birth_year : ""
            }
            VField {
                id: yearBox
                objectName: "details-year"
                width: Zoom.px(parent, Style.space(140))
                placeholder: root.details ? root.details.labels.birth_year_hint : ""
                // the engine's bounds; Save waits for a year inside them
                validator: IntValidator {
                    bottom: root.details ? root.details.year_min : 0
                    top: root.details ? root.details.year_max : 0
                }
                onAccepted: {
                    if (yearBox.acceptable)
                        root.save();
                }
                onSkipped: feetBox.take()
            }
            VText {
                width: column.width
                text: root.details ? root.details.labels.birth_year_why : ""
                dim: true
            }
        }

        Column {
            visible: root.reasons.length > 0
            width: column.width
            spacing: Zoom.px(parent, Style.spacing.xs)
            Repeater {
                model: root.reasons
                delegate: VText {
                    required property string modelData
                    width: column.width
                    text: "• " + modelData
                    color: root.host ? root.host.attention : Commons.Color.urgent
                }
            }
        }

        Row {
            spacing: Zoom.px(parent, Style.spacing.lg)
            VButton {
                text: root.details ? root.details.labels.save : ""
                primary: true
                enabled: yearBox.acceptable
                onClicked: root.save()
            }
            VButton {
                text: root.details ? root.details.labels.cancel : ""
                onClicked: root.host.go("body")
            }
        }
        // a dim Save says what it waits for (D187)
        VText {
            objectName: "year-waits"
            visible: !yearBox.acceptable
            width: column.width
            text: root.details ? root.details.labels.year_waits : ""
            dim: true
        }
    }
}
