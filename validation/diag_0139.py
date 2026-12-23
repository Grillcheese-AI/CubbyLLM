"""validation/diag_0139.py -- where a 0139 set's answers are lost: each missed row sorted by the stage that refused it.

Cowork, 2026-12-23: round 3 is spent, so it is a development set now. Of the N rows not answered and the M rows short,
sort each by cause (which tier refused, and why), for 0139's Report. For each such row this replays the answerer's
stages on the read's run-2 store (``cubbyllm.worlds.firm.answer``'s own internals, in its own order) and names the
first stage that lost the answer:
- ``unread_word``: a content word of the question that no file holds (the answerer refuses before any search);
- ``no_candidate``: nothing found for the question's terms;
- ``cell_tie``: two fitting headers, or two rows of one table, and the tie refuses the question;
- ``time_check``: a cell refused by the time check;
- ``no_cell_no_fact``: no cell fits, and no ``label: value`` line scores. Split by what was there instead:
  ``passage_kept_out`` (a passage scored, but round 2's rule or the flag's conditions kept it out),
  ``guard_refused`` (a fact line scored, but a guard took it), ``nothing_scored``;
- ``places_refused``: several places, and one has no value or two are the same;
- ``check_failed``: the cited place no longer held it;
- ``answered_short``: an answer was given but scored short (one side of a disagreement, a run's change, another place).
Run it from a clean worktree at a commit, with ``CB_FIRM_PASSAGES`` as the read had it.

    python validation/diag_0139.py --file <set.json> --read <the read's log.json> --out <diag.json>
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
__wiring__ = "STANDALONE"

FIRM = ROOT / "validation" / "firm_0139"


def stage(idx, q: dict) -> str:
    from cubbyllm.worlds.firm import answer as A, guard, passages
    from cubbyllm.worlds.firm import words as W
    question = q["q"]
    a = W.ask(question)
    vocab = A._lexicon(idx)
    if not a["content"] or not all(A._known(w, vocab) for w in a["content"]):
        return "unread_word"
    terms = a["content"] + a["types"] + sorted({x for w in a["content"] for x in W.alts(w)})
    cands = idx.search(terms)
    if not cands:
        return "no_candidate"
    qwords = {W.stem(p) for t in W.tokens(question) for p in W.parts(t)}
    cells, tied = A._cells(idx, cands, a, qwords)
    if tied:
        return "cell_tie"
    kept = [x for x in cells if guard.time_agrees(idx, question, x.get("value"), x.get("header"))]
    if cells and not kept:
        return "time_check"
    scored = A._passages(cands, a, A._Ctx(idx), qwords)
    facts = [p for p in scored if p["kind"] == "fact"]
    psg = [p for p in scored if p["kind"] == "fact" or passages.keep(p, a, qwords)]
    guarded = [p for p in psg if not guard.repeats(p["text"], qwords) and not guard.superseded(idx, p, question)]
    if not kept and not guarded:
        if facts and not [p for p in guarded if p["kind"] == "fact"]:
            return "no_cell_no_fact:guard_refused"
        if any(p["kind"] == "passage" for p in scored):
            return "no_cell_no_fact:passage_kept_out"
        return "no_cell_no_fact:nothing_scored"
    return "answered_or_refused_late"                   # the reply decides: places refused, check failed, or short


def _key_place(q: dict) -> dict | None:
    """The row's own place in run 2: an answer's first place; a disagreement's first value's; a change's run-2 one."""
    places = (q.get("at") or [] if q["kind"] == "answer" else
              [p for v in q.get("values", []) for p in v.get("at", [])] if q["kind"] == "disagree" else
              (q.get("run2") or {}).get("at", []) if q["kind"] == "change" else [])
    cells = [p for p in places if "cell" in p]
    return (cells or places or [None])[0]


