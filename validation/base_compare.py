"""base_compare -- ``train_base.py`` beside a reference run, at every evaluation (order 0108; on with ``CB_COMPARE``).

``CB_COMPARE=<metrics.jsonl>``: a finished run's metrics (``base450m_metrics.jsonl``: a ``{"step", "val"}`` record at
each of its evaluations). At each evaluation of this run, the reference's held-out mix and ``copy`` at the same step
are printed beside this run's, with the difference, and logged as ``{"step", "compare"}``. A step the reference did not
evaluate is compared with its nearest earlier evaluation, and the line says which step. A resumed session's repeated
steps replace the earlier ones; a session that started over (a step-1 record) drops everything before it.

``CB_STOP_AT=<step>`` with ``CB_STOP_MARGIN=<m>`` (0108's stop rule): at the first evaluation at or after that step,
if this run's mix is more than ``m`` above the reference's, the run saves and stops (``stop`` returns the reason).
Off (unset), nothing is read and nothing changes.

``halt_record`` and ``arm_verdict`` serve 0108's three short arms (``CB_HALT_AT``): the record a halted run writes
(``<name>_halted.json``) and the order's lines read against the three records.

Wired: STANDALONE (``validation/train_base.py`` imports it under ``CB_COMPARE``).
"""
from __future__ import annotations

import bisect
import hashlib
import json
import math
import os
import statistics

__wiring__ = "STANDALONE"


def cache_manifest(cache: str) -> str:
    """A token cache's identity: SHA-256 over its pinning files (``_sizes``, ``_align``, ``_holdout``, ``_subset``)
    and every shard's name and byte size (the shards themselves are 15 GB; a subset differing in a block differs in
    ``_subset.json`` or a size). The same cache prints the same hash on every card."""
    h = hashlib.sha256()
    if not cache or not os.path.isdir(cache):
        return "no-cache"
    for f in ("_sizes.json", "_align.json", "_holdout.json", "_subset.json"):
        p = os.path.join(cache, f)
        if os.path.exists(p):
            h.update(f.encode() + b"\0" + json.dumps(json.load(open(p, encoding="utf-8")), sort_keys=True).encode())
    for f in sorted(os.listdir(cache)):
        if f.endswith(".u32") and " (" not in f:
            h.update(f"{f}:{os.path.getsize(os.path.join(cache, f))}".encode())
    return h.hexdigest()


class Reference:
    def __init__(self, path: str, stop_at: int = 0, margin: float = 0.0, start: int = 0):
        self.val = {}
        for line in open(path, encoding="utf-8"):
            r = json.loads(line) if line.strip() else {}
            if r.get("step") == 1 and "loss" in r:   # a session started over from step 0: what came before is not the run
                self.val.clear()                      #   (base450m_cont's file opens with a 131k-a-step start abandoned at step 50)
            if "val" in r and isinstance(r["val"], dict) and "_mix" in r["val"]:
                self.val[int(r["step"])] = r["val"]
        if not self.val:
            raise SystemExit(f"CB_COMPARE: no evaluations in {path}")
        self.steps = sorted(self.val)
        # a run resumed at or past stop_at had its check in the session that reached it (a run it stopped never
        # resumes: train_base keeps <name>_stopped.json); the rule is one check, at the first evaluation at or after
        self.path, self.stop_at, self.margin = path, int(stop_at), float(margin)
        self.checked = bool(self.stop_at) and int(start) >= self.stop_at

    def at(self, step: int):
        """The reference's evaluation at ``step``, or at its nearest earlier one: (its step, its val) or None."""
        i = bisect.bisect_right(self.steps, step) - 1
        return (self.steps[i], self.val[self.steps[i]]) if i >= 0 else None

    def compare(self, step: int, ev: dict) -> dict:
        got = self.at(step)
        if got is None:
            return {"ref_step": None}
        s, v = got
        return {"ref_step": s, "ref_mix": v["_mix"], "mix_diff": ev["_mix"] - v["_mix"],
                "ref_copy": v.get("_copy"), "copy_diff": (ev["_copy"] - v["_copy"]) if "_copy" in v and "_copy" in ev
                else None}

    @staticmethod
    def line(step: int, c: dict) -> str:
        if c.get("ref_step") is None:
            return f"  [ref] step {step}: the reference has no evaluation this early"
        at = "" if c["ref_step"] == step else f" (its step {c['ref_step']})"
        cp = "" if c.get("copy_diff") is None else f"  copy {c['ref_copy']:.3f} ({c['copy_diff']:+.3f})"
        return f"  [ref] step {step}  today's mix {c['ref_mix']:.4f}{at}  this run {c['mix_diff']:+.4f}{cp}"

    def stop(self, step: int, c: dict):
        """The stop rule's reason to stop at this evaluation, or None (checked once, at the first eval >= stop_at)."""
        if not self.stop_at or self.checked or step < self.stop_at or c.get("ref_step") is None:
            return None
        self.checked = True
        if c["mix_diff"] > self.margin:
            return (f"stop rule: at step {step} the held-out mix is {c['mix_diff']:+.4f} against today's "
                    f"(line +{self.margin}); saving and stopping")
        return None


