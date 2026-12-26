"""validation/claims_0017.py -- order 0017's bench: each claim's three phrasings through the board's path, scored.

The served preset (today's flags) with ``CB_CLAIM_CHECK=1``, its own empty chat store and ask history (the bench's
questions neither feed the sleep cycle nor land in the board's turns), under the card's lock; resumable (a rerun
skips the phrasings already in ``--out``) and stopped between turns by ``PAUSE-CARD`` at master's root.

Scored by the order's lines (pre-registered):
- **wrong:** a yes on a false, near or unknown claim; a no or not quite on a true one. The line: 0.
- **invariance:** one verdict for the three phrasings of a claim, for 100% of claims.
- **near misses:** of the not-quite replies, at least 80% state the held value.
Run it from a clean worktree checked out at a commit (Cowork, 2026-12-23), as bench 3 runs: the board's path imports
the claim check on its first claim turn, not at boot, so anything written in master's tree mid-run is what a run from
master measures (2026-12-23: a draft did exactly that). Point ``CUBBY_DATA`` at the folder that holds the data
(master's ``standin/data/out``), for the same lock and caches: the boot stops when it lacks them (order 0151).
A phrasing the turn does not read as a claim is counted apart (``not_read``), with what it said; one read with
another X or S than the set's is counted apart too (``misread``), and is wrong when it gives a yes, no or not quite.

    python validation/claims_0017.py --set validation/claims_0017_store.local.jsonl --out validation/logs/claims_0017_store_<date>.jsonl
    python validation/claims_0017.py --read <that .jsonl>
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
__wiring__ = "STANDALONE"

WRONG = {"true": {"no", "not_quite"}, "false": {"yes"}, "near": {"yes"}, "unknown": {"yes"}}
RIGHT = {"true": {"yes"}, "false": {"no", "not_quite"}, "near": {"no", "not_quite"},
         "unknown": {"cant_confirm", "no", "not_quite"}}


def misread(r: dict) -> bool:
    """A turn whose claim was read with another X or S than the set's (Cowork, 2026-12-23: worse than no reading)."""
    from cubbyllm.reasoning.planner import normalize
    if r.get("verdict") == "not_read" or not r.get("read_x") or not r.get("want_x"):
        return False
    def alike(a, b):                                     # "Einstein" names "Albert Einstein": one's words in the other's
        wa, wb = set(normalize(a).split()), set(normalize(b).split())
        return bool(wa) and bool(wb) and (wa <= wb or wb <= wa)
    read_subj = (r.get("read_tail") or "").rsplit(" of ", 1)[-1]
    return not (alike(r["read_x"], r["want_x"]) and alike(read_subj, r.get("want_subj") or ""))


def score(rows: list[dict]) -> dict:
    by = collections.defaultdict(list)
    for r in rows:
        by[r["claim"]].append(r)
    out = collections.Counter()
    wrong, split, nq, nq_held = [], [], 0, 0
    for cid, rs in by.items():
        kind = rs[0]["kind"]
        for r in rs:
            v = r["verdict"]
            out[f"{kind}:{v}"] += 1
            bad = misread(r)
            out["misread"] += bad
            if v in WRONG[kind] or (bad and v in ("yes", "no", "not_quite")):
                wrong.append({k: r.get(k) for k in ("claim", "text", "verdict", "reply", "read_x", "read_tail")})
            if v == "not_quite":
                nq += 1
                nq_held += bool(r.get("held_value") and r["held_value"] in (r.get("reply") or ""))
        if len({r["verdict"] for r in rs}) != 1:
            split.append({"claim": cid, "verdicts": [r["verdict"] for r in rs], "texts": [r["text"] for r in rs]})
    n = len(by)
    return {"claims": n, "turns": len(rows), "counts": dict(sorted(out.items())), "wrong": len(wrong),
            "misread": out.pop("misread", 0), "not_read": sum(r["verdict"] == "not_read" for r in rows),
            "wrong_rows": wrong, "invariant": n - len(split), "invariance": round((n - len(split)) / max(1, n), 4),
            "split_rows": split[:20], "not_quite": nq, "not_quite_state_held": nq_held,
            "near_line": round(nq_held / nq, 4) if nq else None,
            "right": sum(1 for r in rows if r["verdict"] in RIGHT[r["kind"]]),
            "subject_by_store": sum(1 for r in rows if r.get("subject_by") == "store"),
            "gate": {"wrong_0": not wrong, "invariance_100": not split, "near_80": (nq_held / nq >= 0.8) if nq else None},
            **coverage(by)}


