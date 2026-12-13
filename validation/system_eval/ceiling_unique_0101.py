"""validation/system_eval/ceiling_unique_0101.py -- order 0101 step 7, after Cowork's hand read of the 40: of the
reached verdicts, those whose gold is the only candidate (Cowork, 2026-12-12: "one value, or the one item two named
items share"), printed beside the ceiling's 51%, which stays an upper bound.

"Reached" is the ceiling's: ``on_item``, ``on_item_rev`` or ``two_hops``, and the gold not named in the question. A
reached verdict is **single** when a plan along the gold's own links would answer with the gold and nothing else,
read from the store (no model, no network):
  one value     a link from a named item to the gold holds no other value: forward, the named item's property holds
                only gold values (``on_item``: its main values; a gold held only by a qualifier is never single);
                back, the only subjects that point at the named item by that property are golds (``on_item_rev``);
                two hops, each hop holds one value: one middle item (forward then forward: the named item's first
                property holds one value; back then forward: one subject points at the named item by the first
                property), and the middle item's second property holds only golds. (A first pass let the middle
                hop hold many items, and "the things on the Moon, their 'facet of'" singled out Apollo 17 because
                only one of thousands has that property: a coincidence, not one value.)
  shared        the question names two items or more, the gold is linked to two of them or more, and the items
                linked to all of those (by the same properties and directions as the gold) are golds only.
Instance of and subclass of are never a link here (as in the ceiling). A list gold (Mintaka gives several) is single
when every candidate is one of its golds. Candidates are counted from the store's reverse index up to ``BACK_CAP``
subjects; past it, a link is never single.

    python validation/system_eval/ceiling_unique_0101.py --rows <ceiling_rows.jsonl> --sample <ids_mintaka.txt>
        [--out <json>]

Wired: STANDALONE (order 0101's harness).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
VAL = os.path.dirname(HERE)
for _p in (VAL, os.path.dirname(VAL)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

__wiring__ = "STANDALONE"
NOT_A_LINK = {"P31", "P279"}
BACK_CAP = 5000


def main_values(ent: dict | None, pid: str) -> list[dict]:
    """The property's main values on an item, deprecated ranks left out (each a datavalue)."""
    out = []
    for st in ((ent or {}).get("claims") or {}).get(pid, []):
        dv = (st.get("mainsnak") or {}).get("datavalue")
        if st.get("rank") != "deprecated" and dv is not None:
            out.append(dv)
    return out


def item_id(dv: dict) -> str | None:
    v = dv.get("value")
    return v.get("id") if dv.get("type") == "wikibase-entityid" and isinstance(v, dict) else None


def is_gold(dv: dict, golds: list[dict]) -> bool:
    from fact_store.audit_values import match
    return any(match(dv, g) == "exact" for g in golds)


def gold_qids(golds: list[dict]) -> set[str]:
    return {q for g in golds for q in g.get("qids") or []}


class Links:
    """The store's links around one question's named items and golds, read once."""

    def __init__(self, wd, golds: list[dict]):
        self.wd, self.golds, self.gq = wd, golds, gold_qids(golds)
        self._back: dict[str, tuple[list[dict], int]] = {}

    def ent(self, q: str) -> dict | None:
        return self.wd.entities([q]).get(q)

    def back(self, q: str) -> tuple[list[dict], int]:
        if q not in self._back:
            self._back[q] = self.wd.pointing_at(q, BACK_CAP)
        return self._back[q]

    def subjects(self, q: str, pid: str) -> list[str] | None:
        """The items pointing at ``q`` by ``pid`` (not deprecated); None when the index was cut short."""
        got, total = self.back(q)
        if total > len(got):
            return None
        return sorted({s["subj"] for s in got if s["pid"] == pid and s["rank"] != "deprecated" and s["subj"].startswith("Q")})

    def all_gold(self, dvs: list[dict]) -> bool:
        return bool(dvs) and all(is_gold(dv, self.golds) for dv in dvs)

    def all_gold_items(self, qs) -> bool:
        qs = set(qs)
        return bool(qs) and qs <= self.gq

    def gold_links(self, a: str) -> list[tuple[str, str]]:
        """How the gold items are linked to the named item ``a``: ("fwd", pid) for a's statement holding a gold,
        ("back", pid) for a gold's statement holding ``a``."""
        out = set()
        for pid in ((self.ent(a) or {}).get("claims") or {}):
            if pid not in NOT_A_LINK and any(item_id(dv) in self.gq for dv in main_values(self.ent(a), pid)):
                out.add(("fwd", pid))
        for g in self.gq:
            for pid in ((self.ent(g) or {}).get("claims") or {}):
                if pid not in NOT_A_LINK and any(item_id(dv) == a for dv in main_values(self.ent(g), pid)):
                    out.add(("back", pid))
        return sorted(out)

    def candidates(self, a: str, link: tuple[str, str]) -> set[str] | None:
        way, pid = link
        if way == "fwd":
            return {q for dv in main_values(self.ent(a), pid) if (q := item_id(dv))}
        got = self.subjects(a, pid)
        return None if got is None else set(got)


