import QtQuick

// A QR code as the engine draws it (qr.py's runs): dark on light in either theme, its quiet zone in it, each module
// whole pixels, as large as `room` leaves it up to `most` a module. Liftosaur's and HeavySet's panels paint theirs here.
Rectangle {
    id: root

    // the engine's code, {modules, runs}, or null for none
    property var code: null
    // the most pixels a module may take, and the width there is for the whole code
    property real most: 3
    property real room: 0
    readonly property int modules: root.code !== null ? root.code.modules : 0
    readonly property int cell: root.modules > 0 ? Math.max(2, Math.min(Math.floor(root.most), Math.floor(root.room / root.modules))) : 0

    width: root.modules * root.cell
    height: root.width
    color: "#ffffff"

    onCodeChanged: canvas.requestPaint()

    Canvas {
        id: canvas
        anchors.fill: parent
        onWidthChanged: canvas.requestPaint()
        onPaint: {
            const ctx = canvas.getContext("2d");
            ctx.fillStyle = "#ffffff";
            ctx.fillRect(0, 0, canvas.width, canvas.height);
            if (root.code === null)
                return;
            ctx.fillStyle = "#000000";
            const cell = root.cell;
            for (const run of root.code.runs)
                ctx.fillRect(run[0] * cell, run[1] * cell, run[2] * cell, cell);
        }
    }
}
