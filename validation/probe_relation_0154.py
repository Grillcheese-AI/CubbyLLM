"""Order 0154, item 1 (the causes, before anything is built): where the asked relation could be placed from the
question's own words, against the property table alone (Wikidata's labels and aliases, English and French, as data).

For each question of a set: blank the subject's words (the set's `subj`, so this measures the relation alone, with the
subject given), then take the longest run of the remaining words (up to 6) that the table names, skipping a run whose
first or last word is a frame word (an article, a question word, a joint such as "of" / "de": the frame, never the
relation). Every run of that length is kept: one property among them is "right" or "other", more than one is
"several" (a refusal). Nothing here is wired; it is a probe, run by hand:

    python validation/probe_relation_0154.py <set.jsonl> [<set.jsonl> ...]
"""
from __future__ import annotations

import collections
import json
import re
import sys

from cubbyllm.sources.wikidata_aliases import PROPERTY_TABLE, property_aliases

__wiring__ = "STANDALONE"

# the frame, never the relation: articles, question words, the verb, the joint before the subject
EDGE = {"the", "a", "an", "of", "what", "which", "who", "where", "when", "is", "was",
        "de", "du", "des", "d", "la", "le", "les", "l", "quel", "quelle", "est", "était"}


def words(s: str) -> list[str]:
    return re.sub(r"[^\w]+", " ", s.lower()).split()     # accents kept: the table's keys keep them


def place(pa, text: str, subj: str):
    """(length, [(run, properties)]) of the longest runs the table names, or None."""
    w, sw = words(text), words(subj)
    for i in range(len(w) - len(sw) + 1):
        if w[i:i + len(sw)] == sw:
            w = w[:i] + ["\0"] * len(sw) + w[i + len(sw):]
            break
    for n in range(min(6, len(w)), 0, -1):
        got = []
        for i in range(len(w) - n + 1):
            run = w[i:i + n]
            if "\0" in run or run[0] in EDGE or run[-1] in EDGE:
                continue
            r = pa.relations(" ".join(run))
            if r:
                got.append((" ".join(run), r))
        if got:
            return n, got
    return None


def main(paths: list[str]) -> None:
    pa = property_aliases()
    table = json.loads(PROPERTY_TABLE.read_text(encoding="utf-8"))
    label = {pid: p["label"].get("en") for pid, p in table["properties"].items()}
    print(f"property table: {table.get('source')}, fetched {table.get('fetched')}, {table.get('n_properties')} properties")
    for path in paths:
        c, ex = collections.Counter(), {}
        for line in open(path, encoding="utf-8"):
            q = json.loads(line)
            b = place(pa, q["text"], q["subj"])
            props = {x for _, r in b[1] for x in r} if b else set()
            k = "none" if not b else ("right" if props == {label[q["pid"]]} else ("several" if len(props) > 1 else "other"))
            c[(q["lang"], q["pid"], k)] += 1
            if k != "right":
                ex.setdefault((q["lang"], q["pid"], k), (q["text"], b))
        print(f"== {path}")
        for key, v in sorted(c.items()):
            print(f"  {v:3d} {key[0]} {key[1]} ({label[key[1]]}): {key[2]}")
        for key, (t, b) in sorted(ex.items()):
            print(f"  e.g. {key}: {t!r} -> {b}")


if __name__ == "__main__":
    main(sys.argv[1:])
