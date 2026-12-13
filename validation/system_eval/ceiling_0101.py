"""validation/system_eval/ceiling_0101.py -- order 0101 step 7: what the store reaches if every plan were right.

On the CPU, with no model and no network: Mintaka's dev split (0055's rows, `fact_store.audit_sets.mintaka`: the
named items and the gold items are the set's own ids), each question classified by 0055's audit
(`fact_store.audit.classify`) read from the hot store (`fact_store.audit_store.StoreWd`, ``facts_only``: the
statements the store world can say). The first class that holds:
  not_a_value  the gold is yes or no
  on_item      a statement of a named item holds the gold, at any rank (``qualifier_only`` flags a gold held only by
               a start, end or point-in-time qualifier)
  on_item_rev  the gold is an item, one of whose statements has a named item as its value (kind and place links
               left out, as the audit leaves them)
  two_hops     (new) one item stands between a named item and the gold: forward then forward (the named item's
               statement -> an item -> its statement holds the gold), or back then forward (an item whose statement
               points at the named item -> its statement holds the gold; for an item gold, read as the subjects that
               point at both, through the reverse index). Instance of and subclass of are never a hop: class
               membership is not a fact about an item. Nor is the first hop (or the back hop) a kind or place link
               (0055's ``KIND_OR_PLACE``: country, located in, citizenship, origin, sport, language; and contains,
               located in read back, and has parts of the class): being in the named item's place is not a fact
               about it, as the audit rules for on_item_rev. The first run's commonest path, country -> contains,
               reached every state of a country, and the hand check found a hub read back (Delaware <- the U.S. ->
               its head of government) and a property's own page as the middle item: such paths are recorded
               (``place_paths``) and never this class, and a middle item is always an item (a Q-id). A path through a value both point at (named -> X <- gold:
               the same country, the same class) joins almost any two items: it is recorded (``shared``) and is
               never this class. Not searched when every gold item is itself a named item (``gold_named``: a
               comparison, "who is older, A or B": a path from one named item to the other reaches nothing new; the
               probe found sibling paths there). A number reached in two hops is recorded (``number_paths``) and is
               never this class: a count matched on some item one step away is a coincidence as often as a fact
               (the probe: "number of children" of a middle item equal to a count gold)
  elsewhere    the gold is an item of the store, not reached
  not_found    a date, number or text gold no statement reached; and a number held only by quantities that measure
               something else (``unit_mismatch``: a count, "how many" with no unit named, held only by quantities with
               a unit; a share held only by percentages when none is asked). The hand check found "How many
               Constitutions have been enacted in Brazil?" (7) reached by Brazil's unemployment rate (7%) and its
               minimum age of compulsory education (7 years)
Where Mintaka gives the gold as an item, the item is the gold and its text is not matched (the probe: a Commons
category's string "Mario Kart" matched the text of an item gold); a text gold counts only where no item gold is
given. Every reached verdict names its statements (item, property, value, rank, and ``of``: how many values that
property holds on the item, so a gold that is one of a list shows as such; a two-hop path both of them). The
names: each named item, found by its name in the English and in the French question through the store's name index
(the audit's name spans, `audit.name_spans`, looked up as `StoreWd.search_exact`), and by its label or alias written
in the question (`audit.names_found`, 0055's name recall). Rows: one jsonl line a question, resumable.

    python validation/system_eval/ceiling_0101.py --out <dir> [--ids <ids file>] [--no-back]

Wired: STANDALONE (order 0101's harness).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
VAL = os.path.dirname(HERE)
for _p in (VAL, os.path.dirname(VAL)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

__wiring__ = "STANDALONE"

NOT_A_HOP = {"P31", "P279"}                              # instance of, subclass of
FIRST_NOT = {"P31", "P279", "P17", "P131", "P27", "P495", "P641", "P407", "P364",   # audit.KIND_OR_PLACE (a test pins it)
             "P150", "P2670"}                     # + contains (located in, read back) and has parts of the class
MIDDLE_CAP = 400                                         # forward: the items read between a named item and the gold
BACK_CAP = 5000                                          # back: the subjects read from the reverse index, per item
BACK_READ = 150                                          # back, a value gold: the subjects whose statements are read
SHOWN = 5                                                # statements kept per verdict
PERCENT = "http://www.wikidata.org/entity/Q11229"
SHARE = re.compile(r"percent|%|\brate\b|\bshare\b|pourcent|\btaux\b", re.I)    # a question about a share
COUNT = re.compile(r"\bhow many\b|\bcombien\b", re.I)                                # a count: no unit
UNIT = re.compile(r"\b(years?|months?|weeks?|days?|hours?|minutes?|seconds?|km|kilomet\w*|miles?|met(?:er|re)s?|"
                  r"feet|foot|inch\w*|pounds?|kg|kilo\w*|tons?|dollars?|euros?|degrees?|ans|mois|jours?|mètres?)\b", re.I)


def unit_mismatch(st: list[dict], question: str) -> bool:
    """Every statement holding the number measures something the question does not ask: a count ("how many", no unit
    named) held only by quantities with a unit, or a share held only by percentages when no share is asked."""
    if not st or any("unit" not in h for h in st):
        return False
    if COUNT.search(question) and not UNIT.search(question) and all(h["unit"] != "1" for h in st):
        return True
    return all(h["unit"] == PERCENT for h in st) and not SHARE.search(question)


def rows() -> list[dict]:
    """0055's Mintaka rows; a row with an item gold keeps its item golds only (module doc)."""
    from fact_store.audit_sets import mintaka
    out = []
    for r in mintaka():
        items = [g for g in r["golds"] if g["qids"]]
        out.append({**r, "golds": items or r["golds"], "text_golds_dropped": bool(items) and len(items) < len(r["golds"])})
    return out


