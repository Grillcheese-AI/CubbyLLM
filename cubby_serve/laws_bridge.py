"""cubby_serve/laws_bridge.py -- the host reaches MoWM's law checks as a subprocess, JSON in and out (order 0145).

Cowork, 2026-12-23: "make ``mowm.laws`` importable without starting the GPU (lazy imports), and call it from the host
as a subprocess in MoWM's own env, JSON in and out, behind ``CB_REQUEST_KIND``". MoWM is not importable from
CubbyLLM's environment, and the dependency runs mowm -> cubbyllm, never the reverse, so the host runs
``python -m mowm.laws`` in MoWM's checkout with MoWM's own Python and keeps it open: one request a line, one verdict
a line. ``mount(brain)`` sets ``brain.laws`` when the flag is on and both folders resolve (``$CUBBY_MOWM``, the
checkout; ``$CUBBY_MOWM_PYTHON``, its interpreter, else the checkout's ``.venv``), with the facts in
``$CUBBY_LAW_FACTS``; otherwise nothing is mounted and a
make request answers "I can't check this yet" (``cubbyllm.worlds.request_world``). A checker that fails or answers
an error code gives ``cant_check``, never a pass.

Wired: WIRED (``cubby_serve.build.build_brain`` mounts it behind ``CB_REQUEST_KIND``).
"""
from __future__ import annotations

import json
import os
import subprocess
import threading
from types import SimpleNamespace

__wiring__ = "WIRED"


def _paths() -> tuple[str, str] | None:
    from cubbyllm.local_paths import value
    root = value("CUBBY_MOWM")
    if not root or not os.path.isdir(root):
        return None
    py = value("CUBBY_MOWM_PYTHON") or os.path.join(root, ".venv", "Scripts" if os.name == "nt" else "bin",
                                                     "python.exe" if os.name == "nt" else "python")
    return (root, py) if os.path.isfile(py) else None


class MowmLaws:
    """``(text, facts, body) -> {"verdict", "laws", "need", "body"}``, the laws as attribute records."""

    facts: dict = {}

    def __init__(self, root: str, python: str, timeout: float = 30.0):
        self.root, self.python, self.timeout = root, python, timeout
        self.proc, self.lock = None, threading.Lock()

    def _start(self):
        if self.proc is None or self.proc.poll() is not None:
            self.proc = subprocess.Popen([self.python, "-m", "mowm.laws"], cwd=self.root, stdin=subprocess.PIPE,
                                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                                         encoding="utf-8", bufsize=1)
        return self.proc

    def __call__(self, text: str, facts: dict | None, body: str, reading: dict | None = None) -> dict:
        """``reading``: a reader's roles for the guard to take in place of its rules' (0145's bench; MoWM's given)."""
        req = {"text": text, "facts": {k: list(v) for k, v in (facts or {}).items()} or None, "body": body}
        if reading is not None:
            req["reading"] = reading
        try:
            with self.lock:
                p = self._start()
                p.stdin.write(json.dumps(req, ensure_ascii=False) + "\n")
                p.stdin.flush()
                out = json.loads(p.stdout.readline() or "{}")
        except (OSError, ValueError) as e:
            out = {"error": type(e).__name__}
        if "verdict" not in out:
            return {"verdict": "cant_check", "laws": [], "body": body,
                    "need": [f"the reality world's law checks (they answered {out.get('error', 'nothing')})"]}
        out["laws"] = [SimpleNamespace(**v) for v in out["laws"]]
        return out

    def close(self):
        if self.proc is not None and self.proc.poll() is None:
            self.proc.stdin.close()
            self.proc.wait(timeout=5)


def mount(brain) -> bool:
    """Mount MoWM's law checks on the brain when ``CB_REQUEST_KIND=1`` and MoWM's folders resolve."""
    from cubbyllm.worlds import request_kind
    if not request_kind.on():
        return False
    found = _paths()
    if found is None:
        return False
    brain.laws = MowmLaws(*found)
    brain.laws.facts = load_facts()
    return True


def load_facts() -> dict:
    """The reality world's facts with their sources (``$CUBBY_LAW_FACTS``, built by
    ``validation/builders/law_facts_0145.py``); none when it is not there, so those checks can't check."""
    from cubbyllm.local_paths import value
    path = value("CUBBY_LAW_FACTS")
    if not path or not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return {k: tuple(v) for k, v in json.load(f).items()}
