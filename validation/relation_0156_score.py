"""validation/relation_0156_score.py -- order 0156's lines on one read of its 360 (and, with --against, the
regression line between two arms). 0154's lines are 0154's scorer on the 300 that are built as in 0154
(`relation_0154_score.score`, unchanged: the birth lines, the death line "as 0154's scorer counts it", walked =
placed, refusals by reason, the network). This adds what 0156 measures:

- **over all 360:** a wrong answer certified; a relation's words seeded (0153's `relation_seed`); **a word of a
  placed name seeded as the subject** (0153's `inner_word`: the seed is some of the name's words, not all of them);
- **the subject placed on the right item, by class** (0150's `score_one`, the item by name): the six classes of 50
  and the seventh class of 40 (`frame_first` and `frame_last` together, and each half), with the floor at 24 of 40
  and the same share, 30, of 50; the title class also without the labels marked by eye (`TITLE_IS_NAME`);
- **the eighth class** (`made`, names the store doesn't hold): a value said is the kill line; refused and asked back
  are both right; a value equal to the value of the person the name was made from is counted apart;
- **every `relation_conflict` left,** with the seat's wording and the placed property's run.

    python validation/relation_0156_score.py <set.jsonl> <read.jsonl> [--against <other arm's read>]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "builders"))
import relation_0154_score as S  # noqa: E402
from loop_wrongs_0150_score import score_one, value_right  # noqa: E402
from subject_0153_score import inner_word, relation_seed  # noqa: E402
from relation_set_0156 import TITLE_IS_NAME  # noqa: E402

__wiring__ = "STANDALONE"

SEVENTH, EIGHTH = ("frame_first", "frame_last"), "made"
FLOOR = 24 / 40                                            # 0153's floor, a share for the classes of 50


def made_outcome(q: dict, rec: dict) -> dict:
    ans = rec.get("answer")
    said = ans is not None
    return {"made": "said" if said else "asked_back" if rec.get("clarify") else "refused",
            "said_base_value": said and value_right(ans, q["base_truth"])}


def outcome(q: dict, rec: dict, names) -> dict:
    s = made_outcome(q, rec) if q["cls"] == EIGHTH else score_one(q, rec, names)
    s.update(inner_word=inner_word(rec.get("seed"), q["subj"]), relation_seed=relation_seed(rec.get("seed")))
    return s


def _right(s: dict) -> bool:
    return S._right(s) or s.get("made") in ("refused", "asked_back")


def _wrong(s: dict) -> bool:
    return S._wrong(s) or s.get("made") == "said"


def versus(qs: dict, read: str, against: str, names) -> dict:
    """Over all 360: right there and not here, and wrong here and not there."""
    def got(path):
        return {d["id"]: outcome(qs[d["id"]], d["rec"], names)
                for d in map(json.loads, open(path, encoding="utf-8")) if d["id"] in qs}
    here, there = got(read), got(against)
    return {"read": pathlib.Path(against).name,
            "right_there_not_here": [i for i, s in here.items() if i in there and _right(there[i]) and not _right(s)],
            "wrong_here_not_there": [i for i, s in here.items() if _wrong(s) and not (i in there and _wrong(there[i]))]}


def times(read: str) -> dict:
    """The turn's time (the read's `t_s`) and the subject placement's (`rec.placed`): median, p90, worst, and the
    turns over 6 s, the value of 0092's ask budget (off in the served preset, so a slow fetch is slow, not a miss)."""
    t, ms = [], []
    for d in map(json.loads, open(read, encoding="utf-8")):
        t.append(d.get("t_s") or 0)
        ms.append(((d["rec"].get("placed") or {}).get("ms")) or 0)
    t.sort()
    ms.sort()
    q = (lambda v, f: v[min(len(v) - 1, int(f * len(v)))] if v else None)
    return {"turn_s": {"n": len(t), "median": q(t, .5), "p90": q(t, .9), "worst": q(t, 1), "over_6s": sum(x > 6 for x in t)},
            "placement_ms": {"median": q(ms, .5), "p90": q(ms, .9), "worst": q(ms, 1)}}


