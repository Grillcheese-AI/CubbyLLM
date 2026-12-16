"""cubby_serve/lab.py -- the Lab (order 0133): a live test bench for the owner at /lab, behind ``CB_LAB=1``.

The page (a React app, ``dashboard/lab/``, built into ``dashboard/lab/dist``) talks to these routes:

    GET  /lab, /lab/assets/...     the page
    GET  /lab/api/state            the trunks and their seats, the CB_ flags in effect, the uptime
    GET  /lab/api/models           base exports and adapters under $CUBBY_MODELS
    GET  /lab/api/body             the hormones now, the eight Plutchik scales, the last minutes as a series
    GET  /lab/api/live?since=N     the loop's events after N (the trace while a turn runs)
    GET  /lab/api/learning         the card's lock, the naps, the inner dialogue, the stress axes (`lab_learning`)
    POST /lab/api/turn             {text, settings}: one turn by the board's path, the Lab's settings for it only;
                                   the whole record back, with every loop event it emitted
    POST /lab/api/swap             {trunk, role, adapter}: another adapter on a seat, no restart
    POST /lab/api/ab               {text, a: {settings, swap}, b: {...}}: the same turn twice, side by side, then the
                                   seats as they were

Off unless ``CB_LAB=1``: then /lab paths are answered as before (the server's unknown path). Owner only: the audit
audience (the audit token, or behind cubby-auth an account with ``board:audit`` and ``lab:use``, which `auth_gate`
asks for on /lab). The page itself (/lab and /lab/assets/: its script and styles, no data) is served to whoever asks
while the Lab is on, since a browser fetches it without the token; every /lab/api route needs the owner.

The Lab changes nothing served: settings live in a context variable for the turn (`cubbyllm/emit/overrides.py`), a
Lab turn is not kept in the board's chat, and a swap is the owner's explicit act, shown on the page.

Wired: WIRED (`cubby_serve/get.py`, `cubby_serve/post.py`).
"""
from __future__ import annotations

import collections
import json
import os
import pathlib
import threading
import time

__wiring__ = "WIRED"

DIST = pathlib.Path(__file__).resolve().parents[1] / "dashboard" / "lab" / "dist"
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml",
         ".png": "image/png", ".json": "application/json", ".woff2": "font/woff2"}
_BODY: collections.deque = collections.deque(maxlen=900)      # (t, hormones): about 30 minutes at one sample per 2 s
_T0 = time.time()
_TURN = threading.Lock()                                       # one Lab turn (or A/B) at a time


def on() -> bool:
    return os.environ.get("CB_LAB", "0") == "1"


def mine(route: str) -> bool:
    return route == "/lab" or route.startswith("/lab/")


def _send(h, code: int, obj) -> None:
    from cubby_serve.events import _json_safe
    h._send(code, _json_safe(obj))


def _file(rel: str):
    p = (DIST / rel).resolve()
    if DIST.resolve() not in p.parents or not p.is_file():
        return None
    return p.read_bytes(), TYPES.get(p.suffix, "application/octet-stream")


def handle_get(h, brain, who: str) -> bool:
    """True when the path was the Lab's (answered); False otherwise."""
    route = h.path.split("?", 1)[0]
    if not on() or not mine(route):                # off: the server answers /lab as it always did
        return False
    if route in ("/lab", "/lab/") or route.startswith("/lab/assets/"):   # the page's code, no data: a browser
        got = _file("index.html" if route in ("/lab", "/lab/") else route[len("/lab/"):])   # fetches it tokenless
        h._raw(*((200, *got) if got else (404, b"the Lab is not built: cd dashboard/lab && npm ci && npm run build",
                                            "text/plain")))
        return True
    if who != "audit":
        _send(h, 403, {"error": "the Lab is the owner's (audit) only"})
        return True
    if route == "/lab/api/state":
        _send(h, 200, state(brain))
    elif route == "/lab/api/models":
        from cubbyllm.emit.seat_swap import scan_models
        from cubbyllm.local_paths import expand
        root = expand("$CUBBY_MODELS")
        _send(h, 200, scan_models(root) if root and os.path.isdir(root) else {"exports": [], "adapters": [],
                                                                               "error": "no models' folder"})
    elif route == "/lab/api/body":
        _send(h, 200, body(brain))
    elif route == "/lab/api/live":
        _send(h, 200, live(h.path))
    elif route == "/lab/api/learning":                 # orders 0130 and 0132 (step 3 of 0133)
        from cubby_serve.lab_learning import learning
        _send(h, 200, learning(brain))
    else:
        _send(h, 404, {"error": "unknown lab path"})
    return True


