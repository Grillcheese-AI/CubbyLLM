"""validation/counts_0157.py -- order 0157's item 1, before anything is built: on the five spent sets, offline,
(a) the questions where the host places the subject on one item and the relation on one property; (b) on each, what a
read by id gives (the item's statements for the property, from the store and from the live source's cache) beside
what the walk said on 2026-12-24; (c) every answer of those reads whose walked fact is wikikg's, with the scorer's
verdict; (d) where the id read finds no statement, how many, and what the walk says there today.

The placement is the read's own record where the read ran with both flags; elsewhere (0150's part A, 0152's set) it is
0153's and 0154's placement run here on the question (`CB_PLACE_SUBJECT=1`, the frozen rules 6 and 7). The walked
fact is the history file's trace for the question; it is wikikg's when its text is one of the wiki world's facts (the
mount's own triples, hygiene and templates). No seat, no walk, no network.

    python validation/counts_0157.py --histories <folder> [<folder> ...] --out validation/logs/counts_0157_<date>.json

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

LOGS = ROOT / "validation" / "logs"
SETS = {"0150": "$CUBBY_DATASETS/benches/loop_wrongs_0150/set.jsonl", "0152": "$CUBBY_DATASETS/benches/tier_0152/set.jsonl",
        "0153": "$CUBBY_DATASETS/benches/subject_0153/set.jsonl",
        "0154": "$CUBBY_DATASETS/benches/relation_0154/acceptance/set.jsonl",
        "0156": "$CUBBY_DATASETS/benches/relation_0156/acceptance/set.jsonl"}
# the reads of 2026-12-24 per set, the first holding a row wins: (read, whether it ran with both flags)
READS = {"0150": [("reg0156_b0150_new_2026-12-24", True), ("dev0153_served_on_2026-12-24", False)],
         "0152": [("tier_0152_2026-12-24", False)], "0153": [("reg0156_s0153_new_2026-12-24", True)],
         "0154": [("reg0156_a0154_new_2026-12-24", True)], "0156": [("acc0156_new_2026-12-24", True)]}
PAGAN = "What is the capital of Pagan kingdom?"


def key(fact: str) -> str:
    return " ".join(str(fact).split())


def wiki_facts() -> set:
    from cubbyllm.worlds.wikikg import TRIPLETS, facts_from_triples, hygiene, load_triples
    triples, _ = hygiene(load_triples(TRIPLETS))
    return {key(f) for f in facts_from_triples(triples)}


def find(name: str, folders: list) -> pathlib.Path | None:
    for d in [LOGS, *map(pathlib.Path, folders)]:
        if (d / name).exists():
            return d / name
    return None


def read_rows(name: str, folders: list) -> tuple[dict, dict]:
    """id -> the read's row; question -> its history entries in order (each with the facts learned before it)."""
    rows = {d["id"]: d for d in map(json.loads, open(find(name + ".jsonl", folders), encoding="utf-8"))}
    hist, earlier = collections.defaultdict(list), set()
    hp = find(name + ".history.jsonl", folders)
    for line in open(hp, encoding="utf-8") if hp else ():
        h = json.loads(line)
        h["_earlier"] = set(earlier)
        hist[h["question"]].append(h)
        earlier |= {key(x["fact"]) for x in h.get("learned") or []}
    return rows, hist


def world_of(h: dict | None, wiki: set) -> str:
    """Whose the walked fact is: the wiki world's, a fact the source fetched on this turn or an earlier one, or other."""
    if not h or not h.get("trace"):
        return "no trace"
    now = {key(x["fact"]) for x in h.get("learned") or []}
    got = []
    for f in map(key, h["trace"]):
        got.append("wikikg" if f in wiki and f not in now else "fetched now" if f in now else
                   "fetched earlier" if f in h["_earlier"] else "other")
    return "+".join(sorted(set(got)))


def verdict(name: str, q: dict, rec: dict, names) -> tuple[str, bool, dict]:
    import loop_wrongs_0150_score as L
    import relation_0156_score as R6
    import tier_0152_score as T2
    ans = rec.get("answer")
    s = R6.outcome(q, rec, names) if name == "0156" else T2.score_one(q, rec, names) if name == "0152" else \
        L.score_one(q, rec, names)
    if "made" in s:
        return s["made"], s["made"] == "said" and bool(rec.get("verified")), s
    if "answer" in s:
        return s["answer"], bool(s["certified_wrong"]), s
    if ans is None:
        return "refused", False, s
    bad = s.get("kill", s.get("wrong"))
    v = "wrong" if bad else "changed_fact" if s["value"] == "changed_fact" else \
        "right" if s.get("outcome") in ("now", "past") or s.get("matches") else "other"
    return v, bool(s.get("certified_kill", s.get("certified_wrong"))), s


def cache_values(src, st, qid: str, pid: str) -> list | None:
    """The live source's cached statements for the property (None: the item is not in the cache)."""
    claims = src._claims(qid)
    if not claims:
        return None
    out = []
    for s in claims.get(pid, []):
        dv = (s.get("mainsnak") or {}).get("datavalue") or {}
        if s.get("rank") == "deprecated" or not dv:
            continue
        v = dv.get("value")
        if dv.get("type") == "wikibase-entityid":
            out.append({"id": v["id"], "names": st.names(v["id"])})
        elif dv.get("type") == "time" and v.get("precision", 0) >= 11:
            out.append({"date": ("-" if v["time"].startswith("-") else "") + v["time"][1:11]})
    return out


