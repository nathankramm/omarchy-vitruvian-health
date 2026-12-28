pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons
import ".."
import "../zoom.js" as Zoom

// Plan (§9.4, D122, D124): the plan's three actions on one line (Make a plan first), what each did beside them, Your
// setup's lines under them with the plan's focus, a faint rule, then the accepted plan as the agent wrote it: its days
// in the first column, Progression, Habits, Food and Summary in a reading column beside them, held in view
// while the days scroll (D352), all under "Written by your agent"; Vitruvian's own lines sit above the rule (round 40). Edit setup (or Make a plan with no setup) swaps this tab's content for Your setup.
// Every paragraph stops at the view's measure (round 18).
VScroll {
    id: root

    // this view wraps down to 420 px at 100%: a narrow window keeps the zoom saved here up to 150% (round 35, M16)
    readonly property real fitWidth: 420
    property var host: null
    readonly property var card: root.host ? root.host.card : null
    readonly property var plan: root.card ? root.card.plan : null
    readonly property bool editing: root.host !== null && root.host.setupEditing
    readonly property bool active: !root.editing && root.plan !== null && root.plan.summary !== undefined
    // the plan's own words, as the tab lays them out: taken again only when they change. The card is read anew every
    // 2 s while a job runs, a new object each time, and a new plan remakes every row (round 34b)
    property var content: null
    property string contentText: ""
    // Export to workout app (round 80): "" closed, "chooser", "liftosaur" or "heavyset"; the chooser's words
    // (plan-apps), and each app's panel's answer for the plan shown while it is open (Copy for Liftosaur, round 76)
    property string exporting: ""
    property var apps: null
    property var liftosaur: null
    property var heavyset: null

    contentHeight: column.implicitHeight

    onPlanChanged: root.takeContent()
    Component.onCompleted: root.takeContent()

    function takeContent() {
        const p = root.plan;
        const next = p !== null && p.summary !== undefined ? {
            "sessions": p.sessions,
            "focus": p.focus,
            "days_line": p.days_line,
            "progression_rows": p.progression_rows,
            "habits": p.habits,
            "food": p.food,
            "food_lines": p.food_lines,
            "protein_note": p.protein_note,
            "stop": p.stop,
            "summary": p.summary,
            "suggestion": p.suggestion,
            "checked": p.checked,
            "not_checked": p.not_checked,
            "read_yourself": p.read_yourself
        } : null;
        const text = next !== null ? JSON.stringify(next) : "";
        if (text === root.contentText)
            return;
        root.contentText = text;
        // a program shown is the plan it was built from: another plan closes it
        root.closeExport();
        root.rows = Object.assign({}, root.rows, {
            "measured": false
        });
        root.content = next;
        root.makeDays();
        Qt.callLater(root.measureRows);
    }

    // ---- a long plan opens, and follows a step of the zoom or the window's width, a day an event-loop turn, so no turn
    // holds the shell long (round 34b's 50 ms; round 37: seven days of ten exercises took 180 ms to open at once, a step
    // of the zoom 112 ms, and every row wrapped again at each step of a drag at 150%, 67 ms). Each day keeps the width,
    // zoom and row form it was laid out at until its turn comes; a new target starts again from the first day
    ListModel {
        id: dayModel
    }
    readonly property int dayCount: root.content !== null ? root.content.sessions.length : 0
    readonly property real windowZoom: Zoom.of(root)
    // the zoom asked for: the rows are measured at it a turn before they are painted at it (Panel, round 34b)
    readonly property var zoomScope: Zoom.scope(root)
    readonly property real zoomWanted: root.zoomScope !== null ? root.zoomScope.zoomWanted : 1
    property int stageFrom: 0
    function makeDays() {
        dayModel.clear();
        root.restage();
    }
    function restage() {
        root.stageFrom = 0;
        dayStager.restart();
    }
    // what a day is laid out by: its width, its zoom, its rows' form, and the plan's columns in it (the number, the
    // widest name, dose, rest and reserve and link, and the gaps between them, D200)
    readonly property var dayShape: ({
            "shownWidth": root.daysWidth,
            "shownZoom": root.windowZoom,
            "shownOneLine": root.oneLine,
            "shownNumber": root.numberWidth,
            "shownGap": root.doseGap,
            "shownLinkGap": root.linkGap,
            "shownName": root.nameMost + root.doseGap,
            "shownDose": root.doseMost,
            "shownDetails": root.detailsMost,
            "shownLink": root.linkMost,
            "shownNeed": root.rowsNeed
        })
    onDayShapeChanged: root.restage()
    onRowsMeasuredChanged: root.restage()
    function sameShape(d, shape) {
        for (const key in shape) {
            if (d[key] !== shape[key])
                return false;
        }
        return true;
    }
    // the first day not laid out by today's shape is laid out again; else, once the rows are measured, the next day is
    // made
    function stageOne() {
        const shape = root.dayShape;
        for (let i = root.stageFrom; i < dayModel.count; i++) {
            if (!root.sameShape(dayModel.get(i), shape)) {
                dayModel.set(i, shape);
                root.stageFrom = i + 1;
                return true;
            }
        }
        root.stageFrom = dayModel.count;
        if (!root.rowsMeasured || dayModel.count >= root.dayCount)
            return false;
        dayModel.append(shape);
        root.stageFrom = dayModel.count;
        return true;
    }
    // a millisecond, not 0: zero timers run back to back before anything else is due, a day after a day
    Timer {
        id: dayStager
        interval: 1
        onTriggered: {
            if (root.stageOne())
                dayStager.restart();
        }
    }

    // an exercise's row, as its PDF sets it (round 20): the number's column, then the name's; the dose's column
    // starts past the plan's widest name, and "Don't have this" past the doses
    readonly property real numberWidth: twoDigits.advanceWidth + bodySpace.advanceWidth
    readonly property real doseGap: 3 * bodySpace.advanceWidth
    readonly property real linkGap: 2 * bodySpace.advanceWidth

    // a quiet link: dim and small, the accent under the pointer (D172, D180)
    component Link: VLink {
        dim: true
        font.pixelSize: Zoom.px(parent, Style.font.caption)
    }

    // a row's link Tab can reach: its row scrolls into view with it (D186)
    component RowLink: Link {
        required property Item row
        activeFocusOnTab: true
        onActiveFocusChanged: {
            if (activeFocus)
                root.bringIntoView(row);
        }
    }

    // a section's label, small as "DAY 1" is, so a day's title is the largest text on the tab (round 36: "it kind of gets
    // all mixed together when you read it")
    component SectionLabel: VText {
        dim: true
        font.pixelSize: Zoom.px(parent, Style.font.caption)
        font.bold: true
        font.capitalization: Font.AllUppercase
        Accessible.role: Accessible.Heading
    }

    // a faint rule between zones: above each day, under the days, down the gutter (round 36)
    component Rule: Rectangle {
        color: root.card ? root.card.theme.border : Commons.Color.foreground
        opacity: 0.35
    }

    // a habit's bullet and the space after it: the habit's lines hang from one x (round 36)
    TextMetrics {
        id: bulletText
        font: bodyFont.font
        text: "•  "
    }
    readonly property real bulletWidth: Math.ceil(bulletText.advanceWidth)

    // one space of the caption and body type: "a · b" reads with single spaces (D173)
    FontMetrics {
        id: bodyFont
        font.family: Style.font.family
        font.pixelSize: Zoom.px(root, Style.font.body)
    }
    TextMetrics {
        id: bodySpace
        font: bodyFont.font
        text: " "
    }
    // a day's number takes up to two figures
    TextMetrics {
        id: twoDigits
        font: bodyFont.font
        text: "00"
    }
    // "DAY 10" at its widest, or the widest weekday the plan's days open with ("WEDNESDAY", round 70), so every day's
    // title starts at one x
    TextMetrics {
        id: dayLabel
        font.family: Style.font.family
        font.pixelSize: Zoom.px(root, Style.font.caption)
        font.bold: true
        font.capitalization: Font.AllUppercase
        text: "Day 00"
    }
    FontMetrics {
        id: dayFont
        font: dayLabel.font
    }
    readonly property real dayLabelWidth: Math.max.apply(null, [dayLabel.advanceWidth].concat((root.active && root.plan.sessions ? root.plan.sessions : []).map(s => dayFont.advanceWidth(s.day))))
    // a TextMetrics, so the space is read again once the font is set
    TextMetrics {
        id: captionSpace
        font.family: Style.font.family
        font.pixelSize: Zoom.px(root, Style.font.caption)
        text: " "
    }

    // rest and reserve a step under the row's name and dose, the note a step under them (D200)
    FontMetrics {
        id: detailsFont
        font.family: Style.font.family
        font.pixelSize: Zoom.px(root, Style.font.bodySmall)
    }

    // ---- the plan's one layout (D352; the owner, 2026-11-17: "workouts in column 1 and all others in column 2 always
    // unless not in full screen"): the days in the first column; Progression, Habits, Food and Summary in a
    // reading column of 50 to 75 characters beside them, a gutter and a rule between. One column, the days and then the
    // rest, only where the window can't keep every exercise on one line beside 50 characters: the rows' own widths at
    // this zoom decide, measured once a plan and a zoom apart from the rows that paint them, so nothing the layout
    // does can feed the measure it is chosen from (round 34b)
    readonly property real gutter: root.rows.gutter
    readonly property real sectionGap: Zoom.px(parent, Style.spacing.xxl)
    readonly property real sideMost: root.rows.most
    readonly property real sideLeast: root.rows.least
    // the width the plan is laid out at: the view's in steps of 8 px, so a window being dragged lays it out again once
    // a step, not on every pixel (round 34b)
    readonly property real planWidth: Math.floor(root.width / 8) * 8
    // where a row's line ends: the number, the plan's widest name and dose and the gaps a row keeps, then its widest
    // rest and reserve (D200)
    readonly property real rowsNeed: root.rows.need
    // two columns where every row keeps its line beside the gutter and 50 characters; else one column, its rows on one
    // line where they fit it. Each from the one measure, never from a value another binding reckons a step late
    readonly property bool twoColumns: root.planWidth - root.rows.gutter - root.rows.least >= root.rows.need
    readonly property bool oneLine: root.planWidth - root.rows.gutter - root.rows.least >= root.rows.need || root.rows.need <= Math.min(root.rows.one, root.planWidth)
    // the reading column takes up to 75 characters beside the rows, and gives way first, down to 50 (rounds 26, 31);
    // the days then take a paragraph's measure, or their rows with "Don't have this" past them where that is wider,
    // and room past both stays empty at the right, as every view's content is left-aligned (D98). Each width is
    // reckoned from the plan's width alone, in whole pixels: one read off the other saw it a step late while a window
    // was dragged, and laid every row out twice a step (round 37)
    readonly property real rowsWhole: Math.ceil(root.rows.need)
    readonly property real daysWant: Math.ceil(Math.max(root.measure, root.rows.need + root.linkGap + root.rows.link))
    readonly property real leftWidth: Math.min(root.daysWant, Math.max(root.rowsWhole, root.planWidth - root.rows.gutter - root.rows.most))
    readonly property real sideWidth: Math.max(root.rows.least, Math.min(root.rows.most, root.planWidth - root.rows.gutter - root.rowsWhole))
    // one column: at most 1000 px, as every view's content (D98)
    readonly property real oneWidth: Math.min(root.rows.one, root.planWidth)
    readonly property real daysWidth: root.twoColumns ? root.leftWidth : root.oneWidth
    readonly property real readingWidth: root.twoColumns ? root.sideWidth : root.oneWidth
    // what the rig and the tests read: the plan's widest "Don't have this"
    readonly property real widestLink: root.linkMost

    // ---- the reading column held in view (the owner, 2026-11-17): once the days pass under the window's top, its top
    // stays a fade's height below it, to the plan's end. Taller than the window it scrolls on its own,
    // from its top to the window's foot, and the wheel goes on to the days at its ends. Its place follows the scroll
    // only: nothing it does changes the plan's height, which the scroll is bounded by
    readonly property real pinGap: Zoom.px(parent, Style.space(24))
    readonly property real readingTall: secs.implicitHeight
    readonly property bool readingFits: root.readingTall + root.pinGap <= root.height
    readonly property real bodyTop: planBody.y
    // "Written by your agent" over the days and the reading column, under the setup's rule: everything below it is the
    // agent's (round 40, H2); none under a stop, which shows only the doctor line
    readonly property real agentTop: root.active && root.content !== null && root.content.stop === "" ? agentLabel.implicitHeight + Zoom.px(parent, Style.spacing.lg) : 0
    // the plan's height under the setup: the days, or the reading column where it is taller; one that scrolls on its
    // own takes the window's room at least, so it can be read whole there
    readonly property real bodyHeight: root.twoColumns ? Math.max(days.height, root.readingFits ? root.readingTall : root.height - root.pinGap) : days.height + (root.readingTall > 0 ? root.sectionGap + root.readingTall : 0)
    readonly property real readingY: {
        if (!root.twoColumns)
            return root.readingTall > 0 ? days.height + root.sectionGap : days.height;
        // in view whatever the days do: a column that fits the window never slides above its top, even past the last day
        return Math.max(0, root.contentY + root.pinGap - root.bodyTop - root.agentTop);
    }
    readonly property real readingShown: root.twoColumns && !root.readingFits ? Math.max(0, root.contentY + root.height - root.bodyTop - root.agentTop - root.readingY) : root.readingTall

    // the days in order, each as its PDF sets it (round 20): the band's words, the minutes, then numbered rows. The
    // widest name, dose, rest and reserve, and link in the whole plan set one dose column through every day, as the
    // PDF has one right edge for every dose; they are measured once for the plan (rowMeasures), never off these rows
    component DaysBlock: Column {
        id: block
        property real colWidth: 0

        width: block.colWidth
        spacing: root.sectionGap

        Repeater {
            model: dayModel
            delegate: Item {
                id: day
                objectName: "plan-day"
                required property int index
                // the shape this day was laid out by, a day a turn (root.stageOne)
                required property real shownWidth
                required property real shownZoom
                required property bool shownOneLine
                required property real shownNumber
                required property real shownGap
                required property real shownLinkGap
                required property real shownName
                required property real shownDose
                required property real shownDetails
                required property real shownLink
                required property real shownNeed
                readonly property real colWidth: day.shownWidth
                readonly property real measureW: Math.min(root.measure, day.shownWidth)
                // each exercise one line where every row fits: the name, the dose, rest and reserve, each a column through
                // the whole plan; where one row wouldn't, every row takes two (D200). "Don't have this" takes no room: it
                // shows past them, or over the row's end, on hover and focus only (round 36)
                readonly property bool oneLine: day.shownOneLine
                readonly property real numberWidth: day.shownNumber
                readonly property real doseGap: day.shownGap
                readonly property real linkGap: day.shownLinkGap
                readonly property real widestName: day.shownName
                readonly property real widestDose: day.shownDose
                readonly property real widestDetails: day.shownDetails
                readonly property real widestLink: day.shownLink
                // where rest and reserve start on the name's line, past the dose's column
                readonly property real detailsX: day.numberWidth + day.widestName + day.doseGap + day.widestDose + day.doseGap
                readonly property var modelData: root.content !== null && day.index < root.content.sessions.length ? root.content.sessions[day.index] : ({
                        "day": "",
                        "title": "",
                        "minutes": "",
                        "exercises": []
                    })
                // Zoom.of finds the day's own zoom first
                readonly property real vitruvianZoom: day.shownZoom

                width: day.colWidth
                implicitHeight: session.implicitHeight

                // a faint rule above each day but the first: a day starts there (round 36), its column's whole width up
                // to the gutter, never its text's (the owner, 2026-11-19: each rule ended where its rows did)
                Rule {
                    objectName: "plan-day-rule"
                    visible: day.index > 0
                    y: -Math.round(root.sectionGap / 2)
                    width: day.colWidth
                    height: 1
                }
                Column {
                    id: session
                    readonly property var modelData: day.modelData
                    // the room past the number: the lines under the name take it all
                    readonly property real room: day.measureW - day.numberWidth
                    readonly property real nameColumn: day.oneLine ? day.widestName : Math.min(day.widestName, session.room - day.doseGap - day.widestDose)
                    // where the width doesn't allow the columns (they would squeeze the names under half the row), the
                    // dose sits under the name
                    readonly property bool stacked: !day.oneLine && session.nameColumn < Math.min(day.widestName, session.room / 2)
                    // past the row's end where the column has room, else over its end, which it covers while it shows; never
                    // over a dose: a row of two lines with no room past its dose takes it at the end of its second line
                    readonly property real linkPast: day.oneLine ? day.detailsX + day.widestDetails + day.linkGap : session.stacked ? day.measureW : day.numberWidth + session.nameColumn + day.doseGap + day.widestDose + day.linkGap
                    readonly property bool linkBelow: !day.oneLine && session.linkPast > day.colWidth - day.widestLink
                    readonly property real linkX: Math.max(day.numberWidth, Math.min(session.linkPast, day.colWidth - day.widestLink))

                    width: day.colWidth
                    spacing: Zoom.px(parent, Style.spacing.md)
                    Column {
                        width: day.measureW
                        spacing: Zoom.px(parent, Style.spacing.xs)
                        // "DAY 1", then its title: the words the PDF's band opens the day with
                        Item {
                            width: day.measureW
                            implicitHeight: dayTitle.implicitHeight
                            VText {
                                objectName: "plan-day-label"
                                anchors.baseline: dayTitle.baseline
                                text: session.modelData.day
                                dim: true
                                font.pixelSize: Zoom.px(parent, Style.font.caption)
                                font.bold: true
                                font.capitalization: Font.AllUppercase
                            }
                            VHeading {
                                id: dayTitle
                                objectName: "plan-day-title"
                                x: root.dayLabelWidth + Zoom.px(parent, Style.spacing.lg)
                                width: day.measureW - x
                                text: session.modelData.title
                            }
                        }
                        // the session's estimated time against the setup's minutes (D137)
                        VText {
                            visible: session.modelData.minutes !== ""
                            width: day.measureW
                            text: session.modelData.minutes
                            dim: true
                            font.pixelSize: Zoom.px(parent, Style.font.caption)
                        }
                    }
                    Repeater {
                        id: rows
                        model: session.modelData.exercises
                        delegate: Item {
                            id: exercise
                            objectName: "plan-exercise"
                            required property var modelData
                            // a two-item exercise asks which one is missing (D172)
                            property bool asking: false
                            // the link is the row's one tab stop, so its focus is the row's (D186): it shows on hover and
                            // focus only, never under every row (round 36)
                            readonly property bool linkShown: rowHover.hovered || exercise.linkFocused
                            // the link, the choices and the result are made in the layout shown only, or when asked: a
                            // hidden layout is measured, never used (round 34b)
                            readonly property bool linkFocused: linkLoader.item !== null && linkLoader.item.activeFocus
                            // the choices take the keyboard from the link that asked
                            property bool askedByKeys: false
                            // where a refusal about this exercise's equipment is painted (round 18)
                            readonly property string slot: "gear-" + exercise.modelData.name
                            readonly property bool hasResult: root.host !== null && root.host.result !== null && root.host.result.view === "plan" && root.host.result.slot === exercise.slot

                            // the keyboard goes on with it: to the first choice, then back to the link
                            function startAsking() {
                                exercise.askedByKeys = exercise.linkFocused;
                                exercise.asking = true;
                            }

                            function stopAsking() {
                                const keyboard = askLoader.item !== null && askLoader.item.cancelFocused;
                                exercise.asking = false;
                                if (keyboard && linkLoader.item !== null)
                                    linkLoader.item.forceActiveFocus();
                            }

                            width: day.colWidth
                            implicitHeight: lines.implicitHeight

                            HoverHandler {
                                id: rowHover
                            }
                            Column {
                                id: lines
                                width: day.measureW
                                spacing: Zoom.px(parent, Style.spacing.xxs)
                                // its number in the day, its name, and the dose the strongest thing on the row
                                Row {
                                    VText {
                                        objectName: "plan-number"
                                        width: day.numberWidth
                                        text: exercise.modelData.number
                                        dim: true
                                    }
                                    VText {
                                        id: name
                                        objectName: "plan-name"
                                        width: session.stacked ? session.room : session.nameColumn + day.doseGap
                                        rightPadding: session.stacked ? 0 : day.doseGap
                                        text: exercise.modelData.name
                                    }
                                    VText {
                                        id: dose
                                        objectName: "plan-dose"
                                        visible: !session.stacked && text !== ""
                                        width: day.oneLine ? day.widestDose + day.doseGap : Math.min(day.widestDose, session.room - session.nameColumn - day.doseGap)
                                        text: exercise.modelData.work
                                        font.bold: true
                                    }
                                }
                                // its words only while it shows: a hidden text is laid out again at every step of the zoom (round 34b)
                                VText {
                                    objectName: "plan-dose"
                                    visible: session.stacked && text !== ""
                                    x: day.numberWidth
                                    width: session.room
                                    text: session.stacked ? exercise.modelData.work : ""
                                    font.bold: true
                                }
                                // the rest of the dose: the load, rest and reserve, each part whole, a step under the name
                                // and dose (D200)
                                VPieces {
                                    id: detailsLine
                                    objectName: "plan-details"
                                    visible: !day.oneLine && parts.length > 0
                                    x: day.numberWidth
                                    width: session.room
                                    pieces: day.oneLine ? [] : exercise.modelData.details
                                    dim: true
                                    pixelSize: Zoom.px(parent, Style.font.bodySmall)
                                }
                                // the gray line: the agent's cue first, how to do it well (round 76), then its safety note,
                                // then the equipment the name doesn't already say, a step under rest and reserve (D200,
                                // round 25)
                                VPieces {
                                    objectName: "gear-line"
                                    x: day.numberWidth
                                    width: session.room
                                    pieces: [exercise.modelData.cue, exercise.modelData.workaround, exercise.modelData.gear_shown]
                                    dim: true
                                    pixelSize: Zoom.px(parent, Style.font.caption)
                                }
                                // the bad-weather alternative for an outdoor item (D128), as the note reads
                                VText {
                                    visible: exercise.modelData.bad_weather !== ""
                                    x: day.numberWidth
                                    width: session.room
                                    text: exercise.modelData.bad_weather
                                    dim: true
                                    font.pixelSize: Zoom.px(parent, Style.font.caption)
                                }
                                // "Which one is missing? barbell, rack · flat bench · Cancel": each choice its own (round 18)
                                Loader {
                                    id: askLoader
                                    active: exercise.asking
                                    x: day.numberWidth
                                    width: session.room
                                    sourceComponent: Flow {
                                        readonly property bool cancelFocused: gearCancel.activeFocus
                                        width: session.room
                                        spacing: captionSpace.advanceWidth
                                        Component.onCompleted: {
                                            if (exercise.askedByKeys)
                                                Qt.callLater(() => gearChoices.itemAt(0).children[1].forceActiveFocus());
                                        }
                                        VText {
                                            text: exercise.modelData.gear_ask
                                            dim: true
                                            font.pixelSize: Zoom.px(parent, Style.font.caption)
                                        }
                                        Repeater {
                                            id: gearChoices
                                            model: exercise.modelData.gear_choices
                                            delegate: Row {
                                                id: choice
                                                required property var modelData
                                                required property int index
                                                spacing: captionSpace.advanceWidth
                                                VText {
                                                    visible: choice.index > 0
                                                    text: "·"
                                                    dim: true
                                                    font.pixelSize: Zoom.px(parent, Style.font.caption)
                                                    Accessible.ignored: true
                                                }
                                                RowLink {
                                                    objectName: "gear-choice"
                                                    row: exercise
                                                    text: choice.modelData.label
                                                    onClicked: root.removeGear(choice.modelData.key, exercise.slot)
                                                }
                                            }
                                        }
                                        VText {
                                            text: "·"
                                            dim: true
                                            font.pixelSize: Zoom.px(parent, Style.font.caption)
                                            Accessible.ignored: true
                                        }
                                        RowLink {
                                            id: gearCancel
                                            objectName: "gear-cancel"
                                            row: exercise
                                            text: "Cancel"
                                            onClicked: exercise.stopAsking()
                                        }
                                    }
                                }
                                Loader {
                                    active: exercise.hasResult
                                    x: day.numberWidth
                                    width: session.room
                                    sourceComponent: VResult {
                                        width: session.room
                                        room: session.room
                                        host: root.host
                                        view: "plan"
                                        slot: exercise.slot
                                    }
                                }
                            }
                            // rest and reserve in their own column on the name's line, past the plan's doses, smaller and
                            // soft (D200); beside the name it adds no height, so only the layout shown makes it
                            Loader {
                                active: day.oneLine
                                sourceComponent: VPieces {
                                    objectName: "plan-details"
                                    visible: parts.length > 0
                                    x: day.detailsX
                                    y: name.baselineOffset - detailsFont.ascent
                                    width: day.widestDetails + 1
                                    pieces: exercise.modelData.details
                                    dim: true
                                    pixelSize: Zoom.px(parent, Style.font.bodySmall)
                                }
                            }
                            // "Don't have this" on the name's line, past the plan's doses or over the row's end: the same
                            // place on every row; shown on hover and focus only (D186, round 36), so it moves nothing
                            Rectangle {
                                visible: exercise.linkShown && linkLoader.item !== null && !exercise.asking
                                x: session.linkX - day.linkGap
                                y: linkLoader.item !== null ? linkLoader.item.y : 0
                                width: day.widestLink + day.linkGap
                                height: linkLoader.item !== null ? linkLoader.item.height : 0
                                color: Commons.Color.background
                            }
                            Loader {
                                id: linkLoader
                                active: exercise.modelData.gear_link !== ""
                                sourceComponent: RowLink {
                                    id: gearLink
                                    objectName: "gear-link"
                                    row: exercise
                                    visible: exercise.modelData.gear_link !== "" && !exercise.asking
                                    shown: exercise.linkShown
                                    x: session.linkX
                                    y: session.linkBelow ? lines.y + detailsLine.y : name.baselineOffset - gearLink.baselineOffset
                                    text: exercise.modelData.gear_link
                                    onClicked: {
                                        if (exercise.modelData.gear_ask === "")
                                            root.removeGear(exercise.modelData.gear_choices[0].key, exercise.slot);
                                        else
                                            exercise.startAsking();
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    // Progression, Habits, Food and Summary, stacked in the reading column (D352); an empty one takes no room
    component Sections: Column {
        id: secs
        readonly property real room: Math.min(root.measure, secs.width)
        readonly property var source: root.content

        spacing: root.sectionGap

        // what changes next time: one row per kind of exercise, the kind in a bold column and its line beside it, as
        // the PDF sets them (D190, round 20)
        Column {
            id: progression
            visible: secs.source !== null && secs.source.progression_rows.length > 0
            width: secs.width
            spacing: Zoom.px(parent, Style.spacing.sm)
            SectionLabel {
                text: "Progression"
            }
            Repeater {
                model: secs.source !== null ? secs.source.progression_rows : []
                delegate: Row {
                    id: kindRow
                    required property var modelData
                    VText {
                        id: kind
                        objectName: "plan-kind"
                        visible: kindRow.modelData.kind !== ""
                        width: root.kindMost + root.doseGap
                        text: kindRow.modelData.kind
                        font.bold: true
                    }
                    VText {
                        objectName: "plan-kind-text"
                        width: secs.room - (kindRow.modelData.kind !== "" ? kind.width : 0)
                        text: kindRow.modelData.text
                    }
                }
            }
        }

        // short bullets, each habit's lines hanging from one x (round 36)
        Column {
            visible: secs.source !== null && secs.source.habits.length > 0
            width: secs.width
            spacing: Zoom.px(parent, Style.spacing.sm)
            SectionLabel {
                text: "Habits"
            }
            Repeater {
                model: secs.source !== null ? secs.source.habits : []
                delegate: Row {
                    id: habit
                    required property string modelData
                    VText {
                        objectName: "plan-habit-bullet"
                        width: root.bulletWidth
                        text: "•"
                        dim: true
                        Accessible.ignored: true
                    }
                    VText {
                        width: secs.room - root.bulletWidth
                        text: habit.modelData
                    }
                }
            }
        }

        // protein first, then energy and what to eat, each sentence whole (round 36)
        Column {
            visible: secs.source !== null && secs.source.food !== ""
            width: secs.width
            spacing: Zoom.px(parent, Style.spacing.sm)
            SectionLabel {
                text: "Food"
            }
            Repeater {
                model: secs.source !== null ? secs.source.food_lines : []
                delegate: VText {
                    required property string modelData
                    width: secs.room
                    text: modelData
                }
            }
        }

        // the agent's summary, and the gym equipment it found that Your setup leaves out (D158): its words, so under
        // its label, never among Vitruvian's lines (round 40, H2)
        Column {
            visible: secs.source !== null && secs.source.stop === ""
            width: secs.width
            spacing: Zoom.px(parent, Style.spacing.sm)
            SectionLabel {
                text: "Summary"
            }
            VText {
                width: secs.room
                text: secs.source !== null ? secs.source.summary : ""
            }
            VText {
                visible: secs.source !== null && secs.source.suggestion !== ""
                width: secs.room
                text: secs.source !== null ? secs.source.suggestion : ""
            }
        }
    }

    // ---- every row's name, dose, rest and reserve, and link, and every progression kind, measured once a plan and a
    // zoom, unwrapped, apart from the rows that paint them (round 34b). A row's own name once was its measure, and its
    // width took the gap a row keeps before the doses only while that row wasn't stacked, which the measure decided:
    // the name, the choice and the measure fed each other, and in the owner's window the shell froze
    // Round 37: the widest row and the widths the columns are reckoned with, at the zoom asked for, taken as one object
    // in one turn: read as separate values, the rows' one-line form flipped six times on one step of the zoom, each
    // flip making every row's rest and reserve again
    property var rows: ({
            "measured": false,
            "need": 0,
            "name": 0,
            "dose": 0,
            "details": 0,
            "link": 0,
            "gutter": 0,
            "least": 0,
            "most": 0,
            "one": 0
        })
    readonly property real nameMost: root.rows.name
    readonly property real doseMost: root.rows.dose
    readonly property real detailsMost: root.rows.details
    readonly property real linkMost: root.rows.link
    property real kindMost: 0
    readonly property var everyRow: root.content !== null ? root.content.sessions.reduce((all, day) => all.concat(day.exercises), []) : []
    // the rows' widths are known: the plan is painted from here on, never a moment in the wrong number of columns
    readonly property bool rowsMeasured: root.rows.measured
    onZoomWantedChanged: Qt.callLater(root.measureRows)

    function measureRows() {
        let name = 0, dose = 0, details = 0, link = 0;
        for (let i = 0; i < rowProbes.count; i++) {
            const row = rowProbes.itemAt(i);
            if (!row)
                continue;
            name = Math.max(name, row.nameWidth);
            dose = Math.max(dose, row.doseWidth);
            details = Math.max(details, row.detailsWidth);
            link = Math.max(link, row.linkWidth);
        }
        root.rows = {
            "measured": root.content !== null,
            "need": probes.numberWidth + name + 3 * probes.doseGap + dose + details,
            "name": name,
            "dose": dose,
            "details": details,
            "link": link,
            "gutter": probes.gutter,
            "least": probes.least,
            "most": probes.most,
            "one": probes.one
        };
    }

    function measureKinds() {
        let widest = 0;
        for (let i = 0; i < kindProbes.count; i++) {
            const kind = kindProbes.itemAt(i);
            if (kind)
                widest = Math.max(widest, kind.kindWidth);
        }
        root.kindMost = widest;
    }

    Item {
        id: probes
        // measured at the zoom asked for, a turn before the rows are painted at it: the new widths and the new type
        // then come in two short turns, not one long one
        readonly property real vitruvianZoom: root.zoomWanted
        // a row's number column and the gap before its dose, as the row sets them (round 20); the gutter; the reading
        // column's 50 and 75 characters (rounds 26, 31); one column's 1000 px (D98)
        readonly property real numberWidth: probeDigits.advanceWidth + probeSpace.advanceWidth
        readonly property real doseGap: 3 * probeSpace.advanceWidth
        readonly property real gutter: Zoom.px(probes, Style.space(64))
        readonly property real least: Math.ceil(probeLeast.advanceWidth)
        readonly property real most: Math.ceil(probeMost.advanceWidth)
        readonly property real one: Zoom.px(probes, Style.space(1000))
        visible: false
        TextMetrics {
            id: probeSpace
            font.family: Style.font.family
            font.pixelSize: Zoom.px(probes, Style.font.body)
            text: " "
        }
        TextMetrics {
            id: probeDigits
            font.family: Style.font.family
            font.pixelSize: Zoom.px(probes, Style.font.body)
            text: "00"
        }
        TextMetrics {
            id: probeLeast
            font.family: Style.font.family
            font.pixelSize: Zoom.px(probes, Style.font.body)
            text: "n".repeat(50)
        }
        TextMetrics {
            id: probeMost
            font.family: Style.font.family
            font.pixelSize: Zoom.px(probes, Style.font.body)
            text: "n".repeat(75)
        }
        Repeater {
            id: rowProbes
            model: root.everyRow
            onItemAdded: Qt.callLater(root.measureRows)
            onItemRemoved: Qt.callLater(root.measureRows)
            delegate: Item {
                id: probe
                required property var modelData
                readonly property real nameWidth: nameProbe.implicitWidth
                readonly property real doseWidth: probe.modelData.work !== "" ? doseProbe.implicitWidth : 0
                readonly property real detailsWidth: probe.modelData.details.length > 0 ? Math.ceil(detailsProbe.advanceWidth) : 0
                readonly property real linkWidth: probe.modelData.gear_link !== "" ? linkProbe.implicitWidth : 0
                onNameWidthChanged: Qt.callLater(root.measureRows)
                onDoseWidthChanged: Qt.callLater(root.measureRows)
                onDetailsWidthChanged: Qt.callLater(root.measureRows)
                onLinkWidthChanged: Qt.callLater(root.measureRows)
                // as the row paints them: the name, the dose in bold, the link a caption
                VText {
                    id: nameProbe
                    text: probe.modelData.name
                }
                VText {
                    id: doseProbe
                    text: probe.modelData.work
                    font.bold: true
                }
                VText {
                    id: linkProbe
                    text: probe.modelData.gear_link
                    font.pixelSize: Zoom.px(parent, Style.font.caption)
                }
                // rest and reserve on one line, as the pieces lay it out
                TextMetrics {
                    id: detailsProbe
                    font.family: Style.font.family
                    font.pixelSize: Zoom.px(probe, Style.font.bodySmall)
                    text: probe.modelData.details.join(" · ")
                }
            }
        }
        Repeater {
            id: kindProbes
            model: root.content !== null ? root.content.progression_rows : []
            onItemAdded: Qt.callLater(root.measureKinds)
            onItemRemoved: Qt.callLater(root.measureKinds)
            delegate: VText {
                id: kindProbe
                required property var modelData
                readonly property real kindWidth: kindProbe.modelData.kind !== "" ? kindProbe.implicitWidth : 0
                onKindWidthChanged: Qt.callLater(root.measureKinds)
                text: kindProbe.modelData.kind
                font.bold: true
            }
        }
    }

    // the way on from the line under Make a plan: a check-in, starting over, or a new plan (U9)
    function coachLink(action) {
        if (action === "checkin")
            root.host.goAfterClick("checkin");
        else if (action === "records")
            root.host.go("records");
        else if (action === "reset")
            root.host.run(["coach-reset"], function () {});
        else
            root.host.coach(false, "", action === "rewrite");
    }

    // "Not at my gym": the equipment leaves Your setup; nothing launches (D172). A refusal sits on the
    // line of the equipment it was about (round 18)
    function removeGear(key, slot) {
        root.host.run(["setup-remove", key], function (result, code) {
            if (!result || !result.ok)
                root.host.report("plan", slot, result ? result.error : "Vitruvian could not change Your setup. Try again.", false);
        });
    }

    // "Saved · Open folder ›" beside the button (D171, D182, round 18); with no browser the page to print
    // opens, and that is no good news
    function savePlanPdf() {
        // a print takes seconds, up to the browser's 90: said at once, never silence (R27-F5)
        root.host.report("plan", "actions", "Saving the PDF…", true);
        root.host.run(["plan-pdf"], function (result, code) {
            if (!result || !result.ok)
                root.host.report("plan", "actions", result ? result.error : "Vitruvian could not save your plan. Try again.", false);
            else if (result.pdf)
                root.host.report("plan", "actions", "Saved", true, result.folder, "Open folder \u203a");
            else
                root.host.report("plan", "actions", result.text, false, result.html, "Open the page \u203a");
        });
    }

    // Export to workout app opens its chooser, and a second click closes whatever it opened (round 80)
    function openExport() {
        if (root.exporting !== "") {
            root.closeExport();
            return;
        }
        root.showApps();
    }

    // the chooser, its words read anew each time, so the app picked last says "Last used"
    function showApps() {
        root.host.run(["plan-apps"], function (result, code) {
            if (!result || !result.ok) {
                root.host.report("plan", "actions", result ? result.error : "Vitruvian could not open the workout apps. Try again.", false);
                return;
            }
            root.apps = result;
            root.liftosaur = null;
            root.heavyset = null;
            root.exporting = "chooser";
            Qt.callLater(root.revealExport);
        });
    }

    // an app picked: kept as the one used last, then its panel in the chooser's place, with the program built now
    function pickApp(app) {
        root.host.run(["plan-app-set", app], function (saved, code) {
            if (!saved || !saved.ok) {
                root.host.report("plan", "actions", saved ? saved.error : "Vitruvian could not open that app. Try again.", false);
                return;
            }
            root.host.run(["plan-" + app, "--qr"], function (result, code) {
                // closed, or another app picked, while it was built: nothing opens
                if (root.exporting !== "chooser")
                    return;
                if (!result || !result.ok) {
                    root.host.report("plan", "actions", result ? result.error : "Vitruvian could not build the program. Try again.", false);
                    return;
                }
                if (app === "heavyset")
                    root.heavyset = result;
                else
                    root.liftosaur = result;
                root.exporting = app;
                // a code on the screen is a plan sent: the next plan's folder counts it (round 80h)
                if (app === "heavyset" && result.codes.length > 0)
                    root.host.run(["plan-heavyset-sent", result.sha], null);
                Qt.callLater(root.revealExport);
            });
        });
    }

    function closeExport() {
        root.exporting = "";
        root.apps = null;
        root.liftosaur = null;
        root.heavyset = null;
    }

    // Esc or × in the chooser or a panel: closed, and the keyboard back on the button that opened it
    function dismissExport() {
        root.closeExport();
        planExport.forceActiveFocus();
    }

    // what just opened: the chooser whole, or a panel's code, steps and copy in view, or its title at the top when
    // they're taller than the view; clear of the top's fade, and of the bottom's fade and the footer (round 80's
    // pictures: back at the chooser its title sat dimmed at the top; a code a day's ‹ Day 1 of 6 › under the footer);
    // never further than that. It takes the keyboard: Esc closes it, the chooser's apps take Tab
    function revealExport() {
        const panel = [appsLoader, liftosaurLoader, heavysetLoader].map(loader => loader.item).find(item => !!item);
        if (!panel)
            return;
        panel.settle();
        column.forceLayout();
        const fade = Zoom.px(root, Style.space(24));
        const room = root.height - root.endPadding;
        const top = panel.mapToItem(root.contentItem, 0, 0).y;
        const shown = Math.min(panel.headHeight, room - fade);
        if (top - fade < root.contentY)
            root.contentY = root.clampY(top - fade);
        else if (top + shown > root.contentY + room)
            root.contentY = root.clampY(Math.min(top - fade, top + shown - room));
        panel.forceActiveFocus();
    }

    // what a copy did, under the panel's buttons: in view above the bottom's fade and the footer, as the end of the
    // tab is (round 78's pictures: at the very edge the fade dimmed it)
    function revealCopied(item) {
        column.forceLayout();
        const bottom = item.mapToItem(root.contentItem, 0, item.height).y + root.endPadding;
        if (bottom > root.contentY + root.height)
            root.contentY = root.clampY(bottom - root.height);
    }

    Column {
        id: column
        width: root.width
        spacing: Zoom.px(parent, Style.spacing.xxl)

        // Your setup in place of the tab's content; made afresh each time it opens
        Loader {
            active: root.editing && root.plan !== null
            visible: active
            width: column.width
            sourceComponent: SetupForm {
                width: column.width
                host: root.host
                setup: root.plan.setup
            }
        }

        // Vitruvian's own lines, above the plan's rule, where no word of the agent's is ever painted (round 40, H2): the
        // actions and Your setup on the left; the doctor lines, and what it checked, what it didn't and every limit and
        // hold to read the plan against, on the right from the actions' line down, over the reading column, as the
        // plan's own columns. In one column, one under the other (stacked under the setup, they pushed the owner's 3-day
        // plan past one screen at 1280 × 774)
        Item {
            id: header
            objectName: "plan-vitruvian"
            readonly property bool side: root.active && root.rowsMeasured && root.twoColumns && ownLines.shown
            readonly property real gap: Zoom.px(parent, Style.spacing.sm)
            visible: !root.editing
            width: column.width
            height: header.side ? Math.max(setupCol.implicitHeight, ownLines.implicitHeight) : setupCol.implicitHeight + (ownLines.shown ? header.gap + ownLines.implicitHeight : 0)

            Column {
                id: setupCol
                readonly property real room: Math.min(root.measure, setupCol.width)
                width: header.side ? root.leftWidth : column.width
                spacing: header.gap
                // the plan's actions on one line, and what they did beside them (round 18); a line too narrow for them
                // all (760 px at 150 %) starts the next with the rest, never past the edge (round 76)
                Flow {
                    id: actions
                    objectName: "plan-actions"
                    // where the last button's line ends: what was done goes beside it when it fits there
                    readonly property real end: {
                        var last = [editSetup, planExport, planPdf, makePlan].find(function (b) {
                            return b.visible;
                        });
                        return last ? last.x + last.width + actions.spacing : 0;
                    }
                    width: setupCol.width
                    spacing: Zoom.px(parent, Style.spacing.lg)
                    VButton {
                        id: makePlan
                        objectName: "plan-make"
                        visible: root.plan !== null
                        text: root.plan ? root.plan.coach.label : ""
                        primary: true
                        // the click and its question read as one (round 70): Make a plan's, or Write a new plan's (round 77)
                        selected: root.host !== null && root.host.agentConfirm !== null && ["coach", "current"].includes(root.host.agentConfirm.job)
                        enabled: root.plan !== null && root.plan.coach.enabled
                        onClicked: root.host.coach()
                    }
                    // the plan to take to the gym, where it is found: beside Make a plan, as a button (D182, D187)
                    VButton {
                        id: planPdf
                        objectName: "plan-pdf"
                        visible: root.active && root.plan.pdf_link !== ""
                        text: root.active ? root.plan.pdf_link : ""
                        onClicked: root.savePlanPdf()
                    }
                    // beside it: the training days for a workout app, its chooser first (round 80; Copy for Liftosaur, round
                    // 76), shown before anything is shared
                    VButton {
                        id: planExport
                        objectName: "plan-export"
                        visible: root.active && root.plan.workout_link !== ""
                        text: root.active ? root.plan.workout_link : ""
                        selected: root.exporting !== ""
                        onClicked: root.openExport()
                    }
                    // on the actions' line, never hanging off the setup line's end (round 18)
                    VButton {
                        id: editSetup
                        objectName: "edit-setup"
                        visible: root.plan !== null && root.plan.profile_line !== ""
                        text: root.plan ? root.plan.setup.labels.edit : ""
                        onClicked: root.host.go("setup")
                    }
                    // centered on the buttons' line, as a Row centered it
                    Item {
                        visible: besideActions.text !== "" && besideActions.oneLine
                        width: besideActions.width
                        height: Math.max(makePlan.height, besideActions.height)

                        VResult {
                            id: besideActions
                            objectName: "plan-result"
                            anchors.verticalCenter: parent.verticalCenter
                            room: setupCol.width - actions.end
                            host: root.host
                            view: "plan"
                            slot: "actions"
                        }
                    }
                }
                // a result too long for one line beside the buttons takes its own line under them, never a narrow
                // column at their side (round 64: "Nothing has changed since your plan was written. · Rewrite plan ›")
                VResult {
                    objectName: "plan-result-below"
                    visible: besideActions.text !== "" && !besideActions.oneLine
                    room: setupCol.room
                    host: root.host
                    view: "plan"
                    slot: "actions"
                }
                VText {
                    width: setupCol.room
                    visible: root.plan !== null && root.plan.coach.reason !== "" && root.plan.coach.link === ""
                    text: root.plan ? root.plan.coach.reason : ""
                    dim: true
                }
                // a current waist comes first: the line says so and opens the check-in (D178, D179). It wraps as a
                // paragraph, never past the edge (round 18)
                VLinkedLine {
                    objectName: "coach-gate"
                    visible: root.plan !== null && root.plan.coach.link !== "" && root.plan.coach.action !== "reset"
                    width: setupCol.room
                    text: root.plan ? root.plan.coach.reason : ""
                    color: root.card ? root.card.theme.attention : Commons.Color.foreground
                    link: root.plan ? root.plan.coach.link : ""
                    onClicked: root.coachLink(root.plan.coach.action)
                }
                // how old the plan's numbers are, and what waits to be checked: never in Make a plan's way (round 63)
                Repeater {
                    model: root.plan !== null ? root.plan.coach.nudges : []
                    delegate: VLinkedLine {
                        required property var modelData
                        objectName: "coach-nudge"
                        width: setupCol.room
                        text: modelData.text
                        color: root.card ? root.card.theme.attention : Commons.Color.foreground
                        link: modelData.link
                        onClicked: root.coachLink(modelData.action)
                    }
                }
                // a plan gone quiet, or whose terminal closed: the one thing to do there acts in place, so it is a button,
                // as every action is (D187), under the line it answers (round 23)
                Column {
                    visible: root.plan !== null && root.plan.coach.action === "reset"
                    width: setupCol.width
                    spacing: Zoom.px(parent, Style.spacing.sm)
                    VText {
                        width: setupCol.room
                        text: root.plan ? root.plan.coach.reason : ""
                        color: root.card ? root.card.theme.attention : Commons.Color.foreground
                    }
                    VButton {
                        objectName: "stop-waiting"
                        text: root.plan ? root.plan.coach.link : ""
                        onClicked: root.coachLink("reset")
                    }
                }
                // a line of pieces: "4 days a week" never splits (round 20)
                VPieces {
                    objectName: "setup-line"
                    width: setupCol.room
                    text: root.plan ? root.plan.profile_line : ""
                    dim: true
                }
                // what Limits holds a plan to: Save closes the form, so it shows here too (U3)
                VText {
                    visible: root.plan !== null && root.plan.setup.limits_read !== ""
                    width: setupCol.room
                    text: root.plan ? root.plan.setup.limits_read : ""
                    dim: true
                }
                // and what it doesn't check, in the attention color (round 28, review #5)
                VText {
                    objectName: "plan-limits-unread"
                    visible: root.plan !== null && root.plan.setup.limits_unread !== ""
                    width: setupCol.room
                    text: root.plan ? root.plan.setup.limits_unread : ""
                    color: root.card ? root.card.theme.attention : Commons.Color.foreground
                }
                // the plan's focus, one line of the setup under its limits (the owner, 2026-11-17: the label soft as
                // the setup's own, the sites at full brightness, no box), and the line on a plan using fewer days than
                // Your setup allows (D187)
                VPieces {
                    objectName: "plan-focus"
                    visible: root.active && root.content !== null && root.content.focus.length > 0
                    width: setupCol.room
                    label: "Focus:"
                    pieces: root.content !== null ? root.content.focus : []
                    softTail: root.content !== null && root.content.days_line !== "" ? [root.content.days_line] : []
                }
                // the setup block's notices (D352: they sit in it, over its rule): Your setup no longer matches the
                // plan's, and one click rewrites it, as Make a plan (D172)
                VLinkedLine {
                    objectName: "setup-changed"
                    visible: root.active && root.plan.setup_changed !== null
                    width: setupCol.room
                    text: root.active && root.plan.setup_changed !== null ? root.plan.setup_changed.text : ""
                    color: root.card ? root.card.theme.attention : Commons.Color.foreground
                    link: root.active && root.plan.setup_changed !== null ? root.plan.setup_changed.link : ""
                    linkEnabled: root.plan !== null && root.plan.coach.enabled
                    onClicked: root.host.coach(false, "", true)
                }
            }

            // the doctor lines, as the card has them (D177), then what Vitruvian checked, in the soft text color (the
            // accent is this window's link color, round 20), and what it didn't, every limit and hold to read the
            // plan against (D375) and the kidney line (D163), in the attention color. Each from the record and the
            // check, never from the plan file (round 40, H2, H3)
            Column {
                id: ownLines
                objectName: "plan-own-lines"
                readonly property bool shown: notes.visible || (root.active && root.content !== null && root.content.stop === "" && (root.content.checked !== "" || root.content.not_checked !== "" || root.content.read_yourself !== "" || root.content.protein_note !== ""))
                readonly property real room: Math.min(root.measure, ownLines.width)
                visible: ownLines.shown
                x: header.side ? root.leftWidth + root.gutter : 0
                y: header.side ? 0 : setupCol.implicitHeight + header.gap
                width: header.side ? root.readingWidth : column.width
                spacing: Zoom.px(parent, Style.spacing.xs)
                // the PDF's own heading over the same lines, so the tab and the page say the same (round 46b)
                SectionLabel {
                    objectName: "plan-own-label"
                    text: "From Vitruvian"
                }
                Column {
                    id: notes
                    visible: !root.editing && root.plan !== null && root.plan.health_notes.length > 0
                    width: ownLines.width
                    spacing: Zoom.px(parent, Style.spacing.xs)
                    Repeater {
                        model: root.plan ? root.plan.health_notes : []
                        // in the attention color, as the same sentence is on Health (round 18)
                        delegate: VText {
                            required property string modelData
                            width: ownLines.room
                            text: modelData
                            color: root.card ? root.card.theme.attention : Commons.Color.foreground
                        }
                    }
                }
                // one text: its claims stand apart by the engine's "; " on whichever line they fall (round 66)
                VText {
                    objectName: "plan-checked"
                    visible: root.active && root.content !== null && root.content.checked !== ""
                    width: ownLines.room
                    text: root.content !== null ? root.content.checked : ""
                    dim: true
                }
                VText {
                    objectName: "plan-not-checked"
                    visible: root.active && root.content !== null && root.content.not_checked !== ""
                    width: ownLines.room
                    text: root.content !== null ? root.content.not_checked : ""
                    color: root.card ? root.card.theme.attention : Commons.Color.foreground
                }
                VText {
                    objectName: "plan-read-yourself"
                    visible: root.active && root.content !== null && root.content.read_yourself !== ""
                    width: ownLines.room
                    text: root.content !== null ? root.content.read_yourself : ""
                    color: root.card ? root.card.theme.attention : Commons.Color.foreground
                }
                VText {
                    visible: root.active && root.content !== null && root.content.protein_note !== ""
                    width: ownLines.room
                    text: root.content !== null ? root.content.protein_note : ""
                    color: root.card ? root.card.theme.attention : Commons.Color.foreground
                }
            }
        }

        // Export to workout app's chooser, under the actions and over the plan, and the app picked's panel in its place:
        // the program it sends, the code and the steps (round 80)
        Loader {
            id: appsLoader
            objectName: "workout-apps-loader"
            active: root.active && root.exporting === "chooser" && root.apps !== null
            visible: active
            width: column.width
            sourceComponent: WorkoutApps {
                width: column.width
                host: root.host
                apps: root.apps
                onPicked: app => root.pickApp(app)
                onClosed: root.dismissExport()
            }
        }
        Loader {
            id: liftosaurLoader
            objectName: "liftosaur-loader"
            active: root.active && root.exporting === "liftosaur" && root.liftosaur !== null
            visible: active
            width: column.width
            sourceComponent: LiftosaurPanel {
                width: column.width
                host: root.host
                program: root.liftosaur
                back: root.apps !== null ? root.apps.back : ""
                onBacked: root.showApps()
                onClosed: root.dismissExport()
                onResultShown: item => root.revealCopied(item)
            }
        }
        Loader {
            id: heavysetLoader
            objectName: "heavyset-loader"
            active: root.active && root.exporting === "heavyset" && root.heavyset !== null
            visible: active
            width: column.width
            sourceComponent: HeavySetPanel {
                width: column.width
                host: root.host
                program: root.heavyset
                back: root.apps !== null ? root.apps.back : ""
                onBacked: root.showApps()
                onClosed: root.dismissExport()
                onSwapped: Qt.callLater(root.revealExport)
                onResultShown: item => root.revealCopied(item)
            }
        }

        // a stop flag: the index keeps tracking; the plan says only to see a doctor
        VText {
            width: root.measure
            visible: !root.editing && root.plan !== null && root.plan.stop !== ""
            text: root.plan ? root.plan.stop : ""
            color: root.card ? root.card.theme.attention : Commons.Color.urgent
        }
        // and nothing else of a plan: the line is Vitruvian's, never the agent's (round 28, review #3)
        VText {
            objectName: "stop-doctor"
            width: root.measure
            visible: root.active && root.plan.stop !== ""
            text: root.active ? root.plan.summary : ""
            color: root.card ? root.card.theme.attention : Commons.Color.urgent
        }

        VText {
            // "" when another line already says it: only one shows (D175)
            visible: text !== ""
            width: root.measure
            // in the body text's size, as every empty view says it (round 18)
            text: !root.editing && root.plan !== null && root.plan.text !== undefined ? root.plan.text : ""
        }

        // the last plan failed the check: one line and the rewrite; its reasons go to the agent, never here (D175)
        Column {
            id: failedBlock
            objectName: "plan-failed"
            readonly property var failed: !root.editing && root.plan !== null ? root.plan.failed : null
            visible: failed !== null
            width: column.width
            spacing: Zoom.px(parent, Style.spacing.xs)
            // the sentence and its link as every such line reads: " · " between them (round 18)
            VLinkedLine {
                width: root.measure
                text: failedBlock.failed !== null ? failedBlock.failed.text : ""
                color: root.host ? root.host.attention : Commons.Color.urgent
                link: failedBlock.failed !== null ? failedBlock.failed.link : ""
                linkEnabled: root.plan !== null && root.plan.coach.enabled
                onClicked: root.host.coach(false, "", true)
            }
            VText {
                width: root.measure
                visible: text !== ""
                text: failedBlock.failed !== null ? failedBlock.failed.passed : ""
                dim: true
            }
        }

        // the plan (D352): the days, and the reading column beside them or, in one column, under them
        Item {
            id: planBody
            objectName: "plan-body"
            visible: root.active
            // painted once its rows are measured, so it never shows a moment in the other number of columns
            opacity: root.rowsMeasured ? 1 : 0
            width: column.width
            height: root.active ? root.bodyHeight + root.agentTop : 0

            // across the plan under the setup and its notices, so the setup reads as the plan's header (the owner,
            // 2026-11-17: the color and weight of the columns' rule)
            // the plan's whole width, in either layout (the owner, 2026-11-19: it ended short of the right edge)
            Rule {
                objectName: "plan-setup-rule"
                visible: root.bodyHeight > 0
                y: -Math.round(column.spacing / 2)
                width: planBody.width
                height: 1
            }
            SectionLabel {
                id: agentLabel
                objectName: "plan-agent-label"
                visible: root.agentTop > 0
                text: "Written by your agent"
            }
            DaysBlock {
                id: days
                y: root.agentTop
                colWidth: root.daysWidth
            }
            // the gutter's rule, from the days' top to the foot of the taller column (round 36)
            Rule {
                visible: root.twoColumns
                x: root.leftWidth + Math.round(root.gutter / 2)
                y: root.agentTop
                width: 1
                height: Math.max(root.bodyHeight, root.readingY + root.readingShown)
            }
            // one column: a faint rule between the days and the rest (round 36), the column's whole width as the days'
            Rule {
                objectName: "plan-rest-rule"
                visible: !root.twoColumns && root.readingTall > 0 && days.height > 0
                y: root.agentTop + days.height + Math.round(root.sectionGap / 2)
                width: root.oneWidth
                height: 1
            }
            VScroll {
                id: reading
                objectName: root.twoColumns ? "plan-right" : "plan-rest"
                x: root.twoColumns ? root.leftWidth + root.gutter : 0
                y: root.agentTop + root.readingY
                width: root.readingWidth
                height: root.readingShown
                contentHeight: root.readingTall
                // the wheel and a touchpad only, through VScroll's own handler: at its ends they go on to the days
                interactive: false
                chainedTo: root
                Sections {
                    id: secs
                    width: root.readingWidth
                }
            }
        }
    }
}
