"""validation/probe_0168.py -- order 0168's probe: 0165's spent set (its 70 rows) read in seven flag configurations,
and what each flag turns (Cowork, 2026-12-26 18:31). No build: the configurations are flags only, and every read is
0165's read (`bench_0165`'s run, the served preset as mounted, 0162's first-ask undo on the "first" rows), with no
flag of 0163's or 0164's.

The configurations (every stage flag, 0160's, 0162's, 0163's and 0164's unset first, then these set):

- ``plain``: the served preset as it is, no flag added;
- ``served`` and ``stage``: 0162's two arms, as read at 17:13 (the read repeats if they give 24 and 48 right);
- ``served_time``, ``served_subject``, ``served_relation``: 0162's served arm with one stage flag each;
- ``plain_place``: the plain preset with the two placement flags (``CB_PLACE_SUBJECT``, ``CB_PLACE_RELATION``).

``compare`` scores each read as 0165's scorer does (`score_0165.score`) and lists, for each flag (a configuration
against the one it adds to), the rows it turns from refused to right, from right to refused, and to wrong.

    python validation/probe_0168.py read --config plain --set <0165 set.jsonl> --out <read.jsonl>
    python validation/probe_0168.py compare --set <0165 set.jsonl> --reads <dir> --stem <stem> --out <compare.json>

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders")]
from bench_tier_0155 import FLAGS as STAGE  # noqa: E402

__wiring__ = "STANDALONE"

SERVED = {"CB_EVENT_WORDINGS": "1", "CB_FIRST_ASK": "1"}
ON = lambda *fs: {f: "1" for f in fs}   # noqa: E731
CONFIGS = {
    "plain": {},
    "served": dict(SERVED),
    "stage": {**SERVED, **ON(*STAGE)},
    "served_time": {**SERVED, **ON("CB_STATEMENT_TIME")},
    "served_subject": {**SERVED, **ON("CB_PLACE_SUBJECT")},
    "served_relation": {**SERVED, **ON("CB_PLACE_RELATION")},
    "plain_place": ON("CB_PLACE_SUBJECT", "CB_PLACE_RELATION"),
}
UNSET = (*STAGE, "CB_EVENT_WORDINGS", "CB_FIRST_ASK", "CB_WIKI_DATES", "CB_WORLDS_AGREE")
# each flag: (the configuration with it, the one it adds to, what is added)
TURNS = {
    "CB_EVENT_WORDINGS + CB_FIRST_ASK (0162's served arm)": ("served", "plain"),
    "the three stage flags (0162's stage arm)": ("stage", "served"),
    "CB_STATEMENT_TIME": ("served_time", "served"),
    "CB_PLACE_SUBJECT": ("served_subject", "served"),
    "CB_PLACE_RELATION": ("served_relation", "served"),
    "CB_PLACE_SUBJECT + CB_PLACE_RELATION on the plain preset": ("plain_place", "plain"),
}
AT_1713 = {"served": 24, "stage": 48}   # 0165's acceptance reads, answered right


def set_config(name: str) -> dict:
    for k in UNSET:
        os.environ.pop(k, None)
    os.environ.update(CONFIGS[name])
    return dict(CONFIGS[name])


def read(a) -> int:
    import bench_0162 as P
    import bench_0165 as Q
    import bench_fr_0159 as R
    import bench_loop_wrongs_0150 as B
    from event_set_0162 import KEPT
    import bench_0164 as D
    D.SET_SHA_PINNED = Q.SET_SHA_PINNED
    B.SET_SHA = D.pinned(a.set, False)                   # 0165's set only: the probe reads nothing else
    env = set_config(a.config)
    R.record_time_reads()
    blocks = any(r.get("block") for r in B.check_set(a.set))
    meta = {"order": "0168", "config": a.config, "config_flags": env, "spent": "0165's acceptance set (a dev read)"}
    B.run(a.set, a.out, "served", before_row=P.FirstAsk() if blocks else None,
          meta_extra={"first_ask": {"undo": "reset_0162.Mark", "kept": KEPT}, **meta} if blocks else meta,
          holder=f"code-a: 0168 ({a.config})")
    return 0


def kind(s: dict) -> str:
    return "right" if s["outcome"] == "right" else "wrong" if s["outcome"] == "wrong" or s["kill"] else \
        "refused" if s["outcome"].startswith("refused") else s["outcome"]


def table(qs: list, scored: dict) -> dict:
    """For each wording: right, wrong, refused by reason."""
    out = collections.defaultdict(collections.Counter)
    for q in qs:
        s = scored["rows"].get(q["id"])
        k = "no read" if s is None else kind(s)
        out[q["cls"]][k if k != "refused" else "refused: " + str(s["reason"]).split(":")[0]] += 1
    return {c: dict(v) for c, v in out.items()}


def turns(qs: list, with_: dict, base: dict) -> dict:
    got = {"refused to right": [], "right to refused": [], "to wrong": [], "other moves": []}
    for q in qs:
        a, b = with_["rows"].get(q["id"]), base["rows"].get(q["id"])
        ka, kb = kind(a) if a else "no read", kind(b) if b else "no read"
        if ka == kb:
            continue
        row = {"id": q["id"], "cls": q["cls"], "from": kb, "to": ka,
               "reason_from": b and b.get("reason"), "reason_to": a and a.get("reason")}
        key = "to wrong" if ka == "wrong" else "refused to right" if (kb, ka) == ("refused", "right") else \
            "right to refused" if (kb, ka) == ("right", "refused") else "other moves"
        got[key].append(row)
    return {**{k + " (n)": len(v) for k, v in got.items()}, **got}


def compare(qs: list, rows: dict) -> dict:
    import score_0165 as S
    scored = {c: S.score(qs, r, c) for c, r in rows.items()}
    out = {"configs": {}, "flags": {}, "kills": {}}
    for c, s in scored.items():
        out["configs"][c] = {"flags": CONFIGS[c], "lines": s["lines"], "all": s["classes"].get("(all)", {}),
                             "by wording": table(qs, s)}
        out["kills"][c] = s["kills"]
    for name, (w, b) in TURNS.items():
        if w in scored and b in scored:
            out["flags"][name] = {"with": w, "base": b, **turns(qs, scored[w], scored[b])}
    out["repeat"] = {c: {"at 17:13": n, "now": scored[c]["lines"]["answered right"]}
                     for c, n in AT_1713.items() if c in scored}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("read")
    r.add_argument("--config", required=True, choices=sorted(CONFIGS))
    r.add_argument("--set", required=True)
    r.add_argument("--out", required=True)
    c = sub.add_parser("compare")
    c.add_argument("--set", required=True)
    c.add_argument("--reads", required=True, help="the folder of the reads, named <stem>_<config>.jsonl")
    c.add_argument("--stem", required=True)
    c.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "read":
        return read(a)
    import fr_0159_score as F
    sys.stdout.reconfigure(encoding="utf-8")
    rows, qs = {}, None
    for name in CONFIGS:
        p = pathlib.Path(a.reads) / f"{a.stem}_{name}.jsonl"
        if p.exists():
            qs, rows[name] = F.load(a.set, str(p))
    out = compare(qs, rows)
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({c: v["all"] for c, v in out["configs"].items()}, ensure_ascii=False))
    print(json.dumps({f: {k: v for k, v in d.items() if k.endswith("(n)")} for f, d in out["flags"].items()},
                     ensure_ascii=False))
    print("kills:", {c: len(k) for c, k in out["kills"].items()}, "| repeat:", out["repeat"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
