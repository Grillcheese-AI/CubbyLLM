"""One watch, end to end (order 0096, behind ``CB_EYE=1``): an allowed local file -> CubeMind's analyzer (the bridge)
-> the watch record, kept in the store. A file Cubby has already watched with these settings and this CubeMind gives
back the record it made then, so a second watch neither re-counts the taste nor changes the record.

With ``CB_SNN_TIMELINE=1`` (order 0110) the bridge also returns each read frame's signal, and the record gains
``"snn"``: the frames through 0097's neurons, bound by scene (`cubbyllm.snn.timeline`). The settings then carry
``"frames": True``, so that record is kept under its own key; off, the record and its key are unchanged.

With ``CB_EYE_FEATURES=resnet18`` (order 0125) the frames go through ResNet-18 first (`cubbyllm.eye.features`); the
settings carry ``"features"`` (the encoder and where it ran), and CubeMind's taste is kept in its own files.

With ``CB_EYE_DECODE=vulkan`` (order 0129) the frames are decoded on the card and their features computed there; the
settings carry ``"decode"``, and the record says which decoder read the file (``"decoder"``: the card's, or OpenCV's
with the reason the card refused it).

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
    from ..snn import timeline
    if timeline.on():
        settings["frames"] = True
    from . import features as eye_features
    if eye_features.on():                                # order 0125: the frames through ResNet-18, its own key
        settings["features"] = eye_features.tag()
    from ..ops import grilly_video
    if grilly_video.on():                                # order 0129: decoded on the card, its own key
        settings["decode"] = grilly_video.KIND
    digest, version = R.sha256(path), commit()
    from ..snn import homeostasis
    keyed = dict(settings)
    if timeline.on() and homeostasis.on():               # order 0130: the braked record is not the plain one
        keyed["snn_balance"] = f"brake{int(homeostasis.brake_on())}-survival{int(homeostasis.survival_on())}"
    key = keep.key(digest, keyed, version)
    held = keep.get(key)
    if held is not None:
        return {"ok": True, "record": json.loads(held), "text": held, "cached": True}
    got = run(str(path), taste=eye_features.taste(keep.taste, settings), save=True, **settings)
    if not got.get("ok"):
        return {"ok": False, "error": got.get("error") or "could not watch"}
    rec = R.build(digest, got, settings, version, keep.nearest(got.get("fingerprint", ""), digest))
    if settings.get("frames"):
        rec = timeline.attach(rec, got.get("frames") or [])
    text = keep.add(key, rec, today or _dt.date.today().isoformat())
    return {"ok": True, "record": rec, "text": text, "cached": False}


if __name__ == "__main__":                                # python -m cubbyllm.eye.watch <video>
    import sys
    os.environ.setdefault("CB_EYE", "1")
    out = watch(sys.argv[1])
    print(out.get("text") or out)