def _dv(dv: dict) -> str:
    v = dv.get("value")
    if dv.get("type") == "wikibase-entityid":
        return v["id"]
    if dv.get("type") == "time":
        return f"{v['time']}/{v['precision']}"
    if dv.get("type") == "quantity":
        return str(v["amount"])
    if dv.get("type") == "monolingualtext":
        return v["text"]
    return str(v)


def stated(ents: dict, items, golds: list[dict]) -> list[dict]:
    """The statements of ``items`` holding a gold exactly: {item, pid, value, rank, where}."""
    from fact_store.audit import TIME_QUALIFIERS
    from fact_store.audit_values import match, snak_values
    out = []
    for q in items:
        for pid, sts in ((ents.get(q) or {}).get("claims") or {}).items():
            for st in sts:
                for where, dv in snak_values(st):
                    if (where == "main" or where[5:] in TIME_QUALIFIERS) and any(match(dv, g) == "exact" for g in golds):
                        out.append({"item": q, "pid": pid, "value": _dv(dv), "rank": st.get("rank"), "where": where,
                                    "of": len(sts), **({"unit": dv["value"].get("unit")} if dv.get("type") == "quantity" else {})})
    return out


def forward(ents: dict, items, skip=FIRST_NOT) -> dict:
    """{middle item: (named item, pid, rank)}: the item values of the named items' statements, not deprecated, never
    through a link in ``skip`` (kind or place, the module doc)."""
    out = {}
    for q in items:
        for pid, sts in ((ents.get(q) or {}).get("claims") or {}).items():
            if pid in skip:
                continue
            for st in sts:
                v = ((st.get("mainsnak") or {}).get("datavalue") or {}).get("value")
                if st.get("rank") != "deprecated" and isinstance(v, dict) and str(v.get("id", "")).startswith("Q"):
                    out.setdefault(v["id"], (q, pid, st.get("rank")))
    return out


