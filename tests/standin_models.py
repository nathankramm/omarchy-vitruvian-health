#!/usr/bin/env python3
"""Stand-ins for Omarchy's local model (round 64, item 3), so no test ever starts the real one.

    standin_models.py serve DIR      an OpenAI-compatible server on 127.0.0.1: GET /v1/models and POST
                                     /v1/chat/completions, its port written to DIR/port; it runs until stopped
    standin_models.py omarchy ARGS   `omarchy models list|status|stop`, as Omarchy's own answers them, every call
                                     logged in DIR/calls.log: a model is "active" while the stand-in server answers
                                     GET /v1/models, "failed" when DIR/failed exists, else "inactive"; each
                                     status answer's state is logged in DIR/answered.log

DIR is $STANDIN_MODELS. list.json there is what `omarchy models list --json` prints."""

import http.server
import json
import os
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
    with open(os.path.join(folder, "port.tmp"), "w", encoding="utf-8") as f:
        f.write(f"{server.server_address[1]} {os.getpid()}")
    os.replace(os.path.join(folder, "port.tmp"), os.path.join(folder, "port"))
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    server.serve_forever()


def _server(folder):
    """(port, pid) of the stand-in server, or None."""
    try:
        with open(os.path.join(folder, "port"), encoding="utf-8") as f:
            port, pid = f.read().split()
        return int(port), int(pid)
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
    with open(os.path.join(folder, "list.json"), encoding="utf-8") as f:
        return [r["id"] for r in json.load(f) if r.get("installed")]


def status(folder):
    found = _server(folder)
    port = found[0] if found else 0
    now = state(folder)
    sub = {"active": "running", "failed": "failed"}.get(now, "dead")
    models = {
        rid: {"unit": now, "sub_state": sub, "endpoint": f"http://127.0.0.1:{port}/v1", "name": rid}
        for rid in installed(folder)
    }
    return {"models": models}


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
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