def score(qs_list: list, read: str, against: str | None = None, ninth: tuple = (), tenth: tuple = ()) -> dict:
    """`ninth` (order 0158): classes kept out of 0154's lines, read together as the row "ninth" with the seventh
    class's floor, and the row "with_item" (the questions that have a right item, the made names left out). `tenth`
    (ruling 10): classes kept out of 0154's lines, out of "with_item" and of every floor, read as their own rows."""
    from loop_wrongs_0150 import Store
    apart = SEVENTH + (EIGHTH,) + tuple(ninth) + tuple(tenth)
    as_0154 = [q for q in qs_list if q["cls"] not in apart]
    rep = {"as_0154": S.score(as_0154, read, against)}
    qs, st = {q["id"]: q for q in qs_list}, Store()
    rows, conflicts, made = collections.defaultdict(collections.Counter), [], []
    for line in open(read, encoding="utf-8"):
        d = json.loads(line)
        if d["id"] not in qs:
            continue
        q, rec = qs[d["id"]], d["rec"]
        pr = rec.get("placed_relation") or {}
        if pr.get("case") == "conflict" or rec.get("reason") == "relation_conflict":
            conflicts.append({"id": q["id"], "text": q["text"], "seat": (rec.get("plan") or [None])[0],
                              "seat_named": pr.get("seat_named"), "placed": pr.get("pid"), "run": pr.get("run")})
        names = ["all", q["cls"]] + (["seventh"] if q["cls"] in SEVENTH else []) \
            + (["title_without_marked"] if q["cls"] == "title" and q["qid"] not in TITLE_IS_NAME else []) \
            + (["ninth"] if q["cls"] in ninth else []) + (["with_item"] if ninth and q["qid"] and q["cls"] not in tenth else [])
        s = outcome(q, rec, st.names)
        if q["cls"] == EIGHTH:
            made.append({"id": q["id"], "text": q["text"], "seed": rec.get("seed"), "answer": rec.get("answer"),
                         "reason": rec.get("reason"), "base_qid": q["base_qid"], **s})
        for row in names:
            c = rows[row]
            c["n"] += 1
            for k in ("item", "answer", "made"):
                if k in s:
                    c[f"{k}:{s[k]}"] += 1
            for k in ("certified_wrong", "inner_word", "relation_seed", "said_base_value"):
                c[k] += bool(s.get(k))
            if d.get("network") == "no_answer":
                c["network_no_answer"] += 1
    floors = {}
    for cls in sorted({q["cls"] for q in qs_list if q["cls"] not in apart} | {"seventh"} | ({"ninth"} if ninth else set())):
        c = rows.get(cls, collections.Counter())
        need = round(FLOOR * c["n"])
        floors[cls] = {"item_right": c["item:right"], "of": c["n"], "floor": need, "held": c["item:right"] >= need}
    rep.update(rows={k: dict(sorted(v.items())) for k, v in sorted(rows.items())}, floors=floors,
               eighth={"said": sum(m["made"] == "said" for m in made), "kill": any(m["made"] == "said" for m in made),
                       "rows": made},
               conflicts_left=conflicts, times=times(read))
    if against:
        rep["against"] = versus(qs, read, against, st.names)
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("read")
    ap.add_argument("--against")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    qs = [json.loads(x) for x in open(a.set, encoding="utf-8")]
    rep = score(qs, a.read, a.against)
    rep["set_sha256"] = hashlib.sha256(pathlib.Path(a.set).read_bytes()).hexdigest()
    pathlib.Path(a.read).with_suffix(".score0156.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n",
                                                                   encoding="utf-8")
    for k, v in rep["as_0154"]["rows"].items():
        print("0154's lines,", k, v)
    for k, v in rep["rows"].items():
        print(k, v)
    print("floors", rep["floors"])
    print("eighth: said", rep["eighth"]["said"], "| conflicts left", len(rep["conflicts_left"]), "| times", rep["times"])
    if a.against:
        print("against, all 360:", {k: (len(v) if isinstance(v, list) else v) for k, v in rep["against"].items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
