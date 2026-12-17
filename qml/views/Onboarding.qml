pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Effects
import Quickshell.Io
import qs.Commons
import qs.Commons as Commons
import ".."
import "../zoom.js" as Zoom

// Onboarding (§9.4): one card per step — height (required) → birth year (required, D163) → first check-in
// (skippable) → the agent (Test it / Choose an agent) → Health data (optional): each export on
// offer, with its own steps (D146, D180).
VScroll {
    id: root

    property var host: null
    readonly property var card: root.host ? root.host.card : null
    readonly property var facts: root.card ? root.card.onboarding : null
    // height → birth year → first check-in → agent → health data; payload "onboarding" after a
    // height lands on the first step not done, and the first check-in on the step after it (D187)
    property string step: root.host && root.host.onboardingStep !== "" ? root.host.onboardingStep : !root.facts || !root.facts.has_height ? "height" : (!root.facts.has_birth_year ? "birth_year" : (root.facts.has_checkin ? "agent" : "checkin"))
    property string message: ""

    contentHeight: Math.max(column.implicitHeight, welcomeFigure.visible ? welcomeFigure.height : 0)

    // US: feet and inches boxes; metric: one cm box. The engine parses whatever is
    // typed (5'11", 5 11, 71 in, 180 cm), shows it back, and asks when it is unsure (D69).
    readonly property bool us: root.card !== null && root.card.units === "us"
    property string shownBack: ""
    property var choices: []

    function heightSpec() {
        if (root.us)
            return {
                "feet": feetBox.text,
                "inches": inchesBox.text
            };
        return {
            "text": feetBox.text
        };
    }

    function heightEdited() {
        root.shownBack = "";
        root.choices = [];
        root.message = "";
    }

    // Enter once: the engine reads it back ("5′11″"); Enter again: it is saved
    function enterHeight() {
        const save = root.shownBack !== "";
        const payload = {
            "source": "onboarding",
            "dry_run": !save,
            "values": {
                "height": root.heightSpec()
            }
        };
        root.host.run(["checkin-save", JSON.stringify(payload)], function (result, code) {
            const r = result && result.results ? result.results.height : null;
            if (!r) {
                root.message = result && result.error ? result.error : "Vitruvian could not read that.";
            } else if (r.status === "ok" && save) {
                root.heightEdited();
                root.step = "birth_year";
            } else if (r.status === "ok") {
                root.shownBack = r.text;
            } else if (r.status === "ask") {
                root.message = r.reason;
                root.choices = r.choices;
            } else {
                root.message = r.reason || "";
            }
        });
    }

    function choose(choice) {
        feetBox.text = choice.feet;
        inchesBox.text = choice.inches;
        root.heightEdited();
        root.enterHeight();
    }

    // the birth year (D163): saved in Your details by the engine, then the first check-in
    function enterYear() {
        if (!yearBox.acceptable)
            return;
        root.host.run(["details-save", JSON.stringify({
                "birth_year": yearBox.text.trim()
            })], function (result, code) {
            if (result && result.ok) {
                root.message = "";
                root.step = "checkin";
            } else {
                root.message = result && result.reasons ? result.reasons.join(" ") : "Vitruvian could not save that.";
            }
        });
    }

    // the last step reached: Body stops offering to finish setup (round 35, G-4)
    function finish(next) {
        root.host.run(["setup-finished"], function () {});
        root.host.go(next);
    }

    // the agent step's one go-ahead (round 72): Test it until the agent passed, then Next; Choose an agent while none
    // is set. The other buttons are plain
    readonly property bool agentSet: root.facts !== null && root.facts.agent_set === true
    readonly property bool agentPassed: root.facts !== null && root.facts.agent_test === "passed"
    // the local model's line and Test it's flags for it (round 75): which model and which computer is a process to ask,
    // so the card says no flags and this step asks: as it opens, when Omarchy pins another, and after a Test it
    // refused. Never with each card, which every verb reads again
    property var localStep: null
    readonly property bool asksStep: root.step === "agent" && root.agentSet && root.facts.agent_how.length === 0
    readonly property var agentHow: root.asksStep ? (root.localStep !== null ? root.localStep.how : []) : (root.facts ? root.facts.agent_how : [])
    function readStep() {
        if (!root.asksStep)
            return;
        root.host.run(["agent-step"], function (result, code) {
            if (result && result.ok)
                root.localStep = result;
        });
    }
    onAsksStepChanged: root.readStep()
    FileView {
        path: root.asksStep && root.localStep !== null ? root.localStep.watch : ""
        watchChanges: true
        printErrors: false
        onFileChanged: root.readStep()
    }
    function testAgent() {
        if (root.agentHow.length > 0)
            root.host.testAgent(root.agentHow, root.readStep);
    }

    onAgentPassedChanged: {
        if (root.step === "agent")
            Qt.callLater(root.takeKeys);
    }

    // the keyboard goes with the step: the year box, hidden, kept it at the first check-in, so Enter saved the year
    // again and typing edited a box nobody saw (round 35, G-7). Never the agent's Test it: Enter there must not
    // start an agent, so until the agent passed the keys wait where nothing is ringed (round 72)
    function takeKeys() {
        if (root.step === "height")
            feetBox.take();
        else if (root.step === "birth_year")
            yearBox.take(false);
        else if (root.step === "checkin")
            startCheckin.forceActiveFocus();
        else if (root.step === "agent" && root.agentPassed)
            agentNext.forceActiveFocus();
        else if (root.step === "agent")
            agentKeys.forceActiveFocus();
        else if (root.step === "exports")
            pickExport.forceActiveFocus();
    }

    // once the step's own controls are shown: a hidden item takes no focus
    onStepChanged: Qt.callLater(root.takeKeys)
    Component.onCompleted: root.takeKeys()

    // where the agent step's keys wait before the test passed: no button, so none is ringed (round 72)
    Item {
        id: agentKeys
        Accessible.ignored: true
    }

    Column {
        id: column
        width: Math.min(root.width, Zoom.px(parent, Style.space(640)))
        spacing: Zoom.px(parent, Style.spacing.huge)

        VText {
            text: "Welcome to Vitruvian"
            font.pixelSize: Zoom.px(parent, Style.font.display)
            font.bold: true
        }
        // after Delete everything: what was deleted and what stays (round 25)
        VResult {
            room: column.width
            host: root.host
            view: "onboarding"
            slot: "deleted"
        }

        Column {
            visible: root.step === "height"
            width: column.width
            spacing: Zoom.px(parent, Style.spacing.lg)

            // every step has its heading, the first too (round 18)
            VHeading {
                text: "Your height"
            }
            VText {
                width: column.width
                text: root.facts ? root.facts.height_intro : ""
            }
            // which units, and where to change them, before any number is typed (round 28, review #27)
            VText {
                width: column.width
                dim: true
                text: root.facts && root.facts.units_line ? root.facts.units_line : ""
            }
            VText {
                width: column.width
                dim: true
                text: root.card ? root.card.checkin.height.instruction : ""
            }
            Row {
                spacing: Zoom.px(parent, Style.spacing.lg)
                VField {
                    id: feetBox
                    width: Zoom.px(parent, Style.space(root.us ? 110 : 160))
                    unit: root.us ? "ft" : "cm"
                    label: root.us ? "Height, feet" : "Height, centimeters"
                    onTextChanged: root.heightEdited()
                    onAccepted: root.enterHeight()
                    onSkipped: {
                        if (root.us)
                            inchesBox.take();
                    }
                }
                VField {
                    id: inchesBox
                    visible: root.us
                    width: Zoom.px(parent, Style.space(110))
                    unit: "in"
                    label: "Height, inches"
                    onTextChanged: root.heightEdited()
                    onAccepted: root.enterHeight()
                    onSkipped: feetBox.take()
                }
            }
            VText {
                visible: root.shownBack !== ""
                text: root.shownBack + " \u00b7 Press Enter again to save"
                font.pixelSize: Zoom.px(parent, Style.font.title)
                font.bold: true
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
            VButton {
                text: root.shownBack !== "" ? "Save " + root.shownBack : (root.facts ? root.facts.height_button : "")
                primary: true
                onClicked: root.enterHeight()
            }
        }

        Column {
            visible: root.step === "birth_year"
            width: column.width
            spacing: Zoom.px(parent, Style.spacing.lg)

            VHeading {
                text: root.facts ? root.facts.birth_year_title : ""
            }
            VText {
                width: column.width
                text: root.facts ? root.facts.birth_year_intro : ""
            }
            VField {
                id: yearBox
                width: Zoom.px(parent, Style.space(140))
                placeholder: root.card ? root.card.details.labels.birth_year_hint : ""
                // the engine's bounds (1900 to this year); Next waits for a year inside them
                validator: IntValidator {
                    bottom: root.card ? root.card.details.year_min : 0
                    top: root.card ? root.card.details.year_max : 0
                }
                onAccepted: root.enterYear()
            }
            VButton {
                text: root.facts ? root.facts.birth_year_button : ""
                primary: true
                enabled: yearBox.acceptable
                onClicked: root.enterYear()
            }
            // a dim Next says what it waits for (D187)
            VText {
                objectName: "year-waits"
                visible: !yearBox.acceptable
                width: column.width
                text: root.facts ? root.facts.birth_year_waits : ""
                dim: true
            }
        }

        Column {
            visible: root.step === "checkin"
            width: column.width
            spacing: Zoom.px(parent, Style.spacing.lg)

            VHeading {
                text: "Your first check-in"
            }
            // at 16 and 17, said right after the year: the ideal is a grown man's (round 25)
            VText {
                width: column.width
                visible: root.facts !== null && root.facts.age_line !== ""
                text: root.facts ? root.facts.age_line : ""
            }
            VText {
                width: column.width
                text: "Weigh in, then measure each site with a tape, the way the ideal was measured (ANSUR II). It takes about ten minutes; a helper makes shoulders, chest and arm span easier."
            }
            Row {
                spacing: Zoom.px(parent, Style.spacing.lg)
                VButton {
                    id: startCheckin
                    objectName: "onboarding-start-checkin"
                    text: "Start check-in"
                    primary: true
                    onClicked: root.host.goAfterClick("checkin")
                }
                VButton {
                    text: "Skip for now"
                    onClicked: root.step = "agent"
                }
            }
        }

        Column {
            visible: root.step === "agent"
            width: column.width
            spacing: Zoom.px(parent, Style.spacing.lg)

            VHeading {
                text: "Your agent"
            }
            // the first check-in, just saved, says so where onboarding goes on (round 18)
            VResult {
                room: column.width
                host: root.host
                view: "onboarding"
                slot: "checkin"
            }
            // what an agent is, said once, where the word first appears (D187)
            VText {
                width: column.width
                text: "Your agent is an AI assistant, such as Claude or Codex, that Vitruvian opens in a terminal window to read your documents and write your plans."
            }
            VText {
                width: column.width
                objectName: "onboarding-agent-line"
                text: !root.agentSet ? "No default agent is set yet. Choose an agent opens Omarchy's list to pick one." : (root.asksStep && root.localStep !== null ? root.localStep.line : root.facts.agent_line)
            }
            Row {
                spacing: Zoom.px(parent, Style.spacing.lg)
                VButton {
                    objectName: "onboarding-test-agent"
                    visible: root.agentSet
                    text: root.agentPassed ? "Tested \u2713" : (root.facts && root.facts.agent_test === "waiting" ? root.facts.agent_testing : "Test it")
                    primary: root.agentSet && !root.agentPassed
                    onClicked: root.testAgent()
                }
                VButton {
                    objectName: "onboarding-choose-agent"
                    text: "Choose an agent"
                    primary: !root.agentSet
                    onClicked: root.host.pickAgent()
                }
                VButton {
                    id: agentNext
                    objectName: "onboarding-agent-next"
                    text: "Next"
                    primary: root.agentPassed
                    onClicked: root.step = "exports"
                }
            }
            // why Test it didn't run, under its line, with the way on when no agent is set (round 18)
            VResult {
                room: column.width
                host: root.host
                view: "onboarding"
                slot: "agent"
            }
            VText {
                visible: root.facts !== null && root.facts.agent_test === "failed"
                text: "No answer from your agent yet. Check its terminal, then test again."
                dim: true
            }
        }

        Column {
            visible: root.step === "exports"
            width: column.width
            spacing: Zoom.px(parent, Style.spacing.lg)

            VHeading {
                text: "Health data (optional)"
            }
            VText {
                width: column.width
                text: "Bring in your weight, resting heart rate, HRV, sleep, steps and blood pressure from your phone, and your waist from an iPhone."
            }
            ExportSteps {
                width: column.width
                exports: root.facts ? root.facts.exports : []
            }
            Row {
                spacing: Zoom.px(parent, Style.spacing.lg)
                VButton {
                    id: pickExport
                    text: "Pick the file from Downloads"
                    primary: true
                    onClicked: root.finish("add")
                }
                VButton {
                    text: "Skip for now"
                    onClicked: root.finish("body")
                }
            }
        }

        VText {
            width: column.width
            visible: root.message !== ""
            text: root.message
            color: root.host ? root.host.attention : "orange"
        }
    }

    // Large option 6 on the welcome step only, beside the text when the window has room
    // for it, in the theme's foreground: colorization scales the ink's brightness, so the
    // PNG's ink is white and the shape is its alpha channel (D79)
    Item {
        id: welcomeFigure

        readonly property real room: Math.min(root.width - column.width - Zoom.px(parent, Style.spacing.huge), Zoom.px(parent, Style.space(360)))

        x: column.width + Zoom.px(parent, Style.spacing.huge)
        width: room
        height: room
        visible: root.step === "height" && room >= Zoom.px(parent, Style.space(200))

        Image {
            id: figureInk
            anchors.fill: parent
            source: Qt.resolvedUrl("../../assets/vitruvian-large.png")
            fillMode: Image.PreserveAspectFit
            sourceSize.width: Math.round(width * Screen.devicePixelRatio)
            sourceSize.height: Math.round(height * Screen.devicePixelRatio)
            smooth: true
            mipmap: true
            visible: false
            layer.enabled: true
        }

        MultiEffect {
            anchors.fill: figureInk
            source: figureInk
            colorization: 1.0
            colorizationColor: Commons.Color.foreground
        }
    }
}
