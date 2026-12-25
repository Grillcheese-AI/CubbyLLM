"""Order 0160, ruling 6's count before it is built: "a person's name is not an auxiliary: the English auxiliary is
read in lower case, or as the question's first word". On the nine spent sets, every word shaped like an auxiliary of
`question_forms._TENSE_OF` that is not in lower case and not the question's first word ("Mattie Do", "Ronald Does",
"WAS"): what `tense_of` reads today (no flag) and what it would read under the rule; and, after the build, what the rule as built reads
(`event_wordings.not_names`, with CB_EVENT_WORDINGS=1 alone). A real auxiliary lost on any
question stops the rule (the count goes back to Cowork).

    python validation/counts_0160_aux.py --out validation/logs/counts_0160_aux_<date>.json

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shape_counts_0159 as S  # noqa: E402

__wiring__ = "STANDALONE"

AUX = ("will", "shall", "was", "were", "did", "had", "is", "are", "does", "do", "has", "have")
WORD = re.compile(r"[\w']+")


def would(question: str) -> str | None:
    """`tense_of` read by the rule: an auxiliary counts in lower case, or as the question's first word."""
    from cubbyllm.reasoning.question_forms import _TENSE_OF
    first = (WORD.search(question or "") or [""])[0].lower()
    for rx, tense in _TENSE_OF:
        for m in rx.finditer(question or ""):
            w = m.group(0)
            if w == w.lower() or (m.start() == WORD.search(question).start() and w.lower() == first):
                return tense
    return None


def capitalised(question: str) -> list:
    words = list(WORD.finditer(question or ""))
    return [m.group(0) for i, m in enumerate(words) if i > 0 and m.group(0).lower() in AUX and m.group(0) != m.group(0).lower()]


def main(argv=None) -> int:
    from cubbyllm.local_paths import expand
    from cubbyllm.reasoning.question_forms import tense_of
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    bench, rows, n = expand("$CUBBY_DATASETS/benches"), [], collections.Counter()
    for s, read in S.READS.items():
        recs, _ = S.read_of(read)
        for q in S.rows(os.path.join(bench, s)):
            n["questions"] += 1
            caps = capitalised(q["text"])
            with S.flags({}):
                today = tense_of(q["text"])
            w = would(q["text"])
            with S.flags({}):
                os.environ["CB_EVENT_WORDINGS"] = "1"
                built = tense_of(q["text"])                # the rule as built (event_wordings.not_names)
                os.environ.pop("CB_EVENT_WORDINGS")
            n["the built rule reads otherwise than the count's"] += built != w
            if caps or today != w:
                n["with a capitalised auxiliary-shaped word"] += bool(caps)
                n["read otherwise"] += today != w
                rows.append({"set": s, "id": q["id"], "text": q["text"], "words": caps, "today": today, "would": w, "built": built,
                             "did": S.what(recs.get(q["id"]) or {})})
    out = {"counts": dict(n), "rows": rows}
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(dict(n))
    for r in rows:
        print(r["set"].split("/")[0], r["id"], r["words"], r["today"], "->", r["would"], "|", r["text"], "|", r["did"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
