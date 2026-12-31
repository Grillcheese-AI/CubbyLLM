"""gen_probe_0182 -- order 0182's generation probes, as the trainer runs them and the dashboard reads them.

The set is Cowork's (``validation/pod/probes_0182.json``, version 1, written fresh for this order; pinned by sha256 in
its test): 69 probes in item 5's eight styles, 16 of them the ``small`` set. The trainer (``CB_GEN_SET=<the file>``,
off by default) runs the small set every ``CB_GEN`` steps (500) and the full set at each checkpoint, and logs each run
in its metrics as ``{"step", "gen": [...], "set", "gen_s"}``, which ``dash_box`` puts on the page.

- **The text the model is given** is the house chat form (``shard_0109``, order 0079): ``User: ...`` and
  ``Cubby: ...`` turn by turn, ending ``Cubby:``. A multi-turn probe gives its ``turns`` (the last is the user's);
  any other gives its ``prompt`` as the user's turn.
- **The record** is the page's: style, id, lang, prompt, output; ``turns`` and ``at_turn`` (the probe's ``depth``) on
  a multi-turn probe; ``ref`` and ``expect_lang`` where the probe has them. Nothing compares the output with ``ref``.
- **The interval** (item 5): if the small set's time is more than 3% of the wall time between two small runs, the
  interval widens to the smallest multiple of 500 that keeps 3%, and says so in a ``gen_every`` record; it never
  narrows below 500. A full set run in between (at a checkpoint) is left out of that wall time.
- **The plan for a long run** (``plan``, Cowork's rulings A and B, 2026-12-31 00:47): from the two sets' seconds,
  timed once on a checkpoint (``time_probe_0182.py``), and a step's seconds, the 3% covers every probe: the small set
  every 500 steps (widened if it alone can't fit) and the full set at every ``k``-th checkpoint, ``k`` the smallest
  that keeps the whole share at 3% or under. The run's last full set is once a run and outside the share.

Wired: STANDALONE (``validation/train_base.py`` imports it when ``CB_GEN_SET`` is set; never ``cubbyllm/``).
"""
from __future__ import annotations

import json
import math
import os
import time

__wiring__ = "STANDALONE"

SET = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pod", "probes_0182.json")
SHARE_MAX = 0.03
WHO = {"user": "User", "assistant": "Cubby"}


def load(path: str = SET) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def text(p: dict) -> str:
    """The model's input, in the house chat form, ending where Cubby speaks."""
    turns = p.get("turns") or [{"who": "user", "text": p["prompt"]}]
    return "\n".join(f"{WHO[t['who']]}: {t['text'].strip()}" for t in turns) + "\nCubby:"


def record(p: dict, output: str) -> dict:
    rec = {k: p[k] for k in ("style", "id", "lang", "prompt")} | {"output": output.strip()}
    if p.get("turns"):
        rec.update(turns=p["turns"], at_turn=p.get("depth"))
    rec.update({k: p[k] for k in ("ref", "expect_lang") if p.get(k)})
    return rec


class Probe:
    """The small set every ``every`` steps, the full set when asked; each run logged; the interval kept to 3%."""

    def __init__(self, path: str = SET, every: int = 500, share_max: float = SHARE_MAX, clock=time.perf_counter):
        d = load(path)
        small = set(d["small"])
        self.full, self.small = d["probes"], [p for p in d["probes"] if p["id"] in small]
        self.base = self.every = int(every)
        self.share_max, self.clock = share_max, clock
        self.last = None                             # (the step, the clock) at the end of the last small run
        self.between = 0.0                           # full-set seconds since then

    def due(self, step: int, total: int) -> bool:
        return bool(self.every) and step > 0 and (step % self.every == 0 or step == total)

    def run(self, step: int, gen, log, which: str = "small") -> list[dict]:
        """``gen(texts) -> outputs``; logs the run and, for the small set, the interval."""
        probes = self.small if which == "small" else self.full
        t0 = self.clock()
        outs = gen([text(p) for p in probes])
        took = self.clock() - t0
        recs = [record(p, o) for p, o in zip(probes, outs)]
        log({"step": step, "gen": recs, "set": which, "gen_s": round(took, 3)})
        if which != "small":
            self.between += took
            return recs
        end = self.clock()
        if self.last is not None and step > self.last[0]:
            wall = end - self.last[1] - self.between
            train_per_step = max(wall - took, 1e-9) / (step - self.last[0])
            share = took / wall if wall > 0 else 0.0
            if share > self.share_max:               # the fewest steps between runs that keep the share at 3%
                need = took * (1 - self.share_max) / (self.share_max * train_per_step)
                self.every = max(self.every, self.base * math.ceil(need / self.base))
            log({"event": "gen_every", "step": step, "every": self.every, "share_pct": round(100 * share, 2),
                 "widened": self.every > self.base})
        self.last, self.between = (step, end), 0.0
        return recs


def plan(small_s: float, full_s: float, step_s: float, ckpt_min: float, every: int = 500,
         share_max: float = SHARE_MAX, k_max: int = 1000) -> dict:
    """The small set's interval and the full set's ``k`` (every k-th checkpoint) that keep every probe's share of the
    wall time at ``share_max`` or under; ``share_pct`` is that whole share. Probe seconds per training second must
    stay under ``share_max / (1 - share_max)``. The interval widens by ``every`` up to 1,000 times; if nothing then
    fits (the full set too dear even every ``k_max`` checkpoints), ``fits`` is false and nothing is planned."""
    budget, ckpt_s, base = share_max / (1 - share_max), 60.0 * ckpt_min, int(every)
    for e in range(base, 1001 * base, base):
        small = small_s / (e * step_s)
        if small >= budget:
            continue
        k = max(1, math.ceil(full_s / ((budget - small) * ckpt_s) - 1e-9)) if full_s > 0 else 1
        if k > k_max:
            continue
        full = full_s / (k * ckpt_s)
        pct = lambda x: round(100 * x / (1 + small + full), 2)  # noqa: E731
        return {"fits": True, "every": e, "full_every": k, "share_pct": pct(small + full), "small_pct": pct(small),
                "full_pct": pct(full), "widened": e > base}
    return {"fits": False, "every": None, "full_every": None, "share_pct": None, "widened": True,
            "why": f"no interval up to {1000 * base:,} steps and no k up to {k_max} keeps {100 * share_max:.0f}%"}