def handle_post(h, brain, who: str, req: dict) -> bool:
    route = h.path.split("?", 1)[0]
    if not on() or not mine(route):                # off: the server answers /lab as it always did
        return False
    if who != "audit":
        _send(h, 403, {"error": "the Lab is the owner's (audit) only"})
        return True
    try:
        if route == "/lab/api/turn":
            with _TURN:
                _send(h, 200, turn(h, brain, str(req.get("text") or ""), req.get("settings") or {}))
        elif route == "/lab/api/swap":
            with _TURN:
                _send(h, 200, swap(brain, req))
        elif route == "/lab/api/ab":
            with _TURN:
                _send(h, 200, ab(h, brain, req))
        else:
            _send(h, 404, {"error": "unknown lab path"})
    except (ValueError, KeyError, FileNotFoundError) as e:
        _send(h, 400, {"error": str(e)[:300]})
    return True


def state(brain) -> dict:
    from cubbyllm.emit.seat_swap import describe, find_trunks
    flags = {k: (v if len(v) <= 12 and "/" not in v and "\\" not in v else "(set)")
             for k, v in sorted(os.environ.items()) if k.startswith("CB_")}
    from cubby_serve.lab_learning import card
    return {"trunks": [describe(t) for t in find_trunks(brain)], "flags": flags, "card": card(),
            "uptime_s": round(time.time() - _T0), "built": (DIST / "index.html").is_file()}


def live(path: str) -> dict:
    """The loop's ring after ``since`` (at most 500 events); ``since=-1``: only where it ends now."""
    from cubby_serve.events import _LOOP_LOCK, _LOOP_RING
    try:
        since = int(path.split("since=", 1)[1].split("&")[0]) if "since=" in path else -1
    except ValueError:
        since = -1
    with _LOOP_LOCK:
        if since < 0:
            return {"next": _LOOP_RING[-1]["id"] if _LOOP_RING else 0, "events": []}
        evs = [e for e in _LOOP_RING if e["id"] > since][-500:]
    return {"next": evs[-1]["id"] if evs else since, "events": evs}


def body(brain) -> dict:
    chem = getattr(getattr(brain, "chat", None), "chem", None)
    if chem is None:
        return {"built": False, "series": []}
    now = dict(chem.to_dict())
    _BODY.append({"t": round(time.time(), 2), **{k: v for k, v in now.items() if isinstance(v, (int, float))}})
    out = {"built": True, "now": now, "series": list(_BODY), "emotion": getattr(chem, "dominant_emotion", None)}
    try:
        out["cube"] = [round(float(x), 4) for x in chem.cube()]       # (5-HT, DA, NE), Lövheim's axes
    except Exception:                                  # noqa: BLE001 -- an older body without the cube
        pass
    try:
        from cubbyllm.affect import mood
        out["scales"] = mood.scales(chem)
    except Exception as e:                                 # noqa: BLE001 -- the scales are a view, not the body
        out["scales_error"] = f"{type(e).__name__}: {e}"[:200]
    return out


class _Own(list):
    """The events of one Lab turn: those emitted on its thread, and their children wherever they are emitted. A
    board turn running at the same time, on its own thread, stays out."""

    def __init__(self):
        super().__init__()
        self.tid, self.ids = threading.get_ident(), set()

    def __call__(self, ev: dict) -> None:
        if threading.get_ident() == self.tid or ev.get("parent") in self.ids:
            self.ids.add(ev.get("id"))
            self.append(ev)


