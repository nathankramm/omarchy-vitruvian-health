"""The export verbs (D171, D182): export-copy (Markdown to the clipboard), export-pdf and plan-pdf (a PDF
in ~/Documents/Vitruvian, printed by a headless Chromium or Google Chrome)."""

import contextlib
import hashlib
import os
import resource
import shutil
import signal
import subprocess
import tempfile
import threading
import time

from . import (
    card,
    cli,
    export,
    extras,
    failure,
    own_runs,
    pdf_pages,
    pdf_type,
    plan,
    plan_export,
    runs,
    store,
    verbs_coach,
    views_plan,
    xdg,
)

# the first one installed prints the page; VITRUVIAN_BROWSERS (":"-separated) overrides it
BROWSERS = ("chromium", "google-chrome-stable", "google-chrome", "chromium-browser")
# a headless print that reaches no network and leaves no profile behind
BROWSER_FLAGS = (
    "--headless",
    "--disable-gpu",
    "--no-first-run",
    "--no-default-browser-check",
    "--disable-background-networking",
    "--disable-component-update",
    "--disable-sync",
    "--disable-extensions",
    "--no-pdf-header-footer",
    # still it asked accounts.google.com, clients2.google.com and www.google.com on every print (round 30, E6, seen in
    # its own net log in round 34): every host name now fails to resolve, and anything else goes to a proxy that isn't
    # there, loopback included, so nothing leaves the computer
    "--host-resolver-rules=MAP * ~NOTFOUND",
    "--proxy-server=127.0.0.1:9",
    "--proxy-bypass-list=<-loopback>",
)
PRINT_SECONDS = 90
# a headless browser now and then dies by a signal on a busy machine, with nothing wrong in the page: a run it
# didn't finish gets one more, the same page with the same flags
TRIES = 2
# the first pass prints the page's DOM, where the measure left the content's height (D188, D199)
MEASURE_FLAGS = ("--dump-dom",)
# the print sees no system font and none of the machine's font settings: both faces ride in the page, and
# left to the machine's fontconfig the hinting moves a footer's glyphs, where no style sheet reaches (D185).
# A page holding a character the faces lack keeps the machine's fonts: reading it beats an empty box
NO_SYSTEM_FONTS = "<?xml version='1.0'?>\n<fontconfig></fontconfig>\n"
# a browser set to restore its last session opens a headless print and never ends it, and Omarchy's own policy
# recommends that setting to every profile (RestoreOnStartup, from r8690: every print waited out its time and failed).
# The print's profile says a new tab instead, and a profile's own setting outranks a recommended policy (D466)
PROFILE_SETTINGS = '{"session":{"restore_on_startup":5}}'


def document(ctx):
    """The card, built as the window sees it, and the export made from it."""
    extra = extras.gather(ctx)
    built, view = card.build(ctx.store, ctx.env, ctx.sys, ctx.today, ctx.now, extra)
    extras.decorate(ctx, built, view, extra)
    return export.content(built, view)


def _dry(ctx):
    """Tests and sample checks set VITRUVIAN_HOME: nothing leaves the data folder."""
    return bool(ctx.env.get("VITRUVIAN_HOME"))


def verb_export_copy(ctx, args):
    text = export.markdown(document(ctx))
    return clipboard(ctx, text, {"markdown": text})


def clipboard(ctx, text, dry):
    """`text` on the clipboard through wl-copy, never in a clipboard manager's history; under a test or a sample, only
    `dry` said back."""
    command = ctx.env.get("VITRUVIAN_WL_COPY") or ("" if _dry(ctx) else shutil.which("wl-copy"))
    if _dry(ctx) and not ctx.env.get("VITRUVIAN_WL_COPY"):
        return {"ok": True, "copied": False, "dry_run": True, **dry}, cli.EXIT_OK
    if not command:
        return cli.refuse("wl-copy is not installed, so Vitruvian cannot copy to the clipboard.")
    # a clipboard manager keeps no history of a health record it is told is sensitive (review E7, round 25); wl-copy
    # forks a child that keeps serving the clipboard on our pipes, so its output is never read, only its exit (round 30,
    # M22: the copy waited 30 s and reported an engine bug)
    proc = subprocess.run(
        [command, "--sensitive"],
        input=text,
        text=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=30,
    )
    if proc.returncode != 0:
        return cli.refuse("Copying to the clipboard failed.")
    return {"ok": True, "copied": True, "text": "Copied"}, cli.EXIT_OK


