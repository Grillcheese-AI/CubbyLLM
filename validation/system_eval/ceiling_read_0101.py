"""validation/system_eval/ceiling_read_0101.py -- order 0101 step 7's table, from ``ceiling_0101``'s rows: an upper
bound ("if every plan were right"), never a system result.

  classes      by class, on the 400 and on the 2,000, each share with its Wilson 95% interval; by Mintaka's nine
               complexity types; the comparisons whose gold is a named item (``gold_named``) counted apart
  two sums     all that the store reaches (on_item, on_item_rev, two_hops), and the part a plan can express today
               (``--expressible``, from step 7's reading of the code: one hop forward (``on_item``, less a gold held
               only by a qualifier, which a plan cannot return) and two hops forward (``two_hops_ff``); a hop read
               backwards is not expressible today
  the paths    two hops forward then forward or back then forward; numbers reached in two hops and paths through a
               shared value, recorded and never in a sum; a gold held only by a qualifier; a search cut short
  two named    where a question names two items or more and the gold is reached, whether it is linked to all
  the names    each named item found through the store's name index, and written in the question, English and French
  the funnel   on the 400 (``--records`` of arm C on ``mintaka_en``), each class crossed with where the question
               ended (``read_0101.step``): reached in one hop and not spoken is the proposer's loss or the gate's
  to read      ``--read-sample``: 20 reached and 20 not, seeded, for Cowork's hand read before the table is quoted

    python validation/system_eval/ceiling_read_0101.py --rows <ceiling_rows.jsonl> --sample <ids_mintaka.txt>
        [--records <c_*_mintaka_en.jsonl>] [--expressible on_item,two_hops_ff] [--out <json>]

Wired: STANDALONE (order 0101's harness).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VAL = os.path.dirname(HERE)
for _p in (VAL, os.path.dirname(VAL)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

__wiring__ = "STANDALONE"

CLASSES = ("not_a_value", "on_item", "on_item_rev", "two_hops", "elsewhere", "not_found")
REACHED = ("on_item", "on_item_rev", "two_hops")


def share(k: int, n: int) -> dict:
    from system_eval.grade import wilson
    lo, hi = wilson(k, n)
    return {"n": k, "of": n, "share": round(k / max(1, n), 4), "ci95": [round(lo, 4), round(hi, 4)]}


def expressed(r: dict, expressible: tuple) -> bool:
    """Whether a plan of today could reach the row's gold: its class is named, ``on_item`` less a gold held only by a
    qualifier, ``two_hops_ff`` a two-hop path forward then forward."""
    c = r["class"]
    if c == "on_item":
        return "on_item" in expressible and not r.get("qualifier_only")
    if c == "two_hops":
        return "two_hops" in expressible or (f"two_hops_{(r.get('two_hops') or {}).get('kind')}" in expressible)
    return c in expressible


def reached(r: dict) -> bool:
    """A reached class, a comparison whose gold the question names left out (any statement naming it "reaches" it)."""
    return r["class"] in REACHED and not r.get("gold_named")


def table(rows: list[dict], expressible: tuple) -> dict:
    n = len(rows)
    cls = collections.Counter(r["class"] for r in rows)
    named = [r for r in rows if r.get("gold_named")]
    out = {"classes": {c: share(cls.get(c, 0), n) for c in CLASSES},
           "reached": share(sum(1 for r in rows if reached(r)), n),
           "expressible": share(sum(1 for r in rows if reached(r) and expressed(r, expressible)), n),
           "gold_named": {"n": len(named), "by_class": dict(collections.Counter(r["class"] for r in named))},
           "by_type": {}}
    for t in sorted({r.get("type") for r in rows}):
        sub = [r for r in rows if r.get("type") == t]
        c = collections.Counter(r["class"] for r in sub)
        out["by_type"][t] = {"n": len(sub), **{k: c.get(k, 0) for k in CLASSES},
                             "reached": share(sum(1 for r in sub if reached(r)), len(sub)),
                             "expressible": share(sum(1 for r in sub if reached(r) and expressed(r, expressible)), len(sub)),
                             "gold_named": sum(1 for r in sub if r.get("gold_named"))}
    th = [r.get("two_hops") or {} for r in rows]
    out["paths"] = {"two_hops_ff": sum(1 for r in rows if r["class"] == "two_hops" and r["two_hops"]["kind"] == "ff"),
                    "two_hops_bf": sum(1 for r in rows if r["class"] == "two_hops" and r["two_hops"]["kind"] == "bf"),
                    "number_only": sum(1 for r, t in zip(rows, th) if t.get("number_paths") and r["class"] != "two_hops"),
                    "shared_value_only": sum(1 for r, t in zip(rows, th) if t.get("shared") and r["class"] != "two_hops"),
                    "place_only": sum(1 for r, t in zip(rows, th) if t.get("place_paths") and r["class"] != "two_hops"),
                    "on_item_one_value": sum(1 for r in rows if r["class"] == "on_item" and not r.get("gold_named")
                                             and any(h.get("of") == 1 for h in r.get("statements") or [])),
                    "on_item_in_a_list": sum(1 for r in rows if r["class"] == "on_item" and not r.get("gold_named")
                                             and (r.get("statements") or []) and all((h.get("of") or 1) > 1 for h in r["statements"])),
                    "search_cut": sum(1 for t in th if t.get("cut")),
                    "qualifier_only": sum(1 for r in rows if r["class"] == "on_item" and r.get("qualifier_only")),
                    "unit_mismatch": sum(1 for r in rows if r.get("unit_mismatch")),
                    "text_golds_dropped": sum(1 for r in rows if r.get("text_golds_dropped")),
                    "back_searched": all(r.get("back", True) for r in rows)}
    two = [r for r in rows if len(r.get("named") or []) > 1 and r["class"] in ("on_item", "on_item_rev")]
    out["two_named"] = {"reached": len(two), "linked_to_all": sum(1 for r in two if r.get("linked_to_all_named"))}
    items = [v for r in rows for v in (r.get("names") or {}).values()]
    out["names"] = {k: share(sum(1 for v in items if v.get(k)), sum(1 for v in items if k in v))
                    for k in ("index_en", "index_fr", "written_en", "written_fr")}
    q_all = [r for r in rows if r.get("names")]
    out["names_all_in_question"] = {lang: share(sum(1 for r in q_all if all(v.get(f"index_{lang}") for v in r["names"].values())),
                                                len(q_all)) for lang in ("en", "fr")}
    out["seconds"] = {"mean": round(sum(r.get("s", 0) for r in rows) / max(1, n), 2),
                      "two_hops_sum": round(sum(r.get("two_hops_s", 0) for r in rows), 1)}
    return out


def crossed(rows: list[dict], records: dict) -> dict:
    from system_eval.read_0101 import step
    out = collections.defaultdict(collections.Counter)
    for r in rows:
        rec = records.get(r["id"])
        if rec is not None:
            out["gold_named" if r.get("gold_named") else r["class"]][step(rec)] += 1
    return {c: dict(v) for c, v in out.items()}


def to_read(rows: list[dict], k: int = 20, seed: str = "0101:ceiling", golds: dict | None = None) -> list[dict]:
    """20 reached and 20 not, for the hand read; each with Mintaka's gold (``golds``: id -> its names and ids)."""
    rng = random.Random(seed)
    golds = golds or {}
    got = sorted((r for r in rows if reached(r)), key=lambda r: r["id"])
    not_got = sorted((r for r in rows if not reached(r)), key=lambda r: r["id"])
    pick = rng.sample(got, min(k, len(got))) + rng.sample(not_got, min(k, len(not_got)))
    return [{"id": r["id"], "type": r.get("type"), "class": r["class"], "question": r.get("question"),
             "gold": golds.get(r["id"]), "named": r.get("named"), "statements": r.get("statements") or r.get("hits") or
             (r.get("two_hops") or {}).get("paths")} for r in pick]


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", required=True)
    ap.add_argument("--sample", required=True, help="ids_mintaka.txt: the 400")
    ap.add_argument("--records", default=None, help="arm C's records on mintaka_en (the funnel)")
    ap.add_argument("--expressible", default="on_item,two_hops_ff", help="classes a plan runs today (step 7)")
    ap.add_argument("--read-sample", default=None, help="write 20 reached and 20 not (the 400) here, for Cowork's read")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    rows = [json.loads(x) for x in open(a.rows, encoding="utf-8") if x.strip()]
    ids400 = {x.strip() for x in open(a.sample, encoding="utf-8") if x.strip()}
    r400 = [r for r in rows if r["id"] in ids400]
    exp = tuple(x for x in a.expressible.split(",") if x)
    out = {"bound": "an upper bound: what the store reaches if every plan were right; never a system result",
           "expressible_classes": exp, "the_400": table(r400, exp), "the_2000": table(rows, exp) if len(rows) > len(r400) else None}
    if a.records:
        recs = {r["id"]: r for r in map(json.loads, open(a.records, encoding="utf-8")) if r}
        out["crossed_400"] = crossed(r400, recs)
    if a.read_sample:
        with open(a.read_sample, "w", encoding="utf-8") as f:
            from system_eval.bench import mintaka_dev
            golds = {g["id"]: {"names": g["golds"], "ids": g["meta"]["gold_ids"]} for g in mintaka_dev("en")}
            for r in to_read(r400, golds=golds):
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    text = json.dumps(out, indent=1, ensure_ascii=False)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(text)
    print(text)


if __name__ == "__main__":
    main()
