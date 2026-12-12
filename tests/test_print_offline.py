"""The PDF print reaches no network (round 30, E6). A headless Chromium with the print's flags asked
accounts.google.com, clients2.google.com and www.google.com on every print, against "Vitruvian's own code makes no
network calls". Read in the browser's own net log, a print with the flags as they are now opens no connection and sends
nothing: every request ends at a host name that doesn't resolve or a proxy that isn't there. The page is synthetic."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest

import helpers  # noqa: F401  (puts the engine on the path)
from test_export_pdf import browser_env, usable
from vitruvian import verbs_export

# a browser that can start here: as root Chromium refuses to run without its sandbox, which a print never turns off
# (round 49b, D449), and a kernel may refuse it the sandbox (test_export_pdf)
BROWSER = usable(verbs_export.browser(os.environ))
# what puts bytes on a network: a TCP connect, a TLS handshake, a request sent, bytes sent; the old flags logged each
SENDS = ("TCP_CONNECT", "SSL_CONNECT", "HTTP_TRANSACTION_SEND_REQUEST", "SOCKET_BYTES_SENT", "UDP_BYTES_SENT")


def sent(flags):
    """The print's net log, read for every event that sends. Its folder goes when it is read: the caller's TMPDIR is
    tools/mutants.py's own (round 68)."""
    work = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
    try:
        return _sent(flags, work)
    finally:
        shutil.rmtree(work, True)


def _sent(flags, work):
    page = os.path.join(work, "page.html")
    with open(page, "w", encoding="utf-8") as f:
        f.write("<html><body><p>Weight 80 kg</p></body></html>")
    log = os.path.join(work, "net.json")
    argv = [BROWSER, *flags, verbs_export.profile_flag(work), f"--log-net-log={log}"]
    argv += ["--net-log-capture-mode=Everything", f"--print-to-pdf={work}/out.pdf", "file://" + page]
    subprocess.run(argv, capture_output=True, timeout=90, stdin=subprocess.DEVNULL, env=browser_env())
    with open(log, encoding="utf-8") as f:
        raw = json.load(f)
    kinds = {v: k for k, v in raw["constants"]["logEventTypes"].items()}
    return [kinds[e["type"]] for e in raw["events"] if kinds.get(e["type"]) in SENDS]


@unittest.skipUnless(BROWSER, "needs Chromium or Chrome that can start here")
class OfflineTest(unittest.TestCase):
    def test_the_print_sends_nothing(self):
        self.assertEqual(sent(verbs_export.BROWSER_FLAGS), [])


if __name__ == "__main__":
    unittest.main()