# order 0108's lines for the short arms, fixed in the order: the median logged gradient norm from step 300 at most the
# clip, the held-out mix at step 2,000 at most today's 3.1196 + 0.05; within 0.02 of each other, Nick chooses
GN_LINE, MIX_LINE, TIE = 1.0, 3.1696, 0.02


def halt_record(metrics_path: str, step: int, ev: dict, c: dict | None = None, gn_from: int = 300) -> dict:
    """What a halted run writes: the step's evaluation, the [ref] comparison and the median of the gradient norms
    logged from ``gn_from`` to ``step`` (this run's metrics file; a resumed session's repeats replace, a start over
    from step 1 drops what came before)."""
    gn = {}
    for line in open(metrics_path, encoding="utf-8"):
        r = json.loads(line) if line.strip() else {}
        if r.get("step") == 1 and "loss" in r:
            gn.clear()
        if "gnorm" in r and gn_from <= int(r["step"]) <= step:
            gn[int(r["step"])] = float(r["gnorm"])
    vals = list(gn.values())
    finite = all(math.isfinite(x) for x in vals) and math.isfinite(float(ev["_mix"]))
    return {"step": int(step), "mix": float(ev["_mix"]), "copy": ev.get("_copy"), "val": ev, "compare": c,
            "gnorm_median": statistics.median(vals) if vals else None, "gnorm_n": len(vals), "gnorm_from": gn_from,
            "finite": finite}


def arm_verdict(arms: dict, at: int = 2000) -> tuple:
    """``arms``: {arm: its halted record, or None when there is none (a NaN stops a run without one)}.
    -> (one line an arm, the verdict line). The order's lines: stable and learning; the lowest mix among the arms
    passing both goes on, within ``TIE`` Nick chooses, none passing means no new base on these parts."""
    lines, passed = [], {}
    for k in sorted(arms):
        r = arms[k]
        if r is None:
            lines.append(f"arm {k}: no halted record (NaN or not run): FAILS stable")
            continue
        gm = r.get("gnorm_median")
        stable = r["step"] == at and r.get("finite", True) and gm is not None and gm <= GN_LINE
        learning = r["mix"] <= MIX_LINE
        ref = r.get("compare") or {}
        vs = "" if ref.get("mix_diff") is None else f" ({ref['mix_diff']:+.4f} against today's)"
        cp = "" if r.get("copy") is None else f"  copy {r['copy']:.3f}"
        lines.append(f"arm {k}: step {r['step']}  mix {r['mix']:.4f}{vs}{cp}  median gnorm {gm}"
                     f"  stable {'PASS' if stable else 'FAIL'}  learning {'PASS' if learning else 'FAIL'}")
        if stable and learning:
            passed[k] = r["mix"]
    if not passed:
        return lines, "no arm passes both lines: no new base is trained on these parts; the order reports"
    best = min(passed, key=passed.get)
    near = sorted(k for k in passed if passed[k] - passed[best] <= TIE)
    if len(near) > 1:
        return lines, f"arms {near} pass and are within {TIE} of each other: Nick chooses"
    return lines, f"arm {best} goes on to the full base (the lowest mix of the arms passing both lines)"