def export_folder(ctx):
    """Vitruvian in the person's Documents, as user-dirs.dirs names it (round 29); a sample folder or a test keeps its
    exports in its own folder."""
    if ctx.env.get("VITRUVIAN_EXPORT_DIR"):
        return ctx.env["VITRUVIAN_EXPORT_DIR"]
    if _dry(ctx) or ctx.store.has("SAMPLE"):
        return ctx.store.p("exports")
    return os.path.join(xdg.user_dir(ctx.env, "DOCUMENTS"), "Vitruvian")


def free_name(folder, day, ext, title=export.TITLE):
    """ "Vitruvian 2026-11-03.pdf", then "Vitruvian 2026-11-03 2.pdf", " 3", … the same day."""
    base = f"{title} {day.isoformat()}"
    name, n = f"{base}.{ext}", 2
    while os.path.exists(os.path.join(folder, name)):
        name, n = f"{base} {n}.{ext}", n + 1
    return os.path.join(folder, name)


# Chromium binds its singleton socket at <its TMPDIR>/org.chromium.Chromium.XXXXXX/SingletonSocket and refuses a path
# of 108 bytes or more, sun_path's size (Chromium 158 prints with a TMPDIR of 62 characters and aborts at 63; Chrome's
# com.google.Chrome.XXXXXX is shorter). The print's scratch folder is the browser's TMPDIR, so it is made where that
# fits: under a TMPDIR too long for it every print failed (round 29, review F5; from 24 to 40 characters, D451)
SOCKET_PATH_MAX = 107
CHROMIUM_SOCKET = "/org.chromium.Chromium.XXXXXX/SingletonSocket"
BROWSER_TMP_MAX = SOCKET_PATH_MAX - len(CHROMIUM_SOCKET)
SHORT_BASES = ("/tmp", "/var/tmp")
# the name tempfile.mkdtemp adds after a prefix
MKDTEMP_NAME = 8


SCRATCH_PREFIX = "vitruvian-export-"
# a print that ran past this was killed: every run ends long before (PRINT_SECONDS, TRIES, two passes)
LEFT_SECONDS = 4 * TRIES * PRINT_SECONDS
# the engine run a print's scratch folder is for, "<pid> <start>": once that run has ended, whatever ended it, the
# next engine run takes the folder at once (round 56, item 21)
OWNER = "owner"
# each browser the print started, "<pid> <start>" a line, each in a session of its own: what any engine run, of this
# Vitruvian or a later one, ends before the folder goes, with what it started, and nothing else (round 60, R60-1, D482)
STARTED = "started"
# how often a print looks whether its browser is done
DONE_POLL_SECONDS = 0.02
# told to end while it prints, the engine still ends its browser and takes the record's page away first
ENDING = (signal.SIGTERM, signal.SIGHUP, signal.SIGINT)


class Ended(BaseException):
    """A signal to end came while the record's page was out: a BaseException, so no except of the print's takes it."""

    def __init__(self, signum):
        super().__init__(signum)
        self.signum = signum


def _ended(signum, _frame):
    raise Ended(signum)


def _on_end(handlers):
    """Each ending signal's handler set as `handlers` says, the ones before returned. One the engine was started
    ignoring stays ignored, as SIGINT is in the window's runs, which start the engine in the background; none is set
    off the main thread, where none can be."""
    if threading.current_thread() is not threading.main_thread():
        return {}
    before = {}
    for sig, handler in handlers.items():
        if signal.getsignal(sig) != signal.SIG_IGN:
            before[sig] = signal.signal(sig, handler) or signal.SIG_DFL
    return before


@contextlib.contextmanager
def scratch_folder(store_path):
    """The print's scratch folder, where the record's page waits for the browser: 0700, as mkdtemp makes it, and gone
    on every way out of the print (printed, failed, timed out, the browser dead, the engine told to end), every
    process still in it ended first. After a timeout, Chromium's network service wrote in the profile while the folder
    went, and the folder stayed (round 56, item 21). One a SIGKILL left goes at the next engine run (sweep_left)."""
    held = signal.pthread_sigmask(signal.SIG_BLOCK, ENDING)
    work, before, ended = None, {}, None
    try:
        work = _scratch(store_path)
        _own(work)
        before = _on_end(dict.fromkeys(ENDING, _ended))
        # a signal held until now arrives here, inside the try
        signal.pthread_sigmask(signal.SIG_SETMASK, held)
        yield work
    except Ended as e:
        ended = e.signum
    finally:
        signal.pthread_sigmask(signal.SIG_BLOCK, ENDING)
        if work is not None:
            remove(work)
        _on_end(before)
        signal.pthread_sigmask(signal.SIG_SETMASK, held)
    if ended is not None:
        _end_as_told(ended)


