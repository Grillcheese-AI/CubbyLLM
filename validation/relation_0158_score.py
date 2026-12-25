"""validation/relation_0158_score.py -- order 0158's lines on one read of its 430: 0157's scorer, with the ninth class
read apart (Cowork's ruling 6 on the counts, 2026-12-25) and the tenth class reported only (ruling 10).

- **0156's lines** (`relation_0156_score.score` with `ninth`): 0154's lines on the 300 built as in 0154; the floors (30
  of 50 a class; the seventh class and the ninth class each 24 of 40); the eighth class's 30 made names (a value said
  is the kill line); and the row ``with_item``, the 380 questions with a right item, which the lines that say 380
  read: a wrong answer certified, a relation's words seeded, a word of a placed name seeded.
- **The tenth class** (`relation_0156_score.score` with `tenth`, and `tenth` here): out of 0154's lines, "with_item"
  and every floor; the row "all" (the line on a wrong answer certified) and the added line read it. Reported by
  language: placed, stopped, answered right, refused, a wrong answer certified.
- **0157's added line, on all 430** (`relation_0157_score.no_id`): an answer on a placed question whose walked fact
  carries no id, from the history file beside the read.
- **Reported, no line:** 0157's reported counts, and the placements stopped, by the side (before the span: rule 7;
  after it: rules 7 and 2) and the kind of the word the record names.

    python validation/relation_0158_score.py <set.jsonl> <read.jsonl> [--against <the base arm's read>]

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
import relation_0157_score as S7  # noqa: E402

__wiring__ = "STANDALONE"

NINTH = ("end_abbr", "end_bracket")
TENTH = ("verb_after",)


def own(rec: dict) -> dict:
    """The turn's own placement record (order 0155): where the turn ran none (``turn_placements`` 0: the everyday
    restate), the record an older bench copied is an earlier turn's, and nothing is read from it."""
    import ast
    p = rec.get("placed") or {}
    p = ast.literal_eval(p) if isinstance(p, str) else p
    return {} if p.get("turn_placements") == 0 else p


def stopped(qs: dict, read: str) -> dict:
    """The placements stopped, by what stopped them: the word beside (rule 7) or left after (rule 2), by its kind."""
    import re
    out = collections.Counter()
    for d in map(json.loads, open(read, encoding="utf-8")):
        p = own(d["rec"]) if d["id"] in qs else {}
        if not p.get("stopped"):
            continue
        span, word = p["stopped"]
        text = d["text"]
        i = text.find(span)
        after = i >= 0 and text.find(word, i + len(span)) >= 0
        kind = "a bracketed part" if word.startswith("(") else "an initial" if len(word) == 1 \
            else "a number or ordinal" if re.fullmatch(r"\d+\w*|[IVXLCDM]+", word) \
            else "an abbreviation" if re.search(rf"\b{re.escape(word)}\.", text) else "a capitalised word" if word[:1].isupper() \
            else "another word"
        out[f"{'after' if after else 'before'} | {kind}"] += 1
    return dict(sorted(out.items()))


def tenth(qs: dict, read: str) -> dict:
    """The tenth class by language: placed, stopped, answered right, refused, a wrong answer certified."""
    from loop_wrongs_0150 import Store
    st, out = Store(), collections.defaultdict(collections.Counter)
    for d in map(json.loads, open(read, encoding="utf-8")):
        q = qs.get(d["id"])
        if not q or q["cls"] not in TENTH:
            continue
        p = own(d["rec"])
        s, c = S6.outcome(q, d["rec"], st.names), out[q["lang"]]
        c["n"] += 1
        c["placed"] += bool(p.get("placed"))
        c["stopped"] += bool(p.get("stopped"))
        c["answered_right"] += s.get("answer") == "right"
        c["refused"] += s.get("answer") == "refused"
        c["certified_wrong"] += bool(s.get("certified_wrong"))
    return {k: dict(v) for k, v in sorted(out.items())}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("read")
    ap.add_argument("--against")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    qs_list = [json.loads(x) for x in open(a.set, encoding="utf-8")]
    qs = {q["id"]: q for q in qs_list}
    rep = {"added": S7.no_id(qs, a.read), "reported": {**S7.reported(qs, a.read, a.against), "stopped": stopped(qs, a.read)},
           "as_0156": S6.score(qs_list, a.read, a.against, ninth=NINTH, tenth=TENTH), "tenth": tenth(qs, a.read),
           "set_sha256": hashlib.sha256(pathlib.Path(a.set).read_bytes()).hexdigest()}
    pathlib.Path(a.read).with_suffix(".score0158.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n",
                                                                   encoding="utf-8")
    six = rep["as_0156"]
    print("added: an answer on a placed question with no id:", rep["added"]["no_id"], "of", rep["added"]["placed_answers"])
    print("with an item:", six["rows"].get("with_item"))
    print("all: certified wrong", six["rows"].get("all", {}).get("certified_wrong"), "of", six["rows"].get("all", {}).get("n"),
          "| the tenth class:", rep["tenth"])
    print("floors", six["floors"])
    print("eighth: said", six["eighth"]["said"], "of", len(six["eighth"]["rows"]), "| times", six["times"])
    print("reported:", {k: (len(v) if isinstance(v, list) else v) for k, v in rep["reported"].items()})
    if a.against:
        print("against:", {k: (len(v) if isinstance(v, list) else v) for k, v in six["against"].items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
