#!/usr/bin/env python3
"""Stand-ins for Omarchy's local model (round 64, item 3), so no test ever starts the real one.

    standin_models.py serve DIR      an OpenAI-compatible server on 127.0.0.1: GET /v1/models and POST
                                     /v1/chat/completions, its port written to DIR/port; it runs until stopped
    standin_models.py omarchy ARGS   `omarchy models list|status|stop`, as Omarchy's own answers them, every call
                                     logged in DIR/calls.log: a model is "active" while the stand-in server answers
                                     GET /v1/models, "failed" when DIR/failed exists, else "inactive"; each
                                     status answer's state is logged in DIR/answered.log
    standin_models.py systemctl ARGS `systemctl --user show <unit> --property=…`, as systemd answers it for Omarchy's
                                     unit of an installed model: its ActiveState, and its InvocationID, new for each
                                     server served (round 66), every call logged in DIR/systemctl.log. Vitruvian asks
                                     systemd nothing since round 68; a computer has it all the same

DIR is $STANDIN_MODELS. list.json there is what `omarchy models list --json` prints."""

import http.server
import json
import os
import secrets
import signal
import sys
import urllib.request

STOPPED = "stopped.log"
ANSWERED = "answered.log"


class Handler(http.server.BaseHTTPRequestHandler):
    def _send(self, body):
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._send({"object": "list", "data": [{"id": "standin", "object": "model"}]})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        self.rfile.read(length)
        reply = {"role": "assistant", "content": "Done. You can close this terminal."}
        self._send({"object": "chat.completion", "choices": [{"index": 0, "message": reply, "finish_reason": "stop"}]})

    def log_message(self, *args):
        pass


def serve(folder):
    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    # each start has its own id, as systemd gives each start of a unit its own InvocationID
    with open(os.path.join(folder, "port.tmp"), "w", encoding="utf-8") as f:
        f.write(f"{server.server_address[1]} {os.getpid()} {secrets.token_hex(16)}")
    os.replace(os.path.join(folder, "port.tmp"), os.path.join(folder, "port"))
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    server.serve_forever()


def _server(folder):
    """(port, pid, invocation id) of the stand-in server, or None."""
    try:
        with open(os.path.join(folder, "port"), encoding="utf-8") as f:
            port, pid, invocation = f.read().split()
        return int(port), int(pid), invocation
    except (OSError, ValueError):
        return None


def answers(folder):
    found = _server(folder)
    if found is None:
        return False
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{found[0]}/v1/models", timeout=2) as r:
            return r.status == 200
    except OSError:
        return False


def state(folder):
    if os.path.exists(os.path.join(folder, "failed")):
        return "failed"
    return "active" if answers(folder) else "inactive"


def installed(folder):
    """{id: name} of the installed models, as the list and the status name them."""
    with open(os.path.join(folder, "list.json"), encoding="utf-8") as f:
        return {r["id"]: r.get("name") or r["id"] for r in json.load(f) if r.get("installed")}


def status(folder):
    found = _server(folder)
    port = found[0] if found else 0
    now = state(folder)
    sub = {"active": "running", "failed": "failed"}.get(now, "dead")
    models = {
        rid: {"unit": now, "sub_state": sub, "endpoint": f"http://127.0.0.1:{port}/v1", "name": name}
        for rid, name in installed(folder).items()
    }
    # the model started last, as Omarchy keeps it (round 74)
    last = os.path.join(folder, "last")
    if not os.path.exists(last):
        return {"models": models}
    with open(last, encoding="utf-8") as f:
        return {"models": models, "last": f.read().strip()}


def stop(folder, recipe):
    with open(os.path.join(folder, STOPPED), "a", encoding="utf-8") as f:
        f.write(recipe + "\n")
    found = _server(folder)
    if found is None:
        return
    try:
        os.kill(found[1], signal.SIGTERM)
    except OSError:
        pass
    os.remove(os.path.join(folder, "port"))


def _answered(folder, body):
    """Each status answer's state, so a test acts only after a look has seen what it needs."""
    units = sorted({m["unit"] for m in body["models"].values()})
    with open(os.path.join(folder, ANSWERED), "a", encoding="utf-8") as f:
        f.write(" ".join(units) + "\n")


UNIT = "omarchy-agent-local-model-{}.service"


def systemctl(folder, args):
    """`systemctl --user show <unit> --property=…`: a unit systemd doesn't know reads inactive with no id, as systemd's
    own answer does; Omarchy's unit of an installed model reads its server's state and its last server's id, kept
    after that server ends, as systemd may keep a stopped unit's last InvocationID."""
    with open(os.path.join(folder, "systemctl.log"), "a", encoding="utf-8") as f:
        f.write(" ".join(args) + "\n")
    if args[:2] != ["--user", "show"] or len(args) < 3:
        print(f"standin systemctl: not stood in for: {' '.join(args)}", file=sys.stderr)
        return 2
    known = args[2] in {UNIT.format(rid) for rid in installed(folder)}
    found = _server(folder) if known else None
    up = known and state(folder) == "active"
    values = {"ActiveState": "active" if up else "inactive", "InvocationID": found[2] if found else ""}
    for prop in args[3:]:
        name = prop.removeprefix("--property=")
        print(f"{name}={values.get(name, '')}")
    return 0


def omarchy(folder, args):
    with open(os.path.join(folder, "calls.log"), "a", encoding="utf-8") as f:
        f.write(" ".join(args) + "\n")
    if args[:3] == ["models", "list", "--json"]:
        with open(os.path.join(folder, "list.json"), encoding="utf-8") as f:
            print(f.read())
        return 0
    if args[:3] == ["models", "status", "--json"]:
        body = status(folder)
        print(json.dumps(body))
        _answered(folder, body)
        return 0
    if args[:2] == ["models", "stop"] and len(args) == 3:
        stop(folder, args[2])
        return 0
    print(f"standin omarchy: not stood in for: {' '.join(args)}", file=sys.stderr)
    return 2


def main(argv):
    folder = os.environ.get("STANDIN_MODELS") or ""
    if not os.path.isdir(folder):
        print("standin_models: set STANDIN_MODELS to its folder", file=sys.stderr)
        return 2
    if argv[:1] == ["serve"]:
        serve(folder)
        return 0
    if argv[:1] == ["omarchy"]:
        return omarchy(folder, argv[1:])
    if argv[:1] == ["systemctl"]:
        return systemctl(folder, argv[1:])
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
