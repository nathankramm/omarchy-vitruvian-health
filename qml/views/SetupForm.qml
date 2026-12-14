pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons
import ".."
import "../zoom.js" as Zoom

// Your setup (D124), in place on the Plan tab: where you train, equipment chips, days, minutes,
// limits and experience. Every label and choice is the engine's (card.plan.setup); the engine
// checks and saves it (profile-save) and drops any address. Gym uses the standard list with no
// grid until "Edit equipment ›"; Home shows the grid, empty (bodyweight only) (D158, D159).
Column {
    id: root

    property var host: null
    property var setup: null
    property string kind: ""
    // chosen equipment id → its weights box, or "other"'s line ("" when none or not typed yet)
    property var ticked: ({})
    property int days: 0
    // which days, by the engine's ids: never asked for, shown once set or opened (round 70)
    property var weekdays: []
    property bool weekdaysOpen: false
    property int minutes: 0
    property string level: ""
    // a gym's grid shows only after "Edit equipment ›" or when its saved list differs (D159)
    property bool equipmentOpen: false
    property var reasons: []
    readonly property var labels: root.setup ? root.setup.labels : ({})
    // every text box stops at the engine's length (U3)
    readonly property int textLimit: root.setup ? root.setup.max_text : 32767
    readonly property bool complete: root.kind !== "" && root.days > 0 && root.minutes > 0 && root.level !== ""
    // the headings of the picks Save still waits for (D187)
    readonly property var missing: [[root.kind === "", root.labels.where], [root.days <= 0, root.labels.days], [root.minutes <= 0, root.labels.minutes], [root.level === "", root.labels.experience]].filter(pick => pick[0]).map(pick => pick[1])

    spacing: Zoom.px(parent, Style.spacing.xl)

    // a section under the page's title: its heading one step smaller, as Definitions' groups (round 18)
    component Section: Column {
        property alias title: heading.text
        width: root.width
        spacing: Zoom.px(parent, Style.spacing.sm)
        VText {
            id: heading
            font.pixelSize: Zoom.px(parent, Style.font.title)
            font.bold: true
        }
    }

    // one button for each option, wrapping as the window allows; `isOn` says which are chosen
    component Chips: Flow {
        id: chips
        property var options: []
        property var isOn: option => false
        signal chose(var option)
        width: root.width
        spacing: Zoom.px(parent, Style.spacing.md)
        Repeater {
            model: chips.options
            delegate: VButton {
                required property var modelData
                text: modelData.label
                selected: chips.isOn(modelData)
                onClicked: chips.chose(modelData)
            }
        }
    }

    Component.onCompleted: root.load()

    function load() {
        const v = root.setup.values;
        root.kind = v.kind;
        root.ticked = Object.assign({}, v.equipment);
        root.days = v.days_per_week;
        root.weekdays = v.weekdays.slice();
        root.weekdaysOpen = v.weekdays.length > 0;
        root.minutes = v.minutes_per_session;
        root.level = v.level;
        root.equipmentOpen = v.equipment_open;
        placeField.text = v.place;
        limitsField.text = v.limits;
        noteField.text = v.note;
    }

    function pickKind(id) {
        if (id === root.kind)
            return;
        root.kind = id;
        // a switch starts the box over: a town is not a gym's name (D159)
        placeField.text = "";
        root.equipmentOpen = false;
        const t = {};
        root.setup.presets[id].forEach(key => t[key] = "");
        root.ticked = t;
    }

    function toggle(id) {
        const t = Object.assign({}, root.ticked);
        if (id in t)
            delete t[id];
        else
            t[id] = "";
        root.ticked = t;
    }

    function toggleDay(id) {
        const i = root.weekdays.indexOf(id);
        root.weekdays = i >= 0 ? root.weekdays.filter(d => d !== id) : root.weekdays.concat([id]);
    }

    function payload() {
        const equipment = {};
        root.setup.equipment.forEach(e => {
            if (e.id in root.ticked)
                equipment[e.id] = e.weights ? {
                    "weights": root.ticked[e.id]
                } : e.text ? {
                    "text": root.ticked[e.id]
                } : true;
        });
        return {
            "where": {
                "kind": root.kind,
                "place": placeField.text.trim()
            },
            "equipment": equipment,
            "days_per_week": root.days,
            "weekdays": root.weekdays,
            "minutes_per_session": root.minutes,
            "limits": limitsField.text.trim(),
            "experience": {
                "level": root.level,
                "note": noteField.text.trim()
            }
        };
    }

    function save() {
        root.host.saveSetup(root.payload(), function (reasons) {
            root.reasons = reasons;
        });
    }

    // the page title at the size of every page title, never under its sections (D187)
    VHeading {
        text: root.labels.title || ""
    }

    Section {
        title: root.labels.where || ""
        Chips {
            options: root.setup ? root.setup.kinds : []
            isOn: option => root.kind === option.id
            onChose: option => root.pickKind(option.id)
        }
        // the box's own label, then the field (D158)
        VText {
            visible: root.kind !== ""
            topPadding: Zoom.px(parent, Style.spacing.sm)
            text: root.kind !== "" && root.setup ? root.setup.place_label[root.kind] : ""
            dim: true
        }
        VField {
            id: placeField
            visible: root.kind !== ""
            width: Math.min(root.width, Zoom.px(parent, Style.space(480)))
            maxLength: root.textLimit
            placeholder: root.kind !== "" && root.setup ? root.setup.place_hint[root.kind] : ""
        }
        VLink {
            objectName: "edit-equipment"
            visible: root.kind === "gym" && !root.equipmentOpen
            text: root.labels.edit_equipment || ""
            onClicked: root.equipmentOpen = true
        }
    }

    Section {
        visible: root.kind === "home" || (root.kind === "gym" && root.equipmentOpen)
        title: root.labels.equipment || ""
        Chips {
            options: root.setup ? root.setup.equipment : []
            isOn: option => option.id in root.ticked
            onChose: option => root.toggle(option.id)
        }
        // "other" once chosen: one line naming it ("GHD, landmine"), for the plan (D159)
        Repeater {
            model: root.setup ? root.setup.equipment.filter(e => e.text && e.id in root.ticked) : []
            // wraps and grows, so the whole line reads (round 18)
            delegate: VTextBox {
                id: otherField
                required property var modelData
                width: Math.min(root.width, Zoom.px(parent, Style.space(480)))
                maxLength: root.textLimit
                placeholder: otherField.modelData.text_hint
                text: root.ticked[otherField.modelData.id] || ""
                // kept without a reassignment, so the box keeps its focus while typing
                onTextChanged: root.ticked[otherField.modelData.id] = text
            }
        }
        // "Weights you have" once chosen: a list means exactly those, a range an adjustable item (D181)
        Repeater {
            model: root.setup ? root.setup.equipment.filter(e => e.weights && e.id in root.ticked) : []
            delegate: Column {
                id: weightsBox
                required property var modelData
                width: root.width
                spacing: Zoom.px(parent, Style.spacing.xs)
                VText {
                    topPadding: Zoom.px(parent, Style.spacing.sm)
                    text: weightsBox.modelData.weights_label
                    dim: true
                }
                VField {
                    width: Math.min(root.width, Zoom.px(parent, Style.space(480)))
                    maxLength: root.textLimit
                    unit: root.labels.weights_unit || ""
                    label: weightsBox.modelData.weights_label
                    placeholder: root.labels.weights_hint || ""
                    text: root.ticked[weightsBox.modelData.id] || ""
                    // kept without a reassignment, so the box keeps its focus while typing
                    onTextChanged: root.ticked[weightsBox.modelData.id] = text
                }
            }
        }
    }

    Section {
        title: root.labels.days || ""
        Chips {
            options: root.setup ? root.setup.days : []
            isOn: option => root.days === option.value
            onChose: option => root.days = option.value
        }
        // which days: a quiet link until opened or set, then a chip a day and Clear (round 70)
        VLink {
            objectName: "weekdays-open"
            visible: !root.weekdaysOpen
            text: root.labels.weekdays_open || ""
            dim: true
            onClicked: root.weekdaysOpen = true
        }
        VText {
            visible: root.weekdaysOpen
            topPadding: Zoom.px(parent, Style.spacing.sm)
            text: root.labels.weekdays || ""
            dim: true
        }
        Chips {
            objectName: "weekdays"
            visible: root.weekdaysOpen
            options: root.setup ? root.setup.weekdays : []
            isOn: option => root.weekdays.indexOf(option.id) >= 0
            onChose: option => root.toggleDay(option.id)
        }
        VLink {
            objectName: "weekdays-clear"
            visible: root.weekdaysOpen && root.weekdays.length > 0
            text: root.labels.weekdays_clear || ""
            dim: true
            onClicked: root.weekdays = []
        }
    }

    Section {
        title: root.labels.minutes || ""
        Chips {
            options: root.setup ? root.setup.minutes : []
            isOn: option => root.minutes === option.value
            onChose: option => root.minutes = option.value
        }
    }

    Section {
        title: root.labels.limits || ""
        VTextBox {
            id: limitsField
            width: Math.min(root.width, Zoom.px(parent, Style.space(640)))
            maxLength: root.textLimit
            placeholder: root.labels.limits_hint || ""
        }
        // what the saved line holds a plan to, in the engine's words (U3)
        VText {
            visible: root.setup !== null && root.setup.limits_read !== ""
            width: Math.min(root.width, Zoom.px(parent, Style.space(640)))
            text: root.setup ? root.setup.limits_read : ""
            dim: true
        }
        // and what it doesn't check, in the attention color, never dimmed (round 28, review #5)
        VText {
            objectName: "limits-unread"
            visible: root.setup !== null && root.setup.limits_unread !== ""
            width: Math.min(root.width, Zoom.px(parent, Style.space(640)))
            text: root.setup ? root.setup.limits_unread : ""
            color: root.host ? root.host.attention : Commons.Color.urgent
        }
    }

    Section {
        title: root.labels.experience || ""
        Chips {
            options: root.setup ? root.setup.levels : []
            isOn: option => root.level === option.id
            onChose: option => root.level = option.id
        }
        VTextBox {
            id: noteField
            width: Math.min(root.width, Zoom.px(parent, Style.space(640)))
            maxLength: root.textLimit
            placeholder: root.labels.note_hint || ""
        }
    }

    Column {
        visible: root.reasons.length > 0
        width: root.width
        spacing: Zoom.px(parent, Style.spacing.xs)
        Repeater {
            model: root.reasons
            delegate: VText {
                required property string modelData
                width: Math.min(root.width, Zoom.px(parent, Style.space(640)))
                text: "• " + modelData
                color: root.host ? root.host.attention : Commons.Color.urgent
            }
        }
    }

    Row {
        spacing: Zoom.px(parent, Style.spacing.lg)
        VButton {
            text: root.labels.save || ""
            primary: true
            enabled: root.complete
            onClicked: root.save()
        }
        VButton {
            text: root.labels.cancel || ""
            onClicked: root.host.cancelSetup()
        }
    }
    // a dim Save says what it waits for, by the headings above (D187)
    VText {
        objectName: "setup-waits"
        visible: !root.complete
        width: Math.min(root.width, Zoom.px(parent, Style.space(640)))
        text: (root.labels.save_waits || "") + " " + root.missing.join(" \u00b7 ")
        dim: true
    }
}
