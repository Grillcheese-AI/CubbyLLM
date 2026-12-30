"""Order 0152: the acceptance set for the tier -- 0150's sampler, salted, with 0150's questions left out, plus two
relations the build never saw (head of state, head of government).

0150's B classes, as 0150 drew them (`loop_wrongs_0150.b_kind` / `b_fits`), from the store only:
- `b_current` (100): the state's one best statement, current; capital, currency, official language in turn.
- `b_ended_statements` (25): every statement on the relation carries an end time.
- `b_ended_state` (25): the state ended (P576); its best statements carry none.
The unseen relations (P35, P6, alternating): `h_current` 40, `h_ended_statements` 10, `h_ended_state` 10.

Candidates are taken in the order of SHA-256 of `<salt>:<class>:<Q-id>` (0150's was `0150:`), the first that pass.
A (state, relation) pair 0150 asked is never asked again; within a part a state is used once. A relation that runs
out in a class gives its turn to the next, and the counts per relation are printed (0150's amendment: "only where it
qualifies, with its count said").

    python -I validation/builders/tier_set_0152.py <entities_all.jsonl> <0150 set.jsonl> <out dir> --salt <salt>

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
from loop_wrongs_0150 import B_ASK, Store, b_fits, b_kind, scan_states, value_of  # noqa: E402

__wiring__ = "STANDALONE"

ASK = {**B_ASK, **{("en", "P35"): "Who is the head of state of {s}?", ("en", "P6"): "Who is the head of government of {s}?",
                     ("fr", "P35"): "Qui est le chef d'État de {s} ?", ("fr", "P6"): "Qui est le chef du gouvernement de {s} ?"}}


def order(salt: str, cls: str, qid: str) -> str:
    return hashlib.sha256(f"{salt}:{cls}:{qid}".encode()).hexdigest()


def build(st: Store, ids: list, cls: str, kind: str, pids: tuple, n: int, used: set, asked: set, salt: str,
          prefix: str, met: frozenset = frozenset()) -> tuple[list, collections.Counter]:
    """`n` questions of class `kind` (0150's `b_fits`), relation `pids[j % len(pids)]`, English when j is even; a
    relation with no candidate left hands its turn to the next."""
    out, per, dead = [], collections.Counter(), set()
    ranked = sorted(ids, key=lambda q: order(salt, cls, q))
    j = 0
    while len(out) < n:
        if len(dead) == len(pids):
            print(f"{cls}: the candidates ran out at {len(out)} of {n}", flush=True)
            break
        pid = pids[j % len(pids)]
        j += 1
        if pid in dead:
            continue
        lang = ("en", "fr")[len(out) % 2]
        for qid in ranked:
            if qid in used or (qid, f"P{pid}") in asked:
                continue
            subj = st.label(qid, lang)
            k = b_kind(st, qid, pid) if subj else None
            if not k or not b_fits(kind, k):
                continue
            if kind == "b_current":
                truth, extra = value_of(st, qid, k["now"][0]), {"ended_also": k["ended_any"]}
            else:
                vals = [value_of(st, qid, s) for s in k["ss"]]
                truth = {"ended": vals} if all(vals) else None
                extra = {"dissolved": k["dissolved"], "all_ended": k["all_ended"]}
            if truth:
                used.add(qid)
                per[f"P{pid}"] += 1
                out.append({"id": f"{prefix}_{len(out):03d}", "part": "B", "cls": cls, "kind": kind, "lang": lang,
                            "qid": qid, "subj": subj, "pid": f"P{pid}", "truth": truth, **extra, "in_0150": qid in met,
                            "namesakes": len(st.items(subj)), "text": ASK[(lang, f"P{pid}")].format(s=subj)})
                break
        else:
            dead.add(pid)
    return out, per


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src_all")
    ap.add_argument("set_0150")
    ap.add_argument("out")
    ap.add_argument("--salt", required=True)
    a = ap.parse_args(argv)
    asked = {(q["qid"], q["pid"]) for q in map(json.loads, open(a.set_0150, encoding="utf-8")) if q["part"] == "B"}
    met = frozenset(q for q, _p in asked)               # a state 0150 asked about, on another relation (Cowork, 22:27)
    states, former = scan_states(a.src_all)
    print(len(states), "states", len(former), "former;", len(asked), "pairs 0150 asked", flush=True)
    st = Store()
    rows, used_b, used_h = [], set(), set()
    plan = [(states, "b_current", "b_current", (36, 38, 37), 100, used_b, "b_current"),
            (former, "b_ended_statements", "b_ended_statements", (37, 36, 38), 25, used_b, "b_ended_statements"),
            (former, "b_ended_state", "b_ended_state", (36, 38, 37), 25, used_b, "b_ended_state"),
            (states, "h_current", "b_current", (35, 6), 40, used_h, "h_current"),
            (former, "h_ended_statements", "b_ended_statements", (35, 6), 10, used_h, "h_ended_statements"),
            (former, "h_ended_state", "b_ended_state", (35, 6), 10, used_h, "h_ended_state")]
    for ids, cls, kind, pids, n, used, prefix in plan:
        got, per = build(st, ids, cls, kind, pids, n, used, asked, a.salt, prefix, met)
        print(cls, len(got), dict(per), "state in 0150:", sum(r["in_0150"] for r in got), flush=True)
        rows += got
    os.makedirs(a.out, exist_ok=True)
    p = pathlib.Path(a.out) / "set.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(len(rows), "questions;", p, "sha256", hashlib.sha256(p.read_bytes()).hexdigest())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
