"""validation/replay_0163.py -- order 0163's counts, offline: item 1's check (`worlds_agree.check`, `e8063ff6`) replayed
on rows already read, with the store handle the boot mounts (`store_client.relation_store`) and the wiki world as the
boot builds it (`wikikg.wiki_world`). No set is read and no turn is run: what the check would decide on each.

- `--census <rows.jsonl>`: the census's rows not the same (`census_0163`), each turned into the fact the wiki world
  would certify for the row's first wiki value ("<value> is the <noun> of <subject>"), then checked. Only relations of
  the form "os" ("o is the noun of s", the subject's own property): for a relation of the form "so" the fact the walk
  certifies is about its object, and the census read it as the subject's. Those rows are counted, not replayed. By
  property: refused (`worlds_disagree`, `subject_in_doubt`) or certified, and each row's kinds.
- `--arm <name> <read.jsonl> <history.jsonl> <score.json>` (repeatable): each certified turn of a 0162 read, checked as
  it was walked: its last fact, its placement by id (`id_read`), and beside the wiki world the facts it learned (a
  walk placed by id ran on a world of its own: the wiki world alone). The read's rows and the history's turns are
  matched by question, in order. By class: the row's 0162 outcome against the check's decision (a right answer
  refused is lost; a wrong refused is caught).

    python validation/replay_0163.py --out validation/logs/replay_0163_<date>.json [--census <rows>] [--arm ...]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import subprocess
import sys
import time
from types import SimpleNamespace

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent)]

__wiring__ = "STANDALONE"


def walked(fact: str, answer=None):
    from cubbyllm.reasoning.pipeline import HopTrace
    from cubbyllm.reasoning.planner import parse_fact
    t = parse_fact(fact)
    if t is None:
        return None
    return SimpleNamespace(result=SimpleNamespace(verified=True, answer=answer or t.obj, trace=[HopTrace(t.rel, fact, t, 1.0)]))


def beside(ww, facts: list):
    """The wiki world with one turn's learned facts beside it, as the name-keyed worlds `worlds_agree.held` reads."""
    if not facts:
        return ww
    from cubbyllm.reasoning.index import TripleIndex
    extra = TripleIndex(facts)
    return SimpleNamespace(name=ww.name, index=SimpleNamespace(about=lambda s: ww.index.about(s) + extra.about(s)))


def decided(world, lr, rec: dict) -> str:
    from cubbyllm.reasoning import worlds_agree
    if worlds_agree.check(SimpleNamespace(world=world), "", lr, rec):
        return rec["reason"]
    return "certified: " + (rec.get("worlds_agree") or {}).get("outcome", "not a one-value property")


def census(rows: list, ww, log) -> dict:
    from cubbyllm.worlds.wikikg_relations import relation_entry
    by, keep = collections.defaultdict(collections.Counter), []
    for i, r in enumerate(rows, 1):
        forms = {relation_entry(x)[2] for x in r["relations"]}
        if forms != {"os"}:
            by[r["pid"]]["the form so: not replayed" if forms == {"so"} else "mixed forms: not replayed"] += 1
            continue
        noun = relation_entry(r["relations"][0])[0]
        lr = walked(f"{r['wiki'][0]} is the {noun} of {r['subject']}")
        if lr is None or lr.result.trace[0].triple.subj != r["subject"]:
            by[r["pid"]]["the fact does not parse to the subject"] += 1
            continue
        rec = {"answer": lr.result.answer, "verified": True}
        out = decided(ww, lr, rec)
        by[r["pid"]][out] += 1
        keep.append({"pid": r["pid"], "subject": r["subject"], "qid": r.get("qid"), "census": r.get("outcome"),
                     "wiki": r["wiki"][0], "decided": out,
                     "shown": (rec.get("worlds_agree") or {}).get("shown"), "doubt": (rec.get("worlds_agree") or {}).get("doubt")})
        if log and i % 500 == 0:
            log(f"census {i} rows, {time.strftime('%H:%M:%S')}")
    return {"by property": {p: dict(c) for p, c in sorted(by.items(), key=lambda x: -sum(x[1].values()))}, "rows": keep}


def arm(name: str, read: str, history: str, score: str, ww, log) -> dict:
    rows = [json.loads(x) for x in open(read, encoding="utf-8")]
    turns = collections.defaultdict(list)
    for x in open(history, encoding="utf-8"):
        h = json.loads(x)
        turns[h.get("question")].append(h)
    scored = json.load(open(score, encoding="utf-8"))["rows"]
    cls_of = {}
    by, changed = collections.defaultdict(collections.Counter), []
    for r in rows:
        s = scored.get(r["id"]) or {}
        cls = r["id"].rsplit("_", 1)[0]
        cls_of[r["id"]] = cls
        h = turns[r["text"]].pop(0) if turns.get(r["text"]) else None
        if h is None or not h.get("verified") or not h.get("trace"):
            by[cls][f"{s.get('outcome')} | " + ("no ask-loop turn (the talk route)" if h is None else "not certified")] += 1
            continue
        placed = h.get("id_read") or None
        learned = [] if placed else [x["fact"] for x in h.get("learned") or [] if x.get("status") == "accepted"]
        lr = walked(h["trace"][-1], h.get("answer"))
        if lr is None:
            by[cls][f"{s.get('outcome')} | the last fact does not parse"] += 1
            continue
        rec = {"answer": h.get("answer"), "verified": True, **({"id_read": placed} if placed else {})}
        out = decided(beside(ww, learned), lr, rec)
        by[cls][f"{s.get('outcome')} | {out}"] += 1
        if not out.startswith("certified"):
            changed.append({"id": r["id"], "question": r["text"], "outcome 0162": s.get("outcome"), "decided": out,
                            "shown": (rec.get("worlds_agree") or {}).get("shown")})
    log(f"arm {name}: {len(rows)} rows, {len(changed)} refused by the check")
    total = collections.Counter(k for c in by.values() for k in c.elements())
    return {"by class": {c: dict(v) for c, v in sorted(by.items())}, "total": dict(total), "refused by the check": changed}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--census")
    ap.add_argument("--arm", nargs=4, action="append", default=[], metavar=("NAME", "READ", "HISTORY", "SCORE"))
    a = ap.parse_args()
    from cubby_serve.board.store_client import relation_store
    from cubbyllm.reasoning import worlds_agree
    from cubbyllm.worlds.wikikg import wiki_world
    t0, log = time.time(), (lambda s: print(s, flush=True))
    worlds_agree.STORE = relation_store()
    if worlds_agree.STORE is None:
        raise SystemExit("no store on disk")
    ww = wiki_world()
    log(f"wiki world: {len(ww):,} facts, {time.time() - t0:.0f} s")
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "cubbyllm"], capture_output=True, text=True).stdout.strip()
    res = {"commit of the check": head + (" (cubbyllm/ changed since)" if dirty else "")}
    if a.census:
        res["census"] = census([json.loads(x) for x in open(a.census, encoding="utf-8")], ww, log)
    for name, read, history, score in a.arm:
        res[f"arm {name}"] = arm(name, read, history, score, ww, log)
    res["minutes"] = round((time.time() - t0) / 60, 1)
    out = pathlib.Path(a.out)
    rows = res.get("census", {}).pop("rows", [])
    out.with_suffix(".rows.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
    out.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "census"}, ensure_ascii=False)[:3000])
    print(json.dumps(res.get("census", {}).get("by property", {}), ensure_ascii=False)[:3000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
