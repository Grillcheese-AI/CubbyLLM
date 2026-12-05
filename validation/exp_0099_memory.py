"""exp_0099_memory -- order 0099: the card's memory in use does not grow over 500 decodes with ``CB_FAST_DECODE`` on.

The talk seat, the warm prompt, sampled as served, ``--new`` tokens a decode at 4 rows (each decode records its own
step and drops it after: a leak would show here). The memory is this process's dedicated card memory as Windows
counts it (the ``GPU Process Memory`` counter, summed over the process's adapters), read after decode 10 and every
50 after. grilly2 has no allocator count of its own to read. Passes when the last reading is no more than 1% (or
16 MB) above the reading after decode 10.

  <grilly2's python> validation/exp_0099_memory.py     (Windows; grilly2 with the 0099 options first on the path)

Writes ``validation/logs/exp_0099_memory_<date>.json`` (numbers only).

Wired: STANDALONE (order 0099).
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import pathlib
import subprocess
import sys

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
LOGS = ROOT / "validation" / "logs"


def card_mb() -> float:
    """This process's dedicated card memory in MB (Windows' GPU Process Memory counter)."""
    cmd = (f"(Get-Counter '\\GPU Process Memory(pid_{os.getpid()}_*)\\Dedicated Usage').CounterSamples | "
           "Measure-Object -Property CookedValue -Sum | ForEach-Object { $_.Sum }")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True, check=True)
    return round(float(out.stdout.strip()) / 2 ** 20, 1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--decodes", type=int, default=500)
    ap.add_argument("--new", type=int, default=16)
    ap.add_argument("--rows", type=int, default=4)
    ap.add_argument("--off", action="store_true", help="CB_FAST_DECODE off: the reference")
    ap.add_argument("--graph-only", action="store_true", help="only the replay (the kernel and fused paths off)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    from cubby_serve import warm
    from cubbyllm.emit.talk import talk_prompt
    from cubbyllm.local_paths import expand
    from exp_0099_profile import decode, trunk_of
    if not a.off:
        os.environ["CB_FAST_DECODE"] = "1"
    if a.graph_only:
        import functools
        os.environ.pop("CB_FAST_DECODE", None)
    trunk = trunk_of(expand("$CUBBY_MODELS"))
    if a.graph_only:
        trunk._model.generate = functools.partial(trunk._model.generate, graph_steps=True)
    ids = trunk.tokenizer.encode(talk_prompt(warm.TALK_PROMPT, dict(warm.TALK_CONTEXT))).ids
    readings = []
    for i in range(1, a.decodes + 1):
        decode(trunk, ids, a.rows, a.new, i)
        if i == 10 or i % 50 == 0:
            readings.append([i, card_mb()])
            print(readings[-1], flush=True)
    first, last = readings[0][1], readings[-1][1]
    rep = {"order": "0099", "date": datetime.date.today().isoformat(), "decodes": a.decodes, "new": a.new,
           "rows": a.rows, "flag": "off" if a.off else "graph only" if a.graph_only else "CB_FAST_DECODE=1", "card_mb": readings, "growth_mb": round(last - first, 1),
           "passes": last - first <= max(16.0, 0.01 * first)}
    path = pathlib.Path(a.out or LOGS / f"exp_0099_memory_{rep['date']}.json")
    path.write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: rep[k] for k in ("growth_mb", "passes")}), "->", path)


if __name__ == "__main__":
    main()
