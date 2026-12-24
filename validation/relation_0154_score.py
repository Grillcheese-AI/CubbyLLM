"""validation/relation_0154_score.py -- order 0154's lines on one read (and, with --against, the regression line
between two arms of the same set). 0150's per-question scoring (`loop_wrongs_0150_score.score_one`) decides whether
an answer is right, wrong, a changed fact or a refusal; this adds what 0154 measures:

- by language and relation: answered right, refused, wrong, certified wrong; the relation placed on the asked property
  where the seat wrote a plan (the new arm's `placed_relation`); a relation's words seeded (0153's `relation_seed`);
- **the walked entity is the placed subject** (Cowork's added line; ruling 7 as amended, on every question that is
  walked): the read's history file holds every walk's entities, and each must be the record's seed;
- the refusals by reason and language, `no_plan` by language, and the placement's added time;
- `--against <read>`: a question answered right there and refused here, and a wrong answer here not wrong there.

    python validation/relation_0154_score.py <set.jsonl> <read.jsonl> [--against <other arm's read>]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import pathlib
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "builders"))
from loop_wrongs_0150_score import score_one  # noqa: E402
from subject_0153_score import relation_seed  # noqa: E402

__wiring__ = "STANDALONE"

REL = {"P19": "place of birth", "P569": "date of birth", "P20": "place of death", "P570": "date of death"}


def walked(read: str, history: str | None = None) -> dict:
    """question -> the entities its first walk in this read used (the history file beside the read, or `history`)."""
    h = pathlib.Path(history) if history else pathlib.Path(read).with_suffix(".history.jsonl")
    out: dict = {}
    if h.exists():
        for line in open(h, encoding="utf-8"):
            d = json.loads(line)
            out.setdefault(d.get("question"), (d.get("entities") or [], d.get("seed")))
    return out


def outcomes(qs: dict, read: str, names) -> dict:
    out = {}
    for line in open(read, encoding="utf-8"):
        d = json.loads(line)
        if d["id"] in qs:
            out[d["id"]] = (d, score_one(qs[d["id"]], d["rec"], names))
    return out


def score(qs_list: list, read: str, against: str | None = None) -> dict:
    from loop_wrongs_0150 import Store
    qs = {q["id"]: q for q in qs_list}
    st = Store()
    got, walks = outcomes(qs, read, st.names), walked(read)
    rows, reasons, ms = collections.defaultdict(collections.Counter), collections.Counter(), []
    for qid, (d, s) in got.items():
        q, rec = qs[qid], d["rec"]
        key = f"{q['lang']} {REL.get(q['pid'], q['pid'])}" if q.get("part") == "A" else f"{q['lang']} {q['cls']}"
        for row in (key, "all"):
            c = rows[row]
            c["n"] += 1
            if d.get("network") == "no_answer":
                c["network_no_answer"] += 1
            for k in ("answer", "value", "tier", "item"):
                if k in s:
                    c[f"{k}:{s[k]}"] += 1
            c["certified_wrong"] += bool(s.get("certified_wrong"))
            c["relation_seed"] += relation_seed(rec.get("seed"))
            pr = rec.get("placed_relation") or {}
            if rec.get("reason") != "no_plan" and rec.get("plan"):
                c["seat_wrote_a_plan"] += 1
                c["relation_placed_right"] += pr.get("case") == "placed" and pr.get("pid") == q["pid"]
            if pr:
                c[f"placement:{pr.get('case')}"] += 1
            ents, seed = walks.get(d["text"], ([], None))
            if ents:                                     # ruling 7 (as amended): on every question that is walked
                c["walked"] += 1
                c["walked_is_placed"] += all(e == rec.get("seed") for e in ents)
                c["walked_differs"] += any(e != rec.get("seed") for e in ents)
        if rec.get("answer") is None:
            reasons[(key, rec.get("reason"))] += 1
        if rec.get("placed_relation"):
            ms.append(rec["placed_relation"].get("ms", 0))
    rep = {"read": pathlib.Path(read).name, "rows": {k: dict(sorted(v.items())) for k, v in sorted(rows.items())},
           "refused_by_reason": {f"{k} | {r}": v for (k, r), v in sorted(reasons.items(), key=str)},
           "placement_ms": {"n": len(ms), "median": statistics.median(ms) if ms else None, "worst": max(ms, default=None)},
           "network": network(read)}
    if against:
        other = outcomes(qs, against, st.names)
        lost = [i for i, (_, s) in got.items() if i in other and _right(other[i][1]) and not _right(s)]
        new_wrong = [i for i, (_, s) in got.items() if _wrong(s) and not (i in other and _wrong(other[i][1]))]
        rep["against"] = {"read": pathlib.Path(against).name, "right_there_not_here": lost, "wrong_here_not_there": new_wrong}
    return rep


def network(read: str) -> dict:
    """The read's network, summed over its turns: GETs, failed calls, Wikidata's API errors (`wikidata.ERRORS`, an
    error body at HTTP 200), the turns retried, the turns left without an answer by the network."""
    out = collections.Counter()
    for line in open(read, encoding="utf-8"):
        d = json.loads(line)
        out.update({k: v for k, v in (d.get("net") or {}).items() if isinstance(v, int)})
        out["turns_retried"] += (d.get("tries") or 1) > 1
        out["network_no_answer"] += d.get("network") == "no_answer"
    return dict(out)


def _right(s: dict) -> bool:
    return s.get("answer") == "right" or s.get("value") is True


def _wrong(s: dict) -> bool:
    return s.get("answer") == "wrong" or s.get("value") is False or bool(s.get("certified_wrong"))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("read")
    ap.add_argument("--against")
    a = ap.parse_args(argv)
    qs = [json.loads(x) for x in open(a.set, encoding="utf-8")]
    rep = score(qs, a.read, a.against)
    rep["set_sha256"] = hashlib.sha256(pathlib.Path(a.set).read_bytes()).hexdigest()
    pathlib.Path(a.read).with_suffix(".score.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n",
                                                               encoding="utf-8")
    for k, v in rep["rows"].items():
        print(k, v)
    for k, v in rep["refused_by_reason"].items():
        print("  refused", k, v)
    print("placement ms", rep["placement_ms"])
    print("network", rep["network"])
    if a.against:
        print("against", {k: (len(v) if isinstance(v, list) else v) for k, v in rep["against"].items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
