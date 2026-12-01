import QtQuick
import qs.Commons
import qs.Commons as Commons
import "zoom.js" as Zoom

// Every window view's scroller (D148): a wheel notch moves three of Omarchy's launcher rows, and
// quick notches add up; a touchpad swipe moves as far as the fingers do.
Flickable {
    id: root

    // Omarchy's launcher moves three 50 px rows per notch (Menu.qml); Markets about three of its rows
    readonly property real notchStep: Zoom.px(parent, Style.space(150))
    // Omarchy's touchpad scroll_factor (0.4) shrinks a swipe's pixels; this gives them back
    readonly property real swipeGain: 2.5
    // room under the last line, so it clears the "Definitions ›" footer when scrolled to the end (D173)
    readonly property real endPadding: Zoom.px(parent, Style.space(48))
    readonly property real maxY: Math.max(root.originY, root.originY + root.contentHeight + root.bottomMargin - root.height)
    // what a view keeps fixed at its top (Definitions' Back bar): the top fade starts under it
    property real topInset: 0
    // a scroller inside a view (Plan's reading column, D352): with nothing to scroll, or at its end, the wheel goes on
    // to that view. Handed over here: a wheel event this handler leaves is not delivered to the view's own
    property Item chainedTo: null
    // every paragraph stops here: about 86 characters of body text a line, and a section's smaller lines
    // wrap at the same width (round 18)
    readonly property real measure: Math.min(root.width, Math.ceil(measureText.advanceWidth))
    property real wheelRemainder: 0

    // content that fits never scrolls just to show blank room under it (round 26): the room shrinks to what is left
    bottomMargin: root.contentHeight <= root.height ? Math.min(root.endPadding, root.height - root.contentHeight) : root.endPadding

    // a line cut by the view's top or bottom edge fades out instead of being sliced (round 18); the shades
    // are the view's own children, not its content's, so they stay at its edges
    Rectangle {
        parent: root
        z: 3
        width: root.width
        height: Zoom.px(parent, Style.space(24))
        y: root.topInset
        visible: root.contentY > root.originY + 1
        gradient: Gradient {
            GradientStop {
                position: 0
                color: Commons.Color.background
            }
            GradientStop {
                position: 1
                color: "transparent"
            }
        }
    }
    Rectangle {
        parent: root
        z: 3
        y: root.height - height
        width: root.width
        height: Zoom.px(parent, Style.space(24))
        visible: root.contentY < root.maxY - 1
        gradient: Gradient {
            GradientStop {
                position: 0
                color: "transparent"
            }
            GradientStop {
                position: 1
                color: Commons.Color.background
            }
        }
    }

    // a TextMetrics, not a FontMetrics call: its width is read again once the font is set
    TextMetrics {
        id: measureText
        font.family: Style.font.family
        font.pixelSize: Zoom.px(root, Style.font.body)
        text: "n".repeat(86)
    }
    // one space of body text, read again once the font is set: what a line keeps either side of its " · " (D173)
    readonly property real wordSpace: spaceText.advanceWidth
    TextMetrics {
        id: spaceText
        font: measureText.font
        text: " "
    }
    boundsBehavior: Flickable.StopAtBounds
    flickableDirection: Flickable.VerticalFlick
    clip: true

    function clampY(y) {
        return Math.max(root.originY, Math.min(root.maxY, y));
    }

    // scrolls only as far as it takes to show the item the keyboard moved to (D186)
    function bringIntoView(item) {
        const top = item.mapToItem(root.contentItem, 0, 0).y;
        if (top < root.contentY)
            root.contentY = root.clampY(top);
        else if (top + item.height > root.contentY + root.height)
            root.contentY = root.clampY(top + item.height - root.height);
    }

    // a notch glides to its target; a notch during a glide adds to where it was going, never loses
    function notches(steps) {
        const from = glide.running ? glide.to : root.contentY;
        glide.stop();
        glide.to = root.clampY(from - steps * root.notchStep);
        glide.start();
    }

    function swipe(pixels) {
        glide.stop();
        root.contentY = root.clampY(root.contentY - pixels * root.swipeGain);
    }

    // a touchpad sends pixels in a scroll phase (begin, update, end); a wheel sends 120ths of a
    // notch with no phase. False when there is nothing to scroll, so the event goes on.
    function wheel(pixelY, angleY, phase) {
        const fits = root.contentHeight + root.bottomMargin <= root.height;
        if (root.chainedTo !== null && (fits || root.atEnd(phase !== Qt.NoScrollPhase ? pixelY : angleY)))
            return root.chainedTo.wheel(pixelY, angleY, phase);
        if (fits)
            return false;
        if (phase !== Qt.NoScrollPhase) {
            root.wheelRemainder = 0;
            if (pixelY !== 0)
                root.swipe(pixelY);
            return true;
        }
        if (angleY === 0)
            return false;
        // as Omarchy's Util.wheelSteps: one event is at most one notch (some mice send more than
        // 120), and a fine wheel's smaller deltas add up; turning back starts again
        const delta = Math.max(-120, Math.min(120, angleY));
        const total = (root.wheelRemainder * delta < 0 ? 0 : root.wheelRemainder) + delta;
        const steps = total < 0 ? Math.ceil(total / 120) : Math.floor(total / 120);
        root.wheelRemainder = total - steps * 120;
        if (steps !== 0)
            root.notches(steps);
        return true;
    }

    // already as far as it goes the way the wheel turns (a positive delta scrolls up), counting a glide's target
    function atEnd(delta) {
        const y = glide.running ? glide.to : root.contentY;
        if (delta > 0)
            return y <= root.originY + 0.5;
        return delta < 0 && y >= root.maxY - 0.5;
    }

    // a direct child of the Flickable, so it runs before Flickable's own 72 px wheel
    WheelHandler {
        target: null
        acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
        orientation: Qt.Vertical
        onWheel: event => {
            event.accepted = root.wheel(event.pixelDelta.y, event.angleDelta.y, event.phase);
        }
    }

    NumberAnimation {
        id: glide
        target: root
        property: "contentY"
        duration: 100
        easing.type: Easing.OutCubic
    }
}
