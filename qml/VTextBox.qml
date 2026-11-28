import QtQuick
import qs.Commons
import qs.Commons as Commons
import "palette.js" as Palette
import "zoom.js" as Zoom

// A box for one line of text that may run long (Limits, a note, other equipment): it wraps and grows, so
// what was saved reads whole, never cut at the box's edge (round 18). It stays one line of text: Enter and
// a pasted break add none, Tab moves on, and it stops at the engine's length (U3).
Rectangle {
    id: root

    property alias text: edit.text
    property string placeholder: ""
    property int maxLength: 32767
    // the engine's colors where the theme's own fall short (D204)
    readonly property var paint: Palette.of(root)

    implicitWidth: Zoom.px(parent, Style.space(160))
    implicitHeight: Math.max(Zoom.px(parent, Style.spacing.controlHeight) + Zoom.px(parent, Style.spacing.inputPaddingY), edit.contentHeight + 2 * edit.y)
    radius: Style.cornerRadius
    color: "transparent"
    border.width: edit.activeFocus ? 2 : 1
    border.color: edit.activeFocus ? Commons.Color.accent : (root.paint ? root.paint.border : Style.normalBorderColor)

    FontMetrics {
        id: boxLine
        font: edit.font
    }

    TextEdit {
        id: edit
        x: Zoom.px(parent, Style.spacing.controlPaddingX)
        // one line sits in the middle of a one-line box, as VField's
        y: Math.round((Zoom.px(parent, Style.spacing.controlHeight) + Zoom.px(parent, Style.spacing.inputPaddingY) - boxLine.height) / 2)
        width: root.width - 2 * Zoom.px(parent, Style.spacing.controlPaddingX)
        wrapMode: TextEdit.Wrap
        textFormat: TextEdit.PlainText
        color: Commons.Color.foreground
        selectionColor: Commons.Color.accent
        font.family: Style.font.family
        font.pixelSize: Zoom.px(parent, Style.font.title)
        activeFocusOnTab: true
        Accessible.role: Accessible.EditableText
        // what a screen reader calls it (D176)
        Accessible.name: root.placeholder
        Keys.onReturnPressed: event => event.accepted = true
        Keys.onEnterPressed: event => event.accepted = true
        Keys.onTabPressed: event => {
            event.accepted = true;
            edit.nextItemInFocusChain(true).forceActiveFocus();
        }
        Keys.onBacktabPressed: event => {
            event.accepted = true;
            edit.nextItemInFocusChain(false).forceActiveFocus();
        }
        onTextChanged: {
            const one = edit.text.replace(/[\r\n\t]+/g, " ").slice(0, root.maxLength);
            if (one !== edit.text) {
                const at = Math.min(edit.cursorPosition, one.length);
                edit.text = one;
                edit.cursorPosition = at;
            }
        }
    }

    Text {
        x: edit.x
        y: edit.y + (boxLine.height - height) / 2
        width: edit.width
        visible: edit.text === "" && !edit.activeFocus
        text: root.placeholder
        textFormat: Text.PlainText
        elide: Text.ElideRight
        color: root.paint ? root.paint.hint : Commons.Color.foreground
        opacity: root.paint ? 1 : 0.45
        font.family: Style.font.family
        font.pixelSize: Zoom.px(parent, Style.font.title)
        Accessible.ignored: true
    }
}
