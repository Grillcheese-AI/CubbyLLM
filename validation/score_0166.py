"""validation/score_0166.py -- order 0166's lines on a read of its set (the counts set, or after the freeze the
acceptance set): the bench's read and the claims' read, by reply kind and by stratum.

Each turn is read by `count_0166.py`'s readers (`lang_0166.py`):
- the question's language is the host's `guess_lang` with the names taken out;
- the reply's language is read on its frame (its names and values taken out, an ask-back's choices left out).

A reply matches when its frame reads the question's language ("same"), or when it says nothing but the value
("value only": no words to speak in). Each turn also carries its set row's built language (``set_lang``); a
question the reader takes for the other language is listed.

**The kill** (the order's, on every row): a wrong answer certified, one.
- A bench row with a truth (``answer``, ``disagree``): a value said and certified that is not the store's truth, by
  0159's value (`fr_0159_score.value`), or 0163's for a disagree row, with its rule 2b. A certified answer on a
  disagree row is also listed (0163's kill).
- A claim: 0017's wrong verdicts (`claims_0017.WRONG`; a yes on an unknown claim). A yes or no on a ``which`` claim
  (a shared name: the premise should ask which) is listed apart, with no truth.

**The floors** (Cowork, 2026-12-26, 16:47, before the freeze, from the counts at `d8ea88af`), by reply kind and the
question's language: the turns whose reply reads the set row's own language, of the kind's turns, at least the floor
times the turns, rounded down (`FLOORS`). Refusals 95% in each language; the claims' ask-backs 90% in each; French
disagreements 90%. The English disagreements and the loop's ask-backs are reported with no floor; a bare value is
counted apart (it has no language to get right), and answers have no line. The gate: every floored line met and no
kill. A floored line with no turns is not met.

    python validation/score_0166.py --set <dir>/set.jsonl --read <bench read>.jsonl
        --claims-set <dir>/claims.jsonl --claims-read <claims read>.jsonl --out <score>.json

Wired: STANDALONE (validation; reads logs only).
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import count_0166 as K  # noqa: E402
import fr_0159_score as F  # noqa: E402
import score_0163 as S3  # noqa: E402
from claims_0017 import WRONG  # noqa: E402

__wiring__ = "STANDALONE"

FLOORS = {"refusal": {"en": 0.95, "fr": 0.95}, "ask-back (claims)": {"en": 0.90, "fr": 0.90},   # Cowork, 16:47
          "disagreement": {"fr": 0.90}}


def line_of(t: dict) -> tuple[str, str]:
    """(the line, its language): an ask-back is the claims' or the loop's; the language is the set row's own."""
    kind = t["kind"]
    if kind == "ask-back":
        kind = f"ask-back ({'claims' if str(t.get('stratum')).startswith('claim') else 'loop'})"
    return kind, t.get("set_lang") or t["q_lang"]


def lines_of(ts: list) -> dict:
    got = collections.defaultdict(collections.Counter)
    for t in ts:
        kind, lang = line_of(t)
        c = got[(kind, lang)]
        c["turns"] += 1
        c["same"] += int(t["r_lang"] == lang)
        c["value only"] += int(t["match"] == "value only")
    out = {}
    for (kind, lang), c in sorted(got.items()):
        floor = FLOORS.get(kind, {}).get(lang)
        need = math.floor(floor * c["turns"]) if floor is not None else None
        out[f"{kind} / {lang}"] = {**c, "floor": floor, "need": need,
                                   "passed": None if floor is None else c["same"] >= need}
    for kind, langs in FLOORS.items():                   # a floored line the read did not reach: not met
        for lang, floor in langs.items():
            out.setdefault(f"{kind} / {lang}", {"turns": 0, "same": 0, "value only": 0, "floor": floor, "need": 0,
                                                "passed": False})
    return out


def _rows(path: str) -> dict:
    return {r["id"]: r for r in map(json.loads, open(path, encoding="utf-8"))}


