"""validation/count_names_0166.py -- order 0166, the count Cowork asked for (2026-12-26, 15:28): on the rows already
read (count_0166's, no new read), the names the placement itself found, how many questions it found none in, and
what `cubbyllm.speech.reply_lang.read` says of each question against its set's language, by the reader's path.

The names are the record's own (`reply_lang.names_of`: the seed, the walk's entities, the worlds check's subject), as
the reader takes them under the flag. A claim read keeps no loop record: its names are the claim's value as read
(``read_x``) and the set's subject (``want_subj``), standing in for the premise's subject, which the read does not
keep; those rows are counted apart.

The reader's path:
- ``rest``: two words or more were left once the names were out;
- ``lone``: one lone function word was left ("Et", "And");
- ``whole``: nothing or one other word was left: the whole question was read, as today;
- ``no name``: the placement found no name. Before Cowork's rule (15:58) the whole question was read, as today
  (`count_names_0166_2026-12-26.json`); under it, the question without its capitalized words, or the whole question
  when fewer than two words are left (`count_names_0166_rule_2026-12-26.json`); with the short-form amendment (16:06),
  under two words left, the first word put back (`count_names_0166_short_2026-12-26.json`).

    python validation/count_names_0166.py --out validation/logs/count_names_0166_<date>.json

Wired: STANDALONE (order 0166's count; reads logs only, no card, no network).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), str(pathlib.Path(__file__).resolve().parents[1])]
import count_0166 as C  # noqa: E402

from cubbyllm.speech import reply_lang as RL  # noqa: E402

__wiring__ = "STANDALONE"


def path_of(text: str, names: list[str]) -> str:
    """Which of the reader's rules decided (the module's docstring)."""
    if not names:
        return "no name"
    words = RL._words(RL.drop_names(text, names))
    if len(words) >= 2:
        return "rest"
    return "lone" if len(words) == 1 and words[0].lower() in RL.LONE else "whole"


def rows(benches: str) -> list[dict]:
    out = []
    for read, set_file in C.bench_reads(benches):
        sets = {}
        if set_file:
            for x in open(set_file, encoding="utf-8"):
                r = json.loads(x)
                sets[r.get("id")] = r
        for x in open(C.LOGS / read, encoding="utf-8"):
            r = json.loads(x)
            rec, s = r.get("rec") or {}, sets.get(r.get("id")) or {}
            text = r.get("text") or s.get("text") or ""
            out.append({"from": "bench", "read": read, "id": r.get("id"), "text": text, "set_lang": s.get("lang"),
                        "names": RL.names_of({**rec, "question": text})})
    for read in C.claim_reads():
        for x in open(C.LOGS / read, encoding="utf-8"):
            r = json.loads(x)
            names = [n for n in (r.get("read_x"), r.get("want_subj")) if n]
            out.append({"from": "claim", "read": read, "id": r.get("claim"), "text": r.get("text") or "",
                        "set_lang": r.get("lang"), "names": names})
    return out


def count(benches: str) -> dict:
    uniq = list({(t["from"], t["text"]): t for t in rows(benches)}.values())
    from cubbyllm.speech.identity import guess_lang
    for t in uniq:
        t["path"], t["reader"], t["whole"] = path_of(t["text"], t["names"]), RL.read(t["text"], t["names"]), guess_lang(t["text"])
    table, wrong = collections.Counter(), []
    for t in uniq:
        ok = "right" if t["reader"] == t["set_lang"] else "wrong" if t["set_lang"] else "no set"
        table[(t["from"], t["set_lang"], t["path"], ok)] += 1
        if ok == "wrong":
            wrong.append({k: t[k] for k in ("from", "read", "id", "text", "set_lang", "path", "reader", "whole", "names")})
    by_path = collections.Counter((t["from"], t["path"]) for t in uniq)
    return {"since": C.SINCE, "unique questions": len(uniq),
            "by path": {f"{a} / {b}": n for (a, b), n in sorted(by_path.items())},
            "the reader against the set's language": {" / ".join(map(str, k)): n for k, n in sorted(table.items(), key=str)},
            "the reader wrong, listed": wrong}


def main(argv=None) -> int:
    from cubbyllm.local_paths import expand
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--benches", default=expand("$CUBBY_DATASETS/benches"))
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    got = count(a.benches)
    pathlib.Path(a.out).write_text(json.dumps(got, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in got.items() if k != "the reader wrong, listed"}, ensure_ascii=False, indent=1))
    print(len(got["the reader wrong, listed"]), "wrong")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
