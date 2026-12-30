"""validation/counts_0155g.py -- order 0155, Cowork's count before the ruling on an edge end (2026-12-25, 04:48).

The relations the sets read: capital (P36), currency (P38), official language (P37), head of state (P35) and head of
government (P6). Over the sovereign and former states (the sets' subjects, `loop_wrongs_0150.scan_states`), the count
takes every statement whose end is a time in the current year at year precision (or month precision), and every
statement whose end is stated as unknown. For each (state, relation) holding one, it asks what the tier says, asked
now, today.

- **The ends, from the live cache and the store:** a statement's end qualifier (P582) with its precision (the
  qualifier's node in the store). Where the statement has no end of its own, the item's end counts (P576, P582), as
  `statement_time.read` reads it. The store's input is January's dump, so the year's own ends are in the live cache
  only (each state's claims, where a bench read them). An end stated as none ("novalue": no end) is counted apart:
  the tier reads it as standing, while the sampler's `b_kind` reads any end qualifier as an end.
- **What the tier says:** the statements as `WikidataSource.facts` reads them under CB_STATEMENT_TIME=1 (`read`,
  `merge`, `pick`, `ended`).
  - Where the live cache holds the item, its own statements are read.
  - Elsewhere the store's are read, written both ways the live source writes a year-only time ("2026-00-00" and
    "2026-01-01"), because `_qual_times` keeps the digits and drops the precision.
  - The outcomes:
    - plainly: said in the present;
    - in the past: said with its end;
    - asks: it ended at a time not given, so the tier asks which time is meant;
    - another value: a value other than this one is said;
    - no one value: `pick` orders nothing.
  - The time rule hedges only an undated value, so no statement with an end is hedged.
- **The sampler's class** (`b_kind`, `b_fits`): current, ended statements, ended state, or neither.

    python validation/counts_0155g.py <entities_all.jsonl> --out validation/logs/counts_0155g_<date>.json

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import sys
from types import SimpleNamespace

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]

__wiring__ = "STANDALONE"

PIDS = {36: "capital", 38: "currency", 37: "official language", 35: "head of state", 6: "head of government"}
END, ITEM_ENDS, TIMES = 582, (576, 582), (580, 582, 585)
RANK = {0: "deprecated", 1: "normal", 2: "preferred"}
CLASSES = ("b_current", "b_ended_statements", "b_ended_state")


def typed(v) -> str | None:
    """A value's time; "somevalue" (stated as unknown) and "novalue" (stated as none) as the store keeps them."""
    return (v.get("typed") or [None])[0] if isinstance(v, dict) else v if v in ("somevalue", "novalue") else None


def kind_of(t, prec: int, year: str) -> str | None:
    """'?' an end stated as unknown, 'none' an end stated as none, 'year' / 'month' this year, None otherwise."""
    return {"somevalue": "?", "novalue": "none"}.get(t) or (edge(t, prec, year) if t else None)


def live_ends(claims: dict, pid: int, year: str) -> list:
    """The live cache's statements of `pid` with an edge end, as `ends` reads the store's, and how the source wrote
    the time ('written': its month and day digits)."""
    def snaks(qs):
        for q in qs:
            v = (q.get("datavalue") or {}).get("value") or {}
            t = {"somevalue": "somevalue", "novalue": "novalue"}.get(q.get("snaktype")) or v.get("time")
            yield t, int(v.get("precision") or 11), (v.get("time") or "")[5:11]
    item = [x for p in ITEM_ENDS for s in claims.get(f"P{p}", []) if s.get("rank") != "deprecated"
            for x in snaks([s.get("mainsnak") or {}])]
    out = []
    for s in claims.get(f"P{pid}", []):
        v = ((s.get("mainsnak") or {}).get("datavalue") or {}).get("value")
        if s.get("rank") == "deprecated" or not isinstance(v, dict) or "id" not in v:
            continue
        own = list(snaks((s.get("qualifiers") or {}).get(f"P{END}", [])))
        for (t, prec, w), how in [(x, "statement") for x in own] or [(x, "item") for x in item]:
            e = kind_of(t, prec, year)
            if e:
                out.append({"value": v["id"], "rank": s.get("rank"), "edge": e, "with": how, "written": w})
    return out