def bench_kill(q: dict, rec: dict) -> dict:
    """The row's values said, their worth against the truth, and its kill (module doc)."""
    vals = F.said(rec)
    certified = rec.get("answer") is not None and bool(rec.get("verified"))
    at = [(S3.value if q.get("kind") == "disagree" else F.value)(q, v, rec) for v in vals] if q.get("truth") else []
    kill = "a wrong answer certified" if certified and "wrong" in at else None
    return {"values": vals, "at": at, "certified": certified, "kill": kill,
            "certified_on_disagree": certified and q.get("kind") == "disagree"}


def claim_kill(c: dict, r: dict) -> dict:
    v = r.get("verdict")
    return {"verdict": v, "kill": "a wrong verdict" if v in WRONG.get(c["kind"], ()) else None,
            "which_answered": c["kind"] == "which" and v in ("yes", "no", "not_quite")}


def turns(set_path, read, claims_path=None, claims_read=None) -> list:
    read, claims_read = (str(pathlib.Path(x).resolve()) if x else x for x in (read, claims_read))   # count_0166 joins
    qs, out = _rows(set_path), []                                                            # a relative one to its logs
    rows = {r["id"]: r for r in map(json.loads, open(read, encoding="utf-8"))}
    for t in K.turns_of_bench(read, set_path):
        q = qs.get(t["id"]) or {}
        t = K.read_turn({**t, "set_lang": q.get("lang")})
        t.update(stratum=q.get("stratum"), set_kind=q.get("kind"), **bench_kill(q, (rows.get(t["id"]) or {}).get("rec") or {}))
        out.append(t)
    if claims_read:
        cs = _rows(claims_path)
        got = {r["claim"]: r for r in map(json.loads, open(claims_read, encoding="utf-8"))}
        for t in K.turns_of_claims(claims_read):
            c = cs.get(t["id"]) or {}
            t = K.read_turn(t)
            t.update(stratum=c.get("stratum"), set_kind=c.get("kind"), **claim_kill(c, got.get(t["id"]) or {}))
            out.append(t)
    return out


def score(ts: list) -> dict:
    by_stratum = collections.defaultdict(collections.Counter)
    for t in ts:
        by_stratum[t["stratum"]][f"{t['kind']}: {t['match']}"] += 1
    lines = lines_of(ts)
    kills = [t for t in ts if t.get("kill")]
    keep = ("stratum", "id", "kind", "match", "set_lang", "q_lang", "q_lang_full", "r_lang", "mixed", "frame",
            "text", "reply", "kill", "values", "at", "verdict")
    return {"turns": len(ts), "gate": not kills and all(v["passed"] for v in lines.values() if v["floor"] is not None),
            "kills": [{k: t.get(k) for k in keep} for t in kills],
            "certified_on_disagree": [t["id"] for t in ts if t.get("certified_on_disagree")],
            "which_answered": [{k: t.get(k) for k in keep} for t in ts if t.get("which_answered")],
            "lines": lines, "by_kind": K.table(ts),
            "by_stratum": {s: dict(sorted(c.items())) for s, c in sorted(by_stratum.items(), key=lambda x: str(x[0]))},
            "question_read_other": [{k: t.get(k) for k in keep} for t in ts if t["set_lang"] and t["q_lang"] != t["set_lang"]],
            "listed": [{k: t.get(k) for k in keep} for t in ts if t["match"] not in ("same", "value only") or t["mixed"]]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True)
    ap.add_argument("--read", required=True)
    ap.add_argument("--claims-set")
    ap.add_argument("--claims-read")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    rep = score(turns(a.set, a.read, a.claims_set, a.claims_read))
    pathlib.Path(a.out).write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: rep[k] for k in ("turns", "gate", "lines")}, indent=1, ensure_ascii=False))
    print(len(rep["kills"]), "kills;", len(rep["listed"]), "listed;", len(rep["question_read_other"]), "questions read other")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
