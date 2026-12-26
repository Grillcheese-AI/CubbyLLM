"""stage_sizes_0144 -- order 0144, item 3: how much of each shard the small session stages (Cowork, 2026-12-25 22:25).

The trainer draws a window anywhere in a shard's training region (``train_base.Corpus``), so the session needs only
a slice of each shard as large as what its runs draw from it. ``make_base_cache.py --fracs`` takes that slice as
evenly spaced 1M-token blocks (every file concatenated into a shard keeps its place) and keeps the held-out tail
byte for byte, with ``_sizes.json`` holding the original sizes, so the mix is the one the full cache gives.

- **A shard's staged training tokens** = its share (``mix_0144.json``, option b) x the longest run's tokens x
  ``MARGIN``, capped at the shard. A shard under ``KEEP_SMALL`` tokens, and a shard built for 0144 (not yet in a
  cache), is staged whole.
- **The longest run:** every run draws on its own from the same slice, so the largest one sets it, not their sum
  (the sum is printed beside it). Its tokens are planned at ``UPPER_MFU``, above the 450M's measured 36.9% on the same
  card, so the rate the box measures (step 4a) can only draw less. ``MARGIN`` on top keeps each slice drawn under
  1 / ``MARGIN`` passes.

  python validation/pod/stage_sizes_0144.py --out <fracs.json> [--hours 3.0] [--gflop 1.12] [--mfu 0.40]

Wired: STANDALONE (its file is ``make_base_cache.py --fracs``'s input).
"""
from __future__ import annotations

import argparse
import json
import pathlib

__wiring__ = "STANDALONE"

ROOT = pathlib.Path(__file__).resolve().parents[2]
MARGIN, KEEP_SMALL, UPPER_MFU, PEAK_TFLOPS = 1.25, 200_000_000, 0.40, 503.0   # the RTX PRO 6000's peak (train_base)
BYTES = 4                                                                     # uint32 a token


def run_tokens(hours: float, gflop_per_token: float, mfu: float = UPPER_MFU, peak: float = PEAK_TFLOPS) -> float:
    return hours * 3600 * peak * 1e12 * mfu / (gflop_per_token * 1e9)


def fracs(sources: list[dict], tokens: float, margin: float = MARGIN, keep_small: int = KEEP_SMALL) -> dict:
    """shard -> (frac of its training region, staged training tokens, passes at ``tokens``)."""
    out = {}
    for s in sources:
        n, share = s.get("tokens_train"), float(s["b"]["share"])
        if not n:                                        # built for 0144: staged whole
            out[s["name"]] = (1.0, None, None)
            continue
        want = share * tokens * margin
        f = 1.0 if n <= keep_small else min(1.0, want / n)
        staged = n * f
        out[s["name"]] = (f, int(staged), (share * tokens / staged) if staged else 0.0)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--mix", default=str(ROOT / "validation" / "builders" / "mix_0144.json"))
    ap.add_argument("--hours", type=float, default=3.0, help="the longest run: the pair's arm (hours_each)")
    ap.add_argument("--gflop", type=float, default=1.12, help="its GFLOP a token (the pair's d768 L12 trunk)")
    ap.add_argument("--mfu", type=float, default=UPPER_MFU)
    ap.add_argument("--session-hours", type=float, default=9.0,
                    help="every run's hours (rate 1, pair 6, 0146 2), at the pair's GFLOP: the sum's upper figure")
    a = ap.parse_args(argv)
    src = json.load(open(a.mix, encoding="utf-8"))["sources"]
    tokens = run_tokens(a.hours, a.gflop, a.mfu)
    got = fracs(src, tokens)
    staged = sum(t for _f, t, _p in got.values() if t)
    full = sum(s["tokens_train"] for s in src if s.get("tokens_train"))
    doc = {"order": "0144", "item": 3, "run_tokens": int(tokens), "hours": a.hours, "gflop_a_token": a.gflop,
           "mfu": a.mfu, "margin": MARGIN, "keep_small": KEEP_SMALL,
           "session_tokens_if_summed": int(run_tokens(a.session_hours, a.gflop, a.mfu)),
           "staged_train_tokens": staged, "staged_train_gb": round(staged * BYTES / 1e9, 2),
           "full_train_tokens": full, "full_train_gb": round(full * BYTES / 1e9, 2),
           "fracs": {k: round(f, 6) for k, (f, _t, _p) in got.items()},
           "table": [{"shard": k, "frac": round(f, 4), "staged_tokens": t, "passes": None if p is None else round(p, 3)}
                     for k, (f, t, p) in got.items()]}
    pathlib.Path(a.out).write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: doc[k] for k in ("run_tokens", "staged_train_gb", "full_train_gb")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
