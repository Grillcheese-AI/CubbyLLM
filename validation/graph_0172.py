"""validation/graph_0172.py -- order 0172 (reopened, item 1): every class a booted brain holds, found by walking its
object graph, not read off a list. `tests/serve/test_session_places_0172.py` scans the code of each class found
(its own methods and its bases', inside ``cubbyllm/`` and ``cubby_serve/``) for the writes it makes on itself.

- `classes(root)`: walks from `root` through objects' attributes (``__dict__``, ``__slots__``), containers (the first
  `SAMPLE` items of a large one, which a store's rows repeat), bound methods, ``functools.partial``s and closures; it
  never walks into a module, a class, or numpy and torch values. Each class of ``cubbyllm`` or ``cubby_serve`` met is
  kept, with its bases of those packages (`mro`).
- ``main``: boots the served brain (the `cubby` preset, `served_preset.boot`), with ``CB_API_ROLES=1`` and ``--also``'s
  flags as order 0172's read sets them, walks it, then runs 0172's two-session turns (`read_0172.TURNS`, through
  `rule_api.turn` as that read does) and walks it again, for what a turn mounts lazily (the rule store, its
  sessions); it writes the classes of both walks (``--out``; each class says when it was met), under the card lock.

    python validation/graph_0172.py --out validation/logs/graph_0172_<date>.json [--also]

Wired: STANDALONE (validation; the test reads its output).
"""
from __future__ import annotations

import argparse
import collections
import functools
import json
import os
import pathlib
import sys
import time
import types

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
__wiring__ = "STANDALONE"

PACKAGES = ("cubbyllm", "cubby_serve")
SAMPLE = 2000
_SKIP_MODULES = ("numpy", "torch", "grilly", "tokenizers", "sqlite3", "threading", "_thread", "socket", "ssl", "io")
_ATOMS = (type(None), bool, int, float, complex, str, bytes, bytearray, range, slice)


def ours(t: type) -> bool:
    return str(getattr(t, "__module__", "") or "").split(".")[0] in PACKAGES


def _children(o):
    if isinstance(o, dict):
        for i, (k, v) in enumerate(o.items()):
            if i >= SAMPLE:
                return
            yield k
            yield v
        return
    if isinstance(o, (list, tuple, set, frozenset, collections.deque)):
        for i, v in enumerate(o):
            if i >= SAMPLE:
                return
            yield v
        return
    if isinstance(o, types.MethodType):
        yield o.__self__
        yield o.__func__
        return
    if isinstance(o, functools.partial):
        yield o.func
        yield from o.args
        yield from o.keywords.values()
        return
    if isinstance(o, types.FunctionType):
        for c in o.__closure__ or ():
            try:
                yield c.cell_contents
            except ValueError:
                pass
        yield from (o.__defaults__ or ())
        return
    d = getattr(o, "__dict__", None)
    if isinstance(d, dict):
        yield from d.values()
    for s in getattr(type(o), "__slots__", ()) or ():
        if isinstance(s, str) and hasattr(o, s):
            yield getattr(o, s)


def classes(root, limit: int = 2_000_000) -> dict:
    """{qualified name: {"module", "mro", "n"}} of every class of ``cubbyllm`` / ``cubby_serve`` reachable from `root`."""
    seen, out, todo = set(), {}, [root]
    while todo and len(seen) < limit:
        o = todo.pop()
        if isinstance(o, _ATOMS) or id(o) in seen:
            continue
        seen.add(id(o))
        t = type(o)
        if isinstance(o, (types.ModuleType, type)) or str(getattr(t, "__module__", "")).split(".")[0] in _SKIP_MODULES:
            continue
        if ours(t):
            key = f"{t.__module__}.{t.__qualname__}"
            got = out.setdefault(key, {"module": t.__module__, "name": t.__qualname__, "n": 0,
                                       "mro": [f"{b.__module__}.{b.__qualname__}" for b in t.__mro__[1:] if ours(b)]})
            got["n"] += 1
        try:
            todo.extend(_children(o))
        except Exception:                                 # an object whose attributes cannot be listed: not walked
            continue
    return out


def _row_floats(brain):
    """The floats one fact's encoder row takes in the loop's world (an overlay's cost a fact, beside its text)."""
    enc = getattr(getattr(getattr(brain, "ask_loop", None), "world", None), "enc", None)
    k, l = getattr(enc, "k", None), getattr(enc, "l", None)  # noqa: E741
    return k * l if k and l else None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--also", action="store_true", help="0172's read's --also flags on top")
    a = ap.parse_args(argv)
    import bench_loop_wrongs_0150 as B
    from off_0140 import fresh_store
    from read_0172 import ALSO
    from cubbyllm.card_lock import hold
    os.environ["CB_API_ROLES"] = "1"
    if a.also:
        os.environ.update(ALSO)
    out = pathlib.Path(a.out)
    from read_0172 import TURNS, Handler
    from cubby_serve import post, rule_api
    with hold("code-a: 0172 the booted brain's classes"):
        t0 = time.perf_counter()
        brain = B.boot_served(fresh_store(str(out)) + ("--history", str(out.with_suffix(".history.jsonl"))), log=str(out))
        boot_s = time.perf_counter() - t0
        found = {k: dict(v, when="boot") for k, v in classes(brain).items()}
        h, sids = Handler(), {}
        for who, text in TURNS:
            req = {"messages": [{"role": "user", "content": text}], "use_ask": True}
            if who in sids:
                req["session"] = sids[who]
            _code, rec = rule_api.turn(h, brain, req, lambda u, req=req: post._board_turn(h, brain, u, req))
            sids.setdefault(who, rec.get("session"))
        for k, v in classes(brain).items():
            found.setdefault(k, dict(v, when="after the turns"))
    meta = {"order": "0172", "started": time.strftime("%Y-%m-%d %H:%M:%S"), "boot_s": round(boot_s),
            "flags": {k: v for k, v in sorted(os.environ.items()) if k.startswith("CB_")},
            "preset": __import__("served_preset").record(), "n_classes": len(found), "turns": len(TURNS),
            "row_floats": _row_floats(brain)}
    out.write_text(json.dumps({"meta": meta, "classes": found}, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"n_classes": len(found)}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
