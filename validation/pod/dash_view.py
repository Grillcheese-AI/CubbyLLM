"""dash_view -- order 0182: the dashboard's page served on 127.0.0.1, from a state file or from the made sample.

    python validation/pod/dash_view.py --sample [--open] [--port 8790]     the made sample, at home, before any box
    python validation/pod/dash_view.py --state <dash_state.json> [...]    a state file (the box's, or one copied home)
    python validation/pod/dash_view.py --sample --out <page.html>         the page written to a file, nothing served
    python validation/pod/dash_view.py --s3 <prefix> --profile <sign-in> [--aws <aws.exe>]   the box's mirror, at home

It listens on 127.0.0.1 only: on the box the page is reached through Session Manager's port forwarding, never an
inbound rule. Each request reads the state again; the page fetches /parts.json every 20 seconds and swaps in
what changed, with no reload, so it follows the file. ``--s3`` reads the box's mirror (``dash_box``: the session's
``dash/state.json``, put every 5 minutes and at the end) through the ``aws`` command and a named sign-in, at most once
a minute: the page then outlives the box. A bare prefix takes the bucket from the git-ignored
``launch_0161.local.json``; no bucket is written here. Ctrl+C stops it. Standard library only.

Wired: STANDALONE (run by hand at home; on the box by the kit, 0182's step 2).
"""
from __future__ import annotations

import argparse
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import dash_page  # noqa: E402
import dash_sample  # noqa: E402
import dash_box  # noqa: E402
import dash_state  # noqa: E402

__wiring__ = "STANDALONE"

HOST = "127.0.0.1"                       # never 0.0.0.0: 0182, no inbound rule, the tunnel only


LOCAL = os.path.join(HERE, "launch_0161.local.json")


def s3_url(spec: str, local: str = LOCAL) -> str:
    """The mirror's address: ``s3://<bucket>/<prefix>`` as given, or a bare prefix with the local file's bucket."""
    if spec.startswith("s3://"):
        return spec.rstrip("/") + "/dash/state.json"
    with open(local, encoding="utf-8") as f:
        bucket = json.load(f)["bucket"]
    return f"s3://{bucket}/{spec.strip('/')}/dash/state.json"


def from_s3(url: str, profile: str, aws: str = "aws", every_s: float = 60, run=subprocess.run, clock=time.time):
    """A function giving the mirror's state, fetched again at most every ``every_s``; a failed fetch is an OSError
    (the page keeps its last frame and says since when it can't reach it). A box whose code sends no step line
    (before 33cd6078) gets it from the trainer's records the slot watcher puts under ``runs/`` (``slot_detail``)."""
    tmp, last, extra = os.path.join(tempfile.mkdtemp(prefix="dash_s3_"), "state.json"), [None], [{}]

    def get() -> dict:
        if last[0] is None or clock() - last[0] >= every_s:
            p = run([aws, "s3", "cp", url, tmp, "--profile", profile, "--only-show-errors"],
                    capture_output=True, text=True, timeout=120)
            if p.returncode != 0:
                raise OSError(f"the mirror could not be read ({(p.stderr or p.stdout).strip()[-200:]})")
            last[0] = clock()
            st = dash_state.load(tmp)
            if "latest" not in st:
                try:
                    extra[0] = slot_detail(url, profile, aws, os.path.dirname(tmp), run)
                except (OSError, ValueError, subprocess.SubprocessError):
                    pass                             # the page goes on without the step line
            else:
                extra[0] = {}
        st = dash_state.load(tmp)
        return {**st, **extra[0]} if "latest" not in st else st
    return get


def slot_detail(url: str, profile: str, aws: str, d: str, run=subprocess.run) -> dict:
    """The step line, the validation and the run's name from the newest ``runs/*/<name>_metrics.jsonl`` on S3 (put
    with each slot), with when it was put: ``latest_from``."""
    base = url[: -len("dash/state.json")] + "runs/"
    p = run([aws, "s3", "ls", base, "--recursive", "--profile", profile], capture_output=True, text=True, timeout=120)
    if p.returncode != 0:
        raise OSError(p.stderr[-200:])
    rows = [ln.split(None, 3) for ln in p.stdout.splitlines() if ln.strip().endswith("_metrics.jsonl")]
    if not rows:
        return {}
    day, hm, _size, key = max(rows, key=lambda r: (r[0], r[1]))
    local = os.path.join(d, "metrics.jsonl")
    bucket = url[len("s3://"):].split("/", 1)[0]
    q = run([aws, "s3", "cp", f"s3://{bucket}/{key}", local, "--profile", profile, "--only-show-errors"],
            capture_output=True, text=True, timeout=120)
    if q.returncode != 0:
        raise OSError(q.stderr[-200:])
    recs = [json.loads(x) for x in open(local, encoding="utf-8") if x.strip()]
    m = dash_box.from_metrics(recs)
    out = {k: m[k] for k in ("latest", "val_latest") if k in m}
    if out:
        out["run"] = dash_box.run_name(os.path.basename(key))
        out["latest_from"] = f"{day} {hm}"
    return out


def source(args) -> callable:
    """A function giving the current state: the sample's, the file's read again, or the S3 mirror's."""
    if args.sample:
        return dash_sample.sample_state
    if args.s3:
        return from_s3(s3_url(args.s3), args.profile, args.aws)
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
    which.add_argument("--s3", help="the box's mirror: s3://<bucket>/<prefix>, or a prefix (the local file's bucket)")
    ap.add_argument("--profile", help="(--s3) the sign-in that reads it, e.g. the launcher's")
    ap.add_argument("--aws", default="aws", help="(--s3) the aws command, where it is not on the PATH")
    ap.add_argument("--port", type=int, default=8790)
    ap.add_argument("--open", action="store_true", help="open the page in the browser")
    ap.add_argument("--out", help="write the page to this file and serve nothing")
    a = ap.parse_args(argv)
    if a.s3 and not a.profile:
        ap.error("--s3 needs --profile (a named sign-in; never root)")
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
