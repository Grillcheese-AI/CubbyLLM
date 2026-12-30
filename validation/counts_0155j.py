"""validation/counts_0155j.py -- order 0155, Cowork's count before rule 2e (2026-12-25 05:36): the turns where the
relation is placed and the subject isn't on one item (`placed_relation.case` no_item: the name names several items
or none; stopped: rule 7 stopped the subject). How many answer with the relation flag on and were refused with it
off; of those, how many right, wrong, certified wrong. Read from logs, no card time.

Two kinds of comparison:
- **the same commit, the relation flag alone apart:** each order's own pair of reads (`base`: CB_PLACE_SUBJECT;
  `new`: CB_PLACE_SUBJECT and CB_PLACE_RELATION), so a row that moves there moved by the relation flag;
- **the stage's development reads** (all three flags), against the nearest read of the same set with the relation
  flag off, named per set; the commits differ, so a row that moves there may have moved by code between them.

- **the cause traced (Afghanistan):** every answered turn whose hop 0 was served by a tier other than the exact
  one (the paraphrase tier of `TripleIndex.hop`, the facts of the entity at some " of " split of the tail, or the
  search tier, which `planner.accepts` admits at the same splits) on a fact whose subject is a strict
  part of a name the subject placement placed whole ("afghanistan" of "Republic of Afghanistan"), from each read's
  history (the graph's hop and fact nodes), over every read kept with the subject flag.

A row is scored by its set's scorer: 0150's `score_one` (0150's and 0153's sets), 0152's (0152's set), 0156's
`outcome` (0154's to 0158's). Right = the value is the store's; wrong = a value that isn't (a changed fact apart).

    python validation/counts_0155j.py --out validation/logs/counts_0155j_2026-12-25.json [--dev-dir <the reads' folder>]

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
NOT_ONE = ("no_item", "stopped")
PAIRS = [("0154", "acc0154_base_2026-12-24", "acc0154_new_2026-12-24"),
         ("0156", "acc0156_base_2026-12-24", "acc0156_new_2026-12-24"),
         ("0157", "acc0157_base_2026-12-24", "acc0157_new_2026-12-24"),
         ("0158", "acc0158_base_2026-12-25", "acc0158_new_2026-12-25"),
         ("0150", "dev0154_b0150_base_2026-12-24", "dev0154_b0150_new_2026-12-24")]
DEV = [("0152", "tier_0152_2026-12-24", "dev0155_t0152_stage_2026-12-25"),
       ("0150", "dev0154_b0150_base_2026-12-24", "dev0155_l0150_stage_2026-12-25"),
       ("0153", "subject_0153_2026-12-24", "dev0155_s0153_stage_2026-12-25")]


def verdict(set_id: str, q: dict, rec: dict, names) -> str:
    """right / wrong / changed_fact / refused, by the set's own scorer."""
    if rec.get("answer") is None:
        return "refused"
    if set_id == "0152":
        from tier_0152_score import score_one
        v = score_one(q, rec, names)["value"]
    elif set_id in ("0150", "0153"):
        from loop_wrongs_0150_score import score_one
        s = score_one(q, rec, names)
        v = s.get("value", {"right": True, "wrong": False}.get(s.get("answer"), s.get("answer")))
    else:
        from relation_0156_score import outcome
        s = outcome(q, rec, names)
        v = True if s.get("made") in ("refused", "asked_back") else s.get("value", {"right": True, "wrong": False}.get(
            s.get("answer"), s.get("answer")))
    return "changed_fact" if v == "changed_fact" else "right" if v is True else "wrong"


def read(name: str, where: pathlib.Path) -> dict | None:
    p = where / f"{name}.jsonl"
    if not p.exists():
        return None
    return {d["id"]: d for d in map(json.loads, p.open(encoding="utf-8"))}


def compare(set_id: str, base: dict, new: dict, qs: dict, names) -> dict:
    c, rows = collections.Counter(), []
    for i, d in new.items():
        rec = d["rec"]
        case = (rec.get("placed_relation") or {}).get("case")
        c[f"case:{case}"] += 1
        if case not in NOT_ONE:
            continue
        b = (base.get(i) or {}).get("rec") or {}
        now, was = verdict(set_id, qs[i], rec, names), verdict(set_id, qs[i], b, names)
        c[f"{case}: on {now}, off {was}"] += 1
        if now != "refused" and was == "refused":
            c["answered on, refused off"] += 1
            c[f"answered on, refused off: {now}"] += 1
            c["answered on, refused off: certified wrong"] += now == "wrong" and bool(rec.get("verified"))
        if now != "refused" and rec.get("answer") != b.get("answer"):
            rows.append({"id": i, "text": d["text"], "case": case, "on": rec.get("answer"), "off": b.get("answer"),
                         "off_reason": b.get("reason"), "on_verdict": now, "off_verdict": was,
                         "certified": bool(rec.get("verified")), "seed_on": rec.get("seed"), "seed_off": b.get("seed")})
    return {"counts": dict(sorted(c.items())), "rows": rows}


