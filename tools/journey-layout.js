    // ---- the layout rules (round 18), measured on what is painted; tools/journey-bench.sh includes this ----
    // rig.layout(tag) reports layout_<tag>_<rule>=<count> for the loaded view and one layout_issue=<rule>: <what> per
    // instance. A view taller than the window is measured whole: its content is laid out off screen too.
    function kindOf(it) {
        if (!it || it.font === undefined) {
            if (it && it.compact !== undefined && it.primary !== undefined) return "button";
            if (it && it.acceptable !== undefined && it.inputFocus !== undefined) return "field";
            return "";
        }
        if (it.restColor !== undefined && it.shown !== undefined) return "link";
        if (it.joined !== undefined && it.dim !== undefined) return "text";
        return "";
    }
    function plainOf(t) { return String(t).replace(/ /g, " ").replace(/⁠/g, ""); }
    function shortOf(t) { var p = rig.plainOf(t); return p.length > 60 ? p.slice(0, 60) + "…" : p; }
    // a body-text character's width: the measure's unit, whatever size a line is set in, so a section's
    // smaller lines may wrap at the same width (round 18)
    function charWidth(it) {
        var fm = Qt.createQmlObject("import QtQuick; FontMetrics {}", rig);
        fm.font.family = it.font.family;
        fm.font.pixelSize = rig.zoomed(it, Theme.Style.font.body);
        var w = fm.advanceWidth("n");
        fm.destroy();
        return w;
    }
    // a Style size as the window paints it, at its zoom (round 32: Ctrl + and Ctrl −), as qml/zoom.js reads it
    function zoomed(it, size) {
        var zoom = 1;
        for (var p = it; p; p = p.parent) { if (p.vitruvianZoom !== undefined) { zoom = p.vitruvianZoom; break; } }
        return Math.max(1, Math.round(size * zoom));
    }
    property string layoutTag: ""
    function layoutIssue(rule, what) { rig.say("layout_issue", (rig.layoutTag !== "" ? rig.layoutTag + " " : "") + rule + ": " + what); }
    // the first line's baseline of a text, a button's label or a field's box, in window coordinates
    function baselineOf(it) {
        var k = rig.kindOf(it);
        if (k === "text" || k === "link") return it.mapToItem(rig.win.contentItem, 0, 0).y + it.baselineOffset;
        for (var i = 0; i < it.children.length; i++) {
            var c = it.children[i];
            if (c.baselineOffset !== undefined && c.text !== undefined && c.visible && c.font !== undefined)
                return c.mapToItem(rig.win.contentItem, 0, 0).y + c.baselineOffset;
        }
        return null;
    }
    // the item if it is a box, or the first box inside it, `depth` levels down
    function fieldIn(it, depth) {
        if (rig.kindOf(it) === "field") return it;
        if (depth === 0 || !it.children) return null;
        for (var i = 0; i < it.children.length; i++) {
            if (!it.children[i].visible) continue;
            var f = rig.fieldIn(it.children[i], depth - 1);
            if (f) return f;
        }
        return null;
    }
    function isRowLike(it) { return it.layoutDirection !== undefined && it.spacing !== undefined && it.columns === undefined; }
    function isColumn(it) { return it.spacing !== undefined && it.layoutDirection === undefined && it.flow === undefined && it.columns === undefined; }
    // ---- round 20 ----
    function isButton(it) { return it !== null && it.compact !== undefined && it.primary !== undefined; }
    // the accent means "you can click this" and nothing else: a link, a button's label, a box's text
    function accentRule(top, counts) {
        if (Qt.colorEqual(Theme.Color.accent, Theme.Color.foreground)) { rig.say("layout_error", "the theme's accent is its text color"); return; }
        rig.each(top, function (it) {
            if (typeof it.text !== "string" || it.font === undefined || it.color === undefined || !rig.shownChain(it)) return;
            if (rig.plainOf(it.text).trim() === "" || !Qt.colorEqual(it.color, Theme.Color.accent)) return;
            if (rig.kindOf(it) === "link" || rig.isButton(it.parent) || it.cursorPosition !== undefined) return;
            counts.accent += 1;
            rig.layoutIssue("accent", rig.shortOf(it.text) + " is in the accent and clicks nothing");
        });
    }
    // a line joined by " · " breaks only between its pieces; only a piece wider than the line wraps
    function piecesRule(it, counts) {
        var t = String(it.text);
        if (it.lineCount < 2 || t.indexOf(" · ") < 0) return;
        var lay = Qt.createQmlObject("import QtQuick; TextEdit { visible: false; textFormat: TextEdit.PlainText; wrapMode: TextEdit.WordWrap }", rig);
        lay.width = it.width - it.leftPadding - it.rightPadding;
        lay.font = it.font;
        lay.text = t;
        var tm = Qt.createQmlObject("import QtQuick; TextMetrics {}", rig);
        tm.font = it.font;
        var start = 0;
        t.split(" · ").forEach(function (piece) {
            var end = start + piece.length - 1;
            if (piece.length > 1 && lay.positionToRectangle(end).y > lay.positionToRectangle(start).y + 1) {
                tm.text = piece;
                if (tm.advanceWidth <= lay.width) { counts.pieces += 1; rig.layoutIssue("pieces", "\"" + rig.shortOf(piece) + "\" splits across lines in: " + rig.shortOf(t)); }
            }
            start = end + 1 + 3;
        });
        tm.destroy();
        lay.destroy();
    }
    // a path ("~/.local/share/vitruvian", "/home/u/Documents") that fits a line is kept whole on one; a longer one
    // breaks only after a "/", never inside a name, and one cut to fit is elided in its middle, so its start and its
    // last name both show (round 46b: "/home/u/.local/share/" then "vitruvian")
    function pathsOf(t) {
        var o = [], re = /(^|\s)((?:~|\/[A-Za-z0-9._-]+)\/\S*)/g, m;
        while ((m = re.exec(t)) !== null) {
            var p = m[2].replace(/[.,;:›)]+$/, "");
            o.push({ start: m.index + m[1].length, text: p });
        }
        return o;
    }
    function pathRule(it, counts) {
        var t = String(it.text), found = rig.pathsOf(t);
        if (found.length === 0) return;
        if (it.wrapMode === Text.NoWrap) {
            if (it.truncated && it.elide !== Text.ElideMiddle) { counts.path += 1; rig.layoutIssue("path", "\"" + rig.shortOf(found[0].text) + "\" is cut at its end"); }
            return;
        }
        if (it.lineCount < 2) return;
        var lay = Qt.createQmlObject("import QtQuick; TextEdit { visible: false; textFormat: TextEdit.PlainText; wrapMode: TextEdit.WordWrap }", rig);
        lay.width = it.width - it.leftPadding - it.rightPadding;
        lay.font = it.font;
        lay.text = t;
        var tm = Qt.createQmlObject("import QtQuick; TextMetrics {}", rig);
        tm.font = it.font;
        found.forEach(function (p) {
            var first = lay.positionToRectangle(p.start).y, last = lay.positionToRectangle(p.start + p.text.length - 1).y;
            tm.text = p.text;
            if (last > first + 1 && tm.advanceWidth <= lay.width) { counts.path += 1; rig.layoutIssue("path", "\"" + rig.shortOf(p.text) + "\" fits a line and is split across two"); return; }
            for (var i = p.start + 1; i < p.start + p.text.length; i++) {
                if (t[i - 1] === "/" || lay.positionToRectangle(i).y <= lay.positionToRectangle(i - 1).y + 1) continue;
                counts.path += 1;
                rig.layoutIssue("path", "\"" + rig.shortOf(p.text) + "\" breaks inside a name, before \"" + t.slice(i, i + 12) + "\"");
                break;
            }
        });
        tm.destroy();
        lay.destroy();
    }
    function within(top, name) { var o = []; rig.each(top, function (it) { if (it.objectName === name && rig.shownChain(it)) o.push(it); }); return o; }
    function xOf(it) { return it.mapToItem(rig.win.contentItem, 0, 0).x; }
    // a word's stem, so "dumbbells" is "Dumbbell" and "rower" is "row"
    function stem(w) { return w.toLowerCase().replace(/[^a-z]/g, "").replace(/s$/, "").replace(/er$/, ""); }
    // the texts a line paints: its own, or each piece's, without its dot
    function piecesOf(line) {
        if (rig.kindOf(line) === "text") return rig.plainOf(line.text).split(" · ");
        var o = [];
        for (var i = 0; i < line.children.length; i++) {
            var c = line.children[i];
            var said = rig.kindOf(c) === "text" ? c : (c.children && c.children.length ? c.children[0] : null);
            if (said && rig.kindOf(said) === "text" && c.visible) o.push(rig.plainOf(said.text).replace(/ ·$/, ""));
        }
        return o;
    }
    // a line of pieces shows its dot only between two pieces on one line: none ends or starts a line
    function dotsRule(top, counts) {
        rig.each(top, function (flow) {
            if (flow.joinedLine !== true || !rig.shownChain(flow)) return;
            var rows = [];
            // a line's own label ("Focus:", D352) opens it with a space, never a dot
            for (var i = 0; i < flow.children.length; i++) if (flow.children[i].visible && flow.children[i].width > 0 && !(flow.label !== undefined && flow.label !== "" && rig.kindOf(flow.children[i]) === "text" && flow.children[i].text === flow.label)) rows.push(flow.children[i]);
            for (var k = 0; k + 1 < rows.length; k++) {
                // a piece and its dot, or a piece whose text ends on its dot
                var row = rows[k], said = rig.kindOf(row) === "text" ? row : row.children[0];
                var dot = row.children.length === 2 ? row.children[1] : null;
                var shown = dot ? dot.visible && dot.opacity > 0 : /·$/.test(rig.plainOf(said.text));
                var same = Math.abs(rows[k + 1].y - row.y) < 1;
                if (shown && !same) { counts.pieces += 1; rig.layoutIssue("pieces", "a dot ends a line after: " + rig.shortOf(said.text)); }
                if (!shown && same) { counts.pieces += 1; rig.layoutIssue("pieces", "two pieces share a line with no dot: " + rig.shortOf(said.text)); }
            }
        });
    }
    // the Plan tab, as its PDF sets the plan (round 20): each rule its own, on what is painted
    function planDays(root) {
        var all = rig.within(rig.win.contentItem, "plan-exercise"), offset = 0;
        return root.plan.sessions.map(function (s, d) {
            var day = rig.within(rig.win.contentItem, "plan-day")[d];
            var rows = day ? rig.within(day, "plan-exercise") : all.slice(offset, offset + s.exercises.length);
            offset += s.exercises.length;
            return { s: s, n: d + 1, day: day || null, rows: rows };
        });
    }
    // exercises are numbered; a habit is a short bullet (round 36, the owner's notes), and no other line has one
    function bulletRule(root, counts) {
        rig.each(root.contentItem ? root.contentItem : root, function (it) {
            if (rig.kindOf(it) === "text" && rig.shownChain(it) && rig.plainOf(it.text).trim() === "•" && it.objectName !== "plan-habit-bullet") { counts.bullet += 1; rig.layoutIssue("bullet", "a bullet in the plan past its habits"); }
        });
    }
    // a day opens with the words of its PDF's band: "DAY 1", then "Upper body"
    function bandRule(root, counts) {
        rig.planDays(root).forEach(function (p) {
            var label = p.day ? rig.within(p.day, "plan-day-label")[0] : null, title = p.day ? rig.within(p.day, "plan-day-title")[0] : null;
            if (!label || !title || rig.plainOf(label.text).toUpperCase() !== rig.plainOf(p.s.day).toUpperCase() || label.font.capitalization !== Font.AllUppercase || rig.plainOf(title.text) !== rig.plainOf(p.s.title)) {
                counts.band += 1; rig.layoutIssue("band", "day " + p.n + " opens unlike its PDF's band");
            }
        });
    }
    // the first painted line's baseline of a line of pieces, and whether its pieces all share that line
    function piecesLine(line) {
        var said = [];
        rig.each(line, function (it) { if (rig.kindOf(it) === "text" && rig.shownChain(it) && rig.plainOf(it.text).trim() !== "·") said.push(it); });
        if (said.length === 0) return null;
        var ys = said.map(function (t) { return t.mapToItem(rig.win.contentItem, 0, 0).y; });
        var wraps = said.some(function (t, i) { return t.lineCount > 1 || Math.abs(ys[i] - ys[0]) > 1; });
        return { base: ys[0] + said[0].baselineOffset, size: said[0].font.pixelSize, dim: said[0].dim, wraps: wraps };
    }
    // each row numbered in its day; its dose the strongest text, in one column through the plan; the gray line says
    // only what the name doesn't; "Don't have this", when it shows, on the name's line past the dose. D200: each
    // exercise one line where every row fits, all or nothing, rest and reserve in one column through the plan and
    // nothing on the row wrapping; in both forms rest and reserve a step under the dose and soft, the note a step
    // under them, none under the smallest type
    function rowRules(root, counts) {
        var caption = rig.zoomed(root, Theme.Style.font.caption);
        var doseX = null, detailsX = null, oneLine = 0, withDetails = 0;
        rig.planDays(root).forEach(function (p) {
            var s = p.s;
            if (!p.day) { counts.number += 1; counts.dose += 1; rig.layoutIssue("number", "day " + p.n + " has no rows of its own"); }
            if (p.rows.length !== s.exercises.length) { counts.number += 1; rig.layoutIssue("number", "day " + p.n + " paints " + p.rows.length + " rows of " + s.exercises.length); return; }
            p.rows.forEach(function (row, k) {
                var number = rig.within(row, "plan-number")[0], name = rig.within(row, "plan-name")[0], dose = rig.within(row, "plan-dose")[0];
                if (!number || rig.plainOf(number.text) !== String(k + 1)) { counts.number += 1; rig.layoutIssue("number", s.exercises[k].name + " is not numbered " + (k + 1)); }
                if (!dose || !name) { counts.dose += 1; rig.layoutIssue("dose", s.exercises[k].name + " has no dose of its own"); }
                else {
                    if (!dose.font.bold || dose.dim || dose.font.pixelSize < name.font.pixelSize || name.font.bold) { counts.dose += 1; rig.layoutIssue("dose", "the dose of " + s.exercises[k].name + " is not the row's strongest text"); }
                    // round 34: within its day, so two columns of days each keep the one dose column
                    var doseAt = rig.xOf(dose) - (p.day ? rig.xOf(p.day) : 0);
                    if (doseX === null) doseX = doseAt;
                    else if (Math.abs(doseAt - doseX) > 1) { counts.dose += 1; rig.layoutIssue("dose", "the dose of " + s.exercises[k].name + " starts at " + Math.round(doseAt) + " px in its day, not " + Math.round(doseX)); }
                }
                var details = rig.within(row, "plan-details")[0], said = details ? rig.piecesLine(details) : null;
                if (said && name) {
                    withDetails += 1;
                    var nameBase = name.mapToItem(rig.win.contentItem, 0, 0).y + name.baselineOffset;
                    if (Math.abs(said.base - nameBase) <= 0.5) {
                        oneLine += 1;
                        var detailsAt = rig.xOf(details) - (p.day ? rig.xOf(p.day) : 0);
                        if (detailsX === null) detailsX = detailsAt;
                        else if (Math.abs(detailsAt - detailsX) > 1) { counts.oneline += 1; rig.layoutIssue("oneline", "rest and reserve of " + s.exercises[k].name + " start at " + Math.round(detailsAt) + " px in its day, not " + Math.round(detailsX)); }
                        if (said.wraps || name.lineCount > 1 || (dose && dose.lineCount > 1)) { counts.oneline += 1; rig.layoutIssue("oneline", "the row of " + s.exercises[k].name + " wraps"); }
                    }
                    if (!said.dim || said.size < caption || (dose && said.size >= dose.font.pixelSize)) { counts.note += 1; rig.layoutIssue("note", "rest and reserve of " + s.exercises[k].name + " are " + said.size + " px, not a soft step under the dose"); }
                }
                rig.within(row, "gear-line").forEach(function (line) {
                    var words = rig.plainOf(name ? name.text : s.exercises[k].name).split(/[\s,:;()–-]+/).map(rig.stem);
                    rig.piecesOf(line).forEach(function (piece) {
                        var own = piece.split(/[\s,:;()–-]+/).filter(function (w) { return w !== ""; }).map(rig.stem);
                        var repeats = piece.trim() === "bodyweight" || own.every(function (w) { return words.indexOf(w) >= 0; });
                        if (repeats) { counts.gray += 1; rig.layoutIssue("gray", "\"" + piece + "\" under " + s.exercises[k].name + " only repeats its name"); }
                    });
                    var size = line.font !== undefined ? line.font.pixelSize : line.pixelSize;
                    var above = said ? said.size : (dose ? dose.font.pixelSize : rig.zoomed(root, Theme.Style.font.body));
                    if (size < caption || size >= above || !line.dim) { counts.note += 1; rig.layoutIssue("note", "the gray line under " + s.exercises[k].name + " is " + size + " px"); }
                });
                rig.within(row, "gear-link").forEach(function (link) {
                    if (link.opacity === 0) return;
                    if (!name) { counts.link += 1; rig.layoutIssue("link", "the link of " + s.exercises[k].name + " has no name's line to stand on"); return; }
                    // round 36: on the name's line always, past rest and reserve or over the row's end, which it covers
                    // while it shows; never past its column
                    var right = rig.xOf(link) + link.width, edge = rig.xOf(row) + row.width;
                    if (right > edge + 0.5) { counts.link += 1; rig.layoutIssue("link", "the link of " + s.exercises[k].name + " ends " + Math.round(right - edge) + " px past its column"); }
                    var base = link.mapToItem(rig.win.contentItem, 0, 0).y + link.baselineOffset;
                    var nameBase = name.mapToItem(rig.win.contentItem, 0, 0).y + name.baselineOffset;
                    // a row of two lines with no room past its dose takes it on its second line (round 36)
                    var below = details && details.visible && Math.abs(link.mapToItem(rig.win.contentItem, 0, 0).y - details.mapToItem(rig.win.contentItem, 0, 0).y) <= 0.5;
                    if (Math.abs(base - nameBase) > 0.5 && !below) { counts.link += 1; rig.layoutIssue("link", "the link of " + s.exercises[k].name + " sits " + (base - nameBase).toFixed(1) + " px off its name"); }
                    if (!below && dose && dose.visible && rig.xOf(link) < rig.xOf(dose) + dose.contentWidth + 4) { counts.link += 1; rig.layoutIssue("link", "the link of " + s.exercises[k].name + " touches its dose"); }
                });
            });
        });
        if (oneLine > 0 && oneLine < withDetails) { counts.oneline += 1; rig.layoutIssue("oneline", oneLine + " of " + withDetails + " rows on one line"); }
        return withDetails === 0 ? "none" : (oneLine === withDetails ? "oneline" : "stacked");
    }
    // progression's kinds: bold, without their colon, in a column of their own, every line beside them at one x
    function kindsRule(root, counts) {
        var lines = root.plan.progression.filter(function (l) { return /^(Lifts|Bodyweight|Holds|Cardio): /.test(l); });
        var kinds = rig.within(rig.win.contentItem, "plan-kind");
        if (kinds.length !== lines.length) { counts.kinds += 1; rig.layoutIssue("kinds", kinds.length + " kinds painted apart of " + lines.length); }
        var texts = rig.within(rig.win.contentItem, "plan-kind-text").filter(function (t) { return t.parent.children[0].visible; });
        kinds.forEach(function (kind) {
            if (!kind.font.bold || /:$/.test(rig.plainOf(kind.text))) { counts.kinds += 1; rig.layoutIssue("kinds", rig.plainOf(kind.text) + " is not a bold kind without its colon"); }
            if (Math.abs(rig.xOf(kind) - rig.xOf(kinds[0])) > 1) { counts.kinds += 1; rig.layoutIssue("kinds", "the kinds don't line up"); }
        });
        texts.forEach(function (t) { if (Math.abs(rig.xOf(t) - rig.xOf(texts[0])) > 1) { counts.kinds += 1; rig.layoutIssue("kinds", "a kind's line starts at " + Math.round(rig.xOf(t)) + " px, not " + Math.round(rig.xOf(texts[0]))); } });
    }
    // round 34: the largest empty rectangle inside the view's content, at most a screen tall, as a share of the window.
    // Painted text, links, buttons and boxes fill it; the margins outside the view don't count
    function emptyShare() {
        var v = rig.view();
        if (!v) return -1;
        var cell = 8, top = v.contentItem;
        var cols = Math.floor(v.width / cell), rows = Math.ceil(Math.max(v.contentHeight + v.bottomMargin, v.height) / cell);
        var cap = Math.floor(v.height / cell), grid = [];
        for (var r = 0; r < rows; r++) grid.push(new Uint8Array(cols));
        rig.each(top, function (it) {
            var k = rig.kindOf(it);
            if (k === "" || !rig.shownChain(it) || it.opacity === 0) return;
            var at = it.mapToItem(top, 0, 0), w = it.width, h = it.height;
            if (k === "text" || k === "link") {
                if (rig.plainOf(it.text).trim() === "") return;
                w = Math.min(it.width, it.contentWidth + it.leftPadding);
                h = Math.min(it.height, it.contentHeight + it.topPadding);
            }
            var c0 = Math.max(0, Math.floor(at.x / cell)), c1 = Math.min(cols, Math.ceil((at.x + w) / cell));
            var r0 = Math.max(0, Math.floor(at.y / cell)), r1 = Math.min(rows, Math.ceil((at.y + h) / cell));
            for (var y = r0; y < r1; y++) for (var x = c0; x < c1; x++) grid[y][x] = 1;
        });
        // the largest all-empty rectangle: a histogram per row, each column's run capped at a screen
        var hist = new Int32Array(cols), best = 0;
        for (var y2 = 0; y2 < rows; y2++) {
            for (var x2 = 0; x2 < cols; x2++) hist[x2] = grid[y2][x2] ? 0 : Math.min(cap, hist[x2] + 1);
            var stack = [];
            for (var x3 = 0; x3 <= cols; x3++) {
                var hh = x3 < cols ? hist[x3] : 0, start = x3;
                while (stack.length && stack[stack.length - 1][1] >= hh) { var top2 = stack.pop(); best = Math.max(best, top2[1] * (x3 - top2[0])); start = top2[0]; }
                stack.push([start, hh]);
            }
        }
        return best * cell * cell / (v.width * v.height);
    }
    function layout(tag) {
        rig.layoutTag = tag || "";
        var pre = "layout_" + (tag ? tag + "_" : "");
        var root = rig.view();
        if (!root) { rig.say("layout_error", "no view"); return; }
        var counts = { empty: 0, links: 0, long: 0, widths: 0, baseline: 0, clip: 0, dot: 0, heading: 0, columns: 0, gaps: 0, accent: 0, pieces: 0, path: 0, bullet: 0, band: 0, number: 0, dose: 0, gray: 0, note: 0, link: 0, kinds: 0, oneline: 0 };
        var edge = root.mapToItem(rig.win.contentItem, root.width, 0).x;
        var boldSizes = [];
        rig.each(root.contentItem ? root.contentItem : root, function (it) {
            var k = rig.kindOf(it);
            if (k === "" || !rig.shownChain(it)) return;
            var at = it.mapToItem(rig.win.contentItem, 0, 0);
            // R6: nothing past the view's right edge, and no single line cut short
            if (at.x + it.width > edge + 0.5) { counts.clip += 1; rig.layoutIssue("clip", (it.text !== undefined ? rig.shortOf(it.text) : k) + " ends " + Math.round(at.x + it.width - edge) + " px past the edge"); }
            if ((k === "text" || k === "link") && it.wrapMode === Text.NoWrap && it.elide === Text.ElideNone && it.implicitWidth > it.width + 1) { counts.clip += 1; rig.layoutIssue("clip", rig.shortOf(it.text) + " is cut"); }
            // a box holding more than it shows starts at its start, not its end cut mid-letter
            if (k === "field") {
                for (var c = 0; c < it.children.length; c++) {
                    var inp = it.children[c];
                    if (inp.cursorPosition === undefined || inp.activeFocus || inp.contentWidth <= inp.width) continue;
                    if (inp.cursorPosition !== 0) { counts.clip += 1; rig.layoutIssue("clip", "a box shows the end of " + rig.shortOf(inp.text)); }
                }
            }
            if (k !== "text" && k !== "link") return;
            // a word that can't wrap spills past its column into the next (a cell's value into its date)
            if (it.wrapMode !== Text.NoWrap && it.contentWidth > it.width - it.leftPadding + 0.5) { counts.clip += 1; rig.layoutIssue("clip", rig.shortOf(it.text) + " spills " + Math.round(it.contentWidth - it.width + it.leftPadding) + " px past its column"); }
            var plain = rig.plainOf(it.text);
            // R2: an empty line takes no space (a table's blank header cell sits in a Row and is a cell)
            if (plain.trim() === "" && it.height > 0 && !rig.isRowLike(it.parent)) { counts.empty += 1; rig.layoutIssue("empty", "an empty line under " + (it.parent.objectName || "a column")); }
            if (plain.trim() === "") return;
            if (it.font.bold) boldSizes.push({ size: it.font.pixelSize, text: plain });
            // R5: a paragraph stops at about 90 characters a line
            var cw = rig.charWidth(it);
            var chars = it.lineCount >= 2 ? it.width / cw : Math.min(it.width, it.implicitWidth) / cw;
            if (chars > 92.5) { counts.long += 1; rig.layoutIssue("long", Math.round(chars) + " characters a line: " + rig.shortOf(it.text)); }
            rig.piecesRule(it, counts);
            rig.pathRule(it, counts);
            // R5: a separator never starts a line
            if (it.lineCount >= 2 && it.text.indexOf("·") > 0) {
                var lay = Qt.createQmlObject("import QtQuick; TextEdit { visible: false; textFormat: TextEdit.PlainText; wrapMode: TextEdit.WordWrap }", rig);
                lay.width = it.width;
                lay.font = it.font;
                lay.text = it.text;
                for (var i = 1; i < it.text.length; i++) {
                    if (it.text[i] !== "·") continue;
                    var r = lay.positionToRectangle(i), before = lay.positionToRectangle(i - 1);
                    if (r.y > before.y + 1) { counts.dot += 1; rig.layoutIssue("dot", "a line starts with · in: " + rig.shortOf(it.text)); }
                }
                lay.destroy();
            }
        });
        // R5: a section wraps at one width; R4: a line's controls share its baseline; R9: rows line up; R3: links
        rig.each(root.contentItem ? root.contentItem : root, function (box) {
            if (!rig.shownChain(box) || box.children === undefined) return;
            var kids = [];
            for (var i = 0; i < box.children.length; i++) if (box.children[i].visible && box.children[i].opacity > 0 && box.children[i].width > 0) kids.push(box.children[i]);
            if (rig.isColumn(box)) {
                var edges = [];
                kids.forEach(function (c) { if (rig.kindOf(c) === "text" && c.lineCount >= 2 && c.wrapMode !== Text.NoWrap) edges.push({ x: Math.round(c.mapToItem(rig.win.contentItem, c.width, 0).x), t: c.text }); });
                for (var e = 1; e < edges.length; e++) if (Math.abs(edges[e].x - edges[0].x) > 2) { counts.widths += 1; rig.layoutIssue("widths", "wraps at " + edges[e].x + " px beside one at " + edges[0].x + ": " + rig.shortOf(edges[e].t)); }
                // repeated rows: the same field starts at the same x in every row
                // a Repeater's rows carry their modelData: only those repeat
                var rows = kids.filter(function (c) { return rig.isRowLike(c) && c.modelData !== undefined; });
                var shape = {};
                rows.forEach(function (row) {
                    var cells = [];
                    for (var j = 0; j < row.children.length; j++) if (row.children[j].visible && row.children[j].width > 0) cells.push(row.children[j]);
                    var key = row.objectName + "/" + cells.length;
                    if (cells.length < 2) return;
                    var xs = cells.map(function (c) { return Math.round(c.mapToItem(rig.win.contentItem, 0, 0).x); });
                    if (shape[key] === undefined) { shape[key] = xs; return; }
                    for (var m = 0; m < xs.length; m++) if (Math.abs(xs[m] - shape[key][m]) > 1) { counts.columns += 1; rig.layoutIssue("columns", "a row's field " + (m + 1) + " starts at " + xs[m] + " px, not " + shape[key][m]); break; }
                });
            }
            if (!rig.isRowLike(box) && box.flow === undefined) return;
            // the children on one line: a Row's all, a Flow's by their top
            var lines = {};
            kids.forEach(function (c) { var y = Math.round(c.y); (lines[y] = lines[y] || []).push(c); });
            for (var y in lines) {
                var line = lines[y].slice().sort(function (a, b) { return a.x - b.x; });
                var base = null;
                line.forEach(function (c) {
                    var b = rig.baselineOf(c);
                    if (b === null) return;
                    if (base === null) { base = { b: b, c: c }; return; }
                    if (Math.abs(b - base.b) > 0.5) { counts.baseline += 1; rig.layoutIssue("baseline", (c.text !== undefined ? rig.shortOf(c.text) : rig.kindOf(c)) + " sits " + (b - base.b).toFixed(1) + " px off " + (base.c.text !== undefined ? rig.shortOf(base.c.text) : rig.kindOf(base.c))); }
                });
                // words side by side keep at least a space between them: a cell never touches the next
                for (var t = 1; t < line.length; t++) {
                    var p = line[t - 1], q = line[t];
                    var pk = rig.kindOf(p), qk = rig.kindOf(q);
                    if ((pk !== "text" && pk !== "link") || (qk !== "text" && qk !== "link") || rig.plainOf(p.text).trim() === "") continue;
                    var fm = Qt.createQmlObject("import QtQuick; FontMetrics {}", rig);
                    fm.font = p.font;
                    var space = fm.advanceWidth(" ");
                    fm.destroy();
                    var end = p.mapToItem(rig.win.contentItem, 0, 0).x + p.leftPadding + Math.min(p.contentWidth, p.width);
                    var start = q.mapToItem(rig.win.contentItem, 0, 0).x + q.leftPadding;
                    if (start - end < space - 0.5) { counts.clip += 1; rig.layoutIssue("clip", rig.shortOf(p.text) + " touches " + rig.shortOf(q.text) + " (" + (start - end).toFixed(1) + " px apart)"); }
                }
                // links side by side: a " · " between them, and one style
                for (var n = 1; n < line.length; n++) {
                    var a = line[n - 1], b2 = line[n];
                    if (rig.kindOf(a) === "link" && rig.kindOf(b2) === "link") { counts.links += 1; rig.layoutIssue("links", rig.shortOf(a.text) + " and " + rig.shortOf(b2.text) + " have no · between them"); }
                }
                var links = line.filter(function (c) { return rig.kindOf(c) === "link"; });
                for (var q = 1; q < links.length; q++) {
                    if (links[q].font.pixelSize !== links[0].font.pixelSize || links[q].dim !== links[0].dim || links[q].font.bold !== links[0].font.bold) { counts.links += 1; rig.layoutIssue("links", rig.shortOf(links[q].text) + " is styled unlike " + rig.shortOf(links[0].text)); }
                }
                // boxes side by side sit evenly apart, each on its own or under its label
                var fields = line.map(function (c) { return rig.fieldIn(c, 3); }).filter(function (c) { return c !== null; });
                for (var f = 2; f < fields.length; f++) {
                    var g1 = fields[f - 1].mapToItem(rig.win.contentItem, 0, 0).x - fields[f - 2].mapToItem(rig.win.contentItem, fields[f - 2].width, 0).x;
                    var g2 = fields[f].mapToItem(rig.win.contentItem, 0, 0).x - fields[f - 1].mapToItem(rig.win.contentItem, fields[f - 1].width, 0).x;
                    if (Math.abs(g1 - g2) > 1) { counts.gaps += 1; rig.layoutIssue("gaps", "boxes " + Math.round(g1) + " and " + Math.round(g2) + " px apart"); }
                }
            }
        });
        rig.accentRule(root.contentItem ? root.contentItem : root, counts);
        rig.dotsRule(root.contentItem ? root.contentItem : root, counts);
        if (root.plan !== undefined) rig.bulletRule(root, counts);
        if (root.plan !== undefined && root.active) rig.bandRule(root, counts);
        if (root.plan !== undefined && root.active) rig.say(pre + "form", rig.rowRules(root, counts));
        // round 37: the plan's columns, the days beside the reading column or one column (D352)
        if (root.twoColumns !== undefined && root.active) rig.say(pre + "twocolumns", root.twoColumns);
        if (root.plan !== undefined && root.active) rig.kindsRule(root, counts);
        // R8: a page with a title has one largest heading, the title
        if (boldSizes.length > 0) {
            var top = Math.max.apply(null, boldSizes.map(function (s) { return s.size; }));
            var tops = boldSizes.filter(function (s) { return s.size === top; });
            rig.say(pre + "title", tops.length === 1 ? tops[0].text : "");
            if (tops.length > 1) counts.heading = tops.length - 1;
            if (tops.length > 1) rig.layoutIssue("heading", tops.map(function (s) { return s.text; }).slice(0, 4).join(" = ") + " at " + top + " px");
        }
        for (var key in counts) rig.say(pre + key, counts[key]);
    }
