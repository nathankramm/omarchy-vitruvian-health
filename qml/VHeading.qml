import QtQuick
import qs.Commons
import "zoom.js" as Zoom

// A heading in the window, a section's or a day's: the theme's heading size, bold, one size for both (D196).
VText {
    font.pixelSize: Zoom.px(parent, Style.font.heading)
    font.bold: true
}
