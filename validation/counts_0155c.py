"""validation/counts_0155c.py -- order 0155's item 2c, before anything is built: the everyday restate ("What is the
capital / currency / official language of X?") taken through the placement, offline, on 0150's B and 0152's set.
Row by row: what today's read said (answer, tier, the tier scorer's verdict), whether the host places the subject on
one item and the relation on one property (0153's and 0154's placement run here on the question, as in
`counts_0157`), and, where it does, what 0157's read by id gives -- the live source's cached statements of the
property with their rank and dates (`statement_time.read`, the item's end included), else the store's (no dates) --
and the tier those statements carry: standing (said plainly), ended (said in the past), or undated (hedged).

    python validation/counts_0155c.py --histories <folder> [...] --out validation/logs/counts_0155c_<date>.json

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
from cubbyllm.local_paths import expand  # noqa: E402

__wiring__ = "STANDALONE"

SETS = {"0150 B": ("$CUBBY_DATASETS/benches/loop_wrongs_0150/set.jsonl", "reg0156_b0150_new_2026-12-24"),
        "0152": ("$CUBBY_DATASETS/benches/tier_0152/set.jsonl", "tier_0152_2026-12-24")}


def id_values(src, st, qid: str, pid: str) -> tuple[str, list]:
    """(the source read, [{names or date, tier}]): the live cache's statements with their dates, else the store's."""
    from cubbyllm.reasoning import statement_time as T
    claims = src._claims(qid)
    if claims:
        end = T.item_end(claims)
        out = []
        for s in claims.get(pid, []):
            dv = (s.get("mainsnak") or {}).get("datavalue") or {}
            if s.get("rank") == "deprecated" or dv.get("type") != "wikibase-entityid":
                continue
            when = T.read(s, src._qual_times(s), end)
            out.append({"id": dv["value"]["id"], "names": st.names(dv["value"]["id"]), "rank": s.get("rank"),
                        "end": when.get("end"), "tier": "standing" if T.standing(when) else
                        "ended" if T.ended(when) else "dated"})
        return "live cache", out
    from loop_wrongs_0150 import value_of
    vals = [v for v in (value_of(st, qid, s) for s in st.truthy(qid, int(pid[1:]))) if v]
    return "store", [{**v, "tier": "undated"} for v in vals]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--histories", nargs="*", default=[])
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    os.environ["CB_PLACE_SUBJECT"] = "1"
    from counts_0157 import offline_place, read_rows, verdict
    from cubby_serve.board.store_client import labels_fn, relation_store
    from cubbyllm.reasoning import place_relation as PR, place_subject as P
    from cubbyllm.sources.wikidata import CACHE, WikidataSource
    from loop_wrongs_0150 import Store
    from loop_wrongs_0150_score import value_right
    labels, store, table, st = labels_fn(), relation_store(), PR.load(), Store()
    src = WikidataSource(cache_dir=CACHE, offline=True)
    rep = {"sets": {}, "rows": []}
    for name, (path, read) in SETS.items():
        rows, hist = read_rows(read, a.histories)
        c = collections.Counter()
        for q in map(json.loads, open(expand(path), encoding="utf-8")):
            d = rows.get(q["id"])
            hs = hist.get(q["text"]) or []
            if d is None or not any(h.get("restated") for h in hs):
                continue
            rec = d["rec"]
            v, cert, s = verdict("0152" if name == "0152" else "0150", q, rec, st.names)
            today = {"answer": rec.get("answer"), "tier": rec.get("tier"), "verdict": v, "certified": cert,
                     "outcome": s.get("outcome") or ("right" if s.get("matches") else None)}
            off = offline_place(P, PR, q["text"], labels, store, table)
            row = {"set": name, "id": q["id"], "cls": q["cls"], "lang": q["lang"], "text": q["text"], "today": today,
                   "placed": off["case"]}
            c["restate rows"] += 1
            c[f"placed: {off['case']}"] += 1
            if off["case"] == "placed":
                how, vals = id_values(src, st, off["qid"], off["pid"])
                ans = rec.get("answer")
                same = [x for x in vals if ans is not None and value_right(ans, x)]
                row.update(qid=off["qid"], pid=off["pid"], id_read=how, values=vals,
                           against_today="today refused" if ans is None else "same value" if same else
                           "another value" if vals else "no statement")
                tiers = sorted({x["tier"] for x in (same or vals)})
                row["tier_by_id"] = "+".join(tiers) or None
                c[f"id read from: {how}"] += 1
                c[f"beside today: {row['against_today']}"] += 1
                c[f"today {today['tier'] or 'plain'} -> by id {row['tier_by_id']}"] += 1
            rep["rows"].append(row)
        rep["sets"][name] = dict(sorted(c.items()))
        print(name, json.dumps(rep["sets"][name], ensure_ascii=False), flush=True)
    pathlib.Path(a.out).write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
