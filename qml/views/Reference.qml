pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons
import ".."
import "../zoom.js" as Zoom

// Definitions (D135): read-only, every string the engine's (built from data/dictionary.json
// and data/sources.json). Each metric is one line until clicked; one entry is open at a time, and a
// metric's name in Body or Health opens here at its entry (D149). Back returns to where you were, and stays
// above the list however far it scrolls; Esc does the same as Back (D187).
// Prose wraps at the view's one measure, about 86 characters a line, an entry's fields and a term's
// sources too, so a section wraps at one width (round 18, amends D150's 70); an open entry is indented
// under its line, and nothing empty takes a line.
VScroll {
    id: root

    // this view wraps down to 420 px at 100%: a narrow window keeps the zoom saved here up to 150% (round 35, M16)
    readonly property real fitWidth: 420
    property var host: null
    readonly property var card: root.host ? root.host.card : null
    readonly property var ref: root.card ? root.card.reference : null
    readonly property real labelWidth: Zoom.px(parent, Style.space(100))
    // an open entry sits under its line (D150)
    readonly property real indent: Zoom.px(parent, Style.spacing.lg)
    // the open entry's metric id; "" when every entry is one line
    property string openId: root.host ? root.host.referenceMetric : ""

    function named(item, name) {
        if (item.objectName === name)
            return item;
        for (let i = 0; i < item.children.length; i++) {
            const found = root.named(item.children[i], name);
            if (found)
                return found;
        }
        return null;
    }

    focus: true
    topInset: backBar.height
    Keys.onEscapePressed: root.host.closeReference()

    // tools/reference-bench.sh finds an open entry by this too
    function entry(item, id) {
        return root.named(item, "entry-" + id);
    }

    // a group a link named: its title at the top (D186)
    function revealGroup() {
        const item = root.host.referenceGroup !== "" ? root.named(column, "group-" + root.host.referenceGroup) : null;
        if (item)
            root.contentY = root.clampY(item.mapToItem(column, 0, 0).y);
    }

    // scrolls the open entry into view: its line at the top when it starts above or ends below
    function reveal() {
        const item = root.openId !== "" ? root.entry(column, root.openId) : null;
        if (!item)
            return;
        const top = item.mapToItem(column, 0, 0).y;
        if (top < root.contentY || top + item.height > root.contentY + root.height - backBar.height)
            root.contentY = root.clampY(top);
    }

    function toggle(id) {
        root.openId = root.openId === id ? "" : id;
        Qt.callLater(root.reveal);
    }

    Component.onCompleted: {
        root.forceActiveFocus();
        Qt.callLater(root.reveal);
        Qt.callLater(root.revealGroup);
    }

    contentHeight: column.y + column.implicitHeight

    // ‹ Back and the title, fixed above the list: it rides at the view's top as the list scrolls under it (D187)
    Rectangle {
        id: backBar
        objectName: "reference-back-bar"
        y: root.contentY
        z: 2
        width: root.width
        height: backRow.implicitHeight + Zoom.px(parent, Style.spacing.lg)
        color: Commons.Color.background

        Row {
            id: backRow
            spacing: Zoom.px(parent, Style.spacing.lg)
            VButton {
                objectName: "reference-back"
                anchors.verticalCenter: parent.verticalCenter
                text: "‹ Back"
                onClicked: root.host.closeReference()
            }
            VHeading {
                anchors.verticalCenter: parent.verticalCenter
                text: root.ref ? root.ref.title : ""
            }
        }
    }

    Column {
        id: column
        y: backBar.height
        width: root.width
        spacing: Zoom.px(parent, Style.spacing.lg)

        VText {
            width: root.measure
            text: root.ref ? root.ref.intro : ""
            dim: true
        }

        // how the window works, one paragraph: the zoom keys (round 32), and the Plan tab's rows, which offer "Don't
        // have this" on hover and focus only, so it is said once here (round 36)
        Column {
            width: root.measure
            spacing: Zoom.px(parent, Style.spacing.xs)

            VText {
                objectName: "reference-keys"
                width: parent.width
                text: root.ref ? root.ref.keys : ""
                dim: true
            }

            VText {
                objectName: "reference-rows"
                width: parent.width
                text: root.ref ? root.ref.rows : ""
                dim: true
            }
        }

        Repeater {
            model: root.ref ? root.ref.groups : []
            delegate: Column {
                id: group
                required property var modelData
                objectName: "group-" + group.modelData.id
                width: column.width
                spacing: Zoom.px(parent, Style.spacing.md)

                VText {
                    text: group.modelData.title
                    font.pixelSize: Zoom.px(parent, Style.font.title)
                    font.bold: true
                }

                // said once for the group, not on each entry (D175)
                VText {
                    visible: group.modelData.note !== ""
                    width: root.measure
                    text: group.modelData.note
                    dim: true
                }

                Repeater {
                    model: group.modelData.rows
                    delegate: Column {
                        id: metric
                        required property var modelData
                        readonly property bool open: root.openId === metric.modelData.id
                        objectName: "entry-" + metric.modelData.id
                        width: column.width
                        spacing: Zoom.px(parent, Style.spacing.xs)
                        bottomPadding: metric.open ? Zoom.px(parent, Style.spacing.lg) : 0

                        VLink {
                            width: column.width
                            text: metric.open ? metric.modelData.line_open : metric.modelData.line
                            font.bold: metric.open
                            onClicked: root.toggle(metric.modelData.id)
                        }
                        // the full entry, built only while it is open
                        Loader {
                            x: root.indent
                            active: metric.open
                            visible: metric.open
                            sourceComponent: Column {
                                width: column.width - root.indent
                                spacing: Zoom.px(parent, Style.spacing.xs)
                                // each field of the entry, a lab's role or a daily metric's direction and its citations last (D163, D164)
                                Repeater {
                                    model: [["What", metric.modelData.what], ["Why", metric.modelData.why], ["Ideal", metric.modelData.ideal], ["Source", metric.modelData.source], ["Measure", metric.modelData.measure], ["Units", metric.modelData.units], ["Comes from", metric.modelData.comes_from], ["Role", metric.modelData.role], ["Direction", metric.modelData.direction], ["Evidence", metric.modelData.evidence]].map(pair => ({
                                                "name": pair[0],
                                                "text": pair[1]
                                            }))
                                    delegate: Row {
                                        id: field
                                        required property var modelData
                                        visible: field.modelData.text !== ""
                                        spacing: Zoom.px(parent, Style.spacing.md)
                                        VText {
                                            width: root.labelWidth
                                            text: field.modelData.name
                                            dim: true
                                        }
                                        // its right edge is the measure's, as every line of the section; a list
                                        // of citations breaks only between them (round 20)
                                        VPieces {
                                            width: root.measure - root.indent - root.labelWidth - Zoom.px(parent, Style.spacing.md)
                                            text: field.modelData.text
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }

        // a word a plan uses that no metric defines, with its sources (Q49)
        Column {
            width: column.width
            spacing: Zoom.px(parent, Style.spacing.md)
            VText {
                text: root.ref ? root.ref.terms.title : ""
                font.pixelSize: Zoom.px(parent, Style.font.title)
                font.bold: true
            }
            Repeater {
                model: root.ref ? root.ref.terms.rows : []
                delegate: Column {
                    id: term
                    required property var modelData
                    width: column.width
                    spacing: Zoom.px(parent, Style.spacing.xs)
                    VText {
                        width: root.measure
                        text: term.modelData.text
                    }
                    // a term with no source takes no line (round 18); its citations break only between them (round 20)
                    VPieces {
                        width: root.measure
                        text: term.modelData.evidence
                        dim: true
                    }
                }
            }
        }
    }
}
