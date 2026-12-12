"""eye_client -- CubbyLLM's side of the eye bridge (order 0096, behind ``CB_EYE=1``): CubeMind's scene analyzer run on one
local video file, in a process of its own (`eye_runner.py`, under CubeMind's own Python), with a time limit; what the
analyzer returns is read back as a dict. No network, no import of CubeMind here.

Where CubeMind is comes from the local config (`cubbyllm.local_paths`), never from the repo:
  ``CUBBY_CUBEMIND``         the CubeMind checkout;
  ``CUBBY_CUBEMIND_PYTHON``  its Python (default: the checkout's ``.venv``).
Missing either: ``{"ok": False, "error": "not connected"}``. A file that will not decode, a crash or the time limit:
``{"ok": False, "error": "could not watch: ..."}``. Never a made-up result.

Wired: WIRED (`cubbyllm.eye.watch`).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from .. import local_paths

__wiring__ = "WIRED"

RUNNER = Path(__file__).with_name("eye_runner.py")
NOT_CONNECTED = "not connected"
TIMEOUT_S = 300.0                                        # the order's 5-minute 720p clip is watched in 60 s at most


def on() -> bool:
    """``CB_EYE=1``: Cubby's eye is wired (off by default)."""
    return os.environ.get("CB_EYE", "0") == "1"


def checkout() -> Path | None:
    got = local_paths.value("CUBBY_CUBEMIND")
    return Path(got) if got and Path(got, "cubemind", "perception", "scene.py").is_file() else None


def python() -> Path | None:
    home = checkout()
    if home is None:
        return None
    named = local_paths.value("CUBBY_CUBEMIND_PYTHON")
    cands = [Path(named)] if named else [home / ".venv" / "Scripts" / "python.exe", home / ".venv" / "bin" / "python"]
    return next((p for p in cands if p.is_file()), None)


def commit() -> str | None:
    """CubeMind's commit, short; None when there is no checkout or no git."""
    home = checkout()
    if home is None:
        return None
    try:
        out = subprocess.run(["git", "-C", str(home), "rev-parse", "--short=12", "HEAD"], capture_output=True,
                             text=True, timeout=20)
        return out.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def run(path: str, *, subsample: int = 0, max_frames: int = 0, cap_frames: int = 6000, seed: int = 42,
        taste: str | None = None, save: bool = False, timeout: float = TIMEOUT_S, threads: int = 6,
        frames: bool = False, features: str | None = None, decode: str | None = None) -> dict:
    """CubeMind's analyzer on `path` -> its result (`eye_runner.watch`'s dict, `ok` True) or `ok` False with the
    error. `taste` is a file prefix for CubeMind's taste; `save` writes it back after the watch. `frames` (order 0110)
    also returns each read frame's signal. `features` (order 0125, `cubbyllm.eye.features.tag()`): the read frames
    are encoded first, in a process of their own, and the analyzer reads their features (the result's ``encoder``
    says what that cost); None: as before. `decode` (order 0129, "vulkan"): the frames are decoded on the card and
    every feature computed there (the grid statistics, or the ResNet with `features`), and the runner gets them with
    the file's timeline; a file the card's decoder refuses is read by OpenCV as before. The result's ``decoder`` says
    which read it (and why not the card). None: as before."""
    home, py = checkout(), python()
    if home is None or py is None:
        return {"ok": False, "error": NOT_CONNECTED}
    if not Path(path).is_file():
        return {"ok": False, "error": "could not watch: no such file"}
    fed, decoder = None, None
    if decode:
        from ..eye import features as eye_features
        fed = eye_features.run(str(path), subsample=subsample, max_frames=max_frames, cap_frames=cap_frames,
                               timeout=timeout, threads=threads, decode=decode,
                               kind=eye_features.KIND if features else "grid")
        if fed.get("ok"):
            decoder = {"name": decode}
        elif "refused" in fed:                           # the card's decoder does not read it: OpenCV does, as before
            decoder, fed = {"name": "opencv", "refused": fed["refused"]}, None
        else:
            return {"ok": False, "error": f"could not watch: {fed.get('error') or 'features'}"}
    if features and fed is None:
        from ..eye import features as eye_features
        fed = eye_features.run(str(path), subsample=subsample, max_frames=max_frames, cap_frames=cap_frames,
                               timeout=timeout, threads=threads)
        if not fed.get("ok"):
            return {"ok": False, "error": f"could not watch: {fed.get('error') or 'features'}"}
    if fed:
        subsample, max_frames = fed["subsample"], fed["max_frames"]
    env = dict(os.environ, PYTHONPATH=str(home), OMP_NUM_THREADS=str(threads), OPENBLAS_NUM_THREADS=str(threads),
               MKL_NUM_THREADS=str(threads), PYTHONIOENCODING="utf-8")
    fd, out = tempfile.mkstemp(suffix=".json", prefix="eye_")
    os.close(fd)
    cmd = [str(py), str(RUNNER), str(path), out, "--subsample", str(subsample), "--max-frames", str(max_frames),
           "--cap-frames", str(cap_frames), "--seed", str(seed)]
    if taste:
        cmd += ["--taste", str(taste)] + (["--save"] if save else [])
    if frames:
        cmd.append("--frames")
    if fed:
        cmd += ["--features", fed["features"]]
    if fed and fed.get("timeline"):
        cmd += ["--timeline", json.dumps(fed["timeline"], sort_keys=True)]
    try:
        proc = subprocess.run(cmd, cwd=str(home), env=env, capture_output=True, text=True, timeout=timeout)
        try:
            got = json.loads(Path(out).read_text(encoding="utf-8") or "{}")
        except (OSError, ValueError):
            got = {}
        if not got:
            tail = (proc.stderr or "").strip().splitlines()[-1:] or [f"exit {proc.returncode}"]
            return {"ok": False, "error": f"could not watch: {tail[0][:200]}"}
        if not got.get("ok"):
            got["error"] = f"could not watch: {got.get('error') or 'unknown'}"
        elif fed:
            got["encoder"] = {k: v for k, v in fed.items() if k not in ("ok", "features", "timeline")}
        if decoder is not None and got.get("ok"):
            got["decoder"] = decoder
        return got
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"could not watch: over the time limit ({timeout:.0f} s)"}
    except OSError as e:
        return {"ok": False, "error": f"could not watch: {e}"[:200]}
    finally:
        for tmp in [out] + ([fed["features"]] if fed else []):
            try:
                os.unlink(tmp)
            except OSError:
                pass


if __name__ == "__main__":                                # python -m cubbyllm.bridges.eye_client <video>: one raw run
    print(json.dumps(run(sys.argv[1]), indent=1, sort_keys=True))
