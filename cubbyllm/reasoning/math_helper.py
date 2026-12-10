"""math_helper -- `paneer.math` (order 0119): SymPy in its own process, capped, proposing; the VM certifies.

`MathHelper().propose(text)` sends the text to a resident `math_worker` process (one spawn, many requests) and
returns its proposal, or a refusal: `{"ok": False, "why": ...}`. The worker parses with a grammar (never `eval`) and
computes with SymPy; it opens no file for writing, no socket and no subprocess (its audit hook). From outside, each
request gets a wall cap (`CAP_S`, 2 s) and a memory cap (`CAP_MB`): past either the process is killed, the request
is refused ("cap") and the next request starts a new process. A proposal is never an answer: `math_check` runs it in
the VM, and only what the VM checks is said.

Wired: STANDALONE (order 0119; behind `CB_MATH_HELPER=1` where the host calls it).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time

__wiring__ = "STANDALONE"

CAP_S = 2.0
CAP_MB = 768
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))     # the folder holding cubbyllm/


class MathHelper:
    def __init__(self, cap_s: float = CAP_S, cap_mb: int = CAP_MB, python: str | None = None):
        self.cap_s, self.cap_mb, self.python = cap_s, cap_mb, python or sys.executable
        self._proc = None
        self.spawns = 0

    def _start(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("CB_", "HF_", "OPENAI", "OPENROUTER"))}
        env["PYTHONPATH"] = ROOT
        self._proc = subprocess.Popen([self.python, "-u", "-m", "cubbyllm.reasoning.math_worker"], stdin=subprocess.PIPE,
                                      stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
                                      env=env, cwd=ROOT)
        self.spawns += 1
        ok = self._ask("1 + 1", warmup=True)               # the worker answers once SymPy is warm
        if not ok.get("ok"):
            raise RuntimeError(f"math worker did not start: {ok}")

    def _kill(self):
        if self._proc is not None:
            try:
                self._proc.kill()
                self._proc.wait(timeout=5)
            except Exception:                                # noqa: BLE001
                pass
        self._proc = None

    def _ask(self, text: str, warmup: bool = False) -> dict:
        import psutil
        p = self._proc
        p.stdin.write(json.dumps({"text": text}) + "\n")
        p.stdin.flush()
        box: dict = {}
        reader = threading.Thread(target=lambda: box.setdefault("line", p.stdout.readline()), daemon=True)
        reader.start()
        cap = 120.0 if warmup else self.cap_s
        t0, why = time.perf_counter(), None
        try:
            ps = psutil.Process(p.pid)
        except psutil.Error:
            ps = None
        while reader.is_alive():
            reader.join(0.02)
            if time.perf_counter() - t0 > cap:
                why = f"cap: over {cap:g} s"
                break
            try:
                if ps is not None and ps.memory_info().rss > self.cap_mb * 1024 * 1024:
                    why = f"cap: over {self.cap_mb} MB"
                    break
            except psutil.Error:
                break
        if why or not box.get("line"):
            self._kill()
            return {"ok": False, "why": why or "the worker stopped"}
        return json.loads(box["line"])

    def propose(self, text: str) -> dict:
        if self._proc is None or self._proc.poll() is not None:
            self._start()
        t0 = time.perf_counter()
        out = self._ask(text)
        out["helper_ms"] = round((time.perf_counter() - t0) * 1000, 2)
        return out

    def close(self):
        if self._proc is not None and self._proc.poll() is None:
            try:
                self._proc.stdin.close()
                self._proc.wait(timeout=5)
            except Exception:                                # noqa: BLE001
                self._kill()
        self._proc = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False
