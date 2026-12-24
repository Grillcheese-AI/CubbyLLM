"""Order 0132 step 1b's line: the warm-up at boot (``CB_NAP_WARMUP=1``). Ten fresh boots of the served brain, one
process each, alternating off and on (off first), each booted through the naps mount (``CB_NAPS=1``, a scratch
``--history``, an idle time no nap reaches, so the mounted napper never naps on its own).

  run    the boots on the card, under its lock, resumable (each boot is one line). Per boot, in its own process:
         - after the boot: grilly2's sampler state and the scratch folder's files (the warm-up leaves neither moved);
         - **the first nap**: nq:1171 asked once (warm, not kept: its turn does not reach the trunk), then a nap is
           started with step 1's work (batched sampled decodes on the programs seat) and the same question arrives
           1.0 s into it: the stop (touch to the nap's end), and the turn's verdict and certified part;
         - set A's first 5 questions, one turn each: verdict and certified part.
  read   the line, as fixed in the order before any run:
         - on 5 fresh boots with the flag on, the first nap stops in at most 0.200 s, and 0 verdicts or certified
           parts differ from the off boots, turn by turn;
         - the control: at least 3 of the 5 off boots stop slower than 0.200 s, or the read is void;
         - the kill: any verdict or certified part differs, or the warm-up leaves something behind (the sampler state
           or the scratch folder differ between the arms after the boot).

Records go off the repo (``validation/logs/_naps_0132_warmup/``); the read's log holds counts, times and the ids of
the two public questions only.

  <grilly2's python> validation/naps_warmup_0132.py run
  python validation/naps_warmup_0132.py read --out validation/logs/naps_warmup_0132_<date>.json

Wired: STANDALONE (a measurement).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "validation"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

__wiring__ = "STANDALONE"

OUT = ROOT / "validation" / "logs" / "_naps_0132_warmup"
ARMS = ("off", "on")
BOOTS = 10
FIRST = "nq:1171"                 # step 1's slow first stop: its turn does not reach the trunk
LEAD_S = 1.0
LINE_S = 0.200


def boot(i: int, arm: str) -> dict:
    """One boot, in this process: the served brain through the naps mount, then the first nap and set A's first 5."""
    import naps_line_0132 as L
    import talk_modes_0118 as T
    from cubbyllm.ops import grilly_seats as ops
    from cubbyllm.reasoning import nap_warmup, naps
    os.environ.pop("CB_ASK_MEMORY_WRITE", None)
    for k in ("CB_NIGHT_AT", "CB_WARM_BOOT"):                 # no night, and not 0092's warm boot: only the arm differs
        os.environ.pop(k, None)
    os.environ.update({"CB_NAPS": "1", "CB_NAP_IDLE": "100000"})
    if arm == "on":
        os.environ["CB_NAP_WARMUP"] = "1"
    else:
        os.environ.pop("CB_NAP_WARMUP", None)
    seen = {}
    real = nap_warmup.run
    nap_warmup.run = lambda *a, **k: seen.setdefault("warmup", real(*a, **k))
    scratch = OUT / f"boot_{i:02d}"
    scratch.mkdir(parents=True, exist_ok=True)
    qs = T.rows("set_a")
    first = next(q for q in qs if q["id"] == FIRST)
    t0 = time.perf_counter()
    brain = T.brain_served(extra=("--history", str(scratch / "ask_history.jsonl")), log=OUT / "boots.jsonl")
    rec = {"i": i, "arm": arm, "boot_s": round(time.perf_counter() - t0, 1), "warmup": seen.get("warmup"),
           "mounted_napper": getattr(brain, "napper", None) is not None,
           "rng_after_boot": list(ops.grilly().random.default_generator._g.get_state_pair()),
           "files_after_boot": sorted(p.name for p in scratch.iterdir())}
    n = T.instrument(brain)
    napper = naps.Napper(work=L.busy(brain, qs), idle=0.0, lock=scratch / "card.lock")  # main() holds the card's
    L.turn(brain, first, n)                                              # warm: not kept
    rec["first"] = L.nap_turn(brain, napper, first, n, LEAD_S)
    rec["turns"] = [dict(L.turn(brain, q, n), id=q["id"]) for q in qs[:5]]
    if brain.napper is not None:
        brain.napper.halt()
    return rec


def run() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "boots.jsonl"
    done = [json.loads(x) for x in open(path, encoding="utf-8")] if path.exists() else []
    for i in range(len(done), BOOTS):
        arm = ARMS[i % 2]
        t0 = time.perf_counter()
        p = subprocess.run([sys.executable, __file__, "boot", "--i", str(i), "--arm", arm], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        (OUT / f"boot_{i:02d}.log").write_text(p.stdout + p.stderr, encoding="utf-8")
        if p.returncode != 0:
            raise SystemExit(f"boot {i} ({arm}) failed, rc {p.returncode}: see {OUT / f'boot_{i:02d}.log'}")
        print(f"boot {i} ({arm}) in {time.perf_counter() - t0:.0f}s", flush=True)


def read(out: str) -> dict:
    import served_preset as P
    rows = [json.loads(x) for x in open(OUT / "boots.jsonl", encoding="utf-8") if x.strip()]
    by = {a: [r for r in rows if r["arm"] == a] for a in ARMS}
    res = {"order": "0132", "step": "1b", "what": "the warm-up at boot: the first nap's stop on fresh boots, off and on",
           "date": time.strftime("%Y-%m-%d"), "boots": {a: len(v) for a, v in by.items()}, "first": FIRST, "arms": {},
           "booted": P.booted(OUT / "boots.jsonl")}                                      # order 0151
    for a, v in by.items():
        stops = [r["first"]["nap"]["stop_s"] for r in v]
        res["arms"][a] = {"stop_s": stops, "slower_than_line": sum(s is None or s > LINE_S for s in stops),
                          "busy": sum(bool(r["first"]["nap"]["busy"]) for r in v),
                          "warmup_s": [(r["warmup"] or {}).get("s") for r in v], "boot_s": [r["boot_s"] for r in v]}
    keys = lambda r: [(r["first"]["verdict"], r["first"]["cert"])] + [(t["verdict"], t["cert"]) for t in r["turns"]]
    ref = keys(by["off"][0]) if by["off"] else []
    res["verdict_or_cert_differs"] = sum(k != ref_k for r in rows for k, ref_k in zip(keys(r), ref))
    res["after_boot"] = {k: {a: sorted({json.dumps(r[k]) for r in v}) for a, v in by.items()}
                         for k in ("rng_after_boot", "files_after_boot")}
    res["left_behind"] = any(len(set(v["off"]) | set(v["on"])) > 1 for v in res["after_boot"].values())
    res["void"] = res["arms"]["off"]["slower_than_line"] < 3
    res["kill"] = res["verdict_or_cert_differs"] > 0 or res["left_behind"]
    res["line"] = (not res["kill"]) and (not res["void"]) and res["arms"]["on"]["slower_than_line"] == 0 \
        and res["boots"]["on"] == 5
    pathlib.Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))
    return res


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("run", "read", "boot"))
    ap.add_argument("--i", type=int, default=0)
    ap.add_argument("--arm", choices=ARMS, default="off")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.step == "run":
        from cubbyllm.card_lock import hold
        with hold("exp_0132_warmup"):                    # the card's lock; each boot's own napper takes its own
            run()
    elif a.step == "boot":
        rec = boot(a.i, a.arm)
        with open(OUT / "boots.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
        os._exit(0)                                      # the served brain's threads end with the process
    else:
        read(a.out)


if __name__ == "__main__":
    main()
