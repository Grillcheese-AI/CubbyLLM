"""base_compare -- ``train_base.py`` beside a reference run, at every evaluation (order 0108; on with ``CB_COMPARE``).

``CB_COMPARE=<metrics.jsonl>``: a finished run's metrics (``base450m_metrics.jsonl``: a ``{"step", "val"}`` record at
each of its evaluations). At each evaluation of this run, the reference's held-out mix and ``copy`` at the same step
are printed beside this run's, with the difference, and logged as ``{"step", "compare"}``. A step the reference did not
evaluate is compared with its nearest earlier evaluation, and the line says which step. A resumed session's repeated
steps replace the earlier ones; a session that started over (a step-1 record) drops everything before it.

``CB_STOP_AT=<step>`` with ``CB_STOP_MARGIN=<m>`` (0108's stop rule): at the first evaluation at or after that step,
if this run's mix is more than ``m`` above the reference's, the run saves and stops (``stop`` returns the reason).
Off (unset), nothing is read and nothing changes.

Wired: STANDALONE (``validation/train_base.py`` imports it under ``CB_COMPARE``).
"""
from __future__ import annotations

import bisect
import hashlib
import json
import os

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
