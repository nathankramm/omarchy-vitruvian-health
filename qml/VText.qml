pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons
import "zoom.js" as Zoom
import "palette.js" as Palette

// Plain text in the theme font; never markup, whatever the engine prints. A range's word joiner (D185)
// falls to a second font with a taller line: such a line keeps the theme font's height (D187), and its
// baseline is moved back up to the theme font's, so a row with a range sits on one baseline (round 18).
Text {
    id: root

    property bool dim: false
    readonly property bool joined: root.text.indexOf("⁠") >= 0
    // how far the joiner's font pushes the first baseline down; 0 without a joiner
    readonly property real joinerDrop: root.joined && probe.item ? Math.max(0, probe.item.baselineOffset - themeLine.ascent) : 0

    textFormat: Text.PlainText
    lineHeightMode: root.joined ? Text.FixedHeight : Text.ProportionalHeight
    lineHeight: root.joined ? Math.ceil(themeLine.height) : 1
    topPadding: -root.joinerDrop
    bottomPadding: root.joinerDrop
    color: Commons.Color.foreground
    opacity: dim ? 0.7 : 1
    font.family: Style.font.family
    // a line in the attention color, on a theme that paints it as its text, is set in bold too (round 37, R30-F-5)
    font.bold: !Qt.colorEqual(root.color, Commons.Color.foreground) && Palette.cue(root, root.color)
    font.pixelSize: Zoom.px(parent, Style.font.body)
    wrapMode: Text.WordWrap
    renderType: Text.NativeRendering

    FontMetrics {
        id: themeLine
        font: root.font
    }

    // the joiner alone, in this font: its baseline is the joined line's
    Loader {
        id: probe
        active: root.joined
        sourceComponent: Text {
            visible: false
            text: "⁠"
            textFormat: Text.PlainText
            font: root.font
            lineHeightMode: Text.FixedHeight
            lineHeight: Math.ceil(themeLine.height)
            renderType: Text.NativeRendering
        }
    }
}