def compare(ans, vals) -> str:
    from loop_wrongs_0150_score import value_right
    if not vals:
        return "no statement"
    if ans is None:
        return "walk refused"
    return "same value" if any(value_right(ans, v) for v in vals) else "another value"


def offline_place(P, PR, text: str, labels, store, table) -> dict:
    spans = P.place(text, [], labels)
    if len(spans) != 1:
        return {"case": "subject: " + ("none" if not spans else "several spans")}
    return {**PR.place(text, spans[0][0], store, table), "seed": spans[0][0]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--histories", nargs="*", default=[], help="folders holding the reads' history files")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    os.environ["CB_PLACE_SUBJECT"] = "1"
    from cubby_serve.board.store_client import labels_fn, relation_store
    from cubbyllm.reasoning import place_relation as PR, place_subject as P
    from cubbyllm.sources.wikidata import CACHE, WikidataSource
    from loop_wrongs_0150 import Store, value_of
    labels, store, table, st = labels_fn(), relation_store(), PR.load(), Store()
    src = WikidataSource(cache_dir=CACHE, offline=True)
    wiki = wiki_facts()
    print(f"wiki world: {len(wiki):,} facts", flush=True)
    rep = {"sets": {}, "c_wikikg": [], "d_no_statement": [], "b_another_value": [], "certified_wrong": [], "pagan": None}
    for name, path in SETS.items():
        qs = [json.loads(x) for x in open(expand(path), encoding="utf-8")]
        reads = [(r, both, *read_rows(r, a.histories)) for r, both in READS[name]]
        c = collections.Counter()
        for q in qs:
            got = next(((r, both, rows[q["id"]], hist) for r, both, rows, hist in reads if q["id"] in rows), None)
            if got is None:
                c["no read"] += 1
                continue
            r, both, d, hist = got
            rec, hs = d["rec"], hist.get(q["text"]) or []
            h = next((x for x in reversed(hs) if x.get("answer") == rec.get("answer")), hs[-1] if hs else None)
            off = offline_place(P, PR, q["text"], labels, store, table)
            mine = rec.get("placed_relation") if both else None
            c[f"a offline: {off['case']}"] += 1
            if both:
                c[f"a the read's own: {(mine or {}).get('case', 'not reached')}"] += 1
                if mine is None:
                    c[f"a offline, where the read's hook was not reached: {off['case']}"] += 1
                same = off["case"] == "placed" and (mine or {}).get("case") == "placed" and \
                    (off["qid"], off["pid"]) == (mine["qid"], mine["pid"])
                c["a both ways, the same item and property"] += same
            placed = mine if both else off
            world = world_of(h, wiki) if rec.get("answer") is not None else "refused"
            v, cert, s = verdict(name, q, rec, st.names)
            route = "everyday restate" if (h or {}).get("restated") else "plan"     # ask.py: `_everyday.restate`, no placement
            row = {"set": name, "id": q["id"], "text": q["text"], "read": r, "answer": rec.get("answer"),
                   "verdict": v, "scorer": s, "certified_wrong": cert, "world": world, "path": route,
                   "trace": (h or {}).get("trace"), "net": d.get("net")}
            c[f"path: {route}"] += 1
            c[f"world of the answer: {world}"] += 1
            if cert:
                rep["certified_wrong"].append(row)
            if world.startswith("wikikg") or "+wikikg" in world:
                c[f"c wikikg answer: {v}"] += 1
                rep["c_wikikg"].append({**row, "placed": (placed or {}).get("case")})
            if q["text"] == PAGAN:
                rep["pagan"] = {**row, "learned_this_turn": (h or {}).get("learned"),
                                "fetched_before": sorted(set(map(key, (h or {}).get("trace") or [])) & (h or {}).get("_earlier", set()))}
            if not placed or placed.get("case") != "placed":
                continue
            c["a placed"] += 1
            qid, pid = placed["qid"], placed["pid"]
            sv = [x for x in (value_of(st, qid, s) for s in st.truthy(qid, int(pid[1:]))) if x]
            cv = cache_values(src, st, qid, pid)
            bs, bc = compare(rec.get("answer"), sv), "not in the cache" if cv is None else compare(rec.get("answer"), cv)
            c[f"b store: {bs}"] += 1
            c[f"b cache: {bc}"] += 1
            c[f"b store | cache: {bs} | {bc}"] += 1
            if "another value" in (bs, bc):
                rep["b_another_value"].append({**row, "qid": qid, "pid": pid, "store": sv, "cache": cv})
            if not sv and not cv:
                c[f"d no statement, the walk: {v} ({world})"] += 1
                rep["d_no_statement"].append({**row, "qid": qid, "pid": pid, "cache": cv})
        rep["sets"][name] = dict(sorted(c.items()))
        print(name, json.dumps(rep["sets"][name], ensure_ascii=False), flush=True)
    pathlib.Path(a.out).write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"c: {len(rep['c_wikikg'])} wikikg answers; d: {len(rep['d_no_statement'])}; "
          f"b another value: {len(rep['b_another_value'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