def inside(set_id: str, read_rows: dict, history: pathlib.Path, qs: dict, names) -> dict:
    """The answered turns whose hop 0 a part of a placed name served through the paraphrase tier."""
    from cubbyllm.reasoning.place_relation import fold
    by_text = {d["text"]: d for d in read_rows.values()}
    c, rows = collections.Counter(), []
    for line in history.open(encoding="utf-8"):
        h = json.loads(line)
        d = by_text.get(h.get("question"))
        if d is None or h.get("answer") is None:
            continue
        nodes = (h.get("graph") or {}).get("nodes") or []
        para = [n for n in nodes if n.get("kind") == "hop" and n.get("hop") == 0 and n.get("how") != "lookup"]
        facts = [n for n in nodes if n.get("kind") == "fact"]
        placed = [fold(p) for p in (((d["rec"].get("placed") or {}).get("placed")) or [])]
        c["answered"] += 1
        if not para or not facts:
            continue
        c[f"hop 0 by {para[0].get('how')}"] += 1
        subj = fold(facts[0].get("subj") or "")
        part = [p for p in placed if subj != p and f" {subj} " in f" {p} "]
        if part:
            v = verdict(set_id, qs[d["id"]], d["rec"], names)
            c[f"hop 0 by {para[0].get('how')} on a part of a placed name"] += 1
            c[f"... {v}"] += 1
            rows.append({"id": d["id"], "text": d["text"], "placed": part[0], "fact": facts[0].get("label"),
                         "answer": h.get("answer"), "verdict": v, "certified": bool(h.get("verified"))})
    return {"counts": dict(sorted(c.items())), "rows": rows}


def main(argv=None) -> int:
    from cubbyllm.local_paths import expand
    from loop_wrongs_0150 import Store
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--dev-dir", default=str(LOGS))
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    st = Store()
    sets = {k: {q["id"]: q for q in map(json.loads, open(expand(v), encoding="utf-8"))} for k, v in SETS.items()}
    out = {"same_commit": {}, "stage_dev": {}}
    for set_id, b, n in PAIRS:
        meta = [json.loads((LOGS / f"{x}.meta.json").read_text(encoding="utf-8")) for x in (b, n)]
        assert meta[0]["commit"] == meta[1]["commit"], (b, n)
        r = compare(set_id, read(b, LOGS), read(n, LOGS), sets[set_id], st.names)
        out["same_commit"][f"{set_id}: {b} vs {n} at {meta[0]['commit'][:8]}"] = r
    for set_id, b, n in DEV:
        new = read(n, pathlib.Path(a.dev_dir))
        if new is None:
            out["stage_dev"][f"{set_id}: {n}"] = "not read yet"
            continue
        r = compare(set_id, read(b, LOGS), new, sets[set_id], st.names)
        out["stage_dev"][f"{set_id}: {b} vs {n}"] = r
    out["inside_name"] = {}
    for set_id, name, where in [(p[0], p[2], LOGS) for p in PAIRS] + [(p[0], p[1], LOGS) for p in PAIRS] + \
            [(x[0], x[2], pathlib.Path(a.dev_dir)) for x in DEV]:
        hist = where / f"{name}.history.jsonl"
        rows = read(name, where)
        if rows is None or not hist.exists():
            out["inside_name"][f"{set_id}: {name}"] = "no history kept" if rows is not None else "not read yet"
            continue
        out["inside_name"][f"{set_id}: {name}"] = inside(set_id, rows, hist, sets[set_id], st.names)
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for part, v in out.items():
        for k, r in v.items():
            print(part, "|", k)
            if isinstance(r, str):
                print("  ", r)
                continue
            for x, y in r["counts"].items():
                if not x.startswith("case:") or x[5:] in NOT_ONE:
                    print(f"   {y:4d}  {x}")
            for row in r["rows"]:
                print("     ", row["id"], row["text"][:70], "|", {k: v for k, v in row.items() if k not in ("id", "text")})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
