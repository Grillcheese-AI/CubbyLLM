"""One watch, end to end (order 0096, behind ``CB_EYE=1``): an allowed local file -> CubeMind's analyzer (the bridge)
-> the watch record, kept in the store. A file Cubby has already watched with these settings and this CubeMind gives
back the record it made then, so a second watch neither re-counts the taste nor changes the record.

The owner's folders: ``CUBBY_EYE_ALLOW`` (`;`-separated, from the local config); a path outside them is refused.

Wired: WIRED (`cubby_serve.watch`).
"""
from __future__ import annotations

import datetime as _dt
import json
import os
from pathlib import Path

from .. import local_paths
from ..bridges import eye_client
from . import record as R

__wiring__ = "WIRED"


def folders() -> list[Path]:
    raw = local_paths.value("CUBBY_EYE_ALLOW") or ""
    return [Path(x).resolve() for x in raw.split(";") if x.strip()]


def allowed(path) -> bool:
    """True when `path` is a file inside one of the owner's folders (links and `..` resolved first)."""
    try:
        p = Path(path).resolve(strict=True)
    except (OSError, RuntimeError):
        return False
    return p.is_file() and any(p.is_relative_to(f) for f in folders())


def store() -> R.Store | None:
    got = local_paths.value("CUBBY_EYE_STORE")
    return R.Store(got) if got else None


def watch(path, *, keep: R.Store | None = None, run=eye_client.run, commit=eye_client.commit,
          today: str | None = None, settings: dict | None = None) -> dict:
    """-> {"ok": True, "record": dict, "text": the record as stored, "cached": bool} or {"ok": False, "error": ...}.
    `run` and `commit` are the bridge's (tests hand in their own)."""
    keep = keep if keep is not None else store()
    if keep is None:
        return {"ok": False, "error": eye_client.NOT_CONNECTED}
    if not allowed(path):
        return {"ok": False, "error": "not in the folders I may watch"}
    settings = dict(settings or R.SETTINGS)
    digest, version = R.sha256(path), commit()
    key = keep.key(digest, settings, version)
    held = keep.get(key)
    if held is not None:
        return {"ok": True, "record": json.loads(held), "text": held, "cached": True}
    got = run(str(path), taste=keep.taste, save=True, **settings)
    if not got.get("ok"):
        return {"ok": False, "error": got.get("error") or "could not watch"}
    rec = R.build(digest, got, settings, version, keep.nearest(got.get("fingerprint", ""), digest))
    text = keep.add(key, rec, today or _dt.date.today().isoformat())
    return {"ok": True, "record": rec, "text": text, "cached": False}


if __name__ == "__main__":                                # python -m cubbyllm.eye.watch <video>
    import sys
    os.environ.setdefault("CB_EYE", "1")
    out = watch(sys.argv[1])
    print(out.get("text") or out)