def one_value(r: dict, L: Links) -> bool:
    if r["class"] == "on_item":
        return any(h.get("where") == "main" and L.all_gold(main_values(L.ent(h["item"]), h["pid"]))
                   for h in r.get("statements") or [])
    if r["class"] == "on_item_rev":
        for h in r.get("hits") or []:
            if "asked" in h:
                got = L.subjects(h["asked"], h["pid"])
                if got is not None and L.all_gold_items(got):
                    return True
        return False
    th = r["two_hops"] if isinstance(r["two_hops"], dict) else json.loads(r["two_hops"])
    for p in th["paths"]:
        f, t = p["first"], p["then"]
        if p["kind"] == "ff":
            mids = [item_id(dv) for dv in main_values(L.ent(f["item"]), f["pid"])]
        else:
            mids = L.subjects(f["value"], f["pid"])
        if not mids or None in mids or len(set(mids)) != 1:
            continue
        ends = [dv for m in mids for dv in main_values(L.ent(m), t["pid"])]
        if L.all_gold(ends):
            return True
    return False


def shared(r: dict, L: Links) -> bool:
    if not L.gq:
        return False
    named = [a for a in r.get("named") or [] if a not in L.gq]
    linked = {a: ls for a in named if (ls := L.gold_links(a))}
    if len(linked) < 2:
        return False
    common = None
    for a, ls in linked.items():
        cands = set()
        for link in ls:
            got = L.candidates(a, link)
            if got is None:
                return False
            cands |= got
        common = cands if common is None else common & cands
    return L.all_gold_items(common - set(named))


def verdict(r: dict, golds: list[dict], wd) -> dict:
    L = Links(wd, golds)
    one = one_value(r, L)
    two = shared(r, L) if len(r.get("named") or []) > 1 else False
    return {"id": r["id"], "class": r["class"], "type": r.get("type"), "one_value": one, "shared": two,
            "single": one or two}


def main(argv=None) -> None:
    from ceiling_0101 import rows as mintaka_rows
    from ceiling_read_0101 import reached, share
    from fact_store.audit_store import StoreWd
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", required=True)
    ap.add_argument("--sample", required=True)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    rows = [json.loads(x) for x in open(a.rows, encoding="utf-8") if x.strip()]
    sample = {x.strip() for x in open(a.sample, encoding="utf-8") if x.strip()}
    golds = {r["id"]: r["golds"] for r in mintaka_rows()}
    wd, t0 = StoreWd(facts_only=True), time.time()
    got = [verdict(r, golds[r["id"]], wd) for r in rows if reached(r)]
    out = {"rule": __doc__.split("\n\n")[1], "seconds": round(time.time() - t0)}
    for name, keep in (("the_400", lambda v: v["id"] in sample), ("the_2000", lambda v: True)):
        n = sum(1 for r in rows if name == "the_2000" or r["id"] in sample)
        vs = [v for v in got if keep(v)]
        single = [v for v in vs if v["single"]]
        out[name] = {"questions": n, "reached": share(len(vs), n), "single": share(len(single), n),
                     "single_of_reached": round(len(single) / max(len(vs), 1), 4),
                     "by_how": {"one_value": sum(v["one_value"] for v in vs),
                                "shared_only": sum(v["shared"] and not v["one_value"] for v in vs)},
                     "by_class": {c: {"reached": sum(v["class"] == c for v in vs),
                                      "single": sum(v["class"] == c and v["single"] for v in vs)}
                                  for c in ("on_item", "on_item_rev", "two_hops")},
                     "by_type": {t: f"{sum(v['single'] for v in g)}/{len(g)}"
                                 for t, g in sorted(collections.defaultdict(list, {
                                     k: [v for v in vs if v["type"] == k] for k in {v["type"] for v in vs}}).items())}}
    out["ids_single_2000"] = sorted(v["id"] for v in got if v["single"])
    print(json.dumps({k: v for k, v in out.items() if k != "ids_single_2000"}, indent=1))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1)
            f.write("\n")


if __name__ == "__main__":
    main()