def two_hops(wd, asked: list[str], golds: list[dict], gold_qids: list[str], back: bool = True) -> dict:
    """{"paths": [...], "kind": ff | bf | None, "shared": n, "cut": bool}: the module doc's two-hop search."""
    paths, cut = [], False
    mids = forward(wd.entities(asked), asked)
    cut |= len(mids) > MIDDLE_CAP
    mid_ids = [m for m in mids if m not in asked][:MIDDLE_CAP]
    numbers = 0
    for h in stated(wd.entities(mid_ids), mid_ids, golds):
        if h["pid"] not in NOT_A_HOP and _number(h):
            numbers += 1
        elif h["pid"] not in NOT_A_HOP:
            q, pid, rank = mids[h["item"]]
            paths.append({"kind": "ff", "first": {"item": q, "pid": pid, "value": h["item"], "rank": rank}, "then": h})
    if back and not paths:
        for a in asked:
            subs, total = wd.pointing_at(a, BACK_CAP)
            cut |= total > len(subs)
            to_a = {s["subj"]: s for s in subs if s["pid"] not in FIRST_NOT and s["rank"] != "deprecated"}
            if gold_qids:
                for g in gold_qids:
                    got, gt = wd.pointing_at(g, BACK_CAP)
                    cut |= gt > len(got)
                    for s in got:
                        y = s["subj"]
                        if y in to_a and y.startswith("Q") and y not in asked and y != g and s["pid"] not in NOT_A_HOP and s["rank"] != "deprecated":
                            paths.append({"kind": "bf", "first": {"item": y, "pid": to_a[y]["pid"], "value": a, "rank": to_a[y]["rank"]},
                                          "then": {"item": y, "pid": s["pid"], "value": g, "rank": s["rank"], "where": "main"}})
            else:
                ys = [y for y in to_a if y.startswith("Q") and y not in asked][:BACK_READ]
                cut |= len(to_a) > BACK_READ
                for h in stated(wd.entities(ys), ys, golds):
                    if h["pid"] not in NOT_A_HOP and _number(h):
                        numbers += 1
                    elif h["pid"] not in NOT_A_HOP:
                        paths.append({"kind": "bf", "first": {"item": h["item"], "pid": to_a[h["item"]]["pid"], "value": a,
                                                              "rank": to_a[h["item"]]["rank"]}, "then": h})
    place = 0
    if not paths:                                        # named -(kind or place)-> X -> gold: recorded, never the class
        pmids = {m: v for m, v in forward(wd.entities(asked), asked, NOT_A_HOP).items() if v[1] in FIRST_NOT}
        pids = [m for m in pmids if m not in asked][:MIDDLE_CAP]
        place = sum(1 for h in stated(wd.entities(pids), pids, golds) if h["pid"] not in NOT_A_HOP and not _number(h))
    shared = 0
    if gold_qids:                                        # named -> X <- gold: recorded, never the class
        gfwd = {}
        for ent in wd.entities(gold_qids).values():
            for pid, sts in (ent.get("claims") or {}).items():
                for st in sts:
                    v = ((st.get("mainsnak") or {}).get("datavalue") or {}).get("value")
                    if isinstance(v, dict) and str(v.get("id", "")).startswith("Q"):
                        gfwd[v["id"]] = pid
        named_vals = forward(wd.entities(asked), asked, NOT_A_HOP)
        named_vals.update({v["id"]: (q, pid, None) for q, e in wd.entities(asked).items()
                           for pid in NOT_A_HOP for st in (e.get("claims") or {}).get(pid, [])
                           for v in [((st.get("mainsnak") or {}).get("datavalue") or {}).get("value")] if isinstance(v, dict)})
        shared = len(set(gfwd) & set(named_vals))
    return {"paths": paths[:SHOWN], "n_paths": len(paths), "kind": paths[0]["kind"] if paths else None,
            "shared": shared, "number_paths": numbers, "place_paths": place, "cut": cut}


def _number(h: dict) -> bool:
    """A hit whose value is a number (a quantity's amount), not an item, a date or a text."""
    v = str(h.get("value") or "")
    return not v.startswith("Q") and "/" not in v and v.lstrip("+-").replace(".", "", 1).isdigit()


