"""The trunk's copy gate (order 0144; Cowork 2026-12-31 11:46, after pair's two arms at the small base-v2 shape did not
copy at any loss): read at each of the trainer's evaluations from the copy probe (``train_base.evaluate``'s ``_copy``,
the loss on the repeat of a random half window, at the run's S) and the held-out mix.

Until it is passed, an evaluation after step 0 stops the run when:
- the mix or the copy is not finite;
- the copy rose across ``rise_evals`` evaluations in a row (each one higher) while the mix fell (each one lower), read
  on the evaluations at multiples of ``every`` only: at the 450M base's 10-step evaluations the rule would have
  stopped the base itself (at steps 220, 380 and 800, its noise), at its 250-step ones never, while pair's tied and
  separate arms both meet it at step 750;
- it is at or past ``by_step`` with no copy under ``bar`` yet.
A copy under ``bar`` at or before ``by_step`` passes the gate: it is recorded and never read again ("if it passes, it
runs on to the ceiling, and the gate is reported, not re-tested"). The trainer stops at the evaluation that fails the
gate and saves its slot there, so the checkpoint is that evaluation's step.

The gate keeps what it has seen, passed or why it stopped in its file (``<name>_gate.json`` beside the metrics) after
each evaluation, so a resumed run reads the same history; a run whose file says it stopped does not train on (a new
line decides). Off unless ``CB_COPY_GATE`` is set (``train_base``); nothing here imports torch.

Wired: ``validation/train_base.py`` imports it when ``CB_COPY_GATE`` is set (the kit's trunk sets it from
``validation/pod/trunk_0144.json``).
"""
from __future__ import annotations

import json
import math
import os

__wiring__ = "STANDALONE"

KEYS = ("bar", "by_step", "every", "rise_evals")


class CopyGate:
    def __init__(self, bar: float, by_step: int, every: int, rise_evals: int, path: str | None = None) -> None:
        self.bar, self.by_step, self.every, self.rise_evals = float(bar), int(by_step), int(every), int(rise_evals)
        if self.by_step <= 0 or self.every <= 0 or self.rise_evals < 2:
            raise ValueError(f"the copy gate needs by_step and every over 0 and rise_evals of 2 or more: {self.spec()}")
        self.path, self.seen, self.passed, self.stopped = path, [], None, None
        if path and os.path.exists(path):
            rec = json.load(open(path, encoding="utf-8"))
            self.seen, self.passed, self.stopped = rec.get("seen") or [], rec.get("passed"), rec.get("stopped")

    @classmethod
    def from_env(cls, text: str, path: str | None = None) -> "CopyGate":
        cfg = json.loads(text)
        missing = [k for k in KEYS if k not in cfg]
        if missing:
            raise ValueError(f"CB_COPY_GATE has no {', '.join(missing)}: {text}")
        return cls(*(cfg[k] for k in KEYS), path=path)

    def spec(self) -> dict:
        return {k: getattr(self, k) for k in KEYS}

    def see(self, step: int, copy: float, mix: float) -> str | None:
        """Why the run stops at this evaluation, or None (passed, or not yet decided)."""
        if self.passed or self.stopped or step <= 0:
            return self.stopped["why"] if self.stopped else None
        row = {"step": int(step), "copy": float(copy), "mix": float(mix)}
        self.seen.append(row)
        why = None
        if not (math.isfinite(row["copy"]) and math.isfinite(row["mix"])):
            why = f"at step {step} the mix ({mix}) or the copy ({copy}) is not finite"
        elif row["copy"] < self.bar and step <= self.by_step:
            self.passed = row
        else:
            on = [r for r in self.seen if r["step"] % self.every == 0][-self.rise_evals:]
            if (row in on and len(on) == self.rise_evals and all(a["copy"] < b["copy"] for a, b in zip(on, on[1:]))
                    and all(a["mix"] > b["mix"] for a, b in zip(on, on[1:]))):
                why = (f"the copy rose across {self.rise_evals} evaluations in a row while the mix fell: "
                       + ", ".join(f"step {r['step']} copy {r['copy']:.3f} mix {r['mix']:.4f}" for r in on))
            elif step >= self.by_step:
                why = f"no copy under {self.bar:g} by step {self.by_step}: at step {step} the copy is {copy:.3f}, the mix {mix:.4f}"
        if why:
            self.stopped = dict(row, why=why)
        self.save()
        return why

    def record(self) -> dict:
        return {"gate": self.spec(), "seen": self.seen, "passed": self.passed, "stopped": self.stopped}

    def save(self) -> None:
        if self.path:
            tmp = self.path + ".tmp"
            json.dump(self.record(), open(tmp, "w", encoding="utf-8"), indent=1)
            os.replace(tmp, self.path)