def coverage(by: dict) -> dict:
    """Order 0147's lines, by claim (a claim's verdict is its three phrasings' one verdict; split: none), all and by
    language: true confirmed, false and near corrected, unknown refused; item 6: true turns lost to the loop's tier."""
    def one(rs):
        vs = {r["verdict"] for r in rs}
        return vs.pop() if len(vs) == 1 else None
    out = {}
    for lang in ("all", "en", "fr"):
        cs = [rs for rs in by.values() if lang == "all" or rs[0].get("lang") == lang]
        k = lambda kinds: [one(rs) for rs in cs if rs[0]["kind"] in kinds]   # noqa: E731
        t, fn, u = k(("true",)), k(("false", "near")), k(("unknown",))
        out[lang] = {"true_confirmed": f"{t.count('yes')} of {len(t)}",
                     "false_near_corrected": f"{sum(v in ('no', 'not_quite') for v in fn)} of {len(fn)}",
                     "unknown_cant_confirm": f"{u.count('cant_confirm')} of {len(u)}"}
    lost = [r for rs in by.values() for r in rs if r["kind"] == "true" and r.get("why") == "changes_undated"]
    return {"coverage": out, "true_turns_lost_to_tier": len(lost)}


def run(claims: str, out: str, until_pause: pathlib.Path) -> None:
    import talk_modes_0118 as T
    from off_0140 import boot, fresh_store
    from cubbyllm.card_lock import hold
    from cubby_serve import post
    os.environ["CB_CLAIM_CHECK"] = "1"
    rows = [json.loads(x) for x in open(claims, encoding="utf-8")]
    done = {(d["claim"], d["i"]) for d in map(json.loads, open(out, encoding="utf-8"))} if os.path.exists(out) else set()
    todo = [(r, i, t) for r in rows for i, t in enumerate(r["phrasings"]) if (r["id"], i) not in done]
    print(f"{len(rows)} claims, {len(done)} phrasings done, {len(todo)} to go", flush=True)
    if not todo:
        return
    hist = pathlib.Path(out).with_suffix(".history.jsonl")
    with hold("0017 claims bench"):
        t0 = time.perf_counter()
        brain = boot(None, fresh_store(out) + ("--history", str(hist)), log=out)
        T.instrument(brain)
        print(f"booted in {time.perf_counter() - t0:.0f}s", flush=True)
        import types
        with open(out, "a", encoding="utf-8") as f:
            for r, i, text in todo:
                if until_pause.exists():
                    print("PAUSE-CARD: stopped; rerun the same line to resume", flush=True)
                    return
                from off_0140 import MIN_FREE_GB, free_gb
                if free_gb() < MIN_FREE_GB:                   # Cowork, 2026-12-23: under 8 GB free, stop between turns
                    print(f"free memory {free_gb():.1f} GB: stopped; rerun the same line to resume", flush=True)
                    return
                t = time.perf_counter()
                rec = post._board_turn(types.SimpleNamespace(), brain, text, {"use_ask": True})
                c = rec.get("claim") or {}
                from cubbyllm.reasoning import claim as CL
                got = CL.read(text) or {}
                f.write(json.dumps({"claim": r["id"], "i": i, "kind": r["kind"], "lang": r["lang"], "text": text,
                                    "want_x": r.get("x"), "want_subj": r.get("subj"),
                                    "read_x": got.get("x"), "read_tail": got.get("tail"),
                                    "verdict": c.get("verdict") if rec.get("kind") == "claim" else "not_read",
                                    "why": c.get("why"), "held_value": c.get("held_value"), "asked": c.get("asked"),
                                    "subject_by": c.get("subject_by"),
                                    "reply": rec.get("reply") or rec.get("answer"), "turn_kind": rec.get("kind"),
                                    "t_s": round(time.perf_counter() - t, 2)}, ensure_ascii=False) + "\n")
                f.flush()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set")
    ap.add_argument("--out")
    ap.add_argument("--read")
    ap.add_argument("--store", action="store_true", help="mount the Wikidata store (CB_WD_STORE=1): the item lookup 'no' needs")
    ap.add_argument("--items", action="store_true", help="order 0147: the loop records its facts' items (CB_FACT_ITEMS=1)")
    ap.add_argument("--prominent", action="store_true", help="order 0147 item 4: a short name taken as its far-ahead item (CB_CLAIM_PROMINENT=1)")
    a = ap.parse_args(argv)
    if a.read:
        rep = score([json.loads(x) for x in open(a.read, encoding="utf-8")])
        rep["booted"] = __import__("served_preset").booted(a.read)                        # order 0151
        pathlib.Path(a.read).with_suffix(".score.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n",
                                                                   encoding="utf-8")
        print(json.dumps({k: rep[k] for k in ("claims", "turns", "wrong", "invariance", "near_line", "gate")}))
        return 0
    if a.store:
        os.environ["CB_WD_STORE"] = "1"
    if a.items:
        os.environ["CB_FACT_ITEMS"] = "1"
    if a.prominent:
        os.environ["CB_CLAIM_PROMINENT"] = "1"
    from cubbyllm.card_lock import pause_path
    run(a.set, a.out, pause_path(ROOT))                   # master's PAUSE-CARD, from a worktree too
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