def names(wd, row: dict) -> dict:
    """Per named item: found through the name index in the English and the French question, and by its label or
    alias written there."""
    from fact_store.audit import name_spans, names_found
    out = {}
    ents = wd.entities(row["asked"] or [])
    for lang, q in (("en", row["question"]), ("fr", row.get("question_fr"))):
        if not q:
            continue
        hits = set()
        for _s, _e, text in name_spans(q, lang):
            hits |= set(wd.search_exact(text, lang)[0])
        for a in row["asked"] or []:
            out.setdefault(a, {})[f"index_{lang}"] = a in hits
            out[a][f"written_{lang}"] = names_found(ents.get(a) or {}, q, lang)
    return out


def classify(wd, row: dict, back: bool = True) -> dict:
    from fact_store.audit import classify as audit_classify
    t = time.time()
    rec = audit_classify(wd, row)
    rec["question"], rec["type"] = row["question"], row["extra"].get("complexity")
    rec["named"] = row["asked"] or []
    rec["text_golds_dropped"] = row["text_golds_dropped"]
    asked = row["asked"] or []
    gold_qids = [q for g in row["golds"] for q in g["qids"]]
    ents = wd.entities(asked)
    if rec.get("class") == "on_item":
        st = sorted(stated(ents, asked, row["golds"]), key=lambda h: h["where"] != "main")   # main values first
        rec["statements"] = st[:SHOWN]
        rec["qualifier_only"] = bool(st) and all(h["where"] != "main" for h in st)
        if unit_mismatch(st, row["question"]):
            rec["class_audit"], rec["class"], rec["unit_mismatch"] = "on_item", "not_found", True
    if rec.get("class") in ("on_item", "on_item_rev") and len(asked) > 1:
        direct = {h["item"] for h in stated(ents, asked, row["golds"])} | {h["asked"] for h in rec.get("hits") or [] if "asked" in h}
        rec["linked_to_all_named"] = set(asked) <= direct
    t2 = time.time()
    rec["gold_named"] = bool(gold_qids) and set(gold_qids) <= set(asked)
    if rec.get("class") in ("elsewhere", "not_found") and asked and not rec["gold_named"]:
        th = two_hops(wd, asked, row["golds"], gold_qids, back)
        rec["two_hops"] = th
        if th["n_paths"]:
            rec["class_audit"], rec["class"] = rec["class"], "two_hops"
    rec["two_hops_s"] = round(time.time() - t2, 2)
    rec["names"] = names(wd, row)
    rec["s"] = round(time.time() - t, 2)
    return rec


def main(argv=None) -> None:
    from fact_store.audit_store import StoreWd
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--ids", default=None, help="only these ids (one a line), in that order")
    ap.add_argument("--no-back", action="store_true", help="two hops forward only (the order's one-hour rule)")
    ap.add_argument("--n", type=int, default=0)
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    rs = rows()
    if a.ids:
        order = [x.strip() for x in open(a.ids, encoding="utf-8") if x.strip()]
        by = {r["id"]: r for r in rs}
        rs = [by[i] for i in order if i in by]
    if a.n:
        rs = rs[:a.n]
    path = os.path.join(a.out, "ceiling_rows.jsonl")
    done = {json.loads(x)["id"] for x in open(path, encoding="utf-8") if x.strip()} if os.path.exists(path) else set()
    t0 = time.time()
    wd = StoreWd(facts_only=True)
    todo = [r for r in rs if r["id"] not in done]
    print(f"ceiling: {len(rs)} questions, {len(done)} done, {len(todo)} to go; store ready in {time.time() - t0:.0f}s", flush=True)
    with open(path, "a", encoding="utf-8") as f:
        for i, r in enumerate(todo):
            f.write(json.dumps({**classify(wd, r, not a.no_back), "back": not a.no_back}, ensure_ascii=False) + "\n")
            f.flush()
            if (i + 1) % 50 == 0:
                print(f"  {i + 1}/{len(todo)} ({time.time() - t0:.0f}s; store calls {wd.src.calls})", flush=True)
    print(f"done in {time.time() - t0:.0f}s; items the store lacks: {len(wd.missing)}", flush=True)


if __name__ == "__main__":
    main()
