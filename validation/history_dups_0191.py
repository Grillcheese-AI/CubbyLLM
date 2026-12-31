"""validation/history_dups_0191.py -- order 0191, item 0: whether the mix holds the temporal folder's history books
already under another name (`books`, `verified_facts`), by the books' file names. Counts only: no title is logged.

    python validation/history_dups_0191.py <out.json>

- **The mix's books:** every file's name under `$CUBBY_DATASETS/domains` (the books' domains) and under its
  `verified_facts` tree, normalized (lower case, the extension and every mark taken off, words sorted).
- **A history file's books:** epub_pdf_consolidated's `source_filename`, arkona's `source_book`, inventions'
  `metadata` (its book), each normalized the same way.
- **A match:** the same normalized name (`exact`), else the history name's words all among one file's words, with
  at least three words (`within`). A book matched by name is a duplicate to screen by text (item 4, screen 7);
  one not matched may still be there under a name not like it.

Wired: STANDALONE (order 0191's check; nothing imports it).
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

__wiring__ = "STANDALONE"
TH = "$CUBBY_TRAINING_DATA/temporal/historical"
EXT = re.compile(r"\.(txt|pdf|epub|md|json|jsonl)$", re.I)


def norm(name: str) -> tuple[str, ...]:
    """A file or book name as its sorted words: lower case, no extension, no marks."""
    base = EXT.sub("", os.path.basename(str(name)).strip())
    return tuple(sorted(w for w in re.split(r"[^0-9a-zà-ÿ]+", base.lower()) if w))


def index(root: str) -> set[tuple[str, ...]]:
    """Every file name under `root`, normalized."""
    return {norm(f) for _, _, fs in os.walk(root) for f in fs if not f.startswith("_")}


def matches(names: set, books: set) -> dict:
    """How many of `names` are `books` by the same name, within one file's name, or neither."""
    words: dict[str, set] = {}
    for b in books:
        for w in b:
            words.setdefault(w, set()).add(b)
    exact = within = 0
    for n in names:
        if n in books:
            exact += 1
        elif len(n) >= 3 and set.intersection(*(words.get(w, set()) for w in n)):
            within += 1
    return {"names": len(names), "exact": exact, "within": within, "neither": len(names) - exact - within}


def history_books(th: str) -> dict:
    """Each history file's book names, normalized."""
    epub = json.load(open(os.path.join(th, "epub_pdf_consolidated.json"), encoding="utf-8"))
    epub = epub if isinstance(epub, list) else next(v for v in epub.values() if isinstance(v, list))
    ark = json.load(open(os.path.join(th, "arkona_intermediate_3000_detailed.json"), encoding="utf-8"))
    ark = ark if isinstance(ark, list) else next(v for v in ark.values() if isinstance(v, list))
    inv = json.load(open(os.path.join(th, "inventions.json"), encoding="utf-8")).get("metadata") or {}
    inv_names = [v for k, v in inv.items() if isinstance(v, str) and re.search(r"source|book|title|file", k, re.I)]
    return {"epub_pdf_consolidated": {norm(r.get("source_filename")) for r in epub if r.get("source_filename")},
            "arkona_intermediate_3000_detailed": {norm(r.get("source_book")) for r in ark if r.get("source_book")},
            "inventions": {norm(v) for v in inv_names}}


def main(argv=None) -> int:
    from cubbyllm.local_paths import expand
    a = list(sys.argv[1:] if argv is None else argv)
    dom = expand("$CUBBY_DATASETS/domains")
    vf = os.path.join(dom, "verified_facts")
    books = index(dom) - index(vf) if os.path.isdir(vf) else index(dom)
    facts = index(vf) if os.path.isdir(vf) else set()
    out = {"order": "0191", "method": "file names, normalized (see the module)",
           "books_files": len(books), "verified_facts_files": len(facts), "files": {}}
    for f, names in history_books(expand(TH)).items():
        out["files"][f] = {"books": matches(names, books), "verified_facts": matches(names, facts),
                           "either": matches(names, books | facts)}
        print(f, json.dumps(out["files"][f]["either"]), flush=True)
    with open(a[0], "w", encoding="utf-8") as fo:
        json.dump(out, fo, indent=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
