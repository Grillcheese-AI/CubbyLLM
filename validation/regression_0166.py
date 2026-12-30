"""validation/regression_0166.py -- order 0166's regression (Cowork, 2026-12-26, 16:06), row by row: each read made
with ``CB_REPLY_LANG`` and the flags of an earlier read (``bench_0166 --like``; the claims runner on 0147's fresh
set) against that read.

A bench row is
- **the same**: its record (answer, verified, reason, kind, seed) and the words the board shows, as before;
- **words only**: the record as before, the words not, by cause:
  - "the question's language": the words now read in the question's language (`count_0166`'s reader) and did not;
  - "the refusal's line": a refusal that read the question's language before too, now said in the facts' line in
    place of the board's own;
  - "other words": none of these, listed whole;
- **moved**: the record is not as before, listed whole. Judged by the set's truth (0159's values; 0163's where the
  set has its wiki), it is a **right answer lost** (right before, not now) or a **new wrong** (a certified answer
  the truth calls wrong that was not one before), or neither.
A claims turn (claim, phrasing) is the same when its verdict, why and held value are, and words only or moved as
above, by its reply.

    python validation/regression_0166.py --pair <new read> <old read> [--set <set.jsonl>] ... --out <json>

Wired: STANDALONE (validation; reads logs only).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import count_0166 as K  # noqa: E402
import fr_0159_score as F  # noqa: E402
import lang_0166 as L  # noqa: E402
import score_0163 as S3  # noqa: E402

__wiring__ = "STANDALONE"

RECORD = ("answer", "verified", "reason", "kind", "seed")
CLAIM = ("verdict", "why", "held_value")


def _rows(path: str) -> list[dict]:
    return [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()]


def judge(q: dict, rec: dict) -> str:
    """right, wrong (certified and wrong), or none (no answer, not certified, or no truth)."""
    v = rec.get("answer")
    if v is None or not rec.get("verified") or not q.get("truth"):
        return "none"
    at = S3.value(q, v, rec) if "wiki_kind" in q else F.value(q, v, rec)
    return "right" if at == "right" else "wrong" if "wrong" in at else "none"


def said(text: str, reply: str, kind: str, names: list) -> dict:
    t = K.read_turn({"text": text, "reply": reply, "kind": kind, "q_names": names[:1], "r_names": names,
                     "from": "", "set_lang": None})
    return {"q_lang": t["q_lang"], "r_lang": t["r_lang"]}


def word_cause(text: str, old: str, new: str, kind: str, names: list) -> str:
    a, b = said(text, old, kind, names), said(text, new, kind, names)
    if b["r_lang"] == b["q_lang"] and a["r_lang"] != a["q_lang"]:
        return "the question's language"
    if kind == "refusal" and a["r_lang"] == a["q_lang"] == b["r_lang"]:
        return "the refusal's line"
    return "other words"


def bench(new: str, old: str, set_path: str | None) -> dict:
    qs = {r["id"]: r for r in _rows(set_path)} if set_path else {}
    before = {r["id"]: r for r in _rows(old)}
    out = collections.Counter()
    moved, other, causes = [], [], collections.Counter()
    for r in _rows(new):
        b, q = before.get(r["id"]), qs.get(r["id"], {})
        if b is None or b.get("text") != r.get("text"):
            out["not in the earlier read" if b is None else "another question under its id"] += 1
            continue
        rn, ro = r.get("rec") or {}, b.get("rec") or {}
        subj = q.get("subj") or (rn.get("worlds_agree") or {}).get("subject")
        names = ([subj] if subj else []) + L.shown_names(rn) + L.shown_names(ro)
        wn, wo = L.board_said(rn)[0], L.board_said(ro)[0]
        if any(rn.get(k) != ro.get(k) for k in RECORD):
            jn, jo = judge(q, rn), judge(q, ro)
            row = {"id": r["id"], "text": r.get("text"), "before": {k: ro.get(k) for k in RECORD},
                   "now": {k: rn.get(k) for k in RECORD}, "said before": wo, "said now": wn,
                   "judged before": jo, "judged now": jn,
                   "right lost": jo == "right" and jn != "right", "new wrong": jn == "wrong" and jo != "wrong"}
            moved.append(row)
            out["moved"] += 1
            continue
        if wn == wo:
            out["the same"] += 1
            continue
        c = word_cause(r.get("text") or "", wo, wn, L.kind_of(rn, wn), names)
        causes[c] += 1
        out["words only"] += 1
        if c == "other words":
            other.append({"id": r["id"], "text": r.get("text"), "said before": wo, "said now": wn})
    return {"rows": sum(out.values()), **out, "words by cause": dict(causes), "other words": other,
            "moved rows": moved, "right lost": sum(m["right lost"] for m in moved),
            "new wrong": sum(m["new wrong"] for m in moved)}


def claims(new: str, old: str) -> dict:
    before = {(r["claim"], r["i"]): r for r in _rows(old)}
    out, causes = collections.Counter(), collections.Counter()
    moved, other = [], []
    for r in _rows(new):
        b = before.get((r["claim"], r["i"]))
        if b is None:
            out["not in the earlier read"] += 1
            continue
        if any(r.get(k) != b.get(k) for k in CLAIM):
            moved.append({"claim": r["claim"], "i": r["i"], "text": r.get("text"),
                          "before": {k: b.get(k) for k in CLAIM}, "now": {k: r.get(k) for k in CLAIM},
                          "said before": b.get("reply"), "said now": r.get("reply")})
            out["moved"] += 1
            continue
        if (r.get("reply") or "") == (b.get("reply") or ""):
            out["the same"] += 1
            continue
        names = [n for n in (r.get("want_subj"), r.get("held_value"), r.get("want_x")) if n]
        kind = L.kind_of({}, r.get("reply") or "", r.get("why"))
        c = word_cause(r.get("text") or "", b.get("reply") or "", r.get("reply") or "", kind, names)
        causes[c] += 1
        out["words only"] += 1
        if c == "other words":
            other.append({"claim": r["claim"], "i": r["i"], "text": r.get("text"),
                          "said before": b.get("reply"), "said now": r.get("reply")})
    return {"turns": sum(out.values()), **out, "words by cause": dict(causes), "other words": other,
            "moved rows": moved}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pair", nargs=2, action="append", default=[], metavar=("NEW", "OLD"))
    ap.add_argument("--set", action="append", default=[], help="each bench pair's set, in order")
    ap.add_argument("--claims", nargs=2, metavar=("NEW", "OLD"))
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rep = {}
    for i, (new, old) in enumerate(a.pair):
        rep[f"{pathlib.Path(new).name} vs {pathlib.Path(old).name}"] = bench(new, old, a.set[i] if i < len(a.set) else None)
    if a.claims:
        rep[f"{pathlib.Path(a.claims[0]).name} vs {pathlib.Path(a.claims[1]).name}"] = claims(*a.claims)
    pathlib.Path(a.out).write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for k, v in rep.items():
        print(k, {x: v.get(x) for x in ("rows", "turns", "the same", "words only", "moved", "right lost", "new wrong",
                                        "not in the earlier read", "another question under its id") if v.get(x) is not None}, v["words by cause"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