def precision(nodes: dict, h) -> int:
    return int((nodes.get(h or "") or {}).get("wikibase:timePrecision") or 11)


def edge(t: str, prec: int, year: str) -> str | None:
    """The end's edge: 'year' (year precision, this year), 'month' (month precision, this year), None otherwise."""
    if t.lstrip("+")[:4] != year:
        return None
    return {9: "year", 10: "month"}.get(prec)


def quals(s: dict, nodes: dict, want=TIMES):
    """(pid, the time, "somevalue" or "novalue", precision) of the statement's time qualifiers."""
    hn = s.get("hot_qualifier_nodes") or []
    for i, (qp, qv) in enumerate(s.get("hot_qualifiers") or []):
        if qp in want:
            h = hn[i][1] if i < len(hn) and hn[i][0] == qp else None
            yield qp, typed(qv), precision(nodes, h)


def ends(ent: dict, pid: int, year: str) -> list:
    """The statements of `pid` with an edge end: {value, rank, edge ('year', 'month', '?'), with ('statement', 'item')}."""
    nodes, out = ent.get("nodes") or {}, []
    item = [(t, p) for s in ent.get("statements", []) if s["pid"] in ITEM_ENDS and s.get("rank") != 0
            for t, p in [(typed(s.get("value")), precision(nodes, s.get("value_node")))]]
    for s in ent.get("statements", []):
        if s["pid"] != pid or s.get("rank") == 0 or not isinstance(s.get("value"), dict) or "entity" not in s["value"]:
            continue
        own = [(t, p) for qp, t, p in quals(s, nodes, (END,))]
        for (t, p), how in [(x, "statement") for x in own] or [(x, "item") for x in item]:
            e = kind_of(t, p, year)
            if e:
                out.append({"value": s["value"]["entity"], "rank": RANK[s["rank"]], "edge": e, "with": how})
    return out


def written(t: str, prec: int, way: str) -> str:
    t = t if t[:1] in "+-" else "+" + t
    if prec == 9:
        return t[:5] + ("-00-00" if way == "00" else "-01-01") + t[11:]
    if prec == 10:
        return t[:8] + ("-00" if way == "00" else "-01") + t[11:]
    return t


def claims_of(ent: dict, pid: int, way: str) -> dict:
    """The store's statements of `pid` and the item's ends, as the live source's claims, a year written `way`."""
    nodes, out = ent.get("nodes") or {}, {}
    for s in ent.get("statements", []):
        p, raw = s["pid"], s.get("value")
        v = raw if isinstance(raw, dict) else {}
        if p not in (pid, *ITEM_ENDS) or s.get("rank") == 0:
            continue
        if "entity" in v:
            snak = {"snaktype": "value", "datavalue": {"type": "wikibase-entityid", "value": {"id": v["entity"]}}}
        elif "typed" in v:
            prec = precision(nodes, s.get("value_node"))
            snak = {"snaktype": "value", "datavalue": {"type": "time", "value": {"time": written(v["typed"][0], prec, way),
                                                                                "precision": prec}}}
        else:
            snak = {"snaktype": raw if raw in ("somevalue", "novalue") else "somevalue"}
        q = collections.defaultdict(list)
        for qp, t, prec in quals(s, nodes):
            if t is None:
                continue
            q[f"P{qp}"].append({"snaktype": t} if t in ("somevalue", "novalue") else
                               {"snaktype": "value", "datavalue": {"value": {"time": written(t, prec, way), "precision": prec}}})
        out.setdefault(f"P{p}", []).append({"rank": RANK[s["rank"]], "mainsnak": snak, "qualifiers": dict(q)})
    return out