def _end_as_told(signum):
    """The engine ends by the signal it was sent, its own handler back, as it would have with no print under way."""
    os.kill(os.getpid(), signum)


def _own(work):
    with open(os.path.join(work, OWNER), "w", encoding="utf-8") as f:
        f.write(f"{os.getpid()} {runs.started(os.getpid())}\n")


def _owner_ended(path):
    """True once the engine run that made this scratch folder has ended, False while it runs, None when the folder names
    no run: an older Vitruvian's, or one ended before it named its own."""
    try:
        with open(os.path.join(path, OWNER), encoding="utf-8") as f:
            pid, start = f.read().split()
        pid = int(pid)
    except (OSError, ValueError):
        return None
    return str(runs.started(pid)) != start


def remove(work):
    """A print's scratch folder gone, each browser the print noted there ended first, with what it started: one that
    writes there puts the folder back while it goes. Nothing else is ended, whatever names the folder (D482)."""
    own_runs.end(own_runs.noted(os.path.join(work, STARTED)))
    shutil.rmtree(work, ignore_errors=True)


def _scratch(store_path=""):
    """The print's scratch folder: in TMPDIR when the browser's socket fits under it, else in the first short base
    where it does; where none does, in TMPDIR, and the browser's refusal goes to engine.log."""
    prefix = SCRATCH_PREFIX + folder_tag(store_path)
    own = tempfile.gettempdir()
    shorts = (b for b in SHORT_BASES if os.path.isdir(b) and os.access(b, os.W_OK))
    base = next((b for b in (own, *shorts) if socket_fits(os.path.join(b, prefix))), own)
    sweep_left(base)
    return tempfile.mkdtemp(prefix=prefix, dir=base)


def socket_fits(prefix):
    """Whether a scratch folder made with this path prefix leaves Chromium's socket path its bytes."""
    return len(os.fsencode(prefix)) + MKDTEMP_NAME <= BROWSER_TMP_MAX


def folder_tag(store_path):
    """The data folder a print's scratch folder is for, in its name: Delete everything takes its own folder's only."""
    if not store_path:
        return ""
    return hashlib.sha256(os.path.realpath(store_path).encode()).hexdigest()[:12] + "-"


def sweep_left(base, older_than=LEFT_SECONDS, tag=""):
    """A killed export's scratch folder, its page holding the record, removed by the next export (round 33, E-5):
    only this user's own, by its name, never a link, and only once no print is using it: its run has ended, or, one
    that names no run, it is too old for any print to be (`older_than` 0: at once). How many."""
    try:
        names = os.listdir(base)
    except OSError:
        return 0
    gone = 0
    for name in names:
        path = os.path.join(base, name)
        if not name.startswith(SCRATCH_PREFIX + tag) or os.path.islink(path) or not os.path.isdir(path):
            continue
        try:
            info = os.lstat(path)
        except OSError:
            continue
        if info.st_uid == os.getuid() and _left(path, info, older_than):
            remove(path)
            gone += 1
    return gone


def _left(path, info, older_than):
    """No print uses the folder: its run has ended, or, one that names no run, it is too old for any print to."""
    if older_than <= 0:
        return True
    ended = _owner_ended(path)
    if ended is not None:
        return ended
    return time.time() - info.st_mtime >= older_than


def sweep_every_base(older_than=LEFT_SECONDS, store_path=""):
    """Every place a print's scratch folder may be: each card read takes a killed print's page within minutes, and
    Delete everything takes its data folder's at once (round 40, E-5: a print killed mid-run left the record as HTML in
    /tmp until the next export, and Delete everything left it)."""
    bases = dict.fromkeys(b for b in (tempfile.gettempdir(), *SHORT_BASES) if os.path.isdir(b))
    tag = folder_tag(store_path)
    return sum(sweep_left(b, older_than, tag) for b in bases)