def turn(h, brain, text: str, settings: dict) -> dict:
    """One turn by the board's path (sense, route, ask loop or chat) under the Lab's settings, in the talk mode they
    name (or the conversation's); the record and the loop's events it emitted. Not kept in the board's chat: an
    experiment at another temperature is not the conversation there."""
    from cubby_serve import talk_turn
    from cubby_serve.post import _board_door              # order 0140: behind the harness when one is mounted
    from cubbyllm.emit.overrides import scope
    from cubbyllm.reasoning import events as ev
    from cubbyllm.speech import talk_mode
    if not text.strip():
        raise ValueError("an empty turn")
    settings = dict(settings or {})
    mode = settings.pop("talk_mode", None) or None
    if mode is not None and mode not in talk_mode.MODES:
        raise ValueError(f"talk_mode is one of {talk_mode.MODES}")
    req = {"use_ask": True}
    sink = _Own()
    ev.add_sink(sink)
    t0 = time.perf_counter()
    try:
        with scope(settings):
            if mode is None:
                rec = talk_turn.run(brain, text, lambda t: _board_door(h, brain, t, req, door="lab"))
            else:
                with talk_mode.during(mode):
                    rec = talk_turn.said(_board_door(h, brain, text, req, door="lab"), mode)
    finally:
        ev.remove_sink(sink)
    out = {"rec": rec, "events": list(sink), "ms": round(1000 * (time.perf_counter() - t0), 1),
           "settings": {**settings, **({"talk_mode": mode} if mode else {})}}
    body(brain)                                            # a sample right after the turn: the body's reply to it
    return out


def _adapter(name) -> str:
    """An adapter's folder from its name under $CUBBY_MODELS; never a path outside it."""
    from cubbyllm.local_paths import expand
    root = os.path.abspath(expand("$CUBBY_MODELS") or "")
    name = str(name or "").strip("/\\")
    path = os.path.abspath(os.path.join(root, name))
    if not name or not root or not path.startswith(root + os.sep):
        raise ValueError("an adapter is named by its folder under the models' folder")
    return path


def _trunk(brain, i):
    from cubbyllm.emit.seat_swap import find_trunks
    trunks = find_trunks(brain)
    i = int(i or 0)
    if not 0 <= i < len(trunks):
        raise ValueError(f"no trunk {i}; this server has {len(trunks)}")
    return trunks[i]


def swap(brain, req: dict) -> dict:
    from cubbyllm.emit.seat_swap import describe, swap_role
    from cubbyllm.emit.seats_450m import short_name
    t = _trunk(brain, req.get("trunk"))
    old = swap_role(t, str(req.get("role")), _adapter(req.get("adapter")))
    return {"trunk": describe(t), "replaced": short_name(old)}


def ab(h, brain, req: dict) -> dict:
    """The same text under two settings (and seat swaps), one after the other; the seats put back after each arm."""
    from cubbyllm.emit.seat_swap import swap_role
    text, out, undo = str(req.get("text") or ""), {}, []
    try:
        for arm in ("a", "b"):
            spec = req.get(arm) or {}
            sw = spec.get("swap")
            if sw:
                t = _trunk(brain, sw.get("trunk"))
                undo.append((t, str(sw.get("role")), swap_role(t, str(sw.get("role")), _adapter(sw.get("adapter")))))
            out[arm] = turn(h, brain, text, spec.get("settings") or {})
            out[arm]["swap"] = sw or None
            while undo:
                t, role, old = undo.pop()
                swap_role(t, role, old)
    finally:
        while undo:
            t, role, old = undo.pop()
            swap_role(t, role, old)
    return out


__all__ = ["ab", "body", "handle_get", "handle_post", "live", "mine", "on", "state", "swap", "turn"]