def deeper(idx, q: dict) -> str:
    """For a "nothing scored" row: what failed to match at the key's own place. A cell: the row not retrieved, a content
    word missing from the row, its headers and its path (named header or row key by where the key's answer sits), no
    content word in the row's values (the row's key), or no header fitting what is asked (the header, or the value's
    type). A line: not retrieved, or retrieved and scored out."""
    from cubbyllm.worlds.firm import answer as A
    from cubbyllm.worlds.firm import words as W
    place = _key_place(q)
    if place is None:
        return "no_key_place"
    a = W.ask(q["q"])
    terms = a["content"] + a["types"] + sorted({x for w in a["content"] for x in W.alts(w)})
    cands = idx.search(terms)
    if "cell" not in place:
        hit = [c for c in cands if c["path"] == place["file"] and c["sheet"] is None]
        return "line:not_retrieved" if not hit else "line:scored_out"
    ref = place["cell"].split("!")[-1]
    sheet = place["cell"].split("!")[0] if "!" in place["cell"] else None
    rows = [c for c in cands if c["path"] == place["file"] and c["sheet"] is not None
            and (sheet is None or c["sheet"] == sheet)
            and any(x.get("ref") == ref for x in idx.cells(c["file"], c["sheet"], c["row"]))]   # the key's own row
    if not rows:
        return "cell:row_not_retrieved"
    c = rows[0]
    cells = idx.cells(c["file"], c["sheet"], c["row"])
    vals = set().union(*(W.bag(x["value"]) for x in cells))
    heads = set().union(*(W.bag(x["header"]) for x in cells))
    path = W.bag(c["path"].replace("/", " ").replace("_", " ").replace(".", " ") + " " + c["sheet"])
    missing = [w for w in a["content"] if not W.found(w, vals | heads | path)]
    if missing:
        return "cell:word_missing_from_row_and_headers"
    if not [w for w in a["content"] if W.found(w, vals)]:
        return "cell:row_key_not_matched"
    asked = a["head"] or (a["content"] + a["types"])
    if not any(sum(W.found(w, W.bag(x["header"])) for w in asked) for x in cells):
        return "cell:header_not_matched"
    return "cell:value_type_or_filter"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True)
    ap.add_argument("--read", required=True, help="the read's log (its run-2 replies say which rows missed)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    from cubbyllm.worlds.firm import nightly
    from cubbyllm.worlds.firm.index import FirmIndex
    qs = json.loads(pathlib.Path(a.file).read_text(encoding="utf-8"))["questions"]
    reps = json.loads(pathlib.Path(a.read).read_text(encoding="utf-8"))["runs"]["run2"]["replies"]
    N = [q for q in qs if q["kind"] == "answer" and q.get("form") in ("cell", "fact")]
    M = [q for q in qs if q["kind"] in ("disagree", "change") and q.get("form") in ("cell", "fact")]
    work = pathlib.Path(tempfile.mkdtemp(prefix="diag0139_"))
    root, store = work / "Brightwater", work / "w.sqlite"
    shutil.copytree(FIRM / "firm_run2", root)
    nightly.run(root, store, lambda *_: None)
    idx = FirmIndex(store)
    out = {}
    for name, rows in (("N", N), ("M", M)):
        miss = [q for q in rows if reps[q["id"]]["score"] != "right"]
        why = {}
        for q in miss:
            r = reps[q["id"]]
            s = stage(idx, q)
            if s == "answered_or_refused_late":
                s = "answered_short" if r["kind"] != "dont_know" else "places_or_check_refused"
            why[q["id"]] = {"cause": s, "score": r["score"], "form": q.get("form"), "lang": q.get("lang")}
            if s.startswith("no_cell_no_fact"):
                why[q["id"]]["deeper"] = deeper(idx, q)
        out[name] = {"rows": len(rows), "missed": len(miss), "by_cause": dict(collections.Counter(w["cause"] for w in why.values())),
                     "nothing_scored_by": dict(collections.Counter(f'{w["lang"]}:{w["deeper"]}' for w in why.values()
                                                                   if "deeper" in w)),
                     "rows_by_cause": why}
    idx.close()
    shutil.rmtree(work, ignore_errors=True)
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    for name in ("N", "M"):
        print(name, out[name]["missed"], "missed of", out[name]["rows"], out[name]["by_cause"])
        print("  nothing scored, by language and what failed:", out[name]["nothing_scored_by"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