def browser(env):
    names = env["VITRUVIAN_BROWSERS"].split(":") if "VITRUVIAN_BROWSERS" in env else BROWSERS
    return next((shutil.which(n) for n in names if n and shutil.which(n)), None)


def profile_flag(work):
    """--user-data-dir for a headless run in `work`: a profile of its own there, set to open a new tab."""
    folder = os.path.join(work, "profile")
    settings = os.path.join(folder, "Default", "Preferences")
    if not os.path.exists(settings):
        os.makedirs(os.path.dirname(settings), exist_ok=True)
        with open(settings, "w", encoding="utf-8") as f:
            f.write(PROFILE_SETTINGS)
    return "--user-data-dir=" + folder


def _run(argv, env, work):
    """The browser's run in the scratch folder `work`, and once more when a signal ended it; its output as text."""
    for _ in range(TRIES):
        done = _browser(argv, env, work)
        if done.returncode >= 0:
            break
    return done


def _browser(argv, env, work):
    """One run of the browser, in a session of its own, noted in the folder before the engine can be told to end. Once
    it has exited, or its time is out, what it leaves in its session is ended, and only then is it reaped: until then
    its number, and its session's, are still its own (D482). Its output goes to files, as a full pipe would stop it."""
    out, err = os.path.join(work, "browser.out"), os.path.join(work, "browser.err")
    with open(out, "wb") as out_file, open(err, "wb") as err_file, _noted_first():
        proc = subprocess.Popen(
            argv,
            stdin=subprocess.DEVNULL,
            stdout=out_file,
            stderr=err_file,
            env=env,
            start_new_session=True,
            preexec_fn=no_core_file,
        )
        ran = _note(work, proc)
    exited = _exits(proc.pid, PRINT_SECONDS)
    if ran is None:
        _end_group(proc)
    else:
        own_runs.end([ran])
    proc.wait()
    if not exited:
        raise subprocess.TimeoutExpired(argv, PRINT_SECONDS)
    return subprocess.CompletedProcess(argv, proc.returncode, _text(out), _text(err))


def no_core_file():
    """In the browser's own process, before it starts: a crash leaves no core file. A print ended on purpose aborts, and
    systemd-coredump kept a core of it every time (round 72); the print's failure is said in Vitruvian's own words."""
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


@contextlib.contextmanager
def _noted_first():
    """A signal to end that comes while the browser starts waits until it is noted: a browser no run noted is one no
    later run could end."""
    came = []
    before = _on_end(dict.fromkeys(ENDING, lambda signum, _frame: came.append(signum)))
    try:
        yield
    finally:
        _on_end(before)
        if came:
            os.kill(os.getpid(), came[0])


def _note(work, proc):
    """The browser noted in the folder, (pid, start), or None with no process table to read; one that can't be noted
    is ended at once."""
    try:
        return own_runs.note(os.path.join(work, STARTED), proc.pid)
    except OSError:
        _end_group(proc)
        proc.wait()
        raise


def _end_group(proc):
    """The browser's whole process group ended outright, before the browser is reaped: until then the group's number
    is its own, so no other process is in it."""
    with contextlib.suppress(ProcessLookupError):
        os.killpg(proc.pid, signal.SIGKILL)


def _exits(pid, seconds):
    """True once the engine's child `pid` has exited, left unreaped; False when `seconds` pass first."""
    deadline = time.monotonic() + seconds
    while os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is None:
        if time.monotonic() >= deadline:
            return False
        time.sleep(DONE_POLL_SECONDS)
    return True