def tier(claims: dict, pid: int) -> tuple[str, str | None, dict | None]:
    """(what the tier says, the value said, its dates), asked now, on the claims."""
    from cubbyllm.reasoning import statement_time as T
    from cubbyllm.sources.wikidata_times import WikiTimes
    end, times = T.item_end(claims), {}
    for s in claims.get(f"P{pid}", []):
        dv = (s.get("mainsnak") or {}).get("datavalue") or {}
        if s.get("rank") == "deprecated" or dv.get("type") != "wikibase-entityid":
            continue
        v = dv["value"]["id"]
        times[v] = T.merge(times.get(v), T.read(s, WikiTimes._qual_times(s), end))
    if not times:
        return "nothing read", None, None
    if len(times) == 1:
        v = next(iter(times))
    else:
        got = T.pick([(v, SimpleNamespace(obj=v)) for v in times], times)
        if got is None:
            return "no one value", None, None
        v = got[0]
    w = times[v]
    return ("asks" if w["end"] == "?" else "in the past") if T.ended(w) else "plainly", v, w


def outcome(said: str, v, e: dict, w) -> str:
    if said in ("no one value", "nothing read"):
        return said
    if v != e["value"]:
        return "another value, " + ("standing" if w and not w.get("end") else "with its own end")
    return said


def sampler(st, qid: str, pid: int) -> str:
    from loop_wrongs_0150 import b_fits, b_kind
    k = b_kind(st, qid, pid)
    return next((c for c in CLASSES if b_fits(c, k)), "neither")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    os.environ["CB_STATEMENT_TIME"] = "1"
    from cubbyllm.reasoning import statement_time as T
    from cubbyllm.sources.wikidata import CACHE, WikidataSource
    from loop_wrongs_0150 import Store, scan_states
    T.ASKED_NOW.set(True)
    year, st = T.today()[:4], Store()
    src = WikidataSource(cache_dir=CACHE, offline=True)
    states, former = scan_states(a.src)
    rows, shapes, cover, held = [], collections.Counter(), collections.Counter(), collections.Counter()
    for kind, ids in (("sovereign state", states), ("former state", former)):
        for qid in ids:
            ent = st.entity(qid)
            for s in ent.get("statements", []):
                if s["pid"] in PIDS:
                    shapes.update((qv if isinstance(qv, str) else "typed" if typed(qv) else str(qv)[:40])
                                  for qp, qv in s.get("hot_qualifiers") or [] if qp == END)
            live = src._claims(qid)
            cover[kind] += bool(live)
            for pid in PIDS:
                held[PIDS[pid]] += bool(live and live.get(f"P{pid}"))
            for pid in PIDS:
                les = [dict(e, found="live cache") for e in (live_ends(live, pid, year) if live else [])]
                seen = {(e["value"], e["edge"]) for e in les}
                es = les + [dict(e, found="store") for e in ends(ent, pid, year) if (e["value"], e["edge"]) not in seen]
                if not es:
                    continue
                cls = sampler(st, qid, pid)
                for e in es:
                    r = {"qid": qid, "kind": kind, "relation": PIDS[pid], "class": cls, "label": st.label(qid, "en"),
                         "value_label": st.label(e["value"], "en"), **e}
                    if live and f"P{pid}" in live:
                        said, v, w = tier(live, pid)
                        r["read"], r["tier"] = "live cache", outcome(said, v, e, w)
                        r["live_end"] = (w or {}).get("end") if v == e["value"] else None
                    else:
                        r["read"] = "store"
                        for way in ("00", "01"):
                            said, v, w = tier(claims_of(ent, pid, way), pid)
                            r[f"tier_{way}"] = outcome(said, v, e, w)
                    rows.append(r)
    rep = {"year": year, "states": len(states), "former states": len(former), "end qualifier shapes": dict(shapes),
           "in the live cache": dict(cover), "relation held in the live cache": dict(held),
           "rows": rows, "by": {}}
    for r in rows:
        said = r.get("tier") or f"{r['tier_00']} | {r['tier_01']}"
        w = f" written {r['written']}" if r.get("written") and r["edge"] in ("year", "month") else ""
        k = f"{r['edge']} end ({r['with']}, found in the {r['found']}{w}), {r['read']}: {said}; sampler: {r['class']}"
        rep["by"][k] = rep["by"].get(k, 0) + 1
    print(f"year {year}: {len(states)} sovereign, {len(former)} former states; end qualifier shapes {dict(shapes)}")
    print(f"  in the live cache: {dict(cover)}; the relation held there: {dict(held)}")
    for k, n in sorted(rep["by"].items(), key=lambda x: -x[1]):
        print(f"  {n:4d}  {k}")
    pathlib.Path(a.out).write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
