import QtQuick
import qs.Commons
import qs.Commons as Commons
import "zoom.js" as Zoom

// What a control just did, beside it (round 18), as every notice looks (round 78): a box in the accent, its first
// sentence bold, the way on after it ("Open folder ›"), and ×. It takes no room until it has something to say, and it
// stays until ×, its way on, or the next thing reported in its place.
VNotice {
    id: root

    // the window's last result when it is this control's: `view` and `slot` name the place (round 18)
    property var host: null
    property string view: ""
    property string slot: ""
    readonly property var mine: root.host !== null && root.host.result !== null && root.host.result.view === root.view && root.host.result.slot === root.slot ? root.host.result : null

    text: root.mine ? root.mine.text : ""
    good: root.mine ? root.mine.good : true
    link: root.mine ? root.mine.link : ""
    lead: root.mine ? root.mine.lead || "" : ""
    path: root.mine ? root.mine.path || "" : ""
    attention: root.host ? root.host.attention : Commons.Color.urgent
    room: Zoom.px(parent, Style.space(400))
    onClosed: root.host.clearResult(root.view, root.slot)
    onFollowed: root.host.followResult()
}
