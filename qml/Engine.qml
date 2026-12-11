pragma ComponentBehavior: Bound
import QtQuick
import Quickshell.Io
import qs.Commons as Commons

// Runs bin/vitruvian: the card on start, every 30 min and when the data folder
// changes; verbs on request, each followed by a fresh card; every 30 s while a
// job waits for its result (D112), whose own files are watched. Paints nothing.
Item {
    id: root

    property string dataPath: ""
    property string units: "auto"
    // the job this engine started: "agent_test", "add", "import" or "coach" (the card's
    // `waiting` keys); "" when none
    property string job: ""
    // when the current wait began (ms); 0 = none
    property real waitSince: 0
    // a wait learns its result from the files the job writes, which are watched; the card every 30 s besides is for
    // what no file says: a terminal closed (a run is gone a minute on, runs.GONE_SECONDS), a stopped import, the
    // minutes the status line shows. Every 2 s, as until round 37 (R27-F13), cost half a second of a core each time
    // for each engine, the bar's and the window's. Every wait the card names ends on its own, in 2 hours at most
    property int slowEvery: 30 * 1000
    // the card names a job still waiting for its result (any engine's, D112)
    function anyWaiting(card) {
        const w = card && card.waiting ? card.waiting : null;
        return w !== null && (w.agent_test || w.add || w.import || w.coach);
    }
    // the job's own result showed up in the card
    signal jobDone(string kind)
    property var card: null
    property string error: ""
    property bool again: false
    // how many cards this engine has read: an idle window and bar read none (round 40, H4: a read that touched a
    // watched file asked for the next, once a second)
    property int cardRuns: 0
    // the number of the card read in flight, of the one shown, and of the last one started before the job was asked
    // for: a card started before a job knows nothing of it, so it never ends it (round 40, M16: the old plan's "ready"
    // line showed as a rewrite began). Numbers, not times: both can fall in one millisecond
    property int cardStarted: 0
    property int cardFrom: 0
    property int jobSince: 0
    // verbs in flight, and whether a card or a verb is running or a card is due on a timer: tools/journey-bench.sh
    // waits until it is false before a journey reads the window, so a busy machine never fails a journey a quiet one
    // passes (round 52)
    property int verbsRunning: 0
    readonly property bool busy: cardProc.running || root.again || root.verbsRunning > 0 || settle.running || debounce.running || latest.running || themeSettle.running

    readonly property string binPath: root.localPath("../bin/vitruvian")
    readonly property string folder: root.card ? root.card.folder : ""
    // notifies only when the folder appears or goes, so the watches are not remade on every card
    readonly property bool folderExists: root.card !== null && root.card.exists === true
    // the theme's attention yellow, from the card or, when there is none, the
    // data-free `theme` verb (D68); urgent only until either has answered
    property string attention: ""
    readonly property color attentionColor: root.card ? root.card.theme.attention : (root.attention !== "" ? root.attention : Commons.Color.urgent)

    function localPath(relative) {
        var u = Qt.resolvedUrl(relative).toString();
        return decodeURIComponent(u.startsWith("file://") ? u.slice(7) : u);
    }

    // bash runs the engine's script: a home mounted noexec, or a copy that lost the exec bit, left the window blank
    // with no word (round 33, F-5). The command line names the verb only: its arguments (typed text, values, a file's
    // path) ride in the run's environment, which only its owner can read, never on a command line any user on the
    // machine can (round 37, R24-E8)
    function argv(verbArgs) {
        var a = ["/usr/bin/bash", root.binPath, "--units", root.units];
        if (root.dataPath !== "")
            a = a.concat(["--data", root.dataPath]);
        return verbArgs.length > 1 ? a.concat([verbArgs[0], "--args-env"]) : a.concat(verbArgs);
    }

    function environment(verbArgs) {
        return verbArgs.length > 1 ? {
            "VITRUVIAN_ARGS": JSON.stringify(verbArgs.slice(1))
        } : {};
    }

    // a run of its own that outlives the window (round 36, H1), as private as any other
    function detached(verbArgs) {
        return {
            "command": root.argv(verbArgs),
            "environment": root.environment(verbArgs)
        };
    }

    // the card schema this QML paints (docs/card-contract.md)
    readonly property int schema: 108

    // "" when the card is good; otherwise what to tell the user: its kind and where its log is, and a restart only
    // where one fixes it (round 26, review #20). A failure the engine caught says it in its own words
    function rejection(exitCode, parsed) {
        if (parsed && parsed.failure)
            return parsed.error;
        if (exitCode === 127)
            return "Vitruvian needs Python 3 at /usr/bin/python3, and it isn't there.";
        if (exitCode !== 0)
            return "Vitruvian's engine stopped before it answered. The details are in the shell's log (quickshell log -p /usr/share/omarchy/shell).";
        if (!parsed)
            return "Vitruvian's engine gave no answer. The details are in the shell's log (quickshell log -p /usr/share/omarchy/shell).";
        if (parsed.schema !== root.schema)
            return "Vitruvian was updated. Run \"omarchy restart shell\" to finish.";
        return "";
    }

    // the facts behind a refusal, for the log only
    function refusalFacts(exitCode, parsed, stderrText) {
        const schema = parsed ? "card schema " + parsed.schema + ", this window paints " + root.schema : "no card";
        return "exit " + exitCode + ", " + schema + ": " + String(stderrText || "").trim();
    }

    function refresh() {
        if (cardProc.running) {
            root.again = true;
            return;
        }
        cardProc.command = root.argv(["card"]);
        root.cardRuns += 1;
        root.cardStarted = root.cardRuns;
        cardProc.running = true;
    }

    // done(result, exitCode); result is the verb's JSON or null
    // wait for `kind`'s own result: the card at each file the job writes, and every 30 s, until it is no longer waiting
    function startJob(kind) {
        root.job = kind;
        root.jobSince = root.cardRuns;
        root.waitSince = Date.now();
        root.refresh();
    }

    // a job this engine did not start (the window's Add, seen from the bar) is waited on too.
    // Read the new card itself: a binding on it may not have updated yet in this handler
    // (live, 2026-10-31: the bar never started waiting).
    onCardChanged: {
        if (root.job !== "" && root.cardFrom > root.jobSince && root.card && root.card.waiting && root.card.waiting[root.job] === false) {
            const kind = root.job;
            root.job = "";
            root.jobDone(kind);
        }
        if (root.job === "" && !root.anyWaiting(root.card))
            root.waitSince = 0;
        else if (root.waitSince === 0)
            root.waitSince = Date.now();
    }

    // a verb runs behind a shell that waits for it: closing the window kills only that shell, so a save it started
    // still ends (round 36, H1: Omarchy unloads the window as it hides, and Quickshell kills what it started)
    function run(verbArgs, done) {
        var job = jobComponent.createObject(root, {
            "command": ["/usr/bin/bash", "-c", "\"$@\" & wait $!", "vitruvian"].concat(root.argv(verbArgs)),
            "environment": root.environment(verbArgs),
            "done": done
        });
        root.verbsRunning += 1;
        job.running = true;
    }

    onDataPathChanged: settle.restart()
    onUnitsChanged: settle.restart()
    Component.onCompleted: {
        settle.restart();
        root.readTheme();
    }

    // what the `theme` verb says to watch (D77)
    property string themeColorsPath: ""
    property string themeGenerationPath: ""

    // the attention color again, and a fresh card (run() refreshes it), whose
    // theme.attention is what the bar paints
    function readTheme() {
        root.run(["theme"], function (result, code) {
            if (!result || !result.ok)
                return;
            root.attention = result.attention;
            root.themeColorsPath = result.watch.colors;
            root.themeGenerationPath = result.watch.generation;
        });
    }

    // a theme switch replaces the whole theme folder, which ends a watch inside it,
    // so theme.generation (written after the switch, beside the folder) catches
    // switches and colors.toml catches an edit in place (D77)
    FileView {
        path: root.themeColorsPath
        watchChanges: true
        printErrors: false
        onFileChanged: themeSettle.restart()
    }

    FileView {
        path: root.themeGenerationPath
        watchChanges: true
        printErrors: false
        onFileChanged: themeSettle.restart()
    }

    Timer {
        id: themeSettle
        interval: 400
        onTriggered: root.readTheme()
    }

    // the widget's settings arrive a moment after its defaults
    Timer {
        id: settle
        interval: 200
        onTriggered: root.refresh()
    }

    Process {
        id: cardProc
        stdout: StdioCollector {
            id: cardOut
        }
        stderr: StdioCollector {
            id: cardErr
        }
        onExited: (exitCode, exitStatus) => {
            var parsed = null;
            try {
                parsed = JSON.parse(cardOut.text);
            } catch (e) {
                parsed = null;
            }
            const why = root.rejection(exitCode, parsed);
            if (why === "") {
                root.cardFrom = root.cardStarted;
                root.card = parsed;
                root.error = "";
            } else {
                // the reason, not a generic line: it names which check failed (D60)
                root.error = why;
                console.warn("vitruvian: card refused: " + root.refusalFacts(exitCode, parsed, cardErr.text));
            }
            if (root.again) {
                root.again = false;
                root.refresh();
            }
        }
    }

    Component {
        id: jobComponent
        Process {
            id: job
            property var done: null
            stdout: StdioCollector {
                id: jobOut
            }
            onExited: (exitCode, exitStatus) => {
                root.verbsRunning -= 1;
                var result = null;
                try {
                    result = JSON.parse(jobOut.text);
                } catch (e) {
                    result = null;
                }
                if (job.done)
                    job.done(result, exitCode);
                root.refresh();
                job.destroy();
            }
        }
    }

    // A FileView sees its own file only (the 2026-10-31 functional test, D113): the record,
    // and the files a job writes when it starts, so an engine that did not start the job
    // (the bar, while the window adds) starts waiting too.
    Repeater {
        // a watch ends with its folder (Delete everything, a rebuilt sample): the watches are
        // made again when the folder exists again (live, 2026-10-31)
        model: root.folder !== "" && root.folderExists ? ["index.jsonl", "request.json", "agent-test.json", "status.json", "plan-check.json", "proposal-check.json", "checkin-draft.json"] : []
        delegate: Item {
            id: watched
            required property string modelData
            FileView {
                path: root.folder + "/" + watched.modelData
                watchChanges: true
                printErrors: false
                onFileChanged: root.changed()
            }
        }
    }

    // a file a job writes over and over (an import's status, every 2,000 lines) is read 400 ms after it goes quiet,
    // and at the latest 2 s after its first change, so a running import's share still moves
    Timer {
        id: debounce
        interval: 400
        onTriggered: root.settled()
    }
    Timer {
        id: latest
        interval: 2000
        onTriggered: root.settled()
    }

    function changed() {
        debounce.restart();
        if (!latest.running)
            latest.start();
    }

    function settled() {
        debounce.stop();
        latest.stop();
        root.refresh();
    }

    Timer {
        interval: 30 * 60 * 1000
        repeat: true
        running: true
        onTriggered: root.refresh()
    }

    Timer {
        interval: root.slowEvery
        repeat: true
        running: root.waitSince > 0
        onTriggered: root.refresh()
    }
    // and once a minute and a second in, when a run with no process is gone (runs.GONE_SECONDS): a terminal closed at
    // once still ends its wait within the minute round 23 promised
    Timer {
        id: firstMinute
        interval: 61 * 1000
        onTriggered: root.refresh()
    }
    onWaitSinceChanged: {
        if (root.waitSince > 0)
            firstMinute.restart();
        else
            firstMinute.stop();
    }
}
