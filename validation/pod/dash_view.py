"""dash_view -- order 0182: the dashboard's page served on 127.0.0.1, from a state file or from the made sample.

    python validation/pod/dash_view.py --sample [--open] [--port 8790]     the made sample, at home, before any box
    python validation/pod/dash_view.py --state <dash_state.json> [...]    a state file (the box's, or one copied home)
    python validation/pod/dash_view.py --sample --out <page.html>         the page written to a file, nothing served

It listens on 127.0.0.1 only: on the box the page is reached through Session Manager's port forwarding, never an
inbound rule. Each request reads the state again; the page fetches /parts.json every 20 seconds and swaps in
what changed, with no reload, so it follows the file. Reading the state from S3
(the box's mirror, when no box is up) is 0182's step 2. Ctrl+C stops it. Standard library only.

Wired: STANDALONE (run by hand at home; on the box by the kit, 0182's step 2).
"""
from __future__ import annotations

import argparse
import http.server
import json
import os
import sys
import threading
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import dash_page  # noqa: E402
import dash_sample  # noqa: E402
import dash_state  # noqa: E402

__wiring__ = "STANDALONE"

HOST = "127.0.0.1"                       # never 0.0.0.0: 0182, no inbound rule, the tunnel only


def source(args) -> callable:
    """A function giving the current state: the sample's, or the file's read again."""
    if args.sample:
        return dash_sample.sample_state
    return lambda: dash_state.load(args.state)


def make_server(get_state, port: int = 8790) -> http.server.ThreadingHTTPServer:
    class Page(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            path = self.path.split("?", 1)[0]
            if path not in ("/", "/parts.json", "/state.json"):
                return self._send(404, "text/plain; charset=utf-8", b"not here: /, /parts.json and /state.json only")
            try:
                st = get_state()
            except (OSError, ValueError) as err:
                return self._send(503, "text/plain; charset=utf-8", f"no state to show yet: {err}".encode())
            if path == "/parts.json":          # the page swaps these in place: no reload (Nick, 2026-12-30)
                return self._send(200, "application/json", json.dumps(dash_page.parts(st)).encode("utf-8"))
            if path == "/state.json":
                return self._send(200, "application/json", json.dumps(st, ensure_ascii=False).encode("utf-8"))
            self._send(200, "text/html; charset=utf-8", dash_page.render(st, live=True).encode("utf-8"))

        def _send(self, code: int, kind: str, body: bytes):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):          # quiet: the page polls /parts.json
            pass

    class Server(http.server.ThreadingHTTPServer):
        allow_reuse_address = os.name != "nt"   # on Windows it lets a second server take a bound port silently

    return Server((HOST, port), Page)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="order 0182's dashboard page, on 127.0.0.1")
    which = ap.add_mutually_exclusive_group(required=True)
    which.add_argument("--sample", action="store_true", help="the made sample (says 'sample' in every view)")
    which.add_argument("--state", help="a state file")
    ap.add_argument("--port", type=int, default=8790)
    ap.add_argument("--open", action="store_true", help="open the page in the browser")
    ap.add_argument("--out", help="write the page to this file and serve nothing")
    a = ap.parse_args(argv)
    get = source(a)
    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="\n") as f:
            f.write(dash_page.render(get()))
        print(f"written: {a.out}")
        return 0
    srv = make_server(get, a.port)
    url = f"http://{HOST}:{srv.server_address[1]}/"
    print(f"the page: {url}  (Ctrl+C stops it)", flush=True)
    if a.open:
        threading.Timer(0.5, webbrowser.open, args=(url,)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
