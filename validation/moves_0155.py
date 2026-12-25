"""validation/moves_0155.py -- order 0155, before the freeze (Cowork, 2026-12-25 06:06): each development read against
the set's earlier read, every row that moved (its answer, reason or tier) with the change it moved by.

The earlier reads: 0152's set, 0152's read (CB_STATEMENT_TIME only, `25c3bd10`); 0150's B and 0153's set, 0158's
regression reads (both place flags, no tier, `71ba3358`); 0150's A, 0150's served read (no flag, `2026-12-23`).
0152's read again at the 2e commit against the first development read, when given (`--again`).

A row's verdict is its set's scorer's: 0152's tier scorer (it reads "ended") for the state rows, 0150's for the
people. The cause is read from the two records, in this order:
- `2c`: the turn was restated and walked by id;
- `2d`: several values said together;
- `the read by id (0157)`: the turn was walked by id, not restated;
- `the subject flag`: the seed changed (0152's seat seeded a relation's words where the name is now offered whole);
- `refused in both: the reason`: no answer in either read, another reason;
- `the tier: the rank and dates break the tie`: a hop refused as several values (or a time mismatch) answers;
- `the live cache: ...`: the earlier read fetched nothing, this one read the item from the source's cache;
- `the tier`: the same answer, another tier;
- `2e`: the 2e read only, on a turn whose seed is a placed name holding " of ";
- `other`: listed with both records, for a look.

    python validation/moves_0155.py --out validation/logs/moves_0155_2026-12-25.json [--again <read>]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "builders"))
from counts_0155f import SETS  # noqa: E402

__wiring__ = "STANDALONE"

LOGS = pathlib.Path(__file__).resolve().parent / "logs"
PAIRS = [("0152", "tier_0152_2026-12-24", "dev0155_t0152_stage_2026-12-25"),
         ("0150", "reg0158_b0150_new_2026-12-25", "dev0155_l0150_stage_2026-12-25"),
         ("0150", "loop_wrongs_0150_served_2026-12-23", "dev0155_l0150_stage_2026-12-25"),
         ("0153", "reg0158_s0153_new_2026-12-25", "dev0155_s0153_stage_2026-12-25")]


def verdict(q: dict, rec: dict, names) -> str:
    if q["part"] == "B":
        from tier_0152_score import score_one
        s = score_one(q, rec, names)
        return f"{s['outcome']}{' KILL' if s['kill'] else ''}"
    from loop_wrongs_0150_score import score_one
    return score_one(q, rec, names)["answer"]


def cause(b: dict, r: dict, again: bool) -> str:
    from cubbyllm.reasoning.planner import normalize
    if r.get("restated") and r.get("id_read"):
        return "2c"
    if len([x for x in r.get("branches") or [] if x.get("status") == "verified"]) > 1 or "several" in str(r.get("reason")):
        return "2d"
    if r.get("id_read") and not b.get("id_read"):
        return "the read by id (0157)"
    if again:
        placed = [normalize(p) for p in ((r.get("placed") or {}).get("placed") or [])]
        if any(" of " in p and p == normalize(r.get("seed") or "") for p in placed):
            return "2e"
    if normalize(b.get("seed") or "") != normalize(r.get("seed") or ""):
        return "the subject flag"
    if b.get("answer") is None and r.get("answer") is None:
        return "refused in both: the reason"
    if b.get("reason") in ("ambiguous_hop", "time_mismatch") and r.get("answer") is not None:
        return "the tier: the rank and dates break the tie"
    if b.get("answer") is None and not b.get("fetched") and r.get("fetched"):
        return "the live cache: the item fetched since the earlier read"
    if b.get("answer") == r.get("answer") and b.get("tier") != r.get("tier"):
        return "the tier"
    return "other"


def moves(set_id: str, old: str, new: str, names, again: bool = False, where: pathlib.Path = LOGS) -> dict:
    from cubbyllm.local_paths import expand
    qs = {q["id"]: q for q in map(json.loads, open(expand(SETS[set_id]), encoding="utf-8"))}
    o = {d["id"]: d["rec"] for d in map(json.loads, (LOGS / f"{old}.jsonl").open(encoding="utf-8"))}
    hist = where / f"{new}.history.jsonl"                   # the bench's record keeps no `restated`; the history does
    restated = {h["question"]: h.get("restated") for h in map(json.loads, hist.open(encoding="utf-8"))} \
        if hist.exists() else {}
    c, rows = collections.Counter(), []
    for d in map(json.loads, (where / f"{new}.jsonl").open(encoding="utf-8")):
        if d["id"] not in o:
            continue
        b, r, q = o[d["id"]], dict(d["rec"]), qs[d["id"]]
        r.setdefault("restated", restated.get(d["text"]))
        c["compared"] += 1
        if (b.get("answer"), b.get("reason"), b.get("tier")) == (r.get("answer"), r.get("reason"), r.get("tier")):
            continue
        vb, vr, why = verdict(q, b, names), verdict(q, r, names), cause(b, r, again)
        c["moved"] += 1
        c[f"by {why}: {vb} -> {vr}"] += 1
        rows.append({"id": d["id"], "text": d["text"], "cause": why, "was": [b.get("answer"), b.get("reason"), b.get("tier"), vb],
                     "now": [r.get("answer"), r.get("reason"), r.get("tier"), vr], "seed": [b.get("seed"), r.get("seed")],
                     "case": (r.get("placed_relation") or {}).get("case")})
    return {"counts": dict(sorted(c.items())), "rows": rows}


def main(argv=None) -> int:
    from loop_wrongs_0150 import Store
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--again", help="0152's read at the 2e commit (its folder: --again-dir)")
    ap.add_argument("--again-dir", default=str(LOGS))
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    st, out = Store(), {}
    for set_id, old, new in PAIRS:
        out[f"{set_id}: {old} -> {new}"] = moves(set_id, old, new, st.names)
    if a.again:
        out[f"0152: dev0155_t0152_stage_2026-12-25 -> {a.again}"] = moves(
            "0152", "dev0155_t0152_stage_2026-12-25", a.again, st.names, True, pathlib.Path(a.again_dir))
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for k, v in out.items():
        print(k)
        for x, y in v["counts"].items():
            print(f"   {y:4d}  {x}")
        for r in v["rows"]:
            if r["cause"] in ("other", "2e") or "KILL" in r["now"][3]:
                print("        ", r["id"], r["text"][:60], "|", r["cause"], "| was", r["was"], "| now", r["now"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
