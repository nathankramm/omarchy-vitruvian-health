pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import qs.Ui
import qs.Commons
import qs.Commons as Commons

// The bar icon (D76) and its three layers (D63): hover = a read-only
// glance; left-click = the dropdown (KeyboardPanel, as Omarchy's own bar
// dropdowns); right-click = Omarchy's menu. The full window is a summon away.
BarWidget {
    id: root
    moduleName: "io.github.nathankramm.vitruvian"

    readonly property string pluginId: "io.github.nathankramm.vitruvian"
    readonly property var card: barEngine.card
    readonly property var face: root.card ? root.card.bar : null
    readonly property color foreground: root.bar ? root.bar.barForeground : Commons.Color.foreground
    // no card (the engine failed or its card was refused): the figure still draws, in
    // the attention color, and the hover card's status line says why (D61)
    readonly property bool failed: barEngine.error !== ""
    readonly property bool attention: root.failed || (root.face !== null && root.face.attention)
    readonly property color attentionColor: barEngine.attentionColor
    // the hover card's top line, and the glyph's screen reader name after "Vitruvian" (D176)
    readonly property string statusLine: root.failed ? barEngine.error : (root.card ? root.card.quick.status : "")

    implicitWidth: button.implicitWidth
    implicitHeight: button.implicitHeight

    Engine {
        id: barEngine
        dataPath: String(root.setting("dataPath", ""))
        units: String(root.setting("units", "auto"))
    }

    // `notice`: a refusal the window says beside Make a plan once it is up (round 27, F12: the menu's dropped it)
    function openWindow(view, notice, pick, noticeAt) {
        root.closeQuickView();
        root.close();
        var shell = root.bar ? root.bar.shell : null;
        if (shell && typeof shell.summon === "function")
            shell.summon(root.pluginId, JSON.stringify({
                "view": view,
                "dataPath": barEngine.dataPath,
                "units": barEngine.units,
                "notice": notice || "",
                "pick": pick === true,
                "noticeAt": noticeAt || ""
            }));
    }

    // ---- the dropdown: the widget is KeyboardPanel's owner (weather's shape) ----
    property bool dropdownOpen: false
    property bool popoutSwitchClosing: false
    readonly property bool opened: root.dropdownOpen

    function open() {
        root.closeQuickView();
        barEngine.refresh();
        root.dropdownOpen = true;
    }

    function close() {
        root.dropdownOpen = false;
    }

    function closeForPopoutSwitch() {
        root.popoutSwitchClosing = true;
        root.close();
        Qt.callLater(function () {
            root.popoutSwitchClosing = false;
        });
    }

    function toggle() {
        if (root.dropdownOpen)
            root.close();
        else
            root.open();
    }

    // "Log weight" from the menu: the dropdown with its weight box focused
    function openForWeight() {
        root.open();
        focusWeight.restart();
    }

    Timer {
        id: focusWeight
        interval: 120
        onTriggered: {
            if (dropPanel.loadedContent)
                dropPanel.loadedContent.focusWeight();
        }
    }

    KeyboardPanel {
        id: dropPanel
        anchorItem: button
        owner: root
        bar: root.bar
        open: root.dropdownOpen
        centerOnBar: false
        focusTarget: dropPanel.loadedContent
        contentWidth: dropPanel.fittedContentWidth(Style.space(360) + dropPanel.padding * 2)
        contentHeight: dropPanel.fittedContentHeight(dropPanel.loadedContentHeight)

        content: BarDropdown {
            engine: barEngine
            vitruvianTheme: root.card ? root.card.theme : null
            dropdown: root.card ? root.card.dropdown : null
            failure: barEngine.error
            attentionColor: root.attentionColor
            onOpenWindow: view => root.openWindow(view)
            onCloseMe: root.close()
        }
    }

    // ---- the right-click menu: Omarchy's own picker, rows from the card ----------
    function openMenu() {
        root.closeQuickView();
        root.close();
        var m = root.card ? root.card.menu : null;
        if (!m) {
            root.openWindow("");
            return;
        }
        var labels = [];
        for (let i = 0; i < m.items.length; i++)
            labels.push(m.items[i].label);
        menuProc.command = ["bash", "-lc", 'exec omarchy-menu-select "$@"', "bash", m.title].concat(labels);
        menuProc.running = true;
    }

    function menuChose(label) {
        var items = root.card ? root.card.menu.items : [];
        for (let i = 0; i < items.length; i++) {
            if (items[i].label === label)
                return root.menuAction(items[i].id);
        }
    }

    function menuAction(id) {
        var views = {
            "setup": "onboarding",
            "checkin": "checkin",
            "add": "add",
            "details": "details",
            "open": ""
        };
        if (id in views)
            root.openWindow(views[id]);
        else if (id === "log_weight")
            root.openForWeight();
        else if (id === "coach")
            root.coachFromMenu();
        else if (id === "ask")
            root.askFromMenu();
        else if (id === "folder")
            root.openFolder();
    }

    // Make a plan (D122): with no saved setup, the window opens on Your setup (D124); a
    // refusal opens the Plan tab, which says why
    function coachFromMenu() {
        barEngine.run(["coach"], function (result, code) {
            if (result && result.ok)
                barEngine.startJob("coach");
            else if (result && (result.setup || result.details))
                root.openWindow(result.setup ? "setup" : "details");
            else
                root.openWindow("plan", result ? result.error : "Vitruvian could not ask your agent for a plan. Try again.", result !== null && result.pick !== undefined);
        });
    }

    // Ask your agent (D524): one click opens the default agent on the ask brief; a refusal opens the window, which
    // says why under its header
    function askFromMenu() {
        barEngine.run(["ask"], function (result, code) {
            if (result && result.ok)
                return;
            root.openWindow("", result ? result.error : "Vitruvian could not open your agent. Try again.", result !== null && result.pick !== undefined, "header");
        });
    }

    function openFolder() {
        barEngine.run(["open-folder"], function (result, code) {
            if (result && result.exists)
                Quickshell.execDetached(["xdg-open", result.path]);
            else
                root.openWindow("records");
        });
    }

    Process {
        id: menuProc
        stdout: StdioCollector {
            id: menuOut
        }
        onExited: (exitCode, exitStatus) => {
            if (exitCode === 0)
                root.menuChose(menuOut.text.trim());
        }
    }

    // the right-click menu closed with nothing chosen, as Escape does in it (round 65, K1): it is Omarchy's own panel,
    // which a plugin may not hide itself, so the shell's own IPC hides it; its picker then ends and menuProc with it
    function closeMenu() {
        if (menuProc.running)
            menuCloser.running = true;
    }

    Process {
        id: menuCloser
        command: ["bash", "-lc", "exec omarchy-shell -q shell hide omarchy.menu"]
    }

    // ---- the hover glance: open after 250 ms, close 300 ms after leaving; never
    // over the dropdown
    readonly property bool hoverWanted: button.tooltipHovered === true || quickPopup.containsMouse

    onHoverWantedChanged: {
        if (root.hoverWanted) {
            closeTimer.stop();
            if (!quickPopup.open && !root.dropdownOpen)
                openTimer.restart();
        } else {
            openTimer.stop();
            if (quickPopup.open)
                closeTimer.restart();
        }
    }

    onDropdownOpenChanged: {
        if (root.dropdownOpen)
            root.closeQuickView();
    }

    function closeQuickView() {
        openTimer.stop();
        closeTimer.stop();
        quickPopup.open = false;
    }

    Timer {
        id: openTimer
        interval: 250
        onTriggered: {
            if (root.hoverWanted && !root.dropdownOpen) {
                barEngine.refresh();
                quickPopup.open = true;
            }
        }
    }

    Timer {
        id: closeTimer
        interval: 300
        onTriggered: {
            if (!root.hoverWanted)
                root.closeQuickView();
        }
    }

    Connections {
        target: root.bar
        ignoreUnknownSignals: true
        function onActivePopoutChanged() {
            var active = root.bar ? root.bar.activePopout : null;
            if (quickPopup.open && active && active !== quickPopup.coordinatorKey)
                root.closeQuickView();
        }
    }

    PopupCard {
        id: quickPopup
        anchorItem: button
        bar: root.bar
        triggerMode: "hover"
        contentWidth: quickPopup.fittedContentWidth(quickView.width + quickPopup.padding * 2 + Border.left(quickPopup.borderSpec) + Border.right(quickPopup.borderSpec))
        contentHeight: quickPopup.fittedContentHeight(quickView.implicitHeight)

        QuickView {
            id: quickView
            quick: root.failed ? null : (root.card ? root.card.quick : null)
            status: root.statusLine
            attention: root.attention ? String(root.attentionColor) : ""
        }
    }

    // anything running (an import, an Add, a plan; round 26): the glyph pulses slowly; it stays still when animations
    // are off (D76)
    readonly property bool pulsing: !root.failed && root.face !== null && root.face.spinning && Style.duration(1200) > 0
    property real pulse: 1

    SequentialAnimation on pulse {
        running: root.pulsing
        loops: Animation.Infinite
        NumberAnimation {
            to: 0.35
            duration: Style.duration(1200)
        }
        NumberAnimation {
            to: 1
            duration: Style.duration(1200)
        }
        onRunningChanged: {
            if (!running)
                root.pulse = 1;
        }
    }

    // md-human (nf-md-human, U+F02E6) on the stock glyph path, so it is sized and centered
    // like every Nerd Font icon on the bar (D76); the pulse fades the glyph, not the button
    BarIconButton {
        id: button
        anchors.fill: parent
        bar: root.bar
        active: root.dropdownOpen
        useActiveColor: false
        tooltipText: ""
        text: String.fromCodePoint(0xf02e6)
        Accessible.role: Accessible.Button
        Accessible.name: root.statusLine !== "" ? "Vitruvian, " + root.statusLine : "Vitruvian"
        foreground: Qt.alpha(root.attention ? root.attentionColor : root.foreground, root.pulse)
        onPressed: function (b) {
            if (b === Qt.LeftButton)
                root.toggle();
            else if (b === Qt.RightButton)
                root.openMenu();
        }
    }

    // ---- screenshot aids (round 64, item 4a; Worldpoint's shape): `omarchy-shell io.github.nathankramm.vitruvian
    // <function>`. Each opens one page as a click would: none presses an action, starts a job or writes a file.
    // tools/live_shots.sh calls them; the person runs it, never a test or a round
    IpcHandler {
        target: "io.github.nathankramm.vitruvian"

        // the hover card, as the pointer over the figure opens it
        function open(): void {
            root.closeAll();
            barEngine.refresh();
            quickPopup.open = true;
        }
        function close(): void {
            root.closeAll();
        }
        function hover(): void {
            open();
        }
        // left-click
        function dropdown(): void {
            root.closeAll();
            root.open();
        }
        // right-click: Omarchy's own menu; picking nothing does nothing
        function menu(): void {
            root.closeAll();
            root.openMenu();
        }
        // the menu closed with nothing chosen; status says when it is gone (round 65, K1)
        function closeMenu(): void {
            root.closeMenu();
        }
        // the window's pages, each as its tab, link or menu row opens it
        function body(): void {
            root.openWindow("body");
        }
        function health(): void {
            root.openWindow("health");
        }
        function plan(): void {
            root.openWindow("plan");
        }
        function setup(): void {
            root.openWindow("setup");
        }
        function records(): void {
            root.openWindow("records");
        }
        function add(): void {
            root.openWindow("add");
        }
        function definitions(): void {
            root.openWindow("reference");
        }
        function checkin(): void {
            root.openWindow("checkin");
        }
        function onboarding(): void {
            root.openWindow("onboarding");
        }
        function details(): void {
            root.openWindow("details");
        }
        // one JSON line, never a value of the record: is the card there, how many times it was read, what is open
        function status(): string {
            return JSON.stringify({
                "plugin": root.pluginId,
                "schema": root.card ? root.card.schema : 0,
                "card": root.card !== null,
                "card_runs": barEngine.cardRuns,
                "error": barEngine.error !== "",
                "sample": root.card !== null && root.card.sample === true,
                "hover": quickPopup.open,
                "dropdown": root.dropdownOpen,
                "menu": menuProc.running,
                "rect": root.popupRect(),
                "screen": root.screenName()
            });
        }
    }

    // the open popup's rectangle on its screen, [x, y, width, height], for a picture cropped to it (round 65, K2): the
    // hover card where its anchor puts it from the bar's corner, the dropdown's card where its full-screen panel draws
    // it; [] with neither open
    function popupRect() {
        if (quickPopup.open) {
            const pos = root.bar ? root.bar.position : "top";
            const x0 = pos === "right" ? quickPopup.screenW - quickPopup.barThickness : 0;
            const y0 = pos === "bottom" ? quickPopup.screenH - quickPopup.barThickness : 0;
            return [x0 + quickPopup.anchor.rect.x, y0 + quickPopup.anchor.rect.y, quickPopup.implicitWidth, quickPopup.implicitHeight].map(Math.round);
        }
        if (root.dropdownOpen) {
            const r = dropPanel.cardTarget;
            return [r.x, r.y, r.width, r.height].map(Math.round);
        }
        return [];
    }

    // the screen the bar is on, by name, for tools/live_shots.sh to place `popupRect` (round 65, K2)
    function screenName() {
        const w = button.QsWindow.window;
        return w && w.screen ? w.screen.name : "";
    }

    // the hover card, the dropdown, the menu and the window, all closed: what each screenshot aid starts from
    function closeAll() {
        root.closeMenu();
        root.closeQuickView();
        root.close();
        var shell = root.bar ? root.bar.shell : null;
        if (shell && typeof shell.hide === "function")
            shell.hide(root.pluginId);
    }

    // on a theme that paints the attention color as its text (a gray theme), a dot under the figure says it too
    // (round 37, R30-F-5)
    Rectangle {
        visible: root.attention && root.card !== null && root.card.theme.attention_cue === true
        anchors.horizontalCenter: button.horizontalCenter
        anchors.bottom: button.bottom
        width: Style.space(4)
        height: width
        radius: width / 2
        color: root.attentionColor
    }
}