def _text(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def _measure(found, work, page, env):
    """The first pass (D188, D199): the browser lays the page out and leaves its content's height in it; None
    when it can't, and the browser breaks the pages itself."""
    path = os.path.join(work, "measure.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(page.replace("</body>", pdf_pages.MEASURE + "</body>", 1))
    argv = [found, *BROWSER_FLAGS, profile_flag(work), *MEASURE_FLAGS, "file://" + path]
    try:
        done = _run(argv, env, work)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return pdf_pages.read(done.stdout)


def _print(ctx, title, make_page, paged=None):
    """The one way to a PDF: `make_page(print_line)` printed headless, or opened in the default browser
    with no Chromium or Chrome (D171). The record's export and the plan both come through here. With
    `paged(content)`, a first pass measures the page and the print is the page made as tall as its content."""
    folder = export_folder(ctx)
    os.makedirs(folder, mode=0o700, exist_ok=True)
    found = browser(ctx.env)
    if found is None:
        return _fallback(ctx, title, make_page, folder)
    target = free_name(folder, ctx.today, "pdf", title)
    with scratch_folder(ctx.store.path) as work:
        printed = _print_in(work, found, target, make_page, paged)
    if not os.path.isfile(target):
        # what the browser said goes to engine.log: a failed print was silent (round 28, review F5)
        failure.write(ctx.store, title, RuntimeError(_why_not_printed(printed)))
        return cli.refuse("The browser did not print the PDF.")
    os.chmod(target, 0o600)
    name = os.path.basename(target)
    # the notice names the folder, and a click opens it (D187)
    text = f"Saved {name} in {store.shown_path(ctx.env, folder)} \u203a"
    return {"ok": True, "pdf": target, "name": name, "folder": folder, "text": text}, cli.EXIT_OK


def _print_in(work, found, target, make_page, paged):
    """The page written in the scratch folder and printed to `target`: the browser's run, or the error that stopped
    it."""
    try:
        text = make_page(False)
        fonts = os.path.join(work, "fonts.conf")
        with open(fonts, "w", encoding="utf-8") as f:
            f.write(NO_SYSTEM_FONTS)
        env = {**os.environ, "FONTCONFIG_FILE": fonts} if pdf_type.holds(text) else dict(os.environ)
        env["TMPDIR"] = work
        if paged is not None:
            text = paged(_measure(found, work, text, env))
        page = os.path.join(work, "export.html")
        with open(page, "w", encoding="utf-8") as f:
            f.write(text)
        argv = [found, *BROWSER_FLAGS, profile_flag(work), f"--print-to-pdf={target}", "file://" + page]
        return _run(argv, env, work)
    except (OSError, subprocess.TimeoutExpired) as e:
        return e


def _why_not_printed(printed):
    """The browser's exit and the end of what it said, or the error that stopped it."""
    if isinstance(printed, BaseException):
        return f"the browser could not run: {printed}"
    said = (getattr(printed, "stderr", "") or "").strip()[-600:]
    return f"the browser exited {getattr(printed, 'returncode', '?')} and printed no PDF: {said}"


def _fallback(ctx, title, make_page, folder):
    """No Chromium or Chrome: the page opens in the default browser, "Print › Save as PDF" on top."""
    target = free_name(folder, ctx.today, "html", title)
    with open(target, "w", encoding="utf-8") as f:
        f.write(make_page(True))
    os.chmod(target, 0o600)
    opened = False
    if not _dry(ctx) and shutil.which("xdg-open"):
        subprocess.Popen(["xdg-open", target], stdin=subprocess.DEVNULL, start_new_session=True)
        opened = True
    text = "Chromium or Chrome is not installed. Print the page to PDF from your browser."
    return {"ok": True, "pdf": None, "html": target, "opened": opened, "text": text}, cli.EXIT_OK


def verb_export_pdf(ctx, args):
    doc = document(ctx)
    return _print(ctx, export.TITLE, lambda print_line: export.page(doc, print_line=print_line))


def plan_document(ctx):
    """The page from the Plan tab's own fields as they read now, or None with no plan that passed.
    Never the agent's plan.json, which may be one the check refused (D182)."""
    accepted = plan.current(ctx.store)
    if accepted is None:
        return None
    v = verbs_coach.view(ctx)
    painted = views_plan.plan_view(v, views_plan.coach_block(v))
    # a plan that fails the check again shows nothing of itself, on the tab or its page (round 37)
    if "summary" not in painted:
        return None
    # under a stop the tab paints no day, so the page has none (round 28, review #3)
    minutes = views_plan.day_minutes(accepted) if painted["sessions"] else []
    return plan_export.document(painted, minutes, ctx.today, ctx.sys)


def verb_plan_pdf(ctx, args):
    if args:
        return cli.refuse("usage: plan-pdf")
    doc = plan_document(ctx)
    if doc is None:
        return cli.refuse(plan_export.NO_PLAN)
    return _print(
        ctx,
        plan_export.TITLE,
        lambda print_line: plan_export.page(doc, print_line),
        lambda content: plan_export.page(doc, content=content),
    )


VERBS = {"export-copy": verb_export_copy, "export-pdf": verb_export_pdf, "plan-pdf": verb_plan_pdf}
