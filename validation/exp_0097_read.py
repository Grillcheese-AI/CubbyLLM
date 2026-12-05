"""exp_0097_read -- order 0097, stage 1's read: the router against the spikes on Cowork's 400 held routing turns.

``--run --held <file>``: one served boot (the preset, the fact rule ``CB_FACT_KINDS=1``, no web), then each held turn
through every arm, at three hormone states (neutral; cortisol 0.9; dopamine 0.9):
- ``L``: today's router (``CB_SNN_INPUT`` off): ``route``'s ``needs_facts``;
- ``w`` / ``t``: the spikes (the flag on, the readout file of ``exp_0097_train.py``, today's router under its line);
- ``w_dense`` / ``t_dense``: each one's control, the same currents read with no neurons.
Each row keeps the arm's facts-or-talk, the record's numbers (pieces, spikes, share, decided), the route's time.
The held file: one JSON object a line, ``text`` and the right route (``facts``: true/false, or ``route``: "facts" or
"talk"), with ``lang`` and ``kind`` when given. It is never trained on.

``--report``: per arm, right of the 400; chat turns (right route talk) sent to the lookup; the fallback's share; the
neurons' share firing; spikes a turn against its length; the time a turn (median, the route with the flag against
without); the routes that change at the two hormone states; the components for 80% of the variance of the held turns'
spike counts (ICA spans the same subspace as the top principal components, so the count is read from the singular
values). Then the gate and the kill, as the order writes them.

``--offcheck [--tree <dir>]``: 0092's 60 asks (``_exp_0092_pair.rows.jsonl``) routed with the flag off, by this
checkout or by the tree given (master's, exported): the two files must be equal.

  <python> validation/exp_0097_read.py --run --held <file> [--arms L,w,w_dense,t,t_dense]
  <python> validation/exp_0097_read.py --report

Rows: ``validation/logs/_exp_0097_read.rows.jsonl`` (untracked). Report: ``validation/logs/exp_0097_read_<date>.json``.

Wired: STANDALONE (order 0097).
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import pathlib
import statistics
import sys
import time

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
_TREE = sys.argv[sys.argv.index("--tree") + 1] if "--tree" in sys.argv else str(ROOT)
sys.path[:0] = [_TREE, str(ROOT / "validation")]
LOGS = ROOT / "validation" / "logs"
ROWS = LOGS / "_exp_0097_read.rows.jsonl"
STATES = {"neutral": {}, "cortisol": {"cortisol": 0.9}, "dopamine": {"dopamine": 0.9}}


def held(path: str) -> list[dict]:
    out = []
    for x in open(path, encoding="utf-8"):
        if x.strip():
            r = json.loads(x)
            gold = r["facts"] if "facts" in r else str(r.get("route", "")).lower() in ("facts", "lookup", "reasoning")
            out.append({"text": r["text"], "gold": bool(gold), "lang": r.get("lang"), "kind": r.get("kind")})
    return out


def _arm_env(arm: str) -> None:
    from cubbyllm.snn.inlet import readout_path
    for k in ("CB_SNN_INPUT", "CB_SNN_READOUT"):
        os.environ.pop(k, None)
    if arm != "L":
        os.environ["CB_SNN_INPUT"] = arm[0]
        os.environ["CB_SNN_READOUT"] = readout_path(arm)


def run(a) -> None:
    import numpy as np
    from cubbyllm.affect.neurochem import Neurochemistry
    from cubbyllm.snn import inlet
    from exp_0092_serving import boot
    turns = held(a.held)
    cache = LOGS / f"_0097_cache_{time.strftime('%Y%m%d_%H%M%S')}"
    cache.mkdir(parents=True)
    brain, _, _ = boot(argparse.Namespace(arm="off", web="off"), cache)
    os.environ["CB_FACT_KINDS"] = "1"
    keep = brain.chat.chem
    with ROWS.open("a", encoding="utf-8") as f:
        for arm in a.arms.split(","):
            _arm_env(arm)
            feats = []
            for state, set_ in STATES.items():
                chem = Neurochemistry()
                for k, v in set_.items():
                    setattr(chem, k, v)
                brain.chat.chem = chem
                for i, t in enumerate(turns):
                    brain.lookup_offer = None
                    t0 = time.perf_counter()
                    r = brain.route(t["text"])
                    ms = 1000 * (time.perf_counter() - t0)
                    aff = r.get("afferent") or {}
                    f.write(json.dumps({"arm": arm, "state": state, "i": i, "gold": t["gold"], "lang": t["lang"],
                                        "kind": t["kind"], "facts": bool(r.get("needs_facts")), "ms": round(ms, 2),
                                        **{k: aff.get(k) for k in ("pieces", "spikes", "share", "decided", "margin")},
                                        "fire_ms": aff.get("ms")}) + "\n")
                    if arm != "L" and state == "neutral":
                        feats.append(inlet.of(brain).fire(t["text"])[0])
                print(arm, state, flush=True)
            if feats:
                np.save(LOGS / f"_exp_0097_read.features_{arm}.npy", np.stack(feats).astype(np.float32))
    brain.chat.chem = keep


def components(X, share: float = 0.8) -> int | None:
    import numpy as np
    X = np.asarray(X, np.float64)
    if len(X) < 2:
        return None
    s = np.linalg.svd(X - X.mean(0), compute_uv=False) ** 2
    return int(np.searchsorted(np.cumsum(s) / s.sum(), share) + 1)


def report(a) -> dict:
    rows = [json.loads(x) for x in ROWS.open(encoding="utf-8")]
    arms = sorted({r["arm"] for r in rows}, key=["L", "w", "t", "w_dense", "t_dense"].index)
    rep = {"order": "0097", "date": datetime.date.today().isoformat(), "arms": {}}
    base = {(r["arm"], r["i"]): r for r in rows if r["state"] == "neutral"}
    l_ms = {r["i"]: r["ms"] for r in rows if r["arm"] == "L" and r["state"] == "neutral"}
    for arm in arms:
        rs = [r for r in rows if r["arm"] == arm and r["state"] == "neutral"]
        spk = [r for r in rs if r.get("spikes") is not None]
        out = {"turns": len(rs), "right": sum(r["facts"] == r["gold"] for r in rs),
               "chat_to_lookup": sum(r["facts"] and not r["gold"] for r in rs),
               "facts_missed": sum(r["gold"] and not r["facts"] for r in rs),
               "route_ms_median": round(statistics.median(r["ms"] for r in rs), 2) if rs else None}
        if arm != "L":
            out["added_ms_median"] = round(statistics.median(r["ms"] - l_ms[r["i"]] for r in rs if r["i"] in l_ms), 2)
            out["fire_ms_median"] = round(statistics.median(r.get("fire_ms") or 0 for r in rs), 2)
            out["decided"] = {d: sum(r.get("decided") == d for r in rs) for d in ("spikes", "fallback", "reflex")}
            out["fallback_share"] = round(out["decided"]["fallback"] / max(1, len(rs)), 4)
        if spk:
            out["share_firing_median"] = statistics.median(r["share"] for r in spk)
            out["spikes_per_piece_median"] = round(statistics.median(r["spikes"] / max(1, r["pieces"]) for r in spk), 2)
            n = len(spk)
            mx, my = sum(r["pieces"] for r in spk) / n, sum(r["spikes"] for r in spk) / n
            cov = sum((r["pieces"] - mx) * (r["spikes"] - my) for r in spk)
            vx = sum((r["pieces"] - mx) ** 2 for r in spk) ** 0.5
            vy = sum((r["spikes"] - my) ** 2 for r in spk) ** 0.5
            out["spikes_vs_length_r"] = round(cov / (vx * vy), 3) if vx and vy else None
        out["changed_by_state"] = {s: sum(r["facts"] != base[(arm, r["i"])]["facts"] for r in rows
                                          if r["arm"] == arm and r["state"] == s) for s in STATES if s != "neutral"}
        by_lang = {}
        for r in rs:
            k = r.get("lang") or "?"
            by_lang.setdefault(k, [0, 0])
            by_lang[k][0] += r["facts"] == r["gold"]
            by_lang[k][1] += 1
        out["right_by_lang"] = by_lang
        rep["arms"][arm] = out
    import numpy as np
    rep["components_80"] = {arm: components(np.load(LOGS / f"_exp_0097_read.features_{arm}.npy")) for arm in arms
                            if (LOGS / f"_exp_0097_read.features_{arm}.npy").exists()}
    L = rep["arms"].get("L")
    spiking = [rep["arms"][x] for x in ("w", "t") if x in rep["arms"]]
    if L and spiking:
        best = max(spiking, key=lambda o: o["right"])
        rep["gate"] = {"right>=L-4": best["right"] >= L["right"] - 4,
                       "chat_to_lookup<=L": best["chat_to_lookup"] <= L["chat_to_lookup"],
                       "w_added_ms<=30": (rep["arms"].get("w") or {}).get("added_ms_median", 99) <= 30}
        rep["kill"] = {"right<=L-12": best["right"] <= L["right"] - 12,
                       "chat_to_lookup>=2L": best["chat_to_lookup"] >= 2 * L["chat_to_lookup"] > 0}
    path = LOGS / f"exp_0097_read_{rep['date']}.json"
    path.write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(rep, indent=1), "->", path)
    return rep


def offcheck(a) -> None:
    from exp_0092_serving import boot
    os.environ.pop("CB_SNN_INPUT", None)
    asks = sorted({json.loads(x).get("q") for x in (LOGS / "_exp_0092_pair.rows.jsonl").open(encoding="utf-8")} - {None})
    cache = LOGS / f"_0097_cache_{time.strftime('%Y%m%d_%H%M%S')}"
    cache.mkdir(parents=True)
    brain, _, _ = boot(argparse.Namespace(arm="off", web="off"), cache)
    got = {q: brain.route(q) for q in asks}
    out = LOGS / f"_exp_0097_offcheck_{'tree' if '--tree' in sys.argv else 'here'}.json"
    out.write_text(json.dumps(got, indent=1, sort_keys=True, default=str), encoding="utf-8")
    print(len(asks), "asks ->", out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--offcheck", action="store_true")
    ap.add_argument("--tree", default=None)
    ap.add_argument("--held", default=None)
    ap.add_argument("--arms", default="L,w,w_dense")
    a = ap.parse_args()
    if a.run:
        run(a)
    elif a.report:
        report(a)
    elif a.offcheck:
        offcheck(a)
    else:
        ap.error("--run, --report or --offcheck")


if __name__ == "__main__":
    main()
