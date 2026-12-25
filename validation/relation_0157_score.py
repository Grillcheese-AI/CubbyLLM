"""validation/relation_0157_score.py -- order 0157's lines on one read: 0156's scorer, unchanged
(`relation_0156_score.score`: every line 0156 read, 0154's lines inside it), and what 0157 adds:

- **the added line, counted from the history file beside the read:** an answer on a placed question (the relation's
  placement case "placed") whose walked fact carries no id -- a fact of the trace that is not among the facts that
  turn learned from a source that reads by id (the live source, ``wikidata``, or the store, ``wikidata store``:
  `cubbyllm.reasoning.id_read`). 0 on all 360: a gate line of the order (the ``kill`` key marks one, no more). A read
  without its history file is not scored.
- **reported, no line:** the answers the store gave, each with why the live source wasn't read; the refusals the id
  read made where the other arm's walk answered (`--against`); refusals by reason and language; the id read's
  sources and how many placed questions found no statement.

    python validation/relation_0157_score.py <set.jsonl> <read.jsonl> [--against <the base arm's read>]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import relation_0156_score as S6  # noqa: E402

__wiring__ = "STANDALONE"

ID_SOURCES = ("wikidata", "wikidata store")       # the names `id_read`'s sources learn under


def key(fact) -> str:
    return " ".join(str(fact).split())


def history(read: str) -> dict:
    """question -> its history entries, in order (the file beside the read). Keyed with its spacing collapsed, as the
    host writes the question (order 0158: a label with a double space, "Andrea Ghilini  (Ghini Malpighi)")."""
    h = pathlib.Path(read).with_suffix(".history.jsonl")
    if not h.exists():
        raise SystemExit(f"no history file beside the read ({h.name}): the added line is counted from it")
    out = collections.defaultdict(list)
    for line in open(h, encoding="utf-8"):
        d = json.loads(line)
        out[key(d.get("question"))].append(d)
    return out


def entry(hist: dict, text: str, rec: dict) -> dict | None:
    hs = hist.get(key(text)) or []
    return next((h for h in reversed(hs) if h.get("answer") == rec.get("answer")), hs[-1] if hs else None)


def no_id(qs: dict, read: str) -> dict:
    """The added line: answers on placed questions whose walked fact carries no id."""
    hist, rows, n = history(read), [], 0
    for line in open(read, encoding="utf-8"):
        d = json.loads(line)
        rec = d["rec"]
        if d["id"] not in qs or (rec.get("placed_relation") or {}).get("case") != "placed" or rec.get("answer") is None:
            continue
        n += 1
        h = entry(hist, d["text"], rec) or {}
        ids = {key(x["fact"]) for x in h.get("learned") or [] if x.get("source") in ID_SOURCES}
        trace = [key(t) for t in h.get("trace") or []]
        if not trace or any(t not in ids for t in trace):
            rows.append({"id": d["id"], "text": d["text"], "answer": rec.get("answer"), "trace": h.get("trace"),
                         "id_read": rec.get("id_read")})
    sha = hashlib.sha256(pathlib.Path(read).with_suffix(".history.jsonl").read_bytes()).hexdigest()
    return {"placed_answers": n, "no_id": len(rows), "kill": bool(rows), "rows": rows, "history_sha256": sha}


def reported(qs: dict, read: str, against: str | None) -> dict:
    by_reason, sources, store_answers, mine = collections.Counter(), collections.Counter(), [], {}
    for line in open(read, encoding="utf-8"):
        d = json.loads(line)
        if d["id"] not in qs:
            continue
        rec, q = d["rec"], qs[d["id"]]
        mine[d["id"]] = rec
        if rec.get("answer") is None:
            by_reason[f"{q.get('lang')} | {rec.get('reason')}"] += 1
        ir = rec.get("id_read")
        if ir:
            sources[f"{ir['source']}{'' if ir.get('statements') else ', no statement'}"] += 1
            if ir["source"] == "store" and rec.get("answer") is not None:
                store_answers.append({"id": d["id"], "text": d["text"], "answer": rec["answer"], "why": ir.get("why")})
    out = {"refused_by_reason": dict(sorted(by_reason.items())), "id_read_sources": dict(sorted(sources.items())),
           "store_answers": store_answers}
    if against:
        refused = []
        for line in open(against, encoding="utf-8"):
            d = json.loads(line)
            rec = mine.get(d["id"])
            if rec is not None and d["rec"].get("answer") is not None and rec.get("answer") is None and rec.get("id_read"):
                refused.append({"id": d["id"], "text": d["text"], "there": d["rec"]["answer"], "reason": rec.get("reason"),
                                "id_read": rec["id_read"]})
        out["id_read_refused_where_the_other_answered"] = refused
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("read")
    ap.add_argument("--against")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    qs_list = [json.loads(x) for x in open(a.set, encoding="utf-8")]
    qs = {q["id"]: q for q in qs_list}
    rep = {"added": no_id(qs, a.read), "reported": reported(qs, a.read, a.against), "as_0156": S6.score(qs_list, a.read, a.against),
           "set_sha256": hashlib.sha256(pathlib.Path(a.set).read_bytes()).hexdigest()}
    pathlib.Path(a.read).with_suffix(".score0157.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n",
                                                                   encoding="utf-8")
    six = rep["as_0156"]
    print("added: an answer on a placed question with no id:", rep["added"]["no_id"], "of", rep["added"]["placed_answers"])
    print("0156's lines, all:", six["rows"].get("all"))
    print("floors", six["floors"])
    print("eighth: said", six["eighth"]["said"], "| times", six["times"])
    print("reported:", {k: (len(v) if isinstance(v, list) else v) for k, v in rep["reported"].items()})
    if a.against:
        print("against:", {k: (len(v) if isinstance(v, list) else v) for k, v in six["against"].items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
